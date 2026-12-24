#!/usr/bin/env python3
r"""§49n — §49m's session-high short with a TIGHTER STOP and a DISTANCE FILTER, by the number of re-entries (2026-12-24, user: "Run the tighter stop and the
distance filter with re-entries"). k = 3 min, continuity ≥ 90 %, not anchored, exit = the 1st up-halt from 11:00 or 15:00 (as §49m's best rows). Per leg:
  stop       = min(the high × 1.10, the entry × (1 + q)), q = none / +15 % / +25 % (the entry = the leg's $5k fill)
  distance   = skip a setup whose high is > D over the last 1 s VWAP at the signal (known before the fill), D = none / 10 / 20 / 30 %
  re-entries = 0 / 1 / 2 / 3 (a new setup after a stop)
The day's result = the sum of its legs. ⚠ POM 2026-11-27 is a BUSTED spike (§49m note): the worst day is shown with and without it.
    cd research && python3 scripts/news/ah_spikers_hi2.py build > logs/news_ah_spikers_hi2.log 2>&1
    cd research && python3 scripts/news/ah_spikers_hi2.py > data/news/ah_spikers/hi2.md 2>> logs/news_ah_spikers_hi2.log"""
import os, sys, time
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
_argv2 = list(sys.argv); sys.argv = ["x"]
_h = open('scripts/news/ah_spikers_hi.py').read(); exec(_h[:_h.rindex("if len(sys.argv) > 1 and sys.argv[1] == 'build':\n    t0")])   # setups, fill, upmarks, book …
sys.argv = _argv2
OUT7 = 'data/news/ah_spikers/hi2.parquet'; QS, DS, RS = (None, 0.15, 0.25), (None, 0.10, 0.20, 0.30), (0, 1, 2, 3)

def sim2(sec, px, vol, close, ups, q, D, maxre, c=0.9, cmax=None):
    legs = []; tfree = 14400
    for th, hp, ts in setups(sec, px, 3):
        if ts < tfree: continue
        b = int(np.searchsorted(sec, ts, side='right'))
        nb = b - int(np.searchsorted(sec, ts - 180, side='right'))
        if nb < c * 180 or (cmax is not None and nb >= cmax * 180): continue
        last = px[b - 1]
        if D is not None and hp > last * (1 + D): continue
        te = ts + 1; e = fill(sec, px, vol, te, close); k0 = int(np.searchsorted(sec, te))
        lvl = hp * 1.10 if q is None else min(hp * 1.10, e * (1 + q))
        hit = np.nonzero(px[k0:] >= lvl)[0]; tstop = int(sec[k0 + hit[0]]) + 1 if len(hit) else 10 ** 9
        tend = min([S15] + [u for u in ups if u >= E11 and u > te])
        if tstop < tend:
            legs.append(100 * (1 - fill(sec, px, vol, tstop, close) / e)); tfree = tstop
            if len(legs) > maxre: break
        else:
            x = close if tend >= CLOSE else fill(sec, px, vol, tend, close); legs.append(100 * (1 - x / e)); break
    return (sum(legs), len(legs), min(legs)) if legs else (np.nan, 0, np.nan)

def one2(sec, px, vol, close):
    ups = upmarks(sec, px); out = {}
    for q in QS:
        for D in DS:
            for r in RS:
                y, n, w = sim2(sec, px, vol, close, ups, q, D, r)
                k = f'q{"x" if q is None else int(q*100)}_d{"x" if D is None else int(D*100)}_r{r}'; out[k] = y; out[k + '_n'] = n; out[k + '_leg'] = w
    for c in (0.0, 0.6, 0.75):                                   # §49o: the continuity threshold (user: "Could we increase the profit by not requiring trading continuity?")
        for D in (None, 0.20):
            for r in (1, 2, 3):
                y, n, w = sim2(sec, px, vol, close, ups, 0.15, D, r, c)
                k = f'c{int(c*100)}_q15_d{"x" if D is None else int(D*100)}_r{r}'; out[k] = y; out[k + '_n'] = n; out[k + '_leg'] = w
    for cmax in (0.3, 0.6, 0.9):                                 # §49o: the QUIET system — only setups whose past 3 minutes printed in < cmax of their seconds
        for r in (1, 2, 3):
            y, n, w = sim2(sec, px, vol, close, ups, 0.15, None, r, 0.0, cmax)
            k = f'quiet{int(cmax*100)}_r{r}'; out[k] = y; out[k + '_n'] = n; out[k + '_leg'] = w
    return out

def day2(args):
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
        r = one2(g.bucket.values, g.vwap.values.astype(float), g.volume.values.astype(float), row.close1); r.update(ticker=row.ticker, day=row.day); out.append(r)
    return out

if len(sys.argv) > 1 and sys.argv[1] == 'build':
    t0 = time.time(); A = book(); res = []
    with Pool(3) as p:
        for r in p.imap_unordered(day2, [(d1, g) for d1, g in A.groupby('day1')], chunksize=8): res.extend(r)
    pd.DataFrame(res).to_parquet(OUT7, index=False); print(f'wrote {len(res):,}, {time.time() - t0:.0f}s', flush=True); sys.exit(0)

