#!/usr/bin/env python3
r"""§49ab — an UNDERWATER-TIME stop (2026-12-24, user: "What if we only exited if the price is above our entry for 3600 seconds?"). §49v's session-high short (k 3 · continuity 90 % ·
≤ 8 re-entries) with NO price stop: a leg covers (the $5k VWAP from the next second) once every 1 s VWAP of the past H seconds was ≥ its entry — H seconds underwater without a print back
at or under the entry. H = 600 / 1800 / 3600 s. Exits: the 1st up-halt from 11:00 or 15:00 (h), or the close (c). vs §49v (z 3 sd ∧ +20 %) and no stop at all. Busted days IN / OUT.
    cd research && python3 scripts/news/ah_spikers_under.py > data/news/ah_spikers/under.md 2> logs/news_ah_spikers_under.log"""
import os, sys
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
_b7 = list(sys.argv); sys.argv = ['x']
_p = open('scripts/news/ah_spikers_pause.py').read(); exec(_p[:_p.index("def stop_time")])
sys.argv = _b7
HS = (600, 1800, 3600)
def run(sec, px, vol, close, ups, SU, mode, H, ex):
    tfree = 14400; legs = []
    for th, hp, ts in SU:
        if ts < tfree: continue
        a = int(np.searchsorted(sec, ts - 180, side='right')); bb = int(np.searchsorted(sec, ts, side='right'))
        if bb - a < 162: continue
        te = ts + 1; e = fill(sec, px, vol, te, close); k0 = int(np.searchsorted(sec, te))
        tend = CLOSE if ex == 'c' else min([S15] + [u for u in ups if u >= E11 and u > te])
        tst = None
        if mode == 'z':
            lv, w = np.log(px[a:bb]), vol[a:bb]; mu = np.average(lv, weights=w); sd = np.sqrt(np.average((lv - mu) ** 2, weights=w))
            lvl = e * (1 + min(np.exp(3 * sd) - 1, 0.20)); hit = np.nonzero(px[k0:] >= lvl)[0]
            if len(hit) and sec[k0 + hit[0]] < tend: tst = int(sec[k0 + hit[0]]) + 1
        elif mode == 'u':
            s, p = sec[k0:], px[k0:]
            lastb = np.maximum.accumulate(np.where(p < e, s, te))           # the last second under the entry (or the entry itself)
            ok = np.nonzero((p >= e) & (s - lastb >= H) & (s < tend))[0]
            if len(ok): tst = int(s[ok[0]]) + 1
        if tst is not None: legs.append(100 * (1 - fill(sec, px, vol, tst, close) / e)); tfree = tst
        else: legs.append(100 * (1 - (close if tend >= CLOSE else fill(sec, px, vol, tend, close)) / e)); break
        if len(legs) > 8: break
    return (sum(legs), len(legs), min(legs)) if legs else (np.nan, 0, np.nan)
VAR = [('z', None, 'h'), ('none', None, 'h'), ('none', None, 'c')] + [('u', H, ex) for H in HS for ex in ('h', 'c')]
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
        for mode, H, ex in VAR:
            k = f'{mode}{H or ""}_{ex}'; r[k], r[k + '_n'], r[k + '_leg'] = run(sec, px, vol, row.close1, ups, SU, mode, H, ex)
        out.append(r)
    return out
if __name__ == '__main__':
    A = book(); res = []
    with Pool(3) as p:
        for r in p.imap_unordered(day, [(d, g) for d, g in A.groupby('day1')], chunksize=8): res.extend(r)
    R = pd.DataFrame(res); R.to_parquet('data/news/ah_spikers/under.parquet', index=False)
    Bu = pd.read_parquet('data/news/ah_spikers/busts.parquet'); bad = set(Bu[Bu.n_bust >= 100][['ticker', 'day1']].itertuples(index=False, name=None))
    isbad = np.array([(t, d) in bad for t, d in zip(R.ticker, R.day1)])
    def pf(x):
        x = x.dropna(); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
    def cvar(x): x = x.dropna(); q = x.quantile(0.01); return x[x <= q].mean()
    era = np.select([R.day <= '2020-12-31', R.day <= '2023-12-31'], ['2016–20', '2021–23'], '2024–26')
    big = [('BIYA', '2026-10-07'), ('POM', '2026-11-27'), ('AMC', '2021-01-27')]
    def at(t, d, k):
        v = R.loc[(R.ticker == t) & (R.day1 == d), k]; return f'{v.iloc[0]:.0f}' if len(v) and pd.notna(v.iloc[0]) else '—'
    print(f'# §49ab An underwater-time stop on the session-high short ({len(R):,} days; ≤ 8 re-entries)\n')
    print('| stop · exit | IN: Σ · PF · worst day | BIYA / POM / AMC | OUT: legs · Σ · PF · worst day · worst leg · CVaR 1 % · < −100 % | net PF 0.3 / 1 % (OUT) | ≥ $1 (OUT): Σ · PF | 2016–20 / 2021–23 / 2024–26 (OUT) |\n|---|---|---|---|---|---|---|')
    for mode, H, ex in VAR:
        k = f'{mode}{H or ""}_{ex}'; xl = 'halt 11 + 15:00' if ex == 'h' else 'the close'
        lab = {'z': 'z 3 sd ∧ entry +20 % (§49v)', 'none': 'no stop'}.get(mode, f'{H} s underwater') + f' · {xl}'
        mi = R[k].notna().values; mo = mi & ~isbad; yi, yo = R.loc[mi, k], R.loc[mo, k]; n = R.loc[mo, k + '_n']; f1 = mo & (R.px_0400 >= 1).values
        print(f'| {lab} | {yi.sum():,.0f} · {pf(yi):.2f} · {yi.min():.0f} | ' + ' / '.join(at(t, d, k) for t, d in big) +
              f' | {n.sum():,} · {yo.sum():,.0f} · {pf(yo):.2f} · {yo.min():.0f} · {R.loc[mo, k + "_leg"].min():.0f} · {cvar(yo):.1f} · {(yo < -100).sum()} | {pf(yo - 0.3 * n):.2f} / {pf(yo - n):.2f} | '
              f'{R.loc[f1, k].sum():,.0f} · {pf(R.loc[f1, k]):.2f} | ' + ' / '.join(f'{pf(yo[era[mo] == q]):.2f}' for q in ('2016–20', '2021–23', '2024–26')) + ' |')
