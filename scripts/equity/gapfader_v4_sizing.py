"""GapFader GF-87 — v4's ENTRY and SIZING: the pure gap at the indication, or the indication against the pre-open price?
(user 2026-12-06: "Would we be better of sizing based on the 9:29:55 indicative price as a pure gap, or should we use the
difference between the pre-open price and the indicative price as our sizing feature. If we go with the latter, we should
figure out how the gap size affects it. Maybe we'd be better of raising the threshold to -5 or even -4% and combine that
with the larger differential.")

DATA: data/equity/gapfader/v4/pool.parquet (gapfader_v4data.py): Nasdaq (v4 is Nasdaq only, user 12-06), dv60_med ≥ $10M,
premarket rvol < 0.02, the pre-open gap ≤ −3 %, half-days out. Every name ENTERED AT THE CROSS (the limit at the indication
+ 1 % fills ~all, GF-85) and scored from it: y = the target ½ way to the previous close if lit prints cover $1,500 above it
(09:30:01..10:00), else the $5k VWAP from 10:00; minus 0.40c/sh.
THE FEATURES (all knowable at 09:29:55 — the cross stands in for the 09:29:55 indication: on the 22 NOII days the two agree
to a median 0.00 %, |err| p90 ~0.5 % on ≥ $10M gap-downs):
  g_pre   the pre-open gap: the 1s VWAP 09:28:30..09:29:30 / the previous close − 1
  g_ind   the gap AT THE INDICATION (cross / previous close − 1) — "the pure gap"
  diff    the indication against the pre-open price (cross / pre − 1); < 0 = the auction prices it below the pre-open
THE GATE share (0%) ≥ 50 %: the universe's median pre-open gap ≤ 0 (GF-83's gauges).
⭐ ROBUSTNESS: every selection and size is recomputed with the stand-in perturbed by the NOII error (near at 09:29:55 /
the cross − 1, resampled from the ≥ $10M gap-downs of the 22 ITCH days) — the trade still enters at the true cross.
Metrics (user): trades, net (unit-%), PF, profitable days / weeks / months; fitted on 2016–23, read on 2024–26 and live.
    cd research && python3 -u scripts/equity/gapfader_v4_sizing.py > data/equity/gapfader/v4_sizing.md 2> logs/gapfader_v4_sizing.log; echo exit $?
"""
import os
import numpy as np, pandas as pd

rng = np.random.default_rng(7)


def pf(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]; l = -x[x < 0].sum(); return x[x > 0].sum() / l if l else np.inf


def md(df, f="{:,.2f}"):
    cols = list(df.columns); o = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        o.append("| " + " | ".join(f.format(v) if isinstance(v, float) else str(v) for v in r) + " |")
    return "\n".join(o)


P = pd.read_parquet(os.environ.get("GF_POOL", "data/equity/gapfader/v4/pool.parquet"))
P = P[(P.listing == "XNAS") & (P.rvol < 0.02) & np.isfinite(P.y) & P.gap_pre.notna()].copy()   # GF-93 pool: no premarket print = not on a 09:29:30 list
G = pd.read_parquet("data/equity/gapfader/universe60/gauges.parquet")[["date", "median"]]
P = P.merge(G, on="date", how="left")
P["gate"] = P["median"] <= 0
P["g_pre"] = P.gap_pre; P["g_ind"] = P.gap_cross
P["era"] = np.select([P.date < "2024-01-01", P.date <= "2026-09-04", P.date >= "2026-10-26"], ["2016–23", "2024–26", "live"], "between")
P["week"] = pd.to_datetime(P.date).dt.strftime("%G-W%V"); P["month"] = P.date.str[:7]
E = pd.read_parquet("data/equity/gapfader/noii/all.parquet")
E = E[~E.proxy & (E.dv60_med >= 1e7) & (E.gap_pre <= -0.05)]
err = (E["near_09:29:55"] / E.cross_px - 1).dropna().values          # the indication's error against the cross
print("# GF-87 — v4's entry and sizing: the pure gap at the indication vs the indication against the pre-open price\n")
print(f"pool: Nasdaq, dv60_med ≥ $10M, rvol < 0.02, the pre-open gap ≤ −3 %: {len(P):,} names on {P.date.nunique():,} days "
      f"({P.gate.mean():.0%} of them on share (0%) ≥ 50 % days); entered at the cross; hit the target {P.hit.mean():.0%}\n")
