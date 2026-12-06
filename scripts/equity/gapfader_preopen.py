"""GapFader GF-72 — THE BOOK WITHOUT THE OPEN-GAP LOOKAHEAD (user 2026-12-05).

Why: the book (GF-54 … GF-69) selects and sizes on the gap at the OPEN, which the Oms cannot know: it decides at 09:29:25
on the auction indicator, then a LOO at the −4 % price fills only if the stock opens there. The book models that with a
noise draw (|open / indicator − 1| median 0.10 pp, p90 0.65); live, over 1,155 watched gap-downs, it is median 0.48 pp,
p90 1.96 pp (GF-71). On the live period's eligible names, research's own outcome was +0.06 % a trade against +0.36 % for
the open-selected book of the same days.

THE PROXY for the 09:29:25 indicator (it has no history): the VWAP of the 1s bars 09:28:25 .. 09:29:25 (else the last 1s
vwap before 09:29:25). Measured on the live days against the open: |error| median 0.43 pp, p90 1.66 — the live indicator's
own is 0.44 / 1.75.

THE POOL: the census (data/equity/gapfader/census.parquet to 2026-09-04 + forward/census.parquet after), gap ≤ −2 % at
the open (the census's floor: a name opening above that cannot fill a −4 % LOO anyway), open ≥ $1, no early close,
XNAS / XASE; dv60_med / vol60_med over the 60 prior sessions of the episode; rvol = premarket volume to the listing's
cutoff / vol60_med < 0.02; dv60_med ≥ $500k; pf1 = the production model (gf_coefficients.json) > 0.
THE SELECTIONS:
  A  open gap ≤ −4 %, pf1 on the open gap                    (the book's: the lookahead)
  B  proxy gap ≤ −5 %, pf1 on the proxy gap; filled iff the open ≤ the −4 % price   (the Oms since 2026-11-21)
  C  proxy gap ≤ −4 %, pf1 on the proxy gap; filled iff the open ≤ the −4 % price   (the Oms before)
THE TRADE (all three): in at the open; out at the target open + 0.5 (pc_total − open) on a 1s vwap above it before
10:00, else the $5k VWAP from 10:00; 0.40c/sh. (GF-70: lit-volume fills cost ≈ 0.2 pp more.)
    cd research && python3 -u scripts/equity/gapfader_preopen.py > data/equity/gapfader/preopen.md 2> logs/gapfader_preopen.log; echo exit $?
"""
import json, os, sys, time
from multiprocessing import Pool
import numpy as np, pandas as pd, duckdb

T0 = time.time()
def log(*a): print(f"[{time.time() - T0:7.1f}s]", *a, file=sys.stderr, flush=True)
M = json.load(open("models/gapfader/gf_coefficients.json"))
OUT = "data/equity/gapfader/preopen"


def pool():
    a = pd.read_parquet("data/equity/gapfader/census.parquet")
    b = pd.read_parquet("data/equity/gapfader/forward/census.parquet")
    P = pd.concat([a, b[b.date > a.date.max()]], ignore_index=True)
    P = P[(P.gap <= -0.02) & (P.open >= 1) & ~P.early_close & P.close.notna()].copy()
    L = pd.read_parquet("data/equity/gapfader/listing_2026-10-17.parquet")[["ticker", "primary_exchange"]]
    P = P.merge(L, on="ticker", how="inner")
    return P[P.primary_exchange.isin(["XNAS", "XASE"])][["ticker", "date", "open", "pc_total", "gap", "primary_exchange"]].copy()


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


