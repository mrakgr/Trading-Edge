#!/usr/bin/env python3
r"""§49u note — BUSTED trades on the spikers' D+1 (correction 8 = an original later cancelled; §49m note): per (ticker, D+1) the count and price range, from the bulk trades.
    cd research && python3 scripts/news/ah_spikers_busts.py > logs/news_ah_spikers_busts.log 2>&1   → data/news/ah_spikers/busts.parquet"""
import os, sys
from multiprocessing import Pool
import duckdb, pandas as pd
sys.argv = ['x']
exec(open('scripts/news/ah_spikers_stops.py').read().split("if len(sys.argv) > 1 and sys.argv[1] == 'build':")[0])
def d(args):
    d1, tk = args
    f = f'data/bulk/trades/{d1}.parquet'
    if not os.path.exists(f): f = f'/mnt/d/trading-edge-bulk/trades/{d1}.parquet'
    if not os.path.exists(f): return []
    con = duckdb.connect(); con.execute("SET memory_limit='1500MB'"); con.execute("SET threads=2")
    return con.execute(f"SELECT ticker, '{d1}' AS day1, count(*) AS n_bust, min(price) AS lo, max(price) AS hi FROM '{f}' WHERE ticker IN (SELECT unnest(?)) AND correction = 8 GROUP BY ticker",
                       [tk]).df().to_dict('records')
if __name__ == '__main__':
    A = book(); res = []
    with Pool(2) as p:
        for r in p.imap_unordered(d, [(k, list(g.ticker)) for k, g in A.groupby('day1')], chunksize=8): res.extend(r)
    P = pd.DataFrame(res, columns=['ticker', 'day1', 'n_bust', 'lo', 'hi']); P.to_parquet('data/news/ah_spikers/busts.parquet', index=False)
    print(f'{len(A):,} days scanned; {len(P):,} with busted trades; ≥ 100 busted: {(P.n_bust >= 100).sum()}'); print(P.sort_values('n_bust', ascending=False).head(15).to_string(index=False))
