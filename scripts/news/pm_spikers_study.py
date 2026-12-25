#!/usr/bin/env python3
r"""§49an — the premarket spike fade split by group (AH = yesterday's after-hours spike ≥ +20 %; PM = premarket only), four tests (2026-12-25, user: "run all three
tests. Also I'd like to test the BJZZ feature that the FlushFader has on these systems"). The system: §49ak's (k 3, continuity 90 %, the +50 % gate, entries before
12:00, stop = entry × exp(3 sd) capped at +S, ≤ 8 re-entries, the 20 % cover cap, out at the 1st up-halt from 11:00 or 15:00).
  (1) RE-ENTRY CAPS: at most 1 / 2 / 3 / 5 / 9 legs a day (exact: a leg follows only its predecessor's stop, so a cap truncates the day's sequence).
  (2) SIZING by the leg number and the entry window (04:00–07:00 vs later), weights fitted on 2016–23, applied to 2024–26.
  (3) WIDER STOPS: S = 20 % (now) / 30 % / 50 %.
  (4) BJZZ RETAIL SHARE at each leg's entry (buildup_trips_retail.py's rule, FlushFader's live gate): the retail volume (TRF prints, exchange 4, sub-penny
      Z = (100·price) mod 1 in (0.6, 1) or (0, 0.4)) / all volume, over the clock span of the last 1,200 present 1 s bars up to the entry second, from the
      bulk trades (the FlushFader exclusion list of conditions).
Busted days out (busts.parquet + busts_pm.parquet, ≥ 100).
    cd research && python3 scripts/news/pm_spikers_study.py build > logs/news_pm_spikers_study.log 2>&1
    cd research && python3 scripts/news/pm_spikers_study.py > data/news/ah_spikers/pm_study.md 2>> logs/news_pm_spikers_study.log"""
import os, sys, time, datetime, zoneinfo
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
_b16 = list(sys.argv); sys.argv = ['x']
_c = open('scripts/news/ah_spikers_capcover.py').read(); exec(_c[_c.index('import os, sys'):_c.index("if __name__ == '__main__':")])
sys.argv = _b16
NY = zoneinfo.ZoneInfo('America/New_York'); EXCL = "[2, 7, 10, 13, 20, 21, 22, 29, 32, 52, 53, 8, 15, 19]::UTINYINT[]"
SS = (0.20, 0.30, 0.50); OUT = 'data/news/ah_spikers/pm_study_legs.parquet'
def legs_s(sec, px, vol, close1, close0, ups, SU, S):
    tfree = 14400; L = []
    for th, hp, ts in SU:
        if ts < tfree: continue
        te = ts + 1
        if te >= 43200: break
        a = int(np.searchsorted(sec, ts - 180, side='right')); bb = int(np.searchsorted(sec, ts, side='right'))
        if bb - a < 162: continue
        e = fill(sec, px, vol, te, close1)
        if e < close0 * 1.5: continue
        lv, w = np.log(px[a:bb]), vol[a:bb]; mu = np.average(lv, weights=w); sd = np.sqrt(np.average((lv - mu) ** 2, weights=w))
        k0 = int(np.searchsorted(sec, te)); lvl = e * (1 + min(np.exp(3 * sd) - 1, S))
        tend = min([S15] + [u for u in ups if u >= E11 and u > te])
        hit = np.nonzero((px[k0:] >= lvl) & (sec[k0:] < tend))[0]; x = None; tx = None
        if len(hit):
            r = cfill(sec, px, vol, int(sec[k0 + hit[0]]), lvl, 0.2, tend, close1)
            if r is not None: x, tx = r
        if x is None: x = close1 if tend >= CLOSE else fill(sec, px, vol, tend, close1)
        L.append(dict(leg=len(L) + 1, t_in=te, entry=e, y=100 * (1 - x / e), i_in=k0))
        if tx is None or len(L) > 8: break
        tfree = tx
    return L
