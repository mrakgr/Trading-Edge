"""GapFader GF-85 — HOW RELIABLE IS NASDAQ'S INDICATIVE OPENING PRICE, BY DOLLAR VOLUME? (user 2026-12-06: "I'd like to know
if higher volume stocks have more reliable indicative auction price compared to the 2-10m ones we were focusing on in the old
GapFader?"; and the worry: "whether these setups will be in stocks which open lower from the indicated price").

DATA: Nasdaq TotalView-ITCH 5.0 sample days (23, 2019-01 … 2026-06; free on emi.nasdaq.com), reduced on the VPS by
deploy/vps/noii/NoiiExtract (private repo) to data/noii/<date>.csv.gz: the NOII 'I' messages (opening cross: from 09:25:00,
every second) and the cross trades 'Q'. Columns kind,ts_ns,stock,a..f,cross,pvi — for I: a paired shares, b imbalance shares,
c direction, d far, e near, f reference price; for Q: a shares, b the cross price. ts_ns = ns since midnight ET.
2022-05-09 is a NOII-only file (no Q): its cross price is taken from the last NOII's near price at 09:30:00 (flagged).

THE SAMPLE: every Nasdaq-listed STOCK (data/v2/ticker_types is_stock on the day) in the opening cross, previous close ≥ $1.
  dv60_med   the median volume × close of the 60 sessions before D (daily_adjusted; aggregate median, not a window quantile)
  pre        the PRE-OPEN VWAP of the 1s bars 09:28:30 .. 09:29:30 (the v4 window; user 12-05), else the last premarket vwap
  gap_pre    pre / pc_total − 1 (pc_total: the previous close in today's terms with the dividend going ex today, GF-72)
  near_T     the last NOII near price at or before T (09:29:00 / :30 / :45 / :50 / :55 / :59); far_T, ref_T, paired_T, imb_T
  err_T      near_T / cross − 1 (signed: > 0 = the cross OPENED BELOW the indication)
BANDS by dv60_med: < $2M, $2–10M, $10–50M, ≥ $50M. THE GAP-DOWNS: gap_pre ≤ −5 %; THE POOL: research's GapFader candidates
(ext/candidates.parquet: + premarket rvol < 0.02).
THE DECISION (a plain limit at L = pre × (1 − k) sent at T, filled iff the cross ≤ L): predicted = near_T ≤ L; precision,
recall; and the cross vs L when filled.
    cd research && python3 -u scripts/equity/gapfader_noii.py > data/equity/gapfader/noii.md 2> logs/gapfader_noii.log; echo exit $?
"""
import glob, os, sys, time
from multiprocessing import Pool
import numpy as np, pandas as pd, duckdb

T0 = time.time()
def log(*a): print(f"[{time.time() - T0:7.1f}s]", *a, file=sys.stderr, flush=True)

TS = {"09:29:00": 34140, "09:29:30": 34170, "09:29:45": 34185, "09:29:50": 34190, "09:29:55": 34195, "09:29:59": 34199}
OUT = "data/equity/gapfader/noii"


