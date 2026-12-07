r"""GF-101 — v4 entered AFTER the cross with a RATCHETED MAKER, vs the cross (user 2026-12-07: "how would buying after the
cross do? We could try using ratchet maker orders that get raised every 3s for comparison. I know that buying after the
cross didn't do well with the original GapFader, but that one was built under faulty assumptions to begin with").

The trades: the production model's gate AT THE CROSS (the pool rows of GF-100 at model B ≥ 0.5 % on the cross: 2,700) —
after the cross the decision can use the cross itself, so there is no indication noise and no winner's curse (GF-100).
The entry: from the cross print + 0.216 s (the fills sims' latency), flushfader_entry_sim.run (the §S49ap / GF-68 engine,
unchanged): the plain maker at the bid capped at C0 = the cross rounded up until the first step, then the NBBO STEP (every
STEP s without a fill, one tick past max(our price, the visible bid), never onto the ask, never above C1) — the Oms's
RatchetRthCapped. Fill models: lit (any lit print at or below our price), queue (behind the displayed size at our price).
The entry window ends at 09:40; what is unfilled then is not bought. \$1,500 a trade (GF-87's target size), whole shares.
The outcome per filled share: GF-87's rule from the entry (tgt set at the cross; the lit shares above tgt counted from
max(the fill, 09:30:01) to 10:00 ≥ ceil(\$1,500 / entry) → tgt, else the \$5k VWAP from 10:00), minus 0.40c/sh; maker
fills credit +0.20c/sh, taken shares pay 0.30c (the fee sims'). A trade's y = its filled share of \$1,500 × y_per_share.

Phases (resumable; run from research/):
    python -u scripts/equity/gapfader_v4_after_cross.py --phase quotes > logs/gapfader_v4_ac_quotes.log 2>&1; echo exit $?
    python -u scripts/equity/gapfader_v4_after_cross.py --phase prints > logs/gapfader_v4_ac_prints.log 2>&1; echo exit $?
    python -u scripts/equity/gapfader_v4_after_cross.py --phase sim > logs/gapfader_v4_ac_sim.log 2>&1; echo exit $?
"""
import argparse, json, math, os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool
import numpy as np, pandas as pd, duckdb

ap = argparse.ArgumentParser()
ap.add_argument("--phase", required=True, choices=("quotes", "prints", "sim"))
ap.add_argument("--workers", type=int, default=8)
args = ap.parse_args()
sys.path.insert(0, "scripts/equity")
import gapfader_v4_noise as N
_argv = sys.argv; sys.argv = [_argv[0], "--out", "/tmp/unused"]
from flushfader_entry_sim import run, NBBO_STEP, JOIN                # its argparse runs at import: given a dummy --out
sys.argv = _argv

T0 = time.time()
def log(*a): print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)
OUT = "data/equity/gapfader/v4fill/after_cross"
LO, HI = 9 * 3600 + 29 * 60 + 30, 9 * 3600 + 40 * 60              # 09:29:30 .. 09:40:00
NOTIONAL, LAT = 1500.0, 0.216
EXCL_FILL = "[2, 7, 10, 13, 20, 21, 22, 29, 32, 52, 53, 8, 15, 19]::UTINYINT[]"
KEY = None


def book():
    P = N.pool()
    return P[P.m_cross >= N.GATE].sort_values(["date", "ticker"]).reset_index(drop=True)


def fetch(r):
    path = os.path.join(OUT, "quotes", f"{r.ticker}_{r.date}.parquet")
    if os.path.exists(path): return 0
    url = (f"https://api.massive.com/v3/quotes/{r.ticker}?timestamp.gte={N.ns_at(r.date, LO)}&timestamp.lt={N.ns_at(r.date, HI)}"
           f"&limit=50000&sort=timestamp&order=asc")
    rows = []
    try:
        while url:
            for attempt in range(5):
                try:
                    d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"Authorization": f"Bearer {KEY}"}), timeout=120)); break
                except Exception as e:
                    if attempt == 4: raise RuntimeError(f"{r.ticker} {r.date}: {type(e).__name__}")
                    time.sleep(2 * (attempt + 1))
            rows += [(q.get("sip_timestamp"), q.get("bid_price"), q.get("bid_size"), q.get("ask_price"), q.get("ask_size")) for q in d.get("results", [])]
            url = d.get("next_url")
    except Exception as e:
        print(f"  FAILED {e}", flush=True); return -1
    pd.DataFrame(rows, columns=["ts", "bid", "bid_size", "ask", "ask_size"]).to_parquet(path + ".tmp", index=False)
    os.replace(path + ".tmp", path)
    return 1


