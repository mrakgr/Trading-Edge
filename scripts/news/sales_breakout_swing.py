#!/usr/bin/env python3
r"""§38 — the SALES BREAKOUT as a SWING long (user 2026-12-13: "How these trades perform not just 30m after the breakout, but up
to several days after … They could be potential swing longs. I know that Pradeep Bonde teaches that earnings acceleration
leads to explosive moves, so we should test that.")

Events: every quarterly USD earnings release with tape and 4 prior FILED quarters (pr_sales_breakout.py: breakout = revenue /
max(last 4 quarters) − 1), both eras (NewsWare 2023-09 → 2025-11 + Benzinga 2025-11 → 2026-10), one per ticker-day.
Day 0 = the first regular session that closes AFTER the release (pre-market / RTH release → that day; after-hours → the next
trading day). Entry at day 0's CLOSE (no opening-print issue). Exits at the close of day +1 / +3 / +5 / +10 / +20.
Prices: daily_adjusted (causal) as V = close × n — a split between entry and exit cancels; dividends ignored (small caps).
EP features (Pradeep Bonde's "episodic pivot"): day-0 reaction = V_0 / V_−1 − 1; day-0 volume / the prior 20-day average.
Controls: the same horizons for every earnings release in the tier (the base rate), and by breakout band. Simple returns,
no costs (a swing long pays one spread; add ~0.5-1 % for \$20-100M names).

    cd research && python3 scripts/news/sales_breakout_swing.py > data/news/pr_study/sales_breakout_swing.md 2> logs/news_sales_breakout_swing.log
"""
import duckdb, numpy as np, pandas as pd

H = (1, 3, 5, 10, 20)
E = pd.concat([pd.read_parquet('data/news/pr_study_nw/sales_breakout_events.parquet').assign(era='newsware'),
               pd.read_parquet('data/news/pr_study/sales_breakout_events.parquet').assign(era='benzinga')], ignore_index=True)
E = E[(E.sess != 'overnight') & E.breakout.notna()].sort_values(['ticker', 'day']).drop_duplicates(['ticker', 'day'])
E['rev_yoy'] = E.revenue / E.revenue_year_ago - 1
con = duckdb.connect('data/trading.db', read_only=True)
con.execute("set memory_limit='4GB'")
con.register('ev', E[['ticker', 'day']].drop_duplicates())
D = con.execute("""
    select d.ticker, d.date::varchar as date, d.close * d.n as v, d.volume
    from daily_adjusted d join (select distinct ticker from ev) t using (ticker)
    where d.date >= '2023-07-01' order by d.ticker, d.date""").df()
cal = sorted(D.date.unique())
rows = []
for t, g in D.groupby('ticker'):
    g = g.reset_index(drop=True)
    dates = g.date.values
    for r in E[E.ticker == t].itertuples():
        d0 = r.day if r.sess in ('pre', 'rth') else None
        i = np.searchsorted(dates, r.day, side='left') if d0 else np.searchsorted(dates, r.day, side='right')
        if i >= len(g) or i < 21: continue
        if d0 and dates[i] != r.day: continue                       # no daily bar on the release day
        v0, vm1 = g.v.iloc[i], g.v.iloc[i - 1]
        out = dict(ticker=t, day=r.day, d0=dates[i], era=r.era, tier=r.tier, sess=r.sess, breakout=r.breakout, rev_yoy=r.rev_yoy,
                   guidance=r.guidance, react0=v0 / vm1 - 1, vol0=g.volume.iloc[i] / g.volume.iloc[i - 20:i].mean())
        for h in H:
            out[f'd{h}'] = g.v.iloc[i + h] / v0 - 1 if i + h < len(g) else np.nan
        rows.append(out)
R = pd.DataFrame(rows)
R['band'] = pd.cut(R.breakout, [-1, 0, 0.2, 0.5, 1.0, 1e9], labels=['< 0 (no breakout)', '0-20 %', '20-50 %', '50-100 %', '≥ 100 %'])


def agg(g):
    d = dict(n=len(g))
    for h in H:
        x = g[f'd{h}'].dropna()
        d[f'+{h}d'] = f'{x.mean() * 100:+.1f} / {x.median() * 100:+.1f} ({(x > 0).mean() * 100:.0f}%)' if len(x) else ''
    return pd.Series(d)


print('# §38 The sales breakout as a SWING long — close of day 0 → close of day +h\n')
print(f'{len(R):,} earnings releases with a 4-quarter history and daily bars ({R.era.value_counts().to_dict()}), {R.day.min()} → {R.day.max()}. '
      f'Cells: mean / median (share up), %, no costs.\n')
for tier in ('$20-100M', '<$20M', '>$100M'):
    x = R[R.tier == tier]
    print(f'## {tier} — by breakout band\n'); print(x.groupby('band', observed=True).apply(agg, include_groups=False).to_markdown(), '\n')
b = R[(R.tier == '$20-100M') & (R.breakout >= 0.5)]
print('## $20-100M, breakout ≥ 50 % — by era, guidance, and the episodic-pivot day-0 reaction / volume\n')
for k, s in (('era', b.era), ('guidance raised', b.guidance.eq('raised')),
             ('day-0 reaction', pd.cut(b.react0, [-1, 0, 0.05, 0.15, 9], labels=['down', '0-5 %', '5-15 %', '≥ 15 %'])),
             ('day-0 volume / 20-day avg', pd.cut(b.vol0, [0, 2, 4, 1e9], labels=['< 2×', '2-4×', '≥ 4×'])),
             ('rev y/y', pd.cut(b.rev_yoy, [-1, 0.5, 1.0, 1e9], labels=['< 50 %', '50-100 %', '≥ 100 %']))):
    print(f'### {k}\n'); print(b.groupby(s, observed=True).apply(agg, include_groups=False).to_markdown(), '\n')
ep = R[(R.react0 >= 0.10) & (R.vol0 >= 3)]
print('## Every tier: the EPISODIC PIVOT (day-0 up ≥ 10 % on ≥ 3× volume) × breakout\n')
print(ep.groupby('band', observed=True).apply(agg, include_groups=False).to_markdown(), '\n')
R.to_parquet('data/news/pr_study/sales_breakout_swing.parquet', index=False)
