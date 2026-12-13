#!/usr/bin/env python3
r"""News §36 — the REVERSE-SPLIT and HARD-DELISTING shorts on NewsWare's history, 2023-09 → 2025-11, the out-of-sample
years before the Benzinga archive (user 2026-12-13: "That will give us a more accurate picture of how much these systems
are worth").

The same pipeline and rules as the Benzinga-year books (pr_book_ibkr_fees.py #1 / #7, pr_rs_margin.py):
  events   pr_study_nw/llm_tape_events.parquet (Haiku 5.5 labels on NewsWare, t0 = NewsWare RECEIPT, rounded up to the
           second): reverse_split, and listing notices the §25 HARD title rule (pr_dl_hard_soft.py, imported) calls a
           delisting decision / OTC move / suspension. Not overnight, \$5k traded within 120 s.
  borrow   IBKR via IBorrowDesk daily (borrow_check.py file mode): the state BEFORE the release as pr_borrow_join.py —
           release before 08:50 ET → the previous day's close; 08:50-16:39 → the day's open; after → the day's close.
           BORROWABLE = available ≥ the shares of a \$5k short at p_0.
  fills    pr_fill_sim.py --side short (queue model): SSR off → take ≤ −5 %; SSR on → peg inside 300 s ≤ −5 %; exit
           step30 fb1800 (maker ratchet at +30 min, take after 30 min). IBKR Pro Tiered fees (1 % commission cap).
  margin   size = min(1, budget / Reg T requirement of a \$5k short at the signal price).

    cd research && python3 scripts/news/nw_short_books.py > data/news/pr_fill_nw/report.md 2> logs/news_nw_short_books.log
"""
import io, contextlib, sys
sys.argv = sys.argv[:1]
import numpy as np, pandas as pd

src = open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0]
src = src.replace("'ib': (g - fee).where(f, 0.0).values,", "'ib': (g - fee).where(f, 0.0).values, 'g': g.where(f, 0.0).values, 'fee': fee.where(f, 0.0).values,")
with contextlib.redirect_stdout(io.StringIO()):
    exec(src)                                           # ld(), ssr_ib(), pl_ib(), side_fee(), pf() — one copy of the fee logic
X = 'step30 fb1800'
OPEN_ET, LAST_ET = 8 * 3600 + 50 * 60, 16 * 3600 + 39 * 60

E = pd.read_parquet('data/news/pr_fill_nw/short_events.parquet')
E['id'] = E.id.astype(str)
B = pd.read_parquet('data/borrow_ibkr/signals_file_borrow_signals.parquet')
B = B.assign(day=B.date.dt.strftime('%Y-%m-%d')).drop_duplicates(['ticker', 'day'])[['ticker', 'day', 'status', 'avail_prev', 'avail_open', 'avail_close', 'fee']]
E = E.merge(B, on=['ticker', 'day'], how='left')
E['avail'] = np.select([E.t0 < OPEN_ET, E.t0 <= LAST_ET], [E.avail_prev, E.avail_open], E.avail_close)
E['borrowable'] = E.avail >= 5000 / E.p_0

S = ld('data/news/pr_fill_nw/sim.parquet')
S['id'] = S.id.astype(str)
d = S.merge(pd.read_parquet('data/news/pr_fill_nw/short_ssr.parquet')[['id', 'ssr']].assign(id=lambda x: x.id.astype(str)), on='id') \
     .merge(E[['id', 'sig', 'borrowable', 'avail', 'fee', 'status', 'p_0', 'title', 'wire', 'eff_discount']], on='id').reset_index(drop=True)
r = ssr_ib(d, 'take|500bp', 'peg inside 300s|500bp', X)
for c in ('sig', 'borrowable', 'day', 's', 'ssr', 'status', 'ticker', 'title', 'wire', 'eff_discount', 'id'):
    r[c] = d[c].values
r = r[r.f.astype(bool)].reset_index(drop=True)
p = r.s
req = np.where(p <= 2.5, 2.5 / p, np.where(p <= 5, 1.0, np.where(p <= 16.67, 5.0 / p, 0.315)))
r['w50'] = np.minimum(1.0, 50000 / (5000 * req))
r['yr'] = r.day.str[:4]
# §36b: NewsWare's PR Newswire / Newsfile receipts lag the wire by 15-80 s (late entries); BW / Globe / Accesswire are
# clean in 2023-24 and slightly late in 2025
r['clock'] = np.where(r.wire.isin(['PRNewswire', 'Newsfile']), 'PRN / Newsfile (late)', 'BW / Globe / Accesswire')
r['band'] = pd.cut(p, [0, 0.05, 0.10, 0.20, 0.50, 1, 2.5, 1e9], right=False, labels=['<5c', '5-10c', '10-20c', '20-50c', '50c-1', '1-2.5', '>2.5'])
YRS = (pd.to_datetime(r.day).max() - pd.to_datetime(r.day).min()).days / 365.25


def agg(t, w=None):
    w = np.ones(len(t)) if w is None else w
    x = t.ib * w; s = x.sort_values(ascending=False)
    return pd.Series(dict(fills=len(t), move=f'{t.g.sum() / t.V.sum() * 100:+.1f}%', fee=f'{t.fee.sum() / t.V.sum() * 100:.2f}%',
                          usd=round(x.sum()), PF=round(pf(x), 2), PF_wo3=round(pf(s.iloc[3:]), 2) if len(s) > 3 else np.nan,
                          win=f'{(x > 0).mean() * 100:.0f}%'))


print('# The reverse-split, hard-delisting and deep-discount offering shorts on NewsWare 2023-09 → 2025-11 (out of sample)\n')
print(f'{len(d)} events simulated, {len(r)} filled ({YRS:.2f} yr: {r.day.min()} → {r.day.max()}); SSR on at {r.ssr.mean() * 100:.0f} % of fills; '
      f'borrow status {r.status.value_counts().to_dict()}.\n')
r['book'] = np.select([r.sig.ne('offering_priced'), r.eff_discount <= -0.3, r.eff_discount > -0.1],
                      [r.sig, 'offering eff ≤ −30 %', 'offering mild > −10 % (control)'], 'offering other')
for sig in ('reverse_split', 'delisting_hard', 'offering eff ≤ −30 %', 'offering mild > −10 % (control)'):
    x = r[r.book == sig]; xb = x[x.borrowable]
    print(f'## {sig}\n')
    T = pd.DataFrame({'all filled, \\$5k': agg(x), 'borrowable, \\$5k': agg(xb), 'borrowable, \\$50k margin': agg(xb, xb.w50.values),
                      'borrowable, ≥ 5c, \\$50k margin': agg(xb[xb.s >= 0.05], xb[xb.s >= 0.05].w50.values)}).T
    T['usd_per_yr'] = (T.usd.astype(float) / YRS).round()
    print(T.to_markdown(), '\n')
    print('By year (borrowable, \\$5k):\n')
    print(xb.groupby('yr').apply(agg, include_groups=False).to_markdown(), '\n')
    print('By clock quality (borrowable, \\$5k) — the late wires understate:\n')
    print(xb.groupby(['clock', np.where(xb.yr == '2025', '2025', '2023-24')]).apply(agg, include_groups=False).to_markdown(), '\n')
    print('By price band (borrowable, \\$5k):\n')
    print(xb.groupby('band', observed=True).apply(agg, include_groups=False).to_markdown(), '\n')
r.to_parquet('data/news/pr_fill_nw/book.parquet', index=False)
