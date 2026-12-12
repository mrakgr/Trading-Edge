#!/usr/bin/env python3
r"""Snoozer S54 — a LINEAR expectancy model instead of (or on top of) the gates (user 2026-12-12: "we should try fitting a linear model
on some of the LongSnoozer and ShortSnoozer features, especially the % move in the last hour … We know that the expectancy improves
with the move size … Back when we were making them we knew only about gates, and weren't really combining those with linear sizing
features."). Population per side (snoozer_1559.parquet, the 15:59-causal features; the books' guards: a fill, the last hour traded,
dv_over_open15 defined, gaps ≤ 3,450): LONG chg60k59 < −6 % (r = ovn_from_lim59), SHORT chg60k59 > +8 % (r = −ovn_from_lim59).
Features (clipped to the fit's 1/99 %, standardized): lm = ln|chg60k59| (the move), lv = ln volat_open30, inten59, pers59,
g = gaps / 3540, lp = ln p1559, ldv = ln dv_0945_tape, ldl = ln dv_lh59. MODEL = GapFader's model B form: P(win) logit, the mean
win and the mean loss log-link → mean = pW − (1−p)L, PF−1 = pW / ((1−p)L) − 1. FIT 2016-08 → 2022-12, TEST 2023-01 → 2026-09.
Books (units = PF−1 / the fit-era mean PF−1; r in %):
  cells       the production cells and weights (S50)
  cells+size  the same trades, sized by the model's PF−1 (gates + linear sizing)
  linear      every candidate with predicted mean ≥ m, sized by PF−1; m set on the FIT era to give the cells' fit-era count
    cd research && python3 scripts/equity/snoozer_linear.py > data/equity/snoozer_linear.md 2> logs/snoozer_linear.log
"""
import numpy as np, pandas as pd

F = pd.read_parquet('data/equity/flushfader/snoozer_1559.parquet')
F = F[F.px_lim_1559_1600.notna() & (F.nb60k59 > 0) & F.dv_over_open15.notna() & (F.gaps <= 3450)].copy()
F['date'] = pd.to_datetime(F.date)
REF = pd.read_parquet('data/flushfader_gate_review/snoozer_reference_book.parquet')
REF['date'] = pd.to_datetime(REF.trade_date)


def irls(X, y, link, it=200):
    b = np.zeros(X.shape[1])
    if link == 'log': b[0] = np.log(y.mean())
    for _ in range(it):
        eta = X @ b
        if link == 'logit': mu = 1 / (1 + np.exp(-eta)); w = mu * (1 - mu) + 1e-12; z = eta + (y - mu) / w
        else: mu = np.exp(eta); w = mu; z = eta + (y - mu) / mu
        bn = np.linalg.solve((X * w[:, None]).T @ X + 1e-6 * np.eye(X.shape[1]), (X * w[:, None]).T @ z)
        if np.max(np.abs(bn - b)) < 1e-10: return bn
        b = bn
    return b


def pf(x): x = np.asarray(x); l = -x[x < 0].sum(); return np.inf if l == 0 else x[x > 0].sum() / l


def trim(x, q=0.05):
    x = np.sort(np.asarray(x)); return x[int(len(x) * q):]


