"""GF-99 — v4's DAY limit as a FILL SIM on the RECORDED LIVE INDICATIONS (user 2026-12-07: "if we're going to be using
limit order like this, we really have to do a fill sim and fill the order if there is enough trading below it. The cross
prints in particular are special as they can fill the order below our limit price, while regular prints would always fill
at exactly the limit price"; "try doing it on the recorded live indications first", synthetic noise on the cross later).

The research book (GF-93/94/97) enters every name AT THE CROSS: its indication IS the cross, so a limit at indication
+ 0.5 % always fills. Live, the limit is the 09:29:55 IBKR auction price (tick 35) × 1.005, and the cross can print above it.

THE INDICATION: the Oms's IBKR recordings (data/equity/gapfader/ibkr_live/<date>.ndjson, copied from the VPS run folders,
10-26 .. 12-07): the last auction price (field 35 > 0) at or before 09:29:55 ET, and its AGE (09:29:55 − its tick). Before
11-10 the watch held 100 names; 11-10 .. 12-04 v1's rotation visited ~1,000–1,600 a day (a name's last tick may be old:
the age is kept, the main tables use age ≤ 10 s).
THE LIMIT: floor to the tick (cent from $1) of the indication × 1.005 (the Oms's onGridBuy).
THE FILL SIM (per name, the Nasdaq listing: the cross = condition 16 on exchange 12, the largest, GF-87's rule):
  the cross ≤ the limit → filled AT THE CROSS (an auction fills a buy priced through the clearing price in full; v4's size is
    at most 2 % of the paired shares);
  else LATE: the first lit print after the cross (exchange ≠ 4, GF-73's condition exclusions) strictly BELOW the limit
    fills the order AT THE LIMIT (a print at the limit may only be our queue's: not counted; `t_touch` = first ≤ the limit,
    kept for a looser variant); none before 10:00 = MISS. A window W: a late fill counts if it came within W of 09:30:00.
THE OUTCOME (GF-87's rule, from the entry): tgt = cross + ½ (pc_total − cross) (the Oms sets it at the cross whatever the
  entry); hit = lit shares strictly above tgt from max(the entry, 09:30:01) to 10:00 ≥ ceil($1,500 / entry) → y = tgt /
  entry − 1, else the $5k VWAP from 10:00 / entry − 1; minus 0.40c/sh.
THE NAMES: the indicated gap ≤ −3 % (the Oms's GapMax), pc_total ≥ $1, dv60_med ≥ $10M, Nasdaq; model B's mean on the
  indication (the weak flag: gauges_v4_live_cs share_pre_late ≥ 50; dp from the 09:28:30..09:29:30 1s VWAP); half-days out.
Out: data/equity/gapfader/v4fill/sim.parquet; the tables to stdout.
    cd research && python3 -u scripts/equity/gapfader_v4_fillsim.py > logs/gapfader_v4_fillsim.log 2>&1; echo exit $?
"""
import glob, json, math, os, time, zoneinfo
import numpy as np, pandas as pd, duckdb

T0 = time.time()
def log(*a): print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)
NY = zoneinfo.ZoneInfo("America/New_York")
IB, OUT, TRADES, BARS = "data/equity/gapfader/ibkr_live", "data/equity/gapfader/v4fill", "data/bulk/trades", "data/intraday_1s_slim"
EXCL_FILL = "[2, 7, 10, 13, 20, 21, 22, 29, 32, 52, 53, 8, 15, 19]::UTINYINT[]"
WIDTH, GATE = 0.005, 0.5
M = json.load(open("models/gapfader/gf_v4_coefficients.json"))
HALF = {"2026-11-27"}


def ns_at(d, sec):
    y, m, dd = map(int, d.split("-"))
    return int(pd.Timestamp(year=y, month=m, day=dd, tz=NY).value) + int(sec * 1_000_000_000)


def indications(d):
    """the last auction price (35 > 0) and paired shares (34) at or before 09:29:55, each ticker; its age (s)"""
    cut_us = ns_at(d, 9 * 3600 + 29 * 60 + 55) // 1000
    last, age, paired, sub = {}, {}, {}, {}
    logged = False                                     # the subscriptions are in the file (from 11-10; before: 100 fixed lines)
    for line in open(os.path.join(IB, d + ".ndjson")):
        if '"subscribed"' in line:
            r = json.loads(line)
            if r["t_us"] <= cut_us: sub[r["sym"]] = r["subscribed"]
            logged = True
            continue
        if '"field":35' not in line and '"field":34' not in line: continue
        r = json.loads(line)
        if r["t_us"] > cut_us or r.get("value") is None: continue
        if r["field"] == 35 and r["value"] > 0:
            last[r["sym"]] = r["value"]; age[r["sym"]] = (cut_us - r["t_us"]) / 1e6
        elif r["field"] == 34:
            paired[r["sym"]] = r["value"]
    return pd.DataFrame({"ticker": list(last), "ind": list(last.values()), "ind_age": [age[t] for t in last],
                         "paired": [paired.get(t, np.nan) for t in last],
                         "live": [sub.get(t, False) if logged else True for t in last]}).assign(date=d)


