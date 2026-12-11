#!/usr/bin/env python3
r"""News books under IBKR's REAL fees (user 2026-12-11: "Rerun the news books with IBKR fees. How many of those trades are
under \$1?"). Every news fill sim priced fees as Lightspeed venue fees PER SHARE (pr_book_pf.py: maker +0.20c, taker
−0.30c) — on sub-dollar names a percent-of-value credit/charge of several %. Here the SAME fills (same rules as
pr_book_pf.py / pr_dl_fill_report.py / edgar_fill_report.py) re-priced at IBKR Pro Tiered (US, fetched 2026-12-11), one order a side:
  commission  min(max(0.0035 q, 0.35), 1 % V) × (1 + pass-through 0.000735)
  clearing    min(0.0002 q, 0.5 % V)
  exchange    price < \$1: take 0.30 % V, make 0;  ≥ \$1: take 0.30c, make +0.20c (rebate)
  regulatory  SEC 0.0000206 × the SALE value (short entry / long exit), CAT 0.000003 q
\$5k a signal (no margin sizing). Sub-dollar = the entry fill price < \$1.
    cd research && python3 scripts/news/pr_book_ibkr_fees.py > data/news/pr_study/book_ibkr_fees.md
"""
import sys
sys.argv = sys.argv[:1]
import numpy as np, pandas as pd
src = open('scripts/news/pr_book_pf.py').read().split('# 1 reverse split')[0]
exec(src)                                      # MAKE, TAKE, pl(), ld(), ssr_aware(), pf()


def side_fee(q, V, taken, made, px):
    comm = np.minimum(np.maximum(0.0035 * q, 0.35), 0.01 * V) * 1.000735
    clr = np.minimum(0.0002 * q, 0.005 * V)
    exch = np.where(px < 1, 0.003 * V * taken / q.where(q > 0, 1), 0.003 * taken - 0.002 * made)
    return comm + clr + exch + 0.000003 * q


def pl_ib(d, k, x, side):
    q, px, tk = d['q_' + k], d['px_' + k], d['tk_' + k]
    kx = f'{k}|{x}'; xc, xm, xt = d['xc_' + kx], d['xm_' + kx], d['xt_' + kx]
    f = (q > 0) & xc.notna()
    g = (px * q - xc) if side == 'short' else (xc - px * q)
    fee = side_fee(q, px * q, tk, q - tk, px) + side_fee(q, xc, xt, xm, xc / q.where(q > 0, 1)) + 0.0000206 * (px * q if side == 'short' else xc)
    old, _ = pl(d, k, x, side)
    return pd.DataFrame({'f': f.values, 'old': old.values, 'ib': (g - fee).where(f, 0.0).values, 'px': px.values, 'V': (px * q).values})


def ssr_ib(d, tk, mk, x):
    a, b = pl_ib(d, tk, x, 'short'), pl_ib(d, mk, x, 'short')
    m = d.ssr.astype(bool).values
    a.loc[m] = b.loc[m].values
    return a


rows = []


def add(name, r):
    r = r[r.f.astype(bool)]
    sub = r.px < 1
    def pfw(x): s = x.sort_values(ascending=False); return round(pf(s.iloc[3:]), 2)
    rows.append({'book': name, 'fills': len(r), 'sub-$1': f'{int(sub.sum())} ({sub.mean() * 100:.0f}%)',
                 '$ old': round(r.old.sum()), '$ IBKR': round(r.ib.sum()),
                 'PF old': round(pf(r.old), 2), 'PF IBKR': round(pf(r.ib), 2), 'IBKR w/o top 3': pfw(r.ib),
                 'IBKR sub-$1: $ / PF': f'{r.ib[sub].sum():+,.0f} / {pf(r.ib[sub]):.2f}' if sub.any() else '—',
                 'IBKR ≥ $1: $ / PF': f'{r.ib[~sub].sum():+,.0f} / {pf(r.ib[~sub]):.2f}' if (~sub).any() else '—'})


