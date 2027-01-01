#!/usr/bin/env python3
r"""GH-62c — DawnFader's days after the open, by the PREMARKET DOLLAR VOLUME (2027-01-01, user: "does the dv60 feature matter that much here?
… For the intraday liquidity what we should really be looking at is the premarket dollar volume instead"). GH-62b's days (gaphv_dawn_floors.py:
DawnFader's one-position book, o2x = the open → 15:30 short, gross, no stop) with pm_dv = Σ vwap × volume of the day's 1 s bars 04:00–09:25
(knowable at the decision; the corrected corpus), against dv60 (the 60-session median close × volume before the day) and the $1 open.
    cd research && python3 scripts/equity/gaphv_dawn_pmdv.py > data/equity/gaphv/dawn_pmdv.md 2> logs/gaphv_dawn_pmdv.log"""
import os, sys, duckdb, numpy as np, pandas as pd
from multiprocessing import Pool
TAPE = 'data/intraday_1s_slim'
def job(args):
    d, tick = args
    f = f'{TAPE}/{d}.parquet'
    if not os.path.exists(f): return None
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    R = con.execute(f"""SELECT ticker, sum(vwap * volume) AS pm_dv FROM read_parquet('{f}') WHERE ticker IN (SELECT unnest(?))
                        AND volume > 0 AND vwap > 0 AND bucket >= 14400 AND bucket < 33900 GROUP BY ticker""", [tick]).df()
    con.close(); R['day1'] = d; return R
if __name__ == '__main__':
    src = open('scripts/equity/gaphv_dawn_floors.py').read(); exec(src[src.index('import duckdb'):src.index("G['lb'] =")])
    with Pool(2) as p: R = pd.concat([r for r in p.map(job, [(d, list(g.ticker)) for d, g in G.groupby('day1')]) if r is not None])
    G = G.merge(R, on=['ticker', 'day1'], how='left'); G['pm_dv'] = G.pm_dv.fillna(0)
    B = [0, 1e5, 2.5e5, 5e5, 1e6, 2e6, 5e6, 1e7, np.inf]
    lab = lambda a, b: f'[{a / 1e6:g}M, {b / 1e6:g}M)' if np.isfinite(b) else f'≥ {a / 1e6:g}M'
    print('# GH-62c DawnFader\'s days after the open, by the premarket dollar volume (04:00–09:25)\n')
    print('days · PF − 1 · mean · median of the open → 15:30 short (gross, no stop); dv60 = the 60-session median close × volume.\n')
    for title, S in (('The days DawnFader WON (0 losing legs before 07:00)', G[G.losers == 0]), ('Every DawnFader day', G)):
        S = S[S.ok_px]
        print(f'## {title}, open ≥ \\$1 ({len(S):,})\n\n| pm \\$ volume | all | dv60 ≥ \\$500k | dv60 < \\$500k |\n|---|---|---|---|')
        for a, b in zip(B[:-1], B[1:]):
            x = S[(S.pm_dv >= a) & (S.pm_dv < b)]
            print(f'| {lab(a, b)} | {cell(x.o2x)} | {cell(x[x.ok_dv].o2x)} | {cell(x[~x.ok_dv].o2x)} |')
        print(f'\nSpearman pm_dv ~ dv60 {S.pm_dv.corr(S.dv60, method="spearman"):+.2f}; pm_dv ~ o2x {S.pm_dv.corr(S.o2x, method="spearman"):+.3f}, dv60 ~ o2x {S.dv60.corr(S.o2x, method="spearman"):+.3f}\n')
    W = G[(G.losers == 0) & G.ok_px]
    print('## The winners, open ≥ \\$1: pm \\$ volume ≥ \\$1M, by year\n\n| year | pm \\$ ≥ 1M | pm \\$ < 1M |\n|---|---|---|')
    for y, g in W.groupby('yr'): print(f'| {y} | {cell(g[g.pm_dv >= 1e6].o2x)} | {cell(g[g.pm_dv < 1e6].o2x)} |')
