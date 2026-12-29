#!/usr/bin/env python3
r"""LONG HALTS (2026-12-29, user: "We should check if trading stocks with high 60d dollar volume makes these long gap halts less likely. A 1,000% move
against us is much less scary if we can stop out at 20-30%"). Every regular-hours SILENCE of ≥ 30 min that looks like a HALT, not a thin stock that
stopped trading, for every ticker on every day of the 1 s corpus — the bar before it is one of:
  ACTIVE   ≥ 60 traded seconds in the 600 s before
  BURST    ≥ 10 traded seconds in the 60 s before (PRPO 2020-07-30: quiet, then a burst and a news halt at 10:15:22; +288 % at the 12:45 reopen)
  CHAINED  within 600 s of a previous silence ≥ 270 s, with ≥ 5 traded seconds since that reopen at ≥ 1 every 3 s (ZJYL 2023-12-18 reopened 11:24:54
           and halted again 15 s later, +360 %). The first version (ACTIVE only) missed every chained and burst halt; a looser chain rule (any
           previous gap) flagged ~9,000 a day — a real reopen trades densely, a thin stock waking up prints once.
Columns: ticker, d, t0 (the last bar before), t1 (the first bar after; NaN: no print until the close), p0, p1, busy (traded s in the 600 s before),
burst (in the 60 s before), chained. Writes data/equity/long_halts.parquet; resumable per day (data/equity/long_halts/<d>.parquet).
    cd research && python3 scripts/equity/long_halts.py > logs/long_halts.log 2>&1
"""
import os, sys, time
from multiprocessing import Pool
import duckdb, pandas as pd
TAPE, DIR, OUT = 'data/intraday_1s_slim', 'data/equity/long_halts', 'data/equity/long_halts.parquet'
def job(d):
    out = f'{DIR}/{d}.parquet'
    if os.path.exists(out): return 0
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    con.execute(f"SET temp_directory='/tmp/claude-1000/s/224933045302/scratchpad/duckdb_tmp_{os.getpid()}'")   # one spill dir per process
    R = con.execute(f"""WITH b AS (SELECT ticker, bucket, vwap FROM read_parquet('{TAPE}/{d}.parquet') WHERE volume > 0 AND vwap > 0 AND bucket >= 34200 AND bucket <= 57600),
                             g AS (SELECT ticker, bucket, vwap, bucket - lag(bucket) OVER (PARTITION BY ticker ORDER BY bucket) AS gap_before,
                                          row_number() OVER (PARTITION BY ticker ORDER BY bucket) AS rn FROM b),
                             l AS (SELECT ticker, bucket, vwap, rn, lead(bucket) OVER w AS nb, lead(vwap) OVER w AS nv,
                                          count(*) OVER r AS busy,
                                          count(*) OVER r60 AS burst,
                                          max(CASE WHEN gap_before >= 270 THEN bucket END) OVER r AS reopened,
                                          max(CASE WHEN gap_before >= 270 THEN rn END) OVER r AS rn_reopen
                                   FROM g WINDOW w AS (PARTITION BY ticker ORDER BY bucket),
                                                 r AS (PARTITION BY ticker ORDER BY bucket RANGE BETWEEN 600 PRECEDING AND CURRENT ROW),
                                                 r60 AS (PARTITION BY ticker ORDER BY bucket RANGE BETWEEN 60 PRECEDING AND CURRENT ROW)),
                             c AS (SELECT *, reopened IS NOT NULL AND rn - rn_reopen + 1 >= 5
                                             AND (rn - rn_reopen + 1) * 3 >= bucket - reopened + 1 AS chained FROM l)
                        SELECT ticker, bucket AS t0, nb AS t1, vwap AS p0, nv AS p1, busy, burst, chained FROM c
                        WHERE (busy >= 60 OR burst >= 10 OR chained) AND bucket <= 57600 - 1800 AND coalesce(nb, 57601) - bucket >= 1800""").df()
    con.close(); R['d'] = d
    R.to_parquet(out + '.tmp', index=False); os.replace(out + '.tmp', out); return len(R)
if __name__ == '__main__':
    os.makedirs(DIR, exist_ok=True); t0 = time.time()
    days = sorted(f[:10] for f in os.listdir(TAPE) if f.endswith('.parquet'))
    n = 0
    with Pool(3) as p:
        for i, k in enumerate(p.imap_unordered(job, days, chunksize=4), 1):
            n += k
            if i % 200 == 0: print(f'{i}/{len(days)} days, {n:,} events, {time.time() - t0:.0f}s', flush=True)
    R = pd.concat([pd.read_parquet(f'{DIR}/{f}') for f in sorted(os.listdir(DIR)) if f.endswith('.parquet')], ignore_index=True)
    R.to_parquet(OUT, index=False); print(f'wrote {len(R):,} long silences, {time.time() - t0:.0f}s')
