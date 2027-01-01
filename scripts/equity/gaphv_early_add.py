#!/usr/bin/env python3
r"""GH-76c build — DawnFader's missing ingredients as plain features, on gaphv_early_all's events (2027-01-01, user: "Yes" to adding the
after-hours-EWMA distance and a no-re-spike measure). Per event (ticker, d), all knowable at 09:25:
  ewma      D's (the previous session's) DawnFader anchor: Σ w·v·p / Σ w·v over D's 1 s bars 09:30–20:00, w = 2^(−(20:00 − t) / 30 min)
            (§49ax, gaphv_ewma.py); nan across a split (daily_adjusted n(D) ≠ n(D−1))
  dew_hi    hi0407 / ewma − 1: the early spike over the after-hours anchor (DawnFader's gate: +10 % before 07:00)
  rehi7     max 1 s VWAP 07:00–09:25 / hi0407 − 1: > 0 = the early high was TAKEN OUT after 07:00 (a re-spike)
  retr      the largest rebound after the early high: (max after the post-high low − that low) / (hi0407 − that low), hi_sec … 09:25
  retr07    the same up to 07:00 only (DawnFader's legs are 04:00–07:00)
    cd research && python3 -u scripts/equity/gaphv_early_add.py > logs/gaphv_early_add.log 2>&1
Output: data/equity/gaphv/early_add.parquet"""
import os, sys, time, tempfile, duckdb, numpy as np, pandas as pd
from multiprocessing import Pool
TAPE = 'data/intraday_1s_slim'; OUT = 'data/equity/gaphv/early_add.parquet'; HL = 1800.0
TMPD = os.path.join(tempfile.gettempdir(), 'gaphv_duck'); os.makedirs(TMPD, exist_ok=True)
PM0, T7, D25 = 14400, 25200, 33900
DAYS = sorted(f[:10] for f in os.listdir(TAPE) if f.endswith('.parquet')); PRV = dict(zip(DAYS[1:], DAYS[:-1]))

def retrace(px, i0):
    """the largest rebound after px[i0] (the high): (max after the low − the low) / (the high − the low)"""
    if i0 >= len(px) - 1: return np.nan
    a = px[i0 + 1:]; j = int(np.argmin(a)); lo = a[j]; hi = px[i0]
    if hi <= lo: return np.nan
    up = a[j:].max() if j < len(a) else lo
    return (up - lo) / (hi - lo)

def one(sec, px):
    r = {}
    e = sec < T7
    if not e.any(): return dict(rehi7=np.nan, retr=np.nan, retr07=np.nan)
    i0 = int(np.argmax(px[e])); hi = px[e][i0]
    l = sec >= T7; r['rehi7'] = float(px[l].max() / hi - 1) if l.any() else np.nan
    r['retr'] = retrace(px, i0); r['retr07'] = retrace(px[e], i0)
    return r

def day(args):
    d, tick = args
    f = f'{TAPE}/{d}.parquet'
    if not os.path.exists(f): return pd.DataFrame()
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2"); con.execute(f"SET temp_directory='{TMPD}/{os.getpid()}'")
    B = con.execute(f"""SELECT ticker, bucket, vwap FROM read_parquet('{f}') WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0
                        AND bucket >= {PM0} AND bucket < {D25} ORDER BY ticker, bucket""", [tick]).df()
    d0 = PRV.get(d); EW = pd.DataFrame(columns=['ticker', 'ewma'])
    if d0:
        EW = con.execute(f"""SELECT ticker, sum(power(2.0, -(72000 - bucket) / {HL}) * volume * vwap) / sum(power(2.0, -(72000 - bucket) / {HL}) * volume) AS ewma
                             FROM read_parquet('{TAPE}/{d0}.parquet') WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0
                             AND bucket >= 34200 AND bucket < 72000 GROUP BY ticker""", [tick]).df()
    con.close()
    out = []
    for t, g in B.groupby('ticker'):
        r = one(g.bucket.values, g.vwap.values.astype(float)); r['ticker'] = t; out.append(r)
    R = pd.DataFrame(out)
    if len(R): R = R.merge(EW, on='ticker', how='left'); R['d'] = d
    return R

if __name__ == '__main__':
    t0 = time.time()
    A = pd.read_parquet('data/equity/gaphv/early_all.parquet', columns=['ticker', 'd', 'hi0407'])
    print(f'{len(A):,} events', flush=True)
    con = duckdb.connect(); con.execute("SET memory_limit='3GB'"); con.execute("SET threads=4"); con.execute(f"SET temp_directory='{TMPD}/{os.getpid()}'")
    con.register('e0', A[['ticker', 'd']])
    N = con.execute("""WITH e AS (SELECT ticker, CAST(d AS DATE) d FROM e0),
        s AS (SELECT ticker, date, n, row_number() OVER (PARTITION BY ticker ORDER BY date) i FROM 'data/v2/daily_adjusted.parquet'
              WHERE ticker IN (SELECT DISTINCT ticker FROM e))
        SELECT e.ticker, CAST(e.d AS VARCHAR) d, (x.n <> p.n) AS split FROM e JOIN s x ON x.ticker = e.ticker AND x.date = e.d
        JOIN s p ON p.ticker = e.ticker AND p.i = x.i - 1""").df()
    con.close(); print(f'split flags {len(N):,} ({N.split.sum():,} across a split), {time.time() - t0:.0f}s', flush=True)
    jobs = [(d, list(g.ticker)) for d, g in A.groupby('d')]; parts = []
    with Pool(3) as p:
        for i, r in enumerate(p.imap_unordered(day, jobs, chunksize=4)):
            if len(r): parts.append(r)
            if (i + 1) % 500 == 0: print(f'{i + 1}/{len(jobs)} days, {sum(map(len, parts)):,} events, {time.time() - t0:.0f}s', flush=True)
    R = pd.concat(parts, ignore_index=True).merge(N, on=['ticker', 'd'], how='left').merge(A, on=['ticker', 'd'])
    R.loc[R.split.fillna(True), 'ewma'] = np.nan
    R['dew_hi'] = R.hi0407 / R.ewma - 1
    R.drop(columns='hi0407').to_parquet(OUT, index=False); print(f'wrote {OUT}: {len(R):,} events, {time.time() - t0:.0f}s')
