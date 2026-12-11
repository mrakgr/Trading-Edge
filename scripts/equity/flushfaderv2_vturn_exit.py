r"""V2-55d — the VOLUME-TURN IN-TRADE EXIT (user 2026-12-11: "Let's test the in-trade exit rule"; from V2-55c: the trades
whose short volume slope never turned negative within 5 minutes of the signal had production PF 0.98-0.99 vs the book's
1.745). Every production trade (rshare153_apply, 28,953) keeps its entry; at the CHECK time (signal + C seconds, C = 180 /
300 / 600), if the trade is still open (its production exit is later) and vs_K (V2-55's slope of ln 1 s volume over the last
K present bars from 09:30, K = 240 / 300) was ≥ 0 on EVERY present bar from the signal to the check, it is sold at the vwap
of the first present bar after the check; every other trade keeps its production exit.
CONTROLS (the rule is a selection on the path 3-10 minutes in): among the trades OPEN at the check, (1) RANDOM — the same
number exited at the same check, 500 draws (the rule's Δ against that null); (2) PRICE — the same number of the most
UNDERWATER (lowest price at the check vs the fill) exited: is "volume still rising" more than "price still falling"?;
(3) the year table, sized (% of equity = 15 × multiplier × r).
Run from research/:  python3 -u scripts/equity/flushfaderv2_vturn_exit.py > logs/vturn_exit.log 2>&1   then  --report
"""
import argparse, sys, time, duckdb, numpy as np, pandas as pd
sys.path.insert(0, 'scripts/equity')
from flushfaderv2_vturn_entry import rolling_vslope
ap = argparse.ArgumentParser()
ap.add_argument('--book', default='data/flushfaderv2/rshare153_apply/flushfaderv2_reference_book.parquet')
ap.add_argument('--bars', default='data/intraday_1s_slim')
ap.add_argument('--out', default='data/flushfaderv2/vturn_exit.parquet')
ap.add_argument('--report', action='store_true')
args, _ = ap.parse_known_args()
CLOSE, RTH = 57600, 34200
KS, CS = (240, 300), (180, 300, 600)


def run():
    con = duckdb.connect(); con.execute("SET memory_limit='3GB'"); con.execute("SET threads=4")
    B = con.execute(f"SELECT symbol, trade_date::VARCHAR AS td, signal_sec, entry_sec, exit_sec, entry_px, exit_px, ret_exit, multiplier "
                    f"FROM '{args.book}' ORDER BY td, symbol, signal_sec").df()
    B['td'] = B.td.str[:10]
    out = []; T0 = time.time()
    for k, (day, g) in enumerate(B.groupby('td', sort=True)):
        tick = list(g.symbol.unique())
        bars = con.execute(f"SELECT ticker, bucket, vwap, volume FROM '{args.bars}/{day}.parquet' WHERE ticker IN ({','.join('?' * len(tick))}) "
                           "AND volume > 0 ORDER BY ticker, bucket", tick).df()
        for sym, gt in g.groupby('symbol'):
            bt = bars[bars.ticker == sym]; sec = bt.bucket.values.astype(np.int64); vw = bt.vwap.values.astype(np.float64)
            lv = np.log(bt.volume.values.astype(np.float64)); r0 = int(np.searchsorted(sec, RTH))
            vs = {K: np.concatenate([np.full(r0, np.nan), rolling_vslope((sec[r0:] - RTH).astype(np.float64), lv[r0:], K)]) for K in KS}
            for r in gt.itertuples():
                si = int(np.searchsorted(sec, r.signal_sec)); o = dict(symbol=sym, td=day, signal_sec=r.signal_sec)
                for C in CS:
                    ci = int(np.searchsorted(sec, r.signal_sec + C, side='right')) - 1      # the last present bar at or before the check
                    xi = ci + 1                                                            # the first present bar after it
                    is_open = r.exit_sec > r.signal_sec + C and xi < len(sec) and sec[xi] < CLOSE
                    o[f'open_c{C}'] = bool(is_open)
                    o[f'px_c{C}'] = float(vw[ci]) if ci >= 0 else np.nan                    # the price AT the check (the PRICE control)
                    o[f'xpx_c{C}'] = float(vw[xi]) if is_open else np.nan                   # the exit fill if exited at the check
                    for K in KS:
                        seg = vs[K][si:ci + 1]
                        o[f'rising_k{K}c{C}'] = bool(is_open and len(seg) and np.all(np.nan_to_num(seg, nan=0.0) >= 0))
                out.append(o)
        if k % 200 == 0: print(f"  {day}  {k + 1}/{B.td.nunique()}  {time.time() - T0:.0f}s", flush=True)
    R = B.merge(pd.DataFrame(out), on=['symbol', 'td', 'signal_sec'], how='left'); R.to_parquet(args.out, index=False)
    print(f"done {time.time() - T0:.0f}s; open at the check: " + ", ".join(f"{C}s {R[f'open_c{C}'].mean():.0%}" for C in CS))


