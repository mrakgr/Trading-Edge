#!/usr/bin/env python3
r"""GH-76b report — "early activity + a fade since 07:00" on EVERY active stock-day, the floors applied POST HOC (2027-01-01, user: "we
shouldn't add a floor directly to the early report, but instead we should calculate the features and filter them posthoc"). Reads
gaphv_early_all.py's data/equity/gaphv/early_all.parquet (premarket $ ≥ $100k, no other build floor); earnings (Item 2.02 8-K, 16:00 D−1 …
09:25) out. The return r_vs = short the official open, GapV4's volatility stop, else out at the $5k VWAP from 15:30 (gross %); o2x for the
DawnFader days (GH-62: the first 09:30 1 s VWAP → 15:30, no stop). The reference floors come from DawnFader's own days (p5: dv0407 $1.3M,
n0407 1,131 bars, 91 of the 30 s slots): EARLY = dv0407 ≥ $1M and n0407 ≥ 1,000.
The benchmark: GH-62c's A+ cell — DawnFader WON (0 losing legs before 07:00), pm $ ≥ $10M, open ≥ $1.
    cd research && python3 scripts/equity/gaphv_early_all_report.py > data/equity/gaphv/early_all.md 2> logs/gaphv_early_all_report.log"""
import numpy as np, pandas as pd
X = pd.read_parquet('data/equity/gaphv/early_all.parquet'); X['dd'] = pd.to_datetime(X.d); X['pm_dv'] = X.dv0407 + X.dv0709
K = pd.read_parquet('data/options/pead/earnings_md500k.parquet', columns=['ticker', 'accept_et']).drop_duplicates(); K['accept_et'] = pd.to_datetime(K.accept_et)
days = sorted(pd.read_parquet('data/equity/gapfader/census_1223/census.parquet', columns=['date']).date.astype(str).unique()); prev = dict(zip(days[1:], days[:-1]))
X['lo'] = pd.to_datetime(X.d.map(prev)) + pd.Timedelta(hours=16); X['hi'] = X.dd + pd.Timedelta(hours=9, minutes=25)
j = X.reset_index()[['index', 'ticker', 'lo', 'hi']].merge(K, on='ticker'); j = j[(j.accept_et > j.lo) & (j.accept_et <= j.hi)]
n_all = len(X); X = X[~X.index.isin(j['index'])].copy()
DF = pd.read_parquet('data/equity/gaphv/dawn_legs.parquet')[['ticker', 'day1', 'losers', 'o2x']].rename(columns={'day1': 'd'})
X = X.merge(DF, on=['ticker', 'd'], how='left')
X['early'] = (X.dv0407 >= 1e6) & (X.n0407 >= 1000); X['px1'] = X.open >= 1; X['dv60ok'] = (X.k >= 20) & (X.dv60 >= 5e5)

def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else np.nan
E0 = lambda d: d <= '2020-12-31'; E1 = lambda d: d > '2020-12-31'
def c(x, yrs):
    x = x.dropna(); return f'{len(x) / yrs:,.0f} · {pf(x) - 1:+.2f} · {x.mean():+.2f}' if len(x) >= 10 else (f'({len(x)})' if len(x) else '—')
def two(S, col='r_vs'): return f'{c(S[E0(S.dd)][col], 4.4)} | {c(S[E1(S.dd)][col], 5.98)}'
pct = lambda v: f'{v:+.0%}' if np.isfinite(v) else ('−∞' if v < 0 else '+∞')

print('# GH-76b "Early activity + a fade since 07:00" on every active stock-day (floors post hoc)\n')
print(f'{n_all:,} stock-days with premarket \\$ ≥ \\$100k ({n_all - len(X):,} earnings days out). DawnFader days present: '
      f'{X.losers.notna().sum():,} of {len(DF):,}. Cells: trades/yr · PF − 1 · mean %, 2016–20 | 2021 … 12-23; r_vs, gross.\n')
print(f'EARLY (dv0407 ≥ \\$1M and n0407 ≥ 1,000 bars, DawnFader\'s p5): {X.early.sum():,} events; of them open ≥ \\$1 {X[X.early].px1.mean():.0%}, dv60 ≥ \\$500k {X[X.early].dv60ok.mean():.0%}; '
      f'DawnFader days among them {X[X.early].losers.notna().mean():.0%}.\n')

# ----- 1
D = X[X.losers.notna()].copy(); D['won'] = D.losers == 0
print('## 1 On DawnFader\'s own days: the fade measures vs WON\n')
print('| | days | r7 median | dd_hi median | slope7 median (/h) | z7 median |\n|---|---|---|---|---|---|')
for lab, m in (('won (0 losing legs)', D.won), ('lost (≥ 1)', ~D.won)):
    S = D[m]; print(f'| {lab} | {len(S):,} | {S.r7.median():+.1%} | {S.dd_hi.median():+.1%} | {S.slope7.median():+.3f} | {S.z7.median():+.2f} |')
