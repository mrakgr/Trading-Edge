"""GapFader GF-83 — DAY GATES from the whole universe's pre-open gap distribution (user 2026-12-05: "use the universe means and
medians as thresholds. We could also look at the 5th percentile ... the standard deviation of the universe on any given day
... We start with a gap buying system and then we find the right gate to put on top of it").

THE UNIVERSE each day: stocks ≥ $1 with dv60_med ≥ $10M (the candidates' measure; daily_adjusted, every listing).
Each one's PRE-OPEN gap: the VWAP of its 1s bars 09:28:25 .. 09:29:25, else its last premarket 1s vwap (04:00 → 09:29:25),
against the previous close in today's terms with the dividend going ex today (close(D−1)·n(D−1)/n(D) + cum_div step) — the
candidates' own definition (GF-72). No premarket trade = no gap (counted). Cached per day: <out>/days/<date>.parquet.
THE GAUGES per day: mean, median, p5, p10, sd of the gaps; share ≤ −5 % (the same universe above and below the line).
THE SYSTEM (GF-81): Nasdaq + NYSE American, dv60_med ≥ $10M, premarket rvol < 0.02, the pre-open gap ≤ −7 %, LOO −4 %,
realistic outcome; units = depth / 5 %. A GATE opens on a gauge's most extreme X % of days (low mean / median / p5 / p10;
high sd; high share), the cut points from 2016–23 only. Metrics: trades, net (unit-%), PF, profitable days / months.
    cd research && python3 -u scripts/equity/gapfader_universe_gauges.py > data/equity/gapfader/universe_gauges.md 2> logs/gapfader_universe_gauges.log; echo exit $?
"""
import os, sys, time
from multiprocessing import Pool
import numpy as np, pandas as pd, duckdb

OUT = "data/equity/gapfader/universe60"
T0 = time.time()
def log(*a): print(f"[{time.time() - T0:7.1f}s]", *a, file=sys.stderr, flush=True)


def universe():
    """the universe on the CANDIDATES' depth measure (user 2026-12-05: "Weren't we using the 60d median for volume?"):
    dv60_med = the median of volume × close over the 60 prior sessions of the ticker's episode (a > 45-day gap starts one),
    pandas rolling (DuckDB's window quantile ignores memory_limit: the 2026-10-29 OOM); close(D−1) ≥ $1."""
    con = duckdb.connect(); con.execute("SET memory_limit='4GB'")
    D = con.execute("""SELECT ticker, date, close, n, cum_div, volume FROM 'data/v2/daily_adjusted.parquet'
                       WHERE date >= DATE '2016-01-01' ORDER BY ticker, date""").df()
    D["date"] = pd.to_datetime(D.date)
    g0 = D.groupby("ticker")
    D["episode"] = g0.date.diff().dt.days.gt(45).groupby(D.ticker).cumsum()
    D["dvx"] = D.volume * D.close
    D["dv60_med"] = D.groupby(["ticker", "episode"]).dvx.transform(lambda s: s.shift(1).rolling(60, min_periods=1).median())
    pc_raw = g0.close.shift(1)
    D["pc_total"] = pc_raw * g0.n.shift(1) / D.n + ((g0.cum_div.shift(1) - D.cum_div) / D.n).fillna(0)
    D = D[(D.dv60_med >= 1e7) & (pc_raw >= 1) & (D.date >= "2016-08-01")]
    D["date"] = D.date.dt.strftime("%Y-%m-%d")
    return D[["ticker", "date", "pc_total"]].reset_index(drop=True)


def day(job):
    d, g = job
    path = os.path.join(OUT, "days", f"{d}.parquet")
    if os.path.exists(path): return d, -1
    p = f"data/intraday_1s_slim/{d}.parquet"
    if not os.path.exists(p): return d, 0
    con = duckdb.connect(); con.execute("SET memory_limit='1500MB'"); con.execute("SET threads=2")
    con.register("g", g)
    X = con.execute(f"""SELECT g.ticker, g.pc_total,
            sum(s.vwap * s.volume) FILTER (s.bucket >= 34105 AND s.bucket < 34165)
              / nullif(sum(s.volume) FILTER (s.bucket >= 34105 AND s.bucket < 34165), 0) AS px_1m,
            arg_max(s.vwap::DOUBLE, s.bucket) FILTER (s.bucket >= 14400 AND s.bucket < 34165) AS px_last
        FROM g LEFT JOIN read_parquet('{p}') s ON s.ticker = g.ticker AND s.bucket >= 14400 AND s.bucket < 34165 AND s.volume > 0
        GROUP BY g.ticker, g.pc_total""").df()
    X["gap"] = X.px_1m.fillna(X.px_last) / X.pc_total - 1
    X["date"] = d
    X[["ticker", "date", "gap"]].to_parquet(path + ".tmp"); os.replace(path + ".tmp", path)
    return d, len(X)


