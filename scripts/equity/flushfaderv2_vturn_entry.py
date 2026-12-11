r"""V2-55c — the VOLUME-TURN ENTRY DELAY (user 2026-12-11: "Let's try the entry delay"; the BTC observation: "the turn came
after the short term volume slope had gone negative"). Every trade of the production book (rshare153_apply, 28,953; the
same signal, the same multiplier) is entered instead at the first present bar at or after the signal whose SHORT VOLUME
SLOPE is negative — vs_K = the OLS slope of ln(1 s bar volume) on the bar's second over the last K present bars from 09:30
(V2-55's formula; K = 240, 300) — filled at the FOLLOWING present bar's vwap (a signal bar already negative = production's
own fill). No trigger within CAP seconds (300 / 900) = no trade. The exit is SIMULATED as V2-28 (flushfaderv2_quiet_entry.py,
verbatim): the first bar after the fill whose vwap strictly exceeds the prior 300-present-bar max, filled at the following
bar; none by 16:00 = the book's own next-open exit when the book also held overnight, else the last bar before 16:00.
⭐ THE CONTROL (V2-28: every second of waiting cost edge): the SAME DELAYS shuffled across the triggered trades (each enters
at the bar after signal + a delay drawn from the variant's own delay distribution, the same exit rule) — the turn must beat
waiting as such. CONTROL 2: the exit simulated from production's fill = the book's exit.
Run from research/:  python3 -u scripts/equity/flushfaderv2_vturn_entry.py > logs/vturn_entry.log 2>&1   then  --report
"""
import argparse, time, duckdb, numpy as np, pandas as pd
ap = argparse.ArgumentParser()
ap.add_argument('--book', default='data/flushfaderv2/rshare153_apply/flushfaderv2_reference_book.parquet')
ap.add_argument('--bars', default='data/intraday_1s_slim')
ap.add_argument('--out', default='data/flushfaderv2/vturn_entry.parquet')
ap.add_argument('--report', action='store_true')
args, _ = ap.parse_known_args()
CLOSE, RTH = 57600, 34200
VARIANTS = [(240, 300), (240, 900), (300, 300), (300, 900)]          # (K, cap seconds)


def rolling_vslope(x, y, K):
    """the OLS slope over the last K points ending at each index (NaN before K points), from cumulative sums"""
    n = len(x); out = np.full(n, np.nan)
    if n < K: return out
    x = x - x[0]
    cs = lambda a: np.concatenate([[0.0], np.cumsum(a)])
    Sx, Sy, Sxx, Sxy = cs(x), cs(y), cs(x * x), cs(x * y)
    i = np.arange(K - 1, n); a = i + 1; b = i + 1 - K
    sx, sy, sxx, sxy = Sx[a] - Sx[b], Sy[a] - Sy[b], Sxx[a] - Sxx[b], Sxy[a] - Sxy[b]
    d = K * sxx - sx * sx
    out[i] = np.where(d > 0, (K * sxy - sx * sy) / np.where(d > 0, d, 1), np.nan)
    return out


