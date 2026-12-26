r"""V2-56b: the price SLOPE and its ACCELERATION at the signal (flushfaderv2_accel.py) on the production book — the breakdown, the sign, a time
control, the slope × acceleration grid, and the SIZING harness (V2-55b's verbatim: the production design (V2-49's ten terms) + the candidate, each era
(2020-23 / 2024-26) predicted by the OTHER era's fit, multiplier clip [.125, 2], young × 0.8; Δ sized PF−1 vs production with a paired day bootstrap).
User 2026-12-26: "I'd be very interested in doing a breakdown on the acceleration feature on FlushFader first."
Run from research/:  python3 -u scripts/equity/flushfaderv2_accel_eval.py > data/flushfaderv2/accel/accel_eval.md 2> logs/flushfaderv2_accel_eval.log
"""
import json, duckdb, numpy as np, pandas as pd
BOOK = 'data/flushfaderv2/rshare153_apply/flushfaderv2_reference_book.parquet'
VS = 'data/flushfaderv2/accel/accel_trips.parquet'
COEF = 'models/flushfaderv2/v2_coefficients.json'
CREDIT, YOUNG_SCALE = 0.001, 0.8


def fit_logistic(X, y, it=60):
    b = np.zeros(X.shape[1])
    for _ in range(it):
        eta = X @ b; mu = 1 / (1 + np.exp(-eta)); w = mu * (1 - mu) + 1e-12
        bn = np.linalg.solve((X * w[:, None]).T @ X, (X * w[:, None]).T @ (eta + (y - mu) / w))
        if np.max(np.abs(bn - b)) < 1e-10: return bn
        b = bn
    return b
def fit_loglink(X, y, it=60):
    b = np.zeros(X.shape[1]); b[0] = np.log(y.mean())
    for _ in range(it):
        eta = X @ b; mu = np.exp(eta)
        bn = np.linalg.solve((X * mu[:, None]).T @ X, (X * mu[:, None]).T @ (eta + (y - mu) / mu))
        if np.max(np.abs(bn - b)) < 1e-10: return bn
        b = bn
    return b
def pf1(r): g, l = r[r > 0].sum(), -r[r < 0].sum(); return np.inf if l == 0 else g / l - 1
def zs(x):
    lo, hi = np.nanquantile(x, [0.01, 0.99]); c = np.clip(x, lo, hi); return np.nan_to_num((c - np.nanmean(c)) / np.nanstd(c))


con = duckdb.connect(); C = json.load(open(COEF))
B = con.execute(f"""SELECT b.*, v.* EXCLUDE (symbol, trade_date, signal_sec) FROM '{BOOK}' b
                    JOIN '{VS}' v ON v.symbol = b.symbol AND v.trade_date = b.trade_date::VARCHAR AND v.signal_sec = b.signal_sec
                    ORDER BY b.trade_date, b.symbol, b.signal_sec""").df()
R = (B.ret_exit.values + 2 * CREDIT / B.entry_px.values) * 100; WIN = R > 0
YR = B.trade_date.astype(str).str[:4].astype(int).values; young = B.young.values.astype(bool)
print(f"# V2-56 — the price slope and its acceleration on the production book\n\n{len(B):,} trades; book PF−1 {pf1(R):.3f}.\n")
cols = ['a_300', 'a_600', 's_300', 's_600']
print("## Spearman with the production terms and the clock\n")
print("| feature | median | p10 / p90 | vrate (20m) | s20 | volat | cusr | signal_sec | s_300 |\n|---|---|---|---|---|---|---|---|---|")
for c in cols:
    print(f"| {c} | {B[c].median():+.3f} | {B[c].quantile(.1):+.2f} / {B[c].quantile(.9):+.2f} | {B[c].corr(B.vrate, method='spearman'):+.3f} | "
          f"{B[c].corr(B.s20, method='spearman'):+.3f} | {B[c].corr(B.volat, method='spearman'):+.3f} | {B[c].corr(B.cusr_dn_k025, method='spearman'):+.3f} | "
          f"{B[c].corr(B.signal_sec, method='spearman'):+.3f} | {B[c].corr(B.s_300, method='spearman'):+.3f} |")
print()

# the realized table by quintile, beside the production model's prediction (a gap = something the model misses)
for c in cols:
    z = B[c].values; q = np.quantile(z, np.linspace(0, 1, 6)); band = np.clip(np.searchsorted(q, z, side='right') - 1, 0, 4)
    print(f"### {c} quintiles — realized PF−1 vs the production prediction\n")
    print("| quintile | range | n | PF−1 | 2020–23 | 2024–26 | predicted PF−1 (mean) | mean multiplier | sized PF−1 |\n|---|---|---|---|---|---|---|---|---|")
    for k in range(5):
        m = band == k
        print(f"| {k + 1} | [{q[k]:+.2f}, {q[k + 1]:+.2f}) | {m.sum():,} | {pf1(R[m]):.3f} | {pf1(R[m & (YR <= 2023)]):.3f} | {pf1(R[m & (YR > 2023)]):.3f} | "
              f"{B.pf1_model.values[m].mean():.3f} | {B.multiplier.values[m].mean():.3f} | {pf1(R[m] * B.multiplier.values[m]):.3f} |")
    print()

