#!/usr/bin/env python3
r"""GH-49 report — IBKR borrow for the decided opening shorts (U0930 +3 % gate, D0930 falling + one; GH-45/46/48). The shorts enter by an LOO at
09:29:25 and cover by 15:30, so no fee; the question is availability. `known` = the ~08:50 snapshot of D (else the previous close's): known before
the order. `low` = D's lowest snapshot (pessimistic: it may come after the entry). A trade is borrowable at a size when known shares × the open
≥ that $ size. iBorrowDesk has no line for many delisted names ('no line'); those are reported apart, not counted as unborrowable.
    cd research && python3 scripts/equity/gaphv_borrow_report.py > data/equity/gaphv/borrow.md 2> logs/gaphv_borrow_report.log"""
import numpy as np, pandas as pd
X = pd.read_parquet('data/borrow_ibkr/signals_file_gaphv_borrow_signals.parquet')
X['dd'] = X.date.dt.strftime('%Y-%m-%d'); X['r'] = X.ret / 100                 # r = the production-exit return, %
def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
W = [('2016–20', lambda d: d <= '2020-12-31'), ('2021 … 09-04', lambda d: (d > '2020-12-31') & (d <= '2026-09-04')), ('held out', lambda d: d > '2026-09-04')]
ok = X.status == 'ok'
print('# GH-49 IBKR borrow for the opening shorts (iBorrowDesk)\n')
print('Coverage by status: ' + ', '.join(f'{k}: {v:,}' for k, v in X.status.value_counts().items()) + '\n')
print('## Coverage and availability (status ok only)\n')
print('| book · era | trades | with data | known > 0 | known ≥ $5k | known ≥ $25k | low ≥ $5k | median known $ |\n|---|---|---|---|---|---|---|---|')
for b in ('U0930', 'D0930'):
    for n, w in W:
        g = X[(X.tag == b) & w(X.dd)]; o = g[g.status == 'ok']; kd = o.avail_known * o.px; ld = o.avail_low * o.px
        print(f'| {b} · {n} | {len(g):,} | {len(o)/len(g):.0%} | {(o.avail_known > 0).mean():.0%} | {(kd >= 5e3).mean():.0%} | {(kd >= 25e3).mean():.0%} | {(ld >= 5e3).mean():.0%} | ${kd.median():,.0f} |')
print('\n## PF − 1 · mean % · trades: borrowable (known ≥ $5k) vs not, status ok only\n')
print('| book · era | all with data | borrowable | NOT borrowable | no line (no data) |\n|---|---|---|---|---|')
f = lambda x: f'{pf(x) - 1:+.2f} · {x.mean():+.2f} · {len(x):,}' if len(x) else '—'
for b in ('U0930', 'D0930'):
    for n, w in W:
        g = X[(X.tag == b) & w(X.dd)]; o = g[g.status == 'ok']; br = o.avail_known * o.px >= 5e3
        print(f'| {b} · {n} | {f(o.r)} | {f(o[br].r)} | {f(o[~br].r)} | {f(g[g.status != "ok"].r)} |')
print('\n## The book restricted to borrowable trades, 2021 … 09-04: PF − 1 by the $ size needed (known snapshot)\n')
print('| book | ≥ $1k | ≥ $5k | ≥ $10k | ≥ $25k | ≥ $50k |\n|---|---|---|---|---|---|')
for b in ('U0930', 'D0930'):
    o = X[(X.tag == b) & W[1][1](X.dd) & ok]; kd = o.avail_known * o.px
    print(f'| {b} | ' + ' | '.join(f'{pf(o[kd >= s].r) - 1:+.2f} ({(kd >= s).mean():.0%})' for s in (1e3, 5e3, 1e4, 2.5e4, 5e4)) + ' |')
print('\n## By year (status ok): share borrowable ≥ $5k (known) · PF − 1 of the borrowable\n')
print('| year | U0930 | D0930 |\n|---|---|---|')
X['yr'] = X.date.dt.year
for y in sorted(X.yr.unique()):
    c = []
    for b in ('U0930', 'D0930'):
        o = X[(X.tag == b) & (X.yr == y) & ok]; br = o.avail_known * o.px >= 5e3
        c.append(f'{br.mean():.0%} · {pf(o[br].r) - 1:+.2f} ({len(o)})' if len(o) else '—')
    print(f'| {y} | ' + ' | '.join(c) + ' |')
