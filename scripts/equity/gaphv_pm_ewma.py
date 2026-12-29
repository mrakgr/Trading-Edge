#!/usr/bin/env python3
r"""GH-56 build — PREMARKET EWMAs for every GapFader HV event (2026-12-29, user: "Let's try using an EWMA with a 2h half-life instead starting
from 4 ET. We can also try 2.5h, 3h, 1h and 1.5h."). Per event (ticker, d): ew<h> = Σ w·v·p / Σ w·v over d's 1 s bars 04:00 … 09:29:25 (the
U0930 decision, GH-48's LOO), w = 2^(−(09:29:25 − t) / half-life), half-life h = 1, 1.5, 2, 2.5, 3 h (DawnFader's volume-weighted form, §49ax).
Also p_dec = the last 1 s VWAP before 09:29:25 (the LOO's reference price) and pm_dv = the premarket $ volume.
    cd research && python3 scripts/equity/gaphv_pm_ewma.py > logs/gaphv_pm_ewma.log 2>&1
"""
import os, time
from multiprocessing import Pool
import duckdb, pandas as pd
TAPE = 'data/intraday_1s_slim'; OUT = 'data/equity/gaphv/pm_ewma.parquet'
T = 33565; HLS = {'1h': 3600, '1h5': 5400, '2h': 7200, '2h5': 9000, '3h': 10800}
def job(args):
    d, tick = args
    f = f'{TAPE}/{d}.parquet'
    if not os.path.exists(f): return None
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    cols = ', '.join(f"sum(power(2.0, -({T} - bucket) / {h}.0) * volume * vwap) / sum(power(2.0, -({T} - bucket) / {h}.0) * volume) AS ew{k}" for k, h in HLS.items())
    R = con.execute(f"SELECT ticker, {cols}, arg_max(vwap, bucket) AS p_dec, sum(vwap * volume) AS pm_dv FROM read_parquet('{f}') "
                    f"WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0 AND bucket >= 14400 AND bucket < {T} GROUP BY ticker", [tick]).df()
    con.close(); R['d'] = d; return R
if __name__ == '__main__':
    t0 = time.time()
    E = pd.read_parquet('data/equity/gaphv/events.parquet', columns=['ticker', 'd']); E['d'] = pd.to_datetime(E.d).dt.strftime('%Y-%m-%d')
    res = []
    with Pool(6) as p:
        for i, r in enumerate(p.imap_unordered(job, [(d, list(g.ticker)) for d, g in E.groupby('d')], chunksize=8)):
            if r is not None and len(r): res.append(r)
            if i % 500 == 0: print(f'{i} {time.time() - t0:.0f}s', flush=True)
    R = pd.concat(res, ignore_index=True); R['d'] = pd.to_datetime(R.d).dt.date
    R.to_parquet(OUT, index=False); print(f'wrote {len(R):,} of {len(E):,}, {time.time() - t0:.0f}s')
