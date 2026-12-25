#!/usr/bin/env python3
r"""§49ai — the COVER CAP's width on the premarket spike fade (2026-12-25, user: "What if we raised the cap to 30%?"). §49ah's universe and system (+50 % gate),
the cover capped at stop × (1 + c × 2^(min / 20)) for c = 20 / 30 / 40 % and uncapped. Busted days (busts.parquet + busts_pm.parquet, ≥ 100) IN and OUT.
    cd research && python3 scripts/news/pm_spikers_cap.py > data/news/ah_spikers/pm_cap.md 2> logs/news_pm_spikers_cap.log"""
import os, sys
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
_b12 = list(sys.argv); sys.argv = ['x']
_c = open('scripts/news/ah_spikers_capcover.py').read(); exec(_c[_c.index('import os, sys'):_c.index("if __name__ == '__main__':")])
sys.argv = _b12
CS = (0.2, 0.3, 0.4, None)
def legs_c(sec, px, vol, close1, close0, ups, SU, c):
    tfree = 14400; L = []
    for th, hp, ts in SU:
        if ts < tfree: continue
        a = int(np.searchsorted(sec, ts - 180, side='right')); bb = int(np.searchsorted(sec, ts, side='right'))
        if bb - a < 162: continue
        te = ts + 1; e = fill(sec, px, vol, te, close1)
        if e < close0 * 1.5: continue
        lv, w = np.log(px[a:bb]), vol[a:bb]; mu = np.average(lv, weights=w); sd = np.sqrt(np.average((lv - mu) ** 2, weights=w))
        k0 = int(np.searchsorted(sec, te)); lvl = e * (1 + min(np.exp(3 * sd) - 1, 0.20))
        tend = min([S15] + [u for u in ups if u >= E11 and u > te])
        hit = np.nonzero((px[k0:] >= lvl) & (sec[k0:] < tend))[0]; x = None; tx = None
        if len(hit):
            t0 = int(sec[k0 + hit[0]])
            if c is None: x, tx = fill(sec, px, vol, t0 + 1, close1), t0 + 1
            else:
                r = cfill(sec, px, vol, t0, lvl, c, tend, close1)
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
        for c in CS:
            L = legs_c(sec, px, vol, c1, row.close, ups, SU, c); k = 'unc' if c is None else f'c{int(c * 100)}'
            r[k] = sum(L) if L else np.nan; r[k + '_n'] = len(L); r[k + '_leg'] = min(L) if L else np.nan
        out.append(r)
    return out
if __name__ == '__main__':
    A = pd.read_parquet('data/news/ah_spikers/pm_spikers.parquet').drop_duplicates(['ticker', 'day']); res = []
    with Pool(3) as p:
        for r in p.imap_unordered(day, [(d, g) for d, g in A.groupby('day1')], chunksize=8): res.extend(r)
    R = pd.DataFrame(res); R.to_parquet('data/news/ah_spikers/pm_cap.parquet', index=False)
    B1 = pd.read_parquet('data/news/ah_spikers/busts.parquet'); B2 = pd.read_parquet('data/news/ah_spikers/busts_pm.parquet')
    bad = set(B1[B1.n_bust >= 100][['ticker', 'day1']].itertuples(index=False, name=None)) | set(B2[B2.n_bust >= 100][['ticker', 'day1']].itertuples(index=False, name=None))
    R['bust'] = [(t, d) in bad for t, d in zip(R.ticker, R.day1)]
    R['grp'] = np.select([R.ah_ret >= 0.2], ['AH ≥ +20 %'], 'premarket only')
    era = np.select([R.day <= '2020-12-31', R.day <= '2023-12-31'], ['2016–20', '2021–23'], '2024–26')
    def pf(x):
        x = np.asarray(x); x = x[np.isfinite(x)]; g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
    print(f'# §49ai The cover cap\'s width (premarket spikers, +50 % gate; {R.c20.notna().sum():,} days traded)\n')
    print('| cover | busted days | group | days | Σ % | PF | worst day | worst leg | CVaR 1 % | 2024–26 PF · Σ % |\n|---|---|---|---|---|---|---|---|---|---|')
    for c in CS:
        k = 'unc' if c is None else f'c{int(c * 100)}'
        for sl, mb in (('in', np.ones(len(R), bool)), ('out', ~R.bust.values)):
            for gname in ('all', 'AH ≥ +20 %', 'premarket only'):
                m = R[k].notna().values & mb & ((R.grp == gname).values if gname != 'all' else True)
                y = R.loc[m, k]; q = y.quantile(0.01); e = era[m]
                print(f'| {"uncapped" if c is None else f"{int(c * 100)} %"} | {sl} | {gname} | {m.sum():,} | {y.sum():,.0f} | {pf(y):.2f} | {y.min():.0f} | {R.loc[m, k + "_leg"].min():.0f} | '
                      f'{y[y <= q].mean():.1f} | {pf(y[e == "2024–26"]):.2f} · {y[e == "2024–26"].sum():,.0f} |')
    K = ['c20', 'c30', 'c40', 'unc']
    ch = R[(R[K].max(axis=1) - R[K].min(axis=1)).abs() > 5].copy()
    print(f'\n## The days the width changes by more than 5 points ({len(ch)})\n')
    print(ch.assign(spread=ch[K].max(axis=1) - ch[K].min(axis=1)).sort_values('spread', ascending=False).head(25)[['day1', 'ticker', 'grp', 'bust'] + K].round(1).to_markdown(index=False))
