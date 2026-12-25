#!/usr/bin/env python3
r"""§49af — the DISTANCE as a sizing feature, from yesterday's CLOSE vs from the 04:00 price (2026-12-25, user: "suppose we used the closing price of yesterday's
trading instead, so the after-hours spike is included as well. Would that work better than merely using the distance from the 4 ET price?").
The system: §49v's choice (k 3 · continuity 90 % · stop = entry × exp(3 sd) capped at +20 % · ≤ 8 re-entries · the 1st up-halt from 11:00 or 15:00) with §49ac's
20 % cover cap — leg by leg. Per leg: d04 = entry / the 04:00 $5k VWAP − 1 (§49r's feature), dcl = entry / D's regular close − 1 (the after-hours spike included),
and the day's ah_ret (the spike: the after-hours high / D's close − 1, known at 04:00). Busted days (n_bust ≥ 100) out.
    cd research && python3 scripts/news/ah_spikers_dist.py build > logs/news_ah_spikers_dist.log 2>&1
    cd research && python3 scripts/news/ah_spikers_dist.py > data/news/ah_spikers/dist.md 2>> logs/news_ah_spikers_dist.log"""
import os, sys
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
_b9 = list(sys.argv); sys.argv = ['x']
_c = open('scripts/news/ah_spikers_capcover.py').read(); exec(_c[_c.index('import os, sys'):_c.index("if __name__ == '__main__':")])
sys.argv = _b9
OUT = 'data/news/ah_spikers/dist_legs.parquet'
def legs_of(sec, px, vol, close1, ups, SU, c=0.2):
    tfree = 14400; L = []
    for th, hp, ts in SU:
        if ts < tfree: continue
        a = int(np.searchsorted(sec, ts - 180, side='right')); bb = int(np.searchsorted(sec, ts, side='right'))
        if bb - a < 162: continue
        lv, w = np.log(px[a:bb]), vol[a:bb]; mu = np.average(lv, weights=w); sd = np.sqrt(np.average((lv - mu) ** 2, weights=w))
        te = ts + 1; e = fill(sec, px, vol, te, close1); k0 = int(np.searchsorted(sec, te)); lvl = e * (1 + min(np.exp(3 * sd) - 1, 0.20))
        tend = min([S15] + [u for u in ups if u >= E11 and u > te])
        hit = np.nonzero((px[k0:] >= lvl) & (sec[k0:] < tend))[0]; x = None; tx = None
        if len(hit):
            r = cfill(sec, px, vol, int(sec[k0 + hit[0]]), lvl, c, tend, close1)
            if r is not None: x, tx = r
        if x is None: x = close1 if tend >= CLOSE else fill(sec, px, vol, tend, close1)
        L.append(dict(leg=len(L) + 1, t_in=te, entry=e, y=100 * (1 - x / e), stopped=tx is not None))
        if tx is None or len(L) > 8: break
        tfree = tx
    return L
def day(args):
    d1, G = args; B = load(d1, G.ticker); out = []
    for row in G.itertuples():
        b = B[B.ticker == row.ticker]; sec, px, vol = b.bucket.values, b.vwap.values.astype(float), b.volume.values.astype(float)
        if len(sec) < 30: continue
        p04 = fill(sec, px, vol, 14400, row.close1)
        for L in legs_of(sec, px, vol, row.close1, upmarks(sec, px), setups(sec, px, 3)):
            out.append(dict(ticker=row.ticker, day=row.day, day1=d1, p04=p04, close0=row.close, ah_ret=row.ah_ret, **L))
    return out
if __name__ == '__main__' and len(sys.argv) > 1 and sys.argv[1] == 'build':
    A = book(); res = []
    with Pool(3) as p:
        for r in p.imap_unordered(day, [(d, g) for d, g in A.groupby('day1')], chunksize=8): res.extend(r)
    pd.DataFrame(res).to_parquet(OUT, index=False); print(f'wrote {len(res):,} legs'); sys.exit(0)
