#!/usr/bin/env python3
r"""GH-77d — the VARIANCE RATIO's horizon (2027-01-02, user: "Would 20 slots work better perhaps?"). GH-77c's VR(10) = Var(10-slot returns) /
(10 · Var(1-slot)) over 07:00–09:25 (30 s present slots). Here k = 5, 10, 20, 40 slots (2.5 / 5 / 10 / 20 min), overlapping k-slot returns, the same
liquid stock-days; graded on the big movers (|r7| ≥ 10 %) and on every liquid day. r_hold = the open short → 15:30; r_vs with the volatility stop.
    cd research && python3 scripts/equity/gaphv_vr.py build > logs/gaphv_vr_build.log 2>&1
    cd research && python3 scripts/equity/gaphv_vr.py > data/equity/gaphv/vr.md 2> logs/gaphv_vr.log"""
import sys, os, time, duckdb, numpy as np, pandas as pd
from multiprocessing import Pool
# (2027-01-02: importing gaphv_pmvol ran its report at import, and the forked workers then hung at 0 % CPU — the helper is copied here)
def liquid():
    E = pd.read_parquet('data/equity/gaphv/early_all.parquet', columns=['ticker', 'd', 'open', 'pmdv', 'r7', 'r_hold'])
    E['d'] = E.d.astype(str)
    return E[E.r7.notna() & E.r_hold.notna() & (E.open >= 1) & (E.pmdv >= 1e7)][['ticker', 'd']]
OUTP = 'data/equity/gaphv/vr.parquet'; KS = [5, 10, 20, 40]; START, END = 25200, 33900
def vr(lp, k):
    if len(lp) < 3 * k: return np.nan
    r = np.diff(lp); v1 = r.var(ddof=1); rk = lp[k:] - lp[:-k]
    return rk.var(ddof=1) / (k * v1) if v1 > 0 else np.nan
def day(args):
    d, tickers = args
    f = f'data/intraday_1s_slim/{d}.parquet'
    if not os.path.exists(f): return []
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=1")
    S = con.execute(f"""SELECT ticker, bucket // 30 AS slot, sum(vwap * volume) / sum(volume) AS p FROM read_parquet('{f}')
                        WHERE ticker IN (SELECT unnest(?)) AND bucket >= {START} AND bucket < {END} AND volume > 0 GROUP BY 1, 2 ORDER BY 1, 2""", [list(tickers)]).df()
    out = []
    for t, g in S.groupby('ticker', sort=False):
        lp = np.log(g.p.to_numpy()); out.append(dict(ticker=t, d=d, **{f'vr{k}': vr(lp, k) for k in KS}))
    return out
if len(sys.argv) > 1 and sys.argv[1] == 'build':
    L = liquid(); jobs = list(L.groupby('d').ticker.apply(list).items()); t0 = time.time(); R = []
    with Pool(6) as pool:
        for i, r in enumerate(pool.imap_unordered(day, jobs, chunksize=4), 1):
            R.extend(r)
            if i % 500 == 0: print(f'{i}/{len(jobs)} {time.time() - t0:.0f}s', flush=True)
    pd.DataFrame(R).to_parquet(OUTP, index=False); print('done', len(R), f'{time.time() - t0:.0f}s'); sys.exit()
E = pd.read_parquet('data/equity/gaphv/early_all.parquet', columns=['ticker', 'd', 'open', 'pmdv', 'r7', 'r_hold', 'r_vs'])
E['d'] = E.d.astype(str)
E = E[E.r7.notna() & E.r_hold.notna() & (E.open >= 1) & (E.pmdv >= 1e7)].merge(pd.read_parquet(OUTP), on=['ticker', 'd'], how='left')
E['yr'] = E.d.str[:4].astype(int); E['era'] = np.select([E.yr <= 2020, E.yr <= 2023], ['2016–20', '2021–23'], '2024–26'); E['abs_r7'] = E.r7.abs()
def pf(x):
    x = x.dropna(); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else np.nan
def cell(x, n=False):
    x = x.dropna(); return (f'{pf(x) - 1:+.2f} · {x.mean():+.2f} %' + (f' ({len(x):,})' if n else '')) if len(x) >= 20 else (f'({len(x)})' if len(x) else '—')
B = E[E.abs_r7 >= .10]
print('# GH-77d The variance ratio\'s horizon — 5 / 10 / 20 / 40 slots (2.5 / 5 / 10 / 20 min), 07:00–09:25\n')
print(f'{len(E):,} liquid stock-days; {len(B):,} big movers (|r7| ≥ 10 %). Cells: PF − 1 · mean %.\n')
print('ρ (Spearman) between the horizons: ' + ', '.join(f'vr{a}~vr{b} {E[f"vr{a}"].corr(E[f"vr{b}"], method="spearman"):+.2f}' for a, b in ((5, 10), (10, 20), (20, 40), (10, 40))) + '\n')
print('## 1 The big movers by quintile of each VR — r_hold (and ρ)\n\n| VR | ρ with r_hold | Q1 | Q2 | Q3 | Q4 | Q5 | Q5 with the stop | its quintile cuts |\n|---|---|---|---|---|---|---|---|---|')
for k in KS:
    c = f'vr{k}'; x = B[[c, 'r_hold', 'r_vs']].dropna(); q = pd.qcut(x[c].rank(method='first'), 5, labels=False)
    cuts = ' / '.join(f'{v:.2f}' for v in x[c].quantile([.2, .4, .6, .8]))
    print(f'| {k} slots | {x[c].corr(x.r_hold, method="spearman"):+.3f} | ' + ' | '.join(cell(g.r_hold) for _, g in x.groupby(q)) + f' | {cell(x[q == 4].r_vs)} | {cuts} |')
print('\n## 2 The big movers\' top two quintiles against the bottom two, by era — r_hold (days)\n\n| VR | | 2016–20 | 2021–23 | 2024–26 |\n|---|---|---|---|---|')
for k in KS:
    c = f'vr{k}'; x = B.dropna(subset=[c]); r = x[c].rank(pct=True)
    for lab, m in (('top 40 %', r > .6), ('bottom 40 %', r <= .4)):
        print(f'| {k} slots | {lab} | ' + ' | '.join(cell(x[m & (x.era == e)].r_hold, True) for e in ('2016–20', '2021–23', '2024–26')) + ' |')
print('\n## 3 Every liquid day: VR > 1.25 against ≤ 1, within |r7| bands — r_hold\n\n| \\|r7\\| | ' + ' | '.join(f'vr{k} ≤ 1 · > 1.25' for k in KS) + ' |\n|---|' + '---|' * len(KS))
for b, g in E.groupby(pd.cut(E.abs_r7, [0, .03, .06, .10, .15, .25, 1e9], labels=['0–3 %', '3–6 %', '6–10 %', '10–15 %', '15–25 %', '≥ 25 %'], right=False), observed=True):
    print(f'| {b} | ' + ' | '.join(f'{cell(g[g[f"vr{k}"] <= 1].r_hold)} · {cell(g[g[f"vr{k}"] > 1.25].r_hold)}' for k in KS) + ' |')
