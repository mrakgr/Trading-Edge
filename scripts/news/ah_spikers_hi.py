#!/usr/bin/env python3
r"""§49m — the SESSION HIGH as the anchor (2026-12-24, user: "Let's use the session high as the anchor. What if we entered 3-9m after the session high with a stop
some % above the session high. We could also require the continuity over the last few minutes to have some threshold").
The real ≥ +50 % book's D+1, 04:00–16:00. A SETUP: a session high (the max 1 s VWAP since 04:00) that STANDS k minutes (no higher 1 s VWAP for k = 3 / 6 / 9 min);
the short at the $5k VWAP from the high + k min + 1 s, if the past k minutes printed in ≥ c of their seconds (c = 0 / 60 / 90 %) and (optionally) the high is
≥ +25 % over the 04:00 price; entries 04:03–14:30. The STOP: a 1 s VWAP ≥ the high × (1 + s) (s = +10 / 25 / 50 %), covered at the $5k VWAP from the next second.
After a stop, the next setup (a later high standing k min) may re-enter (≤ 3 re-entries; or none). Exit h = the 1st up-halt from 11:00 (§49k) or 15:00; c = the close.
A day's result = the sum of its legs (equal $). Gross.
    cd research && python3 scripts/news/ah_spikers_hi.py build > logs/news_ah_spikers_hi.log 2>&1
    cd research && python3 scripts/news/ah_spikers_hi.py > data/news/ah_spikers/hi.md 2>> logs/news_ah_spikers_hi.log"""
import os, sys, time
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
argv = list(sys.argv); sys.argv = ['x']
exec(open('scripts/news/ah_spikers_stops.py').read().split("if len(sys.argv) > 1 and sys.argv[1] == 'build':")[0])   # fill, book, constants
_a = open('scripts/news/ah_spikers_add.py').read(); exec(_a[_a.index('OUT5 = '):_a.index('def manage')])                  # OUT5, S15, E11, upmarks
sys.argv = argv
OUT6 = 'data/news/ah_spikers/hi.parquet'; KS, SS, CS = (3, 6, 9), (0.10, 0.25, 0.50), (0.0, 0.6, 0.9); LAST_IN = 52200

def setups(sec, px, k):
    """(the high's second, its price, the signal second) for every session high that stands k minutes, in time order"""
    rm = np.maximum.accumulate(px); prev = np.concatenate([[-np.inf], rm[:-1]]); nh = np.nonzero(px > prev)[0]
    th = sec[nh]; nxt = np.concatenate([th[1:], [10 ** 9]])
    ok = (nxt - th) > 60 * k
    return [(int(th[i]), float(px[nh[i]]), int(th[i]) + 60 * k) for i in np.nonzero(ok)[0] if th[i] + 60 * k <= LAST_IN]

def day_sim(sec, px, vol, close, p04, ups, k, s, c, anchor, maxre, ex):
    legs = []; tfree = 14400; cnt = np.arange(len(sec) + 1)
    for th, hp, ts in setups(sec, px, k):
        if ts < tfree: continue
        if anchor and hp < p04 * 1.25: continue
        if c > 0:
            n = np.searchsorted(sec, ts, side='right') - np.searchsorted(sec, ts - 60 * k, side='right')
            if n < c * 60 * k: continue
        te = ts + 1; e = fill(sec, px, vol, te, close); k0 = int(np.searchsorted(sec, te))
        hit = np.nonzero(px[k0:] >= hp * (1 + s))[0]; tstop = int(sec[k0 + hit[0]]) + 1 if len(hit) else 10 ** 9
        tend = CLOSE if ex == 'c' else min([S15] + [u for u in ups if u >= E11 and u > te])
        if tstop < tend:
            legs.append(100 * (1 - fill(sec, px, vol, tstop, close) / e)); tfree = tstop
            if len(legs) > maxre: break
        else:
            x = close if tend >= CLOSE else fill(sec, px, vol, tend, close); legs.append(100 * (1 - x / e)); break
    return (sum(legs), len(legs)) if legs else (np.nan, 0)

def one(sec, px, vol, close, p04):
    ups = upmarks(sec, px); out = {}
    for k in KS:
        for s in SS:
            for c in CS:
                for anchor in (False, True):
                    for maxre in (0, 3):
                        for ex in ('h', 'c'):
                            if ex == 'c' and (anchor or maxre == 0): continue
                            y, n = day_sim(sec, px, vol, close, p04, ups, k, s, c, anchor, maxre, ex)
                            key = f'k{k}_s{int(s*100)}_c{int(c*100)}_{"a" if anchor else "n"}_r{maxre}_{ex}'; out[key] = y; out[key + '_n'] = n
    return out

