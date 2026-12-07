"""GF-100 — the research pool under the LIVE FILL MODEL with SYNTHETIC NOISE on the indication (user 2026-12-07: "we could
potentially try adding synthetic noise to the cross price to make the fill sims more realistic, but we should try doing it
on the recorded live indications first" — GF-99 did those).

The pool (GF-93 v4b, the production model's rows: Nasdaq, rvol < 0.02, stocks on the day, the stocks-only breadth flag)
enters at the cross because its indication IS the cross. Here each row's 09:29:55 indication is DRAWN: ind = cross / (1 +
over), `over` from GF-99's 616 live lines (the cross vs the indication, %), by the cross's depth (−3…−7 %: 529 draws; deeper:
87). Then everything the Oms does on the indication: model B's mean on gap(ind), weak, dp = ind / pre − 1 → the gate (0.5 %);
the limit = ind × 1.005 to the tick; the cross ≤ the limit → filled at the cross (the pool's y); else the first lit print after
the cross strictly below the limit within W of 09:30:00 fills AT THE LIMIT (y from the limit: GF-87's target rule, the lit
shares above the target counted from the late entry); else missed. K draws a row; the books averaged over the draws.
Equal-weighted trades, no daily cap (the cap's effect is GF-94's).
The tape pass: data/bulk/trades, each candidate's lit prints 09:30:00 .. 09:30:12 (cache data/equity/gapfader/v4fill/tape10/).
    cd research && python3 -u scripts/equity/gapfader_v4_noise.py > logs/gapfader_v4_noise.log 2>&1; echo exit $?
"""
import json, math, os, time, zoneinfo
from multiprocessing import Pool
import numpy as np, pandas as pd, duckdb

T0 = time.time()
def log(*a): print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)
NY = zoneinfo.ZoneInfo("America/New_York")
OUT, TRADES = "data/equity/gapfader/v4fill", "data/bulk/trades"
EXCL_FILL = "[2, 7, 10, 13, 20, 21, 22, 29, 32, 52, 53, 8, 15, 19]::UTINYINT[]"
M = json.load(open(os.environ.get("GF_MODEL", "models/gapfader/gf_v4_coefficients.json")))
WIDTH, GATE, K, PRE_GATE = 0.005, 0.5, 50, 0.25
WINDOWS = [3, 10]


def ns_at(d, sec):
    y, m, dd = map(int, d.split("-"))
    return int(pd.Timestamp(year=y, month=m, day=dd, tz=NY).value) + int(sec * 1_000_000_000)


def score(gap, weak, diff):
    x = np.stack([np.ones_like(gap),
                  (np.clip(np.log(np.maximum(-gap, 0.005)), M["li"]["lo"], M["li"]["hi"]) - M["li"]["mean"]) / M["li"]["sd"],
                  weak.astype(float),
                  (np.clip(np.maximum(np.log1p(diff), 0), M["dp"]["lo"], M["dp"]["hi"]) - M["dp"]["mean"]) / M["dp"]["sd"]], axis=-1)
    p = 1 / (1 + np.exp(-(x @ np.array(M["beta_p"])))); w = np.exp(x @ np.array(M["beta_W"])); l = np.exp(x @ np.array(M["beta_L"]))
    return p * w - (1 - p) * l


def on_grid_buy(px):
    tick = np.where(px >= 1.0, 0.01, 0.0001)
    return np.round(np.floor(px / tick + 1e-9) * tick, 4)


def pool():
    P = pd.read_parquet(os.environ.get("GF_POOL", "data/equity/gapfader/v4b/pool.parquet"))
    P = P[(P.listing == "XNAS") & (P.rvol < 0.02) & np.isfinite(P.y) & P.gap_pre.notna()].copy()
    ty = duckdb.sql("SELECT ticker, from_date, to_date FROM 'data/v2/ticker_types.parquet' WHERE is_stock").df()
    c = duckdb.connect(); c.register("P0", P[["ticker", "date"]].drop_duplicates()); c.register("ty", ty)
    ok = c.execute("""SELECT P0.ticker, P0.date FROM P0 WHERE EXISTS (SELECT 1 FROM ty WHERE ty.ticker = P0.ticker
                      AND CAST(P0.date AS DATE) BETWEEN ty.from_date AND coalesce(ty.to_date, DATE '2100-01-01'))""").df()
    P = P.merge(ok, on=["ticker", "date"]).merge(pd.read_parquet(M["gauge"])[["date", "share_pre_late"]], on="date")
    P["weak"] = P.share_pre_late >= 50
    P["m_cross"] = score(P.gap_cross.values, P.weak.values, P["diff"].values)
    return P.reset_index(drop=True)


