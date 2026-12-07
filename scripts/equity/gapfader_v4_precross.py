r"""GF-103 — the DAY limit's EXPOSURE BEFORE THE CROSS, and late fills from the QUOTES (user 2026-12-07: "LOOs cannot be
filled before the auction and the day limit orders could. What we should be checking is both for tape fills and whether
the quotes go below our orders. ... If the ask went below our order we should count that as a fill").

GF-99/100 counted only prints, only after the cross. Here the order is assumed LIVE in the pre-market book from its
placement (09:29:55 + 0.5 s) — the worst case: Lightspeed's DAY limit on NSDQ may instead be held for the open (untested).
It is placed at min(the indication × 1.005, the ask − 1 tick) on the standing NBBO (no sane quote: not placed — the
Oms's cap). From the placement on, the order FILLS AT ITS LIMIT at the first of:
  * a sane NBBO quote (0 < bid < ask) whose ASK is at or below the limit (a seller crossing our bid), or
  * a lit print (exchange ≠ 4, the fill sims' exclusions, not the opening print itself) strictly below the limit;
before the cross print = a PRE-CROSS fill (at the limit, not the cross); the cross at or below the limit = filled AT THE
CROSS (what the cross leaves); else after the cross within W (3 s from 09:30:00 + the cross's own lag) = LATE at the limit.
The outcome from the entry: GF-87's rule (the target set at the cross; the lit shares above it counted from max(the fill,
09:30:01)).

Two sets:
  LIVE   GF-99's 616 lines live at 09:29:55 (the real IBKR indication); quotes fetched here (Massive REST 09:29:50 .. 09:30:30)
  POOL   GF-100's draws (50 a row) on the 2,700 trades gated at the cross; GF-101's quote and print caches (from 09:29:30)
Out: data/equity/gapfader/v4fill/precross_live.parquet, precross_pool.parquet; the tables to stdout.
    cd research && python3 -u scripts/equity/gapfader_v4_precross.py > logs/gapfader_v4_precross.log 2>&1; echo exit $?
"""
import json, math, os, sys, time, urllib.request
from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool
import numpy as np, pandas as pd, duckdb
sys.path.insert(0, "scripts/equity")
import gapfader_v4_noise as N

T0 = time.time()
def log(*a): print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)
OUT = "data/equity/gapfader/v4fill"
QL = os.path.join(OUT, "precross_quotes2")               # the LIVE set's quotes, from 09:29:30 (the Oms subscribes the list then)
QP = os.path.join(OUT, "after_cross", "quotes")           # the POOL's (GF-101)
PP = os.path.join(OUT, "after_cross", "prints")
EXCL_FILL = "[2, 7, 10, 13, 20, 21, 22, 29, 32, 52, 53, 8, 15, 19]::UTINYINT[]"
PLACE, W = 9 * 3600 + 29 * 60 + 55.5, 3.0
WIDTH = float(os.environ.get("GF_WIDTH", "0.005"))          # the limit = the indication × (1 + this)
ALWAYS = os.environ.get("GF_ALWAYS_PLACE", "0") == "1"   # placed without a quote (the cap from another source, e.g. IBKR's bid / ask)
PRE = os.environ.get("GF_PRE", "any")                     # "nasdaq": GF-103b's pre-cross rule; "none": no exposure (it only crosses)
SUF = ("_always" if ALWAYS else "") + {"nasdaq": "_nasdaq", "none": "_none"}.get(PRE, "") + ("" if WIDTH == 0.005 else f"_w{WIDTH:g}")
KEY = json.load(open(os.path.expanduser("~/.config/massive/credentials")))["massive_api_key"]


def fetch(job):
    t, d = job
    path = os.path.join(QL, f"{t}_{d}.parquet")
    if os.path.exists(path): return
    url = (f"https://api.massive.com/v3/quotes/{t}?timestamp.gte={N.ns_at(d, 9 * 3600 + 29 * 60 + 30)}"
           f"&timestamp.lt={N.ns_at(d, 9 * 3600 + 30 * 60 + 30)}&limit=50000&sort=timestamp&order=asc")
    rows = []
    while url:
        for a in range(5):
            try:
                r = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"Authorization": f"Bearer {KEY}"}), timeout=120)); break
            except Exception:
                if a == 4: print(f"  FAILED {t} {d}", flush=True); return
                time.sleep(2 * (a + 1))
        rows += [(q.get("sip_timestamp"), q.get("bid_price"), q.get("ask_price")) for q in r.get("results", [])]
        url = r.get("next_url")
    pd.DataFrame(rows, columns=["ts", "bid", "ask"]).to_parquet(path + ".tmp", index=False); os.replace(path + ".tmp", path)


