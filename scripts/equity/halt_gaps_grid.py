#!/usr/bin/env python3
r"""HALT GAPS on the 30 s GRID (2026-12-29, user: "group the 1s bars into 30s ones on the grid and just count the gaps … are we not counting the halts of
5m? … you'd only need to look for gaps of 8 bars or longer, and then count their distances"). Per ticker per day, the 1 s bars 09:30–16:00 grouped
into 30 s slots on the grid (slot = (bucket − 09:30) // 30; 781 slots a day): n (traded seconds in the slot), the first and the last 1 s VWAP. A GAP =
a run of ≥ 8 EMPTY slots (≥ 4 min) between two traded slots (or to the close: no traded slot after). Per gap: its length in slots, the last VWAP
before (p0) and the first after (p1), and how the stock traded before it (the halt tests of long_halts.py, on slots):
  busy     traded seconds in the 20 slots (600 s) ending at the gap's first slot · burst  in the last 2 slots (60 s)
  chained  a previous gap of ≥ 8 empty slots ended within the 20 slots before, with ≥ 5 traded seconds since that reopen at ≥ 1 every 6 s (the grid: a halt in the slot right after the reopen slot — ZJYL 11:24:54 → 11:25:09 — sees 6 traded s in 30)
Only the gaps that pass a halt test (busy ≥ 60 OR burst ≥ 10 OR chained) are kept (all gaps: ~100,000 a day, mostly thin stocks' lulls).
Writes data/equity/halt_gaps/<d>.parquet (resumable) and data/equity/halt_gaps.parquet.
    cd research && python3 scripts/equity/halt_gaps_grid.py > logs/halt_gaps_grid.log 2>&1
"""
import os, time
from multiprocessing import Pool
import duckdb, pandas as pd
TAPE, DIR, OUT = 'data/intraday_1s_slim', 'data/equity/halt_gaps', 'data/equity/halt_gaps.parquet'
def job(d):
    out = f'{DIR}/{d}.parquet'
    if os.path.exists(out): return 0
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    con.execute(f"SET temp_directory='/tmp/claude-1000/s/224933045302/scratchpad/duckdb_tmp_{os.getpid()}'")
    R = con.execute(f"""
      WITH s AS (SELECT ticker, (bucket - 34200) // 30 AS k, count(*) AS n, arg_min(vwap, bucket) AS pf, arg_max(vwap, bucket) AS pl
                 FROM read_parquet('{TAPE}/{d}.parquet') WHERE volume > 0 AND vwap > 0 AND bucket >= 34200 AND bucket <= 57600 GROUP BY 1, 2),
           g AS (SELECT *, lead(k) OVER w AS k1, lead(pf) OVER w AS p1, k - lag(k) OVER w - 1 AS gap_before,
                        sum(n) OVER w AS cum FROM s WINDOW w AS (PARTITION BY ticker ORDER BY k)),
           a AS (SELECT *, sum(n) OVER r20 AS busy, sum(n) OVER r2 AS burst,
                        max(CASE WHEN gap_before >= 8 THEN k END) OVER r20 AS k_reopen,
                        max(CASE WHEN gap_before >= 8 THEN cum - n END) OVER r20 AS cum_before_reopen
                 FROM g WINDOW r20 AS (PARTITION BY ticker ORDER BY k RANGE BETWEEN 19 PRECEDING AND CURRENT ROW),
                               r2 AS (PARTITION BY ticker ORDER BY k RANGE BETWEEN 1 PRECEDING AND CURRENT ROW))
      SELECT ticker, k AS k0, k1, coalesce(k1, 781) - k - 1 AS gap, pl AS p0, p1, busy, burst,
             (k_reopen IS NOT NULL AND cum - cum_before_reopen >= 5 AND (cum - cum_before_reopen) * 6 >= (k - k_reopen) * 30) AS chained
      FROM a WHERE coalesce(k1, 781) - k - 1 >= 8
        AND (busy >= 60 OR burst >= 10 OR (k_reopen IS NOT NULL AND cum - cum_before_reopen >= 5 AND (cum - cum_before_reopen) * 6 >= (k - k_reopen) * 30))""").df()
    con.close(); R['d'] = d
    R.to_parquet(out + '.tmp', index=False); os.replace(out + '.tmp', out); return len(R)
if __name__ == '__main__':
    os.makedirs(DIR, exist_ok=True); t0 = time.time()
    days = sorted(f[:10] for f in os.listdir(TAPE) if f.endswith('.parquet'))
    n = 0
    with Pool(3) as p:
        for i, k in enumerate(p.imap_unordered(job, days, chunksize=4), 1):
            n += k
            if i % 200 == 0: print(f'{i}/{len(days)} days, {n:,} gaps, {time.time() - t0:.0f}s', flush=True)
    R = pd.concat([pd.read_parquet(f'{DIR}/{f}') for f in sorted(os.listdir(DIR)) if f.endswith('.parquet')], ignore_index=True)
    R.to_parquet(OUT, index=False); print(f'wrote {len(R):,} gaps, {time.time() - t0:.0f}s')
