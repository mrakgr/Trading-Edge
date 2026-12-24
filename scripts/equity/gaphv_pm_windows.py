#!/usr/bin/env python3
r"""GH-34 (2026-12-24, user: "Would calculating the premarket volatility or rate in a wider window help? Let's try comparing the wider
variants to the narrow ones we're using currently.") — pm volat (the 30 s slot volat) and pm rate (traded seconds / the window's
seconds) over windows [start, 09:25), start = 04:00 / 06:00 / 07:00 / 08:00 / 08:25 / 08:55 (GH-2's: 08:55), for the U0930 / D0930
events; then, on the PRODUCTION returns (gaphv_open_prod.py): each variant's partial rank correlation with r (controls log rvol,
pm pos), and the 4-feature model (GH-31) refit on 2016–20 with that window — its out-of-sample Spearman and, for U0930, the
+3 % gate (GH-33).
    cd research && python3 scripts/equity/gaphv_pm_windows.py build > logs/gaphv_pm_windows.log 2>&1
    cd research && python3 scripts/equity/gaphv_pm_windows.py > data/equity/gaphv/pm_windows.md 2>> logs/gaphv_pm_windows.log"""
import sys, os, time, duckdb, numpy as np, pandas as pd
from multiprocessing import Pool
sys.path.insert(0, 'scripts/equity')
BARS, OUT, END = 'data/intraday_1s_slim', 'data/equity/gaphv/pm_windows.parquet', 33900
STARTS = {'0400': 14400, '0600': 21600, '0700': 25200, '0800': 28800, '0825': 30300, '0855': 32100}
def volat(sec, px, vol, lo, hi):
    w = (sec >= lo) & (sec < hi)
    if w.sum() < 2: return np.nan
    s, p, v = (sec[w] - lo) // 30, px[w], vol[w]
    u, inv = np.unique(s, return_inverse=True)
    sv = np.bincount(inv, p * v) / np.bincount(inv, v); sv = sv[np.isfinite(sv) & (sv > 0)]
    return 1e4 * np.mean(np.abs(np.diff(np.log(sv)))) if len(sv) >= 2 else np.nan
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
        for k, lo in STARTS.items():
            r[f'pmv_{k}'] = volat(sec, px, vol, lo, END); r[f'pmr_{k}'] = ((sec >= lo) & (sec < END)).sum() / (END - lo)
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
            if i % 400 == 0: print(f'{i}/{len(jobs)} days {len(res):,} {time.time() - t0:.0f}s', flush=True)
    R = pd.DataFrame(res); R['d'] = pd.to_datetime(R.d).dt.date; R.to_parquet(OUT, index=False)
    print(f'wrote {len(R):,}, {time.time() - t0:.0f}s'); sys.exit(0)

from gaphv_open_prod import prod
P = prod()
E = pd.read_parquet('data/equity/gaphv/events.parquet'); F = pd.read_parquet('data/equity/gaphv/features.parquet')
X = (P.merge(E[['ticker', 'd', 'rvpm']], on=['ticker', 'd']).merge(F[['ticker', 'd', 'pm_pos']], on=['ticker', 'd'])
      .merge(pd.read_parquet(OUT), on=['ticker', 'd']))
X['dd'] = pd.to_datetime(X.d); X['lrv'] = np.log(X.rvpm); X['pos'] = X.pm_pos
W = [('fit 2016–20', lambda d: d <= '2020-12-31'), ('test 2021 … 09-04', lambda d: (d > '2020-12-31') & (d <= '2026-09-04')), ('held out', lambda d: d > '2026-09-04')]
def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
rk = lambda s: s.rank(pct=True).values
def partial(S, f):
    out = []
    for _, w in W:
        T = S[w(S.dd)].dropna(subset=[f, 'pos', 'lrv', 'r_prod']); C = np.column_stack([np.ones(len(T)), rk(T.lrv), rk(T.pos)])
        ry = rk(T.r_prod) - C @ np.linalg.lstsq(C, rk(T.r_prod), rcond=None)[0]; rf = rk(T[f]) - C @ np.linalg.lstsq(C, rk(T[f]), rcond=None)[0]
        out.append(np.corrcoef(ry, rf)[0, 1])
    return out
def model(S, k, side):
    FE = ['lrv', f'lv_{k}', f'pmr_{k}', 'pos']
    S = S.copy(); S[f'lv_{k}'] = np.log(S[f'pmv_{k}'].clip(lower=1)); S = S.dropna(subset=FE + ['r_prod'])
    tr = W[0][1](S.dd); lo, hi = S.r_prod[tr].quantile([0.01, 0.99])
    cl = {f: S[f][tr].quantile([0.01, 0.99]).values for f in FE}
    Z = pd.DataFrame({f: S[f].clip(*cl[f]) for f in FE}); Z = (Z - Z[tr].mean()) / Z[tr].std()
    A = np.column_stack([np.ones(tr.sum()), Z[tr].values]); b, *_ = np.linalg.lstsq(A, S.r_prod[tr].clip(lo, hi).values, rcond=None)
    res = S.r_prod[tr].clip(lo, hi).values - A @ b; se = np.sqrt(np.diag(res @ res / (len(res) - A.shape[1]) * np.linalg.inv(A.T @ A)))
    S['pred'] = b[0] + Z.values @ b[1:]
    rho = [S[w(S.dd)][['pred', 'r_prod']].corr(method='spearman').iloc[0, 1] for _, w in W]
    gate = [pf(S[w(S.dd) & (S.pred >= 3)].r_prod) for _, w in W] if side == 'U0930' else None
    return b, se, rho, gate, [((w(S.dd)) & (S.pred >= 3)).sum() for _, w in W]
for side in ('U0930', 'D0930'):
    S = X[X.side == side]
    print(f'# {side}: {len(S):,} trades\n')
    print('## each variant alone: partial rank ρ with r (controls rvol, pm pos) — fit / test / held out\n')
    print('| window | pm volat | pm rate | ρ(volat, rate) | median volat bp · rate |\n|---|---|---|---|---|')
    for k in STARTS:
        v, r = partial(S, f'pmv_{k}'), partial(S, f'pmr_{k}')
        c = S[[f'pmv_{k}', f'pmr_{k}']].corr(method='spearman').iloc[0, 1]
        print(f'| {k[:2]}:{k[2:]}–09:25 | ' + ' / '.join(f'{x:+.3f}' for x in v) + ' | ' + ' / '.join(f'{x:+.3f}' for x in r) +
              f' | {c:+.2f} | {S[f"pmv_{k}"].median():.0f} · {S[f"pmr_{k}"].median():.3f} |')
    print('\n## the 4-feature model with that window (volat AND rate from it), fit 2016–20\n')
    print('| window | volat (t) | rate (t) | Spearman fit / test / held out |' + (' +3 % gate: n · PF test / held out |' if side == 'U0930' else '') +
          '\n|---|---|---|---|' + ('---|' if side == 'U0930' else ''))
    for k in STARTS:
        b, se, rho, gate, n = model(S, k, side)
        g = f' {n[1]} / {n[2]} · {gate[1]:.2f} / {gate[2]:.2f} |' if gate else ''
        print(f'| {k[:2]}:{k[2:]}–09:25 | {b[2]:+.2f} ({b[2]/se[2]:+.1f}) | {b[3]:+.2f} ({b[3]/se[3]:+.1f}) | ' + ' / '.join(f'{x:+.3f}' for x in rho) + ' |' + g)
    print()
