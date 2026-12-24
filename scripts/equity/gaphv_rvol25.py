#!/usr/bin/env python3
r"""GH-46 (2026-12-24, user: "do the rvol fix") — the opening shorts' rules with rvol measured to the DECISION: rv25 = the premarket shares
04:00–09:25 (features.parquet pm_vol25) / the 60-session median volume, in place of the census rvol to 09:29:59 (past the 09:28 MOO cutoff).
GH-45's rules, earnings out by the Item 2.02 8-K (the whole history), production exits; each rule with rvpm vs with rv25:
  U0930  gap ≥ +2 %, rvol ≥ 0.5; the 4-feature score refit on 2016–20 with the rvol in question; ≥ +3 %
  D0930  gap ≤ −2 %, rvol ≥ 0.25; falling (pm trend ≤ −2.56 %), pm volat ≥ 10.9 bp, and one of pm volat > 57 bp · rvol > the falling book's
         2016–20 top-third cut · pm trend ≤ −5.8 %
The rv25 U0930 model → research/models/gapfader/gaphv_u0930_score.json (production models dir); the D0930 constants printed.
    cd research && python3 scripts/equity/gaphv_rvol25.py > data/equity/gaphv/rvol25.md 2> logs/gaphv_rvol25.log"""
import sys, json, numpy as np, pandas as pd
sys.path.insert(0, 'scripts/equity')
from gaphv_open_prod import prod
P = prod()
E = pd.read_parquet('data/equity/gaphv/events.parquet'); F = pd.read_parquet('data/equity/gaphv/features.parquet')
X = P.merge(E[['ticker', 'd', 'rvpm', 'vol60', 'gap']], on=['ticker', 'd']).merge(F[['ticker', 'd', 'pm_volat', 'pm_rate', 'pm_pos', 'pm_trend', 'pm_vol25']], on=['ticker', 'd'])
X['rv25'] = X.pm_vol25 / X.vol60; X['dd'] = pd.to_datetime(X.d); X['day'] = X.dd.dt.strftime('%Y-%m-%d')
K = pd.read_parquet('data/options/pead/earnings_md500k.parquet', columns=['ticker', 'accept_et']).drop_duplicates(); K['accept_et'] = pd.to_datetime(K.accept_et)
days = sorted(pd.read_parquet('data/equity/gapfader/census_1223/census.parquet', columns=['date']).date.astype(str).unique()); prev = dict(zip(days[1:], days[:-1]))
X['lo'] = pd.to_datetime(X.day.map(prev)) + pd.Timedelta(hours=16); X['hi'] = X.dd + pd.Timedelta(hours=9, minutes=25)
j = X.reset_index()[['index', 'ticker', 'lo', 'hi']].merge(K, on='ticker'); j = j[(j.accept_et > j.lo) & (j.accept_et <= j.hi)]
X['earn'] = X.index.isin(j['index'])
def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
W = [('2016–20', lambda d: d <= '2020-12-31', 4.4), ('2021 … 09-04', lambda d: (d > '2020-12-31') & (d <= '2026-09-04'), 5.68), ('held out', lambda d: d > '2026-09-04', 0.30)]
def row(lab, S):
    return f'| {lab} | ' + ' | '.join((lambda x: f'{len(x)/y:.0f} · {pf(x):.2f} · {pf(x) - 1:+.2f} · {x.mean():+.2f}')(S[w(S.dd)].r_prod) for _, w, y in W) + ' |'
print('# GH-46 The opening shorts with rvol to the decision (09:25)\n\ntrades/yr · PF · PF − 1 · mean %; earnings out (8-K)\n')
print('| rule | ' + ' | '.join(n for n, _, _ in W) + ' |\n|---|---|---|---|')
FE0 = ['lrv', 'lvol', 'rate', 'pos']
out = {}
for rv in ('rvpm', 'rv25'):
    U = X[(X.side == 'U0930') & (X[rv] >= 0.5) & ~X.earn].dropna(subset=['pm_volat', 'pm_rate', 'pm_pos']).copy()
    U['lrv'] = np.log(U[rv]); U['lvol'] = np.log(U.pm_volat.clip(lower=1)); U['rate'] = U.pm_rate; U['pos'] = U.pm_pos
    tr = W[0][1](U.dd); lo, hi = U.r_prod[tr].quantile([0.01, 0.99]); cl = {f: U[f][tr].quantile([0.01, 0.99]).values for f in FE0}
    Zc = pd.DataFrame({f: U[f].clip(*cl[f]) for f in FE0}); mu, sd = Zc[tr].mean(), Zc[tr].std(); Z = (Zc - mu) / sd
    A = np.column_stack([np.ones(tr.sum()), Z[tr].values]); b, *_ = np.linalg.lstsq(A, U.r_prod[tr].clip(lo, hi).values, rcond=None)
    U['pred'] = b[0] + Z.values @ b[1:]
    print(row(f'U0930, rvol = {rv}, every trade', U)); print(row(f'**U0930, rvol = {rv}, score ≥ +3 %**', U[U.pred >= 3]))
    if rv == 'rv25':
        out['U0930'] = dict(features=['log rv25 (pm shares 04:00-09:25 / the 60-session median volume)', 'log pm_volat (bp, 30 s slots 08:55-09:25)',
                                      'pm_rate (traded seconds 08:55-09:25 / 1800)', 'pm_pos ((last - pm low) / (pm high - pm low), 04:00-09:25)'],
                            coef=dict(zip(['const'] + FE0, map(float, b))), clip={f: list(map(float, cl[f])) for f in FE0},
                            mu={f: float(mu[f]) for f in FE0}, sd={f: float(sd[f]) for f in FE0}, gate_pct=3.0,
                            fit='2016-08 … 2020, the production-exit return (GH-24), gross, %; earnings gaps (8-K) out', source='research GH-46')
for rv in ('rvpm', 'rv25'):
    D = X[(X.side == 'D0930') & (X[rv] >= 0.25) & ~X.earn].dropna(subset=['pm_volat', 'pm_trend']).copy()
    Bk = D[(D.pm_trend <= -0.0256) & (D.pm_volat >= 10.9)]
    cr = Bk[W[0][1](Bk.dd)][rv].quantile(2 / 3)
    R = Bk[(Bk.pm_volat > 57) | (Bk[rv] > cr) | (Bk.pm_trend <= -0.058)]
    print(row(f'D0930, rvol = {rv}, the falling book', Bk)); print(row(f'**D0930, rvol = {rv}, + one of three (rvol cut {cr:.2f})**', R))
    if rv == 'rv25': out['D0930'] = dict(rvol_floor=0.25, trend_max=-0.0256, volat_min=10.9, one_of=dict(volat_gt=57.0, rv25_gt=float(cr), trend_le=-0.058), source='research GH-46')
json.dump(out, open('models/gapfader/gaphv_open_rules.json', 'w'), indent=1)
print('\nwrote models/gapfader/gaphv_open_rules.json')
