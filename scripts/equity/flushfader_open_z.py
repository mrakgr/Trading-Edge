#!/usr/bin/env python3
r"""FlushFader — DON'T BUY A DIP THAT HAS FALLEN TOO MANY OPENING STANDARD DEVIATIONS (user 2026-12-10, after JEM 12-03:
FlushFader bought \$16.38, \$9.41, \$3.52, \$2.45 while the stock unravelled from ~\$16 to ~\$2 on a dilution dump).

For every trip of the reference book (data/equity/buildup/trips_ff_retail.parquet, 2020-01 → 2026-08) and every live
JEM 12-03 entry: the VOLUME-WEIGHTED mean and std of the 1 s prices of the first W minutes of the regular session
(09:30 → 09:30 + W, W = 30 / 60) — CAUSAL: a signal inside the window sees only the seconds before it — and
    z_W = (p_signal − mean_W) / std_W,   p_signal = the last 1 s price at or before the signal second (same tape).
Then the veto "no entry when z_W ≤ −k" on the whole book and the retail-gated production book (rshare_1200 ≥ 0.153):
PF flagged / PF kept, the year table, and the random-removal control (the same number of trips removed at random,
1,000 draws: where the veto's kept-PF falls in that distribution).
Lookahead: every input is on the tape before the signal second.

    cd research && python3 scripts/equity/flushfader_open_z.py > data/equity/flushfader_open_z.md 2> logs/flushfader_open_z.log
"""
import glob, json, os, sys
from concurrent.futures import ProcessPoolExecutor
import duckdb, numpy as np, pandas as pd

TAPE = 'data/intraday_1s_slim'
RTH0 = 34200
WS = (5, 10, 15, 30, 60)
KS = (1, 1.5, 2, 3, 4, 5)
OUT = 'data/equity/flushfader_open_z_w5-60.parquet'


def day_stats(arg):
    d, T = arg
    con = duckdb.connect(); con.execute("set memory_limit='1500MB'; set threads=1")
    con.register('t', T)
    cols = []
    for W in WS:
        cols.append(f"""
          sum(b.vwap * b.volume) filter (where b.bucket >= {RTH0} and b.bucket < least({RTH0 + W * 60}, t.signal_sec))
            / nullif(sum(b.volume) filter (where b.bucket >= {RTH0} and b.bucket < least({RTH0 + W * 60}, t.signal_sec)), 0) as m{W},
          sum(b.vwap * b.vwap * b.volume) filter (where b.bucket >= {RTH0} and b.bucket < least({RTH0 + W * 60}, t.signal_sec))
            / nullif(sum(b.volume) filter (where b.bucket >= {RTH0} and b.bucket < least({RTH0 + W * 60}, t.signal_sec)), 0) as q{W},
          count(*) filter (where b.bucket >= {RTH0} and b.bucket < least({RTH0 + W * 60}, t.signal_sec)) as n{W}""")
    q = f"""select t.key, arg_max(b.vwap, b.bucket) filter (where b.bucket <= t.signal_sec) as p_sig, {','.join(cols)}
            from t join read_parquet('{TAPE}/{d}.parquet') b on b.ticker = t.symbol
            where b.bucket <= t.signal_sec and b.bucket >= {RTH0 - 1}
            group by t.key"""
    r = con.execute(q).df()
    for W in WS:
        sd = np.sqrt(np.maximum(r[f'q{W}'] - r[f'm{W}'] ** 2, 0))
        r[f'sd{W}'] = sd
        r[f'z{W}'] = (r.p_sig - r[f'm{W}']) / sd.where(sd > 0)
    return r[['key', 'p_sig'] + [c for W in WS for c in (f'm{W}', f'sd{W}', f'n{W}', f'z{W}')]]


def pf(r):
    g, l = r[r > 0].sum(), -r[r < 0].sum()
    return np.inf if l == 0 else g / l


def jem_live():
    """JEM 12-03's live FlushFader signals from the OMS journal (the private repo's copy), as pseudo-trips."""
    f = '../out/oms-live/2026-12-03/trade.ndjson'
    rows = []
    if os.path.exists(f):
        for l in open(f):
            e = json.loads(l)['event']
            if e['kind'] == 'SignalRow' and e['ticker'] == 'JEM' and e['signal']['pf1'] > 0:
                t = pd.Timestamp(e['time'])
                rows.append(dict(key=-1 - len(rows), symbol='JEM', signal_sec=t.hour * 3600 + t.minute * 60 + t.second,
                                 sig_time=e['time'][11:19], sig_px=e['signal']['price']))
    return pd.DataFrame(rows)


