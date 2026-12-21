#!/usr/bin/env python3
r"""GF-107f (2026-12-21) — the gap-up short split by EARNINGS: is the gap the reaction to an Item 2.02 8-K filed since
the previous session's close (accept time in (D−1 16:00 ET, D 09:30 ET])? Source: data/options/pead/earnings_md500k.parquet
(point-in-time CIK → ticker, 2015-06 … 2026-11-10). Nasdaq, stocks, rvol < 0.02, the cross gap ≥ +10 %.
Run: python3 -u scripts/equity/gapfader_short_earnings.py > data/equity/gapfader/v4s/short_earnings.md"""
import numpy as np, pandas as pd
src = open("scripts/equity/gapfader_short_rules.py").read()
exec(src[:src.index('print("# GF-107b')])
E = pd.read_parquet("data/options/pead/earnings_md500k.parquet")[["ticker", "accept_et"]].drop_duplicates()
E["accept_et"] = pd.to_datetime(E.accept_et)
days = np.array(sorted(ALL.date.unique()))
prev = dict(zip(days[1:], days[:-1]))
Q = P[P.gap_cross >= 0.10].copy()
Q["lo"] = pd.to_datetime(Q.date.map(prev)) + pd.Timedelta(hours=16)
Q["hi"] = pd.to_datetime(Q.date) + pd.Timedelta(hours=9, minutes=30)
m = Q[["ticker", "date", "lo", "hi"]].merge(E, on="ticker")
m = m[(m.accept_et > m.lo) & (m.accept_et <= m.hi)]
Q["earn"] = Q.set_index(["ticker", "date"]).index.isin(m.set_index(["ticker", "date"]).index)
Q["covered"] = Q.ticker.isin(set(E.ticker))
print("# GF-107f — the gap-up short: earnings gaps vs the rest\n")
print(f"Nasdaq, stocks, rvol < 0.02, cross gap ≥ +10 %: {len(Q):,}; tickers in the 2.02 file {Q.covered.mean():.0%}; "
      f"an earnings release overnight {Q.earn.mean():.0%} (2016–23 {Q[Q.era=='2016–23'].earn.mean():.0%}, "
      f"2024–26 {Q[Q.era=='2024–26'].earn.mean():.0%})\n")
B = [(0.10, 0.12), (0.12, 0.15), (0.15, 0.20), (0.20, 9)]
for col, nm in (("y_none_1100", "no target, 11:00"), ("y_1", "v4 exit"), ("y_none_1550", "no target, 15:50")):
    print(f"## {nm}\n\n| rule | 2016–23 | 2024–26 | live |\n|---|---|---|---|")
    for lab, g in (("all ≥ +10 %", Q), ("… earnings", Q[Q.earn]), ("… no earnings", Q[~Q.earn]),
                   ("… no earnings, med > 0", Q[~Q.earn & Q.strong]), ("… earnings, med > 0", Q[Q.earn & Q.strong])):
        print(rowfor(lab, g, col))
    for lo, hi in B:
        b = Q[(Q.gap_cross >= lo) & (Q.gap_cross < hi)]
        tag = f"+{lo:.0%}…{'' if hi > 5 else f'{hi:.0%}'}"
        print(rowfor(f"{tag} earnings", b[b.earn], col)); print(rowfor(f"{tag} no earnings", b[~b.earn], col))
    print()
Q[["ticker", "date", "gap_cross", "earn", "era", "y_none_1100", "y_1"]].to_parquet("data/equity/gapfader/v4s/short_earn_flags.parquet")