def reference(tickers, dates):
    """pc_total and dv60_med on each date (gapfader_v4data2.universe's definitions)"""
    con = duckdb.connect(); con.execute("SET memory_limit='4GB'")
    con.register("tk", pd.DataFrame({"t": sorted(tickers)}))
    D = con.execute("""SELECT ticker, date, close, volume, n, cum_div FROM 'data/v2/daily_adjusted.parquet'
                       WHERE ticker IN (SELECT t FROM tk) AND date >= DATE '2026-03-01' ORDER BY ticker, date""").df()
    D["date"] = pd.to_datetime(D.date)
    D["episode"] = D.groupby("ticker").date.diff().dt.days.gt(45).groupby(D.ticker).cumsum()
    D["dvx"] = D.volume * D.close
    g = D.groupby(["ticker", "episode"])
    D["dv60_med"] = g.dvx.transform(lambda s: s.shift(1).rolling(60, min_periods=1).median())
    g0 = D.groupby("ticker")
    D["pc_total"] = g0.close.shift(1) * g0.n.shift(1) / D.n + ((g0.cum_div.shift(1) - D.cum_div) / D.n).fillna(0)
    D["date"] = D.date.dt.strftime("%Y-%m-%d")
    return D[D.date.isin(dates)][["ticker", "date", "pc_total", "dv60_med"]]


def bars(d, tickers):
    """pre (1s VWAP 09:28:30..09:29:30, else the last premarket bar) and the $5k VWAP from 10:00"""
    con = duckdb.connect(); con.execute("SET memory_limit='2GB'")
    con.register("g", pd.DataFrame({"ticker": tickers}))
    p = f"{BARS}/{d}.parquet"
    V = con.execute(f"""SELECT ticker,
            sum(vwap * volume) FILTER (bucket >= 34110 AND bucket < 34170) / nullif(sum(volume) FILTER (bucket >= 34110 AND bucket < 34170), 0) px_1m,
            arg_max(vwap::DOUBLE, bucket) FILTER (bucket >= 14400 AND bucket < 34170) px_last
        FROM read_parquet('{p}') WHERE ticker IN (SELECT ticker FROM g) AND volume > 0 GROUP BY ticker""").df()
    X = con.execute(f"""SELECT ticker, vwap::DOUBLE v, volume::DOUBLE q FROM read_parquet('{p}')
        WHERE ticker IN (SELECT ticker FROM g) AND bucket >= 36000 AND bucket < 37800 AND volume > 0 ORDER BY ticker, bucket""").df()
    x5 = {}
    for t, q in X.groupby("ticker", sort=False):
        dv = (q.v * q.q).cumsum().values; j = min(int(np.searchsorted(dv, 5000.0)), len(q) - 1)
        x5[t] = dv[j] / q.q.values[: j + 1].sum()
    V["pre"] = V.px_1m.fillna(V.px_last); V["x5k"] = V.ticker.map(x5)
    return V[["ticker", "pre", "x5k"]]


def tape(d, tickers):
    con = duckdb.connect(); con.execute("SET memory_limit='3GB'"); con.execute("SET threads=4")
    lst = ", ".join(f"'{s}'" for s in sorted(tickers))
    return con.execute(f"""SELECT ticker, sip_timestamp ts, price, size, exchange,
            (list_contains(conditions, 16::UTINYINT) AND exchange IN (1, 10, 12)) AS oo,
            (exchange <> 4 AND size > 0 AND NOT list_has_any(coalesce(conditions, []::UTINYINT[]), {EXCL_FILL})) AS lit
        FROM read_parquet('{TRADES}/{d}.parquet') WHERE ticker IN ({lst})
          AND sip_timestamp >= {ns_at(d, 34140)} AND sip_timestamp < {ns_at(d, 36000)} ORDER BY ticker, ts""").df()


