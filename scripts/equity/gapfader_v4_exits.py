"""GapFader GF-106 — v4's EXIT grid: the ½-gap target and the 10:00 stop vs other targets, no target, later stops (user
2026-12-08: "The 1/2 gap target was based on the old system, and we should backtest whether we should keep it on the new
one or whether removing or loosening it might do better").

DATA: `gapfader_v4_exits_data.py` (exits.parquet: GF-104b's LOO-timing pool, the target fill times for f ∈ 0.25..1.25 to
12:00, the $5k VWAP from each stop). A trip (f, T) = the target filled before T ? tgt_f / cross − 1 : x_T / cross − 1, minus
0.40 c/sh; f = none: the stop alone. Stocks only (GF-97), the LOO breadth gauge (gauges_v4_loo_cs, GF-104b).
THE BOOK (GF-94's, the production one): model B (li + weak + dp; p logit, W and L log-link; fit 2016–23), gate = predicted
mean ≥ 0.5 %, units = PF−1 / scale, the DAILY CAP 10 units (ranked by the predicted mean, deepest first on ties).
  (a) CURRENT GATE: model B fit on the production trip (½, 10:00) selects and sizes; each variant only changes the outcome.
  (b) REFIT: model B fit on the variant's own outcome (its own gate and sizes); scale = the mean PF−1 of its own 2016–23
      gated trades (1 unit = its average 2016–23 trade), so nets compare in "% per average unit".
    cd research && python3 -u scripts/equity/gapfader_v4_exits.py > data/equity/gapfader/v4exits/gf106_exits.md 2> logs/gapfader_v4_exits.log; echo exit $?
"""
import numpy as np, pandas as pd, duckdb

FRACS = [0.25, 0.375, 0.5, 0.625, 0.75, 0.875, 1.0, 1.25]
STOPS = {"1000": 36000, "1015": 36900, "1030": 37800, "1100": 39600, "1130": 41400, "1200": 43200,
         "1300": 46800, "1400": 50400, "1500": 54000, "1550": 57000}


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


def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum()
    return np.inf if l == 0 else g / l


P = pd.read_parquet("data/equity/gapfader/v4exits/exits.parquet")
_ty = duckdb.sql("SELECT ticker, from_date, to_date FROM 'data/v2/ticker_types.parquet' WHERE is_stock").df()
_c = duckdb.connect(); _c.register("P0", P[["ticker", "date"]].drop_duplicates()); _c.register("ty", _ty)
_ok = _c.execute("""SELECT P0.ticker, P0.date FROM P0 WHERE EXISTS (SELECT 1 FROM ty WHERE ty.ticker = P0.ticker
                    AND CAST(P0.date AS DATE) BETWEEN ty.from_date AND coalesce(ty.to_date, DATE '2100-01-01'))""").df()
P = P.merge(_ok, on=["ticker", "date"], how="inner")
S = pd.read_parquet("data/equity/gapfader/universe60/gauges_v4_loo_cs.parquet")[["date", "share_pre_late"]]
P = P.merge(S, on="date", how="inner")
P["era"] = np.select([P.date < "2024-01-01", P.date <= "2026-09-04", P.date >= "2026-10-26"], ["2016–23", "2024–26", "live"], "between")
P = P[P.era != "between"].reset_index(drop=True)
P["year"] = P.date.str[:4]
FIT = (P.era == "2016–23").values
cost = 100 * 0.004 / P.cross_px.values

# the outcome of every variant (% of the cross)
Y = {}
for k, s in STOPS.items():
    xs = 100 * (P[f"x_{k}"].values / P.cross_px.values - 1)
    Y[("none", k)] = xs - cost
    if s <= 43200:
        for f in FRACS:
            hit = P[f"hit_{f}"].values < s                       # NaN (never filled by 12:00) compares False
            Y[(f, k)] = np.where(hit, 100 * (P[f"tgt_{f}"].values / P.cross_px.values - 1), xs) - cost
ok = np.all(np.column_stack([np.isfinite(v) for v in Y.values()]), axis=1)
P = P[ok].reset_index(drop=True); FIT = FIT[ok]; Y = {k: v[ok] for k, v in Y.items()}
base = Y[(0.5, "1000")]
print("# GF-106 — v4's exit grid: the target fraction × the time stop\n")
print(f"rows {len(P):,} (stocks, all variants finite) on {P.date.nunique():,} days; fit 2016–23 {FIT.sum():,}; "
      f"production trip (½, 10:00) mean {base.mean():+.3f} % vs the pool's y {P.y.mean():+.3f} %\n")

