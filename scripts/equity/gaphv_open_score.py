#!/usr/bin/env python3
r"""GH-30 (2026-12-24, user: "build the combined score") — U0930 / D0930: a linear score of the short's return, fit on 2016-08 … 2020,
tested on 2021 … 2026-09-04 and the held-out 2026-09-05 … 12-23. r = 1 − close / open (gross), clipped to its 2016–20 1 / 99 %.
Features (GH-28: one per family), each clipped to its 2016–20 1 / 99 % and standardized on 2016–20:
  lrv   log rvol_pm            lvol  log pm_volat (bp)        rate  pm_rate        lts  log pm_tsize      pos  pm_pos
  lpx   log open (a control: pm_volat leans on price)
Compared with the rvol-only model (lrv). Read: the PF by score quintile (cut on 2016–20's score distribution).
    cd research && python3 scripts/equity/gaphv_open_score.py > data/equity/gaphv/open_score.md 2> logs/gaphv_open_score.log"""
import json, numpy as np, pandas as pd
E = pd.read_parquet('data/equity/gaphv/events.parquet'); F = pd.read_parquet('data/equity/gaphv/features.parquet')
X = E.merge(F, on=['ticker', 'd']); X['dd'] = pd.to_datetime(X.d); X['r'] = 1 - X.close / X.open
X['lrv'] = np.log(X.rvpm); X['lvol'] = np.log(X.pm_volat.clip(lower=1)); X['rate'] = X.pm_rate
X['lts'] = np.log(X.pm_tsize.clip(lower=1)); X['pos'] = X.pm_pos; X['lpx'] = np.log(X.open)
FULL = ['lrv', 'lvol', 'rate', 'lts', 'pos', 'lpx']
ERA = [('fit 2016–20', lambda d: d <= '2020-12-31'), ('test 2021 … 09-04', lambda d: (d > '2020-12-31') & (d <= '2026-09-04')),
       ('HELD OUT 09-05 … 12-23', lambda d: d > '2026-09-04')]
def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
models = {}
for side, flag in (('U0930', 'u0930'), ('D0930', 'd0930')):
    S = X[X[flag]].dropna(subset=FULL + ['r']).copy()
    tr = S[ERA[0][1](S.dd)]
    rlo, rhi = tr.r.quantile([0.01, 0.99]); S['rc'] = S.r.clip(rlo, rhi)
    clip = {f: tuple(tr[f].quantile([0.01, 0.99])) for f in FULL}
    for f in FULL: S[f + '_c'] = S[f].clip(*clip[f])
    tr = S[ERA[0][1](S.dd)]
    mu = {f: tr[f + '_c'].mean() for f in FULL}; sd = {f: tr[f + '_c'].std() for f in FULL}
    for f in FULL: S[f + '_z'] = (S[f + '_c'] - mu[f]) / sd[f]
    tr = S[ERA[0][1](S.dd)]
    print(f'# {side}: {len(S):,} trades\n')
    for name, feats in (('rvol only', ['lrv']), ('combined', FULL)):
        A = np.column_stack([np.ones(len(tr))] + [tr[f + '_z'].values for f in feats])
        b, *_ = np.linalg.lstsq(A, tr.rc.values, rcond=None)
        res = tr.rc.values - A @ b; s2 = res @ res / (len(tr) - A.shape[1]); se = np.sqrt(np.diag(s2 * np.linalg.inv(A.T @ A)))
        S['score'] = b[0] + sum(b[i + 1] * S[f + '_z'] for i, f in enumerate(feats))
        cuts = S[ERA[0][1](S.dd)].score.quantile([0.2, 0.4, 0.6, 0.8]).values
        S['q'] = np.searchsorted(cuts, S.score.values) + 1
        print(f'## {name}: r ≈ {b[0]*100:+.2f} % ' + ' '.join(f'{b[i+1]*100:+.2f}·{f} (t {b[i+1]/se[i+1]:+.1f})' for i, f in enumerate(feats)) + ' (per 1 s.d., %)\n')
        print('| quintile | ' + ' | '.join(e for e, _ in ERA) + ' |\n|---|---|---|---|')
        for q in range(1, 6):
            cells = []
            for _, w in ERA:
                x = S[w(S.dd) & (S.q == q)].r; cells.append(f'{len(x)} · {100*x.mean():+.2f} % · PF {pf(x):.2f}')
            print(f'| Q{q} | ' + ' | '.join(cells) + ' |')
        cells = []
        for _, w in ERA:
            x = S[w(S.dd)].r; cells.append(f'{len(x)} · {100*x.mean():+.2f} % · PF {pf(x):.2f}')
        print('| all | ' + ' | '.join(cells) + ' |')
        rho = [S[w(S.dd)][['score', 'r']].corr(method='spearman').iloc[0, 1] for _, w in ERA]
        print('| Spearman(score, r) | ' + ' | '.join(f'{v:+.3f}' for v in rho) + ' |\n')
        if name == 'combined':
            models[side] = dict(features=feats, coef=dict(zip(['const'] + feats, map(float, b))), clip={f: list(map(float, clip[f])) for f in feats},
                                mu={f: float(mu[f]) for f in feats}, sd={f: float(sd[f]) for f in feats}, r_clip=[float(rlo), float(rhi)],
                                quintile_cuts=list(map(float, cuts)), fit='2016-08 … 2020')
json.dump(models, open('data/equity/gaphv/open_score_model.json', 'w'), indent=1)
