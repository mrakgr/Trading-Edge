#!/usr/bin/env python3
r"""GF-107j (2026-12-21, user: "let's spend $7 to get this data") — Nasdaq NOII (Databento XNAS.ITCH `imbalance`) for the
gap-up short's names: the v4s pool's Nasdaq rows with the cross gap ≥ +5 %, 2018-05-01 on, 09:25:00 … 09:30:30 ET
(DST-exact). One request per day (8 threads: ~20 s a request); per-day parquet in data/equity/gapfader/noii_up/<date>.parquet (resumable: a day
with a file is skipped). The cost was quoted beforehand (metadata.get_cost: ≈ $7.2).
    cd research && python3 -u scripts/equity/gapfader_short_noii_download.py > logs/gapfader_short_noii.log 2>&1
"""
import os, sys, time
from zoneinfo import ZoneInfo
import pandas as pd, databento as db

OUT = "data/equity/gapfader/noii_up"; os.makedirs(OUT, exist_ok=True)
key = dict(l.strip().split("=", 1) for l in open(os.path.expanduser("~/.config/databento/credentials")) if "=" in l)["KEY"]
c = db.Historical(key)
P = pd.read_parquet("data/equity/gapfader/v4s/pool.parquet", columns=["ticker", "date", "listing", "gap_cross"])
P = P[(P.listing == "XNAS") & (P.date >= "2018-05-01") & (P.gap_cross >= 0.05)]
ET = ZoneInfo("America/New_York")
days = sorted(P.date.unique()); t0 = time.time()
todo = [d for d in days if not os.path.exists(f"{OUT}/{d}.parquet")]
print(f"{len(P):,} name-days on {len(days):,} days; to do {len(todo):,}", flush=True)
import concurrent.futures as cf, threading
lock = threading.Lock(); done = [0, 0]


def one(d):
    f = f"{OUT}/{d}.parquet"
    syms = sorted(P[P.date == d].ticker.unique())
    s = pd.Timestamp(f"{d} 09:25:00", tz=ET).tz_convert("UTC"); e = pd.Timestamp(f"{d} 09:30:30", tz=ET).tz_convert("UTC")
    for att in range(5):
        try:
            df = db.Historical(key).timeseries.get_range(dataset="XNAS.ITCH", schema="imbalance", symbols=syms, start=s, end=e,
                                                       stype_in="raw_symbol").to_df(map_symbols=True).reset_index()
            break
        except Exception as ex:
            print(f"{d} attempt {att + 1}: {type(ex).__name__}: {str(ex)[:200]}", flush=True); time.sleep(5 * (att + 1))
    else:
        print(f"{d} FAILED", flush=True); return
    df.to_parquet(f + ".tmp", index=False); os.replace(f + ".tmp", f)
    with lock:
        done[0] += 1; done[1] += len(df)
        if done[0] % 50 == 0 or done[0] == len(todo):
            print(f"[{time.time() - t0:7.0f}s] {done[0]}/{len(todo)} (last {d}); rows {done[1]:,}", flush=True)


with cf.ThreadPoolExecutor(int(os.environ.get("NOII_WORKERS", "8"))) as ex:
    list(ex.map(one, todo))
print("done", flush=True)