print(f"the stand-in's error (NOII near at 09:29:55 vs the cross, {len(err)} ≥ $10M gap-downs): median {100 * np.median(err):+.2f} %, "
      f"|err| p90 {100 * np.quantile(abs(err), .9):.2f} %\n")

# ---------------------------------------------------------------- 1. the grid: the pre-open gap × the differential
GB = [-1.0, -0.15, -0.10, -0.07, -0.05, -0.04, -0.03]
GL = ["< −15", "−15…−10", "−10…−7", "−7…−5", "−5…−4", "−4…−3"]
DB = [-1.0, -0.04, -0.02, -0.01, -0.005, 0.0, 0.01, 1.0]
DL = ["< −4", "−4…−2", "−2…−1", "−1…−0.5", "−0.5…0", "0…+1", "> +1"]
P["gband"] = pd.cut(P.g_pre, GB, labels=GL, right=True)
P["dband"] = pd.cut(P["diff"], DB, labels=DL, right=False)


def grid(Z, what, title):
    T = Z.groupby(["gband", "dband"], observed=False).y.agg(lambda s: what(s)).unstack()
    N = Z.groupby(["gband", "dband"], observed=False).size().unstack()
    out = T.copy().astype(object)
    for i in T.index:
        for j in T.columns:
            out.loc[i, j] = "" if N.loc[i, j] < 15 else f"{T.loc[i, j]:+.2f} ({N.loc[i, j]})" if what is np.mean else f"{T.loc[i, j]:.2f} ({N.loc[i, j]})"
    print(f"### {title}\n")
    print(md(out.reset_index().rename(columns={"gband": "pre-open gap % \\ diff %"})), "\n")


print("## 1. the mean trade (%) by the pre-open gap × the indication vs the pre-open price (diff); (n); cells under 15 blank\n")
for era in ["2016–23", "2024–26"]:
    for gname, gm in [("all days", P.gate | ~P.gate), ("share (0%) ≥ 50 %", P.gate)]:
        grid(P[(P.era == era) & gm], np.mean, f"{era}, {gname}: mean trade %")
grid(P[P.era.isin(["2016–23", "2024–26"]) & P.gate], pf, "2016–26, share (0%) ≥ 50 %: PF")

# ---------------------------------------------------------------- 2. what explains the trade: OLS on 2016–23
print("## 2. what explains the trade: least squares on 2016–23 (y in %, the features in %), read on 2024–26\n")
rows = []
for gname, gm in [("all days", P.gate | ~P.gate), ("share (0%) ≥ 50 %", P.gate)]:
    F = P[(P.era == "2016–23") & gm]; O = P[(P.era == "2024–26") & gm]
    for name, cols in [("g_ind", ["g_ind"]), ("g_pre", ["g_pre"]), ("diff", ["diff"]), ("g_pre + diff", ["g_pre", "diff"]),
                       ("g_ind + diff", ["g_ind", "diff"])]:
        X = np.column_stack([np.ones(len(F))] + [100 * F[c].values for c in cols]); yy = F.y.values
        b, *_ = np.linalg.lstsq(X, yy, rcond=None)
        res = yy - X @ b; s2 = res @ res / (len(yy) - X.shape[1]); se = np.sqrt(np.diag(s2 * np.linalg.inv(X.T @ X)))
        Xo = np.column_stack([np.ones(len(O))] + [100 * O[c].values for c in cols])
        po = Xo @ b; r_oos = np.corrcoef(po, O.y.values)[0, 1]
        rows.append({"days": gname, "model": name, "coef (per 1 pp)": " · ".join(f"{c} {b[i + 1]:+.3f} (t {b[i + 1] / se[i + 1]:+.1f})" for i, c in enumerate(cols)),
                     "R² fit": 1 - res @ res / ((yy - yy.mean()) @ (yy - yy.mean())), "corr 2024–26": r_oos})
