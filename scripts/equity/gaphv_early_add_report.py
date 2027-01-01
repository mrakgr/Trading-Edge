#!/usr/bin/env python3
r"""GH-76c report — DawnFader's ingredients as plain features: the SPIKE over D's after-hours EWMA (dew_hi), NO RE-SPIKE (rehi7: the early
high not taken out after 07:00; retr / retr07: the rebound after it), on every active stock-day, floors post hoc (2027-01-01, user).
Reads early_all.parquet + early_add.parquet; earnings (Item 2.02 8-K, 16:00 D−1 … 09:25) out; r_vs (the open short, the volatility stop +
15:30, gross %). EARLY = dv0407 ≥ $1M and n0407 ≥ 1,000 (DawnFader's p5). The benchmark: A+ = DawnFader WON, pm $ ≥ $10M, open ≥ $1.
    cd research && python3 scripts/equity/gaphv_early_add_report.py > data/equity/gaphv/early_add.md 2> logs/gaphv_early_add_report.log"""
import numpy as np, pandas as pd
X = pd.read_parquet('data/equity/gaphv/early_all.parquet').merge(pd.read_parquet('data/equity/gaphv/early_add.parquet'), on=['ticker', 'd'], how='left')
X['dd'] = pd.to_datetime(X.d); X['pm_dv'] = X.dv0407 + X.dv0709
K = pd.read_parquet('data/options/pead/earnings_md500k.parquet', columns=['ticker', 'accept_et']).drop_duplicates(); K['accept_et'] = pd.to_datetime(K.accept_et)
days = sorted(pd.read_parquet('data/equity/gapfader/census_1223/census.parquet', columns=['date']).date.astype(str).unique()); prev = dict(zip(days[1:], days[:-1]))
X['lo'] = pd.to_datetime(X.d.map(prev)) + pd.Timedelta(hours=16); X['hi'] = X.dd + pd.Timedelta(hours=9, minutes=25)
j = X.reset_index()[['index', 'ticker', 'lo', 'hi']].merge(K, on='ticker'); j = j[(j.accept_et > j.lo) & (j.accept_et <= j.hi)]
X = X[~X.index.isin(j['index'])].copy()
DF = pd.read_parquet('data/equity/gaphv/dawn_legs.parquet')[['ticker', 'day1', 'losers', 'o2x']].rename(columns={'day1': 'd'})
X = X.merge(DF, on=['ticker', 'd'], how='left')
X['early'] = (X.dv0407 >= 1e6) & (X.n0407 >= 1000); X['px1'] = X.open >= 1

def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else np.nan
E0 = lambda d: d <= '2020-12-31'; E1 = lambda d: d > '2020-12-31'
def c(x, yrs):
    x = x.dropna(); return f'{len(x) / yrs:,.0f} · {pf(x) - 1:+.2f} · {x.mean():+.2f}' if len(x) >= 10 else (f'({len(x)})' if len(x) else '—')
def two(S, col='r_vs'): return f'{c(S[E0(S.dd)][col], 4.4)} | {c(S[E1(S.dd)][col], 5.98)}'
pct = lambda v: f'{v:+.0%}' if np.isfinite(v) else ('−∞' if v < 0 else '+∞')

print('# GH-76c DawnFader\'s ingredients as plain features: the spike over D\'s after-hours EWMA, and no re-spike\n')
print(f'{len(X):,} active stock-days (earnings out); D\'s EWMA known for {X.ewma.notna().mean():.1%}. Cells: trades/yr · PF − 1 · mean %, 2016–20 | 2021 … 12-23; r_vs, gross.\n')

D = X[X.losers.notna()].copy(); D['won'] = D.losers == 0; w = D.won.astype(float)
print('## 1 On DawnFader\'s own days: the new features vs WON\n\n| | days | dew_hi median | rehi7 median | share re-spiked (rehi7 > 0) | retr median | retr07 median |\n|---|---|---|---|---|---|---|')
for lab, m in (('won (0 losing legs)', D.won), ('lost (≥ 1)', ~D.won)):
    S = D[m]; print(f'| {lab} | {len(S):,} | {S.dew_hi.median():+.0%} | {S.rehi7.median():+.1%} | {(S.rehi7 > 0).mean():.0%} | {S.retr.median():.2f} | {S.retr07.median():.2f} |')
