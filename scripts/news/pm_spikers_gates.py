#!/usr/bin/env python3
r"""§49ap — the gate's level, by group (2026-12-25, user: "For PM, if we gate at 75,100,125 and 150% does the PF go up correspondingly or is it roughly the same as
when we gate on 50%?"). §49ak's system (entries before 12:00, the 20 % cover cap, S = 20 %) with the gate INSIDE the entry rule (a setup below close × (1 + G) is
skipped, the scan goes on): G = 50 / 75 / 100 / 125 / 150 %. Busted days out.
    cd research && python3 scripts/news/pm_spikers_gates.py > data/news/ah_spikers/pm_gates.md 2> logs/news_pm_spikers_gates.log"""
import os, sys
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
_b17 = list(sys.argv); sys.argv = ['x']
_c = open('scripts/news/ah_spikers_capcover.py').read(); exec(_c[_c.index('import os, sys'):_c.index("if __name__ == '__main__':")])
sys.argv = _b17
GS = tuple(float(x) for x in os.environ.get('GATES', '0.50,0.75,1.00,1.25,1.50').split(','))
UNI = os.environ.get('UNI', 'data/news/ah_spikers/pm_spikers.parquet')   # §49aq: the +20 % universe
def legs_g(sec, px, vol, close1, close0, ups, SU, G):
    tfree = 14400; L = []
    for th, hp, ts in SU:
        if ts < tfree: continue
        te = ts + 1
        if te >= 43200: break
        a = int(np.searchsorted(sec, ts - 180, side='right')); bb = int(np.searchsorted(sec, ts, side='right'))
        if bb - a < 162: continue
        e = fill(sec, px, vol, te, close1)
        if e < close0 * (1 + G): continue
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
        for g in GS:
            L = legs_g(sec, px, vol, c1, row.close, ups, SU, g); k = f'g{int(g * 100)}'
            r[k] = sum(L) if L else np.nan; r[k + '_n'] = len(L); r[k + '_legs'] = L
        out.append(r)
    return out
if __name__ == '__main__':
    if os.environ.get('REPORT_ONLY') == '1': R = pd.read_pickle(os.environ.get('OUTP', 'data/news/ah_spikers/pm_gates.pkl'))
    else:
        A = pd.read_parquet(UNI).drop_duplicates(['ticker', 'day']); res = []
        with Pool(3) as p:
            for r in p.imap_unordered(day, [(d, g) for d, g in A.groupby('day1')], chunksize=8): res.extend(r)
        R = pd.DataFrame(res); R.to_pickle(os.environ.get('OUTP', 'data/news/ah_spikers/pm_gates.pkl'))
        if os.environ.get('BUILD_ONLY') == '1': sys.exit(0)
    bad = set()
    for f in ('busts.parquet', 'busts_pm.parquet', 'busts_pm20.parquet', 'busts_pm_nodv.parquet', 'busts_pm10.parquet'):
        if os.path.exists(f'data/news/ah_spikers/{f}'): Bx = pd.read_parquet(f'data/news/ah_spikers/{f}'); bad |= set(Bx[Bx.n_bust >= 100][['ticker', 'day1']].itertuples(index=False, name=None))
    R = R[[(t, d) not in bad for t, d in zip(R.ticker, R.day1)]].copy()
    R['grp'] = np.where(R.ah_ret >= 0.2, 'AH', 'PM'); era = np.select([R.day <= '2020-12-31', R.day <= '2023-12-31'], ['2016–20', '2021–23'], '2024–26')
    def pf(x):
        x = np.asarray(x, float); x = x[np.isfinite(x)]; g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
    print('# §49ap The gate\'s level inside the system, by group (entries before 12:00, the 20 % cover cap; busted days out)\n')
    print('| group | gate | days | legs | Σ % | PF (days) | PF (legs) | mean % a leg | net PF at 1 % a leg | worst day | 2016–20 / 2021–23 / 2024–26 PF (days) | 2024–26 Σ % |\n|---|---|---|---|---|---|---|---|---|---|---|---|')
    for gname in ('PM', 'AH'):
        for g in GS:
            k = f'g{int(g * 100)}'; m = R[k].notna().values & (R.grp == gname).values; y = R.loc[m, k]; n = R.loc[m, k + '_n']; e = era[m]
            legs = np.concatenate([np.asarray(l, float) for l in R.loc[m, k + '_legs']])
            print(f'| {gname} | +{int(g * 100)} % | {m.sum():,} | {len(legs):,} | {y.sum():,.0f} | {pf(y):.2f} | {pf(legs):.2f} | {legs.mean():+.2f} | {pf(y - n):.2f} | {y.min():.0f} | '
                  + ' / '.join(f'{pf(y[e == q]):.2f}' for q in ('2016–20', '2021–23', '2024–26')) + f' | {y[e == "2024–26"].sum():,.0f} |')
