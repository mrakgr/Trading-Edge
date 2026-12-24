#!/usr/bin/env python3
r"""GH-37 (2026-12-24, user: "We'll filter out the earnings gaps … What would we get on rvol >= 0.1? … at around a 0.3 pf1 we'd need around 33
of these trades per day to saturate the system") — D0930 down to rvol_pm 0.1 (the events rebuilt with GAPHV_D0930_RVOL=0.1), production
exits (gaphv_open_prod.py), by rvol band, with and without the EARNINGS gaps (an Item 2.02 8-K accepted in (D−1 16:00, D 09:25],
data/options/pead/earnings_md500k.parquet — the whole history; the file ends 2026-11-10). Each band valued as L2 would size it: units
= the band's PF − 1 (fit on 2016–20, ≥ 0), $ a year per unit of $1 = units × Σ r.
    cd research && python3 scripts/equity/gaphv_d0930_lowrvol.py > data/equity/gaphv/d0930_lowrvol.md 2> logs/gaphv_d0930_lowrvol.log"""
import sys, numpy as np, pandas as pd
sys.path.insert(0, 'scripts/equity')
from gaphv_open_prod import prod
P = prod(); P = P[P.side == 'D0930']
E = pd.read_parquet('data/equity/gaphv/events.parquet')
X = P.merge(E[['ticker', 'd', 'rvpm', 'gap']], on=['ticker', 'd']); X['dd'] = pd.to_datetime(X.d); X['day'] = X.dd.dt.strftime('%Y-%m-%d')
K = pd.read_parquet('data/options/pead/earnings_md500k.parquet', columns=['ticker', 'accept_et']).drop_duplicates(); K['accept_et'] = pd.to_datetime(K.accept_et)
days = sorted(pd.read_parquet('data/equity/gapfader/census_1223/census.parquet', columns=['date']).date.astype(str).unique()); prev = dict(zip(days[1:], days[:-1]))
X['lo'] = pd.to_datetime(X.day.map(prev)) + pd.Timedelta(hours=16); X['hi'] = X.dd + pd.Timedelta(hours=9, minutes=25)
j = X.reset_index()[['index', 'ticker', 'lo', 'hi']].merge(K, on='ticker'); j = j[(j.accept_et > j.lo) & (j.accept_et <= j.hi)]
X['earn'] = X.index.isin(j['index'])
def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
W = [('2016–20', X.dd <= '2020-12-31', 4.4), ('2021 … 09-04', (X.dd > '2020-12-31') & (X.dd <= '2026-09-04'), 5.68), ('held out', X.dd > '2026-09-04', 0.30)]
B = [(0.1, 0.15), (0.15, 0.25), (0.25, 0.5), (0.5, 1), (1, 2), (2, 1e9)]
bl = lambda a, b: f'≥ {a:g}' if b > 1e8 else f'{a:g}–{b:g}'
print('# GH-37 D0930 down to rvol 0.1, with and without the earnings gaps (production exits)\n')
print(f'{len(X):,} trades; an earnings 8-K overnight {X.earn.mean():.0%} (the 8-K file ends 2026-11-10)\n')
for lab, S in (('all gap-downs', X), ('NO earnings', X[~X.earn])):
    print(f'## {lab}\n\ntrades/yr · PF (w/o top 3) · mean % · PF−1 units (2016–20) · units × Σr a year (2021 … 09-04)\n')
    print('| rvol | ' + ' | '.join(n for n, _, _ in W) + ' | units | value/yr 2021… |\n|---|---|---|---|---|---|')
    for a, b in B:
        m = (S.rvpm >= a) & (S.rvpm < b); cells = []
        for _, w, yrs in W:
            x = S[m & w[S.index]].r_prod; s = x.sort_values(ascending=False)
            cells.append(f'{len(x)/yrs:.0f} · {pf(x):.2f} ({pf(s.iloc[3:]):.2f}) · {x.mean():+.2f}' if len(x) > 20 else f'({len(x)})')
        u = max(0.0, pf(S[m & W[0][1][S.index]].r_prod) - 1)
        val = u * S[m & W[1][1][S.index]].r_prod.sum() / W[1][2]
        print(f'| {bl(a, b)} | ' + ' | '.join(cells) + f' | {u:.2f} | {val:+.0f} |')
    for fl in (0.1, 0.25, 0.5, 1):
        m = S.rvpm >= fl
        print(f'| **floor {fl:g}** | ' + ' | '.join((lambda x: f'{len(x)/yrs:.0f} · {pf(x):.2f} · {x.mean():+.2f}')(S[m & w[S.index]].r_prod) for _, w, yrs in W) + ' | | |')
    print()
