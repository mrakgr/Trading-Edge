#!/usr/bin/env python3
r"""§49al — the legs entered from 12:00 held OVERNIGHT to the next day's close (2026-12-25, user: "For the past-12 ET entries, what if we held them to tomorrow's
close?"). §49ah's legs (no cutoff) entered at or after 12:00 on D+1. The same stop (entry × exp(3 sd) capped at +20 %, the 20 % cover cap, §49ac) kept on the
1 s bars from the entry through D+1's after hours (to 20:00) and D+2's 04:00–16:00; the exits compared:
  now     the system's (the 1st up-halt from 11:00 or 15:00) — the leg's y in pm_spikers_legs.parquet
  16:00   held to D+1's last RTH 1 s VWAP (the same stop)
  D+2     held to D+2's last RTH 1 s VWAP (the stop through the night, the after hours and D+2's premarket)
  D+2 ns  D+2's close, no stop at all
Borrow: overnight costs at 0.5 / 1 / 2 % a night (hard-to-borrow names). Busted days out.
    cd research && python3 scripts/news/pm_spikers_overnight.py > data/news/ah_spikers/pm_overnight.md 2> logs/news_pm_spikers_overnight.log"""
import os, sys, glob
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
_b14 = list(sys.argv); sys.argv = ['x']
_c = open('scripts/news/ah_spikers_capcover.py').read(); exec(_c[_c.index('import os, sys'):_c.index("if __name__ == '__main__':")])
sys.argv = _b14
DAYS = sorted(os.path.basename(f)[:10] for f in glob.glob('data/intraday_1s_slim/*.parquet')); NXT = dict(zip(DAYS[:-1], DAYS[1:]))
def bars(d, tickers, lo, hi):
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    return con.execute(f"SELECT ticker, bucket, vwap, volume FROM 'data/intraday_1s_slim/{d}.parquet' WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0 "
                       f"AND bucket >= {lo} AND bucket < {hi} ORDER BY ticker, bucket", [list(tickers)]).df()
def capped(sec, px, vol, t0, lvl, tend, close):
    a = int(np.searchsorted(sec, t0 + 1)); b = int(np.searchsorted(sec, tend))
    if a >= b: return None
    s = sec[a:b]; cap = lvl * (1 + 0.2 * np.power(2.0, (s - t0) / 1200.0)); m = px[a:b] <= cap
    dv = np.cumsum(np.where(m, px[a:b] * vol[a:b], 0.0)); k = int(np.searchsorted(dv, 5000.0))
    if k >= len(dv): return None
    return dv[k] / np.where(m[:k + 1], vol[a:a + k + 1], 0.0).sum()
def job(args):
    d1, G = args; d2 = NXT.get(d1)
    if d2 is None: return []
    B1 = bars(d1, G.ticker.unique(), 14400, 72000); B2 = bars(d2, G.ticker.unique(), 14400, 57601); out = []
    for r in G.itertuples():
        x1 = B1[B1.ticker == r.ticker]; x2 = B2[B2.ticker == r.ticker]
        s1, p1, v1 = x1.bucket.values, x1.vwap.values.astype(float), x1.volume.values.astype(float)
        if not len(x2): continue
        s2 = x2.bucket.values + 86400; p2, v2 = x2.vwap.values.astype(float), x2.volume.values.astype(float)
        sec = np.concatenate([s1, s2]); px = np.concatenate([p1, p2]); vol = np.concatenate([v1, v2])
        ts = r.t_in - 1; a = int(np.searchsorted(sec, ts - 180, side='right')); bb = int(np.searchsorted(sec, ts, side='right'))
        lv, w = np.log(px[a:bb]), vol[a:bb]; mu = np.average(lv, weights=w); sd = np.sqrt(np.average((lv - mu) ** 2, weights=w))
        e = r.entry; lvl = e * (1 + min(np.exp(3 * sd) - 1, 0.20)); k0 = int(np.searchsorted(sec, r.t_in))
        rth1 = (s1 >= 34200) & (s1 <= 57600); c1 = p1[rth1][-1] if rth1.any() else np.nan
        rth2 = (x2.bucket.values >= 34200) & (x2.bucket.values <= 57600); c2 = p2[rth2][-1] if rth2.any() else np.nan
        def held(until, close):
            hit = np.nonzero((px[k0:] >= lvl) & (sec[k0:] < until))[0]
            if len(hit):
                c = capped(sec, px, vol, int(sec[k0 + hit[0]]), lvl, until, close)
                if c is not None: return 100 * (1 - c / e), True
            return 100 * (1 - close / e), False
        y16, st16 = held(57601, c1); yd2, std2 = held(86400 + 57601, c2)
        out.append(dict(ticker=r.ticker, day=r.day, day1=d1, t_in=r.t_in, entry=e, y_now=r.y, y16=y16, st16=st16, yd2=yd2, std2=std2,
                        yd2_ns=100 * (1 - c2 / e), grp=r.grp, era=r.era))
    return out
