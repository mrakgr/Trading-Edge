"""GapFader GF-76 — the market-gap system on a POINT-IN-TIME universe: + NYSE, + delisted names, rvol and depth variants
(user 2026-12-05: "is the premarket rvol gate still enabled? ... would we be better including the 2-10m universe or maybe
5-10m? ... we might want to consider adding NYSE stocks ... I am leaning towards removing the auction imbalance as our
opening indicator and using the pre-open VWAP instead").

⚠ GF-72 … GF-75 joined the listing from listing_2026-10-17.parquet with an INNER join, which dropped every ticker no longer
listed in 2026-10 (54,911 of the census's gap-downs ≤ −4 %): survivorship. Here the listing is the TAPE of the ticker's
own prints that day (bulk trades: tape 1 = A = NYSE, 2 = B = NYSE American / Arca, 3 = C = Nasdaq; the mode over
09:30–09:40), so delisted names stay in, NYSE comes in, and it is point in time.

THE DECISION (per listing): Nasdaq and NYSE American at 09:29:25 (premarket volume to the indicator cutoffs as production:
XNAS 09:29:25, XASE 09:29:50; the proxy = the 1-minute VWAP 09:28:25 .. 09:29:25); NYSE at 09:28:00 (its LOO cutoff: the
volume to 09:28:00, the proxy 09:27:00 .. 09:28:00). Then GF-75: candidates = the pre-open gap ≤ −5 % in the universe
variant, n = the day's count, the deepest 12 a day get a LOO at the −4 % price, filled iff the open is there; the outcome
is GF-73's litvol1s (lit shares above the target ≥ $1,500 / open, from 09:30:01; else the $5k VWAP from 10:00; 0.40c/sh).
    cd research && python3 -u scripts/equity/gapfader_ext.py > data/equity/gapfader/ext.md 2> logs/gapfader_ext.log; echo exit $?
"""
import os, sys, time, zoneinfo
from multiprocessing import Pool
import numpy as np, pandas as pd, duckdb

T0 = time.time()
def log(*a): print(f"[{time.time() - T0:7.1f}s]", *a, file=sys.stderr, flush=True)
OUT, TRADES = "data/equity/gapfader/ext", "data/bulk/trades"
NY = zoneinfo.ZoneInfo("America/New_York")
def ns_at(d, sec):
    y, m, dd = map(int, d.split("-"))
    return int(pd.Timestamp(year=y, month=m, day=dd, tz=NY).value) + sec * 1_000_000_000
EXCL_FILL = "[2, 7, 10, 13, 20, 21, 22, 29, 32, 52, 53, 8, 15, 19]::UTINYINT[]"
LISTING = {1: "XNYS", 2: "XASE", 3: "XNAS"}


def pool():
    a = pd.read_parquet("data/equity/gapfader/census.parquet")
    b = pd.read_parquet("data/equity/gapfader/forward/census.parquet")
    P = pd.concat([a, b[b.date > a.date.max()]], ignore_index=True)
    return P[(P.gap <= -0.02) & (P.open >= 1) & ~P.early_close & P.close.notna()][["ticker", "date", "open", "pc_total", "gap"]].copy()


def depth(P):
    con = duckdb.connect(); con.execute("SET memory_limit='4GB'")
    con.register("tk", pd.DataFrame({"t": sorted(P.ticker.unique())}))
    D = con.execute("""SELECT ticker, date, close, volume, n FROM 'data/v2/daily_adjusted.parquet'
                       WHERE ticker IN (SELECT t FROM tk) AND date >= DATE '2016-01-01' ORDER BY ticker, date""").df()
    D["date"] = pd.to_datetime(D.date)
    D["episode"] = D.groupby("ticker").date.diff().dt.days.gt(45).groupby(D.ticker).cumsum()
    D["dvx"] = D.volume * D.close; D["vn"] = D.volume / D.n
    g = D.groupby(["ticker", "episode"])
    D["dv60_med"] = g.dvx.transform(lambda s: s.shift(1).rolling(60, min_periods=1).median())
    D["vol60_med"] = g.vn.transform(lambda s: s.shift(1).rolling(60, min_periods=1).median()) * D.n
    D["date"] = D.date.dt.strftime("%Y-%m-%d")
    return D[["ticker", "date", "dv60_med", "vol60_med"]]


def listing_day(job):
    """the tape (listing) of each ticker's prints 09:30–09:40 — the mode"""
    d, tickers = job
    path = os.path.join(OUT, "listing", f"{d}.parquet")
    if os.path.exists(path): return d, -1
    src = os.path.join(TRADES, d + ".parquet")
    if not os.path.exists(src): return d, 0
    con = duckdb.connect(); con.execute("SET memory_limit='1500MB'"); con.execute("SET threads=2")
    lst = ", ".join(f"'{s}'" for s in tickers)
    con.execute(f"""COPY (SELECT ticker, mode(tape) AS tape FROM read_parquet('{src}')
        WHERE ticker IN ({lst}) AND sip_timestamp >= {ns_at(d, 34200)} AND sip_timestamp < {ns_at(d, 34800)} GROUP BY ticker)
        TO '{path}.tmp' (FORMAT parquet)""")
    n = con.execute(f"SELECT count(*) FROM read_parquet('{path}.tmp')").fetchone()[0]
    con.close(); os.replace(path + ".tmp", path)
    return d, n


