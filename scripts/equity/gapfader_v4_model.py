"""GapFader GF-88 — the v4 MODEL: win rate, mean win and mean loss from the pre-open gap, the indicative gap and their
differential; the gate on the MEAN RETURN (user 2026-12-06: "Could we come up with a linear model that using both of those
features when determining the mean win, loss and winrate like the other models do? We should be gating on the mean return.
There is no need to have a -7% gap with a shallow indicative price differential as the threshold when -4 or -3% with a deep
indicative price differential would do just as well." — "does a pre-open gap of let's say -6% with an indicative price of -9%
do better than a pre-open gap of -9% and the indicative price of -9%" — "Maybe we should use 3 features: pre-open gap %,
indicative price % and the differential between them and see what the sizing model says about how much each feature is worth").

THE THREE FEATURES ARE TWO: in logs ln(1 + ind) = ln(1 + pre) + ln(1 + diff) EXACTLY, so any two fix the third and a model
cannot share weight among all three (the design matrix is singular). Fitted on two — the INDICATIVE depth and the
DIFFERENTIAL — and translated: a coefficient pair on (ind, diff) is the same model as (pre, diff) with
β_pre = β_ind and β_diff' = β_diff + β_ind, and as (pre, ind) with β_pre = −β_diff, β_ind' = β_ind + β_diff (log units).

DATA: GF-87's pool (v4/pool.parquet): Nasdaq, dv60_med ≥ $10M, rvol < 0.02, the pre-open gap ≤ −3 % (the pool's floor:
a shallower pre-open with a deep indication is NOT in it), share (0%) ≥ 50 % days; entered at the actual cross; the cross
stands in for the 09:29:55 indication (GF-85/87: the NOII error moves nothing).
THE MODEL (GF-78's machinery): logit p (the win rate), log-link W (the mean win), log-link L (the mean loss), by IRLS on
standardised terms (winsorised 1/99 %, fit 2016–23); mean = p W − (1 − p) L; PF−1 = p W / ((1 − p) L) − 1.
  terms  li = ln(depth at the indication), depth = max(−ind, 0.5 %) · dn = min(ln(1 + diff), 0) · dp = max(ln(1 + diff), 0)
         (the differential split at 0: below the pre-open it pays, above it loses — GF-87's grid)
THE GATE: the predicted mean ≥ m; units = PF−1 (user: pf1 sizing, unclipped) scaled to mean 1 on 2016–23's gated-in trades.
    cd research && python3 -u scripts/equity/gapfader_v4_model.py > data/equity/gapfader/v4_model.md 2> logs/gapfader_v4_model.log; echo exit $?
"""
import os
import numpy as np, pandas as pd


def pf(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]; l = -x[x < 0].sum(); return x[x > 0].sum() / l if l else np.inf


def md(df, f="{:,.2f}"):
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


P = pd.read_parquet(os.environ.get("GF_POOL", "data/equity/gapfader/v4/pool.parquet"))
P = P[(P.listing == "XNAS") & (P.rvol < 0.02) & np.isfinite(P.y) & P.gap_pre.notna()].copy()   # GF-93 pool: no premarket print = not on a 09:29:30 list
G = pd.read_parquet("data/equity/gapfader/universe60/gauges.parquet")[["date", "median"]]
P = P.merge(G, on="date", how="left")
P = P[P["median"] <= 0].copy()                                     # share (0%) ≥ 50 %
P["era"] = np.select([P.date < "2024-01-01", P.date <= "2026-09-04", P.date >= "2026-10-26"], ["2016–23", "2024–26", "live"], "between")
P = P[P.era != "between"].reset_index(drop=True)
P["week"] = pd.to_datetime(P.date).dt.strftime("%G-W%V"); P["month"] = P.date.str[:7]
P["ind"] = P.gap_cross; P["pre_g"] = P.gap_pre
FIT = (P.era == "2016–23").values
y = P.y.values; win = y > 0

ld = np.log(1 + P["diff"].values)
RAW = {"li": np.log(np.maximum(-P.ind.values, 0.005)), "lp": np.log(np.maximum(-P.pre_g.values, 0.005)),
       "dn": np.minimum(ld, 0), "dp": np.maximum(ld, 0)}