def pf(x):
    x = np.asarray(x, float); l = -x[x < 0].sum(); return x[x > 0].sum() / l if l else np.inf


def md(df):
    cols = list(df.columns); o = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        o.append("| " + " | ".join(f"{v:,.3f}" if isinstance(v, float) else str(v) for v in r) + " |")
    return "\n".join(o)


if __name__ == "__main__":
    os.makedirs(os.path.join(OUT, "days"), exist_ok=True)
    U = universe(); log(f"universe rows {len(U):,}, {U.date.nunique():,} days")
    jobs = [(d, g[["ticker", "pc_total"]].reset_index(drop=True)) for d, g in U.groupby("date")]
    with Pool(4) as pl:
        for i, (d, n) in enumerate(pl.imap_unordered(day, jobs), 1):
            if i % 400 == 0 or i == len(jobs): log(f"  days {i:,}/{len(jobs):,}")
    G = pd.concat([pd.read_parquet(os.path.join(OUT, "days", f"{d}.parquet")) for d, _ in jobs
                   if os.path.exists(os.path.join(OUT, "days", f"{d}.parquet"))], ignore_index=True)
    G = G[G.gap.between(-0.6, 1.0)]                       # a split mis-scaled for the day, or a bad print: out
    S = G.groupby("date").gap.agg(n="size", mean="mean", median="median", sd="std",
                                  p5=lambda x: x.quantile(0.05), p10=lambda x: x.quantile(0.10),
                                  share5=lambda x: 100 * (x <= -0.05).mean()).reset_index()
    S.to_parquet(os.path.join(OUT, "gauges.parquet"))
    log(f"gauges for {len(S):,} days")
    print("# GF-83 — day gates from the universe's pre-open gap distribution\n")
    print("Per-day gauges (2016 … 12-04), quantiles over days:\n")
    print(md(S[["n", "mean", "median", "p5", "p10", "sd", "share5"]].quantile([.05, .25, .5, .75, .95]).reset_index()), "\n")
    # ---- the system
    P = pd.read_parquet("data/equity/gapfader/ext/candidates.parquet")
    P = P[P.listing.isin(["XNAS", "XASE"]) & (P.rvol < 0.02) & (P.dv60_med >= 1e7) & P.filled & (P.gap_pre <= -0.07)].copy()
    P["pl"] = (-P.gap_pre / 0.05) * P.y
    P = P.merge(S, on="date", how="inner")
    P["era"] = np.select([P.date < "2024-01-01", P.date <= "2026-09-04", P.date >= "2026-10-26"], ["2016–23", "2024–26", "live"], "between")
    P["month"] = P.date.str[:7]
    fitdays = S[S.date < "2024-01-01"]
    GAUGES = {"mean (low)": ("mean", -1), "median (low)": ("median", -1), "p5 (low)": ("p5", -1), "p10 (low)": ("p10", -1),
              "sd (high)": ("sd", 1), "share ≤ −5 % (high)": ("share5", 1)}
    rows = []
    for X in (100, 50, 25, 10, 5):
        for gname, (col, sgn) in GAUGES.items():
            if X == 100 and gname != "mean (low)": continue
            cut = np.quantile(fitdays[col], (1 - X / 100) if sgn > 0 else X / 100)
            m = (P[col] >= cut) if sgn > 0 else (P[col] <= cut)
            if X == 100: m = P[col].notna()
            r = {"gate": "none" if X == 100 else f"{gname}, worst {X} % of days", "cut": float(cut) if X < 100 else np.nan}
            for era in ["all", "2016–23", "2024–26", "live"]:
                Z = P[m] if era == "all" else P[m & (P.era == era)]
                dd, mm = Z.groupby("date").pl.sum(), Z.groupby("month").pl.sum()
                r[f"{era} net"] = Z.pl.sum(); r[f"{era} PF"] = pf(Z.pl)
                if era in ("all", "2024–26"): r[f"{era} days+ / months+"] = f"{(dd > 0).mean():.0%} / {(mm > 0).mean():.0%} of {len(mm)}"
            rows.append(r)
    print("## the gates on the system (gap ≤ −7 %, units = depth / 5 %)\n"); print(md(pd.DataFrame(rows)), "\n")
    print("Correlation of the gauges across days:\n"); print(md(S[["mean", "median", "p5", "p10", "sd", "share5"]].corr().round(2).reset_index()))
    log("done")
