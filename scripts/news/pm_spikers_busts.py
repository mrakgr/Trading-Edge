#!/usr/bin/env python3
r"""§49ah — BUSTED trades on the premarket spikers' traded D+1 days not in the §49 book (2026-12-25, user: "Run the bust scan on the new days").
As ah_spikers_busts.py, per (ticker, D+1): correction 8 (an original later cancelled) count and price range, and correction 10 (the cancel records, which
reach the 1 s bars: TBLT 2020-04-15, BIYA 11:00:50), from the bulk trades. The days: every (ticker, D+1) with a leg in pm_spikers_legs.parquet, minus the
§49 book's (busts.parquet scanned those; it keeps only the days with a bust).
    cd research && python3 scripts/news/pm_spikers_busts.py > logs/news_pm_spikers_busts.log 2>&1   → data/news/ah_spikers/busts_pm.parquet"""
import os, sys, time
from multiprocessing import Pool
import duckdb, pandas as pd
sys.argv = ['x']
exec(open('scripts/news/ah_spikers_stops.py').read().split("if len(sys.argv) > 1 and sys.argv[1] == 'build':")[0])
def d(args):
    d1, tk = args
    f = f'data/bulk/trades/{d1}.parquet'
    if not os.path.exists(f): f = f'/mnt/d/trading-edge-bulk/trades/{d1}.parquet'
    if not os.path.exists(f): return [dict(ticker=t, day1=d1, n_bust=-1, n_cancel=-1, lo=None, hi=None) for t in tk]
    con = duckdb.connect(); con.execute("SET memory_limit='1500MB'"); con.execute("SET threads=2")
    r = con.execute(f"""SELECT ticker, '{d1}' AS day1, count(*) FILTER (WHERE correction = 8) AS n_bust, count(*) FILTER (WHERE correction = 10) AS n_cancel,
                               min(price) FILTER (WHERE correction = 8) AS lo, max(price) FILTER (WHERE correction = 8) AS hi
                        FROM '{f}' WHERE ticker IN (SELECT unnest(?)) AND correction IN (8, 10) GROUP BY ticker""", [tk]).df().to_dict('records')
    got = {x['ticker'] for x in r}
    return r + [dict(ticker=t, day1=d1, n_bust=0, n_cancel=0, lo=None, hi=None) for t in tk if t not in got]
if __name__ == '__main__':
    t0 = time.time()
    L = pd.read_parquet(os.environ.get('UNI', 'data/news/ah_spikers/pm_spikers_legs.parquet'))[['ticker', 'day1']].drop_duplicates()
    old = set(zip(book().ticker, book().day1)); N = L[[(t, x) not in old for t, x in zip(L.ticker, L.day1)]]
    print(f'{len(N):,} new ticker-days on {N.day1.nunique():,} days', flush=True)
    res = []
    with Pool(3) as p:
        for i, r in enumerate(p.imap_unordered(d, [(k, list(g.ticker)) for k, g in N.groupby('day1')], chunksize=4)):
            res.extend(r)
            if i % 200 == 0: print(f'{i} days, {time.time() - t0:.0f}s', flush=True)
    P = pd.DataFrame(res); P.to_parquet(os.environ.get('BUSTS_OUT', 'data/news/ah_spikers/busts_pm.parquet'), index=False)
    print(f'{len(P):,} scanned ({(P.n_bust < 0).sum()} without a trades file); with busted trades {(P.n_bust > 0).sum():,}, ≥ 100: {(P.n_bust >= 100).sum()}; '
          f'with cancel records {(P.n_cancel > 0).sum():,}, ≥ 100: {(P.n_cancel >= 100).sum()}; {time.time() - t0:.0f}s')
    print(P.sort_values('n_bust', ascending=False).head(15).to_string(index=False))
