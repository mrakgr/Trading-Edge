#!/usr/bin/env python3
r"""§48 (2026-12-24, user: "Check the guidance lowered book's PF by dollar volume") — the guidance-lowered short's real-fill book
(news_hold_rule.py's R, both eras, IBKR fees, the \$5k fills the portfolio sim uses) by the 20-day mean dollar volume BEFORE
the day (the OMS's Adv20: Reference.newsDailies, avg(volume × close) over the 20 sessions before D; daily_adjusted).
Prompted by GOW 2026-12-23 (live): \$24k a day, 7 prints in the release's half hour, our cover the only print after 17:00.
    cd research && python3 scripts/news/guidance_adv_bands.py > data/news/guidance_adv_bands.md 2> logs/news_guidance_adv_bands.log"""
import io, contextlib, sys
sys.argv = sys.argv[:1]
import numpy as np, pandas as pd, duckdb
hsrc = open('scripts/news/news_hold_rule.py').read().split("con = duckdb.connect()")[0]
g2 = {}
with contextlib.redirect_stdout(io.StringIO()): exec(hsrc, g2)
G = g2['R']; G = G[G.book == 'guidance lowered'].copy(); G['day'] = G.day.astype(str)
con = duckdb.connect('data/trading.db', read_only=True); con.execute("SET memory_limit='4GB'")
con.register('k', G[['ticker', 'day']].drop_duplicates())
A = con.execute("""
    SELECT k.ticker, k.day, avg(d.volume * d.close) AS adv20, count(*) AS n
    FROM k JOIN LATERAL (SELECT volume, close FROM daily_adjusted d WHERE d.ticker = k.ticker AND d.date < CAST(k.day AS DATE)
                         ORDER BY d.date DESC LIMIT 20) d ON true
    GROUP BY k.ticker, k.day""").df()
G = G.merge(A, on=['ticker', 'day'], how='left')
def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
def row(lab, x):
    if len(x) == 0: return f'| {lab} | 0 | | | | | |'
    s = x.sort_values(ascending=False)
    return (f'| {lab} | {len(x)} | {x.sum():+,.0f} | {x.mean():+.1f} | {pf(x):.2f} | {pf(s.iloc[3:]):.2f} | {(x > 0).mean():.0%} |')
B = [(0, 50e3), (50e3, 100e3), (100e3, 250e3), (250e3, 1e6), (1e6, 5e6), (5e6, 20e6), (20e6, 100e6), (100e6, 1e13)]
def lab(lo, hi):
    f = lambda v: f'${v/1e6:g}M' if v >= 1e6 else f'${v/1e3:g}k'
    return f'≥ {f(lo)}' if hi > 1e12 else (f'< {f(hi)}' if lo == 0 else f'{f(lo)}–{f(hi)}')
print('# §48 The guidance-lowered short by 20-day dollar volume\n')
print(f'{len(G)} fills (Benzinga {(G.era == "benzinga").sum()}, NewsWare {(G.era == "newsware").sum()}); adv20 known for {G.adv20.notna().sum()}\n')
print('P&L per fill at \\$5k, IBKR fees. n · total \\$ · mean \\$ · PF · PF w/o top 3 · win\n')
for era in ('all', 'benzinga', 'newsware'):
    E = G if era == 'all' else G[G.era == era]
    print(f'## {era}\n\n| adv20 | n | total $ | mean $ | PF | w/o top 3 | win |\n|---|---|---|---|---|---|---|')
    for lo, hi in B: print(row(lab(lo, hi), E[(E.adv20 >= lo) & (E.adv20 < hi)].ib))
    print(row('unknown', E[E.adv20.isna()].ib)); print(row('**all**', E.ib)); print()
print('## Floors (both eras)\n\n| floor | kept | total $ | mean $ | PF | w/o top 3 | win |\n|---|---|---|---|---|---|---|')
for fl in (0, 50e3, 100e3, 250e3, 500e3, 1e6):
    print(row(f'adv20 ≥ ${fl/1e3:g}k', G[G.adv20 >= fl].ib))
G[['ticker', 'day', 'era', 'px', 'adv20', 'ib']].to_parquet('data/news/guidance_adv_bands.parquet', index=False)
