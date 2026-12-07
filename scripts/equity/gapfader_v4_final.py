"""GapFader GF-94 — the v4 model (user 2026-12-07: "let's take care of the model"; GF-93's ⏭: the indicative depth plus the
breadth flag, fit on all days, gated on the predicted mean at 0.5 % vs 0.75 % with a daily cap).

DATA: GF-93's pool (v4b/pool.parquet): Nasdaq, dv60_med ≥ $10M, rvol < 0.02, the cross gap ≤ −3 %, a premarket print;
entered at the cross; y = the target hit ? the target : the $5k VWAP from 10:00, minus 0.40 c/sh (GF-87). ALL days.
THE MODELS (logit p, log-link W and L by IRLS; standardised terms winsorised 1/99 % on the fit years; fit 2016–23):
  A  li + weak               li = ln(depth at the indication) (the cross stands in: GF-85, NOII near at 09:29:55 ≈ the cross)
                             weak = the universe's share at or below the previous close by pre_late ≥ 50 % (GF-92)
  B  li + weak + dp          dp = max(ln(1 + diff), 0): the cross ABOVE the pre-open (GF-88's only differential term)
mean = p W − (1 − p) L; PF−1 = p W / ((1 − p) L) − 1.
THE BOOK: gate = the predicted mean ≥ m; units = PF−1 (pf1, unclipped) on ONE scale for every gate and cap (1 unit = the
mean PF−1 of A's 2016–23 trades at m = 0.5 %); the DAILY CAP: a day's trades ranked by the predicted mean, units taken
in that order until the cap (the last one cut to fit); ties (depth beyond li's clip) go deepest first — on the big days
the realised mean keeps rising with depth past −15 %.
    cd research && python3 -u scripts/equity/gapfader_v4_final.py > data/equity/gapfader/v4b/results/v4_final.md 2> logs/gapfader_v4_final.log; echo exit $?
"""
import os
import numpy as np, pandas as pd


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
    g, l = x[x > 0].sum(), -x[x < 0].sum()
    return np.inf if l == 0 else g / l


P = pd.read_parquet(os.environ.get("GF_POOL", "data/equity/gapfader/v4b/pool.parquet"))
P = P[(P.listing == "XNAS") & (P.rvol < 0.02) & np.isfinite(P.y) & P.gap_pre.notna()].copy()
# ⭐ GF-97 (user 2026-12-07: "remove the non-stock instruments like ETFs and refit"): STOCKS only — a stock on the day
# (data/v2/ticker_types is_stock, the dated join), the Oms's universe (CS / ADRC); the pool held leveraged ETFs and the like
if os.environ.get("GF_STOCKS_ONLY", "1") == "1":
    import duckdb
    _ty = duckdb.sql("SELECT ticker, from_date, to_date FROM 'data/v2/ticker_types.parquet' WHERE is_stock").df()
    _c = duckdb.connect(); _c.register("P0", P[["ticker", "date"]].drop_duplicates()); _c.register("ty", _ty)
    _ok = _c.execute("""SELECT P0.ticker, P0.date FROM P0 WHERE EXISTS (SELECT 1 FROM ty WHERE ty.ticker = P0.ticker
                        AND CAST(P0.date AS DATE) BETWEEN ty.from_date AND coalesce(ty.to_date, DATE '2100-01-01'))""").df()
    _n0 = len(P)
    P = P.merge(_ok, on=["ticker", "date"], how="inner")
    print(f"(stocks only: {len(P):,} of {_n0:,} rows kept)\n")
