#!/usr/bin/env python3
r"""§49w — PAUSE the stop on a blast-through (2026-12-24, user: "test whether just pausing the stop for a few minutes if the trade blasts through our entry by some
threshold would also be a viable approach"; the busted spikes — POM, BIYA, AMC — reversed within a minute or two). The system: §49v's choice (k 3 · continuity 90 % · the stop
= the entry × exp(3 sd) capped at the entry + 20 % · ≤ 8 re-entries · the 1st up-halt from 11:00 or 15:00). The pause: when the stop first triggers on a 1 s VWAP ≥ the entry ×
(1 + J), the cover waits P minutes; at the pause's end, if the last 1 s VWAP is still ≥ the stop it covers (the $5k VWAP from then), else the leg goes on and the stop watches
again (one pause a leg). J = +30 / 50 / 75 %, P = 1 / 2 / 3 / 5 min. With the busted days IN (what the pause is for) and OUT (its cost on real moves).
    cd research && python3 scripts/news/ah_spikers_pause.py > data/news/ah_spikers/pause.md 2> logs/news_ah_spikers_pause.log"""
import os, sys
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
_b2 = list(sys.argv); sys.argv = ['x']
_h = open('scripts/news/ah_spikers_hi.py').read(); exec(_h[:_h.rindex("if len(sys.argv) > 1 and sys.argv[1] == 'build':\n    t0")])
sys.argv = _b2
VAR = [(None, None)] + [(J, P) for J in (0.30, 0.50, 0.75) for P in (1, 2, 3, 5)]
def stop_time(sec, px, k0, lvl, e, J, P, tend):
    """the cover second (the fill starts there) or None if no stop before tend"""
    i = k0; paused = False
    while True:
        hit = np.nonzero(px[i:] >= lvl)[0]
        if not len(hit): return None
        j = i + hit[0]; t = int(sec[j])
        if t >= tend: return None
        if J is None or paused or px[j] < e * (1 + J): return t + 1
        paused = True; tp = t + 60 * P
        if tp >= tend: return None                             # the pause runs past the exit: the leg ends at its exit
        b = int(np.searchsorted(sec, tp, side='right')) - 1
        if px[b] >= lvl: return tp                              # still above the stop: cover from the pause's end
        i = b + 1
def run(sec, px, vol, close, ups, SU, J, P):
    tfree = 14400; legs = []
    for th, hp, ts in SU:
        if ts < tfree: continue
        a = int(np.searchsorted(sec, ts - 180, side='right')); bb = int(np.searchsorted(sec, ts, side='right'))
        if bb - a < 162: continue
        lv, w = np.log(px[a:bb]), vol[a:bb]; mu = np.average(lv, weights=w); sd = np.sqrt(np.average((lv - mu) ** 2, weights=w))
        te = ts + 1; e = fill(sec, px, vol, te, close); k0 = int(np.searchsorted(sec, te)); lvl = e * (1 + min(np.exp(3 * sd) - 1, 0.20))
        tend = min([S15] + [u for u in ups if u >= E11 and u > te])
        tst = stop_time(sec, px, k0, lvl, e, J, P, tend)
        if tst is not None: legs.append(100 * (1 - fill(sec, px, vol, tst, close) / e)); tfree = tst
        else: legs.append(100 * (1 - (close if tend >= CLOSE else fill(sec, px, vol, tend, close)) / e)); break
        if len(legs) > 8: break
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
        ups = upmarks(sec, px); SU = setups(sec, px, 3); r = dict(ticker=row.ticker, day=row.day, day1=d1)
        for J, P in VAR:
            k = 'base' if J is None else f'j{int(J*100)}_p{P}'; r[k], r[k + '_n'], r[k + '_leg'] = run(sec, px, vol, row.close1, ups, SU, J, P)
        out.append(r)
    return out
if __name__ == '__main__':
    A = book(); res = []
    with Pool(3) as p:
        for r in p.imap_unordered(day, [(d, g) for d, g in A.groupby('day1')], chunksize=8): res.extend(r)
    R = pd.DataFrame(res); R.to_parquet('data/news/ah_spikers/pause.parquet', index=False)
    Bu = pd.read_parquet('data/news/ah_spikers/busts.parquet'); bad = set(Bu[Bu.n_bust >= 100][['ticker', 'day1']].itertuples(index=False, name=None))
    isbad = np.array([(t, d) in bad for t, d in zip(R.ticker, R.day1)])
    def pf(x):
        x = x.dropna(); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
    def cvar(x): x = x.dropna(); q = x.quantile(0.01); return x[x <= q].mean()
    era = np.select([R.day <= '2020-12-31', R.day <= '2023-12-31'], ['2016–20', '2021–23'], '2024–26')
    big = [('BIYA', '2026-10-07'), ('POM', '2026-11-27'), ('AMC', '2021-01-27')]
    print(f'# §49w Pausing the stop on a blast-through (z 3 sd ∧ entry +20 % · 8; {len(R):,} days)\n')
    print('| pause | busted days | days | Σ % | PF | worst day | worst leg | CVaR 1 % | BIYA / POM / AMC | 2016–20 / 2021–23 / 2024–26 |\n|---|---|---|---|---|---|---|---|---|---|')
    for J, P in VAR:
        k = 'base' if J is None else f'j{int(J*100)}_p{P}'
        lab = 'none (§49v)' if J is None else f'stop through +{int(J*100)} % → wait {P} min'
        for sl, m in (('in', R[k].notna().values), ('out', R[k].notna().values & ~isbad)):
            y = R.loc[m, k]; e = era[m]
            bb = ' / '.join(f'{R.loc[(R.ticker == t) & (R.day1 == d), k].iloc[0]:.0f}' if ((R.ticker == t) & (R.day1 == d)).any() and R.loc[(R.ticker == t) & (R.day1 == d), k].notna().iloc[0] else '—' for t, d in big)
            print(f'| {lab} | {sl} | {len(y):,} | {y.sum():,.0f} | {pf(y):.2f} | {y.min():.0f} | {R.loc[m, k + "_leg"].min():.0f} | {cvar(y):.1f} | {bb if sl == "in" else ""} | '
                  + ' / '.join(f'{pf(y[e == q]):.2f}' for q in ('2016–20', '2021–23', '2024–26')) + ' |')