if __name__ == '__main__':
    R = pd.read_parquet(OUT)
    Bu = pd.read_parquet('data/news/ah_spikers/busts.parquet'); bad = set(Bu[Bu.n_bust >= 100][['ticker', 'day1']].itertuples(index=False, name=None))
    R = R[[(t, d) not in bad for t, d in zip(R.ticker, R.day1)]].copy()
    R['d04'] = 100 * (R.entry / R.p04 - 1); R['dcl'] = 100 * (R.entry / R.close0 - 1); R['ah'] = 100 * R.ah_ret
    R['era'] = np.select([R.day <= '2020-12-31', R.day <= '2023-12-31'], ['2016–20', '2021–23'], '2024–26')
    def pf(x):
        x = np.asarray(x); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
    print(f'# §49af The distance from yesterday\'s close vs from 04:00, as a sizing feature ({len(R):,} legs on {R.groupby(["ticker", "day"]).ngroups:,} days, busted days out)\n')
    print(f'Spearman ρ with the leg\'s return: d04 {R.y.corr(R.d04, method="spearman"):+.3f} · dcl {R.y.corr(R.dcl, method="spearman"):+.3f} · '
          f'ah_ret {R.y.corr(R.ah, method="spearman"):+.3f}; d04 vs dcl {R.d04.corr(R.dcl, method="spearman"):+.3f}\n')
    for name, col, edges in (('entry vs 04:00 (d04)', 'd04', [-100, 0, 25, 50, 100, 1e9]),
                             ('entry vs yesterday\'s close (dcl)', 'dcl', [-100, 50, 100, 150, 200, 300, 1e9]),
                             ('the after-hours spike (ah_ret)', 'ah', [50, 75, 100, 150, 200, 1e9])):
        R['bin'] = pd.cut(R[col], edges, right=False)
        print(f'## {name}\n\n| bin % | legs | mean % | PF | worst leg | 2016–20 / 2021–23 / 2024–26 PF (legs) |\n|---|---|---|---|---|---|')
        for b, g in R.groupby('bin', observed=True):
            print(f'| {b.left:g}…{"" if b.right > 1e8 else f"{b.right:g}"} | {len(g):,} | {g.y.mean():+.2f} | {pf(g.y):.2f} | {g.y.min():.0f} | '
                  + ' / '.join(f'{pf(g.y[g.era == e]):.2f} ({(g.era == e).sum()})' for e in ('2016–20', '2021–23', '2024–26')) + ' |')
        print()
    # sizing: weights = PF − 1 of the bin (fit 2016–23, applied to every leg), normalised to mean 1 over the legs; day sums
    print('## Sized by the bin\'s PF − 1, fitted on 2016–23 (out of sample: 2024–26), normalised to a mean weight of 1\n')
    print('| weights by | Σ % all | PF all | worst day | CVaR 1 % (days) | 2024–26 Σ % · PF · worst day |\n|---|---|---|---|---|---|')
    def report(lab, w):
        R['w'] = w / w.mean(); D = R.assign(z=R.w * R.y).groupby(['ticker', 'day']).agg(z=('z', 'sum'), era=('era', 'first'))
        q = D.z.quantile(0.01); o = D[D.era == '2024–26'].z
        print(f'| {lab} | {D.z.sum():,.0f} | {pf(D.z):.2f} | {D.z.min():.0f} | {D.z[D.z <= q].mean():.1f} | {o.sum():,.0f} · {pf(o):.2f} · {o.min():.0f} |')
    report('equal (none)', pd.Series(1.0, index=R.index))
    for col, edges in (('d04', [-100, 0, 25, 50, 100, 1e9]), ('dcl', [-100, 50, 100, 150, 200, 300, 1e9]), ('ah', [50, 75, 100, 150, 200, 1e9])):
        b = pd.cut(R[col], edges, right=False); ins = R.era != '2024–26'
        f = R[ins].groupby(b[ins], observed=True).y.apply(lambda x: max(pf(x) - 1, 0.05))
        report(col, b.map(f).astype(float).fillna(f.mean()))
    # the two together: d04 within dcl terciles
    R['t_cl'] = pd.qcut(R.dcl, 3, labels=['dcl lo', 'dcl mid', 'dcl hi']); R['t_04'] = pd.qcut(R.d04, 3, labels=['d04 lo', 'd04 mid', 'd04 hi'])
    T = R.groupby(['t_cl', 't_04'], observed=True).y.agg(lambda x: f'{pf(x):.2f} ({len(x)})').unstack()
    print('\n## PF (legs) by tercile: yesterday\'s close (rows) × 04:00 (columns)\n'); print(T.to_markdown())
    q = R.dcl.quantile([1 / 3, 2 / 3]).round(0).tolist(); q4 = R.d04.quantile([1 / 3, 2 / 3]).round(0).tolist()
    print(f'\n(tercile edges: dcl {q} %, d04 {q4} %)')
