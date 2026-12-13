#!/usr/bin/env python3
r"""§30p — PRICE features for the news minute-8 fade (user 2026-12-14: "After that we should try various price features like z
score and coil ones, as well as the leg counters"). Same book as §30o (news_fade_features.py: both eras, the causal fade, ≥ \$1,
borrowable, step-5 s ratchet entry, exit step30 fb300, IBKR fees, \$5k, no wave stop). From the 1 s tape over (T, T + 540]
(T = the release second; all known at the signal):
  above_pre   the last price / p_0 − 1 — how much of the news gain is still there
  z_since     z of ln(last) vs the VOLUME-weighted mean / sd of ln(1 s vwap) since the release (FlushFader's z20, on the spike's
              own window)
  highs       new running highs since the release (the spike leg's counter; SpikeFader's highs-since-first-high)
  since_high  seconds from the spike top (the max 1 s vwap) to the signal
  lows        new running lows since the top (the fade leg's counter — FlushFader's lows-since-first-low, from the top)
  coil3/5     the consolidation ratio (LongHiker / FlushFader `consol`): the last 6 / 10 slots of 30 PRESENT bars, mean
              within-slot variance of ln vwap / whole-window variance ∈ [0, 1]; 1 = a coil around a level, 0 = a trend; a
              random walk ≈ 1.6 / k (3m ≈ .26, 5m ≈ .16). nan without 180 / 300 present bars
  slope300    OLS slope of ln vwap on wall seconds over the last 300 s (bp / min) — the fade's speed into the entry
Reported on all fills and inside the §30o CORE (gap_since < 60 and retrace ≤ −5 %), each with its per-era PF.
    cd research && python3 scripts/news/news_fade_features2.py build && python3 scripts/news/news_fade_features2.py report
"""
import sys
CMD = sys.argv[1]; sys.argv = sys.argv[:1]
import duckdb, numpy as np, pandas as pd
OUT = 'data/news/fade_features2.parquet'


def coil(lv, k):
    n = 30 * k
    if len(lv) < n: return np.nan
    x = lv[-n:].reshape(k, 30)
    tot = x.var()
    return float(x.var(axis=1).mean() / tot) if tot > 0 else np.nan


if CMD == 'build':
    F = pd.read_parquet('data/news/fade_features.parquet')
    con = duckdb.connect(); con.execute("SET memory_limit='3GB'; SET threads=8")
    rows = []
    for d, g in F.groupby('day'):
        w = g[['ticker', 't0']].copy(); con.register('w', w)
        B = con.execute(f"""select b.ticker, w.t0, b.bucket, b.vwap, b.volume from read_parquet('data/intraday_1s_slim/{d}.parquet') b
                            join w using (ticker) where b.volume > 0 and b.bucket > w.t0 and b.bucket <= w.t0 + 540 order by 1, 2, 3""").df()
        con.unregister('w')
        for r in g.itertuples():
            b = B[(B.ticker == r.ticker) & (B.t0 == r.t0)]
            o = dict(id=r.id)
            if len(b) >= 5:
                v = b.vwap.values.astype(float); q = b.volume.values.astype(float); lv = np.log(v); t = (b.bucket - r.t0).values
                m = np.average(lv, weights=q); sd = np.sqrt(np.average((lv - m) ** 2, weights=q))
                o['above_pre'] = v[-1] / r.p_0 - 1
                o['z_since'] = (lv[-1] - m) / sd if sd > 0 else np.nan
                run_hi = np.maximum.accumulate(v); o['highs'] = int((v[1:] > run_hi[:-1]).sum())
                ih = int(np.argmax(v)); o['since_high'] = 540 - int(t[ih])
                after = v[ih:]; run_lo = np.minimum.accumulate(after); o['lows'] = int((after[1:] < run_lo[:-1]).sum())
                o['coil3'] = coil(lv, 6); o['coil5'] = coil(lv, 10)
                s = t > 240
                o['slope300'] = float(np.polyfit(t[s], lv[s], 1)[0] * 6e5) if s.sum() >= 5 else np.nan
            rows.append(o)
    F.merge(pd.DataFrame(rows), on='id').to_parquet(OUT, index=False); print(len(rows), 'events')
    sys.exit()

fsrc = open('scripts/news/news_fade_features.py').read()
fsrc = fsrc[fsrc.index("F = pd.read_parquet(OUT)"):fsrc.index("def tab(")].replace("pd.read_parquet(OUT)", f"pd.read_parquet('{OUT}')")
exec(open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0])     # pl_ib(), pf(), ld()
exec(fsrc)                                                                       # S (fills universe, both eras, ≥ $1, borrowable)
r = pl_ib(S, 'step 5s|500bp', 'step30 fb300', 'short'); S['p'] = r.ib.values; S = S[r.f.astype(bool).values].copy()
S['core'] = (S.gap_since < 60) & (S.retrace <= -0.05)


def tab(x, col, q):
    b = pd.qcut(x[col], q, duplicates='drop') if isinstance(q, int) else pd.cut(x[col], q, right=False)
    out = []
    for k, g in x.groupby(b, observed=True):
        s = g.p.sort_values(ascending=False); e = {era: f'{pf(y.p):.2f}/{len(y)}' for era, y in g.groupby('era')}
        out.append(dict(bucket=str(k), fills=len(g), usd=round(g.p.sum()), per_fill=f'{g.p.mean() / 50:+.2f} %', PF=round(pf(g.p), 2),
                        PF_wo3=round(pf(s.iloc[3:]), 2), win=f'{(g.p > 0).mean():.0%}', Benzinga=e.get('Benzinga'), NewsWare=e.get('NewsWare')))
    return pd.DataFrame(out).to_markdown(index=False)


C = S[S.core]
print(f'# §30p — price features for the news minute-8 fade (step 5 s entry; all {len(S)} fills, PF {pf(S.p):.2f}; CORE {len(C)} fills, PF {pf(C.p):.2f})\n')
for col, qa, qc in (('above_pre', [-9, 0, 0.1, 0.2, 0.4, 99], [-9, 0, 0.1, 0.2, 0.4, 99]), ('z_since', 5, 4),
                    ('highs', 5, 4), ('since_high', 5, 4), ('lows', 5, 4), ('coil3', 5, 4), ('coil5', 5, 4), ('slope300', 5, 4)):
    print(f'## {col}\n\nall fills:\n'); print(tab(S, col, qa), '\n')
    print('inside the CORE:\n'); print(tab(C, col, qc), '\n')
