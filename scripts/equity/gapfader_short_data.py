"""GapFader GF-107 data — the GAP-UP SHORT pool: v4 turned around (user 2026-12-20: "see if shorting large gaps upwards works
as a mean reversion strategy ... go over all the features that GapFaderV4 has on the long side and invert them").

v4's pool builder (gapfader_v4data2.py, GF-93 / GF-104b's LOO timing) with every price test mirrored:
THE UNIVERSE: GF-83's universe60/open rows (stocks ≥ $1, dv60_med ≥ $10M), a stock-day in if its pre-open gap ≥ +3 % OR its
  Massive daily-bar open gap ≥ +2 % (the cheap net), half-days out.
STAGE 1 — 1s bars: the pre-open VWAP on the LOO window 09:28:00..09:29:00 (else the last premarket vwap before 09:29:00),
  premarket volume 04:00..09:29:00, and the $5k VWAP from 10:00 / 10:15 / 11:00 / 12:00 / 15:50 (the exits). Kept: (gap_pre ≥ +3 %
  or the daily open ≥ +2 %) and rvol = pmvol / vol60_med < 0.25 (v4 trades rvol < 0.02; the wider pool lets the bands be tested).
STAGE 2 — the tape 09:29..10:00: the CROSS (cond 16, the largest print on the listing exchanges, as v4); the lit shares
  strictly BELOW each cover target tgt_f = cross − f (cross − pc_total), f = ½ and 1 (v4 live uses 1: the gap filled), from
  09:30:01 with GF-73's exclusions; the highest lit print 09:30:01..10:00 (the adverse excursion).
THE OUTCOME (a short sold at the cross): hit_f = lit_below_f ≥ ceil($1,500 / cross) → y_f = 1 − tgt_f / cross, else
  1 − x5k(10:00) / cross; in %, minus 0.40 c/sh. y_none_HHMM = 1 − x5k(HHMM) / cross − cost (no target, that stop).
Out: data/equity/gapfader/v4s/pool.parquet (+ per-day caches bars/, tape/).
    cd research && python3 -u scripts/equity/gapfader_short_data.py > logs/gapfader_short_data.log 2>&1; echo exit $?
"""
import os, time, zoneinfo
from multiprocessing import Pool
import numpy as np, pandas as pd, duckdb

T0 = time.time()
def log(*a): print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)
OUT, TRADES = os.environ.get("GF_SHORT_OUT", "data/equity/gapfader/v4s"), "data/bulk/trades"
PRE_FROM, PRE_TO = 34080, 34140                      # 09:28:00 .. 09:29:00 (the LOO timing, GF-104b)
STOPS = {"1000": 36000, "1015": 36900, "1100": 39600, "1200": 43200, "1550": 57000}
NY = zoneinfo.ZoneInfo("America/New_York")
EXCL_FILL = "[2, 7, 10, 13, 20, 21, 22, 29, 32, 52, 53, 8, 15, 19]::UTINYINT[]"
LISTING = {12: "XNAS", 10: "XNYS", 1: "XASE"}


def ns_at(d, sec):
    y, m, dd = map(int, d.split("-"))
    return int(pd.Timestamp(year=y, month=m, day=dd, tz=NY).value) + sec * 1_000_000_000


def universe():
    A = duckdb.sql("""SELECT ticker, date, pre, pc_total AS pc_cache FROM 'data/equity/gapfader/universe60/open/*.parquet'""").df()
    Dp = duckdb.sql("SELECT ticker, strftime(date, '%Y-%m-%d') AS date, open FROM 'data/v2/daily_prices.parquet' WHERE date >= DATE '2016-08-01'").df()
    A = A.merge(Dp, on=["ticker", "date"], how="left")
    A["open_gap"] = A.open / A.pc_cache - 1
    U = A[(A.pre.between(0.03, 5.0)) | (A.open_gap.between(0.02, 5.0))][["ticker", "date", "open_gap"]].copy()
    a = pd.read_parquet("data/equity/gapfader/census.parquet", columns=["date", "early_close"])
    b = pd.read_parquet("data/equity/gapfader/forward/census.parquet", columns=["date", "early_close"])
    half = set(a[a.early_close].date) | set(b[b.early_close].date)
    U = U[~U.date.isin(half)]
    con = duckdb.connect(); con.execute("SET memory_limit='4GB'")
    con.register("tk", pd.DataFrame({"t": sorted(U.ticker.unique())}))
    D = con.execute("""SELECT ticker, date, close, volume, n, cum_div FROM 'data/v2/daily_adjusted.parquet'
                       WHERE ticker IN (SELECT t FROM tk) AND date >= DATE '2016-01-01' ORDER BY ticker, date""").df()
    D["date"] = pd.to_datetime(D.date)
    D["episode"] = D.groupby("ticker").date.diff().dt.days.gt(45).groupby(D.ticker).cumsum()
    D["dvx"] = D.volume * D.close; D["vn"] = D.volume / D.n
    g = D.groupby(["ticker", "episode"])
    D["dv60_med"] = g.dvx.transform(lambda s: s.shift(1).rolling(60, min_periods=1).median())
    D["vol60_med"] = g.vn.transform(lambda s: s.shift(1).rolling(60, min_periods=1).median()) * D.n
    g0 = D.groupby("ticker")
    D["pc_total"] = g0.close.shift(1) * g0.n.shift(1) / D.n + ((g0.cum_div.shift(1) - D.cum_div) / D.n).fillna(0)
    D["date"] = D.date.dt.strftime("%Y-%m-%d")
    return U.merge(D[["ticker", "date", "dv60_med", "vol60_med", "pc_total"]], on=["ticker", "date"], how="inner")


