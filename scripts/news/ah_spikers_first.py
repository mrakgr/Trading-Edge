#!/usr/bin/env python3
r"""§49aa — the FIRST session-high setup of the day, held WITHOUT a stop (2026-12-24, user: "what would entering on the first 3m since high setup and holding for the rest of the day
without a stop look like. Would it be better than entering at 4am?"). Per day: the first high that stands 3 min (with the 90 % continuity filter, or without), short at the $5k VWAP
from the high + 3 min (to 14:30); held to the close (the last 1 s VWAP ≤ 16:00) or the 1st up-halt from 11:00 / 15:00 (h). vs the 04:00 short with the same exits. Busted days out.
    cd research && python3 scripts/news/ah_spikers_first.py > data/news/ah_spikers/first.md 2> logs/news_ah_spikers_first.log"""
import os, sys
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
_b6 = list(sys.argv); sys.argv = ['x']
_p = open('scripts/news/ah_spikers_pause.py').read(); exec(_p[:_p.index("def stop_time")])
sys.argv = _b6
def day(args):
    d1, G = args
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    B = con.execute(f"SELECT ticker, bucket, vwap, volume FROM 'data/intraday_1s_slim/{d1}.parquet' WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0 "
                    f"AND bucket >= {PM0} AND bucket < {CLOSE} ORDER BY ticker, bucket", [list(G.ticker)]).df()
    out = []
    for row in G.itertuples():
        b = B[B.ticker == row.ticker]; sec, px, vol = b.bucket.values, b.vwap.values.astype(float), b.volume.values.astype(float)
        if len(sec) < 30: continue
        ups = upmarks(sec, px); close = row.close1; r = dict(ticker=row.ticker, day=row.day, day1=d1, px_0400=row.px_0400)
        def exits(te, e):
            th_ = min([S15] + [u for u in ups if u >= E11 and u > te]); xh = close if th_ >= CLOSE else fill(sec, px, vol, th_, close)
            return 100 * (1 - close / e), 100 * (1 - xh / e)
        k04 = int(np.searchsorted(sec, 14400)); dv = np.cumsum(px * vol)
        if dv[-1] >= 5000: e04 = fill(sec, px, vol, 14400, close); te04 = int(sec[min(int(np.searchsorted(dv, 5000)), len(sec) - 1)]); r['a_c'], r['a_h'] = exits(te04, e04)
        for tag, c in (('c90', 0.9), ('c0', 0.0)):
            for th, hp, ts in setups(sec, px, 3):
                bb = int(np.searchsorted(sec, ts, side='right'))
                if bb - int(np.searchsorted(sec, ts - 180, side='right')) < c * 180: continue
                e = fill(sec, px, vol, ts + 1, close); r[f'{tag}_c'], r[f'{tag}_h'] = exits(ts + 1, e); r[f'{tag}_t'] = ts; r[f'{tag}_vs04'] = e / row.px_0400 - 1
                break
        out.append(r)
    return out
if __name__ == '__main__':
    A = book(); res = []
    with Pool(3) as p:
        for r in p.imap_unordered(day, [(d, g) for d, g in A.groupby('day1')], chunksize=8): res.extend(r)
    R = pd.DataFrame(res)
    Bu = pd.read_parquet('data/news/ah_spikers/busts.parquet'); bad = set(Bu[Bu.n_bust >= 100][['ticker', 'day1']].itertuples(index=False, name=None))
    R = R[[(t, d) not in bad for t, d in zip(R.ticker, R.day1)]]; R.to_parquet('data/news/ah_spikers/first.parquet', index=False)
    def pf(x):
        x = x.dropna(); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
    def cvar(x): x = x.dropna(); q = x.quantile(0.01); return x[x <= q].mean()
    era = np.select([R.day <= '2020-12-31', R.day <= '2023-12-31'], ['2016–20', '2021–23'], '2024–26')
    print(f'# §49aa The first session-high setup, held without a stop, vs the 04:00 short ({len(R):,} days, busted out)\n')
    for tag, lab in (('c90', 'continuity ≥ 90 %'), ('c0', 'no continuity filter')):
        t = R[f'{tag}_t'].dropna()
        print(f'{lab}: a setup on {R[f"{tag}_c"].notna().sum():,} days; the entry median {int(t.median())//3600:02d}:{int(t.median())%3600//60:02d} ET (04:00–05:00 {((t >= 14400) & (t < 18000)).mean():.0%}), '
              f'its price vs the 04:00 entry: median {100 * R[f"{tag}_vs04"].median():+.1f} %\n')
    print('| entry · exit | days | Σ % | mean | PF | w/o top 3 | worst | CVaR 1 % | < −100 % | win | 2016–20 / 2021–23 / 2024–26 |\n|---|---|---|---|---|---|---|---|---|---|---|')
    def line(lab, y):
        y = y.dropna(); e = era[y.index.map(R.index.get_loc)] if False else pd.Series(era, index=R.index)[y.index]
        return (f'| {lab} | {len(y):,} | {y.sum():,.0f} | {y.mean():+.2f} | {pf(y):.2f} | {pf(y.sort_values().iloc[:-3]):.2f} | {y.min():.0f} | {cvar(y):.1f} | {(y < -100).sum()} | {(y > 0).mean():.0%} | '
                + ' / '.join(f'{pf(y[e == q]):.2f}' for q in ('2016–20', '2021–23', '2024–26')) + ' |')
    for ex, xl in (('c', 'the close'), ('h', 'halt 11 + 15:00')):
        print(line(f'04:00 short · {xl} (all days)', R[f'a_{ex}']))
        for tag, lab in (('c90', 'first setup, continuity 90 %'), ('c0', 'first setup, no filter')):
            print(line(f'{lab} · {xl}', R[f'{tag}_{ex}']))
            print(line(f'  04:00 short on the same days · {xl}', R[f'a_{ex}'].where(R[f'{tag}_{ex}'].notna())))
        print('| | | | | | | | | | | |')
