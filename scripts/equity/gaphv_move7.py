#!/usr/bin/env python3
r"""GH-77 — |the move since 07:00| on EVERY liquid stock-day (2027-01-02, user: "Do it."; GH-62e: on the liquid DawnFader days |r7| grades the
short from the open nearly monotonically, Q1 +0.02 … Q5 +1.36, ~ the losing legs). early_all (every CS / ADRC stock-day with premarket $ ≥ $100k,
no other floor), liquid = premarket $ (04:00–09:25) ≥ $10M & open ≥ $1 (the premarket $, not dv60: GH-62c). r7 = p0925 / p0700 − 1 (both known at
09:25; p0700 the last 1 s VWAP before 07:00). Outcomes: r_hold = the SHORT from the official open to the $5k VWAP from 15:30; r_vs = the same with
GapV4's volatility stop. Gross %. Cells: PF − 1 · mean % (n).
    cd research && python3 scripts/equity/gaphv_move7.py > data/equity/gaphv/move7.md 2> logs/gaphv_move7.log"""
import pandas as pd, numpy as np
E = pd.read_parquet('data/equity/gaphv/early_all.parquet', columns=['ticker', 'd', 'open', 'gap', 'pmdv', 'p0700', 'p0925', 'r7', 'slope7', 'r_hold', 'r_vs', 'dv60'])
E['d'] = E.d.astype(str); E['yr'] = E.d.str[:4].astype(int)
E['era'] = np.select([E.yr <= 2020, E.yr <= 2023], ['2016–20', '2021–23'], '2024–26')
E['abs_r7'] = E.r7.abs(); E['abs_slope7'] = E.slope7.abs()
DF = pd.read_parquet('data/news/ah_spikers/dawnfader_mae.parquet', columns=['ticker', 'day1']).drop_duplicates()
E = E.merge(DF.assign(d=DF.day1.astype(str), dawn=True)[['ticker', 'd', 'dawn']], on=['ticker', 'd'], how='left'); E['dawn'] = E.dawn.fillna(False)
E = E[E.r7.notna() & E.r_hold.notna() & (E.open >= 1)]
LIQ = E[E.pmdv >= 1e7].copy()
ERAS = ['2016–20', '2021–23', '2024–26']
def pf(x):
    x = x.dropna(); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else np.nan
def cell(x, n=True):
    x = x.dropna(); return (f'{pf(x) - 1:+.2f} · {x.mean():+.2f} %' + (f' ({len(x):,})' if n else '')) if len(x) >= 20 else (f'({len(x)})' if len(x) else '—')
BANDS = [0, .03, .06, .10, .15, .25, .40, .70, 1e9]; BL = ['0–3 %', '3–6 %', '6–10 %', '10–15 %', '15–25 %', '25–40 %', '40–70 %', '≥ 70 %']
nyr = LIQ.d.str[:4].nunique() - 0.6            # 2016-08 … 2026-12: ~10.4 years
print('# GH-77 |The move since 07:00| on every liquid stock-day\n')
print(f'{len(LIQ):,} liquid stock-days (premarket \\$ ≥ \\$10M, open ≥ \\$1, a 07:00 price), 2016-08 … 2026-12, {LIQ.ticker.nunique():,} tickers; '
      f'{LIQ.dawn.sum():,} of them DawnFader days. All of them: r_hold {cell(LIQ.r_hold)}, r_vs {cell(LIQ.r_vs)}.\n')
print('## 1 |r7| in bands — the short from the open, no stop (r_hold) and with the volatility stop (r_vs); trades a year\n')
print(f'| \\|r7\\| | days | a year | r_hold | r_vs | ' + ' | '.join(f'r_hold {e}' for e in ERAS) + ' |\n|---|---|---|---|---|' + '---|' * len(ERAS))
for b, g in LIQ.groupby(pd.cut(LIQ.abs_r7, BANDS, labels=BL, right=False), observed=True):
    print(f'| {b} | {len(g):,} | {len(g) / nyr:.0f} | {cell(g.r_hold, False)} | {cell(g.r_vs, False)} | ' + ' | '.join(cell(g[g.era == e].r_hold) for e in ERAS) + ' |')
