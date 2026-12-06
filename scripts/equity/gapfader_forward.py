"""GapFader GF-71 — THE RESEARCH MODEL FORWARD over the live period (user 2026-12-05: "how would the research model have
done during this period?" — the Oms's own record is distorted by its early gaps: no rotation until 11-10, no cushion until
11-21).

The book's definition (GF-54 gates, GF-67/69 model = models/gapfader/gf_coefficients.json, GF-69's exit), rebuilt from
the forward census (gapfader_census.py --from 2026-08-03 --to 2026-12-04 --out-dir data/equity/gapfader/forward):
  pool     open ≥ $1 · no early close · gap ≤ −4 % (the exact holder's gap; the book's auction-noise draw is not
           reproduced) · XNAS / XASE (listing_2026-10-17; a ticker missing there is reported and dropped)
  depth    dv60_med = median(volume × close) over the 60 prior sessions of the episode; vol60_med = median(volume / n) × n(D)
  rvol     premarket volume 04:00 → the listing's cutoff (XNAS 09:29:25, XASE 09:29:50; 1s bars) / vol60_med < 0.02
  floor    dv60_med ≥ $500k;  pf1 > 0 (the Oms's NoEdge)
  pf1      the production model (lm60, lrv60, rv5_60, deep10, d10xq1; QQQ's gap to its last 1s vwap before 09:29:25)
  exit     the target open + 0.5 (pc_total − open) on a 1s vwap above it before 10:00 (tf_50), else the $5k VWAP of the 1s
           bars from 10:00:00; r = 100 (exit / open − 1) − 100 · 0.004 / open
August 2026 overlaps the book (exit_dv5k.parquet): the CONTROL that the rebuild reproduces it.
    cd research && python3 -u scripts/equity/gapfader_forward.py > data/equity/gapfader/forward.md 2> logs/gapfader_forward.log; echo exit $?
"""
import json, os, sys, time
import numpy as np, pandas as pd, duckdb

T0 = time.time()
def log(*a): print(f"[{time.time() - T0:6.1f}s]", *a, file=sys.stderr, flush=True)
M = json.load(open("models/gapfader/gf_coefficients.json"))

C = pd.read_parquet("data/equity/gapfader/forward/census.parquet")
C = C[(C.open >= 1) & ~C.early_close & C.close.notna() & (C.gap <= -0.04)].copy()
L = pd.read_parquet("data/equity/gapfader/listing_2026-10-17.parquet")[["ticker", "primary_exchange"]]
C = C.merge(L, on="ticker", how="left")
log(f"gap ≤ −4 %, open ≥ $1: {len(C):,}; listing unknown {C.primary_exchange.isna().sum():,}; NYSE {(C.primary_exchange == 'XNYS').sum():,}")
C = C[C.primary_exchange.isin(["XNAS", "XASE"])].copy()

# ---------------------------------------------------------------- dv60_med / vol60_med (pandas rolling: no DuckDB window quantile)
con = duckdb.connect(); con.execute("SET memory_limit='4GB'")
con.register("tk", pd.DataFrame({"t": sorted(C.ticker.unique())}))
D = con.execute("""SELECT ticker, date, close, volume, n FROM 'data/v2/daily_adjusted.parquet'
                   WHERE ticker IN (SELECT t FROM tk) AND date >= DATE '2025-10-01' ORDER BY ticker, date""").df()
D["date"] = pd.to_datetime(D.date)
D["episode"] = D.groupby("ticker").date.diff().dt.days.gt(45).groupby(D.ticker).cumsum()
D["dvx"] = D.volume * D.close; D["vn"] = D.volume / D.n
g = D.groupby(["ticker", "episode"])
D["dv60_med"] = g.dvx.transform(lambda s: s.shift(1).rolling(60, min_periods=1).median())
D["vol60_med"] = g.vn.transform(lambda s: s.shift(1).rolling(60, min_periods=1).median()) * D.n
D["date"] = D.date.dt.strftime("%Y-%m-%d")
C = C.merge(D[["ticker", "date", "dv60_med", "vol60_med"]], on=["ticker", "date"], how="left")

