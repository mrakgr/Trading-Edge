#!/usr/bin/env python3
r"""§49v (2) — the z-stop's legs by their STANDARD DEVIATION (2026-12-24, user: "do a breakdown on the standard deviation value. If the entry price falls a lot since the
high that might lead to the stops being very high"). z 3 sd · 8 re-entries (§49v) leg by leg: sd (the VW s.d. of ln price over the 3 minutes since the high), the drop from
the high to the entry, the stop's distance over the entry; then the stop CAPPED at the entry + 10 / 15 / 20 / 25 %, and setups SKIPPED when the stop would be > 20 / 30 %.
Busted days (POM 11-27, BIYA 10-07; the bust scan's list when present) excluded.
    cd research && python3 scripts/news/ah_spikers_zlegs.py > data/news/ah_spikers/zlegs.md 2> logs/news_ah_spikers_zlegs.log"""
import os, sys
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
_b1 = list(sys.argv); sys.argv = ['x']
_h = open('scripts/news/ah_spikers_hi.py').read(); exec(_h[:_h.rindex("if len(sys.argv) > 1 and sys.argv[1] == 'build':\n    t0")])
sys.argv = _b1
VAR = [('z 3 sd', None, None)] + [(f'z 3 sd ∧ entry +{c} %', c / 100, None) for c in (10, 15, 20, 25)] + [(f'z 3 sd, skip if the stop > {s} %', None, s / 100) for s in (20, 30)] + \
      [(f'z 4 sd ∧ entry +{c} %', c / 100, None) for c in (15, 20)]
def run(sec, px, vol, close, ups, SU, k, cap, skip, log):
    tfree = 14400; legs = []
    for th, hp, ts in SU:
        if ts < tfree: continue
        a = int(np.searchsorted(sec, ts - 180, side='right')); bb = int(np.searchsorted(sec, ts, side='right'))
        if bb - a < 162: continue
        lv, w = np.log(px[a:bb]), vol[a:bb]; mu = np.average(lv, weights=w); sd = np.sqrt(np.average((lv - mu) ** 2, weights=w))
        dist = np.exp(k * sd) - 1
        if skip is not None and dist > skip: continue
        te = ts + 1; e = fill(sec, px, vol, te, close); k0 = int(np.searchsorted(sec, te))
        d = dist if cap is None else min(dist, cap); lvl = e * (1 + d)
        hit = np.nonzero(px[k0:] >= lvl)[0]; tst = int(sec[k0 + hit[0]]) + 1 if len(hit) else 10 ** 9
        tend = min([S15] + [u for u in ups if u >= E11 and u > te])
        if tst < tend: y = 100 * (1 - fill(sec, px, vol, tst, close) / e); stopped = True; tfree = tst
        else: y = 100 * (1 - (close if tend >= CLOSE else fill(sec, px, vol, tend, close)) / e); stopped = False
        legs.append(y)
        if log is not None: log.append(dict(sd=sd, drop=e / hp - 1, dist=d, y=y, stopped=stopped))
        if not stopped or len(legs) > 8: break
    return (sum(legs), len(legs), min(legs)) if legs else (np.nan, 0, np.nan)
def day(args):
    d1, G = args
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    B = con.execute(f"SELECT ticker, bucket, vwap, volume FROM 'data/intraday_1s_slim/{d1}.parquet' WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0 "
                    f"AND bucket >= {PM0} AND bucket < {CLOSE} ORDER BY ticker, bucket", [list(G.ticker)]).df()
    days, legs = [], []
    for row in G.itertuples():
        b = B[B.ticker == row.ticker]; sec, px, vol = b.bucket.values, b.vwap.values.astype(float), b.volume.values.astype(float)
        if len(sec) < 30: continue
        ups = upmarks(sec, px); SU = setups(sec, px, 3); r = dict(ticker=row.ticker, day=row.day, day1=d1, px_0400=row.px_0400)
        for i, (lab, cap, skip) in enumerate(VAR):
            log = [] if i == 0 else None
            r[lab], r[lab + '_n'], r[lab + '_leg'] = run(sec, px, vol, row.close1, ups, SU, 4.0 if lab.startswith('z 4') else 3.0, cap, skip, log)
            if log: legs += [dict(ticker=row.ticker, day=row.day, day1=d1, px_0400=row.px_0400, **x) for x in log]
        days.append(r)
    return days, legs
