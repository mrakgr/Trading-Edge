#!/usr/bin/env python3
r"""FlushFader — BELOW YESTERDAY'S LOW after a climax (user 2026-12-11: "often in stocks with patterns like [JEM] the market
goes below the previous day's low and then collapses after that. Let's look at stocks which have a large 5d range and close
at the 20d high yesterday. Then let's look at the FlushFader trips below yesterday's daily low. If we break them down by the
distance from that low, does any pattern emerge?").

Per trip on day D (every value known before D's open; daily_adjusted: raw prices × the causal share factor n, so a split
inside the window does not fake a move — docs/price_adjustment.md):
  range5   = max(high × n) / min(low × n) over the 5 rows D−5 … D−1
  close20  = yesterday's close × n is the highest close × n of the 20 rows D−20 … D−1 (a 20-day CLOSING high yesterday)
  low1     = yesterday's low × n
  dist     = p_signal × n_D / low1 − 1  (p_signal = the 1 s price at the signal, raw; < 0 = below yesterday's low)
SETUP = range5 ≥ R (R = 1.5, 2, 3) and close20. The control = the trips NOT in the setup, in the same distance bins.
JEM 2026-12-03 (past daily_adjusted's end) from Massive's daily bars (no split in the window).

    cd research && python3 scripts/equity/flushfader_prevlow.py > data/equity/flushfader_prevlow.md 2> logs/flushfader_prevlow.log
"""
import json, os, urllib.request
import duckdb, numpy as np, pandas as pd

B = pd.read_parquet('data/equity/buildup/trips_ff_retail.parquet')
Z = pd.read_parquet('data/equity/flushfader_open_z_w5-60.parquet')
T = B.merge(Z, on='key')
con = duckdb.connect('data/trading.db', read_only=True)
con.execute("set memory_limit='4GB'")
con.register('k', T[['symbol']].drop_duplicates())
D = con.execute("""
    with d as (
      select ticker as symbol, date, n, low * n as lo, high * n as hi, close * n as cl,
             min(low * n) over w5 as lo5, max(high * n) over w5 as hi5, count(*) over w5 as rows5,
             lag(low * n) over o as low1, lag(close * n) over o as close1,
             max(close * n) over w20 as max_c20, count(*) over w20 as rows20
      from daily_adjusted where ticker in (select symbol from k)
      window o as (partition by ticker order by date),
             w5 as (partition by ticker order by date rows between 5 preceding and 1 preceding),
             w20 as (partition by ticker order by date rows between 20 preceding and 1 preceding))
    select symbol, cast(date as varchar) as trade_date, n, lo5, hi5, rows5, low1, close1, max_c20, rows20 from d""").df()
T = T.merge(D, on=['symbol', 'trade_date'], how='left')
T = T[(T.rows5 == 5) & (T.rows20 == 20) & T.low1.notna()].copy()
T['range5'] = T.hi5 / T.lo5
T['close20'] = T.close1 >= T.max_c20 - 1e-9
T['dist'] = T.p_sig * T.n / T.low1 - 1
T['rs'] = T.ret_exit * T.multiplier
T['year'] = T.trade_date.str[:4]


def pf(r):
    g, l = r[r > 0].sum(), -r[r < 0].sum()
    return np.inf if l == 0 else g / l


def summ(x):
    return pd.Series(dict(n=len(x), mean=x.ret_exit.mean() * 100, med=x.ret_exit.median() * 100, win=(x.ret_exit > 0).mean() * 100,
                          pf=pf(x.ret_exit), sized_sum=x.rs.sum()))


DB = [-np.inf, -0.5, -0.3, -0.2, -0.1, -0.05, 0, 0.05, 0.1, 0.2, np.inf]
DL = ['< −50%', '−50…−30%', '−30…−20%', '−20…−10%', '−10…−5%', '−5…0%', '0…+5%', '+5…+10%', '+10…+20%', '≥ +20%']
T['db'] = pd.cut(T.dist, DB, labels=DL, right=False)

