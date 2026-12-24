#!/usr/bin/env python3
r"""§49 — ALL the after-hours spikers, news or not (2026-12-24, user: "we found a large edge in shorting those who have gone up more than 50% during the
after-hours in the early premarket trading. Those trades were news based, but maybe we could broaden the universe to all large spikers").
PASS 1 (build): every trading day D, every ticker of the 1 s bars: the after-hours high (the max 1 s VWAP in [16:00, 20:00)), its time, the evening's last
(the last 1 s VWAP before 20:00), the after-hours $ and traded seconds, vs D's OFFICIAL close (data/v2/daily_prices close); kept when the high is
≥ +30 % over the close. PASS 2 (build): for those, D+1 (the next trading day): a short at the $5k VWAP from 04:00 / 07:00 / 09:00 (to 09:30) and from
09:30, covered at D+1's last 1 s VWAP ≤ 16:00; D+1's high to the close (the squeeze), its premarket $; a split between D and D+1 (daily_adjusted n) flagged.
Context: D's close price, the 20-session mean $ volume before D (daily_adjusted), the ticker's type (data/v2/ticker_reference), a release in
(D 16:00, D 20:00] (NewsWare 2023-09-08 … 2025-11-21 / Benzinga 2025-11-24 … 2026-11-27, data/news/pr_llm/*full_input*.parquet).
    cd research && python3 scripts/news/ah_spikers.py build > logs/news_ah_spikers.log 2>&1
    cd research && python3 scripts/news/ah_spikers.py > data/news/ah_spikers/report.md 2>> logs/news_ah_spikers.log
    cd research && AH_REAL=1 python3 scripts/news/ah_spikers.py > data/news/ah_spikers/report_real.md 2>> logs/news_ah_spikers.log   (§49c: real spikes only)"""
import os, sys, glob, time
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
TAPE, OUT = 'data/intraday_1s_slim', 'data/news/ah_spikers'
DAYS = sorted(os.path.basename(f)[:10] for f in glob.glob(f'{TAPE}/*.parquet')); NXT = dict(zip(DAYS[:-1], DAYS[1:]))
def pass1(d):
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    return con.execute(f"""SELECT ticker, '{d}' AS day,
            max(vwap) FILTER (WHERE bucket >= 57600 AND bucket < 72000) AS ah_hi,
            arg_max(bucket, vwap) FILTER (WHERE bucket >= 57600 AND bucket < 72000) AS ah_hi_sec,
            arg_max(vwap, bucket) FILTER (WHERE bucket >= 57600 AND bucket < 72000) AS ah_last,
            sum(vwap * volume) FILTER (WHERE bucket >= 57600 AND bucket < 72000) AS ah_dv,
            count(*) FILTER (WHERE bucket >= 57600 AND bucket < 72000) AS ah_secs,
            arg_max(vwap, bucket) FILTER (WHERE bucket < 57600 AND bucket >= 34200) AS rth_last
        FROM read_parquet('{TAPE}/{d}.parquet') WHERE volume > 0 AND vwap > 0 GROUP BY ticker
        HAVING max(vwap) FILTER (WHERE bucket >= 57600 AND bucket < 72000) >= 1.25 * arg_max(vwap, bucket) FILTER (WHERE bucket < 57600 AND bucket >= 34200)""").df()
def vwap_from(bk, v, q, t, until, min_dv=5000.0):
    m = (bk >= t) & (bk <= until)
    if not m.any(): return np.nan
    dv = np.cumsum(v[m] * q[m]); k = np.searchsorted(dv, min_dv); k = min(k, len(dv) - 1)
    return float(dv[k] / np.cumsum(q[m])[k])
def pass2(args):
    d1, G = args
    f = f'{TAPE}/{d1}.parquet'
    if not os.path.exists(f): return []
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    B = con.execute(f"SELECT ticker, bucket, vwap, volume FROM '{f}' WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0 AND bucket <= 57600 ORDER BY ticker, bucket",
                    [list(G.ticker)]).df()
    out = []
    for t, g in B.groupby('ticker'):
        bk, v, q = g.bucket.values.astype(np.int64), g.vwap.values.astype(float), g.volume.values.astype(float)
        o = dict(ticker=t, day1=d1)
        for nm, s, u in (('0400', 14400, 34199), ('0700', 25200, 34199), ('0900', 32400, 34199), ('0930', 34200, 57600)): o['px_' + nm] = vwap_from(bk, v, q, s, u)
        rth = (bk >= 34200) & (bk <= 57600)
        o['close1'] = float(v[rth][-1]) if rth.any() else np.nan
        o['hi1'] = float(v[(bk >= 14400) & (bk <= 57600)].max()) if len(v) else np.nan
        o['pm_dv1'] = float((v * q)[bk < 34200].sum()); o['dv_0400_0430'] = float((v * q)[(bk >= 14400) & (bk < 16200)].sum())
        out.append(o)
    return out
