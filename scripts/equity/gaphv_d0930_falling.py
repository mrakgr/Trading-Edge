#!/usr/bin/env python3
r"""GH-44 (2026-12-24, user: "Let's use the post-2021 figure. Within the falling book, how do the rate and volatility features behave?") — D0930's
FALLING book (rvol ≥ 0.25, no earnings 8-K, pm volat ≥ 10.9 bp, pm trend ≤ −2.56 %; GH-43) by pm volat, pm rate and rvol thirds (cut on the
falling book's 2016–20 values), and the deeper trend cut. Production exits; n · PF (w/o top 3) · mean % · PF − 1 per window.
    cd research && python3 scripts/equity/gaphv_d0930_falling.py > data/equity/gaphv/d0930_falling.md 2> logs/gaphv_d0930_falling.log"""
import numpy as np, pandas as pd
src = open('scripts/equity/gaphv_d0930_books.py').read().split("\ndef pf(x):")[0]
exec(src)                                                     # S: the D0930 frame with `falling`
Fr = pd.read_parquet('data/equity/gaphv/features.parquet')[['ticker', 'd', 'pm_rate']]
S = S.merge(Fr, on=['ticker', 'd'], how='left'); B = S[S.falling].copy()
def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
W = [('2016–20', B.dd <= '2020-12-31'), ('2021 … 09-04', (B.dd > '2020-12-31') & (B.dd <= '2026-09-04')), ('held out', B.dd > '2026-09-04')]
def cell(x):
    if len(x) < 15: return f'({len(x)})'
    s = x.sort_values(ascending=False); return f'{len(x)} · {pf(x):.2f} ({pf(s.iloc[3:]):.2f}) · {x.mean():+.2f} · {pf(x) - 1:+.2f}'
print(f'# GH-44 Inside D0930\'s falling book ({len(B):,} trades)\n\nn · PF (w/o top 3) · mean % · PF − 1\n')
print('| all | ' + ' | '.join(cell(B[w].r_prod) for _, w in W) + ' |\n')
for f, lab in (('pm_volat', 'pm volat (bp)'), ('pm_rate', 'pm rate'), ('rvpm', 'rvol'), ('pm_trend', 'pm trend (deeper = lower)')):
    c = B[W[0][1]][f].quantile([1 / 3, 2 / 3]).values
    q = np.where(B[f] <= c[0], 'low', np.where(B[f] <= c[1], 'mid', 'high'))
    print(f'## {lab} — thirds cut at {c[0]:.3g} / {c[1]:.3g}\n\n| third | ' + ' | '.join(n for n, _ in W) + ' |\n|---|---|---|---|')
    for k in ('low', 'mid', 'high'): print(f'| {k} | ' + ' | '.join(cell(B[w & (q == k)].r_prod) for _, w in W) + ' |')
    print()

# ---- GH-44b (user: "check volatility, rvol and trend depth together") ----
print('## The three together\n')
C = B[['pm_volat', 'rvpm', 'pm_trend']].corr(method='spearman'); print('Spearman: volat~rvol {:+.2f}, volat~trend {:+.2f}, rvol~trend {:+.2f}\n'.format(C.iloc[0, 1], C.iloc[0, 2], C.iloc[1, 2]))
cv, cr, ct = B[W[0][1]].pm_volat.quantile(2 / 3), B[W[0][1]].rvpm.quantile(2 / 3), B[W[0][1]].pm_trend.quantile(1 / 3)
B['hv'], B['hr'], B['dt'] = B.pm_volat > cv, B.rvpm > cr, B.pm_trend <= ct
B['k'] = B.hv.astype(int) + B.hr.astype(int) + B.dt.astype(int)
print(f'(high volat > {cv:.0f} bp, high rvol > {cr:.2f}, deep trend ≤ {100*ct:.1f} %; each the top third on 2016–20)\n')
print('| conditions met | ' + ' | '.join(n for n, _ in W) + ' |\n|---|---|---|---|')
for k in range(4): print(f'| {k} | ' + ' | '.join(cell(B[w & (B.k == k)].r_prod) for _, w in W) + ' |')
print('\n| rule | ' + ' | '.join(n for n, _ in W) + ' |\n|---|---|---|---|')
for lab, m in (('the whole falling book', B.k >= 0), ('high volat', B.hv), ('high rvol', B.hr), ('deep trend', B.dt), ('high volat OR deep trend', B.hv | B.dt),
               ('any one of three', B.k >= 1), ('two of three', B.k >= 2), ('high volat AND deep trend', B.hv & B.dt)):
    print(f'| {lab} | ' + ' | '.join(cell(B[w & m].r_prod) for _, w in W) + ' |')
# a 3-feature linear score inside the falling book, fit on 2016–20
FE = ['lvol', 'lrv', 'trend']; B['lvol'] = np.log(B.pm_volat); B['lrv'] = np.log(B.rvpm); B['trend'] = B.pm_trend
tr = W[0][1]; lo, hi = B.r_prod[tr].quantile([0.01, 0.99]); cl = {f: B[f][tr].quantile([0.01, 0.99]).values for f in FE}
Z = pd.DataFrame({f: B[f].clip(*cl[f]) for f in FE}); Z = (Z - Z[tr].mean()) / Z[tr].std()
A = np.column_stack([np.ones(tr.sum()), Z[tr].values]); y = B.r_prod[tr].clip(lo, hi).values
b, *_ = np.linalg.lstsq(A, y, rcond=None); res = y - A @ b; se = np.sqrt(np.diag(res @ res / (len(y) - A.shape[1]) * np.linalg.inv(A.T @ A)))
B['pred'] = b[0] + Z.values @ b[1:]
print('\n**a linear score inside the falling book** (fit 2016–20; % per s.d., t): ' + ', '.join(f'{f} {b[i+1]:+.2f} ({b[i+1]/se[i+1]:+.1f})' for i, f in enumerate(FE)))
print('Spearman(pred, r): ' + ' / '.join(f"{B[w][['pred', 'r_prod']].corr(method='spearman').iloc[0, 1]:+.3f}" for _, w in W) + '\n')
c = B[tr].pred.quantile([1 / 3, 2 / 3]).values
print('| score third (cut on 2016–20) | ' + ' | '.join(n for n, _ in W) + ' |\n|---|---|---|---|')
for lab, m in (('low', B.pred <= c[0]), ('mid', (B.pred > c[0]) & (B.pred <= c[1])), ('high', B.pred > c[1])):
    print(f'| {lab} | ' + ' | '.join(cell(B[w & m].r_prod) for _, w in W) + ' |')
