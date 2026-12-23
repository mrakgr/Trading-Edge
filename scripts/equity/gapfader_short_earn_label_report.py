#!/usr/bin/env python3
r"""GF-107q step 3 (2026-12-23) — the 2024–26 earnings trades of the gap-up short by what the release SAID (Haiku labels,
gapfader_short_earn_label.py). Equal units, cover 11:00. mean % · PF · trimmed PF−1 · n.
Run: python3 scripts/equity/gapfader_short_earn_label_report.py > data/equity/gapfader/v4s/short_earn_labels.md"""
import json
import numpy as np, pandas as pd
L = pd.read_parquet("data/equity/gapfader/v4s/short_earn_labels.parquet")
L = pd.concat([L[["ticker", "date"]], pd.json_normalize(L.label.map(json.loads))], axis=1)
R = pd.read_parquet("data/equity/gapfader/v4s/short_earn_releases.parquet").rename(columns={"y_none_1100": "y"})[["ticker", "date", "g", "y", "headline"]]
X = R.merge(L, on=["ticker", "date"], how="left")
def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float("inf")
def cell(x):
    if len(x) == 0: return "—"
    s = x.sort_values(); return f"{x.mean():+.2f} · {pf(x):.2f} · {pf(s.iloc[int(len(s) * 0.05):]) - 1:.2f} · {len(x)}"
print("# GF-107q — 2024–26 earnings trades by the release's content\n")
print(f"trades {len(X)}; labelled {X.tone.notna().sum()}; no release found {X.tone.isna().sum()} ({cell(X[X.tone.isna()].y)})\n")
for col in ("guidance", "guidance_vs_consensus", "revenue_vs_consensus", "eps_vs_consensus", "tone", "margin_trend", "record_revenue", "turned_profitable"):
    print(f"## {col}\n\n| value | all | gap +10…15 % | gap ≥ +15 % |\n|---|---|---|---|")
    for v, g in X[X.tone.notna()].groupby(col):
        print(f"| {v} | {cell(g.y)} | {cell(g[g.g < 0.15].y)} | {cell(g[g.g >= 0.15].y)} |")
    print()
print("## catalysts\n\n| catalyst | all |\n|---|---|")
C = X[X.tone.notna()]
print(f"| none | {cell(C[C.catalysts.map(len) == 0].y)} |")
for k in sorted({c for cs in C.catalysts for c in cs}):
    print(f"| {k} | {cell(C[C.catalysts.map(lambda cs: k in cs)].y)} |")
print("\n## Composite: 'unusually bullish' = guidance raised or initiated above consensus, OR tone very_bullish\n")
bull = C.guidance.isin(["raised"]) | C.guidance_vs_consensus.eq("above") | C.tone.eq("very_bullish")
print(f"| set | all | gap +10…15 % | gap ≥ +15 % |\n|---|---|---|---|")
for lab, m in (("bullish", bull), ("not bullish", ~bull)):
    g = C[m]; print(f"| {lab} | {cell(g.y)} | {cell(g[g.g < 0.15].y)} | {cell(g[g.g >= 0.15].y)} |")
print("\n## The 15 worst\n")
print(C.sort_values("y").head(15)[["date", "ticker", "g", "y", "guidance", "guidance_vs_consensus", "revenue_vs_consensus", "tone", "summary"]]
      .assign(summary=lambda d: d.summary.str[:110]).round(3).to_string(index=False))