def prints_day(job):
    d, g = job
    path = os.path.join(OUT, "prints", f"{d}.parquet")
    if os.path.exists(path): return d
    con = duckdb.connect(); con.execute("SET memory_limit='1500MB'"); con.execute("SET threads=2")
    lst = ", ".join(f"'{s}'" for s in sorted(g.ticker.unique()))
    con.execute(f"""COPY (SELECT ticker, sip_timestamp ts, price, size::DOUBLE size, exchange <> 4 AS lit
        FROM read_parquet('data/bulk/trades/{d}.parquet') WHERE ticker IN ({lst})
          AND sip_timestamp >= {N.ns_at(d, LO)} AND sip_timestamp < {N.ns_at(d, HI)}
          AND size > 0 AND NOT list_has_any(coalesce(conditions, []::UTINYINT[]), {EXCL_FILL})
          AND NOT list_contains(coalesce(conditions, []::UTINYINT[]), 16::UTINYINT)
        ORDER BY ticker, ts) TO '{path}.tmp' (FORMAT parquet)""")
    con.close(); os.replace(path + ".tmp", path)
    return d


# (name, mode, C1, step) — trig = step (the first step after STEP s), est False (the NBBO step reads max(ours, the bid))
RULES = [("maker at the bid (no step), C0", JOIN, "C0", 0.0)]
for st in (3.0, 5.0, 10.0):
    for c in ("s+50bp", "s+100bp", "s+200bp"):
        RULES.append((f"nbbo-step {st:g}s · {c}", NBBO_STEP, c, st))
FM = ["lit", "queue"]


def sim_day(job):
    d, g = job
    P = pd.read_parquet(os.path.join(OUT, "prints", f"{d}.parquet"))
    midnight = N.ns_at(d, 0); out = []
    for r in g.itertuples():
        rec = dict(date=d, ticker=r.ticker, cross=r.cross_px, y_cross=r.y, m_cross=r.m_cross)
        qp = os.path.join(OUT, "quotes", f"{r.ticker}_{d}.parquet")
        Q = pd.read_parquet(qp).dropna() if os.path.exists(qp) else pd.DataFrame()
        Q = Q[(Q.bid > 0) & (Q.ask > 0) & (Q.ask > Q.bid)] if len(Q) else Q
        if len(Q) == 0: rec["err"] = "no quotes"; out.append(rec); continue
        if Q.bid_size.median() < 50: Q = Q.assign(bid_size=Q.bid_size * 100, ask_size=Q.ask_size * 100)
        T = P[P.ticker == r.ticker]
        fs = (T.ts.values - midnight) / 1e9; qs = (Q.ts.values - midnight) / 1e9
        et = np.concatenate([np.zeros(len(qs), np.int8), np.ones(len(fs), np.int8)]); ets = np.concatenate([qs, fs]); o = np.lexsort((et, ets))
        et, ets = et[o], ets[o]; z = np.zeros(len(fs))
        eb = np.concatenate([Q.bid.values, z])[o]; ebs = np.concatenate([Q.bid_size.values.astype(float), z])[o]
        ea = np.concatenate([Q.ask.values, z])[o]; eas = np.concatenate([Q.ask_size.values.astype(float), z])[o]
        ep = np.concatenate([np.zeros(len(qs)), T.price.values])[o]; es = np.concatenate([np.zeros(len(qs)), T["size"].values])[o]
        elit = np.concatenate([np.zeros(len(qs), np.bool_), T.lit.values.astype(np.bool_)])[o]
        s0 = (r.cross_ts - midnight) / 1e9
        qi = np.flatnonzero((et == 0) & (ets <= s0 + LAT))
        if len(qi) == 0:                                   # no standing quote yet: the first one after
            qi = np.flatnonzero(et == 0)[:1]
            if len(qi) == 0: rec["err"] = "no quote"; out.append(rec); continue
            s0 = max(s0, ets[qi[0]] - LAT)
        j = qi[-1]; bid0, bsz0, ask0, asz0 = eb[j], ebs[j], ea[j], eas[j]
        i0 = int(np.searchsorted(ets, s0 + LAT, side="right"))
        tk = 0.01 if r.cross_px >= 1 else 0.0001
        c0 = math.ceil(r.cross_px / tk - 1e-6) * tk
        C1 = {"C0": c0, "s+50bp": max(c0, math.ceil(r.cross_px * 1.005 / tk - 1e-6) * tk),
              "s+100bp": max(c0, math.ceil(r.cross_px * 1.01 / tk - 1e-6) * tk),
              "s+200bp": max(c0, math.ceil(r.cross_px * 1.02 / tk - 1e-6) * tk)}
        n = float(max(1, math.floor(NOTIONAL / r.cross_px)))
        t0101 = N.ns_at(d, 34201); tsP, pxP, szP = T.ts.values, T.price.values, T["size"].values
        litP = T.lit.values
        rec["n"] = n
        for name, mode, c, st in RULES:
            for k, fm in enumerate(FM):
                fmi = 0 if fm == "lit" else 1
                got, cost, tf, tkn = run(et, ets, eb, ebs, ea, eas, ep, es, elit, i0, s0 + LAT, float(HI), c0, C1[c],
                                         st if st > 0 else -1.0, mode, False, False, st, 10**6, True, tk, n, fmi, LAT,
                                         bid0, bsz0, ask0, asz0)
                key = f"{name}|{fm}"
                if got <= 0:
                    rec["f_" + key] = 0.0; rec["y_" + key] = 0.0; rec["t_" + key] = np.nan; continue
                e = cost / got; tf_ns = midnight + int(tf * 1e9)
                before = szP[(tsP >= t0101) & (tsP < tf_ns) & litP & (pxP > r.tgt)].sum()
                hit = (r.lit_above - before) >= math.ceil(1500.0 / e)
                y = (100 * (r.tgt / e - 1) if hit else 100 * (r.x5k / e - 1)) - 100 * 0.004 / e
                fee = 100 * (0.0020 * (got - tkn) - 0.0030 * tkn) / got / e
                rec["f_" + key] = got / n; rec["y_" + key] = (got / n) * (y + fee); rec["t_" + key] = tf - s0
                rec["e_" + key] = 100 * (e / r.cross_px - 1)
        out.append(rec)
    return pd.DataFrame(out)