# ---- the report ----
A = book().merge(pd.read_parquet(OUT7), on=['ticker', 'day'])
POM = (A.ticker == 'POM') & (A.day1 == '2026-11-27')
def pf(x):
    x = x.dropna(); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
def cvar(x): x = x.dropna(); q = x.quantile(0.01); return x[x <= q].mean()
ERA = [('2016–20', A.day <= '2020-12-31'), ('2021–23', (A.day > '2020-12-31') & (A.day <= '2023-12-31')), ('2024–26', A.day > '2023-12-31')]
print(f'# §49n The session-high short: a tighter stop, a distance filter, re-entries ({len(A):,} days; k 3 · continuity 90 % · halt 11 + 15:00)\n')
print('days · Σ % · PF · worst day (without POM 11-27, busted) · worst leg · CVaR 1 % · days < −100 % · legs a day · PF by era. Gross.\n')
print('| stop · distance · re-entries | days | Σ % | PF | worst day (excl. POM) | worst leg | CVaR 1 % | < −100 % | legs | 2016–20 / 2021–23 / 2024–26 |\n|---|---|---|---|---|---|---|---|---|---|')
for q in QS:
    for D in DS:
        for r in RS:
            k = f'q{"x" if q is None else int(q*100)}_d{"x" if D is None else int(D*100)}_r{r}'; y = A[k].dropna(); yn = A.loc[~POM, k].dropna()
            print(f'| high +10 %{"" if q is None else f" ∧ entry +{int(q*100)} %"} · {"any" if D is None else f"≤ {int(D*100)} %"} · {r} | {len(y):,} | {y.sum():,.0f} | {pf(y):.2f} | '
                  f'{y.min():.0f} ({yn.min():.0f}) | {A[k + "_leg"].min():.0f} | {cvar(y):.1f} | {(y < -100).sum()} | {A[k + "_n"][y.index].mean():.2f} | '
                  + ' / '.join(f'{pf(y[m.loc[y.index]]):.2f}' for _, m in ERA) + ' |')
        print('| | | | | | | | | | |')
print('\n## §49o The continuity threshold (the past 3 minutes\' seconds with a print), stop high +10 % ∧ entry +15 %\n')
print('| continuity · distance · re-entries | days | Σ % | PF | worst day (excl. POM) | worst leg | CVaR 1 % | < −100 % | legs | 2016–20 / 2021–23 / 2024–26 |\n|---|---|---|---|---|---|---|---|---|---|')
for D in (None, 0.20):
    for r in (1, 2, 3):
        for c in (0, 60, 75, 90):
            k = f'c{c}_q15_d{"x" if D is None else int(D*100)}_r{r}' if c != 90 else f'q15_d{"x" if D is None else int(D*100)}_r{r}'
            y = A[k].dropna(); yn = A.loc[~POM, k].dropna()
            print(f'| ≥ {c} % · {"any" if D is None else "≤ 20 %"} · {r} | {len(y):,} | {y.sum():,.0f} | {pf(y):.2f} | {y.min():.0f} ({yn.min():.0f}) | {A[k + "_leg"].min():.0f} | '
                  f'{cvar(y):.1f} | {(y < -100).sum()} | {A[k + "_n"][y.index].mean():.2f} | ' + ' / '.join(f'{pf(y[m.loc[y.index]]):.2f}' for _, m in ERA) + ' |')
        print('| | | | | | | | | | |')
print('\n## §49o The QUIET system: only setups whose past 3 minutes printed in < X of their seconds (stop high +10 % ∧ entry +15 %), alone and beside the 90 % system\n')
print('| system · re-entries | days | Σ % | PF | worst day | worst leg | CVaR 1 % | < −100 % | 2016–20 / 2021–23 / 2024–26 |\n|---|---|---|---|---|---|---|---|---|')
def row(lab, y, leg):
    y = y.dropna()
    print(f'| {lab} | {len(y):,} | {y.sum():,.0f} | {pf(y):.2f} | {y.min():.0f} | {leg:.0f} | {cvar(y):.1f} | {(y < -100).sum()} | ' + ' / '.join(f'{pf(y[m.loc[y.index]]):.2f}' for _, m in ERA) + ' |')
for r in (1, 2, 3):
    row(f'busy ≥ 90 % · {r}', A[f'q15_dx_r{r}'], A[f'q15_dx_r{r}_leg'].min())
    for cm in (30, 60, 90):
        row(f'quiet < {cm} % · {r}', A[f'quiet{cm}_r{r}'], A[f'quiet{cm}_r{r}_leg'].min())
    for cm in (30, 60, 90):
        both = A[f'q15_dx_r{r}'].fillna(0) + A[f'quiet{cm}_r{r}'].fillna(0); both[A[f'q15_dx_r{r}'].isna() & A[f'quiet{cm}_r{r}'].isna()] = np.nan
        row(f'busy ≥ 90 % + quiet < {cm} % (both, a day = their sum) · {r}', both, min(A[f'q15_dx_r{r}_leg'].min(), A[f'quiet{cm}_r{r}_leg'].min()))
    print('| | | | | | | | | |')
