#!/usr/bin/env python3
r"""§49u (2) — the stop AT the high (2026-12-24, user: "What about `high ∧ entry + 5 % · 8`. What if we increased the retries even further to something like 10 or 12?").
§49u's runner: the stop = min(the high × (1 + a), the entry × 1.05), a = 0 / +5 %; re-entries 8 / 10 / 12 / 15.
    cd research && python3 scripts/news/ah_spikers_tight2.py > data/news/ah_spikers/tight2.md 2> logs/news_ah_spikers_tight2.log"""
import os, sys
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
_a8 = list(sys.argv); sys.argv = ['x']
_t = open('scripts/news/ah_spikers_tight.py').read(); exec(_t[:_t.index("def day(args):")])
sys.argv = _a8
VAR = [(a, 0.05, m) for a in (0.0, 0.05) for m in (8, 10, 12, 15)]
def day(args):
    d1, G = args
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    B = con.execute(f"SELECT ticker, bucket, vwap, volume FROM 'data/intraday_1s_slim/{d1}.parquet' WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0 "
                    f"AND bucket >= {PM0} AND bucket < {CLOSE} ORDER BY ticker, bucket", [list(G.ticker)]).df()
    out = []
    for row in G.itertuples():
        b = B[B.ticker == row.ticker]; sec, px, vol = b.bucket.values, b.vwap.values.astype(float), b.volume.values.astype(float)
        if len(sec) < 30: continue
        ups = upmarks(sec, px); SU = setups(sec, px, 3); r = dict(ticker=row.ticker, day=row.day)
        for a, q, m in VAR:
            k = f'a{a*100:g}_r{m}'; r[k], r[k + '_n'], r[k + '_leg'] = run(sec, px, vol, row.close1, ups, SU, a, q, m)
        out.append(r)
    return out
if __name__ == '__main__':
    A = book(); res = []
    with Pool(3) as p:
        for r in p.imap_unordered(day, [(d, g) for d, g in A.groupby('day1')], chunksize=8): res.extend(r)
    R = pd.DataFrame(res).merge(A[['ticker', 'day', 'px_0400']], on=['ticker', 'day']); R.to_parquet('data/news/ah_spikers/tight2.parquet', index=False)
    bad = ((R.ticker == 'POM') & (R.day == '2026-11-25')) | ((R.ticker == 'BIYA') & (R.day == '2026-10-06'))
    def pf(x):
        x = x.dropna(); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
    def cvar(x): x = x.dropna(); q = x.quantile(0.01); return x[x <= q].mean()
    era = np.select([R.day <= '2020-12-31', R.day <= '2023-12-31'], ['2016–20', '2021–23'], '2024–26')
    print(f'# §49u (2) The stop at the high, more re-entries (without POM / BIYA, the busted days)\n')
    print('| stop · re-entries | set | legs (per day) | Σ % | PF | worst day | worst leg | CVaR 1 % | win days | net PF 0.3 / 1 % a leg | 2016–20 / 2021–23 / 2024–26 |\n|---|---|---|---|---|---|---|---|---|---|---|')
    for a, q, m in VAR:
        k = f'a{a*100:g}_r{m}'
        for sl, msk in (('all ≥ +50 % spikes', R[k].notna() & ~bad), ('≥ $1 at 04:00', R[k].notna() & ~bad & (R.px_0400 >= 1))):
            y = R.loc[msk, k]; n = R.loc[msk, k + '_n']
            print(f'| {"high" if a == 0 else f"high +{a*100:g} %"} ∧ entry +5 % · {m} | {sl} | {n.sum():,} ({n.mean():.2f}) | {y.sum():,.0f} | {pf(y):.2f} | {y.min():.0f} | {R.loc[msk, k + "_leg"].min():.0f} | '
                  f'{cvar(y):.1f} | {(y > 0).mean():.0%} | {pf(y - 0.3 * n):.2f} / {pf(y - n):.2f} | ' + ' / '.join(f'{pf(y[era[msk.values] == e]):.2f}' for e in ('2016–20', '2021–23', '2024–26')) + ' |')
