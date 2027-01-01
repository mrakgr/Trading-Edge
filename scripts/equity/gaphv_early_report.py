#!/usr/bin/env python3
r"""GH-76 report — does "early activity + a fade since 07:00" reproduce "DawnFader won"? (2027-01-01, user). gaphv_early.py's features on the
active events (wide ∪ no-gap, premarket $ ≥ $250k), open ≥ $1, earnings (Item 2.02 8-K, 16:00 D−1 … 09:25) out. The return: r_vs = short the
official open, GapV4's volatility stop, else out at the $5k VWAP from 15:30 (gross %). pm_dv = dv0407 + dv0709 (exact, 04:00–09:25).
The benchmark: GH-62c's A+ cell, DawnFader WON (0 losing legs before 07:00) with pm $ ≥ $10M and open ≥ $1.
    cd research && python3 scripts/equity/gaphv_early_report.py > data/equity/gaphv/early.md 2> logs/gaphv_early_report.log"""
import numpy as np, pandas as pd
X = pd.read_parquet('data/equity/gaphv/early.parquet')
cols = ['ticker', 'd', 'gap', 'open', 'rv25', 'dv60', 'r_vs', 'r_hold']
A = pd.concat([pd.read_parquet('data/equity/gaphv/wide.parquet', columns=cols), pd.read_parquet('data/equity/gaphv/nogap.parquet', columns=cols)]).drop_duplicates(['ticker', 'd'])
X = X.merge(A, on=['ticker', 'd']); X['dd'] = pd.to_datetime(X.d); X['pm_dv'] = X.dv0407 + X.dv0709
K = pd.read_parquet('data/options/pead/earnings_md500k.parquet', columns=['ticker', 'accept_et']).drop_duplicates(); K['accept_et'] = pd.to_datetime(K.accept_et)
days = sorted(pd.read_parquet('data/equity/gapfader/census_1223/census.parquet', columns=['date']).date.astype(str).unique()); prev = dict(zip(days[1:], days[:-1]))
X['lo'] = pd.to_datetime(X.d.map(prev)) + pd.Timedelta(hours=16); X['hi'] = X.dd + pd.Timedelta(hours=9, minutes=25)
j = X.reset_index()[['index', 'ticker', 'lo', 'hi']].merge(K, on='ticker'); j = j[(j.accept_et > j.lo) & (j.accept_et <= j.hi)]
X = X[~X.index.isin(j['index']) & (X.open >= 1)].copy()
DF = pd.read_parquet('data/equity/gaphv/dawn_legs.parquet')[['ticker', 'day1', 'losers', 'o2x']].rename(columns={'day1': 'd'})
X = X.merge(DF, on=['ticker', 'd'], how='left')

def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else np.nan
E0 = lambda d: d <= '2020-12-31'; E1 = lambda d: d > '2020-12-31'
def c(x, yrs):
    x = x.dropna(); return f'{len(x) / yrs:,.0f} · {pf(x) - 1:+.2f} · {x.mean():+.2f}' if len(x) >= 10 else (f'({len(x)})' if len(x) else '—')
def two(S, col='r_vs'): return f'{c(S[E0(S.dd)][col], 4.4)} | {c(S[E1(S.dd)][col], 5.98)}'
pct = lambda v: f'{v:+.0%}' if np.isfinite(v) else ('−∞' if v < 0 else '+∞')
mon = lambda v: f'\\${v / 1e6:g}M' if np.isfinite(v) else '∞'

print('# GH-76 Generalizing "DawnFader won": early activity (04:00–07:00 $) and the fade since 07:00\n')
print(f'{len(X):,} active events (premarket $ ≥ \\$250k, open ≥ \\$1, earnings out), {X.losers.notna().sum():,} of them DawnFader days. '
      'Cells: trades/yr · PF − 1 · mean %, 2016–20 | 2021 … 12-23; r_vs (the open short, the volatility stop + 15:30), gross.\n')

# ----- 1
D = X[X.losers.notna()].copy(); D['won'] = D.losers == 0
print('## 1 The new measures on DawnFader\'s own days: do they separate WON from LOST?\n')
print('| | days | r7 median | dd_hi median | slope7 median (/h) | z7 median | dv0407 median |\n|---|---|---|---|---|---|---|')
for lab, m in (('won (0 losing legs)', D.won), ('lost (≥ 1)', ~D.won)):
    S = D[m]; print(f'| {lab} | {len(S):,} | {S.r7.median():+.1%} | {S.dd_hi.median():+.1%} | {S.slope7.median():+.3f} | {S.z7.median():+.2f} | \\${S.dv0407.median() / 1e6:.1f}M |')
print(f'\nSpearman with "won": r7 {D.won.astype(float).corr(D.r7, method="spearman"):+.2f}, dd_hi {D.won.astype(float).corr(D.dd_hi, method="spearman"):+.2f}, '
      f'slope7 {D.won.astype(float).corr(D.slope7, method="spearman"):+.2f}, z7 {D.won.astype(float).corr(D.z7, method="spearman"):+.2f}\n')

