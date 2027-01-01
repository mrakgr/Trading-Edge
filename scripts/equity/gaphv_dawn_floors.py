#!/usr/bin/env python3
r"""GH-62b — DawnFader's days after the open, by the GapFader HV LIQUIDITY FLOORS (2027-01-01, user: "What are the HV liquidity floors
now?" … "Yes" to checking the days DawnFader won against them). GH-62's days (dawn_legs.parquet: DawnFader's one-position book, 04:00–07:00
legs; o2x = the short from the first 09:30 1 s VWAP to the last before 15:30, gross, no stop), each with the two floors computed fresh:
  dv60   the median close × volume over the 60 sessions before the day (≥ 20 of them; daily_adjusted), ≥ $500k
  open   the day's raw open (daily_adjusted), ≥ $1
⚠ o2x is GH-62's: the 1 s bars before the cancel-record fix (2026-12-31/2027-01-01).
    cd research && python3 scripts/equity/gaphv_dawn_floors.py > data/equity/gaphv/dawn_floors.md 2> logs/gaphv_dawn_floors.log"""
import duckdb, numpy as np, pandas as pd
G = pd.read_parquet('data/equity/gaphv/dawn_legs.parquet')[['ticker', 'day1', 'legs', 'losers', 'dawn', 'o', 'o2x', 'yr']]
con = duckdb.connect(); con.execute("SET memory_limit='2GB'"); con.execute("SET threads=4")
con.register('g0', G[['ticker', 'day1']])
F = con.execute("""
    WITH g AS (SELECT ticker, CAST(day1 AS DATE) d FROM g0),
    s AS (SELECT ticker, date, open, close * volume AS dv, row_number() OVER (PARTITION BY ticker ORDER BY date) i
          FROM 'data/v2/daily_adjusted.parquet' WHERE ticker IN (SELECT DISTINCT ticker FROM g))
    SELECT g.ticker, CAST(g.d AS VARCHAR) day1, any_value(x.open) AS open_d, median(p.dv) AS dv60, count(p.dv) AS k
    FROM g JOIN s x ON x.ticker = g.ticker AND x.date = g.d LEFT JOIN s p ON p.ticker = g.ticker AND p.i BETWEEN x.i - 60 AND x.i - 1
    GROUP BY g.ticker, g.d""").df()
G = G.merge(F, on=['ticker', 'day1'], how='left')
G['ok_dv'] = (G.k >= 20) & (G.dv60 >= 5e5); G['ok_px'] = G.open_d >= 1
G['cls'] = np.select([G.ok_dv & G.ok_px, G.ok_px & ~G.ok_dv, G.ok_dv & ~G.ok_px], ['passes both', 'dv60 < $500k only', 'open < $1 only'], 'fails both')
def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else np.nan
def cell(x):
    x = x.dropna(); return f'{len(x):,} · {pf(x) - 1:+.2f} · {x.mean():+.2f} % · med {x.median():+.2f}' if len(x) >= 10 else (f'{len(x)}' if len(x) else '—')
G['lb'] = pd.cut(G.losers, [-1, 0, 1, 4, 99], labels=['0', '1', '2–4', '5+'])
print('# GH-62b DawnFader\'s days after the open, by the HV liquidity floors\n')
print(f'{len(G):,} days (2020-09 … 2026-12); the floors known for {G.dv60.notna().mean():.1%}. Cells: days · PF − 1 · mean · median of the open → 15:30 short (gross, no stop).\n')
print('| losing legs before 07:00 | all | passes both (dv60 ≥ \\$500k, open ≥ \\$1) | dv60 < \\$500k only | open < \\$1 only | fails both |\n|---|---|---|---|---|---|')
for b, g in G.groupby('lb', observed=True):
    print(f'| {b} | {cell(g.o2x)} | ' + ' | '.join(cell(g[g.cls == c].o2x) for c in ('passes both', 'dv60 < $500k only', 'open < $1 only', 'fails both')) + ' |')
W = G[(G.losers == 0)]
print('\n**The days DawnFader WON (0 losing legs), by year**\n\n| year | passes both | fails a floor |\n|---|---|---|')
for y, g in W.groupby('yr'): print(f'| {y} | {cell(g[g.cls == "passes both"].o2x)} | {cell(g[g.cls != "passes both"].o2x)} |')
P = W[W.cls == 'passes both']
print(f'\nThe winners that pass both floors: dv60 median \\${P.dv60.median() / 1e6:.1f}M (p10 \\${P.dv60.quantile(0.1) / 1e6:.2f}M), open median \\${P.open_d.median():.2f}; '
      f'DawnFader\'s own day there {P.dawn.mean():+.1f} % (all winners {W.dawn.mean():+.1f} %).')
print(f'Worst 5 of them after the open: ' + ', '.join(f'{r.ticker} {r.day1} {r.o2x:+.0f} %' for r in P.nsmallest(5, 'o2x').itertuples()))
print(f'Best 5: ' + ', '.join(f'{r.ticker} {r.day1} {r.o2x:+.0f} %' for r in P.nlargest(5, 'o2x').itertuples()))
