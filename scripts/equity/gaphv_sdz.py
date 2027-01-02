#!/usr/bin/env python3
r"""GH-77e — a STANDARD-DEVIATION FLOOR and the premarket z-score in place of |the move since 07:00| (2027-01-02, user: "I wonder if we could
replace |move since 07:00| with just a standard deviation floor and the z score?"). The liquid stock-days (premarket $ ≥ $10M, open ≥ $1).
sd7 = the std of the 30 s present-slot log returns 07:00–09:25 (bp; GH-77c), z_pm = the 09:25 price's VOLUME-WEIGHTED z-score in the premarket
(04:00–09:25: (ln p0925 − the VW mean of ln p) / the VW std). The floor at the liquid days' sd7 percentiles, against |r7| ≥ 10 %; vr10 = GH-77c's
variance ratio. r_hold = the open short → 15:30; r_vs with the volatility stop. PF − 1 · mean % (days).
    cd research && python3 scripts/equity/gaphv_sdz.py > data/equity/gaphv/sdz.md 2> logs/gaphv_sdz.log"""
import pandas as pd, numpy as np
E = pd.read_parquet('data/equity/gaphv/early_all.parquet', columns=['ticker', 'd', 'open', 'pmdv', 'r7', 'r_hold', 'r_vs', 'z_pm', 'rv25', 'pm_trend'])
E['d'] = E.d.astype(str)
E = E[E.r7.notna() & E.r_hold.notna() & (E.open >= 1) & (E.pmdv >= 1e7)]
E = E.merge(pd.read_parquet('data/equity/gaphv/pmvol.parquet', columns=['ticker', 'd', 'sd7', 'vr7']), on=['ticker', 'd'], how='left')
E['yr'] = E.d.str[:4].astype(int); E['era'] = np.select([E.yr <= 2020, E.yr <= 2023], ['2016–20', '2021–23'], '2024–26'); E['abs_r7'] = E.r7.abs()
ERAS = ['2016–20', '2021–23', '2024–26']; NYR = 10.4
def pf(x):
    x = x.dropna(); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else np.nan
def cell(x, n=True):
    x = x.dropna(); return (f'{pf(x) - 1:+.2f} · {x.mean():+.2f} %' + (f' ({len(x):,})' if n else '')) if len(x) >= 20 else (f'({len(x)})' if len(x) else '—')
ZB = [-1e9, -1.5, -1.0, -0.5, 0, 0.5, 1e9]; ZL = ['≤ −1.5', '−1.5…−1', '−1…−0.5', '−0.5…0', '0…+0.5', '> +0.5']
zb = lambda s: pd.cut(s, ZB, labels=ZL)
pct = E.sd7.rank(pct=True)
SEL = [('\\|r7\\| ≥ 10 %', E.abs_r7 >= .10)] + [(f'sd7 top {100 - int(p * 100)} % (≥ {E.sd7.quantile(p):.0f} bp)', pct > p) for p in (.80, .90, .95, .97)]
print('# GH-77e A standard-deviation floor and the premarket z-score, in place of |the move since 07:00|\n')
print(f'{len(E):,} liquid stock-days. ρ (Spearman) sd7 ~ |r7| {E.sd7.corr(E.abs_r7, method="spearman"):+.2f}, z_pm ~ r7 {E.z_pm.corr(E.r7, method="spearman"):+.2f}, '
      f'z_pm ~ pm_trend {E.z_pm.corr(E.pm_trend, method="spearman"):+.2f}. Cells: PF − 1 · mean % (days) of the open short → 15:30.\n')
print('## 1 Each selection by z_pm — r_hold\n\n| selection | a year | all | ' + ' | '.join(f'z {z}' for z in ZL) + ' |\n|---|---|---|' + '---|' * len(ZL))
for lab, m in SEL:
    g = E[m]; print(f'| {lab} | {m.sum() / NYR:.0f} | {cell(g.r_hold, False)} | ' + ' | '.join(cell(h.r_hold) for _, h in g.groupby(zb(g.z_pm), observed=True)) + ' |')
print('\n## 2 The same with the volatility stop (r_vs)\n\n| selection | all | ' + ' | '.join(f'z {z}' for z in ZL) + ' |\n|---|---|' + '---|' * len(ZL))
for lab, m in SEL:
    g = E[m]; print(f'| {lab} | {cell(g.r_vs, False)} | ' + ' | '.join(cell(h.r_vs, False) for _, h in g.groupby(zb(g.z_pm), observed=True)) + ' |')
print('\n## 3 The low-z cell (z_pm ≤ −1) of each selection by era — r_hold, and with the stop\n\n| selection, z_pm ≤ −1 | a year | ' + ' | '.join(ERAS) + ' | all, r_vs |\n|---|---|' + '---|' * len(ERAS) + '---|')
for lab, m in SEL:
    g = E[m & (E.z_pm <= -1)]
    print(f'| {lab} | {len(g) / NYR:.0f} | ' + ' | '.join(cell(g[g.era == e].r_hold) for e in ERAS) + f' | {cell(g.r_vs, False)} |')
print('\n## 4 Overlap: sd7 top 10 % & z ≤ −1 against |r7| ≥ 10 % & z ≤ −1 — r_hold\n')
a = (pct > .9) & (E.z_pm <= -1); b = (E.abs_r7 >= .10) & (E.z_pm <= -1)
print(f'| | days | r_hold | r_vs |\n|---|---|---|---|\n| both | {(a & b).sum():,} | {cell(E[a & b].r_hold, False)} | {cell(E[a & b].r_vs, False)} |\n'
      f'| sd7 only | {(a & ~b).sum():,} | {cell(E[a & ~b].r_hold, False)} | {cell(E[a & ~b].r_vs, False)} |\n| \\|r7\\| only | {(b & ~a).sum():,} | {cell(E[b & ~a].r_hold, False)} | {cell(E[b & ~a].r_vs, False)} |')
print('\n## 5 sd7 top 10 % & z ≤ −1, by the variance ratio (vr10, 07:00–09:25) — r_hold, r_vs\n\n| vr10 | days | r_hold | r_vs |\n|---|---|---|---|')
g = E[a]
for b_, h in g.groupby(pd.cut(g.vr7, [0, .8, 1.0, 1.25, 1.6, 1e9]), observed=True):
    print(f'| {b_} | {len(h):,} | {cell(h.r_hold, False)} | {cell(h.r_vs, False)} |')
print('\n## 6 The three together (a volatility or move floor, z_pm ≤ −1, vr10 > 1.25), by era — r_hold · r_vs\n')
print('| floor | a year | ' + ' | '.join(ERAS) + ' | all | all, r_vs |\n|---|---|' + '---|' * len(ERAS) + '---|---|')
for lab, m in SEL:
    g = E[m & (E.z_pm <= -1) & (E.vr7 > 1.25)]
    print(f'| {lab} | {len(g) / NYR:.0f} | ' + ' | '.join(f'{cell(g[g.era == e].r_hold)} · {cell(g[g.era == e].r_vs, False)}' for e in ERAS) + f' | {cell(g.r_hold)} | {cell(g.r_vs, False)} |')
