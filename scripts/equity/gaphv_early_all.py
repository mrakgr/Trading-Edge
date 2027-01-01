#!/usr/bin/env python3
r"""GH-76b build — the early-premarket features on EVERY active stock-day, NO floors (2027-01-01, user: "we shouldn't add a floor directly to
the early report, but instead we should calculate the features and filter them posthoc"). gaphv_early.py's table inherited the wide / no-gap
universes' build floors (dv60 ≥ $500k, open ≥ $1) and held only 17 % of DawnFader's days; this one stores dv60, the open and the gap as
FEATURES and lets the report cut them.
  universe  CS / ADRC by the dated ticker_types, the Oms's mislabel exclusions (gaphv_nogap.excluded), the previous session ≤ 4 days back (the
            gap needs the previous close), not an early close, 2016-08-08 … 2026-12-23
  compute   kept when the premarket $ (Σ vwap × volume 04:00–09:25) ≥ $100k — below DawnFader's smallest day ($228k); nothing else
  per event gaphv_wide.one (rv25, p0925, pm trend, z_pm / z60, pm retail, r_hold, r_vs) and gaphv_early.one (dv0407, dv0709, n0407,
            n0407_30, hi0407, p0700, slope7, z7, n7), one read of the day's 1 s bars; dv60 / vol60 (gaphv_nogap.med60; k = the sessions)
    cd research && python3 -u scripts/equity/gaphv_early_all.py > logs/gaphv_early_all.log 2>&1
Output: data/equity/gaphv/early_all.parquet"""
import os, sys, time, tempfile, duckdb, numpy as np, pandas as pd
from multiprocessing import Pool
sys.path.insert(0, 'scripts/equity')
import gaphv_wide as W, gaphv_early as GE, gaphv_nogap as NG
TMPD = os.path.join(tempfile.gettempdir(), 'gaphv_duck'); os.makedirs(TMPD, exist_ok=True)
OUT = 'data/equity/gaphv/early_all.parquet'; TO = '2026-12-23'; MIN_PMDV = 1e5
T0 = time.time()
def log(*a): print(f'[{time.time() - T0:7.1f}s]', *a, flush=True)

def daily(C):
    """the daily rows of the candidates only (2027-01-01: the whole 13.6M-row table in pandas OOM-killed the first run)"""
    con = duckdb.connect(); con.execute("SET memory_limit='4GB'"); con.execute("SET threads=6"); con.execute(f"SET temp_directory='{TMPD}/{os.getpid()}'")
    ref = con.execute("SELECT ticker, from_date, to_date, coalesce(name,'') AS name FROM 'data/v2/ticker_types.parquet' WHERE is_stock").df()
    ref['why'] = [NG.excluded(t, n) for t, n in zip(ref.ticker, ref.name)]
    con.register('uni', ref[ref.why.isna()][['ticker', 'from_date', 'to_date']]); con.register('cand', C[['ticker', 'd']])
    G = con.execute(f"""
        WITH a AS (SELECT a.* FROM 'data/v2/daily_adjusted.parquet' a JOIN uni u ON u.ticker = a.ticker AND a.date BETWEEN u.from_date AND u.to_date),
        d AS (SELECT ticker, date, open, close, n, cum_div, lag(date) OVER w AS prev_date, lag(close) OVER w AS prev_close_raw,
                     lag(n) OVER w AS n_prev, lag(cum_div) OVER w AS cd_prev FROM a WINDOW w AS (PARTITION BY ticker ORDER BY date))
        SELECT d.ticker, CAST(d.date AS VARCHAR) AS d, open, close, n AS n_cen, n_prev,
               (open - (cd_prev - cum_div) / n) / (prev_close_raw * n_prev / n) - 1.0 AS gap
        FROM d JOIN cand ON cand.ticker = d.ticker AND cand.d = CAST(d.date AS VARCHAR)
        WHERE d.date BETWEEN '2016-08-08' AND '{TO}' AND prev_date IS NOT NULL AND d.date - prev_date <= 4 AND open > 0""").df()
    con.close()
    return G[np.isfinite(G.gap) & G.close.notna()].reset_index(drop=True)

