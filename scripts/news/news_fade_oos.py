#!/usr/bin/env python3
r"""§41c — OUT-OF-SAMPLE check of the fade spec (user 2026-12-15, check 3: the minute-3 entry, the continuity line and the z add
were chosen on all 3.2 years). Pick the configuration on the NewsWare years only (2023-09 → 2025-11), look at it in the Benzinga year
(2025-11 → 2026-11). Book = news_fade_unified.py's candidates with the OMS step ratchet on every entry (§40u), each leg its own z + 4
stop, the close (MOC), \$5k a leg (flat), causal borrow, IBKR fees. Grid: entry rule × continuity × add.
    cd research && python3 scripts/news/news_fade_oos.py > data/news/fade_unified/oos.md 2> logs/news_fade_oos.log
"""
import io, contextlib, itertools, sys
usrc = open('scripts/news/news_fade_unified.py').read().split("rows = []\nfor k0, k1 in")[0].replace("CMD = sys.argv[1]; sys.argv = sys.argv[:1]", "CMD = 'report'")
with contextlib.redirect_stdout(io.StringIO()): exec(usrc)
X = S_step.copy()
YR = {'NewsWare': 2.2, 'Benzinga': 1.0}
CONT = {'gap60 < 5': X.gap60 < 5, 'gap60 < 10': X.gap60 < 10, 'gap120 < 10': X.gap120 < 10, 'gap120 < 20': X.gap120 < 20, 'gap120 < 30': X.gap120 < 30}
ENTRY = {'k 3, any z': (3, 3, None), 'k 3, z ≤ 0': (3, 3, 0.0), 'first k 5-9, z ≤ −1.15': (5, 9, -1.15), 'first k 6-9, z ≤ −1.15': (6, 9, -1.15),
         'k 9, z ≤ −1.15': (9, 9, -1.15), 'first k 3-9, z ≤ −1.15': (3, 9, -1.15), 'first k 4-9, any z': (4, 9, None)}
ADD = {'no add': None, 'add k 5-9, z ≤ −1.15': (5, 9, -1.15), 'add k 4-9, z ≤ −1.15': (4, 9, -1.15), 'add k 6-12, z ≤ −1.15': (6, 12, -1.15)}
rows = []
for (cn, cm), (en, (k0, k1, zt)), (an, ad) in itertools.product(CONT.items(), ENTRY.items(), ADD.items()):
    m = cm & (X.k >= k0) & (X.k <= k1) & ((X.z <= zt) if zt is not None else True)
    A = X[m].sort_values('k').drop_duplicates('base')
    P = A[['base', 'era', 'k', 'p']].copy()
    if ad:
        a0, a1, az = ad
        G = X[cm & (X.k >= a0) & (X.k <= a1) & (X.z <= az) & X.base.isin(set(A.base))].merge(A[['base', 'k']].rename(columns={'k': 'k_in'}), on='base')
        G = G[G.k > G.k_in].sort_values('k').drop_duplicates('base')
        P = pd.concat([P, G[['base', 'era', 'k', 'p']]])
    o = dict(continuity=cn, entry=en, add=an)
    for e in ('NewsWare', 'Benzinga'):
        x = P[P.era == e].p
        o[f'{e}_usd_yr'] = round(x.sum() / YR[e]); o[f'{e}_PF'] = round(pf(x), 2); o[f'{e}_n'] = len(x)
    rows.append(o)
T = pd.DataFrame(rows)
T['NW_rank_usd'] = T.NewsWare_usd_yr.rank(ascending=False).astype(int); T['BZ_rank_usd'] = T.Benzinga_usd_yr.rank(ascending=False).astype(int)
T['NW_rank_PF'] = T.NewsWare_PF.rank(ascending=False).astype(int); T['BZ_rank_PF'] = T.Benzinga_PF.rank(ascending=False).astype(int)
print(f'# §41c — out-of-sample check of the fade spec: choose on NewsWare (2.2 yrs), check on the Benzinga year ({len(T)} configurations)\n')
print('Spearman between the eras over all configurations: $/yr', round(T[['NewsWare_usd_yr', 'Benzinga_usd_yr']].corr(method='spearman').iloc[0, 1], 2),
      '| PF', round(T[['NewsWare_PF', 'Benzinga_PF']].corr(method='spearman').iloc[0, 1], 2), '\n')
cols = ['continuity', 'entry', 'add', 'NewsWare_n', 'NewsWare_usd_yr', 'NewsWare_PF', 'Benzinga_n', 'Benzinga_usd_yr', 'Benzinga_PF', 'NW_rank_usd', 'BZ_rank_usd']
print('## the top 10 on NewsWare by \\$/yr (PF ≥ 1.5), and what they did in the Benzinga year\n')
print(T[T.NewsWare_PF >= 1.5].sort_values('NewsWare_usd_yr', ascending=False).head(10)[cols].to_markdown(index=False), '\n')
print('## the top 10 on NewsWare by PF (≥ 60 trades), and the Benzinga year\n')
print(T[T.NewsWare_n >= 60].sort_values('NewsWare_PF', ascending=False).head(10)[cols + ['NW_rank_PF', 'BZ_rank_PF']].to_markdown(index=False), '\n')
print('## the chosen spec (§40t-u) and its neighbours\n')
print(T[(T.entry == 'k 3, any z') & T['add'].isin(['no add', 'add k 5-9, z ≤ −1.15'])][cols].to_markdown(index=False))
