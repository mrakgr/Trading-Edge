#!/usr/bin/env python3
r"""GH-27 (2026-12-24, user: "the premarket rvol >= 0.5 is actually quite high as a qualifier. But the 2% gap floor is quite low …
What we're looking at here is the quintessential stocks-in-play book. Its defining feature is the high relative volume.")
The OPENING variants' population WITHOUT their floors: every census gap (|gap| >= 2 %, open >= $1, a full session, dv60_med >=
$500k; gaphv_events.py's universe and rvol: premarket shares 04:00-09:29:59 / the 60-session median daily volume), short the
official open, cover at the official close, gross. The grid gap band x rvol_pm band, per direction; 2016-08 .. 2026-09-04
(the development window — 09-05 .. 12-23 is held out).
    cd research && python3 scripts/equity/gaphv_open_grid.py > data/equity/gaphv/open_grid.md 2> logs/gaphv_open_grid.log"""
import duckdb, numpy as np, pandas as pd
con = duckdb.connect(); con.execute("SET memory_limit='4GB'"); con.execute("SET threads=6")
con.execute("""CREATE TEMP TABLE c AS SELECT ticker, CAST(date AS DATE) d, gap, open, close, pm_vol
               FROM 'data/equity/gapfader/census.parquet' WHERE open >= 1 AND NOT early_close AND close IS NOT NULL AND date <= '2026-09-04'""")
con.execute("""CREATE TEMP TABLE s AS SELECT ticker, date d, volume / n AS vn, close * volume AS dv, n,
               row_number() OVER (PARTITION BY ticker ORDER BY date) i FROM 'data/v2/daily_adjusted.parquet'
               WHERE ticker IN (SELECT DISTINCT ticker FROM c)""")
con.execute("""CREATE TEMP TABLE m AS
    SELECT c.ticker, c.d, median(p.vn) * any_value(x.n) AS vol60, median(p.dv) AS dv60, count(*) k
    FROM c JOIN s x ON x.ticker = c.ticker AND x.d = c.d
    JOIN s p ON p.ticker = c.ticker AND p.i BETWEEN x.i - 60 AND x.i - 1
    GROUP BY c.ticker, c.d""")
E = con.execute("""SELECT c.*, m.vol60, m.dv60, c.pm_vol / m.vol60 AS rvpm FROM c JOIN m USING (ticker, d)
                   WHERE m.k >= 20 AND m.vol60 > 0 AND m.dv60 >= 5e5""").df()
E['r'] = 1 - E.close / E.open                       # the short, open -> close
E['yr'] = pd.to_datetime(E.d).dt.year
YRS = (pd.Timestamp('2026-09-04') - pd.Timestamp('2016-08-08')).days / 365.25
def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
GB = [(0.02, 0.03), (0.03, 0.05), (0.05, 0.10), (0.10, 0.20), (0.20, 9)]
RB = [(0, 0.02), (0.02, 0.05), (0.05, 0.1), (0.1, 0.25), (0.25, 0.5), (0.5, 1), (1, 2), (2, 5), (5, 1e9)]
def gl(lo, hi): return f'{lo:.0%}+' if hi > 1 else f'{lo:.0%}–{hi:.0%}'
def rl(lo, hi): return f'≥ {lo:g}' if hi > 1e6 else (f'< {hi:g}' if lo == 0 else f'{lo:g}–{hi:g}')
print('# GH-27 The opening gap short without its floors: gap × premarket rvol\n')
print(f'{len(E):,} gap days (up {(E.gap > 0).sum():,}, down {(E.gap < 0).sum():,}), 2016-08 … 2026-09-04 ({YRS:.1f} yr); short the official open, cover the close, gross\n')
for side, S in (('GAP UP', E[E.gap >= 0.02]), ('GAP DOWN', E[E.gap <= -0.02])):
    a = S.gap.abs()
    for title, fn in (('PF', lambda x: f'{pf(x):.2f}'), ('mean % · trades a year', lambda x: f'{100 * x.mean():+.2f} · {len(x) / YRS:.0f}'),
                      ('PF 2016–20 / 2021–26', None)):
        print(f'## {side}: {title} (rows: |gap|, columns: rvol_pm)\n')
        print('| gap \\ rvol | ' + ' | '.join(rl(*b) for b in RB) + ' | all |\n|---|' + '---|' * (len(RB) + 1))
        for g0, g1 in GB:
            row = []
            for r0, r1 in RB + [(0, 1e12)]:
                x = S[(a >= g0) & (a < g1) & (S.rvpm >= r0) & (S.rvpm < r1)]
                if len(x) < 30: row.append(f'({len(x)})'); continue
                if fn: row.append(fn(x.r))
                else: row.append(f'{pf(x[x.yr <= 2020].r):.2f} / {pf(x[x.yr >= 2021].r):.2f}')
            print(f'| {gl(g0, g1)} | ' + ' | '.join(row) + ' |')
        print()
E[['ticker', 'd', 'gap', 'open', 'close', 'pm_vol', 'vol60', 'dv60', 'rvpm', 'r']].to_parquet('data/equity/gaphv/open_pop.parquet', index=False)
