r"""GF-105 — DE-BIASING the 09:29:25 indication for v4's gate (user 2026-12-08: "Yes, we should de-bias it"). The LOO is decided
on IBKR's 09:29:25 auction price, which sits BELOW the cross (median +0.33 %, GF-104) — and the drift depends on where the
indication sits vs the pre-open price (more than 1 % below it: +0.80 %; at or above it: ~0). Uncorrected, model B sees a
deeper gap than the cross will print and admits names whose true mean is below the gate (GF-104: 3,695 gated vs 3,045).

PART 1 — the drift model, on the 616 live lines (GF-99; the cross from the tape, the indication = the last tick 35 at or
before 09:29:25, the pre-open price on the LOO window 09:28:00..09:29:00 from the 1s bars). Target z = ln(cross / ind).
  M0  none (z = 0)
  M1  the median z by the indicated depth (−3…−5, −5…−7, −7…−10, < −10 %)
  M2  OLS: z ~ 1 + short + rise + weak, short = max(ln(pre / ind), 0), rise = max(ln(ind / pre), 0)
  M3  M2 + li (ln of the indicated depth)
z winsorized at its 1 / 99 % for the fits. Validated LEAVE-ONE-DAY-OUT: the error of the predicted z, and the GATE: model B
(the LOO refit) on the de-biased indication vs on the cross itself — agreement and the error of the predicted mean.
The chosen model's coefficients → models/gapfader/gf_v4_debias.json.

PART 2 — GF-104 with CONDITIONAL draws (GF-104c): a pool row's drift is drawn from the live lines whose pre-open price sat
alike against THEIR cross (u = ln(pre / cross) in quintile bins of the live lines), so the dependence the de-bias uses is
in the draws. ind = cross / exp(z); the gate on (raw | M1 | chosen) de-biased ind; the LOO at the RAW ind × (1 + width)
fills at the cross when the cross ≤ it. 50 draws a row; the drift ×1 and ×1.5 (z scaled).
    cd research && python3 -u scripts/equity/gapfader_v4_debias.py > logs/gapfader_v4_debias.log 2>&1; echo exit $?
"""
import json, os, sys
import numpy as np, pandas as pd, duckdb
sys.path.insert(0, "scripts/equity")
os.environ.setdefault("GF_MODEL", "models/gapfader/gf_v4_loo_coefficients.json")
os.environ.setdefault("GF_POOL", "data/equity/gapfader/v4c/pool.parquet")
import gapfader_v4_noise as N

OUT = "data/equity/gapfader/v4fill"
K, PRE_GATE = 50, 0.10


def live_lines():
    """the 616 live lines: date, ticker, cross, pc_total, the 09:29:25 indication, the LOO-window pre, weak, y"""
    S = pd.read_parquet(os.path.join(OUT, "sim.parquet")); S = S[S.live]
    G = pd.read_parquet(N.M["gauge"])[["date", "share_pre_late"]]
    rows = []
    for d, g in S.groupby("date"):
        cut = N.ns_at(d, 9 * 3600 + 29 * 60 + 25) // 1000
        last, subs, logged = {}, {}, False
        for line in open(f"data/equity/gapfader/ibkr_live/{d}.ndjson"):
            if '"subscribed"' in line:
                r = json.loads(line); logged = True
                if r["t_us"] <= cut: subs[r["sym"]] = r["subscribed"]
                continue
            if '"field":35' not in line: continue
            r = json.loads(line)
            if r["t_us"] <= cut and r.get("value") and r["value"] > 0: last[r["sym"]] = r["value"]
        con = duckdb.connect(); con.register("g", g[["ticker"]])
        V = con.execute(f"""SELECT ticker,
                sum(vwap * volume) FILTER (bucket >= 34080 AND bucket < 34140) / nullif(sum(volume) FILTER (bucket >= 34080 AND bucket < 34140), 0) px_1m,
                arg_max(vwap::DOUBLE, bucket) FILTER (bucket >= 14400 AND bucket < 34140) px_last
            FROM read_parquet('data/intraday_1s_slim/{d}.parquet') WHERE ticker IN (SELECT ticker FROM g) AND volume > 0 GROUP BY ticker""").df()
        pre = dict(zip(V.ticker, V.px_1m.fillna(V.px_last)))
        for r in g.itertuples():
            if r.ticker in last and (not logged or subs.get(r.ticker, False)) and pre.get(r.ticker, 0) > 0:
                rows.append(dict(date=d, ticker=r.ticker, cross=r.cross, pc=r.pc_total, ind=last[r.ticker], pre=pre[r.ticker], y=r.y_cross))
    L = pd.DataFrame(rows).merge(G, on="date", how="left")
    L["weak"] = L.share_pre_late >= 50
    return L


