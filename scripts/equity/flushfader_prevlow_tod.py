#!/usr/bin/env python3
r"""S49ar follow-up 6 (user 2026-12-11: "Should we use distance from yesterday's low combined with time of day perhaps?"):
on the production book of follow-up 5 (data/equity/flushfader_prevlow_prod.parquet: V2-49 + the retail gate, 28,614 trips),
the distance below yesterday's low × the signal's time of day, then the candidate vetoes with the controls.
    cd research && python3 scripts/equity/flushfader_prevlow_tod.py > data/equity/flushfader_prevlow_tod.md 2> logs/flushfader_prevlow_tod.log
"""
import numpy as np, pandas as pd

T = pd.read_parquet('data/equity/flushfader_prevlow_prod.parquet')
N = len(T)


def pf(x):
    x = np.asarray(x, float); w = x[x > 0].sum(); l = -x[x < 0].sum()
    return np.inf if l == 0 else w / l


TB = [0, 36000, 39600, 43200, 46800, 50400, 54000, 86400]
TL = ['09:30-10', '10-11', '11-12', '12-13', '13-14', '14-15', '15-16']
DB = [-np.inf, -0.3, -0.2, -0.1, 0, 0.2, np.inf]
DL = ['< −30%', '−30…−20%', '−20…−10%', '−10…0%', '0…+20%', '≥ +20%']
T['tb'] = pd.cut(T.signal_sec, TB, labels=TL, right=False)
T['db'] = pd.cut(T.dist, DB, labels=DL, right=False)
print('# FlushFader production book — distance below yesterday\'s low × time of day\n')
print(f'{N:,} trips, PF {pf(T.r):.3f}, sized {pf(T.sr):.3f}, eq {15 * T.sr.sum():.0f} %.\n')
for nm, f in (('n', 'size'), ('PF', lambda g: pf(g)), ('sized Σ (×15 = % eq)', 'sum')):
    col = 'sr' if nm.startswith('sized') else 'r'
    t = T.groupby(['tb', 'db'], observed=True)[col].agg(f).unstack()
    if nm.startswith('sized'): t = t * 15
    print(f'## {nm}\n'); print(t.round(2).to_markdown(), '\n')
print('## Time of day alone\n')
print(T.groupby('tb', observed=True).apply(lambda g: pd.Series(dict(n=len(g), pf=pf(g.r), spf=pf(g.sr), below_low=(g.dist < 0).mean() * 100,
                                                                 below_20=(g.dist < -0.2).mean() * 100)), include_groups=False).round(3).to_markdown(), '\n')

rng = np.random.default_rng(20261211)
late = T.signal_sec >= 46800
V = {'≥ 13:00 & dist < 0': late & (T.dist < 0), '≥ 13:00 & dist < −10 %': late & (T.dist < -0.1),
     '≥ 13:00 & dist < −20 %': late & (T.dist < -0.2), '≥ 13:00 & dist < −30 %': late & (T.dist < -0.3),
     '≥ 14:00 & dist < −10 %': (T.signal_sec >= 50400) & (T.dist < -0.1), 'dist < −30 % (any time)': T.dist < -0.3}
rows, yrs = [], []
for nm, m in V.items():
    k = int(m.sum())
    sctl = np.array([pf(np.delete(T.sr.values, rng.choice(N, k, replace=False))) for _ in range(500)])
    rows.append(dict(veto=nm, n=k, pct=k / N * 100, pf_flagged=pf(T.r[m]), spf_flagged=pf(T.sr[m]), mean_bp=T.r[m].mean() * 1e4,
                     spf_kept=pf(T.sr[~m]), d_eq=-15 * T.sr[m].sum(), rand_pctile_sized=(sctl < pf(T.sr[~m])).mean() * 100))
    for y, g in T[m].groupby('year'):
        yrs.append(dict(veto=nm, year=y, cell=f'{pf(g.r):.2f} ({len(g)})'))
print('## The vetoes (d_eq = % of equity gained by removing the flagged trips; rand = the kept sized PF among 500 random removals)\n')
print(pd.DataFrame(rows).round(3).to_markdown(index=False), '\n')
print('## Flagged PF by year (n)\n')
print(pd.DataFrame(yrs).pivot(index='veto', columns='year', values='cell').to_markdown(), '\n')

# ISO-TRIP: the late-day veto vs the distance alone at the same n, and vs "late & a random below-low trip"
print('## ISO-TRIP — the late veto vs the distance alone at the same n\n')
ds = np.sort(T.dist.values)
iso = []
for nm in ['≥ 13:00 & dist < −10 %', '≥ 13:00 & dist < −20 %']:
    m = V[nm]; k = int(m.sum()); md = T.dist <= ds[k - 1]
    for lbl, mm in ((nm, m), (f'dist ≤ {ds[k - 1]:.3f} (same n, any time)', md)):
        iso.append(dict(veto=lbl, n=int(mm.sum()), pf_flagged=pf(T.r[mm]), spf_flagged=pf(T.sr[mm]), d_eq=-15 * T.sr[mm].sum(),
                        years_pf_below_1=int((T[mm].groupby('year').r.apply(pf) < 1).sum())))
print(pd.DataFrame(iso).round(3).to_markdown(index=False), '\n')

# what happens AFTER: the late below-low trips — the exit's horizon (overnight to the next open) vs the intraday part
m = V['≥ 13:00 & dist < −10 %']
F = T[m]
print('## The late below-low trips — leave-one-out by year and the worst names\n')
lo = []
for y, g in F.groupby('year'):
    w = g.nsmallest(3, 'r')
    lo.append(dict(year=y, n=len(g), pf=pf(g.r), pf_ex_worst=pf(g.drop(g.r.idxmin()).r), tickers=g.symbol.nunique(),
                   worst=', '.join(f'{a} {b} {c * 100:.0f}%' for a, b, c in zip(w.symbol, w.trade_date, w.r))))
print(pd.DataFrame(lo).round(3).to_markdown(index=False))
