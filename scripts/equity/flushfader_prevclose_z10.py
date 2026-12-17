#!/usr/bin/env python3
r"""S49at (2026-12-17) — the z10 veto with the distance from YESTERDAY'S CLOSE, and both references together (user: "Were we testing
the 10% decline from yesterday's low or close?" → the low (S49ar follow-up 4); "Let's test it vs the close first. We should do both
in combination."). The production book of follow-up 5 (V2-49 + the retail gate; z10 from flushfader_open_z_prod.parquet):
  dist_low   = p_signal × n_D / (yesterday's low × n) − 1     (follow-up 4)
  dist_close = p_signal × n_D / (yesterday's close × n) − 1
Per veto: n, the flagged trips' raw PF / mean, the sized PF kept, d_eq (% of equity the veto gains: −15 × Σ sr of the flagged),
the random-removal null (the kept sized PF vs 1,000 random removals of the same n), the flagged raw PF by year.
    cd research && python3 scripts/equity/flushfader_prevclose_z10.py > data/equity/flushfader_prevclose_z10.md 2> logs/flushfader_prevclose_z10.log
"""
import duckdb, numpy as np, pandas as pd

def pf(x):
    x = np.asarray(x, float); w = x[x > 0].sum(); l = -x[x < 0].sum()
    return np.inf if l == 0 else w / l

B = pd.read_parquet('data/flushfaderv2/retail_gate_book.parquet')
B = B[B.rshare >= 0.153].reset_index(drop=True); B['key'] = np.arange(len(B))
Z = pd.read_parquet('data/equity/flushfader_open_z_prod.parquet')
T = B.merge(Z[['key', 'p_sig', 'z10']], on='key', how='left')
con = duckdb.connect('data/trading.db', read_only=True); con.execute("set memory_limit='4GB'")
con.register('k', T[['symbol']].drop_duplicates())
D = con.execute("""select ticker as symbol, cast(date as varchar) as trade_date, n,
                          lag(low * n) over (partition by ticker order by date) as low1,
                          lag(close * n) over (partition by ticker order by date) as close1
                   from daily_adjusted where ticker in (select symbol from k)""").df()
T = T.merge(D, on=['symbol', 'trade_date'], how='left')
T['dl'] = T.p_sig * T.n / T.low1 - 1; T['dc'] = T.p_sig * T.n / T.close1 - 1
T = T[T.z10.notna() & T.dl.notna() & T.dc.notna()].reset_index(drop=True)
T['year'] = T.trade_date.str[:4]
rng = np.random.default_rng(11)
base_spf, base_eq = pf(T.sr), 15 * T.sr.sum()
print('# S49at The z10 veto: yesterday\'s LOW vs yesterday\'s CLOSE, and both\n')
print(f'{len(T):,} trips (the production book with z10 and both distances); raw PF {pf(T.r):.3f}, sized {base_spf:.3f}, eq {base_eq:,.0f} %. '
      f'dist_close ≤ dist_low always (close ≥ low); median dist_close − dist_low {np.median(T.dc - T.dl) * 100:.1f} pp.\n')
print('| veto | n | PF flagged | mean flagged | sized PF kept | d_eq | vs random | flagged raw PF by year 2020 … 2026 (n) |')
print('|---|---|---|---|---|---|---|---|')
def row(nm, f):
    x, k = T[f], T[~f]
    null = np.array([pf(T.sr.drop(rng.choice(len(T), f.sum(), replace=False)).values) for _ in range(1000)])
    yrs = ' '.join(f'{pf(x[x.year == y].r):.2f}({(x.year == y).sum()})' for y in sorted(T.year.unique()))
    print(f'| {nm} | {f.sum()} | {pf(x.r):.2f} | {x.r.mean() * 1e4:+.0f} bp | {pf(k.sr):.3f} | {-15 * x.sr.sum():+.1f} | {(null < pf(k.sr)).mean():.0%} | {yrs} |')
z = T.z10 <= -15
row('z10 ≤ −15 alone', z)
for th in (-0.10, -0.20, -0.30): row(f'z10 ≤ −15 & below yesterday\'s LOW by > {-th:.0%}', z & (T.dl < th))
for th in (-0.10, -0.20, -0.30, -0.40): row(f'z10 ≤ −15 & below yesterday\'s CLOSE by > {-th:.0%}', z & (T.dc < th))
for tl, tc in ((-0.10, -0.20), (-0.10, -0.30), (-0.10, -0.40), (-0.20, -0.30)):
    row(f'z10 ≤ −15 & LOW > {-tl:.0%} & CLOSE > {-tc:.0%}', z & (T.dl < tl) & (T.dc < tc))
print('\nISO-TRIP at the low rule\'s n (z10 ≤ −15 & LOW > 10 %): the close alone tightened to the same count\n')
n = int((z & (T.dl < -0.10)).sum())
q = np.sort(T[z].dc.values)[n - 1]
row(f'z10 ≤ −15 & CLOSE ≤ {q:.1%} (iso-trip, n {n})', z & (T.dc <= q))
