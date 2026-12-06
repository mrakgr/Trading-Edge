"""GapFader GF-91 — the breadth flag's INPUT (the pre-open 1m VWAP or the indicative price) and its SHAPE (one flag, a continuous
share, or steps at 50 … 80 %) (user 2026-12-06: "when calculating the weak-day feature, we should consider whether we should
use the pre-open 1m vwap (at 9:29:30) or the indicative price (at 9:29:55) as the input feature for the flag, or would that
not matter? We could also consider a continuous term or maybe even a few binary flag features at 50,55,60 and up to 80.").

THE UNIVERSE (GF-83's): stocks ≥ $1 with dv60_med ≥ $10M, every listing. Per stock and day, from the 1s bars:
  pre   the 1s VWAP 09:28:30..09:29:30 (v4's window), else the last premarket vwap before 09:29:30
  ind   the INDICATIVE stand-in for the GAUGE: Massive's daily-bar open (data/v2/daily_prices). user: "use the cross price as
        the stand in"; the actual cross for the whole universe means reading every tape file whole (6–8 h on the D: drive;
        a 09:30–09:31 time filter is SLOWER, the row groups are by ticker). On the 22 NOII days the daily open's share
        differs from the cross's by a mean 0.59 pp (max 1.8; the sign per stock agrees 97.1 %) and from Nasdaq's 09:29:55
        indicative by 2.5 pp vs the cross's 2.1 — as good as the cross FOR A BREADTH COUNT (never for a fill: GF-86).
        (The first 1s bar after 09:30, tried first, is biased: −4.6 pp vs NOII, max 12.)
  share_X = the share of the universe at or below its previous close (gap ≤ 0) by input X; the weak flag = share ≥ 50 %.
Cached: universe60/open/<date>.parquet (pre, ind per stock), universe60/gauges_v4.parquet.
THE MODEL: GF-90's (li = the indicative depth + a breadth term; logit p, log-link W / L; fit 2016–23) on GF-87's pool, all
days; each breadth form compared by its terms, the fit's log-likelihood gain over depth alone, and out of sample (2024–26:
the p model's log-loss gain, the correlation of the predicted mean with the trade).
    cd research && python3 -u scripts/equity/gapfader_v4_breadth2.py > data/equity/gapfader/v4_breadth2.md 2> logs/gapfader_v4_breadth2.log; echo exit $?
"""
import os, sys, time
from multiprocessing import Pool
import numpy as np, pandas as pd, duckdb

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gapfader_universe_gauges import universe              # noqa: E402  (the ≥ $1 / dv60_med ≥ $10M universe, pc_total)

T0 = time.time()
def log(*a): print(f"[{time.time() - T0:7.1f}s]", *a, file=sys.stderr, flush=True)
OUT = "data/equity/gapfader/universe60"


def day(job):
    d, g = job
    path = os.path.join(OUT, "open", f"{d}.parquet")
    if os.path.exists(path): return d, -1
    p = f"data/intraday_1s_slim/{d}.parquet"
    if not os.path.exists(p): return d, 0
    con = duckdb.connect(); con.execute("SET memory_limit='1500MB'"); con.execute("SET threads=2")
    con.register("g", g)
    X = con.execute(f"""SELECT g.ticker, g.pc_total,
            sum(s.vwap * s.volume) FILTER (s.bucket >= 34110 AND s.bucket < 34170)
              / nullif(sum(s.volume) FILTER (s.bucket >= 34110 AND s.bucket < 34170), 0) AS px_1m,
            arg_max(s.vwap::DOUBLE, s.bucket) FILTER (s.bucket >= 14400 AND s.bucket < 34170) AS px_last,
            arg_min(s.vwap::DOUBLE, s.bucket) FILTER (s.bucket >= 34200 AND s.bucket < 34260) AS px_open
        FROM g LEFT JOIN read_parquet('{p}') s ON s.ticker = g.ticker AND s.volume > 0
          AND ((s.bucket >= 14400 AND s.bucket < 34170) OR (s.bucket >= 34200 AND s.bucket < 34260))
        GROUP BY g.ticker, g.pc_total""").df()
    X["pre"] = X.px_1m.fillna(X.px_last) / X.pc_total - 1
    X["ind"] = X.px_open / X.pc_total - 1
    X["date"] = d
    X[["ticker", "date", "pc_total", "pre", "ind"]].to_parquet(path + ".tmp"); os.replace(path + ".tmp", path)
    return d, len(X)


