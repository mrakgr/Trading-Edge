#!/usr/bin/env python3
r"""GH-73 build — EVERY gap of ±2 % at the open, at ANY rvol (2027-01-01, user: "If we omitted all the other features but the premarket
rvol, would this system still be profitable with perhaps just the volatility stop?" … "How would a system that shorts all the gaps below
the rvol floor of 0.25 do?" … "have we ever tested the premarket z score as a feature?").

The universe = gaphv_events.py's without its rvol flags: the census (open gaps ≥ 2 %), open ≥ \$1, a full session, the 60-session
median volume / dollar volume from daily_adjusted (≥ 20 sessions), dv60 ≥ \$500k. Per event, from the 1 s bars (RAW, the open's scale):
  pm_vol25  shares 04:00–09:25;  rv25 = pm_vol25 / vol60
  p0925     the last 1 s VWAP before 09:25;  gap25 = the holder's return there (the Oms's gap)
  pm_trend  p0925 / the VWAP 04:00–09:25 − 1 (D0930's "falling")
  z_pm      the VW z of ln p0925 against the 1 s VWAPs 04:00–09:25: (ln p − μ) / σ, μ and σ volume-weighted over ln vwap (news §30x)
  z60       the same over 08:25–09:25 (the last premarket hour)
  pm_retail Σ retail_volume / Σ total_volume 04:00–09:25 (BJZZ, gaphv_features' pm_retail)
  ewma      D's (the previous session's) DawnFader anchor: Σ w·v·p / Σ w·v over D's 1 s bars 09:30–20:00, w = 2^(−(20:00 − t) / 30 min)
            (gaphv_ewma.py, GH-54; nan across a split: census n ≠ n_prev); ah_dv D's after-hours $ volume; dew25 = p0925 / ewma − 1
  r_hold    the SHORT from the official open to the $5k VWAP from 15:30 (the fill rule; gaphv_path's x1530), %
  r_vs      the same with GapV4's volatility stop (the one slot EWMA from 09:30, off before 09:35 · 700 · 500 · 350 bp; gaphv_volstop3's
            ew_series and fill: out at the $5k VWAP after the firing second); vs_t its second (−1: none)
    cd research && python3 -u scripts/equity/gaphv_wide.py build > logs/gaphv_wide.log 2>&1
    cd research && python3 -u scripts/equity/gaphv_wide.py test 2023-06-15      (one day, printed)
Output: data/equity/gaphv/wide.parquet"""
import os, sys, time, duckdb, numpy as np, pandas as pd
from multiprocessing import Pool
import tempfile; TMPD = os.path.join(tempfile.gettempdir(), 'gaphv_duck'); os.makedirs(TMPD, exist_ok=True)   # per process: DuckDB's spill names collide in a shared dir
sys.path.insert(0, 'scripts/equity')
from gaphv_volstop3 import fill, ew_series, BARS, O, CLOSE, LAST

CENSUS = 'data/equity/gapfader/census_1223/census.parquet'
OUT = 'data/equity/gaphv/wide.parquet'
PM0, D25, H60 = 14400, 33900, 30300
W, P0, T1, T2, T3 = 3, 10 ** 9, 700, 500, 350          # GapV4.defaultVolStop
HL = 1800.0
DAYS = sorted(f[:10] for f in os.listdir(BARS) if f.endswith('.parquet')); PRV = dict(zip(DAYS[1:], DAYS[:-1]))

def universe():
    con = duckdb.connect(); con.execute("SET memory_limit='4GB'"); con.execute("SET threads=4"); con.execute(f"SET temp_directory='{TMPD}/{os.getpid()}'")
    con.execute(f"""CREATE TEMP TABLE c AS SELECT ticker, CAST(date AS DATE) d, gap, open, close, n AS n_cen, n_prev FROM '{CENSUS}'
                    WHERE open >= 1 AND NOT early_close AND close IS NOT NULL AND abs(gap) >= 0.02""")
    con.execute("""CREATE TEMP TABLE s AS SELECT ticker, date d, volume / n AS vn, close * volume AS dv, n,
                   row_number() OVER (PARTITION BY ticker ORDER BY date) i FROM 'data/v2/daily_adjusted.parquet'
                   WHERE ticker IN (SELECT DISTINCT ticker FROM c)""")
    out = []
    for y in range(2016, 2027):                          # by year: the 60-row join stays small
        out.append(con.execute(f"""
            SELECT c.ticker, c.d, any_value(c.gap) AS gap, any_value(c.open) AS open, any_value(c.close) AS "close", any_value(c.n_cen) AS n_cen, any_value(c.n_prev) AS n_prev,
                   median(p.vn) * any_value(x.n) AS vol60, median(p.dv) AS dv60, count(*) k
            FROM c JOIN s x ON x.ticker = c.ticker AND x.d = c.d
            JOIN s p ON p.ticker = c.ticker AND p.i BETWEEN x.i - 60 AND x.i - 1
            WHERE year(c.d) = {y} GROUP BY c.ticker, c.d""").df())
    U = pd.concat(out, ignore_index=True)
    return U[(U.k >= 20) & (U.vol60 > 0) & (U.dv60 >= 5e5)].reset_index(drop=True)

def vwz(lp, v):
    if len(lp) < 2 or v.sum() <= 0: return np.nan
    mu = (v * lp).sum() / v.sum(); sd = np.sqrt((v * (lp - mu) ** 2).sum() / v.sum())
    return (lp[-1] - mu) / sd if sd > 0 else np.nan

