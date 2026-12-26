#!/usr/bin/env python3
r"""§49bl — DAWNFADER's SIZING FEATURES FITTED TOGETHER (2026-12-26, user: "fit the sizing features together"). The setups: the reference book's DawnFader
(dawnfader_ref.parquet: rule C, no new high in the 3 min, the gate and continuity at +3 min, entries before 07:00), mc = 0, busted days out; AH and PM
separately; y = the stopped result, %. §49be's harness (FlushFader's): p = logistic P(win), W / L = log-link mean win / loss → predicted PF−1 = p W / ((1 − p) L)
− 1, size = clip(·, 0.125, 2); terms z-scored, clipped at the 1 / 99 %. Terms: dist = ln(the decision price / D's EWMA); dv = ln(1 + dv20) (the \$ traded in the
last ~20 min); volat = ln(FlushFader's volat_20m at the anchor); r = the volume ratio at the anchor; acc = a_300 at the anchor (< 0 = decelerating).
Out of sample: (1) odd vs even years cross-fit; (2) fit 2016–23 → apply 2024–26. Δ vs flat and vs dist alone, paired day bootstrap (2,000). Then the
one-position-per-ticker book (§49bf's sequence) with each model's out-of-sample sizes.
    cd research && python3 scripts/news/dawnfader_fit.py > data/news/ah_spikers/dawnfader_fit.md 2> logs/news_dawnfader_fit.log"""
import itertools
import numpy as np, pandas as pd
src = open('scripts/news/dawnfader_ref_report.py').read(); exec(src[:src.index("for c in range(0, 181, 60)")])
_f = open('scripts/news/pm_ewma_fit.py').read(); exec(_f[_f.index('def fit_logistic('):_f.index('TERMS = [')])
DF = X[ok(180) & (X.nn180 == 0)].copy(); DF['tin180'] = DF.t + 181
DF['p_dec'] = DF.px * (1 + DF.ret180 / 100)
TERMS = ['dist', 'dv', 'volat', 'r', 'acc']
MODELS = [(), ('dist',), ('dist', 'dv'), ('dist', 'volat'), ('dist', 'r'), ('dist', 'acc'), ('dist', 'dv', 'volat'), ('dist', 'dv', 'volat', 'r'),
          ('dist', 'dv', 'volat', 'r', 'acc'), ('dv', 'volat', 'r', 'acc')]
def name(m): return 'flat' if not m else ' + '.join(m)
print('# §49bl DawnFader\'s sizing features fitted together (entries 04:00–07:00, mc = 0)\n')
print('Sized PF (Σ size·y); Δ vs flat and vs dist alone [90 %] · share > 0 (paired day bootstrap). (1) odd vs even years cross-fit; (2) fit 2016–23 → apply 2024–26. '
      'Terms: dist = ln(decision price / EWMA), dv = ln(1 + \\$ traded in the last ~20 min), volat = ln volat_20m, r = the anchor\'s volume ratio, acc = a_300 '
      '(< 0 decelerating). The coefficient column: × per sd of P(win) odds / mean win / mean loss (the first fold).\n')