def main():
    B = pd.read_parquet('data/equity/buildup/trips_ff_retail.parquet')
    B = B[B.trade_date.map(lambda d: os.path.exists(f'{TAPE}/{d}.parquet'))].reset_index(drop=True)
    print(f'{len(B):,} trips with a 1 s tape day', file=sys.stderr)
    J = jem_live()
    jobs = [(d, g[['key', 'symbol', 'signal_sec']].copy()) for d, g in B.groupby('trade_date')]
    if len(J): jobs.append(('2026-12-03', J[['key', 'symbol', 'signal_sec']].copy()))
    if os.path.exists(OUT):
        Z = pd.read_parquet(OUT)
    else:
        out = []
        with ProcessPoolExecutor(6) as ex:
            for i, r in enumerate(ex.map(day_stats, jobs, chunksize=4)):
                out.append(r)
                if (i + 1) % 200 == 0: print(f'  {i + 1}/{len(jobs)} days', file=sys.stderr, flush=True)
        Z = pd.concat(out, ignore_index=True)
        Z.to_parquet(OUT, index=False)
    T = B.merge(Z, on='key', how='left')
    T['r'] = T.ret_exit
    T['year'] = T.trade_date.str[:4]
    T['gate'] = T.rshare_1200 >= 0.153
    rng = np.random.default_rng(20261210)

    print('# FlushFader × the opening-window z (§ user 2026-12-10)\n')
    print(f'{len(T):,} trips (2020-01 → 2026-08) with a tape day; z30 known {T.z30.notna().mean():.1%}, z60 {T.z60.notna().mean():.1%}. '
          f'z = (price at the signal − the volume-weighted mean of 09:30 → 09:30+W) / its volume-weighted std, causal.\n')
    q = T[['z30', 'z60']].quantile([.01, .05, .1, .25, .5, .75]).round(2)
    print('## The z distribution over the book\n'); print(q.to_markdown(), '\n')

    if len(J):
        Jz = J.merge(Z, on='key')
        print('## JEM 2026-12-03 — the live FlushFader signals\n')
        print(Jz[['sig_time', 'sig_px', 'p_sig', 'm30', 'sd30', 'z30', 'm60', 'sd60', 'z60']].round(3).to_markdown(index=False), '\n')

    for book, X in [('all trips', T), ('retail-gated (production)', T[T.gate])]:
        rows = []
        for W in WS:
            for k in KS:
                fl = X[f'z{W}'] <= -k
                n = int(fl.sum())
                if n == 0: continue
                kept = X.r[~fl]
                # random-removal control: PF after removing n random trips
                ctrl = np.array([pf(X.r.drop(X.index[rng.choice(len(X), n, replace=False)])) for _ in range(1000)])
                rows.append(dict(W=W, k=k, flagged=n, pct=n / len(X) * 100, pf_flagged=pf(X.r[fl]),
                                 mean_flagged=X.r[fl].mean() * 100, pf_kept=pf(kept), pf_all=pf(X.r),
                                 vs_random_pct=(ctrl < pf(kept)).mean() * 100))
        print(f'## The veto "no entry when z_W ≤ −k" — {book} ({len(X):,} trips, PF {pf(X.r):.3f})\n')
        print(pd.DataFrame(rows).round(3).to_markdown(index=False), '\n')

    for W, k in [(30, 3), (60, 3), (30, 2)]:
        fl = T[f'z{W}'] <= -k
        g = T.groupby('year').apply(lambda x: pd.Series(dict(
            n=len(x), flagged=int((x[f'z{W}'] <= -k).sum()), pf_flagged=pf(x.r[x[f'z{W}'] <= -k]),
            pf_kept=pf(x.r[~(x[f'z{W}'] <= -k)]), pf_all=pf(x.r))), include_groups=False)
        print(f'## By year — z{W} ≤ −{k} (all trips)\n'); print(g.round(3).to_markdown(), '\n')

    # the bucket table: where in z does the book make / lose money
    b = pd.cut(T.z30, [-np.inf, -5, -4, -3, -2, -1, 0, np.inf])
    g = T.groupby(b, observed=True).r.agg(n='size', mean=lambda r: r.mean() * 100, pf=pf)
    print('## The book by z30 bucket (all trips)\n'); print(g.round(3).to_markdown(), '\n')


if __name__ == '__main__':
    main()