def day(d):
    path = f"{OUT}/rows_{d}.parquet"
    if os.path.exists(path): return d, -1
    con = duckdb.connect(); con.execute("SET memory_limit='1500MB'"); con.execute("SET threads=2")
    con.execute(f"""CREATE TABLE n AS SELECT kind, ts_ns::BIGINT AS ts, stock, a, b, c, d, e, f FROM
                    read_csv('data/noii/{d}.csv.gz', all_varchar=true) WHERE "cross" = 'O'""")
    snaps = []
    for lab, s in TS.items():
        snaps.append(con.execute(f"""SELECT stock, '{lab}' AS t,
                arg_max(e::DOUBLE, ts) AS near, arg_max(d::DOUBLE, ts) AS far, arg_max(f::DOUBLE, ts) AS ref,
                arg_max(a::BIGINT, ts) AS paired, arg_max(b::BIGINT, ts) AS imb, arg_max(c, ts) AS dir
            FROM n WHERE kind = 'I' AND ts <= {s} * 1000000000::BIGINT GROUP BY stock""").df())
    S = pd.concat(snaps).pivot(index="stock", columns="t")
    S.columns = [f"{a}_{b}" for a, b in S.columns]
    Q = con.execute("SELECT stock, b::DOUBLE AS cross_px, a::BIGINT AS cross_sh FROM n WHERE kind = 'Q'").df()
    if len(Q) == 0:      # the NOII-only day: the last near price at/after 09:30:00
        Q = con.execute("""SELECT stock, arg_max(e::DOUBLE, ts) AS cross_px, NULL::BIGINT AS cross_sh FROM n
                           WHERE kind = 'I' GROUP BY stock""").df()
        Q["proxy"] = True
    else: Q["proxy"] = False
    X = Q.merge(S.reset_index(), on="stock", how="inner").rename(columns={"stock": "ticker"})
    # the pre-open VWAP 09:28:30 .. 09:29:30 (else the last premarket vwap) and the 10:00 minute's vwap
    con.register("x", X[["ticker"]])
    B = con.execute(f"""SELECT x.ticker,
            sum(s.vwap * s.volume) FILTER (s.bucket >= 34110 AND s.bucket < 34170)
              / nullif(sum(s.volume) FILTER (s.bucket >= 34110 AND s.bucket < 34170), 0) AS px_1m,
            arg_max(s.vwap::DOUBLE, s.bucket) FILTER (s.bucket >= 14400 AND s.bucket < 34170) AS px_last,
            sum(s.volume) FILTER (s.bucket >= 14400 AND s.bucket < 34170) AS pmvol,
            sum(s.vwap * s.volume) FILTER (s.bucket >= 36000 AND s.bucket < 36060)
              / nullif(sum(s.volume) FILTER (s.bucket >= 36000 AND s.bucket < 36060), 0) AS px_1000
        FROM x LEFT JOIN read_parquet('data/intraday_1s_slim/{d}.parquet') s
          ON s.ticker = x.ticker AND s.volume > 0 AND ((s.bucket >= 14400 AND s.bucket < 34170) OR (s.bucket >= 36000 AND s.bucket < 36060))
        GROUP BY x.ticker""").df()
    X = X.merge(B, on="ticker", how="left")
    X["pre"] = X.px_1m.fillna(X.px_last)
    X["date"] = d
    X.to_parquet(path + ".tmp"); os.replace(path + ".tmp", path)
    return d, len(X)


def daily(days):
    """dv60_med, vol60_med and pc_total for every ticker on each NOII day (daily_adjusted)"""
    con = duckdb.connect(); con.execute("SET memory_limit='4GB'")
    out = []
    for d in days:
        out.append(con.execute(f"""
            WITH h AS (SELECT ticker, date, close, n, cum_div, volume,
                              row_number() OVER (PARTITION BY ticker ORDER BY date DESC) AS rn
                       FROM 'data/v2/daily_adjusted.parquet' WHERE date < DATE '{d}' AND date >= DATE '{d}' - INTERVAL 140 DAY),
                 t AS (SELECT ticker, n AS n_d, cum_div AS cd_d FROM 'data/v2/daily_adjusted.parquet' WHERE date = DATE '{d}')
            SELECT h.ticker, '{d}' AS date, median(h.volume * h.close) FILTER (h.rn <= 60) AS dv60_med,
                   median(h.volume) FILTER (h.rn <= 60) AS vol60_med,
                   max(h.close) FILTER (h.rn = 1) AS pc_raw,
                   max(h.close * h.n / t.n_d + (h.cum_div - t.cd_d) / t.n_d) FILTER (h.rn = 1) AS pc_total
            FROM h JOIN t USING (ticker) GROUP BY h.ticker""").df())
    return pd.concat(out, ignore_index=True)