print('\nSpearman with "won": ' + ' · '.join(f'{f} {w.corr(D[f], method="spearman"):+.2f}' for f in ('dew_hi', 'rehi7', 'retr', 'retr07', 'dd_hi')) + '\n')

print('## 2 The ladder: DawnFader\'s ingredients one at a time (EARLY, open ≥ \\$1, pm \\$ ≥ \\$10M to start)\n')
print('| cell | 2016–20 | 2021 … 12-23 | DawnFader days | its non-DawnFader days, 2021 … 12-23 |\n|---|---|---|---|---|')
B = X[(X.losers == 0) & (X.pm_dv >= 1e7) & X.px1]
print(f'| ⭐ A+: DawnFader WON, pm \\$ ≥ \\$10M, open ≥ \\$1 | {two(B)} | 100% | — |')
base = X.early & X.px1 & (X.pm_dv >= 1e7)
steps = [('EARLY, open ≥ \\$1, pm \\$ ≥ \\$10M', base),
         ('+ the spike: dew_hi ≥ +10 %', base & (X.dew_hi >= 0.10)),
         ('+ no re-spike: rehi7 ≤ 0', base & (X.dew_hi >= 0.10) & (X.rehi7 <= 0)),
         ('+ a small rebound: retr ≤ 0.5', base & (X.dew_hi >= 0.10) & (X.rehi7 <= 0) & (X.retr <= 0.5)),
         ('+ the fade: dd_hi ≤ −20 %', base & (X.dew_hi >= 0.10) & (X.rehi7 <= 0) & (X.retr <= 0.5) & (X.dd_hi <= -0.20)),
         ('(alt) spike + no re-spike + dd_hi ≤ −20 %, no rebound cut', base & (X.dew_hi >= 0.10) & (X.rehi7 <= 0) & (X.dd_hi <= -0.20)),
         ('(alt) spike + retr07 ≤ 0.5 (the rebound before 07:00) + dd_hi ≤ −20 %', base & (X.dew_hi >= 0.10) & (X.retr07 <= 0.5) & (X.dd_hi <= -0.20))]
for lab, m in steps:
    S = X[m]; nd = S[S.losers.isna()]
    print(f'| {lab} | {two(S)} | {S.losers.notna().mean():.0%} | {c(nd[E1(nd.dd)].r_vs, 5.98)} |')

print('\n## 3 The spike × the re-spike (EARLY, open ≥ \\$1, pm \\$ ≥ \\$10M; 2021 … 12-23)\n')
DH = [-np.inf, 0, 0.1, 0.3, 0.6, 1.0, np.inf]; RH = [-np.inf, -0.3, -0.2, -0.1, 0, np.inf]
S = X[base & E1(X.dd)]
print('| dew_hi \\\\ rehi7 | ' + ' | '.join(f'[{pct(a)}, {pct(b)})' for a, b in zip(RH[:-1], RH[1:])) + ' |\n|---|' + '---|' * (len(RH) - 1))
for a, b in zip(DH[:-1], DH[1:]):
    R = S[(S.dew_hi >= a) & (S.dew_hi < b)]
    print(f'| [{pct(a)}, {pct(b)}) | ' + ' | '.join(c(R[(R.rehi7 >= lo) & (R.rehi7 < hi)].r_vs, 5.98) for lo, hi in zip(RH[:-1], RH[1:])) + ' |')

S = X[base & (X.dew_hi >= 0.10)].copy(); fit = E0(S.dd)
print(f'\n## 4 Inside the spike cell (EARLY, open ≥ \\$1, pm \\$ ≥ \\$10M, dew_hi ≥ +10 %; {len(S):,}): quintiles (cuts on 2016–20)\n')
for f in ('retr', 'retr07', 'rehi7', 'dd_hi'):
    x = S[f]; q = x[fit].quantile([0.2, 0.4, 0.6, 0.8]).values
    S['q'] = np.searchsorted(q, x.values, side='right') + 1; S.loc[x.isna(), 'q'] = 0
    print(f'**{f}** (cuts {", ".join(f"{v:+.3g}" for v in q)})\n\n| quintile | 2016–20 | 2021 … 12-23 |\n|---|---|---|')
    for k in range(1, 6): print(f'| Q{k} | {two(S[S.q == k])} |')
    print()
