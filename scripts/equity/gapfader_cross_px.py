"""GapFader GF-86 — the research `open` is NOT the opening cross (2026-12-06; found checking IBKR's indicative price against
the Nasdaq cross print: the setups QLYS 11-10 / EQPT 11-10 / HUT 11-25 had research opens +1.96 / +2.74 / +1.13 % above the
indication, but the CROSS was +0.19 / +0.75 / +0.34 %).

The candidates' `open` (ext/candidates.parquet) is Massive's DAILY-BAR open (data/v2/daily_prices), which is not always the
listing market's official open. On the 22 NOII days: equal to the Nasdaq cross for 82 % of the ≥ $10M stocks, but only 60 %
of the ≥ $10M gap-downs (|diff| p90 0.65 %). The book uses `open` for the FILL (filled iff open ≤ the limit) and the ENTRY.

THE CROSS here: the listing market's official-open print, condition 16 ("market center official open") on the listing exchange
(Massive ids: NYSE 10, NYSE American 1, Nasdaq 12), from the trades tape (data/bulk/trades/<date>.parquet). Cached to
ext/cross.parquet. Then the book re-scored with the cross: the fill decision and the entry price (the target / exit unchanged:
y_cross ≈ y + 100 × (open / cross − 1), the target's half-gap shift ignored — an approximation, stated as such).
    cd research && python3 -u scripts/equity/gapfader_cross_px.py > data/equity/gapfader/cross_px.md 2> logs/gapfader_cross_px.log; echo exit $?
"""
import os, sys, time
from multiprocessing import Pool
import numpy as np, pandas as pd, duckdb

T0 = time.time()
def log(*a): print(f"[{time.time() - T0:7.1f}s]", *a, file=sys.stderr, flush=True)
CACHE = "data/equity/gapfader/ext/cross.parquet"
EXCH = {"XNYS": 10, "XASE": 1, "XNAS": 12}


def day(job):
    d, g = job
    p = f"data/bulk/trades/{d}.parquet"
    if not os.path.exists(p): return pd.DataFrame()
    con = duckdb.connect(); con.execute("SET memory_limit='1500MB'"); con.execute("SET threads=2")
    g = g.assign(exch=g.listing.map(EXCH))
    con.register("g", g)
    R = con.execute(f"""SELECT g.ticker, '{d}' AS date, arg_min(t.price, t.sip_timestamp) AS cross_px,
                               arg_min(t.size, t.sip_timestamp) AS cross_sh, min(t.sip_timestamp) AS cross_ts
        FROM read_parquet('{p}') t JOIN g ON t.ticker = g.ticker AND t.exchange = g.exch
        WHERE t.ticker IN (SELECT ticker FROM g) AND list_contains(t.conditions, 16::UTINYINT)
        GROUP BY g.ticker""").df()
    return R


def pf(x):
    x = np.asarray(x, float); x = x[~np.isnan(x)]; l = -x[x < 0].sum(); return x[x > 0].sum() / l if l else np.inf


def md(df):
    cols = list(df.columns); o = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        o.append("| " + " | ".join(f"{v:,.2f}" if isinstance(v, float) else str(v) for v in r) + " |")
    return "\n".join(o)