def prints(d, tickers, lo):
    con = duckdb.connect(); con.execute("SET memory_limit='1500MB'")
    lst = ", ".join(f"'{s}'" for s in sorted(tickers))
    return con.execute(f"""SELECT ticker, sip_timestamp ts, price, size::DOUBLE size, exchange FROM read_parquet('data/bulk/trades/{d}.parquet')
        WHERE ticker IN ({lst}) AND sip_timestamp >= {N.ns_at(d, lo)} AND sip_timestamp < {N.ns_at(d, 9 * 3600 + 30 * 60 + 30)}
          AND exchange <> 4 AND size > 0 AND NOT list_has_any(coalesce(conditions, []::UTINYINT[]), {EXCL_FILL})
          AND NOT list_contains(coalesce(conditions, []::UTINYINT[]), 16::UTINYINT)
          AND NOT list_contains(coalesce(conditions, []::UTINYINT[]), 17::UTINYINT) ORDER BY ticker, ts""").df()


def first_fill(qts, qb, qa, pts, ppx, lim, t_from, t_to, pex=None, rule="any"):
    """the first time in [t_from, t_to) a sane ask is at or below `lim` or a lit print is below it; None.
    rule "nasdaq" (the pre-cross window, GF-103b): only NASDAQ's own prints (exchange 12) AT OR BELOW the limit — Nasdaq
    runs its extended-hours continuous session for a symbol until that symbol's cross (the Form T prints, condition 12,
    between 09:30:00 and the cross) — and no quote test"""
    tq = np.inf
    if rule == "any":
        m = (qts >= t_from) & (qts < t_to) & (qb > 0) & (qa > qb) & (qa <= lim + 1e-9)
        if m.any(): tq = qts[m][0]
    tp = np.inf
    if rule == "nasdaq":
        m = (pts >= t_from) & (pts < t_to) & (pex == 12) & (ppx <= lim + 1e-9)
    else:
        m = (pts >= t_from) & (pts < t_to) & (ppx < lim - 1e-9)
    if m.any(): tp = pts[m][0]
    t = min(tq, tp)
    return (None, None) if not np.isfinite(t) else (int(t), "ask" if tq <= tp else "print")


def outcome(r, e, te, pts, ppx, psz, t0101):
    before = psz[(pts >= t0101) & (pts < te) & (ppx > r.tgt)].sum()
    hit = (r.lit_above - before) >= math.ceil(1500.0 / e)
    return (100 * (r.tgt / e - 1) if hit else 100 * (r.x5k / e - 1)) - 100 * 0.004 / e


def sim(r, ind, Q, Pq):
    """(case, entry, y, how) for one name and one indication; Q: (ts, bid, ask) arrays; Pq: (ts, price, size) arrays"""
    d = r.date
    qts, qb, qa = Q; pts, ppx, psz, pex = Pq
    tpl = N.ns_at(d, PLACE); t0101 = N.ns_at(d, 34201)
    st = np.nonzero(qts <= tpl)[0]
    tk = 0.01 if ind >= 1 else 0.0001
    lim = float(N.on_grid_buy(np.array([ind * (1 + WIDTH)]))[0])
    if len(st) == 0:
        if not ALWAYS: return "not placed", np.nan, 0.0, "no quote since 09:29:30"
    elif not (0 < qb[st[-1]] < qa[st[-1]]):
        if not ALWAYS: return "not placed", np.nan, 0.0, "locked / crossed / one-sided"
    else:
        lim = min(lim, round(qa[st[-1]] - tk, 4))
    cts = int(r.cross_ts)
    if PRE == "none":
        t, how = None, None
    elif PRE == "nasdaq":    # GF-103b: until its OWN cross, Nasdaq's own prints at or below the limit (Nasdaq trades the symbol in
        t, how = first_fill(qts, qb, qa, pts, ppx, lim, tpl, cts, pex, "nasdaq")   # extended hours up to its cross)
    else:                  # GF-103a: before 09:30:00, any venue's print below the limit or the NBBO ask at or below it
        t, how = first_fill(qts, qb, qa, pts, ppx, lim, tpl, min(cts, N.ns_at(d, 34200)))
    if t is not None:
        return "pre-cross", lim, outcome(r, lim, t, pts, ppx, psz, t0101), how
    if r.cross_px <= lim + 1e-9:
        return "cross", r.cross_px, r.y, ""
    t, how = first_fill(qts, qb, qa, pts, ppx, lim, cts + 1, N.ns_at(d, 34200 + W) + (cts - N.ns_at(d, 34200)))
    if t is not None:
        return "late", lim, outcome(r, lim, t, pts, ppx, psz, t0101), how
    return "missed", np.nan, 0.0, ""


