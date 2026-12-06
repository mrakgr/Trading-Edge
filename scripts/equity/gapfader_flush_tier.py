"""GapFader GF-77 — the FLUSH-DAY TIER (user 2026-12-05). GF-76's decomposition: the $5–10M band's +1.2 % alone came from
its gate opening only on extreme days (median 51–54 eligible gap-downs); on ordinary crowded days its names were worse than
the ≥ $10M names they displaced. So: the base sleeve (Nasdaq/AMEX ≥ $10M, rvol < 0.02, n_hi ≥ 6, the deepest 12) every
gated day, and on FLUSH days (n_all ≥ T: the day's eligible count over every depth ≥ $2M) either (a) the deepest K $5–10M
names in addition, or (b) the base sleeve widened to 20. T chosen on 2016–23; checked on 2024 … 2026-09 and live.
    cd research && python3 -u scripts/equity/gapfader_flush_tier.py > data/equity/gapfader/flush_tier.md
"""
import numpy as np, pandas as pd
def pf(r):
    r = np.asarray(r, float); r = r[~np.isnan(r)]; l = -r[r < 0].sum()
    return np.inf if l == 0 else r[r > 0].sum() / l
def md(df):
    cols = list(df.columns); o = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        o.append("| " + " | ".join(f"{v:,.2f}" if isinstance(v, float) else str(v) for v in r) + " |")
    return "\n".join(o)
P = pd.read_parquet("data/equity/gapfader/ext/candidates.parquet")
P = P[P.listing.isin(["XNAS", "XASE"]) & (P.rvol < 0.02)].copy()
P["era"] = np.select([P.date < "2024-01-01", P.date <= "2026-09-04", P.date >= "2026-10-26"], ["2016–23", "2024 … 2026-09", "live"], "")
P = P[P.era != ""]
n_all = P.groupby("date").size(); P["n_all"] = P.date.map(n_all)
hi = P[P.dv60_med >= 1e7]; mid = P[(P.dv60_med >= 5e6) & (P.dv60_med < 1e7)]
hi = hi.assign(n_hi=hi.date.map(hi.groupby("date").size()))
base = hi[hi.n_hi >= 6].sort_values("gap_pre").groupby("date").head(12).assign(part="base")
def stats(X):
    out = {}
    for era in ["2016–23", "2024 … 2026-09", "live"]:
        x = X[(X.era == era) & X.filled]
        out[f"{era} n"] = len(x); out[f"{era} mean"] = x.y.mean(); out[f"{era} PF"] = pf(x.y)
    return out
print("# GF-77 — the flush-day tier\n")
print("Eligible count n_all (every depth ≥ $2M, Nasdaq/AMEX, rvol < 0.02) — days by n_all:",
      {k: int(v) for k, v in pd.cut(n_all, [0, 5, 10, 20, 30, 50, 1e4]).value_counts().sort_index().items()}, "\n")
rows = [dict(variant="base only (≥ $10M, n_hi ≥ 6, deepest 12)", **stats(base))]
for T in (15, 20, 30, 40, 50):
    flush = set(n_all[n_all >= T].index)
    for K in (6, 12):
        add = mid[mid.date.isin(flush)].sort_values("gap_pre").groupby("date").head(K).assign(part="flush 5–10M")
        rows.append(dict(variant=f"T {T}: + deepest {K} $5–10M", **stats(pd.concat([base, add]))))
        rows.append(dict(variant=f"T {T}:   the added {K} alone", **stats(add)))
    wide = hi[hi.date.isin(flush)].sort_values("gap_pre").groupby("date").head(20)
    extra = wide.merge(base[["ticker", "date"]], on=["ticker", "date"], how="left", indicator=True)
    extra = extra[extra._merge == "left_only"].drop(columns="_merge")
    rows.append(dict(variant=f"T {T}: base widened to 20 on flush days", **stats(pd.concat([base, extra]))))
    rows.append(dict(variant=f"T {T}:   the added ≥ $10M slots alone", **stats(extra)))
print(md(pd.DataFrame(rows)))
# the base sleeve's own trades by the day's n_all
b = base[base.filled].copy(); b["flush"] = pd.cut(b.n_all, [0, 10, 20, 30, 50, 1e4], labels=["≤ 10", "11–20", "21–30", "31–50", "> 50"])
print("\n### the base sleeve's trades by the day's n_all\n")
print(md(b.groupby(["era", "flush"], observed=True).y.agg(["size", "mean"]).reset_index()))
