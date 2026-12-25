#!/usr/bin/env python3
r"""§49am — the distance from yesterday's close as a sizing feature WITHOUT a stop (2026-12-25, user: "does sizing the trades based on distance from previous close
works for PM only trades when the stops are omitted (before the 12 ET cutoff)?"). §49ah's universe; one leg a day: the first setup (k 3, continuity 90 %) whose
entry passes the +50 % gate, entered before 12:00, NO stop, out at the system's exit (the 1st up-halt from 11:00, or 15:00) — and, for reference, held to 16:00.
Busted days and D/D+1 splits out (the universe's filter).
    cd research && python3 scripts/news/pm_spikers_nostop.py > data/news/ah_spikers/pm_nostop.md 2> logs/news_pm_spikers_nostop.log"""
import os, sys
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
_b15 = list(sys.argv); sys.argv = ['x']
MC1 = os.environ.get('MC0') != '1'
_c = open('scripts/news/ah_spikers_capcover.py').read(); exec(_c[_c.index('import os, sys'):_c.index("if __name__ == '__main__':")])
sys.argv = _b15
def day(args):
    d1, G = args; B = load(d1, G.ticker); out = []
    for row in G.itertuples():
        b = B[B.ticker == row.ticker]; sec, px, vol = b.bucket.values, b.vwap.values.astype(float), b.volume.values.astype(float)
        if len(sec) < 30: continue
        c1 = row.close1 if np.isfinite(row.close1) else px[-1]; ups = upmarks(sec, px)
        for th, hp, ts in setups(sec, px, 3):
            te = ts + 1
            if te >= 43200: break
            a = int(np.searchsorted(sec, ts - 180, side='right')); bb = int(np.searchsorted(sec, ts, side='right'))
            if bb - a < 162: continue
            e = fill(sec, px, vol, te, c1)
            if e < row.close * 1.5: continue
            tend = min([S15] + [u for u in ups if u >= E11 and u > te])
            x = c1 if tend >= CLOSE else fill(sec, px, vol, tend, c1)
            out.append(dict(ticker=row.ticker, day=row.day, day1=d1, t_in=te, entry=e, close=row.close, ah_ret=row.ah_ret, y=100 * (1 - x / e), y16=100 * (1 - c1 / e)))
            if MC1: break                                    # mc = 1: the first setup only; mc = 0 (MC0=1): every setup, each its own trade
    return out
if __name__ == '__main__':
    A = pd.read_parquet('data/news/ah_spikers/pm_spikers.parquet').drop_duplicates(['ticker', 'day']); res = []
    with Pool(3) as p:
        for r in p.imap_unordered(day, [(d, g) for d, g in A.groupby('day1')], chunksize=8): res.extend(r)
    R = pd.DataFrame(res); R.to_parquet('data/news/ah_spikers/pm_nostop' + ('' if MC1 else '_mc0') + '.parquet', index=False)
    B1 = pd.read_parquet('data/news/ah_spikers/busts.parquet'); B2 = pd.read_parquet('data/news/ah_spikers/busts_pm.parquet')
    bad = set(B1[B1.n_bust >= 100][['ticker', 'day1']].itertuples(index=False, name=None)) | set(B2[B2.n_bust >= 100][['ticker', 'day1']].itertuples(index=False, name=None))
    R = R[[(t, d) not in bad for t, d in zip(R.ticker, R.day1)]].copy()
    R['dcl'] = 100 * (R.entry / R.close - 1); R['grp'] = np.where(R.ah_ret >= 0.2, 'AH ≥ +20 %', 'premarket only')
    R['era'] = np.select([R.day <= '2020-12-31', R.day <= '2023-12-31'], ['2016–20', '2021–23'], '2024–26')
    R['dbin'] = pd.cut(R.dcl, [50, 100, 150, 200, 300, 1e9], right=False, labels=['+50–100', '+100–150', '+150–200', '+200–300', '≥ +300'])
    def pf(x):
        x = np.asarray(x); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
    print(f'# §49am The distance from the close, NO stop ({"one leg a day" if MC1 else "mc = 0: every setup its own trade"}, entered before 12:00; {len(R):,} trades on {R.groupby(["ticker", "day"]).ngroups:,} days, busted days out)\n')
    for g, X in R.groupby('grp'):
        print(f'## {g}: {len(X):,} trades · mean {X.y.mean():+.2f} % · PF {pf(X.y):.2f} · worst {X.y.min():.0f} %\n')
        print('| distance | trades | mean % | PF | worst | CVaR 5 % | 2016–23 PF | 2024–26 PF · mean % (trades) | held to 16:00: mean · PF |\n|---|---|---|---|---|---|---|---|---|')
        for b, x in X.groupby('dbin', observed=True):
            q = x.y.quantile(0.05); o = x[x.era == '2024–26']; i = x[x.era != '2024–26']
            print(f'| {b} % | {len(x):,} | {x.y.mean():+.2f} | {pf(x.y):.2f} | {x.y.min():.0f} | {x.y[x.y <= q].mean():.1f} | {pf(i.y):.2f} | {pf(o.y):.2f} · {o.y.mean():+.2f} ({len(o)}) | '
                  f'{x.y16.mean():+.2f} · {pf(x.y16):.2f} |')
        print(f'\nSpearman ρ(distance, return): {X.y.corr(X.dcl, method="spearman"):+.3f} (2024–26 {X[X.era == "2024–26"].y.corr(X[X.era == "2024–26"].dcl, method="spearman"):+.3f})\n')
