r"""GF-104 — v4 as an LOO decided at 09:29:25 (user 2026-12-07: "I guess we have to go back to LOO orders. In lieu of having
NOII data we could inject synthetic noise with negative drift to the cross price and do several runs to see how the noise
affects the results"). Why: Nasdaq treats a market-hours DAY order entered at 09:29:30 or later as IMBALANCE-ONLY in the
cross, and a system-hours one trades in extended hours until its cross (GF-103b/c); an LOO (accepted to 09:29:30, measured
through Lightspeed) crosses in full and cannot trade before it — v1's 131 live LOO buys all filled at the cross print.

The 09:29:25 indication: ind = cross / (1 + over25), over25 drawn from the 616 live lines' cross vs their last IBKR auction
price at or before 09:29:25 (median +0.33 %: the indication DRIFTS UP into the cross), by depth (−3…−7 % / deeper). The
SENSITIVITY grid rescales it: over = drift × median + spread × (draw − median), drift ∈ {0, 1, 1.5, 2}, spread ∈ {1, 1.5}.
Model B's gate on the drawn indication (⚠ the pre-open VWAP and the weak flag keep their 09:29:30 / 09:29:55 values — the
decision would have to use the 09:28:25..09:29:25 window and a 09:29:25 breadth). The LOO at ind × (1 + width) to the tick
fills AT THE CROSS when the cross ≤ the limit (the pool's y), else nothing. 50 draws a row, the books averaged.
The DAY limit at 09:29:55 for comparison: GF-103d.
    cd research && python3 -u scripts/equity/gapfader_v4_loo.py > logs/gapfader_v4_loo.log 2>&1; echo exit $?
"""
import json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, "scripts/equity")
import gapfader_v4_noise as N

OUT = "data/equity/gapfader/v4fill"
K, PRE_GATE = 50, 0.10
WIDTHS = [0.005, 0.01, 0.015, 0.02]


def over25():
    """the 616 live lines: (the cross vs the 09:29:25 indication, the indicated gap at 09:29:55)"""
    S = pd.read_parquet(os.path.join(OUT, "sim.parquet")); S = S[S.live]
    rows = []
    for d, g in S.groupby("date"):
        cut = N.ns_at(d, 9 * 3600 + 29 * 60 + 25) // 1000
        last, subs, logged = {}, {}, False
        for line in open(f"data/equity/gapfader/ibkr_live/{d}.ndjson"):
            if '"subscribed"' in line:
                r = json.loads(line); logged = True
                if r["t_us"] <= cut: subs[r["sym"]] = r["subscribed"]
                continue
            if '"field":35' not in line: continue
            r = json.loads(line)
            if r["t_us"] <= cut and r.get("value") and r["value"] > 0: last[r["sym"]] = r["value"]
        for r in g.itertuples():
            if r.ticker in last and (not logged or subs.get(r.ticker, False)):
                rows.append((r.cross / last[r.ticker] - 1, r.gap_ind))
    return np.array(rows)


def pf(v):
    v = v[np.isfinite(v) & (v != 0)]; g, l = v[v > 0].sum(), -v[v < 0].sum(); return g / l if l > 0 else np.inf


if __name__ == "__main__":
    O = over25()
    sh, dp = O[O[:, 1] > -0.07, 0], O[O[:, 1] <= -0.07, 0]
    print(f"the 09:29:25 draws: −3…−7 % {len(sh)} (p50 {100 * np.median(sh):+.2f} %, p90 {100 * np.quantile(sh, 0.9):+.2f} %),"
          f" deeper {len(dp)} (p50 {100 * np.median(dp):+.2f} %, p90 {100 * np.quantile(dp, 0.9):+.2f} %)\n")
    P = N.pool(); C = P[P.m_cross >= PRE_GATE].reset_index(drop=True)
    n = len(C); deep = (C.gap_cross <= -0.07).values
    rng = np.random.default_rng(20261207)
    base = np.where(deep[:, None], rng.choice(dp, (n, K)), rng.choice(sh, (n, K)))
    med = np.where(deep[:, None], np.median(dp), np.median(sh))
    y = C.y.values[:, None]; cross = C.cross_px.values[:, None]
    era24 = (C.date >= "2024").values
    ref = C[C.m_cross >= N.GATE]
    print(f"research (the gate at the cross, all at the cross): {len(ref)} trades, net {ref.y.sum():+.0f} %, PF {pf(ref.y.values):.2f};"
          f" 2024–26 {ref.y[ref.date >= '2024'].sum():+.0f} %, PF {pf(ref.y[ref.date >= '2024'].values):.2f}\n")
    rows = []
    for drift in (0.0, 1.0, 1.5, 2.0):
        for spread in (1.0, 1.5):
            over = drift * med + spread * (base - med)
            ind = cross / (1 + over)
            m = N.score(ind / C.pc_total.values[:, None] - 1, np.repeat(C.weak.values[:, None], K, 1), ind / C.pre.values[:, None] - 1)
            gated = (m >= N.GATE) & (ind / C.pc_total.values[:, None] - 1 <= -0.03)
            margin = gated[C.m_cross.values < PRE_GATE + 0.05].sum() / max(gated.sum(), 1)
            for w in WIDTHS:
                lim = N.on_grid_buy(ind * (1 + w))
                fill = gated & (cross <= lim + 1e-9)
                Y = np.where(fill, y, 0.0)
                def book(sel):
                    nets = Y[sel].sum(0); pfs = [pf(Y[sel][:, k][fill[sel][:, k]]) for k in range(K)]
                    return nets.mean(), np.quantile(nets, 0.05), np.quantile(nets, 0.95), np.mean(pfs)
                a, a5, a95, apf = book(np.ones(n, bool)); b, b5, b95, bpf = book(era24)
                rows.append(dict(drift=f"×{drift:g}", spread=f"×{spread:g}", width=f"+{100 * w:g} %",
                                 gated=gated.sum() / K, filled=fill.sum() / K, miss=1 - fill.sum() / max(gated.sum(), 1),
                                 net=a, net_p5=a5, net_p95=a95, pf=apf, net_2426=b, pf_2426=bpf, margin=margin))
    R = pd.DataFrame(rows)
    print("## GF-104 — the LOO at 09:29:25 under the drawn indication (50 draws; net = the mean book, p5/p95 over the draws)\n")
    print(R.to_markdown(index=False, floatfmt=".2f"))
