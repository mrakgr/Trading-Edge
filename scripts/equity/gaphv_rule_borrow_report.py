#!/usr/bin/env python3
r"""GH-77h — IBKR borrow for GH-77g's rule (2027-01-02, user: "do the borrow study"). rule_borrow_signals.parquet (the looser cell, the core tagged)
through borrow_check.py --system file (iBorrowDesk, account 3: 316 units). The short enters by the LOO at 09:29:25 and covers by 15:30: no fee,
availability only. `known` = D's ~08:50 snapshot (else the previous close's; a day missing from the line = NOTHING available), known before the LOO.
Borrowable at a size = known shares × the open ≥ that $. r = the open short → 15:30 (r_hold), r_vs with the volatility stop. PF − 1 · mean % (n).
    cd research && python3 scripts/equity/gaphv_rule_borrow_report.py > data/equity/gaphv/rule_borrow.md 2> logs/gaphv_rule_borrow_report.log"""
import pandas as pd, numpy as np
X = pd.read_parquet('data/borrow_ibkr/signals_file_rule_borrow_signals.parquet')
X['yr'] = X.date.dt.year; X['era'] = np.select([X.yr <= 2020, X.yr <= 2023], ['2016–20', '2021–23'], '2024–26'); X['kd'] = X.avail_known * X.px
ERAS = ['2016–20', '2021–23', '2024–26']
def pf(x):
    x = x.dropna(); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else np.nan
def c(x):
    x = x.dropna(); return f'{pf(x) - 1:+.2f} · {x.mean():+.2f} % ({len(x):,})' if len(x) >= 20 else (f'({len(x)})' if len(x) else '—')
ok = X.status == 'ok'
print('# GH-77h IBKR borrow for the new opening short (GH-77g\'s rule)\n')
print(f'{len(X):,} signals ({(X.tag == "core").sum():,} core, {(X.tag == "looser").sum():,} in the looser cell only), {X.ticker.nunique():,} tickers. Status: ' +
      ', '.join(f'{k} {v:,}' for k, v in X.status.value_counts().items()) + '.\n')
print('## 1 Availability at 08:50 (status ok)\n\n| tier · era | with data | known > 0 | ≥ \\$5k | ≥ \\$25k | ≥ \\$100k | median known \\$ (when > 0) |\n|---|---|---|---|---|---|---|')
for t in ('core', 'looser'):
    for e in ERAS:
        g = X[(X.tag == t) & (X.era == e)]; o = g[g.status == 'ok']
        if not len(o): continue
        print(f'| {t} · {e} | {len(o) / len(g):.0%} of {len(g):,} | {(o.kd > 0).mean():.0%} | {(o.kd >= 5e3).mean():.0%} | {(o.kd >= 2.5e4).mean():.0%} | '
              f'{(o.kd >= 1e5).mean():.0%} | \\${o.kd[o.kd > 0].median():,.0f} |')
print('\n## 2 The edge of the borrowable trades (known ≥ \\$5k) against the rest — r_hold\n\n| tier · era | all with data | borrowable | not borrowable | no line / no data |\n|---|---|---|---|---|')
for t in ('core', 'looser'):
    for e in ERAS + ['all']:
        g = X[(X.tag == t) & ((X.era == e) if e != 'all' else True)]; o = g[g.status == 'ok']; b = o.kd >= 5e3
        print(f'| {t} · {e} | {c(o.ret)} | {c(o[b].ret)} | {c(o[~b].ret)} | {c(g[g.status != "ok"].ret)} |')
print('\n## 3 The borrowable book by the \\$ size needed (status ok, 2021–26) — PF − 1 (share of trades)\n\n| tier | ≥ \\$1k | ≥ \\$5k | ≥ \\$10k | ≥ \\$25k | ≥ \\$50k | ≥ \\$100k |\n|---|---|---|---|---|---|---|')
for t in ('core', 'looser'):
    o = X[(X.tag == t) & ok & (X.yr >= 2021)]
    print(f'| {t} | ' + ' | '.join(f'{pf(o[o.kd >= s].ret) - 1:+.2f} ({(o.kd >= s).mean():.0%})' for s in (1e3, 5e3, 1e4, 2.5e4, 5e4, 1e5)) + ' |')
print('\n## 4 By year (status ok): borrowable ≥ \\$5k · PF − 1 of the borrowable\n\n| year | core | looser |\n|---|---|---|')
for y in sorted(X.yr.unique()):
    row = []
    for t in ('core', 'looser'):
        o = X[(X.tag == t) & (X.yr == y) & ok]; b = o.kd >= 5e3
        row.append(f'{b.mean():.0%} · {pf(o[b].ret) - 1:+.2f} ({len(o)})' if len(o) >= 10 else (f'({len(o)})' if len(o) else '—'))
    print(f'| {y} | ' + ' | '.join(row) + ' |')
print('\n## 5 Does borrow select on the volatility? sd7 thirds of the core (status ok): borrowable share · PF − 1 borrowable / not\n\n| sd7 third | range (bp) | borrowable | PF − 1 borrowable | not |\n|---|---|---|---|---|')
o = X[(X.tag == 'core') & ok]; q = pd.qcut(o.sd7.rank(method='first'), 3, labels=['low', 'mid', 'high'])
for k, g in o.groupby(q, observed=True):
    b = g.kd >= 5e3; print(f'| {k} | {g.sd7.min():.0f}–{g.sd7.max():.0f} | {b.mean():.0%} | {c(g[b].ret)} | {c(g[~b].ret)} |')
print('\n## 6 With the volatility stop (r_vs), borrowable ≥ \\$5k, status ok\n\n| tier | ' + ' | '.join(ERAS) + ' | all |\n|---|---|---|---|---|')
for t in ('core', 'looser'):
    o = X[(X.tag == t) & ok & (X.kd >= 5e3)]
    print(f'| {t} | ' + ' | '.join(c(o[o.era == e].r_vs) for e in ERAS) + f' | {c(o.r_vs)} |')
