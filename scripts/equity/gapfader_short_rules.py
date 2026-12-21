#!/usr/bin/env python3
r"""GF-107b (2026-12-20) — the gap-up short as plain threshold rules (model A/B saturate at the 13 % li clip,
so on strong days they never reach the 0.5 % gate). Nasdaq, stocks, rvol < 0.02, a premarket print; a short at
the cross; exits: v4's (cover at the prev close, else 10:00) and no target to 11:00. Also: how often the short
triggers vs the v4 LONG at the mirrored depth (v4c pool, the gap DOWN ≥ T).
Run: python3 -u scripts/equity/gapfader_short_rules.py > data/equity/gapfader/v4s/short_rules.md"""
import numpy as np, pandas as pd
src = open("scripts/equity/gapfader_short_model.py").read()
exec(src[:src.index('print("# GF-107')])      # the loader: ALL, P, pf, cell, ERAS
YRS = {"2016–23": 8.0, "2024–26": 2.68, "live": 0.11}


def rowfor(lab, d, col):
    out = [lab]
    for e in ERAS:
        x = d[d.era == e]
        out.append(f"{x[col].mean():+.2f} · {pf(x[col]):.2f} · {len(x)} ({len(x)/YRS[e]:.0f}/yr, {x.date.nunique()/YRS[e]:.0f} d/yr)" if len(x) else "")
    return "| " + " | ".join(out) + " |"


print("# GF-107b — the gap-up short as threshold rules\n")
print("Nasdaq, stocks, rvol < 0.02. Cells: mean % · PF · n (trades/yr, days/yr). No cap, equal weight, no borrow fee.\n")
for col, nm in (("y_1", "v4's exit: cover at the prev close, else 10:00"), ("y_none_1100", "no target, 11:00")):
    print(f"## {nm}\n\n| rule | 2016–23 | 2024–26 | live |\n|---|---|---|---|")
    for T in (0.07, 0.10, 0.12, 0.15, 0.20):
        g = P[P.gap_cross >= T]
        print(rowfor(f"gap ≥ +{T:.0%}", g, col))
        print(rowfor(f"… strong (med gap > 0)", g[g.strong], col))
        print(rowfor(f"… not strong", g[~g.strong], col))
        print(rowfor(f"… med gap in (0, +0.5 %]", g[(g.med_gap > 1e-6) & (g.med_gap <= 0.005)], col))
    print()

# frequency vs the v4 long (gap DOWN at the cross ≥ T, same filters)
L = pd.read_parquet("data/equity/gapfader/v4c/pool.parquet")
L = L[L.gap_pre.notna() & np.isfinite(L.y)]
L = L.merge(ok, on=["ticker", "date"], how="inner") if False else L
c = duckdb.connect(); c.register("L0", L[["ticker", "date"]].drop_duplicates()); c.register("ty", ty)
okL = c.execute("""SELECT L0.ticker, L0.date FROM L0 WHERE EXISTS (SELECT 1 FROM ty WHERE ty.ticker = L0.ticker
                   AND CAST(L0.date AS DATE) BETWEEN ty.from_date AND coalesce(ty.to_date, DATE '2100-01-01'))""").df()
L = L.merge(okL, on=["ticker", "date"]); L = L[(L.listing == "XNAS") & (L.rvol < 0.02) & (L.date >= "2016-01-01")]
print("## how often: Nasdaq stocks, rvol < 0.02, 2016-01 … 2026-09-04 (trades/yr · days/yr)\n")
print("| depth | the long (gap DOWN ≥ T) | the short (gap UP ≥ T) |\n|---|---|---|")
yrs = 10.68
for T in (0.03, 0.05, 0.07, 0.10, 0.15):
    a = L[(L.gap_cross <= -T) & (L.date <= "2026-09-04")]; b = P[(P.gap_cross >= T) & (P.date <= "2026-09-04")]
    print(f"| {T:.0%} | {len(a)/yrs:.0f} · {a.date.nunique()/yrs:.0f} | {len(b)/yrs:.0f} · {b.date.nunique()/yrs:.0f} |")