lims = {k: np.quantile(v[FIT], [0.01, 0.99]) for k, v in RAW.items()}
mom = {k: (np.clip(v, *lims[k])[FIT].mean(), np.clip(v, *lims[k])[FIT].std()) for k, v in RAW.items()}


def design(terms, raw=RAW):
    return np.column_stack([np.ones(len(next(iter(raw.values()))))] + [(np.clip(raw[t], *lims[t]) - mom[t][0]) / mom[t][1] for t in terms])


MODELS = {"M0 depth at the indication only (the pure gap)": ["li"], "M1 depth at the PRE-OPEN only": ["lp"],
          "M2 indication + differential (split at 0)": ["li", "dn", "dp"], "M3 pre-open + differential (split at 0)": ["lp", "dn", "dp"]}
fits, pred = {}, {}
print("# GF-88 — the v4 model: win rate, mean win, mean loss from the indicative depth and the differential\n")
print(f"rows (share (0%) ≥ 50 % days): {len(P):,} — fit 2016–23 {FIT.sum():,}, 2024–26 {(P.era == '2024–26').sum():,}, live {(P.era == 'live').sum():,}\n")
print("## the coefficients (standardised terms; p = logit, W / L = log link)\n")
for name, terms in MODELS.items():
    X = design(terms)
    bp = irls(X[FIT], win[FIT] * 1.0, "logit"); bw = irls(X[FIT & win], y[FIT & win], "log"); bl = irls(X[FIT & ~win], -y[FIT & ~win], "log")
    fits[name] = (terms, bp, bw, bl)
    p = 1 / (1 + np.exp(-(X @ bp))); W = np.exp(X @ bw); L = np.exp(X @ bl)
    pred[name] = (p * W - (1 - p) * L, p * W / ((1 - p) * L) - 1)
    print(f"- **{name}**: terms {terms}")
    print(f"  p {np.round(bp, 3).tolist()} · W {np.round(bw, 3).tolist()} · L {np.round(bl, 3).tolist()}")
print()

# --- what each of the three is worth: M2's effect on the predicted mean of moving each feature by 1 pp, the other fixed
print("## what each feature is worth (M2, at the median gated trade; the change of the predicted mean %)\n")
terms, bp, bw, bl = fits["M2 indication + differential (split at 0)"]


def m2(ind, pre):
    diff = (1 + ind) / (1 + pre) - 1; l = np.log(1 + diff)
    raw = {"li": np.log(np.maximum(-np.atleast_1d(ind), 0.005)), "dn": np.minimum(np.atleast_1d(l), 0), "dp": np.maximum(np.atleast_1d(l), 0)}
    X = design(terms, raw)
    p = 1 / (1 + np.exp(-(X @ bp))); W = np.exp(X @ bw); L = np.exp(X @ bl)
    return p * W - (1 - p) * L, p, W, L, p * W / ((1 - p) * L) - 1


rows = []
for pre, ind in [(-0.04, -0.04), (-0.04, -0.06), (-0.04, -0.08), (-0.05, -0.05), (-0.05, -0.07), (-0.06, -0.06), (-0.06, -0.09),
                 (-0.07, -0.07), (-0.07, -0.09), (-0.09, -0.09), (-0.09, -0.12), (-0.12, -0.12), (-0.06, -0.05), (-0.09, -0.08)]:
    m, p, W, L, k = m2(ind, pre)
    rows.append({"pre-open %": 100 * pre, "indication %": 100 * ind, "diff %": 100 * ((1 + ind) / (1 + pre) - 1),
                 "win rate": float(p[0]), "mean win %": float(W[0]), "mean loss %": float(L[0]), "mean %": float(m[0]), "PF−1": float(k[0])})
print(md(pd.DataFrame(rows)), "\n")

