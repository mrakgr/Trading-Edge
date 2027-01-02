#!/usr/bin/env python3
r"""GH-77f — the z-score against the DISTANCE FROM THE PREMARKET VWAP, signed and absolute (2027-01-02, user: "Should the z score be replaced with
the absolute distance from the VWAP?"). pm_trend = p0925 / the premarket VWAP (04:00–09:25) − 1 (%); z_pm = the same distance in log terms over the
premarket's VW std of ln p. Inside GH-77e's floor (sd7 top 10 % of the liquid days), alone and with vr10 > 1.25. Quintiles of each feature WITHIN
the selection. r_hold = the open short → 15:30; r_vs with the volatility stop. PF − 1 · mean % (days).
    cd research && python3 scripts/equity/gaphv_vwapdist.py > data/equity/gaphv/vwapdist.md 2> logs/gaphv_vwapdist.log"""
import io, contextlib, pandas as pd, numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    exec(open('scripts/equity/gaphv_sdz.py').read().split("print('# GH-77e")[0])
E['abs_trend'] = E.pm_trend.abs(); E['abs_z'] = E.z_pm.abs()
FL = E.sd7.rank(pct=True) > .9
print('# GH-77f The z-score against the distance from the premarket VWAP, signed and absolute\n')
print(f'ρ (Spearman) z_pm ~ pm_trend {E.z_pm.corr(E.pm_trend, method="spearman"):+.2f} on every liquid day, '
      f'{E[FL].z_pm.corr(E[FL].pm_trend, method="spearman"):+.2f} inside the floor. Quintiles within each selection; cells PF − 1 · mean % (days).\n')
for title, m in (('sd7 top 10 %', FL), ('sd7 top 10 % & vr10 > 1.25', FL & (E.vr7 > 1.25))):
    S = E[m]
    print(f'## {title} — {len(S):,} days, {len(S) / NYR:.0f} a year\n\n| feature | Q1 | Q2 | Q3 | Q4 | Q5 | ρ with r_hold | Q1 / Q5 cuts |\n|---|---|---|---|---|---|---|---|')
    for f in ('z_pm', 'abs_z', 'pm_trend', 'abs_trend'):
        q = pd.qcut(S[f].rank(method='first'), 5, labels=False)
        print(f'| {f} | ' + ' | '.join(cell(g.r_hold, False) for _, g in S.groupby(q)) + f' | {S[f].corr(S.r_hold, method="spearman"):+.3f} | '
              f'≤ {S[f][q == 0].max():+.2f} / ≥ {S[f][q == 4].min():+.2f} |')
    print(f'\nThe same with the volatility stop (r_vs):\n\n| feature | Q1 | Q2 | Q3 | Q4 | Q5 |\n|---|---|---|---|---|---|')
    for f in ('z_pm', 'abs_z', 'pm_trend', 'abs_trend'):
        q = pd.qcut(S[f].rank(method='first'), 5, labels=False)
        print(f'| {f} | ' + ' | '.join(cell(g.r_vs, False) for _, g in S.groupby(q)) + ' |')
    print(f'\nThe best fifth by era (the low end for the signed features, the high end for the absolute ones) — r_hold:\n\n| feature, best fifth | ' + ' | '.join(ERAS) + ' | r_vs |\n|---|' + '---|' * len(ERAS) + '---|')
    for f, lo in (('z_pm', True), ('abs_z', False), ('pm_trend', True), ('abs_trend', False)):
        r = S[f].rank(pct=True); g = S[r <= .2] if lo else S[r > .8]
        print(f'| {f} | ' + ' | '.join(cell(g[g.era == e].r_hold) for e in ERAS) + f' | {cell(g.r_vs, False)} |')
    # the far-above side on its own: does "far above the VWAP" pay like "far below"?
    fa, fb = S[S.pm_trend >= S.pm_trend.quantile(.8)], S[S.pm_trend <= S.pm_trend.quantile(.2)]
    print(f'\nFar BELOW the VWAP (bottom fifth, ≤ {100 * S.pm_trend.quantile(.2):+.1f} %): {cell(fb.r_hold)}, r_vs {cell(fb.r_vs, False)}; far ABOVE (top fifth, ≥ '
          f'{100 * S.pm_trend.quantile(.8):+.1f} %): {cell(fa.r_hold)}, r_vs {cell(fa.r_vs, False)}\n')