def glob_days():
    import glob
    return glob.glob(os.path.join(OUT, "open", "*.parquet"))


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
        if np.max(np.abs(bn - b)) < 1e-10: b = bn; break
        b = bn
    eta = X @ b
    if link == "logit": mu = 1 / (1 + np.exp(-eta)); w = mu * (1 - mu); phi = 1.0
    else: mu = np.exp(eta); w = mu; phi = np.sum((y - mu) ** 2 / mu) / (len(y) - X.shape[1])
    return b, np.sqrt(np.diag(phi * np.linalg.inv((X * w[:, None]).T @ X)))


def loglik_p(X, b, y):
    p = np.clip(1 / (1 + np.exp(-(X @ b))), 1e-9, 1 - 1e-9)
    return np.sum(y * np.log(p) + (1 - y) * np.log(1 - p))


if __name__ == "__main__":
    os.makedirs(os.path.join(OUT, "open"), exist_ok=True)
    GP = os.path.join(OUT, "gauges_v4.parquet")
    if not os.path.exists(GP):
        U = universe(); log(f"universe rows {len(U):,}")
        jobs = [(d, g[["ticker", "pc_total"]].reset_index(drop=True)) for d, g in U.groupby("date")]
        with Pool(4) as pl:
            for i, (d, n) in enumerate(pl.imap_unordered(day, jobs), 1):
                if i % 400 == 0 or i == len(jobs): log(f"  days {i:,}/{len(jobs):,}")
        A = pd.concat([pd.read_parquet(os.path.join(OUT, "open", f"{d}.parquet")) for d, _ in jobs
                       if os.path.exists(os.path.join(OUT, "open", f"{d}.parquet"))], ignore_index=True)
        rows = []
        for d, g in A.groupby("date"):
            gp = g.pre[g.pre.between(-0.6, 1.0)]; gi = g.ind[g.ind.between(-0.6, 1.0)]
            rows.append({"date": d, "n_pre": len(gp), "n_ind": len(gi), "share_pre": 100 * (gp <= 0).mean(), "share_ind": 100 * (gi <= 0).mean(),
                         "median_pre": 100 * gp.median(), "median_ind": 100 * gi.median()})
        pd.DataFrame(rows).to_parquet(GP)
    S = pd.read_parquet(GP)
    if "share_open" not in S.columns:      # the daily-bar open's share (the gauge's indicative stand-in), added 12-06
        U = pd.concat([pd.read_parquet(f) for f in sorted(glob_days())], ignore_index=True)[["ticker", "date", "pc_total"]]
        Dp = duckdb.sql("SELECT ticker, strftime(date, '%Y-%m-%d') AS date, open FROM 'data/v2/daily_prices.parquet' WHERE date >= DATE '2016-08-01'").df()
        U = U.merge(Dp, on=["ticker", "date"], how="inner"); U["g"] = U.open / U.pc_total - 1
        U = U[U.g.between(-0.6, 1.0)]
        T = U.groupby("date").agg(n_open=("g", "size"), share_open=("g", lambda x: 100 * (x <= 0).mean()),
                                  median_open=("g", lambda x: 100 * x.median())).reset_index()
        S = S.merge(T, on="date", how="left"); S.to_parquet(GP)
    S = S.rename(columns={"share_ind": "share_1s", "median_ind": "median_1s"}).rename(columns={"share_open": "share_ind", "median_open": "median_ind"})
    print("# GF-91 — the breadth flag's input and shape\n")
    print(f"days {len(S):,}; stocks per day with a pre-open price median {S.n_pre.median():.0f}, with a daily-bar open {S.n_open.median():.0f}\n")
    print(f"share at or below the previous close, pre-open vs the indicative stand-in: corr {S.share_pre.corr(S.share_ind):.3f}; "
          f"the weak flag agrees on {((S.share_pre >= 50) == (S.share_ind >= 50)).mean():.1%} of days "
          f"(weak by pre-open {(S.share_pre >= 50).mean():.0%}, by indicative {(S.share_ind >= 50).mean():.0%})\n")

    # ---- the validation: the stand-in vs Nasdaq's real indicative price at 09:29:55 (NOII), the 22 sample days
    N = pd.read_parquet("data/equity/gapfader/noii/all.parquet"); N = N[~N.proxy]
    A = pd.concat([pd.read_parquet(os.path.join(OUT, "open", f"{d}.parquet")) for d in sorted(N.date.unique())
                   if os.path.exists(os.path.join(OUT, "open", f"{d}.parquet"))], ignore_index=True)
    Dv = duckdb.sql("SELECT ticker, strftime(date, '%Y-%m-%d') AS date, open FROM 'data/v2/daily_prices.parquet' WHERE date >= DATE '2019-01-01'").df()
    V = A.merge(N[["ticker", "date", "near_09:29:55", "cross_px"]], on=["ticker", "date"], how="inner").merge(Dv, on=["ticker", "date"], how="inner")
    V["dopen"] = V.open / V.pc_total - 1
    V["noii"] = V["near_09:29:55"] / V.pc_total - 1; V["cross"] = V.cross_px / V.pc_total - 1
    V = V[V.noii.between(-0.6, 1.0) & V.ind.between(-0.6, 1.0) & V.pre.between(-0.6, 1.0) & V.dopen.between(-0.6, 1.0)]
    rows = []
    for d, g in V.groupby("date"):
        rows.append({"date": d, "Nasdaq universe stocks": len(g), "share: NOII 09:29:55": 100 * (g.noii <= 0).mean(),
                     "share: the cross": 100 * (g.cross <= 0).mean(), "share: first 1s bar": 100 * (g.ind <= 0).mean(), "share: daily-bar open": 100 * (g.dopen <= 0).mean(),
                     "share: pre-open VWAP": 100 * (g.pre <= 0).mean()})
    R = pd.DataFrame(rows)
    print("## validation on the 22 NOII days (Nasdaq-listed universe stocks): the share at or below the previous close\n")
    print(md(R, "{:,.1f}"), "\n")
    print(f"|daily-bar open − NOII| mean {np.abs(R['share: daily-bar open'] - R['share: NOII 09:29:55']).mean():.1f} pp (the cross: "
          f"{np.abs(R['share: the cross'] - R['share: NOII 09:29:55']).mean():.1f}); |daily-bar open − the cross| mean "
          f"{np.abs(R['share: daily-bar open'] - R['share: the cross']).mean():.2f} pp, max {np.abs(R['share: daily-bar open'] - R['share: the cross']).max():.2f}\n")
    print(f"|first 1s bar − NOII| mean {np.abs(R['share: first 1s bar'] - R['share: NOII 09:29:55']).mean():.1f} pp, max "
          f"{np.abs(R['share: first 1s bar'] - R['share: NOII 09:29:55']).max():.1f}; |pre-open − NOII| mean "
          f"{np.abs(R['share: pre-open VWAP'] - R['share: NOII 09:29:55']).mean():.1f} pp, max {np.abs(R['share: pre-open VWAP'] - R['share: NOII 09:29:55']).max():.1f}; "
          f"per stock, the sign (≤ 0) of the first 1s bar agrees with NOII's {((V.ind <= 0) == (V.noii <= 0)).mean():.1%}, the pre-open's {((V.pre <= 0) == (V.noii <= 0)).mean():.1%}\n")

    # ---- the model
    P = pd.read_parquet(os.environ.get("GF_POOL", "data/equity/gapfader/v4/pool.parquet"))
    P = P[(P.listing == "XNAS") & (P.rvol < 0.02) & np.isfinite(P.y) & P.gap_pre.notna()].copy()   # GF-93 pool: no premarket print = not on a 09:29:30 list
    P = P.merge(S, on="date", how="inner")
    P["era"] = np.select([P.date < "2024-01-01", P.date <= "2026-09-04", P.date >= "2026-10-26"], ["2016–23", "2024–26", "live"], "between")
    P = P[P.era != "between"].reset_index(drop=True)
    FIT = (P.era == "2016–23").values; OOS = (P.era == "2024–26").values
    y = P.y.values; win = y > 0
    li = np.log(np.maximum(-P.gap_cross.values, 0.005)); lo, hi = np.quantile(li[FIT], [0.01, 0.99]); li = np.clip(li, lo, hi)
    li = (li - li[FIT].mean()) / li[FIT].std()
    TH = [50, 55, 60, 65, 70, 75, 80]
    FORMS = {"depth only": lambda s: []}
    for src in ["pre", "ind"]:
        FORMS[f"{src}: weak flag (share ≥ 50 %)"] = (lambda s, src=src: [(P[f"share_{src}"].values >= 50) * 1.0])
        FORMS[f"{src}: continuous share"] = (lambda s, src=src: [(P[f"share_{src}"].values - P[f"share_{src}"].values[FIT].mean()) / P[f"share_{src}"].values[FIT].std()])
        FORMS[f"{src}: steps 50 … 80"] = (lambda s, src=src: [(P[f"share_{src}"].values >= t) * 1.0 for t in TH])
    rows, terms_rows, fitted = [], [], {}
    base_ll = None
    for name, f in FORMS.items():
        extra = f(None)
        X = np.column_stack([np.ones(len(P)), li] + extra)
        bp, sp = irls(X[FIT], win[FIT] * 1.0, "logit"); bw, sw = irls(X[FIT & win], y[FIT & win], "log"); bl, sl = irls(X[FIT & ~win], -y[FIT & ~win], "log")
        fitted[name] = (bp, bw, bl, X)
        p = 1 / (1 + np.exp(-(X @ bp))); m = p * np.exp(X @ bw) - (1 - p) * np.exp(X @ bl)
        llf, llo = loglik_p(X[FIT], bp, win[FIT] * 1.0), loglik_p(X[OOS], bp, win[OOS] * 1.0)
        if base_ll is None: base_ll = (llf, llo)
        rows.append({"breadth form": name, "terms": X.shape[1] - 2, "p log-lik gain, fit": llf - base_ll[0], "p log-lik gain, 2024–26": llo - base_ll[1],
                     "corr(pred mean, y) fit": np.corrcoef(m[FIT], y[FIT])[0, 1], "corr 2024–26": np.corrcoef(m[OOS], y[OOS])[0, 1],
                     "corr live": np.corrcoef(m[P.era == "live"], y[P.era == "live"])[0, 1]})
        labels = ["weak"] if "flag" in name else ["share (std)"] if "continuous" in name else [f"≥ {t}" for t in TH] if "steps" in name else []
        for i, lab in enumerate(labels):
            terms_rows.append({"form": name, "term": lab, "p β (t)": f"{bp[i + 2]:+.3f} ({bp[i + 2] / sp[i + 2]:+.1f})",
                               "W β (t)": f"{bw[i + 2]:+.3f} ({bw[i + 2] / sw[i + 2]:+.1f})", "L β (t)": f"{bl[i + 2]:+.3f} ({bl[i + 2] / sl[i + 2]:+.1f})"})
    print("## the forms compared (each = the indicative depth + the breadth term(s); fit 2016–23)\n")
    print(md(pd.DataFrame(rows)), "\n")
    print("## the breadth terms: β (t)\n"); print(md(pd.DataFrame(terms_rows)), "\n")
    # the implied mean at −7 % by the share level, the step models
    print("## the implied mean % at an indicative depth of −7 % by the share level (the step models)\n")
    z7 = (np.log(0.07) - np.log(np.maximum(-P.gap_cross.values, 0.005)).clip(lo, hi)[FIT].mean()) / np.log(np.maximum(-P.gap_cross.values, 0.005)).clip(lo, hi)[FIT].std()
    rows = []
    for src in ["pre", "ind"]:
        bp, bw, bl, _ = fitted[f"{src}: steps 50 … 80"]
        r = {"input": src}
        for lvl in [40, 50, 55, 60, 65, 70, 75, 80, 90]:
            x = np.array([1, z7] + [1.0 if lvl >= t else 0.0 for t in TH])
            p = 1 / (1 + np.exp(-(x @ bp))); r[f"share {lvl} %"] = f"{p * np.exp(x @ bw) - (1 - p) * np.exp(x @ bl):+.2f}"
        rows.append(r)
    print(md(pd.DataFrame(rows)), "\n")
    # model-free: realised mean by share band, the indicative depth ≤ −5 %
    print("## realised mean % (n) by the share band, indications ≤ −5 % — pre-open input vs indicative input\n")
    B = [0, 40, 50, 55, 60, 65, 70, 75, 80, 101]
    rows = []
    for era in ["2016–23", "2024–26", "live"]:
        Z = P[(P.era == era) & (P.gap_cross <= -0.05)]
        for src in ["pre", "ind"]:
            g = Z.groupby(pd.cut(Z[f"share_{src}"], B, right=False), observed=False).y
            rows.append({"era": era, "input": src, **{f"{int(k.left)}–{int(k.right)}": (f"{v.mean():+.2f} ({len(v)})" if len(v) >= 15 else "") for k, v in g}})
    print(md(pd.DataFrame(rows)), "\n")
    log("done")
