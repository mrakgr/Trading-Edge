#!/usr/bin/env python3
r"""§49u — TIGHTER STOPS with MORE RE-ENTRIES on the session-high short (2026-12-24, user: "we'll keep the 3m wait, but let's try testing even tighter stops with more
retries"). §49n: k 3 · continuity 90 % · the 1st up-halt from 11:00 or 15:00 · entries to 14:30; the stop = min(the high × (1 + a), the entry × (1 + q)),
a = +5 / +10 %, q = +5 / 7.5 / 10 / 15 %; re-entries 2 / 3 / 5 / 8. Gross, plus a rough net at −0.3 % a leg (commission + spread beyond the $5k fill; an assumption).
    cd research && python3 scripts/news/ah_spikers_tight.py > data/news/ah_spikers/tight.md 2> logs/news_ah_spikers_tight.log"""
import os, sys
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
_a7 = list(sys.argv); sys.argv = ['x']
_h = open('scripts/news/ah_spikers_hi.py').read(); exec(_h[:_h.rindex("if len(sys.argv) > 1 and sys.argv[1] == 'build':\n    t0")])
sys.argv = _a7
AS, QS, RS = (0.05, 0.10), (0.05, 0.075, 0.10, 0.15), (2, 3, 5, 8)
def run(sec, px, vol, close, ups, SU, a, q, maxre):
    tfree = 14400; legs = []
    for th, hp, ts in SU:
        if ts < tfree: continue
        bb = int(np.searchsorted(sec, ts, side='right'))
        if bb - int(np.searchsorted(sec, ts - 180, side='right')) < 162: continue
        te = ts + 1; e = fill(sec, px, vol, te, close); k0 = int(np.searchsorted(sec, te))
        hit = np.nonzero(px[k0:] >= min(hp * (1 + a), e * (1 + q)))[0]; tst = int(sec[k0 + hit[0]]) + 1 if len(hit) else 10 ** 9
        tend = min([S15] + [u for u in ups if u >= E11 and u > te])
        if tst < tend: legs.append(100 * (1 - fill(sec, px, vol, tst, close) / e)); tfree = tst
        else: legs.append(100 * (1 - (close if tend >= CLOSE else fill(sec, px, vol, tend, close)) / e)); break
        if len(legs) > maxre: break
    return (sum(legs), len(legs), min(legs)) if legs else (np.nan, 0, np.nan)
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
        for a in AS:
            for q in QS:
                if q > a + 0.10: continue
                for m in RS:
                    k = f'a{int(a*100)}_q{q*100:g}_r{m}'; r[k], r[k + '_n'], r[k + '_leg'] = run(sec, px, vol, row.close1, ups, SU, a, q, m)
        r['ref'], r['ref_n'], r['ref_leg'] = run(sec, px, vol, row.close1, ups, SU, 0.10, 0.15, 2)
        out.append(r)
    return out
if __name__ == '__main__':
    A = book(); res = []
    with Pool(3) as p:
        for r in p.imap_unordered(day, [(d, g) for d, g in A.groupby('day1')], chunksize=8): res.extend(r)
    R = pd.DataFrame(res); R.to_parquet('data/news/ah_spikers/tight.parquet', index=False)
    def pf(x):
        x = x.dropna(); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
    def cvar(x): x = x.dropna(); q = x.quantile(0.01); return x[x <= q].mean()
    ERA = [('2016–20', R.day <= '2020-12-31'), ('2021–23', (R.day > '2020-12-31') & (R.day <= '2023-12-31')), ('2024–26', R.day > '2023-12-31')]
    print(f'# §49u Tighter stops with more re-entries ({len(R):,} days; k 3 · continuity 90 % · halt 11 + 15:00)\n')
    print('days · legs · Σ % gross · PF · worst day · worst leg · CVaR 1 % · net at −0.3 % a leg: Σ · PF · PF by era (gross)\n')
    print('| stop (high + a ∧ entry + q) · re-entries | days | legs | Σ % | PF | worst day | worst leg | CVaR 1 % | net Σ · PF | 2016–20 / 2021–23 / 2024–26 |\n|---|---|---|---|---|---|---|---|---|---|')
    def line(lab, k):
        y = R[k].dropna(); n = R[k + '_n'][y.index]; yn = y - 0.3 * n
        return (f'| {lab} | {len(y):,} | {n.sum():,} | {y.sum():,.0f} | {pf(y):.2f} | {y.min():.0f} | {R[k + "_leg"].min():.0f} | {cvar(y):.1f} | {yn.sum():,.0f} · {pf(yn):.2f} | '
                + ' / '.join(f'{pf(y[m.loc[y.index]]):.2f}' for _, m in ERA) + ' |')
    print(line('⭐ §49n: high +10 % ∧ entry +15 % · 2', 'ref'))
    for a in AS:
        for q in QS:
            if q > a + 0.10: continue
            for m in RS: print(line(f'high +{a*100:g} % ∧ entry +{q*100:g} % · {m}', f'a{int(a*100)}_q{q*100:g}_r{m}'))
            print('| | | | | | | | | | |')