print(f'\nρ (Spearman) |r7| ~ r_hold {LIQ.abs_r7.corr(LIQ.r_hold, method="spearman"):+.3f}, ~ r_vs {LIQ.abs_r7.corr(LIQ.r_vs, method="spearman"):+.3f}; '
      f'|slope7| ~ r_hold {LIQ.abs_slope7.corr(LIQ.r_hold, method="spearman"):+.3f}\n')
print('## 2 Fell against rose since 07:00 — r_hold (r_vs)\n\n| \\|r7\\| | fell | rose |\n|---|---|---|')
for b, g in LIQ.groupby(pd.cut(LIQ.abs_r7, BANDS, labels=BL, right=False), observed=True):
    print(f'| {b} | {cell(g[g.r7 < 0].r_hold)} ({cell(g[g.r7 < 0].r_vs, False)}) | {cell(g[g.r7 >= 0].r_hold)} ({cell(g[g.r7 >= 0].r_vs, False)}) |')
print('\n## 3 DawnFader\'s days against the rest — r_hold\n\n| \\|r7\\| | DawnFader days | every other liquid day |\n|---|---|---|')
for b, g in LIQ.groupby(pd.cut(LIQ.abs_r7, BANDS, labels=BL, right=False), observed=True):
    print(f'| {b} | {cell(g[g.dawn].r_hold)} | {cell(g[~g.dawn].r_hold)} |')
print('\n## 4 By premarket dollar volume — r_hold, \\|r7\\| ≥ 15 % against < 6 %\n\n| premarket \\$ | all | \\|r7\\| < 6 % | \\|r7\\| ≥ 15 % | \\|r7\\| ≥ 15 %, r_vs |\n|---|---|---|---|---|')
for lab, lo, hi in (('\\$1–3M', 1e6, 3e6), ('\\$3–10M', 3e6, 1e7), ('\\$10–25M', 1e7, 2.5e7), ('\\$25–100M', 2.5e7, 1e8), ('≥ \\$100M', 1e8, 1e18)):
    g = E[(E.pmdv >= lo) & (E.pmdv < hi)]
    print(f'| {lab} | {cell(g.r_hold)} | {cell(g[g.abs_r7 < .06].r_hold)} | {cell(g[g.abs_r7 >= .15].r_hold)} | {cell(g[g.abs_r7 >= .15].r_vs)} |')
print('\n## 5 |r7| ≥ 15 %, liquid, by year — r_hold | r_vs\n\n| year | days | r_hold | r_vs | the gap\'s median |\n|---|---|---|---|---|')
H = LIQ[LIQ.abs_r7 >= .15]
for y, g in H.groupby('yr'):
    print(f'| {y} | {len(g):,} | {cell(g.r_hold, False)} | {cell(g.r_vs, False)} | {100 * g.gap.median():+.0f} % |')
print('\n## 6 Is it the gap? |r7| ≥ 15 % against < 6 %, within the gap — r_hold\n\n| gap | \\|r7\\| < 6 % | 6–15 % | ≥ 15 % |\n|---|---|---|---|')
for b, g in LIQ.groupby(pd.cut(LIQ.gap, [-1, -.1, -.02, .02, .1, .3, 1e9], labels=['≤ −10 %', '−10…−2 %', '±2 %', '+2…+10 %', '+10…+30 %', '> +30 %']), observed=True):
    print(f'| {b} | {cell(g[g.abs_r7 < .06].r_hold)} | {cell(g[(g.abs_r7 >= .06) & (g.abs_r7 < .15)].r_hold)} | {cell(g[g.abs_r7 >= .15].r_hold)} |')
