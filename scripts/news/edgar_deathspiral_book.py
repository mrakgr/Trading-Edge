#!/usr/bin/env python3
r"""§34b — ONE death-spiral SHORT book: §33's floating-price convertibles + §34's toxic-warrant offerings (a reset or a
zero-price / alternative cashless exercise), small caps 2024-01 → 2026-11 (user 2026-12-11: "Yes" to the borrow check and the
combined book). Borrow: borrow_check.py --system file (account 2) for both lists; BORROWABLE = ≥ \$5k available before the
entry close. Short \$5k at the entry close, cover at the close +20 / +60 trading days (split-adjusted), borrow = the entry fee
× calendar days / 360, IBKR commissions as taker both sides (as §33b). One position per issuer: a second event within the
hold of an open short on the same name is skipped.
    cd research && python3 scripts/news/edgar_deathspiral_book.py > data/news/edgar_llm/deathspiral_book.md
"""
import sys
sys.argv = sys.argv[:1]
import numpy as np, pandas as pd
exec(open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0])     # side_fee(), pf()
V = 5000.0


def borrow(path):
    B = pd.read_parquet(path); B['entry_day'] = pd.to_datetime(B.date).dt.strftime('%Y-%m-%d')
    return B[['ticker', 'entry_day', 'status', 'avail_known', 'fee']].drop_duplicates(['ticker', 'entry_day'])


C = pd.read_parquet('data/news/edgar_llm/convertible_events.parquet'); C = C[C.kind == 'floating'].assign(family='floating convertible')
C = C.merge(borrow('data/borrow_ibkr/signals_file_convertible_signals.parquet'), on=['ticker', 'entry_day'], how='left')
W = pd.read_parquet('data/news/edgar_llm/offering_drift_events.parquet'); W = W[W.toxic].assign(family='toxic warrants')
W = W.merge(borrow('data/borrow_ibkr/signals_file_toxicwarrant_signals.parquet'), on=['ticker', 'entry_day'], how='left')
cols = ['ticker', 'entry_day', 'i0', 'p0', 'family', 'status', 'avail_known', 'fee', 'r20', 'r60', 'x20', 'x60']
E = pd.concat([C[cols], W[cols]]).sort_values(['ticker', 'i0']).reset_index(drop=True)
E['borrowable'] = (E.status == 'ok') & (E.avail_known * E.p0 >= 5000)
E['year'] = E.entry_day.str[:4]
for h, cal in ((20, 28), (60, 87)):
    q = V / E.p0; xv = (V * (1 + E[f'r{h}'])).clip(lower=1)
    fees = side_fee(q, pd.Series(V, index=E.index), q, q * 0, E.p0) + side_fee(q, xv, q, q * 0, xv / q) + 0.0000206 * V
    E[f'net{h}'] = -E[f'r{h}'] * V - E.fee.fillna(0) / 100 * cal / 360 * V - fees
    keep, last = [], {}
    for r in E.itertuples():
        ok = r.ticker not in last or r.i0 >= last[r.ticker] + h
        keep.append(ok)
        if ok: last[r.ticker] = r.i0
    E[f'one{h}'] = keep


def summ(g, h):
    n = g[f'net{h}'].dropna(); s = n.sort_values(ascending=False)
    yrs = 2.87
    return pd.Series(dict(trades=len(n), per_year=len(n) / yrs, open_at_once=len(n) / yrs * h / 252, net_usd=n.sum(), usd_per_year=n.sum() / yrs,
                          mean_pct=n.mean() / V * 100, PF=pf(n), PF_wo3=pf(s.iloc[3:]), win=(n > 0).mean() * 100, worst_pct=n.min() / V * 100,
                          fee_med=g.fee.median()))


print('# §34b — the death-spiral short book (floating convertibles + toxic warrants), IBKR borrow + fees, \\$5k a short\n')
print(f'{len(E)} events ({E.family.value_counts().to_dict()}); borrowable {E.borrowable.sum()}.\n')
for h in (20, 60):
    B = E[E.borrowable & E[f'one{h}']]
    print(f'## hold {h} trading days — borrowable, one short per name at a time\n')
    rows = {'all borrowable': summ(B, h), 'fee ≤ 50 %': summ(B[B.fee <= 50], h), 'fee ≤ 20 %': summ(B[B.fee <= 20], h),
            'fee > 100 %': summ(B[B.fee > 100], h)}
    print(pd.DataFrame(rows).T.round(2).to_markdown(), '\n')
    L = B[B.fee <= 50]
    print(f'### fee ≤ 50 %, by family / year\n')
    print(L.groupby('family').apply(lambda g: summ(g, h), include_groups=False).round(2).to_markdown(), '\n')
    print(L.groupby('year').apply(lambda g: summ(g, h), include_groups=False).round(2).to_markdown(), '\n')
E.to_parquet('data/news/edgar_llm/deathspiral_book.parquet', index=False)