if len(sys.argv) > 1 and sys.argv[1] == 'build':
    t0 = time.time(); res = []
    with Pool(4) as p:
        for i, r in enumerate(p.imap_unordered(pass1, DAYS[:-1], chunksize=4)):
            res.append(r)
            if i % 200 == 0: print(f'pass 1: {i}/{len(DAYS) - 1} days, {time.time() - t0:.0f}s', flush=True)
    A = pd.concat(res, ignore_index=True)
    con = duckdb.connect(); con.execute("SET memory_limit='3GB'")
    con.register('a', A[['ticker', 'day']].drop_duplicates())
    C = con.execute("SELECT p.ticker, CAST(p.date AS VARCHAR) AS day, p.close FROM 'data/v2/daily_prices.parquet' p JOIN a ON a.ticker = p.ticker AND CAST(p.date AS VARCHAR) = a.day").df()
    A = A.merge(C, on=['ticker', 'day'], how='inner')
    A['ah_ret'] = A.ah_hi / A.close - 1; A['ah_last_ret'] = A.ah_last / A.close - 1
    A = A[A.ah_ret >= 0.30].copy(); A['day1'] = A.day.map(NXT)
    print(f'pass 1 done: {len(A):,} spikes ≥ +30 %, {time.time() - t0:.0f}s', flush=True)
    jobs = [(d1, g) for d1, g in A.groupby('day1')]
    res = []
    with Pool(4) as p:
        for r in p.imap_unordered(pass2, jobs, chunksize=8): res.extend(r)
    A = A.merge(pd.DataFrame(res), on=['ticker', 'day1'], how='left')
    con.register('a', A[['ticker', 'day', 'day1']])
    S = con.execute("""WITH s AS (SELECT ticker, CAST(date AS VARCHAR) AS d, n, volume * close AS dvd,
                              avg(volume * close) OVER (PARTITION BY ticker ORDER BY date ROWS BETWEEN 20 PRECEDING AND 1 PRECEDING) AS adv20
                       FROM 'data/v2/daily_adjusted.parquet' WHERE ticker IN (SELECT DISTINCT ticker FROM a))
                       SELECT a.ticker, a.day, s0.n AS n0, s1.n AS n1, s0.adv20 FROM a LEFT JOIN s s0 ON s0.ticker = a.ticker AND s0.d = a.day
                       LEFT JOIN s s1 ON s1.ticker = a.ticker AND s1.d = a.day1""").df()
    A = A.merge(S, on=['ticker', 'day'], how='left'); A['split'] = (A.n0 != A.n1) & A.n0.notna() & A.n1.notna()
    A = A.merge(pd.read_parquet('data/v2/ticker_reference.parquet')[['ticker', 'type']], on='ticker', how='left')
    rel = []
    for f in glob.glob('data/news/pr_llm/*full_input*.parquet'):
        if 'pilot' in f: continue
        rel.append(pd.read_parquet(f, columns=['ticker', 'day', 't0']))
    R = pd.concat(rel).drop_duplicates(); R['day'] = R.day.astype(str); R = R[R.t0 >= 57600]
    A['release'] = A.set_index(['ticker', 'day']).index.isin(R.set_index(['ticker', 'day']).index)
    A['news_era'] = (A.day >= '2023-09-08') & (A.day <= '2026-11-27')
    A.to_parquet(f'{OUT}/events.parquet', index=False)
    print(f'wrote {len(A):,} events, {time.time() - t0:.0f}s', flush=True); sys.exit(0)

# ---- the report ----
A = pd.read_parquet(f'{OUT}/events.parquet').drop_duplicates(['ticker', 'day'])
A = A[A.type.isin(['CS', 'ADRC']) & ~A.split & (A.ah_dv >= 50e3) & (A.ah_secs >= 60) & A.close1.notna()].copy()
REAL = os.environ.get('AH_REAL') == '1'                       # §49c: only the REAL spikes (≥ 60 s and ≥ $50k traded at the band's floor)
if REAL: A = A.merge(pd.read_parquet(f'{OUT}/persist.parquet')[['ticker', 'day', 'real']], on=['ticker', 'day'], how='left'); A = A[A.real.fillna(False).astype(bool)].copy()
for k in ('0400', '0700', '0900', '0930'): A['y_' + k] = 100 * (1 - A.close1 / A['px_' + k])
A['sq'] = 100 * (A.hi1 / A.px_0400 - 1)                      # the next day's squeeze over the 04:00 entry
A['yr'] = A.day.str[:4].astype(int)
def pf(x):
    x = x.dropna(); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
