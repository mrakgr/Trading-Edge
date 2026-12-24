#!/usr/bin/env python3
r"""§49s — SpikeFader's persistence features ANCHORED at each session high (2026-12-24, user: "anchor their end to the last session high and see if shorting after
persistent uptrends for example works better than any random high like we're doing now"). For every §49n setup (a session high H that stood 3 min), the features with
their window ENDING at H's bar, on present 1 s bars from 04:00 (an approximation of SpikeFader's engine counters):
  kN      new N-bar highs (a 1 s VWAP over the prior N bars' max) since the last new N-bar low (under the prior N bars' min), N = 300 / 600 / 180
  sl1200 / sl300   the OLS slope of ln vwap per present bar over the last 1200 / 300 bars (SpikeFader's 30 bp/min = 5e-5 per bar)
The §49n system (continuity 90 % · stop min(high +10 %, entry +15 %) · ≤ 2 re-entries · halt 11 + 15:00), and the same taking ONLY setups that meet a condition.
    cd research && python3 scripts/news/ah_spikers_persist3.py > data/news/ah_spikers/persist3.md 2> logs/news_ah_spikers_persist3.log"""
import os, sys
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
_a5 = list(sys.argv); sys.argv = ['x']
_h = open('scripts/news/ah_spikers_hi.py').read(); exec(_h[:_h.rindex("if len(sys.argv) > 1 and sys.argv[1] == 'build':\n    t0")])
sys.argv = _a5
def feats(px):
    s = pd.Series(px); out = {}
    for N in (180, 300, 600):
        hi = (s > s.rolling(N, min_periods=N).max().shift(1)).values; lo = (s < s.rolling(N, min_periods=N).min().shift(1)).values
        grp = np.cumsum(lo); out[f'k{N}'] = pd.Series(hi.astype(int)).groupby(grp).cumsum().values
    x = pd.Series(np.arange(len(px), dtype=float)); y = pd.Series(np.log(px))
    for N in (300, 1200): out[f'sl{N}'] = (y.rolling(N).cov(x) / x.rolling(N).var()).values
    return out
CONDS = {'all (§49n)': lambda f: True, 'k300 ≥ 40': lambda f: f['k300'] >= 40, 'k600 ≥ 90': lambda f: f['k600'] >= 90, 'k180 ≥ 15': lambda f: f['k180'] >= 15,
         'k300 ≥ 40 · k600 ≥ 90 · k180 ≥ 15': lambda f: f['k300'] >= 40 and f['k600'] >= 90 and f['k180'] >= 15,
         'k300 ≥ 20': lambda f: f['k300'] >= 20, 'k300 < 20': lambda f: f['k300'] < 20,
         'sl1200 ≥ 5e-5 (30 bp/min)': lambda f: f['sl1200'] >= 5e-5, 'sl1200 < 5e-5': lambda f: not (f['sl1200'] >= 5e-5),
         'sl300 ≥ 0 · sl1200 ≥ 5e-5': lambda f: f['sl300'] >= 0 and f['sl1200'] >= 5e-5,
         'k600 < 20 or ≥ 90 (skip the middle)': lambda f: f['k600'] < 20 or f['k600'] >= 90, 'k600 20–90 (the middle only)': lambda f: 20 <= f['k600'] < 90}
