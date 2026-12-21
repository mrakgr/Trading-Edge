"""GapFader GF-107 — the GAP-UP SHORT: v4's features turned around (user 2026-12-20: "see if shorting large gaps upwards works
as a mean reversion strategy. Does it work better when the market is up based on the median open feature? ... go over all the
features that GapFaderV4 has on the long side and invert them to get the short side features").

DATA: gapfader_short_data.py's pool (v4s): a short SOLD AT THE CROSS; y = v4 live's exit mirrored (a resting cover at the
previous close, else the $5k VWAP from 10:00), minus 0.40 c/sh. v4's filters: Nasdaq, rvol < 0.02, a premarket print,
stocks on the day.
v4's features, inverted:
  li      ln(the cross gap UP), clipped 1/99 %, standardised
  strong  the universe's MEDIAN premarket gap at 09:29:25 ≥ 0 (v4's weak = the median ≤ 0) — two versions, the exact mirror
          share_up ≥ 50 % (flat names count as up) and the strict one med_gap > 0
  dm      max(−ln(1 + diff), 0): the cross BELOW the pre-open (v4's dp: the cross above it, the auction refusing the gap)
The models (logit p, log-link W and L by IRLS; fit 2016–23), gate on the predicted mean, units = PF−1, daily cap 10 — v4's book.
    cd research && python3 -u scripts/equity/gapfader_short_model.py > data/equity/gapfader/v4s/short_model.md 2> logs/gapfader_short_model.log; echo exit $?
"""
import os
import numpy as np, pandas as pd, duckdb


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
        if np.max(np.abs(bn - b)) < 1e-10: b = bn; break
        b = bn
    eta = X @ b
    if link == "logit": mu = 1 / (1 + np.exp(-eta)); w = mu * (1 - mu); phi = 1.0
    else: mu = np.exp(eta); w = mu; phi = np.sum((y - mu) ** 2 / mu) / (len(y) - X.shape[1])
    return b, np.sqrt(np.diag(phi * np.linalg.inv((X * w[:, None]).T @ X)))


def pf(x):
    x = np.asarray(x); g, l = x[x > 0].sum(), -x[x < 0].sum()
    return np.inf if l == 0 else g / l


def cell(y, nmin=10):
    y = np.asarray(y); y = y[np.isfinite(y)]
    return f"{y.mean():+.2f} · {pf(y):.2f} · {len(y)}" if len(y) >= nmin else (f"({len(y)})" if len(y) else "")


ALL = pd.read_parquet(os.environ.get("GF_POOL", "data/equity/gapfader/v4s/pool.parquet"))
ALL = ALL[np.isfinite(ALL.y) & ALL.gap_pre.notna()].copy()
ty = duckdb.sql("SELECT ticker, from_date, to_date FROM 'data/v2/ticker_types.parquet' WHERE is_stock").df()
_c = duckdb.connect(); _c.register("P0", ALL[["ticker", "date"]].drop_duplicates()); _c.register("ty", ty)
ok = _c.execute("""SELECT P0.ticker, P0.date FROM P0 WHERE EXISTS (SELECT 1 FROM ty WHERE ty.ticker = P0.ticker
                   AND CAST(P0.date AS DATE) BETWEEN ty.from_date AND coalesce(ty.to_date, DATE '2100-01-01'))""").df()
ALL = ALL.merge(ok, on=["ticker", "date"], how="inner")
G = pd.read_parquet("data/equity/gapfader/universe60/gauges_short_loo_cs.parquet")
ALL = ALL.merge(G, on="date", how="inner")
ALL["era"] = np.select([ALL.date < "2024-01-01", ALL.date <= "2026-09-04", ALL.date >= "2026-10-26"], ["2016–23", "2024–26", "live"], "between")
ALL = ALL[ALL.era != "between"].reset_index(drop=True)
ALL["year"] = ALL.date.str[:4]; ALL["week"] = pd.to_datetime(ALL.date).dt.strftime("%G-W%V"); ALL["month"] = ALL.date.str[:7]
ALL["band"] = pd.cut(ALL.gap_cross, [0.03, 0.05, 0.07, 0.10, 0.15, 0.25, 0.50, 99],
                     labels=["+3…5", "+5…7", "+7…10", "+10…15", "+15…25", "+25…50", "≥ +50"], right=False)
ALL["strong_eq"] = ALL.share_up >= 50
ALL["strong"] = ALL.med_gap > 1e-6
ERAS = ["2016–23", "2024–26", "live"]

P = ALL[(ALL.listing == "XNAS") & (ALL.rvol < 0.02)].reset_index(drop=True)
print("# GF-107 — the gap-up short: v4 turned around\n")
print(f"pool (stocks, a premarket print, all listings, rvol < 0.25): {len(ALL):,}; v4's cut (Nasdaq, rvol < 0.02): {len(P):,} "
      f"on {P.date.nunique():,} days (2016–23 {(P.era == '2016–23').sum():,}; 2024–26 {(P.era == '2024–26').sum():,}; live {(P.era == 'live').sum():,})\n")
