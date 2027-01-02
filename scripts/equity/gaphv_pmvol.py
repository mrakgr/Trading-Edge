#!/usr/bin/env python3
r"""GH-77c — premarket VOLATILITY instead of |the move| (2027-01-02, user: "Instead of using |move| I wonder if we should just calculate a
volatility score using mean absolute log-returns using 30s slots like FlushFader does, but do it from 7 ET or even 4 ET? … Also what about using
the standard deviation? We could also try the variance ratio"). GH-77's liquid stock-days (early_all: premarket $ ≥ $10M, open ≥ $1).
Per stock-day, from the 1 s bars (research/data/intraday_1s_slim, raw) of two windows, 07:00–09:25 and 04:00–09:25: 30 s slots (the volume-
weighted VWAP of their present 1 s bars), log returns between CONSECUTIVE PRESENT slots (FlushFader's rule: an empty slot is skipped), and
  mar   the mean |log return| per slot (bp)            sd   their standard deviation (bp)
  vr    the variance ratio at 10 slots: Var(the 10-present-slot log returns, overlapping) / (10 · Var(the 1-slot returns))
  mv    |ln(the last slot / the first slot)| (the |move| of the same window)   ns   the present slots
    cd research && python3 scripts/equity/gaphv_pmvol.py build > logs/gaphv_pmvol_build.log 2>&1
    cd research && python3 scripts/equity/gaphv_pmvol.py > data/equity/gaphv/pmvol.md 2> logs/gaphv_pmvol.log"""
import sys, os, time, duckdb, numpy as np, pandas as pd
from multiprocessing import Pool
OUTP = os.environ.get('PMVOL_OUT', 'data/equity/gaphv/pmvol.parquet')
PMDV_MIN, PMDV_MAX = float(os.environ.get('PMDV_MIN', 1e7)), float(os.environ.get('PMDV_MAX', 1e18))   # 2027-01-02: the $1–10M days → pmvol_1m.parquet
WIN = {'7': 25200, '4': 14400}; END = 33900; K = 10
def liquid():
    E = pd.read_parquet('data/equity/gaphv/early_all.parquet', columns=['ticker', 'd', 'open', 'pmdv', 'r7', 'r_hold'])
    E['d'] = E.d.astype(str)
    return E[E.r7.notna() & E.r_hold.notna() & (E.open >= 1) & (E.pmdv >= PMDV_MIN) & (E.pmdv < PMDV_MAX)][['ticker', 'd']]
def feats(p):
    """p: the present slots' VWAPs in time order"""
    if len(p) < K + 2: return dict(mar=np.nan, sd=np.nan, vr=np.nan, mv=np.nan, ns=len(p))
    lp = np.log(p); r = np.diff(lp); v1 = r.var(ddof=1)
    rk = lp[K:] - lp[:-K]
    return dict(mar=1e4 * np.abs(r).mean(), sd=1e4 * r.std(ddof=1), vr=rk.var(ddof=1) / (K * v1) if v1 > 0 else np.nan,
                mv=abs(lp[-1] - lp[0]), ns=len(p))
