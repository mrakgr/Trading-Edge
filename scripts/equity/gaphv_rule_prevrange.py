#!/usr/bin/env python3
r"""GH-77i — the previous day's HIGH / LOW (GH-75) and the EARNINGS filter inside GH-77g's rule (2027-01-02, user: "Where the stock is relative to
yesterday high or low price was also a feature that had some effect, so it might be worth revisiting it"). The looser cell (premarket $ ≥ $10M,
open ≥ $1, rv25 ≥ 0.5, sd7 ≥ 30 bp, vr10 > 0.8, z_pm ≤ −0.5) and its core (vr10 > 1.25, z_pm ≤ −1). D−1's REGULAR-session high / low (daily_adjusted, on
today's share scale), against p0925: pos = (p0925 − lo(D−1)) / (hi(D−1) − lo(D−1)) (< 0 below yesterday's low, > 1 above its high). Earnings = an
earnings release accepted from D−1 16:00 to D 09:25 (GH-75's file). r_hold = the open short → 15:30; r_vs with the volatility stop. PF − 1 · mean %.
    cd research && python3 scripts/equity/gaphv_rule_prevrange.py > data/equity/gaphv/rule_prevrange.md 2> logs/gaphv_rule_prevrange.log"""
import io, contextlib, duckdb, numpy as np, pandas as pd
E = pd.read_parquet('data/equity/gaphv/early_all.parquet', columns=['ticker', 'd', 'open', 'pmdv', 'r7', 'r_hold', 'r_vs', 'z_pm', 'rv25', 'p0925', 'gap'])
E['d'] = E.d.astype(str); E = E[E.r7.notna() & E.r_hold.notna() & (E.open >= 1) & (E.pmdv >= 1e7)]
E = E.merge(pd.read_parquet('data/equity/gaphv/pmvol.parquet', columns=['ticker', 'd', 'sd7', 'vr7']), on=['ticker', 'd'], how='inner')
C = E[(E.rv25 >= .5) & (E.sd7 >= 30) & (E.vr7 > .8) & (E.z_pm <= -.5)].copy()
C['core'] = (C.vr7 > 1.25) & (C.z_pm <= -1)
con = duckdb.connect(); con.execute("SET memory_limit='3GB'"); con.execute("SET threads=4"); con.register('e0', C[['ticker', 'd']])
P = con.execute("""
    WITH e AS (SELECT ticker, CAST(d AS DATE) d FROM e0),
    s AS (SELECT ticker, date, high, low, n, row_number() OVER (PARTITION BY ticker ORDER BY date) i
          FROM 'data/v2/daily_adjusted.parquet' WHERE ticker IN (SELECT DISTINCT ticker FROM e))
    SELECT e.ticker, CAST(e.d AS VARCHAR) d, p.high * p.n / x.n AS hi1, p.low * p.n / x.n AS lo1
    FROM e JOIN s x ON x.ticker = e.ticker AND x.date = e.d JOIN s p ON p.ticker = e.ticker AND p.i = x.i - 1""").df()
C = C.merge(P, on=['ticker', 'd'], how='left')
C['pos'] = np.where(C.hi1 > C.lo1, (C.p0925 - C.lo1) / (C.hi1 - C.lo1), np.nan)
K = pd.read_parquet('data/options/pead/earnings_md500k.parquet', columns=['ticker', 'accept_et']).drop_duplicates(); K['accept_et'] = pd.to_datetime(K.accept_et)
days = sorted(pd.read_parquet('data/equity/gapfader/census_1223/census.parquet', columns=['date']).date.astype(str).unique()); prev = dict(zip(days[1:], days[:-1]))
C['lo_t'] = pd.to_datetime(C.d.map(prev)) + pd.Timedelta(hours=16); C['hi_t'] = pd.to_datetime(C.d) + pd.Timedelta(hours=9, minutes=25)
j = C.reset_index()[['index', 'ticker', 'lo_t', 'hi_t']].merge(K, on='ticker'); j = j[(j.accept_et > j.lo_t) & (j.accept_et <= j.hi_t)]
C['earn'] = C.index.isin(j['index'])
C['yr'] = C.d.str[:4].astype(int); C['era'] = np.select([C.yr <= 2020, C.yr <= 2023], ['2016–20', '2021–23'], '2024–26')
ERAS = ['2016–20', '2021–23', '2024–26']; NYR = 10.4
def pf(x):
    x = x.dropna(); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else np.nan
def c(x, n=True):
    x = x.dropna(); return (f'{pf(x) - 1:+.2f} · {x.mean():+.2f} %' + (f' ({len(x):,})' if n else '')) if len(x) >= 20 else (f'({len(x)})' if len(x) else '—')
PB = [-1e9, -0.5, 0, 0.5, 1, 1.5, 3, 1e9]; PL = ['far below the low (< −0.5)', 'below the low (−0.5…0)', 'lower half (0…0.5)', 'upper half (0.5…1)',
                                                'above the high (1…1.5)', 'well above (1.5…3)', 'far above (> 3)']
print('# GH-77i The previous day\'s range and the earnings filter inside the new rule\n')
print(f'{len(C):,} days in the looser cell ({C.core.sum():,} core); the previous day known for {C.pos.notna().mean():.0%}; an earnings release overnight '
      f'for {C.earn.sum():,} ({C.earn.mean():.1%}). Cells: PF − 1 · mean % (days).\n')
for title, S in (('the core', C[C.core]), ('the looser cell without the core', C[~C.core])):
    print(f'## {title} by the 09:25 price in yesterday\'s range (pos)\n\n| pos | r_hold | r_vs | ' + ' | '.join(ERAS) + ' | gap, median |\n|---|---|---|' + '---|' * 3 + '---|')
    for b, g in S.groupby(pd.cut(S.pos, PB, labels=PL), observed=True):
        print(f'| {b} | {c(g.r_hold)} | {c(g.r_vs, False)} | ' + ' | '.join(c(g[g.era == e].r_hold) for e in ERAS) + f' | {100 * g.gap.median():+.0f} % |')
    print()
print('## Earnings overnight against the rest\n\n| selection | r_hold | r_vs | ' + ' | '.join(ERAS) + ' |\n|---|---|---|' + '---|' * 3)
for t, S in (('core', C[C.core]), ('looser only', C[~C.core])):
    for lab, m in (('earnings', S.earn), ('no earnings', ~S.earn)):
        g = S[m]; print(f'| {t}, {lab} | {c(g.r_hold)} | {c(g.r_vs, False)} | ' + ' | '.join(c(g[g.era == e].r_hold) for e in ERAS) + ' |')