w = D.won.astype(float)
print(f'\nSpearman with "won": r7 {w.corr(D.r7, method="spearman"):+.2f} · dd_hi {w.corr(D.dd_hi, method="spearman"):+.2f} · slope7 {w.corr(D.slope7, method="spearman"):+.2f} · z7 {w.corr(D.z7, method="spearman"):+.2f}\n')

# ----- 2
RE = [-np.inf, -0.3, -0.2, -0.1, -0.05, 0, 0.05, np.inf]; DE = [-np.inf, -0.5, -0.3, -0.2, -0.1, -0.05, 0, np.inf]
for uni, um in (('EARLY, any price', X.early), ('EARLY, open ≥ \\$1', X.early & X.px1)):
    for f, edges, lab in (('r7', RE, 'the move since 07:00'), ('dd_hi', DE, 'the drop from the 04:00–07:00 high')):
        S = X[um]
        print(f'## 2 {uni}: {lab} ({f}) — r_vs\n\n| {f} | 2016–20 | 2021 … 12-23 | of them DawnFader days |\n|---|---|---|---|')
        for a, b in zip(edges[:-1], edges[1:]):
            R = S[(S[f] >= a) & (S[f] < b)]
            print(f'| [{pct(a)}, {pct(b)}) | {two(R)} | {R.losers.notna().mean():.0%} |' if len(R) else f'| [{pct(a)}, {pct(b)}) | — | — | — |')
        print()

# ----- 3 the floors, post hoc
print('## 3 The early-activity floors, post hoc, at r7 ≤ −10 % (open ≥ \\$1) — r_vs\n')
print('| dv0407 at least \\\\ n0407 at least | ' + ' | '.join(f'{n:,}' for n in (0, 300, 1000, 3000)) + ' |\n|---|---|---|---|---|')
S = X[X.px1 & (X.r7 <= -0.10)]
for dv in (0, 2.5e5, 1e6, 5e6):
    print(f'| \\${dv / 1e6:g}M | ' + ' | '.join(c(S[(S.dv0407 >= dv) & (S.n0407 >= n) & E1(S.dd)].r_vs, 5.98) for n in (0, 300, 1000, 3000)) + ' |')
print('\n(2021 … 12-23 only.)\n')

# ----- 4
S = X[X.early & X.px1].copy(); fit = E0(S.dd)
print(f'## 4 Which fade measure grades best? Quintiles inside EARLY, open ≥ \\$1 ({len(S):,}; cuts on 2016–20)\n')
for f in ('r7', 'dd_hi', 'slope7', 'z7'):
    x = S[f]; q = x[fit].quantile([0.2, 0.4, 0.6, 0.8]).values
    S['q'] = np.searchsorted(q, x.values, side='right') + 1; S.loc[x.isna(), 'q'] = 0
    rho = [S[m][[f, 'r_vs']].corr(method='spearman').iloc[0, 1] for m in (fit, ~fit)]
    print(f'**{f}** (cuts {", ".join(f"{v:+.3g}" for v in q)}; Spearman with r_vs {rho[0]:+.3f} | {rho[1]:+.3f})\n\n| quintile | 2016–20 | 2021 … 12-23 |\n|---|---|---|')
    for k in range(1, 6): print(f'| Q{k} | {two(S[S.q == k])} |')
    print()

# ----- 5
print('## 5 Against the A+ cell (the same events, the same return)\n\n| cell | 2016–20 | 2021 … 12-23 | DawnFader days |\n|---|---|---|---|')
B = X[(X.losers == 0) & (X.pm_dv >= 1e7) & X.px1]
print(f'| ⭐ A+: DawnFader WON, pm \\$ ≥ \\$10M, open ≥ \\$1 — r_vs | {two(B)} | 100% |')
print(f'| the same — o2x (GH-62c) | {two(B, "o2x")} | 100% |')
for lab, m in (('EARLY, open ≥ \\$1, r7 ≤ −10 %', X.early & X.px1 & (X.r7 <= -0.10)),
               ('EARLY, open ≥ \\$1, dd_hi ≤ −20 %', X.early & X.px1 & (X.dd_hi <= -0.20)),
               ('EARLY, open ≥ \\$1, pm \\$ ≥ \\$10M, r7 ≤ −10 %', X.early & X.px1 & (X.pm_dv >= 1e7) & (X.r7 <= -0.10)),
               ('EARLY, open ≥ \\$1, pm \\$ ≥ \\$10M, dd_hi ≤ −20 %', X.early & X.px1 & (X.pm_dv >= 1e7) & (X.dd_hi <= -0.20)),
               ('EARLY, open ≥ \\$1, pm \\$ ≥ \\$10M, r7 ≤ −10 %, dd_hi ≤ −20 %', X.early & X.px1 & (X.pm_dv >= 1e7) & (X.r7 <= -0.10) & (X.dd_hi <= -0.20))):
    S = X[m]
    print(f'| {lab} | {two(S)} | {S.losers.notna().mean():.0%} |')
    print(f'| ↳ not a DawnFader day | {two(S[S.losers.isna()])} | — |')
