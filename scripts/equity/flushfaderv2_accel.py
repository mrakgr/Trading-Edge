"""V2-56a: the price SLOPE and its ACCELERATION at the signal (user 2026-12-26: "introduce the 5m OLS slope of price and the 3m slope of slope to
measure its acceleration … I'd be very interested in doing a breakdown on the acceleration feature on FlushFader first. Let's also try measuring the
acceleration of a 10m OLS slope as well").

For every trade of the production reference book (data/flushfaderv2/rshare153_apply, 28,953 trades, the retail gate on), on the 1 s bars from 09:30
(present bars only, the bar's second as x, WALL-CLOCK windows):
  s_W  = the OLS slope of ln(the 1 s VWAP) over the bars in (t − W, t], × 6000 (% per minute); W = 300 (5 min), 600 (10 min)
  a_W  = the OLS slope, over (t − 180, t], of the series s_W(u) evaluated at every present bar u in that window, × 60 ((% per minute) per minute):
         > 0 = the slope is RISING (a fall decelerating / a rise accelerating), < 0 = the fall accelerating
t = the signal bar (its second included). NaN when a window holds < 10 bars, or the acceleration < 5 slope points.

Run from research/:  python3 -u scripts/equity/flushfaderv2_accel.py > logs/flushfaderv2_accel.log 2>&1; echo exit $?
"""
import os, time, duckdb, numpy as np, pandas as pd

BOOK = 'data/flushfaderv2/rshare153_apply/flushfaderv2_reference_book.parquet'
BARS = 'data/intraday_1s_slim'
OUT = 'data/flushfaderv2/accel/accel_trips.parquet'
WS, AW = (300, 600), 180


def slopes_at(sec, y, ends, W):
    """the OLS slope of y on sec over (sec[j] − W, sec[j]] for each index j in ends (cumulative sums; x centred on the last bar)"""
    x = (sec - sec[ends[-1]]).astype(np.float64)
    cx, cy, cxx, cxy = (np.concatenate([[0.0], np.cumsum(v)]) for v in (x, y, x * x, x * y))
    out = np.full(len(ends), np.nan)
    for k, j in enumerate(ends):
        i = int(np.searchsorted(sec, sec[j] - W, side='right')); n = j + 1 - i
        if n < 10: continue
        sx, sy, sxx, sxy = cx[j + 1] - cx[i], cy[j + 1] - cy[i], cxx[j + 1] - cxx[i], cxy[j + 1] - cxy[i]
        d = n * sxx - sx * sx
        if d > 0: out[k] = (n * sxy - sx * sy) / d
    return out


def ols(x, y):
    x = x - x.mean(); d = (x * x).sum(); return (x * (y - y.mean())).sum() / d if d > 0 else np.nan


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    con = duckdb.connect(); con.execute("SET memory_limit='3GB'; SET threads=4")
    T = con.execute(f"SELECT symbol, trade_date::VARCHAR AS trade_date, signal_sec FROM '{BOOK}' ORDER BY trade_date, symbol, signal_sec").df()
    out, miss, T0 = [], 0, time.time()
    for k, (day, g) in enumerate(T.groupby('trade_date', sort=True)):
        tick = list(g.symbol.unique())
        bars = con.execute(f"SELECT ticker, bucket, vwap FROM '{BARS}/{day}.parquet' WHERE ticker IN ({','.join('?' * len(tick))}) "
                           "AND volume > 0 AND vwap > 0 AND bucket >= 34200 ORDER BY ticker, bucket", tick).df()
        for sym, gt in g.groupby('symbol'):
            bt = bars[bars.ticker == sym]; sec = bt.bucket.values.astype(np.int64); ly = np.log(bt.vwap.values.astype(np.float64))
            for s in gt.signal_sec.values:
                i = int(np.searchsorted(sec, s)); row = dict(symbol=sym, trade_date=day, signal_sec=int(s))
                if i >= len(sec) or sec[i] != s:
                    miss += 1; out.append(row); continue
                j0 = int(np.searchsorted(sec, s - AW, side='right')); ends = np.arange(j0, i + 1)
                for W in WS:
                    sw = slopes_at(sec, ly, ends, W) * 6000
                    row[f's_{W}'] = sw[-1]
                    ok = np.isfinite(sw)
                    row[f'a_{W}'] = ols(sec[ends][ok].astype(np.float64), sw[ok]) * 60 if ok.sum() >= 5 else np.nan
                row['n_acc'] = len(ends)
                out.append(row)
        if k % 200 == 0: print(f"  {day} {k + 1}/{T.trade_date.nunique()} {time.time() - T0:.0f}s", flush=True)
    R = pd.DataFrame(out); R.to_parquet(OUT, index=False)
    print(f"wrote {OUT}: {len(R):,} rows; signal bar not found {miss}; NaN " + ", ".join(f"{c} {R[c].isna().sum()}" for c in ('s_300', 'a_300', 's_600', 'a_600')))
    print(f"done {time.time() - T0:.0f}s")


main()
