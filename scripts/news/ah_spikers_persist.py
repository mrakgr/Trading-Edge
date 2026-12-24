#!/usr/bin/env python3
r"""§49c — how long each §49 spike TRADED at its level after hours (the spike = the MAX 1 s VWAP, so one bad print counts: ORCL 2026-12-03 "+67 %").
For every §49 event (the report's universe: CS / ADRC, no split, ≥ $50k and ≥ 60 traded seconds after hours): the traded seconds and the $ at ≥ +30 %
and at ≥ +50 % over D's close, 16:00–20:00. A REAL spike (user 2026-12-24: "re-run them on the real spikes") = ≥ 60 s and ≥ $50k at the band's floor
(+50 % for the ≥ +50 % spikes, +30 % for +30–50 %): `real` in data/news/ah_spikers/persist.parquet.
    cd research && python3 scripts/news/ah_spikers_persist.py > logs/news_ah_persist.log 2>&1"""
import os, duckdb, numpy as np, pandas as pd
from multiprocessing import Pool
def day(args):
    d, G = args
    f = f'data/intraday_1s_slim/{d}.parquet'
    if not os.path.exists(f): return []
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2"); con.register('g', G[['ticker', 'close']])
    return con.execute(f"""SELECT b.ticker, count(*) FILTER (WHERE b.vwap >= 1.3 * g.close) AS s30, coalesce(sum(b.vwap * b.volume) FILTER (WHERE b.vwap >= 1.3 * g.close), 0) AS dv30,
            count(*) FILTER (WHERE b.vwap >= 1.5 * g.close) AS s50, coalesce(sum(b.vwap * b.volume) FILTER (WHERE b.vwap >= 1.5 * g.close), 0) AS dv50
        FROM '{f}' b JOIN g ON g.ticker = b.ticker WHERE b.bucket >= 57600 AND b.bucket < 72000 AND b.volume > 0 AND b.vwap > 0 GROUP BY b.ticker""").df().assign(day=d).to_dict('records')
if __name__ == '__main__':
    A = pd.read_parquet('data/news/ah_spikers/events.parquet').drop_duplicates(['ticker', 'day'])
    A = A[A.type.isin(['CS', 'ADRC']) & ~A.split & (A.ah_dv >= 50e3) & (A.ah_secs >= 60) & A.close1.notna()]
    res = []
    with Pool(4) as p:
        for r in p.imap_unordered(day, [(k, g) for k, g in A.groupby('day')], chunksize=8): res.extend(r)
    P = A[['ticker', 'day', 'ah_ret']].merge(pd.DataFrame(res), on=['ticker', 'day'], how='left').fillna({'s30': 0, 'dv30': 0, 's50': 0, 'dv50': 0})
    hi = P.ah_ret >= 0.5
    P['real'] = np.where(hi, (P.s50 >= 60) & (P.dv50 >= 5e4), (P.s30 >= 60) & (P.dv30 >= 5e4))
    P.drop(columns='ah_ret').to_parquet('data/news/ah_spikers/persist.parquet', index=False)
    print(f'{len(P):,} events; real: ≥ +50 % {P.real[hi].sum():,} of {hi.sum():,}, +30–50 % {P.real[~hi].sum():,} of {(~hi).sum():,}')
