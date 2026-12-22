#!/usr/bin/env python3
r"""GF-109 (2026-12-22, user: "for the gap fader systems we should restrict trading to outside of the [-0.1%,0.1%] range.
Do we really want to short on updays or go long on downdays if the market breadth is close to flat?")
The day's side is chosen by the universe's median premarket gap at 09:29:25 (med_gap > 0 the short's, else the long's).
Both books split by med_gap in fine bands near zero:
  LONG  = GF-108's gated book (model B >= 0.5 % at the cross, Nasdaq stocks, rvol < 0.02, uncapped), on med_gap <= 0 days;
          y = v4's exit (the prev-close target, else 10:00), units = pf1.
  SHORT = GF-107's rule book (Nasdaq stocks, rvol < 0.02, cross gap >= +10 %), on med_gap > 0 days; y = no target, 11:00;
          units = gap / 10 % capped at 3 (GF-107k).
    cd research && python3 -u scripts/equity/gapfader_flat_market.py > data/equity/gapfader/flat_market.md 2> logs/gapfader_flat_market.log; echo exit $?"""
import numpy as np, pandas as pd
src = open("scripts/equity/gapfader_short_model.py").read()
exec(src[: src.index('print("# GF-107')])      # ALL, P, pf, cell, ERAS (the short's pool, Nasdaq/stocks/rvol filters)

def era(d):
    return np.select([d < "2024-01-01", d <= "2026-09-04", d >= "2026-10-26"], ["2016–23", "2024–26", "live"], "between")

L = pd.read_parquet("data/equity/gapfader/v4news/tagged.parquet")
L["date"] = pd.to_datetime(L.date).dt.strftime("%Y-%m-%d"); L["era"] = era(L.date); L = L[L.era != "between"]
L = L[L.med_gap <= 1e-6].copy(); L["u"] = L.pf1.clip(lower=0)
S = P[(P.gap_cross >= 0.10) & (P.med_gap > 1e-6)].copy()
S["date"] = pd.to_datetime(S.date).dt.strftime("%Y-%m-%d"); S["y"] = S.y_none_1100; S["u"] = (S.gap_cross / 0.10).clip(upper=3)
S = S[np.isfinite(S.y)]
YRS = {"2016–23": 8.0, "2024–26": 2.68, "live": 0.11}

def stats(d):
    if not len(d): return "—"
    return (f"{len(d)} ({d.date.nunique()} d) · {d.y.mean():+.2f} % · PF {pf(d.y):.2f} · "
            f"Σu·y {float((d.u * d.y).sum()):+.0f}")

def table(D, edges, labels, title):
    print(f"## {title}\n\nCells: trades (days) · mean % · PF · Σ units × y (% of a unit).\n")
    print("| med_gap band | " + " | ".join(ERAS) + " |\n|---|" + "---|" * len(ERAS))
    D = D.assign(b=pd.cut(D.med_gap, edges, labels=labels))
    for b in labels:
        g = D[D.b == b]
        print(f"| {b} | " + " | ".join(stats(g[g.era == e]) for e in ERAS) + " |")
    print(f"| **all** | " + " | ".join(stats(D[D.era == e]) for e in ERAS) + " |\n")

print("# GF-109 — the GapFader books by the day's median gap near zero (the side's margin)\n")
table(L, [-1, -0.005, -0.003, -0.002, -0.001, -0.0005, 1e-6],
      ["< −0.5 %", "−0.5…−0.3", "−0.3…−0.2", "−0.2…−0.1", "−0.1…−0.05", "−0.05…0"], "the LONG (med_gap ≤ 0 days)")
table(S, [1e-6, 0.0005, 0.001, 0.002, 0.003, 0.005, 1],
      ["0…+0.05", "+0.05…+0.1", "+0.1…+0.2", "+0.2…+0.3", "+0.3…+0.5", "> +0.5 %"], "the SHORT (med_gap > 0 days)")

print("## dropping the dead zone |med_gap| ≤ T (book totals: trades · PF · Σu·y)\n")
print("| T | side | " + " | ".join(ERAS) + " |\n|---|---|" + "---|" * len(ERAS))
for T in (0, 0.0005, 0.001, 0.0015, 0.002):
    for nm, D in (("long", L), ("short", S)):
        k = D[D.med_gap.abs() > T] if T else D
        print(f"| {T:.2%} | {nm} | " + " | ".join(
            f"{(k.era == e).sum()} · {pf(k[k.era == e].y):.2f} · {float((k[k.era == e].u * k[k.era == e].y).sum()):+.0f}" for e in ERAS) + " |")
print("\nHow many days a year fall in the zone (the universe gauge, 2016–26):")
G2 = ALL[["date", "med_gap"]].drop_duplicates("date")
for T in (0.0005, 0.001, 0.002):
    print(f"- |med_gap| ≤ {T:.2%}: {(G2.med_gap.abs() <= T).mean():.0%} of days")