# ----- 2, 3
DVB = [0, 1e5, 5e5, 2e6, 5e6, np.inf]
for f, edges, title in (('r7', [-np.inf, -0.2, -0.1, -0.05, -0.02, 0.02, np.inf], 'the move since 07:00 (r7 = p0925 / p0700 − 1)'),
                        ('dd_hi', [-np.inf, -0.3, -0.2, -0.1, -0.05, 0, np.inf], 'the drop from the 04:00–07:00 high (dd_hi = p0925 / hi0407 − 1)')):
    print(f'## {"2" if f == "r7" else "3"} Every active stock: 04:00–07:00 \\$ volume × {title}\n')
    for era, lab, yrs in ((E0, '2016–20', 4.4), (E1, '2021 … 12-23', 5.98)):
        S = X[era(X.dd)]
        print(f'**{lab}** (trades/yr · PF − 1 · mean %)\n\n| dv0407 \\\\ {f} | ' + ' | '.join(f'[{pct(a)}, {pct(b)})' for a, b in zip(edges[:-1], edges[1:])) +
              ' |\n|---|' + '---|' * (len(edges) - 1))
        for a, b in zip(DVB[:-1], DVB[1:]):
            R = S[(S.dv0407 >= a) & (S.dv0407 < b)]
            print(f'| [{mon(a)}, {mon(b)}) | ' + ' | '.join(c(R[(R[f] >= lo) & (R[f] < hi)].r_vs, yrs) for lo, hi in zip(edges[:-1], edges[1:])) + ' |')
        print()

# ----- 3b the bar count
NB = [0, 100, 300, 1000, 3000, np.inf]; RE = [-np.inf, -0.2, -0.1, -0.05, -0.02, 0.02, np.inf]
print('## 3b The early CONTINUITY: present 1 s bars 04:00–07:00 (of 10,800) × the move since 07:00\n')
for era, lab, yrs in ((E0, '2016–20', 4.4), (E1, '2021 … 12-23', 5.98)):
    S = X[era(X.dd)]
    print(f'**{lab}**\n\n| n0407 \\\\ r7 | ' + ' | '.join(f'[{pct(a)}, {pct(b)})' for a, b in zip(RE[:-1], RE[1:])) + ' |\n|---|' + '---|' * (len(RE) - 1))
    for a, b in zip(NB[:-1], NB[1:]):
        R = S[(S.n0407 >= a) & (S.n0407 < b)]
        print(f'| [{a:g}, {b:g}) | ' + ' | '.join(c(R[(R.r7 >= lo) & (R.r7 < hi)].r_vs, yrs) for lo, hi in zip(RE[:-1], RE[1:])) + ' |')
    print()
print('**The bar count inside dv0407 ≥ \\$2M and r7 ≤ −10 %**\n\n| n0407 at least | 2016–20 | 2021 … 12-23 |\n|---|---|---|')
for k in (0, 300, 1000, 2000, 3000, 5000):
    print(f'| {k:,} | {two(X[(X.dv0407 >= 2e6) & (X.r7 <= -0.10) & (X.n0407 >= k)])} |')
print()

# ----- 4
S = X[X.dv0407 >= 2e6].copy(); fit = E0(S.dd)
print(f'## 4 Which fade measure grades best? Quintiles inside dv0407 ≥ \\$2M ({len(S):,} events; cuts on 2016–20)\n')
for f in ('r7', 'dd_hi', 'slope7', 'z7'):
    x = S[f]; q = x[fit].quantile([0.2, 0.4, 0.6, 0.8]).values
    S['q'] = np.searchsorted(q, x.values, side='right') + 1; S.loc[x.isna(), 'q'] = 0
    rho0 = S[fit][[f, 'r_vs']].corr(method='spearman').iloc[0, 1]; rho1 = S[~fit][[f, 'r_vs']].corr(method='spearman').iloc[0, 1]
    print(f'**{f}** (cuts {", ".join(f"{v:+.3g}" for v in q)}; Spearman with r_vs {rho0:+.3f} | {rho1:+.3f})\n\n| quintile | 2016–20 | 2021 … 12-23 |\n|---|---|---|')
    for k in range(1, 6): print(f'| Q{k} | {two(S[S.q == k])} |')
    print()

# ----- 5
print('## 5 Against the benchmark (the same events, the same return)\n\n| cell | 2016–20 | 2021 … 12-23 |\n|---|---|---|')
B = X[(X.losers == 0) & (X.pm_dv >= 1e7)]
print(f'| ⭐ DawnFader WON, pm \\$ ≥ \\$10M (GH-62c) — r_vs | {two(B)} |')
print(f'| the same — GH-62c\'s o2x (first 09:30 VWAP → 15:30, no stop) | {two(B, "o2x")} |')
for lab, m in (('dv0407 ≥ \\$2M, r7 ≤ −10 %', (X.dv0407 >= 2e6) & (X.r7 <= -0.10)),
               ('dv0407 ≥ \\$2M, dd_hi ≤ −20 %', (X.dv0407 >= 2e6) & (X.dd_hi <= -0.20)),
               ('dv0407 ≥ \\$2M, pm \\$ ≥ \\$10M, r7 ≤ −10 %', (X.dv0407 >= 2e6) & (X.pm_dv >= 1e7) & (X.r7 <= -0.10)),
               ('dv0407 ≥ \\$2M, pm \\$ ≥ \\$10M, dd_hi ≤ −20 %', (X.dv0407 >= 2e6) & (X.pm_dv >= 1e7) & (X.dd_hi <= -0.20)),
               ('dv0407 ≥ \\$2M, n0407 ≥ 1,000, pm \\$ ≥ \\$10M, r7 ≤ −10 %', (X.dv0407 >= 2e6) & (X.n0407 >= 1000) & (X.pm_dv >= 1e7) & (X.r7 <= -0.10))):
    S = X[m]; dfr = S.losers.notna().mean()
    print(f'| {lab} (DawnFader days {dfr:.0%}) | {two(S)} |')
    print(f'| ↳ not a DawnFader day | {two(S[S.losers.isna()])} |')