S = pd.read_parquet(os.environ.get("GF_GAUGE", "data/equity/gapfader/universe60/gauges_v4_live.parquet"))[["date", "share_pre_late"]]   # GF-95: …_cs = stocks only
P = P.merge(S, on="date", how="inner")
P["era"] = np.select([P.date < "2024-01-01", P.date <= "2026-09-04", P.date >= "2026-10-26"], ["2016–23", "2024–26", "live"], "between")
P = P[P.era != "between"].reset_index(drop=True)
P["week"] = pd.to_datetime(P.date).dt.strftime("%G-W%V"); P["month"] = P.date.str[:7]; P["year"] = P.date.str[:4]
FIT = (P.era == "2016–23").values
y = P.y.values; win = y > 0
RAW = {"li": np.log(np.maximum(-P.gap_cross.values, 0.005)), "dp": np.maximum(np.log1p(P["diff"].values), 0)}
lims = {k: np.quantile(v[FIT], [0.01, 0.99]) for k, v in RAW.items()}
Z = {k: np.clip(v, *lims[k]) for k, v in RAW.items()}
mom = {k: (Z[k][FIT].mean(), Z[k][FIT].std()) for k in Z}
STD = {k: (Z[k] - mom[k][0]) / mom[k][1] for k in Z}
STD["weak"] = (P.share_pre_late.values >= 50) * 1.0
MODELS = {"A li + weak": ["li", "weak"], "B li + weak + dp": ["li", "weak", "dp"]}

print("# GF-94 — the v4 model: the indicative depth + the pre_late weak flag, gated on the predicted mean, with a daily cap\n")
print(f"rows {len(P):,} on {P.date.nunique():,} days (fit 2016–23 {FIT.sum():,}; 2024–26 {(P.era == '2024–26').sum():,}; "
      f"live {(P.era == 'live').sum():,}); weak days hold {STD['weak'][FIT].mean():.0%} of the 2016–23 rows; "
      f"li clipped to depth {np.exp(lims['li'][0]):.1%} … {np.exp(lims['li'][1]):.1%}\n")

pred = {}
print("## the coefficients, fit 2016–23: β (t)\n")
rows = []
for name, terms in MODELS.items():
    X = np.column_stack([np.ones(len(P))] + [STD[t] for t in terms])
    out = {}
    for lab, yy, m, link in [("p", win * 1.0, np.ones(len(P), bool), "logit"), ("W", y, win, "log"), ("L", -y, ~win, "log")]:
        out[lab] = irls(X[FIT & m], yy[FIT & m], link)
    for i, t in enumerate(["intercept"] + terms):
        rows.append({"model": name, "term": t, **{f"{lab} β (t)": f"{out[lab][0][i]:+.3f} ({out[lab][0][i] / out[lab][1][i]:+.1f})" for lab in "pWL"}})
    p = 1 / (1 + np.exp(-(X @ out["p"][0]))); W = np.exp(X @ out["W"][0]); L = np.exp(X @ out["L"][0])
    pred[name] = (p * W - (1 - p) * L, p * W / ((1 - p) * L) - 1, out)
print(md(pd.DataFrame(rows)), "\n")
print(f"(li: mean ln depth {mom['li'][0]:.4f}, sd {mom['li'][1]:.4f}; dp: mean {mom['dp'][0]:.5f}, sd {mom['dp'][1]:.5f} — the Oms needs these)\n")

# the model at a glance: the predicted mean / win rate / PF−1 by depth, weak vs other (model A)
_, _, oA = pred["A li + weak"]
rows = []
for depth in (0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.10, 0.12, 0.15, 0.20):
    z = (np.clip(np.log(depth), *lims["li"]) - mom["li"][0]) / mom["li"][1]
    r = {"indication": f"−{100 * depth:g} %"}
    for wk, lab in [(1, "weak"), (0, "other")]:
        x = np.array([1, z, wk], float)
        p = 1 / (1 + np.exp(-(x @ oA["p"][0]))); W = np.exp(x @ oA["W"][0]); L = np.exp(x @ oA["L"][0])
        r[f"{lab}: p · W · L"] = f"{p:.2f} · {W:.2f} · {L:.2f}"; r[f"{lab}: mean %"] = f"{p * W - (1 - p) * L:+.2f}"
        r[f"{lab}: PF−1"] = f"{p * W / ((1 - p) * L) - 1:.2f}"
    rows.append(r)
print("## model A at a glance\n"); print(md(pd.DataFrame(rows)), "\n")