def day(args):
    d1, G = args; B = load(d1, G.ticker)
    y, m, dd = map(int, d1.split('-')); base = int(datetime.datetime(y, m, dd, tzinfo=NY).timestamp() * 1e9)
    f = f'data/bulk/trades/{d1}.parquet'
    if not os.path.exists(f): f = f'/mnt/d/trading-edge-bulk/trades/{d1}.parquet'
    T = None
    if os.path.exists(f):
        con = duckdb.connect(); con.execute("SET threads=2; SET memory_limit='1500MB'")
        T = con.execute(f"""SELECT ticker, sip_timestamp ts, price, size, exchange = 4 trf FROM read_parquet('{f}') WHERE ticker IN (SELECT unnest(?)) AND size > 0
                            AND NOT list_has_any(conditions, {EXCL}) AND sip_timestamp >= {base + 14400 * 10**9} AND sip_timestamp < {base + 43200 * 10**9}
                            ORDER BY ticker, sip_timestamp""", [list(G.ticker.unique())]).df(); con.close()
        z = np.round(T.price.to_numpy() * 100 % 1, 4)
        T['r'] = (T.trf & (((z > 0.6) & (z < 1.0)) | ((z > 0) & (z < 0.4)))).astype(float)
        T = {t: (g.ts.to_numpy(np.int64), np.cumsum(g['size'].to_numpy(float)), np.cumsum(g['size'].to_numpy(float) * g.r.to_numpy())) for t, g in T.groupby('ticker')}
    out = []
    for row in G.itertuples():
        b = B[B.ticker == row.ticker]; sec, px, vol = b.bucket.values, b.vwap.values.astype(float), b.volume.values.astype(float)
        if len(sec) < 30: continue
        c1 = row.close1 if np.isfinite(row.close1) else px[-1]; ups = upmarks(sec, px); SU = setups(sec, px, 3)
        for S in SS:
            for L in legs_s(sec, px, vol, c1, row.close, ups, SU, S):
                rs = np.nan
                if S == 0.20 and T is not None and row.ticker in T:
                    j = L['i_in']; s0 = sec[max(0, j - 1200)]; ts, cq, cr = T[row.ticker]
                    a = np.searchsorted(ts, base + int(s0 * 1e9), 'left'); e2 = np.searchsorted(ts, base + int(L['t_in'] * 1e9), 'left')
                    tot = cq[e2 - 1] - (cq[a - 1] if a > 0 else 0.0) if e2 > a else 0.0
                    rv = cr[e2 - 1] - (cr[a - 1] if a > 0 else 0.0) if e2 > a else 0.0
                    rs = rv / tot if tot > 0 else np.nan
                out.append(dict(ticker=row.ticker, day=row.day, day1=d1, S=S, close=row.close, ah_ret=row.ah_ret, rshare=rs, **{k: v for k, v in L.items() if k != 'i_in'}))
    return out
if __name__ == '__main__' and len(sys.argv) > 1 and sys.argv[1] == 'build':
    t0 = time.time(); A = pd.read_parquet('data/news/ah_spikers/pm_spikers.parquet').drop_duplicates(['ticker', 'day']); res = []
    with Pool(3) as p:
        for i, r in enumerate(p.imap_unordered(day, [(d, g) for d, g in A.groupby('day1')], chunksize=4)):
            res.extend(r)
            if i % 300 == 0: print(f'{i} days, {time.time() - t0:.0f}s', flush=True)
    pd.DataFrame(res).to_parquet(OUT, index=False); print(f'wrote {len(res):,} legs, {time.time() - t0:.0f}s'); sys.exit(0)
