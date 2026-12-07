"""GapFader GF-93 data — the v4 pool CUT ON THE INDICATIVE GAP (user 2026-12-06: after GF-88..90 the indicative depth is the
feature, so the pool must not stop at a −3 % PRE-OPEN gap: "we will do the rebuild cut on the indicative gap"). GF-87's
builder with a wider universe: a stock-day is in if its pre-open gap (GF-91's universe60/open cache) ≤ −3 % OR its
Massive daily-bar open gap ≤ −2 % (the daily open only CATCHES names whose cross may be deep — it is 0.67 pp from the cross
in breadth and |diff| p90 0.65 % per gap-down stock, so −2 % leaves a 1 pp margin); kept after the tape pass: the actual
cross gap ≤ −3 %. Out: data/equity/gapfader/v4b/pool.parquet. Everything else as GF-87's below.

GF-87 — the v4 pool, entered AT THE CROSS, with the exits scored from the cross (user 2026-12-06: "Would we be
better of sizing based on the 9:29:55 indicative price as a pure gap, or should we use the difference between the pre-open
price and the indicative price as our sizing feature ... Maybe we'd be better of raising the threshold to -5 or even -4% ...
Once we decide on that we'll recompute the exits based on the cross" — one pass for both: the existing pool stops at −5 %,
has outcomes only for the old −4 % LOO's fills, and scored its target / exit from Massive's daily-bar open, GF-86).

THE UNIVERSE (every listing until the tape names it): the stocks ≥ $1 with dv60_med ≥ $10M (GF-83's cache
universe60/days/<date>.parquet, its pre-open gap on 09:28:25..09:29:25 ≤ −2.5 % as a pre-filter), half-days out.
STAGE 1 — 1s bars (data/intraday_1s_slim): the PRE-OPEN VWAP on the v4 window 09:28:30..09:29:30 (else the last premarket
  vwap before 09:29:30), the premarket volume 04:00..09:29:30, the $5k VWAP from 10:00 (the fallback exit).
  Kept: gap_pre ≤ −3 % and rvol = pmvol / vol60_med < 0.05.
STAGE 2 — the trades tape (data/bulk/trades), one read per day of the kept tickers' prints 09:29..10:00:
  the CROSS = the official-open print (condition 16) with the largest size among the listing exchanges (Massive ids:
  NYSE 10, NYSE American 1, Nasdaq 12) — its exchange is the LISTING; then the lit fillable shares strictly above the target
  tgt = cross + ½ (pc_total − cross), from 09:30:01 (exchange ≠ 4, the GF-73 condition exclusions).
THE OUTCOME (GF-73's rule, the entry at the cross for every name — v4's limit at the indication + 1 % fills ~all, GF-85):
  hit = lit_above ≥ ceil($1,500 / cross) → y = tgt / cross − 1, else the $5k VWAP from 10:00 / cross − 1; minus 0.40c/sh.
Out: data/equity/gapfader/v4/pool.parquet (+ per-day caches bars/, tape/).
    cd research && python3 -u scripts/equity/gapfader_v4data2.py > logs/gapfader_v4data2.log 2>&1; echo exit $?
"""
import glob, os, sys, time, zoneinfo
from multiprocessing import Pool
import numpy as np, pandas as pd, duckdb

