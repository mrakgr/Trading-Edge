#!/usr/bin/env python3
r"""§49t — the session-high short's ENTRY TIMING (2026-12-24, user: "how about this - we wait 2m after the session high and only short when stock makes a new 3m low?
We should also test straight entries 1m, 1.5m, 2m and 2.5m after the last session high"). §49n otherwise: stop min(high +10 %, entry +15 %) · ≤ 2 re-entries · the 1st
up-halt from 11:00 or 15:00 · entries to 14:30.
  STRAIGHT k   the high stands k min (k = 1 / 1.5 / 2 / 2.5 / 3) → short at the $5k VWAP from the high + k min; continuity = ≥ 90 % of the past k minutes' seconds printed
  BREAK        the high stands 2 min → armed until a new session high; short at the first 1 s VWAP strictly under the min of the 1 s VWAPs of the past 180 s (a new 3-minute
               low), the $5k VWAP from the next second; continuity (optional) = ≥ 90 % of the past 3 minutes at the trigger
    cd research && python3 scripts/news/ah_spikers_k.py > data/news/ah_spikers/k.md 2> logs/news_ah_spikers_k.log"""
import os, sys
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
_a6 = list(sys.argv); sys.argv = ['x']
_h = open('scripts/news/ah_spikers_hi.py').read(); exec(_h[:_h.rindex("if len(sys.argv) > 1 and sys.argv[1] == 'build':\n    t0")])
sys.argv = _a6
def highs(sec, px):
    rm = np.maximum.accumulate(px); prev = np.concatenate([[-np.inf], rm[:-1]]); nh = np.nonzero(px > prev)[0]
    th = sec[nh]; return th, px[nh], np.concatenate([th[1:], [10 ** 9]])
def run(sec, px, vol, close, ups, sig):
    """sig: (high, signal second, continuity window s) in time order → the day's legs (stop, ≤ 2 re-entries, exits as §49n)"""
    tfree = 14400; legs = []
    for hp, ts, cw in sig:
        if ts < tfree or ts > LAST_IN: continue
        if cw:
            bb = int(np.searchsorted(sec, ts, side='right'))
            if bb - int(np.searchsorted(sec, ts - cw, side='right')) < 0.9 * cw: continue
        te = ts + 1; e = fill(sec, px, vol, te, close); k0 = int(np.searchsorted(sec, te))
        hit = np.nonzero(px[k0:] >= min(hp * 1.10, e * 1.15))[0]; tst = int(sec[k0 + hit[0]]) + 1 if len(hit) else 10 ** 9
        tend = min([S15] + [u for u in ups if u >= E11 and u > te])
        if tst < tend: legs.append(100 * (1 - fill(sec, px, vol, tst, close) / e)); tfree = tst
        else: legs.append(100 * (1 - (close if tend >= CLOSE else fill(sec, px, vol, tend, close)) / e)); break
        if len(legs) > 2: break
    return (sum(legs), len(legs)) if legs else (np.nan, 0)
def day(args):
    d1, G = args
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    B = con.execute(f"SELECT ticker, bucket, vwap, volume FROM 'data/intraday_1s_slim/{d1}.parquet' WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0 "
                    f"AND bucket >= {PM0} AND bucket < {CLOSE} ORDER BY ticker, bucket", [list(G.ticker)]).df()
    out = []
    for row in G.itertuples():
        b = B[B.ticker == row.ticker]; sec, px, vol = b.bucket.values, b.vwap.values.astype(float), b.volume.values.astype(float)
        if len(sec) < 30: continue
        close = row.close1; ups = upmarks(sec, px); th, hv, nxt = highs(sec, px); r = dict(ticker=row.ticker, day=row.day)
        for k in (1.0, 1.5, 2.0, 2.5, 3.0):
            w = int(60 * k); sig = [(hv[i], int(th[i]) + w, w) for i in range(len(th)) if nxt[i] - th[i] > w]
            r[f's{k}'], r[f's{k}_n'] = run(sec, px, vol, close, ups, sig)
        lo3 = pd.Series(px, index=pd.to_timedelta(sec, unit='s')).rolling('180s', closed='left').min().values   # the past 180 s min, this bar excluded
        brk = []
        for i in range(len(th)):
            if nxt[i] - th[i] <= 120: continue
            a, z = int(np.searchsorted(sec, th[i] + 120, side='right')), int(np.searchsorted(sec, nxt[i]))
            j = np.nonzero(px[a:z] < lo3[a:z])[0]
            if len(j): brk.append((hv[i], int(sec[a + j[0]]), 0))
        for cw in (0, 180):
            r[f'b{cw}'], r[f'b{cw}_n'] = run(sec, px, vol, close, ups, [(h, t, cw) for h, t, _ in brk])
        out.append(r)
    return out
if __name__ == '__main__':
    A = book(); res = []
    with Pool(3) as p:
        for r in p.imap_unordered(day, [(d, g) for d, g in A.groupby('day1')], chunksize=8): res.extend(r)
    R = pd.DataFrame(res); R.to_parquet('data/news/ah_spikers/k.parquet', index=False)
    def pf(x):
        x = x.dropna(); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
    def cvar(x): x = x.dropna(); q = x.quantile(0.01); return x[x <= q].mean()
    ERA = [('2016–20', R.day <= '2020-12-31'), ('2021–23', (R.day > '2020-12-31') & (R.day <= '2023-12-31')), ('2024–26', R.day > '2023-12-31')]
    print(f'# §49t Entry timing for the session-high short ({len(R):,} days)\n')
    print('| entry | days | legs | Σ % | PF | w/o top 3 | worst day | CVaR 1 % | < −100 % | 2016–20 / 2021–23 / 2024–26 |\n|---|---|---|---|---|---|---|---|---|---|')
    for lab, k in [(f'straight {kk:g} min after the high (continuity 90 % over the {kk:g} min)', f's{kk}') for kk in (1.0, 1.5, 2.0, 2.5, 3.0)] + \
                  [('2 min, then a new 3-minute low (no continuity)', 'b0'), ('2 min, then a new 3-minute low (continuity 90 % over 3 min)', 'b180')]:
        y = R[k].dropna(); n = R[k + '_n'][y.index]
        print(f'| {lab} | {len(y):,} | {n.sum():,} | {y.sum():,.0f} | {pf(y):.2f} | {pf(y.sort_values().iloc[:-3]):.2f} | {y.min():.0f} | {cvar(y):.1f} | {(y < -100).sum()} | '
              + ' / '.join(f'{pf(y[m.loc[y.index]]):.2f}' for _, m in ERA) + ' |')
