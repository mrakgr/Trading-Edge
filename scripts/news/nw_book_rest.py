#!/usr/bin/env python3
r"""§36d — the REST of the press-release book on NewsWare's history, 2023-09 → 2025-11 (user 2026-12-13: "let's do it in that
order" — after the mild-offering long and the 2025 offering dip). Rules exactly as pr_book_ibkr_fees.py's Benzinga-year books:
  guidance-lowered short   every tier, earnings pass guidance = lowered; entry step 3 s ≤ s − 5 %, exit step30 fb1800
                           (borrow NOT fetched: 98-99 % were borrowable in the Benzinga year, fee ≈ 0.3 %)
  contract long            \$20-100M names, premarket contract_or_purchase_order; step 3 s ≤ +5 %, exit step10 fb300
  sales breakout long      quarterly revenue ≥ 20 % above the max of the 4 prior filed quarters, \$20-100M; step 3 s, step10 fb300
\$5k a signal, signal + 3 s, IBKR fees. Clock (§36b): PR Newswire / Newsfile receipts are LATE in the NewsWare archive.
    cd research && python3 scripts/news/nw_book_rest.py > data/news/pr_fill_nw/book_rest.md 2> logs/news_nw_book_rest.log
"""
import io, contextlib, os, sys
sys.argv = sys.argv[:1]
import numpy as np, pandas as pd

src = open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0]
src = src.replace("'ib': (g - fee).where(f, 0.0).values,", "'ib': (g - fee).where(f, 0.0).values, 'g': g.where(f, 0.0).values, 'fee': fee.where(f, 0.0).values,")
with contextlib.redirect_stdout(io.StringIO()):
    exec(src)


def agg(r):
    r = r[r.f.astype(bool)]
    if not len(r): return pd.Series(dict(fills=0))
    x = r.ib; s = x.sort_values(ascending=False)
    return pd.Series(dict(fills=len(r), move=f'{r.g.sum() / r.V.sum() * 100:+.2f}%', usd=round(x.sum()), PF=round(pf(x), 2),
                          PF_wo3=round(pf(s.iloc[3:]), 2) if len(s) > 3 else np.nan, win=f'{(x > 0).mean() * 100:.0f}%'))


def show(name, r, d, bz):
    for c in ('day', 'wire', 'tier'):
        if c in d: r[c] = d[c].values
    r['yr'] = r.day.str[:4]
    r['clock'] = np.where(r.wire.isin(['PRNewswire', 'Newsfile']), 'PRN / Newsfile (late)', 'BW / Globe / Accesswire')
    yrs = (pd.to_datetime(r.day).max() - pd.to_datetime(r.day).min()).days / 365.25
    a = agg(r)
    print(f'## {name}\n')
    print(f'NewsWare {r.day.min()} → {r.day.max()} ({yrs:.2f} yr): {a.fills} fills, \\${a.usd:,} (\\${a.usd / yrs:,.0f}/yr), PF {a.PF} '
          f'({a.PF_wo3} w/o top 3), move {a.move}, win {a.win}. Benzinga year: {bz}.\n')
    for key, nm in (('yr', 'year'), ('clock', 'clock'), ('tier', 'tier')):
        if key in r and r[key].nunique() > 1:
            print(f'By {nm}:\n'); print(r.groupby(key, observed=True).apply(agg, include_groups=False).to_markdown(), '\n')


print('# §36d The rest of the press-release book on NewsWare 2023-09 → 2025-11\n')
# guidance lowered (short)
d = ld('data/news/pr_fill_nw_gl/sim.parquet'); d['id'] = d.id.astype(str)
E = pd.read_parquet('data/news/pr_fill_nw_gl/short_events.parquet')[['id', 'wire', 'tier']].assign(id=lambda x: x.id.astype(str))
d = d.drop(columns=[c for c in ('wire', 'tier') if c in d]).merge(E.drop_duplicates('id'), on='id', how='left').reset_index(drop=True)
show('guidance-lowered short', pl_ib(d, 'step 3s|500bp', 'step30 fb1800', 'short'), d, '137 fills, \\$20,129, PF 5.41 (4.53 w/o top 3)')
# contract long, premarket, $20-100M
d = ld('data/news/pr_fill_nw_contract/sim.parquet'); d = d[(d.delay == 3) & (d.sess == 'pre')]; d['id'] = d.id.astype(str)
E = pd.read_parquet('data/news/pr_fill_nw_contract/events.parquet')[['id', 'wire']].assign(id=lambda x: x.id.astype(str))
d = d.drop(columns=[c for c in ('wire',) if c in d]).merge(E.drop_duplicates('id'), on='id', how='left').reset_index(drop=True)
show('contract long (premarket, \\$20-100M)', pl_ib(d, 'step 3s|500bp', 'step10 fb300', 'long'), d, '117 fills, \\$16,179, PF 4.68 (2.83)')
# sales breakout long, $20-100M
if os.path.exists('data/news/pr_fill_nw_sales/sim.parquet'):
    d = ld('data/news/pr_fill_nw_sales/sim.parquet'); d['id'] = d.id.astype(str)
    E = pd.read_parquet('data/news/pr_fill_nw_sales/events.parquet')[['id', 'tier', 'breakout']].assign(id=lambda x: x.id.astype(str))
    E = E.merge(pd.read_parquet('data/news/pr_fill_nw_sales/events.parquet')[['id', 'wire']].assign(id=lambda x: x.id.astype(str)).drop_duplicates('id'), on='id')
    d = d.drop(columns=[c for c in ('tier', 'breakout', 'wire') if c in d]).merge(E.drop_duplicates('id'), on='id', how='left')
    for nm, m in (('sales breakout long (≥ 20 %, \\$20-100M)', d.tier == '$20-100M'), ('  … every tier', d.tier.notna())):
        x = d[m & (d.breakout >= 0.2)].reset_index(drop=True)
        show(nm, pl_ib(x, 'step 3s|500bp', 'step10 fb300', 'long'), x, '67 fills, \\$7,772, PF 2.85 (2.10)' if 'every' not in nm else 'n/a')