print("Cells: mean % · PF (equal weight) · n. A short sold at the cross; costs 0.40 c/sh; no borrow fee.\n")

print("## 1. by the cross gap — the exit v4 uses live (cover at the previous close, else the 10:00 $5k VWAP)\n")
rows = []
for b, g in P.groupby("band", observed=False):
    rows.append({"cross gap": b, **{e: cell(g[g.era == e].y) for e in ERAS}})
print(md(pd.DataFrame(rows)), "\n")

print("## 2. the market: the universe's median premarket gap (strong = med_gap > 0, 'eq' = share at/above ≥ 50 %), 2016–26\n")
rows = []
for b, g in P[P.era != "live"].groupby("band", observed=False):
    rows.append({"cross gap": b, "strong": cell(g[g.strong].y), "not strong": cell(g[~g.strong].y),
                 "strong (eq)": cell(g[g.strong_eq].y), "not strong (eq)": cell(g[~g.strong_eq].y)})
print(md(pd.DataFrame(rows)), "\n")
P["mg"] = pd.cut(P.med_gap, [-1, -0.005, -0.002, 0, 0.002, 0.005, 1], labels=["< −0.5 %", "−0.5…−0.2", "−0.2…0", "0…+0.2", "+0.2…+0.5", "> +0.5 %"])
rows = []
for k, g in P[P.era != "live"].groupby("mg", observed=False):
    rows.append({"median gap": k, "days": g.date.nunique(), "+3…7 %": cell(g[g.gap_cross < 0.07].y), "+7…15 %": cell(g[g.gap_cross.between(0.07, 0.15)].y),
                 "≥ +15 %": cell(g[g.gap_cross > 0.15].y), "2016–23 ≥ +7 %": cell(g[(g.era == "2016–23") & (g.gap_cross >= 0.07)].y),
                 "2024–26 ≥ +7 %": cell(g[(g.era == "2024–26") & (g.gap_cross >= 0.07)].y)})
print("by the median gap band:\n"); print(md(pd.DataFrame(rows)), "\n")

print("## 3. the exits (2016–26, cross gap ≥ +7 % / ≥ +15 %)\n")
rows = []
for lab, c in [("cover at the prev close, 10:00 stop (v4 live)", "y_1"), ("cover at ½ the gap, 10:00 stop (v4 old)", "y_h"),
               ("no target, 10:00", "y_none_1000"), ("no target, 10:15", "y_none_1015"), ("no target, 11:00", "y_none_1100"),
               ("no target, 12:00", "y_none_1200"), ("no target, 15:50", "y_none_1550")]:
    r = {"exit": lab}
    for e in ERAS[:2]:
        for lo in (0.07, 0.15):
            g = P[(P.era == e) & (P.gap_cross >= lo)]
            r[f"{e} ≥ +{int(lo * 100)} %"] = cell(g[c])
    rows.append(r)
print(md(pd.DataFrame(rows)), "\n")

print("## 4. premarket volume (all listings vs Nasdaq), cross gap ≥ +7 %, 2016–26\n")
rows = []
Q = ALL[(ALL.era != "live") & (ALL.gap_cross >= 0.07)]
for lo, hi in [(0, 0.02), (0.02, 0.05), (0.05, 0.10), (0.10, 0.25)]:
    g = Q[(Q.rvol >= lo) & (Q.rvol < hi)]
    rows.append({"rvol": f"{lo:g}…{hi:g}", "Nasdaq": cell(g[g.listing == "XNAS"].y), "NYSE": cell(g[g.listing == "XNYS"].y),
                 "Nasdaq 2016–23": cell(g[(g.listing == "XNAS") & (g.era == "2016–23")].y), "Nasdaq 2024–26": cell(g[(g.listing == "XNAS") & (g.era == "2024–26")].y)})
print(md(pd.DataFrame(rows)), "\n")

# ---- 5. the models (v4's machinery)
FIT = (P.era == "2016–23").values
y = P.y.values; win = y > 0
RAW = {"li": np.log(np.maximum(P.gap_cross.values, 0.005)), "dm": np.maximum(-np.log1p(P["diff"].values), 0)}
lims = {k: np.quantile(v[FIT], [0.01, 0.99]) for k, v in RAW.items()}
Z = {k: np.clip(v, *lims[k]) for k, v in RAW.items()}
mom = {k: (Z[k][FIT].mean(), Z[k][FIT].std()) for k in Z}
STD = {k: (Z[k] - mom[k][0]) / mom[k][1] for k in Z}
STD["strong"] = P.strong.values * 1.0
STD["strong_eq"] = P.strong_eq.values * 1.0
MODELS = {"M0 li": ["li"], "A li + strong": ["li", "strong"], "A' li + strong(eq)": ["li", "strong_eq"],
          "B li + strong + dm": ["li", "strong", "dm"]}
