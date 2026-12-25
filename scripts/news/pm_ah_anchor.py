#!/usr/bin/env python3
r"""§49aw — the distance from D's AFTER-HOURS price as the gate (2026-12-25, user: "one of the gates we should be using is the distance from after hour price being
10% … let's look at distance from the AH price as a feature. Maybe we could use the VWAP of the last 30m or even the entire AH session as an anchor").
§49at's whole-market trades (no gate, no stop, every setup its own trade; the raw file: every trade before 07:00 and every one ≥ +5 % over D's close; busted days
out where scanned). The anchors on D's 1 s bars: ahv = the VWAP of [16:00, 20:00), ah30 = the VWAP of [19:30, 20:00); a ticker with no print there takes D's close
(and is flagged). The distances: dcl (§49af), dahv, dah30 = the entry / the anchor − 1.
    cd research && python3 scripts/news/pm_ah_anchor.py > data/news/ah_spikers/pm_ah_anchor.md 2> logs/news_pm_ah_anchor.log"""
import glob, os
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
TAPE = 'data/intraday_1s_slim'; DAYS = sorted(os.path.basename(f)[:10] for f in glob.glob(f'{TAPE}/*.parquet')); PRV = dict(zip(DAYS[1:], DAYS[:-1]))
def anchors(args):
    d1, tk = args; d0 = PRV.get(d1)
    if d0 is None: return pd.DataFrame()
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    return con.execute(f"""SELECT ticker, '{d1}' AS day1,
            sum(vwap * volume) FILTER (WHERE bucket >= 57600 AND bucket < 72000) / nullif(sum(volume) FILTER (WHERE bucket >= 57600 AND bucket < 72000), 0) AS ahv,
            sum(vwap * volume) FILTER (WHERE bucket >= 70200 AND bucket < 72000) / nullif(sum(volume) FILTER (WHERE bucket >= 70200 AND bucket < 72000), 0) AS ah30,
            sum(vwap * volume) FILTER (WHERE bucket >= 57600 AND bucket < 72000) AS ah_dv
        FROM read_parquet('{TAPE}/{d0}.parquet') WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0 GROUP BY ticker""", [tk]).df()
if __name__ == '__main__':
    L = pd.read_parquet('data/news/ah_spikers/pm_all_legs_ns.parquet'); bad = set()
    for f in glob.glob('data/news/ah_spikers/busts*.parquet'):
        Bx = pd.read_parquet(f); bad |= set(Bx[Bx.n_bust >= 100][['ticker', 'day1']].itertuples(index=False, name=None))
    L = L[[(t, d) not in bad for t, d in zip(L.ticker, L.day1)]].copy()
    with Pool(4) as p: A = pd.concat(p.map(anchors, [(d, list(g.ticker.unique())) for d, g in L.groupby('day1')]), ignore_index=True)
    L = L.merge(A, on=['ticker', 'day1'], how='left')
    L['no_ah'] = L.ahv.isna(); L['ahv'] = L.ahv.fillna(L.close); L['ah30'] = L.ah30.fillna(L.ahv)
    L['dcl'] = 100 * (L.entry / L.close - 1); L['dahv'] = 100 * (L.entry / L.ahv - 1); L['dah30'] = 100 * (L.entry / L.ah30 - 1)
    L['grp'] = np.where(L.ah_ret >= 0.2, 'AH', 'PM'); L['era'] = np.where(L.day1 >= '2024-01-01', '2024–26', '2016–23')
    L['win'] = np.where(L.t_in < 25200, '04:00–07:00', '07:00–12:00'); L.to_parquet('data/news/ah_spikers/pm_ah_anchor_legs.parquet', index=False)
    def pf(x):
        x = np.asarray(x); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
    E = L[L.win == '04:00–07:00']      # complete in the raw file (every trade before 07:00 is kept)
    print(f'# §49aw The distance from D\'s after-hours price ({len(E):,} trades before 07:00, the whole market, no gate, no stop; '
          f'{E.no_ah.mean():.0%} with no after-hours print: anchored at the close)\n')
    edges = [-1e9, -10, 0, 5, 10, 15, 20, 30, 50, 100, 1e9]
    for g in ('AH', 'PM'):
        X = E[E.grp == g]
        print(f'## {g} ({len(X):,} trades) — PF · mean % (trades)\n\n| distance | from the close | from the AH session VWAP | from the last 30 min of AH |\n|---|---|---|---|')
        cols = {c: X.groupby(pd.cut(X[c], edges, right=False), observed=True).y for c in ('dcl', 'dahv', 'dah30')}
        for b in pd.cut(pd.Series([0.0]), edges, right=False).cat.categories:
            cells = []
            for c in ('dcl', 'dahv', 'dah30'):
                y = X.y[(X[c] >= b.left) & (X[c] < b.right)]
                cells.append(f'{pf(y):.2f} · {y.mean():+.1f} ({len(y):,})' if len(y) else '')
            lab = f'< {b.right:g} %' if b.left < -1e8 else (f'≥ +{b.left:g} %' if b.right > 1e8 else f'{b.left:+g}…{b.right:+g} %')
            print(f'| {lab} | ' + ' | '.join(cells) + ' |')
        print()
    print('## The gates, before 07:00 (every trade at or above the gate)\n\n| group | gate | trades | PF | mean % | 2016–23 / 2024–26 PF |\n|---|---|---|---|---|---|')
    for g in ('AH', 'PM'):
        X = E[E.grp == g]
        for lab, m in (('close +10 %', X.dcl >= 10), ('close +30 %', X.dcl >= 30), ('AH VWAP +10 %', X.dahv >= 10), ('AH last 30 min +10 %', X.dah30 >= 10),
                       ('AH VWAP +10 % and close +10 %', (X.dahv >= 10) & (X.dcl >= 10)), ('AH last 30 min +10 % and close +10 %', (X.dah30 >= 10) & (X.dcl >= 10))):
            x = X[m]; print(f'| {g} | {lab} | {len(x):,} | {pf(x.y):.2f} | {x.y.mean():+.2f} | {pf(x.y[x.era == "2016–23"]):.2f} / {pf(x.y[x.era == "2024–26"]):.2f} |')
