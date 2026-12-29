#!/usr/bin/env python3
r"""GH-52 — U1000 OUTSIDE U0930's days: does a class still work, e.g. when the volume comes in AFTER 09:30? (2026-12-29, user: "Is
there a class of trades on U1000 that doesn't pass the U0930 gates, but does well regardless. Maybe those trade in which the volume
comes in after 9:30?")
The book: GH-51's (u1000_book.parquet, production exits). "U0930's days" = the stock-days GH-45's U0930 rule shorts (the borrow
signal list). The rest are split by where the volume came: `late` = ln(rvol30 / pm rvol) — the first half hour's volume against the
premarket's, each on the 60-session median — plus rvol30 and pm rvol themselves.
    cd research && python3 scripts/equity/gaphv_u1000_late.py > data/equity/gaphv/u1000_late.md 2> logs/gaphv_u1000_late.log
"""
import io, contextlib, sys, numpy as np, pandas as pd
sys.path.insert(0, 'scripts/equity')
with contextlib.redirect_stdout(io.StringIO()):
    from gaphv_exits import pf
A = pd.read_parquet('data/equity/gaphv/u1000_book.parquet')
S = pd.read_parquet('data/equity/gaphv/gaphv_borrow_signals.parquet')
key = set(zip(S.ticker, pd.to_datetime(S.date).dt.date))
A['in_u0930'] = [(t, pd.Timestamp(d).date()) in key for t, d in zip(A.ticker, A.d)]
A['late'] = A.lrv30 - A.lrvpm
ERAS = ['2016–20', '2021 … 09-04', 'held out']
def cell(g): return ' | '.join(f'{pf(g[g.era == e].y.values) - 1:+.2f} ({(g.era == e).sum()})' for e in ERAS)
B = A[~A.in_u0930]; fit = B[B.era == '2016–20']
print('# GH-52 — U1000 outside U0930\'s days, by where the volume came\n')
print(__doc__.split('\n')[3] + '\n')
print(f'| book | {" | ".join(ERAS)} |\n|---|---|---|---|')
print(f'| U0930\'s days | {cell(A[A.in_u0930])} |\n| **the rest** | {cell(B)} |\n')
for c, lab in (('late', 'ln(rvol30 / pm rvol) — volume after the open vs before'), ('lrv30', 'ln rvol30'), ('lrvpm', 'ln pm rvol'),
               ('nb30', 'traded seconds 09:30–10:00'), ('run10', 'open → 10:00, %'), ('volat30', 'volat30'), ('lpx', 'ln price')):
    q = np.nanquantile(fit[c], [0.2, 0.4, 0.6, 0.8]); b = np.searchsorted(q, B[c].values, side='right'); e = [-np.inf] + list(q) + [np.inf]
    print(f'### {lab} (`{c}`), the rest only\n\n| quintile | range | {" | ".join(ERAS)} |\n|---|---|---|---|---|')
    for k in range(5): print(f'| Q{k+1} | {e[k]:.3g} … {e[k+1]:.3g} | {cell(B[b == k])} |')
    print()
print('### pm rvol tercile × rvol30 tercile, the rest only (terciles on 2016–20)\n')
qa = np.nanquantile(fit.lrvpm, [1/3, 2/3]); qb = np.nanquantile(fit.lrv30, [1/3, 2/3])
ia = np.searchsorted(qa, B.lrvpm.values, side='right'); ib = np.searchsorted(qb, B.lrv30.values, side='right')
print(f'cuts: pm rvol {np.round(np.exp(qa), 3)}, rvol30 {np.round(np.exp(qb), 2)}\n')
print(f'| pm rvol | rvol30 | {" | ".join(ERAS)} |\n|---|---|---|---|---|')
for i in range(3):
    for j in range(3): print(f'| T{i+1} | T{j+1} | {cell(B[(ia == i) & (ib == j)])} |')
print('\n### late volume × the open → 10:00 move, the rest only (terciles on 2016–20)\n')
qa = np.nanquantile(fit.late, [1/3, 2/3]); qb = np.nanquantile(fit.run10, [1/3, 2/3])
ia = np.searchsorted(qa, B.late.values, side='right'); ib = np.searchsorted(qb, B.run10.values, side='right')
print(f'cuts: late {np.round(qa, 2)}, run10 {np.round(qb, 2)} %\n')
print(f'| late | run10 | {" | ".join(ERAS)} |\n|---|---|---|---|---|')
for i in range(3):
    for j in range(3): print(f'| T{i+1} | T{j+1} | {cell(B[(ia == i) & (ib == j)])} |')