if __name__ == "__main__":
    B = book()
    log(f"{len(B):,} trades (model B ≥ {N.GATE} % at the cross) on {B.date.nunique():,} days; phase {args.phase}")
    if args.phase == "quotes":
        os.makedirs(os.path.join(OUT, "quotes"), exist_ok=True)
        KEY = json.load(open(os.path.expanduser("~/.config/massive/credentials")))["massive_api_key"]
        todo = [r for r in B.itertuples() if not os.path.exists(os.path.join(OUT, "quotes", f"{r.ticker}_{r.date}.parquet"))]
        log(f"quotes: fetching {len(todo):,}")
        with ThreadPoolExecutor(args.workers) as ex:
            for i, _ in enumerate(ex.map(fetch, todo)):
                if (i + 1) % 250 == 0: log(f"  fetched {i + 1:,}/{len(todo):,}")
    elif args.phase == "prints":
        os.makedirs(os.path.join(OUT, "prints"), exist_ok=True)
        with Pool(4) as pl:
            for i, _ in enumerate(pl.imap_unordered(prints_day, list(B.groupby("date"))), 1):
                if i % 100 == 0: log(f"  prints {i:,}")
    else:
        with Pool(6) as pl:
            R = pd.concat(pl.map(sim_day, list(B.groupby("date"))), ignore_index=True)
        R.to_parquet(os.path.join(OUT, "sim.parquet"))
        ok = R[R["err"].isna()] if "err" in R else R
        log(f"simulated {len(ok):,} of {len(R):,}")
        def pf(v):
            g, l = v[v > 0].sum(), -v[v < 0].sum(); return g / l if l > 0 else np.inf
        era = np.where(ok.date < "2024-01-01", "2016–23", "2024–26")
        print("\n## GF-101 — after the cross: the ratcheted maker vs the cross (the same trades; y in % of \\$1,500)\n")
        rows = [dict(rule="AT THE CROSS (research)", fm="—", filled=len(ok), part=0, mean_fill=1.0, entry_vs_cross_bp=0.0,
                     med_s=0.0, net=ok.y_cross.sum(), pf=pf(ok.y_cross.values),
                     net_1623=ok.y_cross[era == "2016–23"].sum(), net_2426=ok.y_cross[era == "2024–26"].sum(),
                     pf_2426=pf(ok.y_cross[era == "2024–26"].values))]
        for name, *_ in RULES:
            for fm in FM:
                k = f"{name}|{fm}"; f = ok["f_" + k]; y = ok["y_" + k]
                rows.append(dict(rule=name, fm=fm, filled=int((f >= 1).sum()), part=int(((f > 0) & (f < 1)).sum()),
                                 mean_fill=f.mean(), entry_vs_cross_bp=100 * (ok["e_" + k] * f).sum() / max(f.sum(), 1e-9),
                                 med_s=ok["t_" + k].median(), net=y.sum(), pf=pf(y[f > 0].values),
                                 net_1623=y[era == "2016–23"].sum(), net_2426=y[era == "2024–26"].sum(), pf_2426=pf(y[(era == "2024–26") & (f > 0)].values)))
        print(pd.DataFrame(rows).to_markdown(index=False, floatfmt=".2f"))
        best = "nbbo-step 3s · s+100bp"
        for fm in FM:
            k = f"{best}|{fm}"; f = ok["f_" + k]
            print(f"\n{best} · {fm}: the trades NOT filled (f = 0): {int((f == 0).sum())}, their y at the cross mean {ok.y_cross[f == 0].mean():+.2f} %"
                  f" (all {ok.y_cross.mean():+.2f} %); the filled: at the cross {ok.y_cross[f > 0].mean():+.2f} %, after it {(ok['y_' + k][f > 0] / f[f > 0]).mean():+.2f} %")
        yr = ok.date.str[:4]
        print("\n### by year (nbbo-step 3s · s+100bp)\n")
        print(pd.DataFrame({"cross": ok.y_cross.groupby(yr).sum(), "lit": ok[f"y_{best}|lit"].groupby(yr).sum(),
                            "queue": ok[f"y_{best}|queue"].groupby(yr).sum(), "n": ok.y_cross.groupby(yr).size()}).round(1).to_markdown())
    log("done")