def one(sec, px, vol, tot, ret, row):
    r = {}
    pm = (sec >= PM0) & (sec < D25)
    r['pm_vol25'] = vol[pm].sum(); r['pm_nb'] = int(pm.sum())
    r['pm_retail'] = ret[pm].sum() / tot[pm].sum() if tot[pm].sum() > 0 else np.nan
    if pm.any():
        p, v = px[pm], vol[pm]; lp = np.log(p)
        r['p0925'] = p[-1]; r['pm_trend'] = p[-1] / ((p * v).sum() / v.sum()) - 1
        r['z_pm'] = vwz(lp, v)
        h = sec[pm] >= H60; r['z60'] = vwz(lp[h], v[h]) if h.any() and sec[pm][-1] >= H60 else np.nan
    else: r['p0925'] = r['pm_trend'] = r['z_pm'] = r['z60'] = np.nan
    o = row.open; rth = sec >= O
    s, x, q = sec[rth], px[rth], vol[rth]
    x1530 = fill(s, x, q, LAST, row.close) if len(s) else row.close
    r['r_hold'] = 100 * (1 - x1530 / o)
    t, ew, k = ew_series(s, x, q, O)
    vs_t, ex = -1, x1530
    if len(t):
        thr = np.where(t < 34500, P0, np.where(t < 34800, T1, np.where(t < 35100, T2, T3)))
        hit = (k >= W) & (t < LAST) & (ew >= thr)
        if hit.any():
            i = int(np.argmax(hit)); vs_t = int(t[i]) + 1; ex = fill(s, x, q, vs_t, row.close)
    r['vs_t'] = vs_t; r['r_vs'] = 100 * (1 - ex / o)
    return r

def day(args):
    d, rows = args
    f = f'{BARS}/{d}.parquet'
    if not os.path.exists(f): return []
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2"); con.execute(f"SET temp_directory='{TMPD}/{os.getpid()}'")
    tk = list(rows.ticker.unique())
    B = con.execute(f"""SELECT ticker, bucket, vwap, volume, total_volume, retail_volume FROM read_parquet('{f}') WHERE ticker IN (SELECT unnest(?))
                        AND bucket >= {PM0} AND bucket < {CLOSE} AND volume > 0 AND vwap > 0 ORDER BY ticker, bucket""", [tk]).df()
    d0 = PRV.get(d); EW = {}
    if d0:
        Q = con.execute(f"""SELECT ticker,
              sum(power(2.0, -(72000 - bucket) / {HL}) * volume * vwap) / sum(power(2.0, -(72000 - bucket) / {HL}) * volume) AS ewma,
              sum(CASE WHEN bucket >= 57600 THEN vwap * volume END) AS ah_dv
            FROM read_parquet('{BARS}/{d0}.parquet') WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0
            AND bucket >= 34200 AND bucket < 72000 GROUP BY ticker""", [tk]).df()
        EW = {t: (e, a) for t, e, a in zip(Q.ticker, Q.ewma, Q.ah_dv)}
    con.close()
    G = {t: g for t, g in B.groupby('ticker')}
    out = []
    for row in rows.itertuples():
        g = G.get(row.ticker)
        if g is None or (g.bucket.values >= O).sum() < 10: continue
        r = one(g.bucket.values, g.vwap.values.astype(float), g.volume.values.astype(float), g.total_volume.values.astype(float),
                g.retail_volume.values.astype(float), row)
        e, a = EW.get(row.ticker, (np.nan, np.nan))
        if row.n_cen != row.n_prev: e = np.nan                       # a split between D and today: D's prices are on another scale
        r.update(ticker=row.ticker, d=d, gap=row.gap, open=row.open, close=row.close, vol60=row.vol60, dv60=row.dv60, ewma=e, ah_dv=a)
        out.append(r)
    return out

if __name__ == '__main__':
    t0 = time.time(); U = universe()
    U['d'] = pd.to_datetime(U.d).dt.strftime('%Y-%m-%d')
    print(f'universe {len(U):,} events ({(U.gap > 0).sum():,} up, {(U.gap < 0).sum():,} down), {time.time() - t0:.0f}s', flush=True)
    if sys.argv[1] == 'test':
        R = pd.DataFrame(day((sys.argv[2], U[U.d == sys.argv[2]])))
        R['rv25'] = R.pm_vol25 / R.vol60; R['dew25'] = R.p0925 / R.ewma - 1; print(R.describe().T.to_string()); print(R.head(8).to_string()); sys.exit()
    jobs = [(d, g) for d, g in U.groupby('d')]; res = []
    with Pool(4) as p:
        for i, r in enumerate(p.imap_unordered(day, jobs, chunksize=2)):
            res.extend(r)
            if (i + 1) % 100 == 0: print(f'{i + 1}/{len(jobs)} days, {len(res):,} events, {time.time() - t0:.0f}s', flush=True)
    R = pd.DataFrame(res); R['rv25'] = R.pm_vol25 / R.vol60; R['gap25'] = (1 + R.gap) * R.p0925 / R.open - 1
    R['dew25'] = R.p0925 / R.ewma - 1
    R.to_parquet(OUT, index=False); print(f'wrote {OUT}: {len(R):,} events, {time.time() - t0:.0f}s')
