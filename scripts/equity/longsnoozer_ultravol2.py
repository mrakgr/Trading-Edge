#!/usr/bin/env python3
r"""LongSnoozer on ULTRA-VOLATILE names, v2 (2027-01-01, user: "Yes. Let's also try using the Yang-Zhang formula").

Fixes to v1 (longsnoozer_ultravol.py):
  · CAUSAL WINDOW: nothing after 15:59 of D. The close-to-close measures use the 19 daily returns ending D−1 plus D's return to
    the 15:59 price (p1559, raw — checked: median p1559 / D's raw close 0.998, p1–p99 0.95–1.04); Yang-Zhang uses the 20
    complete sessions ending D−1 (it needs each day's open, high, low and close).
  · LOG RETURNS: ln(1 + r), r the causal total return (add_tr) — a +658 % day counts 2.0, not 6.6.
  · ERAS: a reused ticker (SNOW = Intrawest until 2017, Snowflake from 2020) — only the run of daily bars containing D counts
    (a > 45-calendar-day gap starts a new run, as TickerEras.fs).
  · data/v2/daily_adjusted.parquet (to 2026-12-23) in place of trading.db's (to 10-30).
Measures (daily units, not annualized):
  · sd_simple — v1's: the sd of simple returns (same causal window and eras, for the comparison)
  · sd_log    — the sd of log returns
  · yz        — Yang-Zhang over 20 sessions: σ² = σo² + k σc² + (1 − k) σrs², σo² the variance of the overnight log returns
                ln((O_t n_t + dC_t) / (C_{t−1} n_{t−1})), σc² of the open-to-close ln(C_t / O_t), σrs² the mean Rogers-Satchell term
                ln(H/C) ln(H/O) + ln(L/C) ln(L/O), k = 0.34 / (1.34 + (N + 1) / (N − 1)), N = 20

    cd research && python3 scripts/equity/longsnoozer_ultravol2.py > data/snoozer_volat/ultravol2.md 2> logs/longsnoozer_ultravol2.log
"""
import sys, duckdb, numpy as np, pandas as pd
sys.path.insert(0, 'scripts/options'); from tr_index import add_tr

N = 20
B = duckdb.sql("SELECT * FROM 'data/flushfader_gate_review/snoozer_reference_book.parquet' WHERE side = 'long'").df()
B['d'] = pd.to_datetime(B.trade_date); B['y'] = 100 * B.ret
c = duckdb.connect(); c.execute("SET memory_limit='3GB'")
D = c.execute("""SELECT ticker, date, open, high, low, close, n, cum_div FROM 'data/v2/daily_adjusted.parquet'
                 WHERE ticker IN (SELECT unnest(?)) AND date >= DATE '2016-01-01' ORDER BY ticker, date""",
              [B.symbol.unique().tolist() + ['JEM']]).df()
D['date'] = pd.to_datetime(D.date)
D['run'] = D.groupby('ticker').date.transform(lambda s: (s.diff().dt.days > 45).cumsum())     # a reused ticker's eras
D['tk'] = D.ticker + '#' + D.run.astype(str); D = add_tr(D, by='tk')         # r and gap never cross a run
D['lr'] = np.log1p(D.r); D['lo'] = np.log1p(D.gap); D['lc'] = np.log(D.close / D.open)
D['rs'] = np.log(D.high / D.close) * np.log(D.high / D.open) + np.log(D.low / D.close) * np.log(D.low / D.open)
runs = D.groupby('ticker')

k = 0.34 / (1.34 + (N + 1) / (N - 1))
def measures(sym, d, p1559):
    g = D[D.ticker == sym] if sym not in runs.groups else runs.get_group(sym)
    prev = g[g.date < d]
    if prev.empty: return np.nan, np.nan, np.nan, np.nan
    run = prev.run.iloc[-1]; h = prev[prev.run == run]
    if len(h) < 2: return np.nan, np.nan, np.nan, np.nan
    full = len(h) >= N; h = h.iloc[-N:]
    # D's return to 15:59 on D−1's share basis (a split ON D: n changes; D's n from its own row when there is one)
    today = g[(g.date == d) & (g.run == run)]
    nd = today.n.iloc[0] if len(today) else h.n.iloc[-1]
    rD = (p1559 * nd - h.close.iloc[-1] * h.n.iloc[-1]) / (h.close.iloc[-1] * h.n.iloc[-1])
    simple = np.append(h.r.values[1:], rD); logr = np.log1p(simple)
    yz2 = h.lo.var() + k * h.lc.var() + (1 - k) * h.rs.mean()
    if not full: return np.nan, np.nan, np.nan, rD
    return np.std(simple, ddof=1), np.std(logr, ddof=1), (np.sqrt(yz2) if yz2 > 0 else np.nan), rD

M = np.array([measures(r.symbol, r.d, r.p1559) for r in B.itertuples()])
B['sd_simple'], B['sd_log'], B['yz'], B['chg_d'] = M[:, 0], M[:, 1], M[:, 2], M[:, 3]

def stats(v):
    v = v.dropna(); n = len(v)
    if n == 0: return None
    g_, l_ = v[v > 0].sum(), -v[v < 0].sum()
    return n, v.mean(), v.median(), (g_ / l_ if l_ else np.inf), (v > 0).mean(), v.min(), (v < -20).mean()

print(f'# LongSnoozer on ultra-volatile names, v2 (causal window, log returns, eras, Yang-Zhang)\n\n'
      f'The reference book, long side: {len(B):,} trades {B.trade_date.min()} → {B.trade_date.max()}, bought on the 15:59 limit proxy, out at the '
      f'next open; returns in %, gross. With 20 sessions of history in the same era: {B.sd_log.notna().sum():,}.\n')
