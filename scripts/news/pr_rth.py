#!/usr/bin/env python3
"""News — press releases during REGULAR HOURS (09:30–16:00 ET), out of `pr_tape_study.py` (2026-11-28). Markdown out.

Questions: how many releases land in RTH and when; do they move the stock (vs the 5-day placebo); up vs down; is the
reaction capturable (the latency curve, perfect direction = a deliberate upper bound); do follow / fade rules work; and
how often the stock looks HALTED at the release (a news-pending halt: no print in the 2 min before AND the 2 min after
t0 in a name that normally trades — exchange rules ask issuers to warn before material news in market hours).

    cd research && python3 scripts/news/pr_rth.py > data/news/pr_study/rth.md 2> logs/news_pr_rth.log
"""
import sys
sys.path.insert(0, 'scripts/news')
import numpy as np, pandas as pd
import pr_tape_report as R

RTH0, RTH1 = 34200, 57600
SIZE = [0, 5e6, 20e6, 100e6, np.inf]
SIZE_LBL = ['<5M', '5-20M', '20-100M', '>100M']


def main():
    liq = R.liquidity()
    ev = R.load('data/news/pr_study', liq)
    keys = pd.MultiIndex.from_frame(ev[['ticker', 'day']].drop_duplicates())
    plc = R.load('data/news/pr_study_placebo5', liq, drop_keys=keys)
    for d in (ev, plc):
        d['size'] = pd.cut(d.adv20_prior, SIZE, labels=SIZE_LBL, right=False)
        d['hour'] = d.t0 // 3600
    na = ev[~ev.ad]
    print('# Press releases during regular hours\n')

    print('## 1. When releases come out (non-ad, one US ticker; t0 in ET; overnight = released while the tape was dark)\n')
    h = na[~na.overnight].groupby('hour').size()
    tot = len(na)
    rows = [dict(hour=f'{k:02d}:00', n=int(v), share=v / tot) for k, v in h.items()]
    rows.append(dict(hour='overnight (→ 04:00)', n=int(na.overnight.sum()), share=na.overnight.mean()))
    print(R.md(pd.DataFrame(rows)), '\n')
    print(f'Regular hours: {int((na.sess == "rth").sum())} of {tot} ({(na.sess == "rth").mean():.0%}).\n')

    r, p = na[na.sess == 'rth'], plc[(plc.sess == 'rth') & ~plc.ad]
    print('## 2. RTH reaction by liquidity (prior-20-day ADV) — |30-min move|, vs the placebo; up vs down\n')
    rows = []
    for s, g in r.groupby('size', observed=True):
        pg = p[p['size'] == s]
        rows.append(dict(size=s, n=len(g), med=g.post.abs().median(), ge5=(g.post.abs() >= .05).mean(),
                         ge10=(g.post.abs() >= .10).mean(), up10=int((g.post >= .10).sum()), dn10=int((g.post <= -.10).sum()),
                         up5=int((g.post >= .05).sum()), dn5=int((g.post <= -.05).sum()),
                         n_plc=len(pg), plc_ge5=(pg.post.abs() >= .05).mean(), plc_ge10=(pg.post.abs() >= .10).mean()))
    print(R.md(pd.DataFrame(rows)), '\n')

    print('## 3. Halted at the release? (no print from t0 − 120 s to t0 + 120 s; names with prior ADV ≥ \\$5M)\n')
    rows = []
    for nm, d in (('release', r), ('placebo', p)):
        for s, g in d[d.adv20_prior >= 5e6].groupby('size', observed=True):
            halt = (g.age0 >= 120) & (g.first_after >= 120)
            rows.append(dict(set=nm, size=s, n=len(g), halted=halt.mean(), n_halted=int(halt.sum()),
                             move10_if_halted=(g.post[halt].abs() >= .10).mean() if halt.any() else np.nan,
                             move10_if_not=(g.post[~halt].abs() >= .10).mean()))
    print(R.md(pd.DataFrame(rows)), '\n')

    print('## 4. Fill feasibility in RTH — \\$5k within W s of the release\n')
    rows = [dict(size=s, n=len(g), **{f'within_{W}s': (g.w_0 <= W).mean() for W in (2, 10, 60)}, median_wait=g.w_0.median())
            for s, g in r.groupby('size', observed=True)]
    print(R.md(pd.DataFrame(rows)), '\n')

    print('## 5. The latency curve in RTH — big reactions (|30-min move| ≥ 5%): share of the move left at entry '
          '(direction known — the upper bound)\n')
    rows = []
    for s, g in r.groupby('size', observed=True):
        big = g[g.post.abs() >= .05]
        side = np.sign(big.post)
        for L in (0, 2, 10, 30, 60, 300):
            ok = big[f'w_{L}'] <= 60
            left = side[ok] * np.log(big.loc[ok, 'f_1800'] / big.loc[ok, f'f_{L}']) / big.post[ok].abs()
            rows.append(dict(size=s, n_big=len(big), entry_L=L, fillable=ok.mean(), left_median=left.median()))
    print(R.md(pd.DataFrame(rows)), '\n')

    print('## 6. Follow vs fade the first reaction in RTH — side = sign of ln p_L/p_0, |·| ≥ θ; returns of FOLLOWING '
          '(fade = minus); \\$5k entry within 60 s\n')
    rows = []
    for s, g in r.groupby('size', observed=True):
        pg = p[p['size'] == s]
        for L in (10, 30, 60):
            for th in (0.02, 0.05, 0.10):
                for X in (300, 1800):
                    for direction in ('up', 'down'):
                        def one(d):
                            sig = np.log(d[f'p_{L}'] / d.p_0)
                            m = ((sig >= th) if direction == 'up' else (sig <= -th)) & (d[f'w_{L}'] <= 60)
                            return np.sign(sig[m]) * np.log(d.loc[m, f'f_{X}'] / d.loc[m, f'f_{L}'])
                        st, sp = R.stats(one(g)), R.stats(one(pg))
                        if st['n'] < 20: continue
                        rows.append(dict(size=s, L=L, theta=th, exit=X, first_move=direction, n=st['n'],
                                         follow_mean=st['mean'], follow_pf=st['pf'], n_plc=sp['n'],
                                         plc_follow_mean=sp.get('mean', np.nan)))
    print(R.md(pd.DataFrame(rows)), '\n')


if __name__ == '__main__':
    main()