QQQ = {}
def day(job):
    d, g = job
    path = os.path.join(OUT, "tape", f"{d}.parquet")
    if os.path.exists(path): return d, -1
    p = f"data/intraday_1s_slim/{d}.parquet"
    if not os.path.exists(p): return d, 0
    con = duckdb.connect(); con.execute("SET memory_limit='1500MB'"); con.execute("SET threads=2")
    g = g.copy(); g["cut"] = np.where(g.primary_exchange == "XASE", 34190, 34165)
    g["tgt"] = g.open + 0.5 * (g.pc_total - g.open)
    con.register("g", g[["ticker", "cut", "tgt"]])
    V = con.execute(f"""SELECT s.ticker,
            coalesce(sum(s.volume) FILTER (s.bucket >= 14400 AND s.bucket < g.cut), 0) AS pmvol,
            sum(s.vwap * s.volume) FILTER (s.bucket >= 34105 AND s.bucket < 34165)
              / nullif(sum(s.volume) FILTER (s.bucket >= 34105 AND s.bucket < 34165), 0) AS px_1m,
            arg_max(s.vwap::DOUBLE, s.bucket) FILTER (s.bucket >= 14400 AND s.bucket < 34165) AS px_last,
            min(s.bucket) FILTER (s.bucket >= 34200 AND s.bucket < 36000 AND s.vwap > g.tgt) AS tf_50
        FROM read_parquet('{p}') s JOIN g ON g.ticker = s.ticker WHERE s.volume > 0 GROUP BY s.ticker""").df()
    X = con.execute(f"""SELECT ticker, bucket, vwap::DOUBLE v, volume::DOUBLE q FROM read_parquet('{p}')
        WHERE ticker IN (SELECT ticker FROM g) AND bucket >= 36000 AND bucket < 37800 AND volume > 0 ORDER BY ticker, bucket""").df()
    x5 = {}
    for t, q in X.groupby("ticker", sort=False):
        dv = (q.v * q.q).cumsum().values; j = min(int(np.searchsorted(dv, 5000.0)), len(q) - 1)
        x5[t] = dv[j] / q.q.values[: j + 1].sum()
    V["x5k"] = V.ticker.map(x5)
    V["qqq_px"] = con.execute(f"""SELECT sum(vwap * volume) / nullif(sum(volume), 0) FROM read_parquet('{p}')
        WHERE ticker = 'QQQ' AND bucket >= 34105 AND bucket < 34165 AND volume > 0""").fetchone()[0]
    V["date"] = d
    V.to_parquet(path + ".tmp"); os.replace(path + ".tmp", path)
    return d, len(V)


def pf1(lm, rvol, gap, qgap):
    term = {"lm60": lm, "lrv60": np.log(rvol + 0.001), "rv5_60": (rvol < 0.005) * 1.0, "deep10": (gap <= -0.10) * 1.0,
            "d10xq1": ((gap <= -0.10) & (np.nan_to_num(qgap, nan=0.0) <= -0.01)) * 1.0}
    cols = [np.ones(len(lm))]
    for s in M["standardise"]:
        v = term[s["term"]].astype(float); lo, hi = s["winsor"]
        if lo is not None: v = np.clip(v, lo, hi)
        cols.append((v - s["mean"]) / s["sd"])
    X = np.column_stack(cols)
    p = 1 / (1 + np.exp(-X @ np.array(M["beta_p"]))); w = np.exp(X @ np.array(M["beta_w"])); l = np.exp(X @ np.array(M["beta_l"]))
    return p / ((1 - p) * l / w) - 1


def pf(r):
    r = np.asarray(r, float); r = r[~np.isnan(r)]; l = -r[r < 0].sum()
    return np.inf if l == 0 else r[r > 0].sum() / l


def md(df):
    cols = list(df.columns); o = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        o.append("| " + " | ".join(f"{v:,.2f}" if isinstance(v, float) else str(v) for v in r) + " |")
    return "\n".join(o)


