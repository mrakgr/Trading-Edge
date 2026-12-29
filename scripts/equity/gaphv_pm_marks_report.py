#!/usr/bin/env python3
r"""GH-55 — the GapFader HV books by the entry's distance from the PREMARKET PRICE an hour or two before the open (2026-12-29, user: "What
about the price an hour or two before the open relative to it?"). m<hhmm> = entry / the last 1 s VWAP before the mark − 1 (pm_marks.parquet);
a mark counts only when the stock traded in the hour before it (else "stale", shown apart). Entry: the official open (U0930 / D0930), the
10:00 $5k VWAP (U1000 / D1000). The books and exits as GH-54 (ewma_books.parquet). PF − 1 (n), 2016–20 / 2021 … 09-04 / held out.
For reference GH-28's `pm_trend` (the 09:25 price vs the premarket VWAP) is shown beside.
    cd research && python3 scripts/equity/gaphv_pm_marks.py > logs/gaphv_pm_marks.log 2>&1
    cd research && python3 scripts/equity/gaphv_pm_marks_report.py > data/equity/gaphv/pm_marks.md 2> logs/gaphv_pm_marks_report.log
"""
import io, contextlib, sys, numpy as np, pandas as pd
sys.path.insert(0, 'scripts/equity')
with contextlib.redirect_stdout(io.StringIO()):
    from gaphv_exits import pf
ERAS = ['2016–20', '2021 … 09-04', 'held out']
def cell(g): return ' | '.join(f'{pf(g[g.era == e].y.values) - 1:+.2f} ({(g.era == e).sum()})' for e in ERAS)
A = pd.read_parquet('data/equity/gaphv/ewma_books.parquet')
M = pd.read_parquet('data/equity/gaphv/pm_marks.parquet'); F = pd.read_parquet('data/equity/gaphv/features.parquet', columns=['ticker', 'd', 'pm_trend'])
F['d'] = pd.to_datetime(F.d).dt.date
A = A.merge(M, on=['ticker', 'd'], how='left').merge(F, on=['ticker', 'd'], how='left')
MK = ['0730', '0830', '0900']
for m in MK: A[f'm{m}'] = np.where(A[f'v{m}'] > 0, 100 * (A.px / A[f'p{m}'] - 1), np.nan)
BINS = [-np.inf, -20, -10, -5, -2, 2, 5, 10, 20, np.inf]
def lab(k): return f'{BINS[k]:g} … {BINS[k + 1]:g} %'
print('# GH-55 — the books by the entry vs the premarket price an hour or two before the open\n')
print(__doc__.split('\n\n')[0].split('\n', 1)[1].replace('\n', ' ') + '\n')
for side in ('U0930', 'D0930', 'U1000', 'D1000'):
    for book in (('rule', 'universe') if side.endswith('0930') else ('universe',)):
        B = A[(A.side == side) & (A.rule if book == 'rule' else True)]
        rho = ' · '.join(f'm{m} {B[[f"m{m}", "y"]].corr("spearman").iloc[0, 1]:+.3f}' for m in MK)
        rt = B[['pm_trend', 'y']].corr('spearman').iloc[0, 1]
        print(f'## {side}, {book} — {len(B):,} trades: {cell(B)}\n\nρ with y: {rho} · pm_trend {rt:+.3f}\n')
        for m in MK:
            c = f'm{m}'; b = np.digitize(B[c].values, BINS[1:-1])
            print(f'**entry vs the {m[:2]}:{m[2:]} price** (stale {B[c].isna().mean():.0%}: {cell(B[B[c].isna()])})\n\n| band | {" | ".join(ERAS)} |\n|---|---|---|---|')
            for k in range(len(BINS) - 1):
                g = B[(b == k) & B[c].notna()]
                if len(g): print(f'| {lab(k)} | {cell(g)} |')
            print()