def bars_day(job):
    """premarket volume to the listing's cutoff, the proxy VWAP, tf_50, the $5k VWAP from 10:00, QQQ's proxy"""
    d, g = job
    path = os.path.join(OUT, "bars", f"{d}.parquet")
    if os.path.exists(path): return d, -1
    p = f"data/intraday_1s_slim/{d}.parquet"
    if not os.path.exists(p): return d, 0
    g = g.copy()
    g["cut"] = np.select([g.listing == "XNYS", g.listing == "XASE"], [34080, 34190], 34165)
    g["w0"] = np.where(g.listing == "XNYS", 34020, 34105); g["w1"] = np.where(g.listing == "XNYS", 34080, 34165)
    g["tgt"] = g.open + 0.5 * (g.pc_total - g.open)
    con = duckdb.connect(); con.execute("SET memory_limit='1500MB'"); con.execute("SET threads=2")
    con.register("g", g[["ticker", "cut", "w0", "w1", "tgt"]])
    V = con.execute(f"""SELECT s.ticker,
            coalesce(sum(s.volume) FILTER (s.bucket >= 14400 AND s.bucket < g.cut), 0) AS pmvol,
            sum(s.vwap * s.volume) FILTER (s.bucket >= g.w0 AND s.bucket < g.w1)
              / nullif(sum(s.volume) FILTER (s.bucket >= g.w0 AND s.bucket < g.w1), 0) AS px_1m,
            arg_max(s.vwap::DOUBLE, s.bucket) FILTER (s.bucket >= 14400 AND s.bucket < g.w1) AS px_last,
            min(s.bucket) FILTER (s.bucket >= 34200 AND s.bucket < 36000 AND s.vwap > g.tgt) AS tf_50
        FROM read_parquet('{p}') s JOIN g ON g.ticker = s.ticker WHERE s.volume > 0 GROUP BY s.ticker""").df()
    X = con.execute(f"""SELECT ticker, bucket, vwap::DOUBLE v, volume::DOUBLE q FROM read_parquet('{p}')
        WHERE ticker IN (SELECT ticker FROM g) AND bucket >= 36000 AND bucket < 37800 AND volume > 0 ORDER BY ticker, bucket""").df()
    x5 = {}
    for t, q in X.groupby("ticker", sort=False):
        dv = (q.v * q.q).cumsum().values; j = min(int(np.searchsorted(dv, 5000.0)), len(q) - 1)
        x5[t] = dv[j] / q.q.values[: j + 1].sum()
    V["x5k"] = V.ticker.map(x5); V["date"] = d
    V.to_parquet(path + ".tmp"); os.replace(path + ".tmp", path)
    return d, len(V)


def lit_day(job):
    """lit fillable shares strictly above the target, from 09:30:01 to 10:00"""
    d, g = job
    path = os.path.join(OUT, "lit", f"{d}.parquet")
    if os.path.exists(path): return d, -1
    src = os.path.join(TRADES, d + ".parquet")
    if not os.path.exists(src): return d, 0
    con = duckdb.connect(); con.execute("SET memory_limit='1500MB'"); con.execute("SET threads=2")
    con.register("g", g[["ticker", "tgt"]])
    lst = ", ".join(f"'{s}'" for s in sorted(g.ticker.unique()))     # an IN list DuckDB pushes into the file (a bare join reads it all)
    con.execute(f"""COPY (SELECT t.ticker, sum(t.size) AS lit_above FROM read_parquet('{src}') t JOIN g ON g.ticker = t.ticker
          WHERE t.ticker IN ({lst}) AND t.sip_timestamp >= {ns_at(d, 34201)} AND t.sip_timestamp < {ns_at(d, 36000)} AND t.exchange <> 4
            AND t.size > 0 AND t.price > g.tgt AND NOT list_has_any(coalesce(t.conditions, []::UTINYINT[]), {EXCL_FILL})
          GROUP BY t.ticker) TO '{path}.tmp' (FORMAT parquet)""")
    n = con.execute(f"SELECT count(*) FROM read_parquet('{path}.tmp')").fetchone()[0]
    con.close(); os.replace(path + ".tmp", path)
    return d, n


def pf(r):
    r = np.asarray(r, float); r = r[~np.isnan(r)]; l = -r[r < 0].sum()
    return np.inf if l == 0 else r[r > 0].sum() / l


def md(df):
    cols = list(df.columns); o = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        o.append("| " + " | ".join(f"{v:,.2f}" if isinstance(v, float) else str(v) for v in r) + " |")
    return "\n".join(o)


