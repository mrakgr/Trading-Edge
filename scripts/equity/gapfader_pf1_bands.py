"""GapFader GF-80 — SIZING (and ranking) by the GAP BAND's pf1 = PF − 1 (user 2026-12-05: "Forget the Kelly criterion. It's
too affected by big losses. We should use pf1 for sizing"). GF-79's universe and money (n_hi ≥ 6 base days, n_all ≥ 30 flush
days, the pre-open gap ≤ −7 %, capacity K a day, a fixed daily budget split by the weights). Bands −7…−10, −10…−15, < −15 %.
The band's pf1 is FIXED (fit 2016–23) or ROLLING (each day: the filled candidates of the gated universe in the 730 calendar
days BEFORE it; < 30 in a band → its pf1 since the start). Units = pf1, unclipped (user 2026-12-05: L2 has no floor since
11-19, and no ceiling for this experiment); a band with pf1 ≤ 0 takes no position and no slot (L2's NoEdge). Ranking: by the band's pf1,
deeper first within a band — or by depth alone.
    cd research && python3 -u scripts/equity/gapfader_pf1_bands.py > data/equity/gapfader/pf1_bands.md
"""
import numpy as np, pandas as pd
def md(df):
    cols = list(df.columns); o = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        o.append("| " + " | ".join(f"{v:,.2f}" if isinstance(v, float) else str(v) for v in r) + " |")
    return "\n".join(o)
def pfm1(y):
    y = np.asarray(y, float); l = -y[y < 0].sum()
    return (y[y > 0].sum() / l - 1) if l > 0 else 2.0
P = pd.read_parquet("data/equity/gapfader/ext/candidates.parquet")
P = P[P.listing.isin(["XNAS", "XASE"]) & (P.rvol < 0.02)].copy()
P["era"] = np.select([P.date < "2024-01-01", P.date <= "2026-09-04", P.date >= "2026-10-26"], ["2016–23", "2024 … 2026-09", "live"], "")
YRS = {"2016–23": 7.4, "2024 … 2026-09": 2.68, "live": 0.11}
n_all = P.groupby("date").size(); n_hi = P[P.dv60_med >= 1e7].groupby("date").size()
flush = set(n_all[n_all >= 30].index); base = set(n_hi[n_hi >= 6].index) - flush
U = pd.concat([P[P.date.isin(base) & (P.dv60_med >= 1e7)], P[P.date.isin(flush) & (P.dv60_med >= 5e6)]])
U = U[U.gap_pre <= -0.07].copy()
U["band"] = pd.cut(-U.gap_pre, [0.07, 0.10, 0.15, 1.0], labels=["−7…−10", "−10…−15", "< −15"], right=False).astype(str)
U["d"] = pd.to_datetime(U.date)
fixed = U[(U.era == "2016–23") & U.filled].groupby("band").y.apply(pfm1)
print("# GF-80 — sizing and ranking by the gap band's pf1\n")
print("Band pf1, fixed (2016–23):", {k: round(v, 3) for k, v in fixed.items()}, "\n")
# rolling pf1, per day and band, from the 730 days before
F = U[U.filled].sort_values("d")
roll = {}
for d in sorted(U.d.unique()):
    w = F[(F.d < d) & (F.d >= d - pd.Timedelta(days=730))]; allp = F[F.d < d]
    for b in ["−7…−10", "−10…−15", "< −15"]:
        x = w[w.band == b].y
        roll[(d, b)] = pfm1(x) if len(x) >= 30 else (pfm1(allp[allp.band == b].y) if (allp.band == b).sum() >= 10 else np.nan)
U["pf1_roll"] = [roll[(d, b)] for d, b in zip(U.d, U.band)]
U["pf1_fix"] = U.band.map(fixed)
s = U.drop_duplicates(["date", "band"]).pivot(index="date", columns="band", values="pf1_roll")
print("Rolling band pf1 (trailing 730 days), at the start of each year:\n")
print(md(s.groupby(s.index.str[:4]).first().reset_index()), "\n")
def run(K, rank, size):
    X = U[U.pf1_roll.notna() | (size != "roll")].copy() if size == "roll" or rank == "roll" else U.copy()
    if rank in ("fix", "roll"):
        X["score"] = X[f"pf1_{rank}"]
    else:
        X["score"] = 0.0
    if size != "equal": X = X[X[f"pf1_{size}"] > 0]                  # no edge: no position, no slot
    pk = X.assign(deep=-X.gap_pre).sort_values(["date", "score", "deep"], ascending=[True, False, False]).groupby("date").head(K)
    f = pk[pk.filled].copy()
    f["w"] = 1.0 if size == "equal" else f[f"pf1_{size}"]
    dd = f.groupby(["era", "date"]).apply(lambda x: (x.y * x.w).sum() / x.w.sum(), include_groups=False).rename("r").reset_index()
    out = {}
    for era in ["2016–23", "2024 … 2026-09", "live"]:
        x = dd[dd.era == era].r
        out[f"{era} /yr"] = x.sum() / YRS[era]; out[f"{era} Sharpe"] = x.mean() / x.std() if len(x) > 1 else np.nan
    return out
rows = []
for K in (4, 6, 8, 12):
    for rank, size in [("depth", "equal"), ("depth", "fix"), ("depth", "roll"), ("fix", "fix"), ("roll", "roll"), ("roll", "equal")]:
        rows.append(dict(K=K, rank=f"by {'depth' if rank == 'depth' else 'band pf1 ' + rank}", size="equal" if size == "equal" else f"band pf1 {size}", **run(K, rank, size)))
print("## capacity × ranking × sizing (% of the daily budget per year · Sharpe/day)\n"); print(md(pd.DataFrame(rows)))
