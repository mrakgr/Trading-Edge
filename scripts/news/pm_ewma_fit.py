#!/usr/bin/env python3
r"""§49be — the DISTANCE, the SETUP NUMBER and the STALL'S VOLUME fitted TOGETHER as sizing for entries before 07:00 (2026-12-26, user: "fit the three together";
§49bd: the stall volume is largely a proxy for the setup number). The book: §49bc's 20-min-high setups (session highs and below), the +10 % EWMA gate, mc = 0,
busted days out, entries 04:00–07:00; PM and AH separately; y = the stopped result, %.
The harness = FlushFader's (flushfaderv2_vslope_short_eval.py): p = logistic P(win), W / L = log-link mean win / loss → predicted PF−1 = p W / ((1 − p) L) − 1,
the size = clip(predicted PF−1, 0.125, 2). Terms (z-scored, clipped at the 1 / 99 %): dist = ln(decision price / EWMA), setup = ln(min(setup number, 8)),
stall = r30 = ln((v3 + 1) / (the 30-min median 3-min block + 1)). Out of sample two ways: (1) ODD vs EVEN years, each predicted by the other's fit; (2) FORWARD:
fit 2016–23, apply 2024–26. Sized PF of Σ size·y; Δ vs flat (and vs dist + setup) with a paired day bootstrap (2,000).
    cd research && python3 scripts/news/pm_ewma_fit.py > data/news/ah_spikers/pm_ewma_fit.md 2> logs/news_pm_ewma_fit.log"""
import itertools
import numpy as np, pandas as pd
src = open('scripts/news/pm_ewma_vol3_report.py').read(); exec(src[:src.index("print(f'# §49bd")])
def fit_logistic(X, y, it=60):
    b = np.zeros(X.shape[1])
    for _ in range(it):
        eta = X @ b; mu = 1 / (1 + np.exp(-eta)); w = mu * (1 - mu) + 1e-12
        bn = np.linalg.solve((X * w[:, None]).T @ X + 1e-9 * np.eye(X.shape[1]), (X * w[:, None]).T @ (eta + (y - mu) / w))
        if np.max(np.abs(bn - b)) < 1e-10: return bn
        b = bn
    return b
def fit_loglink(X, y, it=60):
    b = np.zeros(X.shape[1]); b[0] = np.log(y.mean())
    for _ in range(it):
        eta = X @ b; mu = np.exp(eta)
        bn = np.linalg.solve((X * mu[:, None]).T @ X + 1e-9 * np.eye(X.shape[1]), (X * mu[:, None]).T @ (eta + (y - mu) / mu))
        if np.max(np.abs(bn - b)) < 1e-10: return bn
        b = bn
    return b
def zs(x, f):
    lo, hi = np.nanquantile(x[f], [0.01, 0.99]); c = np.clip(x, lo, hi); return np.nan_to_num((c - np.nanmean(c[f])) / np.nanstd(c[f]))
TERMS = ['dist', 'setup', 'stall']
MODELS = [()] + [c for k in (1, 2, 3) for c in itertools.combinations(TERMS, k)]
def name(m): return 'flat' if not m else ' + '.join(m)
print('# §49be Distance, setup number and stall volume fitted together — sizing for entries 04:00–07:00\n')
print('Sized PF (Σ size·y); Δ PF vs flat [90 %] · share > 0 (paired day bootstrap). (1) odd vs even years cross-fit; (2) fit 2016–23 → apply 2024–26.\n')
for g in ('PM', 'AH'):
    X = L[(L.grp == g) & (L.win == '04:00–07:00')].reset_index(drop=True)
    R = X.y.to_numpy(); WIN = R > 0; YR = X.yr.to_numpy()
    raw = {'dist': np.log(X.p_dec / X.ewma).to_numpy(), 'setup': np.log(np.minimum(X.setup, 8)).to_numpy(), 'stall': X.r30.to_numpy()}
    folds = {'(1) odd / even years': [(YR % 2 == 1, YR % 2 == 0), (YR % 2 == 0, YR % 2 == 1)], '(2) 2016–23 → 2024–26': [(YR <= 2023, YR >= 2024)]}
    ud, inv = np.unique(X.day1.to_numpy(), return_inverse=True); rng = np.random.default_rng(20261226)
    picks = np.stack([np.bincount(rng.integers(0, len(ud), len(ud)), minlength=len(ud))[inv] for _ in range(2000)]).astype(float)
    def pfw(x): gg = picks @ np.where(x > 0, x, 0); ll = -(picks @ np.where(x < 0, x, 0)); return gg / ll
    print(f'## {g} 04:00–07:00 — {len(X):,} setups on {X.day1.nunique():,} days (2016–23 {(YR <= 2023).sum():,}, 2024–26 {(YR >= 2024).sum():,})\n')
    print('Spearman between the terms: ' + ' · '.join(f'{a}/{b} {pd.Series(raw[a]).corr(pd.Series(raw[b]), method="spearman"):+.2f}' for a, b in itertools.combinations(TERMS, 2)) + '\n')
    for fn, FS in folds.items():
        app_all = np.zeros(len(X), bool)
        for _, ap in FS: app_all |= ap
        SZ, COEF = {}, {}
        for m in MODELS:
            sz = np.full(len(X), np.nan); cf = []
            for fit, ap in FS:
                Xm = np.column_stack([np.ones(len(X))] + [zs(raw[t], fit) for t in m])
                bp = fit_logistic(Xm[fit], WIN[fit] * 1.0); bw = fit_loglink(Xm[fit & WIN], R[fit & WIN]); bl = fit_loglink(Xm[fit & ~WIN], -R[fit & ~WIN])
                p = 1 / (1 + np.exp(-(Xm @ bp))); pf1 = p * np.exp(Xm @ bw) / ((1 - p) * np.exp(Xm @ bl)) - 1
                sz[ap] = np.clip(pf1, 0.125, 2.0)[ap]; cf.append((bp, bw, bl))
            SZ[m] = sz; COEF[m] = cf
        print(f'**{fn}**\n\n| sizing | sized PF | Δ vs flat [90 %] · share > 0 | Δ vs dist + setup · share > 0 | 2016–23 / 2024–26 sized PF | mean size | the terms\' p / W / L × per sd |\n|---|---|---|---|---|---|---|')
        F = R * SZ[()]; base = pfw(np.where(app_all, F, 0)); ds = pfw(np.where(app_all, R * SZ[('dist', 'setup')], 0))
        for m in MODELS:
            x = np.where(app_all, R * SZ[m], 0); b = pfw(x); d = b - base; d2 = b - ds
            eras = ' / '.join(f'{pf(x[app_all & e]):.2f}' if (app_all & e).sum() else '—' for e in (YR <= 2023, YR >= 2024))
            tl = '; '.join(', '.join(f'{t} {np.exp(bp[k + 1]):.2f}/{np.exp(bw[k + 1]):.2f}/{np.exp(bl[k + 1]):.2f}' for k, t in enumerate(m)) for bp, bw, bl in COEF[m][:1]) if m else ''
            print(f'| {name(m)} | {pf(x[app_all]):.3f} | {pf(x[app_all]) - pf(F[app_all]):+.3f} [{np.quantile(d, .05):+.3f}, {np.quantile(d, .95):+.3f}] · {100 * (d > 0).mean():.0f} % | '
                  f'{pf(x[app_all]) - pf((R * SZ[("dist", "setup")])[app_all]):+.3f} · {100 * (d2 > 0).mean():.0f} % | {eras} | {np.nanmean(SZ[m][app_all]):.2f} | {tl} |')
        print()
