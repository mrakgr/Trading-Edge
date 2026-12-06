"""GapFader GF-90 — does BREADTH (share (0%) ≥ 50 %) add anything once the indicative depth is known? (user 2026-12-06: "does the
breadth measure `shared(0%) >= 50%` matter if we added it as a feature or does the indicative price explain it the
performance? Right now, we cannot really be sure whether the setups work better because there are more deep gappers during
selloffs or whether the gappers really do work better when the market is weak.")

GF-87's pool on ALL days (Nasdaq, dv60_med ≥ $10M, rvol < 0.02, the pre-open gap ≤ −3 %, entered at the cross), GF-88's GLM
(logit p, log-link W and L, IRLS, fit 2016–23, standard errors from the Fisher information).
BREADTH = GF-83's universe gauge: the MEDIAN pre-open gap of the ≥ $1 / dv60_med ≥ $10M universe (09:28:25..09:29:25);
`weak` = median ≤ 0 (= share (0%) ≥ 50 %).
  M0  li (the indicative depth)                     M1  li + weak
  M2  li + the median gauge (continuous)            M3  li + weak + li × weak (does depth pay MORE on weak days?)
THE CONFOUND CHECK: the count of deep names per day vs breadth; and M0's residual by breadth band WITHIN depth bands.
    cd research && python3 -u scripts/equity/gapfader_v4_breadth.py > data/equity/gapfader/v4_breadth.md 2> logs/gapfader_v4_breadth.log; echo exit $?
"""
import os
import numpy as np, pandas as pd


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


P = pd.read_parquet(os.environ.get("GF_POOL", "data/equity/gapfader/v4/pool.parquet"))
P = P[(P.listing == "XNAS") & (P.rvol < 0.02) & np.isfinite(P.y) & P.gap_pre.notna()].copy()   # GF-93 pool: no premarket print = not on a 09:29:30 list
G = pd.read_parquet("data/equity/gapfader/universe60/gauges.parquet")[["date", "median", "share5"]]
P = P.merge(G, on="date", how="inner")
P["era"] = np.select([P.date < "2024-01-01", P.date <= "2026-09-04", P.date >= "2026-10-26"], ["2016–23", "2024–26", "live"], "between")
P = P[P.era != "between"].reset_index(drop=True)
FIT = (P.era == "2016–23").values
y = P.y.values; win = y > 0
li = np.log(np.maximum(-P.gap_cross.values, 0.005)); lo, hi = np.quantile(li[FIT], [0.01, 0.99]); li = np.clip(li, lo, hi)
LM, LS = li[FIT].mean(), li[FIT].std(); lis = (li - LM) / LS
med = 100 * P["median"].values; mlo, mhi = np.quantile(med[FIT], [0.01, 0.99]); medc = np.clip(med, mlo, mhi)
MM, MS = medc[FIT].mean(), medc[FIT].std(); meds = (medc - MM) / MS
weak = (P["median"].values <= 0) * 1.0
print("# GF-90 — breadth vs the indicative depth\n")
print(f"rows {len(P):,} on all days (fit 2016–23 {FIT.sum():,}); weak days (median pre-open gap ≤ 0) hold {weak[FIT].mean():.0%} "
      f"of the 2016–23 rows\n")

# ---- the confound: deep names per day vs breadth
D = P.groupby("date").agg(median=("median", "first"), n=("y", "size"), n7=("gap_cross", lambda s: (s <= -0.07).sum()),
                          era=("era", "first")).reset_index()
D["breadth"] = pd.cut(100 * D["median"], [-99, -1.0, -0.5, -0.25, 0.0, 0.25, 0.5, 99],
                      labels=["≤ −1", "−1…−0.5", "−0.5…−0.25", "−0.25…0", "0…+0.25", "+0.25…+0.5", "> +0.5"])
print("## the confound: names per day by breadth (the universe's median pre-open gap, %), 2016–26\n")
print(md(D.groupby("breadth", observed=False).agg(days=("n", "size"), names_per_day=("n", "mean"), indication_le_7_per_day=("n7", "mean")).reset_index(), "{:,.1f}"), "\n")
print("(the share of all rows that falls on weak days, by indicative depth, 2016–23: "
      + ", ".join(f"{lab} {weak[FIT & m].mean():.0%}" for lab, m in [("ind −3…−5 %", (P.gap_cross > -0.05).values),
                                                                         ("−5…−7 %", ((P.gap_cross <= -0.05) & (P.gap_cross > -0.07)).values),
                                                                         ("−7…−10 %", ((P.gap_cross <= -0.07) & (P.gap_cross > -0.10)).values),
                                                                         ("≤ −10 %", (P.gap_cross <= -0.10).values)]) + ")\n")