def report():
    def pf(r): r = np.asarray(r, float); l = -r[r < 0].sum(); return np.inf if l == 0 else r[r > 0].sum() / l
    R = pd.read_parquet(args.out); R['d'] = pd.to_datetime(R.td); u = R.multiplier.values
    R['r_prod'] = R.ret_exit + 2 * 0.001 / R.entry_px
    rp = R.r_prod.values; eq0 = (15 * u * rp).sum(); rng = np.random.default_rng(20261211)
    print(f"# V2-55d — the volume-turn in-trade exit\n\n{len(R):,} trades; production PF {pf(rp):.3f}, % of equity {eq0:+.0f}.\n")
    print("| rule | flagged (of open at the check) | flagged: production PF → exited PF | book PF | Δ % eq | RANDOM null Δ % eq (median [5, 95]) · rule's pctile | PRICE control: same n most underwater, Δ % eq | overlap with it |\n|---|---|---|---|---|---|---|---|")
    yr = {}
    for C in CS:
        op = R[f'open_c{C}'].values; rc = np.where(op, R[f'xpx_c{C}'] / R.entry_px - 1 + 2 * 0.001 / R.entry_px, np.nan)
        under = R[f'px_c{C}'] / R.entry_px - 1
        for K in KS:
            fl = R[f'rising_k{K}c{C}'].values; n = int(fl.sum())
            new = np.where(fl, rc, rp); d = (15 * u * new).sum() - eq0
            oi = np.flatnonzero(op)
            null = np.array([(15 * u[s] * (rc[s] - rp[s])).sum() for s in (rng.choice(oi, n, replace=False) for _ in range(500))])
            ui = oi[np.argsort(under.values[oi])][:n]; pm = np.zeros(len(R), bool); pm[ui] = True
            dprice = (15 * u[pm] * (rc[pm] - rp[pm])).sum()
            print(f"| C={C} s, K={K} | {n:,} of {op.sum():,} | {pf(rp[fl]):.3f} → {pf(rc[fl]):.3f} | {pf(new):.3f} | {d:+.0f} | "
                  f"{np.median(null):+.0f} [{np.quantile(null, .05):+.0f}, {np.quantile(null, .95):+.0f}] · {(null < d).mean():.0%} | {dprice:+.0f} | {(pm & fl).sum() / max(n, 1):.0%} |")
            yr[(C, K)] = new
    print("\n## By year — PF · Δ % eq vs production\n")
    print("| year | production | " + " | ".join(f"C{C} K{K}" for C, K in yr) + " |\n|---|---|" + "---|" * len(yr))
    Y = R.d.dt.year.values
    for y in sorted(set(Y)):
        m = Y == y; base = (15 * u[m] * rp[m]).sum()
        print(f"| {y} | {pf(rp[m]):.3f} · {base:+.0f} | " + " | ".join(f"{pf(v[m]):.3f} · {(15 * u[m] * v[m]).sum() - base:+.0f}" for v in yr.values()) + " |")
    x = R.nsmallest(30, 'r_prod').index
    print("\nthe 30 worst production trades: production mean {:+.1f} % → ".format(100 * rp[x].mean()) +
          ", ".join(f"C{C} K{K} {100 * v[x].mean():+.1f} %" for (C, K), v in yr.items()))


report() if args.report else run()
