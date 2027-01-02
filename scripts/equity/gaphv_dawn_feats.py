#!/usr/bin/env python3
r"""GH-62e — DawnFader's days after the open: do the PRICE features grade them as well as the losing legs by 09:25? (2027-01-02, user: "I'd
like to see a breakdown on these. Do any of these features work as well as the DawnFader leg counts?"). GH-62d's liquid days (premarket $ ≥ $10M,
open ≥ $1), the legs counted causally to 09:25. Features (early_all / early_add, all known at 09:25):
  r7 = p0925 / p0700 − 1 · slope7 = the OLS slope of ln vwap per hour 07:00–09:25 · z7 = the 07:00–09:25 z-score · dd_hi = p0925 / the 04:00–07:00
  high − 1 · pm_trend = p0925 / the premarket VWAP − 1 · z_pm · rehi7 = the 07:00–09:25 max over the early high · retr = the rebound off the low
  after the early high · dew_hi = the early high over D's after-hours EWMA · and |r7|, |slope7| (the U-shape's absolute versions).
Outcomes: o2x (the first 09:30 1 s VWAP → 15:30, no stop) and r_vs (the official open short, the volatility stop + 15:30). Gross %.
    cd research && python3 scripts/equity/gaphv_dawn_feats.py > data/equity/gaphv/dawn_feats.md 2> logs/gaphv_dawn_feats.log"""
import io, contextlib, pandas as pd, numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    exec(open('scripts/equity/gaphv_dawn_causal.py').read().split("print('# GH-62d")[0])
A = pd.read_parquet('data/equity/gaphv/early_all.parquet', columns=['ticker', 'd', 'slope7', 'z7', 'r7', 'dd_hi', 'pm_trend', 'z_pm']).rename(columns={'d': 'day1'})
B = pd.read_parquet('data/equity/gaphv/early_add.parquet', columns=['ticker', 'd', 'rehi7', 'retr', 'dew_hi']).rename(columns={'d': 'day1'})
for T in (A, B): T['day1'] = T.day1.astype(str)
G['day1'] = G.day1.astype(str)
D = G[G.liq].merge(A, on=['ticker', 'day1'], how='left').merge(B, on=['ticker', 'day1'], how='left')
D['abs_r7'] = D.r7.abs(); D['abs_slope7'] = D.slope7.abs()
D['era'] = np.where(D.yr <= 2023, '2020–23', '2024–26')
F = ['r7', 'abs_r7', 'slope7', 'abs_slope7', 'z7', 'dd_hi', 'pm_trend', 'z_pm', 'rehi7', 'retr', 'dew_hi']
def cell(x):
    x = x.dropna(); return f'{pf(x) - 1:+.2f} · {x.mean():+.1f} %' if len(x) >= 20 else '—'
print('# GH-62e DawnFader\'s liquid days: the price features against the losing legs by 09:25\n')
print(f'{len(D):,} liquid DawnFader days (premarket \\$ ≥ \\$10M, open ≥ \\$1), 2020-09 … 2026-12. Cells: PF − 1 · mean %. Quintiles are of each '
      f'feature over these days (Q1 = lowest).\n')
print('## 1 Each feature by quintile — open → 15:30 (o2x)\n')
print('| feature | Q1 | Q2 | Q3 | Q4 | Q5 | ρ (Spearman) with o2x |\n|---|---|---|---|---|---|---|')
for f in F + ['lose']:
    x = D[[f, 'o2x', 'r_vs', 'era']].dropna(subset=[f, 'o2x'])
    if f == 'lose':
        q = pd.cut(x.lose, [-1, 0, 1, 2, 4, 99], labels=['0', '1', '2', '3–4', '5+']); lab = 'losing legs (0 / 1 / 2 / 3–4 / 5+)'
    else:
        q = pd.qcut(x[f].rank(method='first'), 5, labels=False); lab = f
    cells = [cell(g.o2x) for _, g in x.groupby(q, observed=True)]
    print(f'| {lab} | {" | ".join(cells)} | {x[f].corr(x.o2x, method="spearman"):+.2f} |')