def score(gap, weak, diff):
    x = np.column_stack([np.ones(len(gap)),
                         (np.clip(np.log(np.maximum(-gap, 0.005)), M["li"]["lo"], M["li"]["hi"]) - M["li"]["mean"]) / M["li"]["sd"],
                         weak.astype(float),
                         (np.clip(np.maximum(np.log1p(diff), 0), M["dp"]["lo"], M["dp"]["hi"]) - M["dp"]["mean"]) / M["dp"]["sd"]])
    p = 1 / (1 + np.exp(-(x @ np.array(M["beta_p"])))); w = np.exp(x @ np.array(M["beta_W"])); l = np.exp(x @ np.array(M["beta_L"]))
    return p * w - (1 - p) * l, p * w / ((1 - p) * l) - 1


def on_grid_buy(px):
    tick = np.where(px >= 1.0, 0.01, 0.0001)
    return np.round(np.floor(px / tick + 1e-9) * tick, 4)


def outcome(tt, entry, te, tgt, pc_cost_px, x5k, t0101):
    """GF-87's y from an entry at `te` (ns)"""
    k = tt[(tt.ts >= max(te, t0101)) & tt.lit & (tt.price > tgt)]
    hit = k["size"].sum() >= math.ceil(1500.0 / entry)
    return (100 * (tgt / entry - 1) if hit else 100 * (x5k / entry - 1)) - 100 * 0.004 / entry, hit


def sim_day(d, C):
    T = tape(d, C.ticker.tolist())
    t0, t0101, t10 = ns_at(d, 34200), ns_at(d, 34201), ns_at(d, 36000)
    rows = []
    for r in C.itertuples(index=False):
        tt = T[T.ticker == r.ticker]
        oo = tt[tt.oo]
        if oo.empty: continue
        c = oo.loc[oo["size"].idxmax()]
        if c.exchange != 12: continue                                   # Nasdaq only (v4's)
        cross, cts = float(c.price), int(c.ts)
        tgt = cross + 0.5 * (r.pc_total - cross)
        lim = float(on_grid_buy(np.array([r.ind * (1 + WIDTH)]))[0])
        after = tt[(tt.ts > cts) & tt.lit]
        below = after[after.price < lim - 1e-9]; touch = after[after.price <= lim + 1e-9]
        t_below = int(below.ts.iloc[0]) if len(below) else None
        t_touch = int(touch.ts.iloc[0]) if len(touch) else None
        y_x, hit_x = outcome(tt, cross, cts, tgt, None, r.x5k, t0101)
        if cross <= lim + 1e-9:
            case, y_late, hit_late = "cross", np.nan, None
        elif t_below is not None:
            case = "late"; y_late, hit_late = outcome(tt, lim, t_below, tgt, None, r.x5k, t0101)
        else:
            case, y_late, hit_late = "miss", np.nan, None
        rows.append(dict(date=d, ticker=r.ticker, pc_total=r.pc_total, dv60_med=r.dv60_med, ind=r.ind, ind_age=r.ind_age, live=r.live,
                         paired=r.paired, pre=r.pre, x5k=r.x5k, cross=cross, cross_s=(cts - t0) / 1e9, tgt=tgt, limit=lim,
                         case=case, below_s=None if t_below is None else (t_below - t0) / 1e9,
                         touch_s=None if t_touch is None else (t_touch - t0) / 1e9,
                         y_cross=y_x, hit_cross=hit_x, y_late=y_late, hit_late=hit_late))
    return pd.DataFrame(rows)