def day(args):
    d, tickers = args
    f = f'data/intraday_1s_slim/{d}.parquet'
    if not os.path.exists(f): return []
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=1")
    S = con.execute(f"""SELECT ticker, bucket // 30 AS slot, sum(vwap * volume) / sum(volume) AS p FROM read_parquet('{f}')
                        WHERE ticker IN (SELECT unnest(?)) AND bucket >= {min(WIN.values())} AND bucket < {END} AND volume > 0
                        GROUP BY 1, 2 ORDER BY 1, 2""", [list(tickers)]).df()
    out = []
    for t, g in S.groupby('ticker', sort=False):
        row = dict(ticker=t, d=d)
        for w, start in WIN.items():
            x = feats(g.p.to_numpy()[g.slot.to_numpy() >= start // 30])
            row.update({f'{k}{w}': v for k, v in x.items()})
        out.append(row)
    return out
if len(sys.argv) > 1 and sys.argv[1] == 'build':
    L = liquid(); jobs = list(L.groupby('d').ticker.apply(list).items()); t0 = time.time(); R = []
    with Pool(6) as pool:
        for i, r in enumerate(pool.imap_unordered(day, jobs, chunksize=4), 1):
            R.extend(r)
            if i % 250 == 0: print(f'{i}/{len(jobs)} days {time.time() - t0:.0f}s', flush=True)
    R = pd.DataFrame(R); R.to_parquet(OUTP, index=False); print('done', len(R), f'{time.time() - t0:.0f}s'); sys.exit()
E = pd.read_parquet('data/equity/gaphv/early_all.parquet', columns=['ticker', 'd', 'open', 'pmdv', 'r7', 'r_hold', 'r_vs', 'rv25', 'pm_trend', 'gap'])
E['d'] = E.d.astype(str)
E = E[E.r7.notna() & E.r_hold.notna() & (E.open >= 1) & (E.pmdv >= 1e7)].merge(pd.read_parquet(OUTP), on=['ticker', 'd'], how='left')
E['yr'] = E.d.str[:4].astype(int); E['era'] = np.select([E.yr <= 2020, E.yr <= 2023], ['2016–20', '2021–23'], '2024–26'); E['abs_r7'] = E.r7.abs()
def pf(x):
    x = x.dropna(); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else np.nan
def cell(x, n=False):
    x = x.dropna(); return (f'{pf(x) - 1:+.2f} · {x.mean():+.2f} %' + (f' ({len(x):,})' if n else '')) if len(x) >= 20 else (f'({len(x)})' if len(x) else '—')
FS = ['abs_r7', 'mv7', 'mar7', 'sd7', 'vr7', 'mv4', 'mar4', 'sd4', 'vr4']
print('# GH-77c Premarket volatility (30 s slots) against |the move since 07:00|\n')
print(f'{len(E):,} liquid stock-days; the features need ≥ {K + 2} present slots (07:00 window: {E.mar7.notna().mean():.0%} have them, 04:00: '
      f'{E.mar4.notna().mean():.0%}). Present slots, median: 07:00–09:25 {E.ns7.median():.0f} of 290, 04:00–09:25 {E.ns4.median():.0f} of 650. '
      f'Cells: PF − 1 · mean % of the open short → 15:30 (r_hold).\n')
print('ρ (Spearman) between the features: ' + ', '.join(f'{a}~{b} {E[a].corr(E[b], method="spearman"):+.2f}' for a, b in
      (('abs_r7', 'mar7'), ('mar7', 'sd7'), ('mar7', 'mar4'), ('abs_r7', 'vr7'), ('mar7', 'vr7'), ('mar7', 'rv25'))) + '\n')
print('## 1 Deciles — r_hold (the top decile split again into its halves)\n')
print('| feature | ρ with r_hold | D1 | D2 | D3 | D4 | D5 | D6 | D7 | D8 | D9 | D10 | D10 upper half | top-decile cut |\n|---|---|' + '---|' * 12)
for f in FS:
    x = E[[f, 'r_hold']].dropna(); q = pd.qcut(x[f].rank(method='first'), 10, labels=False)
    top = x[q == 9]; hh = top[top[f] >= top[f].median()]
    print(f'| {f} | {x[f].corr(x.r_hold, method="spearman"):+.3f} | ' + ' | '.join(cell(g.r_hold) for _, g in x.groupby(q)) + f' | {cell(hh.r_hold)} | {x[f][q == 9].min():.3g} |')
print('\n## 2 The top decile of each feature, by era and with the stop — and its overlap with |r7|\'s top decile\n')
print('| feature | 2016–20 | 2021–23 | 2024–26 | with the stop (r_vs) | shares days with \\|r7\\|\'s top decile |\n|---|---|---|---|---|---|')
top_r7 = set(E.index[E.abs_r7.rank(pct=True) > .9])
for f in FS:
    m = E[f].rank(pct=True) > .9; g = E[m]
    print(f'| {f} | {cell(g[g.era == "2016–20"].r_hold, True)} | {cell(g[g.era == "2021–23"].r_hold, True)} | {cell(g[g.era == "2024–26"].r_hold, True)} | '
          f'{cell(g.r_vs)} | {len(top_r7 & set(g.index)) / max(1, m.sum()):.0%} |')
print('\n## 3 Does volatility add to |r7|? mar7 terciles within |r7| bands — r_hold (days)\n')
BANDS = [0, .03, .06, .10, .15, .25, .40, 1e9]; BL = ['0–3 %', '3–6 %', '6–10 %', '10–15 %', '15–25 %', '25–40 %', '≥ 40 %']
E['band'] = pd.cut(E.abs_r7, BANDS, labels=BL, right=False)
print('| \\|r7\\| | mar7 low third | mid | high | its mar7 cuts (bp) |\n|---|---|---|---|---|')
for b, g in E.dropna(subset=['mar7']).groupby('band', observed=True):
    q = pd.qcut(g.mar7.rank(method='first'), 3, labels=False)
    print(f'| {b} | ' + ' | '.join(f'{cell(h.r_hold)} ({len(h):,})' for _, h in g.groupby(q)) + f' | {g.mar7.quantile(1 / 3):.0f} / {g.mar7.quantile(2 / 3):.0f} |')
print('\n## 4 And |r7| within mar7 deciles — r_hold\n\n| mar7 decile | its range (bp) | \\|r7\\| < 6 % | 6–15 % | ≥ 15 % |\n|---|---|---|---|---|')
x = E.dropna(subset=['mar7']); q = pd.qcut(x.mar7.rank(method='first'), 10, labels=False)
for k, g in x.groupby(q):
    print(f'| D{k + 1} | {g.mar7.min():.0f}–{g.mar7.max():.0f} | {cell(g[g.abs_r7 < .06].r_hold, True)} | {cell(g[(g.abs_r7 >= .06) & (g.abs_r7 < .15)].r_hold, True)} | {cell(g[g.abs_r7 >= .15].r_hold, True)} |')
print('\n## 5 The variance ratio within the big movers (|r7| ≥ 10 %) — r_hold\n\n| vr7 | days | r_hold | r_vs |\n|---|---|---|---|')
B = E[E.abs_r7 >= .10]
for b, g in B.groupby(pd.cut(B.vr7, [0, .5, .8, 1.0, 1.25, 1.6, 2.5, 1e9]), observed=True):
    print(f'| {b} | {len(g):,} | {cell(g.r_hold)} | {cell(g.r_vs)} |')
