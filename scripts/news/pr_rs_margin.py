#!/usr/bin/env python3
r"""§28j follow-up 6 — the WIRE reverse-split short sized by IBKR margin, at IBKR fees (user 2026-12-11: "Size the wire
reverse-split book by margin too."). Fills/rules as pr_book_pf.py #1 (SSR-aware take / peg 300 s, exit step30 fb1800),
fees as pr_book_ibkr_fees.py, size = min(1, budget / (V × the US Reg T short requirement per \$ at the signal price s)):
≤ \$2.50 → \$2.50/sh, \$2.50-5 → 100 %, \$5-16.67 → \$5/sh, above → 31.5 %. Concurrency from the signal times (day + t0 seconds) with a
conservative 60-minute hold (the exit is +30 min plus up to 30 min of maker fallback).
    cd research && python3 scripts/news/pr_rs_margin.py > data/news/pr_study/rs_margin.md
"""
import sys
sys.argv = sys.argv[:1]
import numpy as np, pandas as pd
exec(open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0])     # pl(), ssr_ib(), side_fee(), pf()
X = 'step30 fb1800'
d = ld('data/news/pr_fill_short_rs/sim_peg.parquet').merge(pd.read_parquet('data/news/borrow/reverse_split_ssr.parquet')[['id', 'ssr']], on='id').reset_index(drop=True)
r = ssr_ib(d, 'take|500bp', 'peg inside 300s|500bp', X)
r['s'], r['t0'], r['day'] = d.s.values, (pd.to_datetime(d.day) + pd.to_timedelta(d.t0, unit='s')).values, d.day.values
r = r[r.f.astype(bool)].reset_index(drop=True)
p = r.s
req = np.where(p <= 2.5, 2.5 / p, np.where(p <= 5, 1.0, np.where(p <= 16.67, 5.0 / p, 0.315)))
r['margin5k'] = 5000 * req
yrs = (pd.to_datetime(r.day).max() - pd.to_datetime(r.day).min()).days / 365.25
print(f'# Wire reverse-split short — IBKR fees, sized by margin\n\n{len(r)} fills {r.day.min()} → {r.day.max()} ({yrs:.2f} yr); '
      f'signal price median \\${p.median():.2f}, p25 \\${p.quantile(.25):.2f}; margin for a \\$5k short: median \\${r.margin5k.median():,.0f}, '
      f'p75 \\${r.margin5k.quantile(.75):,.0f}, p90 \\${r.margin5k.quantile(.9):,.0f}, max \\${r.margin5k.max():,.0f}.\n')
t = r.t0.sort_values().values
cc = pd.Series([((t >= x) & (t < x + np.timedelta64(60, 'm'))).sum() for x in t]).value_counts().sort_index()
print(f'Fills open at once (60-min hold), count of signals by overlap: {cc.to_dict()}.\n')
rows = []
for fl in (0.0, 0.05, 0.10):
    for B in (25000, 40000, 50000, 75000, None):
        m = r.s >= fl
        w = np.ones(m.sum()) if B is None else np.minimum(1.0, B / r.margin5k[m])
        x = r.ib[m] * w; s = x.sort_values(ascending=False)
        rows.append(dict(floor=f'{fl * 100:.0f}c', margin_budget='none (\\$5k)' if B is None else f'\\${B // 1000}k', fills=int(m.sum()),
                         full_5k=f'{(w >= 1).mean() * 100:.0f}%', median_notional=round(5000 * np.median(w)),
                         usd=round(x.sum()), usd_per_yr=round(x.sum() / yrs), PF=round(pf(x), 2), PF_wo_top3=round(pf(s.iloc[3:]), 2)))
print(pd.DataFrame(rows).to_markdown(index=False), '\n')
r['band'] = pd.cut(p, [0, 0.05, 0.10, 0.20, 0.50, 1, 2.5, 1e9], right=False, labels=['<5c', '5-10c', '10-20c', '20-50c', '50c-1', '1-2.5', '>2.5'])
w = np.minimum(1.0, 50000 / r.margin5k)
print('## By band (IBKR fees): \\$5k, and at a \\$50k margin budget\n')
print(r.assign(x50=r.ib * w).groupby('band', observed=True).agg(fills=('ib', 'size'), usd_5k=('ib', 'sum'), PF_5k=('ib', pf), usd_50k=('x50', 'sum')).round(2).to_markdown())