# calibration: predicted vs realised by predicted-mean band, per era
print("## calibration (model A): realised mean % (n) by the predicted mean band\n")
mA = pred["A li + weak"][0]
P["mband"] = pd.cut(mA, [-9, 0, 0.25, 0.5, 0.75, 1.0, 1.5, 99], labels=["< 0", "0…0.25", "0.25…0.5", "0.5…0.75", "0.75…1", "1…1.5", "≥ 1.5"])
P["mA"] = mA
rows = []
for era in ["2016–23", "2024–26", "live"]:
    E = P[P.era == era]; g = E.groupby("mband", observed=False)
    rows.append({"era": era, **{str(k): (f"{v.y.mean():+.2f} / {v.mA.mean():+.2f} ({len(v)})" if len(v) >= 10 else (f"({len(v)})" if len(v) else "")) for k, v in g}})
print("realised / predicted (n)\n"); print(md(pd.DataFrame(rows)), "\n")

SCALE = None


def book(name, m, cap):
    global SCALE
    mean, k, _ = pred[name]
    B = P.assign(m=mean, k=k)[mean >= m].copy()
    if SCALE is None: SCALE = B[B.era == "2016–23"].k.mean()
    B["u"] = B.k / SCALE
    if cap is not None:
        B = B.sort_values(["date", "m", "gap_cross"], ascending=[True, False, True])   # ties (li clipped) → the deepest first
        before = B.groupby("date").u.cumsum() - B.u
        B["u"] = np.clip(cap - before, 0, B.u)
        B = B[B.u > 1e-9]
    B["pl"] = B.u * B.y
    return B


def stats(B):
    if len(B) == 0: return {"trades": 0}
    d = B.groupby("date").pl.sum(); w = B.groupby("week").pl.sum(); mo = B.groupby("month").pl.sum()
    return {"trades": len(B), "days": B.date.nunique(), "units/day": B.groupby("date").u.sum().mean(),
            "net (units·%)": B.pl.sum(), "per unit %": B.pl.sum() / B.u.sum(), "PF": pf(B.pl.values), "PF equal-weight": pf(B.y.values),
            "days +": f"{(d > 0).mean():.0%}", "weeks +": f"{(w > 0).mean():.0%}", "months +": f"{(mo > 0).mean():.0%} of {len(mo)}"}


book("A li + weak", 0.5, None)   # sets the one unit scale
print(f"## the books (1 unit = PF−1 {SCALE:.3f}, the mean of model A's 2016–23 trades at the 0.5 % gate)\n")
for era in ["2016–23", "2024–26", "live"]:
    rows = []
    for name in MODELS:
        for m in (0.5, 0.75):
            for cap in (None, 13, 10, 6):
                B = book(name, m, cap)
                rows.append({"model": name[:1], "mean ≥": f"{m:.2f}", "cap": "none" if cap is None else cap, **stats(B[B.era == era])})
    print(f"### {era}\n"); print(md(pd.DataFrame(rows)), "\n")

# the three controls: the year table for model A at both gates, cap 10
print("## by year — cap 10 units (net · PF · trades)\n")
rows = []
BK = {(n, m): book(n, m, 10) for n in MODELS for m in (0.5, 0.75)}
for yr in sorted(P.year.unique()):
    r = {"year": yr}
    for (n, m), B in BK.items():
        B = B[B.year == yr]
        r[f"{n[:1]} mean ≥ {m}"] = f"{B.pl.sum():+.1f} · {pf(B.pl.values):.2f} · {len(B)}" if len(B) else ""
    rows.append(r)
print(md(pd.DataFrame(rows)), "\n")

# where the gate takes its trades: depth band × weak (model A, 0.5 %, 2016–26)
B = book("A li + weak", 0.5, None); B = B[B.era != "live"]
B["depth"] = pd.cut(-B.gap_cross, [0, 0.05, 0.07, 0.10, 0.15, 1], labels=["−3…−5", "−5…−7", "−7…−10", "−10…−15", "< −15"])
T = B.groupby(["depth", B.share_pre_late >= 50], observed=False).y.agg(["mean", "size"]).reset_index()
T["cell"] = T.apply(lambda r: f"{r['mean']:+.2f} ({int(r['size'])})" if r["size"] else "", axis=1)
print("## the 0.5 % gate's trades by indicative depth, weak vs other (realised mean % (n), 2016–26)\n")
print(md(T.pivot(index="depth", columns="share_pre_late", values="cell").reset_index().rename(columns={True: "weak", False: "other"})), "\n")

