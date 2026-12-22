#!/usr/bin/env python3
r"""GF-109b (2026-12-22, user: "should we maybe extend it the other way? Go long if the median is 0 to 0.5% and go short if
the median is -0.5% to 0? I wonder if there is a threshold where longs and shorts become significantly worse?")
The books of GF-109 on the OTHER side's days: the long (GF-108's gated book) on med_gap > 0, the short (GF-107's rules) on
med_gap <= 0, by band, and the cumulative extensions (the long up to +T, the short down to -T).
    cd research && python3 -u scripts/equity/gapfader_cross_side.py > data/equity/gapfader/cross_side.md 2> logs/gapfader_cross_side.log; echo exit $?"""
import numpy as np, pandas as pd
src = open("scripts/equity/gapfader_short_model.py").read()
exec(src[: src.index('print("# GF-107')])

def era(d):
    return np.select([d < "2024-01-01", d <= "2026-09-04", d >= "2026-10-26"], ["2016–23", "2024–26", "live"], "between")

L = pd.read_parquet("data/equity/gapfader/v4news/tagged.parquet")
L["date"] = pd.to_datetime(L.date).dt.strftime("%Y-%m-%d"); L["era"] = era(L.date); L = L[L.era != "between"].copy()
L["u"] = L.pf1.clip(lower=0)
S = P[P.gap_cross >= 0.10].copy(); S["y"] = S.y_none_1100; S = S[np.isfinite(S.y)]
S["date"] = pd.to_datetime(S.date).dt.strftime("%Y-%m-%d"); S["u"] = (S.gap_cross / 0.10).clip(upper=3)

def cell(d):
    if not len(d): return "—"
    return f"{len(d)} ({d.date.nunique()} d) · {d.y.mean():+.2f} % · PF {pf(d.y):.2f} · Σu·y {float((d.u * d.y).sum()):+.0f}"

def bands(D, edges, labels, title):
    print(f"## {title}\n\n| med_gap | " + " | ".join(ERAS) + " |\n|---|" + "---|" * len(ERAS))
    D = D.assign(b=pd.cut(D.med_gap, edges, labels=labels))
    for b in labels:
        g = D[D.b == b]; print(f"| {b} | " + " | ".join(cell(g[g.era == e]) for e in ERAS) + " |")
    print()

E = 1e-6
print("# GF-109b — each side on the other side's days\n\nCells: trades (days) · mean % · PF · Σ units × y.\n")
bands(L[L.med_gap > E], [E, 0.0005, 0.001, 0.002, 0.003, 0.005, 0.01, 1],
      ["0…+0.05", "+0.05…+0.1", "+0.1…+0.2", "+0.2…+0.3", "+0.3…+0.5", "+0.5…+1", "> +1 %"], "the LONG on UP days (med_gap > 0)")
bands(S[S.med_gap <= E], [-1, -0.01, -0.005, -0.003, -0.002, -0.001, -0.0005, E],
      ["< −1 %", "−1…−0.5", "−0.5…−0.3", "−0.3…−0.2", "−0.2…−0.1", "−0.1…−0.05", "−0.05…0"], "the SHORT on DOWN days (med_gap ≤ 0)")

print("## cumulative extensions: the long on med_gap ≤ +T, the short on med_gap > −T (book totals)\n")
print("| T | side | " + " | ".join(ERAS) + " |\n|---|---|" + "---|" * len(ERAS))
for T in (0, 0.0005, 0.001, 0.002, 0.003, 0.005):
    for nm, k in (("long", L[L.med_gap <= T + E]), ("short", S[S.med_gap > -T + E] if T else S[S.med_gap > E])):
        print(f"| +{T:.2%} | {nm} | " + " | ".join(cell(k[k.era == e]) for e in ERAS) + " |")
print("\n### the long by gap depth on UP days ≤ +0.5 % (does depth explain it?)\n")
U = L[(L.med_gap > E) & (L.med_gap <= 0.005)]
U = U.assign(d=pd.cut(U.gap_cross, [-1, -0.15, -0.10, -0.07, -0.05, 0], labels=["≤ −15 %", "−15…−10", "−10…−7", "−7…−5", "−5…0"]))
print("| cross gap | " + " | ".join(ERAS) + " |\n|---|" + "---|" * len(ERAS))
for b in U.d.cat.categories:
    g = U[U.d == b]; print(f"| {b} | " + " | ".join(cell(g[g.era == e]) for e in ERAS) + " |")
