#!/usr/bin/env python3
r"""GH-39 (2026-12-24, user: "What about if we used the OLS slope instead?") — the premarket TREND as an OLS slope: ln(the minute VWAP) on
the minute, over [start, 09:25) for start 04:00 / 08:00 / 08:55; `slope` in % an hour, `tslope` its t-statistic (the slope / its s.e.:
how steady the drift is). Compared with GH-2's pm_trend (the last 1 s VWAP before 09:25 / the premarket VWAP − 1) on D0930 (rvol ≥ 0.25,
no earnings: gaphv_d0930_lowrvol.py's frame) and U0930, production exits: quintiles cut on 2016–20 and the partial rank ρ with r
(controls: log rvol, log pm volat).
    cd research && python3 scripts/equity/gaphv_pm_slope.py build > logs/gaphv_pm_slope.log 2>&1
    cd research && python3 scripts/equity/gaphv_pm_slope.py > data/equity/gaphv/pm_slope.md 2>> logs/gaphv_pm_slope.log"""
import sys, os, time, duckdb, numpy as np, pandas as pd
from multiprocessing import Pool
sys.path.insert(0, 'scripts/equity')
BARS, OUT, END = 'data/intraday_1s_slim', 'data/equity/gaphv/pm_slope.parquet', 33900
STARTS = {'0400': 14400, '0800': 28800, '0855': 32100}
def ols(sec, px, vol, lo):
    w = (sec >= lo) & (sec < END)
    if w.sum() < 3: return np.nan, np.nan
    m = (sec[w] - lo) // 60; u, inv = np.unique(m, return_inverse=True)
    v = np.bincount(inv, px[w] * vol[w]) / np.bincount(inv, vol[w]); ok = np.isfinite(v) & (v > 0)
    x, y = u[ok].astype(float), np.log(v[ok])
    if len(x) < 5: return np.nan, np.nan
    xm = x - x.mean(); sxx = (xm ** 2).sum()
    if sxx <= 0: return np.nan, np.nan
    b = (xm * (y - y.mean())).sum() / sxx; res = y - y.mean() - b * xm
    se = np.sqrt((res ** 2).sum() / (len(x) - 2) / sxx) if len(x) > 2 else np.nan
    return 100 * 60 * b, (b / se if se and se > 0 else np.nan)
def day(args):
    d, tk = args
    f = f'{BARS}/{d}.parquet'
    if not os.path.exists(f): return []
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    B = con.execute(f"""SELECT ticker, bucket, vwap, volume FROM '{f}' WHERE ticker IN (SELECT unnest(?)) AND bucket >= 14400 AND bucket < {END}
                        AND volume > 0 AND vwap > 0 ORDER BY ticker, bucket""", [tk]).df()
    out = []
    for t, g in B.groupby('ticker'):
        sec, px, vol = g.bucket.values, g.vwap.values.astype(float), g.volume.values.astype(float)
        r = {'ticker': t, 'd': d}
        for k, lo in STARTS.items(): r[f'slope_{k}'], r[f'tslope_{k}'] = ols(sec, px, vol, lo)
        out.append(r)
    return out
if len(sys.argv) > 1 and sys.argv[1] == 'build':
    t0 = time.time()
    E = pd.read_parquet('data/equity/gaphv/events.parquet', columns=['ticker', 'd', 'u0930', 'd0930']); E = E[E.u0930 | E.d0930]
    jobs = [(str(pd.Timestamp(d).date()), list(g.ticker)) for d, g in E.groupby('d')]
    res = []
    with Pool(8) as p:
        for i, r in enumerate(p.imap_unordered(day, jobs, chunksize=4)):
            res.extend(r)
            if i % 400 == 0: print(f'{i}/{len(jobs)} {len(res):,} {time.time() - t0:.0f}s', flush=True)
    R = pd.DataFrame(res); R['d'] = pd.to_datetime(R.d).dt.date; R.to_parquet(OUT, index=False); print(f'wrote {len(R):,}, {time.time() - t0:.0f}s'); sys.exit(0)

src = open('scripts/equity/gaphv_d0930_lowrvol.py').read().split("def pf(x):")[0]
exec(src)                                                     # X: D0930 with r_prod, rvpm, earn
from gaphv_open_prod import prod
U = prod(); U = U[U.side == 'U0930'].merge(E[['ticker', 'd', 'rvpm']], on=['ticker', 'd']); U['dd'] = pd.to_datetime(U.d); U['earn'] = False
F = pd.read_parquet('data/equity/gaphv/features.parquet')[['ticker', 'd', 'pm_trend', 'pm_volat']]
SL = pd.read_parquet(OUT)
def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
rk = lambda s: s.rank(pct=True).values
FE = ['pm_trend'] + [f'{p}_{k}' for k in STARTS for p in ('slope', 'tslope')]
for side, S in (('D0930 (rvol ≥ 0.25, no earnings)', X[(X.rvpm >= 0.25) & ~X.earn]), ('U0930', U)):
    S = S.merge(F, on=['ticker', 'd'], how='left').merge(SL, on=['ticker', 'd'], how='left')
    S['lrv'] = np.log(S.rvpm); S['lvol'] = np.log(S.pm_volat.clip(lower=1))
    W = [('2016–20', S.dd <= '2020-12-31', 4.4), ('2021 … 09-04', (S.dd > '2020-12-31') & (S.dd <= '2026-09-04'), 5.68), ('held out', S.dd > '2026-09-04', 0.30)]
    print(f'# {side}: {len(S):,} trades\n')
    print('## partial rank ρ with r (controls log rvol, log pm volat) — and the PF of Q1 / Q5 (quintiles cut on 2016–20), per window\n')
    print('| feature | ρ 2016–20 / 2021… / held out | Q1 PF (low: falling) | Q5 PF (high: rising) | ρ with pm_trend |\n|---|---|---|---|---|')
    for f in FE:
        rho, q1, q5 = [], [], []
        cuts = S[W[0][1]][f].quantile([0.2, 0.8]).values
        for _, w, _ in W:
            T = S[w].dropna(subset=[f, 'lrv', 'lvol', 'r_prod']); C = np.column_stack([np.ones(len(T)), rk(T.lrv), rk(T.lvol)])
            ry = rk(T.r_prod) - C @ np.linalg.lstsq(C, rk(T.r_prod), rcond=None)[0]; rf = rk(T[f]) - C @ np.linalg.lstsq(C, rk(T[f]), rcond=None)[0]
            rho.append(np.corrcoef(ry, rf)[0, 1]); q1.append(pf(T[T[f] <= cuts[0]].r_prod)); q5.append(pf(T[T[f] > cuts[1]].r_prod))
        c = S[[f, 'pm_trend']].corr(method='spearman').iloc[0, 1]
        print(f'| {f} | ' + ' / '.join(f'{v:+.3f}' for v in rho) + ' | ' + ' / '.join(f'{v:.2f}' for v in q1) + ' | ' + ' / '.join(f'{v:.2f}' for v in q5) + f' | {c:+.2f} |')
    print()