if __name__ == "__main__":
    P = pd.read_parquet("data/equity/gapfader/ext/candidates.parquet")
    if not os.path.exists(CACHE):
        jobs = [(d, g[["ticker", "listing"]].reset_index(drop=True)) for d, g in P.groupby("date")]
        out = []
        with Pool(4) as pl:
            for i, R in enumerate(pl.imap_unordered(day, jobs), 1):
                out.append(R)
                if i % 250 == 0 or i == len(jobs): log(f"  days {i:,}/{len(jobs):,}")
        C = pd.concat(out, ignore_index=True); C.to_parquet(CACHE + ".tmp"); os.replace(CACHE + ".tmp", CACHE)
    C = pd.read_parquet(CACHE)
    P = P.merge(C, on=["ticker", "date"], how="left")
    P["pre"] = P.pc_total * (1 + P.gap_pre)
    P["d_open"] = 100 * (P.open / P.cross_px - 1)
    print("# GF-86 — the research `open` (Massive's daily bar) vs the listing market's official open (the cross print)\n")
    print(f"pool rows {len(P):,}; with a cross print {P.cross_px.notna().sum():,} ({P.cross_px.notna().mean():.1%})\n")
    rows = []
    for lab, m in [("every pool row", P.cross_px.notna()),
                   ("v4: Nasdaq, dv60_med ≥ $10M, rvol < 0.02, gap ≤ −7 %",
                    P.cross_px.notna() & (P.listing == "XNAS") & (P.dv60_med >= 1e7) & (P.rvol < 0.02) & (P.gap_pre <= -0.07))]:
        for lst in ["XNAS", "XNYS", "XASE"]:
            Z = P[m & (P.listing == lst)]
            if len(Z) == 0: continue
            e = Z.d_open
            rows.append({"sample": lab, "listing": lst, "n": len(Z), "open = cross": f"{(e.abs() < 0.005).mean():.0%}",
                         "mean %": e.mean(), "|diff| p75": e.abs().quantile(.75), "|diff| p90": e.abs().quantile(.9),
                         "open above": f"{(e > 0.005).mean():.0%}", "open below": f"{(e < -0.005).mean():.0%}"})
    print(md(pd.DataFrame(rows)), "\n")
    # by year (v4 sample)
    V = P[P.cross_px.notna() & (P.listing == "XNAS") & (P.dv60_med >= 1e7) & (P.rvol < 0.02) & (P.gap_pre <= -0.07)].copy()
    V["year"] = V.date.str[:4]
    print("v4 sample by year: open = cross\n")
    print(md(V.groupby("year").d_open.agg(n="size", eq=lambda e: (e.abs() < 0.005).mean(), mean="mean",
                                          p90=lambda e: e.abs().quantile(.9)).reset_index()), "\n")
    # the book re-scored: the fill and the entry
    G = pd.read_parquet("data/equity/gapfader/universe60/gauges.parquet")[["date", "median"]]
    V = V.merge(G, on="date", how="left")
    V["units"] = -V.gap_pre / 0.05
    V["y_cross"] = V.y + 100 * (V.open / V.cross_px - 1)
    V["era"] = np.select([V.date < "2024-01-01", V.date <= "2026-09-04", V.date >= "2026-10-26"], ["2016–23", "2024–26", "live"], "between")
    rows = []
    for lname, L in [("LOO at −4 %", V.pc_total * 0.96), ("limit at the pre-open price", V.pre)]:
        for gname, gm in [("no gate", V.date.notna()), ("share (0%) ≥ 50%", V["median"] <= 0)]:
            fo = (V.open <= L + 1e-9) & gm; fc = (V.cross_px <= L + 1e-9) & gm
            for era in ["all", "2016–23", "2024–26", "live"]:
                e = V.date.notna() if era == "all" else (V.era == era)
                yo = (V.units * V.y)[fo & e & V.y.notna()]
                yc = (V.units * V.y_cross)[fc & e & V.y_cross.notna()]
                rows.append({"limit": lname, "gate": gname, "era": era,
                             "fills: daily open": int((fo & e).sum()), "fills: cross": int((fc & e).sum()),
                             "fills only by open": int((fo & ~fc & e).sum()), "only by cross": int((fc & ~fo & e).sum()),
                             "net (open)": yo.sum(), "net (cross)": yc.sum(), "PF (open)": pf(yo), "PF (cross)": pf(yc),
                             "trade % (open)": (V.y[fo & e]).mean(), "trade % (cross)": (V.y_cross[fc & e]).mean()})
    print("## the v4 book with the fill and the entry at the daily open vs at the cross (units = depth / 5 %)\n")
    print("⚠ y_cross keeps the target and the exit of y (scored from the daily open); only the entry and the fill move.\n")
    print(md(pd.DataFrame(rows)))
    log("done")
