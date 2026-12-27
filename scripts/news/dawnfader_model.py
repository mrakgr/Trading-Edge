#!/usr/bin/env python3
r"""DawnFader's PRODUCTION SIZING MODEL (2026-12-27, the user's decisions of §49bl–§49br). FlushFader's harness (pm_ewma_fit.py: logistic P(win), log-link mean
win / loss, PF−1 = p W / ((1 − p) L) − 1, the size = clip(PF−1, 0.125, 2)) fitted on ALL the reference book's DawnFader setups (mc = 0, busted days out) with
the decided rules: the decision price ≥ \$1 (§49bq), AH = D's final EWMA ≥ +20 % over D's close (§49bq), one model per group, the terms
    dist = ln(the decision price / D's EWMA), dv = ln(1 + dv20), volat = ln(volat_20m), r = the anchor's volume ratio (§49bl / §49bm),
each clipped to the fit's 1 / 99 % and standardised by the clipped mean / sd; a missing term (volat before its first slots) is 0 after standardising.
⚠ y = the reference book's y180 (the exits up to 2026-12-27: the up-halt from 11:00 / 15:00); the decided exits (§49br: + V30 · BAR 11:00, out 13:00) differ
on the legs open past 11:00 by ~+0.03 % a leg — not refitted.
Writes models/dawnfader/dawnfader_coefficients.json (the terms' clip / standardisation, the three betas per group, 200 pins per group: inputs → p, W, L, mean %,
PF−1, size) and prints the out-of-sample check (odd / even years, 2016–23 → 2024–26) on the same rules.
    cd research && python3 scripts/news/dawnfader_model.py > data/news/ah_spikers/dawnfader_model.md 2> logs/news_dawnfader_model.log"""
import json, os
import numpy as np, pandas as pd
src = open('scripts/news/dawnfader_ref_report.py').read(); exec(src[:src.index("for c in range(0, 181, 60)")])
_f = open('scripts/news/pm_ewma_fit.py').read(); exec(_f[_f.index('def fit_logistic('):_f.index('TERMS = [')])
DF = X[ok(180) & (X.nn180 == 0)].copy()
DF['p_dec'] = DF.px * (1 + DF.ret180 / 100)
DF = DF[DF.p_dec >= 1.0].copy()
DF['grp'] = np.where(DF.ewma / DF.close >= 1.2, 'AH', 'PM')
TERMS = ['dist', 'dv', 'volat', 'r']
def raw(Z): return {'dist': np.log(Z.p_dec / Z.ewma).to_numpy(), 'dv': np.log1p(Z.dv20.to_numpy(float)), 'volat': np.log(Z.volat.to_numpy(float)), 'r': Z.r.to_numpy(float)}
def scaler(x, f):
    lo, hi = np.nanquantile(x[f], [0.01, 0.99]); c = np.clip(x[f], lo, hi); return float(lo), float(hi), float(np.nanmean(c)), float(np.nanstd(c))
def apply(x, s):
    lo, hi, mu, sd = s; return np.nan_to_num((np.clip(x, lo, hi) - mu) / sd)
def fit(Z, f):
    rw = raw(Z); R = Z.y180.to_numpy(); WIN = R > 0
    sc = {t: scaler(rw[t], f) for t in TERMS}
    Xm = np.column_stack([np.ones(len(Z))] + [apply(rw[t], sc[t]) for t in TERMS])
    bp = fit_logistic(Xm[f], WIN[f] * 1.0); bw = fit_loglink(Xm[f & WIN], R[f & WIN]); bl = fit_loglink(Xm[f & ~WIN], -R[f & ~WIN])
    return sc, bp, bw, bl
def score(Z, m):
    sc, bp, bw, bl = m; rw = raw(Z)
    Xm = np.column_stack([np.ones(len(Z))] + [apply(rw[t], sc[t]) for t in TERMS])
    p = 1 / (1 + np.exp(-(Xm @ bp))); W = np.exp(Xm @ bw); L = np.exp(Xm @ bl)
    pf1 = p * W / ((1 - p) * L) - 1
    return p, W, L, p * W - (1 - p) * L, pf1, np.clip(pf1, 0.125, 2.0)

