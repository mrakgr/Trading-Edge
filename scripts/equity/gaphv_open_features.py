#!/usr/bin/env python3
r"""GH-28 (2026-12-24, user: "test the GH-2 features within rvol bands. In particular we need to test for their correlations.")
The opening shorts (U0930: gap ≥ +2 %, rvol_pm ≥ 0.5; D0930: gap ≤ −2 %, rvol_pm ≥ 0.25), short the official open → the close,
gross, 2016-08 … 2026-09-04. The GH-2 premarket features (gaphv_features.py, bars [04:00, 09:25)) plus rvol, |gap|, price, dv60:
  1. their Spearman correlations;
  2. each feature's PF in its low / high tercile INSIDE each rvol band (the terciles cut within the band);
  3. its partial rank correlation with r controlling for log rvol, log |gap|, log price (ranks residualized by OLS).
    cd research && python3 scripts/equity/gaphv_open_features.py > data/equity/gaphv/open_features.md 2> logs/gaphv_open_features.log"""
import numpy as np, pandas as pd
E = pd.read_parquet('data/equity/gaphv/events.parquet'); F = pd.read_parquet('data/equity/gaphv/features.parquet')
X = E.merge(F, on=['ticker', 'd']); X['r'] = 1 - X.close / X.open; X['yr'] = pd.to_datetime(X.d).dt.year
X['agap'] = X.gap.abs(); X['lrv'] = np.log(X.rvpm); X['lpx'] = np.log(X.open); X['ldv'] = np.log(X.dv60)
FEATS = [('lrv', 'log rvol_pm'), ('agap', '|gap|'), ('lpx', 'log price'), ('ldv', 'log dv60'), ('pm_volat', 'pm volat'),
         ('pm_rate', 'pm rate'), ('pm_nb', 'pm traded s'), ('pm_trend', 'pm trend'), ('pm_pos', 'pm pos'),
         ('pm_inten', 'pm inten'), ('pm_tsize', 'pm trade size'), ('pm_retail', 'pm retail')]
def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
def rank(s): return s.rank(pct=True)
for side, S, bands in (('U0930 (gap up)', X[X.u0930], [(0.5, 1), (1, 2), (2, 5), (5, 1e9)]),
                       ('D0930 (gap down)', X[X.d0930], [(0.25, 0.5), (0.5, 1), (1, 2), (2, 1e9)])):
    S = S.dropna(subset=[f for f, _ in FEATS]).copy()
    print(f'# {side}: {len(S):,} trades, PF {pf(S.r):.2f}\n')
    # 1. correlations
    C = S[[f for f, _ in FEATS]].corr(method='spearman')
    names = [n for _, n in FEATS]
    print('## Spearman correlations\n\n| | ' + ' | '.join(names) + ' |\n|---|' + '---|' * len(names))
    for (f, n) in FEATS: print(f'| {n} | ' + ' | '.join('—' if f == g else f'{C.loc[f, g]:+.2f}' for g, _ in FEATS) + ' |')
    # 2. within the rvol bands
    bl = [f'{a:g}–{b:g}' if b < 1e8 else f'≥ {a:g}' for a, b in bands]
    print('\n## PF of the low / high tercile of each feature WITHIN the rvol bands (n per band: ' +
          ', '.join(f'{l} {((S.rvpm >= a) & (S.rvpm < b)).sum():,}' for l, (a, b) in zip(bl, bands)) + ')\n')
    print('| feature | ' + ' | '.join(bl) + ' | consistent |\n|---|' + '---|' * (len(bands) + 1))
    for f, n in FEATS:
        if f == 'lrv': continue
        cells, signs = [], []
        for a, b in bands:
            B = S[(S.rvpm >= a) & (S.rvpm < b)]
            q = B[f].rank(pct=True)
            lo, hi = pf(B[q <= 1 / 3].r), pf(B[q > 2 / 3].r)
            cells.append(f'{lo:.2f} / {hi:.2f}'); signs.append(np.sign(hi - lo))
        cons = 'high better' if all(s > 0 for s in signs) else ('low better' if all(s < 0 for s in signs) else 'mixed')
        print(f'| {n} | ' + ' | '.join(cells) + f' | {cons} |')
    # 3. partial rank correlation with r, controlling for log rvol, |gap|, price
    ctrl = np.column_stack([np.ones(len(S))] + [rank(S[c]).values for c in ('lrv', 'agap', 'lpx')])
    def resid(v): b, *_ = np.linalg.lstsq(ctrl, v, rcond=None); return v - ctrl @ b
    rr = resid(rank(S.r).values)
    print('\n## The partial rank correlation with r (controls: rvol, |gap|, price), whole sample and by era\n')
    print('| feature | partial ρ | raw ρ | 2016–20 | 2021–26 |\n|---|---|---|---|---|')
    for f, n in FEATS:
        if f in ('lrv', 'agap', 'lpx'): continue
        out = []
        for m in (np.ones(len(S), bool), (S.yr <= 2020).values, (S.yr >= 2021).values):
            c2 = ctrl[m]; b1, *_ = np.linalg.lstsq(c2, rank(S.r[m]).values, rcond=None); b2, *_ = np.linalg.lstsq(c2, rank(S[f][m]).values, rcond=None)
            out.append(np.corrcoef(rank(S.r[m]).values - c2 @ b1, rank(S[f][m]).values - c2 @ b2)[0, 1])
        raw = S[[f, 'r']].corr(method='spearman').iloc[0, 1]
        print(f'| {n} | {out[0]:+.3f} | {raw:+.3f} | {out[1]:+.3f} | {out[2]:+.3f} |')
    print(f'\n(n = {len(S):,}: |ρ| ≈ {2 / np.sqrt(len(S)):.3f} is two standard errors)\n')
