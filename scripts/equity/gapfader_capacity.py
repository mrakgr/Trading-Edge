"""GapFader GF-79 — CAPACITY, RANKING and SIZING by gap band, and ONE crowd gauge (user 2026-12-05: "L2 might not have enough
capacity for all the 24 trades on any given day ... the larger gaps have much higher edge, so it's ridiculous that we should
size them equally"; "Does the base sleeve also use every depth ≥ $2M?").

The universe: GF-77's (ext/candidates.parquet, Nasdaq + NYSE American, rvol < 0.02), the pre-open gap ≤ −7 % to TRADE (the
counts stay at −5 %). Flush days (n_all ≥ 30, every depth ≥ $2M) trade the ≥ $5M names, other gated days the ≥ $10M names.
BASE GATE: n_hi ≥ 6 (≥ $10M names, GF-75) or n_all ≥ k (every depth ≥ $2M; k chosen on 2016–23).
CAPACITY K a day (4 / 6 / 8 / 12). RANKING: by depth, or by the band's mean / sd (fitted on 2016–23). SIZING: equal, by the
band's Kelly μ / σ² or by its mean / sd (normalised to 1 over the fit year's picks, clipped 0.25 … 2). Bands −7…−10, −10…−15,
< −15 % (fitted on every filled candidate of the 2016–23 gated days). The money: a fixed daily budget split by the weights
over the day's filled picks; per year = Σ day returns / years (% of the budget); Sharpe/day = mean / sd of the days traded.
    cd research && python3 -u scripts/equity/gapfader_capacity.py > data/equity/gapfader/capacity.md
"""
import numpy as np, pandas as pd


def md(df):
    cols = list(df.columns); o = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        o.append("| " + " | ".join(f"{v:,.2f}" if isinstance(v, float) else str(v) for v in r) + " |")
    return "\n".join(o)


P = pd.read_parquet("data/equity/gapfader/ext/candidates.parquet")
P = P[P.listing.isin(["XNAS", "XASE"]) & (P.rvol < 0.02)].copy()
P["era"] = np.select([P.date < "2024-01-01", P.date <= "2026-09-04", P.date >= "2026-10-26"], ["2016–23", "2024 … 2026-09", "live"], "")
P = P[P.era != ""]
YRS = {"2016–23": 7.4, "2024 … 2026-09": 2.68, "live": 0.11}
n_all = P.groupby("date").size(); n_hi = P[P.dv60_med >= 1e7].groupby("date").size()
P["n_all"] = P.date.map(n_all); P["n_hi"] = P.date.map(n_hi).fillna(0)
flush = set(n_all[n_all >= 30].index)
P["band"] = pd.cut(-P.gap_pre, [0.07, 0.10, 0.15, 1.0], labels=["−7…−10", "−10…−15", "< −15"], right=False)


def universe(gate):
    base_days = set(P.date[gate(P)]) - flush
    U = pd.concat([P[P.date.isin(base_days) & (P.dv60_med >= 1e7)], P[P.date.isin(flush) & (P.dv60_med >= 5e6)]])
    return U[U.gap_pre <= -0.07]


# the band statistics, fitted on 2016–23 (the current gate's universe)
F = universe(lambda p: p.n_hi >= 6); F = F[(F.era == "2016–23") & F.filled]
B = F.groupby("band", observed=True).y.agg(["mean", "std", "size"])
B["sharpe"] = B["mean"] / B["std"]; B["kelly"] = B["mean"] / B["std"] ** 2
print("# GF-79 — capacity, ranking and sizing by gap band; one crowd gauge\n")
print("Band statistics (fit 2016–23, filled, ≤ −7 %):\n"); print(md(B.reset_index()), "\n")


def run(U, K, rank, size):
    U = U.copy()
    U["score"] = U.band.map(B["sharpe"]).astype(float) if rank == "band" else 0.0
    U["deep"] = -U.gap_pre
    pk = U.sort_values(["date", "score", "deep"], ascending=[True, False, False]).groupby("date").head(K)
    f = pk[pk.filled].copy()
    if size == "equal": f["w"] = 1.0
    else:
        raw = f.band.map(B["kelly" if size == "kelly" else "sharpe"]).astype(float)
        f["w"] = (raw / raw[f.era == "2016–23"].mean()).clip(0.25, 2.0)
    d = f.groupby(["era", "date"]).apply(lambda x: (x.y * x.w).sum() / x.w.sum(), include_groups=False).rename("r").reset_index()
    out = {}
    for era in ["2016–23", "2024 … 2026-09", "live"]:
        x = d[d.era == era].r; t = f[f.era == era]
        out[f"{era} /yr"] = x.sum() / YRS[era]; out[f"{era} Sharpe"] = x.mean() / x.std() if len(x) > 1 else np.nan
        out[f"{era} trade"] = (t.y * t.w).sum() / t.w.sum() if len(t) else np.nan
    return out


# ---- the base gate: n_hi ≥ 6 vs n_all ≥ k (k chosen on 2016–23, K = 12, depth, equal)
rows = [dict(gate="n_hi ≥ 6 (≥ $10M names, current)", **run(universe(lambda p: p.n_hi >= 6), 12, "depth", "equal"))]
for k in (6, 8, 10, 12, 15, 20):
    rows.append(dict(gate=f"n_all ≥ {k} (every depth ≥ $2M)", **run(universe(lambda p, k=k: p.n_all >= k), 12, "depth", "equal")))
print("## the base gate (K = 12, depth ranking, equal weight)\n"); print(md(pd.DataFrame(rows)), "\n")
best = max(rows[1:], key=lambda r: r["2016–23 /yr"])
print(f"chosen on 2016–23 by the return on the budget: {best['gate']}\n")
kbest = int(best["gate"].split("≥ ")[1].split(" ")[0])
# ---- capacity × ranking × sizing, on both gates
rows = []
for gname, gate in [("n_hi ≥ 6", lambda p: p.n_hi >= 6), (f"n_all ≥ {kbest}", lambda p: p.n_all >= kbest)]:
    U = universe(gate)
    for K in (4, 6, 8, 12):
        for rank, size in [("depth", "equal"), ("depth", "kelly"), ("band", "equal"), ("band", "kelly"), ("band", "sharpe")]:
            rows.append(dict(gate=gname, K=K, rank=rank, size=size, **run(U, K, rank, size)))
print("## capacity × ranking × sizing\n"); print(md(pd.DataFrame(rows)), "\n")
