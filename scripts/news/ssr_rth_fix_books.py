#!/usr/bin/env python3
r"""News §36g — the short books re-priced with the CORRECTED SSR state (pr_ssr_state.py 2026-12-14: Rule 201 is triggered
only by regular-hours prices; before, any print from 04:00 counted, so premarket shorts were wrongly forced onto the
maker peg). Same sims, same rules as the books: SSR off → take ≤ −5 %, SSR on → peg inside 300 s ≤ −5 %; exit step30
fb1800; IBKR Tiered fees. v1 = the old SSR files (*_ssr_v1.parquet), v2 = the fixed ones.
    cd research && python3 scripts/news/ssr_rth_fix_books.py > data/news/pr_fill_nw/ssr_rth_fix.md 2> logs/news_ssr_rth_fix_books.log
"""
import io, contextlib, sys
sys.argv = sys.argv[:1]
import numpy as np, pandas as pd

src = open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0]
with contextlib.redirect_stdout(io.StringIO()):
    exec(src)
X = 'step30 fb1800'
OPEN_ET, LAST_ET = 8 * 3600 + 50 * 60, 16 * 3600 + 39 * 60
pfx = lambda x: x[x > 0].sum() / -x[x < 0].sum() if (x < 0).any() else np.inf


def book(d, ssrfile):
    s = pd.read_parquet(ssrfile)[['id', 'ssr']].assign(id=lambda x: x.id.astype(str))
    d = d.drop(columns=[c for c in ('ssr',) if c in d]).assign(id=lambda x: x.id.astype(str)).merge(s, on='id', how='left')
    d['ssr'] = d.ssr.fillna(False).astype(bool)
    r = ssr_ib(d.reset_index(drop=True), 'take|500bp', 'peg inside 300s|500bp', X)
    r['sess'] = d.sess.values if 'sess' in d else None
    r['ssr'] = d.ssr.values
    return r[r.f.astype(bool)]


def line(name, r1, r2):
    out = []
    for lab, r in (('old SSR', r1), ('fixed SSR', r2)):
        x = r.ib; s = x.sort_values(ascending=False)
        out.append(f'| {name} | {lab} | {len(r)} | {r.ssr.mean():.0%} | {x.sum():,.0f} | {pfx(x):.2f} ({pfx(s.iloc[3:]):.2f}) | {(x > 0).mean():.0%} | {x.min():,.0f} |')
    return out


rows = ['| book | SSR model | fills | SSR on | $ | PF (w/o top 3) | win | worst |', '|---|---|---|---|---|---|---|---|']
# Benzinga year: reverse split (wire) and deep-discount offering
d = ld('data/news/pr_fill_short_rs/sim_peg.parquet')
rows += line('reverse split, Benzinga year', book(d, 'data/news/borrow/reverse_split_ssr_v1.parquet'), book(d, 'data/news/borrow/reverse_split_ssr.parquet'))
S = ld('data/news/pr_fill_ot/sim_peg.parquet'); S = S[S.event == 'offering_priced']
S = S.merge(pd.read_parquet('data/news/pr_study/dilution_events.parquet')[['id', 'eff_discount']], on='id', how='left')
D = S[S.eff_discount <= -0.3]
rows += line('offering ≤ −30 %, Benzinga year', book(D, 'data/news/borrow/offering_ssr_v1.parquet'), book(D, 'data/news/borrow/offering_ssr.parquet'))
D = S[(S.eff_discount > -0.3) & (S.eff_discount <= -0.1) & (S.sess == 'rth')]
rows += line('offering −10..−30 % RTH, Benzinga year', book(D, 'data/news/borrow/offering_ssr_v1.parquet'), book(D, 'data/news/borrow/offering_ssr.parquet'))

# NewsWare years
E = pd.read_parquet('data/news/pr_fill_nw/short_events.parquet'); E['id'] = E.id.astype(str)
B = pd.read_parquet('data/borrow_ibkr/signals_file_borrow_signals.parquet')
B = B.assign(day=B.date.dt.strftime('%Y-%m-%d')).drop_duplicates(['ticker', 'day'])[['ticker', 'day', 'avail_prev', 'avail_open', 'avail_close']]
E = E.merge(B, on=['ticker', 'day'], how='left')
E['avail'] = np.select([E.t0 < OPEN_ET, E.t0 <= LAST_ET], [E.avail_prev, E.avail_open], E.avail_close)
E['borrowable'] = E.avail >= 5000 / E.p_0
T = pd.read_parquet('data/news/pr_study_nw/llm_tape_events.parquet', columns=['id', 'sess']).assign(id=lambda x: x.id.astype(str))
N = ld('data/news/pr_fill_nw/sim.parquet'); N['id'] = N.id.astype(str)
N = N.drop(columns=[c for c in ('sess',) if c in N]).merge(E[['id', 'sig', 'borrowable', 'eff_discount']], on='id').merge(T, on='id', how='left')
N = N[N.borrowable.astype(bool)]
for nm, m in [('reverse split, NewsWare', N.sig.eq('reverse_split')),
              ('offering ≤ −30 %, NewsWare', N.sig.eq('offering_priced') & (N.eff_discount <= -0.3)),
              ('offering −10..−30 % RTH, NewsWare', N.sig.eq('offering_priced') & (N.eff_discount > -0.3) & (N.eff_discount <= -0.1) & N.sess.eq('rth'))]:
    x = N[m]
    rows += line(nm, book(x, 'data/news/pr_fill_nw/short_ssr_v1.parquet'), book(x, 'data/news/pr_fill_nw/short_ssr.parquet'))
print('\n'.join(rows))

# by session for the two main books, fixed SSR
print('\n## by session (fixed SSR vs old), reverse split + offering ≤ −30 %, both eras\n')
for nm, m in [('reverse split', N.sig.eq('reverse_split')), ('offering ≤ −30 %', N.sig.eq('offering_priced') & (N.eff_discount <= -0.3))]:
    r1 = book(N[m], 'data/news/pr_fill_nw/short_ssr_v1.parquet'); r2 = book(N[m], 'data/news/pr_fill_nw/short_ssr.parquet')
    for s in ('pre', 'rth', 'post'):
        a, b = r1[r1.sess == s].ib, r2[r2.sess == s].ib
        print(f'- NewsWare {nm}, {s}: old ${a.sum():,.0f} (PF {pfx(a):.2f}, n {len(a)}) → fixed ${b.sum():,.0f} (PF {pfx(b):.2f}, n {len(b)})')