def bars_day(job):
    d, g = job
    path = os.path.join(OUT, "bars", f"{d}.parquet")
    if os.path.exists(path): return d, -1
    p = f"data/intraday_1s_slim/{d}.parquet"
    if not os.path.exists(p): return d, 0
    con = duckdb.connect(); con.execute("SET memory_limit='1500MB'"); con.execute("SET threads=2")
    con.register("g", g[["ticker"]])
    V = con.execute(f"""SELECT s.ticker,
            coalesce(sum(s.volume) FILTER (s.bucket >= 14400 AND s.bucket < {PRE_TO}), 0) AS pmvol,
            sum(s.vwap * s.volume) FILTER (s.bucket >= {PRE_FROM} AND s.bucket < {PRE_TO})
              / nullif(sum(s.volume) FILTER (s.bucket >= {PRE_FROM} AND s.bucket < {PRE_TO}), 0) AS px_1m,
            arg_max(s.vwap::DOUBLE, s.bucket) FILTER (s.bucket >= 14400 AND s.bucket < {PRE_TO}) AS px_last
        FROM read_parquet('{p}') s WHERE s.ticker IN (SELECT ticker FROM g) AND s.volume > 0 GROUP BY s.ticker""").df()
    for k, sec in STOPS.items():
        X = con.execute(f"""SELECT ticker, bucket, vwap::DOUBLE v, volume::DOUBLE q FROM read_parquet('{p}')
            WHERE ticker IN (SELECT ticker FROM g) AND bucket >= {sec} AND bucket < {min(sec + 1800, 57600)} AND volume > 0
            ORDER BY ticker, bucket""").df()
        x5 = {}
        for t, q in X.groupby("ticker", sort=False):
            dv = (q.v * q.q).cumsum().values; j = min(int(np.searchsorted(dv, 5000.0)), len(q) - 1)
            x5[t] = dv[j] / q.q.values[: j + 1].sum()
        V[f"x5k_{k}"] = V.ticker.map(x5)
    V.to_parquet(path + ".tmp"); os.replace(path + ".tmp", path)
    return d, len(V)


def tape_day(job):
    d, g = job
    path = os.path.join(OUT, "tape", f"{d}.parquet")
    if os.path.exists(path): return d, -1
    src = os.path.join(TRADES, d + ".parquet")
    if not os.path.exists(src): return d, 0
    con = duckdb.connect(); con.execute("SET memory_limit='1500MB'"); con.execute("SET threads=2")
    con.register("g", g[["ticker", "pc_total"]])
    lst = ", ".join(f"'{s}'" for s in sorted(g.ticker.unique()))
    con.execute(f"""CREATE TEMP TABLE t AS SELECT ticker, sip_timestamp AS ts, price, size, exchange, conditions
        FROM read_parquet('{src}') WHERE ticker IN ({lst}) AND sip_timestamp >= {ns_at(d, 34140)} AND sip_timestamp < {ns_at(d, 36000)}""")
    lit = f"t.ts >= {ns_at(d, 34201)} AND t.exchange <> 4 AND t.size > 0 AND NOT list_has_any(coalesce(t.conditions, []::UTINYINT[]), {EXCL_FILL})"
    con.execute(f"""COPY (
        WITH c AS (SELECT ticker, arg_max(price, size) AS cross_px, max(size) AS cross_sh, arg_max(exchange, size) AS cross_exch,
                          arg_max(ts, size) AS cross_ts
                   FROM t WHERE exchange IN (1, 10, 12) AND list_contains(conditions, 16::UTINYINT) GROUP BY ticker),
             k AS (SELECT c.*, c.cross_px - 0.5 * (c.cross_px - g.pc_total) AS tgt_h, g.pc_total AS tgt_1 FROM c JOIN g USING (ticker))
        SELECT k.ticker, k.cross_px, k.cross_sh, k.cross_exch, k.cross_ts, k.tgt_h, k.tgt_1,
               coalesce(sum(t.size) FILTER ({lit} AND t.price < k.tgt_h), 0) AS lit_below_h,
               coalesce(sum(t.size) FILTER ({lit} AND t.price < k.tgt_1), 0) AS lit_below_1,
               max(t.price) FILTER ({lit}) AS hi_1000
        FROM k LEFT JOIN t USING (ticker) GROUP BY ALL) TO '{path}.tmp' (FORMAT parquet)""")
    n = con.execute(f"SELECT count(*) FROM read_parquet('{path}.tmp')").fetchone()[0]
    con.close(); os.replace(path + ".tmp", path)
    return d, n


