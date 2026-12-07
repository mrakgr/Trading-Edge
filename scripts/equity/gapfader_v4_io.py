"""GF-102 — v4 as a Nasdaq IMBALANCE-ONLY (IO) buy (user 2026-12-07: "Let's also consider the Imbalance Only orders ...
they are exactly what we want and they cannot be picked off"). Nasdaq (openclose_faqs): an IO order executes ONLY in the
Opening Cross ("not at risk for execution prior to market open"), may not be updated or cancelled, is cancelled after the
cross if unexecuted, and "IO orders to buy priced more aggressively than the 9:30 a.m. Nasdaq bid are adjusted to the
Nasdaq bid prior to the execution of the Cross" — so it fills only if the cross prints AT OR BELOW the Nasdaq bid.
Proxy for the Nasdaq bid: the NBBO bid standing just before the cross print (Massive REST quotes, GF-101's cache). The
2,700 trades gated at the cross. Filled: the cross < the bid (an order priced through the clearing price fills in full);
at the bid: the queue decides (reported apart); above: no fill. y = the pool's (entry at the cross).
    cd research && python3 -u scripts/equity/gapfader_v4_io.py > logs/gapfader_v4_io.log 2>&1; echo exit $?
"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, "scripts/equity")
import gapfader_v4_noise as N
Q = "data/equity/gapfader/v4fill/after_cross/quotes"

def pf(v):
    g, l = v[v > 0].sum(), -v[v < 0].sum(); return g / l if l > 0 else np.inf

P = N.pool(); B = P[P.m_cross >= N.GATE].reset_index(drop=True)
rows = []
for r in B.itertuples():
    p = os.path.join(Q, f"{r.ticker}_{r.date}.parquet")
    bid = ask = np.nan; age = np.nan
    if os.path.exists(p):
        q = pd.read_parquet(p).dropna()
        q = q[(q.ts < r.cross_ts) & (q.bid > 0)]
        if len(q): bid, ask, age = q.bid.iloc[-1], q.ask.iloc[-1], (r.cross_ts - q.ts.iloc[-1]) / 1e9
    rows.append(dict(date=r.date, ticker=r.ticker, cross=r.cross_px, y=r.y, bid=bid, ask=ask, age=age))
R = pd.DataFrame(rows)
R["rel"] = 100 * (R.cross / R.bid - 1)
R["case"] = np.select([R.bid.isna(), R.cross < R.bid - 1e-9, abs(R.cross - R.bid) <= 1e-9], ["no bid", "below", "at"], "above")
R.to_parquet("data/equity/gapfader/v4fill/io.parquet")
print(f"{len(R):,} trades; the bid standing before the cross: age p50 {R.age.median():.1f} s, p90 {R.age.quantile(0.9):.1f} s\n")
print("the cross vs that bid (%): " + ", ".join(f"p{int(100 * k)} {v:+.2f}" for k, v in R.rel.quantile([0.1, 0.25, 0.5, 0.75, 0.9]).items()) + "\n")
era = np.where(R.date.str.startswith("2020"), "2020", np.where(R.date < "2024-01-01", "2016–23 ex 2020", "2024–26"))
out = []
for lab, s in [("all", np.ones(len(R), bool)), ("2016–23 ex 2020", era == "2016–23 ex 2020"), ("2020", era == "2020"), ("2024–26", era == "2024–26")]:
    X = R[s]
    for case in ["below", "at", "above", "no bid"]:
        Z = X[X.case == case]
        out.append(dict(era=lab, case=case, n=len(Z), share=len(Z) / len(X), mean_y=Z.y.mean(), net=Z.y.sum(), pf=pf(Z.y.values)))
    out.append(dict(era=lab, case="ALL (at the cross)", n=len(X), share=1.0, mean_y=X.y.mean(), net=X.y.sum(), pf=pf(X.y.values)))
    F = X[X.case.isin(["below", "at"])]
    out.append(dict(era=lab, case="IO filled (below + at)", n=len(F), share=len(F) / len(X), mean_y=F.y.mean(), net=F.y.sum(), pf=pf(F.y.values)))
print(pd.DataFrame(out).to_markdown(index=False, floatfmt=".2f"))