def day(args):
    d1, G = args
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    B = con.execute(f"SELECT ticker, bucket, vwap, volume FROM 'data/intraday_1s_slim/{d1}.parquet' WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0 "
                    f"AND bucket >= {PM0} AND bucket < {CLOSE} ORDER BY ticker, bucket", [list(G.ticker)]).df()
    out = []
    for row in G.itertuples():
        b = B[B.ticker == row.ticker]; sec, px, vol = b.bucket.values, b.vwap.values.astype(float), b.volume.values.astype(float)
        if len(sec) < 30: continue
        close = row.close1; ups = upmarks(sec, px); F = feats(px); SU = setups(sec, px, 3)
        for cname, cond in CONDS.items():
            tfree = 14400; legs = []
            for th, hp, ts in SU:
                if ts < tfree: continue
                bb = int(np.searchsorted(sec, ts, side='right'))
                if bb - int(np.searchsorted(sec, ts - 180, side='right')) < 162: continue
                ih = int(np.searchsorted(sec, th)); f = {k: v[ih] for k, v in F.items()}
                if not cond(f): continue
                te = ts + 1; e = fill(sec, px, vol, te, close); k0 = int(np.searchsorted(sec, te))
                hit = np.nonzero(px[k0:] >= min(hp * 1.10, e * 1.15))[0]; tst = int(sec[k0 + hit[0]]) + 1 if len(hit) else 10 ** 9
                tend = min([S15] + [u for u in ups if u >= E11 and u > te])
                if tst < tend: x, tx, stopped = fill(sec, px, vol, tst, close), tst, True
                else: x, tx, stopped = (close if tend >= CLOSE else fill(sec, px, vol, tend, close)), tend, False
                legs.append(dict(cond=cname, ticker=row.ticker, day=row.day, leg=len(legs) + 1, th=th, y=100 * (1 - x / e), **f)); tfree = tx
                if not stopped or len(legs) > 2: break
            out.extend(legs)
    return out
if __name__ == '__main__':
    A = book(); res = []
    with Pool(3) as p:
        for r in p.imap_unordered(day, [(d, g) for d, g in A.groupby('day1')], chunksize=8): res.extend(r)
    L = pd.DataFrame(res); L.to_parquet('data/news/ah_spikers/persist3_legs.parquet', index=False)
    def pf(x):
        x = x.dropna(); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
    def cvar(x): x = x.dropna(); q = x.quantile(0.01); return x[x <= q].mean()
    era = lambda d: np.select([d <= '2020-12-31', d <= '2023-12-31'], ['2016–20', '2021–23'], '2024–26')
    print('# §49s SpikeFader\'s persistence features anchored at each session high\n')
    B0 = L[L.cond == 'all (§49n)'].copy(); B0['era'] = era(B0.day)
    print(f'§49n reproduced: {len(B0):,} legs, Σ {B0.y.sum():,.0f}. The features at the high (median · p75 · p90): ' + '; '.join(
          f'{k} {B0[k].median():.3g} · {B0[k].quantile(.75):.3g} · {B0[k].quantile(.9):.3g}' for k in ('k300', 'k600', 'k180', 'sl1200', 'sl300')) + '\n')
    print('## §49n\'s legs split by the feature at their high (mean % · PF · legs; PF by era)\n')
    print('| feature | bin | legs | mean | PF | 2016–20 / 2021–23 / 2024–26 |\n|---|---|---|---|---|---|')
    for k, bins in (('k300', [-1, 0, 10, 20, 40, 1e9]), ('k600', [-1, 0, 20, 45, 90, 1e9]), ('k180', [-1, 0, 5, 15, 1e9]), ('sl1200', [-1, 0, 2e-5, 5e-5, 1e-4, 1]), ('sl300', [-1, 0, 1e-4, 3e-4, 1])):
        c = pd.cut(B0[k], bins, right=False)
        for b, g in B0.groupby(c, observed=True):
            print(f'| {k} | {b} | {len(g):,} | {g.y.mean():+.2f} % | {pf(g.y):.2f} | ' + ' / '.join(f'{pf(g.y[g.era == e]):.2f}' for e in ('2016–20', '2021–23', '2024–26')) + ' |')
    print('\n## The system taking ONLY the setups that meet the condition (a day = the sum of its legs)\n')
    print('| entry condition at the high | days | legs | Σ % | PF | worst day | CVaR 1 % | 2016–20 / 2021–23 / 2024–26 |\n|---|---|---|---|---|---|---|---|')
    for c, g in L.groupby('cond', sort=False):
        D = g.groupby(['ticker', 'day']).y.sum(); e = pd.Series(era(D.index.get_level_values('day')), index=D.index)
        print(f'| {c} | {len(D):,} | {len(g):,} | {D.sum():,.0f} | {pf(D):.2f} | {D.min():.0f} | {cvar(D):.1f} | ' + ' / '.join(f'{pf(D[e == k]):.2f}' for k in ('2016–20', '2021–23', '2024–26')) + ' |')
