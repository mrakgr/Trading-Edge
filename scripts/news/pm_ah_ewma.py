#!/usr/bin/env python3
r"""§49ax — a VOLUME-WEIGHTED EWMA anchor, half-life 30 min (2026-12-25, user: "What if we used a volume weighted EWMA with a halflife of 30m?"). On D's 1 s bars
from 09:30 to 20:00: anchor = Σ w·v·p / Σ w·v with w = 2^(−(20:00 − t) / 1800 s) — never empty; a thin after hours leaves it near D's late RTH price, an active one
follows the after-hours tape. §49aw's 04:00–07:00 trades (the whole market, no gate, no stop, every setup its own trade; busted days out).
    cd research && python3 scripts/news/pm_ah_ewma.py > data/news/ah_spikers/pm_ah_ewma.md 2> logs/news_pm_ah_ewma.log"""
import glob, os
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
TAPE = 'data/intraday_1s_slim'; DAYS = sorted(os.path.basename(f)[:10] for f in glob.glob(f'{TAPE}/*.parquet')); PRV = dict(zip(DAYS[1:], DAYS[:-1]))
HL = float(os.environ.get('HL', '1800'))
def f(args):
    d1, tk = args; d0 = PRV[d1]; con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    return con.execute(f"""SELECT ticker, '{d1}' AS day1,
            sum(power(2.0, -(72000 - bucket) / {HL}) * volume * vwap) / sum(power(2.0, -(72000 - bucket) / {HL}) * volume) AS ewma,
            sum(vwap * volume) FILTER (WHERE bucket >= 70200 AND bucket < 72000) AS dv30
        FROM read_parquet('{TAPE}/{d0}.parquet') WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0 AND bucket >= 34200 AND bucket < 72000
        GROUP BY ticker""", [tk]).df()
if __name__ == '__main__':
    L = pd.read_parquet('data/news/ah_spikers/pm_ah_anchor_legs.parquet'); E = L[L.win == '04:00–07:00'].copy()
    with Pool(4) as p: A = pd.concat(p.map(f, [(d, list(g.ticker.unique())) for d, g in E.groupby('day1')]), ignore_index=True)
    E = E.merge(A, on=['ticker', 'day1'], how='left'); E['ewma'] = E.ewma.fillna(E.close); E['dv30'] = E.dv30.fillna(0)
    E['dew'] = 100 * (E.entry / E.ewma - 1)
    def pf(x):
        x = np.asarray(x); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
    print(f'# §49ax The volume-weighted EWMA anchor (half-life {HL / 60:g} min, D 09:30–20:00), {len(E):,} trades before 07:00\n')
    edges = [-1e9, -10, 0, 5, 10, 15, 20, 30, 50, 100, 1e9]
    for g in ('AH', 'PM'):
        X = E[E.grp == g]
        print(f'## {g} — PF · mean % (trades)\n\n| distance | from D\'s close | from the AH last 30 min | from the EWMA |\n|---|---|---|---|')
        for b in pd.cut(pd.Series([0.0]), edges, right=False).cat.categories:
            cells = []
            for c in ('dcl', 'dah30', 'dew'):
                y = X.y[(X[c] >= b.left) & (X[c] < b.right)]; cells.append(f'{pf(y):.2f} · {y.mean():+.1f} ({len(y):,})' if len(y) else '')
            lab = f'< {b.right:g} %' if b.left < -1e8 else (f'≥ +{b.left:g} %' if b.right > 1e8 else f'{b.left:+g}…{b.right:+g} %')
            print(f'| {lab} | ' + ' | '.join(cells) + ' |')
        print()
    print('## The gates (trades before 07:00 at or above the gate)\n\n| group | gate | trades | PF | mean % | 2016–23 / 2024–26 PF | PF where the last 30 min was < $5k (n) |\n|---|---|---|---|---|---|---|')
    for g in ('AH', 'PM'):
        X = E[E.grp == g]
        for lab, m in (('close +10 %', X.dcl >= 10), ('close +30 %', X.dcl >= 30), ('AH last 30 min +10 %', X.dah30 >= 10), ('EWMA +10 %', X.dew >= 10), ('EWMA +20 %', X.dew >= 20)):
            x = X[m]; t = x[x.dv30 < 5e3]
            print(f'| {g} | {lab} | {len(x):,} | {pf(x.y):.2f} | {x.y.mean():+.2f} | {pf(x.y[x.era == "2016–23"]):.2f} / {pf(x.y[x.era == "2024–26"]):.2f} | {pf(t.y):.2f} ({len(t):,}) |')
