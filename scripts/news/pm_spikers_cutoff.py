#!/usr/bin/env python3
r"""§49ak — a LAST-ENTRY cutoff inside the system (2026-12-25, user: "Test the 11:00 entry cutoff inside the system"). §49ah's universe and system (+50 % gate,
the 20 % cover cap); no new leg at or after the cutoff (an open leg is managed to its own exit as before). Cutoffs: none (§49ah), 10:00, 11:00, 12:00.
Busted days out. Costs 0.3 % / 1 % a leg.
    cd research && python3 scripts/news/pm_spikers_cutoff.py > data/news/ah_spikers/pm_cutoff.md 2> logs/news_pm_spikers_cutoff.log"""
import os, sys
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
_b13 = list(sys.argv); sys.argv = ['x']
_c = open('scripts/news/ah_spikers_capcover.py').read(); exec(_c[_c.index('import os, sys'):_c.index("if __name__ == '__main__':")])
sys.argv = _b13
CUTS = (None, 36000, 39600, 43200)
def legs_cut(sec, px, vol, close1, close0, ups, SU, cut):
    tfree = 14400; L = []
    for th, hp, ts in SU:
        if ts < tfree: continue
        te = ts + 1
        if cut is not None and te >= cut: break
        a = int(np.searchsorted(sec, ts - 180, side='right')); bb = int(np.searchsorted(sec, ts, side='right'))
        if bb - a < 162: continue
        e = fill(sec, px, vol, te, close1)
        if e < close0 * 1.5: continue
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
        c1 = row.close1 if np.isfinite(row.close1) else px[-1]; ups = upmarks(sec, px); SU = setups(sec, px, 3)
        r = dict(ticker=row.ticker, day=row.day, day1=d1, ah_ret=row.ah_ret)
        for cut in CUTS:
            L = legs_cut(sec, px, vol, c1, row.close, ups, SU, cut); k = 'none' if cut is None else f'c{cut // 3600:02d}'
            r[k] = sum(L) if L else np.nan; r[k + '_n'] = len(L)
        out.append(r)
    return out
if __name__ == '__main__':
    A = pd.read_parquet('data/news/ah_spikers/pm_spikers.parquet').drop_duplicates(['ticker', 'day']); res = []
    with Pool(3) as p:
        for r in p.imap_unordered(day, [(d, g) for d, g in A.groupby('day1')], chunksize=8): res.extend(r)
    R = pd.DataFrame(res); R.to_parquet('data/news/ah_spikers/pm_cutoff.parquet', index=False)
    B1 = pd.read_parquet('data/news/ah_spikers/busts.parquet'); B2 = pd.read_parquet('data/news/ah_spikers/busts_pm.parquet')
    bad = set(B1[B1.n_bust >= 100][['ticker', 'day1']].itertuples(index=False, name=None)) | set(B2[B2.n_bust >= 100][['ticker', 'day1']].itertuples(index=False, name=None))
    R = R[[(t, d) not in bad for t, d in zip(R.ticker, R.day1)]].copy()
    R['grp'] = np.where(R.ah_ret >= 0.2, 'AH ≥ +20 %', 'premarket only')
    era = np.select([R.day <= '2020-12-31', R.day <= '2023-12-31'], ['2016–20', '2021–23'], '2024–26')
    def pf(x):
        x = np.asarray(x); x = x[np.isfinite(x)]; g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
    print(f'# §49ak A last-entry cutoff inside the system (premarket spikers, +50 % gate, 20 % cover cap; busted days out)\n')
    print('| last entry | group | days | legs | Σ % | PF (days) | net PF 0.3 % / 1 % a leg | net Σ at 1 % | worst day | CVaR 1 % | 2016–20 / 2021–23 / 2024–26 PF | 2024–26 Σ % |\n|---|---|---|---|---|---|---|---|---|---|---|---|')
    for cut in CUTS:
        k = 'none' if cut is None else f'c{cut // 3600:02d}'
        for gname in ('all', 'AH ≥ +20 %', 'premarket only'):
            m = R[k].notna().values & ((R.grp == gname).values if gname != 'all' else True)
            y = R.loc[m, k]; n = R.loc[m, k + '_n']; e = era[m]; q = y.quantile(0.01)
            print(f'| {"none (15:00)" if cut is None else f"{cut // 3600}:00"} | {gname} | {m.sum():,} | {int(n.sum()):,} | {y.sum():,.0f} | {pf(y):.2f} | {pf(y - 0.3 * n):.2f} / {pf(y - n):.2f} | '
                  f'{(y - n).sum():,.0f} | {y.min():.0f} | {y[y <= q].mean():.1f} | ' + ' / '.join(f'{pf(y[e == q2]):.2f}' for q2 in ('2016–20', '2021–23', '2024–26'))
                  + f' | {y[e == "2024–26"].sum():,.0f} |')
