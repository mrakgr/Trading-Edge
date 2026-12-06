"""GapFader GF-73 — TODAY'S RULE (GF-72's B) WITH REALISTIC TARGET FILLS (user 2026-12-05).

GF-72's B (the pre-open proxy gap ≤ −5 %, pf1 on it, the LOO at the −4 % price filled iff the open is there) scored the
target the book's way, a 1s VWAP above it before 10:00. GF-70 showed that rule credits fills a resting sell cannot get
(odd lots, the opening second, TRF prints), and the live cushion era (11-23 … 12-04) lost exactly there: BUUU 12-04 (one
1-share print; live −13.7 %), INVZ 12-04 (the opening second; −17.5 %), TRT 12-04 and AVX 12-03 (TRF only). Here every B
trade's target is re-scored on the bulk tape (gapfader_lit_target.py's print rules; cached in <out>/prints/<date>.parquet):
  book      a 1s VWAP above the target (B as in GF-72)
  lit       a lit fillable print above the target
  litvol    lit fillable shares above the target ≥ our size ($1,500 / open)
  litvol1s  as litvol, counting only prints from 09:30:01 (the LOO fill is reported at the cross; our sell rests after it)
A missed target exits at the $5k VWAP of the 1s bars from 10:00 (GF-72's x5k). Reported flat and for the Oms's pick (top N
a day by pf1), by era and for the live period.
    cd research && python3 -u scripts/equity/gapfader_preopen_lit.py > data/equity/gapfader/preopen_lit.md 2> logs/gapfader_preopen_lit.log; echo exit $?
"""
import os, sys, time, zoneinfo
from multiprocessing import Pool
import numpy as np, pandas as pd, duckdb

OUT, TRADES = "data/equity/gapfader/preopen_lit", "data/bulk/trades"
NY = zoneinfo.ZoneInfo("America/New_York")
T0 = time.time()
def log(*a): print(f"[{time.time() - T0:7.1f}s]", *a, file=sys.stderr, flush=True)
def ns_at(d, sec):
    y, m, dd = map(int, d.split("-"))
    return int(pd.Timestamp(year=y, month=m, day=dd, tz=NY).value) + sec * 1_000_000_000
EXCL_FILL = "[2, 7, 10, 13, 20, 21, 22, 29, 32, 52, 53, 8, 15, 19]::UTINYINT[]"


def day(job):
    d, tickers = job
    path = os.path.join(OUT, "prints", f"{d}.parquet")
    if os.path.exists(path): return d, -1
    src = os.path.join(TRADES, d + ".parquet")
    if not os.path.exists(src): return d, 0
    con = duckdb.connect(); con.execute("SET memory_limit='1500MB'"); con.execute("SET threads=2")
    lst = ", ".join(f"'{s}'" for s in tickers)
    con.execute(f"""COPY (SELECT t.ticker, t.sip_timestamp AS ts, t.price, t.size::INTEGER AS size, t.exchange <> 4 AS lit
          FROM read_parquet('{src}') t
          WHERE t.ticker IN ({lst}) AND t.sip_timestamp >= {ns_at(d, 34200)} AND t.sip_timestamp < {ns_at(d, 36000)}
            AND t.size > 0 AND NOT list_has_any(coalesce(t.conditions, []::UTINYINT[]), {EXCL_FILL})
          ORDER BY ticker, ts) TO '{path}.tmp' (FORMAT parquet)""")
    n = con.execute(f"SELECT count(*) FROM read_parquet('{path}.tmp')").fetchone()[0]
    con.close(); os.replace(path + ".tmp", path)
    return d, n


def score(args):
    d, g = args
    path = os.path.join(OUT, "prints", f"{d}.parquet")
    if not os.path.exists(path): return []
    P = pd.read_parquet(path); t1 = ns_at(d, 34201); out = []
    for r in g.itertuples(index=False):
        q = P[(P.ticker == r.ticker) & P.lit & (P.price > r.target)]
        S = int(np.ceil(1500.0 / r.open))
        out.append(dict(ticker=r.ticker, date=d, lit=len(q) > 0, litvol=q["size"].sum() >= S,
                        litvol1s=q[q.ts >= t1]["size"].sum() >= S))
    return out


