#!/usr/bin/env python3
r"""§30o — FEATURES for the news minute-8 fade (user 2026-12-14: "FlushFader has a lot of feature ideas we could use for it.
In particular, let's start with the gap count feature (the inverse of bar count). We should also break the trades down by
liquidity since the spike"). Both eras pooled — Benzinga year (§30e: data/news/pr_fill_wavefade/sim{,_latewave}.parquet) and
NewsWare 2023-09 → 2025-11 (§30m: data/news/pr_fill_wavefade_nw/sim.parquet) — the causal fade (no wave by minute 8, short
at release + 540 s), price ≥ \$1, borrowable, maker entry, exit step30 fb300 at +30 min, IBKR fees, \$5k; NO wave stop here
(the features are about the entry; the stop is a tail guard on top).

Features, from the 1 s tape at the signal (T = the release second, the signal at T + 540; all known at the signal):
  gap_since   missing seconds (no trade) in (T, T + 540] — FlushFader's GapCounter, over the life of the spike
  gap_60/120/300  missing seconds in the last 60 / 120 / 300 s before the signal
  dv_since    dollar volume traded in (T, T + 540]   — liquidity since the spike
  dv_120      dollar volume in the last 120 s before the signal
  spike_mag   the spike's high in minutes 0-1 / p_0 − 1;  spike_dv  dollar volume in minutes 0-1
  retrace     the last price at the signal / the spike high − 1 (how much has already faded)
    cd research && python3 scripts/news/news_fade_features.py build && python3 scripts/news/news_fade_features.py report
"""
import sys
CMD = sys.argv[1]; sys.argv = sys.argv[:1]
import duckdb, numpy as np, pandas as pd
exec(open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0])     # pl_ib(), pf(), ld()
OUT = 'data/news/fade_features.parquet'


def events():
    a = pd.read_parquet('data/news/second_wave/events.parquet').assign(era='Benzinga')
    b = pd.read_parquet('data/news/second_wave_nw/events.parquet').assign(era='NewsWare')
    E = pd.concat([a, b], ignore_index=True); E['id'] = E.id.astype(str)
    E = E[E.wave.isna() | (E.wave > 8)]
    return E[['id', 'era', 'ticker', 'day', 't0', 'sess', 'p_0', 'adv20_prior', 'spike_hi', 'spike_dv', 'wave']]


if CMD == 'build':
    E = events(); con = duckdb.connect(); con.execute("SET memory_limit='3GB'; SET threads=8")
    rows = []
    for d, g in E.groupby('day'):
        w = g[['ticker', 't0']].copy(); con.register('w', w)
        B = con.execute(f"""select b.ticker, w.t0, b.bucket, b.vwap, b.volume from read_parquet('data/intraday_1s_slim/{d}.parquet') b
                            join w using (ticker) where b.volume > 0 and b.bucket > w.t0 and b.bucket <= w.t0 + 540""").df()
        con.unregister('w')
        for r in g.itertuples():
            b = B[(B.ticker == r.ticker) & (B.t0 == r.t0)]
            rel = (b.bucket - r.t0).values; dv = (b.vwap * b.volume).values
            o = dict(id=r.id, gap_since=540 - len(rel), dv_since=dv.sum(), dv_120=dv[rel > 420].sum(),
                     last_px=float(b.vwap.iloc[-1]) if len(b) else np.nan)
            for n in (60, 120, 300): o[f'gap_{n}'] = n - int((rel > 540 - n).sum())
            rows.append(o)
    F = E.merge(pd.DataFrame(rows), on='id')
    F['spike_mag'] = F.spike_hi / F.p_0 - 1; F['retrace'] = F.last_px / F.spike_hi - 1
    F.to_parquet(OUT, index=False); print(len(F), 'events with features')
    sys.exit()