def md(df, f="{:,.2f}"):
    cols = list(df.columns); o = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        o.append("| " + " | ".join(f.format(v) if isinstance(v, float) else str(v) for v in r) + " |")
    return "\n".join(o)


BANDS = [(0, 2e6, "< $2M"), (2e6, 1e7, "$2–10M"), (1e7, 5e7, "$10–50M"), (5e7, 1e15, "≥ $50M")]


def band(dv):
    return pd.cut(dv, [b[0] for b in BANDS] + [1e15], labels=[b[2] for b in BANDS], right=False)


def reliability(Z, title):
    print(f"### {title}\n")
    rows = []
    for b, G in Z.groupby("band", observed=True):
        for lab in ("09:29:00", "09:29:30", "09:29:50", "09:29:55", "09:29:59"):
            e = 100 * (G[f"near_{lab}"] / G.cross_px - 1); e = e[np.isfinite(e)]
            if len(e) == 0: continue
            rows.append({"band": b, "T": lab, "n": len(e), "err median": e.median(), "|err| median": e.abs().median(),
                         "|err| p75": e.abs().quantile(.75), "|err| p90": e.abs().quantile(.9),
                         "|err| > 1 %": f"{(e.abs() > 1).mean():.0%}", "|err| > 2 %": f"{(e.abs() > 2).mean():.0%}",
                         "opened below the indication": f"{(e > 0.05).mean():.0%}", "above": f"{(e < -0.05).mean():.0%}"})
    print(md(pd.DataFrame(rows)), "\n")


