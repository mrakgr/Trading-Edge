"""GapFader GF-92 — LIVE-FEASIBLE breadth flags (user 2026-12-06: "Let's test these two first" — GF-91's ⏭: the indicative-side
share is the better flag but cannot be measured live, IBKR gives 100 auction lines for a ~2,500-stock universe).

THE CANDIDATES (each a weak flag = share at or below the previous close ≥ 50 %; the universe = GF-83's, ≥ $1, dv60_med ≥ $10M):
  pre          GF-91's: the 1s VWAP 09:28:30..09:29:30 (else the last premarket vwap)
  pre_late     the LAST 1s bar before 09:29:55 (the SIP feed's latest premarket price at the send time)
  pre_late_1m  the 1s VWAP 09:28:55..09:29:55 (else the last premarket vwap before 09:29:55)
  ind          GF-91's indicative-side share over the whole universe (the daily-bar open as the stand-in: 0.67 pp from the
               cross on the NOII days) — the reference, not measurable live
  ind_topN     the same share over the N most liquid names of the day (dv60_med), N = 25 / 50 / 100 — what IBKR's auction
               lines could watch (the cross ≈ the 09:29:55 indication, GF-85)
GF-90/91's GLM (the indicative depth + one flag; all days; fit 2016–23); compared by the out-of-sample log-likelihood gain
of the win-rate model and the correlation of the predicted mean with the trade; and each flag's agreement with `ind`.
    cd research && python3 -u scripts/equity/gapfader_v4_breadth3.py > data/equity/gapfader/v4_breadth3.md 2> logs/gapfader_v4_breadth3.log; echo exit $?
"""
import glob, os, sys, time
from multiprocessing import Pool
import numpy as np, pandas as pd, duckdb

T0 = time.time()
def log(*a): print(f"[{time.time() - T0:7.1f}s]", *a, file=sys.stderr, flush=True)
OUT = "data/equity/gapfader/universe60"


def late_day(path_in):
    d = os.path.basename(path_in)[:10]
    path = os.path.join(OUT, "late", f"{d}.parquet")
    if os.path.exists(path): return d, -1
    p = f"data/intraday_1s_slim/{d}.parquet"
    if not os.path.exists(p): return d, 0
    g = pd.read_parquet(path_in)[["ticker", "pc_total"]]
    con = duckdb.connect(); con.execute("SET memory_limit='1500MB'"); con.execute("SET threads=2")
    con.register("g", g)
    X = con.execute(f"""SELECT g.ticker, g.pc_total,
            arg_max(s.vwap::DOUBLE, s.bucket) FILTER (s.bucket >= 14400 AND s.bucket < 34195) AS px_late,
            sum(s.vwap * s.volume) FILTER (s.bucket >= 34135 AND s.bucket < 34195)
              / nullif(sum(s.volume) FILTER (s.bucket >= 34135 AND s.bucket < 34195), 0) AS px_1m55
        FROM g LEFT JOIN read_parquet('{p}') s ON s.ticker = g.ticker AND s.volume > 0 AND s.bucket >= 14400 AND s.bucket < 34195
        GROUP BY g.ticker, g.pc_total""").df()
    X["pre_late"] = X.px_late / X.pc_total - 1
    X["pre_late_1m"] = X.px_1m55.fillna(X.px_late) / X.pc_total - 1
    X["date"] = d
    X[["ticker", "date", "pre_late", "pre_late_1m"]].to_parquet(path + ".tmp"); os.replace(path + ".tmp", path)
    return d, len(X)