F = pd.read_parquet(OUT)
B = pd.concat([pd.read_parquet(f'data/borrow_ibkr/signals_file_{n}.parquet') for n in ('nowave_fade_signals', 'latewave_fade_signals', 'wavefade_nw_signals')])
# §30t (2026-12-14): the borrow snapshot must PRECEDE the signal second — before 08:50 ET the previous day's close, 08:50-16:39
# the day's first snapshot, later the close (avail_known = the 08:50 snapshot was a lookahead for premarket signals)
B['day'] = pd.to_datetime(B.date).dt.strftime('%Y-%m-%d')
B = B[['ticker', 'day', 'status', 'px', 'avail_prev', 'avail_open', 'avail_close']].drop_duplicates(['ticker', 'day'])
sims = []
for f, pre in (('data/news/pr_fill_wavefade/sim.parquet', 'sw:'), ('data/news/pr_fill_wavefade/sim_latewave.parquet', 'swl8:'),
               ('data/news/pr_fill_wavefade_nw/sim.parquet', 'swn8:')):
    s = ld(f); s['id'] = s.id.astype(str); s = s[s.id.str.startswith(pre)].copy(); s['base'] = s.id.str[len(pre):]; sims.append(s)
S = pd.concat(sims, ignore_index=True)
# §40e fix (2026-12-15): 'sw:' (§30e) entered a LATE-wave event at its wave minute; the causal minute-8 copy is 'swl8:' — drop the
# 'sw:' copy of every event with a wave (19 duplicated ticker-days in the Benzinga year)
_wv = F.set_index('id').wave
S = S[~(S.id.str.startswith('sw:') & S.base.map(_wv).notna())].reset_index(drop=True)
S = S.drop(columns=[c for c in ('era',) if c in S]).merge(F.rename(columns={'id': 'base'}).drop(columns=['ticker', 'day', 't0', 'sess']), on='base')
S = S.merge(B, on=['ticker', 'day'], how='left')
_av = np.select([S.t0 < 8 * 3600 + 50 * 60, S.t0 <= 16 * 3600 + 39 * 60], [S.avail_prev, S.avail_open], S.avail_close)
S['borrow'] = (S.status == 'ok') & (_av * S.px >= 5000)
S = S[(S.s >= 1) & S.borrow].reset_index(drop=True)


def tab(p, f, col, bins, labels=None):
    g = pd.DataFrame(dict(p=p[f], era=S.era[f], b=pd.cut(S[col][f], bins, right=False, labels=labels)))
    out = []
    for k, x in g.groupby('b', observed=True):
        s = x.p.sort_values(ascending=False)
        e = {era: round(pf(y.p), 2) for era, y in x.groupby('era')}
        out.append(dict(bucket=str(k), fills=len(x), usd=round(x.p.sum()), per_fill=f'{x.p.mean() / 50:+.2f} %', PF=round(pf(x.p), 2),
                        PF_wo3=round(pf(s.iloc[3:]), 2), win=f'{(x.p > 0).mean():.0%}', PF_Benzinga=e.get('Benzinga'), PF_NewsWare=e.get('NewsWare')))
    return pd.DataFrame(out).to_markdown(index=False)


print('# §30o — features for the news minute-8 fade (both eras, ≥ \\$1, CAUSALLY borrowable (§30t), IBKR fees, \\$5k, no wave stop)\n')
for k in ('step 5s|500bp', 'join touch 60s|50bp'):
    r = pl_ib(S, k, 'step30 fb300', 'short'); p = r.ib.values; f = r.f.astype(bool).values
    print(f'## entry {k}: {f.sum()} fills, \\$ {p[f].sum():,.0f}, PF {pf(pd.Series(p[f])):.2f}\n')
    for col, bins, lab in (('gap_since', [0, 60, 150, 250, 350, 541], None), ('gap_120', [0, 10, 30, 60, 90, 121], None),
                           ('gap_300', [0, 30, 90, 150, 220, 301], None),
                           ('dv_since', [0, 5e5, 1e6, 2e6, 5e6, 1e12], ['< 0.5M', '0.5-1M', '1-2M', '2-5M', '≥ 5M']),
                           ('dv_120', [0, 1e4, 3e4, 1e5, 3e5, 1e12], ['< 10k', '10-30k', '30-100k', '100-300k', '≥ 300k']),
                           ('spike_mag', [0.1, 0.15, 0.25, 0.5, 1, 99], None),
                           ('spike_dv', [3e5, 6e5, 1e6, 2e6, 5e6, 1e12], ['0.3-0.6M', '0.6-1M', '1-2M', '2-5M', '≥ 5M']),
                           ('retrace', [-1, -0.2, -0.1, -0.05, 0, 9], None)):
        print(f'### {col}\n'); print(tab(pd.Series(p), f, col, bins, lab), '\n')