def scan(d):
    f = f'{W.BARS}/{d}.parquet'
    if not os.path.exists(f): return None
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2"); con.execute(f"SET temp_directory='{TMPD}/{os.getpid()}'")
    V = con.execute(f"""SELECT ticker, sum(vwap * volume) AS pmdv FROM read_parquet('{f}') WHERE bucket >= {W.PM0} AND bucket < {W.D25}
                        AND volume > 0 AND vwap > 0 GROUP BY ticker HAVING sum(vwap * volume) >= {MIN_PMDV}""").df()
    con.close(); V['d'] = d; return V

def day(args):
    d, rows = args
    f = f'{W.BARS}/{d}.parquet'
    if not os.path.exists(f): return []
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2"); con.execute(f"SET temp_directory='{TMPD}/{os.getpid()}'")
    tk = list(rows.ticker.unique())
    B = con.execute(f"""SELECT ticker, bucket, vwap, volume, total_volume, retail_volume FROM read_parquet('{f}') WHERE ticker IN (SELECT unnest(?))
                        AND bucket >= {W.PM0} AND bucket < {W.CLOSE} AND volume > 0 AND vwap > 0 ORDER BY ticker, bucket""", [tk]).df()
    con.close()
    G = {t: g for t, g in B.groupby('ticker')}; out = []
    for row in rows.itertuples():
        g = G.get(row.ticker)
        if g is None or (g.bucket.values >= W.O).sum() < 10: continue
        sec, px, vol = g.bucket.values, g.vwap.values.astype(float), g.volume.values.astype(float)
        r = W.one(sec, px, vol, g.total_volume.values.astype(float), g.retail_volume.values.astype(float), row)
        pm = sec < GE.D25; r.update(GE.one(sec[pm], px[pm], vol[pm]))
        r.update(ticker=row.ticker, d=d, gap=row.gap, open=row.open, close=row.close, pmdv=row.pmdv, vol60=row.vol60, dv60=row.dv60, k=row.k)
        out.append(r)
    return pd.DataFrame(out)

if __name__ == '__main__':
    days = sorted(f[:10] for f in os.listdir(W.BARS) if f.endswith('.parquet') and '2016-08-08' <= f[:10] <= TO and f[:10] not in NG.EARLY)
    C = []
    with Pool(4) as p:
        for i, r in enumerate(p.imap_unordered(scan, days, chunksize=4)):
            if r is not None: C.append(r)
            if (i + 1) % 500 == 0: log(f'scan {i + 1}/{len(days)} days, {sum(map(len, C)):,} events')
    C = pd.concat(C, ignore_index=True); log(f'scan: {len(C):,} events with premarket $ ≥ ${MIN_PMDV:,.0f}')
    G = daily(C); C = C.merge(G, on=['ticker', 'd']); del G; log(f'with a stock type and a previous close ≤ 4 days back: {len(C):,}')
    C = C.merge(NG.med60(C), on=['ticker', 'd'], how='left')          # a feature, not a floor (nan: < 1 prior session)
    PARTS = OUT.replace('.parquet', '_parts'); os.makedirs(PARTS, exist_ok=True)
    for f in os.listdir(PARTS): os.remove(os.path.join(PARTS, f))
    buf, n, k = [], 0, 0
    with Pool(4) as p:
        for i, r in enumerate(p.imap_unordered(day, [(d, g) for d, g in C.groupby('d')], chunksize=2)):
            if len(r): buf.append(r); n += len(r)
            if (i + 1) % 250 == 0:
                if buf: pd.concat(buf, ignore_index=True).to_parquet(f'{PARTS}/{k:03d}.parquet', index=False); buf, k = [], k + 1
                log(f'events {i + 1} days, {n:,} rows')
    if buf: pd.concat(buf, ignore_index=True).to_parquet(f'{PARTS}/{k:03d}.parquet', index=False)
    del C
    R = pd.concat([pd.read_parquet(f'{PARTS}/{f}') for f in sorted(os.listdir(PARTS))], ignore_index=True)
    R['rv25'] = R.pm_vol25 / R.vol60; R['gap25'] = (1 + R.gap) * R.p0925 / R.open - 1
    R['r7'] = R.p0925 / R.p0700 - 1; R['dd_hi'] = R.p0925 / R.hi0407 - 1
    R.to_parquet(OUT, index=False); log(f'wrote {OUT}: {len(R):,} events')