X = 'step30 fb1800'
# 1 reverse split short (wire), SSR-aware
d = ld('data/news/pr_fill_short_rs/sim_peg.parquet').merge(pd.read_parquet('data/news/borrow/reverse_split_ssr.parquet')[['id', 'ssr']], on='id')
add('reverse split short (wire, SSR-aware)', ssr_ib(d, 'take|500bp', 'peg inside 300s|500bp', X))
d0 = ld('data/news/pr_fill_short_rs/sim.parquet'); add('  reverse split, maker only (join mid)', pl_ib(d0, 'join mid 300s|50bp', 'step60 fb2400', 'short'))
# 2 guidance lowered short
d = ld('data/news/pr_fill_gl/sim.parquet'); add('guidance-lowered short', pl_ib(d, 'step 3s|500bp', X, 'short'))
# 3 deep-discount offering ≤ −30 %
S = ld('data/news/pr_fill_ot/sim_peg.parquet'); S = S[S.event == 'offering_priced']
D = pd.read_parquet('data/news/pr_study/dilution_events.parquet')[['id', 'eff_discount']]
S = S.merge(D, on='id', how='left').merge(pd.read_parquet('data/news/borrow/offering_ssr.parquet')[['id', 'ssr']], on='id', how='left'); S['ssr'] = S.ssr.fillna(False)
for nm, m in [('deep-discount offering short (eff ≤ −30%)', S.eff_discount <= -0.3), ('  CONTROL mild discount (> −10%)', S.eff_discount > -0.1)]:
    add(nm, ssr_ib(S[m].reset_index(drop=True), 'take|500bp', 'peg inside 300s|500bp', X))
# 4 RTH offering short
d = ld('data/news/pr_fill_ot/sim.parquet').query("sess=='rth' and event=='offering_priced'").merge(pd.read_parquet('data/news/borrow/offer_trial_rth_ssr.parquet')[['id', 'ssr']], on='id')
add('RTH offering short (SSR-aware)', ssr_ib(d, 'take1 3s|200bp', 'step 3s|500bp', X))
# 5 contract long, premarket
v = ld('data/news/pr_fill_v2/sim.parquet'); d = v[(v.delay == 3) & (v.sess == 'pre') & (v.event == 'contract_or_purchase_order')]
add('contract long (premarket)', pl_ib(d, 'step 3s|500bp', 'step10 fb300', 'long'))
# 6 sales breakout $20-100M
S = ld('data/news/pr_fill_sales/sim.parquet'); E = pd.read_parquet('data/news/pr_study/sales_breakout_sim_events.parquet')[['id', 'tier', 'breakout', 'guidance']]; E['id'] = E.id.astype(str)
S = S.merge(E.drop_duplicates('id'), on='id', how='left'); b = S[(S.breakout >= 0.2) & (S.tier == '$20-100M')]
add('sales breakout long ($20-100M)', pl_ib(b, 'step 3s|500bp', 'step10 fb300', 'long'))
# 7 §25 wire delisting short (HARD), SSR-aware
d = ld('data/news/pr_fill_dl/sim.parquet').merge(pd.read_parquet('data/news/borrow/delisting_hard_ssr.parquet')[['id', 'ssr']], on='id')
add('delisting short (wire §25, SSR-aware)', ssr_ib(d, 'take|500bp', 'peg inside 300s|500bp', X))
# 8 §28j EDGAR filing shorts, SSR-aware, exit step30 fb300
E = pd.read_parquet('data/news/edgar_llm/fill_short_events.parquet')[['id', 'fam']]
d = ld('data/news/pr_fill_edgar/sim.parquet').merge(pd.read_parquet('data/news/edgar_llm/fill_short_ssr.parquet')[['id', 'ssr']], on='id').merge(E, on='id')
for fam in ('delisting', 'reverse_split'):
    x = d[d.fam == fam].reset_index(drop=True)
    add(f'EDGAR {fam} short (§28j, no floor)', ssr_ib(x, 'take|500bp', 'peg inside 300s|500bp', 'step30 fb300'))

print('# News books — Lightspeed per-share fees (old) vs IBKR Pro Tiered, \\$5k a signal\n')
print(pd.DataFrame(rows).to_markdown(index=False))
