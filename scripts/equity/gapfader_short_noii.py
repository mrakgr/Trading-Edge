#!/usr/bin/env python3
r"""GF-107l (2026-12-21) — the gap-up short's LOO on Nasdaq NOII (Databento XNAS.ITCH imbalance, gapfader_short_noii_download.py).
Per pool row (Nasdaq stocks, the cross gap ≥ +5 %, 2018-05 on): the last NOII message at or before 09:29:25 ET with a
near price > 0 → near (auct_interest_clr_price, the auction-only clearing price), far (cont_book_clr_price, with the
continuous book), ref, paired / imbalance shares + side; also the last one before 09:30:00.
  A  the indication vs the cross: z = ln(cross / ind) by the indicated gap (near, far, ref; 09:29:25 and 09:29:59)
  B  IBKR's tick 35 (the auction watch, 2026-11-19 … 12-07) vs NOII on the names both logged
  C  the de-bias (mirror of GF-105): z ~ 1 + up + down + li (+ strong); up = max(ln(ind / pre), 0), down =
     max(ln(pre / ind), 0), li = ln(gap_ind) — clipped to the fit's 1 / 99 %; validated leave-one-YEAR-out; the gate
     (gap ≥ +10 %) on the de-biased indication vs at the cross
  D  the LOO: a SELL SHORT limit at ind × (1 − w), decided at 09:29:25, fills AT THE CROSS when the cross ≥ the limit;
     the book (rvol < 0.02, med_gap > 0, no carried SSR; units = gap / 10 % cap 3, from the de-biased indication; ≤ 10 a day)
     vs research's (gated and sized at the cross); account % at 1 unit = 15 % of equity; cover 11:00.
    cd research && python3 -u scripts/equity/gapfader_short_noii.py > data/equity/gapfader/v4s/short_noii.md 2> logs/gapfader_short_noii_an.log
"""
import glob, json, os
import numpy as np, pandas as pd, duckdb
src = open("scripts/equity/gapfader_short_model.py").read()
exec(src[:src.index('print("# GF-107')])                    # ALL (stocks, gauges, eras), pf, cell
ET = "America/New_York"
X = ALL[(ALL.listing == "XNAS") & (ALL.date >= "2018-05-01") & (ALL.gap_cross >= 0.05)].copy()
CACHE = "data/equity/gapfader/v4s/noii_rows.parquet"
if os.path.exists(CACHE):
    N = pd.read_parquet(CACHE)
else:
    rows = []
    for d, g in X.groupby("date"):
        f = f"data/equity/gapfader/noii_up/{d}.parquet"
        if not os.path.exists(f): continue
        n = pd.read_parquet(f, columns=["ts_event", "symbol", "ref_price", "auct_interest_clr_price", "cont_book_clr_price",
                                        "paired_qty", "total_imbalance_qty", "side"])
        n = n[n.symbol.isin(set(g.ticker))]
        t = n.ts_event.dt.tz_convert(ET); sec = t.dt.hour * 3600 + t.dt.minute * 60 + t.dt.second + t.dt.microsecond / 1e6
        n = n.assign(sec=sec.values)
        for cut, tag in ((9 * 3600 + 29 * 60 + 25, "25"), (9 * 3600 + 30 * 60, "59")):
            m = n[(n.sec <= cut) & (n.auct_interest_clr_price > 0)].sort_values("sec").groupby("symbol").tail(1)
            for r in m.itertuples():
                rows.append(dict(date=d, ticker=r.symbol, tag=tag, near=r.auct_interest_clr_price, far=r.cont_book_clr_price,
                                 ref=r.ref_price, paired=r.paired_qty, imb=r.total_imbalance_qty, side=r.side, sec=r.sec))
    N = pd.DataFrame(rows); N.to_parquet(CACHE, index=False)
W = N.pivot_table(index=["date", "ticker"], columns="tag", values=["near", "far", "ref", "paired", "imb", "sec"], aggfunc="first")
W.columns = [f"{a}{b}" for a, b in W.columns]; W = W.reset_index()
side25 = N[N.tag == "25"].set_index(["date", "ticker"]).side.rename("side25")
X = X.merge(W, on=["date", "ticker"], how="left").merge(side25.reset_index(), on=["date", "ticker"], how="left")
X["has"] = X.near25 > 0
print("# GF-107l — the gap-up short's LOO on Nasdaq NOII (Databento XNAS.ITCH imbalance)\n")
print(f"pool rows (Nasdaq stocks, cross gap ≥ +5 %, 2018-05 …): {len(X):,}; with a near price by 09:29:25: {X.has.mean():.1%}\n")
X = X[X.has].copy()
for p in ("near", "far", "ref"):
    X[f"z_{p}"] = np.log(X.cross_px / X[f"{p}25"].where(X[f"{p}25"] > 0))
X["z_near59"] = np.log(X.cross_px / X.near59.where(X.near59 > 0))
X["gap_ind"] = X.near25 / X.pc_total - 1
X["band_ind"] = pd.cut(X.gap_ind, [-9, 0.05, 0.07, 0.10, 0.15, 0.25, 99], labels=["< +5", "+5…7", "+7…10", "+10…15", "+15…25", "≥ +25"])

