#!/usr/bin/env python3
r"""THE CROSS PRINTS (2026-12-24, user: "let's look at the actual cross prints. It seems that we run into this issue so often. We really need to make a
dataset of the cross prints for all the ticker days … a script to build the cross print parquets from the trades data").

Per trading day, every ticker's LISTING market's official opening and closing prints, from the trades tape (data/bulk/trades/<date>.parquet):
  the listing market by the TAPE (every exchange prints its own "market center official open" marker, cond 16 — Nasdaq and NYSE Arca for nearly
  every ticker, so the marker alone doesn't say which is the listing): tape A → NYSE (Massive exchange 10), tape C → Nasdaq (12), tape B → NYSE
  American (1) when it prints the marker, else Cboe (19, 23), else NYSE Arca (11)
  open_px, open_ts     the listing market's cond 16 (official open) print — the OPEN for any fill / entry at the open (feedback: never the daily-bar open)
  open_sh              its size (the marker restates the cross)
  open17_px, open17_sh the listing market's cond 17 (market center opening trade) print, when there is one — the auction's executed shares
  close_px, close_ts, close_sh, close19_px, close19_sh   the same for the close: cond 15 (official close) and cond 19 (closing trade)
  listing_exch, tape   the exchange used and the tape
Writes data/equity/cross_prints/<date>.parquet, one file a day; resumable (days already written are skipped).
    cd research && python3 -u scripts/equity/build_cross_prints.py [--from 2016-08-08] [--to 2099-01-01] [--workers 4] > logs/build_cross_prints.log 2>&1"""
import argparse, os, sys, time
from multiprocessing import Pool
import duckdb, pandas as pd
SRC, OUT = 'data/bulk/trades', 'data/equity/cross_prints'
def day(d):
    out = f'{OUT}/{d}.parquet'
    if os.path.exists(out): return d, -1, 0.0
    t0 = time.time()
    con = duckdb.connect(); con.execute("SET memory_limit='1500MB'"); con.execute("SET threads=2"); con.execute("SET preserve_insertion_order=false")
    # 2027-01-01 (user: "Just filter the trades down to the cross prints and then order them after that"): step 1, one plain filtered scan of the
    # day's trades into a SMALL table (the official / opening / closing prints of every exchange, tens of thousands of rows); step 2, the
    # listing market and the earliest prints on that table alone
    con.execute(f"""
    CREATE TEMP TABLE m AS
      SELECT ticker, exchange, tape, price, size, sip_timestamp AS ts,
             list_contains(conditions, 16::UTINYINT) AS c16, list_contains(conditions, 17::UTINYINT) AS c17,
             list_contains(conditions, 15::UTINYINT) AS c15, list_contains(conditions, 19::UTINYINT) AS c19
      FROM read_parquet('{SRC}/{d}.parquet') WHERE list_has_any(conditions, [15, 16, 17, 19]::UTINYINT[])
        -- 2027-01-01: never a cancel record (correction 10) or a corrected copy (12), as the 1 s corpus; on 30 sample days (the bust
        -- days among them) the output is identical either way — the official prints come first — so the days built before stand
        AND correction NOT IN (10, 12)""")
    q = """
    WITH tp AS (SELECT ticker, mode(tape) AS tape FROM m GROUP BY ticker),
    b16 AS (SELECT ticker, list(DISTINCT exchange) AS ex FROM m WHERE c16 GROUP BY ticker),
    lx AS (SELECT tp.ticker, tp.tape,
             CASE tp.tape WHEN 1 THEN 10 WHEN 3 THEN 12
                          ELSE CASE WHEN list_contains(b16.ex, 1) THEN 1 WHEN list_contains(b16.ex, 19) THEN 19 WHEN list_contains(b16.ex, 23) THEN 23 ELSE 11 END END AS listing_exch
           FROM tp LEFT JOIN b16 USING (ticker))
    SELECT lx.ticker, lx.tape, lx.listing_exch,
           arg_min(m.price, m.ts) FILTER (WHERE m.c16) AS open_px, min(m.ts) FILTER (WHERE m.c16) AS open_ts, arg_min(m.size, m.ts) FILTER (WHERE m.c16) AS open_sh,
           arg_min(m.price, m.ts) FILTER (WHERE m.c17) AS open17_px, arg_min(m.size, m.ts) FILTER (WHERE m.c17) AS open17_sh,
           -- the FIRST official-close print (NYSE / Arca repeat it at 16:10, 18:30 and 19:00 / 20:00 at the same price)
           arg_min(m.price, m.ts) FILTER (WHERE m.c15) AS close_px, min(m.ts) FILTER (WHERE m.c15) AS close_ts, arg_min(m.size, m.ts) FILTER (WHERE m.c15) AS close_sh,
           arg_min(m.price, m.ts) FILTER (WHERE m.c19) AS close19_px, arg_min(m.size, m.ts) FILTER (WHERE m.c19) AS close19_sh
    FROM lx JOIN m ON m.ticker = lx.ticker AND m.exchange = lx.listing_exch
    GROUP BY lx.ticker, lx.tape, lx.listing_exch"""
    R = con.execute(q).df(); R.insert(1, 'date', d)
    R.to_parquet(out + '.tmp', index=False); os.replace(out + '.tmp', out)
    return d, len(R), time.time() - t0
if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--from', dest='lo', default='2016-08-08'); ap.add_argument('--to', dest='hi', default='2099-01-01')
    ap.add_argument('--workers', type=int, default=4); a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    days = sorted(f[:10] for f in os.listdir(SRC) if f.endswith('.parquet') and a.lo <= f[:10] <= a.hi)
    t0 = time.time(); n = 0
    with Pool(a.workers) as p:
        for i, (d, k, s) in enumerate(p.imap_unordered(day, days), 1):
            n += max(k, 0)
            if i % 100 == 0 or i == len(days): print(f'{i}/{len(days)} days, {n:,} rows, {time.time() - t0:.0f}s (last {d}: {k} rows {s:.1f}s)', flush=True)
