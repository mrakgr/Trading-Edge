r"""GF-107 — the breadth gauges for the gap-up short (user 2026-12-20: "Does it work better when the market is up based on the
median open feature?"). v4's flag is the stocks-only share AT OR BELOW the previous close ≥ 50 % at 09:29:25 (GF-104b), i.e.
the universe's MEDIAN premarket gap ≤ 0. Mirrored: the share AT OR ABOVE (gap ≥ −1e-6, GF-96's tolerance) and the median
gap itself, from GF-104b's per-stock universe60/late25 rows (each stock's last 1s bar before 09:29:25), stocks on the day.
Out: universe60/gauges_short_loo_cs.parquet (date, share_up, share_down, med_gap, n_stock).
    cd research && python3 -u scripts/equity/gapfader_short_breadth.py > logs/gapfader_short_breadth.log 2>&1; echo exit $?
"""
import glob, os
import pandas as pd, duckdb

OUT = "data/equity/gapfader/universe60"
TOL = 1e-6
L = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(os.path.join(OUT, "late25", "*.parquet")))], ignore_index=True)
L = L[L.pre_late25.between(-0.6, 1.0)]
ty = duckdb.sql("SELECT ticker, from_date, to_date FROM 'data/v2/ticker_types.parquet' WHERE is_stock").df()
con = duckdb.connect(); con.register("L", L); con.register("ty", ty)
L = con.execute("""SELECT L.* FROM L WHERE EXISTS (SELECT 1 FROM ty WHERE ty.ticker = L.ticker AND CAST(L.date AS DATE)
                   BETWEEN ty.from_date AND coalesce(ty.to_date, DATE '2100-01-01'))""").df()
G = L.groupby("date").agg(share_up=("pre_late25", lambda s: 100 * (s >= -TOL).mean()),
                          share_down=("pre_late25", lambda s: 100 * (s <= TOL).mean()),
                          med_gap=("pre_late25", "median"), n_stock=("pre_late25", "size")).reset_index()
G.to_parquet(os.path.join(OUT, "gauges_short_loo_cs.parquet"))
old = pd.read_parquet(os.path.join(OUT, "gauges_v4_loo_cs.parquet"))
J = G.merge(old, on="date")
print(f"days {len(G):,}; share_down vs v4's share_pre_late: max |diff| {(J.share_down - J.share_pre_late).abs().max():.4f} pp")
print(f"strong (share_up ≥ 50 %): {(G.share_up >= 50).mean():.1%} of days; weak (share_down ≥ 50 %): {(G.share_down >= 50).mean():.1%}; "
      f"both (flat names straddle): {((G.share_up >= 50) & (G.share_down >= 50)).mean():.1%}")
print(G.med_gap.describe())