if __name__ == '__main__':
    R = pd.read_parquet(OUT)
    B1 = pd.read_parquet('data/news/ah_spikers/busts.parquet'); B2 = pd.read_parquet('data/news/ah_spikers/busts_pm.parquet')
    bad = set(B1[B1.n_bust >= 100][['ticker', 'day1']].itertuples(index=False, name=None)) | set(B2[B2.n_bust >= 100][['ticker', 'day1']].itertuples(index=False, name=None))
    R = R[[(t, d) not in bad for t, d in zip(R.ticker, R.day1)]].copy()
    R['grp'] = np.where(R.ah_ret >= 0.2, 'AH', 'PM'); R['era'] = np.select([R.day <= '2020-12-31', R.day <= '2023-12-31'], ['2016–20', '2021–23'], '2024–26')
    R['dcl'] = 100 * (R.entry / R.close - 1); R['early'] = R.t_in < 25200
    def pf(x):
        x = np.asarray(x); x = x[np.isfinite(x)]; g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
    def dayline(lab, X, w=None):
        X = X.assign(z=X.y * (1.0 if w is None else w)); D = X.groupby(['ticker', 'day']).agg(z=('z', 'sum'), n=('z', 'size'), era=('era', 'first'))
        q = D.z.quantile(0.01); o = D[D.era == '2024–26']
        return (f'| {lab} | {len(D):,} | {int(D.n.sum()):,} | {D.z.sum():,.0f} | {pf(D.z):.2f} | {pf(D.z - D.n):.2f} | {D.z.min():.0f} | {D.z[D.z <= q].mean():.1f} | '
                + ' / '.join(f'{pf(D.z[D.era == e]):.2f}' for e in ('2016–20', '2021–23', '2024–26')) + f' | {o.z.sum():,.0f} |')
    HD = '| variant | days | legs | Σ % | PF (days) | net PF at 1 % a leg | worst day | CVaR 1 % | 2016–20 / 2021–23 / 2024–26 PF | 2024–26 Σ % |\n|---|---|---|---|---|---|---|---|---|---|'
    B = R[R.S == 0.20]
    print(f'# §49an The premarket spike fade by group: re-entry caps, leg × window sizing, wider stops, retail share ({B.groupby(["ticker", "day"]).ngroups:,} days)\n')
    print('## (1) Re-entry caps (at most N legs a day)\n'); print(HD)
    for g in ('AH', 'PM'):
        for N in (1, 2, 3, 5, 9): print(dayline(f'{g}, ≤ {N} legs', B[(B.grp == g) & (B.leg <= N)]))
    print('\n## (2) PF (legs) by leg number × entry window\n')
    for g in ('AH', 'PM'):
        X = B[B.grp == g]
        T = X.groupby([np.minimum(X.leg, 5), X.early.map({True: '04:00–07:00', False: '07:00–12:00'})]).y.agg(lambda v: f'{pf(v):.2f} ({len(v)})').unstack()
        T.index = [f'leg {i}' if i < 5 else 'leg 5+' for i in T.index]; print(f'**{g}**\n'); print(T.to_markdown(), '\n')
    print('**Sized by (leg 1 / 2 / 3+) × (04:00–07:00 / later) [× the distance band for AH], each cell PF − 1 fitted on 2016–23, mean weight 1** — the day lines\n'); print(HD)
    for g in ('AH', 'PM'):
        X = B[B.grp == g].copy(); X['lk'] = np.minimum(X.leg, 3).astype(str) + np.where(X.early, 'e', 'l')
        if g == 'AH': X['lk'] = X.lk + pd.cut(X.dcl, [50, 100, 150, 200, 1e9], right=False, labels=['a', 'b', 'c', 'd']).astype(str)
        ins = X.era != '2024–26'; f = X[ins].groupby('lk').y.apply(lambda v: max(pf(v) - 1, 0.05) if len(v) >= 30 else np.nan)
        w = X.lk.map(f).astype(float); w = w.fillna(np.nanmean(f.values)); w = w / w.mean()
        print(dayline(f'{g}, equal', X)); print(dayline(f'{g}, sized', X, w))
    print('\n## (3) Wider stops (the stop\'s own cap S)\n'); print(HD)
    for g in ('AH', 'PM'):
        for S in SS: print(dayline(f'{g}, S = {int(S * 100)} %', R[(R.S == S) & (R.grp == g)]))
    print('\n## (4) The BJZZ retail share at the entry (last 1,200 present 1 s bars), quintiles by group (PF per leg; 2024–26)\n')
    for g in ('AH', 'PM'):
        X = B[(B.grp == g) & B.rshare.notna()].copy(); X['q'] = pd.qcut(X.rshare.rank(method='first'), 5, labels=['q1', 'q2', 'q3', 'q4', 'q5'])   # by rank: many 0 shares
        print(f'{g}: share = 0 on {(X.rshare == 0).mean():.0%} of legs; by year: ' + ', '.join(f"{y} {v:.0%}" for y, v in (X.rshare == 0).groupby(X.day.str[:4]).mean().items()))
        edges = X.rshare.quantile([.2, .4, .6, .8]).round(3).tolist()
        print(f'**{g}** ({len(X):,} legs with trades; median {X.rshare.median():.3f}; edges {edges}; FlushFader\'s gate 0.153)\n')
        print('| quintile (range) | legs | mean % | PF | 2016–23 / 2024–26 PF | PF at entry ≥ +100 % above the close | PF leg 1 / re-entries |\n|---|---|---|---|---|---|---|')
        for q, x in X.groupby('q', observed=True):
            print(f'| {q} ({x.rshare.min():.3f}–{x.rshare.max():.3f}) | {len(x):,} | {x.y.mean():+.2f} | {pf(x.y):.2f} | {pf(x.y[x.era != "2024–26"]):.2f} / {pf(x.y[x.era == "2024–26"]):.2f} | {pf(x.y[x.dcl >= 100]):.2f} | '
                  f'{pf(x.y[x.leg == 1]):.2f} / {pf(x.y[x.leg > 1]):.2f} |')
        lo = X[X.rshare < 0.153]; print(f'\nbelow FlushFader\'s 0.153: {len(lo):,} legs, PF {pf(lo.y):.2f} (the rest {pf(X[X.rshare >= 0.153].y):.2f})\n')