OUT = {}
for g in ('AH', 'PM'):
    Z = DF[DF.grp == g].reset_index(drop=True); R = Z.y180.to_numpy(); WIN = R > 0; YR = Z.yr.to_numpy()
    raw = {'dist': np.log(Z.p_dec / Z.ewma).to_numpy(), 'dv': np.log1p(Z.dv20.to_numpy(float)), 'volat': np.log(Z.volat.to_numpy(float)),
           'r': Z.r.to_numpy(float), 'acc': Z.a_300.to_numpy(float)}
    folds = {'(1) odd / even years': [(YR % 2 == 1, YR % 2 == 0), (YR % 2 == 0, YR % 2 == 1)], '(2) 2016–23 → 2024–26': [(YR <= 2023, YR >= 2024)]}
    ud, inv = np.unique(Z.day1.to_numpy(), return_inverse=True); rng = np.random.default_rng(20261226)
    picks = np.stack([np.bincount(rng.integers(0, len(ud), len(ud)), minlength=len(ud))[inv] for _ in range(2000)]).astype(float)
    def pfw(x): gg = picks @ np.where(x > 0, x, 0); ll = -(picks @ np.where(x < 0, x, 0)); return gg / ll
    print(f'## {g} — {len(Z):,} setups on {Z.day1.nunique():,} days (2016–23 {(YR <= 2023).sum():,}, 2024–26 {(YR >= 2024).sum():,}); '
          f'NaN volat {np.isnan(raw["volat"]).mean():.1%} / acc {np.isnan(raw["acc"]).mean():.1%} (set to the mean)\n')
    print('Spearman between the terms: ' + ' · '.join(f'{a}/{b} {pd.Series(raw[a]).corr(pd.Series(raw[b]), method="spearman"):+.2f}' for a, b in itertools.combinations(TERMS, 2)) + '\n')
    for fn, FS in folds.items():
        app = np.zeros(len(Z), bool)
        for _, ap in FS: app |= ap
        SZ, COEF = {}, {}
        for m in MODELS:
            sz = np.full(len(Z), np.nan); cf = []
            for fit, ap in FS:
                Xm = np.column_stack([np.ones(len(Z))] + [zs(raw[t], fit) for t in m])
                bp = fit_logistic(Xm[fit], WIN[fit] * 1.0); bw = fit_loglink(Xm[fit & WIN], R[fit & WIN]); bl = fit_loglink(Xm[fit & ~WIN], -R[fit & ~WIN])
                p = 1 / (1 + np.exp(-(Xm @ bp))); sz[ap] = np.clip(p * np.exp(Xm @ bw) / ((1 - p) * np.exp(Xm @ bl)) - 1, 0.125, 2.0)[ap]; cf.append((bp, bw, bl))
            SZ[m] = sz; COEF[m] = cf
        OUT[(g, fn)] = (Z, SZ, app)
        flat = pfw(np.where(app, R, 0)); dist = pfw(np.where(app, R * SZ[('dist',)], 0))
        print(f'**{fn}**\n\n| sizing | sized PF | Δ vs flat [90 %] · > 0 | Δ vs dist [90 %] · > 0 | 2016–23 / 2024–26 | mean size | p / W / L × per sd |\n|---|---|---|---|---|---|---|')
        for m in MODELS:
            x = np.where(app, R * SZ[m], 0); b = pfw(x); d1 = b - flat; d2 = b - dist
            eras = ' / '.join(f'{pf(x[app & e]):.2f}' if (app & e).sum() else '—' for e in (YR <= 2023, YR >= 2024))
            bp, bw, bl = COEF[m][0]
            tl = ', '.join(f'{t} {np.exp(bp[k + 1]):.2f}/{np.exp(bw[k + 1]):.2f}/{np.exp(bl[k + 1]):.2f}' for k, t in enumerate(m))
            print(f'| {name(m)} | {pf(x[app]):.3f} | {pf(x[app]) - pf(R[app]):+.3f} [{np.quantile(d1, .05):+.3f}, {np.quantile(d1, .95):+.3f}] · {100 * (d1 > 0).mean():.0f} % | '
                  f'{pf(x[app]) - pf((R * SZ[("dist",)])[app]):+.3f} [{np.quantile(d2, .05):+.3f}, {np.quantile(d2, .95):+.3f}] · {100 * (d2 > 0).mean():.0f} % | '
                  f'{eras} | {np.nanmean(SZ[m][app]):.2f} | {tl} |')
        print()
print('## The one-position-per-ticker book with the out-of-sample sizes (odd / even cross-fit; forward = 2024–26 only)\n')
print('| group | sizing | legs | flat PF | sized PF (odd/even) | sized PF 2024–26 (forward fit) | worst ticker-day Σ size·y |\n|---|---|---|---|---|---|---|')
for g in ('AH', 'PM'):
    Z, SZ, _ = OUT[(g, '(1) odd / even years')]; Zf, SZf, appf = OUT[(g, '(2) 2016–23 → 2024–26')]
    B = seq(Z.assign(i=np.arange(len(Z))), 'tin180', 'tx180'); ii = B.i.to_numpy(); y = B.y180.to_numpy(); fw = B.yr.to_numpy() >= 2024
    for m in MODELS:
        s = SZ[m][ii]; sf = SZf[m][ii]; w = B.assign(v=y * s).groupby(['ticker', 'day1']).v.sum().min()
        print(f'| {g} | {name(m)} | {len(B):,} | {pf(y):.2f} | {pf(y * s):.3f} | {pf(y[fw] * sf[fw]):.3f} | {w:.0f} |')
