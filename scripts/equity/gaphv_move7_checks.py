#!/usr/bin/env python3
r"""GH-77b — |the move since 07:00| against the decided books and with the other features (2027-01-02, user: "Let's do the checks you've
mentioned"). GH-77's liquid stock-days (early_all, premarket $ ≥ $10M, open ≥ $1). (1) OVERLAP with U0930 / D0930 (ewma_books' rule trades,
y = the production exits): how many big-move days the books already hold, |r7| inside the books, and the big-move days outside them. (2) |r7| with
rv25 (premarket volume / the 60-session median volume), the premarket trend (p0925 / the premarket VWAP − 1) and z_pm. (3) The borrow signal
list of the |r7| ≥ 10 % book (for borrow_check.py --plan). r_hold = the open short → 15:30; r_vs with the volatility stop. PF − 1 · mean % (n).
    cd research && python3 scripts/equity/gaphv_move7_checks.py > data/equity/gaphv/move7_checks.md 2> logs/gaphv_move7_checks.log"""
import pandas as pd, numpy as np
E = pd.read_parquet('data/equity/gaphv/early_all.parquet', columns=['ticker', 'd', 'open', 'gap', 'pmdv', 'r7', 'r_hold', 'r_vs', 'rv25', 'pm_trend', 'z_pm'])
E['d'] = E.d.astype(str); E['yr'] = E.d.str[:4].astype(int)
E = E[E.r7.notna() & E.r_hold.notna() & (E.open >= 1) & (E.pmdv >= 1e7)].copy()
E['abs_r7'] = E.r7.abs()
E['era'] = np.select([E.yr <= 2020, E.yr <= 2023], ['2016–20', '2021–23'], '2024–26')
A = pd.read_parquet('data/equity/gaphv/ewma_books.parquet', columns=['ticker', 'd', 'y', 'side', 'rule'])
A = A[A.rule & A.side.isin(['U0930', 'D0930'])].assign(d=lambda x: x.d.astype(str))
E = E.merge(A.pivot_table(index=['ticker', 'd'], columns='side', values='y').reset_index(), on=['ticker', 'd'], how='left')
E['book'] = np.select([E.U0930.notna(), E.D0930.notna()], ['U0930', 'D0930'], 'none')
def pf(x):
    x = x.dropna(); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else np.nan
def cell(x, n=True):
    x = x.dropna(); return (f'{pf(x) - 1:+.2f} · {x.mean():+.2f} %' + (f' ({len(x):,})' if n else '')) if len(x) >= 20 else (f'({len(x)})' if len(x) else '—')
BANDS = [0, .03, .06, .10, .15, .25, .40, 1e9]; BL = ['0–3 %', '3–6 %', '6–10 %', '10–15 %', '15–25 %', '25–40 %', '≥ 40 %']
band = lambda s: pd.cut(s, BANDS, labels=BL, right=False)
print('# GH-77b |The move since 07:00| against the decided books, and with rvol / the premarket trend / z_pm\n')
inb = E.book != 'none'
print(f'{len(E):,} liquid stock-days; {inb.sum():,} of them are U0930 / D0930 rule trades ({(E.book == "U0930").sum():,} / {(E.book == "D0930").sum():,}) — '
      f'of the books\' {len(A):,} trades, {inb.sum() / len(A):.0%} are liquid by this floor.\n')
print('## 1 Overlap — by |r7|: the share in a book, the books\' trades (their own exits, y), and the days outside the books (r_hold)\n')
print('| \\|r7\\| | days | in U0930 / D0930 | U0930 trades (y) | D0930 trades (y) | outside the books (r_hold) | outside, with the stop (r_vs) |\n|---|---|---|---|---|---|---|')
for b, g in E.groupby(band(E.abs_r7), observed=True):
    o = g[g.book == 'none']
    print(f'| {b} | {len(g):,} | {(g.book == "U0930").mean():.0%} / {(g.book == "D0930").mean():.0%} | {cell(g.U0930)} | {cell(g.D0930)} | {cell(o.r_hold)} | {cell(o.r_vs, False)} |')