def md(df): return df.to_markdown(index=False, floatfmt=".2f")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    days = sorted(os.path.basename(p)[:10] for p in glob.glob(f"{IB}/*.ndjson"))
    days = [d for d in days if d not in HALF and os.path.exists(f"{TRADES}/{d}.parquet") and os.path.exists(f"{BARS}/{d}.parquet")]
    I = pd.concat([indications(d) for d in days], ignore_index=True)
    log(f"{len(days)} days ({days[0]} .. {days[-1]}), {len(I):,} names with an indication by 09:29:55")
    R = reference(I.ticker.unique(), days)
    I = I.merge(R, on=["ticker", "date"], how="inner")
    I["gap_ind"] = I.ind / I.pc_total - 1
    C0 = I[(I.gap_ind <= -0.03) & (I.gap_ind >= -0.60) & (I.pc_total >= 1) & (I.dv60_med >= 1e7)].copy()
    log(f"indicated gap ≤ −3 %, pc ≥ $1, dv60_med ≥ $10M: {len(C0):,}")
    G = pd.read_parquet(M["gauge"])[["date", "share_pre_late"]]
    parts = []
    for d, C in C0.groupby("date"):
        C = C.merge(bars(d, C.ticker.tolist()), on="ticker", how="left")
        S = sim_day(d, C)
        if len(S): parts.append(S)
        log(f"  {d}: {len(C)} candidates, {len(S)} Nasdaq with a cross")
    S = pd.concat(parts, ignore_index=True).merge(G, on="date", how="left")
    S["weak"] = S.share_pre_late >= 50
    S["gap_ind"] = S.ind / S.pc_total - 1
    S["gap_cross"] = S.cross / S.pc_total - 1
    S["mean"], S["pf1"] = score(S.gap_ind.values, S.weak.values, (S.ind / S.pre - 1).fillna(0).values)
    S["over"] = 100 * (S.cross / S.ind - 1)                            # the cross vs the indication (%)
    S.to_parquet(os.path.join(OUT, "sim.parquet"))

    # ⚠ IBKR sends tick 35 only when it CHANGES: an old last tick is a steady indication, not a stale one — what makes it
    # stale is the line cancelled before 09:29:55 (v1's rotation, 11-10 .. 12-04): `live`
    for name, F in [("ALL (indicated ≤ −3 %, Nasdaq, dv60 ≥ $10M), the line live at 09:29:55", S[S.live]),
                    ("…the line cancelled before 09:29:55 (a stale indication)", S[~S.live]),
                    ("MODEL B ≥ 0.5 % (v4's trades, no daily cap), live", S[S.live & (S["mean"] >= GATE)])]:
        print(f"\n## {name}: n {len(F):,} on {F.date.nunique()} days\n")
        if F.empty: continue
        q = F.over.quantile([0.1, 0.25, 0.5, 0.75, 0.9, 0.95, 0.99])
        print("the cross vs the indication (%): " + ", ".join(f"p{int(100 * k)} {v:+.2f}" for k, v in q.items()) +
              f"; the cross above the limit (+{100 * WIDTH:.1f} %): {(F.case != 'cross').mean():.1%}, above +0.25 %: {(F.over > 0.25).mean():.1%},"
              f" above +1 %: {(F.over > 1).mean():.1%}\n")
        rows = []
        for W, lab in [(3, "3 s"), (10, "10 s"), (60, "1 m"), (300, "5 m"), (1800, "to 10:00")]:
            late = (F.case == "late") & (F.below_s <= W)
            y = np.where(F.case == "cross", F.y_cross, np.where(late, F.y_late, 0.0))
            n_fill = int((F.case == "cross").sum() + late.sum())
            rows.append(dict(window=lab, filled=n_fill, at_cross=int((F.case == "cross").sum()), late=int(late.sum()),
                             missed=len(F) - n_fill, net_pct=y.sum(),
                             late_mean=F.y_late[late].mean() if late.any() else np.nan,
                             late_mean_if_cross=F.y_cross[late].mean() if late.any() else np.nan,
                             missed_mean_if_cross=F.y_cross[(F.case != "cross") & ~late].mean() if ((F.case != "cross") & ~late).any() else np.nan))
        print(f"the research assumption (every name at the cross): net {F.y_cross.sum():+.1f} % over {len(F)} trades, mean {F.y_cross.mean():+.2f} %;"
              f" the names the cross misses: {int((F.case != 'cross').sum())}, their mean at the cross {F.y_cross[F.case != 'cross'].mean():+.2f} %\n")
        print(md(pd.DataFrame(rows)), "\n")
        D = F[F.case != "cross"].sort_values("over", ascending=False)
        if len(D) and len(D) <= 45:
            print(md(D[["date", "ticker", "gap_ind", "gap_cross", "over", "ind_age", "case", "below_s", "touch_s", "y_cross", "y_late", "mean"]]), "\n")
    F = S[S.live]
    print("\n## the live lines: the share of crosses above the limit by its width\n")
    print(md(pd.DataFrame([dict(width=f"+{100 * w:.2f} %", above=(F.over > 100 * w).mean(), n=len(F)) for w in [0.0025, 0.005, 0.0075, 0.01, 0.015, 0.02]])))
    print("\n## the live lines by the indicated depth\n")
    F = F.assign(depth=pd.cut(-F.gap_ind, [0.03, 0.05, 0.07, 0.10, 1], labels=["−3…−5", "−5…−7", "−7…−10", "< −10"]))
    print(md(F.groupby("depth", observed=True).agg(n=("over", "size"), over_p50=("over", "median"), over_p90=("over", lambda x: x.quantile(0.9)),
                                                    above_limit=("over", lambda x: (x > 100 * WIDTH).mean())).reset_index()))
    log("done")
