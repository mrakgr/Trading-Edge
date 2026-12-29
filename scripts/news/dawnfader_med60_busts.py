#!/usr/bin/env python3
r"""§49bt — DawnFader's BUSTS and extreme spikes by the 60-session MEDIAN DOLLAR VOLUME (2026-12-29, user: "I'd like to do an analysis of 60d median
dollar volume for the bust days that happened. I think we only looked the 20m EWMA dollar volume. I wonder if we traded only the high dollar volume
stocks whether we'd be safer.").
The legs: §49bp's one-position book (dawnfader_mae.parquet: y180 = the leg's %, mae_1s = the max adverse excursion on the 1 s bars — which carry
the busted prints — and mae_raw on the raw tape; busted = the leg's window had correction-coded cancels). med60 = the median of close × volume
(daily_prices, raw) over the 60 sessions BEFORE the day (causal; known at 04:00). Per med60 band: the days and legs, the busted days, the legs
whose MAE reached +50 % / +100 % / +300 %, the book's PF − 1 and worst leg.
    cd research && python3 scripts/news/dawnfader_med60_busts.py > data/news/ah_spikers/dawnfader_med60_busts.md 2> logs/news_dawnfader_med60_busts.log
"""
import duckdb, numpy as np, pandas as pd
M = pd.read_parquet('data/news/ah_spikers/dawnfader_mae.parquet'); M['day1'] = M.day1.astype(str)
con = duckdb.connect(); con.execute("SET memory_limit='4GB'"); con.execute("SET threads=8")
con.register('k', M[['ticker', 'day1']].drop_duplicates())
D = con.execute("""WITH p AS (SELECT ticker, CAST(date AS VARCHAR) AS d, close * volume AS dv FROM 'data/v2/daily_prices.parquet' WHERE ticker IN (SELECT DISTINCT ticker FROM k)),
                     w AS (SELECT ticker, d, median(dv) OVER (PARTITION BY ticker ORDER BY d ROWS BETWEEN 60 PRECEDING AND 1 PRECEDING) AS med60,
                                  count(*) OVER (PARTITION BY ticker ORDER BY d ROWS BETWEEN 60 PRECEDING AND 1 PRECEDING) AS n60 FROM p)
                SELECT k.ticker, k.day1, w.med60, w.n60 FROM k LEFT JOIN w ON w.ticker = k.ticker AND w.d = k.day1""").df()
M = M.merge(D, on=['ticker', 'day1'], how='left')
def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
BANDS = [0, 250e3, 1e6, 5e6, 20e6, np.inf]; LAB = ['< $250k', '$250k–1M', '$1–5M', '$5–20M', '≥ $20M']
M['band'] = pd.cut(M.med60, BANDS, labels=LAB, right=False)
M['mae'] = M.mae_raw.fillna(M.mae_1s)          # the raw tape where measured
print('# §49bt — DawnFader\'s busts and extreme spikes by the 60-session median dollar volume\n')
print(__doc__.split('\n\n')[0].split('\n', 1)[1].replace('\n', ' ') + '\n')
print(f'{len(M):,} legs on {M[["ticker", "day1"]].drop_duplicates().shape[0]:,} days; med60 missing for {M.med60.isna().mean():.1%} (fewer than 1 prior session).\n')
print('| med60 | days | legs | PF − 1 | worst leg | busted days | legs MAE ≥ +50 % | ≥ +100 % | ≥ +300 % (1 s bars, busts included) |\n|---|---|---|---|---|---|---|---|---|')
for b, g in M.groupby('band', observed=True):
    days = g[['ticker', 'day1']].drop_duplicates().shape[0]; bd = g[g.busted][['ticker', 'day1']].drop_duplicates().shape[0]
    print(f'| {b} | {days:,} | {len(g):,} | {pf(g.y180.values) - 1:+.2f} | {g.y180.min():.0f} % | {bd} | {(g.mae >= 50).sum()} | {(g.mae >= 100).sum()} | {(g.mae_1s >= 300).sum()} |')
print('\n**The busted days** (a correction-coded cancel inside a leg):\n')
B = M[M.busted].sort_values('mae_1s', ascending=False).drop_duplicates(['ticker', 'day1'])
print('| ticker | day | med60 | dv20 (§49bo) | the leg\'s MAE: 1 s bars / raw tape |\n|---|---|---|---|---|')
for r in B.itertuples():
    print(f'| {r.ticker} | {r.day1} | ${r.med60 / 1e6:,.2f}M | ${r.dv20 / 1e6:,.2f}M | {r.mae_1s:+,.0f} % / {r.mae_raw:+,.0f} % |'.replace('nan %', '—'))
print('\n**The 15 largest real excursions** (raw tape):\n')
X = M.sort_values('mae', ascending=False).drop_duplicates(['ticker', 'day1']).head(15)
print('| ticker | day | med60 | dv20 | MAE (raw) | busted |\n|---|---|---|---|---|---|')
for r in X.itertuples(): print(f'| {r.ticker} | {r.day1} | ${r.med60 / 1e6:,.2f}M | ${r.dv20 / 1e6:,.2f}M | {r.mae:+,.0f} % | {r.busted} |')
print('\n**A med60 floor**: what the book keeps\n\n| floor | legs kept | PF − 1 | worst leg | legs MAE ≥ +100 % | busted days |\n|---|---|---|---|---|---|')
for fl in (0, 250e3, 500e3, 1e6, 2e6, 5e6, 10e6, 20e6):
    g = M[M.med60 >= fl] if fl else M
    print(f'| ${fl / 1e6:g}M | {len(g):,} ({len(g) / len(M):.0%}) | {pf(g.y180.values) - 1:+.2f} | {g.y180.min():.0f} % | {(g.mae >= 100).sum()} | {g[g.busted][["ticker", "day1"]].drop_duplicates().shape[0]} |')
M.to_parquet('data/news/ah_spikers/dawnfader_med60.parquet', index=False)