def dv60(days):
    """dv60_med per universe stock and day (GF-83's definition: the median volume × close of the 60 prior sessions of the
    ticker's episode, pandas rolling)"""
    con = duckdb.connect(); con.execute("SET memory_limit='4GB'")
    D = con.execute("""SELECT ticker, date, close, volume FROM 'data/v2/daily_adjusted.parquet'
                       WHERE date >= DATE '2016-01-01' ORDER BY ticker, date""").df()
    D["date"] = pd.to_datetime(D.date)
    D["episode"] = D.groupby("ticker").date.diff().dt.days.gt(45).groupby(D.ticker).cumsum()
    D["dvx"] = D.volume * D.close
    D["dv60_med"] = D.groupby(["ticker", "episode"]).dvx.transform(lambda s: s.shift(1).rolling(60, min_periods=1).median())
    D["date"] = D.date.dt.strftime("%Y-%m-%d")
    return D[D.date.isin(days)][["ticker", "date", "dv60_med"]]


def md(df, f="{:,.3f}"):
    cols = list(df.columns); o = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        o.append("| " + " | ".join(f.format(v) if isinstance(v, float) else str(v) for v in r) + " |")
    return "\n".join(o)


def irls(X, y, link, it=200):
    b = np.zeros(X.shape[1])
    if link == "log": b[0] = np.log(y.mean())
    for _ in range(it):
        eta = X @ b
        if link == "logit": mu = 1 / (1 + np.exp(-eta)); w = mu * (1 - mu) + 1e-12; z = eta + (y - mu) / w
        else: mu = np.exp(eta); w = mu; z = eta + (y - mu) / mu
        bn = np.linalg.solve((X * w[:, None]).T @ X + 1e-9 * np.eye(X.shape[1]), (X * w[:, None]).T @ z)
        if np.max(np.abs(bn - b)) < 1e-10: return bn
        b = bn
    return b


def loglik_p(X, b, y):
    p = np.clip(1 / (1 + np.exp(-(X @ b))), 1e-9, 1 - 1e-9)
    return np.sum(y * np.log(p) + (1 - y) * np.log(1 - p))