pred = {}
rows = []
for name, terms in MODELS.items():
    X = np.column_stack([np.ones(len(P))] + [STD[t] for t in terms])
    out = {}
    for lab, yy, m, link in [("p", win * 1.0, np.ones(len(P), bool), "logit"), ("W", y, win, "log"), ("L", -y, ~win, "log")]:
        out[lab] = irls(X[FIT & m], yy[FIT & m], link)
    for i, t in enumerate(["intercept"] + terms):
        rows.append({"model": name, "term": t, **{f"{lab} β (t)": f"{out[lab][0][i]:+.3f} ({out[lab][0][i] / out[lab][1][i]:+.1f})" for lab in "pWL"}})
    p = 1 / (1 + np.exp(-(X @ out["p"][0]))); W = np.exp(X @ out["W"][0]); L = np.exp(X @ out["L"][0])
    pred[name] = (p * W - (1 - p) * L, p * W / ((1 - p) * L) - 1, out, terms)
print("## 5. the models, fit 2016–23: β (t)\n")
print(f"(li clipped to a gap of {np.exp(lims['li'][0]):.1%} … {np.exp(lims['li'][1]):.1%}; strong days hold {P.strong[FIT].mean():.0%} "
      f"of the 2016–23 rows, strong(eq) {P.strong_eq[FIT].mean():.0%})\n")
print(md(pd.DataFrame(rows)), "\n")

_, _, oA, _ = pred["A li + strong"]
rows = []
for gap in (0.03, 0.05, 0.07, 0.10, 0.15, 0.20, 0.30, 0.50):
    z = (np.clip(np.log(gap), *lims["li"]) - mom["li"][0]) / mom["li"][1]
    r = {"cross gap": f"+{100 * gap:g} %"}
    for st, lab in [(1, "strong"), (0, "other")]:
        x = np.array([1, z, st], float)
        p = 1 / (1 + np.exp(-(x @ oA["p"][0]))); W = np.exp(x @ oA["W"][0]); L = np.exp(x @ oA["L"][0])
        r[f"{lab}: p · W · L"] = f"{p:.2f} · {W:.2f} · {L:.2f}"; r[f"{lab}: mean %"] = f"{p * W - (1 - p) * L:+.2f}"
    rows.append(r)
print("model A at a glance:\n"); print(md(pd.DataFrame(rows)), "\n")

SCALE = None


def book(name, m, cap):
    global SCALE
    mean, k, _, _ = pred[name]
    B = P.assign(m=mean, k=k)[mean >= m].copy()
    if SCALE is None: SCALE = B[B.era == "2016–23"].k.mean()
    B["u"] = B.k / SCALE
    if cap is not None:
        B = B.sort_values(["date", "m", "gap_cross"], ascending=[True, False, False])
        before = B.groupby("date").u.cumsum() - B.u
        B["u"] = np.clip(cap - before, 0, B.u)
        B = B[B.u > 1e-9]
    B["pl"] = B.u * B.y
    return B


def stats(B):
    if len(B) == 0: return {"trades": 0}
    d = B.groupby("date").pl.sum(); mo = B.groupby("month").pl.sum()
    return {"trades": len(B), "days": B.date.nunique(), "net (units·%)": B.pl.sum(), "per unit %": B.pl.sum() / B.u.sum(),
            "PF": pf(B.pl.values), "PF equal-weight": pf(B.y.values), "days +": f"{(d > 0).mean():.0%}", "months +": f"{(mo > 0).mean():.0%} of {len(mo)}"}


book("A li + strong", 0.5, None)
print(f"## 6. the books, cap 10 units (1 unit = PF−1 {SCALE:.3f}, model A's 2016–23 mean at the 0.5 % gate)\n")
rows = []
for name in MODELS:
    for m in (0.25, 0.5, 0.75, 1.0):
        B = book(name, m, 10)
        for e in ERAS:
            rows.append({"model": name, "mean ≥": f"{m:.2f}", "era": e, **stats(B[B.era == e])})
print(md(pd.DataFrame(rows)), "\n")

print("## 7. by year — model A and B, cap 10 (net · PF · trades)\n")
rows = []
BK = {(n, m): book(n, m, 10) for n in ("A li + strong", "B li + strong + dm") for m in (0.5, 0.75)}
for yr in sorted(P.year.unique()):
    r = {"year": yr}
    for (n, m), B in BK.items():
        B = B[B.year == yr]
        r[f"{n[:1]} ≥ {m}"] = f"{B.pl.sum():+.1f} · {pf(B.pl.values):.2f} · {len(B)}" if len(B) else ""
    rows.append(r)
print(md(pd.DataFrame(rows)), "\n")

B = book("A li + strong", 0.5, None); B = B[B.era != "live"]
T = B.groupby(["band", "strong"], observed=False).y.agg(["mean", "size"]).reset_index()
T["cell"] = T.apply(lambda r: f"{r['mean']:+.2f} ({int(r['size'])})" if r["size"] else "", axis=1)
print("## 8. model A's 0.5 % gate, trades by the cross gap, strong vs other (realised mean % (n), 2016–26, uncapped)\n")
print(md(T.pivot(index="band", columns="strong", values="cell").reset_index().rename(columns={True: "strong", False: "other"})), "\n")
