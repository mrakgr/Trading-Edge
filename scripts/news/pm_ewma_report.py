#!/usr/bin/env python3
r"""§49ay report — the stopped system with the EWMA gate, mc = 0 (every setup its own trade; pm_ewma_book.py). The gate, the distance grading by entry window
and group, the setup number, D's own move, a release in D's after hours (NewsWare 2023-09-08 … 2025-11-21 / Benzinga … 2026-11-27, data/news/pr_llm), costs.
Busted days out (every busts*.parquet, n_bust ≥ 100). PF per setup; y = stopped (the capped cover), y_ns = no stop.
    cd research && python3 scripts/news/pm_ewma_report.py > data/news/ah_spikers/pm_ewma.md 2> logs/news_pm_ewma_report.log"""
import glob, os
import numpy as np, pandas as pd
L = pd.read_parquet(os.environ.get('LEGS', 'data/news/ah_spikers/pm_ewma_legs.parquet'))
bad = set()
for f in glob.glob('data/news/ah_spikers/busts*.parquet'):
    B = pd.read_parquet(f); bad |= set(B[B.n_bust >= 100][['ticker', 'day1']].itertuples(index=False, name=None))
nb = len(L); L = L[[(t, d) not in bad for t, d in zip(L.ticker, L.day1)]].copy()
L['grp'] = np.where(L.ah_ret >= 0.2, 'AH', 'PM'); L['dew'] = 100 * (L.p_dec / L.ewma - 1); L['dcl'] = 100 * (L.p_dec / L.close - 1)
L['dD'] = 100 * (L.close / L.close_m1 - 1); L['yr'] = L.day1.str[:4].astype(int)
L['era'] = pd.cut(L.yr, [0, 2020, 2023, 9999], labels=['2016–20', '2021–23', '2024–26'])
L['win'] = pd.cut(L.t_in, [0, 25200, 34200, 43200], right=False, labels=['04:00–07:00', '07:00–09:30', '09:30–12:00'])
rel = []
for f in glob.glob('data/news/pr_llm/*full_input*.parquet'):
    if 'pilot' not in f: rel.append(pd.read_parquet(f, columns=['ticker', 'day', 't0']))
R = pd.concat(rel).drop_duplicates(); R['day'] = R.day.astype(str); R = R[(R.t0 >= 57600) & (R.t0 < 72000)]
L['release'] = L.set_index(['ticker', 'day']).index.isin(R.set_index(['ticker', 'day']).index)
L['news_era'] = (L.day >= '2023-09-08') & (L.day <= '2026-11-27')
def pf(x):
    x = np.asarray(x); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
def c(x, col='y'): return f'{pf(x[col]):.2f} ({len(x):,})' if len(x) else ''
G = L[L.dew >= 10]
print(f'# §49ay The stopped system with the EWMA +10 % gate, mc = 0\n\n{nb:,} setups ≥ EWMA + 0 %, {nb - len(L):,} on busted days out; {len(G):,} at the +10 % gate '
      f'on {G.groupby(["ticker", "day1"]).ngroups:,} ticker-days. PF per setup (n).\n')
print('## The book at the +10 % gate\n\n| group | window | setups | ticker-days | PF stopped | PF no stop | mean % stopped | stopped out | net PF 0.3 % / 1 % | 2016–20 / 2021–23 / 2024–26 PF |\n|---|---|---|---|---|---|---|---|---|---|')
for g in ('AH', 'PM'):
    for w in list(G.win.cat.categories) + ['all']:
        x = G[(G.grp == g) & ((G.win == w) if w != 'all' else True)]
        if not len(x): continue
        print(f'| {g} | {w} | {len(x):,} | {x.groupby(["ticker", "day1"]).ngroups:,} | {pf(x.y):.2f} | {pf(x.y_ns):.2f} | {x.y.mean():+.2f} | {(x.t_out >= 0).mean():.0%} | '
              f'{pf(x.y - 0.3):.2f} / {pf(x.y - 1):.2f} | ' + ' / '.join(f'{pf(x.y[x.era == e]):.2f}' for e in ('2016–20', '2021–23', '2024–26')) + ' |')