print(md(pd.DataFrame(rows), "{:.4f}"), "\n")

# ---------------------------------------------------------------- 3. the systems
def metrics(Z):
    pl = Z.units * Z.y
    dd, ww, mm = pl.groupby(Z.date).sum(), pl.groupby(Z.week).sum(), pl.groupby(Z.month).sum()
    return {"trades": len(Z), "units/day": Z.units.groupby(Z.date).sum().mean() if len(Z) else np.nan, "net": pl.sum(),
            "per unit %": pl.sum() / Z.units.sum() if len(Z) else np.nan, "PF": pf(pl),
            "days +": f"{(dd > 0).mean():.0%}", "weeks +": f"{(ww > 0).mean():.0%}", "months +": f"{(mm > 0).mean():.0%} of {len(mm)}"}


def systems(Z):
    """(name, entry mask, units) — units scaled so a −5 % gap / a −1 % differential is 1"""
    S = {}
    for T in (-0.03, -0.04, -0.05, -0.07):
        S[f"A pure gap: g_ind ≤ {T:.0%}, units = −g_ind / 5 %"] = (Z.g_ind <= T, -Z.g_ind / 0.05)
    for T in (-0.05, -0.07):
        S[f"B pre-open: g_pre ≤ {T:.0%}, units = −g_pre / 5 %"] = (Z.g_pre <= T, -Z.g_pre / 0.05)
    for T in (-0.03, -0.04, -0.05, -0.07):
        for D in (0.0, -0.01):
            S[f"C diff: g_pre ≤ {T:.0%} & diff ≤ {D:.0%}, units = 1 + (−diff / 1 %)"] = ((Z.g_pre <= T) & (Z["diff"] <= D), 1 - Z["diff"] / 0.01)
    for T in (-0.04, -0.05, -0.07):
        S[f"D both: g_pre ≤ {T:.0%} & diff ≤ 0, units = −g_ind / 5 %"] = ((Z.g_pre <= T) & (Z["diff"] <= 0), -Z.g_ind / 0.05)
    return S


def noisy(Z):
    e = rng.choice(err, len(Z))
    Z = Z.copy(); ind = Z.cross_px * (1 + e)
    Z["g_ind"] = ind / Z.pc_total - 1; Z["diff"] = ind / Z.pre - 1
    return Z


print("## 3. the systems (units: a −5 % gap or a −1 % differential = 1; no daily cap), on share (0%) ≥ 50 % days\n")
for era in ["2016–23", "2024–26", "live"]:
    Z = P[(P.era == era) & P.gate]
    rows = []
    for name, (m, u) in systems(Z).items():
        rows.append({"system": name, **metrics(Z[m].assign(units=u[m]))})
    print(f"### {era}\n"); print(md(pd.DataFrame(rows)), "\n")
print("## 4. the same with the stand-in perturbed by the NOII error (selection and units only; 2016–26; mean of 20 draws)\n")
Z0 = P[P.era.isin(["2016–23", "2024–26"]) & P.gate]
acc = {}
for k in range(20):
    Z = noisy(Z0)
    for name, (m, u) in systems(Z).items():
        r = metrics(Z[m].assign(units=u[m]))
        a = acc.setdefault(name, {"net": [], "per unit %": [], "PF": []})
        for key in a: a[key].append(r[key])
clean = {name: metrics(Z0[m].assign(units=u[m])) for name, (m, u) in systems(Z0).items()}
print(md(pd.DataFrame([{"system": n, "net clean": clean[n]["net"], "net noisy": np.mean(a["net"]), "per unit clean": clean[n]["per unit %"],
                        "per unit noisy": np.mean(a["per unit %"]), "PF clean": clean[n]["PF"], "PF noisy": np.mean(a["PF"])}
                       for n, a in acc.items()])), "\n")