def stage(fn, jobs, name):
    os.makedirs(os.path.join(OUT, name), exist_ok=True)
    with Pool(4) as pl:
        for i, (d, n) in enumerate(pl.imap_unordered(fn, jobs), 1):
            if i % 100 == 0 or i == len(jobs): log(f"  {name} {i:,}/{len(jobs):,}")
    return pd.concat([pd.read_parquet(os.path.join(OUT, name, f"{d}.parquet")).assign(date=d) for d, _ in jobs
                      if os.path.exists(os.path.join(OUT, name, f"{d}.parquet"))], ignore_index=True)


if __name__ == "__main__":
    U = universe()
    if os.environ.get("GF_FROM"): U = U[U.date >= os.environ["GF_FROM"]]     # a test run on the last days
    log(f"universe rows (pre-open ≥ +3 % or the daily open ≥ +2 %, ≥ $1, dv60_med ≥ $10M, no half-days): {len(U):,} on {U.date.nunique():,} days")
    B = stage(bars_day, [(d, g) for d, g in U.groupby("date")], "bars")
    P = U.merge(B, on=["ticker", "date"], how="inner")
    P["pre"] = P.px_1m.fillna(P.px_last)
    P["gap_pre"] = P.pre / P.pc_total - 1
    P["rvol"] = P.pmvol / P.vol60_med
    P = P[((P.gap_pre.between(0.03, 5.0)) | (P.open_gap.between(0.02, 5.0))) & (P.rvol < 0.25)].copy()
    log(f"after the bars: (gap_pre ≥ +3 % or the daily open ≥ +2 %) and rvol < 0.25: {len(P):,}")
    T = stage(tape_day, [(d, g[["ticker", "pc_total"]]) for d, g in P.groupby("date")], "tape")
    n_before = len(P)
    P = P.merge(T, on=["ticker", "date"], how="inner")
    log(f"rows with no tape row (no cross print): {n_before - len(P):,} of {n_before:,}")
    P["listing"] = P.cross_exch.map(LISTING)
    S = np.ceil(1500.0 / P.cross_px)
    cost = 100 * 0.004 / P.cross_px
    for f in ("h", "1"):
        hit = P[f"lit_below_{f}"] >= S
        P[f"hit_{f}"] = hit
        P[f"y_{f}"] = np.where(hit, 100 * (1 - P[f"tgt_{f}"] / P.cross_px), 100 * (1 - P.x5k_1000 / P.cross_px)) - cost
    for k in STOPS:
        P[f"y_none_{k}"] = 100 * (1 - P[f"x5k_{k}"] / P.cross_px) - cost
    P["y"] = P.y_1                                    # v4 live: the target at the previous close, the 10:00 stop
    P["gap_cross"] = P.cross_px / P.pc_total - 1
    P["diff"] = P.cross_px / P.pre - 1
    P["mae"] = P.hi_1000 / P.cross_px - 1
    log(f"the cross gap ≥ +3 %: {(P.gap_cross >= 0.03).sum():,} (of which the pre-open gap < +3 %: {((P.gap_cross >= 0.03) & (P.gap_pre < 0.03)).sum():,})")
    P = P[P.gap_cross >= 0.03].copy()
    P.to_parquet(os.path.join(OUT, "pool.parquet"))
    log(f"pool {len(P):,}, by listing {P.listing.value_counts().to_dict()}; y finite {np.isfinite(P.y).sum():,}")
    log("done")
