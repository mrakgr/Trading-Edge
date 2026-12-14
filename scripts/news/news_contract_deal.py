#!/usr/bin/env python3
r"""§41f — the premarket CONTRACT LONG: held to the close, and the deal's size relative to the company (user 2026-12-15: "Would holding
these contract longs for longer, maybe until the close do better? … look into how large these deals are relative to the company's
size. Maybe once we do that we'll find some edge there even in the large caps or thin stocks").
Fills: the \$20-100M book (stops_all_books.py) + the thin / \$100M+ sims of §41e (data/news/contract_heat; h5 ≥ 1.5 + 300 cold);
step 3 s entry, IBKR fees, \$5k. Deal size = the label's deal_or_contract_value_usd (46 % of releases); market cap = Massive
shares outstanding the day before (pr_dilution.shares_out, cached) × p_0. Exits: the book's +30 min (step10 fb300); the close
(the 16:00 print; the 30-min trade's fees kept, as §41a).
    cd research && python3 scripts/news/news_contract_deal.py > data/news/contract_heat/deal.md 2> logs/news_contract_deal.log
"""
import io, contextlib, json, os, sys
sys.argv = sys.argv[:1]
from concurrent.futures import ThreadPoolExecutor
src = open('scripts/news/stops_all_books.py').read().split("con = duckdb.connect()")[0]
with contextlib.redirect_stdout(io.StringIO()): exec(src)                       # B, mk, ld, pl_ib, pf
sys.path.insert(0, 'scripts/news'); from pr_dilution import shares_out
old = B['contract long'].assign(tier='20_100', sample='book')
new = ld('data/news/contract_heat/sim.parquet'); new['id'] = new.id.astype(str); new = new[new.delay == 3]
ev = pd.read_parquet('data/news/contract_heat/events.parquet')[['id', 'tier', 'sample']]
nn = new.merge(ev, on='id').reset_index(drop=True)
r = mk(nn, 'step 3s|500bp', 'long', XL, 'x'); r['era'] = np.where(r.day >= '2025-11-24', 'benzinga', 'newsware')
r = r.merge(nn[['ticker', 'day', 't0', 'tier', 'sample']], on=['ticker', 'day', 't0'], how='left')
C = pd.concat([old, r], ignore_index=True)
L = pd.concat([pd.read_parquet(f, columns=['ticker', 'day', 't0', 'p_0', 'deal_or_contract_value_usd', 'counterparty_is_large_well_known_company',
                                           'agreement_status', 'title'])
               for f in ('data/news/pr_study/llm_tape_events_20_100.parquet', 'data/news/pr_study_nw/llm_tape_events_20_100.parquet',
                         'data/news/pr_study/llm_tape_events.parquet', 'data/news/pr_study_nw/llm_tape_events.parquet',
                         'data/news/pr_study/llm_tape_events_100plus.parquet', 'data/news/pr_study_nw/llm_tape_events_100plus.parquet')]).drop_duplicates(['ticker', 'day', 't0'])
C = C.merge(L, on=['ticker', 'day', 't0'], how='left')
bk = pd.read_parquet('data/news/contract_heat/book_all.parquet')[['ticker', 'day', 'med60', 'adv5', 'adv20', 'h5']].drop_duplicates(['ticker', 'day'])
C = C.merge(bk, on=['ticker', 'day'], how='left')
key = json.load(open(os.path.expanduser('~/.config/massive/credentials')))['massive_api_key']
with ThreadPoolExecutor(8) as ex:
    so = list(ex.map(lambda tk: shares_out(tk[0], tk[1], key), zip(C.ticker, C.day)))
C['shares'] = [x.get('sc') or x.get('w') for x in so]
C['mcap'] = C.shares * C.p_0
C['deal_mc'] = C.deal_or_contract_value_usd / C.mcap
con = duckdb.connect(); con.execute("SET memory_limit='3GB'")
moc = {}
for d, g in C[['ticker', 'day']].drop_duplicates().groupby('day'):
    con.register('tk', g[['ticker']])
    moc.update({(t, d): p for t, p in con.execute(f"""select ticker, arg_max(vwap, bucket) from read_parquet('data/intraday_1s_slim/{d}.parquet') join tk using (ticker)
                                                     where bucket <= 57600 and volume > 0 group by 1""").fetchall()})
    con.unregister('tk')
C['close'] = [(moc.get((t, d), np.nan) - p) * q - f for t, d, p, q, f in zip(C.ticker, C.day, C.px, C.q, C.fee)]
C.to_parquet('data/news/contract_heat/deal_book.parquet', index=False)


def row(nm, g, c='ib'):
    x = g[c].dropna(); s = x.sort_values(ascending=False)
    return (f"| {nm} | {len(x)} | {x.sum():,.0f} | {x.mean() / 50 if len(x) else 0:+.2f} % | {pf(x):.2f} ({pf(s.iloc[3:]):.2f}) | "
            f"{pf(g[g.era == 'benzinga'][c].dropna()):.2f}/{g[g.era == 'benzinga'][c].notna().sum()} · {pf(g[g.era == 'newsware'][c].dropna()):.2f}/{g[g.era == 'newsware'][c].notna().sum()} |")


H = '| set | fills | \\$ total | per | PF (w/o 3) | Benzinga · NewsWare |\n|---|---|---|---|---|---|'
core = (C.adv20 >= 20e6) & (C.adv20 < 100e6) & (C.h5 >= 1.5)
print('# §41f — the premarket contract long: the close hold and the deal size vs the company\n')
print(f'{len(C)} fills; market cap found {C.mcap.notna().mean():.0%}; deal value labelled {C.deal_or_contract_value_usd.notna().mean():.0%}; both {C.deal_mc.notna().mean():.0%}\n')
print('## 1. +30 min vs the close\n'); print(H)
for nm, m in (('core (20-day mean \\$20-100M & h5 ≥ 1.5)', core), ('\\$20-100M, h5 < 1.5', (C.adv20 >= 20e6) & (C.adv20 < 100e6) & (C.h5 < 1.5)),
              ('thin (< \\$20M), h5 ≥ 1.5', (C.adv20 < 20e6) & (C.h5 >= 1.5)), ('\\$100M+, h5 ≥ 1.5', (C.adv20 >= 100e6) & (C.h5 >= 1.5))):
    print(row(nm + ', +30 min', C[m])); print(row(nm + ', close', C[m], 'close'))
print('\n## 2. deal value / market cap (labelled deals only), +30 min\n')
bins = [0, 0.01, 0.05, 0.2, 1, 1e9]; lab = ['< 1 %', '1-5 %', '5-20 %', '20-100 %', '≥ 100 %']
C['dmc'] = pd.cut(C.deal_mc, bins, labels=lab, right=False)
for nm, m in (('all tiers', C.deal_mc.notna()), ('thin (< \\$20M)', C.adv20 < 20e6), ('\\$20-100M', (C.adv20 >= 20e6) & (C.adv20 < 100e6)),
              ('\\$100M+', C.adv20 >= 100e6), ('core', core)):
    print(f'### {nm}\n'); print(H)
    for k, g in C[m & C.deal_mc.notna()].groupby('dmc', observed=True): print(row(str(k), g))
    print(row('no deal value labelled', C[m & C.deal_or_contract_value_usd.isna()])); print()
print('## 3. the counterparty and the agreement status (all tiers, +30 min)\n'); print(H)
for k, g in C.groupby(C.counterparty_is_large_well_known_company.astype(str)): print(row(f'large well-known counterparty = {k}', g))
for k, g in C.groupby(C.agreement_status.astype(str)): print(row(f'agreement status = {k}', g))
