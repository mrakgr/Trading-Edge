#!/usr/bin/env python3
r"""§49x — the stop must HOLD before it covers (2026-12-24, user: "require the price to hold above the stop for some number of seconds, instead of using a fixed wait — Yeah,
that is a good idea, let's try that"). §49v's system (z 3 sd ∧ entry +20 % · 8 re-entries · k 3 · continuity 90 % · halt 11 + 15:00). When the stop triggers at second t: cover
(the $5k VWAP from t + H + 1) only if every 1 s VWAP in (t, t + H] stays ≥ the stop; if one falls under it, the trigger is void and the stop watches again from there. The hold
applies to every trigger, or only to blast-throughs (the trigger ≥ the entry × (1 + J), J = +30 / 50 %; other triggers cover at once). H = 10 / 30 / 60 / 120 s.
Busted days IN / OUT.
    cd research && python3 scripts/news/ah_spikers_hold.py > data/news/ah_spikers/hold.md 2> logs/news_ah_spikers_hold.log"""
import os, sys
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
_b3 = list(sys.argv); sys.argv = ['x']
_p = open('scripts/news/ah_spikers_pause.py').read(); exec(_p[:_p.index("def stop_time")])
sys.argv = _b3
VAR = [(None, None)] + [(J, H) for J in (0.0, 0.30, 0.50) for H in (10, 30, 60, 120)]
def stop_time(sec, px, k0, lvl, e, J, H, tend):
    i = k0
    while True:
        hit = np.nonzero(px[i:] >= lvl)[0]
        if not len(hit): return None
        j = i + hit[0]; t = int(sec[j])
        if t >= tend: return None
        if H is None or px[j] < e * (1 + J): return t + 1
        if t + H >= tend: return None
        z = int(np.searchsorted(sec, t + H, side='right')); below = np.nonzero(px[j + 1:z] < lvl)[0]
        if not len(below): return t + H + 1                    # held: cover
        i = j + 1 + below[0] + 1                                # fell back under the stop: void, watch again
def run(sec, px, vol, close, ups, SU, J, H):
    tfree = 14400; legs = []
    for th, hp, ts in SU:
        if ts < tfree: continue
        a = int(np.searchsorted(sec, ts - 180, side='right')); bb = int(np.searchsorted(sec, ts, side='right'))
        if bb - a < 162: continue
        lv, w = np.log(px[a:bb]), vol[a:bb]; mu = np.average(lv, weights=w); sd = np.sqrt(np.average((lv - mu) ** 2, weights=w))
        te = ts + 1; e = fill(sec, px, vol, te, close); k0 = int(np.searchsorted(sec, te)); lvl = e * (1 + min(np.exp(3 * sd) - 1, 0.20))
        tend = min([S15] + [u for u in ups if u >= E11 and u > te])
        tst = stop_time(sec, px, k0, lvl, e, J, H, tend)
        if tst is not None: legs.append(100 * (1 - fill(sec, px, vol, tst, close) / e)); tfree = tst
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
        for J, H in VAR:
            k = 'base' if H is None else f'j{int(J*100)}_h{H}'; r[k], r[k + '_n'], r[k + '_leg'] = run(sec, px, vol, row.close1, ups, SU, J, H)
        out.append(r)
    return out
if __name__ == '__main__':
    A = book(); res = []
    with Pool(3) as p:
        for r in p.imap_unordered(day, [(d, g) for d, g in A.groupby('day1')], chunksize=8): res.extend(r)
    R = pd.DataFrame(res); R.to_parquet('data/news/ah_spikers/hold.parquet', index=False)
    Bu = pd.read_parquet('data/news/ah_spikers/busts.parquet'); bad = set(Bu[Bu.n_bust >= 100][['ticker', 'day1']].itertuples(index=False, name=None))
    isbad = np.array([(t, d) in bad for t, d in zip(R.ticker, R.day1)])
    def pf(x):
        x = x.dropna(); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
    def cvar(x): x = x.dropna(); q = x.quantile(0.01); return x[x <= q].mean()
    era = np.select([R.day <= '2020-12-31', R.day <= '2023-12-31'], ['2016–20', '2021–23'], '2024–26')
    big = [('BIYA', '2026-10-07'), ('POM', '2026-11-27'), ('AMC', '2021-01-27')]
    def at(t, d, k):
        v = R.loc[(R.ticker == t) & (R.day1 == d), k]; return f'{v.iloc[0]:.0f}' if len(v) and pd.notna(v.iloc[0]) else '—'
    print(f'# §49x The stop must HOLD H seconds over its level before it covers (z 3 sd ∧ entry +20 % · 8; {len(R):,} days)\n')
    print('| hold | busted days IN: Σ · PF · worst day | BIYA / POM / AMC | OUT: Σ · PF · worst day · worst leg · CVaR 1 % | net PF 0.3 / 1 % (OUT) | ≥ $1 (OUT): Σ · PF | 2016–20 / 2021–23 / 2024–26 (OUT) |\n|---|---|---|---|---|---|---|')
    for J, H in VAR:
        k = 'base' if H is None else f'j{int(J*100)}_h{H}'
        lab = 'none (§49v)' if H is None else (f'every trigger holds {H} s' if J == 0 else f'triggers ≥ +{int(J*100)} % hold {H} s')
        mi = R[k].notna().values; mo = mi & ~isbad; yi, yo = R.loc[mi, k], R.loc[mo, k]; n = R.loc[mo, k + '_n']; f1 = mo & (R.px_0400 >= 1).values
        print(f'| {lab} | {yi.sum():,.0f} · {pf(yi):.2f} · {yi.min():.0f} | ' + ' / '.join(at(t, d, k) for t, d in big) +
              f' | {yo.sum():,.0f} · {pf(yo):.2f} · {yo.min():.0f} · {R.loc[mo, k + "_leg"].min():.0f} · {cvar(yo):.1f} | {pf(yo - 0.3 * n):.2f} / {pf(yo - n):.2f} | '
              f'{R.loc[f1, k].sum():,.0f} · {pf(R.loc[f1, k]):.2f} | ' + ' / '.join(f'{pf(yo[era[mo] == q]):.2f}' for q in ('2016–20', '2021–23', '2024–26')) + ' |')
