"""GapFader GF-106 data — v4's EXIT grid (user 2026-12-08: "The 1/2 gap target was based on the old system, and we should
backtest whether we should keep it on the new one or whether removing or loosening it might do better").

v4's trip is v1's: bought at the cross, a resting sell at the TARGET = cross + f (pc_total − cross) with f = ½, the 10:00
TIME STOP exits the rest at the $5k VWAP from 10:00 (GF-87's outcome, `gapfader_v4data2.py`). This scores the same rows
over a grid of f and of time stops, with GF-87's fill rules unchanged:
  TARGET f  f ∈ {0.25, 0.375, 0.5, 0.625, 0.75, 0.875, 1.0, 1.25}: FILLED at the first print by which the lit fillable
            shares strictly above the target (from 09:30:01, exchange ≠ 4, the GF-73 condition exclusions) add up to
            ceil($1,500 / cross) — the time of that print is kept (tape, 09:30:01..12:00 ET).
  STOP T    the $5k VWAP from T on the 1s bars, T ∈ {10:00, 10:15, 10:30, 11:00, 11:30, 12:00, 13:00, 14:00, 15:00, 15:50}.
A trip (f, T): the target filled before T ? the target : the $5k VWAP from T; f = none: the stop alone. (Targets are only
scored to 12:00: a stop past 12:00 is paired with "none" only.)
ROWS: GF-104b's LOO-timing pool (v4c) on Nasdaq with rvol < 0.02, a finite y and a pre-open price (GF-94's filter; the
stocks-only join is the evaluation's) — 49,648 rows on 2,497 days.
Out: data/equity/gapfader/v4exits/{bars,tape}/<date>.parquet (per-day caches: a rerun resumes) and exits.parquet.
    cd research && python3 -u scripts/equity/gapfader_v4_exits_data.py > logs/gapfader_v4_exits_data.log 2>&1; echo exit $?
"""
import os, time, zoneinfo
from multiprocessing import Pool
import numpy as np, pandas as pd, duckdb

T0 = time.time()
def log(*a): print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)
OUT, TRADES = "data/equity/gapfader/v4exits", "data/bulk/trades"
NY = zoneinfo.ZoneInfo("America/New_York")
EXCL_FILL = "[2, 7, 10, 13, 20, 21, 22, 29, 32, 52, 53, 8, 15, 19]::UTINYINT[]"
FRACS = [0.25, 0.375, 0.5, 0.625, 0.75, 0.875, 1.0, 1.25]
STOPS = {"1000": 36000, "1015": 36900, "1030": 37800, "1100": 39600, "1130": 41400, "1200": 43200,
         "1300": 46800, "1400": 50400, "1500": 54000, "1550": 57000}
TAPE_FROM, TAPE_TO = 34201, 43200           # 09:30:01 .. 12:00


def ns_at(d, sec):
    y, m, dd = map(int, d.split("-"))
    return int(pd.Timestamp(year=y, month=m, day=dd, tz=NY).value) + sec * 1_000_000_000


def bars_day(job):
    d, g = job
    path = os.path.join(OUT, "bars", f"{d}.parquet")
    if os.path.exists(path): return d, -1
    p = f"data/intraday_1s_slim/{d}.parquet"
    if not os.path.exists(p): return d, 0
    con = duckdb.connect(); con.execute("SET memory_limit='1500MB'"); con.execute("SET threads=2")
    con.register("g", g[["ticker"]])
    cmd = con.execute(f"""SELECT ticker, bucket, vwap::DOUBLE v, volume::DOUBLE q FROM read_parquet('{p}')
        WHERE ticker IN (SELECT ticker FROM g) AND bucket >= 36000 AND bucket < 57600 AND volume > 0 ORDER BY ticker, bucket""")
    X = cmd.df(); con.close()
    rows = []
    for t, q in X.groupby("ticker", sort=False):
        b, v, n = q.bucket.values, q.v.values, q.q.values
        r = {"ticker": t}
        for k, s in STOPS.items():           # the $5k VWAP from s: the bars from s until $5k traded (else all that is left)
            i = int(np.searchsorted(b, s))
            if i >= len(b): r[f"x_{k}"] = np.nan; continue
            dv = np.cumsum(v[i:] * n[i:]); j = min(int(np.searchsorted(dv, 5000.0)), len(dv) - 1)
            r[f"x_{k}"] = dv[j] / n[i: i + j + 1].sum()
        rows.append(r)
    V = pd.DataFrame(rows, columns=["ticker"] + [f"x_{k}" for k in STOPS])
    V.to_parquet(path + ".tmp"); os.replace(path + ".tmp", path)
    return d, len(V)


