#!/usr/bin/env python3
r"""§49ao — the TWO-DAY change as the distance (2026-12-25, user: "look into the 2 day change rather than just from the previous close. Maybe that will give
better performance for the PM trades"). §49an's legs (S = 20 %). d1 = entry / D's close − 1 (§49af), d2 = entry / D−1's close − 1 (D's own RTH move included),
dD = D's close / D−1's close − 1. D−1 = the trading day before D in daily_prices; a split between D−1 and D (daily_adjusted n) is out. Busted days out.
Also (the user's short-squeeze idea): the AH group split by a press release in D's after hours (events.parquet's `release`, NewsWare / Benzinga eras only).
    cd research && python3 scripts/news/pm_spikers_2day.py > data/news/ah_spikers/pm_2day.md 2> logs/news_pm_spikers_2day.log"""
import duckdb, numpy as np, pandas as pd
R = pd.read_parquet('data/news/ah_spikers/pm_study_legs.parquet'); R = R[R.S == 0.20].copy()
B1 = pd.read_parquet('data/news/ah_spikers/busts.parquet'); B2 = pd.read_parquet('data/news/ah_spikers/busts_pm.parquet')
bad = set(B1[B1.n_bust >= 100][['ticker', 'day1']].itertuples(index=False, name=None)) | set(B2[B2.n_bust >= 100][['ticker', 'day1']].itertuples(index=False, name=None))
R = R[[(t, d) not in bad for t, d in zip(R.ticker, R.day1)]].copy()
con = duckdb.connect(); con.execute("SET memory_limit='4GB'"); con.register('k', R[['ticker', 'day']].drop_duplicates())
P = con.execute("""WITH p AS (SELECT ticker, CAST(date AS VARCHAR) AS d, close, lag(close) OVER (PARTITION BY ticker ORDER BY date) AS close_m1,
                                    lag(CAST(date AS VARCHAR)) OVER (PARTITION BY ticker ORDER BY date) AS d_m1
                             FROM 'data/v2/daily_prices.parquet' WHERE ticker IN (SELECT DISTINCT ticker FROM k)),
                        n AS (SELECT ticker, CAST(date AS VARCHAR) AS d, n FROM 'data/v2/daily_adjusted.parquet' WHERE ticker IN (SELECT DISTINCT ticker FROM k))
                   SELECT k.ticker, k.day, max(p.close_m1) AS close_m1, max(n0.n) AS n0, max(nm.n) AS nm FROM k JOIN p ON p.ticker = k.ticker AND p.d = k.day
                   LEFT JOIN n n0 ON n0.ticker = k.ticker AND n0.d = k.day LEFT JOIN n nm ON nm.ticker = k.ticker AND nm.d = p.d_m1 GROUP BY 1, 2""").df()
R = R.merge(P, on=['ticker', 'day'], how='left'); R = R[R.close_m1.notna() & ~((R.n0 != R.nm) & R.n0.notna() & R.nm.notna())].copy()
E = pd.read_parquet('data/news/ah_spikers/events.parquet').drop_duplicates(['ticker', 'day'])[['ticker', 'day', 'release', 'news_era']]
R = R.merge(E, on=['ticker', 'day'], how='left')
R['grp'] = np.where(R.ah_ret >= 0.2, 'AH', 'PM'); R['era'] = np.where(R.day >= '2024-01-01', '2024–26', '2016–23')
R['d1'] = 100 * (R.entry / R.close - 1); R['d2'] = 100 * (R.entry / R.close_m1 - 1); R['dD'] = 100 * (R.close / R.close_m1 - 1)
def pf(x):
    x = np.asarray(x); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
def cell(v): return f'{pf(v):.2f} ({len(v)})'
print(f'# §49ao The two-day change vs the one-day distance ({len(R):,} legs; PF per leg)\n')
for g in ('AH', 'PM'):
    X = R[R.grp == g]
    print(f'## {g} ({len(X):,} legs)\n')
    print(f'Spearman ρ with the leg\'s return: d1 {X.y.corr(X.d1, method="spearman"):+.3f} · d2 {X.y.corr(X.d2, method="spearman"):+.3f} · dD {X.y.corr(X.dD, method="spearman"):+.3f}; '
          f'2024–26: d1 {X[X.era == "2024–26"].y.corr(X[X.era == "2024–26"].d1, method="spearman"):+.3f} · d2 {X[X.era == "2024–26"].y.corr(X[X.era == "2024–26"].d2, method="spearman"):+.3f}\n')
    for nm, col, edges in (('d2 = entry vs D−1\'s close', 'd2', [-100, 50, 100, 150, 200, 300, 1e9]), ('dD = D\'s own move (close vs D−1)', 'dD', [-100, -10, 0, 10, 25, 50, 1e9])):
        b = pd.cut(X[col], edges, right=False)
        T = pd.DataFrame({'all': X.groupby(b, observed=True).y.apply(cell), '2024–26': X[X.era == '2024–26'].groupby(b[X.era == '2024–26'], observed=True).y.apply(cell)})
        T.index = [f'{i.left:g}…{"" if i.right > 1e8 else f"{i.right:g}"} %' for i in T.index]; print(f'**{nm}**\n'); print(T.to_markdown(), '\n')
    t1 = pd.qcut(X.d1.rank(method='first'), 3, labels=['d1 lo', 'd1 mid', 'd1 hi']); tD = pd.cut(X.dD, [-100, 0, 25, 1e9], right=False, labels=["D down", "D 0–25 %", "D ≥ +25 %"])
    print('**d1 terciles × D\'s own move**\n'); print(X.groupby([tD, t1], observed=True).y.apply(cell).unstack().to_markdown(), '\n')
X = R[(R.grp == 'AH') & R.news_era.fillna(False).astype(bool)]
print(f'## AH in the news eras (2023-09 → 2026-11): a release in D\'s after hours or not ({len(X):,} legs)\n')
for k, x in X.groupby(X.release.fillna(False).astype(bool)):
    print(f'- {"a release" if k else "no release"}: {len(x):,} legs on {x.groupby(["ticker", "day"]).ngroups:,} days, PF {pf(x.y):.2f}, mean {x.y.mean():+.2f} %, '
          f'd1 ≥ +100 %: {cell(x.y[x.d1 >= 100])}')
