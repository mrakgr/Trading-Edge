#!/usr/bin/env python3
r"""GH-73 report — the gap shorts on rvol ALONE, the rvol floor's sanity check, and the premarket z-score (2027-01-01, user). Reads
gaphv_wide.py's data/equity/gaphv/wide.parquet; earnings gaps (Item 2.02 8-K, 16:00 D−1 … 09:25) out, as GH-46; gross, % of the open.
  r_hold  short the official open, out at the $5k VWAP from 15:30
  r_vs    the same with GapV4's volatility stop (no level exits, no other feature)
  r_prod  the production exits (GH-24; only for the events in the old books — the rvol floors' pools)
    cd research && python3 scripts/equity/gaphv_wide_report.py > data/equity/gaphv/wide.md 2> logs/gaphv_wide_report.log"""
import sys, numpy as np, pandas as pd
sys.path.insert(0, 'scripts/equity')
from gaphv_open_prod import prod

R = pd.read_parquet('data/equity/gaphv/wide.parquet')
R['dd'] = pd.to_datetime(R.d); R['yr'] = R.dd.dt.year
K = pd.read_parquet('data/options/pead/earnings_md500k.parquet', columns=['ticker', 'accept_et']).drop_duplicates(); K['accept_et'] = pd.to_datetime(K.accept_et)
days = sorted(pd.read_parquet('data/equity/gapfader/census_1223/census.parquet', columns=['date']).date.astype(str).unique()); prev = dict(zip(days[1:], days[:-1]))
R['lo'] = pd.to_datetime(R.d.map(prev)) + pd.Timedelta(hours=16); R['hi'] = R.dd + pd.Timedelta(hours=9, minutes=25)
j = R.reset_index()[['index', 'ticker', 'lo', 'hi']].merge(K, on='ticker'); j = j[(j.accept_et > j.lo) & (j.accept_et <= j.hi)]
R['earn'] = R.index.isin(j['index'])
P = prod(); P['d'] = P.d.astype(str); R['d'] = R.d.astype(str); R = R.merge(P[['ticker', 'd', 'side', 'r_prod', 'exit']], on=['ticker', 'd'], how='left')
A = R[~R.earn].copy()

def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else np.nan
ERAS = [('2016–20', lambda d: d <= '2020-12-31', 4.4), ('2021 … 09-04', lambda d: (d > '2020-12-31') & (d <= '2026-09-04'), 5.68),
        ('held out', lambda d: d > '2026-09-04', 0.30)]
def c(x, y): return f'{len(x) / y:,.0f} · {pf(x) - 1:+.2f} · {x.mean():+.2f}' if len(x) >= 10 else '—'
def cells(S, col): return ' | '.join(c(S[w(S.dd)][col].dropna(), y) for _, w, y in ERAS)
HDR = ' | '.join(n for n, _, _ in ERAS)

print('# GH-73 The gap shorts on rvol alone, the floor\'s sanity check, the premarket z-score\n')
print(f'{len(R):,} gap events (open gaps ≥ ±2 %, dv60 ≥ \\$500k, open ≥ \\$1), {R.earn.sum():,} earnings gaps out. Cells: trades/yr · PF − 1 · mean %, '
      'gross, short from the official open.\n')

# ----- validation
print('## 0 Validation against the old books\n')
v6 = pd.read_parquet('data/equity/gaphv/volstop6.parquet')[['ticker', 'd', 'pinf_a700_b500_t']]; v6['d'] = v6.d.astype(str)
m = R.merge(v6, on=['ticker', 'd'])
print(f'- the volatility stop\'s second vs volstop6 (pinf_a700_b500) on {len(m):,} shared events: {(m.vs_t == m.pinf_a700_b500_t).mean():.2%} identical '
      f'(fired in either: {((m.vs_t > 0) | (m.pinf_a700_b500_t > 0)).sum():,})')
ew = pd.read_parquet('data/equity/gaphv/ewma.parquet'); ew['d'] = ew[[c for c in ('d1', 'd') if c in ew][0]].astype(str)
me = R.merge(ew[['ticker', 'd', 'ewma']].rename(columns={'ewma': 'ew54'}), on=['ticker', 'd']).dropna(subset=['ewma', 'ew54'])
print(f'- D\'s after-hours EWMA vs GH-54\'s (ewma.parquet) on {len(me):,} shared events: median |ratio − 1| {(me.ewma / me.ew54 - 1).abs().median():.2e}, '
      f'{((me.ewma / me.ew54 - 1).abs() > 1e-3).mean():.2%} off by > 0.1 %')
