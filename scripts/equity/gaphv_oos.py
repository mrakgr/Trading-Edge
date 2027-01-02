#!/usr/bin/env python3
r"""GH-77g — the OUT-OF-SAMPLE check of GH-77e's rule (2027-01-02, user: "Yes" — "fix all five cuts on data up to 2023, then read 2024–26 once").
The open short → 15:30 (r_hold; r_vs with the volatility stop) on early_all's stock-days with open ≥ $1 and premarket $ ≥ $5M (the grid's lowest
floor), with pmvol's sd7 / vr7 (30 s slots, 07:00–09:25) and z_pm. A grid of 1,080 rules: premarket $ {5, 10, 25 M} × rv25 {0, 0.25, 0.5, 1} × sd7 {10,
20, 30, 47, 88 bp} × vr10 {0.8, 1.0, 1.1, 1.25, 1.4, 1.6} × z_pm {≤ −0.5, −1, −1.5}. TRAIN 2016-08 … 2023-12 (7.4 years), TEST 2024-01 … 2026-12 (3.0).
Chosen on TRAIN only: (a) the best PF − 1 with ≥ 40 trades a year, (b) the largest sum a year (Σ r_hold / years, % of one leg), (c) the best PF − 1
with ≥ 100 trades a year; then read on TEST, against GH-77e's cuts (picked on ALL the data: core and the looser cell, $10M, rv25 ≥ 0.5, sd7 ≥ 30).
⚠ The features themselves (the variance ratio, z_pm, the slot SD) were found on all the data (GH-77c–f): this checks the CUTS, not the discovery.
    cd research && python3 scripts/equity/gaphv_oos.py > data/equity/gaphv/oos.md 2> logs/gaphv_oos.log"""
import itertools, pandas as pd, numpy as np
E = pd.read_parquet('data/equity/gaphv/early_all.parquet', columns=['ticker', 'd', 'open', 'pmdv', 'r7', 'r_hold', 'r_vs', 'z_pm', 'rv25'])
E['d'] = E.d.astype(str); E = E[E.r7.notna() & E.r_hold.notna() & (E.open >= 1) & (E.pmdv >= 5e6)]
V = pd.concat([pd.read_parquet('data/equity/gaphv/pmvol.parquet', columns=['ticker', 'd', 'sd7', 'vr7']),
               pd.read_parquet('data/equity/gaphv/pmvol_1m.parquet', columns=['ticker', 'd', 'sd7', 'vr7'])])
E = E.merge(V, on=['ticker', 'd'], how='inner').dropna(subset=['sd7', 'vr7', 'z_pm'])
TR, TE = E[E.d < '2024-01-01'], E[E.d >= '2024-01-01']
YTR = (pd.Timestamp('2024-01-01') - pd.Timestamp('2016-08-08')).days / 365.25; YTE = (pd.Timestamp(E.d.max()) - pd.Timestamp('2024-01-01')).days / 365.25
def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else np.nan
G = dict(dv=[5e6, 1e7, 2.5e7], rv=[0, .25, .5, 1], sd=[10, 20, 30, 47, 88], vr=[.8, 1.0, 1.1, 1.25, 1.4, 1.6], z=[-.5, -1, -1.5])
def stats(D, c, yrs):
    m = (D.pmdv >= c['dv']) & (D.rv25 >= c['rv']) & (D.sd7 >= c['sd']) & (D.vr7 > c['vr']) & (D.z_pm <= c['z'])
    x = D.r_hold[m].to_numpy(); xv = D.r_vs[m].to_numpy()
    return dict(n=len(x) / yrs, pf1=pf(x) - 1 if len(x) else np.nan, mean=x.mean() if len(x) else np.nan, sum=x.sum() / yrs,
                pf1_vs=pf(xv) - 1 if len(x) else np.nan, sum_vs=xv.sum() / yrs)
rows = []
for dv, rv, sd, vr, z in itertools.product(*G.values()):
    c = dict(dv=dv, rv=rv, sd=sd, vr=vr, z=z)
    a, b = stats(TR, c, YTR), stats(TE, c, YTE)
    rows.append({**c, **{f'tr_{k}': v for k, v in a.items()}, **{f'te_{k}': v for k, v in b.items()}})
