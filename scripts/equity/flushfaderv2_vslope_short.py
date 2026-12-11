"""V2-55a: SHORT-WINDOW VOLUME SLOPES at the signal (user 2026-12-11: "testing out the 3,4,5m volume slope features ...
Currently we have the 20m volume slope, but while looking into BTC flushes I realized the turn came after the short term
volume slope had gone negative." — option 1: a shorter slope ALONGSIDE the 20m one, at the existing signal).

For every trade of the production reference book (data/flushfaderv2/rshare153_apply, 28,953 trades, the retail gate on):
  vs_K   = the OLS slope of ln(1 s bar volume) on the bar's second over the last K PRESENT bars ending at the signal bar,
           × K (the fitted ln change across the window; K = 1200 reproduces the book's vrate (already × 1200) — the CONTROL)
  vq_K   = the same on 15 s GRID SLOTS (slot = (sec − 34200) // 15) holding those K bars: ln(the slot's summed volume) on
           the slot's start, × K (one point per slot: smooths single-print spikes; an empty slot is absent, not zero)
  span_K = the wall-clock seconds the K bars cover (a thin stock's 300 bars can span far more than 5 min)
K = 180, 240, 300 (3, 4, 5 min when every second trades) and 1200. NaN when fewer than K bars since 09:30.

Run from research/:  python3 -u scripts/equity/flushfaderv2_vslope_short.py > logs/vslope_short.log 2>&1; echo exit $?
"""
import os, time, duckdb, numpy as np, pandas as pd

BOOK = 'data/flushfaderv2/rshare153_apply/flushfaderv2_reference_book.parquet'
BARS = 'data/intraday_1s_slim'
OUT = 'data/flushfaderv2/vslope_short/vslope_trips.parquet'
KS = (180, 240, 300, 1200)


def ols_slope(x, y):
    x = x - x.mean(); d = (x * x).sum()
    return (x * (y - y.mean())).sum() / d if d > 0 else np.nan


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    con = duckdb.connect(); con.execute("SET memory_limit='3GB'; SET threads=4")
    T = con.execute(f"SELECT symbol, trade_date::VARCHAR AS trade_date, signal_sec, vrate FROM '{BOOK}' ORDER BY trade_date, symbol, signal_sec").df()
    out, miss, T0 = [], 0, time.time()
    for k, (day, g) in enumerate(T.groupby('trade_date', sort=True)):
        tick = list(g.symbol.unique())
        bars = con.execute(f"SELECT ticker, bucket, volume FROM '{BARS}/{day}.parquet' WHERE ticker IN ({','.join('?' * len(tick))}) "
                           "AND volume > 0 AND bucket >= 34200 ORDER BY ticker, bucket", tick).df()
        for sym, gt in g.groupby('symbol'):
            bt = bars[bars.ticker == sym]; sec = bt.bucket.values.astype(np.int64); lv = np.log(bt.volume.values.astype(np.float64))
            vol = bt.volume.values.astype(np.float64)
            for s in gt.signal_sec.values:
                i = int(np.searchsorted(sec, s))
                row = dict(symbol=sym, trade_date=day, signal_sec=int(s))
                if i >= len(sec) or sec[i] != s:
                    miss += 1; out.append(row); continue
                for K in KS:
                    if i + 1 < K:
                        row[f'vs_{K}'] = row[f'vq_{K}'] = row[f'span_{K}'] = np.nan; continue
                    xs = (sec[i + 1 - K:i + 1] - 34200).astype(np.float64)
                    row[f'vs_{K}'] = ols_slope(xs, lv[i + 1 - K:i + 1]) * K
                    sl = (xs // 15).astype(np.int64)
                    u, inv = np.unique(sl, return_inverse=True)
                    sv = np.bincount(inv, weights=vol[i + 1 - K:i + 1])
                    row[f'vq_{K}'] = ols_slope(u * 15.0, np.log(sv)) * K if len(u) >= 3 else np.nan
                    row[f'span_{K}'] = float(xs[-1] - xs[0])
                out.append(row)
        if k % 200 == 0: print(f"  {day} {k + 1}/{T.trade_date.nunique()} {time.time() - T0:.0f}s", flush=True)
    R = pd.DataFrame(out)
    R.to_parquet(OUT, index=False)
    M = R.merge(T, on=['symbol', 'trade_date', 'signal_sec'])
    d = np.abs(M.vs_1200 - M.vrate)       # the book's vrate is ALREADY × 1200 (vrate_1200 = the per-second slope)
    print(f"wrote {OUT}: {len(R):,} rows; signal bar not found {miss}; CONTROL vs_1200 vs the book's vrate (= VRate1200 × 1200): "
          f"max |Δ| {d.max():.2e}, median {d.median():.2e}; NaN " + ", ".join(f"vs_{K} {R[f'vs_{K}'].isna().sum()}" for K in KS))
    print(f"done {time.time() - T0:.0f}s")


main()