def stage(fn, jobs, name):
    os.makedirs(os.path.join(OUT, name), exist_ok=True)
    with Pool(4) as pl:
        for i, (d, n) in enumerate(pl.imap_unordered(fn, jobs), 1):
            if i % 400 == 0 or i == len(jobs): log(f"  {name} {i:,}/{len(jobs):,}")
    return pd.concat([pd.read_parquet(os.path.join(OUT, name, f"{d}.parquet")) .assign(date=d) for d, _ in jobs
                      if os.path.exists(os.path.join(OUT, name, f"{d}.parquet"))], ignore_index=True)


if __name__ == "__main__":
    P = pool(); log(f"pool {len(P):,} gap-downs ≤ −2 %")
    P = P.merge(depth(P), on=["ticker", "date"], how="left"); P = P[P.dv60_med >= 2e6].copy(); log(f"dv60_med ≥ $2M: {len(P):,}")
    Lg = stage(listing_day, [(d, sorted(g.ticker.unique())) for d, g in P.groupby("date")], "listing")
    P = P.merge(Lg, on=["ticker", "date"], how="inner"); P["listing"] = P.tape.map(LISTING)
    P = P[P.listing.notna()].copy(); log(f"with a listing: {len(P):,} — {P.listing.value_counts().to_dict()}")
    B = stage(bars_day, [(d, g[["ticker", "listing", "open", "pc_total"]]) for d, g in P.groupby("date")], "bars")
    B = B.drop(columns=[c for c in ("date",) if False])
    P = P.merge(B, on=["ticker", "date"], how="inner")
    P["gap_pre"] = P.px_1m.fillna(P.px_last) / P.pc_total - 1
    P["rvol"] = P.pmvol / P.vol60_med
    P = P[P.gap_pre <= -0.05].copy()
    P["tgt"] = P.open + 0.5 * (P.pc_total - P.open)
    F = P[P.gap <= -0.04]
    Lt = stage(lit_day, [(d, g) for d, g in F.groupby("date")], "lit")
    P = P.merge(Lt, on=["ticker", "date"], how="left")
    P["filled"] = P.gap <= -0.04
    S = np.ceil(1500.0 / P.open)
    hit = P.lit_above.fillna(0) >= S
    cost = 100 * 0.004 / P.open
    P["y"] = np.where(P.filled, np.where(hit, 100 * (P.tgt / P.open - 1) - cost, 100 * (P.x5k / P.open - 1) - cost), np.nan)
    P.loc[P.filled & ~np.isfinite(P.y), "filled"] = False
    P.to_parquet(os.path.join(OUT, "candidates.parquet"))
    log(f"candidates {len(P):,}, filled {P.filled.sum():,}")
    # ---------------------------------------------------------------- the variants
    ERAS = [("2016–23", "2016-01-01", "2023-12-31"), ("2024 … 2026-09", "2024-01-01", "2026-09-04"), ("live 10-26 … 12-04", "2026-10-26", "2026-12-31")]
    def run(U, gate=6, M=12):
        U = U.copy(); U["n"] = U.date.map(U.groupby("date").size())
        pk = U[U.n >= gate].sort_values("gap_pre").groupby("date").head(M); f = pk[pk.filled]
        r = {}
        for name, a, z in ERAS:
            ff = f[(f.date >= a) & (f.date <= z)]
            r[f"{name} n"] = len(ff); r[f"{name} mean"] = ff.y.mean(); r[f"{name} PF"] = pf(ff.y)
        return r
    rows = []
    lists = {"XNAS+XASE": ["XNAS", "XASE"], "+ XNYS": ["XNAS", "XASE", "XNYS"], "XNYS only": ["XNYS"]}
    depths = {"≥ $10M": (1e7, 1e18), "≥ $5M": (5e6, 1e18), "≥ $2M": (2e6, 1e18), "$5–10M": (5e6, 1e7), "$2–5M": (2e6, 5e6)}
    rvols = {"rvol < 0.02": 0.02, "rvol < 0.05": 0.05, "no rvol gate": 1e9}
    for ln, lv in lists.items():
        for dn, (lo, hi) in depths.items():
            for rn, rv in rvols.items():
                U = P[P.listing.isin(lv) & (P.dv60_med >= lo) & (P.dv60_med < hi) & (P.rvol < rv)]
                rows.append(dict(listings=ln, depth=dn, rvol=rn, **run(U)))
    print("# GF-76 — the market-gap system on a point-in-time universe\n")
    print(f"candidates (pre-open ≤ −5 %, dv60_med ≥ $2M): {len(P):,}; by listing {P.listing.value_counts().to_dict()}\n")
    print("Every variant: n ≥ 6 candidates that day (within the variant's universe), the deepest 12 by the pre-open gap,"
          " realistic fills.\n")
    print(md(pd.DataFrame(rows)), "\n")
    for gate in (1, 4, 6, 8, 10):
        rows = [dict(gate=f"n ≥ {gate}", M=M, **run(P[P.listing.isin(["XNAS", "XASE", "XNYS"]) & (P.dv60_med >= 5e6) & (P.rvol < 0.05)], gate, M))
                for M in (8, 12, 20)]
        print(md(pd.DataFrame(rows)), "\n")
    log("done")