print('\n## 2 The same, the open short with the volatility stop (r_vs)\n')
print('| feature | Q1 | Q2 | Q3 | Q4 | Q5 | ρ with r_vs |\n|---|---|---|---|---|---|---|')
for f in F + ['lose']:
    x = D[[f, 'r_vs']].dropna()
    q = pd.cut(x.lose, [-1, 0, 1, 2, 4, 99], labels=['0', '1', '2', '3–4', '5+']) if f == 'lose' else pd.qcut(x[f].rank(method='first'), 5, labels=False)
    print(f'| {"losing legs" if f == "lose" else f} | {" | ".join(cell(g.r_vs) for _, g in x.groupby(q, observed=True))} | {x[f].corr(x.r_vs, method="spearman"):+.2f} |')
# the same count of days as "3+ losing legs", from each feature's better tail, and the rest
n3 = int((D.lose >= 3).sum())
print(f'\n## 3 The same number of days as "≥ 3 losing legs" ({n3}) from each feature\'s better tail — o2x, by era\n')
print('"Better tail" is picked on the whole sample (so it flatters the features slightly); the rest = the other days.\n')
print('| selection | 2020–23 | 2024–26 | all | the rest, all |\n|---|---|---|---|---|')
def sel_row(lab, m):
    print(f'| {lab} | {cell(D[m & (D.era == "2020–23")].o2x)} | {cell(D[m & (D.era == "2024–26")].o2x)} | {cell(D[m].o2x)} | {cell(D[~m].o2x)} |')
sel_row('≥ 3 losing legs', D.lose >= 3)
for f in F:
    x = D[f]; lo = x.rank(method='first') <= n3; hi = x.rank(method='first', ascending=False) <= n3
    m = lo if pf(D[lo].o2x) >= pf(D[hi].o2x) else hi
    sel_row(f'{f} {"lowest" if m is lo else "highest"} {n3}', m & x.notna())
print('\n## 4 Is the leg count the move since 07:00 in disguise? Losing legs within r7\'s quintiles — o2x\n')
q = pd.qcut(D.r7.rank(method='first'), 5, labels=['Q1 (fell most)', 'Q2', 'Q3', 'Q4', 'Q5 (rose most)'])
print('| r7 quintile | its r7 range | 0 losing | 1–2 | ≥ 3 | mean losing legs |\n|---|---|---|---|---|---|')
for b, g in D.groupby(q, observed=True):
    print(f'| {b} | {100 * g.r7.min():+.0f} … {100 * g.r7.max():+.0f} % | {cell(g[g.lose == 0].o2x)} ({(g.lose == 0).sum()}) | '
          f'{cell(g[g.lose.between(1, 2)].o2x)} ({g.lose.between(1, 2).sum()}) | {cell(g[g.lose >= 3].o2x)} ({(g.lose >= 3).sum()}) | {g.lose.mean():.2f} |')
print('\nρ (Spearman) of the losing legs with: ' + ', '.join(f'{f} {D.lose.corr(D[f], method="spearman"):+.2f}' for f in F))
print('\n## 5 The absolute move since 07:00 × the losing legs — o2x (days)\n')
qa = pd.qcut(D.abs_r7.rank(method='first'), 3, labels=['|r7| low third', 'mid third', 'high third'])
lb = pd.cut(D.lose, [-1, 0, 2, 99], labels=['0 losing', '1–2', '≥ 3'])
print('| | 0 losing | 1–2 | ≥ 3 |\n|---|---|---|---|')
for a, g in D.groupby(qa, observed=True):
    print(f'| {a} ({100 * g.abs_r7.min():.0f}–{100 * g.abs_r7.max():.0f} %) | ' + ' | '.join(f'{cell(h.o2x)} ({len(h)})' for _, h in g.groupby(lb.loc[g.index], observed=True)) + ' |')
print('\nBy era (PF − 1 · mean), the corner cells:\n\n| cell | 2020–23 | 2024–26 |\n|---|---|---|')
for lab, m in (('|r7| low third & 0 losing', (qa == '|r7| low third') & (lb == '0 losing')), ('|r7| high third & ≥ 3 losing', (qa == 'high third') & (lb == '≥ 3')),
               ('|r7| high third, any legs', qa == 'high third'), ('≥ 3 losing, any |r7|', lb == '≥ 3')):
    print(f'| {lab} | {cell(D[m & (D.era == "2020–23")].o2x)} ({(m & (D.era == "2020–23")).sum()}) | {cell(D[m & (D.era == "2024–26")].o2x)} ({(m & (D.era == "2024–26")).sum()}) |')
