#!/usr/bin/env python3
r"""GH-56 — the GapFader HV books by the entry vs a PREMARKET EWMA (half-life 1 … 3 h, from 04:00 to 09:29:25; pm_ewma.parquet), against GH-55's
07:30 price. e<h> = the entry / ew<h> − 1 (%). Entry: the official open (U0930 / D0930; ≈ the 09:29:25 price, GH-48), the 10:00 $5k VWAP (U1000 /
D1000). GH-54's books and exits. PF − 1 (n), 2016–20 / 2021 … 09-04 / held out.
    cd research && python3 scripts/equity/gaphv_pm_ewma_report.py > data/equity/gaphv/pm_ewma.md 2> logs/gaphv_pm_ewma_report.log
"""
import io, contextlib, sys, numpy as np, pandas as pd
sys.path.insert(0, 'scripts/equity')
with contextlib.redirect_stdout(io.StringIO()):
    from gaphv_exits import pf
ERAS = ['2016–20', '2021 … 09-04', 'held out']
def cell(g): return ' | '.join(f'{pf(g[g.era == e].y.values) - 1:+.2f} ({(g.era == e).sum()})' for e in ERAS)
A = (pd.read_parquet('data/equity/gaphv/ewma_books.parquet').merge(pd.read_parquet('data/equity/gaphv/pm_ewma.parquet'), on=['ticker', 'd'], how='left')
     .merge(pd.read_parquet('data/equity/gaphv/pm_marks.parquet')[['ticker', 'd', 'p0730', 'v0730']], on=['ticker', 'd'], how='left'))
HL = ['1h', '1h5', '2h', '2h5', '3h']
for h in HL: A[f'e{h}'] = 100 * (A.px / A[f'ew{h}'] - 1)
A['m0730'] = np.where(A.v0730 > 0, 100 * (A.px / A.p0730 - 1), np.nan)
BINS = [-np.inf, -20, -10, -5, -2, 2, 5, 10, 20, np.inf]
print('# GH-56 — the books by the entry vs a premarket EWMA (half-life 1 … 3 h)\n')
print(__doc__.split('\n\n')[0].split('\n', 1)[1].replace('\n', ' ') + '\n')
print('## The three groups (≤ −5 % · −5 … +10 % · ≥ +10 %) for every anchor\n')
print('| book | anchor | ρ | ≤ −5 % | −5 … +10 % | ≥ +10 % |\n|---|---|---|---|---|---|')
BOOKS = [('U0930', 'rule'), ('U0930', 'universe'), ('U1000', 'universe'), ('D0930', 'rule'), ('D0930', 'universe'), ('D1000', 'universe')]
for side, book in BOOKS:
    B = A[(A.side == side) & (A.rule if book == 'rule' else True)]
    for c in ['m0730'] + [f'e{h}' for h in HL]:
        r = B[[c, 'y']].corr('spearman').iloc[0, 1]
        grp = [B[c] <= -5, (B[c] > -5) & (B[c] < 10), B[c] >= 10]
        print(f'| {side} {book} | {c} | {r:+.3f} | ' + ' | '.join(cell(B[g]).replace(' | ', ' / ') for g in grp) + ' |')
print()
for side, book in BOOKS[:3]:
    B = A[(A.side == side) & (A.rule if book == 'rule' else True)]
    print(f'## {side}, {book} — the bands\n')
    for h in HL:
        c = f'e{h}'; b = np.digitize(B[c].values, BINS[1:-1])
        print(f'**entry vs the {h} EWMA**\n\n| band | {" | ".join(ERAS)} |\n|---|---|---|---|')
        for k in range(len(BINS) - 1):
            g = B[(b == k) & B[c].notna()]
            if len(g): print(f'| {BINS[k]:g} … {BINS[k + 1]:g} % | {cell(g)} |')
        print()
