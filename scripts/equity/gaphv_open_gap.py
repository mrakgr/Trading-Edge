#!/usr/bin/env python3
r"""GH-32 (2026-12-24, user: "does the gap % not matter? It seems weird that a stock being up 100% vs 20% at the open shouldn't matter")
The opening shorts, production exits (gaphv_open_prod.py): PF by |gap| band; the gap's coefficient when added to GH-31's 4-feature
score (fit 2016–20); the gap bands inside the score's terciles; and the gap × rvol corner.
    cd research && python3 scripts/equity/gaphv_open_gap.py > data/equity/gaphv/open_gap.md 2> logs/gaphv_open_gap.log"""
import sys, numpy as np, pandas as pd
sys.path.insert(0, 'scripts/equity')
from gaphv_open_prod import prod
P = prod()
E = pd.read_parquet('data/equity/gaphv/events.parquet'); F = pd.read_parquet('data/equity/gaphv/features.parquet')
X = P.merge(E[['ticker', 'd', 'rvpm', 'open', 'gap']], on=['ticker', 'd']).merge(F[['ticker', 'd', 'pm_volat', 'pm_rate', 'pm_pos']], on=['ticker', 'd'])
X['dd'] = pd.to_datetime(X.d); X['agap'] = X.gap.abs()
X['lrv'] = np.log(X.rvpm); X['lvol'] = np.log(X.pm_volat.clip(lower=1)); X['rate'] = X.pm_rate; X['pos'] = X.pm_pos; X['lgap'] = np.log(X.agap)
def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
W = [('2016–20', lambda d: d <= '2020-12-31'), ('2021 … 09-04', lambda d: (d > '2020-12-31') & (d <= '2026-09-04')), ('held out', lambda d: d > '2026-09-04')]
GB = [(0.02, 0.05), (0.05, 0.10), (0.10, 0.20), (0.20, 0.35), (0.35, 0.60), (0.60, 1.0), (1.0, 99)]
def gl(a, b): return f'≥ {a:.0%}' if b > 50 else f'{a:.0%}–{b:.0%}'
for side in ('U0930', 'D0930'):
    S = X[X.side == side].dropna(subset=['lrv', 'lvol', 'rate', 'pos', 'r_prod']).reset_index(drop=True)
    print(f'# {side}: {len(S):,} trades\n\n## PF by |gap| (n · mean % · PF)\n')
    print('| gap | ' + ' | '.join(n for n, _ in W) + ' | median rvol | median pm volat |\n|---|---|---|---|---|---|')
    for a, b in GB:
        m = (S.agap >= a) & (S.agap < b)
        if m.sum() == 0: continue
        cells = [(lambda x: f'{len(x)} · {x.mean():+.2f} · {pf(x):.2f}' if len(x) else '—')(S[m & w(S.dd)].r_prod) for _, w in W]
        print(f'| {gl(a, b)} | ' + ' | '.join(cells) + f' | {S[m].rvpm.median():.2f} | {S[m].pm_volat.median():.0f} |')
    # the gap's coefficient on top of the 4 features (fit 2016–20) and on the whole development window
    for lab, tr in (('fit 2016–20', W[0][1](S.dd)), ('2016 … 09-04', S.dd <= '2026-09-04')):
        for feats in (['lrv', 'lvol', 'rate', 'pos'], ['lrv', 'lvol', 'rate', 'pos', 'lgap']):
            T = S[tr]; lo, hi = T.r_prod.quantile([0.01, 0.99]); y = T.r_prod.clip(lo, hi).values
            Z = np.column_stack([np.ones(len(T))] + [((T[f].clip(*T[f].quantile([0.01, 0.99])) - T[f].mean()) / T[f].std()).values for f in feats])
            b, *_ = np.linalg.lstsq(Z, y, rcond=None); res = y - Z @ b
            se = np.sqrt(np.diag(res @ res / (len(y) - Z.shape[1]) * np.linalg.inv(Z.T @ Z)))
            print(f'\n{lab}, {"+ log|gap|" if "lgap" in feats else "4 features"}: ' + ' '.join(f'{f} {b[i+1]:+.2f} (t {b[i+1]/se[i+1]:+.1f})' for i, f in enumerate(feats)))
    # inside the score's terciles: GH-31's model refit here on 2016–20 (4 features)
    tr = W[0][1](S.dd); T = S[tr]; lo, hi = T.r_prod.quantile([0.01, 0.99]); FE = ['lrv', 'lvol', 'rate', 'pos']
    cl = {f: T[f].quantile([0.01, 0.99]).values for f in FE}
    Zf = lambda D: np.column_stack([np.ones(len(D))] + [((D[f].clip(*cl[f]) - T[f].clip(*cl[f]).mean()) / T[f].clip(*cl[f]).std()).values for f in FE])
    b, *_ = np.linalg.lstsq(Zf(T), T.r_prod.clip(lo, hi).values, rcond=None)
    S['pred'] = Zf(S) @ b; q = S.pred.rank(pct=True)
    print('\n\n## |gap| inside the score\'s terciles (all years to 12-23; n · PF)\n')
    print('| gap | score low | mid | high |\n|---|---|---|---|')
    for a, c in ((0.02, 0.10), (0.10, 0.35), (0.35, 1.0), (1.0, 99)):
        m = (S.agap >= a) & (S.agap < c)
        print(f'| {gl(a, c)} | ' + ' | '.join(f'{(m & k).sum()} · {pf(S[m & k].r_prod):.2f}' for k in (q <= 1/3, (q > 1/3) & (q <= 2/3), q > 2/3)) + ' |')
    print('\n## |gap| × rvol (all years; n · PF)\n')
    RB = [(0.25, 1), (1, 3), (3, 10), (10, 1e9)] if side == 'D0930' else [(0.5, 1), (1, 3), (3, 10), (10, 1e9)]
    print('| gap \\ rvol | ' + ' | '.join(f'{a:g}–{c:g}' if c < 1e8 else f'≥ {a:g}' for a, c in RB) + ' |\n|---|---|---|---|---|')
    for a, c in ((0.02, 0.10), (0.10, 0.35), (0.35, 1.0), (1.0, 99)):
        m = (S.agap >= a) & (S.agap < c)
        print(f'| {gl(a, c)} | ' + ' | '.join(f'{(m & (S.rvpm >= r0) & (S.rvpm < r1)).sum()} · {pf(S[m & (S.rvpm >= r0) & (S.rvpm < r1)].r_prod):.2f}' for r0, r1 in RB) + ' |')
    print()
