#!/usr/bin/env python3
r"""§49at report — the whole market, no gate, NO stop, every setup its own trade (mc = 0), entries 04:00–12:00, out at the 1st up-halt from 11:00 or 15:00.
From pm_all_agg_ns.parquet (every trade, by year × group × window × distance band × D's $ volume tier) and pm_all_legs_ns.parquet (the raw trades ≥ +5 % or
before 07:00: busted days out where scanned). PF = Σ gains / Σ losses per trade.
    cd research && python3 scripts/news/pm_all_report.py > data/news/ah_spikers/pm_all_ns.md"""
import glob, os, numpy as np, pandas as pd
LONG = os.environ.get('LONG') == '1'; SUF = '_ns_long' if LONG else '_ns'   # §49au: the long mirror (AH = D's after-hours LOW ≤ −20 %)
A = pd.read_parquet(f'data/news/ah_spikers/pm_all_agg{SUF}.parquet')
DL = ['< −10 %', '−10…−5 %', '−5…0 %', '0…+5 %', '+5…+10 %', '+10…+20 %', '+20…+30 %', '+30…+50 %', '+50…+100 %', '≥ +100 %']
WL = ['04:00–07:00', '07:00–09:30', '09:30–10:00', '10:00–11:00', '11:00–12:00']; TL = ['< $1M', '$1–10M', '$10–100M', '≥ $100M']
A['band'] = A.dbin.map(dict(enumerate(DL))); A['window'] = A.win.map(dict(enumerate(WL))); A['tierl'] = A.tier.map(dict(enumerate(TL))).fillna('?')
A['era'] = np.where(A.yr >= 2024, '2024–26', '2016–23')
def cell(g):
    n = g.n.sum(); pf = g.sgain.sum() / -g.sloss.sum() if g.sloss.sum() < 0 else np.inf
    return f'{pf:.2f} · {g.sy.sum() / n:+.1f} ({n:,})' if n else ''
print(f'# §49{"au The LONG mirror (a session low that stands 3 min)" if LONG else "at The whole market"}, no gate, no stop, every setup its own trade ({A.n.sum():,} trades, 2016-08 → 2026-12; entries before 12:00)\n')
print('Cells: PF · mean % a trade (trades). ⚠ The aggregate is NOT bust-filtered (the raw ≥ +5 % / pre-07:00 trades below are, where scanned).\n')
for g in ('AH', 'PM'):
    X = A[A.grp == g]
    T = X.groupby(['band', 'window']).apply(cell).unstack().reindex(index=DL, columns=WL)
    print(f'## {g}: distance band × entry window\n'); print(T.to_markdown(), '\n')
X = A[A.grp == 'PM']
T = X.groupby(['band', 'tierl']).apply(cell).unstack().reindex(index=DL, columns=TL)
print('## PM: distance band × D\'s $ volume tier (all windows)\n'); print(T.to_markdown(), '\n')
T = X.groupby(['band', 'era']).apply(cell).unstack().reindex(index=DL)
print('## PM: distance band × era (all windows)\n'); print(T.to_markdown(), '\n')
# 04:00–07:00 from the raw trades, busts out
L = pd.read_parquet(f'data/news/ah_spikers/pm_all_legs{SUF}.parquet'); bad = set()
for f in glob.glob('data/news/ah_spikers/busts*.parquet'):
    Bx = pd.read_parquet(f); bad |= set(Bx[Bx.n_bust >= 100][['ticker', 'day1']].itertuples(index=False, name=None))
L = L[[(t, d) not in bad for t, d in zip(L.ticker, L.day1)] & (L.t_in < 25200)].copy()
L['dcl'] = 100 * (L.entry / L.close - 1); L['grp'] = np.where(L.ah_ret <= -0.2, 'AH', 'PM') if LONG else np.where(L.ah_ret >= 0.2, 'AH', 'PM'); L['era'] = np.where(L.day1 >= '2024-01-01', '2024–26', '2016–23')
def pf(x):
    x = np.asarray(x); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
print('## 04:00–07:00 only, the raw trades (busted days out where scanned)\n\n| group | distance | trades | ticker-days | mean % | PF | 2016–23 / 2024–26 PF | mean net of 1 % | worst | CVaR 5 % |\n|---|---|---|---|---|---|---|---|---|---|')
b = pd.cut(L.dcl, [-1e9, -10, -5, 0, 5, 10, 20, 30, 50, 100, 1e9], right=False, labels=DL)
for (g, bd), x in L.groupby([L.grp, b], observed=True):
    q = x.y.quantile(0.05)
    print(f'| {g} | {bd} | {len(x):,} | {x.groupby(["ticker", "day1"]).ngroups:,} | {x.y.mean():+.2f} | {pf(x.y):.2f} | {pf(x.y[x.era == "2016–23"]):.2f} / {pf(x.y[x.era == "2024–26"]):.2f} | '
          f'{x.y.mean() - 1:+.2f} | {x.y.min():.0f} | {x.y[x.y <= q].mean():.1f} |')