# ---------------------------------------------------------------- the 1s tape: premarket to the cutoff, tf_50, the $5k VWAP, QQQ
qc = con.execute("""SELECT date, close FROM 'data/v2/daily_adjusted.parquet' WHERE ticker = 'QQQ' AND date >= DATE '2026-07-01'
                    ORDER BY date""").df()
qc["date"] = qc.date.astype(str); qprev = dict(zip(qc.date.shift(-1), qc.close))
rows = []
for d, gd in C.groupby("date"):
    p = f"data/intraday_1s_slim/{d}.parquet"
    if not os.path.exists(p): continue
    gd = gd[["ticker", "open", "pc_total", "primary_exchange"]].copy()
    gd["cut"] = np.where(gd.primary_exchange == "XASE", 34190, 34165)
    gd["tgt"] = gd.open + 0.5 * (gd.pc_total - gd.open)
    con.register("gd", gd)
    V = con.execute(f"""SELECT s.ticker,
            coalesce(sum(s.volume) FILTER (s.bucket >= 14400 AND s.bucket < gd.cut), 0) AS pmvol,
            min(s.bucket) FILTER (s.bucket >= 34200 AND s.bucket < 36000 AND s.vwap > gd.tgt) AS tf_50
        FROM read_parquet('{p}') s JOIN gd ON gd.ticker = s.ticker WHERE s.volume > 0 GROUP BY s.ticker""").df()
    X = con.execute(f"""SELECT ticker, bucket, vwap::DOUBLE v, volume::DOUBLE q FROM read_parquet('{p}')
        WHERE ticker IN (SELECT ticker FROM gd) AND bucket >= 36000 AND bucket < 37800 AND volume > 0 ORDER BY ticker, bucket""").df()
    x5 = {}
    for t, q in X.groupby("ticker", sort=False):
        dv = (q.v * q.q).cumsum().values; j = min(int(np.searchsorted(dv, 5000.0)), len(q) - 1)
        x5[t] = dv[j] / q.q.values[: j + 1].sum()
    qq = con.execute(f"SELECT arg_max(vwap::DOUBLE, bucket) FROM read_parquet('{p}') WHERE ticker = 'QQQ' AND bucket < 34165 AND volume > 0").fetchone()[0]
    con.unregister("gd")
    V["x5k"] = V.ticker.map(x5); V["date"] = d
    V["qqq_gap"] = (qq / qprev[d] - 1) if (qq is not None and d in qprev) else np.nan
    rows.append(V)
T = pd.concat(rows, ignore_index=True)
C = C.merge(T, on=["ticker", "date"], how="inner")
C["rvol"] = C.pmvol / C.vol60_med
log(f"with a tape: {len(C):,}")

# ---------------------------------------------------------------- the model
def pf1(r):
    term = {"lm60": np.log(r.dv60_med), "lrv60": np.log(r.rvol + 0.001), "rv5_60": float(r.rvol < 0.005),
            "deep10": float(r.gap <= -0.10), "d10xq1": float(r.gap <= -0.10 and (r.qqq_gap if r.qqq_gap == r.qqq_gap else 0) <= -0.01)}
    x = [1.0]
    for s in M["standardise"]:
        v = term[s["term"]]; lo, hi = s["winsor"]
        if lo is not None: v = min(max(v, lo), hi)
        x.append((v - s["mean"]) / s["sd"])
    x = np.array(x)
    p = 1 / (1 + np.exp(-x @ np.array(M["beta_p"]))); w = np.exp(x @ np.array(M["beta_w"])); l = np.exp(x @ np.array(M["beta_l"]))
    return p / ((1 - p) * l / w) - 1
