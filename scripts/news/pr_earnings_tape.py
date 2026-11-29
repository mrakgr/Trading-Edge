#!/usr/bin/env python3
r"""News — EARNINGS ACCELERATION × the tape (user 2026-11-29). Facts from pr_llm_earnings_batch.py
(data/news/pr_llm/earnings_haiku55/facts.parquet).

  growth        revenue / revenue a year ago − 1 (the stated numbers; else the growth the release states); the same for
                diluted EPS (vs |EPS a year ago|) and whether net income TURNED positive
  acceleration  this quarter's revenue growth − the same company's growth in its PREVIOUS quarterly release, 60-130 days
                earlier (knowable: both releases are out before the trade)
Trade: buy at the \$5k VWAP from release + 5 s, sell at + 5 / 30 min (f_300 / f_1800). UNCLIPPED simple returns, by
liquidity tier; H1 < 2026-05-25 ≤ H2.

    cd research && python3 scripts/news/pr_earnings_tape.py > data/news/pr_study/earnings_tape.md 2> logs/news_pr_earnings_tape.log
"""
import sys
sys.path.insert(0, 'scripts/news')
import numpy as np, pandas as pd
import pr_tape_report as R

SPLIT = '2026-05-25'
QTR = ['quarter', 'preliminary_quarter']
TIERS = {'<$20M': 'data/news/pr_study/llm_tape_events.parquet', '$20-100M': 'data/news/pr_study/llm_tape_events_20_100.parquet',
         '>$100M': 'data/news/pr_study/llm_tape_events_100plus.parquet'}


def facts():
    F = pd.read_parquet('data/news/pr_llm/earnings_haiku55/facts.parquet')
    F = F[F.result == 'succeeded'].copy()
    meta = pd.concat([pd.read_parquet(f, columns=['id', 'ticker', 'day']) for f in
                      ('data/news/pr_llm/full_input.parquet', 'data/news/pr_llm/full_input_liquid.parquet')])
    meta['id'] = meta.id.astype(str)
    F = F.merge(meta.drop_duplicates('id'), on='id', how='left')
    pos = lambda x: x.where(x > 0)
    g = pos(F.revenue) / pos(F.revenue_year_ago) - 1
    F['rev_g'] = g.where(g.notna(), F.revenue_growth_pct_stated / 100)
    F['eps_g'] = (F.eps_diluted - F.eps_diluted_year_ago) / F.eps_diluted_year_ago.abs().where(F.eps_diluted_year_ago.abs() > 0)
    F['turned_profit'] = (F.net_income > 0) & (F.net_income_year_ago < 0)
    F['quarterly'] = F.period_type.isin(QTR)
    q = F[F.quarterly & F.rev_g.notna()].sort_values(['ticker', 'day'])
    prev = q.groupby('ticker')[['day', 'rev_g', 'eps_g']].shift(1)
    gap = (pd.to_datetime(q.day) - pd.to_datetime(prev.day)).dt.days
    q['rev_accel'] = (q.rev_g - prev.rev_g).where(gap.between(60, 130))
    q['eps_accel'] = (q.eps_g - prev.eps_g).where(gap.between(60, 130))
    return F.merge(q[['id', 'rev_accel', 'eps_accel']], on='id', how='left')


def summ(g):
    r30, r5 = g.R30, g.R5
    s = r30.sort_values(ascending=False)
    return pd.Series(dict(n=len(g), R5=r5.mean() * 100, R30=r30.mean() * 100, wo_top3=s.iloc[3:].mean() * 100 if len(s) > 3 else np.nan,
                          median=r30.median() * 100, win=(r30 > 0).mean() * 100,
                          h1=r30[g.day < SPLIT].mean() * 100, h2=r30[g.day >= SPLIT].mean() * 100))


def main():
    F = facts()
    print('# Earnings acceleration × the tape\n')
    print(f'{len(F)} releases extracted; quarterly with revenue growth {int((F.quarterly & F.rev_g.notna()).sum())}; with an '
          f'acceleration (previous quarter in 60-130 days) {int(F.rev_accel.notna().sum())}.\n')
    for tier, f in TIERS.items():
        e = pd.read_parquet(f); e['id'] = e.id.astype(str)
        e = e[(e.w_5 <= 60) & e.f_5.gt(0) & e.f_1800.gt(0)]
        e = e.merge(F.drop(columns=['ticker', 'day']), on='id', how='inner')
        e['R30'] = e.f_1800 / e.f_5 - 1; e['R5'] = e.f_300 / e.f_5 - 1; e['first10'] = e.p_10 / e.p_0 - 1
        if len(e) == 0: continue
        print(f'## {tier}: {len(e)} tradeable earnings releases\n')
        B = [('revenue growth YoY', pd.cut(e.rev_g, [-9, -0.1, 0.0, 0.2, 0.5, 1.0, 1e9])),
             ('revenue ACCELERATION (pp)', pd.cut(e.rev_accel, [-1e9, -0.2, 0.0, 0.1, 0.25, 0.5, 1e9])),
             ('EPS growth YoY', pd.cut(e.eps_g, [-1e9, -0.5, 0.0, 0.5, 1.0, 1e9])),
             ('EPS ACCELERATION', pd.cut(e.eps_accel, [-1e9, -0.5, 0.0, 0.5, 1e9])),
             ('net income turned positive', e.turned_profit), ('guidance', e.guidance), ('record revenue claimed', e.record_revenue_claimed)]
        for nm, b in B:
            t = e.groupby(b, observed=True).apply(summ)
            print(f'### {nm}\n'); print(R.md(t.reset_index(), '{:.2f}'), '\n')
        m = (e.rev_accel >= 0.25) | (e.turned_profit & (e.rev_g > 0.2))
        print('### Acceleration ≥ 25 pp or turned profitable with growth > 20% — × the first 10 s\n')
        t = e[m].groupby(pd.cut(e[m].first10, [-9, -0.01, 0.01, 0.05, 9]), observed=True).apply(summ)
        print(R.md(t.reset_index(), '{:.2f}'), '\n')
    F.to_parquet('data/news/pr_llm/earnings_haiku55/facts_growth.parquet', index=False)


if __name__ == '__main__':
    main()
