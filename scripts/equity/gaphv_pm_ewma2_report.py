#!/usr/bin/env python3
r"""GH-57 — the books by the entry vs the early-premarket anchors (pm_ewma2.parquet: volume-weighted EWMAs ENDING at 07:30 / 08:00, time-weighted
EWMAs ending at 07:30 / 08:00 / 09:29:25), against GH-55's 07:30 price (m0730, counted only when the stock traded in the hour before 07:30).
Groups: the entry ≤ −5 % under the anchor · −5 … +10 % · ≥ +10 %. GH-54's books and exits. PF − 1 (n), 2016–20 / 2021 … 09-04 / held out.
    cd research && python3 scripts/equity/gaphv_pm_ewma2.py > logs/gaphv_pm_ewma2.log 2>&1
    cd research && python3 scripts/equity/gaphv_pm_ewma2_report.py > data/equity/gaphv/pm_ewma2.md 2> logs/gaphv_pm_ewma2_report.log
"""
import io, contextlib, sys, numpy as np, pandas as pd
sys.path.insert(0, 'scripts/equity')
with contextlib.redirect_stdout(io.StringIO()):
    from gaphv_exits import pf
ERAS = ['2016–20', '2021 … 09-04', 'held out']
def cell(g): return ' / '.join(f'{pf(g[g.era == e].y.values) - 1:+.2f} ({(g.era == e).sum()})' for e in ERAS)
A = (pd.read_parquet('data/equity/gaphv/ewma_books.parquet').merge(pd.read_parquet('data/equity/gaphv/pm_ewma2.parquet'), on=['ticker', 'd'], how='left')
     .merge(pd.read_parquet('data/equity/gaphv/pm_marks.parquet')[['ticker', 'd', 'p0730', 'v0730']].rename(columns={'v0730': 'vol0730'}), on=['ticker', 'd'], how='left'))
ANCH = ['p0730', 'v0730_1m', 'v0730_5m', 'v0730_1h', 'v0730_2h', 'v0800_1h', 'v0800_2h', 't0730_2h', 't0800_2h', 'tdec_1h', 'tdec_2h', 'tdec_3h']
for a in ANCH: A['e_' + a] = 100 * (A.px / A[a] - 1)
A.loc[~(A.vol0730 > 0), 'e_p0730'] = np.nan
print('# GH-57 — the books by the entry vs early-premarket anchors\n')
print(__doc__.split('\n\n')[0].split('\n', 1)[1].replace('\n', ' ') + '\n')
print('| book | anchor | covered | ρ | ≤ −5 % | −5 … +10 % | ≥ +10 % |\n|---|---|---|---|---|---|---|')
for side, book in (('U0930', 'rule'), ('U0930', 'universe'), ('U1000', 'universe'), ('D0930', 'rule'), ('D0930', 'universe'), ('D1000', 'universe')):
    B = A[(A.side == side) & (A.rule if book == 'rule' else True)]
    for a in ANCH:
        c = 'e_' + a; r = B[[c, 'y']].corr('spearman').iloc[0, 1]
        grp = [B[c] <= -5, (B[c] > -5) & (B[c] < 10), B[c] >= 10]
        print(f'| {side} {book} | {a} | {B[c].notna().mean():.0%} | {r:+.3f} | ' + ' | '.join(cell(B[g]) for g in grp) + ' |')
