"""GapFader GF-95 — the breadth flag on STOCKS only (user 2026-12-07: "Yes" to re-measuring it on the Oms's universe). GF-92's
pre_late share counted every name of GF-83's universe (dv60_med ≥ $10M, close(D−1) ≥ $1) — ETFs included (SPY, QQQ, TQQQ,
SOXL …); the Oms's L1 sees only its universe, common stock and ADRs (Massive CS / ADRC). Here the same share on the
names that are a STOCK on the day (data/v2/ticker_types is_stock, the dated join): its agreement with GF-92's, then
GF-94 rerun on it (GF_GAUGE=…/gauges_v4_live_cs.parquet).
    cd research && python3 -u scripts/equity/gapfader_v4_breadth_cs.py > data/equity/gapfader/v4b/results/v4_breadth_cs.md 2> logs/gapfader_v4_breadth_cs.log; echo exit $?
"""
import glob, os
import numpy as np, pandas as pd, duckdb

OUT = "data/equity/gapfader/universe60"
L = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(os.path.join(OUT, "late", "*.parquet")))], ignore_index=True)
L = L[L.pre_late.between(-0.6, 1.0)]
ty = duckdb.sql("SELECT ticker, from_date, to_date FROM 'data/v2/ticker_types.parquet' WHERE is_stock").df()
con = duckdb.connect(); con.register("L", L); con.register("ty", ty)
L = con.execute("""SELECT L.*, EXISTS (SELECT 1 FROM ty WHERE ty.ticker = L.ticker AND CAST(L.date AS DATE) BETWEEN ty.from_date
                   AND coalesce(ty.to_date, DATE '2100-01-01')) AS is_stock FROM L""").df()
# ⭐ GF-96 (2026-12-07): AT the previous close counts as at-or-below — with a tolerance: the 1s bars store the vwap as FLOAT32,
# so a stock trading exactly at its close (AEG 8.60 / 8.60) came back +4e-8 and counted UP at random (the Oms's replay of
# 12-04 counts it, exactly, as 0: 38 such names, +1.3 pp). TOL absorbs float32's ~1e-7 relative error.
TOL = float(os.environ.get("GF_FLAT_TOL", "1e-6"))
G = L.groupby("date").agg(share_all=("pre_late", lambda s: 100 * (s <= TOL).mean()), n_all=("pre_late", "size")).reset_index()
S = L[L.is_stock].groupby("date").agg(share_pre_late=("pre_late", lambda s: 100 * (s <= TOL).mean()), n_stock=("pre_late", "size")).reset_index()
G = G.merge(S, on="date", how="left")
G.to_parquet(os.path.join(OUT, "gauges_v4_live_cs.parquet"))
wa, ws = G.share_all >= 50, G.share_pre_late >= 50
print("# GF-95 — the breadth flag on stocks only\n")
print(f"days {len(G):,}; names per day (median): all {G.n_all.median():.0f}, stocks {G.n_stock.median():.0f} "
      f"({(1 - G.n_stock / G.n_all).median():.0%} of the universe is not a stock)\n")
print(f"the share, stocks vs all: corr {G.share_pre_late.corr(G.share_all):.3f}, mean difference {(G.share_pre_late - G.share_all).mean():+.2f} pp, "
      f"|diff| p90 {(G.share_pre_late - G.share_all).abs().quantile(.9):.2f} pp; the weak flag agrees on {(wa == ws).mean():.1%} of days "
      f"(weak: all {wa.mean():.1%}, stocks {ws.mean():.1%}; all-only {(wa & ~ws).sum()}, stocks-only {(ws & ~wa).sum()})\n")
for era, m in [("2016–23", G.date < "2024-01-01"), ("2024–26", (G.date >= "2024-01-01") & (G.date <= "2026-09-04")), ("live", G.date >= "2026-10-26")]:
    print(f"- {era}: agree {((wa == ws)[m]).mean():.1%} of {m.sum()} days")
