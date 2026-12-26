#!/usr/bin/env python3
r"""§49bd report — the setups by the last 3 minutes' volume vs the 30 / 60-min median (pm_ewma_vol3.py; the 20-min-high book, the +10 % gate, busted days out).
The 3 minutes before the decision ARE the stall (the high stands 3 min), so r = how busy the stall is vs the half hour / hour before it. PF stopped · no stop.
    cd research && python3 scripts/news/pm_ewma_vol3_report.py > data/news/ah_spikers/pm_ewma_vol3.md 2> logs/news_pm_ewma_vol3_report.log"""
import numpy as np, pandas as pd
src = open('scripts/news/pm_ewma_h20_report.py').read(); exec(src[:src.index("WH = [")])
L = L.join(pd.read_parquet('data/news/ah_spikers/pm_ewma_vol3.parquet'))
L['kind'] = np.where(L.sess_hi, 'at the session high', np.where(L.below >= 10, '≥ 10 % below', '0–10 % below'))
print(f'# §49bd The stall\'s volume (the last 3 min) vs the 30 / 60-min median — PF stopped · no stop (setups)\n')
print('r = ln((v3 + 1) / (the median 3-min block + 1)); quintiles within each group × window (all setups), so each row splits its own setups into fifths.\n')
for c in ('r30', 'r60'):
    print(f'## {c}\n')
    rows = []
    for g in ('AH', 'PM'):
        for w in L.win.cat.categories:
            X = L[(L.grp == g) & (L.win == w)]; q = pd.qcut(X[c].rank(method='first'), 5, labels=[1, 2, 3, 4, 5])
            ed = np.exp(X[c].quantile([.2, .4, .6, .8])).round(1).tolist()
            rows.append([f'{g} {w}'] + [cell(X[q == k]) for k in range(1, 6)] + [' / '.join(f'{e:g}×' for e in ed)])
            for e in ('2016–23', '2024–26'):
                Y = X[X.era == e]; rows.append([f'  {e}'] + [f'{pf(Y[q[Y.index] == k].y):.2f} ({(q[Y.index] == k).sum():,})' for k in range(1, 6)] + [''])
    print(pd.DataFrame(rows, columns=['', 'q1 (quietest stall)', 'q2', 'q3', 'q4', 'q5 (busiest stall)', 'q edges (v3 / median)']).to_markdown(index=False), '\n')
print('## r30 terciles × where the high is (stopped · no stop)\n')
for g in ('AH', 'PM'):
    for w in L.win.cat.categories:
        X = L[(L.grp == g) & (L.win == w)]; t = pd.qcut(X.r30.rank(method='first'), 3, labels=['quiet stall', 'mid', 'busy stall'])
        print(f'**{g} {w}**\n'); print(X.groupby([X.kind, t], observed=True).apply(cell).unstack().reindex(['at the session high', '0–10 % below', '≥ 10 % below']).to_markdown(), '\n')
