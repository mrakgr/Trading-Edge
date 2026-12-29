#!/usr/bin/env python3
r"""GH-58 — the anchors at a MATCHED trade count (2026-12-29, user: "The reason the 1h EWMA might be doing worse is simply because it ends up being
higher on average than the 1m one. How would it do if we controlled for trade count?"). For each book, each anchor's "faded" group is the
SAME SHARE of the book as the 07:30 price's ≤ −5 % group (its own threshold: the share-quantile of entry / anchor − 1 over the whole book,
all eras pooled); the rest = everything else (a missing anchor counts as not faded). PF − 1 (n), 2016–20 / 2021 … 09-04 / held out.
    cd research && python3 scripts/equity/gaphv_pm_anchor_matched.py > data/equity/gaphv/pm_anchor_matched.md 2> logs/gaphv_pm_anchor_matched.log
"""
import io, contextlib, sys, numpy as np, pandas as pd
sys.path.insert(0, 'scripts/equity')
with contextlib.redirect_stdout(io.StringIO()):
    from gaphv_exits import pf
ERAS = ['2016–20', '2021 … 09-04', 'held out']
def cell(g): return ' / '.join(f'{pf(g[g.era == e].y.values) - 1:+.2f} ({(g.era == e).sum()})' for e in ERAS)
A = (pd.read_parquet('data/equity/gaphv/ewma_books.parquet').merge(pd.read_parquet('data/equity/gaphv/pm_ewma2.parquet'), on=['ticker', 'd'], how='left')
     .merge(pd.read_parquet('data/equity/gaphv/pm_ewma.parquet')[['ticker', 'd', 'ew1h', 'ew2h', 'ew3h']], on=['ticker', 'd'], how='left')
     .merge(pd.read_parquet('data/equity/gaphv/pm_marks.parquet')[['ticker', 'd', 'p0730', 'v0730']].rename(columns={'v0730': 'vol0730'}), on=['ticker', 'd'], how='left'))
ANCH = {'p0730': 'the 07:30 price', 'v0730_1m': 'vol EWMA → 07:30, 1 m', 'v0730_5m': 'vol EWMA → 07:30, 5 m', 'v0730_1h': 'vol EWMA → 07:30, 1 h',
        'v0730_2h': 'vol EWMA → 07:30, 2 h', 'v0800_1h': 'vol EWMA → 08:00, 1 h', 'v0800_2h': 'vol EWMA → 08:00, 2 h',
        't0730_2h': 'time EWMA → 07:30, 2 h', 't0800_2h': 'time EWMA → 08:00, 2 h', 'ew1h': 'vol EWMA → 09:29:25, 1 h', 'ew2h': 'vol EWMA → 09:29:25, 2 h',
        'tdec_1h': 'time EWMA → 09:29:25, 1 h', 'tdec_3h': 'time EWMA → 09:29:25, 3 h'}
for a in ANCH: A['e_' + a] = 100 * (A.px / A[a] - 1)
A.loc[~(A.vol0730 > 0), 'e_p0730'] = np.nan
print('# GH-58 — the premarket anchors at a matched trade count\n')
print(__doc__.split('\n\n')[0].split('\n', 1)[1].replace('\n', ' ') + '\n')
for side, book in (('U0930', 'rule'), ('U0930', 'universe'), ('U1000', 'universe'), ('D0930', 'universe'), ('D1000', 'universe')):
    B = A[(A.side == side) & (A.rule if book == 'rule' else True)]
    share = (B.e_p0730 <= -5).mean()
    print(f'## {side} {book} — {len(B):,} trades; the faded share {share:.1%}\n')
    print('| anchor | its threshold | faded | the rest |\n|---|---|---|---|')
    for a, nm in ANCH.items():
        c = B['e_' + a]; thr = np.nanquantile(c, share * len(B) / c.notna().sum())
        f = c <= thr
        print(f'| {nm} | ≤ {thr:+.1f} % | {cell(B[f])} | {cell(B[~f])} |')
    print()
