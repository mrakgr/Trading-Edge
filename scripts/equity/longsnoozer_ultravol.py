#!/usr/bin/env python3
r"""LongSnoozer on ULTRA-VOLATILE names (2027-01-01, user: "JEM is a very scary stock to be long overnight … Could you do some
research on whether LongSnoozer trades on ultra volatile stocks have had a positive return historically?").

The reference book (data/flushfader_gate_review/snoozer_reference_book.parquet, long side: 953 trades 2016-08 → 2026-08, entry
the 15:59–16:00 limit proxy, exit the next open) joined to daily_adjusted for volatility KNOWN BY D's close (nothing after D):
  · vol20   — the sd of the 20 daily close-to-close total returns ending at D (add_tr, causal)
  · gapmax20 — the largest |overnight gap| in those 20 sessions (the name's own gap history)
  · range_d — D's (high − low) / low
  · chg_d   — D's 15:59 price vs D−1's close (the day's move into the signal)
  · volat_open30 — the book's own opening volatility (the cell rule: A++ 30–60 bp, A+ / B++ 60–120)
Each by bucket: trades, mean, median, PF, win rate, worst, the worst 1 % mean (CVaR), and the share of trades losing > 20 %.

    cd research && python3 scripts/equity/longsnoozer_ultravol.py > data/snoozer_volat/ultravol.md 2> logs/longsnoozer_ultravol.log
"""
import sys, duckdb, numpy as np, pandas as pd
sys.path.insert(0, 'scripts/options'); from tr_index import add_tr

B = duckdb.sql("SELECT * FROM 'data/flushfader_gate_review/snoozer_reference_book.parquet' WHERE side = 'long'").df()
B['d'] = pd.to_datetime(B.trade_date)
c = duckdb.connect('data/trading.db', read_only=True); c.execute("SET memory_limit='3GB'")
tk = B.symbol.unique().tolist()
D = c.execute("""SELECT ticker, date, open, high, low, close, n, cum_div FROM daily_adjusted
                 WHERE ticker IN (SELECT unnest(?)) AND date >= DATE '2016-06-01' ORDER BY ticker, date""", [tk]).df()
D['date'] = pd.to_datetime(D.date); D = add_tr(D)
g = D.groupby('ticker', sort=False)
D['vol20'] = g.r.transform(lambda s: s.rolling(20, min_periods=15).std())
D['gapmax20'] = g.gap.transform(lambda s: s.abs().rolling(20, min_periods=15).max())
D['range_d'] = (D.high - D.low) / D.low
D['close_prev'] = g.close.shift(1) * g.n.shift(1) / D.n          # D−1's close on D's share basis
X = B.merge(D[['ticker', 'date', 'vol20', 'gapmax20', 'range_d', 'close_prev']], left_on=['symbol', 'd'], right_on=['ticker', 'date'], how='left')
X['chg_d'] = X.p1559 / X.close_prev - 1
X['y'] = 100 * X.ret
print(f'# LongSnoozer on ultra-volatile names\n\nThe reference book, long side: {len(X):,} trades {X.trade_date.min()} → {X.trade_date.max()}, '
      f'entry the 15:59 limit proxy, out at the next open; returns in %, gross. Joined to daily_adjusted: {X.vol20.notna().sum():,} with vol20.\n')
print(f'All: mean {X.y.mean():+.2f} %, median {X.y.median():+.2f} %, worst {X.y.min():+.1f} %, the 10 worst: '
      + ', '.join(f'{r.symbol} {r.trade_date} {r.y:+.0f} %' for r in X.nsmallest(10, 'y').itertuples()) + '\n')

def stats(v):
    v = v.dropna(); n = len(v)
    if n == 0: return dict(n=0)
    k = max(1, int(round(0.01 * n))); g_, l_ = v[v > 0].sum(), -v[v < 0].sum()
    return dict(n=n, mean=v.mean(), median=v.median(), pf=g_ / l_ if l_ else np.inf, win=(v > 0).mean(), worst=v.min(),
                cvar1=np.sort(v.values)[:k].mean(), lose20=(v < -20).mean())

def table(col, edges, label, fmt):
    print(f'\n## By {label}\n\n| {label} | trades | mean | median | PF | win | worst | CVaR 1 % | lose > 20 % |\n|---|---|---|---|---|---|---|---|---|')
    cats = pd.cut(X[col], edges, right=False)
    for iv, grp in X.groupby(cats, observed=True):
        s = stats(grp.y)
        if s['n']: print(f"| {fmt(iv.left)}–{fmt(iv.right)} | {s['n']} | {s['mean']:+.2f} | {s['median']:+.2f} | {s['pf']:.2f} | {s['win']:.0%} | "
                         f"{s['worst']:+.1f} | {s['cvar1']:+.1f} | {s['lose20']:.1%} |")

pct = lambda x: 'inf' if np.isinf(x) else f'{100 * x:.0f} %'
table('vol20', [0, .05, .08, .12, .2, .3, np.inf], 'vol20 (daily sd, 20 sessions)', pct)
table('gapmax20', [0, .1, .2, .35, .5, np.inf], 'gapmax20 (largest |gap|, 20 sessions)', pct)
table('range_d', [0, .1, .2, .35, .5, np.inf], "range_d (D's high/low − 1)", pct)
table('chg_d', [-np.inf, -.3, -.2, -.1, 0, .1, np.inf], "chg_d (D's 15:59 vs D−1's close)", pct)
table('volat_open30', [0, .003, .006, .009, .012], 'volat_open30 (the cell rule)', lambda x: f'{1e4 * x:.0f} bp')

print('\n## The most volatile decile by vol20, by era\n')
q9 = X.vol20.quantile(.9); V = X[X.vol20 >= q9]
print(f'vol20 ≥ {100 * q9:.1f} % (the top decile, {len(V)} trades):\n\n| era | trades | mean | PF | worst |\n|---|---|---|---|---|')
for e, grp in V.groupby(pd.cut(V.d.dt.year, [2015, 2020, 2023, 2026], labels=['2016–20', '2021–23', '2024–26']), observed=True):
    s = stats(grp.y); print(f"| {e} | {s['n']} | {s['mean']:+.2f} | {s['pf']:.2f} | {s['worst']:+.1f} |")
print('\nIts trades, worst first:\n')
print(V.sort_values('y')[['symbol', 'trade_date', 'cell', 'vol20', 'gapmax20', 'chg_d', 'p1559', 'y']].head(15).round(3).to_markdown(index=False))
X.to_parquet('data/snoozer_volat/ultravol.parquet', index=False)