if __name__ == "__main__":
    os.makedirs(os.path.join(OUT, "tape"), exist_ok=True)
    P = pool(); log(f"pool {len(P):,} gap-downs ≤ −2 % ({P.date.min()} .. {P.date.max()})")
    P = P.merge(depth(P), on=["ticker", "date"], how="left"); log("depth done")
    P = P[P.dv60_med >= 5e5].copy(); log(f"dv60_med ≥ $500k: {len(P):,}")
    jobs = [(d, g) for d, g in P.groupby("date")]
    with Pool(4) as pl:
        for i, (d, n) in enumerate(pl.imap_unordered(day, jobs), 1):
            if i % 300 == 0 or i == len(jobs): log(f"  tape {i:,}/{len(jobs):,} (last {d}: {n})")
    T = pd.concat([pd.read_parquet(os.path.join(OUT, "tape", f"{d}.parquet")) for d, _ in jobs
                   if os.path.exists(os.path.join(OUT, "tape", f"{d}.parquet"))], ignore_index=True)
    P = P.merge(T, on=["ticker", "date"], how="inner")
    con = duckdb.connect()
    q = con.execute("SELECT date, close FROM 'data/v2/daily_adjusted.parquet' WHERE ticker = 'QQQ' ORDER BY date").df()
    q["date"] = q.date.astype(str); qprev = dict(zip(q.date.shift(-1), q.close))
    P["qqq_gap"] = P.qqq_px / P.date.map(qprev) - 1
    P["proxy"] = P.px_1m.fillna(P.px_last)
    P["gap_pre"] = P.proxy / P.pc_total - 1
    P["rvol"] = P.pmvol / P.vol60_med
    ex = np.where(P.tf_50.notna(), P.open + 0.5 * (P.pc_total - P.open), P.x5k)
    P["r"] = 100 * (ex / P.open - 1) - 100 * 0.004 / P.open
    P["how"] = np.where(P.tf_50.notna(), "target", "10:00")
    P = P[(P.rvol < 0.02) & np.isfinite(P.r)].copy()
    lm = np.log(P.dv60_med.values)
    P["pf1_open"] = pf1(lm, P.rvol.values, P.gap.values, P.qqq_gap.values)
    P["pf1_pre"] = pf1(lm, P.rvol.values, P.gap_pre.fillna(0).values, P.qqq_gap.values)
    lim_ok = P.gap <= -0.04                 # the LOO at the −4 % price fills iff the open is at or below it
    sel = {"A open ≤ −4 % (the book)": (P.gap <= -0.04) & (P.pf1_open > 0),
           "B pre ≤ −5 %, LOO −4 % (the Oms now)": (P.gap_pre <= -0.05) & lim_ok & (P.pf1_pre > 0),
           "C pre ≤ −4 %, LOO −4 % (the Oms before)": (P.gap_pre <= -0.04) & lim_ok & (P.pf1_pre > 0)}
    P.to_parquet(os.path.join(OUT, "pool.parquet"))
    log(f"scored pool {len(P):,}")
    print("# GF-72 — the book without the open-gap lookahead\n")
    B = pd.read_parquet("data/equity/gapfader/exit_dv5k.parquet")
    a = P[sel["A open ≤ −4 % (the book)"] & (P.date <= "2026-09-04")]
    both = a.merge(B[["ticker", "date", "r_new"]], on=["ticker", "date"])
    print(f"**Control:** A to 2026-09-04 has {len(a):,} trades, the book {len(B):,}, {len(both):,} in common "
          f"(mean A {a.r.mean():+.3f} %, the book {B.r_new.mean():+.3f} %).\n")
    P["year"] = P.date.str[:4]
    P["era"] = np.select([P.date < "2021-01-01", P.date < "2024-01-01", P.date <= "2026-09-04"],
                         ["2016–20", "2021–23", "2024 … 2026-09"], "2026-09-08 … 12-04 (after the book)")
    def s(g, col): return pd.Series(dict(n=len(g), mean=g.r.mean(), median=g.r.median(), PF=pf(g.r), target=(g.how == "target").mean(),
                                          top_q_mean=g[g[col] >= g[col].quantile(.75)].r.mean()))
    for k, m in sel.items():
        col = "pf1_open" if k.startswith("A") else "pf1_pre"
        G = P[m]
        print(f"## {k}: {len(G):,} trades, mean {G.r.mean():+.3f} %, PF {pf(G.r):.3f}\n")
        print(md(G.groupby("era").apply(lambda g: s(g, col), include_groups=False).reset_index()), "\n")
        print(md(G.groupby("year").apply(lambda g: s(g, col), include_groups=False).reset_index()), "\n")
    # who differs: in A not in B, in B not in A
    A_, B_ = sel["A open ≤ −4 % (the book)"], sel["B pre ≤ −5 %, LOO −4 % (the Oms now)"]
    for name, m in [("A only (the book trades the Oms could not see)", A_ & ~B_), ("B only", B_ & ~A_), ("both", A_ & B_)]:
        G = P[m]; print(f"- {name}: {len(G):,}, mean {G.r.mean():+.3f} %, PF {pf(G.r):.3f}")
    log("done")