if __name__ == '__main__':
    A = pd.read_parquet('data/news/ah_spikers/pm_spikers.parquet').drop_duplicates(['ticker', 'day'])
    L = pd.read_parquet('data/news/ah_spikers/pm_spikers_legs.parquet').drop_duplicates(['ticker', 'day', 't_in']).merge(A[['ticker', 'day', 'ah_ret']], on=['ticker', 'day'])
    B1 = pd.read_parquet('data/news/ah_spikers/busts.parquet'); B2 = pd.read_parquet('data/news/ah_spikers/busts_pm.parquet')
    bad = set(B1[B1.n_bust >= 100][['ticker', 'day1']].itertuples(index=False, name=None)) | set(B2[B2.n_bust >= 100][['ticker', 'day1']].itertuples(index=False, name=None))
    L = L[[(t, d) not in bad for t, d in zip(L.ticker, L.day1)] & (L.t_in >= 43200)].copy()
    L['grp'] = np.where(L.ah_ret >= 0.2, 'AH ≥ +20 %', 'premarket only'); L['era'] = np.select([L.day <= '2020-12-31', L.day <= '2023-12-31'], ['2016–20', '2021–23'], '2024–26')
    res = []
    with Pool(3) as p:
        for r in p.imap_unordered(job, [(d, g) for d, g in L.groupby('day1')], chunksize=8): res.extend(r)
    R = pd.DataFrame(res); R.to_parquet('data/news/ah_spikers/pm_overnight.parquet', index=False)
    def pf(x):
        x = np.asarray(x); x = x[np.isfinite(x)]; g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
    print(f'# §49al The legs entered from 12:00 held overnight ({len(R):,} of {len(L):,} legs with a next day; busted days out)\n')
    print('| exit | legs | mean % | PF | Σ % | worst leg | stopped | 2024–26 PF · mean % | mean % net of borrow 0.5 / 1 / 2 % a night |\n|---|---|---|---|---|---|---|---|---|')
    for lab, k, stk, nights in (('now (the 1st up-halt from 11:00 or 15:00)', 'y_now', None, 0), ('D+1 16:00', 'y16', 'st16', 0),
                                ('D+2 close, the stop through the night', 'yd2', 'std2', 1), ('D+2 close, no stop', 'yd2_ns', None, 1)):
        y = R[k]; o = R[R.era == '2024–26'][k]
        net = ' / '.join(f'{(y - b * nights).mean():+.2f}' for b in (0.5, 1, 2)) if nights else '—'
        print(f'| {lab} | {y.notna().sum():,} | {y.mean():+.2f} | {pf(y):.2f} | {y.sum():,.0f} | {y.min():.0f} | {f"{R[stk].mean():.0%}" if stk else ""} | {pf(o):.2f} · {o.mean():+.2f} | {net} |')
    print('\nby group (mean % · PF): ' + '; '.join(f"{g}: now {x.y_now.mean():+.2f} · {pf(x.y_now):.2f}, D+2 {x.yd2.mean():+.2f} · {pf(x.yd2):.2f}" for g, x in R.groupby('grp')))