print('# DawnFader\'s production sizing model\n')
print(f'{len(DF):,} setups (the \\$1 floor; mc = 0, busted days out), AH = the final EWMA ≥ +20 % over the close: AH {(DF.grp == "AH").sum():,} · PM {(DF.grp == "PM").sum():,}.\n')
print('Out of sample (sized PF; flat in brackets):\n\n| group | odd / even years | 2016–23 → 2024–26 |\n|---|---|---|')
OUT = {'model': 'DawnFader — the sizing model (FlushFader\'s harness; research dawnfader_results.md §49bl / §49bm / §49bq)',
       'fit': 'all the reference book\'s DawnFader setups 2020-09 .. 2026-12 (mc = 0, busted days out, the decision price >= $1)',
       'group': 'AH = D\'s final EWMA (09:30-20:00, 30-min half-life, at 20:00) >= 1.20 x D\'s close; else PM',
       'terms': ['intercept'] + TERMS,
       'term_defs': {'dist': 'ln(the decision price / D\'s EWMA)', 'dv': 'ln(1 + dv20): the 20-min-half-life $ EWMA x ln 2 at the anchor',
                     'volat': 'ln(volat_20m) at the anchor (bp; FlushFader\'s: 30-bar slot VWAPs from the day\'s first bar, |ln V_k / V_k-1|, the bias-corrected EWMA, half-life 40 slots)',
                     'r': 'the anchor\'s volume ratio: the 60 s-half-life share EWMA / its max over the previous 20 min'},
       'standardise': 'x -> (clip(x, lo, hi) - mean) / sd; a missing (NaN) term -> 0',
       'pf1': 'p W / ((1 - p) L) - 1', 'mean_pct': 'p W - (1 - p) L (W, L in % of the leg)', 'size': 'clip(pf1, 0.125, 2)', 'groups': {}}
rng = np.random.default_rng(20261227); DETAIL = []
for g in ('AH', 'PM'):
    Z = DF[DF.grp == g].reset_index(drop=True); YR = Z.yr.to_numpy(); R = Z.y180.to_numpy(); cells = []
    for FS in ([(YR % 2 == 1, YR % 2 == 0), (YR % 2 == 0, YR % 2 == 1)], [(YR <= 2023, YR >= 2024)]):
        sz = np.full(len(Z), np.nan); app = np.zeros(len(Z), bool)
        for f, a in FS:
            sz[a] = score(Z, fit(Z, f))[5][a]; app |= a
        cells.append(f'{pf((R * sz)[app]):.3f} ({pf(R[app]):.3f})')
    print(f'| {g} | ' + ' | '.join(cells) + ' |')
    m = fit(Z, np.ones(len(Z), bool)); sc, bp, bw, bl = m
    p, W, L, mean, pf1, size = score(Z, m); rw = raw(Z)
    pin_i = rng.choice(len(Z), size=min(200, len(Z)), replace=False)
    OUT['groups'][g] = {'n': int(len(Z)), 'flat_pf': float(pf(R)), 'mean_leg_pct': float(R.mean()),
                        'scale': {t: dict(zip(('lo', 'hi', 'mean', 'sd'), sc[t])) for t in TERMS},
                        'beta_p': bp.tolist(), 'beta_W': bw.tolist(), 'beta_L': bl.tolist(),
                        'pins': [{'ticker': Z.ticker[i], 'day1': Z.day1[i], 'p_dec': float(Z.p_dec[i]), 'ewma': float(Z.ewma[i]), 'dv20': float(Z.dv20[i]),
                                  'volat': (None if not np.isfinite(Z.volat[i]) else float(Z.volat[i])), 'r': float(Z.r[i]),
                                  'p': float(p[i]), 'W': float(W[i]), 'L': float(L[i]), 'mean_pct': float(mean[i]), 'pf1': float(pf1[i]), 'size': float(size[i])} for i in pin_i]}
    pr = DETAIL.append
    pr(f'\n**{g}, the full fit** ({len(Z):,} setups, flat PF {pf(R):.3f}, mean {R.mean():+.2f} %): in-sample sized PF {pf(R * size):.3f}; the size p10 / p50 / p90 '
          f'{np.quantile(size, .1):.2f} / {np.quantile(size, .5):.2f} / {np.quantile(size, .9):.2f}; at the cap 2: {(size >= 2).mean():.0%}, at the floor 0.125: {(size <= 0.125).mean():.0%}\n')
    pr('| term | lo | hi | mean | sd | β p | β W | β L |\n|---|---|---|---|---|---|---|---|')
    pr(f'| intercept | | | | | {bp[0]:+.4f} | {bw[0]:+.4f} | {bl[0]:+.4f} |')
    for k, t in enumerate(TERMS):
        pr(f'| {t} | {sc[t][0]:.4f} | {sc[t][1]:.4f} | {sc[t][2]:.4f} | {sc[t][3]:.4f} | {bp[k + 1]:+.4f} | {bw[k + 1]:+.4f} | {bl[k + 1]:+.4f} |')
    pr('')
print('\n'.join(DETAIL))
os.makedirs('models/dawnfader', exist_ok=True)
json.dump(OUT, open('models/dawnfader/dawnfader_coefficients.json', 'w'), indent=1)
print('wrote models/dawnfader/dawnfader_coefficients.json')