if __name__ == "__main__":
    os.makedirs(os.path.join(OUT, "late"), exist_ok=True)
    GP = os.path.join(OUT, "gauges_v4_live.parquet")
    if not os.path.exists(GP):
        files = sorted(glob.glob(os.path.join(OUT, "open", "*.parquet")))
        with Pool(4) as pl:
            for i, (d, n) in enumerate(pl.imap_unordered(late_day, files), 1):
                if i % 400 == 0 or i == len(files): log(f"  late {i:,}/{len(files):,}")
        A = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
        L = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(os.path.join(OUT, "late", "*.parquet")))], ignore_index=True)
        Dp = duckdb.sql("SELECT ticker, strftime(date, '%Y-%m-%d') AS date, open FROM 'data/v2/daily_prices.parquet' WHERE date >= DATE '2016-08-01'").df()
        A = A.merge(L, on=["ticker", "date"], how="left").merge(Dp, on=["ticker", "date"], how="left")
        A["ind"] = A.open / A.pc_total - 1
        A = A.merge(dv60(set(A.date)), on=["ticker", "date"], how="left")
        log(f"universe rows {len(A):,}")
        rows = []
        for d, g in A.groupby("date"):
            r = {"date": d}
            for c in ["pre", "pre_late", "pre_late_1m", "ind"]:
                x = g[c][g[c].between(-0.6, 1.0)]; r[f"share_{c}"] = 100 * (x <= 0).mean(); r[f"n_{c}"] = len(x)
            gi = g[g.ind.between(-0.6, 1.0)].sort_values("dv60_med", ascending=False)
            for N in (25, 50, 100):
                r[f"share_ind_top{N}"] = 100 * (gi.ind.head(N) <= 0).mean()
            rows.append(r)
        pd.DataFrame(rows).to_parquet(GP)
    S = pd.read_parquet(GP)
    FL = ["pre", "pre_late", "pre_late_1m", "ind", "ind_top25", "ind_top50", "ind_top100"]
    print("# GF-92 — live-feasible breadth flags\n")
    print(f"days {len(S):,}; stocks with a price per day (median): pre {S.n_pre.median():.0f}, pre_late {S.n_pre_late.median():.0f}, ind {S.n_ind.median():.0f}\n")
    rows = []
    for c in FL:
        w = S[f"share_{c}"] >= 50; ref = S.share_ind >= 50
        rows.append({"flag input": c, "weak days": f"{w.mean():.0%}", "agrees with ind": f"{(w == ref).mean():.1%}",
                     "corr of the share with ind's": S[f"share_{c}"].corr(S.share_ind)})
    print("## the flags against the reference (the whole universe's indicative-side share)\n"); print(md(pd.DataFrame(rows)), "\n")

    P = pd.read_parquet(os.environ.get("GF_POOL", "data/equity/gapfader/v4/pool.parquet"))
    P = P[(P.listing == "XNAS") & (P.rvol < 0.02) & np.isfinite(P.y) & P.gap_pre.notna()].copy()   # GF-93 pool: no premarket print = not on a 09:29:30 list
    P = P.merge(S, on="date", how="inner")
    P["era"] = np.select([P.date < "2024-01-01", P.date <= "2026-09-04", P.date >= "2026-10-26"], ["2016–23", "2024–26", "live"], "between")
    P = P[P.era != "between"].reset_index(drop=True)
    FIT = (P.era == "2016–23").values; OOS = (P.era == "2024–26").values; LIVE = (P.era == "live").values
    y = P.y.values; win = y > 0
    li = np.log(np.maximum(-P.gap_cross.values, 0.005)); lo, hi = np.quantile(li[FIT], [0.01, 0.99]); li = np.clip(li, lo, hi)
    li = (li - li[FIT].mean()) / li[FIT].std()
    rows, base = [], None
    for c in [None] + FL:
        cols = [np.ones(len(P)), li] + ([] if c is None else [(P[f"share_{c}"].values >= 50) * 1.0])
        X = np.column_stack(cols)
        bp = irls(X[FIT], win[FIT] * 1.0, "logit"); bw = irls(X[FIT & win], y[FIT & win], "log"); bl = irls(X[FIT & ~win], -y[FIT & ~win], "log")
        p = 1 / (1 + np.exp(-(X @ bp))); m = p * np.exp(X @ bw) - (1 - p) * np.exp(X @ bl)
        ll = (loglik_p(X[FIT], bp, win[FIT] * 1.0), loglik_p(X[OOS], bp, win[OOS] * 1.0), loglik_p(X[LIVE], bp, win[LIVE] * 1.0))
        if base is None: base = ll
        rows.append({"flag input": "depth only" if c is None else c, "weak β p": np.nan if c is None else bp[2],
                     "log-lik gain fit": ll[0] - base[0], "2024–26": ll[1] - base[1], "live": ll[2] - base[2],
                     "corr fit": np.corrcoef(m[FIT], y[FIT])[0, 1], "corr 2024–26": np.corrcoef(m[OOS], y[OOS])[0, 1],
                     "corr live": np.corrcoef(m[LIVE], y[LIVE])[0, 1]})
    print("## the model with each flag (the indicative depth + the flag, all days, fit 2016–23)\n"); print(md(pd.DataFrame(rows)), "\n")
    # model-free: the mean trade (indications ≤ −5 %) on weak vs other days, by flag
    rows = []
    for c in FL:
        r = {"flag input": c}
        for era in ["2016–23", "2024–26", "live"]:
            Z = P[(P.era == era) & (P.gap_cross <= -0.05)]; w = Z[f"share_{c}"] >= 50
            r[f"{era} weak"] = f"{Z.y[w].mean():+.2f} ({w.sum()})"; r[f"{era} other"] = f"{Z.y[~w].mean():+.2f} ({(~w).sum()})"
        rows.append(r)
    print("## the mean trade % (n) with the indication ≤ −5 %, weak vs other days\n"); print(md(pd.DataFrame(rows)), "\n")
    log("done")
