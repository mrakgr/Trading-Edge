#!/usr/bin/env python3
r"""GF-107n (2026-12-21, user: "add the volatility stop from GapFader HV research as insurance … I doubt it will ever have
triggered for this system") — GH-13g's stepped EWMA stop (user 11-23: off before 09:35 · 700 bp 09:35–09:40 · 500 bp
09:40–09:45 · 350 bp after; W = 3 returns; 30-present-1s-bar slots from 09:30, bias-corrected EWMA hl 10 slots, |r| both
sides) on the gap-up short's book (Nasdaq stocks, rvol < 0.02, cross gap ≥ +10 %), held to the 11:00 cover. A fire before
11:00 covers at the $5k VWAP from the next second (research's fill).
    cd research && python3 -u scripts/equity/gapfader_short_volstop.py > data/equity/gapfader/v4s/short_volstop.md 2> logs/gapfader_short_volstop.log
"""
import os, sys
import duckdb, numpy as np, pandas as pd
sys.path.insert(0, 'scripts/equity')
from gaphv_volstop3 import fill, ew_series
O, STOP = 34200, 39600
def thr(t): return np.where(t < 34500, np.inf, np.where(t < 34800, 700, np.where(t < 35100, 500, 350)))
S = pd.read_parquet('data/equity/gapfader/v4s/gapshort_borrow_signals.parquet'); S = S[S.rvol < 0.02].reset_index(drop=True)
S['date'] = S.date.astype(str)
P = pd.read_parquet('data/equity/gapfader/v4s/pool.parquet', columns=['ticker', 'date', 'cross_px', 'pc_total'])
S = S.merge(P, on=['ticker', 'date'])
rows = []
for d, g in S.groupby('date'):
    f = f'data/intraday_1s_slim/{d}.parquet'
    if not os.path.exists(f): continue
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'")
    B = con.execute(f"""SELECT ticker, bucket, vwap, volume FROM '{f}' WHERE ticker IN (SELECT unnest(?)) AND bucket >= {O}
                        AND bucket < 57600 AND volume > 0 AND vwap > 0 ORDER BY ticker, bucket""", [list(g.ticker)]).df()
    G = {t: x for t, x in B.groupby('ticker')}
    for r in g.itertuples():
        x = G.get(r.ticker)
        out = dict(ticker=r.ticker, date=d, y=r.y_none_1100, era=r.era, fired=False, t=np.nan, ystop=r.y_none_1100, ewmax=np.nan)
        if x is not None and len(x) >= 10:
            sec, px, vol = x.bucket.values, x.vwap.values.astype(float), x.volume.values.astype(float)
            t, ew, k = ew_series(sec, px, vol, O)
            if len(t):
                m = t < STOP; out['ewmax'] = ew[m & (k >= 3)].max() if (m & (k >= 3)).any() else np.nan
                hit = (k >= 3) & m & (ew >= thr(t))
                if hit.any():
                    i = np.argmax(hit); tt = int(t[i]) + 1
                    xp = fill(sec, px, vol, tt, px[-1])
                    out.update(fired=True, t=tt, ystop=100 * (1 - xp / r.cross_px) - 0.4 / r.cross_px)
        rows.append(out)
R = pd.DataFrame(rows); R.to_parquet('data/equity/gapfader/v4s/short_volstop.parquet', index=False)
def pf(x): x = np.asarray(x); g, l = x[x > 0].sum(), -x[x < 0].sum(); return np.inf if l == 0 else g / l
print("# GF-107n — the GH-13g stepped volatility stop on the gap-up short (held to 11:00)\n")
print(f"{len(R)} shorts; the stop fired before 11:00 on {R.fired.sum()} ({R.fired.mean():.1%}); EWMA max before 11:00 (armed): "
      f"median {R.ewmax.median():.0f} bp, p90 {R.ewmax.quantile(.9):.0f}, p99 {R.ewmax.quantile(.99):.0f}\n")
print("| era | n | fired | PF / sum % no stop | PF / sum % with the stop | worst no stop | worst with |\n|---|---|---|---|---|---|---|")
for e in ('2016–23', '2024–26', 'live'):
    g = R[R.era == e]
    print(f"| {e} | {len(g)} | {g.fired.sum()} | {pf(g.y):.2f} / {g.y.sum():+.0f} | {pf(g.ystop):.2f} / {g.ystop.sum():+.0f} | {g.y.min():+.1f} | {g.ystop.min():+.1f} |")
f = R[R.fired].sort_values('date')
if len(f):
    f['at'] = pd.to_datetime(f.t, unit='s').dt.strftime('%H:%M:%S')
    print("\nthe fires:\n"); print(f[['date', 'ticker', 'at', 'y', 'ystop']].round(2).to_string(index=False))
