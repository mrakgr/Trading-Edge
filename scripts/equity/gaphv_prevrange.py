#!/usr/bin/env python3
r"""GH-75 — the distance from the PREVIOUS DAY'S HIGH / LOW (2027-01-01, user: "I wonder if distance from previous day's high or low has any
effect?"). D−1's high / low = daily_adjusted's (the REGULAR-session extremes: on 2025-06-16 they match the 09:30–16:00 1 s extremes for
89 % of tickers, and keep the RTH high for 85 % of the names that traded > 2 % above it after hours), on today's share scale
(× n(D−1) / n(D), the census's close_m1 convention). Against the 09:25 price (p0925, the decision's):
  dhi = p0925 / hi(D−1) − 1   (gap-ups: how far above yesterday's high)      dlo = p0925 / lo(D−1) − 1   (gap-downs: below yesterday's low)
  pos = (p0925 − lo(D−1)) / (hi(D−1) − lo(D−1))   (< 0 below the range, > 1 above it)
Pools as GH-73/74: U (gap ≥ +2 %, rv25 ≥ 0.5), D (gap ≤ −2 %, rv25 ≥ 0.25), no-gap (|gap| < 2 %, rv25 ≥ 0.25); earnings out; r_vs (the
volatility stop + 15:30, no other feature), gross %. Cells: trades/yr · PF − 1 · mean %.
    cd research && python3 scripts/equity/gaphv_prevrange.py > data/equity/gaphv/prevrange.md 2> logs/gaphv_prevrange.log"""
import duckdb, numpy as np, pandas as pd

def load(path):
    R = pd.read_parquet(path); R['dd'] = pd.to_datetime(R.d)
    con = duckdb.connect(); con.execute("SET memory_limit='2GB'"); con.execute("SET threads=4")
    con.register('e0', R[['ticker', 'd']].drop_duplicates())
    P = con.execute("""
        WITH e AS (SELECT ticker, CAST(d AS DATE) d FROM e0),
        s AS (SELECT ticker, date, high, low, n, row_number() OVER (PARTITION BY ticker ORDER BY date) i
              FROM 'data/v2/daily_adjusted.parquet' WHERE ticker IN (SELECT DISTINCT ticker FROM e))
        SELECT e.ticker, CAST(e.d AS VARCHAR) d, p.high * p.n / x.n AS hi1, p.low * p.n / x.n AS lo1
        FROM e JOIN s x ON x.ticker = e.ticker AND x.date = e.d JOIN s p ON p.ticker = e.ticker AND p.i = x.i - 1""").df()
    con.close()
    R = R.merge(P, on=['ticker', 'd'], how='left')
    R['dhi'] = R.p0925 / R.hi1 - 1; R['dlo'] = R.p0925 / R.lo1 - 1
    R['pos'] = np.where(R.hi1 > R.lo1, (R.p0925 - R.lo1) / (R.hi1 - R.lo1), np.nan)
    K = pd.read_parquet('data/options/pead/earnings_md500k.parquet', columns=['ticker', 'accept_et']).drop_duplicates(); K['accept_et'] = pd.to_datetime(K.accept_et)
    days = sorted(pd.read_parquet('data/equity/gapfader/census_1223/census.parquet', columns=['date']).date.astype(str).unique()); prev = dict(zip(days[1:], days[:-1]))
    R['lo'] = pd.to_datetime(R.d.map(prev)) + pd.Timedelta(hours=16); R['hi'] = R.dd + pd.Timedelta(hours=9, minutes=25)
    j = R.reset_index()[['index', 'ticker', 'lo', 'hi']].merge(K, on='ticker'); j = j[(j.accept_et > j.lo) & (j.accept_et <= j.hi)]
    return R[~R.index.isin(j['index'])].copy()

def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else np.nan
ERAS = [('2016–20', lambda d: d <= '2020-12-31', 4.4), ('2021 … 09-04', lambda d: (d > '2020-12-31') & (d <= '2026-09-04'), 5.68),
        ('held out', lambda d: d > '2026-09-04', 0.30)]
def c(x, y): return f'{len(x) / y:,.0f} · {pf(x) - 1:+.2f} · {x.mean():+.2f}' if len(x) >= 10 else '—'
def cells(S): return ' | '.join(c(S[w(S.dd)].r_vs.dropna(), y) for _, w, y in ERAS)
HDR = ' | '.join(n for n, _, _ in ERAS)
def bands(S, f, edges, fmt):
    print(f'| {f} | {HDR} |\n|---|---|---|---|')
    for a, b in zip(edges[:-1], edges[1:]): print(f'| [{fmt(a)}, {fmt(b)}) | {cells(S[(S[f] >= a) & (S[f] < b)])} |')
    print()
pct = lambda v: f'{v:+.0%}' if np.isfinite(v) else ('−∞' if v < 0 else '+∞')
num = lambda v: f'{v:g}' if np.isfinite(v) else ('−∞' if v < 0 else '+∞')

W = load('data/equity/gaphv/wide.parquet'); N = load('data/equity/gaphv/nogap.parquet')
U = W[(W.gap >= 0.02) & (W.rv25 >= 0.5)]; D = W[(W.gap <= -0.02) & (W.rv25 >= 0.25)]; G = N[N.rv25 >= 0.25]
print('# GH-75 The distance from the previous day\'s high / low (the regular session\'s)\n')
print(f'Pools (earnings out): U {len(U):,} · D {len(D):,} · no-gap {len(G):,}; D−1\'s high/low known for {U.hi1.notna().mean():.1%} / {D.hi1.notna().mean():.1%} / {G.hi1.notna().mean():.1%}.')
print('The volatility stop + 15:30, no other feature; trades/yr · PF − 1 · mean %.\n')
print('## U pool (gap ≥ +2 %, rv25 ≥ 0.5): the 09:25 price vs YESTERDAY\'S HIGH\n')
bands(U, 'dhi', [-np.inf, -0.05, 0, 0.05, 0.1, 0.2, 0.5, 1, np.inf], pct)
print('## D pool (gap ≤ −2 %, rv25 ≥ 0.25): the 09:25 price vs YESTERDAY\'S LOW\n')
bands(D, 'dlo', [-np.inf, -0.5, -0.3, -0.2, -0.1, -0.05, 0, 0.05, np.inf], pct)
print('## The position in yesterday\'s range (< 0 below the low, > 1 above the high)\n')
PB = [-np.inf, -1, 0, 0.25, 0.5, 0.75, 1, 2, np.inf]
for lab, S in (('U pool', U), ('D pool', D), ('no-gap', G)):
    print(f'**{lab}**\n'); bands(S, 'pos', PB, num)
print('## Outside yesterday\'s range × a FADING premarket (pm trend in the pool\'s bottom 40 %, cut on 2016–20)\n')
print(f'| pool | the range | premarket | {HDR} |\n|---|---|---|---|---|---|')
for lab, S, out, olab in (('U', U, U.dhi >= 0, 'above the high'), ('D', D, D.dlo < 0, 'below the low'),
                          ('no-gap', G, (G.pos > 1) | (G.pos < 0), 'outside')):
    cut = S[S.dd <= '2020-12-31'].pm_trend.quantile(0.4); fade = S.pm_trend <= cut
    for o, ol in ((out, olab), (~out, 'inside')):
        for fm, fl in ((fade, f'fading (≤ {cut:+.2%})'), (~fade, 'not')):
            print(f'| {lab} | {ol} | {fl} | {cells(S[o & fm])} |')