def raw_feats(ind, pre, pc, weak):
    lr = np.log(pre / ind)
    li = np.log(np.maximum(-(ind / pc - 1), 0.005))
    return np.column_stack([np.ones_like(lr), np.maximum(lr, 0), np.maximum(-lr, 0), weak.astype(float), li])


# ⭐ the inputs CLIPPED to the fit's 1 / 99 % (2026-12-08: a −60 % indication against a −10 % pre-open would otherwise
# predict +18 %; the fit saw a shortfall up to 5 %): shortfall, rise, li — as model B clips its own
CLIP_COLS = (1, 2, 4)


def clip_bounds(X):
    return {c: (float(np.quantile(X[:, c], 0.01)), float(np.quantile(X[:, c], 0.99))) for c in CLIP_COLS}


def feats(ind, pre, pc, weak, bounds):
    X = raw_feats(ind, pre, pc, weak)
    for c, (lo, hi) in bounds.items(): X[:, c] = np.clip(X[:, c], lo, hi)
    return X


DEPTH = [-1.0, -0.10, -0.07, -0.05, -1e-9]


def depth_bin(gap):
    return np.digitize(gap, DEPTH[1:-1])          # 0: < −10 %, 1: −10…−7, 2: −7…−5, 3: −5…−3 (and shallower)


class Model:
    def __init__(self, kind): self.kind = kind
    def fit(self, L):
        z = np.clip(L.z.values, *np.quantile(L.z.values, [0.01, 0.99]))
        if self.kind == "M1":
            b = depth_bin((L.ind / L.pc - 1).values); self.med = {k: np.median(z[b == k]) if (b == k).sum() >= 5 else np.median(z) for k in range(4)}
        elif self.kind in ("M2", "M3"):
            self.bounds = clip_bounds(raw_feats(L.ind.values, L.pre.values, L.pc.values, L.weak.values))
            X = feats(L.ind.values, L.pre.values, L.pc.values, L.weak.values, self.bounds)[:, : (4 if self.kind == "M2" else 5)]
            self.beta = np.linalg.lstsq(X, z, rcond=None)[0]
        return self
    def predict(self, ind, pre, pc, weak):
        if self.kind == "M0": return np.zeros_like(ind)
        if self.kind == "M1": return np.vectorize(self.med.get)(depth_bin(ind / pc - 1))
        X = feats(ind, pre, pc, weak, self.bounds)[:, : (4 if self.kind == "M2" else 5)]
        return X @ self.beta


def gate_mean(ind, pre, pc, weak):
    return N.score(ind / pc - 1, weak, ind / pre - 1)


