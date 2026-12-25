#!/usr/bin/env python3
r"""§49at — the session-high short on the WHOLE MARKET, no gate, entries 04:00–12:00 (2026-12-25, user: "Instead of building the 10% universe, let's build the no-gate
universe … we'll be able to filter it down to the 10% universe posthoc"). Every common stock / ADR on every D+1 (no split between D and D+1): §49ak's system
(k 3, continuity 90 %, stop z 3 sd ≤ +20 %, the 20 % cover cap, ≤ 8 re-entries, out at the 1st up-halt from 11:00 or 15:00, entries before 12:00) with NO gate.
Causal: the only selection is the entry rule (an exact SQL prefilter: ≥ 162 bars in some 180 s window before 12:00). ⚠ A post-hoc gate on these legs approximates
a gate inside the rule (a skipped leg moves the later ones); rerun a chosen gate exactly on its subset.
Kept: the RAW legs with an entry ≥ +5 % over D's close or before 07:00 (pm_all_legs.parquet); every leg AGGREGATED by (year, group, entry window, distance band,
D's $ volume tier): n, Σ y, Σ gains, Σ losses (pm_all_agg.parquet). Group: D's after-hours high ≥ +20 % over D's official close.
    cd research && python3 scripts/news/pm_all.py build > logs/news_pm_all.log 2>&1"""
import os, sys, glob, time
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
_b19 = list(sys.argv); sys.argv = ['x']
_c = open('scripts/news/ah_spikers_capcover.py').read(); exec(_c[_c.index('import os, sys'):_c.index("if __name__ == '__main__':")])
sys.argv = _b19
TAPE = 'data/intraday_1s_slim'; DAYS = sorted(os.path.basename(f)[:10] for f in glob.glob(f'{TAPE}/*.parquet')); PRV = dict(zip(DAYS[1:], DAYS[:-1]))
NOSTOP = os.environ.get('NOSTOP') == '1'; LONG = os.environ.get('LONG') == '1'
SUF = ('_ns' if NOSTOP else '') + ('_long' if LONG else '')   # LONG (§49au, user: "try the inverse of this system which would be a long side system"): buy a session LOW that stands 3 min   # NOSTOP (user: "We can look into it without using stops first"): every setup its own trade (mc = 0), no stop — a post-hoc gate is then EXACT
DB = [-1e9, -10, -5, 0, 5, 10, 20, 30, 50, 100, 1e9]; WB = [14400, 25200, 34200, 36000, 39600, 43200]; TB = [0, 1e6, 1e7, 1e8, 1e18]
def setups_low(sec, px, k):
    """the mirror of setups(): every session LOW that stands k minutes, in time order"""
    rm = np.minimum.accumulate(px); prev = np.concatenate([[np.inf], rm[:-1]]); nl = np.nonzero(px < prev)[0]
    th = sec[nl]; nxt = np.concatenate([th[1:], [10 ** 9]]); ok = (nxt - th) > 60 * k
    return [(int(th[i]), float(px[nl[i]]), int(th[i]) + 60 * k) for i in np.nonzero(ok)[0] if th[i] + 60 * k <= LAST_IN]
def downmarks(sec, px):
    """the mirror of upmarks(): the reopen seconds of the session pauses ≥ 240 s after a ≤ −5 % 5-minute move"""
    m = (sec >= OPEN) & (sec < CLOSE); i = np.nonzero(m)[0]; out = []
    if len(i) < 2: return out
    g = np.diff(sec[i])
    for kk in np.nonzero(g >= 240)[0]:
        b, a = i[kk], i[kk + 1]; j = np.searchsorted(sec, sec[b] - 300, side='right') - 1
        if px[b] <= (px[j] if j >= 0 else px[0]) * 0.95: out.append(int(sec[a]))
    return out
def legs_ns(sec, px, vol, close1, ups, SU):
    L = []
    for th, hp, ts in SU:
        te = ts + 1
        if te >= 43200: break
        a = int(np.searchsorted(sec, ts - 180, side='right')); bb = int(np.searchsorted(sec, ts, side='right'))
        if bb - a < 162: continue
        e = fill(sec, px, vol, te, close1); tend = min([S15] + [u for u in ups if u >= E11 and u > te])
        x = close1 if tend >= CLOSE else fill(sec, px, vol, tend, close1)
        L.append((len(L) + 1, te, e, 100 * ((x / e - 1) if LONG else (1 - x / e))))
    return L
def legs_n(sec, px, vol, close1, ups, SU):
    tfree = 14400; L = []
    for th, hp, ts in SU:
        if ts < tfree: continue
        te = ts + 1
        if te >= 43200: break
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
        L.append((len(L) + 1, te, e, 100 * (1 - x / e)))
        if tx is None or len(L) > 8: break
        tfree = tx
    return L
REF = None
def init():
    global REF
    REF = pd.read_parquet('data/v2/ticker_reference.parquet')[['ticker', 'type']].drop_duplicates('ticker')
