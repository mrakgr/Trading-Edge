#!/usr/bin/env python3
r"""§49as — the WHOLE MARKET at 04:00–07:00, no gate, no universe filter (2026-12-25, user: "restrict our research to the 4-7 ET then for the sub-10% book …
I actually am curious whether shorting stocks below 10% or even 0% in the 4-7 ET timeframe would be profitable … we should look into and discover what lies there").
Every common stock / ADR on every D+1 (no split between D and D+1): the session-high short (k 3, continuity 90 %, stop z 3 sd ≤ +20 %, the 20 % cover cap, ≤ 8
re-entries, out at the 1st up-halt from 11:00 or 15:00) with ENTRIES ONLY BEFORE 07:00 and NO gate: every leg kept with its distance from D's official close.
Causal by construction: the only selection is the entry rule. A SQL prefilter (exact): only tickers with ≥ 162 bars in some 180 s window before 07:00 can set up.
The group: D's after-hours high ≥ +20 % over D's close (known at 20:00).
    cd research && python3 scripts/news/pm_early_all.py build > logs/news_pm_early_all.log 2>&1
    cd research && python3 scripts/news/pm_early_all.py > data/news/ah_spikers/pm_early_all.md 2>> logs/news_pm_early_all.log"""
import os, sys, glob, time
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
_b18 = list(sys.argv); sys.argv = ['x']
_c = open('scripts/news/ah_spikers_capcover.py').read(); exec(_c[_c.index('import os, sys'):_c.index("if __name__ == '__main__':")])
sys.argv = _b18
TAPE = 'data/intraday_1s_slim'; DAYS = sorted(os.path.basename(f)[:10] for f in glob.glob(f'{TAPE}/*.parquet')); PRV = dict(zip(DAYS[1:], DAYS[:-1]))
OUT = 'data/news/ah_spikers/pm_early_all_legs.parquet'
def legs_e(sec, px, vol, close1, ups, SU):
    tfree = 14400; L = []
    for th, hp, ts in SU:
        if ts < tfree: continue
        te = ts + 1
        if te >= 25200: break
        a = int(np.searchsorted(sec, ts - 180, side='right')); bb = int(np.searchsorted(sec, ts, side='right'))
        if bb - a < 162: continue
        e = fill(sec, px, vol, te, close1)
        lv, w = np.log(px[a:bb]), vol[a:bb]; mu = np.average(lv, weights=w); sd = np.sqrt(np.average((lv - mu) ** 2, weights=w))
        k0 = int(np.searchsorted(sec, te)); lvl = e * (1 + min(np.exp(3 * sd) - 1, 0.20))
        tend = min([S15] + [u for u in ups if u >= E11 and u > te])
        hit = np.nonzero((px[k0:] >= lvl) & (sec[k0:] < tend))[0]; x = None; tx = None
        if len(hit):
            r = cfill(sec, px, vol, int(sec[k0 + hit[0]]), lvl, 0.2, tend, close1)
            if r is not None: x, tx = r
        if x is None: x = close1 if tend >= CLOSE else fill(sec, px, vol, tend, close1)
        L.append(dict(leg=len(L) + 1, t_in=te, entry=e, y=100 * (1 - x / e)))
        if tx is None or len(L) > 8: break
        tfree = tx
    return L
REF = None
def init():
    global REF
    REF = pd.read_parquet('data/v2/ticker_reference.parquet')[['ticker', 'type']].drop_duplicates('ticker')
