"""GapFader GF-89 — does only the 0 % differential matter? Binary steps at 0.5 / 1 / 2 / 3 % (user 2026-12-06: "try putting some
binary variables for differentials at 0.5,1,2,3% and see if the conclusions still hold that only the 0% differential
matters. It's hard to represent the differentials in log space, so I want to make sure of this.").

GF-88's data and machinery (the pool of GF-87, share (0%) ≥ 50 % days; logit p, log-link W and L by IRLS, fit 2016–23).
THE TERMS: li = ln(depth at the indication) (standardised) + STEP FLAGS on diff = the indication / the pre-open − 1:
  up   diff > 0 (the indication above the pre-open)
  s05  diff ≤ −0.5 %    s1  diff ≤ −1 %    s2  diff ≤ −2 %    s3  diff ≤ −3 %
  (nested: a name at −2.5 % has s05 = s1 = s2 = 1; each flag's β is the step at its threshold, the base being 0 … −0.5 %)
Standard errors from the Fisher information. Also a model-free check: the RESIDUAL of the depth-only model (M0) by
differential band — if the differential adds nothing below 0, the residual is flat across the negative bands.
    cd research && python3 -u scripts/equity/gapfader_v4_flags.py > data/equity/gapfader/v4_flags.md 2> logs/gapfader_v4_flags.log; echo exit $?
"""
import os
import numpy as np, pandas as pd


def md(df, f="{:,.3f}"):
    cols = list(df.columns); o = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        o.append("| " + " | ".join(f.format(v) if isinstance(v, float) else str(v) for v in r) + " |")
    return "\n".join(o)


def irls(X, y, link, it=200):
    """the coefficients and their standard errors (the inverse Fisher information; for the log link the dispersion is
    estimated, a quasi-Poisson-style scale on the positive amounts)"""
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
    if link == "logit":
        mu = 1 / (1 + np.exp(-eta)); w = mu * (1 - mu); phi = 1.0
    else:
        mu = np.exp(eta); w = mu; phi = np.sum((y - mu) ** 2 / mu) / (len(y) - X.shape[1])
    cov = phi * np.linalg.inv((X * w[:, None]).T @ X)
    return b, np.sqrt(np.diag(cov))


P = pd.read_parquet(os.environ.get("GF_POOL", "data/equity/gapfader/v4/pool.parquet"))
P = P[(P.listing == "XNAS") & (P.rvol < 0.02) & np.isfinite(P.y) & P.gap_pre.notna()].copy()   # GF-93 pool: no premarket print = not on a 09:29:30 list
G = pd.read_parquet("data/equity/gapfader/universe60/gauges.parquet")[["date", "median"]]
P = P.merge(G, on="date", how="left")
P = P[P["median"] <= 0].copy()
P["era"] = np.select([P.date < "2024-01-01", P.date <= "2026-09-04", P.date >= "2026-10-26"], ["2016–23", "2024–26", "live"], "between")
P = P[P.era != "between"].reset_index(drop=True)
FIT = (P.era == "2016–23").values
y = P.y.values; win = y > 0
d = P["diff"].values
li = np.log(np.maximum(-P.gap_cross.values, 0.005))
lo, hi = np.quantile(li[FIT], [0.01, 0.99]); li = np.clip(li, lo, hi); li = (li - li[FIT].mean()) / li[FIT].std()
FLAG = {"up (diff > 0)": d > 0, "s05 (≤ −0.5 %)": d <= -0.005, "s1 (≤ −1 %)": d <= -0.01, "s2 (≤ −2 %)": d <= -0.02, "s3 (≤ −3 %)": d <= -0.03}
print("# GF-89 — the differential as STEP flags at 0 / −0.5 / −1 / −2 / −3 %, on top of the indicative depth\n")
print(f"rows {len(P):,} (share (0%) ≥ 50 %), fit 2016–23 {FIT.sum():,}; the share of rows in each differential band (2016–23): "
      + ", ".join(f"{k} {v[FIT].mean():.0%}" for k, v in FLAG.items()) + "\n")