def pf(r):
    r = np.asarray(r, float); r = r[~np.isnan(r)]; l = -r[r < 0].sum()
    return np.inf if l == 0 else r[r > 0].sum() / l


def md(df):
    cols = list(df.columns); o = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        o.append("| " + " | ".join(f"{v:,.2f}" if isinstance(v, float) else str(v) for v in r) + " |")
    return "\n".join(o)


if __name__ == "__main__":
    os.makedirs(os.path.join(OUT, "prints"), exist_ok=True)
    P = pd.read_parquet("data/equity/gapfader/preopen/pool.parquet")
    B = P[(P.gap_pre <= -0.05) & (P.gap <= -0.04) & (P.pf1_pre > 0)].copy()
    B["target"] = B.open + 0.5 * (B.pc_total - B.open)
    log(f"B: {len(B):,} trades, {B.date.nunique():,} days")
    jobs = [(d, sorted(g.ticker.unique())) for d, g in B.groupby("date")]
    with Pool(4) as pl:
        for i, (d, n) in enumerate(pl.imap_unordered(day, jobs), 1):
            if i % 300 == 0 or i == len(jobs): log(f"  tape {i:,}/{len(jobs):,} (last {d}: {n:,})")
    with Pool(4) as pl:
        S = pd.DataFrame([x for rows in pl.map(score, [(d, g[["ticker", "open", "target"]]) for d, g in B.groupby("date")]) for x in rows])
    B = B.merge(S, on=["ticker", "date"], how="inner")
    cost = 100 * 0.004 / B.open
    tgt = 100 * (B.target / B.open - 1) - cost
    miss = 100 * (B.x5k / B.open - 1) - cost
    B["r_book"] = B.r
    for k in ["lit", "litvol", "litvol1s"]:
        B[f"r_{k}"] = np.where(B[k], tgt, miss)
    B.to_parquet(os.path.join(OUT, "scored.parquet"))
    log(f"scored {len(B):,}")
    B["era"] = np.select([B.date < "2021-01-01", B.date < "2024-01-01", B.date <= "2026-09-04", B.date < "2026-10-26"],
                         ["2016–20", "2021–23", "2024 … 2026-09", "2026-09-08 … 10-23"], "2026-10-26 … 12-04 (live)")
    K = ["book", "lit", "litvol", "litvol1s"]
    def s(g): return pd.Series({"n": len(g), **{f"mean_{k}": g[f"r_{k}"].mean() for k in K}, **{f"PF_{k}": pf(g[f"r_{k}"]) for k in ("book", "litvol1s")},
                                "tgt_book": g.tf_50.notna().mean(), "tgt_litvol1s": g.litvol1s.mean()})
    print("# GF-73 — today's rule (GF-72 B) with realistic target fills\n")
    print(f"{len(B):,} B trades scored.\n")
    print("## all\n"); print(md(s(B).to_frame().T), "\n")
    print("## by era\n"); print(md(B.groupby("era").apply(s, include_groups=False).reset_index()), "\n")
    B["year"] = B.date.str[:4]
    print("## by year\n"); print(md(B.groupby("year").apply(s, include_groups=False).reset_index()), "\n")
    B["depth"] = pd.cut(B.dv60_med, [0, 2e6, 1e7, 5e7, 1e13], labels=["< $2M", "$2–10M", "$10–50M", "≥ $50M"])
    print("## by depth\n"); print(md(B.groupby("depth", observed=True).apply(s, include_groups=False).reset_index()), "\n")
    for N in (5, 8):
        T = pd.concat([g.nlargest(N, "pf1_pre") for _, g in B.groupby("date")])
        print(f"## the pick: top {N} a day by pf1\n"); print(md(T.groupby("era").apply(s, include_groups=False).reset_index()), "\n")
    log("done")