print('\n## The gate level (all windows before 12:00) — PF stopped · no stop (setups)\n\n| gate over the EWMA | AH | PM |\n|---|---|---|')
for gt in (0, 5, 10, 15, 20, 30, 50):
    print(f'| +{gt} % | ' + ' | '.join(f'{pf(L[(L.grp == g) & (L.dew >= gt)].y):.2f} · {pf(L[(L.grp == g) & (L.dew >= gt)].y_ns):.2f} ({((L.grp == g) & (L.dew >= gt)).sum():,})' for g in ('AH', 'PM')) + ' |')
edges = [10, 15, 20, 30, 50, 100, 1e9]
for g in ('AH', 'PM'):
    X = G[G.grp == g]
    print(f'\n## {g}: the distance over the EWMA × the entry window — PF stopped (setups)\n')
    b = pd.cut(X.dew, edges, right=False); T = X.groupby([b, X.win], observed=True).apply(c).unstack()
    T.index = [f'+{i.left:g}…{"" if i.right > 1e8 else f"{i.right:g}"} %' for i in T.index]; print(T.to_markdown())
    print('\nSpearman ρ (distance, y): ' + ' · '.join(f'{w} {X[X.win == w].dew.corr(X[X.win == w].y, method="spearman"):+.3f}' for w in X.win.cat.categories)
          + f' · 2024–26 before 07:00 {X[(X.win == "04:00–07:00") & (X.era == "2024–26")].dew.corr(X[(X.win == "04:00–07:00") & (X.era == "2024–26")].y, method="spearman"):+.3f}')
    T2 = X.groupby([b, X.win], observed=True).apply(lambda x: c(x, 'y_ns')).unstack(); T2.index = T.index
    print('\nThe same, NO stop:\n'); print(T2.to_markdown())
    print(f'\n**{g}: the setup number × window (stopped)**\n'); s = pd.cut(X.setup, [0, 1, 2, 3, 5, 99], labels=['1', '2', '3', '4–5', '6+'])
    print(X.groupby([s, X.win], observed=True).apply(c).unstack().to_markdown())
    print(f'\n**{g}: D\'s own move (D\'s close vs D−1\'s) × window (stopped)**\n'); m = pd.cut(X.dD, [-100, -10, 0, 25, 1e9], right=False, labels=['D ≤ −10 %', '−10…0 %', '0…+25 %', '≥ +25 %'])
    print(X.groupby([m, X.win], observed=True).apply(c).unstack().to_markdown())
    N = X[X.news_era]
    print(f'\n**{g}, news era: a release in D\'s 16:00–20:00 × window (stopped)**\n'); print(N.groupby([N.release, N.win], observed=True).apply(c).unstack().to_markdown())
print('\n## Concentration (the +10 % gate)\n')
for g in ('AH', 'PM'):
    X = G[G.grp == g]; D = X.groupby(['ticker', 'day1']).y.agg(['sum', 'size'])
    print(f'- {g}: setups per ticker-day median {D["size"].median():.0f}, p90 {D["size"].quantile(.9):.0f}, max {D["size"].max()}; the worst ticker-day Σ {D["sum"].min():.0f} %; '
          f'PF without the best 1 % of setups {pf(X.y[X.y < X.y.quantile(.99)]):.2f}')
print('\n## What the stop buys (the +10 % gate): the tail, stopped vs no stop\n\n| group | window | worst setup | worst ticker-day Σ | CVaR 1 % (mean of the worst 1 % of setups) | ticker-days Σ ≤ −100 % | PF without the best 1 % |\n|---|---|---|---|---|---|---|')
for g in ('AH', 'PM'):
    for w in G.win.cat.categories:
        x = G[(G.grp == g) & (G.win == w)]; cells = []
        for col in ('y', 'y_ns'):
            D = x.groupby(['ticker', 'day1'])[col].sum(); q = x[col].quantile(.01)
            cells.append((f'{x[col].min():.0f}', f'{D.min():.0f}', f'{x[col][x[col] <= q].mean():.0f}', f'{(D <= -100).sum()}', f'{pf(x[col][x[col] < x[col].quantile(.99)]):.2f}'))
        print(f'| {g} | {w} | ' + ' | '.join(f'{a} · {b}' for a, b in zip(*cells)) + ' |')