def fit_all(cols, names, mask):
    X = np.column_stack([np.ones(mask.sum())] + [c[mask] for c in cols])
    out = {}
    for lab, yy, m, link in [("p", win[mask] * 1.0, np.ones(mask.sum(), bool), "logit"), ("W", y[mask], win[mask], "log"), ("L", -y[mask], ~win[mask], "log")]:
        b, se = irls(X[m], yy[m], link)
        out[lab] = (b, se)
    rows = []
    for i, n in enumerate(["intercept"] + names):
        rows.append({"term": n, **{f"{lab} β (t)": f"{out[lab][0][i]:+.3f} ({out[lab][0][i] / out[lab][1][i]:+.1f})" for lab in "pWL"}})
    return out, rows


cols = [li] + [v.astype(float) for v in FLAG.values()]
names = ["li (indicative depth, std)"] + list(FLAG)
for era_lab, mask in [("fit 2016–23", FIT), ("2024–26 (refit on it alone — a check, not a test)", (P.era == "2024–26").values),
                      ("2016–26 together", (P.era != "live").values)]:
    out, rows = fit_all(cols, names, mask)
    print(f"## {era_lab}: β (t)\n"); print(md(pd.DataFrame(rows)), "\n")
    # the implied mean (%) per band at the median depth (li = 0): base band 0 … −0.5 %
    X0 = {"0 … +∞ (up)": [1, 0, 1, 0, 0, 0, 0], "0 … −0.5 %": [1, 0, 0, 0, 0, 0, 0], "−0.5 … −1 %": [1, 0, 0, 1, 0, 0, 0],
          "−1 … −2 %": [1, 0, 0, 1, 1, 0, 0], "−2 … −3 %": [1, 0, 0, 1, 1, 1, 0], "< −3 %": [1, 0, 0, 1, 1, 1, 1]}
    r = {}
    for k, x in X0.items():
        x = np.array(x, float)
        p = 1 / (1 + np.exp(-(x @ out["p"][0]))); W = np.exp(x @ out["W"][0]); L = np.exp(x @ out["L"][0])
        r[k] = f"{p * W - (1 - p) * L:+.2f}"
    print("implied mean % at the median indicative depth, by differential band: " + " · ".join(f"{k} {v}" for k, v in r.items()) + "\n")

# the model-free check: M0's residual by differential band
X = np.column_stack([np.ones(len(P)), li])
bp, _ = irls(X[FIT], win[FIT] * 1.0, "logit"); bw, _ = irls(X[FIT & win], y[FIT & win], "log"); bl, _ = irls(X[FIT & ~win], -y[FIT & ~win], "log")
p = 1 / (1 + np.exp(-(X @ bp))); m0 = p * np.exp(X @ bw) - (1 - p) * np.exp(X @ bl)
P["resid"] = y - m0
P["dband"] = pd.cut(P["diff"], [-1, -0.03, -0.02, -0.01, -0.005, 0.0, 0.005, 0.01, 1],
                    labels=["< −3", "−3…−2", "−2…−1", "−1…−0.5", "−0.5…0", "0…+0.5", "+0.5…+1", "> +1"], right=False)
print("## the depth-only model's RESIDUAL (realised − predicted mean, %) by differential band — flat below 0 = nothing to add\n")
rows = []
for era in ["2016–23", "2024–26", "live"]:
    Z = P[P.era == era]
    g = Z.groupby("dband", observed=False).resid
    rows.append({"era": era, **{str(k): f"{v.mean():+.2f} ({len(v)})" if len(v) >= 15 else "" for k, v in g}})
print(md(pd.DataFrame(rows)), "\n")
# the same, deep indications only (≤ −7 %), where the trades are
rows = []
for era in ["2016–23", "2024–26"]:
    Z = P[(P.era == era) & (P.gap_cross <= -0.07)]
    g = Z.groupby("dband", observed=False).resid
    rows.append({"era": era + ", indication ≤ −7 %", **{str(k): f"{v.mean():+.2f} ({len(v)})" if len(v) >= 15 else "" for k, v in g}})
print(md(pd.DataFrame(rows)), "\n")
