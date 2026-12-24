#!/usr/bin/env python3
r"""GH-31 (2026-12-24, user: "Drop the premarket price and trade size and go with the proposed 3 steps") — the opening shorts with
their PRODUCTION exits (gaphv_open_prod.py, GH-24's ruling), the 4-feature score (log rvol, log pm volat, pm rate, pm pos; clipped
and standardized on 2016–20) fit on 2016–20 by OLS on the production return (clipped 1/99 %), then (a) a GATE on the predicted
return, (b) SIZING by it — units = clip(pred / the fit years' mean pred, 0, 2) — vs every trade at 1 unit.
Account: 1 unit = 15 % of equity, at most 10 units a day (a day over it scaled down), simple sums, gross.
Windows: fit 2016-08 … 2020 · test 2021 … 2026-09-04 · held out 2026-09-05 … 12-23.
    cd research && python3 scripts/equity/gaphv_open_rule.py > data/equity/gaphv/open_rule.md 2> logs/gaphv_open_rule.log"""
import sys, json, numpy as np, pandas as pd
sys.path.insert(0, 'scripts/equity')
from gaphv_open_prod import prod
P = prod()
E = pd.read_parquet('data/equity/gaphv/events.parquet'); F = pd.read_parquet('data/equity/gaphv/features.parquet')
X = P.merge(E[['ticker', 'd', 'rvpm', 'open']], on=['ticker', 'd']).merge(F[['ticker', 'd', 'pm_volat', 'pm_rate', 'pm_pos']], on=['ticker', 'd'])
X['dd'] = pd.to_datetime(X.d)
X['lrv'] = np.log(X.rvpm); X['lvol'] = np.log(X.pm_volat.clip(lower=1)); X['rate'] = X.pm_rate; X['pos'] = X.pm_pos
FE = ['lrv', 'lvol', 'rate', 'pos']
W = [('fit 2016–20', lambda d: d <= '2020-12-31'), ('test 2021 … 09-04', lambda d: (d > '2020-12-31') & (d <= '2026-09-04')),
     ('held out 09-05 … 12-23', lambda d: d > '2026-09-04')]
YRS = [4.4, 5.68, 0.30]
def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
def acct(S, u):
    tot = u.groupby(S.d).transform('sum'); w = 0.15 * u * np.minimum(1, 10 / tot.replace(0, np.nan)).fillna(0)
    a = w * S.r_prod / 100; return a, a.groupby(S.d).sum()
models = {}
for side in ('U0930', 'D0930'):
    S = X[X.side == side].dropna(subset=FE + ['r_prod']).reset_index(drop=True)
    tr = W[0][1](S.dd)
    lo, hi = S.r_prod[tr].quantile([0.01, 0.99]); rc = S.r_prod.clip(lo, hi)
    clip = {f: tuple(S[f][tr].quantile([0.01, 0.99])) for f in FE}
    Z = pd.DataFrame({f: S[f].clip(*clip[f]) for f in FE}); mu, sd = Z[tr].mean(), Z[tr].std(); Z = (Z - mu) / sd
    A = np.column_stack([np.ones(tr.sum())] + [Z[f][tr].values for f in FE])
    b, *_ = np.linalg.lstsq(A, rc[tr].values, rcond=None)
    res = rc[tr].values - A @ b; se = np.sqrt(np.diag(res @ res / (len(res) - A.shape[1]) * np.linalg.inv(A.T @ A)))
    S['pred'] = b[0] + Z.values @ b[1:]
    mp = S.pred[tr].mean()
    print(f'# {side}: {len(S):,} trades — pred ≈ {b[0]:+.2f} % ' + ' '.join(f'{b[i+1]:+.2f}·{f} (t {b[i+1]/se[i+1]:+.1f})' for i, f in enumerate(FE)) + ' (% per 1 s.d.)\n')
    rho = [S[w(S.dd)][['pred', 'r_prod']].corr(method='spearman').iloc[0, 1] for _, w in W]
    print('Spearman(pred, r): ' + ' · '.join(f'{n} {v:+.3f}' for (n, _), v in zip(W, rho)) + '\n')
    print('**by predicted return** (n · mean % · PF):\n')
    print('| pred | ' + ' | '.join(n for n, _ in W) + ' |\n|---|---|---|---|')
    for a, c in ((-99, 0), (0, 1), (1, 2), (2, 3), (3, 5), (5, 99)):
        m = (S.pred >= a) & (S.pred < c)
        cells = []
        for _, w in W:
            x = S[m & w(S.dd)].r_prod; cells.append(f'{len(x)} · {x.mean():+.2f} · {pf(x):.2f}' if len(x) else '—')
        lab = f'< {c:g} %' if a < -50 else (f'≥ {a:g} %' if c > 50 else f'{a:g}–{c:g} %')
        print(f'| {lab} | ' + ' | '.join(cells) + ' |')
    print('\n**rules** (trades/yr · PF · per-unit mean % · account %/yr · worst day %):\n')
    print('| rule | ' + ' | '.join(n for n, _ in W) + ' |\n|---|---|---|---|')
    rules = [('every trade, 1 unit', pd.Series(1.0, index=S.index))]
    for g in (0.0, 1.0, 2.0): rules.append((f'gate: pred ≥ {g:g} %', (S.pred >= g).astype(float)))
    rules.append(('size: pred / mean, 0 … 2', (S.pred / mp).clip(0, 2)))
    rules.append(('gate ≥ 1 % + size', ((S.pred >= 1) * (S.pred / mp).clip(0, 2)).astype(float)))
    for lab, u in rules:
        cells = []
        for (_, w), yrs in zip(W, YRS):
            k = w(S.dd) & (u > 0); x = S[k]
            a, day = acct(S[w(S.dd)], u[w(S.dd)])
            wpf = pf(x.r_prod * u[k])
            cells.append(f'{k.sum() / yrs:.0f} · {wpf:.2f} · {(x.r_prod * u[k]).sum() / u[k].sum():+.2f} · {100 * a.sum() / yrs:+.1f} · {100 * day.min():+.1f}')
        print(f'| {lab} | ' + ' | '.join(cells) + ' |')
    print()
    models[side] = dict(features=FE, coef=dict(zip(['const'] + FE, map(float, b))), clip={f: list(map(float, clip[f])) for f in FE},
                        mu={f: float(mu[f]) for f in FE}, sd={f: float(sd[f]) for f in FE}, mean_pred_fit=float(mp), fit='2016-08 … 2020, production exits')
json.dump(models, open('data/equity/gaphv/open_rule_model.json', 'w'), indent=1)