def tape_day(job):
    d, g = job
    path = os.path.join(OUT, "tape10", f"{d}.parquet")
    if os.path.exists(path): return d
    src = os.path.join(TRADES, d + ".parquet")
    if not os.path.exists(src): return d
    con = duckdb.connect(); con.execute("SET memory_limit='1500MB'"); con.execute("SET threads=2")
    lst = ", ".join(f"'{s}'" for s in sorted(g.ticker.unique()))
    con.execute(f"""COPY (SELECT ticker, sip_timestamp ts, price, size FROM read_parquet('{src}')
        WHERE ticker IN ({lst}) AND sip_timestamp >= {ns_at(d, 34200)} AND sip_timestamp < {ns_at(d, 34212)}
          AND exchange <> 4 AND size > 0 AND NOT list_has_any(coalesce(conditions, []::UTINYINT[]), {EXCL_FILL})
        ORDER BY ticker, ts) TO '{path}.tmp' (FORMAT parquet)""")
    con.close(); os.replace(path + ".tmp", path)
    return d


def late_fills(P, T):
    """per row: the prints after the cross to 09:30:12 (ts, price, size) — for the late fill and the target shares before it"""
    out = {}
    for (d, t), q in T.groupby(["date", "ticker"], sort=False):
        out[(d, t)] = (q.ts.values, q.price.values, q["size"].values)
    return out


