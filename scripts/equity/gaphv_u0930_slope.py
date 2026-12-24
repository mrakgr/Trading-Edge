#!/usr/bin/env python3
r"""GH-40 (2026-12-24, user: "Test the 04:00 slope in U0930's score") — U0930's score (GH-31: OLS on the production return, features clipped
and standardized on 2016–20, fit 2016–20) with the premarket 04:00 OLS slope (GH-39) in place of / beside pm pos, and pm_trend for
comparison; read: the coefficients, the out-of-sample Spearman, the +3 % gate.
    cd research && python3 scripts/equity/gaphv_u0930_slope.py > data/equity/gaphv/u0930_slope.md 2> logs/gaphv_u0930_slope.log"""
import sys, numpy as np, pandas as pd
sys.path.insert(0, 'scripts/equity')
from gaphv_open_prod import prod
P = prod(); P = P[P.side == 'U0930']
E = pd.read_parquet('data/equity/gaphv/events.parquet'); F = pd.read_parquet('data/equity/gaphv/features.parquet')
X = (P.merge(E[['ticker', 'd', 'rvpm']], on=['ticker', 'd']).merge(F[['ticker', 'd', 'pm_volat', 'pm_rate', 'pm_pos', 'pm_trend']], on=['ticker', 'd'])
      .merge(pd.read_parquet('data/equity/gaphv/pm_slope.parquet')[['ticker', 'd', 'slope_0400']], on=['ticker', 'd'], how='left'))
X['dd'] = pd.to_datetime(X.d); X['lrv'] = np.log(X.rvpm); X['lvol'] = np.log(X.pm_volat.clip(lower=1)); X['rate'] = X.pm_rate
X['pos'] = X.pm_pos; X['trend'] = X.pm_trend; X['slope'] = X.slope_0400
X = X.dropna(subset=['lrv', 'lvol', 'rate', 'pos', 'trend', 'slope', 'r_prod']).reset_index(drop=True)
W = [('fit 2016–20', X.dd <= '2020-12-31', 4.4), ('test 2021 … 09-04', (X.dd > '2020-12-31') & (X.dd <= '2026-09-04'), 5.68), ('held out', X.dd > '2026-09-04', 0.30)]
def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
print(f'# GH-40 U0930: the 04:00 slope in the score ({len(X):,} trades with every feature)\n')
print('| model | coefficients, % per s.d. (t) | Spearman fit / test / held out | +3 % gate: trades/yr · PF · per trade · acct %/yr — test | held out |\n|---|---|---|---|---|')
for name, FE in (('GH-31: rvol, volat, rate, pos', ['lrv', 'lvol', 'rate', 'pos']), ('pos → slope', ['lrv', 'lvol', 'rate', 'slope']),
                 ('+ slope', ['lrv', 'lvol', 'rate', 'pos', 'slope']), ('pos → trend', ['lrv', 'lvol', 'rate', 'trend']),
                 ('+ slope + trend', ['lrv', 'lvol', 'rate', 'pos', 'slope', 'trend'])):
    tr = W[0][1]; lo, hi = X.r_prod[tr].quantile([0.01, 0.99])
    cl = {f: X[f][tr].quantile([0.01, 0.99]).values for f in FE}
    Z = pd.DataFrame({f: X[f].clip(*cl[f]) for f in FE}); Z = (Z - Z[tr].mean()) / Z[tr].std()
    A = np.column_stack([np.ones(tr.sum()), Z[tr].values]); y = X.r_prod[tr].clip(lo, hi).values
    b, *_ = np.linalg.lstsq(A, y, rcond=None); res = y - A @ b; se = np.sqrt(np.diag(res @ res / (len(y) - A.shape[1]) * np.linalg.inv(A.T @ A)))
    pred = pd.Series(b[0] + Z.values @ b[1:], index=X.index)
    rho = [X[w][['r_prod']].assign(p=pred[w]).corr(method='spearman').iloc[0, 1] for _, w, _ in W]
    g = []
    for _, w, yrs in W[1:]:
        S = X[w]; k = pred[w] >= 3; u = k.astype(float)
        tot = u.groupby(S.d).transform('sum'); a = 0.15 * u * np.minimum(1, 10 / tot.replace(0, np.nan)).fillna(0) * S.r_prod / 100
        g.append(f'{k.sum()/yrs:.0f} · {pf(S[k].r_prod):.2f} · {S[k].r_prod.mean():+.2f} · {100*a.sum()/yrs:+.0f}')
    print(f'| {name} | ' + ' '.join(f'{f} {b[i+1]:+.2f} ({b[i+1]/se[i+1]:+.1f})' for i, f in enumerate(FE)) + ' | ' + ' / '.join(f'{v:+.3f}' for v in rho) + f' | {g[0]} | {g[1]} |')
