#!/usr/bin/env python3
r"""§36f — do the OTHER news books need a stop? (user 2026-12-13: "Do any of the other setups require stops besides the deep
discount offerings?")

Each kept book, both eras (NewsWare 2023-09 → 2025-11 floored stamps + the Benzinga year), its own rules as
pr_book_ibkr_fees.py, \$5k, IBKR fees — with §36c's lag-free capped stop added, mirrored for the longs:
  short  stop above  min(1.10 × H2, 1.25 × ref10),  H2 = max(the pre-release high, the release → entry high)
  long   stop below  max(0.90 × L2, 0.75 × ref10),  L2 = min(the pre-release low,  the release → entry low)
  ref10 = the last print 10 s after the release. Armed at the entry; a 1 s vwap beyond the level → exit at the NEXT bar's
  vwap × 1.01 (short cover) / × 0.99 (long sell). The stop runs to release + 1,800 s (every book exits at +30 min).
Plus two plain widths around ref10 (±15 % / ±25 %) to see the shape.
    cd research && python3 scripts/news/stops_all_books.py > data/news/pr_fill_nw/stops_all_books.md 2> logs/news_stops_all_books.log
"""
import io, contextlib, sys
sys.argv = sys.argv[:1]
import duckdb, numpy as np, pandas as pd

src = open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0]
src = src.replace("'ib': (g - fee).where(f, 0.0).values,", "'ib': (g - fee).where(f, 0.0).values, 'g': g.where(f, 0.0).values, 'fee': fee.where(f, 0.0).values,")
with contextlib.redirect_stdout(io.StringIO()):
    exec(src)
XS, XL = 'step30 fb1800', 'step10 fb300'


def ids(df): df = df.copy(); df['id'] = df.id.astype(str); return df


def mk(d, rule, side, x, era, rule_ssr=None):
    d = d.reset_index(drop=True)
    if rule_ssr is None:
        r = pl_ib(d, rule, x, side); tin = d[f't_{rule}']; q = d[f'q_{rule}']
    else:
        r = ssr_ib(d, rule, rule_ssr, x); tin = np.where(d.ssr, d[f't_{rule_ssr}'], d[f't_{rule}']); q = np.where(d.ssr, d[f'q_{rule_ssr}'], d[f'q_{rule}'])
    r['t_in'] = np.asarray(tin) + d.t0.values; r['q'] = np.asarray(q)
    for c in ('ticker', 'day', 't0'): r[c] = d[c].values
    r['era'] = era; r['side'] = side
    return r[r.f.astype(bool)].reset_index(drop=True)


B = {}
# 1. reverse-split short (SSR-aware)
nwb = pd.read_parquet('data/news/pr_fill_nw/book.parquet'); keep = set(nwb[(nwb.book == 'reverse_split') & nwb.borrowable].id)
S = ids(ld('data/news/pr_fill_nw/sim.parquet')); S = S[S.id.isin(keep)].merge(ids(pd.read_parquet('data/news/pr_fill_nw/short_ssr.parquet'))[['id', 'ssr']], on='id')
Z = ids(ld('data/news/pr_fill_short_rs/sim_peg.parquet')).merge(ids(pd.read_parquet('data/news/borrow/reverse_split_ssr.parquet'))[['id', 'ssr']], on='id')
B['reverse-split short'] = pd.concat([mk(S, 'take|500bp', 'short', XS, 'newsware', 'peg inside 300s|500bp'),
                                      mk(Z, 'take|500bp', 'short', XS, 'benzinga', 'peg inside 300s|500bp')], ignore_index=True)
# 2. guidance-lowered short
B['guidance-lowered short'] = pd.concat([mk(ld('data/news/pr_fill_nw_gl/sim.parquet'), 'step 3s|500bp', 'short', XS, 'newsware'),
                                         mk(ld('data/news/pr_fill_gl/sim.parquet'), 'step 3s|500bp', 'short', XS, 'benzinga')], ignore_index=True)
