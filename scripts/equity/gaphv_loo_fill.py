#!/usr/bin/env python3
r"""GH-48 (2026-12-24, user: "LOO at 09:29:25 … on all the venues … we don't need to bother with auction prices … just use the current price and
enter a LOO 3-5% below it to get filled") — the decided opening shorts (GH-45/46, rvol to 09:25) entered by an LOO SELL SHORT at p × (1 − w), p = the
last 1 s VWAP at or before 09:29:25: filled when the official open ≥ the limit (the cross clears at one price; a sell limit at or below it fills).
Fill rates and the PF of the filled vs the missed trades, w = 2 … 6 %; production exits from the official open as before.
    cd research && python3 scripts/equity/gaphv_loo_fill.py > data/equity/gaphv/loo_fill.md 2> logs/gaphv_loo_fill.log"""
import sys, os, duckdb, numpy as np, pandas as pd
sys.path.insert(0, 'scripts/equity')
src = open('scripts/equity/gaphv_open_timing.py').read().split("\nprint('# GH-47")[0].replace("if len(sys.argv) > 1 and sys.argv[1] == 'build':", "if False:")
exec(src)                                                     # rules(rv) → the decided books; X with open
u, d, _ = rules('rv_0925')
B = pd.concat([u.assign(book='U0930'), d.assign(book='D0930')], ignore_index=True)
B = B.merge(pd.read_parquet('data/equity/gaphv/events.parquet', columns=['ticker', 'd', 'open']), on=['ticker', 'd'], how='left', suffixes=('', '_e'))
P = []
for day, g in B.groupby('d'):
    f = f'data/intraday_1s_slim/{pd.Timestamp(day).date()}.parquet'
    if not os.path.exists(f): continue
    r = duckdb.connect().execute(f"SELECT ticker, arg_max(vwap, bucket) AS p0929 FROM '{f}' WHERE ticker IN (SELECT unnest(?)) AND bucket >= 14400 AND bucket <= 34165 AND volume > 0 GROUP BY ticker", [list(g.ticker)]).df()
    P.append(r.assign(d=day))
B = B.merge(pd.concat(P), on=['ticker', 'd'], how='left')
op = B.open_e if 'open_e' in B else B.open
B['gap_to_open'] = op / B.p0929 - 1
def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
print('# GH-48 The opening shorts by LOO at 09:29:25: fill rates\n')
print(f'p0929 known for {B.p0929.notna().mean():.1%}; the open vs p0929 (median, p5, p1): ' + '; '.join(
      f'{k} {100*g.gap_to_open.median():+.2f} / {100*g.gap_to_open.quantile(.05):+.2f} / {100*g.gap_to_open.quantile(.01):+.2f} %' for k, g in B.groupby('book')) + '\n')
W = [('2016–20', lambda d: d <= '2020-12-31'), ('2021 … 09-04', lambda d: (d > '2020-12-31') & (d <= '2026-09-04')), ('held out', lambda d: d > '2026-09-04')]
for k, g in B.groupby('book'):
    g = g[g.p0929.notna()]
    print(f'## {k}: {len(g):,} trades\n\n| limit below p | filled | filled: PF − 1 · mean (2021 … 09-04) | MISSED: n · PF − 1 · mean (all years) | the book\'s PF − 1, 2016–20 / 2021… / held out, filled only |\n|---|---|---|---|---|')
    for w in (0.02, 0.03, 0.04, 0.05, 0.06):
        f = g.gap_to_open >= -w; t = W[1][1](pd.to_datetime(g.d))
        x, m = g[f & t].r_prod, g[~f].r_prod
        print(f'| {w:.0%} | {f.mean():.1%} | {pf(x) - 1:+.2f} · {x.mean():+.2f} | {len(m)} · {pf(m) - 1:+.2f} · {m.mean():+.2f} | ' +
              ' / '.join(f'{pf(g[f & ww(pd.to_datetime(g.d))].r_prod) - 1:+.2f}' for _, ww in W) + ' |')
    print()