def run():
    rng = np.random.default_rng(20261211)
    con = duckdb.connect(); con.execute("SET memory_limit='3GB'"); con.execute("SET threads=4")
    B = con.execute(f"SELECT symbol, trade_date::VARCHAR AS td, signal_sec, entry_sec, exit_sec, entry_px, exit_px, ret_exit, multiplier "
                    f"FROM '{args.book}' ORDER BY td, symbol, signal_sec").df()
    B['td'] = B.td.str[:10]
    print(f"{len(B):,} book trades, {B.td.nunique():,} days", flush=True)
    out = []; T0 = time.time()
    for k, (day, g) in enumerate(B.groupby('td', sort=True)):
        tick = list(g.symbol.unique())
        bars = con.execute(f"SELECT ticker, bucket, vwap, volume FROM '{args.bars}/{day}.parquet' WHERE ticker IN ({','.join('?' * len(tick))}) "
                           "AND volume > 0 ORDER BY ticker, bucket", tick).df()
        for sym, gt in g.groupby('symbol'):
            bt = bars[bars.ticker == sym]; sec = bt.bucket.values.astype(np.int64); vw = bt.vwap.values.astype(np.float64)
            lv = np.log(bt.volume.values.astype(np.float64))
            pmax = pd.Series(vw).rolling(300, min_periods=1).max().shift(1).values; brk = vw > pmax
            r0 = int(np.searchsorted(sec, RTH))                               # the slopes: present bars from 09:30
            vs = {K: np.concatenate([np.full(r0, np.nan), rolling_vslope((sec[r0:] - RTH).astype(np.float64), lv[r0:], K)]) for K in (240, 300)}

            def exit_from(f, r):
                j = np.flatnonzero(brk[f + 1:]) + f + 1
                j = j[(j + 1 < len(sec))]
                if len(j) and sec[j[0] + 1] <= CLOSE: return float(vw[j[0] + 1]), 'target'
                if r.exit_sec >= CLOSE: return r.exit_px, 'overnight'
                lb = np.searchsorted(sec, CLOSE) - 1; return float(vw[lb]), 'close'

            for r in gt.itertuples():
                si = int(np.searchsorted(sec, r.signal_sec)); o = dict(symbol=sym, td=day, signal_sec=r.signal_sec)
                if si + 1 < len(sec):
                    o['ctl_xpx'], o['ctl_flag'] = exit_from(si + 1, r)
                for K, cap in VARIANTS:
                    tag = f'k{K}c{cap}'
                    neg = np.flatnonzero(vs[K][si:] < 0) + si
                    neg = neg[sec[neg] <= r.signal_sec + cap] if len(neg) else neg
                    f = int(neg[0]) + 1 if len(neg) else -1
                    if f < 0 or f >= len(sec) or sec[f] >= CLOSE:
                        o[f'{tag}_sec'] = -1; o[f'{tag}_px'] = o[f'{tag}_xpx'] = np.nan; o[f'{tag}_flag'] = 'none'; continue
                    o[f'{tag}_sec'], o[f'{tag}_px'] = int(sec[f]), float(vw[f])
                    o[f'{tag}_xpx'], o[f'{tag}_flag'] = exit_from(f, r)
                    o[f'{tag}_delay'] = int(sec[f] - sec[si + 1]) if si + 1 < len(sec) else 0
                o['_si'] = si
                out.append((o, sec, vw, brk, r))
        # the CONTROL needs each variant's delay distribution: done per day after the loop below (pooled over the whole run)
        if k % 200 == 0: print(f"  {day}  {k + 1}/{B.td.nunique()}  {time.time() - T0:.0f}s", flush=True)
    # the shuffled-delay control: each triggered trade enters signal fill + a delay drawn from the variant's pooled delays
    for K, cap in VARIANTS:
        tag = f'k{K}c{cap}'
        pool = np.array([o[f'{tag}_delay'] for o, *_ in out if o.get(f'{tag}_sec', -1) >= 0])
        for o, sec, vw, brk, r in out:
            if o.get(f'{tag}_sec', -1) < 0: o[f'{tag}_cpx'] = o[f'{tag}_cxpx'] = np.nan; continue
            si = o['_si']; d = int(rng.choice(pool))
            f = int(np.searchsorted(sec, sec[si + 1] + d))
            if f >= len(sec) or sec[f] >= CLOSE: o[f'{tag}_cpx'] = o[f'{tag}_cxpx'] = np.nan; continue
            o[f'{tag}_cpx'] = float(vw[f])
            j = np.flatnonzero(brk[f + 1:]) + f + 1; j = j[(j + 1 < len(sec))]
            if len(j) and sec[j[0] + 1] <= CLOSE: o[f'{tag}_cxpx'] = float(vw[j[0] + 1])
            elif r.exit_sec >= CLOSE: o[f'{tag}_cxpx'] = r.exit_px
            else: o[f'{tag}_cxpx'] = float(vw[np.searchsorted(sec, CLOSE) - 1])
    R = B.merge(pd.DataFrame([o for o, *_ in out]).drop(columns='_si'), on=['symbol', 'td', 'signal_sec'], how='left')
    R.to_parquet(args.out, index=False)
    t = R[R.exit_sec < CLOSE]
    print(f"CONTROL 2 (same-day exits, {len(t):,}): the exit simulated from production's fill = the book's price within 1e-6 on "
          f"{(np.abs(t.ctl_xpx / t.exit_px - 1) < 1e-6).mean():.2%}")
    print(f"done {time.time() - T0:.0f}s")


