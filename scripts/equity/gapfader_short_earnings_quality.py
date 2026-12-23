#!/usr/bin/env python3
r"""GF-107p (2026-12-23, user: "Let's look at the earnings quality. Were the sales breaking out over the last 4 quarters or
was there anything unusually bullish about them?") — the gap-up short's EARNINGS trades (production book, GF-107o)
split by the reported quarter's revenue: breakout = rev(Q) / max(Q−1..Q−4) − 1 (§44a's causal last 4: Q = the latest
quarter ending ≥ 10 days before D, the newest of the 4 ending ≤ 200 days before D), YoY = rev(Q) / rev(Q−4) − 1,
QoQ = rev(Q) / rev(Q−1) − 1. Revenue: Massive's quarterly income statements (data/news/pr_study/financials/, fetched
when missing). The reported revenue is in the release itself, before the 09:30 cross: not a lookahead.
Run: python3 -u scripts/equity/gapfader_short_earnings_quality.py > data/equity/gapfader/v4s/short_earnings_quality.md"""
import io, contextlib, json, os, sys, time, urllib.request
import numpy as np, pandas as pd
src = open("scripts/equity/gapfader_short_sizing.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(src[:src.index('ERAS = ')])
sys.path.insert(0, "scripts/news")
from pr_sales_breakout import fin
key = json.load(open(os.path.expanduser("~/.config/massive/credentials")))
key = key.get("api_key") or key.get("apiKey") or key.get("key") or next(iter(key.values()))
EA = B[B.earn].copy()
for i, t in enumerate(sorted(EA.ticker.unique())):
    if not os.path.exists(f"data/news/pr_study/financials/{t}.json"):
        fin(t, key); time.sleep(0.2)
    if i % 50 == 0: print(f"financials {i}", file=sys.stderr, flush=True)
H = {}
def hist(t):
    if t not in H:
        h = pd.DataFrame(json.load(open(f"data/news/pr_study/financials/{t}.json")))
        if len(h) == 0: h = pd.DataFrame(columns=["period_end", "revenue"])
        h = h[pd.to_numeric(h.revenue, errors="coerce").gt(0)].drop_duplicates("period_end").sort_values("period_end")
        H[t] = (h.period_end.to_numpy(dtype=str), h.revenue.to_numpy(dtype=float))
    return H[t]
def feats(t, day):
    pe, rev = hist(t); d = pd.Timestamp(day)
    i = np.searchsorted(pe, str((d - pd.Timedelta(days=10)).date()), side="right") - 1
    if i < 4 or (d - pd.Timestamp(str(pe[i]))).days > 120 or (d - pd.Timestamp(str(pe[i - 1]))).days > 200: return (np.nan,) * 3
    return rev[i] / rev[i - 4:i].max() - 1, rev[i] / rev[i - 4] - 1, rev[i] / rev[i - 1] - 1
EA[["brk", "yoy", "qoq"]] = [feats(t, d) for t, d in zip(EA.ticker, EA.date)]
y = EA.y_none_1100
print("# GF-107p — the gap-up short's earnings trades by the reported quarter's sales\n")
print(f"earnings trades {len(EA)}; with the 5 quarters needed {EA.brk.notna().sum()} "
      f"(2018–23 {EA[EA.yr < 2024].brk.notna().sum()} of {(EA.yr < 2024).sum()}, 2024–26 {EA[EA.yr >= 2024].brk.notna().sum()} of {(EA.yr >= 2024).sum()})\n")
def cell(x):
    if len(x) < 1: return "—"
    s = x.sort_values(); t = pfw(s.iloc[int(len(s) * 0.05):]) - 1
    return f"{x.mean():+.2f} · {pfw(x):.2f} · {t:.2f} · {len(x)}"
ER = (("2018–23", EA.yr < 2024), ("2024–26", EA.yr >= 2024), ("all", EA.yr > 0))
for col, nm, bands in (("brk", "breakout vs the max of the last 4 quarters", ((-9, 0), (0, 0.05), (0.05, 0.10), (0.10, 0.20), (0.20, 99))),
                       ("yoy", "year over year", ((-9, 0), (0, 0.10), (0.10, 0.20), (0.20, 0.50), (0.50, 99))),
                       ("qoq", "quarter over quarter", ((-9, 0), (0, 0.05), (0.05, 0.10), (0.10, 0.20), (0.20, 99)))):
    print(f"## {nm} (mean % · PF · trimmed PF−1 · n)\n\n| band | 2018–23 | 2024–26 | all | all, gap +15…20 % |\n|---|---|---|---|---|")
    for lo, hi in bands:
        b = (EA[col] >= lo) & (EA[col] < hi)
        lab = f"< {hi:.0%}" if lo < -1 else (f"≥ {lo:.0%}" if hi > 9 else f"{lo:.0%}…{hi:.0%}")
        g = (EA.g >= 0.15) & (EA.g < 0.20)
        print(f"| {lab} | " + " | ".join(cell(y[b & e]) for _, e in ER) + f" | {cell(y[b & g])} |")
    print(f"| unknown | " + " | ".join(cell(y[EA[col].isna() & e]) for _, e in ER) + " | |\n")
print("## The 2024–26 earnings +15…20 % trades\n")
x = EA[(EA.yr >= 2024) & (EA.g >= 0.15) & (EA.g < 0.20)].sort_values("y_none_1100")
print(x[["date", "ticker", "g", "brk", "yoy", "qoq", "y_none_1100"]].round(3).to_string(index=False))
EA[["date", "ticker", "g", "brk", "yoy", "qoq", "y_none_1100", "yr"]].to_parquet("data/equity/gapfader/v4s/short_earnings_quality.parquet")