# ---- THE PRODUCTION MODEL (GF-95, user 2026-12-07): model B as JSON for the Oms, with pins (GF_MODEL_OUT=path to write it)
if os.environ.get("GF_MODEL_OUT"):
    import json
    _, _, oB = pred["B li + weak + dp"]
    rng = np.random.default_rng(7)
    pins = []
    for _ in range(200):
        g = -rng.uniform(0.02, 0.30); wk = int(rng.integers(0, 2)); d = rng.choice([0.0, rng.uniform(-0.05, 0.05)])
        z = [1.0, (np.clip(np.log(max(-g, 0.005)), *lims["li"]) - mom["li"][0]) / mom["li"][1], float(wk),
             (np.clip(max(np.log1p(d), 0.0), *lims["dp"]) - mom["dp"][0]) / mom["dp"][1]]
        x = np.array(z); p = 1 / (1 + np.exp(-(x @ oB["p"][0]))); W = np.exp(x @ oB["W"][0]); L = np.exp(x @ oB["L"][0])
        pins.append({"gap": g, "weak": wk, "diff": float(d), "p": float(p), "W": float(W), "L": float(L),
                     "mean": float(p * W - (1 - p) * L), "pf1": float(p * W / ((1 - p) * L) - 1)})
    # GF-104b: the LOO timing (GF_TIMING=loo) — the decision at 09:29:25, the list's pre-open VWAP 09:28:00..09:29:00, the
    # breadth before 09:29:25 (the pool / gauge given by GF_POOL / GF_GAUGE)
    LOO = os.environ.get("GF_TIMING") == "loo"
    M = {"model": "GapFader v4 — GF-94 model B, the breadth flag on stocks only (GF-95)" + (", LOO timing (GF-104b)" if LOO else ""),
         "fit": "2016-01..2023-12, " + ("v4c pool (GF-104b: pre 09:28:00..09:29:00)" if LOO else "v4b pool (GF-93)"),
         "gauge": os.environ.get("GF_GAUGE", "gauges_v4_live.parquet"),
         "terms": ["intercept", "li", "weak", "dp"],
         "li": {"what": "ln(max(-gap_at_indication, 0.005)), clipped, standardised", "lo": float(lims["li"][0]), "hi": float(lims["li"][1]),
                "mean": float(mom["li"][0]), "sd": float(mom["li"][1])},
         "weak": {"what": "the universe's share (stocks, dv60_med >= $10M, close(D-1) >= $1) at or below the previous close by each "
                          f"stock's last 1s bar before {'09:29:25' if LOO else '09:29:55'} >= 50 %"},
         "dp": {"what": f"max(ln(1 + indication / pre - 1), 0), pre = 1s VWAP {'09:28:00..09:29:00' if LOO else '09:28:30..09:29:30'} (else the last premarket bar); clipped, standardised",
                "lo": float(lims["dp"][0]), "hi": float(lims["dp"][1]), "mean": float(mom["dp"][0]), "sd": float(mom["dp"][1])},
         "beta_p": [float(v) for v in oB["p"][0]], "beta_W": [float(v) for v in oB["W"][0]], "beta_L": [float(v) for v in oB["L"][0]],
         "mean_pct": "p W - (1 - p) L (W, L in %)", "pf1": "p W / ((1 - p) L) - 1",
         "gate_mean_pct": 0.5, "unit_pf1": float(SCALE), "daily_cap_units": 10, "limit_width": 0.02 if LOO else 0.005, "pins": pins}
    with open(os.environ["GF_MODEL_OUT"], "w") as f: json.dump(M, f, indent=1)
    print(f"\n(the production model written to {os.environ['GF_MODEL_OUT']})")