def report():
    def pf(r): r = np.asarray(r, float); l = -r[r < 0].sum(); return np.inf if l == 0 else r[r > 0].sum() / l
    R = pd.read_parquet(args.out); R['d'] = pd.to_datetime(R.td); u = R.multiplier
    R['r_prod'] = R.ret_exit + 2 * 0.001 / R.entry_px
    print("| entry | trades | mean | PF | % of equity (15 × multiplier × r) | entered at the signal (delay 0) | median delay s | worst 4 weeks |\n|---|---|---|---|---|---|---|---|")
    w = (15 * u * R.r_prod).groupby(R.d.dt.to_period('W-FRI')).sum()
    print(f"| production | {len(R):,} | {100 * R.r_prod.mean():+.2f} % | {pf(R.r_prod):.3f} | {(15 * u * R.r_prod).sum():+.0f} | — | 0 | {w.rolling(4).sum().min():+.1f} |")
    yrs = {}
    for K, cap in VARIANTS:
        tag = f'k{K}c{cap}'; tr = R[f'{tag}_sec'] >= 0
        r = np.where(tr, R[f'{tag}_xpx'] / R[f'{tag}_px'] - 1 + 2 * 0.001 / R[f'{tag}_px'], 0.0)
        c = np.where(tr & R[f'{tag}_cpx'].notna(), R[f'{tag}_cxpx'] / R[f'{tag}_cpx'] - 1 + 2 * 0.001 / R[f'{tag}_cpx'], 0.0)
        R[f'r_{tag}'], R[f'c_{tag}'] = r, c
        for lab, x, m in ((f'volume turn K={K}, cap {cap} s', r, tr), (f'  … CONTROL: the same delays shuffled', c, tr & R[f'{tag}_cpx'].notna())):
            w = (15 * u * x).groupby(R.d.dt.to_period('W-FRI')).sum()
            dz = (R.loc[tr, f'{tag}_delay'] == 0).mean() if 'CONTROL' not in lab else np.nan
            print(f"| {lab} | {int(m.sum()):,} | {100 * x[m].mean():+.2f} % | {pf(x[m]):.3f} | {(15 * u * x).sum():+.0f} | "
                  f"{'' if np.isnan(dz) else f'{dz:.0%}'} | {R.loc[tr, f'{tag}_delay'].median():.0f} | {w.rolling(4).sum().min():+.1f} |")
    print("\n| year | production PF · % eq | " + " | ".join(f"K{K} c{cap} turn · control" for K, cap in VARIANTS) + " |\n|---|---|" + "---|" * len(VARIANTS))
    for y, g in R.groupby(R.d.dt.year):
        cells = [f"{pf(g.r_prod):.3f} · {(15 * g.multiplier * g.r_prod).sum():+.0f}"]
        for K, cap in VARIANTS:
            tag = f'k{K}c{cap}'; tr = g[f'{tag}_sec'] >= 0
            cells.append(f"{pf(g.loc[tr, f'r_{tag}']):.3f} · {(15 * g.multiplier * g[f'r_{tag}']).sum():+.0f} | {pf(g.loc[tr, f'c_{tag}']):.3f}"
                         .replace(' | ', ' / '))
        print(f"| {y} | " + " | ".join(cells) + " |")
    # the DELAYED trades only (vs_K ≥ 0 at the signal): what waiting for the turn did to them
    for K, cap in VARIANTS:
        tag = f'k{K}c{cap}'; dl = R[(R[f'{tag}_sec'] >= 0) & (R[f'{tag}_delay'] > 0)]; nt = R[R[f'{tag}_sec'] < 0]
        dp = dl[f'{tag}_px'] / dl.entry_px - 1
        print(f"\nK={K} cap {cap}: delayed {len(dl):,} (median {dl[f'{tag}_delay'].median():.0f} s; entry vs production median {100 * dp.median():+.2f} %, "
              f"lower on {(dp < 0).mean():.0%}): production PF on them {pf(dl.r_prod):.3f} → turn {pf(dl[f'r_{tag}']):.3f} (control {pf(dl[f'c_{tag}']):.3f}); "
              f"never triggered {len(nt):,}: their production PF {pf(nt.r_prod):.3f}, % eq {(15 * nt.multiplier * nt.r_prod).sum():+.0f}")
    x = R.nsmallest(30, 'r_prod')
    print("\nthe 30 worst production trades: production mean {:+.1f} % → ".format(100 * x.r_prod.mean()) +
          ", ".join(f"K{K} c{cap} {100 * x[f'r_k{K}c{cap}'].mean():+.1f} %" for K, cap in VARIANTS))


if __name__ == '__main__':
    report() if args.report else run()