MODELS = {"M0 li": [lis], "M1 li + weak": [lis, weak], "M2 li + median gauge": [lis, meds], "M3 li + weak + li×weak": [lis, weak, lis * weak]}
NAMES = {"M0 li": ["li"], "M1 li + weak": ["li", "weak"], "M2 li + median gauge": ["li", "median (std; + = up day)"],
         "M3 li + weak + li×weak": ["li", "weak", "li × weak"]}
fits = {}
for era_lab, mask in [("fit 2016–23", FIT), ("2024–26 alone (a check)", (P.era == "2024–26").values)]:
    print(f"## {era_lab}: β (t)\n")
    rows = []
    for name, cols in MODELS.items():
        X = np.column_stack([np.ones(len(P))] + cols)[mask]
        out = {}
        for lab, yy, m, link in [("p", win[mask] * 1.0, np.ones(mask.sum(), bool), "logit"), ("W", y[mask], win[mask], "log"), ("L", -y[mask], ~win[mask], "log")]:
            out[lab] = irls(X[m], yy[m], link)
        if mask is FIT: fits[name] = out
        for i, n in enumerate(NAMES[name]):
            rows.append({"model": name, "term": n, **{f"{lab} β (t)": f"{out[lab][0][i + 1]:+.3f} ({out[lab][0][i + 1] / out[lab][1][i + 1]:+.1f})" for lab in "pWL"}})
    print(md(pd.DataFrame(rows)), "\n")

# ---- the implied mean (%) by depth, weak vs not (M1 and M3, fit 2016–23)
print("## the implied mean % at an indicative depth, on weak vs other days (fit 2016–23)\n")
rows = []
for depth in (0.04, 0.05, 0.07, 0.10, 0.15):
    z = (np.log(depth) - LM) / LS
    r = {"indication": f"−{100 * depth:g} %"}
    for name, xs in [("M1", lambda w: [1, z, w]), ("M3", lambda w: [1, z, w, z * w])]:
        out = fits["M1 li + weak" if name == "M1" else "M3 li + weak + li×weak"]
        for w, lab in [(1, "weak"), (0, "other")]:
            x = np.array(xs(w), float)
            p = 1 / (1 + np.exp(-(x @ out["p"][0]))); W = np.exp(x @ out["W"][0]); L = np.exp(x @ out["L"][0])
            r[f"{name} {lab}"] = f"{p * W - (1 - p) * L:+.2f}"
    rows.append(r)
print(md(pd.DataFrame(rows)), "\n")

# ---- model-free: M0's residual by breadth band within depth bands
X0 = np.column_stack([np.ones(len(P)), lis]); o = fits["M0 li"]
p0 = 1 / (1 + np.exp(-(X0 @ o["p"][0]))); m0 = p0 * np.exp(X0 @ o["W"][0]) - (1 - p0) * np.exp(X0 @ o["L"][0])
P["resid"] = y - m0
P["breadth"] = pd.cut(100 * P["median"], [-99, -1.0, -0.5, -0.25, 0.0, 0.25, 0.5, 99],
                      labels=["≤ −1", "−1…−0.5", "−0.5…−0.25", "−0.25…0", "0…+0.25", "+0.25…+0.5", "> +0.5"])
P["depth"] = pd.cut(-P.gap_cross, [-1, 0.05, 0.07, 0.10, 1], labels=["ind > −5 %", "ind −5…−7 %", "ind −7…−10 %", "ind ≤ −10 %"])
print("## the depth-only model's residual (realised − predicted mean, %) by breadth band, within depth bands (n)\n")
for era in ["2016–23", "2024–26"]:
    Z = P[P.era == era]
    T = Z.groupby(["depth", "breadth"], observed=False).resid.agg(["mean", "size"])
    out = T.apply(lambda r: "" if r["size"] < 20 else f"{r['mean']:+.2f} ({int(r['size'])})", axis=1).unstack()
    print(f"### {era}\n"); print(md(out.reset_index()), "\n")
Z = P[P.era == "live"]
print(f"live (12 weak + {Z[Z['median'] > 0].date.nunique()} other days): residual weak {Z[Z['median'] <= 0].resid.mean():+.2f} ({(Z['median'] <= 0).sum()}), "
      f"other {Z[Z['median'] > 0].resid.mean():+.2f} ({(Z['median'] > 0).sum()})\n")
