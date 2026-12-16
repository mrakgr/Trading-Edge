#!/usr/bin/env python3
r"""§43b — the fade's two losing release types, CONFERENCE / PRESENTATION and MERGER / SPAC COMBINATION, studied before deciding
(user 2026-12-16: "This could be noise, but maybe we should study these types of news events before we decide. How do these types
of trades do overall? Are there any features in particular that we could use to turn them into profitable systems or are they just
noise?").
1. ALL RELEASES (labelled, first of the day, one ticker, no ad, pre / RTH; all three tiers, both eras): the reaction by type —
   the 30-min move from P0, how often the first 5 min spike ≥ +10 % (hi_300) or drop ≥ −10 % (lo_300).
2. EVERY SPIKE of the two scans (≥ +10 % over P0 in minutes 0-1, ≥ \$300k): the RAW fade, short at p_in (the \$5k VWAP from
   T + 545) to the close / the next open, no stops, no fills, by type.
3. THE FADE BOOK (§40t, real fills, z + 4, MOC) by type, and inside the two types by sub-kind, session, spike size, tier.
    cd research && python3 scripts/news/news_fade_event_types.py > data/news/fade_event_types.md 2> logs/news_fade_event_types.log
"""
import io, contextlib, re
import numpy as np, pandas as pd
CONF, MERG = 'conference_or_presentation', 'merger_or_spac_combination'
def pf(x):
    x = pd.Series(x).dropna(); l = -x[x < 0].sum()
    return np.inf if l == 0 else x[x > 0].sum() / l

print('## 1. All releases: the reaction by type\n')
R = []
for era, d in (('Benzinga', 'data/news/pr_study'), ('NewsWare', 'data/news/pr_study_nw')):
    for sfx, tier in (('', 'thin'), ('_20_100', '$20-100M'), ('_100plus', '$100M+')):
        x = pd.read_parquet(f'{d}/llm_tape_events{sfx}.parquet', columns=['id', 'ticker', 'day', 't0', 'n_tickers', 'sess', 'ad', 'first', 'event', 'p_0', 'p_1800', 'hi_300', 'lo_300', 'split_today'])
        R.append(x.assign(era=era, tier=tier))
R = pd.concat(R, ignore_index=True)
R = R[(R.n_tickers == 1) & R['first'].astype(bool) & ~R.ad.astype(bool) & R.sess.isin(['pre', 'rth']) & (R.p_0 > 0) & ~R.split_today.fillna(False).astype(bool)]
R['r30'] = (R.p_1800 / R.p_0 - 1).clip(-0.5, 0.5); R['up10'] = R.hi_300 / R.p_0 - 1 >= 0.10; R['dn10'] = R.lo_300 / R.p_0 - 1 <= -0.10
R['grp'] = np.where(R.event == CONF, 'conference / presentation', np.where(R.event == MERG, 'merger / SPAC', 'every other type'))
print('| type | tier | releases | 30-min move, mean | median | spike ≥ +10 % in 5 min | drop ≥ −10 % |\n|---|---|---|---|---|---|---|')
for (gname, tier), g in R.groupby(['grp', 'tier'], sort=False):
    print(f"| {gname} | {tier} | {len(g):,} | {g.r30.mean():+.2%} | {g.r30.median():+.2%} | {g.up10.mean():.1%} | {g.dn10.mean():.1%} |")

print('\n## 2. Every spike: the raw fade (short at T + 545 s, no stops, no fills)\n')
S = pd.concat([pd.read_parquet(f'data/news/{t}_spikes/events.parquet').assign(tier=t) for t in ('thin', 'liquid')], ignore_index=True)
S['cl'] = 1 - S.p_cl / S.p_in; S['no'] = 1 - S.p_no / S.p_in
S['grp'] = np.where(S.event == CONF, 'conference / presentation', np.where(S.event == MERG, 'merger / SPAC', 'every other type'))
print('| type | spikes | to the close: mean | median | wins | worst | PF | to the next open: mean | PF |\n|---|---|---|---|---|---|---|---|---|')
for gname, g in S.groupby('grp'):
    c = g.cl.dropna(); n = g.no.dropna()
    print(f"| {gname} | {len(g)} | {c.mean():+.1%} | {c.median():+.1%} | {(c > 0).mean():.0%} | {c.min():+.0%} | {pf(c):.2f} | {n.mean():+.1%} | {pf(n):.2f} |")

print('\n## 3. The fade book (§40t: real fills, z + 4 stops, MOC)\n')
src = open('scripts/news/news_portfolio_sim.py').read().split("hsrc = open(")[0]
g = {}
with contextlib.redirect_stdout(io.StringIO()): exec(src, g)
A, AD = g['A'].copy(), g['AD'].copy()
SP = S[['id', 'event', 'title', 'spike_hi', 'p_0', 'drop_dv', 'tier']].rename(columns={'id': 'base', 'event': 'ev'}); SP['base'] = SP.base.astype(str)
SP = SP.drop_duplicates('base')
def book(X):
    X = X.copy(); X['base'] = X.base.astype(str); return X.merge(SP, on='base', how='left')
A, AD = book(A).assign(leg='first'), book(AD).assign(leg='add')
T = pd.concat([A, AD], ignore_index=True)
T['spike'] = T.spike_hi / T.p_0 - 1
def sub(t: str):
    t = t.lower()
    if re.search(r'letter of intent|\bloi\b|term sheet|non-binding|exclusivity|heads of agreement|explore|potential|proposed|update', t): return 'preliminary (LOI, term sheet, update)'
    if re.search(r'approv|complete|closing|close[sd]? |shareholders', t): return 'milestone (approval, completion)'
    return 'definitive agreement'
def tab(title, X, by):
    print(f'\n**{title}**\n\n| {by} | trades | $ | per trade | PF | worst |\n|---|---|---|---|---|---|')
    for k, x in X.groupby(by, observed=True):
        print(f"| {k} | {len(x)} | {x.p.sum():,.0f} | {x.p.mean() / 50:+.1f} % | {pf(x.p):.2f} | {x.p.min():,.0f} |")
    print(f"| all | {len(X)} | {X.p.sum():,.0f} | {X.p.mean() / 50:+.1f} % | {pf(X.p):.2f} | {X.p.min():,.0f} |")
T['grp'] = np.where(T.ev == CONF, 'conference / presentation', np.where(T.ev == MERG, 'merger / SPAC', 'every other type'))
tab('By type (first legs + adds)', T, 'grp')
for gname, ev in (('merger / SPAC', MERG), ('conference / presentation', CONF)):
    X = T[T.ev == ev].copy()
    if ev == MERG: X['sub'] = X.title.map(sub); tab(f'{gname}: by sub-kind', X, 'sub')
    X['spike size'] = pd.cut(X.spike, [0, 0.3, 0.6, 99], labels=['+10-30 %', '+30-60 %', '+60 % and up'])
    tab(f'{gname}: by spike size', X, 'spike size')
    tab(f'{gname}: by leg', X, 'leg')
    tab(f'{gname}: by era', X, 'era')
    print(f'\n{gname}, every trade:\n')
    print(X[['day', 'ticker', 'leg', 'spike', 'p', 'title']].assign(title=X.title.str[:80]).sort_values('day').round(2).to_markdown(index=False))
X = T[T.grp == 'every other type'].copy()
X['spike size'] = pd.cut(X.spike, [0, 0.3, 0.6, 99], labels=['+10-30 %', '+30-60 %', '+60 % and up'])
tab('control — every other type: by spike size', X, 'spike size')