print("## A. the indication vs the cross, z = ln(cross / ind) in % (median · mean · p10 · p90)\n")
print("| indicated gap (near) | n | near 09:29:25 | far 09:29:25 | ref 09:29:25 | near 09:29:59 | cross < ind (near) |\n|---|---|---|---|---|---|---|")
def q(z): z = z.dropna() * 100; return f"{z.median():+.2f} · {z.mean():+.2f} · {z.quantile(.1):+.2f} · {z.quantile(.9):+.2f}"
for b, g in X.groupby("band_ind", observed=True):
    print(f"| {b} | {len(g)} | {q(g.z_near)} | {q(g.z_far)} | {q(g.z_ref)} | {q(g.z_near59)} | {(g.z_near < 0).mean():.0%} |")
print(f"| all | {len(X)} | {q(X.z_near)} | {q(X.z_far)} | {q(X.z_ref)} | {q(X.z_near59)} | {(X.z_near < 0).mean():.0%} |\n")
print("by era (near 09:29:25):", {e: q(g.z_near) for e, g in X.groupby("era")}, "\n")
X["pos"] = np.log(X.near25 / X.pre)
print("by where the indication sits vs the pre-open price (LOO window 09:28-09:29), near 09:29:25:\n")
print("| ind vs pre | n | z |\n|---|---|---|")
for lo, hi, lab in ((-9, -0.01, "> 1 % below"), (-0.01, -0.002, "0.2-1 % below"), (-0.002, 0.002, "within ±0.2 %"), (0.002, 0.01, "0.2-1 % above"), (0.01, 9, "> 1 % above")):
    g = X[(X.pos >= lo) & (X.pos < hi)]; print(f"| {lab} | {len(g)} | {q(g.z_near)} |")

# B. IBKR tick 35 vs NOII
rows = []
for f in sorted(glob.glob("data/equity/gapfader/ibkr_live/*.ndjson")):
    d = os.path.basename(f)[:10]
    if d not in set(X.date): continue
    from datetime import datetime
    import zoneinfo
    cut = int(datetime.fromisoformat(f"{d}T09:29:25").replace(tzinfo=zoneinfo.ZoneInfo(ET)).timestamp() * 1e6)
    last = {}
    for line in open(f):
        if '"field":35' not in line: continue
        r = json.loads(line)
        if r["t_us"] <= cut and r.get("value") and r["value"] > 0: last[r["sym"]] = r["value"]
    for t, v in last.items(): rows.append(dict(date=d, ticker=t, ibkr=v))
Bk = pd.DataFrame(rows)
if len(Bk):
    Bk = Bk.merge(X[["date", "ticker", "near25", "far25", "ref25", "cross_px"]], on=["date", "ticker"])
    print(f"\n## B. IBKR tick 35 at 09:29:25 vs NOII ({len(Bk)} gap-up names both logged, 2026-11-19 … 12-07)\n")
    for p in ("near25", "far25", "ref25"):
        r = np.log(Bk.ibkr / Bk[p].where(Bk[p] > 0)).dropna() * 100
        print(f"- ln(IBKR / {p}): median {r.median():+.3f} %, |diff| < 0.05 % on {(r.abs() < 0.05).mean():.0%}, mean |diff| {r.abs().mean():.3f} %")
    print(f"- z vs IBKR: median {np.log(Bk.cross_px / Bk.ibkr).median() * 100:+.2f} %; vs NOII near {np.log(Bk.cross_px / Bk.near25).median() * 100:+.2f} %")

# C. the de-bias
X["up"] = np.log(X.near25 / X.pre).clip(lower=0); X["down"] = np.log(X.pre / X.near25).clip(lower=0)
X["li"] = np.log(X.gap_ind.clip(lower=0.005))
X["zw"] = X.z_near.clip(*X.z_near.quantile([0.01, 0.99]))
F = X[X.pre.notna() & (X.pre > 0)].copy()
CL = {c: tuple(F[c].quantile([0.01, 0.99])) for c in ("up", "down", "li")}
for c, (lo, hi) in CL.items(): F[c] = F[c].clip(lo, hi)
F["strong_f"] = F.strong.astype(float)
SPECS = {"M0 none": [], "M1 1": ["const"], "M2 1 + up + down": ["const", "up", "down"], "M3 M2 + li": ["const", "up", "down", "li"],
         "M4 M3 + strong": ["const", "up", "down", "li", "strong_f"]}
