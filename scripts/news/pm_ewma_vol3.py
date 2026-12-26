#!/usr/bin/env python3
r"""§49bd — the last 3 minutes' VOLUME against the 30 / 60-minute median (2026-12-26, user: "I'd like to compare the volume in the past 3m from the 30-60m median
and see if that makes a difference"). Per setup of pm_ewma_h20_legs.parquet (the 20-min-high setups, session highs included), at the decision second t (the
entry second − 1), from the 1 s tape since 04:00:
  v3      = the shares traded in (t − 180, t]
  med30   = the median of the 3-min block volumes over the previous 30 min: blocks (t − 180(k+1), t − 180k], k = 1 … 10 (an empty block counts as 0)
  med60   = the same over 60 min, k = 1 … 20
  r30 / r60 = ln((v3 + 1) / (med + 1))   (> 0 = the last 3 min busier than usual)
    cd research && python3 scripts/news/pm_ewma_vol3.py > logs/news_pm_ewma_vol3.log 2>&1   → data/news/ah_spikers/pm_ewma_vol3.parquet"""
import time
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
TAPE = 'data/intraday_1s_slim'
def f(args):
    d1, G = args; con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    B = con.execute(f"SELECT ticker, bucket, volume FROM read_parquet('{TAPE}/{d1}.parquet') WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND bucket >= 14400 "
                    "AND bucket < 43200 ORDER BY ticker, bucket", [list(G.ticker.unique())]).df(); con.close()
    out = []
    for t, g in G.groupby('ticker'):
        b = B[B.ticker == t]; sec = b.bucket.to_numpy(); cv = np.concatenate([[0.0], np.cumsum(b.volume.to_numpy(float))])
        V = lambda x: cv[np.searchsorted(sec, x, side='right')]                     # the volume traded at or before second x
        for r in g.itertuples():
            ts = r.t_in - 1; ends = ts - 180 * np.arange(0, 21); v = V(ends[:-1]) - V(ends[1:])   # blocks k = 0 … 19
            v3 = v[0]; m30, m60 = np.median(v[1:11]), np.median(v[1:21])
            out.append((r.Index, v3, m30, m60))
    return out
if __name__ == '__main__':
    t0 = time.time(); L = pd.read_parquet('data/news/ah_spikers/pm_ewma_h20_legs.parquet')
    with Pool(4) as p: R = [x for part in p.map(f, [(d, g) for d, g in L[['ticker', 'day1', 't_in']].groupby('day1')]) for x in part]
    R = pd.DataFrame(R, columns=['i', 'v3', 'med30', 'med60']).set_index('i').sort_index()
    R['r30'] = np.log((R.v3 + 1) / (R.med30 + 1)); R['r60'] = np.log((R.v3 + 1) / (R.med60 + 1))
    R.to_parquet('data/news/ah_spikers/pm_ewma_vol3.parquet'); print(f'{len(R):,} setups, {time.time() - t0:.0f}s'); print(R.describe().round(2).to_string())