def job(d1):
    d0 = PRV.get(d1)
    if d0 is None: return []
    con = duckdb.connect(); con.execute("SET memory_limit='1200MB'"); con.execute("SET threads=2")
    C = con.execute(f"""WITH b AS (SELECT ticker, bucket FROM read_parquet('{TAPE}/{d1}.parquet') WHERE volume > 0 AND vwap > 0 AND bucket >= 14220 AND bucket < 25200),
                             w AS (SELECT ticker, count(*) OVER (PARTITION BY ticker ORDER BY bucket RANGE BETWEEN 179 PRECEDING AND CURRENT ROW) n FROM b)
                        SELECT ticker FROM w GROUP BY ticker HAVING max(n) >= 162""").df()
    if not len(C): return []
    tk = list(C.ticker)
    D = con.execute(f"""SELECT p.ticker, p.close, a.n AS n0, b.n AS n1 FROM 'data/v2/daily_prices.parquet' p
                        LEFT JOIN 'data/v2/daily_adjusted.parquet' a ON a.ticker = p.ticker AND CAST(a.date AS VARCHAR) = '{d0}'
                        LEFT JOIN 'data/v2/daily_adjusted.parquet' b ON b.ticker = p.ticker AND CAST(b.date AS VARCHAR) = '{d1}'
                        WHERE CAST(p.date AS VARCHAR) = '{d0}' AND p.ticker IN (SELECT unnest(?))""", [tk]).df().drop_duplicates('ticker')
    D = D[~((D.n0 != D.n1) & D.n0.notna() & D.n1.notna())].merge(REF, on='ticker', how='left'); D = D[D.type.isin(['CS', 'ADRC'])]
    if not len(D): return []
    AH = con.execute(f"""SELECT ticker, max(vwap) AS ah_hi FROM read_parquet('{TAPE}/{d0}.parquet') WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0
                         AND bucket >= 57600 AND bucket < 72000 GROUP BY ticker""", [list(D.ticker)]).df()
    D = D.merge(AH, on='ticker', how='left'); B = load(d1, D.ticker); out = []
    for row in D.itertuples():
        b = B[B.ticker == row.ticker]; sec, px, vol = b.bucket.values, b.vwap.values.astype(float), b.volume.values.astype(float)
        if len(sec) < 200: continue
        rth = (sec >= 34200) & (sec <= 57600); c1 = px[rth][-1] if rth.any() else px[-1]
        for L in legs_e(sec, px, vol, c1, upmarks(sec, px), setups(sec, px, 3)):
            out.append(dict(ticker=row.ticker, day1=d1, close=row.close, ah_ret=(row.ah_hi / row.close - 1) if np.isfinite(row.ah_hi) else np.nan, **L))
    return out
if __name__ == '__main__' and len(sys.argv) > 1 and sys.argv[1] == 'build':
    t0 = time.time(); res = []
    with Pool(3, initializer=init) as p:
        for i, r in enumerate(p.imap_unordered(job, DAYS[1:], chunksize=4)):
            res.extend(r)
            if i % 250 == 0: print(f'{i}/{len(DAYS) - 1} days, {len(res):,} legs, {time.time() - t0:.0f}s', flush=True)
    pd.DataFrame(res).to_parquet(OUT, index=False); print(f'wrote {len(res):,} legs, {time.time() - t0:.0f}s'); sys.exit(0)
if __name__ == '__main__':
    R = pd.read_parquet(OUT); bad = set()
    for f in glob.glob('data/news/ah_spikers/busts*.parquet'):
        Bx = pd.read_parquet(f); bad |= set(Bx[Bx.n_bust >= 100][['ticker', 'day1']].itertuples(index=False, name=None))
    R = R[[(t, d) not in bad for t, d in zip(R.ticker, R.day1)]].copy()
    R['dcl'] = 100 * (R.entry / R.close - 1); R['grp'] = np.where(R.ah_ret >= 0.2, 'AH', 'PM'); R['era'] = np.where(R.day1 >= '2024-01-01', '2024–26', '2016–23')
    def pf(x):
        x = np.asarray(x); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
    print(f'# §49as The whole market at 04:00–07:00, no gate ({len(R):,} legs on {R.groupby(["ticker", "day1"]).ngroups:,} ticker-days; busted days out where scanned)\n')
    edges = [-1e9, -10, 0, 10, 20, 30, 50, 100, 1e9]
    for g in ('AH', 'PM'):
        X = R[R.grp == g]; b = pd.cut(X.dcl, edges, right=False)
        print(f'## {g}\n\n| entry vs D\'s close | legs | ticker-days | mean % | PF | 2016–23 / 2024–26 PF | mean net of 1 % a leg | worst |\n|---|---|---|---|---|---|---|---|')
        for i, x in X.groupby(b, observed=True):
            lab = f'< {i.right:g} %' if i.left < -1e8 else (f'≥ +{i.left:g} %' if i.right > 1e8 else f'{i.left:+g}…{i.right:+g} %')
            print(f'| {lab} | {len(x):,} | {x.groupby(["ticker", "day1"]).ngroups:,} | {x.y.mean():+.2f} | {pf(x.y):.2f} | {pf(x.y[x.era == "2016–23"]):.2f} / {pf(x.y[x.era == "2024–26"]):.2f} | {x.y.mean() - 1:+.2f} | {x.y.min():.0f} |')
        print()
