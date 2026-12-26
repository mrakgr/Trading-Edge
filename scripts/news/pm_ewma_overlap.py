#!/usr/bin/env python3
r"""§49bb — how much the session-high short (§49ay, the +10 % EWMA gate) overlaps the NEWS SPIKE FADE (2026-12-26, user: "run the overlap check"). The fade's
book is news_portfolio_sim.py's (news_fade_unified's S_step: the minute-3 first leg + the z ≤ −1.15 add, held to the z + 4 stop or 16:00). A setup OVERLAPS when a fade
position is open on the same ticker at the setup's entry second; SAME DAY when the fade traded that ticker that day at all. The news era only (2023-09-08 … 2026-11-27).
    cd research && python3 scripts/news/pm_ewma_overlap.py > data/news/ah_spikers/pm_ewma_overlap.md 2> logs/news_pm_ewma_overlap.log"""
import io, contextlib, sys
import numpy as np, pandas as pd
sys.argv = sys.argv[:1]
usrc = open('scripts/news/news_fade_unified.py').read().split("rows = []\nfor k0, k1 in")[0].replace("CMD = sys.argv[1]; sys.argv = sys.argv[:1]", "CMD = 'report'")
g1 = {}
with contextlib.redirect_stdout(io.StringIO()): exec(usrc, g1)
X = g1['S_step']; KS = g1['K']
X = X.assign(t_in=X.t0 + X['t_' + KS], t_out=X.stop_step.fillna(57600).clip(upper=57600))
A = X[(X.gap60 < 5) & (X.k == 3)].sort_values('k').drop_duplicates('base')
AD = X[(X.z <= -1.15) & (X.gap60 < 5) & (X.k >= 5) & (X.k <= 9) & X.base.isin(set(A.base))].sort_values('k').drop_duplicates('base')
F = pd.concat([A.assign(leg='first'), AD.assign(leg='add')])[['ticker', 'day', 't_in', 't_out', 'p', 'leg', 'base']].rename(columns={'day': 'day1'})
F['day1'] = F.day1.astype(str)
src = open('scripts/news/pm_ewma_report.py').read(); exec(src[:src.index("G = L[L.dew >= 10]")])
G = L[(L.dew >= 10) & (L.day1 >= '2023-09-08') & (L.day1 <= '2026-11-27')].reset_index(drop=True)
M = G[['ticker', 'day1', 't_in']].reset_index().merge(F[['ticker', 'day1', 't_in', 't_out']].rename(columns={'t_in': 'f_in'}), on=['ticker', 'day1'])
G['same_day'] = G.index.isin(M['index'])
G['open'] = G.index.isin(M[(M.t_in >= M.f_in) & (M.t_in <= M.t_out)]['index'])
G['ov'] = np.select([G.open, G.same_day], ['a fade position open', 'the fade traded it that day, not open'], 'no fade trade that day')
def cell(v): return f'{pf(v.y):.2f} · {pf(v.y_ns):.2f} ({len(v):,})' if len(v) else ''
print(f'# §49bb The session-high short vs the news spike fade (news era, the +10 % gate: {len(G):,} setups; the fade: {len(A):,} first legs + {len(AD):,} adds)\n')
print('## Our setups by the fade — PF stopped · no stop (setups)\n')
for g in ('AH', 'PM'):
    Z = G[G.grp == g]; print(f'**{g}**\n'); print(Z.groupby([Z.ov, Z.win], observed=True).apply(cell).unstack().to_markdown(), '\n')
print('| group | 04:00–07:00 | 07:00–09:30 | 09:30–12:00 |\n|---|---|---|---|')
for g in ('AH', 'PM'):
    Z = G[G.grp == g]; print(f'| {g}: share with a fade position open | ' + ' | '.join(f'{Z[Z.win == w].open.mean():.1%}' for w in Z.win.cat.categories) + ' |')
# the fade's trades: does our system short the same stock while the fade holds it?
K = F.reset_index(drop=True).reset_index().merge(G[['ticker', 'day1', 't_in']].rename(columns={'t_in': 's_in'}), on=['ticker', 'day1'])
hit = set(K[(K.s_in >= K.t_in) & (K.s_in <= K.t_out)]['index']); day = set(K['index'])
F = F.reset_index(drop=True); F['ours'] = np.select([F.index.isin(hit), F.index.isin(day)], ['our setup while the fade holds', 'our setup that day, not while held'], 'no setup of ours that day')
print('\n## The fade\'s trades by our setups — the fade\'s PF (trades)\n\n| | first legs | adds |\n|---|---|---|')
for k in ['our setup while the fade holds', 'our setup that day, not while held', 'no setup of ours that day']:
    print(f'| {k} | ' + ' | '.join(f'{pf(F[(F.ours == k) & (F.leg == lg)].p):.2f} ({((F.ours == k) & (F.leg == lg)).sum():,})' for lg in ('first', 'add')) + ' |')
