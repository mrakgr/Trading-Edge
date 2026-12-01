#!/usr/bin/env python3
r"""Whose clock is right — Benzinga `created` or NewsWare `receivedTime`? The 1s tape decides (2026-11-30).

For the matched releases (newsware_vs_benzinga.py → data/news/newsware/matched.parquet) that name ONE US ticker and fall
in extended hours (04:00-09:30, 16:00-20:00 ET: the reaction is not buried in regular-hours flow), the dollar volume of
each second from −180 s to +120 s around NewsWare's receipt, from `data/intraday_1s_slim/<D>.parquet` (bucket = seconds
since 00:00 ET). Split by the gap g = NewsWare received − Benzinga created:
  if Benzinga's stamp is the true release, the volume spike sits at −g (before NewsWare's receipt);
  if NewsWare's receipt is the release, it sits at 0..+2 s and the window [−g, 0) is quiet.
Also, per event, the onset = the first second from −180 s with ≥ 3 × the pre-window's mean dollar volume per second
and ≥ \$2k: its offset from each stamp.

    cd research && python3 scripts/news/newsware_tape_check.py > data/news/newsware/tape_check.md 2> logs/news_newsware_tape_check.log
"""
import os
import duckdb, numpy as np, pandas as pd

M = pd.read_parquet('data/news/newsware/matched.parquet')
M = M[M.nw_tickers.map(len) == 1].copy()
M['ticker'] = M.nw_tickers.map(lambda t: t[0])
M['et'] = M.recv_t.dt.tz_convert('America/New_York')
M['day'] = M.et.dt.strftime('%Y-%m-%d')
M['sec'] = M.et.dt.hour * 3600 + M.et.dt.minute * 60 + M.et.dt.second + M.et.dt.microsecond / 1e6
M['gap'] = (M.recv_t - M.bz_t).dt.total_seconds()
M = M[((M.sec >= 4 * 3600 + 180) & (M.sec < 9.5 * 3600 - 120)) | ((M.sec >= 16 * 3600 + 180) & (M.sec < 20 * 3600 - 120))]
LO, HI = -180, 120
con = duckdb.connect(); con.execute("set memory_limit='4GB'")
prof = []
for day, g in M.groupby('day'):
    f = f'data/intraday_1s_slim/{day}.parquet'
    if not os.path.exists(f): continue
    w = g[['nw_id', 'ticker', 'sec']].copy(); w['s0'] = np.floor(w.sec).astype(int)
    con.register('w', w)
    b = con.execute(f"""select w.nw_id, b.bucket - w.s0 as off, b.vwap * b.volume as dv
                        from read_parquet('{f}') b join w on b.ticker = w.ticker
                        where b.bucket between w.s0 + {LO} and w.s0 + {HI}""").df()
    con.unregister('w')
    prof.append(b)
P = pd.concat(prof)
E = M.set_index('nw_id')
ids = P.nw_id.unique(); E = E.loc[E.index.intersection(ids)]
grid = pd.DataFrame(0.0, index=E.index, columns=range(LO, HI + 1))
for (i, o), v in P.groupby(['nw_id', 'off']).dv.sum().items(): grid.at[i, o] = v
tot = grid.sum(axis=1); keep = tot > 20000
grid, E = grid[keep], E[keep]
share = grid.div(grid.sum(axis=1), axis=0)

print('# Whose clock is right? Benzinga `created` vs NewsWare `receivedTime` on the 1s tape\n')
print(f'{len(E):,} matched single-ticker releases in extended hours traded in the window (≥ \\$20k total). '
      'Offsets in seconds from NewsWare\'s receipt (0 = the second it arrived); g = NewsWare received − Benzinga created.\n')
bins = [(-0.5, 2, 'g < 2 s (the stamps agree)'), (2, 10, 'g 2-10 s'), (10, 30, 'g 10-30 s'), (30, 1e9, 'g ≥ 30 s')]
rows = []
for lo, hi, lab in bins:
    m = (E.gap >= lo) & (E.gap < hi)
    if m.sum() < 5: continue
    s = share[m].mean()
    gm = E.gap[m].median()
    pre = s.loc[LO:-61].mean()
    def win(a, b): return s.loc[a:b].sum() * 100
    rows.append(dict(gap=lab, n=int(m.sum()), median_g=round(gm, 1),
                     **{'vol share/s before (−180…−61), %': round(pre * 100, 3),
                        'in [−g, 0) /s, %': round(s.loc[int(-np.ceil(gm)):-1].mean() * 100, 3) if gm >= 1 else np.nan,
                        '[0, +2] /s, %': round(s.loc[0:2].mean() * 100, 3), '[+3, +10] /s, %': round(s.loc[3:10].mean() * 100, 3),
                        'peak second': int(s.loc[-60:60].idxmax())}))
print(pd.DataFrame(rows).to_markdown(index=False), '\n')

# per-event onset
pre_rate = grid.loc[:, LO:-61].mean(axis=1)
on = []
for i in grid.index:
    r = grid.loc[i, -60:HI]; thr = max(3 * pre_rate[i], 2000.0)
    hit = r[r >= thr]
    on.append(hit.index[0] if len(hit) else np.nan)
E = E.assign(onset=on)
E['onset_vs_bz'] = E.onset + E.gap          # seconds after Benzinga's stamp
print('## The first second of heavy trading (≥ 3× the pre-window rate and ≥ \\$2k), per release\n')
rows = []
for lo, hi, lab in bins:
    m = (E.gap >= lo) & (E.gap < hi) & E.onset.notna()
    if m.sum() < 5: continue
    o = E.onset[m]; ob = E.onset_vs_bz[m]
    rows.append(dict(gap=lab, n=int(m.sum()), **{'onset − NW receipt p25/p50/p75': f'{o.quantile(.25):.0f} / {o.median():.0f} / {o.quantile(.75):.0f}',
                     'onset − BZ stamp p25/p50/p75': f'{ob.quantile(.25):.0f} / {ob.median():.0f} / {ob.quantile(.75):.0f}',
                     'onset BEFORE NW receipt': f'{100 * (o < 0).mean():.0f}%',
                     'onset in [BZ stamp, NW receipt)': f'{100 * ((ob >= 0) & (o < 0)).mean():.0f}%'}))
print(pd.DataFrame(rows).to_markdown(index=False), '\n')
print('By wire (g ≥ 10 s):', E[E.gap >= 10].wire.value_counts().to_dict(), '\n')
E[['wire', 'ticker', 'headline', 'gap', 'onset', 'onset_vs_bz']].to_parquet('data/news/newsware/tape_check.parquet')
