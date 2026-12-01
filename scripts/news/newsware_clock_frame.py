#!/usr/bin/env python3
r"""Lookahead or a slow market? (2026-12-01, the user's question.) For releases NewsWare received 10-180 s after Benzinga's
stamp: the tape's volume profile in BOTH frames by gap bin. A slow reaction to a release public at Benzinga's stamp
would sit at a fixed lag in the Benzinga frame; a release that went out at NewsWare's receipt peaks at 0 in the NewsWare
frame whatever the gap.
    cd research && python3 scripts/news/newsware_clock_frame.py > data/news/newsware/clock_frame.md
"""
import os, duckdb, numpy as np, pandas as pd
M = pd.read_parquet('data/news/newsware/matched.parquet')
M = M[M.nw_tickers.map(len) == 1].copy(); M['ticker'] = M.nw_tickers.map(lambda t: t[0])
et = M.recv_t.dt.tz_convert('America/New_York'); M['day'] = et.dt.strftime('%Y-%m-%d')
M['sec'] = et.dt.hour*3600 + et.dt.minute*60 + et.dt.second + et.dt.microsecond/1e6
M['gap'] = (M.recv_t - M.bz_t).dt.total_seconds()
M = M[(M.gap >= 10) & (M.gap < 180)]
M = M[((M.sec >= 4*3600+400) & (M.sec < 9.5*3600-120)) | ((M.sec >= 16*3600+400) & (M.sec < 20*3600-120))]
LO, HI = -300, 120
con = duckdb.connect(); con.execute("set memory_limit='3GB'")
P = []
for day, g in M.groupby('day'):
    f = f'data/intraday_1s_slim/{day}.parquet'
    if not os.path.exists(f): continue
    w = g[['nw_id','ticker','sec']].copy(); w['s0'] = np.floor(w.sec).astype(int); con.register('w', w)
    P.append(con.execute(f"select w.nw_id, b.bucket - w.s0 as off, b.vwap*b.volume as dv from read_parquet('{f}') b join w on b.ticker=w.ticker where b.bucket between w.s0+{LO} and w.s0+{HI}").df())
    con.unregister('w')
P = pd.concat(P); E = M.set_index('nw_id'); E = E.loc[E.index.intersection(P.nw_id.unique())]
grid = pd.DataFrame(0.0, index=E.index, columns=range(LO, HI+1))
for (i,o), v in P.groupby(['nw_id','off']).dv.sum().items(): grid.at[i,o] = v
keep = grid.sum(axis=1) > 20000; grid, E = grid[keep], E[keep]
share = grid.div(grid.sum(axis=1), axis=0)
rows = []
for lo, hi in ((10, 20), (20, 40), (40, 60), (60, 90), (90, 180)):
    m = (E.gap >= lo) & (E.gap < hi)
    if m.sum() < 8: continue
    S = share[m]
    nw = S.mean()                                       # NW frame: offset 0 = NW receipt
    gi = np.ceil(E.gap[m]).astype(int).values           # BZ frame: shift each row by its gap
    bz = pd.DataFrame([S.iloc[k].reindex(np.arange(-60, 61) - gi[k]).values for k in range(len(S))], columns=range(-60, 61)).mean()
    rows.append(dict(gap=f'{lo}-{hi} s', n=int(m.sum()), median_g=round(E.gap[m].median(), 1),
                     nw_peak_s=int(nw.loc[-60:60].idxmax()), nw_peak_pct=round(nw.loc[-60:60].max()*100, 2),
                     **{'nw [0,+3)/s %': round(nw.loc[0:2].mean()*100, 2), 'nw [−g,0)/s %': round(np.mean([S.iloc[k].loc[-gi[k]:-1].mean() for k in range(len(S))])*100, 3),
                        'baseline/s %': round(S.loc[:, -300:-181].mean(axis=1).mean()*100, 3)},
                     bz_peak_s=int(bz.idxmax()), bz_peak_pct=round(bz.max()*100, 2)))
print(pd.DataFrame(rows).to_markdown(index=False))