# --- the user's question, realised: the same indication, a shallower pre-open (a bigger differential) vs the same pre-open
print("## the same indicative gap, different pre-open gaps — realised (mean % · PF · n)\n")
IB = [(-0.11, -0.08, "ind −11…−8 %"), (-0.08, -0.06, "ind −8…−6 %"), (-0.06, -0.045, "ind −6…−4.5 %")]
PB = [(-0.20, -0.08), (-0.08, -0.065), (-0.065, -0.05), (-0.05, -0.03)]
rows = []
for lo, hi, lab in IB:
    for era in ["2016–23", "2024–26"]:
        r = {"indication": lab, "era": era}
        for plo, phi in PB:
            Z = P[(P.era == era) & (P.ind > lo) & (P.ind <= hi) & (P.pre_g > plo) & (P.pre_g <= phi)]
            r[f"pre {100 * plo:.1f}…{100 * phi:.1f} %"] = "" if len(Z) < 15 else f"{Z.y.mean():+.2f} · {pf(Z.y):.2f} · {len(Z)}"
        rows.append(r)
print(md(pd.DataFrame(rows)), "\n")

# --- out of sample: calibration and the gate
print("## calibration, 2024–26 (quintiles of the predicted mean: predicted / realised %)\n")
rows = []
for name, (m, k) in pred.items():
    t = P.assign(m=m)[P.era == "2024–26"]
    q = pd.qcut(t.m.rank(method="first"), 5, labels=False)
    rows.append({"model": name, **{f"Q{i + 1}": f"{t.m[q == i].mean():+.2f} / {t.y[q == i].mean():+.2f}" for i in range(5)},
                 "Q5 − Q1 realised": t.y[q == 4].mean() - t.y[q == 0].mean()})
print(md(pd.DataFrame(rows)), "\n")


def metrics(Z):
    pl = Z.units * Z.y
    dd, ww, mm = pl.groupby(Z.date).sum(), pl.groupby(Z.week).sum(), pl.groupby(Z.month).sum()
    return {"trades": len(Z), "units/day": Z.units.groupby(Z.date).sum().mean() if len(Z) else np.nan, "net": pl.sum(),
            "per unit %": pl.sum() / Z.units.sum() if len(Z) else np.nan, "PF": pf(pl), "days +": f"{(dd > 0).mean():.0%}",
            "weeks +": f"{(ww > 0).mean():.0%}", "months +": f"{(mm > 0).mean():.0%} of {len(mm)}"}


print("## the gate on the predicted mean (units = PF−1, mean 1 on 2016–23's gated-in trades; no daily cap)\n")
rows = []
for name in ["M0 depth at the indication only (the pure gap)", "M2 indication + differential (split at 0)", "M3 pre-open + differential (split at 0)"]:
    m, k = pred[name]
    for gate in (0.25, 0.5, 0.75, 1.0, 1.5):
        sel = m >= gate
        scale = k[sel & FIT].mean()
        Z = P.assign(units=k / scale)
        for era in ["2016–23", "2024–26", "live"]:
            rows.append({"model": name.split(" ")[0], "mean ≥": gate, "era": era, **metrics(Z[sel & (P.era == era).values])})
R = pd.DataFrame(rows)
for era in ["2016–23", "2024–26", "live"]:
    print(f"### {era}\n"); print(md(R[R.era == era].drop(columns="era")), "\n")
# where the M2 gate lets trades in: the pre-open gap of the gated-in trades
m, k = pred["M2 indication + differential (split at 0)"]
print("## where M2's gate (mean ≥ 0.75 %) takes its trades from: the pre-open band × the differential band (count, 2016–26)\n")
S = P[(m >= 0.75)].copy()
S["pre band"] = pd.cut(S.pre_g, [-1, -0.10, -0.07, -0.05, -0.04, -0.03], labels=["< −10", "−10…−7", "−7…−5", "−5…−4", "−4…−3"])
S["diff band"] = pd.cut(S["diff"], [-1, -0.04, -0.02, -0.01, -0.005, 0.0, 1], labels=["< −4", "−4…−2", "−2…−1", "−1…−0.5", "−0.5…0", "> 0"], right=False)
print(md(S.groupby(["pre band", "diff band"], observed=False).size().unstack().reset_index(), "{:,.0f}"), "\n")