FEATS = ['lm', 'lv', 'inten59', 'pers59', 'g', 'lp', 'ldv', 'ldl']
for side, cut, sg in (('long', -0.06, 1), ('short', 0.08, -1)):
    D = (F[F.chg60k59 < cut] if side == 'long' else F[F.chg60k59 > cut]).copy()
    D['r'] = sg * D.ovn_from_lim59 * 100
    D['lm'] = np.log(D.chg60k59.abs()); D['lv'] = np.log(D.volat_open30.clip(lower=1e-5)); D['g'] = D.gaps / 3540
    D['lp'] = np.log(D.p1559); D['ldv'] = np.log(D.dv_0945_tape.clip(lower=1)); D['ldl'] = np.log(D.dv_lh59.clip(lower=1))
    D = D[np.isfinite(D[FEATS]).all(axis=1) & np.isfinite(D.r)].reset_index(drop=True)
    fit = (D.date < '2023-01-01').values
    Z = {}
    for f in FEATS:
        lo, hi = np.quantile(D.loc[fit, f], [0.01, 0.99]); v = D[f].clip(lo, hi); Z[f] = (v - v[fit].mean()) / v[fit].std()
    X = np.column_stack([np.ones(len(D))] + [Z[f].values for f in FEATS])
    win = D.r.values > 0
    bp = irls(X[fit], win[fit] * 1.0, 'logit'); bw = irls(X[fit & win], D.r.values[fit & win], 'log'); bl = irls(X[fit & ~win], -D.r.values[fit & ~win], 'log')
    p = 1 / (1 + np.exp(-(X @ bp))); W = np.exp(X @ bw); L = np.exp(X @ bl)
    D['mean_hat'] = p * W - (1 - p) * L; D['k'] = p * W / ((1 - p) * L) - 1
    R = REF[REF.side == side][['symbol', 'date', 'cell', 'weight']].rename(columns={'symbol': 'ticker'})
    D = D.merge(R, on=['ticker', 'date'], how='left'); D['in_cells'] = D.cell.notna()
    kscale = D.loc[fit & (D.k > 0), 'k'].mean()
    print(f'## {side.upper()} — population {len(D):,} ({fit.sum():,} fit / {(~fit).sum():,} test); in the cells {D.in_cells.sum()}\n')
    print('coefficients (standardized; + = more of the feature): ' + ' · '.join(f'{f}: P(win) {bp[i + 1]:+.2f}, win {bw[i + 1]:+.2f}, loss {bl[i + 1]:+.2f}' for i, f in enumerate(FEATS)) + '\n')
    nc = D[fit & D.in_cells].shape[0]
    m = np.sort(D.loc[fit, 'mean_hat'].values)[::-1][nc - 1]
    books = {'cells (S50 weights)': (D.in_cells, D.weight.fillna(0)),
             'cells + linear size': (D.in_cells, (D.k / kscale).clip(lower=0)),
             f'linear: predicted mean ≥ {m:.2f} %, sized': (D.mean_hat >= m, (D.k / kscale).clip(lower=0)),
             'linear, flat weight': (D.mean_hat >= m, pd.Series(1.0, index=D.index))}
    rows = []
    for nm, (sel, u) in books.items():
        for era, em in (('fit 2016-22', fit), ('TEST 2023-26', ~fit)):
            s = sel.values & em & (u.values > 0); x = D.r.values[s] * u.values[s]
            rows.append(dict(book=nm, era=era, trades=int(s.sum()), units=round(u.values[s].sum(), 1), net=round(x.sum(), 1),
                             per_unit=round(x.sum() / max(u.values[s].sum(), 1e-9), 2), PF=round(pf(x), 2), PF_trim5=round(pf(trim(x)), 2),
                             win=round((D.r.values[s] > 0).mean() * 100, 1)))
    print(pd.DataFrame(rows).to_markdown(index=False), '\n')
    T = D[~fit]
    print('TEST, by year (net · PF): ' + ' | '.join(
        f"{y}: cells {(T[(T.date.dt.year == y) & T.in_cells].r * T[(T.date.dt.year == y) & T.in_cells].weight).sum():+.0f} · "
        f"{pf((T[(T.date.dt.year == y) & T.in_cells].r * T[(T.date.dt.year == y) & T.in_cells].weight).values):.2f} / linear "
        f"{(T[(T.date.dt.year == y) & (T.mean_hat >= m)].r * (T[(T.date.dt.year == y) & (T.mean_hat >= m)].k / kscale).clip(lower=0)).sum():+.0f} · "
        f"{pf((T[(T.date.dt.year == y) & (T.mean_hat >= m)].r * (T[(T.date.dt.year == y) & (T.mean_hat >= m)].k / kscale).clip(lower=0)).values):.2f}"
        for y in sorted(T.date.dt.year.unique())) + '\n')
    D.to_parquet(f'data/equity/snoozer_linear_{side}.parquet', index=False)