def tape_day(job):
    d, g = job
    path = os.path.join(OUT, "tape", f"{d}.parquet")
    if os.path.exists(path): return d, -1
    src = os.path.join(TRADES, d + ".parquet")
    if not os.path.exists(src): return d, 0
    con = duckdb.connect(); con.execute("SET memory_limit='1500MB'"); con.execute("SET threads=2")
    lst = ", ".join(f"'{s}'" for s in sorted(g.ticker.unique()))     # an IN list DuckDB pushes into the file
    cmd = con.execute(f"""SELECT ticker, sip_timestamp AS ts, price, size FROM read_parquet('{src}')
        WHERE ticker IN ({lst}) AND sip_timestamp >= {ns_at(d, TAPE_FROM)} AND sip_timestamp < {ns_at(d, TAPE_TO)}
          AND exchange <> 4 AND size > 0 AND NOT list_has_any(coalesce(conditions, []::UTINYINT[]), {EXCL_FILL})
        ORDER BY ticker, ts""")
    X = cmd.df(); con.close()
    by = {t: q for t, q in X.groupby("ticker", sort=False)}
    rows = []
    for r in g.itertuples(index=False):
        q = by.get(r.ticker); need = np.ceil(1500.0 / r.cross_px); o = {"ticker": r.ticker}
        for f in FRACS:
            tgt = r.cross_px + f * (r.pc_total - r.cross_px); o[f"tgt_{f}"] = tgt
            if q is None: o[f"hit_{f}"] = np.nan; continue
            m = q.price.values > tgt
            cum = np.cumsum(q["size"].values[m]); j = int(np.searchsorted(cum, need))
            o[f"hit_{f}"] = (q.ts.values[m][j] - ns_at(d, 0)) / 1e9 if j < len(cum) else np.nan   # seconds of the day, ET
        rows.append(o)
    pd.DataFrame(rows).to_parquet(path + ".tmp"); os.replace(path + ".tmp", path)
    return d, len(rows)


def stage(fn, jobs, name):
    os.makedirs(os.path.join(OUT, name), exist_ok=True)
    with Pool(4) as pl:
        for i, (d, n) in enumerate(pl.imap_unordered(fn, jobs), 1):
            if i % 100 == 0 or i == len(jobs): log(f"  {name} {i:,}/{len(jobs):,}")
    return pd.concat([pd.read_parquet(os.path.join(OUT, name, f"{d}.parquet")).assign(date=d) for d, _ in jobs
                      if os.path.exists(os.path.join(OUT, name, f"{d}.parquet"))], ignore_index=True)


if __name__ == "__main__":
    P = pd.read_parquet("data/equity/gapfader/v4c/pool.parquet")
    P = P[(P.listing == "XNAS") & (P.rvol < 0.02) & np.isfinite(P.y) & P.gap_pre.notna()].copy()
    log(f"rows {len(P):,} on {P.date.nunique():,} days")
    B = stage(bars_day, [(d, g) for d, g in P.groupby("date")], "bars")
    T = stage(tape_day, [(d, g[["ticker", "cross_px", "pc_total"]]) for d, g in P.groupby("date")], "tape")
    P = P.merge(B, on=["ticker", "date"], how="left").merge(T, on=["ticker", "date"], how="left")
    # parity with GF-87's outcome: f = ½ by 10:00 against the pool's hit, the 10:00 exit against its x5k
    h = P["hit_0.5"]
    log(f"parity: hit(½, < 10:00) agrees with the pool's on {((h < 36000) == P.hit).mean():.2%} of the rows; "
        f"x_1000 vs x5k |rel diff| median {np.nanmedian(np.abs(P.x_1000 / P.x5k - 1)):.2e}, p99 {np.nanquantile(np.abs(P.x_1000 / P.x5k - 1), 0.99):.2e}")
    P.to_parquet(os.path.join(OUT, "exits.parquet"))
    log(f"exits.parquet {len(P):,} rows; done")