RAW = {"li": np.log(np.maximum(-P.gap_cross.values, 0.005)), "dp": np.maximum(np.log1p(P["diff"].values), 0)}
lims = {k: np.quantile(v[FIT], [0.01, 0.99]) for k, v in RAW.items()}
Z = {k: np.clip(v, *lims[k]) for k, v in RAW.items()}
mom = {k: (Z[k][FIT].mean(), Z[k][FIT].std()) for k in Z}
X = np.column_stack([np.ones(len(P)), (Z["li"] - mom["li"][0]) / mom["li"][1], (P.share_pre_late.values >= 50) * 1.0,
                     (Z["dp"] - mom["dp"][0]) / mom["dp"][1]])


def model(y):
    win = y > 0
    bp = irls(X[FIT], win[FIT] * 1.0, "logit"); bw = irls(X[FIT & win], y[FIT & win], "log"); bl = irls(X[FIT & ~win], -y[FIT & ~win], "log")
    p = 1 / (1 + np.exp(-(X @ bp))); W = np.exp(X @ bw); L = np.exp(X @ bl)
    return p * W - (1 - p) * L, p * W / ((1 - p) * L) - 1


def book(mean, k, y, m=0.5, cap=10):
    B = P[["date", "era", "year", "gap_cross"]].assign(m=mean, k=k, y=y)[mean >= m].copy()
    B["u"] = B.k / B[B.era == "2016–23"].k.mean()
    B = B.sort_values(["date", "m", "gap_cross"], ascending=[True, False, True])
    before = B.groupby("date").u.cumsum() - B.u
    B["u"] = np.clip(cap - before, 0, B.u); B = B[B.u > 1e-9]
    B["pl"] = B.u * B.y
    return B


def stats(B, era):
    E = B[B.era == era]
    if len(E) == 0: return {}
    d = E.groupby("date").pl.sum(); dd = (d.cumsum().cummax() - d.cumsum()).max()
    return {"trades": len(E), "net": E.pl.sum(), "/unit %": E.pl.sum() / E.u.sum(), "PF": pf(E.pl.values),
            "PF eq": pf(E.y.values), "days +": f"{(d > 0).mean():.0%}", "max DD": dd}


mB, kB = model(base)
lab = lambda f, k: f"{'none' if f == 'none' else f'{f:g}'} · {k[:2]}:{k[2:]}"
for title, refit in [("(a) the CURRENT gate (model B on the production trip), each variant's outcome", False),
                     ("(b) REFIT: model B on each variant's own outcome", True)]:
    print(f"## {title}\n")
    res = []
    for key, y in Y.items():
        mean, k = model(y) if refit else (mB, kB)
        B = book(mean, k, y)
        r = {"target · stop": lab(*key)}
        for era in ["2016–23", "2024–26", "live"]:
            s = stats(B, era)
            r.update({f"{era} {c}": s.get(c, "") for c in (["trades", "net", "/unit %", "PF"] if era != "live" else ["trades", "net", "PF"])})
        r["2024–26 max DD"] = stats(B, "2024–26").get("max DD", "")
        res.append(r)
    R = pd.DataFrame(res)
    print(md(R), "\n")

# the target alone at 10:00 / 10:30 / 11:00, per year, the current gate (net · PF)
print("## by year — the current gate, cap 10 (net · PF)\n")
rows = []
keys = [(0.5, "1000"), (0.75, "1000"), (1.0, "1000"), ("none", "1000"), (0.5, "1100"), (1.0, "1100"), ("none", "1100"), ("none", "1550")]
BK = {key: book(mB, kB, Y[key]) for key in keys}
for yr in sorted(P.year.unique()):
    rows.append({"year": yr, **{lab(*key): f"{B[B.year == yr].pl.sum():+.1f} · {pf(B[B.year == yr].pl.values):.2f}" for key, B in BK.items()}})
print(md(pd.DataFrame(rows)), "\n")

# the target's fill rate and time on the current gate's 2016–26 trades
B0 = book(mB, kB, base); idx = B0[B0.era != "live"].index
rows = []
for f in FRACS:
    h = P.loc[idx, f"hit_{f}"]
    rows.append({"f": f"{f:g}", "filled by 10:00": f"{(h < 36000).mean():.0%}", "by 10:30": f"{(h < 37800).mean():.0%}",
                 "by 11:00": f"{(h < 39600).mean():.0%}", "by 12:00": f"{(h < 43200).mean():.0%}",
                 "median fill (min after 09:30)": f"{np.nanmedian(h[h < 43200] - 34200) / 60:.1f}"})
print("## the target's fill on the current gate's trades (2016–26)\n"); print(md(pd.DataFrame(rows)), "\n")
