#!/usr/bin/env python3
r"""LongSnoozer §S56 — the last-hour MOVE clipped to [6, 15] % or [6, 30] % (user 2026-12-12: "For LongSnoozer what if we clipped it between
[6,15] or [6,30] range? I presume you were winsorizing it, right?" — §S54 winsorized ln|move| at the fit's 1/99 % ≈ [6.0 %, 36 %]).
Data: §S54's long population (data/equity/snoozer_linear_long.parquet; the same 15:59 features, FIT 2016-08 → 2022-12, TEST 2023 →).
  (A) §S54's model refit with ln|move| clipped to ln[6 %, H %], H = 15 / 30 / §S54's 1-99 % (the other features as §S54)
  (B) the CELLS sized by the clipped move alone: units = w_cell × (1 + a (clip(|move|, 6, H) − 6) / (H − 6)), a = 1 or 2
Books: the cells, the cells sized (A: PF−1 units ≤ 3), the linear book (A, the cells' fit-era count); per unit, PF, PF w/o top 3.
    cd research && python3 scripts/equity/snoozer_move_clip.py > data/equity/snoozer_move_clip.md
"""
import numpy as np, pandas as pd
D = pd.read_parquet('data/equity/snoozer_linear_long.parquet')
fit = (D.date < '2023-01-01').values
OTHER = ['lv', 'inten59', 'pers59', 'g', 'lp', 'ldv', 'ldl']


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


def zs(v):
    lo, hi = np.quantile(v[fit], [0.01, 0.99]); v = np.clip(v, lo, hi); return (v - v[fit].mean()) / v[fit].std()


def stats(sel, u, em):
    s = sel & em & (u > 0); x = D.r.values[s] * u[s]; srt = np.sort(x)[::-1]
    return dict(trades=int(s.sum()), per_unit=round(x.sum() / u[s].sum(), 2), PF=round(pf(x), 2), PF_wo3=round(pf(srt[3:]), 2))


cells = D.in_cells.values; w = D.weight.fillna(0).values; mv = D.chg60k59.abs().values * 100
rows = []
for era, em in (('fit 2016-22', fit), ('TEST 2023-26', ~fit)):
    rows.append(dict(variant='the cells (S50 weights)', era=era, **stats(cells, w, em)))
for H in (15, 30, None):
    lm = np.log(np.clip(mv, 6, H)) if H else D.lm.values
    X = np.column_stack([np.ones(len(D)), (lm - lm[fit].mean()) / lm[fit].std() if H else zs(lm)] + [zs(D[f].values) for f in OTHER])
    win = D.r.values > 0
    bp = irls(X[fit], win[fit] * 1.0, 'logit'); bw = irls(X[fit & win], D.r.values[fit & win], 'log'); bl = irls(X[fit & ~win], -D.r.values[fit & ~win], 'log')
    p = 1 / (1 + np.exp(-(X @ bp))); Wn = np.exp(X @ bw); Ln = np.exp(X @ bl)
    mean = p * Wn - (1 - p) * Ln; k = p * Wn / ((1 - p) * Ln) - 1
    ks = k[fit & (k > 0)].mean(); u = np.clip(k / ks, 0, 3)
    nc = int((cells & fit).sum()); m = np.sort(mean[fit])[::-1][nc - 1]
    lab = f'[6, {H}] %' if H else '1-99 % (§S54)'
    print(f'(A) move clip {lab}: the move\'s coefficients P(win) {bp[1]:+.2f}, win {bw[1]:+.2f}, loss {bl[1]:+.2f}')
    for era, em in (('fit 2016-22', fit), ('TEST 2023-26', ~fit)):
        rows.append(dict(variant=f'(A) cells + model size ≤ 3, clip {lab}', era=era, **stats(cells, u, em)))
        rows.append(dict(variant=f'(A) linear book, clip {lab}', era=era, **stats(mean >= m, u, em)))
for H in (15, 30):
    for a in (1, 2):
        u = w * (1 + a * (np.clip(mv, 6, H) - 6) / (H - 6))
        for era, em in (('fit 2016-22', fit), ('TEST 2023-26', ~fit)):
            rows.append(dict(variant=f'(B) cells × (1 + {a}·move in [6, {H}])', era=era, **stats(cells, u, em)))
print()
print(pd.DataFrame(rows).to_markdown(index=False))