R = pd.DataFrame(rows)
def lab(r): return f'${r.dv / 1e6:.0f}M · rv25 ≥ {r.rv:g} · sd7 ≥ {r.sd:g} · vr10 > {r.vr:g} · z ≤ {r.z:g}'
def line(name, r):
    return (f'| {name} | {lab(r)} | {r.tr_n:.0f} · {r.tr_pf1:+.2f} · {r.tr_mean:+.2f} % · {r.tr_sum:+.0f} | '
            f'**{r.te_n:.0f} · {r.te_pf1:+.2f} · {r.te_mean:+.2f} % · {r.te_sum:+.0f}** | {r.te_pf1_vs:+.2f} · {r.te_sum_vs:+.0f} |')
print('# GH-77g The rule out of sample: the cuts fixed on 2016-08 … 2023, read on 2024–26\n')
print(f'{len(E):,} stock-days (open ≥ $1, premarket $ ≥ $5M); TRAIN {len(TR):,} ({YTR:.1f} years), TEST {len(TE):,} ({YTE:.1f} years). 1,080 rules. '
      f'Cells: trades a year · PF − 1 · mean · sum a year (% of one leg), the open short → 15:30.\n')
print('## 1 The rules chosen on TRAIN, read on TEST\n\n| how it was chosen | rule | TRAIN | TEST | TEST with the volatility stop (PF − 1 · sum) |\n|---|---|---|---|---|')
ok40 = R[R.tr_n >= 40]; ok100 = R[R.tr_n >= 100]
print(line('best TRAIN PF − 1, ≥ 40 a year', ok40.loc[ok40.tr_pf1.idxmax()]))
print(line('best TRAIN PF − 1, ≥ 100 a year', ok100.loc[ok100.tr_pf1.idxmax()]))
print(line('largest TRAIN sum a year', R.loc[R.tr_sum.idxmax()]))
for name, c in (('GH-77e core (chosen on ALL)', dict(dv=1e7, rv=.5, sd=30, vr=1.25, z=-1)), ('GH-77e looser (chosen on ALL)', dict(dv=1e7, rv=.5, sd=30, vr=.8, z=-.5))):
    print(line(name, R[(R.dv == c['dv']) & (R.rv == c['rv']) & (R.sd == c['sd']) & (R.vr == c['vr']) & (R.z == c['z'])].iloc[0]))
print('\n## 2 How the TRAIN ranking carries to TEST (rules with ≥ 40 trades a year in TRAIN and ≥ 20 in TEST)\n')
Q = R[(R.tr_n >= 40) & (R.te_n >= 20)].copy()
print(f'{len(Q)} rules. ρ (Spearman) TRAIN PF − 1 ~ TEST PF − 1 {Q.tr_pf1.corr(Q.te_pf1, method="spearman"):+.2f}; TRAIN sum ~ TEST sum '
      f'{Q.tr_sum.corr(Q.te_sum, method="spearman"):+.2f}. TEST PF − 1 of every rule: median {Q.te_pf1.median():+.2f}, p10 {Q.te_pf1.quantile(.1):+.2f}, '
      f'p90 {Q.te_pf1.quantile(.9):+.2f}; {(Q.te_pf1 > 0).mean():.0%} of them profitable in TEST.\n')
Q['tq'] = pd.qcut(Q.tr_pf1.rank(method='first'), 5, labels=['Q1 (worst in TRAIN)', 'Q2', 'Q3', 'Q4', 'Q5 (best in TRAIN)'])
print('| TRAIN PF − 1 quintile | rules | TRAIN PF − 1, median | TEST PF − 1, median | TEST mean, median | TEST sum a year, median |\n|---|---|---|---|---|---|')
for k, g in Q.groupby('tq', observed=True):
    print(f'| {k} | {len(g)} | {g.tr_pf1.median():+.2f} | {g.te_pf1.median():+.2f} | {g.te_mean.median():+.2f} % | {g.te_sum.median():+.0f} |')
print('\n## 3 Each cut alone: the TEST PF − 1 (median over the rules holding it), with ≥ 40 trades a year in TRAIN\n')
for k in G:
    print(f'- {k}: ' + ', '.join(f'{v:g} → {g.te_pf1.median():+.2f} (TRAIN {g.tr_pf1.median():+.2f})' for v, g in Q.groupby(k)))
print('\n## 4 The ten best TRAIN rules (≥ 40 a year) on TEST\n\n| rule | TRAIN | TEST | TEST with the stop |\n|---|---|---|---|')
for _, r in ok40.sort_values('tr_pf1', ascending=False).head(10).iterrows():
    print(f'| {lab(r)} | {r.tr_n:.0f} · {r.tr_pf1:+.2f} · {r.tr_mean:+.2f} % | {r.te_n:.0f} · {r.te_pf1:+.2f} · {r.te_mean:+.2f} % | {r.te_pf1_vs:+.2f} |')
