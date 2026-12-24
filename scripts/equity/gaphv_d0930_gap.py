#!/usr/bin/env python3
r"""GH-35 (2026-12-24, user: "Let me focus on the D0930 then. It feels weird that nothing we try seems to be moving the needle. What about
the gap %?") — D0930 (gap ≤ −2 %, rvol_pm ≥ 0.25), production exits (gaphv_open_prod.py): PF by |gap| band per window; the gap × rvol
grid; gap floors with and without the rvol ≥ 1 floor (trades/yr · PF (w/o top 3) · per trade %).
    cd research && python3 scripts/equity/gaphv_d0930_gap.py > data/equity/gaphv/d0930_gap.md 2> logs/gaphv_d0930_gap.log"""
import sys, numpy as np, pandas as pd
sys.path.insert(0, 'scripts/equity')
from gaphv_open_prod import prod
P = prod(); P = P[P.side == 'D0930']
E = pd.read_parquet('data/equity/gaphv/events.parquet')
X = P.merge(E[['ticker', 'd', 'rvpm', 'gap', 'open']], on=['ticker', 'd']); X['dd'] = pd.to_datetime(X.d); X['agap'] = -X.gap
W = [('2016–20', X.dd <= '2020-12-31', 4.4), ('2021–23', (X.dd > '2020-12-31') & (X.dd <= '2023-12-31'), 3.0),
     ('2024 … 09-04', (X.dd > '2023-12-31') & (X.dd <= '2026-09-04'), 2.68), ('held out', X.dd > '2026-09-04', 0.30)]
def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
def cell(x, yrs):
    if len(x) < 10: return f'({len(x)})'
    s = x.sort_values(ascending=False); return f'{len(x)/yrs:.0f} · {pf(x):.2f} ({pf(s.iloc[3:]):.2f}) · {x.mean():+.2f}'
GB = [(0.02, 0.03), (0.03, 0.05), (0.05, 0.075), (0.075, 0.10), (0.10, 0.15), (0.15, 0.20), (0.20, 0.30), (0.30, 0.50), (0.50, 1)]
print('# GH-35 D0930 by the gap\n\ntrades/yr · PF (w/o top 3) · per trade %\n\n## by |gap|\n')
print('| gap | ' + ' | '.join(n for n, _, _ in W) + ' | median rvol |\n|---|' + '---|' * (len(W) + 1))
for a, b in GB:
    m = (X.agap >= a) & (X.agap < b)
    print(f'| {a:.1%}–{b:.0%} | ' + ' | '.join(cell(X[m & w].r_prod, y) for _, w, y in W) + f' | {X[m].rvpm.median():.2f} |')
print('\n## gap × rvol (all years to 12-23: n · PF)\n')
RB = [(0.25, 0.5), (0.5, 1), (1, 2), (2, 5), (5, 1e9)]
print('| gap \\ rvol | ' + ' | '.join(f'{a:g}–{b:g}' if b < 1e8 else f'≥ {a:g}' for a, b in RB) + ' |\n|---|' + '---|' * len(RB))
for a, b in ((0.02, 0.05), (0.05, 0.10), (0.10, 0.20), (0.20, 0.35), (0.35, 1)):
    m = (X.agap >= a) & (X.agap < b)
    print(f'| {a:.0%}–{b:.0%} | ' + ' | '.join((lambda x: f'{len(x)} · {pf(x):.2f}' if len(x) >= 20 else f'({len(x)})')(X[m & (X.rvpm >= r0) & (X.rvpm < r1)].r_prod) for r0, r1 in RB) + ' |')
print('\n## floors\n')
print('| rule | ' + ' | '.join(n for n, _, _ in W) + ' |\n|---|' + '---|' * len(W))
for lab, m in [('gap ≤ −2 %, rvol ≥ 0.25 (now)', X.rvpm >= 0.25)] + [(f'gap ≤ −{g:.0%}, rvol ≥ 0.25', (X.agap >= g)) for g in (0.05, 0.10, 0.15)] + \
              [('gap ≤ −2 %, rvol ≥ 1', X.rvpm >= 1)] + [(f'gap ≤ −{g:.0%}, rvol ≥ 1', (X.agap >= g) & (X.rvpm >= 1)) for g in (0.05, 0.10)] + \
              [('gap −10 … −35 %, rvol ≥ 0.25', (X.agap >= 0.10) & (X.agap < 0.35)), ('gap −10 … −35 %, rvol 0.25 … 5', (X.agap >= 0.10) & (X.agap < 0.35) & (X.rvpm < 5))]:
    print(f'| {lab} | ' + ' | '.join(cell(X[m & w].r_prod, y) for _, w, y in W) + ' |')
