"""GapFader GF-78 — THE PRODUCTION MODEL on the new design (user 2026-12-05: "In a production setting we'd use a linear model
with the premarket gap as a feature ... We've been using a linear model for the current GapFader system as well, so you can
use it as a reference").

THE UNIVERSE (GF-77's, point in time — ext/candidates.parquet): Nasdaq + NYSE American, rvol < 0.02, the pre-open VWAP gap
≤ −5 %; base days = ≥ 6 eligible ≥ $10M names (the ≥ $10M names trade), flush days = ≥ 30 eligible over every depth ≥ $2M
(the ≥ $5M names trade). Every FILLED candidate of those days is a row (not just the picks); y = GF-73's realistic outcome.
THE MODELS (fit 2016–23; test 2024 … 2026-09 and the live period):
  GLM  v3's machinery: logit p, log W, log L by IRLS, continuous terms winsorised 1/99 % and standardised; PF−1 = p / ((1 − p) L / W) − 1
  OLS  E[y] = x·β on the same standardised terms (y winsorised 1/99 %)
  terms  T1 ln g (g = −gap_pre) · T2 T1 + lm60 + lrv60 + rv5_60 · T3 T2 + ln n_all · T4 gap bands (−7, −10, −15) + lm60 + lrv60 + ln n_all
CHECKS: calibration by quintile (predicted vs realised, test eras); within-day top half − bottom half; the daily pick
(base: top 12, flush: top 24) by the model vs by depth; sizing by the model (units = clip(pred, 0.125, 2) / mean) vs equal
weight on a fixed daily budget (the day's return, its Sharpe).
    cd research && python3 -u scripts/equity/gapfader_model_v5.py > data/equity/gapfader/model_v5.md
"""
import numpy as np, pandas as pd


def pf(r, w=None):
    r = np.asarray(r, float); w = np.ones(len(r)) if w is None else np.asarray(w, float)
    g = (r * w)[r > 0].sum(); l = -(r * w)[r < 0].sum()
    return np.inf if l == 0 else g / l


def md(df):
    cols = list(df.columns); o = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        o.append("| " + " | ".join(f"{v:,.3f}" if isinstance(v, float) else str(v) for v in r) + " |")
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


P = pd.read_parquet("data/equity/gapfader/ext/candidates.parquet")
P = P[P.listing.isin(["XNAS", "XASE"]) & (P.rvol < 0.02)].copy()
P["era"] = np.select([P.date < "2024-01-01", P.date <= "2026-09-04", P.date >= "2026-10-26"], ["2016–23", "2024 … 2026-09", "live"], "")
P = P[P.era != ""]
n_all = P.groupby("date").size(); P["n_all"] = P.date.map(n_all)
hi = P[P.dv60_med >= 1e7]; n_hi = hi.groupby("date").size()
flush = set(n_all[n_all >= 30].index); base = set(n_hi[n_hi >= 6].index) - flush
U = pd.concat([P[P.date.isin(base) & (P.dv60_med >= 1e7)].assign(day="base"), P[P.date.isin(flush) & (P.dv60_med >= 5e6)].assign(day="flush")])
U = U[U.filled].copy()
FIT = (U.era == "2016–23").values
g = -U.gap_pre.values
RAW = {"lg": np.log(g), "lm60": np.log(U.dv60_med.values), "lrv60": np.log(U.rvol.values + 0.001), "rv5_60": (U.rvol.values < 0.005) * 1.0,
       "lnall": np.log(U.n_all.values), "b7": (g >= 0.07) * 1.0, "b10": (g >= 0.10) * 1.0, "b15": (g >= 0.15) * 1.0}
FLAGS = {"rv5_60", "b7", "b10", "b15"}
TERMS = {"T1 ln gap": ["lg"], "T2 + depth, rvol": ["lg", "lm60", "lrv60", "rv5_60"], "T3 + crowd": ["lg", "lm60", "lrv60", "rv5_60", "lnall"],
         "T4 gap bands + depth, rvol, crowd": ["b7", "b10", "b15", "lm60", "lrv60", "lnall"]}


