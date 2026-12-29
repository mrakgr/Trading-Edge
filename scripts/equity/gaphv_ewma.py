#!/usr/bin/env python3
r"""GH-54 build — D's (the previous session's) volume-weighted EWMA for every GapFader HV event (2026-12-29, user: "During research on DawnFader
we've discovered that it's not really the distance from close to the current price that matters, but the distance from the afterhours price to
the current one. So, we should calculate the EWMA used to derive that price like in DawnFader and try using that as a feature in GapFader HV
variants. Right now I don't think we are checking whether the open is 50% or 100% up from either the afterhours price or the previous open").

Per event (ticker, d1) with D = the previous trading day (the previous 1 s tape file):
  ewma   DawnFader's anchor (dawnfader_results.md §49ax): Σ w·v·p / Σ w·v over D's 1 s bars 09:30–20:00, w = 2^(−(20:00 − t) / 30 min)
  open0  D's first regular-hours 1 s VWAP (09:30–09:31; the proxy for D's open) · close0 D's last 1 s VWAP before 16:00
  ah_hi  D's after-hours high (16:00–20:00 1 s VWAP max) · ah_dv its $ volume · ah_last the last after-hours 1 s VWAP
  n0, n1 the causal split scale (daily_adjusted) on D and d1: a split between them makes every D price incomparable → split = True
All of it is known before 04:00 on d1.
    cd research && python3 scripts/equity/gaphv_ewma.py > logs/gaphv_ewma.log 2>&1
"""
import os, sys, time
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
TAPE = 'data/intraday_1s_slim'; HL = 1800.0
OUT = 'data/equity/gaphv/ewma.parquet'
DAYS = sorted(f[:10] for f in os.listdir(TAPE) if f.endswith('.parquet'))
PRV = {d1: d0 for d0, d1 in zip(DAYS, DAYS[1:])}

def job(args):
    d1, tick = args
    d0 = PRV.get(d1)
    if d0 is None: return None
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    R = con.execute(f"""SELECT ticker,
          sum(CASE WHEN bucket >= 34200 THEN power(2.0, -(72000 - bucket) / {HL}) * volume * vwap END) /
          sum(CASE WHEN bucket >= 34200 THEN power(2.0, -(72000 - bucket) / {HL}) * volume END) AS ewma,
          arg_min(CASE WHEN bucket >= 34200 AND bucket < 34260 THEN vwap END, CASE WHEN bucket >= 34200 AND bucket < 34260 THEN bucket END) AS open0,
          arg_max(CASE WHEN bucket < 57600 AND bucket >= 34200 THEN vwap END, CASE WHEN bucket < 57600 AND bucket >= 34200 THEN bucket END) AS close0,
          max(CASE WHEN bucket >= 57600 THEN vwap END) AS ah_hi,
          sum(CASE WHEN bucket >= 57600 THEN vwap * volume END) AS ah_dv,
          arg_max(CASE WHEN bucket >= 57600 THEN vwap END, CASE WHEN bucket >= 57600 THEN bucket END) AS ah_last
        FROM read_parquet('{TAPE}/{d0}.parquet') WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0 AND bucket >= 34200 AND bucket < 72000
        GROUP BY ticker""", [tick]).df()
    N = con.execute(f"""SELECT ticker, CAST(date AS VARCHAR) AS d, n FROM 'data/v2/daily_adjusted.parquet'
                        WHERE ticker IN (SELECT unnest(?)) AND CAST(date AS VARCHAR) IN ('{d0}', '{d1}')""", [tick]).df()
    con.close()
    n0 = N[N.d == d0].drop_duplicates('ticker').set_index('ticker').n; n1 = N[N.d == d1].drop_duplicates('ticker').set_index('ticker').n
    R['n0'] = R.ticker.map(n0); R['n1'] = R.ticker.map(n1)
    R['split'] = R.n0.notna() & R.n1.notna() & (R.n0 != R.n1)
    R['d'] = d1; R['d0'] = d0
    return R

if __name__ == '__main__':
    t0 = time.time()
    E = pd.read_parquet('data/equity/gaphv/events.parquet', columns=['ticker', 'd'])
    E['d'] = pd.to_datetime(E.d).dt.strftime('%Y-%m-%d')
    jobs = [(d, list(g.ticker)) for d, g in E.groupby('d')]
    res = []
    with Pool(6) as p:
        for i, r in enumerate(p.imap_unordered(job, jobs, chunksize=8)):
            if r is not None and len(r): res.append(r)
            if i % 500 == 0: print(f'{i}/{len(jobs)} {time.time() - t0:.0f}s', flush=True)
    R = pd.concat(res, ignore_index=True); R['d'] = pd.to_datetime(R.d).dt.date
    R.to_parquet(OUT, index=False); print(f'wrote {len(R):,} of {len(E):,} events, splits {int(R.split.sum())}, {time.time() - t0:.0f}s')
