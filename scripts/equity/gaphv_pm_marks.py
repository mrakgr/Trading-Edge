#!/usr/bin/env python3
r"""GH-55 build — the premarket PRICE at fixed marks for every GapFader HV event (2026-12-29, user: "What about the price an hour or two before
the open relative to it?"). Per event (ticker, d): p<hhmm> = the last 1 s VWAP before the mark (07:30, 08:30, 09:00, 09:25), its second, and
the shares traded in the hour before the mark (v<hhmm>; a stale price is visible as a mark with no volume). All before the decision.
    cd research && python3 scripts/equity/gaphv_pm_marks.py > logs/gaphv_pm_marks.log 2>&1
"""
import os, time
from multiprocessing import Pool
import duckdb, pandas as pd
TAPE = 'data/intraday_1s_slim'; OUT = 'data/equity/gaphv/pm_marks.parquet'
MARKS = {'0730': 27000, '0830': 30600, '0900': 32400, '0925': 33900}
def job(args):
    d, tick = args
    f = f'{TAPE}/{d}.parquet'
    if not os.path.exists(f): return None
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    cols = ', '.join(f"arg_max(CASE WHEN bucket < {s} THEN vwap END, CASE WHEN bucket < {s} THEN bucket END) AS p{m}, "
                     f"max(CASE WHEN bucket < {s} THEN bucket END) AS t{m}, "
                     f"sum(CASE WHEN bucket < {s} AND bucket >= {s - 3600} THEN volume END) AS v{m}" for m, s in MARKS.items())
    R = con.execute(f"SELECT ticker, {cols} FROM read_parquet('{f}') WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0 "
                    f"AND bucket >= 14400 AND bucket < 34200 GROUP BY ticker", [tick]).df()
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
