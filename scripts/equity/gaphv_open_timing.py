#!/usr/bin/env python3
r"""GH-47 (2026-12-24, user: "We could in fact measure them up to 9:27:55. Alternatively, we could even enter using LOO orders at up to 9:29:25")
— the opening shorts' rules with rvol measured to 09:25 / 09:27:55 (a MOO decided before the 09:28 cutoff) / 09:29:25 (an LOO decided at
09:29:25, Nasdaq's cutoff 09:29:30), each rule refit / re-cut on its own rvol (GH-46's procedure), and the rules by LISTING (the
2026-10-17 listing snapshot: data/equity/gapfader/listing_2026-10-17.parquet).
    cd research && python3 scripts/equity/gaphv_open_timing.py build > logs/gaphv_open_timing.log 2>&1
    cd research && python3 scripts/equity/gaphv_open_timing.py > data/equity/gaphv/open_timing.md 2>> logs/gaphv_open_timing.log"""
import sys, os, time, json, duckdb, numpy as np, pandas as pd
from multiprocessing import Pool
sys.path.insert(0, 'scripts/equity')
BARS, OUT = 'data/intraday_1s_slim', 'data/equity/gaphv/pm_vol_ends.parquet'
ENDS = {'0925': 33900, '0928': 33475, '0929': 34165}
def day(args):
    d, tk = args
    f = f'{BARS}/{d}.parquet'
    if not os.path.exists(f): return []
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    q = ', '.join(f'sum(volume) FILTER (WHERE bucket < {e}) AS v_{k}' for k, e in ENDS.items())
    return con.execute(f"SELECT ticker, {q} FROM '{f}' WHERE ticker IN (SELECT unnest(?)) AND bucket >= 14400 AND bucket < 34200 AND volume > 0 GROUP BY ticker", [tk]).df().assign(d=d).to_dict('records')
if len(sys.argv) > 1 and sys.argv[1] == 'build':
    t0 = time.time(); E = pd.read_parquet('data/equity/gaphv/events.parquet', columns=['ticker', 'd', 'u0930', 'd0930']); E = E[E.u0930 | E.d0930]
    jobs = [(str(pd.Timestamp(d).date()), list(g.ticker)) for d, g in E.groupby('d')]
    res = []
    with Pool(8) as p:
        for r in p.imap_unordered(day, jobs, chunksize=4): res.extend(r)
    R = pd.DataFrame(res); R['d'] = pd.to_datetime(R.d).dt.date; R.to_parquet(OUT, index=False); print(f'wrote {len(R):,}, {time.time() - t0:.0f}s'); sys.exit(0)

src = open('scripts/equity/gaphv_rvol25.py').read().split("\ndef pf(x):")[0]
exec(src)                                                     # X: production exits, features, earn (8-K), vol60
X = X.merge(pd.read_parquet(OUT), on=['ticker', 'd'], how='left')
for k in ENDS: X[f'rv_{k}'] = X[f'v_{k}'] / X.vol60
L = pd.read_parquet('data/equity/gapfader/listing_2026-10-17.parquet'); X = X.merge(L, on='ticker', how='left')
def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
W = [('2016–20', lambda d: d <= '2020-12-31', 4.4), ('2021 … 09-04', lambda d: (d > '2020-12-31') & (d <= '2026-09-04'), 5.68), ('held out', lambda d: d > '2026-09-04', 0.30)]
def row(lab, S):
    return f'| {lab} | ' + ' | '.join((lambda x: f'{len(x)/y:.0f} · {pf(x) - 1:+.2f} · {x.mean():+.2f}')(S[w(S.dd)].r_prod) for _, w, y in W) + ' |'
FE0 = ['lrv', 'lvol', 'rate', 'pos']
def rules(rv):
    U = X[(X.side == 'U0930') & (X[rv] >= 0.5) & ~X.earn].dropna(subset=['pm_volat', 'pm_rate', 'pm_pos', rv]).copy()
    U['lrv'] = np.log(U[rv]); U['lvol'] = np.log(U.pm_volat.clip(lower=1)); U['rate'] = U.pm_rate; U['pos'] = U.pm_pos
    tr = W[0][1](U.dd); lo, hi = U.r_prod[tr].quantile([0.01, 0.99]); cl = {f: U[f][tr].quantile([0.01, 0.99]).values for f in FE0}
    Zc = pd.DataFrame({f: U[f].clip(*cl[f]) for f in FE0}); Z = (Zc - Zc[tr].mean()) / Zc[tr].std()
    b, *_ = np.linalg.lstsq(np.column_stack([np.ones(tr.sum()), Z[tr].values]), U.r_prod[tr].clip(lo, hi).values, rcond=None)
    U['pred'] = b[0] + Z.values @ b[1:]
    D = X[(X.side == 'D0930') & (X[rv] >= 0.25) & ~X.earn].dropna(subset=['pm_volat', 'pm_trend', rv]).copy()
    Bk = D[(D.pm_trend <= -0.0256) & (D.pm_volat >= 10.9)]; cr = Bk[W[0][1](Bk.dd)][rv].quantile(2 / 3)
    return U[U.pred >= 3], Bk[(Bk.pm_volat > 57) | (Bk[rv] > cr) | (Bk.pm_trend <= -0.058)], cr
print('# GH-47 The opening shorts: rvol to 09:25 / 09:27:55 / 09:29:25, and by listing\n\ntrades/yr · PF − 1 · mean %; earnings out (8-K)\n')
print('| rule | ' + ' | '.join(n for n, _, _ in W) + ' |\n|---|---|---|---|')
keep = {}
for k, lab in (('0925', '09:25'), ('0928', '09:27:55'), ('0929', '09:29:25')):
    u, d, cr = rules(f'rv_{k}'); keep[k] = (u, d)
    print(row(f'U0930 +3 % gate, rvol to {lab}', u)); print(row(f'D0930 falling + one (rvol cut {cr:.2f}), rvol to {lab}', d))
u, d = keep['0928']
print(f'\n## by listing (rvol to 09:27:55; listing known for {u.primary_exchange.notna().mean():.0%} / {d.primary_exchange.notna().mean():.0%} of the trades)\n')
print('| rule · listing | ' + ' | '.join(n for n, _, _ in W) + ' |\n|---|---|---|---|')
for side, S in (('U0930', u), ('D0930', d)):
    for ex in ('XNAS', 'XNYS', 'XASE'): print(row(f'{side} · {ex}', S[S.primary_exchange == ex]))
    print(row(f'{side} · unknown (delisted before 2026-10)', S[S.primary_exchange.isna()]))
