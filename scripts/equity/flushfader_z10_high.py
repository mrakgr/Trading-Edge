#!/usr/bin/env python3
r"""S49aw (2026-12-17) — z10 with the distance from the SESSION HIGH in opening standard deviations (user: "What if we used the z10
as now, but measured the distance in standard deviations from the session high?"). The production book (S49ar-av);
zhigh = (p_signal − the session high) / sd10 — the session high = the highest 1 s vwap 09:30:00 → the signal second (causal),
sd10 = z10's volume-weighted sd of 09:30-09:40. The high ≥ the opening window's mean, so zhigh ≤ z10 always: with z10 ≤ −15 the
extra condition only bites beyond −15. Vetoes: z10 ≤ −15 & zhigh ≤ −k; zhigh alone; vs the live (z10 ≤ −15 & > 10 % below
yesterday's low).
    cd research && python3 scripts/equity/flushfader_z10_high.py > data/equity/flushfader_z10_high.md 2> logs/flushfader_z10_high.log
"""
import os, sys
from concurrent.futures import ProcessPoolExecutor
import duckdb, numpy as np, pandas as pd
TAPE, RTH0, OUT = 'data/intraday_1s_slim', 34200, 'data/equity/flushfader_session_high.parquet'

def day_high(arg):
    d, T = arg
    con = duckdb.connect(); con.execute("set memory_limit='1GB'; set threads=1")
    con.register('t', T)
    return con.execute(f"""select t.key, max(b.vwap) as sess_high from t join read_parquet('{TAPE}/{d}.parquet') b on b.ticker = t.symbol
                           where b.volume > 0 and b.bucket >= {RTH0} and b.bucket <= t.signal_sec group by t.key""").df()

def pf(x):
    x = np.asarray(x, float); w = x[x > 0].sum(); l = -x[x < 0].sum()
    return np.inf if l == 0 else w / l

def main():
    B = pd.read_parquet('data/flushfaderv2/retail_gate_book.parquet')
    B = B[B.rshare >= 0.153].reset_index(drop=True); B['key'] = np.arange(len(B))
    if os.path.exists(OUT): H = pd.read_parquet(OUT)
    else:
        jobs = [(d, g[['key', 'symbol', 'signal_sec']].copy()) for d, g in B.groupby('trade_date') if os.path.exists(f'{TAPE}/{d}.parquet')]
        out = []
        with ProcessPoolExecutor(4) as ex:
            for i, r in enumerate(ex.map(day_high, jobs, chunksize=4)):
                out.append(r)
                if (i + 1) % 400 == 0: print(f'  {i + 1}/{len(jobs)} days', file=sys.stderr, flush=True)
        H = pd.concat(out, ignore_index=True); H.to_parquet(OUT, index=False)
    Z = pd.read_parquet('data/equity/flushfader_open_z_prod.parquet')
    T = B.merge(Z[['key', 'p_sig', 'z10', 'sd10']], on='key').merge(H, on='key')
    con = duckdb.connect('data/trading.db', read_only=True); con.execute("set memory_limit='2GB'")
    con.register('k', T[['symbol']].drop_duplicates())
    D = con.execute("""select ticker as symbol, cast(date as varchar) as trade_date, n, lag(low * n) over (partition by ticker order by date) as low1
                       from daily_adjusted where ticker in (select symbol from k)""").df()
    T = T.merge(D, on=['symbol', 'trade_date'], how='left')
    T['dl'] = T.p_sig * T.n / T.low1 - 1
    T['zh'] = (T.p_sig - T.sess_high) / T.sd10.where(T.sd10 > 0)
    T = T[T.z10.notna() & T.zh.notna() & T.dl.notna()].reset_index(drop=True); T['year'] = T.trade_date.str[:4]
    rng = np.random.default_rng(9)
    print('# S49aw z10 with the distance from the SESSION HIGH in opening sds\n')
    print(f'{len(T):,} trips; zhigh median {T.zh.median():.1f}, p5 {T.zh.quantile(.05):.1f}, p1 {T.zh.quantile(.01):.1f}; '
          f'zhigh ≤ z10 on {(T.zh <= T.z10 + 1e-9).mean():.1%}; corr {T[["zh", "z10"]].corr().iloc[0, 1]:.2f}.\n')
    print('| veto | n | PF flagged | mean | sized PF kept | d_eq | vs random | flagged raw PF by year 2020 … 2026 (n) |'); print('|---|---|---|---|---|---|---|---|')
    def row(nm, f):
        x, k = T[f], T[~f]
        null = np.array([pf(T.sr.drop(rng.choice(len(T), f.sum(), replace=False)).values) for _ in range(500)])
        yrs = ' '.join(f'{pf(x[x.year == y].r):.2f}({(x.year == y).sum()})' for y in sorted(T.year.unique()))
        print(f'| {nm} | {f.sum()} | {pf(x.r):.2f} | {x.r.mean() * 1e4:+.0f} bp | {pf(k.sr):.3f} | {-15 * x.sr.sum():+.1f} | {(null < pf(k.sr)).mean():.0%} | {yrs} |')
    z = T.z10 <= -15
    row('**live: z10 ≤ −15 & LOW > 10 %**', z & (T.dl < -0.10))
    row('z10 ≤ −15 alone', z)
    for k in (20, 25, 30, 40, 50): row(f'z10 ≤ −15 & zhigh ≤ −{k}', z & (T.zh <= -k))
    for k in (25, 40): row(f'zhigh ≤ −{k} alone', T.zh <= -k)
    for k in (25, 40): row(f'z10 ≤ −15 & zhigh ≤ −{k} & LOW > 10 %', z & (T.zh <= -k) & (T.dl < -0.10))
    n = int((z & (T.dl < -0.10)).sum()); q = np.sort(T[z].zh.values)[n - 1]
    row(f'iso-trip: z10 ≤ −15 & zhigh ≤ {q:.1f} (n {n})', z & (T.zh <= q))
    # the user's rule (2026-12-17: "the distance from the open is what we should replace"): zhigh IN PLACE OF z10, with the low
    print('\n## zhigh in place of z10 (with the low > 10 %)\n')
    print('| veto | n | PF flagged | mean | sized PF kept | d_eq | vs random | flagged raw PF by year 2020 … 2026 (n) |'); print('|---|---|---|---|---|---|---|---|')
    L = T.dl < -0.10
    row('**live: z10 ≤ −15 & LOW > 10 %**', z & L)
    for k in (15, 20, 25, 30, 40, 50): row(f'zhigh ≤ −{k} & LOW > 10 %', (T.zh <= -k) & L)
    q2 = np.sort(T[L].zh.values)[n - 1]
    row(f'iso-trip: zhigh ≤ {q2:.1f} & LOW > 10 % (n {n})', (T.zh <= q2) & L)

if __name__ == '__main__':
    main()
