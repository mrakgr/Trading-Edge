#!/usr/bin/env python3
r"""§49ba — the setups split by a release on D+1 BEFORE the setup (2026-12-26, user: "run the release split"; §49az's open question: 07:00–09:30 is when releases
drop, so a move that starts then may be a news repricing rather than an over-extension, and the distance would measure the news, not the stretch).
The releases: every ticker (data/news/pr_llm/*full_input*.parquet; NewsWare 2023-09-08 … 2025-11-21, Benzinga 2025-11-24 … 2026-11-27; overnight releases are
stamped 04:00 of D+1) with their Haiku 5.5 labels (event_type, offering_kind_rule). A setup has "a release before it" when one is stamped on D+1 at or before its
decision second (t_in − 1). ⚠ Benzinga's PRN stamps can be EARLY (§23), which would move a few releases before a setup that in fact preceded them.
The +10 % EWMA gate, mc = 0, the news-era setups only; busted days out.
    cd research && python3 scripts/news/pm_ewma_release.py > data/news/ah_spikers/pm_ewma_release.md 2> logs/news_pm_ewma_release.log"""
import glob
import numpy as np, pandas as pd
src = open('scripts/news/pm_ewma_report.py').read(); exec(src[:src.index("G = L[L.dew >= 10]")])
G = L[(L.dew >= 10) & (L.day1 >= '2023-09-08') & (L.day1 <= '2026-11-27')].copy()
I = pd.concat([pd.read_parquet(f, columns=['id', 'ticker', 'day', 't0']) for f in glob.glob('data/news/pr_llm/*full_input*.parquet') if 'pilot' not in f])
H = pd.concat([pd.read_parquet(f, columns=['id', 'event_type', 'offering_kind_rule']) for d in ('full_haiku55', 'full_haiku55_liquid', 'nw_full_haiku55', 'nw_full_haiku55_liquid')
               for f in glob.glob(f'data/news/pr_llm/{d}/part_*.parquet')]).drop_duplicates('id')
I = I.merge(H, on='id', how='left'); I['day'] = I.day.astype(str)
OFF = {'offering_priced', 'offering_closed', 'debt_or_convertible_financing'}
I['kind'] = np.where(I.event_type.isin(OFF) | (I.offering_kind_rule.fillna('no_offering') != 'no_offering'), 'offering',
            np.where(I.event_type.isin(['earnings_results', 'guidance_or_preliminary_results']), 'earnings / guidance', 'other news'))
# per setup: the last release on D+1 at or before the decision second, its kind (an offering wins if several), and the minutes since the FIRST one
S = G[['ticker', 'day1', 'setup', 't_in']].reset_index().merge(I.rename(columns={'day': 'day1'}), on=['ticker', 'day1'], how='inner')
S = S[S.t0 <= S.t_in - 1]
pri = {'offering': 0, 'earnings / guidance': 1, 'other news': 2}
A = S.assign(p=S.kind.map(pri)).groupby('index').agg(p=('p', 'min'), t_first=('t0', 'min'), n_rel=('id', 'nunique'))
G = G.join(A); G['rel'] = G.p.map({v: k for k, v in pri.items()}).fillna('no release before the setup')
G['mins'] = (G.t_in - G.t_first) / 60
edges = [10, 15, 20, 30, 50, 100, 1e9]
cats = ['no release before the setup', 'offering', 'earnings / guidance', 'other news']
def cell(v): return f'{pf(v.y):.2f} · {pf(v.y_ns):.2f} ({len(v):,})' if len(v) else ''
print(f'# §49ba The setups by a release on D+1 before the setup (the +10 % gate, news era 2023-09-08 … 2026-11-27, {len(G):,} setups)\n')
print('PF stopped · no stop (setups). The release kind: an offering wins over earnings / guidance over other news when several precede the setup.\n')
for g in ('AH', 'PM'):
    X = G[G.grp == g]
    print(f'## {g}\n'); print(X.groupby([X.rel, X.win], observed=True).apply(cell).unstack().reindex(cats).to_markdown(), '\n')
    Y = X[X.rel != cats[0]]; m = pd.cut(Y.mins, [-1, 30, 120, 1e9], labels=['≤ 30 min', '30–120 min', '> 120 min'])
    print(f'**{g}, a release before the setup: the minutes from the day\'s first release to the setup**\n'); print(Y.groupby([m, Y.win], observed=True).apply(cell).unstack().to_markdown(), '\n')
    for rel in (cats[0], 'with a release'):
        Z = X[(X.rel == rel) if rel == cats[0] else (X.rel != cats[0])]; b = pd.cut(Z.dew, edges, right=False)
        T = Z.groupby([b, Z.win], observed=True).apply(cell).unstack(); T.index = [f'+{i.left:g}…{"" if i.right > 1e8 else f"{i.right:g}"} %' for i in T.index]
        print(f'**{g}, {rel}: the distance over the EWMA × the window**\n'); print(T.to_markdown(), '\n')
print('## The share of setups with a release before them, by window\n\n| group | 04:00–07:00 | 07:00–09:30 | 09:30–12:00 |\n|---|---|---|---|')
for g in ('AH', 'PM'):
    X = G[G.grp == g]; print(f'| {g} | ' + ' | '.join(f'{(X[X.win == w].rel != cats[0]).mean():.0%}' for w in X.win.cat.categories) + ' |')