def design(terms):
    cols = [np.ones(len(U))]
    for t in terms:
        x = RAW[t].astype(float)
        if t not in FLAGS: x = np.clip(x, *np.quantile(x[FIT], [0.01, 0.99]))
        cols.append((x - x[FIT].mean()) / (x[FIT].std() or 1))
    return np.column_stack(cols)


y = U.y.values; win = y > 0; yw = np.clip(y, *np.quantile(y[FIT], [0.01, 0.99]))
print("# GF-78 — the production model on the new design\n")
print(f"rows (filled candidates of base + flush days): {len(U):,} — fit 2016–23 {FIT.sum():,}; "
      f"test 2024 … 2026-09 {(U.era == '2024 … 2026-09').sum():,}; live {(U.era == 'live').sum():,}\n")
preds = {}
for tn, terms in TERMS.items():
    X = design(terms)
    bp = irls(X[FIT], win[FIT] * 1.0, "logit"); bw = irls(X[FIT & win], y[FIT & win], "log"); bl = irls(X[FIT & ~win], -y[FIT & ~win], "log")
    p = 1 / (1 + np.exp(-(X @ bp)))
    preds[f"GLM {tn}"] = p * np.exp(X @ bw) - (1 - p) * np.exp(X @ bl)            # the expected % (avg trade), not PF−1: comparable to OLS
    b = np.linalg.lstsq(X[FIT], yw[FIT], rcond=None)[0]
    preds[f"OLS {tn}"] = X @ b
    print(f"- {tn}: OLS β {np.round(b, 3).tolist()} · GLM β_p {np.round(bp, 3).tolist()}")
preds["depth only (control)"] = g
print()
rows, cal = [], []
for name, pr in preds.items():
    U["pr"] = pr
    for era in ["2024 … 2026-09", "live"]:
        t = U[U.era == era].copy()
        q = pd.qcut(t.pr.rank(method="first"), 5, labels=["Q1", "Q2", "Q3", "Q4", "Q5"])
        realised = t.groupby(q, observed=True).y.mean(); predicted = t.groupby(q, observed=True).pr.mean()
        wd = [(d[d.pr > d.pr.median()].y.mean() - d[d.pr <= d.pr.median()].y.mean()) for _, d in t.groupby("date") if len(d) >= 4]
        pick = pd.concat([d.nlargest(12 if d.day.iloc[0] == "base" else 24, "pr") for _, d in t.groupby("date")])
        daily_eq = pick.groupby("date").y.mean()
        w = np.clip(pick.pr / max(1e-9, pick.pr.mean()), 0.125, 2) if name != "depth only (control)" else np.ones(len(pick))
        pick = pick.assign(w=w); daily_w = pick.groupby("date").apply(lambda d: (d.y * d.w).sum() / d.w.sum(), include_groups=False)
        rows.append({"model": name, "era": era, "Q1 real": realised.iloc[0], "Q5 real": realised.iloc[-1],
                     "Q5−Q1": realised.iloc[-1] - realised.iloc[0], "within-day top−bottom": np.nanmean(wd),
                     "pick mean": pick.y.mean(), "pick PF": pf(pick.y), "Sharpe/day equal": daily_eq.mean() / daily_eq.std(),
                     "Sharpe/day sized": daily_w.mean() / daily_w.std()})
        if era == "2024 … 2026-09":
            cal.append({"model": name, **{f"{k} pred / real": f"{predicted.iloc[i]:+.2f} / {realised.iloc[i]:+.2f}" for i, k in enumerate(["Q1", "Q2", "Q3", "Q4", "Q5"])}})
print("## out of sample\n"); print(md(pd.DataFrame(rows)), "\n")
print("## calibration, 2024 … 2026-09 (quintiles of the prediction)\n"); print(md(pd.DataFrame(cal)), "\n")