T0 = time.time()
def log(*a): print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)
OUT, TRADES = os.environ.get("GF_V4_OUT", "data/equity/gapfader/v4b"), "data/bulk/trades"
# GF-104b (user 2026-12-07: the LOO at 09:29:25 needs the list by ~09:29:00): the pre-open VWAP window and the premarket
# volume's end, in seconds since 00:00 ET (default GF-93's 09:28:30 .. 09:29:30)
PRE_FROM, PRE_TO = int(os.environ.get("GF_PRE_FROM", "34110")), int(os.environ.get("GF_PRE_TO", "34170"))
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
    U = A[(A.pre.between(-0.6, -0.03)) | (A.open_gap.between(-0.6, -0.02))][["ticker", "date", "open_gap"]].copy()
    a = pd.read_parquet("data/equity/gapfader/census.parquet", columns=["date", "early_close"])
    b = pd.read_parquet("data/equity/gapfader/forward/census.parquet", columns=["date", "early_close"])
    half = set(a[a.early_close].date) | set(b[b.early_close].date)
    U = U[~U.date.isin(half)]
    # dv60_med, vol60_med, pc_total (the ext pool's definitions; pandas rolling, never a DuckDB window quantile)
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
    X = con.execute(f"""SELECT ticker, bucket, vwap::DOUBLE v, volume::DOUBLE q FROM read_parquet('{p}')
        WHERE ticker IN (SELECT ticker FROM g) AND bucket >= 36000 AND bucket < 37800 AND volume > 0 ORDER BY ticker, bucket""").df()
    x5 = {}
    for t, q in X.groupby("ticker", sort=False):
        dv = (q.v * q.q).cumsum().values; j = min(int(np.searchsorted(dv, 5000.0)), len(q) - 1)
        x5[t] = dv[j] / q.q.values[: j + 1].sum()
    V["x5k"] = V.ticker.map(x5)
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
    lst = ", ".join(f"'{s}'" for s in sorted(g.ticker.unique()))     # an IN list DuckDB pushes into the file
    con.execute(f"""CREATE TEMP TABLE t AS SELECT ticker, sip_timestamp AS ts, price, size, exchange, conditions
        FROM read_parquet('{src}') WHERE ticker IN ({lst}) AND sip_timestamp >= {ns_at(d, 34140)} AND sip_timestamp < {ns_at(d, 36000)}""")
    con.execute(f"""COPY (
        WITH c AS (SELECT ticker, arg_max(price, size) AS cross_px, max(size) AS cross_sh, arg_max(exchange, size) AS cross_exch,
                          arg_max(ts, size) AS cross_ts
                   FROM t WHERE exchange IN (1, 10, 12) AND list_contains(conditions, 16::UTINYINT) GROUP BY ticker),
             k AS (SELECT c.*, c.cross_px + 0.5 * (g.pc_total - c.cross_px) AS tgt FROM c JOIN g USING (ticker))
        SELECT k.ticker, k.cross_px, k.cross_sh, k.cross_exch, k.cross_ts, k.tgt,
               coalesce(sum(t.size) FILTER (t.ts >= {ns_at(d, 34201)} AND t.exchange <> 4 AND t.size > 0 AND t.price > k.tgt
                        AND NOT list_has_any(coalesce(t.conditions, []::UTINYINT[]), {EXCL_FILL})), 0) AS lit_above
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
    U = universe(); log(f"universe rows (pre-open ≤ −3 % or the daily open ≤ −2 %, ≥ $1, dv60_med ≥ $10M, no half-days): {len(U):,} on {U.date.nunique():,} days")
    B = stage(bars_day, [(d, g) for d, g in U.groupby("date")], "bars")
    P = U.merge(B, on=["ticker", "date"], how="inner")
    P["pre"] = P.px_1m.fillna(P.px_last)
    P["gap_pre"] = P.pre / P.pc_total - 1
    P["rvol"] = P.pmvol / P.vol60_med
    P = P[((P.gap_pre.between(-0.6, -0.03)) | (P.open_gap.between(-0.6, -0.02))) & (P.rvol < 0.05)].copy()
    log(f"after the bars: (gap_pre ≤ −3 % or the daily open ≤ −2 %) and rvol < 0.05: {len(P):,}")
    T = stage(tape_day, [(d, g[["ticker", "pc_total"]]) for d, g in P.groupby("date")], "tape")
    n_before = len(P)
    P = P.merge(T, on=["ticker", "date"], how="inner")
    log(f"rows with no tape row (a reused tape cache lacks the names the new windows added, or no cross): {n_before - len(P):,} of {n_before:,}")
    P["listing"] = P.cross_exch.map(LISTING)
    S = np.ceil(1500.0 / P.cross_px)
    hit = P.lit_above >= S
    cost = 100 * 0.004 / P.cross_px
    P["hit"] = hit
    P["y"] = np.where(hit, 100 * (P.tgt / P.cross_px - 1), 100 * (P.x5k / P.cross_px - 1)) - cost
    P["gap_cross"] = P.cross_px / P.pc_total - 1
    P["diff"] = P.cross_px / P.pre - 1
    log(f"the cross gap ≤ −3 %: {(P.gap_cross <= -0.03).sum():,} (of which the pre-open gap > −3 %: {((P.gap_cross <= -0.03) & (P.gap_pre > -0.03)).sum():,})")
    P = P[P.gap_cross <= -0.03].copy()
    P.to_parquet(os.path.join(OUT, "pool.parquet"))
    log(f"pool {len(P):,} (with a cross print), by listing {P.listing.value_counts().to_dict()}; y finite {np.isfinite(P.y).sum():,}")
    log("done")
