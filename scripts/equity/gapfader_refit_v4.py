"""GapFader GF-74 — MODEL v4: refit on REALISTIC fills, pre-open selection, the liquid names (user 2026-12-05: "We're going
to refit the system based on the realistic fill model and gate out the illiquid buckets ... bigger % drops don't seem to
have an added edge, so we'll have to go over that").

THE TRADES: GF-72's pool (preopen/pool.parquet) under today's rule — the pre-open proxy gap ≤ −5 % (the 1-minute premarket
VWAP to 09:29:25), the LOO at the −4 % price filled iff the open is there — with NO pf1 gate (v3's pf1 ≤ 0 rows included:
231 of them, all ≥ $10M, are fill-scored here on the same tape rules as GF-73, cached in data/equity/gapfader/v4/prints).
THE OUTCOME: GF-73's litvol1s (lit shares strictly above the target ≥ $1,500 / open, from 09:30:01; else the $5k VWAP
from 10:00; 0.40c/sh).
THE MODEL: v3's machinery (logit p, log W, log L by IRLS; continuous terms winsorised 1/99 % and standardised on the fit
set; PF−1 = p / ((1 − p) L / W) − 1), with the gap CONTINUOUS (g = −gap_pre) instead of deep10:
  M1  lm60, lrv60, rv5_60, g
  M2  M1 + qqq (QQQ's premarket gap, the same 09:28:25..09:29:25 VWAP; none = 0)
FIT 2016-08 … 2023-12; TEST 2024-01 … 2026-09-04, 2026-09-08 … 10-23, and the live period 10-26 … 12-04.
Universe floors: dv60_med ≥ $2M and ≥ $10M; decision thresholds −5 % and −7 %.
CONTROLS for the daily pick (top N by): the new pf1 · v3's pf1 (as deployed, on the pre-open gap) · the deepest gap ·
all eligible (= a random pick's expectation).
    cd research && python3 -u scripts/equity/gapfader_refit_v4.py > data/equity/gapfader/refit_v4.md 2> logs/gapfader_refit_v4.log; echo exit $?
"""
import json, os, sys, time
from multiprocessing import Pool
import numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
import gapfader_preopen_lit as L                     # the tape rules (day / score), pointed at our own cache below

T0 = time.time()
def log(*a): print(f"[{time.time() - T0:7.1f}s]", *a, file=sys.stderr, flush=True)
L.OUT = "data/equity/gapfader/v4"


def pf(r):
    r = np.asarray(r, float); r = r[~np.isnan(r)]; l = -r[r < 0].sum()
    return np.inf if l == 0 else r[r > 0].sum() / l


def md(df):
    cols = list(df.columns); o = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        o.append("| " + " | ".join(f"{v:,.2f}" if isinstance(v, float) else str(v) for v in r) + " |")
    return "\n".join(o)


def irls(X, y, link, it=100):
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


def outcomes():
    P = pd.read_parquet("data/equity/gapfader/preopen/pool.parquet")
    T = P[(P.gap_pre <= -0.05) & (P.gap <= -0.04) & (P.dv60_med >= 2e6)].copy()
    T["target"] = T.open + 0.5 * (T.pc_total - T.open)
    S = pd.read_parquet("data/equity/gapfader/preopen_lit/scored.parquet")[["ticker", "date", "litvol1s"]]
    T = T.merge(S, on=["ticker", "date"], how="left")
    need = T[T.litvol1s.isna()]
    log(f"trades {len(T):,}; fill-scored in GF-73 {T.litvol1s.notna().sum():,}; to scan {len(need):,} on {need.date.nunique()} days")
    os.makedirs(os.path.join(L.OUT, "prints"), exist_ok=True)
    jobs = [(d, sorted(g.ticker.unique())) for d, g in need.groupby("date")]
    with Pool(4) as pl:
        list(pl.imap_unordered(L.day, jobs))
    with Pool(4) as pl:
        X = pd.DataFrame([x for rows in pl.map(L.score, [(d, g[["ticker", "open", "target"]]) for d, g in need.groupby("date")]) for x in rows])
    T = T.merge(X[["ticker", "date", "litvol1s"]].rename(columns={"litvol1s": "lv_new"}), on=["ticker", "date"], how="left")
    T["litvol1s"] = T.litvol1s.fillna(T.lv_new).astype("boolean")
    T = T[T.litvol1s.notna()].copy()
    cost = 100 * 0.004 / T.open
    T["y"] = np.where(T.litvol1s.astype(bool), 100 * (T.target / T.open - 1) - cost, 100 * (T.x5k / T.open - 1) - cost)
    T = T[np.isfinite(T.y)].copy()
    log(f"scored {len(T):,}")
    return T


