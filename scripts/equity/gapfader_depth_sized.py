"""GapFader GF-81 — NO crowd gate, sized by GAP DEPTH (user 2026-12-05: "the noise level is extreme for any individual bucket
... My personal preference would be to size by gap depth and not even look at how many stocks are gapping ... calculate the
metrics for such a system. How many profitable days, weeks and months and the net profit and the profit factor").
The point-in-time universe (ext/candidates.parquet): Nasdaq + NYSE American, premarket rvol < 0.02, the pre-open VWAP gap ≤
the threshold, the LOO at the −4 % price filled iff the open is there, GF-73's realistic outcome y (% of the position).
Every filled candidate trades, every day (no capacity limit). Units = gap / 5 % (−5 % = 1, −10 % = 2), or equal (1).
P&L in unit-% (one unit earning 1 % = 1): per trade units × y; days / ISO weeks / months = the sum of their trades.
    cd research && python3 -u scripts/equity/gapfader_depth_sized.py > data/equity/gapfader/depth_sized.md
"""
import numpy as np, pandas as pd
def md(df):
    cols = list(df.columns); o = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        o.append("| " + " | ".join(f"{v:,.2f}" if isinstance(v, float) else str(v) for v in r) + " |")
    return "\n".join(o)
def pf(x):
    x = np.asarray(x, float); l = -x[x < 0].sum(); return x[x > 0].sum() / l if l else np.inf
P = pd.read_parquet("data/equity/gapfader/ext/candidates.parquet")
P = P[P.listing.isin(["XNAS", "XASE"]) & (P.rvol < 0.02) & P.filled].copy()
P["era"] = np.select([P.date < "2024-01-01", P.date <= "2026-09-04", P.date >= "2026-10-26"], ["2016–23", "2024 … 2026-09", "live"], "between")
P["d"] = pd.to_datetime(P.date)
P["week"] = P.d.dt.strftime("%G-W%V"); P["month"] = P.date.str[:7]; P["year"] = P.date.str[:4]
print("# GF-81 — no crowd gate, sized by gap depth\n")
rows, years = [], []
for floor in (1e7, 5e6):
    for thr in (-0.05, -0.07):
        for size in ("gap / 5 %", "equal"):
            X = P[(P.dv60_med >= floor) & (P.gap_pre <= thr)].copy()
            X["u"] = (-X.gap_pre / 0.05) if size != "equal" else 1.0
            X["pl"] = X.u * X.y
            for era in ["all 2016 … 12-04", "2016–23", "2024 … 2026-09", "live"]:
                Z = X if era.startswith("all") else X[X.era == era]
                dd, ww, mm = Z.groupby("date").pl.sum(), Z.groupby("week").pl.sum(), Z.groupby("month").pl.sum()
                rows.append({"universe": f"≥ ${floor / 1e6:g}M", "gap ≤": f"{thr * 100:g} %", "size": size, "era": era,
                             "trades": len(Z), "net unit-%": Z.pl.sum(), "per trade": Z.pl.sum() / max(1, len(Z)),
                             "PF": pf(Z.pl), "days +": f"{(dd > 0).mean():.0%} of {len(dd)}", "weeks +": f"{(ww > 0).mean():.0%} of {len(ww)}",
                             "months +": f"{(mm > 0).mean():.0%} of {len(mm)}", "worst day": dd.min(), "worst month": mm.min()})
            if size != "equal":
                yr = X.groupby("year").agg(trades=("pl", "size"), net=("pl", "sum"))
                yr["PF"] = X.groupby("year").pl.apply(pf)
                yr["months +"] = X.groupby("year").apply(lambda z: f"{(z.groupby('month').pl.sum() > 0).mean():.0%}", include_groups=False)
                years.append((f"≥ ${floor / 1e6:g}M, gap ≤ {thr * 100:g} %, units = gap / 5 %", yr.reset_index()))
print(md(pd.DataFrame(rows)), "\n")
for name, yr in years:
    print(f"### by year: {name}\n"); print(md(yr), "\n")