def cell(x):
    x = x.dropna()
    if len(x) < 15: return f'({len(x)})'
    s = x.sort_values(ascending=False); return f'{len(x)} · {x.mean():+.2f} · {pf(x):.2f} ({pf(s.iloc[3:]):.2f})'
print('# §49 All the after-hours spikers (CS / ADRC, no split, ≥ $50k and ≥ 60 traded seconds after hours)' + (' — REAL spikes only (§49c)' if REAL else '') + '\n')
print('n · mean % · PF (w/o top 3); a short at the $5k VWAP from the time on D+1, covered at D+1\'s last 1 s VWAP ≤ 16:00; gross\n')
SP = [(0.30, 0.50), (0.50, 1.0), (1.0, 99)]
print('## by spike size × entry\n\n| spike | 04:00 | 07:00 | 09:00 | 09:30 | median evening last | median D+1 squeeze over 04:00 |\n|---|---|---|---|---|---|---|')
for a, b in SP:
    m = (A.ah_ret >= a) & (A.ah_ret < b)
    print(f'| +{a:.0%}…{"" if b > 50 else f"{b:.0%}"} | ' + ' | '.join(cell(A[m]['y_' + k]) for k in ('0400', '0700', '0900', '0930')) +
          f' | {100*A[m].ah_last_ret.median():+.0f} % | {A[m].sq.median():+.0f} % |')
B = A[A.ah_ret >= 0.5]
print(f'\n## the ≥ +50 % spikes ({len(B):,}): splits at the 04:00 entry\n')
def tab(lab, groups):
    print(f'| {lab} | 04:00 | 09:30 |\n|---|---|---|')
    for gl, m in groups: print(f'| {gl} | {cell(B[m].y_0400)} | {cell(B[m].y_0930)} |')
    print()
tab('era', [(f'{y0}–{y1}', (B.yr >= y0) & (B.yr <= y1)) for y0, y1 in ((2016, 2020), (2021, 2023), (2024, 2026))])
tab('D close', [('< $1', B.close < 1), ('$1–3', (B.close >= 1) & (B.close < 3)), ('$3–10', (B.close >= 3) & (B.close < 10)), ('≥ $10', B.close >= 10)])
tab('20-day $ volume', [('< $1M', B.adv20 < 1e6), ('$1–5M', (B.adv20 >= 1e6) & (B.adv20 < 5e6)), ('$5–20M', (B.adv20 >= 5e6) & (B.adv20 < 20e6)), ('≥ $20M', B.adv20 >= 20e6)])
tab('the evening last vs the high', [('kept ≥ 80 % of the spike', B.ah_last_ret >= 0.8 * B.ah_ret), ('kept 50–80 %', (B.ah_last_ret >= 0.5 * B.ah_ret) & (B.ah_last_ret < 0.8 * B.ah_ret)),
                                     ('kept < 50 %', B.ah_last_ret < 0.5 * B.ah_ret)])
tab('after-hours $', [('$50k–250k', B.ah_dv < 250e3), ('$250k–1M', (B.ah_dv >= 250e3) & (B.ah_dv < 1e6)), ('≥ $1M', B.ah_dv >= 1e6)])
N = B[B.news_era]
print(f'## news era (2023-09-08 … 2026-11-27): {len(N)} spikes ≥ +50 %\n\n| | 04:00 | 09:30 |\n|---|---|---|')
for gl, m in (('a release 16:00–20:00', N.release), ('NO release', ~N.release)):
    print(f'| {gl} | {cell(N[m].y_0400)} | {cell(N[m].y_0930)} |')
print(f'\n04:00–04:30 $ traded on D+1 (median, ≥ +50 %): ${B.dv_0400_0430.median():,.0f}; < $5k: {(B.dv_0400_0430 < 5000).mean():.0%}')
print(f'worst 04:00 trades: ' + ', '.join(f"{r.ticker} {r.day} {r.y_0400:+.0f} %" for r in B.sort_values('y_0400').head(8).itertuples()))
