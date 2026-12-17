#!/usr/bin/env python3
r"""§44f — the GAP LEFT at the signal measured at the ASK instead of the mid (user 2026-12-17: "Are you using the ask or the mid
price when calculating the gap?" → "Yes" to testing it). A buyer pays the ask; in a wide quote the mid overstates what is left.
Both long books that use the rule: the cash takeover (§39: single + multi-ticker sims, both eras) and the 13D take-private long
(§29e / §44e: premium ≥ 10 % over P0). Real fills: take ≤ s + 500 bp, exit step10 fb300, IBKR fees, $5k.
    cd research && python3 scripts/news/gap_left_ask.py > data/news/gap_left_ask.md 2> logs/news_gap_left_ask.log
"""
import io, contextlib, sys
import numpy as np, pandas as pd
sys.argv = sys.argv[:1]
with contextlib.redirect_stdout(io.StringIO()):
    exec(open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0])
pf = lambda x: x[x > 0].sum() / -x[x < 0].sum() if (x < 0).any() else np.inf


def book(simf, evf, price_col, extra=None):
    d = ld(simf); d['id'] = d.id.astype(str)
    E = pd.read_parquet(evf); E['id'] = E.id.astype(str)
    cols = ['id', price_col] + ([extra] if extra else [])
    d = d.merge(E[cols].rename(columns={price_col: 'deal'}), on='id', how='left')
    r = pl_ib(d, 'take|500bp', 'step10 fb300', 'long')
    d['f'] = r.f.astype(bool).values; d['ib'] = r.ib.values
    d['gap_mid'] = d.deal / d.s - 1; d['gap_ask'] = d.deal / d.ask0 - 1
    return d[d.f]


TK = pd.concat([book('data/news/pr_fill_takeover_bz/sim.parquet', 'data/news/pr_study/takeover_events.parquet', 'deal_px').assign(era='Benzinga'),
                book('data/news/pr_fill_takeover_nw/sim.parquet', 'data/news/pr_study_nw/takeover_events.parquet', 'deal_px').assign(era='NewsWare')])
D13 = book('data/news/pr_fill_13d_llm/sim.parquet', 'data/news/edgar13d/llm_events.parquet', 'offer_px', 'prem')
D13 = D13[D13.prem >= 0.10]


def row(nm, x):
    if len(x) == 0: return f'| {nm} | 0 | | | | | |'
    s = x.ib.sort_values(ascending=False)
    return (f'| {nm} | {len(x)} | {x.ib.sum():,.0f} | {x.ib.mean() / 50:+.2f} % | {pf(x.ib):.2f} ({pf(s.iloc[3:]) if len(x) > 3 else np.nan:.2f}) '
            f'| {pf(s.iloc[5:]) - 1 if len(x) > 5 else np.nan:.2f} | {x.ib.min():,.0f} |')


print('# §44f The gap left at the signal: the MID vs the ASK\n')
for nm, X in (('Cash takeover (§39, both eras, single + multi-ticker)', TK), ('13D take-private (§29e, premium ≥ 10 % over P0)', D13)):
    print(f'## {nm}: {len(X)} fills; spread at the signal median {X.spread_bp.median():.0f} bp, p90 {X.spread_bp.quantile(0.9):.0f} bp\n')
    print('| rule | fills | $ | per fill | PF (w/o top 3) | Pf1 (w/o top 5 − 1) | worst |'); print('|---|---|---|---|---|---|---|')
    for lab, m in (('no gap rule', X.gap_mid > -9), ('**gap ≥ 10 % at the MID (live)**', X.gap_mid >= 0.10),
                   ('gap ≥ 10 % at the ASK', X.gap_ask >= 0.10), ('gap ≥ 5 % at the ASK', X.gap_ask >= 0.05),
                   ('gap ≥ 7.5 % at the ASK', X.gap_ask >= 0.075),
                   ('mid ≥ 10 % but ask < 10 % (what the ask drops)', (X.gap_mid >= 0.10) & (X.gap_ask < 0.10))):
        print(row(lab, X[m]))
    dd = X[(X.gap_mid >= 0.10) & (X.gap_ask < 0.10)]
    if len(dd):
        print('\nThe trades the ask rule drops:\n')
        print(dd[['day', 'ticker', 'sess', 'bid0', 'ask0', 'spread_bp', 'deal', 'gap_mid', 'gap_ask', 'ib']].to_markdown(index=False, floatfmt='.3f'))
    print()
