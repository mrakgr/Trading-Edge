#!/usr/bin/env python3
r"""§28g control: a 5-day RUN-UP with NO offering — does a stock up 1.25x+ over its 5-day low drift down over the next
5 days anyway? Every ticker-day of the whole-market daily stats (data/news/pilot/stats, 2024-01 → 2026-11):
  runup5 = close_d / the lowest open or close of the 5 days before d;  s5 = 1 − close_{d+5} / close_d (the short's return).
(The deals' s_close5 starts at p_0, the last print before the signal, not the close: close enough for a control.)

    cd research && python3 scripts/news/runup_baseline.py > logs/news_runup_baseline.log 2>&1
"""
import duckdb, numpy as np, pandas as pd

c = duckdb.connect(); c.execute("set memory_limit='4GB'; set threads=8")
q = """
with s as (
  select ticker, regexp_extract(filename, '(\\d{4}-\\d{2}-\\d{2})', 1) as day, open_px, close_px, dv_pre + dv_rth + dv_post as dv
  from read_parquet('data/news/pilot/stats/*.parquet', filename = true) where close_px > 0 and open_px > 0),
w as (
  select *, least(min(open_px) over p5, min(close_px) over p5) as low5,
         lead(close_px, 5) over (partition by ticker order by day) as c5,
         avg(dv) over (partition by ticker order by day rows between 20 preceding and 1 preceding) as adv20
  from s window p5 as (partition by ticker order by day rows between 5 preceding and 1 preceding))
select day, ticker, close_px, close_px / low5 as runup5, 1 - c5 / close_px as s5, adv20 from w
where low5 > 0 and c5 > 0 and day between '2024-01-10' and '2026-11-06'"""
B = c.execute(q).df()
print(f'{len(B):,} ticker-days')
B['ru'] = pd.cut(B.runup5, [0, 1.25, 2, 1e9], labels=['< 1.25x', '1.25-2x', '≥ 2x'])
B['px'] = pd.cut(B.close_px, [0, 1, 5, 20, 1e9], labels=['< $1', '$1-5', '$5-20', '≥ $20'])
B['liq'] = pd.cut(B.adv20, [0, 1e5, 1e6, 1e7, 1e13], labels=['< 100k', '100k-1M', '1-10M', '≥ 10M'])
B['year'] = B.day.str[:4]


def f(g):
    return pd.Series(dict(n=len(g), c5_med=g.s5.median() * 100, c5_win=(g.s5 > 0).mean() * 100, c5_mean_clip=g.s5.clip(-1, 1).mean() * 100))


print(B.groupby('ru', observed=True).apply(f, include_groups=False).round(1).to_string(), '\n')
R = B[B.runup5 >= 1.25]
for k in ('px', 'liq', 'year'):
    print(R.groupby(['ru', k], observed=True).apply(f, include_groups=False).round(1).to_string(), '\n')
R[['day', 'ticker', 'close_px', 'runup5', 's5', 'adv20']].to_parquet('data/news/edgar_llm/runup_baseline_2024_26.parquet', index=False)

# the CELLS for the matched comparison (edgar_offerings_2024_26.py): every run-up bin × price band, the baseline's median / win
B['ru2'] = pd.cut(B.runup5, [0, 1.1, 1.25, 1.5, 2, 3, 1e9], labels=['< 1.1x', '1.1-1.25x', '1.25-1.5x', '1.5-2x', '2-3x', '≥ 3x'])
cells = B.groupby(['ru2', 'px'], observed=True).s5.agg(base_n='size', base_med='median', base_win=lambda s: (s > 0).mean(),
                                                      base_mean_clip=lambda s: s.clip(-1, 1).mean()).reset_index()
cells.to_parquet('data/news/edgar_llm/runup_baseline_cells.parquet', index=False)
print(cells.round(3).to_string())