print('Daily units (not annualized). ρ (Spearman) sd_log vs yz: ' f"{B[['sd_log', 'yz']].corr('spearman').iloc[0, 1]:.2f}, sd_simple vs sd_log: "
      f"{B[['sd_simple', 'sd_log']].corr('spearman').iloc[0, 1]:.2f}.\n")
for col, label in (('sd_simple', 'sd of simple returns (v1, fixed)'), ('sd_log', 'sd of log returns'), ('yz', 'Yang-Zhang')):
    print(f'\n## By {label}\n\n| {col} | trades | mean | median | PF | win | worst | lose > 20 % |\n|---|---|---|---|---|---|---|---|')
    for lo, hi in ((0, .05), (.05, .08), (.08, .12), (.12, .2), (.2, .3), (.3, .45), (.45, np.inf)):
        s = stats(B[(B[col] >= lo) & (B[col] < hi)].y)
        if s: print(f'| {100 * lo:.0f}–{"" if np.isinf(hi) else f"{100 * hi:.0f}"} % | {s[0]} | {s[1]:+.2f} | {s[2]:+.2f} | {s[3]:.2f} | {s[4]:.0%} | {s[5]:+.1f} | {s[6]:.1%} |')
    print(f'\n| {col} at least | trades | mean | median | PF | win | worst |\n|---|---|---|---|---|---|---|')
    for lo in (.2, .3, .45, .6, .8, 1.0):
        s = stats(B[B[col] >= lo].y)
        if s: print(f'| {100 * lo:.0f} % | {s[0]} | {s[1]:+.2f} | {s[2]:+.2f} | {s[3]:.2f} | {s[4]:.0%} | {s[5]:+.1f} |')

print('\n## The top decile by Yang-Zhang, by era\n')
q9 = B.yz.quantile(.9); V = B[B.yz >= q9]
print(f'yz ≥ {100 * q9:.1f} % ({len(V)} trades):\n\n| era | trades | mean | median | PF | worst |\n|---|---|---|---|---|---|')
for e, grp in V.groupby(pd.cut(V.d.dt.year, [2015, 2020, 2023, 2026], labels=['2016–20', '2021–23', '2024–26']), observed=True):
    s = stats(grp.y); print(f'| {e} | {s[0]} | {s[1]:+.2f} | {s[2]:+.2f} | {s[3]:.2f} | {s[5]:+.1f} |')
print('\nIts trades, worst first:\n')
print(V.sort_values('y')[['symbol', 'trade_date', 'cell', 'sd_simple', 'sd_log', 'yz', 'p1559', 'y']].head(12).round(3).to_markdown(index=False))

print(f'\n## By the DAY\'s move: the 15:59 price vs D−1\'s close (causal; every trade with a previous session in its era: {B.chg_d.notna().sum():,})\n')
print('LongSnoozer enters on a last-hour DROP (15:59 vs 15:00 < −6 %); this is the whole day\'s move into that.\n')
print('| day\'s move | trades | mean | median | PF | win | worst | lose > 20 % |\n|---|---|---|---|---|---|---|---|')
for lo, hi in ((-np.inf, -.3), (-.3, -.1), (-.1, 0), (0, .2), (.2, .5), (.5, 1), (1, np.inf)):
    s = stats(B[(B.chg_d >= lo) & (B.chg_d < hi)].y)
    f = lambda x: '' if np.isinf(x) else f'{100 * x:+.0f} %'
    if s: print(f'| {f(lo)} … {f(hi)} | {s[0]} | {s[1]:+.2f} | {s[2]:+.2f} | {s[3]:.2f} | {s[4]:.0%} | {s[5]:+.1f} | {s[6]:.1%} |')
U = B[B.chg_d >= .5]
print(f'\nUp ≥ +50 % on the day, by era and cell:\n\n| group | trades | mean | median | PF | worst |\n|---|---|---|---|---|---|')
for e, grp in U.groupby(pd.cut(U.d.dt.year, [2015, 2020, 2023, 2026], labels=['2016–20', '2021–23', '2024–26']), observed=True):
    s = stats(grp.y); print(f'| {e} | {s[0]} | {s[1]:+.2f} | {s[2]:+.2f} | {s[3]:.2f} | {s[5]:+.1f} |')
for cl, grp in U.groupby('cell'):
    s = stats(grp.y); print(f'| cell {cl} | {s[0]} | {s[1]:+.2f} | {s[2]:+.2f} | {s[3]:.2f} | {s[5]:+.1f} |')
print('\nIts 10 worst:\n'); print(U.nsmallest(10, 'y')[['symbol', 'trade_date', 'cell', 'chg_d', 'sd_log', 'yz', 'p1559', 'y']].round(3).to_markdown(index=False))

# JEM: the 20 sessions ending 12-23 (the daily table's last day; the 12-31 signal is a week later, past a reverse split)
j = D[D.ticker == 'JEM']; j = j[j.run == j.run.iloc[-1]].iloc[-N:]
yzj = np.sqrt(j.lo.var() + k * j.lc.var() + (1 - k) * j.rs.mean())
print(f'\nJEM, the 20 sessions ending {j.date.iloc[-1].date()}: sd_simple {j.r.iloc[1:].std():.3f}, sd_log {j.lr.iloc[1:].std():.3f}, yz {yzj:.3f}.')
B.to_parquet('data/snoozer_volat/ultravol2.parquet', index=False)
