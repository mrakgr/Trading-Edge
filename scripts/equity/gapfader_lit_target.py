"""GapFader GF-70 — THE EXECUTION-REALISTIC TARGET (user 2026-12-05; the study GF-51/52 named and never ran).

Why: live GapFader (10-26 .. 12-04, 133 trades; the private repo's gf_live.py) made −0.51 % a trade against the book's
+0.63 %. Live tracked its own model (−0.46 %), so the gap is the MODEL: live reached its target on 38 % of the trades
(the whole candidate pool 30 %) against the book's 47 %; under \$5 on 16 % against the book's 55 %. Twice in the last week
the model's "trade-through" was ONE off-exchange print (AVX 2026-12-03: 1,000 sh at 3.46 on the FINRA TRF; TRT 12-04: 141
sh at 4.78), which a lit sell limit at the target cannot touch. The book's rule (gapfader_sizing_model.py's tf_50) is the
same: any 1s bar whose VWAP is above the target before 10:00, and the 1s bars include TRF prints.

THE BOOK: GF-69's (exit_dv5k.parquet: GF-54's 38,052 trades, r_new = target at 50 % of the gap before 10:00, else the \$5k
VWAP from 10:00, 0.40c/sh). Target = open + 0.5 (pc_total − open), as tf_50.
THE TAPE: the bulk trades 09:30:00 .. 10:30:00 of each day's book tickers, one DuckDB scan per day (cached to
<out>/prints/<date>.parquet: key, ts, price, size, lit = exchange <> 4, fill_ok, bar_ok — gapfader_exit_cache.py's rules).
THE TARGET RULES (each: filled at the target if satisfied before 10:00:00, else out at the \$5k VWAP from 10:00, bar_ok prints):
  book    the book's own exit (r_new)
  r1      the book's rule re-derived from the tape: a 1s bucket's bar_ok VWAP > target (validates the reconstruction)
  any     any fill_ok print (TRF included) strictly above the target
  lit     a LIT fill_ok print strictly above the target (a resting lit sell at the target is then surely filled)
  litvol  LIT fill_ok shares strictly above the target accumulate to our size (\$1,500 / open, live's ~size)
    cd research && python3 -u scripts/equity/gapfader_lit_target.py > data/equity/gapfader/lit_target.md 2> logs/gapfader_lit_target.log; echo exit $?
"""
import argparse, os, sys, time, zoneinfo
from multiprocessing import Pool
import numpy as np, pandas as pd, duckdb

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="data/equity/gapfader/lit_target")
ap.add_argument("--trades", default="data/bulk/trades")
ap.add_argument("--workers", type=int, default=4)
ap.add_argument("--mem", default="1500MB")
ap.add_argument("--notional", type=float, default=1500.0)
args = ap.parse_args()
NY = zoneinfo.ZoneInfo("America/New_York")
T0 = time.time()
def log(*a): print(f"[{time.time() - T0:7.1f}s]", *a, file=sys.stderr, flush=True)
def ns_at(d, sec):
    y, m, dd = map(int, d.split("-"))
    return int(pd.Timestamp(year=y, month=m, day=dd, tz=NY).value) + sec * 1_000_000_000
OPEN, TEN, HI = 9 * 3600 + 1800, 10 * 3600, 10 * 3600 + 1800
EXCL_FILL = "[2, 7, 10, 13, 20, 21, 22, 29, 32, 52, 53, 8, 15, 19]::UTINYINT[]"
EXCL_BAR = "[2, 7, 10, 13, 20, 21, 22, 29, 32, 52, 53]::UTINYINT[]"


def book():
    con = duckdb.connect(); con.execute("SET memory_limit='3GB'")
    B = con.execute("""SELECT x.ticker, x.date, x.how, x.r_new, m.open, m.dv60_med, m.gap, c.pc_total
        FROM 'data/equity/gapfader/exit_dv5k.parquet' x
        JOIN 'data/equity/gapfader/model_v2.parquet' m USING (ticker, date)
        JOIN (SELECT ticker, date, pc_total FROM 'data/equity/gapfader/census.parquet') c USING (ticker, date)
        ORDER BY x.date, x.ticker""").df()
    B["target"] = B.open + 0.5 * (B.pc_total - B.open)
    return B


def day(job):
    d, tickers = job
    path = os.path.join(args.out, "prints", f"{d}.parquet")
    if os.path.exists(path): return d, -1
    con = duckdb.connect(); con.execute(f"SET memory_limit='{args.mem}'"); con.execute("SET threads=2")
    lst = ", ".join(f"'{s}'" for s in tickers)
    con.execute(f"""COPY (
        SELECT ticker, ts, price, size, lit, fill_ok, bar_ok FROM (
          SELECT t.ticker, t.sip_timestamp AS ts, t.price, t.size::INTEGER AS size, t.exchange <> 4 AS lit,
                 (t.size > 0 AND NOT list_has_any(coalesce(t.conditions, []::UTINYINT[]), {EXCL_FILL})) AS fill_ok,
                 (t.size > 0 AND NOT list_has_any(coalesce(t.conditions, []::UTINYINT[]), [15, 16]::UTINYINT[]) AND
                  (list_has_any(coalesce(t.conditions, []::UTINYINT[]), [17, 25, 19, 8]::UTINYINT[]) OR
                   (abs(t.sip_timestamp // 1000000 - t.participant_timestamp // 1000000) <= 50
                    AND NOT list_has_any(coalesce(t.conditions, []::UTINYINT[]), {EXCL_BAR})))) AS bar_ok
          FROM read_parquet('{os.path.join(args.trades, d + ".parquet")}') t
          WHERE t.ticker IN ({lst}) AND t.sip_timestamp >= {ns_at(d, OPEN)} AND t.sip_timestamp < {ns_at(d, HI)})
        WHERE fill_ok OR bar_ok ORDER BY ticker, ts) TO '{path}.tmp' (FORMAT parquet)""")
    n = con.execute(f"SELECT count(*) FROM read_parquet('{path}.tmp')").fetchone()[0]
    con.close(); os.replace(path + ".tmp", path)
    return d, n