F["const"] = 1.0; F["yr"] = F.date.str[:4]
print("\n## C. the de-bias, leave-one-YEAR-out (target z_near winsorised 1/99 %)\n")
print("| model | z bias % | z MAE % | gate ≥ +10 % agrees | false pass | false fail | passes (cross 10 %+: {}) |\n|---|---|---|---|---|---|---|".format(int((F.gap_cross >= 0.10).sum())))
best = None
for nm, cols in SPECS.items():
    pred = pd.Series(0.0, index=F.index)
    if cols:
        for y, g in F.groupby("yr"):
            tr = F[F.yr != y]; b = np.linalg.lstsq(tr[cols].values, tr.zw.values, rcond=None)[0]
            pred.loc[g.index] = g[cols].values @ b
    err = F.z_near - pred; gi = F.near25 * np.exp(pred) / F.pc_total - 1
    gp, gt = gi >= 0.10, F.gap_cross >= 0.10
    print(f"| {nm} | {err.mean() * 100:+.3f} | {err.abs().mean() * 100:.3f} | {(gp == gt).mean():.1%} | {(gp & ~gt).sum()} | {(~gp & gt).sum()} | {gp.sum()} |")
    F[f"pred_{nm[:2]}"] = pred
cols = SPECS["M3 M2 + li"]; b = np.linalg.lstsq(F[cols].values, F.zw.values, rcond=None)[0]
print(f"\nM3 on all years: z = {b[0]:+.4f} {b[1]:+.4f} up {b[2]:+.4f} down {b[3]:+.4f} li; clips {json.dumps({k: [round(v, 4) for v in t] for k, t in CL.items()})}")
os.makedirs("models/gapfader", exist_ok=True)
json.dump(dict(note="GF-107l: the gap-up short's 09:29:25 Nasdaq NOII near price de-bias; z = ln(cross / near); "
               "up = max(ln(near / pre), 0), down = max(ln(pre / near), 0), li = ln(max(near / pc − 1, 0.005)), each clipped",
               coef=dict(const=b[0], up=b[1], down=b[2], li=b[3]), clip={k: list(t) for k, t in CL.items()}),
          open("models/gapfader/gf_short_debias.json", "w"), indent=1)

# D. the LOO book
S = pd.read_parquet("data/equity/gapfader/v4s/gapshort_borrow_signals.parquet")[["ticker", "date"]].astype({"date": str})
R = pd.read_parquet("data/equity/gapfader/v4s/gapshort_ssr.parquet")
sig = pd.read_parquet("data/equity/gapfader/v4s/gapshort_borrow_signals.parquet"); sig = sig[sig.rvol < 0.02].reset_index(drop=True)
sig = sig.join(R.set_index("id")[["ssr_carried"]]); sig["date"] = sig.date.astype(str)
F = F.merge(sig[["ticker", "date", "ssr_carried"]], on=["ticker", "date"], how="left")
F["ssr_carried"] = F.ssr_carried.fillna(False).astype(bool)   # ⚠ known only for rows with a ≥ +10 % cross gap
UNIT, CAP = 0.15, 10
def book(gate_gap, size_gap, fill, lab):
    m = (F.rvol < 0.02) & F.strong & ~F.ssr_carried & (gate_gap >= 0.10) & fill
    B = F[m].copy(); u = (size_gap[m] / 0.10).clip(upper=3.0)
    tot = u.groupby(B.date).transform("sum"); w = UNIT * u * np.minimum(1, CAP / tot); a = w * B.y_none_1100
    yr = B.date.str[:4].astype(int)
    e1, e2 = a[yr < 2024].sum(), a[yr >= 2024].sum()
    print(f"| {lab} | {len(B)} | {pf(B.y_none_1100):.2f} | {B.y_none_1100.mean():+.2f} | {e1:+.1f} | {e2:+.1f} ({e2 / 2.93:+.1f}/yr) |")
pi = F.near25 * np.exp(F.pred_M3) / F.pc_total - 1
print("\n## D. the LOO book (short at the cross; rvol < 0.02, med > 0, no carried SSR; units gap/10 % cap 3; cover 11:00)\n")
print("account %: 1 unit = 15 % of equity, ≤ 10 units a day; 2018-05 … 2023 / 2024 … 2026-12-04\n")
print("| variant | trades | PF | mean % | acct % 2018-23 | acct % 2024-26 |\n|---|---|---|---|---|---|")
book(F.gap_cross, F.gap_cross, pd.Series(True, index=F.index), "research: gated and sized at the cross, always filled")
book(F.gap_ind, F.gap_ind, pd.Series(True, index=F.index), "raw indication gate, always filled")
book(pi, pi, pd.Series(True, index=F.index), "M3 de-biased gate, always filled")
for w in (0.0, 0.005, 0.01, 0.015, 0.02, 0.03):
    fill = F.cross_px >= F.near25 * (1 - w)
    book(pi, pi, fill, f"M3 gate, LOO at ind − {w:.1%}")
    if w in (0.01, 0.02): book(F.gap_ind, F.gap_ind, fill, f"raw gate, LOO at ind − {w:.1%}")
G = F[(F.rvol < 0.02) & F.strong & (pi >= 0.10)]
print(f"\npaired shares at 09:29:25 on the M3-gated book: median {G.paired25.median():,.0f} sh = \\${(G.paired25 * G.near25).median():,.0f}; "
      f"p10 \\${(G.paired25 * G.near25).quantile(.1):,.0f}. A \\$1,200 unit (8k equity) is {1200 / (G.paired25 * G.near25).median():.1%} of the median paired value.")
