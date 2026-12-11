#!/usr/bin/env python3
r"""FlushFader — the opening z (S49ar) × the 5-DAY RUN-UP (user, 2026-12-10: "What if we combined z10 with something like
the 5d range? JEM in particular had a huge runup").

runup5 = p_signal × n_D / min(low × n) over the 5 trading rows BEFORE day D (daily_adjusted: raw prices, causal share
factor n — splits up to each day only, so a reverse split inside the window does not fake a run-up); range5 = max(high × n)
/ min(low × n) over the same 5 prior rows. p_signal = the 1 s price at the signal (flushfader_open_z.py). Both known
before the signal. JEM 2026-12-03 (past daily_adjusted's end, 10-30): its 5 prior days' lows/highs from the 1 s tape.

    cd research && python3 scripts/equity/flushfader_runup_z.py > data/equity/flushfader_runup_z.md 2> logs/flushfader_runup_z.log
"""
import duckdb, numpy as np, pandas as pd

B = pd.read_parquet('data/equity/buildup/trips_ff_retail.parquet')
Z = pd.read_parquet('data/equity/flushfader_open_z_w5-60.parquet')
T = B.merge(Z, on='key')
con = duckdb.connect('data/trading.db', read_only=True)
con.execute("set memory_limit='4GB'")
con.register('k', T[['symbol']].drop_duplicates())
D = con.execute("""
    select ticker as symbol, cast(date as varchar) as trade_date, n,
           min(low * n) over w as lo5, max(high * n) over w as hi5, count(*) over w as rows5
    from daily_adjusted where ticker in (select symbol from k)
    window w as (partition by ticker order by date rows between 5 preceding and 1 preceding)""").df()
T = T.merge(D, on=['symbol', 'trade_date'], how='left')
T['runup5'] = T.p_sig * T.n / T.lo5
T['range5'] = T.hi5 / T.lo5
T.loc[T.rows5 < 5, ['runup5', 'range5']] = np.nan
T['rs'] = T.ret_exit * T.multiplier


def pf(r):
    g, l = r[r > 0].sum(), -r[r < 0].sum()
    return np.inf if l == 0 else g / l


def summ(x):
    return pd.Series(dict(n=len(x), mean=x.ret_exit.mean() * 100, pf=pf(x.ret_exit), sized_sum=x.rs.sum(),
                          pf_2026=pf(x.ret_exit[x.trade_date >= '2026']), n_2026=int((x.trade_date >= '2026').sum())))


print('# FlushFader × opening z10 × the 5-day run-up\n')
print(f'{len(T):,} trips; runup5 known {T.runup5.notna().mean():.1%}. Book PF {pf(T.ret_exit):.3f}, sized Σ {T.rs.sum():.2f}.\n')
print('runup5 quantiles:', T.runup5.quantile([.5, .75, .9, .95, .99]).round(2).to_dict(), '\n')
RU = [0, 1.25, 1.5, 2, 3, np.inf]
print('## The book by 5-day run-up alone\n')
print(T.groupby(pd.cut(T.runup5, RU), observed=True).apply(summ, include_groups=False).round(3).to_markdown(), '\n')
print('## The book by 5-day range (max high / min low of the 5 prior days) alone\n')
print(T.groupby(pd.cut(T.range5, [1, 1.25, 1.5, 2, 3, np.inf]), observed=True).apply(summ, include_groups=False).round(3).to_markdown(), '\n')
ZB = [-np.inf, -20, -15, -10, -5, np.inf]
print('## z10 × runup5\n')
print(T.groupby([pd.cut(T.z10, ZB), pd.cut(T.runup5, [0, 1.25, 2, np.inf])], observed=True).apply(summ, include_groups=False).round(3).to_markdown(), '\n')
print('## Candidate vetoes\n')
rows = []
for nm, fl in [('z10 ≤ −15', T.z10 <= -15), ('runup5 ≥ 2', T.runup5 >= 2), ('runup5 ≥ 1.5', T.runup5 >= 1.5),
               ('z10 ≤ −10 & runup5 ≥ 1.5', (T.z10 <= -10) & (T.runup5 >= 1.5)), ('z10 ≤ −10 & runup5 ≥ 2', (T.z10 <= -10) & (T.runup5 >= 2)),
               ('z10 ≤ −5 & runup5 ≥ 2', (T.z10 <= -5) & (T.runup5 >= 2)), ('z10 ≤ −15 | (z10 ≤ −10 & runup5 ≥ 1.5)', (T.z10 <= -15) | ((T.z10 <= -10) & (T.runup5 >= 1.5)))]:
    x = T[fl]; yrs = x.groupby(x.trade_date.str[:4]).ret_exit.apply(pf)
    rows.append(dict(veto=nm, n=len(x), pct=len(x) / len(T) * 100, pf_flagged=pf(x.ret_exit), sized_sum=x.rs.sum(),
                     pf_kept=pf(T.ret_exit[~fl]), pf_2026=pf(x.ret_exit[x.trade_date >= '2026']), years_pf_below_1=int((yrs < 1).sum()),
                     years=len(yrs)))
