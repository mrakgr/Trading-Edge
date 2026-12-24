#!/usr/bin/env python3
r"""GH-43 (2026-12-24, user: "whether we want to trade this category at all. I generally like my pf1 to be above 0.5. How would the two books
(falling vs not falling into the open) compare on various consistency metrics like the sortino ratio and max drawdown? … We'd want to size the
trades according to pf1") — D0930 (rvol ≥ 0.25, no earnings 8-K, pm volat ≥ its 2016–20 Q1) split by pm trend (≤ its 2016–20 Q1 = FALLING into
the open), each book sized by its own PF − 1 (measured on 2016–20), 1 unit = 15 % of equity, ≤ 10 units a day; production exits, gross.
Metrics on the DAILY P&L (every trading day, 0 when flat): return %/yr, Sortino / Sharpe (annualized), max drawdown and its length, Calmar,
worst day / month, the 5 % CVaR day, % months up, the weakest year's PF, the top-10-days share of the profit.
    cd research && python3 scripts/equity/gaphv_d0930_books.py > data/equity/gaphv/d0930_books.md 2> logs/gaphv_d0930_books.log"""
import sys, numpy as np, pandas as pd
src = open('scripts/equity/gaphv_d0930_lowrvol.py').read().split("def pf(x):")[0]
exec(src)                                                     # X: D0930 from rvol 0.1, r_prod, earn
F = pd.read_parquet('data/equity/gaphv/features.parquet')[['ticker', 'd', 'pm_volat', 'pm_trend']]
X = X.merge(F, on=['ticker', 'd'], how='left')
S = X[(X.rvpm >= 0.25) & ~X.earn].dropna(subset=['pm_volat', 'pm_trend']).copy()
fit = S.dd <= '2020-12-31'
VQ, TQ = S[fit].pm_volat.quantile(0.2), S[fit].pm_trend.quantile(0.2)
S = S[S.pm_volat >= VQ].copy(); S['falling'] = S.pm_trend <= TQ; fit = S.dd <= '2020-12-31'
def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
U = {b: max(0.0, pf(S[fit & (S.falling == b)].r_prod) - 1) for b in (True, False)}
S['u'] = S.falling.map(U)
DAYS = pd.to_datetime(sorted(pd.read_parquet('data/equity/gapfader/census_1223/census.parquet', columns=['date']).date.astype(str).unique()))
WIN = [('2016–20', '2016-08-08', '2020-12-31'), ('2021 … 09-04', '2021-01-01', '2026-09-04'), ('held out', '2026-09-05', '2026-12-23'), ('all', '2016-08-08', '2026-12-23')]
def metrics(T, lo, hi):
    days = DAYS[(DAYS >= lo) & (DAYS <= hi)]; yrs = len(days) / 252
    T = T[(T.dd >= lo) & (T.dd <= hi)]
    tot = T.u.groupby(T.d).transform('sum'); a = 0.15 * T.u * np.minimum(1, 10 / tot.replace(0, np.nan)).fillna(0) * T.r_prod
    d = a.groupby(T.dd).sum().reindex(days, fill_value=0.0)          # % of equity a day
    cum = d.cumsum(); dd = cum - cum.cummax(); mdd = dd.min()
    under = (dd < 0).astype(int); runs = under.groupby((under == 0).cumsum()).sum(); longest = runs.max()
    down = d[d < 0]; sortino = d.mean() / np.sqrt((np.minimum(d, 0) ** 2).mean()) * np.sqrt(252) if len(down) else np.inf
    sharpe = d.mean() / d.std() * np.sqrt(252)
    mo = d.groupby(d.index.to_period('M')).sum()
    yr_pf = [pf(g.r_prod) for _, g in T.groupby(T.dd.dt.year) if len(g) >= 20]
    prof = d.sum(); top10 = d.sort_values(ascending=False).iloc[:10].sum() / prof if prof > 0 else np.nan
    cvar = d.sort_values().iloc[:max(1, int(0.05 * len(d)))].mean()
    return dict(trades=len(T) / yrs, ret=d.sum() / yrs, sortino=sortino, sharpe=sharpe, mdd=mdd, mdd_days=longest, calmar=(d.sum() / yrs) / -mdd if mdd < 0 else np.inf,
                worst_day=d.min(), worst_mo=mo.min(), cvar=cvar, mo_up=(mo > 0).mean(), yr_pf=min(yr_pf) if yr_pf else np.nan, top10=top10,
                pf=pf(T.r_prod), pf3=pf(T.r_prod.sort_values(ascending=False).iloc[3:]))
print('# GH-43 D0930: the falling vs the not-falling book, each sized by its PF − 1\n')
print(f'cuts on 2016–20: pm volat ≥ {VQ:.1f} bp, falling = pm trend ≤ {100*TQ:.2f} %; units = PF − 1 on 2016–20: falling {U[True]:.2f}, not falling {U[False]:.2f}\n')
for lab, T in (('FALLING into the open', S[S.falling]), ('NOT falling', S[~S.falling]), ('both (each at its own units)', S)):
    print(f'## {lab}\n')
    print('| window | trades/yr | PF (w/o top 3) | return %/yr | Sortino | Sharpe | max DD % | longest DD (days) | Calmar | worst day % | worst month % | CVaR 5 % day | months up | weakest year PF | top-10-days share |')
    print('|---|' + '---|' * 14)
    for n, lo, hi in WIN:
        m = metrics(T, lo, hi)
        print(f"| {n} | {m['trades']:.0f} | {m['pf']:.2f} ({m['pf3']:.2f}) | {m['ret']:+.1f} | {m['sortino']:.2f} | {m['sharpe']:.2f} | {m['mdd']:.1f} | {m['mdd_days']:.0f} | "
              f"{m['calmar']:.2f} | {m['worst_day']:.1f} | {m['worst_mo']:.1f} | {m['cvar']:.2f} | {m['mo_up']:.0%} | {m['yr_pf']:.2f} | {m['top10']:.0%} |")
    print()
# the not-falling book's PF − 1 by era (is it above 0.5 anywhere?)
print('PF − 1 of the not-falling book by year: ' + ', '.join(f'{y} {pf(g.r_prod) - 1:+.2f}' for y, g in S[~S.falling].groupby(S[~S.falling].dd.dt.year)))
print('PF − 1 of the falling book by year: ' + ', '.join(f'{y} {pf(g.r_prod) - 1:+.2f}' for y, g in S[S.falling].groupby(S[S.falling].dd.dt.year)))
print(f"\ndaily P&L correlation, falling vs not falling (days either traded): ", end='')
a = {}
for b in (True, False):
    T = S[S.falling == b]; a[b] = (0.15 * T.u * T.r_prod).groupby(T.dd).sum()
J = pd.concat([a[True], a[False]], axis=1).fillna(0); print(f'{J.corr().iloc[0, 1]:+.2f}')
