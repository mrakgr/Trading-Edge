#!/usr/bin/env python3
r"""§43a — the spike fade against the OTHER news books, and on TAKEOVER releases (user 2026-12-16: "for takeovers in particular
I don't think we should short them at all even if the gap isn't 10%. Let's do a test what the fade system does when there is a
takeover announcement with a price gap < 10%, and it decides to short them").
The fade book = news_portfolio_sim.py's (§40t spec, step ratchet, z + 4 stops, MOC); each trade's release event type from the
spike scans (data/news/{thin,liquid}_spikes/events.parquet), the deal price from the takeover events (pr_study / pr_study_nw).
    cd research && python3 scripts/news/news_fade_overlap.py > data/news/fade_overlap.md 2> logs/news_fade_overlap.log
"""
import io, contextlib, sys
src = open('scripts/news/news_portfolio_sim.py').read().split("T = pd.concat(T, ignore_index=True)")[0]
for a, b in (("dict(book='spike fade', leg='first', day=A.day", "dict(ticker=A.ticker, book='spike fade', leg='first', day=A.day"),
             ("dict(book='spike fade', leg='add', day=AD.day", "dict(ticker=AD.ticker, book='spike fade', leg='add', day=AD.day"),
             ("dict(book=nm, leg='', day=g.day", "dict(ticker=g.ticker, book=nm, leg='', day=g.day"),
             ("dict(book=k.replace", "dict(ticker=g.ticker, book=k.replace"),
             ("dict(book='contract long'", "dict(ticker=C.ticker, book='contract long'"),
             ("dict(book='cash-takeover long'", "dict(ticker=d.ticker[f], book='cash-takeover long'")):
    assert a in src; src = src.replace(a, b)
g = {}
with contextlib.redirect_stdout(io.StringIO()): exec(src, g)
pd, pf = g['pd'], g['pf']
T = pd.concat(g['T'], ignore_index=True).dropna(subset=['t_in', 'px', 'p5k']); T['day'] = T.day.astype(str)

print('## 1. The fade on a ticker-day another news book trades\n')
F = T[(T.book == 'spike fade') & (T.leg == 'first')]; O = T[T.book != 'spike fade']
m = F.merge(O[['ticker', 'day', 'book', 't_in', 'p5k']], on=['ticker', 'day'], suffixes=('', '_o'))
print('| other book | fade first legs | fade $ (PF) | the other book $ | the other enters first |\n|---|---|---|---|---|')
for bk, x in m.groupby('book_o'):
    print(f"| {bk} | {len(x)} | {x.p5k.sum():,.0f} ({pf(x.p5k):.2f}) | {x.p5k_o.sum():,.0f} | {(x.t_in_o < x.t_in).mean():.0%} |")
print(f"\n{m[['ticker', 'day']].drop_duplicates().shape[0]} of {len(F)} first legs; the fade on them ${m.drop_duplicates(['ticker', 'day']).p5k.sum():,.0f}\n")

print('## 2. The fade on TAKEOVER releases, by the deal price over P0\n')
A, AD = g['A'].copy(), g['AD'].copy()
SP = pd.concat([pd.read_parquet(f'data/news/{t}_spikes/events.parquet')[['id', 'event', 'title', 'p_0']] for t in ('thin', 'liquid')])
SP['id'] = SP.id.astype(str); SP = SP.drop_duplicates('id').rename(columns={'id': 'base', 'event': 'ev'})
E = pd.concat([pd.read_parquet(f)[['id', 'deal_px']] for f in ('data/news/pr_study/takeover_events.parquet', 'data/news/pr_study_nw/takeover_events.parquet')])
E['id'] = E.id.astype(str); E = E.drop_duplicates('id').rename(columns={'id': 'base'})
def book(X):
    X = X.copy(); X['base'] = X.base.astype(str)
    X = X.merge(SP, on='base', how='left').merge(E, on='base', how='left'); X['gap'] = X.deal_px / X.p_0 - 1
    return X
A, AD = book(A), book(AD)
TK = ('takeover_with_price', 'the_company_is_being_acquired')     # the Benzinga-year label and the 31-type schema's
tk = lambda X: X.ev.isin(TK)
print('| fade on | first legs | $ | PF | adds | $ | PF | both $ | PF |\n|---|---|---|---|---|---|---|---|---|')
for nm, f in (('takeover, deal ≥ +10 % over P0', lambda X: tk(X) & (X.gap >= 0.10)),
              ('takeover, deal 0 to +10 %', lambda X: tk(X) & (X.gap >= 0) & (X.gap < 0.10)),
              ('takeover, deal below P0', lambda X: tk(X) & (X.gap < 0)),
              ('takeover, no deal price', lambda X: tk(X) & X.gap.isna()),
              ('takeover, all', tk),
              ('every other release', lambda X: ~tk(X))):
    a, b = A[f(A)].p, AD[f(AD)].p; t = pd.concat([a, b])
    print(f"| {nm} | {len(a)} | {a.sum():,.0f} | {pf(a):.2f} | {len(b)} | {b.sum():,.0f} | {pf(b):.2f} | {t.sum():,.0f} | {pf(t):.2f} |")
x = A[tk(A)][['day', 'ticker', 'p_0', 'deal_px', 'gap', 'p', 'era', 'title']].sort_values('day'); x['title'] = x.title.str[:90]
print('\n' + x.round(3).to_markdown(index=False) + '\n')

print('## 3. The fade by release type (first legs + adds; post hoc)\n')
X = pd.concat([A, AD])
r = X.groupby('ev').p.agg(['count', 'sum']); r['PF'] = X.groupby('ev').p.apply(pf); r['per_trade_%'] = r['sum'] / r['count'] / 50
print(r.sort_values('sum').round(2).to_markdown())
