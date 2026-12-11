#!/usr/bin/env python3
r"""§33b — the death-spiral SHORT net of IBKR borrow and fees (user 2026-12-11: "Yes, run the borrow check."). Events: §33's 398
floating-price convertibles (convertible_events.parquet). Borrow: borrow_check.py --system file (account 2, 186 units) →
data/borrow_ibkr/signals_file_convertible_signals.parquet: shares available at the snapshot known before the entry close, the
fee (annual %) at the entry. BORROWABLE = ≥ \$5k available. Short \$5k at the entry close, cover at the close 20 / 60 trading
days later (split-adjusted); borrow cost = the entry fee × calendar days / 360 (the fee usually RISES in a spiral — this
understates it); IBKR Tiered commissions both sides as taker (pr_book_ibkr_fees.side_fee). No fill model (daily closes).
    cd research && python3 scripts/news/edgar_convertible_borrow.py > data/news/edgar_llm/convertible_borrow.md
"""
import sys
sys.argv = sys.argv[:1]
import numpy as np, pandas as pd
exec(open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0])     # side_fee(), pf()
E = pd.read_parquet('data/news/edgar_llm/convertible_events.parquet'); E = E[E.kind == 'floating'].copy()
B = pd.read_parquet('data/borrow_ibkr/signals_file_convertible_signals.parquet')
B['entry_day'] = pd.to_datetime(B.date).dt.strftime('%Y-%m-%d')
E = E.merge(B[['ticker', 'entry_day', 'status', 'avail_known', 'fee']].drop_duplicates(['ticker', 'entry_day']), on=['ticker', 'entry_day'], how='left')
E['borrowable'] = (E.status == 'ok') & (E.avail_known * E.p0 >= 5000)
E['year'] = E.entry_day.str[:4]
V = 5000.0
for h, cal in ((20, 28), (60, 87)):
    q = V / E.p0
    xv = V * (1 + E[f'r{h}'])                                   # the cover value (split-adjusted)
    fees = side_fee(q, pd.Series(V, index=E.index), q, q * 0, E.p0) + side_fee(q, xv.clip(lower=1), q, q * 0, (xv / q)) + 0.0000206 * V
    E[f'gross{h}'] = -E[f'r{h}'] * V
    E[f'borrow{h}'] = (E.fee.fillna(0) / 100 * cal / 360 * V)
    E[f'net{h}'] = E[f'gross{h}'] - E[f'borrow{h}'] - fees


def summ(g):
    o = dict(events=len(g), fee_med=g.fee.median(), fee_p75=g.fee.quantile(.75), px_med=g.p0.median())
    for h in (20, 60):
        n = g[f'net{h}'].dropna(); s = n.sort_values(ascending=False)
        o.update({f'n{h}': len(n), f'gross{h}_usd': g[f'gross{h}'].sum(), f'borrow{h}_usd': g[f'borrow{h}'].sum(), f'net{h}_usd': n.sum(),
                  f'net{h}_mean_pct': n.mean() / V * 100, f'PF{h}': pf(n), f'PF{h}_wo3': pf(s.iloc[3:]), f'win{h}': (n > 0).mean() * 100,
                  f'worst{h}_pct': n.min() / V * 100})
    return pd.Series(o)


print('# §33b — the floating-convertible short, net of IBKR borrow + commissions (\\$5k, entry close → close +20 / +60 trading days)\n')
print(f'{len(E)} events; borrow status {E.status.value_counts().to_dict()}; borrowable (≥ \\$5k) {E.borrowable.sum()}.\n')
for by in ('borrowable', None):
    T = summ(E).to_frame('all').T if by is None else E.groupby(by).apply(summ, include_groups=False)
    print(T.round(2).T.to_markdown(), '\n')
Bw = E[E.borrowable]
Bw['fee_bin'] = pd.cut(Bw.fee, [-1, 5, 20, 50, 100, 1e9], labels=['≤ 5 %', '5-20 %', '20-50 %', '50-100 %', '> 100 %']).astype(str)
Bw['px'] = pd.cut(Bw.p0, [0, 1, 2.5, 5, 1e9], labels=['< $1', '$1-2.50', '$2.50-5', '≥ $5']).astype(str)
for by in ('year', 'fee_bin', 'px', 'conversion_start'):
    print(f'## borrowable, by {by}\n'); print(Bw.groupby(by).apply(summ, include_groups=False).round(2).to_markdown(), '\n')
E.to_parquet('data/news/edgar_llm/convertible_short.parquet', index=False)