# the SIGN as a gate (volume already falling = the slope < 0): by year, raw and sized
print("## The sign — < 0 (the fall accelerating / the slope falling) vs ≥ 0 (decelerating), by year (PF−1; n)\n")
years = sorted(set(YR))
print("| feature | side | all | " + " | ".join(map(str, years)) + " |\n|---|---|---|" + "---|" * len(years))
for c in cols:
    for side, m in (('< 0', B[c].values < 0), ('≥ 0', B[c].values >= 0)):
        print(f"| {c} | {side} | {pf1(R[m]):.3f} ({m.sum():,}) | " + " | ".join(f"{pf1(R[m & (YR == y)]):.2f} ({(m & (YR == y)).sum()})" for y in years) + " |")
print()

# the time control for the 5m slope: quintile PF−1 inside time-of-day buckets
tb = pd.cut(B.signal_sec, [0, 36000, 39600, 46800, 86400], labels=['< 10:00', '10-11', '11-13', '≥ 13:00']).astype(str).values
z = B.a_300.values; q = np.quantile(z, np.linspace(0, 1, 6)); band = np.clip(np.searchsorted(q, z, side='right') - 1, 0, 4)
print("## TIME control — a_300 quintile PF−1 inside time-of-day buckets (n)\n")
print("| time | " + " | ".join(f"q{k + 1}" for k in range(5)) + " |\n|---|" + "---|" * 5)
for t in ['< 10:00', '10-11', '11-13', '≥ 13:00']:
    print(f"| {t} | " + " | ".join(f"{pf1(R[(tb == t) & (band == k)]):.3f} ({((tb == t) & (band == k)).sum()})" for k in range(5)) + " |")
print()

# the slope × acceleration grid (terciles), realized vs predicted
for W in (300, 600):
    ts = pd.qcut(B[f's_{W}'].rank(method='first'), 3, labels=['steep fall', 'mid', 'flat']).astype(str).values
    ta = pd.qcut(B[f'a_{W}'].rank(method='first'), 3, labels=['accelerating', 'steady', 'decelerating']).astype(str).values
    print(f"## s_{W} × a_{W} terciles — realized PF−1 / predicted (n)\n")
    print("| slope \\ acceleration | accelerating | steady | decelerating |\n|---|---|---|---|")
    for a in ('steep fall', 'mid', 'flat'):
        print(f"| {a} | " + " | ".join(f"{pf1(R[(ts == a) & (ta == b)]):.3f} / {B.pf1_model.values[(ts == a) & (ta == b)].mean():.3f} ({((ts == a) & (ta == b)).sum():,})"
                                       for b in ('accelerating', 'steady', 'decelerating')) + " |")
    print()

# the SIZING harness (V2-53/54b verbatim)
gb = B.gap_band.values
common = [np.ones(len(B)), gb == 1, gb == 2, np.log(np.clip(B.volat.values, *C['volat_clip_bp'])), B.rate600_fast.values,
          B.s_tier.values, B.dslo_flag.values, B.s20_z.values, B.cus_z.values, B.vrate_z.values]
Z = {f'{c} linear': zs(B[c].values) for c in cols} | {f'{c} < 0 flag': (B[c].values < 0) * 1.0 for c in ('a_300', 'a_600')}
def predict(Xm, f):
    bp = fit_logistic(Xm[f], WIN[f] * 1.0); bw = fit_loglink(Xm[f & WIN], R[f & WIN]); bl = fit_loglink(Xm[f & ~WIN], -R[f & ~WIN])
    p = 1 / (1 + np.exp(-(Xm @ bp))); return p * np.exp(Xm @ bw) / ((1 - p) * np.exp(Xm @ bl)) - 1, (bp, bw, bl)
def run(extra):
    Xm = np.column_stack(common + [Z[t] for t in extra]).astype(float); x = np.zeros(len(B)); bb = []
    for fm in (YR <= 2023, YR > 2023):
        app = ~fm; mm, b = predict(Xm, fm & ~young); mm = np.where(young, YOUNG_SCALE * mm, mm); bb.append(b)
        x[np.flatnonzero(app)] = (np.clip(mm, .125, 2.0) * R)[app]
    return x, bb
MODELS = {'production (V2-49)': []} | {f'+ {k}': [k] for k in Z}
X, BB = {}, {}
for n, t in MODELS.items(): X[n], BB[n] = run(t)
P = X['production (V2-49)']
ud, inv = np.unique(B.trade_date.values, return_inverse=True); rng = np.random.default_rng(20261226)
picks = np.stack([np.bincount(rng.integers(0, len(ud), len(ud)), minlength=len(ud))[inv] for _ in range(2000)]).astype(float)
def pfw(x): g = picks @ np.where(x > 0, x, 0); l = -(picks @ np.where(x < 0, x, 0)); return g / l - 1
pP = pfw(P)
print("## SIZING — out-of-sample sized PF−1 (each era predicted by the other's fit); Δ vs production, paired day bootstrap; "
      "the term's p / W / L × per unit (fit on 2020–23; fit on 2024–26)\n")
print("| model | all | " + " | ".join(map(str, years)) + " | Δ vs production [90 %] · share > 0 | Δ net units·% | term p / W / L |\n|---|---|" + "---|" * (len(years) + 3))
for n, x in X.items():
    d = pfw(x) - pP
    bt = '; '.join(' / '.join(f"{np.exp(b[-1]):.3f}" for b in bb) for bb in BB[n]) if MODELS[n] else ''
    print(f"| {n} | {pf1(x):.4f} | " + " | ".join(f"{pf1(x[YR == y]):.3f}" for y in years)
          + f" | {pf1(x) - pf1(P):+.4f} [{np.quantile(d, .05):+.4f}, {np.quantile(d, .95):+.4f}] · {100 * (d > 0).mean():.0f} % | {(x - P).sum():+,.0f} | {bt} |", flush=True)
