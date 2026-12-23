#!/usr/bin/env python3
r"""GF-107o (2026-12-23, user: "We have to think about the sizing for this system more … run all three") — the gap-up
short's units on the PRODUCTION book (GF-107l: Nasdaq stocks, rvol < 0.02, med_gap > 0, no carried SSR, the M3
de-biased indication's gap ≥ +10 %, LOO at the indication − 2 %, cover 11:00): (1) equal units, (2) a step 1 / 2 at
+20 %, (3) earnings × gap band (an Item 2.02 8-K accepted in (D−1 16:00, D 09:30], as GF-107f), vs the live gap / 10 %
cap 3 (and cap 2, L2's clip). Account %: 1 unit = 15 % of equity, ≤ 10 units a day. The earnings file ends 2026-11-10.
Run: python3 -u scripts/equity/gapfader_short_sizing.py > data/equity/gapfader/v4s/short_sizing.md"""
import io, contextlib, numpy as np, pandas as pd
src = open("scripts/equity/gapfader_short_noii.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(src)
def pfw(x, w=None):
    a = x if w is None else w * x; g, l = a[a > 0].sum(), -a[a < 0].sum(); return g / l if l > 0 else float("inf")
def trimw(x, w):
    k = x.rank(method="first") > int(len(x) * 0.05); return pfw(x[k], w[k])
pi = F.near25 * np.exp(F.pred_M3) / F.pc_total - 1
m = (F.rvol < 0.02) & F.strong & ~F.ssr_carried & (pi >= 0.10) & (F.cross_px >= F.near25 * 0.98)
B = F[m].copy(); B["g"] = pi[m]; B["yr"] = B.date.str[:4].astype(int); y = B.y_none_1100
# earnings, as GF-107f
E = pd.read_parquet("data/options/pead/earnings_md500k.parquet")[["ticker", "accept_et"]].drop_duplicates()
E["accept_et"] = pd.to_datetime(E.accept_et)
days = np.array(sorted(F.date.unique())); prev = dict(zip(days[1:], days[:-1]))
B["lo"] = pd.to_datetime(B.date.map(prev)) + pd.Timedelta(hours=16)
B["hi"] = pd.to_datetime(B.date) + pd.Timedelta(hours=9, minutes=30)
j = B.reset_index()[["index", "ticker", "lo", "hi"]].merge(E, on="ticker")
B["earn"] = B.index.isin(j[(j.accept_et > j.lo) & (j.accept_et <= j.hi)]["index"])
ERAS = (("2018–23", B.yr < 2024, 5.6), ("2024–26", B.yr >= 2024, 2.93))
print("# GF-107o — the gap-up short's sizing: equal, a step at +20 %, earnings × band\n")
print(f"production book: {len(B)} trades; earnings overnight {B.earn.mean():.0%} "
      f"(2018–23 {B[B.yr < 2024].earn.mean():.0%}, 2024–26 {B[B.yr >= 2024].earn.mean():.0%})\n")

print("## 3. earnings × gap band (equal units, mean % · PF · trimmed PF−1 · n)\n")
print("| band | 2018–23 earnings | 2018–23 no earnings | 2024–26 earnings | 2024–26 no earnings |\n|---|---|---|---|---|")
def cell(x):
    if len(x) == 0: return "—"
    s = x.sort_values(); t = pfw(s.iloc[int(len(s) * 0.05):]) - 1
    return f"{x.mean():+.2f} · {pfw(x):.2f} · {t:.2f} · {len(x)}"
for lo, hi in ((0.10, 0.12), (0.12, 0.15), (0.15, 0.20), (0.20, 9), (0.10, 9)):
    b = (B.g >= lo) & (B.g < hi); lab = "all ≥ +10 %" if hi > 1 and lo == 0.10 else f"+{lo:.0%}…{'' if hi > 1 else f'{hi:.0%}'}"
    print(f"| {lab} | " + " | ".join(cell(y[b & e & (B.earn == ea)]) for _, e, _ in ERAS for ea in (True, False)) + " |")

U = {
    "gap / 10 %, cap 3 (live engine)": (B.g / 0.10).clip(upper=3.0),
    "gap / 10 %, cap 2 (as L2 clips)": (B.g / 0.10).clip(upper=2.0),
    "1. equal: 1 unit": pd.Series(1.0, index=B.index),
    "2. step: 1, 2 from +20 %": np.where(B.g >= 0.20, 2.0, 1.0),
    "3a. earnings +15…20 % skipped, else 1": np.where(B.earn & (B.g >= 0.15) & (B.g < 0.20), 0.0, 1.0),
    "3b. earnings +15…20 % at ½, else 1": np.where(B.earn & (B.g >= 0.15) & (B.g < 0.20), 0.5, 1.0),
    "3c. earnings ½, no earnings 1": np.where(B.earn, 0.5, 1.0),
    "3d. earnings ½, no earnings 1, 2 from +20 %": np.where(B.earn, 0.5, 1.0) * np.where(B.g >= 0.20, 2.0, 1.0),
}
print("\n## The sizing rules (PF and trimmed PF−1 weighted by units; account % at 1 unit = 15 %, ≤ 10 units a day)\n")
print("| rule | mean units | PF 2018–23 | PF 2024–26 | trimmed PF−1 2018–23 | trimmed PF−1 2024–26 | acct % 2018–23 (/yr) | acct % 2024–26 (/yr) | per unit 2018–23 / 2024–26 | worst day 2024–26 |")
print("|---|---|---|---|---|---|---|---|---|---|")
for lab, u in U.items():
    u = pd.Series(np.asarray(u, dtype=float), index=B.index)
    tot = u.groupby(B.date).transform("sum"); w = 0.15 * u * np.minimum(1, 10 / tot.replace(0, np.nan)).fillna(0); a = w * y
    cells = []
    for nm, e, yrs in ERAS:
        cells.append((pfw(y[e], u[e]), trimw(y[e], u[e]) - 1, a[e].sum(), a[e].sum() / yrs, a[e].sum() / u[e & (u > 0)].mean() if (u[e] > 0).any() else np.nan))
    wd = a[B.yr >= 2024].groupby(B.date[B.yr >= 2024]).sum().min()
    print(f"| {lab} | {u[u > 0].mean():.2f} | {cells[0][0]:.2f} | {cells[1][0]:.2f} | {cells[0][1]:.2f} | {cells[1][1]:.2f} | "
          f"{cells[0][2]:+.1f} ({cells[0][3]:+.1f}) | {cells[1][2]:+.1f} ({cells[1][3]:+.1f}) | {cells[0][4]:+.1f} / {cells[1][4]:+.1f} | {wd:+.1f} |")
