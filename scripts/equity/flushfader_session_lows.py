#!/usr/bin/env python3
r"""S49au (2026-12-17) — SESSION-LOW COUNTERS as a FlushFader feature (user: "I also thought that we should test the new session
lows counter as a feature. Currently we're using only the 20m counters, and I wonder if using session lows might allow us to
eliminate some bad trades?"). The production book (V2-49 + the retail gate, as S49ar-at). From the 1 s tape (intraday_1s_slim,
09:30:00 → the signal second, CAUSAL): a NEW SESSION LOW = a bar whose vwap is below every earlier bar's since 09:30;
  sl_all      the new session lows since 09:30
  sl_high     the new session lows since the session high (the bar of the highest vwap so far)
  sl_600      the new session lows in the last 600 s
Report: quintiles by each (raw PF, sized PF, the year table), the worst cell as a veto (d_eq, the random null).
    cd research && python3 scripts/equity/flushfader_session_lows.py > data/equity/flushfader_session_lows.md 2> logs/flushfader_session_lows.log
"""
import os, sys
from concurrent.futures import ProcessPoolExecutor
import duckdb, numpy as np, pandas as pd
TAPE, RTH0, OUT = 'data/intraday_1s_slim', 34200, 'data/equity/flushfader_session_lows.parquet'

def day_counts(arg):
    d, T = arg
    con = duckdb.connect(); con.execute("set memory_limit='1500MB'; set threads=1")
    tk = "','".join(T.symbol.unique())
    b = con.execute(f"select ticker, bucket, vwap from read_parquet('{TAPE}/{d}.parquet') where ticker in ('{tk}') and volume > 0 "
                    f"and bucket >= {RTH0} and bucket <= {int(T.signal_sec.max())} order by ticker, bucket").df()
    out = []
    for sym, g in T.groupby('symbol'):
        x = b[b.ticker == sym]
        if len(x) == 0:
            out += [dict(key=k, sl_all=np.nan, sl_high=np.nan, sl_600=np.nan) for k in g.key]; continue
        bk, v = x.bucket.to_numpy(), x.vwap.to_numpy()
        prevmin = np.minimum.accumulate(np.r_[np.inf, v[:-1]])
        newlow = v < prevmin; newlow[0] = False                      # the first bar is the low by default, not a new one
        hi_idx = np.maximum.accumulate(np.where(v == np.maximum.accumulate(v), np.arange(len(v)), 0))   # index of the running high
        cs = np.cumsum(newlow)
        for r in g.itertuples():
            i = np.searchsorted(bk, r.signal_sec, side='right') - 1
            if i < 0: out.append(dict(key=r.key, sl_all=np.nan, sl_high=np.nan, sl_600=np.nan)); continue
            j = np.searchsorted(bk, r.signal_sec - 600, side='right') - 1
            h = hi_idx[i]
            out.append(dict(key=r.key, sl_all=int(cs[i]), sl_high=int(cs[i] - cs[h]), sl_600=int(cs[i] - (cs[j] if j >= 0 else 0))))
    return pd.DataFrame(out)

def pf(x):
    x = np.asarray(x, float); w = x[x > 0].sum(); l = -x[x < 0].sum()
    return np.inf if l == 0 else w / l

def main():
    B = pd.read_parquet('data/flushfaderv2/retail_gate_book.parquet')
    B = B[B.rshare >= 0.153].reset_index(drop=True); B['key'] = np.arange(len(B))
    if os.path.exists(OUT): Z = pd.read_parquet(OUT)
    else:
        jobs = [(d, g[['key', 'symbol', 'signal_sec']].copy()) for d, g in B.groupby('trade_date') if os.path.exists(f'{TAPE}/{d}.parquet')]
        out = []
        with ProcessPoolExecutor(6) as ex:
            for i, r in enumerate(ex.map(day_counts, jobs, chunksize=4)):
                out.append(r)
                if (i + 1) % 200 == 0: print(f'  {i + 1}/{len(jobs)} days', file=sys.stderr, flush=True)
        Z = pd.concat(out, ignore_index=True); Z.to_parquet(OUT, index=False)
    T = B.merge(Z, on='key', how='left'); T['year'] = T.trade_date.str[:4]
    T = T[T.sl_all.notna()].reset_index(drop=True)
    print('# S49au FlushFader by its SESSION-LOW counters (the production book)\n')
    print(f'{len(T):,} trips (counters known); raw PF {pf(T.r):.3f}, sized {pf(T.sr):.3f}, eq {15 * T.sr.sum():,.0f} %. '
          f'Medians: sl_all {T.sl_all.median():.0f}, sl_high {T.sl_high.median():.0f}, sl_600 {T.sl_600.median():.0f}.\n')
    for col in ('sl_all', 'sl_high', 'sl_600'):
        print(f'## {col}\n')
        print('| quintile | trips | PF raw | mean | PF sized | eq of these | raw PF by year 2020 … 2026 |'); print('|---|---|---|---|---|---|---|')
        for k, g in T.groupby(pd.qcut(T[col], 5, duplicates='drop'), observed=True):
            yrs = ' '.join(f'{pf(g[g.year == y].r):.2f}' for y in sorted(T.year.unique()))
            print(f'| {k.left:.0f} … {k.right:.0f} | {len(g)} | {pf(g.r):.2f} | {g.r.mean() * 1e4:+.0f} bp | {pf(g.sr):.2f} | {15 * g.sr.sum():+.0f} | {yrs} |')
        print()
    T.to_parquet('data/equity/flushfader_session_lows_book.parquet', index=False)

if __name__ == '__main__':
    main()
