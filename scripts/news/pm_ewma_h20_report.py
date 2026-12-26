#!/usr/bin/env python3
r"""§49bc report — the 20-minute-high setups vs the session-high ones, and the slopes / acceleration (pm_ewma_h20.py; the +10 % EWMA gate, mc = 0, busted
days out). PF per setup: stopped · no stop (setups).
    cd research && python3 scripts/news/pm_ewma_h20_report.py > data/news/ah_spikers/pm_ewma_h20.md 2> logs/news_pm_ewma_h20_report.log"""
import glob
import numpy as np, pandas as pd
L = pd.read_parquet('data/news/ah_spikers/pm_ewma_h20_legs.parquet')
bad = set()
for f in glob.glob('data/news/ah_spikers/busts*.parquet'):
    B = pd.read_parquet(f); bad |= set(B[B.n_bust >= 100][['ticker', 'day1']].itertuples(index=False, name=None))
nb = len(L); L = L[[(t, d) not in bad for t, d in zip(L.ticker, L.day1)]].copy()
L['grp'] = np.where(L.ah_ret >= 0.2, 'AH', 'PM'); L['dew'] = 100 * (L.p_dec / L.ewma - 1); L['yr'] = L.day1.str[:4].astype(int)
L['era'] = np.where(L.yr >= 2024, '2024–26', '2016–23')
L['win'] = pd.cut(L.t_in, [0, 25200, 34200, 43200], right=False, labels=['04:00–07:00', '07:00–09:30', '09:30–12:00'])
L['below'] = 100 * (1 - L.hp / L.smax)
L['where'] = np.where(L.sess_hi, 'at the session high', pd.cut(L.below, [0, 5, 10, 20, 40, 100], labels=['below 0–5 %', 'below 5–10 %', 'below 10–20 %',
                       'below 20–40 %', 'below ≥ 40 %']).astype(str))
def pf(x):
    x = np.asarray(x); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
def cell(v): return f'{pf(v.y):.2f} · {pf(v.y_ns):.2f} ({len(v):,})' if len(v) else ''
WH = ['at the session high', 'below 0–5 %', 'below 5–10 %', 'below 10–20 %', 'below 20–40 %', 'below ≥ 40 %']
print(f'# §49bc 20-minute-high setups and the slopes ({nb:,} setups at the +10 % gate, {nb - len(L):,} on busted days out). PF stopped · no stop (setups)\n')
print('## At the session high vs below it (a 20-min high that stands 3 min)\n')
for g in ('AH', 'PM'):
    X = L[L.grp == g]; T = X.groupby([X['where'], X.win], observed=True).apply(cell).unstack().reindex(WH)
    T.loc['all below the session high'] = [cell(X[(~X.sess_hi) & (X.win == w)]) for w in T.columns]
    print(f'**{g}**\n'); print(T.to_markdown(), '\n')
    E = X.groupby([X.sess_hi, X.era, X.win], observed=True).apply(lambda v: f'{pf(v.y):.2f} ({len(v):,})').unstack()
    E.index = [f'{"at the high" if a else "below"} · {b}' for a, b in E.index]; print(f'**{g} by era (stopped)**\n'); print(E.to_markdown(), '\n')
print('## Below the session high: the distance over the EWMA × the window (stopped · no stop)\n')
edges = [10, 20, 30, 50, 100, 1e9]
for g in ('AH', 'PM'):
    X = L[(L.grp == g) & ~L.sess_hi]; b = pd.cut(X.dew, edges, right=False); T = X.groupby([b, X.win], observed=True).apply(cell).unstack()
    T.index = [f'+{i.left:g}…{"" if i.right > 1e8 else f"{i.right:g}"} %' for i in T.index]; print(f'**{g}**\n'); print(T.to_markdown(), '\n')
FC = ['s_300', 's_600', 's_900', 's_1200', 's_1500', 's_1800', 'a_300', 'a_600']
print('## The slopes and the acceleration — quintiles (stopped PF; all setups, at and below the session high)\n')
print('s_W = the OLS slope of ln price over the last W s, % per min; a_W = the 3-min slope of s_W, (% per min) per min (> 0 = the rise ACCELERATING).\n')
for c in FC:
    print(f'**{c}** — Spearman with y: ' + ' · '.join(f'{g} {w} {L[(L.grp == g) & (L.win == w)][c].corr(L[(L.grp == g) & (L.win == w)].y, method="spearman"):+.3f}'
                                                     for g in ('AH', 'PM') for w in L.win.cat.categories) + '\n')
    rows = []
    for g in ('AH', 'PM'):
        for w in L.win.cat.categories:
            X = L[(L.grp == g) & (L.win == w) & L[c].notna()]
            if len(X) < 500: continue
            q = pd.qcut(X[c].rank(method='first'), 5, labels=[1, 2, 3, 4, 5]); edges_q = X[c].quantile([.2, .4, .6, .8]).round(2).tolist()
            rows.append([f'{g} {w}'] + [cell(X[q == k]) for k in range(1, 6)] + [' / '.join(f'{e:g}' for e in edges_q)])
    print(pd.DataFrame(rows, columns=['', 'q1 (lowest)', 'q2', 'q3', 'q4', 'q5 (highest)', 'q edges']).to_markdown(index=False), '\n')
print('## s_300 × a_300 terciles (stopped · no stop)\n')
for g, w in (('AH', '04:00–07:00'), ('PM', '04:00–07:00'), ('PM', '07:00–09:30'), ('PM', '09:30–12:00')):
    X = L[(L.grp == g) & (L.win == w) & L.s_300.notna() & L.a_300.notna()]
    ts = pd.qcut(X.s_300.rank(method='first'), 3, labels=['flat', 'mid', 'steep rise']); ta = pd.qcut(X.a_300.rank(method='first'), 3, labels=['decelerating', 'steady', 'accelerating'])
    print(f'**{g} {w}**\n'); print(X.groupby([ts, ta], observed=True).apply(cell).unstack().to_markdown(), '\n')
