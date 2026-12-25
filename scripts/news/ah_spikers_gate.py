#!/usr/bin/env python3
r"""§49ag — a GATE on the distance from yesterday's close (2026-12-25, user: "< +50 % We should definitely gate out this bucket. +50–100 % It might not be a bad idea
to do it for this one as well"). §49af's system, re-run with the gate INSIDE the entry rule: a setup whose entry is below close × (1 + G) is skipped and the scan
goes on (a skipped leg frees the next setup at once, as live). G = none / +50 % / +75 % / +100 %. Busted days out. Costs: 0.3 % and 1 % a leg (§49u).
    cd research && python3 scripts/news/ah_spikers_gate.py > data/news/ah_spikers/gate.md 2> logs/news_ah_spikers_gate.log"""
import os, sys
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
_b10 = list(sys.argv); sys.argv = ['x']
_c = open('scripts/news/ah_spikers_capcover.py').read(); exec(_c[_c.index('import os, sys'):_c.index("if __name__ == '__main__':")])
sys.argv = _b10
GS = (None, 0.50, 0.75, 1.00)
def run_g(sec, px, vol, close1, close0, ups, SU, g):
    tfree = 14400; L = []
    for th, hp, ts in SU:
        if ts < tfree: continue
        a = int(np.searchsorted(sec, ts - 180, side='right')); bb = int(np.searchsorted(sec, ts, side='right'))
        if bb - a < 162: continue
        te = ts + 1; e = fill(sec, px, vol, te, close1)
        if g is not None and e < close0 * (1 + g): continue          # the gate: skipped, the scan goes on
        lv, w = np.log(px[a:bb]), vol[a:bb]; mu = np.average(lv, weights=w); sd = np.sqrt(np.average((lv - mu) ** 2, weights=w))
        k0 = int(np.searchsorted(sec, te)); lvl = e * (1 + min(np.exp(3 * sd) - 1, 0.20))
        tend = min([S15] + [u for u in ups if u >= E11 and u > te])
        hit = np.nonzero((px[k0:] >= lvl) & (sec[k0:] < tend))[0]; x = None; tx = None
        if len(hit):
            r = cfill(sec, px, vol, int(sec[k0 + hit[0]]), lvl, 0.2, tend, close1)
            if r is not None: x, tx = r
        if x is None: x = close1 if tend >= CLOSE else fill(sec, px, vol, tend, close1)
        L.append(100 * (1 - x / e))
        if tx is None or len(L) > 8: break
        tfree = tx
    return L
def day(args):
    d1, G = args; B = load(d1, G.ticker); out = []
    for row in G.itertuples():
        b = B[B.ticker == row.ticker]; sec, px, vol = b.bucket.values, b.vwap.values.astype(float), b.volume.values.astype(float)
        if len(sec) < 30: continue
        ups = upmarks(sec, px); SU = setups(sec, px, 3); r = dict(ticker=row.ticker, day=row.day, day1=d1, sub1=row.close0 if False else None)
        for g in GS:
            L = run_g(sec, px, vol, row.close1, row.close, ups, SU, g); k = 'g0' if g is None else f'g{int(g * 100)}'
            r[k] = sum(L) if L else np.nan; r[k + '_n'] = len(L); r[k + '_leg'] = min(L) if L else np.nan
        out.append(r)
    return out
if __name__ == '__main__':
    A = book(); res = []
    with Pool(3) as p:
        for r in p.imap_unordered(day, [(d, g) for d, g in A.groupby('day1')], chunksize=8): res.extend(r)
    R = pd.DataFrame(res); R.to_parquet('data/news/ah_spikers/gate.parquet', index=False)
    Bu = pd.read_parquet('data/news/ah_spikers/busts.parquet'); bad = set(Bu[Bu.n_bust >= 100][['ticker', 'day1']].itertuples(index=False, name=None))
    R = R[[(t, d) not in bad for t, d in zip(R.ticker, R.day1)]].copy()
    era = np.select([R.day <= '2020-12-31', R.day <= '2023-12-31'], ['2016–20', '2021–23'], '2024–26')
    def pf(x):
        x = np.asarray(x); x = x[np.isfinite(x)]; g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
    print(f'# §49ag A gate on the entry vs yesterday\'s close ({len(R):,} days, busted days out)\n')
    print('| gate | days traded | legs | Σ % | PF | net PF 0.3 % / 1 % a leg | worst day | CVaR 1 % | 2016–20 / 2021–23 / 2024–26 PF | 2024–26 Σ % · days |\n|---|---|---|---|---|---|---|---|---|---|')
    for g in GS:
        k = 'g0' if g is None else f'g{int(g * 100)}'; m = R[k].notna().values; y = R.loc[m, k]; n = R.loc[m, k + '_n']; e = era[m]
        q = y.quantile(0.01)
        print(f'| {"none" if g is None else f"entry ≥ close +{int(g * 100)} %"} | {m.sum():,} | {int(n.sum()):,} | {y.sum():,.0f} | {pf(y):.2f} | '
              f'{pf(y - 0.3 * n):.2f} / {pf(y - 1.0 * n):.2f} | {y.min():.0f} | {y[y <= q].mean():.1f} | '
              + ' / '.join(f'{pf(y[e == q2]):.2f}' for q2 in ('2016–20', '2021–23', '2024–26')) + f' | {y[e == "2024–26"].sum():,.0f} · {(e == "2024–26").sum():,} |')
