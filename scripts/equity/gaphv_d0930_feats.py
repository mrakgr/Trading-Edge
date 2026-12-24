#!/usr/bin/env python3
# GH-38 (2026-12-24, user: "What about the premarket rate and volatility features in this system?") — D0930 (rvol ≥ 0.25, no earnings, production
# exits) by pm volat / rate / pos / trend quintiles (cut on 2016–20), the volat × rate halves, and three rules.
#     cd research && python3 scripts/equity/gaphv_d0930_feats.py > data/equity/gaphv/d0930_feats.md 2> logs/gaphv_d0930_feats.log
import sys, numpy as np, pandas as pd
sys.path.insert(0, 'scripts/equity')
src = open('scripts/equity/gaphv_d0930_lowrvol.py').read().split("def pf(x):")[0]
exec(src)
F = pd.read_parquet('data/equity/gaphv/features.parquet')
X = X.merge(F[['ticker', 'd', 'pm_volat', 'pm_rate', 'pm_pos', 'pm_trend']], on=['ticker', 'd'], how='left')
S = X[(X.rvpm >= 0.25) & ~X.earn].copy()
def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
W = [('2016–20', S.dd <= '2020-12-31', 4.4), ('2021 … 09-04', (S.dd > '2020-12-31') & (S.dd <= '2026-09-04'), 5.68), ('held out', S.dd > '2026-09-04', 0.30)]
print(f'D0930, rvol ≥ 0.25, no earnings: {len(S):,} trades\n')
for f in ('pm_volat', 'pm_rate', 'pm_pos', 'pm_trend'):
    cuts = S[W[0][1]][f].quantile([0.2, 0.4, 0.6, 0.8]).values
    q = pd.Series(np.searchsorted(cuts, S[f].values) + 1, index=S.index).where(S[f].notna())
    print(f'## {f} — quintiles cut on 2016–20 ({", ".join(f"{c:.3g}" for c in cuts)}): trades/yr · PF (w/o top 3) · mean %\n')
    print('| quintile | ' + ' | '.join(n for n, _, _ in W) + ' |\n|---|---|---|---|')
    for k in range(1, 6):
        cells = []
        for _, w, yrs in W:
            x = S[w & (q == k)].r_prod; s = x.sort_values(ascending=False)
            cells.append(f'{len(x)/yrs:.0f} · {pf(x):.2f} ({pf(s.iloc[3:]):.2f}) · {x.mean():+.2f}' if len(x) > 20 else f'({len(x)})')
        print(f'| Q{k} | ' + ' | '.join(cells) + ' |')
    print()
# the two together: volat high half × rate high half
vm, rm = S[W[0][1]].pm_volat.median(), S[W[0][1]].pm_rate.median()
print('## pm volat × pm rate halves (medians on 2016–20): PF per window\n\n| | ' + ' | '.join(n for n, _, _ in W) + ' |\n|---|---|---|---|')
for lab, m in (('volat low, rate low', (S.pm_volat < vm) & (S.pm_rate < rm)), ('volat low, rate high', (S.pm_volat < vm) & (S.pm_rate >= rm)),
               ('volat high, rate low', (S.pm_volat >= vm) & (S.pm_rate < rm)), ('volat high, rate high', (S.pm_volat >= vm) & (S.pm_rate >= rm))):
    print(f'| {lab} | ' + ' | '.join((lambda x: f'{len(x)/yrs:.0f} · {pf(x):.2f} · {x.mean():+.2f}')(S[m & w].r_prod) for _, w, yrs in W) + ' |')
print('\n## rules (no earnings, rvol ≥ 0.25): trades/yr · PF (w/o top 3) · mean % · units × Σr /yr\n\n| rule | ' + ' | '.join(n for n, _, _ in W) + ' |\n|---|---|---|---|')
vq1 = S[W[0][1]].pm_volat.quantile(0.2); tq1 = S[W[0][1]].pm_trend.quantile(0.2)
base = pd.Series(1.0, index=S.index)
rules = [('every trade, 1 unit', base), ('skip pm volat Q1 (< %.0f bp)' % vq1, (S.pm_volat >= vq1).astype(float)),
         ('skip volat low & rate low', (~((S.pm_volat < vm) & (S.pm_rate < rm))).astype(float)),
         ('skip volat Q1 + 2 units if pm trend Q1 (≤ %.1f %%)' % (100 * tq1), ((S.pm_volat >= vq1) * np.where(S.pm_trend <= tq1, 2.0, 1.0)).astype(float))]
for lab, u in rules:
    cells = []
    for _, w, yrs in W:
        k = w & (u > 0); x = S[k].r_prod * u[k]; s = (S[k].r_prod).sort_values(ascending=False)
        cells.append(f'{k.sum()/yrs:.0f} · {pf(x):.2f} ({pf(s.iloc[3:]):.2f}) · {(x.sum()/u[k].sum()):+.2f} · {x.sum()/yrs:+.0f}')
    print(f'| {lab} | ' + ' | '.join(cells) + ' |')
