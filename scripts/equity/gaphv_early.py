#!/usr/bin/env python3
r"""GH-76 build — GENERALIZING "DawnFader won" (2027-01-01, user: "instead of counting the legs in DawnFader style exactly we could replace this
with a dollar volume floor during 4-7 ET and then a z score or a price slope from that point to the open? We need to try generalizing the
pattern"). The events: gaphv_wide (open gaps ≥ ±2 %) ∪ gaphv_nogap (|gap| < 2 %, rv25 ≥ 0.1) with premarket $ (pm_vol25 × p0925) ≥ $250k.
Per event, from the 1 s bars 04:00–09:25 (all knowable at the 09:25 decision):
  dv0407    Σ vwap × volume 04:00–07:00 (the early activity)            dv0709  the same 07:00–09:25
  hi0407    the highest 1 s VWAP 04:00–07:00, hi_sec its second         p0700   the last 1 s VWAP before 07:00
  r7        p0925 / p0700 − 1 (the move since 07:00)                    dd_hi   p0925 / hi0407 − 1 (the drop from the early high)
  slope7    the OLS slope of ln vwap on time (per hour) over the present 1 s bars 07:00–09:25
  z7        the VW z of ln p0925 against the 1 s VWAPs 07:00–09:25 (volume-weighted mean and s.d., news §30x)
  n7        present bars 07:00–09:25;  n0407 present bars 04:00–07:00 (of 10,800 s; the early activity's CONTINUITY, user 2027-01-01: "Maybe
            we could also add a bar count floor as well"); n0407_30 the traded 30 s slots 04:00–07:00 (of 360)
    cd research && python3 -u scripts/equity/gaphv_early.py > logs/gaphv_early.log 2>&1
Output: data/equity/gaphv/early.parquet (ticker, d + the above)"""
import os, sys, time, tempfile, duckdb, numpy as np, pandas as pd
from multiprocessing import Pool
TAPE = 'data/intraday_1s_slim'; OUT = 'data/equity/gaphv/early.parquet'
TMPD = os.path.join(tempfile.gettempdir(), 'gaphv_duck'); os.makedirs(TMPD, exist_ok=True)
PM0, T7, D25 = 14400, 25200, 33900

def one(sec, px, vol):
    r = {}
    e, l = sec < T7, sec >= T7
    r['dv0407'] = float((px[e] * vol[e]).sum()); r['dv0709'] = float((px[l] * vol[l]).sum())
    if e.any():
        i = int(np.argmax(px[e])); r['hi0407'] = float(px[e][i]); r['hi_sec'] = int(sec[e][i]); r['p0700'] = float(px[e][-1])
    else: r['hi0407'] = r['p0700'] = np.nan; r['hi_sec'] = -1
    r['n7'] = int(l.sum()); r['n0407'] = int(e.sum()); r['n0407_30'] = int(len(np.unique((sec[e] - PM0) // 30)))
    if l.sum() >= 2:
        t, lp, v = (sec[l] - T7) / 3600.0, np.log(px[l]), vol[l]
        tc = t - t.mean(); den = (tc ** 2).sum()
        r['slope7'] = float((tc * (lp - lp.mean())).sum() / den) if den > 0 else np.nan
        mu = (v * lp).sum() / v.sum(); sd = np.sqrt((v * (lp - mu) ** 2).sum() / v.sum())
        r['z7'] = float((lp[-1] - mu) / sd) if sd > 0 else np.nan
    else: r['slope7'] = r['z7'] = np.nan
    return r

def day(args):
    d, tick = args
    f = f'{TAPE}/{d}.parquet'
    if not os.path.exists(f): return []
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2"); con.execute(f"SET temp_directory='{TMPD}/{os.getpid()}'")
    B = con.execute(f"""SELECT ticker, bucket, vwap, volume FROM read_parquet('{f}') WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0
                        AND bucket >= {PM0} AND bucket < {D25} ORDER BY ticker, bucket""", [tick]).df()
    con.close()
    out = []
    for t, g in B.groupby('ticker'):
        r = one(g.bucket.values, g.vwap.values.astype(float), g.volume.values.astype(float)); r.update(ticker=t, d=d); out.append(r)
    return out

if __name__ == '__main__':
    t0 = time.time(); cols = ['ticker', 'd', 'pm_vol25', 'p0925']
    A = pd.concat([pd.read_parquet('data/equity/gaphv/wide.parquet', columns=cols), pd.read_parquet('data/equity/gaphv/nogap.parquet', columns=cols)])
    A = A[A.pm_vol25 * A.p0925 >= 2.5e5].drop_duplicates(['ticker', 'd'])
    print(f'{len(A):,} events, {A.d.nunique():,} days', flush=True)
    jobs = [(d, list(g.ticker)) for d, g in A.groupby('d')]; res = []
    with Pool(2) as p:
        for i, r in enumerate(p.imap_unordered(day, jobs, chunksize=4)):
            res.extend(r)
            if (i + 1) % 250 == 0: print(f'{i + 1}/{len(jobs)} days, {len(res):,} events, {time.time() - t0:.0f}s', flush=True)
    R = pd.DataFrame(res).merge(A[['ticker', 'd', 'p0925']], on=['ticker', 'd'])
    R['r7'] = R.p0925 / R.p0700 - 1; R['dd_hi'] = R.p0925 / R.hi0407 - 1
    R.drop(columns='p0925').to_parquet(OUT, index=False); print(f'wrote {OUT}: {len(R):,} events, {time.time() - t0:.0f}s')
