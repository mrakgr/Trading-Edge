#!/usr/bin/env python3
r"""GH-41 (2026-12-24, user: "Let's also test the OLS slope of log volume") — the premarket VOLUME trend: OLS of ln(1 + the minute's shares) on the
minute over [start, 09:25), EVERY minute of the window (zero-volume minutes included), start 04:00 / 08:00 / 08:55; `vslope` in log units an
hour, `tvslope` its t. On D0930 (rvol ≥ 0.25, no earnings) and U0930, production exits: partial rank ρ with r (controls log rvol, log pm
volat), the low / high quintile PF (cut on 2016–20); and in U0930's score (GH-31's four + the best variant).
    cd research && python3 scripts/equity/gaphv_pm_vslope.py build > logs/gaphv_pm_vslope.log 2>&1
    cd research && python3 scripts/equity/gaphv_pm_vslope.py > data/equity/gaphv/pm_vslope.md 2>> logs/gaphv_pm_vslope.log"""
import sys, os, time, duckdb, numpy as np, pandas as pd
from multiprocessing import Pool
sys.path.insert(0, 'scripts/equity')
BARS, OUT, END = 'data/intraday_1s_slim', 'data/equity/gaphv/pm_vslope.parquet', 33900
STARTS = {'0400': 14400, '0800': 28800, '0855': 32100}
def ols(sec, vol, lo):
    nmin = (END - lo) // 60
    w = (sec >= lo) & (sec < END)
    v = np.bincount(((sec[w] - lo) // 60).astype(int), vol[w], minlength=nmin)[:nmin]
    y = np.log1p(v); x = np.arange(nmin, dtype=float); xm = x - x.mean(); sxx = (xm ** 2).sum()
    b = (xm * (y - y.mean())).sum() / sxx; res = y - y.mean() - b * xm
    se = np.sqrt((res ** 2).sum() / (nmin - 2) / sxx)
    return 60 * b, (b / se if se > 0 else np.nan)
def ols_nz(sec, vol, lo):
    """the TRADED minutes only (user: "filtering out the 0 volume minutes … by timestamps in the x axis"): ln(the minute's shares) on its minute"""
    w = (sec >= lo) & (sec < END)
    if w.sum() < 3: return np.nan, np.nan
    m = ((sec[w] - lo) // 60).astype(int); u, inv = np.unique(m, return_inverse=True)
    if len(u) < 5: return np.nan, np.nan
    y = np.log(np.bincount(inv, vol[w])); x = u.astype(float); xm = x - x.mean(); sxx = (xm ** 2).sum()
    b = (xm * (y - y.mean())).sum() / sxx; res = y - y.mean() - b * xm
    se = np.sqrt((res ** 2).sum() / (len(x) - 2) / sxx)
    return 60 * b, (b / se if se > 0 else np.nan)
def day(args):
    d, tk = args
    f = f'{BARS}/{d}.parquet'
    if not os.path.exists(f): return []
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    B = con.execute(f"""SELECT ticker, bucket, volume FROM '{f}' WHERE ticker IN (SELECT unnest(?)) AND bucket >= 14400 AND bucket < {END}
                        AND volume > 0 ORDER BY ticker, bucket""", [tk]).df()
    out = []
    for t, g in B.groupby('ticker'):
        sec, vol = g.bucket.values, g.volume.values.astype(float)
        r = {'ticker': t, 'd': d}
        for k, lo in STARTS.items():
            r[f'vslope_{k}'], r[f'tvslope_{k}'] = ols(sec, vol, lo)
            r[f'vnz_{k}'], r[f'tvnz_{k}'] = ols_nz(sec, vol, lo)
        out.append(r)
    return out
if len(sys.argv) > 1 and sys.argv[1] == 'build':
    t0 = time.time()
    E = pd.read_parquet('data/equity/gaphv/events.parquet', columns=['ticker', 'd', 'u0930', 'd0930']); E = E[E.u0930 | E.d0930]
    jobs = [(str(pd.Timestamp(d).date()), list(g.ticker)) for d, g in E.groupby('d')]
    res = []
    with Pool(8) as p:
        for i, r in enumerate(p.imap_unordered(day, jobs, chunksize=4)): res.extend(r)
    R = pd.DataFrame(res); R['d'] = pd.to_datetime(R.d).dt.date; R.to_parquet(OUT, index=False); print(f'wrote {len(R):,}, {time.time() - t0:.0f}s'); sys.exit(0)

src = open('scripts/equity/gaphv_d0930_lowrvol.py').read().split("def pf(x):")[0]
exec(src)
from gaphv_open_prod import prod
U = prod(); U = U[U.side == 'U0930'].merge(E[['ticker', 'd', 'rvpm']], on=['ticker', 'd']); U['dd'] = pd.to_datetime(U.d); U['earn'] = False
F = pd.read_parquet('data/equity/gaphv/features.parquet')[['ticker', 'd', 'pm_volat', 'pm_rate', 'pm_pos']]
VS = pd.read_parquet(OUT)
def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
rk = lambda s: s.rank(pct=True).values
FE = [f'{p}_{k}' for k in STARTS for p in ('vslope', 'tvslope', 'vnz', 'tvnz')]
for side, S in (('D0930 (rvol ≥ 0.25, no earnings)', X[(X.rvpm >= 0.25) & ~X.earn]), ('U0930', U)):
    S = S.merge(F, on=['ticker', 'd'], how='left').merge(VS, on=['ticker', 'd'], how='left')
    S['lrv'] = np.log(S.rvpm); S['lvol'] = np.log(S.pm_volat.clip(lower=1))
    W = [('2016–20', S.dd <= '2020-12-31', 4.4), ('2021 … 09-04', (S.dd > '2020-12-31') & (S.dd <= '2026-09-04'), 5.68), ('held out', S.dd > '2026-09-04', 0.30)]
    print(f'# {side}: {len(S):,} trades\n\n| feature | partial ρ 2016–20 / 2021… / held out | Q1 PF (volume fading) | Q5 PF (volume building) | ρ with rvol / pm rate |\n|---|---|---|---|---|')
    for f in FE:
        rho, q1, q5 = [], [], []
        cuts = S[W[0][1]][f].quantile([0.2, 0.8]).values
        for _, w, _ in W:
            T = S[w].dropna(subset=[f, 'lrv', 'lvol', 'r_prod']); C = np.column_stack([np.ones(len(T)), rk(T.lrv), rk(T.lvol)])
            ry = rk(T.r_prod) - C @ np.linalg.lstsq(C, rk(T.r_prod), rcond=None)[0]; rf = rk(T[f]) - C @ np.linalg.lstsq(C, rk(T[f]), rcond=None)[0]
            rho.append(np.corrcoef(ry, rf)[0, 1]); q1.append(pf(T[T[f] <= cuts[0]].r_prod)); q5.append(pf(T[T[f] > cuts[1]].r_prod))
        c1, c2 = S[[f, 'rvpm']].corr(method='spearman').iloc[0, 1], S[[f, 'pm_rate']].corr(method='spearman').iloc[0, 1]
        print(f'| {f} | ' + ' / '.join(f'{v:+.3f}' for v in rho) + ' | ' + ' / '.join(f'{v:.2f}' for v in q1) + ' | ' + ' / '.join(f'{v:.2f}' for v in q5) + f' | {c1:+.2f} / {c2:+.2f} |')
    print()
# U0930's score with each volume slope added
S = U.merge(F, on=['ticker', 'd']).merge(VS, on=['ticker', 'd'], how='left')
S['lrv'] = np.log(S.rvpm); S['lvol'] = np.log(S.pm_volat.clip(lower=1)); S['rate'] = S.pm_rate; S['pos'] = S.pm_pos
S = S.dropna(subset=['lrv', 'lvol', 'rate', 'pos', 'r_prod'] + FE).reset_index(drop=True)
W = [('fit', S.dd <= '2020-12-31', 4.4), ('test', (S.dd > '2020-12-31') & (S.dd <= '2026-09-04'), 5.68), ('held out', S.dd > '2026-09-04', 0.30)]
print('## U0930 score + a volume slope (fit 2016–20)\n\n| model | the added term (t) | Spearman fit / test / held out | +3 % gate PF · per trade: test / held out |\n|---|---|---|---|')
for name, FS in [('GH-31 four', ['lrv', 'lvol', 'rate', 'pos'])] + [(f'+ {f}', ['lrv', 'lvol', 'rate', 'pos', f]) for f in FE]:
    tr = W[0][1]; lo, hi = S.r_prod[tr].quantile([0.01, 0.99]); cl = {f: S[f][tr].quantile([0.01, 0.99]).values for f in FS}
    Z = pd.DataFrame({f: S[f].clip(*cl[f]) for f in FS}); Z = (Z - Z[tr].mean()) / Z[tr].std()
    A = np.column_stack([np.ones(tr.sum()), Z[tr].values]); y = S.r_prod[tr].clip(lo, hi).values
    b, *_ = np.linalg.lstsq(A, y, rcond=None); res = y - A @ b; se = np.sqrt(np.diag(res @ res / (len(y) - A.shape[1]) * np.linalg.inv(A.T @ A)))
    pred = pd.Series(b[0] + Z.values @ b[1:], index=S.index)
    rho = [S[w][['r_prod']].assign(p=pred[w]).corr(method='spearman').iloc[0, 1] for _, w, _ in W]
    g = [f'{pf(S[w & (pred >= 3)].r_prod):.2f} · {S[w & (pred >= 3)].r_prod.mean():+.2f}' for _, w, _ in W[1:]]
    add = f'{b[-1]:+.2f} ({b[-1]/se[-1]:+.1f})' if len(FS) > 4 else '—'
    print(f'| {name} | {add} | ' + ' / '.join(f'{v:+.3f}' for v in rho) + f' | {g[0]} / {g[1]} |')
