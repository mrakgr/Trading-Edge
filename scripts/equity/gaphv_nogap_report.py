#!/usr/bin/env python3
r"""GH-74 report — the NO-GAP universe (|gap| < 2 %, heavy premarket volume): does the opening short work without a gap? Reads
gaphv_nogap.py's data/equity/gaphv/nogap.parquet; earnings (Item 2.02 8-K, 16:00 D−1 … 09:25) out; gross, % of the official open.
  r_vs    short the official open, GapV4's volatility stop, else out at the $5k VWAP from 15:30 (no level exits, no other feature)
  r_hold  the same without the stop
    cd research && python3 scripts/equity/gaphv_nogap_report.py > data/equity/gaphv/nogap.md 2> logs/gaphv_nogap_report.log"""
import numpy as np, pandas as pd
R = pd.read_parquet('data/equity/gaphv/nogap.parquet')
R['dd'] = pd.to_datetime(R.d)
K = pd.read_parquet('data/options/pead/earnings_md500k.parquet', columns=['ticker', 'accept_et']).drop_duplicates(); K['accept_et'] = pd.to_datetime(K.accept_et)
days = sorted(pd.read_parquet('data/equity/gapfader/census_1223/census.parquet', columns=['date']).date.astype(str).unique()); prev = dict(zip(days[1:], days[:-1]))
R['lo'] = pd.to_datetime(R.d.map(prev)) + pd.Timedelta(hours=16); R['hi'] = R.dd + pd.Timedelta(hours=9, minutes=25)
j = R.reset_index()[['index', 'ticker', 'lo', 'hi']].merge(K, on='ticker'); j = j[(j.accept_et > j.lo) & (j.accept_et <= j.hi)]
R['earn'] = R.index.isin(j['index']); A = R[~R.earn].copy()
def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else np.nan
ERAS = [('2016–20', lambda d: d <= '2020-12-31', 4.4), ('2021 … 09-04', lambda d: (d > '2020-12-31') & (d <= '2026-09-04'), 5.68),
        ('held out', lambda d: d > '2026-09-04', 0.30)]
def c(x, y): return f'{len(x) / y:,.0f} · {pf(x) - 1:+.2f} · {x.mean():+.2f}' if len(x) >= 10 else '—'
def cells(S, col='r_vs'): return ' | '.join(c(S[w(S.dd)][col].dropna(), y) for _, w, y in ERAS)
HDR = ' | '.join(n for n, _, _ in ERAS)
print('# GH-74 The opening short WITHOUT a gap (|gap| < 2 %, heavy premarket volume)\n')
print(f'{len(R):,} events (rv25 ≥ 0.1, dv60 ≥ \\$500k, open ≥ \\$1), {R.earn.sum():,} earnings days out. trades/yr · PF − 1 · mean %, gross, short the official open.\n')
BK = [0.1, 0.25, 0.5, 1, 2, np.inf]
for col, lab in (('r_vs', 'the volatility stop + 15:30'), ('r_hold', 'held to 15:30')):
    print(f'## rv25 bucket, {lab}\n\n| rv25 | {HDR} |\n|---|---|---|---|')
    for a, b in zip(BK[:-1], BK[1:]): print(f'| [{a:g}, {b:g}) | {cells(A[(A.rv25 >= a) & (A.rv25 < b)], col)} |')
    print()
print(f'## the small gap\'s sign × rv25 (the volatility stop + 15:30)\n\n| gap | rv25 | {HDR} |\n|---|---|---|---|---|')
for gl, gs in (('(−2 %, −0.5 %)', A.gap < -0.005), ('[−0.5 %, +0.5 %)', (A.gap >= -0.005) & (A.gap < 0.005)), ('[+0.5 %, +2 %)', A.gap >= 0.005)):
    for rl, rs in (('[0.1, 0.5)', A.rv25 < 0.5), ('≥ 0.5', A.rv25 >= 0.5)):
        print(f'| {gl} | {rl} | {cells(A[gs & rs])} |')
S = A[(A.rv25 >= 0.25) & (A.pm_nb >= 30)].copy(); fit = S.dd <= '2020-12-31'
print(f'\n## The premarket features inside rv25 ≥ 0.25 ({len(S):,} events, ≥ 30 premarket bars; quintiles cut on 2016–20; the volatility stop + 15:30)\n')
for f in ('pm_trend', 'z_pm', 'z60', 'pm_retail', 'dew25'):
    x = S[f]; q = x[fit].quantile([0.2, 0.4, 0.6, 0.8]).values
    S['q'] = np.searchsorted(q, x.values, side='right') + 1; S.loc[x.isna(), 'q'] = 0
    print(f'**{f}** (cuts {", ".join(f"{v:+.3g}" for v in q)})\n\n| quintile | {HDR} |\n|---|---|---|---|')
    for k in range(1, 6): print(f'| Q{k} | {cells(S[S.q == k])} |')
    print()