PX = os.path.join(OUT, "precross_tape")


def pool_tape(job):
    d, g = job
    path = os.path.join(PX, f"{d}.parquet")
    if os.path.exists(path): return
    prints(d, g.ticker, 9 * 3600 + 29 * 60 + 30).to_parquet(path + ".tmp"); os.replace(path + ".tmp", path)


def pf(v):
    v = v[v != 0]; g, l = v[v > 0].sum(), -v[v < 0].sum(); return g / l if l > 0 else np.inf


def table(R, w=None):
    w = np.ones(len(R)) if w is None else w
    rows = []
    for c in ["pre-cross", "cross", "late", "missed", "not placed"]:
        m = (R.case == c).values
        rows.append(dict(case=c, share=w[m].sum() / w.sum(), mean_y=np.average(R.y[m], weights=w[m]) if m.any() else np.nan,
                         same_at_the_cross=np.average(R.y_cross[m], weights=w[m]) if m.any() else np.nan,
                         limit_vs_cross_pct=np.average(100 * (R.entry[m] / R.cross[m] - 1), weights=w[m]) if c == "pre-cross" and m.any() else np.nan))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    os.makedirs(QL, exist_ok=True)
    # ---------------------------------------------------------------- LIVE
    S = pd.read_parquet(os.path.join(OUT, "sim.parquet")); S = S[S.live].reset_index(drop=True)
    with ThreadPoolExecutor(8) as ex: list(ex.map(fetch, list(zip(S.ticker, S.date))))
    log(f"LIVE: {len(S)} names, quotes fetched")
    # the pool's fields GF-87's outcome needs, from the tape: cross_ts, lit_above (09:30:01..10:00, > tgt)
    rows = []
    for d, g in S.groupby("date"):
        P = prints(d, g.ticker, 9 * 3600 + 29 * 60 + 50)
        con = duckdb.connect(); con.execute("SET memory_limit='1500MB'")
        lst = ", ".join(f"'{s}'" for s in g.ticker)
        X = con.execute(f"""SELECT ticker, arg_max(sip_timestamp, size) cross_ts FROM read_parquet('data/bulk/trades/{d}.parquet')
            WHERE ticker IN ({lst}) AND exchange = 12 AND list_contains(conditions, 16::UTINYINT) GROUP BY ticker""").df()
        g = g.merge(X, on="ticker")
        L = con.execute(f"""SELECT ticker, sip_timestamp ts, price, size::DOUBLE size FROM read_parquet('data/bulk/trades/{d}.parquet')
            WHERE ticker IN ({lst}) AND sip_timestamp >= {N.ns_at(d, 34201)} AND sip_timestamp < {N.ns_at(d, 36000)} AND exchange <> 4
              AND size > 0 AND NOT list_has_any(coalesce(conditions, []::UTINYINT[]), {EXCL_FILL})""").df()
        for r in g.itertuples():
            q = pd.read_parquet(os.path.join(QL, f"{r.ticker}_{d}.parquet")) if os.path.exists(os.path.join(QL, f"{r.ticker}_{d}.parquet")) else pd.DataFrame(columns=["ts", "bid", "ask"])
            q = q.dropna()
            p = P[P.ticker == r.ticker]
            la = L[(L.ticker == r.ticker) & (L.price > r.tgt)]["size"].sum()
            o = SimpleNamespace(date=d, cross_ts=r.cross_ts, cross_px=r.cross, tgt=r.tgt, lit_above=la, x5k=r.x5k, y=r.y_cross)
            case, e, y, how = sim(o, r.ind, (q.ts.values, q.bid.values, q.ask.values), (p.ts.values, p.price.values, p["size"].values, p.exchange.values))
            rows.append(dict(date=d, ticker=r.ticker, case=case, entry=e, y=y, how=how, y_cross=r.y_cross, cross=r.cross,
                             over=r.over, mean=getattr(r, "mean", np.nan)))
    R = pd.DataFrame(rows); R.to_parquet(os.path.join(OUT, f"precross_live{SUF}.parquet"))
    print(f"\n## LIVE lines (616, the real 09:29:55 indication; the order live in the pre-market book 09:29:55.5 .. 09:30:00)\n")
    print(table(R).to_markdown(index=False, floatfmt=".3f"))
    pc = R[R.case == "pre-cross"]
    print(f"\npre-cross fills: by {pc.how.value_counts().to_dict()}; not placed: {R[R.case == "not placed"].how.value_counts().to_dict()}; the limit above the cross: median {np.median(100 * (pc.entry / pc.cross - 1)):+.2f} %"
          f"; net: the live model {R.y.sum():+.1f} % vs held for the open {R.y_cross.where(R.case != 'missed', 0).sum():+.1f} % (not the same rule) vs all at the cross {R.y_cross.sum():+.1f} %")

    # ---------------------------------------------------------------- POOL
    P0 = N.pool(); B = P0[P0.m_cross >= N.GATE].reset_index(drop=True)
    S2 = pd.read_parquet(os.path.join(OUT, "sim.parquet")); S2 = S2[S2.live]
    shallow, deep = S2.over.values[S2.gap_ind > -0.07] / 100, S2.over.values[S2.gap_ind <= -0.07] / 100
    rng = np.random.default_rng(20261207); K = 50
    B = B.reset_index(drop=True)
    over = np.where((B.gap_cross <= -0.07).values[:, None], rng.choice(deep, (len(B), K)), rng.choice(shallow, (len(B), K)))
    ind = B.cross_px.values[:, None] / (1 + over)
    m = N.score(ind / B.pc_total.values[:, None] - 1, np.repeat(B.weak.values[:, None], K, 1), ind / B.pre.values[:, None] - 1)
    gated = (m >= N.GATE) & (ind / B.pc_total.values[:, None] - 1 <= -0.03)
    os.makedirs(PX, exist_ok=True)
    with Pool(4) as pl: list(pl.imap_unordered(pool_tape, list(B.groupby("date"))))
    out = []
    for d, g in B.groupby("date"):
        pp = os.path.join(PX, f"{d}.parquet")
        P = pd.read_parquet(pp) if os.path.exists(pp) else pd.DataFrame(columns=["ticker", "ts", "price", "size", "exchange"])
        for i in g.index:
            r = B.loc[i]
            qp = os.path.join(QP, f"{r.ticker}_{d}.parquet")
            if not os.path.exists(qp): continue
            q = pd.read_parquet(qp).dropna(); p = P[P.ticker == r.ticker]
            Q = (q.ts.values, q.bid.values, q.ask.values); Pq = (p.ts.values, p.price.values, p["size"].values.astype(float), p.exchange.values)
            for k in np.nonzero(gated[i])[0]:
                case, e, y, how = sim(r, ind[i, k], Q, Pq)
                out.append(dict(date=d, ticker=r.ticker, k=k, case=case, entry=e, y=y, how=how, y_cross=r.y, cross=r.cross_px))
    R = pd.DataFrame(out); R.to_parquet(os.path.join(OUT, f"precross_pool{SUF}.parquet"))
    print(f"\n## POOL (the 2,700 gated at the cross, 50 noisy indications each; {len(R):,} gated draws; the order live pre-market)\n")
    for lab, s in [("all", np.ones(len(R), bool)), ("ex 2020", ~R.date.str.startswith("2020").values), ("2024–26", (R.date >= "2024").values)]:
        X = R[s]
        print(f"### {lab}: the live-pre-market model net {X.y.sum() / K:+.1f} % a draw, PF {pf(X.y.values):.2f}; all filled at the cross"
              f" {X.y_cross.sum() / K:+.1f} %, PF {pf(X.y_cross.values):.2f}\n")
        print(table(X).to_markdown(index=False, floatfmt=".3f"), "\n")
    pc = R[R.case == "pre-cross"]
    print(f"pre-cross fills: by {pc.how.value_counts().to_dict()}; not placed: {R[R.case == "not placed"].how.value_counts().to_dict()}; the limit above the cross: median {np.median(100 * (pc.entry / pc.cross - 1)):+.2f} %")
    log("done")