def score(d, g):
    P = pd.read_parquet(os.path.join(args.out, "prints", f"{d}.parquet"))
    t10 = ns_at(d, TEN); out = []
    for r in g.itertuples(index=False):
        q = P[P.ticker == r.ticker]
        pre, post = q[q.ts < t10], q[(q.ts >= t10) & q.bar_ok]
        T = r.target; S = int(np.ceil(args.notional / r.open))
        # the 10:00 exit: the $5k VWAP of bar_ok prints from 10:00 (GF-69); none = NaN (the book's r_new is kept then)
        if len(post):
            dv = (post.price * post["size"]).cumsum().values; j = min(int(np.searchsorted(dv, 5000.0)), len(post) - 1)
            x10 = dv[j] / post["size"].values[: j + 1].sum()
        else: x10 = np.nan
        b = pre[pre.bar_ok]
        sec = (b.ts.values - ns_at(d, 0)) // 1_000_000_000
        r1 = False
        if len(b):
            v = pd.DataFrame({"s": sec, "pv": b.price.values * b["size"].values, "v": b["size"].values}).groupby("s").sum()
            r1 = bool((v.pv / v.v > T).any())
        f = pre[pre.fill_ok]
        anyp = bool((f.price > T).any())
        lf = f[f.lit & (f.price > T)]
        lit = len(lf) > 0
        litvol = lf["size"].sum() >= S
        out.append(dict(ticker=r.ticker, date=d, x10=x10, r1=r1, any=anyp, lit=lit, litvol=litvol,
                        n_pre=len(pre), trf_share_pre=float((~pre.lit).mean()) if len(pre) else np.nan))
    return out


def pf(r):
    r = np.asarray(r, float); r = r[~np.isnan(r)]; l = -r[r < 0].sum()
    return np.inf if l == 0 else r[r > 0].sum() / l


def md(df):
    cols = list(df.columns)
    o = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        o.append("| " + " | ".join(f"{v:,.3f}" if isinstance(v, float) else str(v) for v in r) + " |")
    return "\n".join(o)


if __name__ == "__main__":
    os.makedirs(os.path.join(args.out, "prints"), exist_ok=True)
    B = book()
    log(f"book {len(B):,} trades, {B.date.nunique():,} days ({B.date.min()} .. {B.date.max()})")
    jobs = [(d, sorted(g.ticker.unique())) for d, g in B.groupby("date")
            if os.path.exists(os.path.join(args.trades, d + ".parquet"))]
    log(f"{len(jobs):,} days with a tape")
    with Pool(args.workers) as p:
        for i, (d, n) in enumerate(p.imap_unordered(day, jobs), 1):
            if i % 200 == 0 or i == len(jobs): log(f"  {i:,}/{len(jobs):,} days (last {d}: {n:,} prints)")
    with Pool(args.workers) as p:
        S = pd.DataFrame([r for rows in p.starmap(score, [(d, g) for d, g in B.groupby("date")
                                                          if os.path.exists(os.path.join(args.out, "prints", f"{d}.parquet"))])
                          for r in rows])
    X = B.merge(S, on=["ticker", "date"], how="inner")
    X.to_parquet(os.path.join(args.out, "scored.parquet"))
    log(f"scored {len(X):,}")
    cost = 100 * 0.004 / X.open
    x10 = X.x10.where(X.x10.notna(), np.nan)
    base10 = np.where(X.how == "target", 100 * (x10 / X.open - 1) - cost, X.r_new)   # a target trade that now misses: out at 10:00
    tgt = 100 * (X.target / X.open - 1) - cost
    for k in ["r1", "any", "lit", "litvol"]:
        X[f"ret_{k}"] = np.where(X[k], tgt, base10)
    X["ret_book"] = X.r_new
    X["year"] = X.date.str[:4]
    X["px"] = pd.cut(X.open, [0, 3, 5, 10, 1e9], labels=["< $3", "$3–5", "$5–10", "≥ $10"])
    X["depth"] = pd.cut(X.dv60_med, [0, 2e6, 1e7, 5e7, 1e13], labels=["< $2M", "$2–10M", "$10–50M", "≥ $50M"])
    ok = X[np.isfinite(base10)]
    print("# GF-70 — the execution-realistic target: LIT prints only\n")
    print(f"{len(X):,} of the book's 38,052 trades scored ({len(ok):,} with a 10:00 price for a missed target).\n")
    print(f"Agreement of the reconstructed rule r1 with the book's target exits: "
          f"{((X.how == 'target') == X.r1).mean():.2%}\n")
    def rows(G):
        return pd.Series({**{f"tgt_{k}": G[k].mean() if k != "book" else (G.how == "target").mean() for k in ["book", "any", "lit", "litvol"]},
                          **{f"mean_{k}": G[f"ret_{k}"].mean() for k in ["book", "any", "lit", "litvol"]},
                          **{f"PF_{k}": pf(G[f"ret_{k}"]) for k in ["book", "lit", "litvol"]}, "n": len(G)})
    for col in [None, "year", "px", "depth"]:
        print(f"## {'all' if col is None else 'by ' + col}\n")
        T = rows(ok).to_frame().T if col is None else ok.groupby(col, observed=True).apply(rows, include_groups=False).reset_index()
        print(md(T), "\n")
    log("done")