def job(d1):
    d0 = PRV.get(d1)
    if d0 is None: return [], []
    con = duckdb.connect(); con.execute("SET memory_limit='1500MB'"); con.execute("SET threads=2")
    C = con.execute(f"""WITH b AS (SELECT ticker, bucket FROM read_parquet('{TAPE}/{d1}.parquet') WHERE volume > 0 AND vwap > 0 AND bucket >= 14220 AND bucket < 43200),
                             w AS (SELECT ticker, count(*) OVER (PARTITION BY ticker ORDER BY bucket RANGE BETWEEN 179 PRECEDING AND CURRENT ROW) n FROM b)
                        SELECT ticker FROM w GROUP BY ticker HAVING max(n) >= 162""").df()
    if not len(C): return [], []
    D = con.execute(f"""SELECT p.ticker, p.close, p.close * p.volume AS dv0, a.n AS n0, b.n AS n1 FROM 'data/v2/daily_prices.parquet' p
                        LEFT JOIN 'data/v2/daily_adjusted.parquet' a ON a.ticker = p.ticker AND CAST(a.date AS VARCHAR) = '{d0}'
                        LEFT JOIN 'data/v2/daily_adjusted.parquet' b ON b.ticker = p.ticker AND CAST(b.date AS VARCHAR) = '{d1}'
                        WHERE CAST(p.date AS VARCHAR) = '{d0}' AND p.ticker IN (SELECT unnest(?))""", [list(C.ticker)]).df().drop_duplicates('ticker')
    D = D[~((D.n0 != D.n1) & D.n0.notna() & D.n1.notna()) & (D.close > 0)].merge(REF, on='ticker', how='left'); D = D[D.type.isin(['CS', 'ADRC'])]
    if not len(D): return [], []
    AH = con.execute(f"""SELECT ticker, {'min' if LONG else 'max'}(vwap) AS ah_hi FROM read_parquet('{TAPE}/{d0}.parquet') WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0
                         AND bucket >= 57600 AND bucket < 72000 GROUP BY ticker""", [list(D.ticker)]).df()
    D = D.merge(AH, on='ticker', how='left').set_index('ticker')
    B = con.execute(f"SELECT ticker, bucket, vwap, volume FROM read_parquet('{TAPE}/{d1}.parquet') WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0 "
                    f"AND bucket >= {PM0} AND bucket < {CLOSE} ORDER BY ticker, bucket", [list(D.index)]).df(); con.close()
    tk = B.ticker.to_numpy(); cut = np.nonzero(tk[1:] != tk[:-1])[0] + 1; starts = np.concatenate([[0], cut]); ends = np.concatenate([cut, [len(tk)]])
    S, P, V = B.bucket.to_numpy(), B.vwap.to_numpy(float), B.volume.to_numpy(float)
    raw, agg = [], {}
    yr = int(d1[:4])
    for a0, a1 in zip(starts, ends):
        t = tk[a0]; sec, px, vol = S[a0:a1], P[a0:a1], V[a0:a1]
        if len(sec) < 200: continue
        r = D.loc[t]; c0 = float(r.close); ah = (r.ah_hi / c0 - 1) if np.isfinite(r.ah_hi) else np.nan; grp = ('AH' if ah <= -0.2 else 'PM') if LONG else ('AH' if ah >= 0.2 else 'PM')
        rth = (sec >= 34200) & (sec <= 57600); c1 = px[rth][-1] if rth.any() else px[-1]
        tier = int(np.searchsorted(TB, r.dv0, side='right') - 1) if np.isfinite(r.dv0) else -1
        for leg, te, e, y in (legs_ns if NOSTOP else legs_n)(sec, px, vol, c1, (downmarks if LONG else upmarks)(sec, px), (setups_low if LONG else setups)(sec, px, 3)):
            dcl = 100 * (e / c0 - 1)
            if (dcl <= -5 if LONG else dcl >= 5) or te < 25200: raw.append((t, d1, leg, te, e, c0, ah, float(r.dv0), y))
            k = (yr, grp, int(np.searchsorted(WB, te, side='right') - 1), int(np.searchsorted(DB, dcl, side='right') - 1), tier)
            s = agg.get(k)
            if s is None: s = agg[k] = [0, 0.0, 0.0, 0.0]
            s[0] += 1; s[1] += y; s[2] += max(y, 0.0); s[3] += min(y, 0.0)
    return raw, [(*k, *v) for k, v in agg.items()]
if __name__ == '__main__' and len(sys.argv) > 2 and sys.argv[1] == 'test':
    init(); t = time.time(); raw, agg = job(sys.argv[2]); print(len(raw), 'raw legs,', sum(a[5] for a in agg), 'legs in all,', f'{time.time() - t:.1f}s'); sys.exit(0)
if __name__ == '__main__' and len(sys.argv) > 1 and sys.argv[1] == 'build':
    t0 = time.time(); RAW, AGG = [], []
    with Pool(3, initializer=init) as p:
        for i, (r, a) in enumerate(p.imap_unordered(job, DAYS[1:], chunksize=2)):
            RAW.extend(r); AGG.extend(a)
            if i % 100 == 0: print(f'{i}/{len(DAYS) - 1} days, {len(RAW):,} raw legs, {sum(x[5] for x in AGG):,} legs, {time.time() - t0:.0f}s', flush=True)
    pd.DataFrame(RAW, columns=['ticker', 'day1', 'leg', 't_in', 'entry', 'close', 'ah_ret', 'dv0', 'y']).to_parquet(f'data/news/ah_spikers/pm_all_legs{SUF}.parquet', index=False)
    pd.DataFrame(AGG, columns=['yr', 'grp', 'win', 'dbin', 'tier', 'n', 'sy', 'sgain', 'sloss']).to_parquet(f'data/news/ah_spikers/pm_all_agg{SUF}.parquet', index=False)
    print(f'wrote {len(RAW):,} raw legs, {len(AGG):,} cells, {time.time() - t0:.0f}s')
