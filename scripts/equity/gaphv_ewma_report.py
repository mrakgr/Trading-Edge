#!/usr/bin/env python3
r"""GH-54 — the GapFader HV books by the distance from D's EWMA (DawnFader's after-hours anchor) and from D's open, against the gap from D's close.
Entry price: the official open (U0930 / D0930), the 10:00 $5k VWAP (U1000 / D1000). dew = entry / D's EWMA − 1; dop = entry / D's open − 1;
gap = the census gap (the open / D's close − 1); ah = D's EWMA / D's close − 1 (where the after hours left it). Split days dropped.
Books: the production exits (GH-24; gaphv_open_prod / GH-51 / GH-53); "rule" = GH-45's decided rule books (the signal list); "universe" = every
trade of the variant. PF − 1 (n), 2016–20 / 2021 … 09-04 / held out 09-05 … 12-23.
    cd research && python3 scripts/equity/gaphv_ewma.py > logs/gaphv_ewma.log 2>&1
    cd research && python3 scripts/equity/gaphv_ewma_report.py > data/equity/gaphv/ewma.md 2> logs/gaphv_ewma_report.log
"""
import io, contextlib, sys, numpy as np, pandas as pd
sys.path.insert(0, 'scripts/equity')
with contextlib.redirect_stdout(io.StringIO()):
    from gaphv_exits import pf
    from gaphv_open_prod import prod
ERAS = ['2016–20', '2021 … 09-04', 'held out']
W = pd.read_parquet('data/equity/gaphv/ewma.parquet'); W = W[~W.split]
E = pd.read_parquet('data/equity/gaphv/events.parquet', columns=['ticker', 'd', 'gap', 'open'])
S = pd.read_parquet('data/equity/gaphv/gaphv_borrow_signals.parquet'); S['d'] = pd.to_datetime(S.date).dt.date
def era(d):
    dd = pd.to_datetime(d); return np.where(dd.dt.year <= 2020, ERAS[0], np.where(dd <= '2026-09-04', ERAS[1], ERAS[2]))
def cell(g): return ' | '.join(f'{pf(g[g.era == e].y.values) - 1:+.2f} ({(g.era == e).sum()})' for e in ERAS)

P = prod().rename(columns={'r_prod': 'y'}); P['d'] = pd.to_datetime(P.d).dt.date
P = P.merge(E, on=['ticker', 'd']).assign(px=lambda x: x.open)
U1 = pd.read_parquet('data/equity/gaphv/u1000_book.parquet').assign(side='U1000'); D1 = pd.read_parquet('data/equity/gaphv/d1000_book.parquet').assign(side='D1000')
X = pd.read_parquet('data/equity/gaphv/path.parquet', columns=['ticker', 'd', 'x1000'])
T10 = pd.concat([U1, D1])[['ticker', 'd', 'y', 'side']]
T10['d'] = pd.to_datetime(T10.d).dt.date; X['d'] = pd.to_datetime(X.d).dt.date
T10 = T10.merge(X, on=['ticker', 'd']).merge(E, on=['ticker', 'd']).rename(columns={'x1000': 'px'})
A = pd.concat([P[['ticker', 'd', 'y', 'side', 'px', 'gap']], T10[['ticker', 'd', 'y', 'side', 'px', 'gap']]], ignore_index=True)
W['d'] = pd.to_datetime(W.d).dt.date
A = A.merge(W[['ticker', 'd', 'ewma', 'open0', 'close0', 'ah_hi', 'ah_dv']], on=['ticker', 'd'])
A['era'] = era(A.d)
A['dew'] = 100 * (A.px / A.ewma - 1); A['dop'] = 100 * (A.px / A.open0 - 1); A['g'] = 100 * A.gap; A['ah'] = 100 * (A.ewma / A.close0 - 1)
rk = {(t, d, s) for t, d, s in zip(S.ticker, S.d, S.tag)}
A['rule'] = [(t, d, s) in rk for t, d, s in zip(A.ticker, A.d, A.side)]
UP = [-np.inf, 0, 5, 10, 20, 30, 50, 100, np.inf]; DN = [-np.inf, -50, -30, -20, -10, -5, 0, np.inf]
def lab(b, k): return f'{b[k]:g} … {b[k + 1]:g} %'
print('# GH-54 — the GapFader HV books by the distance from D\'s EWMA and from D\'s open\n')
print(__doc__.split('\n\n')[0].split('\n', 1)[1].replace('\n', ' ') + '\n')
for side, bins in (('U0930', UP), ('D0930', DN), ('U1000', UP), ('D1000', DN)):
    for book in (('rule', 'universe') if side.endswith('0930') else ('universe',)):
        B = A[(A.side == side) & (A.rule if book == 'rule' else True)]
        print(f'## {side}, {book} — {len(B):,} trades: {cell(B)}\n')
        for c, nm in (('dew', 'entry vs D\'s EWMA'), ('dop', 'entry vs D\'s open'), ('g', 'the gap (vs D\'s close)')):
            b = np.digitize(B[c].values, bins[1:-1])
            print(f'**{nm}** (`{c}`; ρ with y {B[[c, "y"]].corr("spearman").iloc[0, 1]:+.3f})\n\n| band | {" | ".join(ERAS)} |\n|---|---|---|---|')
            for k in range(len(bins) - 1):
                g = B[b == k]
                if len(g): print(f'| {lab(bins, k)} | {cell(g)} |')
            print()
        # the after-hours move inside gap bands: does the EWMA add to the gap?
        gb = [-np.inf, -20, -10, -4, 0, 4, 10, 20, np.inf] ; ab = [-np.inf, -5, -1, 1, 5, np.inf]
        print(f'**gap × where the after hours left it** (`ah` = D\'s EWMA / D\'s close − 1), PF − 1 (n) 2016 … held out pooled\n')
        ia = np.digitize(B.ah.values, ab[1:-1]); ig = np.digitize(B.g.values, gb[1:-1])
        print('| gap \\ ah | ' + ' | '.join(lab(ab, k) for k in range(len(ab) - 1)) + ' |\n|---|' + '---|' * (len(ab) - 1))
        for i in range(len(gb) - 1):
            if not (ig == i).any(): continue
            cells = []
            for j in range(len(ab) - 1):
                y = B.y.values[(ig == i) & (ia == j)]
                cells.append(f'{pf(y) - 1:+.2f} ({len(y)})' if len(y) >= 20 else (f'({len(y)})' if len(y) else '—'))
            print(f'| {lab(gb, i)} | ' + ' | '.join(cells) + ' |')
        print()
A.to_parquet('data/equity/gaphv/ewma_books.parquet', index=False)
