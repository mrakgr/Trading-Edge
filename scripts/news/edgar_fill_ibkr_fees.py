#!/usr/bin/env python3
r"""§28j follow-up — the filing shorts under IBKR's REAL fees (user 2026-12-11: "those results might not be including
the 0.35c commission we'd be paying at IBKR"). The fill sims priced fees as Lightspeed venue fees PER SHARE (maker
+0.20c rebate, taker −0.30c) — on a 7c stock that is a ±3-4 % of value credit/charge, wrong both ways for sub-dollar names.
IBKR Pro Tiered, US (interactivebrokers.com/en/pricing/commissions-stocks.php, fetched 2026-12-11), per order (one per side):
  commission  min(max(0.0035 q, 0.35), 1 % V)       (the 1 % of trade value cap wins under \$0.35 a share)
  clearing    min(0.0002 q, 0.5 % V)                (NSCC/DTC)
  exchange    price < \$1: take 0.30 % V (Reg NMS sub-dollar access cap), make 0;  ≥ \$1: take 0.30c, make +0.20c
  regulatory  SEC 0.0000206 × sale value (the short entry), CAT 0.000003 q; pass-through ≈ 0.07 % of commission
Same per-fill gross as edgar_fill_report.py (SSR-aware entry, exit step30 fb300), sized by the margin (\$50k cap, US Reg T
short table) as §28j follow-up 2.
    cd research && python3 scripts/news/edgar_fill_ibkr_fees.py > data/news/pr_fill_edgar/ibkr_fees.md
"""
import sys
sys.argv = sys.argv[:1]
import numpy as np, pandas as pd
src = open('scripts/news/pr_book_pf.py').read().split('# 1 reverse split')[0]
exec(src)                                      # MAKE, TAKE, pl(), ld(), ssr_aware(), pf()
E = pd.read_parquet('data/news/edgar_llm/fill_short_events.parquet')[['id', 'fam', 'p_0']]
d = ld('data/news/pr_fill_edgar/sim.parquet').merge(pd.read_parquet('data/news/edgar_llm/fill_short_ssr.parquet')[['id', 'ssr']], on='id').merge(E, on='id')
X = 'step30 fb300'


def legs(d, k):
    q, px, tk = d['q_' + k], d['px_' + k], d['tk_' + k]
    kx = f'{k}|{X}'
    return q, px, tk, d['xc_' + kx], d['xm_' + kx], d['xt_' + kx]


def ibkr_side(shares, V, taken, made, px):
    comm = np.minimum(np.maximum(0.0035 * shares, 0.35), 0.01 * V)
    clr = np.minimum(0.0002 * shares, 0.005 * V)
    sub = px < 1
    exch = np.where(sub, 0.003 * V * taken / shares.where(shares > 0, 1), 0.003 * taken - 0.002 * made)
    return comm * (1 + 0.000175 + 0.00056) + clr + exch + 0.000003 * shares


rows = []
for k_take, k_peg in [('take|500bp', 'peg inside 300s|500bp')]:
    out = {}
    for name, k in (('take', k_take), ('peg', k_peg)):
        q, px, tk, xc, xm, xt = legs(d, k)
        f = (q > 0) & xc.notna()
        gross = px * q - xc
        ls = MAKE * (q - tk) - TAKE * tk + MAKE * xm - TAKE * xt
        Ve, Vx = px * q, xc
        fe = ibkr_side(q, Ve, tk, q - tk, px) + 0.0000206 * Ve + ibkr_side(q, Vx, xt, xm, xc / q.where(q > 0, 1))
        out[name] = (gross.where(f, 0.0), ls.where(f, 0.0), (-fe).where(f, 0.0), f, Ve)
    pick = lambda i: out['take'][i].where(~d.ssr, out['peg'][i])
    d['gross'], d['fee_ls'], d['fee_ib'], d['filled'], d['V'] = [pick(i) for i in range(5)]

d = d[d.filled].copy()
d['net_ls'] = d.gross + d.fee_ls
d['net_ib'] = d.gross + d.fee_ib
p = d.s                                        # the price at the signal (the sim's s), as §28j follow-ups 2-3
req = np.where(p <= 2.5, 2.5 / p, np.where(p <= 5, 1.0, np.where(p <= 16.67, 5.0 / p, 0.315)))   # margin per $ notional
d['size50'] = np.minimum(1.0, 50000 / (d.V * req))
d['band'] = pd.cut(p, [0, 0.05, 0.10, 0.20, 0.50, 1, 2.5, 1e9], right=False,
                   labels=['<5c', '5-10c', '10-20c', '20-50c', '50c-1', '1-2.5', '>2.5'])

print('# The EDGAR filing shorts — IBKR fees vs the Lightspeed per-share model\n')
print(f'{len(d)} fills 2024-01 → 2026-11 (2.87 yr), SSR-aware entry, exit {X}, \\$5k a signal unless sized.\n')
Y = 2.87


def agg(x, w=1.0):
    gross, ls, ib = (x.gross * w).sum(), ((x.gross + x.fee_ls) * w).sum(), ((x.gross + x.fee_ib) * w).sum()
    return dict(fills=len(x), gross_pct=f'{(x.gross / x.V).mean() * 100:+.1f}%', ib_fee_pct=f'{(-x.fee_ib / x.V).mean() * 100:.2f}%',
                gross_yr=round(gross / Y), ls_yr=round(ls / Y), ib_yr=round(ib / Y),
                PF_ls=round(pf(x.net_ls * w), 2), PF_ib=round(pf(x.net_ib * w), 2), PF_ib_wo3=round(pf((x.net_ib * w).sort_values(ascending=False).iloc[3:]), 2))


print('## By price band at \\$5k (per-fill mean gross move, IBKR round-trip fee as % of value)\n')
print(pd.DataFrame([dict(band=b, **agg(d[d.band == b])) for b in d.band.cat.categories]).to_markdown(index=False), '\n')
print('## Families, 5c floor, sized by a \\$50k margin cap\n')
rows = []
for fam in ('delisting', 'reverse_split', None):
    for fl in (0.05, 0.10):
        x = d[(d.s >= fl) & ((d.fam == fam) if fam else True)]
        rows.append(dict(family=fam or 'both', floor=f'{fl * 100:.0f}c', **agg(x, x.size50)))
print(pd.DataFrame(rows).to_markdown(index=False), '\n')
print('## Fee components on a \\$5k round trip, by price (taker both sides / maker both sides)\n')
for pr in (0.05, 0.07, 0.10, 0.20, 0.35, 0.50, 1.0, 2.0):
    q = pd.Series([5000 / pr]); V = pd.Series([5000.0])
    t = ibkr_side(q, V, q, q * 0, pr).iloc[0] * 2 + 0.0000206 * 5000
    m = ibkr_side(q, V, q * 0, q, pr).iloc[0] * 2 + 0.0000206 * 5000
    print(f'- \\${pr:.2f}: {q.iloc[0]:,.0f} sh — IBKR taker/taker \\${t:,.0f} ({t / 50:.2f}%), maker/maker \\${m:,.0f} ({m / 50:.2f}%); '
          f'the old model: \\${0.006 * q.iloc[0]:,.0f} charge / \\${-0.004 * q.iloc[0]:,.0f} credit')