def day(args):
    d1, G = args
    f = f'{TAPE}/{d1}.parquet'
    if not os.path.exists(f): return []
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    B = con.execute(f"SELECT ticker, bucket, vwap, volume FROM '{f}' WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0 "
                    f"AND bucket >= {PM0} AND bucket < {CLOSE} ORDER BY ticker, bucket", [list(G.ticker)]).df()
    Hh = {t: g for t, g in B.groupby('ticker')}; out = []
    for row in G.itertuples():
        g = Hh.get(row.ticker)
        if g is None: continue
        r = one(g.bucket.values, g.vwap.values.astype(float), g.volume.values.astype(float), row.close1, row.entry)
        r.update(ticker=row.ticker, day=row.day); out.append(r)
    return out

if len(sys.argv) > 1 and sys.argv[1] == 'build':
    t0 = time.time(); A = book().merge(pd.read_parquet(OUT)[['ticker', 'day', 'entry']], on=['ticker', 'day']); res = []
    with Pool(3) as p:
        for r in p.imap_unordered(day, [(d1, g) for d1, g in A.groupby('day1')], chunksize=8): res.extend(r)
    pd.DataFrame(res).to_parquet(OUT6, index=False); print(f'wrote {len(res):,}, {time.time() - t0:.0f}s', flush=True); sys.exit(0)

# ---- the report ----
A = book().merge(pd.read_parquet(OUT6), on=['ticker', 'day']).merge(pd.read_parquet(OUT5)[['ticker', 'day', 'base_h']], on=['ticker', 'day'])
def pf(x):
    x = x.dropna(); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
def cvar(x): x = x.dropna(); q = x.quantile(0.01); return x[x <= q].mean()
ERA = [('2016–20', A.day <= '2020-12-31'), ('2021–23', (A.day > '2020-12-31') & (A.day <= '2023-12-31')), ('2024–26', A.day > '2023-12-31')]
def line(lab, key):
    y = A[key].dropna(); n = A[key + '_n'][y.index] if key + '_n' in A else pd.Series(1, index=y.index)
    return (f'| {lab} | {len(y):,} | {n.mean():.2f} | {y.sum():,.0f} | {y.mean():+.2f} | {pf(y):.2f} | {pf(y.sort_values().iloc[:-3]):.2f} | {y.min():.0f} | {cvar(y):.1f} | '
            f'{(y < -100).sum()} | ' + ' / '.join(f'{pf(y[m.loc[y.index]]):.2f}' for _, m in ERA) + ' |')
HD = '| variant | days traded | legs | Σ % | mean | PF | w/o top 3 | worst | CVaR 1 % | < −100 % | 2016–20 / 2021–23 / 2024–26 |\n|---|---|---|---|---|---|---|---|---|---|---|'
print(f'# §49m The session high as the anchor ({len(A):,} real ≥ +50 % spike days)\n')
print('Short k min after a session high that stood k min; stop = the high × (1 + s); continuity c = the share of the past k minutes\' seconds with a print; '
      'anchored = the high ≥ +25 % over the 04:00 price; ≤ 3 re-entries after a stop; exit = the 1st up-halt from 11:00 or 15:00 (unless "close"). Gross.\n')
print('## The reference\n'); print(HD); print(line('the 04:00 short · halt 11 + 15:00 (§49k)', 'base_h'))
print('\n## k × the stop (continuity 90 %, not anchored, ≤ 3 re-entries)\n'); print(HD)
for k in KS:
    for s in SS: print(line(f'k {k} · stop +{int(s*100)} %', f'k{k}_s{int(s*100)}_c90_n_r3_h'))
print('\n## The continuity threshold (stop +25 %)\n'); print(HD)
for k in KS:
    for c in CS: print(line(f'k {k} · continuity ≥ {int(c*100)} %', f'k{k}_s25_c{int(c*100)}_n_r3_h'))
print('\n## Anchored (the high ≥ +25 % over the 04:00 price), re-entries, the close (continuity 90 %)\n'); print(HD)
for k in KS:
    for s in SS:
        print(line(f'k {k} · stop +{int(s*100)} % · anchored', f'k{k}_s{int(s*100)}_c90_a_r3_h'))
        print(line(f'k {k} · stop +{int(s*100)} % · no re-entry', f'k{k}_s{int(s*100)}_c90_n_r0_h'))
        print(line(f'k {k} · stop +{int(s*100)} % · to the close', f'k{k}_s{int(s*100)}_c90_n_r3_c'))
