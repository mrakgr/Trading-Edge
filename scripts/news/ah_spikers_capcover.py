#!/usr/bin/env python3
r"""§49ac — a CAPPED COVER on the stop (2026-12-25, user: "We'll have the stop policy carry the stop level and the executor will calculate the cap like
stop_level * (1 + cap * 2 ** ((current_sec - start_sec) / (20 * 60))) … start the cap at something like 40% and then have it double every 20m").
The system: §49v's choice (k 3 · continuity 90 % · stop = entry × exp(3 sd) capped at entry + 20 % · ≤ 8 re-entries · 1st up-halt from 11:00 or 15:00).
The cover: once the stop triggers (1 s VWAP ≥ the stop, second t0), the buy works from t0 + 1 but never pays more than
    cap(t) = stop × (1 + c × 2^((t − t0) / 1200)),
modelled as the $5k VWAP of the seconds whose 1 s VWAP ≤ cap(t) (seconds above the cap are skipped: the order rests unfilled). start_sec = the trigger
second (assumption). If the leg's time exit comes before the capped cover fills, it covers there uncapped (the $5k VWAP, or the close at 16:00).
c = none (§49v) / 0.2 / 0.4 / 0.8. Busted days IN (what the cap is for) and OUT (its cost on real moves); BIYA 10-07 and POM 11-27 leg by leg.
    cd research && python3 scripts/news/ah_spikers_capcover.py > data/news/ah_spikers/capcover.md 2> logs/news_ah_spikers_capcover.log"""
import os, sys
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
_b8 = list(sys.argv); sys.argv = ['x']
_h = open('scripts/news/ah_spikers_hi.py').read(); exec(_h[:_h.rindex("if len(sys.argv) > 1 and sys.argv[1] == 'build':\n    t0")])
sys.argv = _b8
CS = (None, 0.2, 0.4, 0.8); HALF = 1200.0
def cfill(sec, px, vol, t0, lvl, c, tend, close):
    """the capped cover from t0 + 1: (price, fill second) — or None if not filled before tend"""
    a = int(np.searchsorted(sec, t0 + 1)); b = int(np.searchsorted(sec, tend))
    if a >= b: return None
    s = sec[a:b]; cap = lvl * (1 + c * np.power(2.0, (s - t0) / HALF)); m = px[a:b] <= cap
    dv = np.cumsum(np.where(m, px[a:b] * vol[a:b], 0.0)); k = int(np.searchsorted(dv, 5000.0))
    if k >= len(dv): return None
    return dv[k] / np.where(m[:k + 1], vol[a:a + k + 1], 0.0).sum(), int(s[k])
def run(sec, px, vol, close, ups, SU, c, log=None):
    tfree = 14400; legs = []
    for th, hp, ts in SU:
        if ts < tfree: continue
        a = int(np.searchsorted(sec, ts - 180, side='right')); bb = int(np.searchsorted(sec, ts, side='right'))
        if bb - a < 162: continue
        lv, w = np.log(px[a:bb]), vol[a:bb]; mu = np.average(lv, weights=w); sd = np.sqrt(np.average((lv - mu) ** 2, weights=w))
        te = ts + 1; e = fill(sec, px, vol, te, close); k0 = int(np.searchsorted(sec, te)); lvl = e * (1 + min(np.exp(3 * sd) - 1, 0.20))
        tend = min([S15] + [u for u in ups if u >= E11 and u > te])
        hit = np.nonzero((px[k0:] >= lvl) & (sec[k0:] < tend))[0]
        x = None
        if len(hit):
            t0 = int(sec[k0 + hit[0]])
            if c is None: x, tx, how = fill(sec, px, vol, t0 + 1, close), t0 + 1, 'stop'
            else:
                r = cfill(sec, px, vol, t0, lvl, c, tend, close)
                if r is not None: x, tx = r; how = f'stop @{t0 // 3600:02d}:{t0 // 60 % 60:02d}:{t0 % 60:02d}, capped'
        if x is None:
            x = close if tend >= CLOSE else fill(sec, px, vol, tend, close); tx = None; how = 'time exit'
        legs.append(100 * (1 - x / e))
        if log is not None: log.append(f'  in {te // 3600:02d}:{te // 60 % 60:02d}:{te % 60:02d} @ {e:.3f}, stop {lvl:.3f} → {how}'
                                       + (f', out {tx // 3600:02d}:{tx // 60 % 60:02d}:{tx % 60:02d}' if tx else '') + f' @ {x:.3f} = {legs[-1]:+.0f} %')
        if tx is None or len(legs) > 8: break
        tfree = tx
    return (sum(legs), len(legs), min(legs)) if legs else (np.nan, 0, np.nan)