if __name__ == '__main__':
    A = book(); D, L = [], []
    with Pool(3) as p:
        for dd, ll in p.imap_unordered(day, [(d, g) for d, g in A.groupby('day1')], chunksize=8): D += dd; L += ll
    D, L = pd.DataFrame(D), pd.DataFrame(L)
    bust = [('POM', '2026-11-27'), ('BIYA', '2026-10-07')]
    if os.path.exists('data/news/ah_spikers/busts.parquet'):
        Bu = pd.read_parquet('data/news/ah_spikers/busts.parquet'); bust += list(Bu[Bu.n_bust >= 100][['ticker', 'day1']].itertuples(index=False, name=None))
    bk = set(bust); D = D[[(t, d) not in bk for t, d in zip(D.ticker, D.day1)]]; L = L[[(t, d) not in bk for t, d in zip(L.ticker, L.day1)]]
    D.to_parquet('data/news/ah_spikers/zlegs_days.parquet', index=False); L.to_parquet('data/news/ah_spikers/zlegs.parquet', index=False)
    def pf(x):
        x = x.dropna(); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
    def cvar(x): x = x.dropna(); q = x.quantile(0.01); return x[x <= q].mean()
    print(f'# §49v (2) The z 3 sd · 8 stop leg by leg ({len(L):,} legs; {len(set(bust))} busted days out)\n')
    print(f'sd (VW, ln price, 3 min): median {L.sd.median():.4f} (p90 {L.sd.quantile(.9):.4f}, p99 {L.sd.quantile(.99):.4f}); the stop over the entry: median {100 * L.dist.median():.1f} %, '
          f'p90 {100 * L.dist.quantile(.9):.1f} %, p99 {100 * L.dist.quantile(.99):.1f} %; corr(sd, the drop from the high) {L.sd.corr(L["drop"]):+.2f}\n')
    for col, bins, lab, fmt in (('dist', [0, .05, .1, .15, .2, .3, 9], 'the stop over the entry (3 sd)', lambda x: f'{100*x.left:.0f}–{100*x.right:.0f} %' if x.right < 9 else f'≥ {100*x.left:.0f} %'),
                                ('drop', [-9, -.3, -.2, -.1, -.05, 0, 9], 'the entry vs the high', lambda x: f'{100*x.left:.0f} … {100*x.right:.0f} %' if -9 < x.left and x.right < 9 else (f'< {100*x.right:.0f} %' if x.left <= -9 else f'≥ {100*x.left:.0f} %'))):
        print(f'## Legs by {lab}\n\n| bin | legs | mean | PF | stopped | worst leg | the stopped legs\' mean |\n|---|---|---|---|---|---|---|')
        for b, g in L.groupby(pd.cut(L[col], bins, right=False), observed=True):
            print(f'| {fmt(b)} | {len(g):,} | {g.y.mean():+.2f} % | {pf(g.y):.2f} | {g.stopped.mean():.0%} | {g.y.min():.0f} | {g.y[g.stopped].mean():+.1f} % |')
        print()
    print('## The stop capped / the wide setups skipped (a day = the sum of its legs; ≤ 8 re-entries)\n')
    print('| variant | legs | Σ % | PF | worst day | worst leg | CVaR 1 % | net PF 0.3 / 1 % | ≥ $1: Σ · PF |\n|---|---|---|---|---|---|---|---|---|')
    for lab, _, _ in VAR:
        m = D[lab].notna(); y = D.loc[m, lab]; n = D.loc[m, lab + '_n']; f1 = m & (D.px_0400 >= 1)
        print(f'| {lab} | {n.sum():,} | {y.sum():,.0f} | {pf(y):.2f} | {y.min():.0f} | {D.loc[m, lab + "_leg"].min():.0f} | {cvar(y):.1f} | {pf(y - 0.3 * n):.2f} / {pf(y - n):.2f} | {D.loc[f1, lab].sum():,.0f} · {pf(D.loc[f1, lab]):.2f} |')
