#!/usr/bin/env python3
r"""§51b — STOPS for the delayed spike fade (2026-12-29, user: "Try testing stops for the delayed spike fade"). §51's 864
pre-market spike-fade legs shorted at 09:30 held to the close at PF 1.44 after a fee allowance, with five legs losing 200–358 %
on regular-hours runners. Here the same legs with a stop set at the 09:30 entry:
  entry     e = the $5k VWAP of the 1 s bars from 09:30:00 (§51); the stop is live from the entry fill's second
  levels    fixed  e × (1 + x), x = 10 / 20 / 30 / 50 %
            z      e × (1 + min(exp(k·sd) − 1, 20 %)), k = 2 / 3 / 4, sd = the volume-weighted sd of ln(1 s vwap) over the last 30
                   minutes of the pre-market (09:00–09:30) — DawnFader's stop shape (its sd is of the decision's 180 s); a leg
                   with < 30 pre-market bars there gets the 20 % ceiling
  trigger   the first 1 s bar after the entry whose vwap >= the level
  cover     THE CAPPED COVER (user 2026-12-25, every stop policy): from the trigger second t1 the cover may pay at most
            level × (1 + 20 % × 2^((t − t1) / 1200)); it fills at the $5k VWAP from the first bar at or under that cap
            (DawnFader's / §49ac's model; no halt handling)
  exit      not stopped: the $5k VWAP from 15:59:00 (§51)
  P&L       short, $5k a leg: 5000 × (e − exit) / e, less the fee allowance (0.3 % a round trip, 1.5 % under $1); no borrow
    cd research && python3 scripts/news/news_delay_open_stops.py > data/news/delay_open_stops.md 2> logs/news_delay_open_stops.log
"""
import sys
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd

L = pd.read_parquet('data/news/delay_open.parquet')
L = L[(L.book == 'spike fade') & L.e_o930.notna()].reset_index(drop=True)
DV = 5000.0
FIXED = (0.10, 0.20, 0.30, 0.50)
ZK = (2.0, 3.0, 4.0)
KEYS = ['none'] + [f'fix{int(100*x)}' for x in FIXED] + [f'z{int(k)}' for k in ZK]

def vw5k(px, vol, t, i):
    if i >= len(t): return np.nan, np.nan
    pv = np.cumsum(px[i:] * vol[i:]); v = np.cumsum(vol[i:])
    j = min(int(np.searchsorted(pv, DV)), len(pv) - 1)
    return pv[j] / v[j], t[i + j]

def day_job(args):
    day, g = args
    c = duckdb.connect(); c.execute("SET threads=1")
    tk = sorted(set(g.ticker))
    B = c.execute(f"SELECT ticker, bucket, vwap, volume FROM 'data/intraday_1s_slim/{day}.parquet' WHERE ticker IN ({','.join('?' * len(tk))}) "
                  "AND bucket >= 32400 AND bucket <= 57600 AND volume > 0 ORDER BY ticker, bucket", tk).df()
    out = []
    for r in g.itertuples():
        b = B[B.ticker == r.ticker]
        t = b.bucket.to_numpy(); px = b.vwap.to_numpy(float); vol = b.volume.to_numpy(float)
        pre = t < 34200
        o = dict(idx=r.Index)
        i0 = int(np.searchsorted(t, 34200))
        e, te = vw5k(px, vol, t, i0)
        if not np.isfinite(e): out.append(o); continue
        xc, _ = vw5k(px, vol, t, int(np.searchsorted(t, 57540)))
        lp, w = np.log(px[pre]), vol[pre]
        sd = np.sqrt(np.average((lp - np.average(lp, weights=w)) ** 2, weights=w)) if pre.sum() >= 30 else np.nan
        o['sd'] = sd; o['npre'] = int(pre.sum())
        levels = {'none': np.inf}
        for x in FIXED: levels[f'fix{int(100*x)}'] = e * (1 + x)
        for k in ZK: levels[f'z{int(k)}'] = e * (1 + (min(np.exp(k * sd) - 1, 0.2) if np.isfinite(sd) else 0.2))
        ie = int(np.searchsorted(t, te))             # the stop is live from the entry fill's second
        for key, lv in levels.items():
            x, tx, hit = xc, 57540, False
            if np.isfinite(lv):
                k = np.nonzero(px[ie:] >= lv)[0]
                if len(k):
                    i1 = ie + int(k[0]); t1 = t[i1]
                    cap = lv * (1 + 0.2 * 2.0 ** ((t[i1:] - t1) / 1200.0))
                    ok = np.nonzero(px[i1:] <= cap)[0]
                    if len(ok):
                        x, tx = vw5k(px, vol, t, i1 + int(ok[0])); hit = True
            o[f'x_{key}'], o[f'tx_{key}'], o[f'hit_{key}'] = x, tx, hit
        o['e'] = e
        out.append(o)
    return out

if __name__ == '__main__':
    days = sorted(L.day.unique())
    with Pool(8) as p:
        res = [o for part in p.imap_unordered(day_job, [(d, L[L.day == d]) for d in days]) for o in part]
    O = pd.DataFrame(res).set_index('idx').sort_index()
    L = L.join(O)
    L.to_parquet('data/news/delay_open_stops.parquet', index=False)
    cost = np.where(L.e >= 1, 0.003, 0.015) * DV
    def pf(x):
        x = np.asarray(x, float); x = x[np.isfinite(x)]; w, l = x[x > 0].sum(), -x[x < 0].sum()
        return w / l if l > 0 else np.inf
    yr = pd.to_datetime(L.day).dt.year
    print('# §51b — stops for the delayed spike fade (shorted at 09:30, held to the close)\n')
    print(f'{len(L)} legs; P&L at \\$5k a leg after the fee allowance (0.3 %, 1.5 % under \\$1), no borrow. The stop covers with the capped cover.\n')
    print('| stop | stopped | PF | $ | mean $ | worst leg | p1 leg | worst day | PF benzinga · newsware | PF by year 2023 · 2024 · 2025 · 2026 |')
    print('|---|---|---|---|---|---|---|---|---|---|')
    for key in KEYS:
        n = DV * (L.e - L[f'x_{key}']) / L.e - cost
        d = n.groupby(L.day).sum()
        eras = ' · '.join(f'{pf(n[L.era == e]):.2f}' for e in ('benzinga', 'newsware'))
        yrs = ' · '.join(f'{pf(n[yr == y]):.2f}' for y in (2023, 2024, 2025, 2026))
        print(f'| {key} | {100 * L[f"hit_{key}"].mean():.0f} % | {pf(n):.2f} | {n.sum():+,.0f} | {n.mean():+.1f} | {n.min():+,.0f} ({100 * n.min() / DV:+.0f} %) | '
              f'{np.nanpercentile(n, 1):+,.0f} | {d.min():+,.0f} | {eras} | {yrs} |')
    print(f'\nlegs per year: {yr.value_counts().sort_index().to_dict()}; legs with < 30 pre-market bars in 09:00–09:30 (the z stop at its 20 % ceiling): '
          f'{int(L.sd.isna().sum())}; median z3 distance {100 * np.nanmedian(np.minimum(np.exp(3 * L.sd) - 1, 0.2)):.1f} %')