def load(d1, tickers):
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    return con.execute(f"SELECT ticker, bucket, vwap, volume FROM 'data/intraday_1s_slim/{d1}.parquet' WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0 "
                       f"AND bucket >= {PM0} AND bucket < {CLOSE} ORDER BY ticker, bucket", [list(tickers)]).df()
def day(args):
    d1, G = args; B = load(d1, G.ticker); out = []
    for row in G.itertuples():
        b = B[B.ticker == row.ticker]; sec, px, vol = b.bucket.values, b.vwap.values.astype(float), b.volume.values.astype(float)
        if len(sec) < 30: continue
        ups = upmarks(sec, px); SU = setups(sec, px, 3); r = dict(ticker=row.ticker, day=row.day, day1=d1)
        for c in CS:
            k = 'base' if c is None else f'c{int(c * 100)}'; r[k], r[k + '_n'], r[k + '_leg'] = run(sec, px, vol, row.close1, ups, SU, c)
        out.append(r)
    return out
if __name__ == '__main__':
    A = book(); res = []
    with Pool(3) as p:
        for r in p.imap_unordered(day, [(d, g) for d, g in A.groupby('day1')], chunksize=8): res.extend(r)
    R = pd.DataFrame(res); R.to_parquet('data/news/ah_spikers/capcover.parquet', index=False)
    Bu = pd.read_parquet('data/news/ah_spikers/busts.parquet'); bad = set(Bu[Bu.n_bust >= 100][['ticker', 'day1']].itertuples(index=False, name=None))
    isbad = np.array([(t, d) in bad for t, d in zip(R.ticker, R.day1)])
    def pf(x):
        x = x.dropna(); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
    def cvar(x): x = x.dropna(); q = x.quantile(0.01); return x[x <= q].mean()
    era = np.select([R.day <= '2020-12-31', R.day <= '2023-12-31'], ['2016–20', '2021–23'], '2024–26')
    big = [('BIYA', '2026-10-07'), ('POM', '2026-11-27'), ('AMC', '2021-01-27')]
    print(f'# §49ac The capped cover (z 3 sd ∧ entry +20 % · 8; cap = stop × (1 + c × 2^(min since the trigger / 20)); {len(R):,} days)\n')
    print('| cover | busted days | days | Σ % | PF | worst day | worst leg | CVaR 1 % | BIYA / POM / AMC | 2016–20 / 2021–23 / 2024–26 |\n|---|---|---|---|---|---|---|---|---|---|')
    for c in CS:
        k = 'base' if c is None else f'c{int(c * 100)}'; lab = 'uncapped (§49v)' if c is None else f'cap c = {int(c * 100)} %'
        for sl, m in (('in', R[k].notna().values), ('out', R[k].notna().values & ~isbad)):
            y = R.loc[m, k]; e = era[m]
            bb = ' / '.join(f'{R.loc[(R.ticker == t) & (R.day1 == d), k].iloc[0]:.0f}' if ((R.ticker == t) & (R.day1 == d)).any() else '—' for t, d in big)
            print(f'| {lab} | {sl} | {len(y):,} | {y.sum():,.0f} | {pf(y):.2f} | {y.min():.0f} | {R.loc[m, k + "_leg"].min():.0f} | {cvar(y):.1f} | {bb if sl == "in" else ""} | '
                  + ' / '.join(f'{pf(y[e == q]):.2f}' for q in ('2016–20', '2021–23', '2024–26')) + ' |')
    print('\n## The bust days leg by leg\n')
    for t, d in big:
        row = A[(A.ticker == t) & (A.day1 == d)]
        if not len(row): continue
        row = row.iloc[0]; b = load(d, [t]); sec, px, vol = b.bucket.values, b.vwap.values.astype(float), b.volume.values.astype(float)
        ups = upmarks(sec, px); SU = setups(sec, px, 3)
        for c in CS:
            log = []; s, n, w = run(sec, px, vol, row.close1, ups, SU, c, log)
            print(f'**{t} {d}, {"uncapped" if c is None else f"c = {int(c * 100)} %"}: {s:+.0f} % over {n} legs**\n```'); print('\n'.join(log)); print('```')
