#!/usr/bin/env python3
r"""§49i — the PREMARKET TAPE ACTIVITY of the worst trades (2026-12-24, user: "what is the average number of traded seconds between 4-9:30 ET for the worst 1% and
the rest"). The real ≥ +50 % book's D+1: the traded seconds (1 s bars with volume) and the $ in 04:00–09:30 (19,800 s), and in 08:30–09:30, by the 04:00 short's
result (held to the close). ⚠ The window overlaps the trade (entry 04:00): a description of the losers, not yet a gate.
    cd research && python3 scripts/news/ah_spikers_pmsecs.py > data/news/ah_spikers/pmsecs.md 2> logs/news_ah_spikers_pmsecs.log"""
import os, sys
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
sys.argv = ['x']
exec(open('scripts/news/ah_spikers_stops.py').read().split("print('# §49b")[0])
def d(args):
    d1, G = args
    f = f'data/intraday_1s_slim/{d1}.parquet'
    if not os.path.exists(f): return []
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    return con.execute(f"""SELECT ticker, count(*) AS secs, sum(vwap * volume) AS dv, count(*) FILTER (WHERE bucket >= 30600) AS secs_last,
            sum(vwap * volume) FILTER (WHERE bucket >= 30600) AS dv_last FROM '{f}' WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0
            AND bucket >= 14400 AND bucket < 34200 GROUP BY ticker""", [list(G.ticker)]).df().assign(day1=d1).to_dict('records')
if __name__ == '__main__':
    res = []
    with Pool(3) as p:
        for r in p.imap_unordered(d, [(k, g) for k, g in A.groupby('day1')], chunksize=8): res.extend(r)
    B = A.merge(pd.DataFrame(res), on=['ticker', 'day1'], how='left').fillna({'secs': 0, 'dv': 0, 'secs_last': 0, 'dv_last': 0})
    B.to_parquet('data/news/ah_spikers/pmsecs.parquet', columns=None, index=False) if False else B[['ticker', 'day', 'secs', 'dv', 'secs_last', 'dv_last']].to_parquet('data/news/ah_spikers/pmsecs.parquet', index=False)
    q = B.y0.rank(pct=True)
    G = [('worst 1 %', q <= 0.01), ('worst 1–5 %', (q > 0.01) & (q <= 0.05)), ('worst 5–25 %', (q > 0.05) & (q <= 0.25)), ('the rest (best 75 %)', q > 0.25),
         ('ALL but the worst 1 %', q > 0.01)]
    print(f'# §49i Premarket tape activity (D+1 04:00–09:30) by the 04:00 short\'s result ({len(B):,} real ≥ +50 % spikes)\n')
    print('traded seconds = 1 s bars with volume, of 19,800 (04:00–09:30) and of 3,600 (08:30–09:30)\n')
    print('| trades | n | result: mean | traded secs 04:00–09:30: mean · median · share | $ 04:00–09:30: median | traded secs 08:30–09:30: mean · median | $ 08:30–09:30: median |\n|---|---|---|---|---|---|---|')
    for lab, m in G:
        x = B[m]
        print(f'| {lab} | {m.sum():,} | {x.y0.mean():+.1f} % | {x.secs.mean():,.0f} · {x.secs.median():,.0f} · {x.secs.mean() / 19800:.0%} | ${x.dv.median()/1e6:.2f}M | '
              f'{x.secs_last.mean():,.0f} · {x.secs_last.median():,.0f} | ${x.dv_last.median()/1e6:.2f}M |')
    print('\n## The 04:00 short by the premarket\'s traded seconds (quintiles) — the share of the worst 1 % in each\n')
    B['qs'] = pd.qcut(B.secs, 5, labels=['Q1 (least)', 'Q2', 'Q3', 'Q4', 'Q5 (most)'])
    print('| traded secs 04:00–09:30 | range | n | mean | PF | of the worst 1 % |\n|---|---|---|---|---|---|')
    w1 = q <= 0.01
    for k, g in B.groupby('qs', observed=True):
        print(f'| {k} | {g.secs.min():,.0f}–{g.secs.max():,.0f} | {len(g):,} | {g.y0.mean():+.2f} % | {pf(g.y0):.2f} | {w1[g.index].sum()} of {w1.sum()} |')