print('# FlushFader — trips below yesterday\'s low after a climax (5-day range × 20-day closing high yesterday)\n')
print(f'{len(T):,} trips with 20 prior daily rows (of {len(B):,}); book PF {pf(T.ret_exit):.3f}. dist = the signal price vs '
      f'yesterday\'s low (< 0 = below). Share below yesterday\'s low: {(T.dist < 0).mean():.1%}; close20: {T.close20.mean():.1%}; '
      f'range5 quantiles {T.range5.quantile([.5, .9, .99]).round(2).to_dict()}.\n')
print('## The whole book by distance from yesterday\'s low (the CONTROL shape)\n')
print(T.groupby('db', observed=True).apply(summ, include_groups=False).round(3).to_markdown(), '\n')
for R in (1.5, 2, 3):
    S = T[(T.range5 >= R) & T.close20]
    C = T[~((T.range5 >= R) & T.close20)]
    print(f'## SETUP: range5 ≥ {R} and a 20-day closing high yesterday — {len(S):,} trips ({len(S) / len(T):.1%})\n')
    m = S.groupby('db', observed=True).apply(summ, include_groups=False)
    c = C.groupby('db', observed=True).apply(summ, include_groups=False)[['n', 'pf', 'mean']].rename(columns=lambda x: 'ctl_' + x)
    print(m.join(c).round(3).to_markdown(), '\n')
print('## range5 alone (no closing-high condition) — trips below yesterday\'s low only, by range5 × distance\n')
Bl = T[T.dist < 0]
print(Bl.groupby([pd.cut(Bl.range5, [1, 1.5, 2, 3, np.inf]), pd.cut(Bl.dist, [-np.inf, -0.3, -0.1, 0], right=False)], observed=True)
      .apply(summ, include_groups=False).round(3).to_markdown(), '\n')
print('## close20 alone — by distance\n')
print(T[T.close20].groupby('db', observed=True).apply(summ, include_groups=False).round(3).to_markdown(), '\n')
S = T[(T.range5 >= 2) & T.close20]
print('## The setup (range5 ≥ 2, close20) by year: below yesterday\'s low vs above\n')
print(S.groupby(['year', S.dist < 0], observed=True).apply(summ, include_groups=False).round(3).to_markdown(), '\n')
print('## The setup (range5 ≥ 2, close20) below yesterday\'s low × z10\n')
Sb = S[S.dist < 0]
print(Sb.groupby(pd.cut(Sb.z10, [-np.inf, -15, -10, -5, np.inf]), observed=True).apply(summ, include_groups=False).round(3).to_markdown(), '\n')

# JEM 2026-12-03 from Massive's daily bars
k = json.load(open(os.path.expanduser('~/.config/massive/credentials')))['massive_api_key']
u = f'https://api.massive.com/v2/aggs/ticker/JEM/range/1/day/2026-10-20/2026-12-03?adjusted=false&sort=asc&limit=100&apiKey={k}'
J = pd.DataFrame(json.load(urllib.request.urlopen(u, timeout=30))['results'])
J['d'] = pd.to_datetime(J.t, unit='ms').dt.strftime('%Y-%m-%d')
J = J[J.d < '2026-12-03'].reset_index(drop=True)
y = J.iloc[-1]
r5 = J.h.iloc[-5:].max() / J.l.iloc[-5:].min()
c20 = y.c >= J.c.iloc[-20:].max()
import sys
sys.path.insert(0, 'scripts/equity')
from flushfader_open_z import jem_live
JL = jem_live().merge(Z[['key', 'p_sig', 'z10']], on='key')
JL['dist'] = JL.p_sig / y.l - 1
print(f'## JEM 2026-12-03 — yesterday ({y.d}) low {y.l:.2f}, close {y.c:.2f}; range5 {r5:.2f}; 20-day closing high yesterday: {c20}\n')
print(JL[['sig_time', 'p_sig', 'z10', 'dist']].round(3).to_markdown(index=False))
T.to_parquet('data/equity/flushfader_prevlow.parquet', index=False)
