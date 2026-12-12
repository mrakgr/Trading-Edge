#!/usr/bin/env python3
r"""ShortSnoozer §S56s — the last-hour move as a SIZE on the short cells, and §S54's capped linear model (user 2026-12-12: "What about
ShortSnoozer?" after LongSnoozer's 1×→2× move sizing was adopted). Data: §S54's short population (data/equity/snoozer_linear_short.parquet;
FIT 2016-08 → 2022-12, TEST 2023 →; r = the short's overnight return %).
  (B) cells × (1 + a (clip(move, 8, H) − 8) / (H − 8)), H = 15 / 20 / 30, a = 1 (≤ 2×)
  (A) cells sized by §S54's model PF−1, capped at 2 or 3 units
    cd research && python3 scripts/equity/snoozer_move_clip_short.py > data/equity/snoozer_move_clip_short.md
"""
import numpy as np, pandas as pd
D = pd.read_parquet('data/equity/snoozer_linear_short.parquet'); fit = (D.date < '2023-01-01').values
C = D.in_cells.values; w = D.weight.fillna(0).values; mv = D.chg60k59.abs().values * 100


def pf(x): x = np.asarray(x); l = -x[x < 0].sum(); return np.inf if l == 0 else x[x > 0].sum() / l


def st(u, em):
    s = C & em & (u > 0); x = D.r.values[s] * u[s]; srt = np.sort(x)[::-1]
    return f"+{x.sum() / u[s].sum():.2f} % · {pf(x):.2f} ({pf(srt[3:]):.2f})"


ks = D.k.values[fit & (D.k.values > 0)].mean()
V = {'the cells (S50 weights)': w}
for H in (15, 20, 30): V[f'(B) cells × 1→2× by the move in [8, {H}]'] = w * (1 + (np.clip(mv, 8, H) - 8) / (H - 8))
for cap in (2, 3): V[f'(A) cells × the model PF−1, ≤ {cap} units'] = np.clip(D.k.values / ks, 0, cap)
print('# ShortSnoozer — move sizing and the capped model on the cells (per unit · PF (w/o top 3))\n')
print('| sizing | fit 2016-22 | TEST 2023-26 | years per unit > cells (all) |\n|---|---|---|---|')
yrs = D.date.dt.year.values
for nm, u in V.items():
    beat = sum(((D.r.values * u)[C & (yrs == y)].sum() / max(u[C & (yrs == y)].sum(), 1e-9)) > ((D.r.values * w)[C & (yrs == y)].sum() / max(w[C & (yrs == y)].sum(), 1e-9)) for y in np.unique(yrs[C]))
    print(f'| {nm} | {st(u, fit)} | {st(u, ~fit)} | {beat} / {len(np.unique(yrs[C]))} |')
print('\nthe book by the move (n · mean % · PF): ' + ' · '.join(f"{lo}-{hi} %: {int(((mv > lo) & (mv <= hi) & C).sum())} · {D.r.values[(mv > lo) & (mv <= hi) & C].mean():+.2f} · {pf(D.r.values[(mv > lo) & (mv <= hi) & C]):.2f}"
                                                             for lo, hi in ((8, 10), (10, 12), (12, 15), (15, 20), (20, 30), (30, 999))))
