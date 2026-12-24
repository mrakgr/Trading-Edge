#!/usr/bin/env python3
r"""§49q — the session-high short (§49n: k 3 · continuity 90 % · stop min(high +10 %, entry +15 %) · ≤ 2 re-entries · halt 11 + 15:00) SWITCHED to SpikeFader's entries
at the day's first SpikeFader SPEC signal (2026-12-24; §49p: the SpikeFader days are where the session-high short loses, PF 0.46). Causal: until the first SPEC signal
the session-high setups trade; a leg open at the switch runs to its own exit; after it, only SPEC signals enter (the same stop and exits), the next one after the last
exit; ≤ 2 re-entries in all. Days without a SPEC signal: §49n unchanged.
    cd research && python3 scripts/news/ah_spikers_sfmix.py > data/news/ah_spikers/sfmix.md 2> logs/news_ah_spikers_sfmix.log"""
import os, sys
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
_a3 = list(sys.argv); sys.argv = ['x']
_h = open('scripts/news/ah_spikers_hi.py').read(); exec(_h[:_h.rindex("if len(sys.argv) > 1 and sys.argv[1] == 'build':\n    t0")])   # setups, fill, upmarks, book …
sys.argv = _a3
T = pd.read_parquet('data/news/ah_spikers/spikefader_reference_trips_ah.parquet')
def leg(sec, px, vol, close, ups, te, hp, e=None):
    e = fill(sec, px, vol, te, close) if e is None else e; k0 = int(np.searchsorted(sec, te))
    hit = np.nonzero(px[k0:] >= min(hp * 1.10, e * 1.15))[0]; ts = int(sec[k0 + hit[0]]) + 1 if len(hit) else 10 ** 9
    tend = min([S15] + [u for u in ups if u >= E11 and u > te])
    if ts < tend: return 100 * (1 - fill(sec, px, vol, ts, close) / e), ts, True
    x = close if tend >= CLOSE else fill(sec, px, vol, tend, close); return 100 * (1 - x / e), tend, False
def day(args):
    d1, G = args
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    B = con.execute(f"SELECT ticker, bucket, vwap, volume FROM 'data/intraday_1s_slim/{d1}.parquet' WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0 "
                    f"AND bucket >= {PM0} AND bucket < {CLOSE} ORDER BY ticker, bucket", [list(G.ticker)]).df()
    out = []
    for row in G.itertuples():
        b = B[B.ticker == row.ticker]; sec, px, vol = b.bucket.values, b.vwap.values.astype(float), b.volume.values.astype(float)
        if not len(sec): continue
        close = row.close1; ups = upmarks(sec, px)
        S = T[(T.symbol == row.ticker) & (T.trade_date == d1)].sort_values('signal_sec')
        tsf = int(S.signal_sec.iloc[0]) if len(S) else 10 ** 9
        legs = []; tfree = 14400; done = False; pre = 0.0; post = 0.0
        for th, hp, ts in setups(sec, px, 3):                     # the session-high setups, until the switch
            if ts >= tsf or done: break
            if ts < tfree: continue
            bb = int(np.searchsorted(sec, ts, side='right'))
            if bb - int(np.searchsorted(sec, ts - 180, side='right')) < 162: continue
            y, tx, stopped = leg(sec, px, vol, close, ups, ts + 1, hp); legs.append(y); pre += y; tfree = tx
            if not stopped or len(legs) > 2: done = True
        if not done:
            for r in S.itertuples():                              # SpikeFader's entries after the switch
                if r.signal_sec < tfree or r.entry_sec >= 55800: continue
                y, tx, stopped = leg(sec, px, vol, close, ups, int(r.entry_sec), r.signal_vwap); legs.append(y); post += y; tfree = tx
                if not stopped or len(legs) > 2: break
        out.append(dict(ticker=row.ticker, day=row.day, y=sum(legs) if legs else np.nan, n=len(legs), pre=pre, post=post, sf=len(S) > 0, worst_leg=min(legs) if legs else np.nan))
    return out
if __name__ == '__main__':
    A = book(); res = []
    with Pool(3) as p:
        for r in p.imap_unordered(day, [(d, g) for d, g in A.groupby('day1')], chunksize=8): res.extend(r)
    R = pd.DataFrame(res).merge(pd.read_parquet('data/news/ah_spikers/hi2.parquet')[['ticker', 'day', 'q15_dx_r2']], on=['ticker', 'day'])
    def pf(x):
        x = x.dropna(); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
    def cvar(x): x = x.dropna(); q = x.quantile(0.01); return x[x <= q].mean()
    ERA = [('2016–20', R.day <= '2020-12-31'), ('2021–23', (R.day > '2020-12-31') & (R.day <= '2023-12-31')), ('2024–26', R.day > '2023-12-31')]
    def line(lab, y):
        y = y.dropna(); return f'| {lab} | {len(y):,} | {y.sum():,.0f} | {pf(y):.2f} | {y.min():.0f} | {cvar(y):.1f} | {(y < -100).sum()} | ' + ' / '.join(f'{pf(y[m.loc[y.index]]):.2f}' for _, m in ERA) + ' |'
    print(f'# §49q The session-high short switched to SpikeFader\'s entries at the first SPEC signal ({len(R):,} days)\n')
    print('| book | days traded | Σ % | PF | worst day | CVaR 1 % | < −100 % | 2016–20 / 2021–23 / 2024–26 |\n|---|---|---|---|---|---|---|---|')
    print(line('§49n alone (k 3 · c 90 · capped · 2)', R.q15_dx_r2)); print(line('§49n → SpikeFader at its first signal', R.y))
    print(line('  … the SpikeFader days only: §49n alone', R.q15_dx_r2[R.sf])); print(line('  … the SpikeFader days only: switched', R.y[R.sf]))
    S2 = R[R.sf]
    print(f'\nOn the {S2.sf.sum()} SpikeFader days: the session-high legs BEFORE the first signal Σ {S2.pre.sum():,.0f} %, SpikeFader\'s legs after Σ {S2.post.sum():,.0f} % '
          f'(§49n alone there: {S2.q15_dx_r2.sum():,.0f} %). Worst leg overall {R.worst_leg.min():.0f} %.')
