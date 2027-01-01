#!/usr/bin/env python3
r"""GH-62d — DawnFader's days after the open by their legs COUNTED TO THE OPEN (2027-01-01, user: "What if counted DawnFader's legs up to the
open, how well would those work?"). GH-62's "losing legs" held each leg to its time exit (15:00 / the first up-halt from 11:00: a lookahead
on the after-open return, GH-76c). Here, causally at 09:25: a leg stopped before 09:25 (its cover filled; y180 its result) or still open
(marked at the 09:25 price p0925: 100 · (1 − p0925 / entry)); losing = stopped at a loss or open under water. The day's pre-open P&L =
Σ over its legs. Graded: o2x (the first 09:30 1 s VWAP → 15:30, no stop) and r_vs (the official open short, the volatility stop + 15:30).
DawnFader's one-position book (dawnfader_mae.parquet, §49bp), 2020-09 … 2026-12.
    cd research && python3 scripts/equity/gaphv_dawn_causal.py > data/equity/gaphv/dawn_causal.md 2> logs/gaphv_dawn_causal.log"""
import pandas as pd, numpy as np
L = pd.read_parquet('data/news/ah_spikers/dawnfader_mae.parquet', columns=['ticker', 'day1', 't', 'y180', 'tx180', 'e180'])
X = pd.read_parquet('data/equity/gaphv/early_all.parquet', columns=['ticker', 'd', 'p0925', 'open', 'dv0407', 'dv0709', 'r_vs']).rename(columns={'d': 'day1'})
L = L.merge(X[['ticker', 'day1', 'p0925']], on=['ticker', 'day1'], how='left')
L['stop_pre'] = (L.tx180 >= 0) & (L.tx180 < 33900)
L['pnl925'] = np.where(L.stop_pre, L.y180, 100 * (1 - L.p0925 / L.e180))
L['lose925'] = L.pnl925 < 0
G = L.groupby(['ticker', 'day1']).agg(legs=('t', 'size'), lose=('lose925', 'sum'), stopped=('stop_pre', 'sum'), pnl=('pnl925', 'sum'),
                                        nomark=('p0925', lambda x: x.isna().all())).reset_index()
G = G.merge(pd.read_parquet('data/equity/gaphv/dawn_legs.parquet')[['ticker', 'day1', 'o2x']], on=['ticker', 'day1']).merge(X, on=['ticker', 'day1'], how='left')
G['pm_dv'] = G.dv0407 + G.dv0709; G['liq'] = (G.pm_dv >= 1e7) & (G.open >= 1); G['yr'] = pd.to_datetime(G.day1).dt.year
def pf(x):
    x = x.dropna(); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else np.nan
def c(x):
    x = x.dropna(); return f'{len(x):,} · {pf(x) - 1:+.2f} · {x.mean():+.2f} % · med {x.median():+.2f}' if len(x) >= 10 else (f'({len(x)})' if len(x) else '—')
print('# GH-62d DawnFader\'s days after the open, the legs counted TO THE OPEN (causal)\n')
print(f'{len(G):,} days; the 09:25 mark missing for {G.nomark.sum()} (no premarket $ ≥ $100k row). Cells: days · PF − 1 · mean · median; gross.\n')
for title, by, lab in (('losing legs by 09:25', pd.cut(G.lose, [-1, 0, 1, 2, 4, 99], labels=['0', '1', '2', '3–4', '5+']), 'losing by 09:25'),
                       ('the day\'s pre-open P&L (Σ over its legs, %)', pd.cut(G.pnl, [-1e9, -50, -20, -10, 0, 10, 20, 50, 1e9],
                                                                              labels=['≤ −50', '−50…−20', '−20…−10', '−10…0', '0…+10', '+10…+20', '+20…+50', '> +50']), 'pre-open P&L')):
    print(f'## By {title}\n\n| {lab} | open → 15:30 (o2x), all | o2x, pm \\$ ≥ \\$10M & open ≥ \\$1 | the open short (r_vs), all | r_vs, liquid |\n|---|---|---|---|---|')
    for b, g in G.groupby(by, observed=True):
        print(f'| {b} | {c(g.o2x)} | {c(g[g.liq].o2x)} | {c(g.r_vs)} | {c(g[g.liq].r_vs)} |')
    print()
print('## The squeezed days (≥ 1 losing leg by 09:25), liquid, by year — o2x | r_vs\n\n| year | o2x | r_vs | the early winners (0) o2x |\n|---|---|---|---|')
for y, g in G[G.liq].groupby('yr'):
    print(f'| {y} | {c(g[g.lose >= 1].o2x)} | {c(g[g.lose >= 1].r_vs)} | {c(g[g.lose == 0].o2x)} |')
print('\n## Stopped legs only (the covers that filled before 09:25), liquid — o2x\n\n| stopped before 09:25 | o2x |\n|---|---|')
for b, g in G[G.liq].groupby(pd.cut(G[G.liq].stopped, [-1, 0, 1, 2, 99], labels=['0', '1', '2', '3+']), observed=True):
    print(f'| {b} | {c(g.o2x)} |')
