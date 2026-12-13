#!/usr/bin/env python3
r"""§37 — the MILD-DISCOUNT OFFERING as a LONG (user 2026-12-13: "It's very surprising that mild offering longs could have an
edge … It could be just the system paying the spread in thin stocks though"). §36b: SHORTING mild offerings (effective
discount > −10 %) lost 7.4 % of value in 30 min on 331 fills (PF 0.15) — a short-side fill model says nothing about a
long's fills, so the long is simulated here with its own fills.

Events: every offering_priced release, all tiers, effective discount > −10 % (offerday_guard.py's definition), both eras —
NewsWare 2023-09 → 2025-11 (floored receipt stamps, §36b) and Benzinga 2025-11 → 2026-11. Not overnight.
Fills: pr_fill_sim.py --side long (queue model on Massive quotes + the trade tape), signal + 3 s, \$5k; entries from
marketable (take ≤ +5 %) to passive (join the bid / mid, peg one tick inside); exit step30 fb300 = a maker sell at
+30 min, ratcheted, taking after 300 s. IBKR Pro Tiered fees (pr_book_ibkr_fees.py). The spread is PAID in the fills.
Clock caveat: Benzinga's PR Newswire stamps are EARLY (§23: a long entered early is flattered) and NewsWare's PR Newswire /
Newsfile receipts are LATE (§36b: understated) — so results are split by clock.

    cd research && python3 scripts/news/mild_offering_long.py > data/news/pr_fill_mildlong/report.md 2> logs/news_mild_offering_long.log
"""
import io, contextlib, sys
sys.argv = sys.argv[:1]
import numpy as np, pandas as pd

src = open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0]
src = src.replace("'ib': (g - fee).where(f, 0.0).values,", "'ib': (g - fee).where(f, 0.0).values, 'g': g.where(f, 0.0).values, 'fee': fee.where(f, 0.0).values,")
with contextlib.redirect_stdout(io.StringIO()):
    exec(src)                                           # ld(), pl_ib(), side_fee(), pf()
X = 'step30 fb300'
ENTRIES = ['take|500bp', 'take1 3s|200bp', 'step 3s|500bp', 'join touch 60s|50bp', 'join touch 300s|50bp', 'join mid 300s|50bp', 'peg inside 300s|500bp']

E = pd.read_parquet('data/news/pr_fill_mildlong/events.parquet'); E['id'] = E.id.astype(str)
S = ld('data/news/pr_fill_mildlong/sim.parquet'); S['id'] = S.id.astype(str)
d = S.merge(E[['id', 'era', 'wire', 'eff_discount', 'adv20_prior', 'title']], on='id', how='left').reset_index(drop=True)
d['yr'] = d.day.str[:4]
d['clock'] = np.where(d.wire.isin(['PRNewswire', 'Newsfile']),
                      np.where(d.era == 'benzinga', 'PRN, Benzinga (EARLY stamp)', 'PRN/Newsfile, NewsWare (LATE)'), 'BW / Globe / Accesswire')
d['tier'] = pd.cut(d.adv20_prior, [0, 1e6, 5e6, 20e6, 100e6, np.inf], right=False, labels=['<$1M', '$1-5M', '$5-20M', '$20-100M', '>$100M'])
d['band'] = pd.cut(d.s, [0, 1, 2.5, 5, 20, np.inf], right=False, labels=['<$1', '$1-2.5', '$2.5-5', '$5-20', '>$20'])
YRS = (pd.to_datetime(d.day).max() - pd.to_datetime(d.day).min()).days / 365.25


def agg(r):
    r = r[r.f.astype(bool)]
    if not len(r): return pd.Series(dict(fills=0))
    x = r.ib; s = x.sort_values(ascending=False)
    return pd.Series(dict(fills=len(r), move=f'{r.g.sum() / r.V.sum() * 100:+.2f}%', fee=f'{r.fee.sum() / r.V.sum() * 100:.2f}%',
                          usd=round(x.sum()), PF=round(pf(x), 2), PF_wo3=round(pf(s.iloc[3:]), 2) if len(s) > 3 else np.nan,
                          win=f'{(x > 0).mean() * 100:.0f}%'))


def book(k, sub=None):
    dd = d if sub is None else d[sub].reset_index(drop=True)
    r = pl_ib(dd, k, X, 'long')
    for c in ('era', 'clock', 'yr', 'sess', 'tier', 'band', 'ticker', 'day', 'title', 'eff_discount'):
        r[c] = dd[c].values
    return r


print('# §37 The MILD-DISCOUNT OFFERING as a LONG (real long fills, IBKR fees)\n')
print(f'{len(d)} mild offerings simulated ({d.era.value_counts().to_dict()}), {d.day.min()} → {d.day.max()} ({YRS:.2f} yr); '
      f'sessions {d.sess.value_counts().to_dict()}. \\$5k a signal, exit {X}.\n')
print('## Entry style (all mild offerings)\n')
print(pd.DataFrame({k: agg(book(k)) for k in ENTRIES}).T.to_markdown(), '\n')
for k in ('take|500bp', 'join touch 300s|50bp'):
    r = book(k)
    for key, nm in (('era', 'era'), ('clock', 'clock'), ('yr', 'year'), ('sess', 'session'), ('tier', 'prior-20-day ADV'), ('band', 'price at the signal')):
        print(f'### {k} — by {nm}\n')
        print(r.groupby(key, observed=True).apply(agg, include_groups=False).to_markdown(), '\n')
r = book('take|500bp'); r = r[r.f.astype(bool)].sort_values('ib')
print('## take ≤ +5 %: the 8 best and 8 worst fills\n')
cols = ['day', 'ticker', 'sess', 'eff_discount', 'ib', 'title']
print(pd.concat([r.tail(8), r.head(8)])[cols].assign(eff_discount=lambda z: z.eff_discount.round(3), ib=lambda z: z.ib.round(0),
                                                     title=lambda z: z.title.str.slice(0, 80)).to_markdown(index=False))