print(pd.DataFrame(rows).round(3).to_markdown(index=False), '\n')

# JEM 12-03: the 5 prior trading days from the 1 s tape (no split in the window: its consolidations were in July and
# the 12-14 ballot — checked against data/splits.csv)
days = ['2026-11-25', '2026-11-26', '2026-11-28', '2026-12-01', '2026-12-02']
import os
days = [d for d in sorted(os.path.basename(f)[:10] for f in __import__('glob').glob('data/intraday_1s_slim/2026-1[12]-*.parquet')) if d < '2026-12-03'][-5:]
lo = min(duckdb.sql(f"select min(vwap) from 'data/intraday_1s_slim/{d}.parquet' where ticker='JEM'").fetchone()[0] for d in days)
hi = max(duckdb.sql(f"select max(vwap) from 'data/intraday_1s_slim/{d}.parquet' where ticker='JEM'").fetchone()[0] for d in days)
sp = pd.read_csv('data/splits.csv'); sp = sp[(sp.ticker == 'JEM') & (sp.execution_date >= days[0])]
J = Z[Z.key < 0].sort_values('key', ascending=False).copy()
J['runup5'] = J.p_sig / lo
print(f'## JEM 2026-12-03 — prior 5 days {days[0]} → {days[-1]}: low {lo:.3f}, high {hi:.3f}, range5 {hi / lo:.2f}; '
      f'splits in or after the window: {len(sp)}\n')
print(J[['p_sig', 'z10', 'runup5']].round(2).to_markdown(index=False))

# THE RUN INTO TODAY (follow-up): prerun5 = the first 10 minutes' volume-weighted mean (m10, causal) × n_D / the 5 prior
# days' min(low × n) — how far the stock had run BEFORE today's collapse (runup5 from the signal price mixes the two:
# JEM's 13:11 entry shows runup5 1.94 after falling from ~\$21 to \$3.54).
T['prerun5'] = T.m10 * T.n / T.lo5
T.loc[T.rows5 < 5, 'prerun5'] = np.nan
print('\n\n## The run INTO today: prerun5 = m10 / the 5-day low (quantiles', T.prerun5.quantile([.5, .9, .95, .99]).round(2).to_dict(), ')\n')
print(T.groupby(pd.cut(T.prerun5, [0, 1.25, 2, 3, 5, np.inf]), observed=True).apply(summ, include_groups=False).round(3).to_markdown(), '\n')
print('## z10 × prerun5\n')
g = T.groupby([pd.cut(T.z10, [-np.inf, -15, -10, -5, np.inf]), pd.cut(T.prerun5, [0, 1.5, 3, 5, np.inf])], observed=True).apply(summ, include_groups=False)
g.index = [f'z10 {a} × prerun5 {b}' for a, b in g.index]
print(g.round(3).to_markdown(), '\n')
rows = []
for nm, fl in [('z10 ≤ −15', T.z10 <= -15), ('prerun5 ≥ 3 & z10 ≤ −10', (T.prerun5 >= 3) & (T.z10 <= -10)),
               ('prerun5 ≥ 3 & z10 ≤ −5', (T.prerun5 >= 3) & (T.z10 <= -5)), ('prerun5 ≥ 5 & z10 ≤ −5', (T.prerun5 >= 5) & (T.z10 <= -5)),
               ('z10 ≤ −15 | (prerun5 ≥ 3 & z10 ≤ −10)', (T.z10 <= -15) | ((T.prerun5 >= 3) & (T.z10 <= -10)))]:
    x = T[fl]; yrs = x.groupby(x.trade_date.str[:4]).ret_exit.apply(pf)
    rows.append(dict(veto=nm, n=len(x), pct=len(x) / len(T) * 100, pf_flagged=pf(x.ret_exit), sized_sum=x.rs.sum(),
                     pf_kept=pf(T.ret_exit[~fl]), pf_2026=pf(x.ret_exit[x.trade_date >= '2026']), n_2026=int((x.trade_date >= '2026').sum()),
                     years_pf_below_1=int((yrs < 1).sum()), years=len(yrs)))
print(pd.DataFrame(rows).round(3).to_markdown(index=False), '\n')
J['prerun5'] = J.m10 / lo
print('JEM 12-03 prerun5 (m10 / the 5-day low):', J.prerun5.round(2).unique().tolist())
