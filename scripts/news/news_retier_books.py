#!/usr/bin/env python3
r"""§41b — the other news books by the 60-DAY MEDIAN \$ volume (user 2026-12-15, check 2: the books' tiers use adv20_prior = the
20-day MEAN, which put recently-hot thin names in the liquid tiers of the fade, §40l-m). Every book's fills (their own entries, the
30-min exit, both eras; assembled by stops_all_books.py + news_hold_rule.py), split by med60 = the median total daily \$ volume of the
60 days before D; plus, for the two \$20-100M long books, the labelled events the mean-based tier left out but the median would take.
    cd research && python3 scripts/news/news_retier_books.py > data/news/retier_books.md 2> logs/news_retier_books.log
"""
import io, contextlib, sys
sys.argv = sys.argv[:1]
import duckdb, numpy as np, pandas as pd
src = open('scripts/news/stops_all_books.py').read().split("con = duckdb.connect()")[0]
with contextlib.redirect_stdout(io.StringIO()): exec(src)                       # B: the five books
hsrc = open('scripts/news/news_hold_rule.py').read().split("con = duckdb.connect()")[0]
g2 = {}
with contextlib.redirect_stdout(io.StringIO()): exec(hsrc, g2)
B['deep-discount offering short'] = g2['R'][g2['R'].book == 'deep-discount offering'].reset_index(drop=True)
ALL = pd.concat([r.assign(book=k)[['book', 'ticker', 'day', 't0', 'era', 'ib']] for k, r in B.items()], ignore_index=True)


def med60(df):
    tl = "', '".join(df.ticker.unique())
    q = ("select ticker, regexp_extract(filename, '(\\d{4}-\\d{2}-\\d{2})', 1) as day, dv_pre + dv_rth + dv_post as dv "
         "from read_parquet('%s/stats/*.parquet', filename = true) where ticker in ('" + tl + "')")
    sv = pd.concat([duckdb.sql(q % p).df().assign(o=i) for i, p in enumerate(('data/news/pilot', 'data/news/pr_study', 'data/news/pr_study_nw'))])
    sv = sv.sort_values('o').drop_duplicates(['ticker', 'day'])
    m = duckdb.sql("""select ticker, day, median(dv) over w as med60,
                      avg(dv) over (partition by ticker order by day rows between 20 preceding and 1 preceding) as adv20 from sv
                      window w as (partition by ticker order by day rows between 60 preceding and 1 preceding)""").df()
    return df.merge(m, on=['ticker', 'day'], how='left')


ALL = med60(ALL)
ALL['med_tier'] = pd.cut(ALL.med60, [0, 20e6, 100e6, 1e13], labels=['< \\$20M', '\\$20-100M', '≥ \\$100M'], right=False)
ALL['mean_tier'] = pd.cut(ALL.adv20, [0, 20e6, 100e6, 1e13], labels=['< \\$20M', '\\$20-100M', '≥ \\$100M'], right=False)
print('# §41b — the news books by the 60-day median \\$ volume (30-min exits, both eras, \\$5k, IBKR fees)\n')
for bk, g in ALL.groupby('book'):
    rows = []
    for (mt, md), x in g.groupby(['mean_tier', 'med_tier'], observed=True):
        s = x.ib.sort_values(ascending=False); e = {k: f'{pf(y.ib):.2f}/{len(y)}' for k, y in x.groupby('era')}
        rows.append(dict(mean_tier=mt, median_tier=md, fills=len(x), usd=round(x.ib.sum()), per_fill=f'{x.ib.mean() / 50:+.2f} %', PF=round(pf(x.ib), 2),
                         PF_wo3=round(pf(s.iloc[3:]), 2), eras=e))
    print(f'## {bk}: {len(g)} fills, \\${g.ib.sum():,.0f}, PF {pf(g.ib):.2f}\n'); print(pd.DataFrame(rows).to_markdown(index=False), '\n')

# the $20-100M long books: labelled events the MEAN tier left out that the MEDIAN would take (no fills simulated for them)
for nm, files, cond in (('contract long', ['data/news/pr_study/llm_tape_events_20_100.parquet', 'data/news/pr_study/llm_tape_events_100plus.parquet',
                                          'data/news/pr_study_nw/llm_tape_events_20_100.parquet', 'data/news/pr_study_nw/llm_tape_events_100plus.parquet',
                                          'data/news/pr_study/llm_tape_events.parquet', 'data/news/pr_study_nw/llm_tape_events.parquet'],
                         lambda E: (E.event == 'contract_or_purchase_order') & (E.sess == 'pre') & (E.n_tickers == 1)),):
    E = pd.concat([pd.read_parquet(f, columns=['id', 'ticker', 'day', 'event', 'sess', 'n_tickers', 'adv20_prior']) for f in files]).drop_duplicates('id')
    E = med60(E[cond(E)])
    inn = E.adv20_prior.between(20e6, 100e6, inclusive='left'); inm = E.med60.between(20e6, 100e6, inclusive='left')
    print(f'{nm}: labelled premarket events {len(E)}; in the mean tier {inn.sum()}, in the median tier {inm.sum()}; '
          f'mean-only (would leave) {(inn & ~inm).sum()}, median-only (would join, never simulated) {(~inn & inm).sum()}')