print('\n(each cell: stopped · no stop)')
if os.path.exists('data/news/ah_spikers/pm_ewma_pre7.parquet'):
    # §49az (user: "Is the distance not grading these properly because a lot of the setups in this group include runaways that start before 7 ET and just keep going?
    # What if looked at moves that were quiet before 7 ET and only had their first setups past 7 ET?")
    P7 = pd.read_parquet('data/news/ah_spikers/pm_ewma_pre7.parquet')
    pre = set(L[L.t_in < 25200][['ticker', 'day1']].itertuples(index=False, name=None))
    M = G[G.win == '07:00–09:30'].merge(P7, on=['ticker', 'day1'], how='left')
    had = pd.Series([(t, d) in pre for t, d in zip(M.ticker, M.day1)], index=M.index); above = M.hi7.fillna(0) >= 1.1 * M.ewma
    M['pre'] = np.select([had, above, M.dv7 >= 10e3], ['a setup before 07:00', 'no setup, but over the gate before 07:00', 'traded ≥ $10k before 07:00, under the gate'],
                         'quiet before 07:00 (< $10k)')
    M['first7'] = M.setup == M.groupby(['ticker', 'day1']).setup.transform('min')
    M['d7'] = 100 * (M.p_dec / M.px7 - 1)
    print('\n## §49az The 07:00–09:30 setups by what the stock did BEFORE 07:00 (the +10 % gate) — PF stopped · no stop (setups)\n')
    print('"over the gate before 07:00" = its 04:00–07:00 high ≥ 1.10 × the EWMA; "quiet" = < $10k traded 04:00–07:00 and under the gate.\n')
    cats = ['a setup before 07:00', 'no setup, but over the gate before 07:00', 'traded ≥ $10k before 07:00, under the gate', 'quiet before 07:00 (< $10k)']
    print('| before 07:00 | AH | PM | PM, 2024–26 | PM, the day\'s first 07:00+ setup only |\n|---|---|---|---|---|')
    for k in cats:
        x = M[M.pre == k]; cell = lambda v: f'{pf(v.y):.2f} · {pf(v.y_ns):.2f} ({len(v):,})' if len(v) else ''
        print(f'| {k} | {cell(x[x.grp == "AH"])} | {cell(x[x.grp == "PM"])} | {cell(x[(x.grp == "PM") & (x.era == "2024–26")])} | {cell(x[(x.grp == "PM") & x.first7])} |')
    for g in ('AH', 'PM'):
        X = M[M.grp == g]; b = pd.cut(X.dew, edges, right=False)
        T = X.groupby([b, X.pre], observed=True).apply(lambda v: f'{pf(v.y):.2f} · {pf(v.y_ns):.2f} ({len(v):,})').unstack().reindex(columns=cats)
        T.index = [f'+{i.left:g}…{"" if i.right > 1e8 else f"{i.right:g}"} %' for i in T.index]
        print(f'\n**{g}: the distance over the EWMA × before 07:00 (stopped · no stop)**\n'); print(T.to_markdown())
    X = M[(M.grp == 'PM') & M.pre.isin(cats[2:])]; b = pd.cut(X.d7, [-1e9, 10, 20, 30, 50, 100, 1e9], right=False)
    T = X.groupby(b, observed=True).apply(lambda v: f'{pf(v.y):.2f} · {pf(v.y_ns):.2f} ({len(v):,})')
    T.index = [('< +10 %' if i.left < -1e8 else f'+{i.left:g}…{"" if i.right > 1e8 else f"{i.right:g}"} %') for i in T.index]
    print('\n**PM, under the gate before 07:00 (the last two rows above): the distance over the 07:00 PRICE instead (stopped · no stop)**\n'); print(T.rename_axis('distance over the 07:00 price').to_frame('PF stopped · no stop (setups)').to_markdown())