if __name__ == "__main__":
    # ------------------------------------------------------------------ PART 1
    L = live_lines(); L["z"] = np.log(L.cross / L.ind)
    print(f"# GF-105 — de-biasing the 09:29:25 indication\n\n{len(L)} live lines on {L.date.nunique()} days; z = ln(cross / ind): "
          f"median {100 * L.z.median():+.3f} %, mean {100 * L.z.mean():+.3f} %\n")
    true_m = gate_mean(L.cross.values, L.pre.values, L.pc.values, L.weak.values)
    true_g = true_m >= N.GATE
    res = []
    for kind in ["M0", "M1", "M2", "M3"]:
        zhat = np.full(len(L), np.nan)
        for d in L.date.unique():
            tr, te = (L.date != d).values, (L.date == d).values
            m = Model(kind).fit(L[tr])
            zhat[te] = m.predict(L.ind.values[te], L.pre.values[te], L.pc.values[te], L.weak.values[te])
        ind_d = L.ind.values * np.exp(zhat)
        mh = gate_mean(ind_d, L.pre.values, L.pc.values, L.weak.values)
        gh = mh >= N.GATE
        e = 100 * (L.z.values - zhat)
        res.append(dict(model=kind, z_bias_pct=e.mean(), z_mae_pct=np.abs(e).mean(), z_medae_pct=np.median(np.abs(e)),
                        gate_agree=(gh == true_g).mean(), false_pass=int((gh & ~true_g).sum()), false_fail=int((~gh & true_g).sum()),
                        passes=int(gh.sum()), mean_err=np.mean(mh - true_m)))
    print(f"leave-one-day-out (the gate at the cross passes {int(true_g.sum())} of {len(L)}):\n")
    print(pd.DataFrame(res).to_markdown(index=False, floatfmt=".3f"), "\n")
    fits = {k: Model(k).fit(L) for k in ["M1", "M2", "M3"]}
    print(f"M2 on all days: β [1, short, rise, weak] = {np.round(fits['M2'].beta, 5).tolist()}")
    print(f"M3 on all days: β [1, short, rise, weak, li] = {np.round(fits['M3'].beta, 5).tolist()}")
    print(f"M1 medians by depth (< −10, −10…−7, −7…−5, −5…−3 %): {[round(100 * fits['M1'].med[k], 3) for k in range(4)]} %\n")
    R = pd.DataFrame(res).set_index("model")
    choice = "M2" if R.loc["M2", "z_mae_pct"] <= min(R.loc["M1", "z_mae_pct"], R.loc["M3", "z_mae_pct"]) else min(["M1", "M3"], key=lambda k: R.loc[k, "z_mae_pct"])
    print(f"the chosen model (the lowest LODO MAE of M1–M3): {choice}\n")
    json.dump({"model": choice, "what": "z = ln(cross / the 09:29:25 IBKR auction price); the gate scores ind × exp(z)",
               "features": ["1", "max(ln(pre/ind), 0)", "max(ln(ind/pre), 0)", "weak", "ln(max(-gap_ind, 0.005))"],
               "pre": "1s VWAP 09:28:00..09:29:00 (else the last premarket bar)",
               "beta": fits[choice].beta.tolist() if choice != "M1" else None,
               "clip": {["", "shortfall", "rise", "", "li"][c]: list(b) for c, b in fits[choice].bounds.items()} if choice != "M1" else None,
               "depth_medians": {str(k): v for k, v in fits["M1"].med.items()} if choice == "M1" else None,
               "fit": f"{len(L)} live lines, {L.date.min()} .. {L.date.max()}"},
              open("models/gapfader/gf_v4_debias.json", "w"), indent=1)

    # ------------------------------------------------------------------ PART 2
    P = N.pool(); C = P[P.m_cross >= PRE_GATE].reset_index(drop=True)
    n = len(C)
    L["u"] = np.log(L.pre / L.cross)
    edges = np.quantile(L.u, [0.2, 0.4, 0.6, 0.8])
    Lb = np.digitize(L.u.values, edges)
    pools = [L.z.values[Lb == k] for k in range(5)]
    Cu = np.log(C.pre.values / C.cross_px.values); Cb = np.digitize(Cu, edges)
    rng = np.random.default_rng(20261208)
    Z = np.empty((n, K))
    for k in range(5):
        m = Cb == k
        Z[m] = rng.choice(pools[k], (m.sum(), K))
    print(f"## GF-104c — the LOO with conditional draws (live z by u = ln(pre / cross) quintile: medians "
          f"{[round(100 * np.median(p), 3) for p in pools]} %)\n")
    cross = C.cross_px.values[:, None]; pre = C.pre.values[:, None]; pc = C.pc_total.values[:, None]
    weak = np.repeat(C.weak.values[:, None], K, 1); y = C.y.values[:, None]
    era24 = (C.date >= "2024").values
    ref = C[C.m_cross >= N.GATE]
    def pf(v):
        v = v[np.isfinite(v) & (v != 0)]; g, l = v[v > 0].sum(), -v[v < 0].sum(); return g / l if l > 0 else np.inf
    print(f"research (the gate at the cross, all at the cross): {len(ref)} trades, net {ref.y.sum():+.0f} %, PF {pf(ref.y.values):.2f}; "
          f"2024–26 {ref.y[ref.date >= '2024'].sum():+.0f} %, PF {pf(ref.y[ref.date >= '2024'].values):.2f}\n")
    rows = []
    for scale in (1.0, 1.5):
        ind = cross / np.exp(scale * Z)
        for gate_kind in ["raw", "M1", choice] if choice != "M1" else ["raw", "M1"]:
            if gate_kind == "raw": ig = ind
            else:
                zh = fits[gate_kind].predict(ind.ravel(), np.repeat(pre, K, 1).ravel(), np.repeat(pc, K, 1).ravel(), weak.ravel()).reshape(n, K)
                ig = ind * np.exp(zh)
            m = N.score(ig / pc - 1, weak, ig / pre - 1)
            gated = (m >= N.GATE) & (ig / pc - 1 <= -0.03)
            for w in (0.015, 0.02):
                lim = N.on_grid_buy(ind * (1 + w))
                fill = gated & (cross <= lim + 1e-9)
                Y = np.where(fill, y, 0.0)
                nets = Y.sum(0); n24 = Y[era24].sum(0)
                pfs = [pf(Y[:, k][fill[:, k]]) for k in range(K)]; p24 = [pf(Y[era24][:, k][fill[era24][:, k]]) for k in range(K)]
                rows.append(dict(drift=f"×{scale:g}", gate=gate_kind, width=f"+{100 * w:g} %", gated=gated.sum() / K, filled=fill.sum() / K,
                                 net=nets.mean(), net_p5=np.quantile(nets, 0.05), net_p95=np.quantile(nets, 0.95), pf=np.mean(pfs),
                                 per_fill=nets.mean() / max(fill.sum() / K, 1), net_2426=n24.mean(), pf_2426=np.mean(p24)))
    print(pd.DataFrame(rows).to_markdown(index=False, floatfmt=".2f"))
