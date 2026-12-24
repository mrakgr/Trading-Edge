#!/usr/bin/env python3
r"""§49z — a LONG median with a TIGHTER stop (2026-12-24, user: "What if in that case we used a 120s median with a tighter stop level for our exit?"). §49v's system with the stop
comparing the rolling median of the 1 s VWAPs over the past W seconds (W = 120; also 90 / 180) with the level entry × (1 + min(exp(k · sd) − 1, cap)), k = 1 / 1.5 / 2 / 3,
cap = +10 / +20 %. A 120 s median ignores a fake spike shorter than 60 s (POM's ~50 s over the stop); BIYA's busted window was ~3 min. Busted days IN / OUT.
    cd research && python3 scripts/news/ah_spikers_median2.py > data/news/ah_spikers/median2.md 2> logs/news_ah_spikers_median2.log"""
import os, sys
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
_b5 = list(sys.argv); sys.argv = ['x']
_p = open('scripts/news/ah_spikers_pause.py').read(); exec(_p[:_p.index("def stop_time")])
sys.argv = _b5
VAR = [(120, k, c) for k in (1.0, 1.5, 2.0, 3.0) for c in (0.10, 0.20)] + [(W, 2.0, 0.10) for W in (90, 180)] + [(W, 1.5, 0.10) for W in (90, 180)] + [(0, 3.0, 0.20)]
def run(sec, px, vol, close, ups, SU, ref, k, cap):
    tfree = 14400; legs = []
    for th, hp, ts in SU:
        if ts < tfree: continue
        a = int(np.searchsorted(sec, ts - 180, side='right')); bb = int(np.searchsorted(sec, ts, side='right'))
        if bb - a < 162: continue
        lv, w = np.log(px[a:bb]), vol[a:bb]; mu = np.average(lv, weights=w); sd = np.sqrt(np.average((lv - mu) ** 2, weights=w))
        te = ts + 1; e = fill(sec, px, vol, te, close); k0 = int(np.searchsorted(sec, te)); lvl = e * (1 + min(np.exp(k * sd) - 1, cap))
        tend = min([S15] + [u for u in ups if u >= E11 and u > te])
        hit = np.nonzero(ref[k0:] >= lvl)[0]; tst = int(sec[k0 + hit[0]]) + 1 if len(hit) else 10 ** 9
        if tst < tend: legs.append(100 * (1 - fill(sec, px, vol, tst, close) / e)); tfree = tst
        else: legs.append(100 * (1 - (close if tend >= CLOSE else fill(sec, px, vol, tend, close)) / e)); break
        if len(legs) > 8: break
    return (sum(legs), len(legs), min(legs)) if legs else (np.nan, 0, np.nan)
def day(args):
    d1, G = args
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    B = con.execute(f"SELECT ticker, bucket, vwap, volume FROM 'data/intraday_1s_slim/{d1}.parquet' WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0 "
                    f"AND bucket >= {PM0} AND bucket < {CLOSE} ORDER BY ticker, bucket", [list(G.ticker)]).df()
    out = []
    for row in G.itertuples():
        b = B[B.ticker == row.ticker]; sec, px, vol = b.bucket.values, b.vwap.values.astype(float), b.volume.values.astype(float)
        if len(sec) < 30: continue
        ups = upmarks(sec, px); SU = setups(sec, px, 3); r = dict(ticker=row.ticker, day=row.day, day1=d1, px_0400=row.px_0400)
        s = pd.Series(px, index=pd.to_timedelta(sec, unit='s')); meds = {0: px}
        for W in sorted({v[0] for v in VAR if v[0]}): meds[W] = s.rolling(f'{W}s').median().values
        for W, k, c in VAR:
            key = f'w{W}_k{k:g}_c{int(c*100)}'; r[key], r[key + '_n'], r[key + '_leg'] = run(sec, px, vol, row.close1, ups, SU, meds[W], k, c)
        out.append(r)
    return out
if __name__ == '__main__':
    A = book(); res = []
    with Pool(3) as p:
        for r in p.imap_unordered(day, [(d, g) for d, g in A.groupby('day1')], chunksize=8): res.extend(r)
    R = pd.DataFrame(res); R.to_parquet('data/news/ah_spikers/median2.parquet', index=False)
    Bu = pd.read_parquet('data/news/ah_spikers/busts.parquet'); bad = set(Bu[Bu.n_bust >= 100][['ticker', 'day1']].itertuples(index=False, name=None))
    isbad = np.array([(t, d) in bad for t, d in zip(R.ticker, R.day1)])
    def pf(x):
        x = x.dropna(); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
    def cvar(x): x = x.dropna(); q = x.quantile(0.01); return x[x <= q].mean()
    era = np.select([R.day <= '2020-12-31', R.day <= '2023-12-31'], ['2016–20', '2021–23'], '2024–26')
    big = [('BIYA', '2026-10-07'), ('POM', '2026-11-27'), ('AMC', '2021-01-27')]
    def at(t, d, k):
        v = R.loc[(R.ticker == t) & (R.day1 == d), k]; return f'{v.iloc[0]:.0f}' if len(v) and pd.notna(v.iloc[0]) else '—'
    print(f'# §49z A long median with a tighter stop ({len(R):,} days; ≤ 8 re-entries)\n')
    print('| stop on · level | IN: Σ · PF · worst day | BIYA / POM / AMC | OUT: legs · Σ · PF · worst day · worst leg · CVaR 1 % | net PF 0.3 / 1 % (OUT) | ≥ $1 (OUT): Σ · PF | 2016–20 / 2021–23 / 2024–26 (OUT) |\n|---|---|---|---|---|---|---|')
    for W, k, c in [(0, 3.0, 0.20)] + [v for v in VAR if v[0]]:
        key = f'w{W}_k{k:g}_c{int(c*100)}'; lab = ('the 1 s VWAP' if W == 0 else f'{W} s median') + f' · z {k:g} sd ∧ entry +{int(c*100)} %' + (' (§49v)' if W == 0 else '')
        mi = R[key].notna().values; mo = mi & ~isbad; yi, yo = R.loc[mi, key], R.loc[mo, key]; n = R.loc[mo, key + '_n']; f1 = mo & (R.px_0400 >= 1).values
        print(f'| {lab} | {yi.sum():,.0f} · {pf(yi):.2f} · {yi.min():.0f} | ' + ' / '.join(at(t, d, key) for t, d in big) +
              f' | {n.sum():,} · {yo.sum():,.0f} · {pf(yo):.2f} · {yo.min():.0f} · {R.loc[mo, key + "_leg"].min():.0f} · {cvar(yo):.1f} | {pf(yo - 0.3 * n):.2f} / {pf(yo - n):.2f} | '
              f'{R.loc[f1, key].sum():,.0f} · {pf(R.loc[f1, key]):.2f} | ' + ' / '.join(f'{pf(yo[era[mo] == q]):.2f}' for q in ('2016–20', '2021–23', '2024–26')) + ' |')
