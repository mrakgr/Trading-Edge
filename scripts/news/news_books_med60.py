#!/usr/bin/env python3
r"""§48c (2026-12-24, user: "given that a liquidity floor is good here, it might be a good idea to put those for the other news
trading systems. What would the suitable candidates for it be?") — every book of the news portfolio (news_portfolio_sim.py's
real-fill trades, both eras, \$5k, IBKR fees) by the 60-session median dollar volume before the day (the OMS's Med60).
    cd research && python3 scripts/news/news_books_med60.py > data/news/books_med60.md 2> logs/news_books_med60.log"""
import io, contextlib, sys, re
sys.argv = sys.argv[:1]
import numpy as np, pandas as pd, duckdb
src = open('scripts/news/news_portfolio_sim.py').read().split("T = pd.concat(T, ignore_index=True)")[0]
# keep each trade's ticker (the sim drops it)
src = src.replace("pd.DataFrame(dict(book='spike fade', leg='first',", "pd.DataFrame(dict(ticker=A.ticker, book='spike fade', leg='first',")
src = src.replace("pd.DataFrame(dict(book='spike fade', leg='add',", "pd.DataFrame(dict(ticker=AD.ticker, book='spike fade', leg='add',")
src = src.replace("T.append(pd.DataFrame(dict(book=nm, leg=''", "T.append(pd.DataFrame(dict(ticker=g.ticker, book=nm, leg=''")
src = src.replace("T.append(pd.DataFrame(dict(book=k.replace(", "T.append(pd.DataFrame(dict(ticker=g.ticker, book=k.replace(")
src = src.replace("T.append(pd.DataFrame(dict(book='contract long'", "T.append(pd.DataFrame(dict(ticker=C.ticker, book='contract long'")
src = src.replace("T.append(pd.DataFrame(dict(book='cash-takeover long'", "T.append(pd.DataFrame(dict(ticker=d.ticker[f], book='cash-takeover long'")
assert src.count("ticker=") >= 6
g = {}
with contextlib.redirect_stdout(io.StringIO()): exec(src, g)
T = pd.concat(g['T'], ignore_index=True).dropna(subset=['t_in', 'px', 'p5k']); T['day'] = T.day.astype(str)
con = duckdb.connect('data/trading.db', read_only=True); con.execute("SET memory_limit='4GB'")
con.register('k', T[['ticker', 'day']].drop_duplicates())
M = con.execute("""SELECT k.ticker, k.day, median(d.volume * d.close) AS med60
  FROM k JOIN LATERAL (SELECT volume, close FROM daily_adjusted d WHERE d.ticker = k.ticker AND d.date < CAST(k.day AS DATE)
                       ORDER BY d.date DESC LIMIT 60) d ON true GROUP BY k.ticker, k.day""").df()
T = T.merge(M, on=['ticker', 'day'], how='left')
def pf(x):
    g_, l = x[x > 0].sum(), -x[x < 0].sum(); return g_ / l if l > 0 else float('inf')
def cell(x):
    if len(x) == 0: return '—'
    s = x.sort_values(ascending=False); return f"{len(x)} · {x.sum():+,.0f} · {pf(x):.2f} ({pf(s.iloc[3:]):.2f})"
B = [(0, 250e3), (250e3, 1e6), (1e6, 5e6), (5e6, 20e6), (20e6, 1e13)]
L = ['< $250k', '$250k–1M', '$1M–5M', '$5M–20M', '≥ $20M']
print('# §48c Every news book by the 60-day median $ volume\n')
print('n · total \\$ · PF (w/o top 3), both eras, \\$5k fills, IBKR fees; the spike fade is its first leg + adds\n')
print('| book | ' + ' | '.join(L) + ' | unknown | all |\n|---|' + '---|' * (len(L) + 2))
for bk, x in T.groupby('book'):
    print(f'| {bk} | ' + ' | '.join(cell(x[(x.med60 >= lo) & (x.med60 < hi)].p5k) for lo, hi in B) + f' | {cell(x[x.med60.isna()].p5k)} | {cell(x.p5k)} |')
print('\n## Floors: kept · total \\$ · PF (w/o top 3) · Benzinga / NewsWare PF\n')
print('| book | none | ≥ $250k | ≥ $1M | ≥ $5M |\n|---|---|---|---|---|')
for bk, x in T.groupby('book'):
    cs = []
    for fl in (0, 250e3, 1e6, 5e6):
        k = x[(x.med60 >= fl) | (fl == 0)]
        cs.append(cell(k.p5k) + ' · ' + ' / '.join(f'{pf(k[k.era == e].p5k):.2f}' for e in ('benzinga', 'newsware')))
    print(f'| {bk} | ' + ' | '.join(cs) + ' |')
T[['book', 'leg', 'ticker', 'day', 'era', 'px', 'p5k', 'med60']].to_parquet('data/news/books_med60.parquet', index=False)