def decision(Z, title, lab="09:29:55"):
    print(f"### {title} — a limit at L = pre × (1 − k) sent at {lab}, predicted = near ≤ L\n")
    rows = []
    for b, G in [("all", Z)] + list(Z.groupby("band2", observed=True)):
        for k in (0.0, 0.005, 0.01, 0.02):
            L = G.pre * (1 - k)
            act = G.cross_px <= L + 1e-9; pred = G[f"near_{lab}"] <= L + 1e-9
            tp = (act & pred).sum()
            rows.append({"band": b, "k": f"−{k * 100:g} %", "n": len(G), "fills (cross ≤ L)": f"{act.mean():.0%}",
                         "predicted": int(pred.sum()), "precision": f"{tp / max(1, pred.sum()):.0%}",
                         "recall": f"{tp / max(1, act.sum()):.0%}",
                         "missed fills (near > L, cross ≤ L)": int((act & ~pred).sum()),
                         "false sends (near ≤ L, cross > L)": int((~act & pred).sum()),
                         "cross vs L when filled, median %": float(100 * (G.cross_px[act] / L[act] - 1).median()) if act.any() else np.nan})
    print(md(pd.DataFrame(rows)), "\n")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    days = sorted(os.path.basename(f)[:10] for f in glob.glob("data/noii/*.csv.gz"))
    with Pool(4) as pl:
        for d, n in pl.imap_unordered(day, days): log(f"  {d}: {n} rows")
    X = pd.concat([pd.read_parquet(f"{OUT}/rows_{d}.parquet") for d in days], ignore_index=True)
    D = daily(days); log(f"daily rows {len(D):,}")
    ty = duckdb.sql("SELECT ticker, from_date, to_date FROM 'data/v2/ticker_types.parquet' WHERE is_stock").df()
    X = X.merge(D, on=["ticker", "date"], how="inner")
    X = X.merge(ty, on="ticker", how="inner")
    dd = pd.to_datetime(X.date).dt.date
    X = X[(X.from_date <= dd) & (X.to_date >= dd)].drop(columns=["from_date", "to_date"]).drop_duplicates(["ticker", "date"])
    X = X[(X.pc_raw >= 1) & X.dv60_med.notna() & (X.cross_px > 0)].copy()
    X["gap_pre"] = X.pre / X.pc_total - 1
    X["gap_open"] = X.cross_px / X.pc_total - 1
    X["rvol"] = X.pmvol.fillna(0) / X.vol60_med
    X["band"] = band(X.dv60_med)
    X["band2"] = np.where(X.dv60_med >= 1e7, "≥ $10M", np.where(X.dv60_med >= 2e6, "$2–10M", "< $2M"))
    for lab in TS:
        X.loc[X[f"near_{lab}"] <= 0, f"near_{lab}"] = np.nan
    X.to_parquet(f"{OUT}/all.parquet")
    nproxy = int(X.proxy.sum())
    X = X[~X.proxy].copy()        # 2022-05-09 (NOII-only, no cross trade): its "cross" IS the last near price — out of every table
    log(f"sample {len(X):,} stock-days on {X.date.nunique()} days")

    print("# GF-85 — Nasdaq's indicative opening price (NOII near) vs the opening cross, by 60-day median dollar volume\n")
    print(f"{X.date.nunique()} ITCH sample days ({', '.join(days)}); {len(X):,} Nasdaq stock-days on {X.date.nunique()} days with an opening cross "
          f"(2022-05-09, a NOII-only file with no cross trade, left out: {nproxy} rows).\n")
    print("err = near / cross − 1, in %; > 0 means the stock OPENED BELOW the indicated price.\n")
    reliability(X, "every Nasdaq stock")
    G = X[X.gap_pre <= -0.05]
    reliability(G, f"the gap-downs (pre-open VWAP ≤ −5 %), n = {len(G)}")
    G7 = X[X.gap_pre <= -0.07]
    reliability(G7, f"the v4 depth (pre-open VWAP ≤ −7 %), n = {len(G7)}")
    Gp = G[G.rvol < 0.02]
    reliability(Gp, f"the gap-downs with premarket rvol < 0.02 (the GapFader pool), n = {len(Gp)}")
    # the paired dollar volume at 09:29:55 vs our order
    print("### the paired dollar volume at 09:29:55 (paired shares × reference price), gap-downs ≤ −5 %\n")
    G = G.assign(paired_usd=G["paired_09:29:55"] * G["ref_09:29:55"], cross_usd=G.cross_sh * G.cross_px)
    print(md(G.groupby("band", observed=True).agg(n=("ticker", "size"), paired_median=("paired_usd", "median"),
                                                  paired_p10=("paired_usd", lambda s: s.quantile(.1)),
                                                  cross_median=("cross_usd", "median")).reset_index(), "{:,.0f}"), "\n")
    # the drift of the indication in the last 30 s: do others push the cross up?
    print("### the indication's drift into the cross, gap-downs ≤ −5 % (median %, > 0 = up)\n")
    rows = []
    for b, Z in G.groupby("band", observed=True):
        rows.append({"band": b, "n": len(Z),
                     "near 09:29:00 → :30": float(100 * (Z["near_09:29:30"] / Z["near_09:29:00"] - 1).median()),
                     "near :30 → :55": float(100 * (Z["near_09:29:55"] / Z["near_09:29:30"] - 1).median()),
                     "near :55 → cross": float(100 * (Z.cross_px / Z["near_09:29:55"] - 1).median()),
                     "pre-open VWAP → cross": float(100 * (Z.cross_px / Z.pre - 1).median()),
                     "buy imbalance at :55": f"{(Z['dir_09:29:55'] == 'B').mean():.0%}",
                     "sell imbalance at :55": f"{(Z['dir_09:29:55'] == 'S').mean():.0%}"})
    print(md(pd.DataFrame(rows)), "\n")
    decision(X[X.gap_pre <= -0.05], "the gap-downs ≤ −5 %")
    decision(X[X.gap_pre <= -0.07], "the v4 depth ≤ −7 %")
    decision(X[(X.gap_pre <= -0.05) & (X.rvol < 0.02)], "the GapFader pool (≤ −5 %, rvol < 0.02)")
    log("done")
