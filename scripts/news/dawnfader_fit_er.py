#!/usr/bin/env python3
r"""§49bn — THE EFFICIENCY RATIO as a DawnFader sizing feature (2026-12-26, user: "test the efficiency ratio as a feature. I'd like to use the 20-60m low as the
anchor for it since that worked much better for SpringFlyer, but let's also test the regular 20-60m variants of it"). §49bl's harness and setups on top of the
decided model (§49bm: dist + dv + volat + r, volat for both groups). er_W = ln(P / the slot VWAP W min ago) / Σ |Δ ln slot VWAP| (signed); erl_W = the same
from the window's lowest slot VWAP (SpringFlyer's erlow); 30 s slot VWAPs, at the anchor; W = 20 / 30 / 45 / 60 min.
    cd research && python3 scripts/news/dawnfader_fit_er.py > data/news/ah_spikers/dawnfader_fit_er.md 2> logs/news_dawnfader_fit_er.log"""
import itertools
import numpy as np, pandas as pd
src = open('scripts/news/dawnfader_ref_report.py').read(); exec(src[:src.index("for c in range(0, 181, 60)")])
_f = open('scripts/news/pm_ewma_fit.py').read(); exec(_f[_f.index('def fit_logistic('):_f.index('TERMS = [')])
DF = X[ok(180) & (X.nn180 == 0)].copy(); DF['tin180'] = DF.t + 181
DF['p_dec'] = DF.px * (1 + DF.ret180 / 100)
TERMS = ['dist', 'dv', 'volat', 'r'] + ['er20', 'er30', 'er45', 'er60', 'erl20', 'erl30', 'erl45', 'erl60']
BASE = ('dist', 'dv', 'volat', 'r')
MODELS = [(), ('dist',), BASE] + [BASE + (e,) for e in TERMS[4:]]
def name(m): return 'flat' if not m else ' + '.join(m)
print('# §49bn The efficiency ratio as a DawnFader sizing feature — the window\'s start vs the window\'s low as the anchor\n')
print('## The variants on DawnFader\'s setups — stopped PF by quintile (setups), mc = 0\n')
for col in ['er20', 'er30', 'er45', 'er60', 'erl20', 'erl30', 'erl45', 'erl60']:
    S = DF[DF[col].notna()]; b = pd.qcut(S[col], 5, duplicates='drop')
    print(f'**{col}** — Spearman ρ with y: AH {S[S.grp == "AH"][col].corr(S[S.grp == "AH"].y180, method="spearman"):+.3f} · PM {S[S.grp == "PM"][col].corr(S[S.grp == "PM"].y180, method="spearman"):+.3f}; '
          f'with the distance {S[col].corr(S.p_dec / S.ewma, method="spearman"):+.2f}, with volat {S[col].corr(S.volat, method="spearman"):+.2f}\n\n| quintile | AH | PM | 2016–23 / 2024–26 (both) |\n|---|---|---|---|')
    for k in b.cat.categories:
        x = S[b == k]
        print(f'| {k.left:.3g}…{k.right:.3g} | ' + ' | '.join(f'{pf(x.y180[x.grp == g]):.2f} ({(x.grp == g).sum():,})' for g in ('AH', 'PM')) + f' | {pf(x.y180[x.era == "2016–23"]):.2f} / {pf(x.y180[x.era == "2024–26"]):.2f} |')
    print()
print('Median low age (min) / run from the low (%): ' + ' · '.join(f'{w}m {DF[f"lage{w}"].median():.0f} / {DF[f"run{w}"].median():.0f}' for w in (20, 30, 45, 60)) + '\n')
print('Sized PF (Σ size·y); Δ vs flat and vs THE BASE (dist + dv + volat + r) [90 %] · share > 0 (paired day bootstrap). (1) odd vs even years cross-fit; (2) fit 2016–23 → apply 2024–26. '
      'Terms: dist = ln(decision price / EWMA), dv = ln(1 + \\$ traded in the last ~20 min), volat = ln volat_20m, r = the anchor\'s volume ratio, er / erl W = '
      'the efficiency ratio over W min / from the W-min low (30 s slot VWAPs). The coefficient column: × per sd of P(win) odds / mean win / mean loss (the first fold).\n')
OUT = {}
for g in ('AH', 'PM'):
    Z = DF[DF.grp == g].reset_index(drop=True); R = Z.y180.to_numpy(); WIN = R > 0; YR = Z.yr.to_numpy()
    raw = {'dist': np.log(Z.p_dec / Z.ewma).to_numpy(), 'dv': np.log1p(Z.dv20.to_numpy(float)), 'volat': np.log(Z.volat.to_numpy(float)),
           'r': Z.r.to_numpy(float), **{e: Z[e].to_numpy(float) for e in ['er20', 'er30', 'er45', 'er60', 'erl20', 'erl30', 'erl45', 'erl60']}}
    folds = {'(1) odd / even years': [(YR % 2 == 1, YR % 2 == 0), (YR % 2 == 0, YR % 2 == 1)], '(2) 2016–23 → 2024–26': [(YR <= 2023, YR >= 2024)]}
    ud, inv = np.unique(Z.day1.to_numpy(), return_inverse=True); rng = np.random.default_rng(20261226)
    picks = np.stack([np.bincount(rng.integers(0, len(ud), len(ud)), minlength=len(ud))[inv] for _ in range(2000)]).astype(float)
    def pfw(x): gg = picks @ np.where(x > 0, x, 0); ll = -(picks @ np.where(x < 0, x, 0)); return gg / ll
    print(f'## {g} — {len(Z):,} setups on {Z.day1.nunique():,} days (2016–23 {(YR <= 2023).sum():,}, 2024–26 {(YR >= 2024).sum():,}); '
          f'NaN volat {np.isnan(raw["volat"]).mean():.1%} / er60 {np.isnan(raw["er60"]).mean():.1%} (set to the mean)\n')
    print('Spearman of the ER variants with the base terms: ' + ' · '.join(f'{e}: ' + ', '.join(f'{t} {pd.Series(raw[e]).corr(pd.Series(raw[t]), method="spearman"):+.2f}' for t in BASE) for e in TERMS[4:]) + '\n')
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
        flat = pfw(np.where(app, R, 0)); dist = pfw(np.where(app, R * SZ[BASE], 0))
        print(f'**{fn}**\n\n| sizing | sized PF | Δ vs flat [90 %] · > 0 | Δ vs base [90 %] · > 0 | 2016–23 / 2024–26 | mean size | p / W / L × per sd |\n|---|---|---|---|---|---|---|')
        for m in MODELS:
            x = np.where(app, R * SZ[m], 0); b = pfw(x); d1 = b - flat; d2 = b - dist
            eras = ' / '.join(f'{pf(x[app & e]):.2f}' if (app & e).sum() else '—' for e in (YR <= 2023, YR >= 2024))
            bp, bw, bl = COEF[m][0]
            tl = ', '.join(f'{t} {np.exp(bp[k + 1]):.2f}/{np.exp(bw[k + 1]):.2f}/{np.exp(bl[k + 1]):.2f}' for k, t in enumerate(m))
            print(f'| {name(m)} | {pf(x[app]):.3f} | {pf(x[app]) - pf(R[app]):+.3f} [{np.quantile(d1, .05):+.3f}, {np.quantile(d1, .95):+.3f}] · {100 * (d1 > 0).mean():.0f} % | '
                  f'{pf(x[app]) - pf((R * SZ[BASE])[app]):+.3f} [{np.quantile(d2, .05):+.3f}, {np.quantile(d2, .95):+.3f}] · {100 * (d2 > 0).mean():.0f} % | '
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