# 3. contract long, premarket, $20-100M
c1 = ld('data/news/pr_fill_nw_contract/sim.parquet'); c1 = c1[(c1.delay == 3) & (c1.sess == 'pre')]
c2 = ld('data/news/pr_fill_v2/sim.parquet'); c2 = c2[(c2.delay == 3) & (c2.sess == 'pre') & (c2.event == 'contract_or_purchase_order')]
B['contract long'] = pd.concat([mk(c1, 'step 3s|500bp', 'long', XL, 'newsware'), mk(c2, 'step 3s|500bp', 'long', XL, 'benzinga')], ignore_index=True)
# 4. sales breakout ≥ 50 %, $20-100M
s1 = ids(ld('data/news/pr_fill_nw_sales/sim.parquet')); e1 = ids(pd.read_parquet('data/news/pr_fill_nw_sales/events.parquet'))[['id', 'tier', 'breakout']].drop_duplicates('id')
s2 = ids(ld('data/news/pr_fill_sales/sim.parquet')); e2 = ids(pd.read_parquet('data/news/pr_study/sales_breakout_sim_events.parquet'))[['id', 'tier', 'breakout']].drop_duplicates('id')
sel = lambda s, e: (lambda m: m[(m.tier == '$20-100M') & (m.breakout >= 0.5)])(s.drop(columns=[c for c in ('tier', 'breakout') if c in s]).merge(e, on='id'))
B['sales breakout long (≥ 50 %)'] = pd.concat([mk(sel(s1, e1), 'step 3s|500bp', 'long', XL, 'newsware'), mk(sel(s2, e2), 'step 3s|500bp', 'long', XL, 'benzinga')], ignore_index=True)
# 5. 13D take-private long (EDGAR, premium ≥ 10 %)
t = ids(ld('data/news/pr_fill_13d_llm/sim.parquet')); te = ids(pd.read_parquet('data/news/edgar13d/llm_events.parquet'))[['id', 'prem']].drop_duplicates('id')
t = t.merge(te, on='id'); t = t[t.prem >= 0.1]
B['13D take-private long'] = mk(t, 'take|500bp', 'long', XL, 'edgar')

con = duckdb.connect()
V = ['no stop', 'capped stop', 'ref10 ±15 %', 'ref10 ±25 %']
out_tables, worst = [], []
for name, R in B.items():
    res = {v: [] for v in V}
    for r in R.itertuples():
        b = con.execute(f"select bucket, vwap from read_parquet('data/intraday_1s_slim/{r.day}.parquet') where ticker = '{r.ticker}' "
                        f"and bucket >= 14400 and bucket <= {r.t0 + 1800} order by bucket").df()
        res['no stop'].append(r.ib)
        pre = b[b.bucket < r.t0].vwap; rel = b[(b.bucket >= r.t0) & (b.bucket <= r.t_in)].vwap
        w = b[b.bucket < r.t0 + 10].vwap; ref10 = w.iloc[-1] if len(w) else r.px
        after = b[b.bucket > r.t_in].reset_index(drop=True)
        sgn = 1 if r.side == 'short' else -1
        if sgn == 1:
            H2 = max([x for x in (pre.max() if len(pre) else None, rel.max() if len(rel) else None) if x is not None] or [np.inf])
            lv = {'capped stop': min(1.10 * H2, 1.25 * ref10), 'ref10 ±15 %': 1.15 * ref10, 'ref10 ±25 %': 1.25 * ref10}
        else:
            L2 = min([x for x in (pre.min() if len(pre) else None, rel.min() if len(rel) else None) if x is not None] or [0])
            lv = {'capped stop': max(0.90 * L2, 0.75 * ref10), 'ref10 ±15 %': 0.85 * ref10, 'ref10 ±25 %': 0.75 * ref10}
        for k, L in lv.items():
            hit = after.index[(after.vwap > L) if sgn == 1 else (after.vwap < L)]
            if len(hit):
                i = hit[0]; px = after.vwap.iloc[min(i + 1, len(after) - 1)] * (1.01 if sgn == 1 else 0.99)
                res[k].append(((r.px - px) if sgn == 1 else (px - r.px)) * r.q - r.fee)
            else:
                res[k].append(r.ib)
    for k in V: R[k] = res[k]
    row = {}
    for k in V:
        x = pd.Series(R[k]); s = x.sort_values(ascending=False)
        row[k] = f'\\${x.sum():,.0f} · PF {pf(x):.2f} ({pf(s.iloc[3:]):.2f}) · worst {x.min():,.0f} · stopped {int((R[k] != R["no stop"]).sum())}'
    out_tables.append((name, len(R), R.era.value_counts().to_dict(), row))
    worst.append((name, R.nsmallest(5, 'no stop')[['day', 'ticker', 'era', 'no stop', 'capped stop', 'ref10 ±15 %']]))

print('# §36f Do the other news books need a stop?\n')
print('Cells: \\$ total · PF (w/o top 3) · worst trade · trades the stop changed. Both eras, IBKR fees, \\$5k.\n')
print('| book | fills | ' + ' | '.join(V) + ' |'); print('|---|---|' + '---|' * len(V))
for name, n, eras, row in out_tables:
    print(f'| {name} | {n} {eras} | ' + ' | '.join(row[k] for k in V) + ' |')
print()
for name, w in worst:
    print(f'## {name}: the 5 worst trades without a stop\n'); print(w.round(0).to_markdown(index=False), '\n')
