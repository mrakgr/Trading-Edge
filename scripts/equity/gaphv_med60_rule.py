#!/usr/bin/env python3
r"""GH-63 — a med60 floor on the DECIDED opening books (2026-12-29, user: "What about using a med60 floor on the new gap open books? … there were some
very strong squeezers that went up 200 % in a gap up squeeze. Can you dig up which examples we went over when making the volatility stops?").
GH-7 tested the dv60_med floor on the OLD loose books (GH-6 exits) and rejected it ("removes the edge with the tail"). Here: GH-45/46's U0930 and
D0930 rule books (the signal list), the production exits (GH-24: the one volatility-stop EWMA, U0930 V30 · BAR from 11:00, D0930 the M2 break from
13:00, out 15:30). dv60 = the median close × volume over the 60 sessions before the day (gaphv_events, causal; the universe floor is \$500k).
Also the worst trades with their dv60 / vol60 (shares) / price, and the "thin shares at a high price" cell of GH-9 (vol60 < 200k AND open ≥ \$10).
    cd research && python3 scripts/equity/gaphv_med60_rule.py > data/equity/gaphv/med60_rule.md 2> logs/gaphv_med60_rule.log
"""
import io, contextlib, sys, numpy as np, pandas as pd
sys.path.insert(0, 'scripts/equity')
with contextlib.redirect_stdout(io.StringIO()):
    from gaphv_exits import pf
ERAS = ['2016–20', '2021 … 09-04', 'held out']; YRS = {'2016–20': 4.4, '2021 … 09-04': 5.68, 'held out': 0.30}
A = pd.read_parquet('data/equity/gaphv/ewma_books.parquet'); A = A[A.rule & A.side.isin(['U0930', 'D0930'])]
E = pd.read_parquet('data/equity/gaphv/events.parquet', columns=['ticker', 'd', 'dv60', 'vol60', 'open', 'gap']); E['d'] = pd.to_datetime(E.d).dt.date
A = A.drop(columns=['gap'], errors='ignore').merge(E, on=['ticker', 'd'], how='left')
def cvar(y, q=0.01): s = np.sort(y); k = max(1, int(len(s) * q)); return s[:k].mean()
print('# GH-63 — a med60 floor on the decided opening books (production exits)\n')
print(__doc__.split('\n\n')[0].split('\n', 1)[1].replace('\n', ' ') + '\n')
for side in ('U0930', 'D0930'):
    B = A[A.side == side]
    print(f'## {side} rule — {len(B):,} trades\n')
    print('| dv60 floor | trades/yr (2021 …) | PF − 1 by era | Σ % kept | worst | CVaR 1 % |\n|---|---|---|---|---|---|')
    for fl in (0.5e6, 1e6, 2e6, 5e6, 10e6):
        g = B[B.dv60 >= fl]
        cells = ' / '.join(f'{pf(g[g.era == e].y.values) - 1:+.2f}' for e in ERAS)
        print(f'| ${fl / 1e6:g}M | {(g.era == ERAS[1]).sum() / YRS[ERAS[1]]:.0f} | {cells} | {g.y.sum() / B.y.sum():.0%} | {g.y.min():.0f} % | {cvar(g.y.values):.1f} % |')
    thin = (B.vol60 < 200e3) & (B.open >= 10)
    for lab, g in (('GH-9\'s cell: vol60 < 200k shares AND open ≥ $10', B[thin]), ('the rest', B[~thin])):
        print(f'| {lab} | {(g.era == ERAS[1]).sum() / YRS[ERAS[1]]:.0f} | ' + ' / '.join(f'{pf(g[g.era == e].y.values) - 1:+.2f}' for e in ERAS) + f' | {g.y.sum() / B.y.sum():.0%} | {g.y.min():.0f} % | {cvar(g.y.values):.1f} % |')
    print(f'\n**The 12 worst {side} trades**\n\n| ticker | day | return | exit | gap | open | dv60 | vol60 (shares) |\n|---|---|---|---|---|---|---|---|')
    for r in B.sort_values('y').head(12).itertuples():
        print(f'| {r.ticker} | {r.d} | {r.y:+.0f} % | — | {100 * r.gap:+.0f} % | ${r.open:.2f} | ${r.dv60 / 1e6:.2f}M | {r.vol60 / 1e3:,.0f}k |')
    print()
# the volatility-stop work's examples
print('## The squeezers from the volatility-stop work (GH-9 … GH-15): are they in the rule books?\n')
X = pd.read_parquet('data/equity/gaphv/ewma_books.parquet'); X = X[X.side == 'U0930'].drop(columns=['gap'], errors='ignore').merge(E, on=['ticker', 'd'], how='left')
print('| ticker | day | in the U0930 universe | in the rule | production return | dv60 | vol60 | open |\n|---|---|---|---|---|---|---|---|')
for t, d in (('PGHL', '2024-11-26'), ('PGHL', '2024-09-10'), ('PGHL', '2024-09-18'), ('ZJYL', '2023-12-18'), ('ZJYL', '2023-12-19'), ('ZJYL', '2023-12-20')):
    r = X[(X.ticker == t) & (X.d.astype(str) == d)]
    if len(r): r = r.iloc[0]; print(f'| {t} | {d} | yes | {bool(r.rule)} | {r.y:+.0f} % | ${r.dv60 / 1e6:.2f}M | {r.vol60 / 1e3:,.0f}k | ${r.open:.2f} |')
    else:
        e = E[(E.ticker == t) & (E.d.astype(str) == d)]
        print(f'| {t} | {d} | no{" (gap " + format(100 * e.gap.iloc[0], "+.1f") + " %)" if len(e) else " (not an event)"} | — | — | ' + (f'${e.dv60.iloc[0] / 1e6:.2f}M | {e.vol60.iloc[0] / 1e3:,.0f}k | ${e.open.iloc[0]:.2f} |' if len(e) else '— | — | — |'))
