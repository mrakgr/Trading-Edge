#!/usr/bin/env python3
r"""GH-57 build — premarket anchors that see the EARLY premarket (2026-12-29, user: "Let's try those": GH-56's untried pair).
Per event (ticker, d), from the 1 s bars ≥ 04:00:
  v<end>_<h>  VOLUME-weighted EWMA ENDING at <end> (07:30 / 08:00): Σ w·v·p / Σ w·v over bars before <end>, w = 2^(−(end − t) / h), h = 1 h, 2 h (07:30 also 1 m, 5 m: GH-57's sanity check)
  t<end>_<h>  TIME-weighted EWMA ending at <end> (07:30 / 08:00 / 09:29:25 = "dec"): the last price held over clock time — each bar's price weighs
              ∫ 2^(−(end − s) / h) ds over the seconds it stood (to the next bar, or the end) — h = 1 h, 2 h, 3 h (dec), 2 h (07:30 / 08:00)
A stock with no bar before <end> has no value there.
    cd research && python3 scripts/equity/gaphv_pm_ewma2.py > logs/gaphv_pm_ewma2.log 2>&1
"""
import os, time, math
from multiprocessing import Pool
import duckdb, pandas as pd
TAPE = 'data/intraday_1s_slim'; OUT = 'data/equity/gaphv/pm_ewma2.parquet'
ENDS = {'0730': 27000, '0800': 28800, 'dec': 33565}
VOL = [('0730', 60), ('0730', 300), ('0730', 3600), ('0730', 7200), ('0800', 3600), ('0800', 7200)]
TIM = [('0730', 7200), ('0800', 7200), ('dec', 3600), ('dec', 7200), ('dec', 10800)]
def hk(h): return {60: '1m', 300: '5m', 3600: '1h', 7200: '2h', 10800: '3h'}[h]
def job(args):
    d, tick = args
    f = f'{TAPE}/{d}.parquet'
    if not os.path.exists(f): return None
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    cols = []
    for e, h in VOL:
        T = ENDS[e]
        cols.append(f"sum(CASE WHEN bucket < {T} THEN power(2.0, -({T} - bucket) / {h}.0) * volume * vwap END) / "
                    f"sum(CASE WHEN bucket < {T} THEN power(2.0, -({T} - bucket) / {h}.0) * volume END) AS v{e}_{hk(h)}")
    for e, h in TIM:
        T = ENDS[e]; k = h / math.log(2)
        # the bar stands from t to min(next bar, T): weight = k · (2^(−(T − t1)/h) − 2^(−(T − t)/h))
        w = f"(power(2.0, -({T} - least(coalesce(nxt, {T}), {T})) / {h}.0) - power(2.0, -({T} - bucket) / {h}.0))"
        cols.append(f"sum(CASE WHEN bucket < {T} THEN {w} * vwap END) / sum(CASE WHEN bucket < {T} THEN {w} END) AS t{e}_{hk(h)}")
    R = con.execute(f"""WITH b AS (SELECT ticker, bucket, vwap, volume, lead(bucket) OVER (PARTITION BY ticker ORDER BY bucket) AS nxt
                                   FROM read_parquet('{f}') WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0 AND bucket >= 14400 AND bucket < 33565)
                        SELECT ticker, {', '.join(cols)} FROM b GROUP BY ticker""", [tick]).df()
    con.close(); R['d'] = d; return R
if __name__ == '__main__':
    t0 = time.time()
    E = pd.read_parquet('data/equity/gaphv/events.parquet', columns=['ticker', 'd']); E['d'] = pd.to_datetime(E.d).dt.strftime('%Y-%m-%d')
    res = []
    with Pool(6) as p:
        for i, r in enumerate(p.imap_unordered(job, [(d, list(g.ticker)) for d, g in E.groupby('d')], chunksize=8)):
            if r is not None and len(r): res.append(r)
            if i % 500 == 0: print(f'{i} {time.time() - t0:.0f}s', flush=True)
    R = pd.concat(res, ignore_index=True); R['d'] = pd.to_datetime(R.d).dt.date
    R.to_parquet(OUT, index=False); print(f'wrote {len(R):,} of {len(E):,}, {time.time() - t0:.0f}s')