h = R[R.exit == '1530']
print(f'- the production trades held to 15:30 (no stop, no level): r_hold vs r_prod on {len(h):,}: median |diff| {(h.r_hold - h.r_prod).abs().median():.4f} pp, '
      f'{((h.r_hold - h.r_prod).abs() < 1e-6).mean():.1%} exact (1 s bars rebuilt without the cancel records since)\n')

# ----- rvol alone
BK = [0, 0.05, 0.1, 0.25, 0.5, 1, 2, np.inf]
for side, sel in (('DOWN (gap ≤ −2 %)', A.gap <= -0.02), ('UP (gap ≥ +2 %)', A.gap >= 0.02)):
    S = A[sel]
    print(f'## {"1" if side.startswith("D") else "2"} Gaps {side}: rvol alone\n')
    for col, lab in (('r_vs', 'the volatility stop + 15:30'), ('r_hold', 'held to 15:30')):
        print(f'**rv25 bucket, {lab}**\n\n| rv25 | {HDR} |\n|---|---|---|---|')
        for a, b in zip(BK[:-1], BK[1:]):
            print(f'| [{a:g}, {b:g}) | {cells(S[(S.rv25 >= a) & (S.rv25 < b)], col)} |')
        print()
    print(f'**rv25 floor (≥), the volatility stop + 15:30**\n\n| floor | {HDR} |\n|---|---|---|---|')
    for f in [0, 0.1, 0.25, 0.5, 1, 2]:
        print(f'| {f:g} | {cells(S[S.rv25 >= f], "r_vs")} |')
    print()

# ----- the z-score
print('## 3 The premarket VW z-score inside the two pools (quintiles cut on 2016–20; ≥ 30 premarket bars)\n')
print('z_pm = ln(the last 1 s VWAP before 09:25) vs the 1 s VWAPs 04:00–09:25, volume-weighted mean and s.d.; z60 = the same over 08:25–09:25.\n')
for side, sel in (('D0930 pool (gap ≤ −2 %, rv25 ≥ 0.25)', (A.gap <= -0.02) & (A.rv25 >= 0.25)), ('U0930 pool (gap ≥ +2 %, rv25 ≥ 0.5)', (A.gap >= 0.02) & (A.rv25 >= 0.5))):
    S = A[sel & (A.pm_nb >= 30)].copy()
    fit = S.dd <= '2020-12-31'
    print(f'### {side}: {len(S):,} events; Spearman z_pm ~ pm_trend {S.z_pm.corr(S.pm_trend, method="spearman"):+.2f}, z60 ~ pm_trend {S.z60.corr(S.pm_trend, method="spearman"):+.2f}\n')
    for f in ('z_pm', 'z60', 'pm_trend', 'dew25', 'pm_retail'):
        x = S[f]; q = x[fit].quantile([0.2, 0.4, 0.6, 0.8]).values
        S['q'] = np.searchsorted(q, x.values, side='right') + 1; S.loc[x.isna(), 'q'] = 0
        for col, lab in (('r_vs', 'the volatility stop + 15:30'), ('r_prod', 'the production exits')):
            print(f'**{f}, {lab}** (cuts {", ".join(f"{v:+.3g}" for v in q)})\n\n| quintile | {HDR} |\n|---|---|---|---|')
            for k in range(1, 6): print(f'| Q{k} | {cells(S[S.q == k], col)} |')
            print()

# ----- the after-hours distance on the WHOLE universe (DawnFader's gate selects from every stock)
print('## 4 The distance from D\'s after-hours EWMA (dew25 = the 09:25 price / the EWMA − 1) on every gap, by rvol — the volatility stop + 15:30\n')
DB = [-np.inf, -0.2, -0.1, -0.05, 0, 0.05, 0.1, 0.2, 0.5, np.inf]
for side, sel in (('DOWN', A.gap <= -0.02), ('UP', A.gap >= 0.02)):
    for rl, rs in (('rv25 < 0.25', A.rv25 < 0.25), ('0.25 ≤ rv25 < 1', (A.rv25 >= 0.25) & (A.rv25 < 1)), ('rv25 ≥ 1', A.rv25 >= 1)):
        S = A[sel & rs].dropna(subset=['dew25'])
        print(f'**{side} gaps, {rl}** ({len(S):,})\n\n| dew25 | {HDR} |\n|---|---|---|---|')
        for a, b in zip(DB[:-1], DB[1:]):
            print(f'| [{a:+.0%}, {b:+.0%}) | {cells(S[(S.dew25 >= a) & (S.dew25 < b)], "r_vs")} |')
        print()
