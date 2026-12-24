#!/usr/bin/env python3
r"""§49e — the 04:00 short of the REAL ≥ +50 % after-hours spikers split at the open (2026-12-24, user: "split these trades into the up to the open and
after the open sections. If we covered the trades at the open, how would the losers look like?"). Premarket leg: short at the $5k VWAP from 04:00, cover at
the $5k VWAP from 09:30. Session leg: short at the $5k VWAP from 09:30, cover at the last 1 s VWAP ≤ 16:00. The whole trade = §49 (04:00 → close).
Each leg's % is of its own entry; gross, no stop.
    cd research && python3 scripts/news/ah_spikers_split.py > data/news/ah_spikers/split.md 2> logs/news_ah_spikers_split.log"""
import sys
import numpy as np, pandas as pd
sys.argv = ['x']
exec(open('scripts/news/ah_spikers_stops.py').read().split("print('# §49b")[0])       # A: the real ≥ +50 % book with the 04:00 entry
A['pre'] = 100 * (1 - A.px_0930 / A.entry); A['ses'] = 100 * (1 - A.close1 / A.px_0930); A['full'] = A.y0
def cvar(x): q = x.quantile(0.01); return x[x <= q].mean()
print(f'# §49e The real ≥ +50 % after-hours spikers ({len(A):,} trades), split at the open\n')
print('| leg | Σ % | mean | median | PF | win | worst | CVaR 1 % | losers: n · mean | lose > 25 % | > 50 % | > 100 % | PF 2016–20 / 2021–23 / 2024–26 |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|')
for lab, c in (('04:00 → 09:30 (cover at the open)', 'pre'), ('09:30 → close (short at the open)', 'ses'), ('04:00 → close (§49)', 'full')):
    y = A[c]; l = y[y < 0]
    print(f'| {lab} | {y.sum():,.0f} | {y.mean():+.2f} | {y.median():+.2f} | {pf(y):.2f} | {(y > 0).mean():.0%} | {y.min():.0f} | {cvar(y):.1f} | '
          f'{len(l):,} · {l.mean():.1f} | {(y < -25).sum()} | {(y < -50).sum()} | {(y < -100).sum()} | ' + ' / '.join(f'{pf(y[m.loc[A.index]]):.2f}' for _, m in ERA) + ' |')
print('\n## The premarket leg\'s loss distribution (% of the 04:00 entry)\n')
q = [0.001, 0.005, 0.01, 0.02, 0.05, 0.10, 0.25]
print('| quantile | ' + ' | '.join(f'{x:.1%}' for x in q) + ' |\n|---|' + '---|' * len(q))
for lab, c in (('04:00 → 09:30', 'pre'), ('04:00 → close', 'full')): print(f'| {lab} | ' + ' | '.join(f'{A[c].quantile(x):.0f}' for x in q) + ' |')
print('\n## The worst 15 premarket legs (and the same trades held / shorted from the open)\n')
W = A.nsmallest(15, 'pre')
print('| day | ticker | AH spike | 04:00 entry | 09:30 | close | 04:00 → 09:30 | 09:30 → close | 04:00 → close |\n|---|---|---|---|---|---|---|---|---|')
for r in W.itertuples():
    print(f'| {r.day} | {r.ticker} | +{100*r.ah_ret:.0f} % | {r.entry:.3f} | {r.px_0930:.3f} | {r.close1:.3f} | {r.pre:.0f} | {r.ses:.0f} | {r.full:.0f} |')
print('\n## Do the two legs move together? The session leg by the premarket leg\'s result\n')
print('| premarket leg | n | session leg: mean · PF | whole trade: mean · PF |\n|---|---|---|---|')
for lab, m in (('lost > 25 %', A.pre < -25), ('lost 0–25 %', (A.pre < 0) & (A.pre >= -25)), ('won 0–15 %', (A.pre >= 0) & (A.pre < 15)), ('won ≥ 15 %', A.pre >= 15)):
    print(f'| {lab} | {m.sum():,} | {A.ses[m].mean():+.2f} · {pf(A.ses[m]):.2f} | {A.full[m].mean():+.2f} · {pf(A.full[m]):.2f} |')
print(f'\ncorrelation of the two legs: {A.pre.corr(A.ses):+.2f}')