def design(T, terms, fit, std=None):
    raw = {"lm60": np.log(T.dv60_med.values), "lrv60": np.log(T.rvol.values + 0.001), "rv5_60": (T.rvol.values < 0.005) * 1.0,
           "g": -T.gap_pre.values, "qqq": np.nan_to_num(T.qqq_gap.values, nan=0.0)}
    flags = {"rv5_60"}
    cols, out = [np.ones(len(T))], []
    for i, t in enumerate(terms):
        x = raw[t].astype(float)
        if std is None:
            lo, hi = (None, None) if t in flags else tuple(float(v) for v in np.quantile(x[fit], [0.01, 0.99]))
            xc = x if lo is None else np.clip(x, lo, hi)
            s = {"term": t, "winsor": [lo, hi], "mean": float(xc[fit].mean()), "sd": float(xc[fit].std())}
        else:
            s = std[i]
        xc = x if s["winsor"][0] is None else np.clip(x, *s["winsor"])
        cols.append((xc - s["mean"]) / s["sd"]); out.append(s)
    return np.column_stack(cols), out


def fit_model(T, terms, fit):
    X, std = design(T, terms, fit)
    y = T.y.values; win = y > 0
    bp = irls(X[fit], win[fit] * 1.0, "logit"); bw = irls(X[fit & win], y[fit & win], "log"); bl = irls(X[fit & ~win], -y[fit & ~win], "log")
    p = 1 / (1 + np.exp(-(X @ bp)))
    return p / ((1 - p) * np.exp(X @ bl) / np.exp(X @ bw)) - 1, dict(terms=terms, standardise=std, beta_p=bp.tolist(), beta_w=bw.tolist(), beta_l=bl.tolist())


if __name__ == "__main__":
    T = outcomes()
    T["era"] = np.select([T.date < "2024-01-01", T.date <= "2026-09-04", T.date < "2026-10-26"],
                         ["FIT 2016–23", "TEST 2024 … 2026-09", "TEST 09-08 … 10-23"], "TEST 10-26 … 12-04 (live)")
    print("# GF-74 — model v4: refit on realistic fills, the liquid names\n")
    models = {}
    for floor in (2e6, 1e7):
        U = T[T.dv60_med >= floor].copy(); fit = (U.era == "FIT 2016–23").values
        for name, terms in [("M1", ["lm60", "lrv60", "rv5_60", "g"]), ("M2", ["lm60", "lrv60", "rv5_60", "g", "qqq"])]:
            U[f"pf1_{name}"], spec = fit_model(U, terms, fit)
            models[(floor, name)] = spec
        U["deep"] = -U.gap_pre
        print(f"## dv60_med ≥ ${floor / 1e6:g}M: {len(U):,} trades (fit {fit.sum():,})\n")
        for name in ("M1", "M2"):
            sp = models[(floor, name)]
            print(f"**{name}** coefficients (standardised terms {sp['terms']}): p {np.round(sp['beta_p'], 3).tolist()} · "
                  f"W {np.round(sp['beta_w'], 3).tolist()} · L {np.round(sp['beta_l'], 3).tolist()}\n")
        rows = []
        for era, g in U.groupby("era"):
            row = {"era": era, "n": len(g), "all mean": g.y.mean(), "all PF": pf(g.y)}
            for thr in (-0.05, -0.07):
                h = g[g.gap_pre <= thr]; row[f"gap≤{int(thr * 100)}% mean"] = h.y.mean(); row[f"gap≤{int(thr * 100)}% n"] = len(h)
            for name in ("M1", "M2"):
                h = g[g[f"pf1_{name}"] > 0]; row[f"{name}>0 mean"] = h.y.mean(); row[f"{name}>0 n"] = len(h)
            rows.append(row)
        print("### the eligible pool\n"); print(md(pd.DataFrame(rows)), "\n")
        for N in (5, 8):
            rows = []
            for era, g in U.groupby("era"):
                row = {"era": era}
                for key, col in [("new M1", "pf1_M1"), ("new M2", "pf1_M2"), ("v3 (deployed)", "pf1_pre"), ("deepest gap", "deep")]:
                    pk = pd.concat([d.nlargest(N, col) for _, d in g.groupby("date")])
                    row[f"{key} mean"] = pk.y.mean(); row[f"{key} PF"] = pf(pk.y)
                row["n/day"] = N; rows.append(row)
            print(f"### the daily pick, top {N} by …\n"); print(md(pd.DataFrame(rows)), "\n")
        # deciles of the new pf1 on the test eras
        tst = U[U.era != "FIT 2016–23"].copy()
        tst["dec"] = pd.qcut(tst.pf1_M2, 5, labels=["Q1", "Q2", "Q3", "Q4", "Q5"])
        print("### test eras, by quintile of M2's pf1\n")
        print(md(tst.groupby("dec", observed=True).apply(lambda g: pd.Series(dict(n=len(g), mean=g.y.mean(), PF=pf(g.y), pf1=g.pf1_M2.median())),
                                                           include_groups=False).reset_index()), "\n")
        U.to_parquet(f"data/equity/gapfader/v4/trades_dv{int(floor / 1e6)}M.parquet")
    json.dump({f"dv{int(k[0] / 1e6)}M_{k[1]}": v for k, v in models.items()}, open("data/equity/gapfader/v4/models.json", "w"), indent=1)
    log("done")