C = C[(C.dv60_med >= 5e5) & (C.rvol < 0.02)].copy()
C["pf1"] = C.apply(pf1, axis=1)
C = C[C.pf1 > 0].copy()
C["how"] = np.where(C.tf_50.notna(), "target", "10:00")
ex = np.where(C.tf_50.notna(), C.open + 0.5 * (C.pc_total - C.open), C.x5k)
C["r"] = 100 * (ex / C.open - 1) - 100 * 0.004 / C.open
C = C[np.isfinite(C.r)].copy()
C["units"] = C.pf1.clip(0.125, 2)
C.to_parquet("data/equity/gapfader/forward/book.parquet")
log(f"the forward book: {len(C):,} trades")

def pf(r):
    r = np.asarray(r, float); l = -r[r < 0].sum()
    return np.inf if l == 0 else r[r > 0].sum() / l
def md(df):
    cols = list(df.columns); o = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        o.append("| " + " | ".join(f"{v:,.2f}" if isinstance(v, float) else str(v) for v in r) + " |")
    return "\n".join(o)
def summ(g):
    return pd.Series(dict(trades=len(g), days=g.date.nunique(), mean_pct=g.r.mean(), median_pct=g.r.median(), PF=pf(g.r),
                          units_PF=pf(g.r * g.units), target_share=(g.how == "target").mean(),
                          target_mean=g[g.how == "target"].r.mean(), ten_mean=g[g.how != "target"].r.mean()))

print("# GF-71 — the research GapFader forward over the live period\n")
# ---- the control: August against the book
B = pd.read_parquet("data/equity/gapfader/exit_dv5k.parquet")
B = B[(B.date >= "2026-08-03") & (B.date <= "2026-09-04")]
A = C[(C.date >= "2026-08-03") & (C.date <= "2026-09-04")]
both = A.merge(B[["ticker", "date", "r_new", "how"]], on=["ticker", "date"], suffixes=("", "_book"))
print(f"**Control (08-03 … 09-04, in the book):** rebuilt {len(A)} trades, the book {len(B)}, both {len(both)}; "
      f"mean rebuilt {A.r.mean():+.2f} % vs book {B.r_new.mean():+.2f} %; on the common trades |Δr| median "
      f"{(both.r - both.r_new).abs().median():.3f} pp, exit type agrees {((both.how == 'target') == (both.how_book == 'target')).mean():.1%}\n")
C["period"] = np.select([C.date <= "2026-09-04", C.date < "2026-10-26"], ["1 08-03 … 09-04 (in the book)", "2 09-08 … 10-23 (after the book)"],
                        "3 10-26 … 12-04 (live)")
print("## by period\n"); print(md(C.groupby("period").apply(summ, include_groups=False).reset_index()), "\n")
C["month"] = C.date.str[:7]
print("## by month\n"); print(md(C.groupby("month").apply(summ, include_groups=False).reset_index()), "\n")
Lv = C[C.date >= "2026-10-26"].copy()
Lv["cushion"] = np.where(Lv.gap <= -0.05, "gap ≤ −5 % (the live LOO limit since 11-21)", "−5 … −4 %")
Lv["px"] = pd.cut(Lv.open, [0, 3, 5, 10, 1e9], labels=["< \\$3", "\\$3–5", "\\$5–10", "≥ \\$10"])
Lv["depth"] = pd.cut(Lv.dv60_med, [0, 2e6, 1e7, 5e7, 1e13], labels=["< \\$2M", "\\$2–10M", "\\$10–50M", "≥ \\$50M"])
Lv["pf1_band"] = pd.cut(Lv.pf1, [0, .5, 1, 1.5, 99], labels=["< 0.5", "0.5–1", "1–1.5", "≥ 1.5"])
for col in ["cushion", "px", "depth", "pf1_band"]:
    print(f"## live period, by {col}\n"); print(md(Lv.groupby(col, observed=True).apply(summ, include_groups=False).reset_index()), "\n")
dm = Lv.groupby("date").r.mean()
print(f"live period by day: {len(dm)} days, the daily mean > 0 on {(dm > 0).sum()}: " + " ".join(f"{d[5:]} {v:+.1f}" for d, v in dm.items()))
log("done")
