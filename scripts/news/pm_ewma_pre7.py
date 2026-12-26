#!/usr/bin/env python3
r"""§49az — what each 07:00–09:30 setup's stock did BEFORE 07:00 (2026-12-26, user: "Is the distance not grading these properly because a lot of the setups in this
group include runaways that start before 7 ET and just keep going? What if looked at moves that were quiet before 7 ET and only had their first setups past 7 ET?").
Per (ticker, D+1) with a setup 07:00–09:30 at the +10 % gate in pm_ewma_legs.parquet, from the 1 s tape 04:00–07:00: $ volume, traded seconds, the 07:00 price
(the last 1 s VWAP before 07:00) and the high before 07:00.
    cd research && python3 scripts/news/pm_ewma_pre7.py > logs/news_pm_ewma_pre7.log 2>&1   → data/news/ah_spikers/pm_ewma_pre7.parquet"""
import time
from multiprocessing import Pool
import duckdb, pandas as pd
TAPE = 'data/intraday_1s_slim'
def f(args):
    d1, tk = args; con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    r = con.execute(f"""SELECT ticker, '{d1}' AS day1, sum(vwap * volume) AS dv7, count(*) AS secs7, arg_max(vwap, bucket) AS px7, max(vwap) AS hi7
                        FROM read_parquet('{TAPE}/{d1}.parquet') WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0 AND bucket >= 14400 AND bucket < 25200
                        GROUP BY ticker""", [tk]).df(); con.close(); return r
if __name__ == '__main__':
    t0 = time.time(); L = pd.read_parquet('data/news/ah_spikers/pm_ewma_legs.parquet')
    K = L[(L.p_dec >= 1.1 * L.ewma) & (L.t_in >= 25200) & (L.t_in < 34200)][['ticker', 'day1']].drop_duplicates()
    with Pool(4) as p: R = pd.concat(p.map(f, [(d, list(g.ticker)) for d, g in K.groupby('day1')]), ignore_index=True)
    R = K.merge(R, on=['ticker', 'day1'], how='left'); R['dv7'] = R.dv7.fillna(0); R['secs7'] = R.secs7.fillna(0)
    R.to_parquet('data/news/ah_spikers/pm_ewma_pre7.parquet', index=False); print(f'{len(R):,} ticker-days, {time.time() - t0:.0f}s')
