#!/usr/bin/env python3
r"""§49av — the FlushFader PREMARKET candidates (2026-12-25, user: "taking the FlushFader system rules and applying them the stocks that are active in the premarket").
The v2 candidate build with NO 09:45 floors (data/news/ah_spikers/cand_nofloor/mr_candidate_1s_v2, 13.5M ticker-days) cut to the ticker-days whose PREMARKET
(04:00–09:30) dollar volume on the 1 s bars is ≥ \$100k. Not a lookahead: FlushFader's own entry gate needs ≥ \$100k over the trailing 60 tradeable seconds
(dv60), so a day below \$100k for the whole premarket can never trade before 09:30 — the cut removes only days with no possible premarket entry.
    cd research && python3 scripts/equity/flushfader_pm_candidates.py > logs/flushfader_pm_candidates.log 2>&1   → data/equity/flushfader/pm_candidates.parquet"""
import glob, os, time
from multiprocessing import Pool
import duckdb, pandas as pd
TAPE = 'data/intraday_1s_slim'
def day(f):
    d = os.path.basename(f)[:10]; con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    return con.execute(f"""SELECT ticker, DATE '{d}' AS date, sum(vwap * volume) AS pm_dv FROM read_parquet('{f}') WHERE volume > 0 AND vwap > 0
                           AND bucket >= 14400 AND bucket < 34200 GROUP BY ticker HAVING sum(vwap * volume) >= 1e5""").df()
if __name__ == '__main__':
    t0 = time.time()
    with Pool(4) as p: P = pd.concat(p.map(day, sorted(glob.glob(f'{TAPE}/*.parquet')), chunksize=8), ignore_index=True)
    print(f'{len(P):,} ticker-days with a premarket ≥ $100k, {time.time() - t0:.0f}s', flush=True)
    con = duckdb.connect(); con.execute("SET memory_limit='6GB'"); con.register('p', P)
    C = con.execute("""SELECT c.* FROM read_parquet('data/news/ah_spikers/cand_nofloor/mr_candidate_1s_v2/*/*.parquet', hive_partitioning = true) c
                       JOIN p ON p.ticker = c.ticker AND p.date = c.date""").df()
    C.to_parquet('data/equity/flushfader/pm_candidates.parquet', index=False)
    print(f'wrote {len(C):,} candidates on {C.date.nunique():,} days, {time.time() - t0:.0f}s')
