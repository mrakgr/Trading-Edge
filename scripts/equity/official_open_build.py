"""THE OFFICIAL OPEN — every stock's opening-cross print, every day (2026-12-06; user: "We need to use the actual cross from here
on out" — GF-86: Massive's daily-bar open is not the cross; and "We should use the cross price as the stand in for" the
indicative price in the breadth gauge, GF-91).

From the trades tape (data/bulk/trades/<date>.parquet): every print carrying condition 16 ("market center official open").
Kept per (ticker, date, exchange): the price, the size and the SIP time of the LARGEST such print (an exchange occasionally
reports more than one). The listing market's is the cross; for a stock, the row with the largest size across exchanges is
its listing market's (other venues report their own, small, official opens — e.g. a 5-share Nasdaq open on a NYSE name).
Out: data/equity/cross/official_open/<date>.parquet (per day, resumable) and data/equity/cross/official_open.parquet.
    cd research && python3 -u scripts/equity/official_open_build.py > logs/official_open_build.log 2>&1; echo exit $?
"""
import glob, os, sys, time
from multiprocessing import Pool
import pandas as pd, duckdb

T0 = time.time()
def log(*a): print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)
OUT = "data/equity/cross/official_open"


def day(src):
    d = os.path.basename(src)[:10]
    path = os.path.join(OUT, f"{d}.parquet")
    if os.path.exists(path): return d, -1
    con = duckdb.connect(); con.execute("SET memory_limit='1500MB'"); con.execute("SET threads=2")
    con.execute(f"""COPY (SELECT ticker, '{d}' AS date, exchange, arg_max(price, size) AS price, max(size) AS size,
                                 arg_max(sip_timestamp, size) AS sip_ns, count(*) AS prints
                          FROM read_parquet('{src}') WHERE list_contains(conditions, 16::UTINYINT) GROUP BY ticker, exchange)
                    TO '{path}.tmp' (FORMAT parquet)""")
    n = con.execute(f"SELECT count(*) FROM read_parquet('{path}.tmp')").fetchone()[0]
    con.close(); os.replace(path + ".tmp", path)
    return d, n


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    files = sorted(f for f in glob.glob("data/bulk/trades/*.parquet") if os.path.basename(f)[:10] >= "2016-01-01")
    log(f"{len(files):,} tape days")
    with Pool(4) as pl:
        for i, (d, n) in enumerate(pl.imap_unordered(day, files), 1):
            if i % 100 == 0 or i == len(files): log(f"  days {i:,}/{len(files):,}")
    A = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(os.path.join(OUT, "*.parquet")))], ignore_index=True)
    A.to_parquet("data/equity/cross/official_open.parquet")
    log(f"rows {len(A):,}, days {A.date.nunique():,}, tickers {A.ticker.nunique():,}")
    log("done")