for side in ('U0930', 'D0930'):
    g = E[E.book == side]
    print(f'\nInside {side}: ρ (Spearman) |r7| ~ y {g.abs_r7.corr(g[side], method="spearman"):+.3f} over {len(g):,} trades; by era, |r7| < 6 % against ≥ 15 %: ' +
          '; '.join(f'{e} {cell(g[(g.era == e) & (g.abs_r7 < .06)][side], False)} vs {cell(g[(g.era == e) & (g.abs_r7 >= .15)][side], False)}' for e in ('2016–20', '2021–23', '2024–26')))
O = E[(E.book == 'none') & (E.abs_r7 >= .10)]
print(f'\nThe |r7| ≥ 10 % days OUTSIDE the books: {len(O):,} ({len(O) / 10.4:.0f} a year), r_hold {cell(O.r_hold)}, r_vs {cell(O.r_vs)}; by era: ' +
      '; '.join(f'{e} {cell(O[O.era == e].r_hold)}' for e in ('2016–20', '2021–23', '2024–26')) +
      f'. Their gap: median {100 * O.gap.median():+.0f} %, |gap| < 2 % for {(O.gap.abs() < .02).mean():.0%}; rv25 median {O.rv25.median():.2f}.\n')
print('## 2a |r7| × rv25 — r_hold\n')
RB = [0, .25, .5, 1, 2, 5, 1e9]; RL = ['< 0.25', '0.25–0.5', '0.5–1', '1–2', '2–5', '≥ 5']
print('| \\|r7\\| | ' + ' | '.join(f'rv25 {r}' for r in RL) + ' |\n|---|' + '---|' * len(RL))
for b, g in E.groupby(band(E.abs_r7), observed=True):
    print(f'| {b} | ' + ' | '.join(cell(g[(g.rv25 >= lo) & (g.rv25 < hi)].r_hold) for lo, hi in zip(RB[:-1], RB[1:])) + ' |')
print('\n## 2b |r7| × the premarket trend (p0925 / the premarket VWAP − 1) — r_hold\n')
TB = [-1e9, -.10, -.03, .03, .10, 1e9]; TL = ['≤ −10 %', '−10…−3 %', '±3 %', '+3…+10 %', '> +10 %']
print('| \\|r7\\| | ' + ' | '.join(f'trend {t}' for t in TL) + ' |\n|---|' + '---|' * len(TL))
for b, g in E.groupby(band(E.abs_r7), observed=True):
    print(f'| {b} | ' + ' | '.join(cell(g[(g.pm_trend >= lo) & (g.pm_trend < hi)].r_hold) for lo, hi in zip(TB[:-1], TB[1:])) + ' |')
print('\n## 2c |r7| × z_pm (terciles of the liquid days) — r_hold\n')
zq = pd.qcut(E.z_pm.rank(method='first'), 3, labels=['z_pm low', 'mid', 'high'])
print(f'z_pm terciles cut at {E.z_pm.quantile(1 / 3):+.2f} / {E.z_pm.quantile(2 / 3):+.2f}\n\n| \\|r7\\| | z_pm low | mid | high |\n|---|---|---|---|')
for b, g in E.groupby(band(E.abs_r7), observed=True):
    print(f'| {b} | ' + ' | '.join(cell(h.r_hold) for _, h in g.groupby(zq.loc[g.index], observed=True)) + ' |')
# (3) the borrow signal list: the |r7| ≥ 10 % days, the open short covered the same day
S = E[E.abs_r7 >= .10]
S = pd.DataFrame(dict(ticker=S.ticker, date=pd.to_datetime(S.d), px=S.open, ret=S.r_hold, weight=1.0, tag=np.where(S.book == 'none', 'move7', S.book)))
S['exit_date'] = S.date
S.to_parquet('data/equity/gaphv/move7_borrow_signals.parquet', index=False)
print(f'\n(borrow signal list: {len(S):,} |r7| ≥ 10 % days → data/equity/gaphv/move7_borrow_signals.parquet)')
