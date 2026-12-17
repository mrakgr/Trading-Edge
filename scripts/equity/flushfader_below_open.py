#!/usr/bin/env python3
r"""S49av (2026-12-17) — a plain % BELOW THE OPEN in place of z10 (user: "Besides z10, I'd like to test a simple absolute %
threshold below the open."). The production book of S49ar follow-up 5 / S49at; dopen = p_signal / D's open − 1 (daily_adjusted's
open on D's own row — knowable from 09:30; ⚠ the daily bar's open, not the listing's cross print — at tens of % the same);
dist_low = p_signal × n_D / (yesterday's low × n) − 1 (S49at). Vetoes alone and with dist_low < −10 %, vs the live z10 rule.
    cd research && python3 scripts/equity/flushfader_below_open.py > data/equity/flushfader_below_open.md 2> logs/flushfader_below_open.log
"""
import duckdb, numpy as np, pandas as pd

def pf(x):
    x = np.asarray(x, float); w = x[x > 0].sum(); l = -x[x < 0].sum()
    return np.inf if l == 0 else w / l

B = pd.read_parquet('data/flushfaderv2/retail_gate_book.parquet')
B = B[B.rshare >= 0.153].reset_index(drop=True); B['key'] = np.arange(len(B))
Z = pd.read_parquet('data/equity/flushfader_open_z_prod.parquet')
T = B.merge(Z[['key', 'p_sig', 'z10']], on='key', how='left')
con = duckdb.connect('data/trading.db', read_only=True); con.execute("set memory_limit='3GB'")
con.register('k', T[['symbol']].drop_duplicates())
D = con.execute("""select ticker as symbol, cast(date as varchar) as trade_date, n, open,
                          lag(low * n) over (partition by ticker order by date) as low1
                   from daily_adjusted where ticker in (select symbol from k)""").df()
T = T.merge(D, on=['symbol', 'trade_date'], how='left')
T['dl'] = T.p_sig * T.n / T.low1 - 1; T['do'] = T.p_sig / T.open - 1
T = T[T.z10.notna() & T.dl.notna() & T.do.notna() & (T.open > 0)].reset_index(drop=True)
T['year'] = T.trade_date.str[:4]
rng = np.random.default_rng(5)
print('# S49av A % below the open in place of z10\n')
print(f'{len(T):,} trips; raw PF {pf(T.r):.3f}, sized {pf(T.sr):.3f}. dopen median {T.do.median():.1%}, p5 {T.do.quantile(.05):.1%}, '
      f'p1 {T.do.quantile(.01):.1%}; corr(dopen, z10) {T[["do", "z10"]].corr().iloc[0, 1]:.2f}.\n')
print('| veto | n | PF flagged | mean | sized PF kept | d_eq | vs random | flagged raw PF by year 2020 … 2026 (n) |')
print('|---|---|---|---|---|---|---|---|')
def row(nm, f):
    x, k = T[f], T[~f]
    null = np.array([pf(T.sr.drop(rng.choice(len(T), f.sum(), replace=False)).values) for _ in range(500)])
    yrs = ' '.join(f'{pf(x[x.year == y].r):.2f}({(x.year == y).sum()})' for y in sorted(T.year.unique()))
    print(f'| {nm} | {f.sum()} | {pf(x.r):.2f} | {x.r.mean() * 1e4:+.0f} bp | {pf(k.sr):.3f} | {-15 * x.sr.sum():+.1f} | {(null < pf(k.sr)).mean():.0%} | {yrs} |')
L = T.dl < -0.10
row('**live: z10 ≤ −15 & LOW > 10 %**', (T.z10 <= -15) & L)
for th in (-0.20, -0.30, -0.40, -0.50, -0.60): row(f'below the open by > {-th:.0%}', T.do < th)
for th in (-0.20, -0.30, -0.40, -0.50, -0.60): row(f'below the open by > {-th:.0%} & LOW > 10 %', (T.do < th) & L)
n = int(((T.z10 <= -15) & L).sum()); q = np.sort(T[L].do.values)[n - 1]
row(f'iso-trip: below the open by ≥ {-q:.1%} & LOW > 10 % (n {n})', (T.do <= q) & L)
