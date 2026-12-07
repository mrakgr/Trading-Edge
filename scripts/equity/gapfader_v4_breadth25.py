r"""GF-104b — the breadth flag at 09:29:25 (user 2026-12-07: v4 back to an LOO decided at 09:29:25, the model refit on the
earlier timing). GF-95/96's stocks-only share (dv60_med ≥ \$10M, close(D−1) ≥ \$1 — GF-83's universe60/open rows; a stock on
the day; at or below the previous close with GF-96's 1e-6 tolerance), measured on each stock's LAST 1s BAR BEFORE 09:29:25
(GF-92's pre_late was before 09:29:55). Out: universe60/late25/<date>.parquet, universe60/gauges_v4_loo_cs.parquet
(column share_pre_late, the name the fit reads).
    cd research && python3 -u scripts/equity/gapfader_v4_breadth25.py > logs/gapfader_v4_breadth25.log 2>&1; echo exit $?
"""
import glob, os, sys, time
from multiprocessing import Pool
import numpy as np, pandas as pd, duckdb

T0 = time.time()
def log(*a): print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)
OUT = "data/equity/gapfader/universe60"
CUT = 9 * 3600 + 29 * 60 + 25          # 34165: the bars before 09:29:25
TOL = 1e-6


def late_day(path_in):
    d = os.path.basename(path_in)[:10]
    path = os.path.join(OUT, "late25", f"{d}.parquet")
    if os.path.exists(path): return d
    p = f"data/intraday_1s_slim/{d}.parquet"
    if not os.path.exists(p): return d
    g = pd.read_parquet(path_in)[["ticker", "pc_total"]]
    con = duckdb.connect(); con.execute("SET memory_limit='1500MB'"); con.execute("SET threads=2")
    con.register("g", g)
    X = con.execute(f"""SELECT g.ticker, g.pc_total,
            arg_max(s.vwap::DOUBLE, s.bucket) FILTER (s.bucket >= 14400 AND s.bucket < {CUT}) AS px_late
        FROM g LEFT JOIN read_parquet('{p}') s ON s.ticker = g.ticker AND s.volume > 0 AND s.bucket >= 14400 AND s.bucket < {CUT}
        GROUP BY g.ticker, g.pc_total""").df()
    X["pre_late25"] = X.px_late / X.pc_total - 1
    X["date"] = d
    X[["ticker", "date", "pre_late25"]].to_parquet(path + ".tmp"); os.replace(path + ".tmp", path)
    return d


if __name__ == "__main__":
    os.makedirs(os.path.join(OUT, "late25"), exist_ok=True)
    files = sorted(glob.glob(os.path.join(OUT, "open", "*.parquet")))
    with Pool(4) as pl:
        for i, _ in enumerate(pl.imap_unordered(late_day, files), 1):
            if i % 400 == 0 or i == len(files): log(f"  late25 {i:,}/{len(files):,}")
    L = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(os.path.join(OUT, "late25", "*.parquet")))], ignore_index=True)
    L = L[L.pre_late25.between(-0.6, 1.0)]
    ty = duckdb.sql("SELECT ticker, from_date, to_date FROM 'data/v2/ticker_types.parquet' WHERE is_stock").df()
    con = duckdb.connect(); con.register("L", L); con.register("ty", ty)
    L = con.execute("""SELECT L.* FROM L WHERE EXISTS (SELECT 1 FROM ty WHERE ty.ticker = L.ticker AND CAST(L.date AS DATE)
                       BETWEEN ty.from_date AND coalesce(ty.to_date, DATE '2100-01-01'))""").df()
    G = L.groupby("date").agg(share_pre_late=("pre_late25", lambda s: 100 * (s <= TOL).mean()), n_stock=("pre_late25", "size")).reset_index()
    G.to_parquet(os.path.join(OUT, "gauges_v4_loo_cs.parquet"))
    old = pd.read_parquet(os.path.join(OUT, "gauges_v4_live_cs.parquet"))[["date", "share_pre_late"]].rename(columns={"share_pre_late": "s55"})
    J = G.merge(old, on="date")
    log(f"days {len(G):,}; the 09:29:25 share vs the 09:29:55 one: corr {J.share_pre_late.corr(J.s55):.3f}, mean diff "
        f"{(J.share_pre_late - J.s55).mean():+.2f} pp, |diff| p90 {(J.share_pre_late - J.s55).abs().quantile(0.9):.2f} pp; the weak flag agrees on "
        f"{((J.share_pre_late >= 50) == (J.s55 >= 50)).mean():.1%} of days (weak at 25: {(J.share_pre_late >= 50).mean():.1%}, at 55: {(J.s55 >= 50).mean():.1%})")
    log("done")