if __name__ == "__main__":
    os.makedirs(os.path.join(OUT, "tape10"), exist_ok=True)
    P = pool()
    log(f"pool (Nasdaq, rvol < 0.02, stocks): {len(P):,}; at the cross ≥ {GATE} %: {(P.m_cross >= GATE).sum():,}")
    C = P[P.m_cross >= PRE_GATE].reset_index(drop=True)
    log(f"candidates (the mean at the cross ≥ {PRE_GATE} %): {len(C):,} on {C.date.nunique():,} days")
    jobs = [(d, g) for d, g in C.groupby("date")]
    with Pool(4) as pl:
        for i, _ in enumerate(pl.imap_unordered(tape_day, jobs), 1):
            if i % 200 == 0 or i == len(jobs): log(f"  tape {i:,}/{len(jobs):,}")
    T = pd.concat([pd.read_parquet(os.path.join(OUT, "tape10", f"{d}.parquet")).assign(date=d) for d, _ in jobs
                   if os.path.exists(os.path.join(OUT, "tape10", f"{d}.parquet"))], ignore_index=True)
    L = late_fills(C, T)
    log(f"tape rows {len(T):,}")

    # the noise: GF-99's live lines, by depth
    S = pd.read_parquet(os.path.join(OUT, "sim.parquet"))
    S = S[S.live]
    shallow, deep = S.over.values[S.gap_ind > -0.07] / 100, S.over.values[S.gap_ind <= -0.07] / 100
    log(f"noise draws: −3…−7 % {len(shallow)} (p50 {np.median(shallow):+.4f}, p90 {np.quantile(shallow, 0.9):+.4f}),"
        f" deeper {len(deep)} (p50 {np.median(deep):+.4f}, p90 {np.quantile(deep, 0.9):+.4f})")
    rng = np.random.default_rng(20261207)
    n = len(C)
    isdeep = (C.gap_cross <= -0.07).values
    over = np.where(isdeep[:, None], rng.choice(deep, (n, K)), rng.choice(shallow, (n, K)))
    cross = C.cross_px.values[:, None]
    ind = cross / (1 + over)
    pc, pre = C.pc_total.values[:, None], C.pre.values[:, None]
    m = score(ind / pc - 1, np.repeat(C.weak.values[:, None], K, 1), ind / pre - 1)
    gated = (m >= GATE) & (ind / pc - 1 <= -0.03)
    lim = on_grid_buy(ind * (1 + WIDTH))
    at_cross = cross <= lim + 1e-9
    t0 = np.array([ns_at(d, 34200) for d in C.date])
    t0101 = t0 + 1_000_000_000
    cost = lambda e: 100 * 0.004 / e
    Y = {}
    for W in WINDOWS:
        y = np.full((n, K), np.nan)
        y[at_cross] = np.broadcast_to(C.y.values[:, None], (n, K))[at_cross]
        for i in range(n):
            r = C.iloc[i]
            ts, px, sz = L.get((r.date, r.ticker), (np.array([], dtype=np.int64), np.array([]), np.array([])))
            for k in np.nonzero(~at_cross[i])[0]:
                l = lim[i, k]
                j = np.nonzero((ts > r.cross_ts) & (ts <= t0[i] + W * 1_000_000_000) & (px < l - 1e-9))[0]
                if len(j) == 0: continue
                te = ts[j[0]]
                before = sz[(ts >= t0101[i]) & (ts < te) & (px > r.tgt)].sum()      # target shares before the late entry
                hit = (r.lit_above - before) >= math.ceil(1500.0 / l)
                y[i, k] = (100 * (r.tgt / l - 1) if hit else 100 * (r.x5k / l - 1)) - cost(l)
        Y[W] = y

    def book(yk, gk):
        """per draw: trades, net, PF; then the mean over the draws (and the draws' p5 / p95 of the net)"""
        rows = []
        for k in range(K):
            v = yk[:, k][gk[:, k] & np.isfinite(yk[:, k])]
            g, l = v[v > 0].sum(), -v[v < 0].sum()
            rows.append((len(v), v.sum(), g / l if l > 0 else np.inf))
        a = np.array(rows)
        return dict(trades=a[:, 0].mean(), net=a[:, 1].mean(), net_p5=np.quantile(a[:, 1], 0.05), net_p95=np.quantile(a[:, 1], 0.95), pf=a[:, 2].mean())

    era = np.select([C.date < "2024-01-01", C.date >= "2024-01-01"], ["2016–23", "2024–26"])
    res = []
    for lab, sel in [("all", np.ones(n, bool)), ("2016–23", era == "2016–23"), ("2024–26", era == "2024–26")]:
        base = C.y.values[sel & (C.m_cross.values >= GATE)]
        res.append(dict(era=lab, book="research: the gate at the cross, filled at the cross", trades=len(base), net=base.sum(),
                        net_p5=np.nan, net_p95=np.nan, pf=base[base > 0].sum() / -base[base < 0].sum()))
        yc = np.broadcast_to(C.y.values[:, None], (n, K))
        res.append(dict(era=lab, book="the gate on the noisy indication, every one filled at the cross", **book(yc[sel], gated[sel])))
        for W in WINDOWS:
            res.append(dict(era=lab, book=f"…the live fill model, late fills within {W} s", **book(Y[W][sel], gated[sel])))
    R = pd.DataFrame(res)
    print("\n## GF-100 — the pool under the live fill model (K = %d draws a row)\n" % K)
    print(R.to_markdown(index=False, floatfmt=".2f"))
    lo = C.m_cross.values < PRE_GATE + 0.05
    print(f"\n(the pre-cut's margin: gated draws of rows at the cross {PRE_GATE}…{PRE_GATE + 0.05} %: {gated[lo].sum() / gated.sum():.2%} of all gated)")
    g = gated & ~at_cross
    print(f"\nof the gated draws: the cross above the limit {g.sum() / gated.sum():.1%};"
          f" late-filled within 3 s {(g & np.isfinite(Y[3])).sum() / gated.sum():.1%}, within 10 s {(g & np.isfinite(Y[10])).sum() / gated.sum():.1%}")
    mis = g & ~np.isfinite(Y[10])
    yc = np.broadcast_to(C.y.values[:, None], (n, K))
    print(f"the gated draws missed (10 s): their y at the cross mean {yc[mis].mean():+.2f} % (all gated draws {yc[gated].mean():+.2f} %);"
          f" late fills (10 s): mean {Y[10][g & np.isfinite(Y[10])].mean():+.2f} %, the same at the cross {yc[g & np.isfinite(Y[10])].mean():+.2f} %")
    by = pd.DataFrame({"year": C.date.str[:4].values})
    rows = []
    for yr in sorted(by.year.unique()):
        s = (by.year == yr).values
        b0 = C.y.values[s & (C.m_cross.values >= GATE)]
        b = book(Y[3][s], gated[s])
        rows.append(dict(year=yr, research_n=len(b0), research_net=b0.sum(), live_n=b["trades"], live_net=b["net"], live_pf=b["pf"]))
    print("\n### by year (late fills within 3 s)\n")
    print(pd.DataFrame(rows).to_markdown(index=False, floatfmt=".1f"))
    # the limit's WIDTH (the gate unchanged; late fills within 3 s)
    rows = []
    for wd in [0.0025, 0.005, 0.0075, 0.01, 0.015]:
        limw = on_grid_buy(ind * (1 + wd)); atw = cross <= limw + 1e-9
        y = np.full((n, K), np.nan); y[atw] = np.broadcast_to(C.y.values[:, None], (n, K))[atw]
        for i in np.nonzero((~atw & gated).any(1))[0]:
            r = C.iloc[i]
            ts, px, sz = L.get((r.date, r.ticker), (np.array([], dtype=np.int64), np.array([]), np.array([])))
            for k in np.nonzero(~atw[i] & gated[i])[0]:
                l = limw[i, k]
                j = np.nonzero((ts > r.cross_ts) & (ts <= t0[i] + 3_000_000_000) & (px < l - 1e-9))[0]
                if len(j) == 0: continue
                before = sz[(ts >= t0101[i]) & (ts < ts[j[0]]) & (px > r.tgt)].sum()
                hit = (r.lit_above - before) >= math.ceil(1500.0 / l)
                y[i, k] = (100 * (r.tgt / l - 1) if hit else 100 * (r.x5k / l - 1)) - cost(l)
        for lab, sel in [("all", np.ones(n, bool)), ("2024–26", era == "2024–26")]:
            rows.append(dict(width=f"+{100 * wd:.2f} %", era=lab, above_limit=(gated & ~atw)[sel].sum() / gated[sel].sum(), **book(y[sel], gated[sel])))
    print("\n### the limit's width (the gate on the noisy indication; late fills within 3 s)\n")
    print(pd.DataFrame(rows).to_markdown(index=False, floatfmt=".3f"))
    log("done")
