#!/usr/bin/env python3
r"""§30n — report for price_spike_scan.py: the minute-8 fade on price-action-only spikes, the \$5k-VWAP model (gross, before
fees and borrow), price ≥ \$1 at the entry. News vs no news, with / without the wave stop, by year and session.
    cd research && python3 scripts/news/price_spike_report.py > data/news/price_spike/report.md
"""
import glob
import numpy as np, pandas as pd

X = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob('data/news/price_spike/days/*.parquet'))], ignore_index=True)
X = X[X.columns[X.notna().any()]]
pf = lambda x: x[x > 0].sum() / -x[x < 0].sum() if (x < 0).any() else np.inf
YRS = (pd.to_datetime(X.day).max() - pd.to_datetime(X.day).min()).days / 365.25
F = X[X.p_in.notna() & X.p30.notna() & (X.p_in >= 1)].copy()
F['r'] = 1 - F.p30 / F.p_in
F['r_stop'] = np.where(F.p_stop.notna(), 1 - F.p_stop / F.p_in, F.r)
F['sess'] = np.where(F.t0 < 34200, 'pre', 'rth')
F['yr'] = F.day.str[:4]
F['grp'] = np.where(F.news, 'news (release ≤ 3 min before)', np.where(F.news_before, 'no news now, release earlier that day', 'no news that day'))


def row(g, c):
    x = g[c].dropna(); s = x.sort_values(ascending=False)
    return dict(n=len(x), per_yr=round(len(x) / YRS), mean=f'{x.mean():+.2%}', median=f'{x.median():+.2%}', win=f'{(x > 0).mean():.0%}',
                PF=round(pf(x), 2), PF_wo3=round(pf(s.iloc[3:]), 2), usd_yr=round(x.sum() * 5000 / YRS), worst=f'{x.min():+.1%}')


print(f'# §30n — the minute-8 fade on PRICE-ACTION spikes ({X.day.min()} → {X.day.max()}, {YRS:.1f} yrs; \\$5k-VWAP model, gross)\n')
print(f'- {len(X)} spikes ({len(X) / YRS:.0f} a year); a wave by minute 8 {X.wave.le(8).sum()} (not a fade); fades with a price '
      f'{len(F)} at ≥ \\$1; news-tagged {F.news.mean():.0%} of them; wave stop present {F.stop_k.notna().mean():.0%}\n')
rows = []
for nm, g in [('all', F)] + list(F.groupby('grp')):
    for c, lab in (('r', 'no stop'), ('r_stop', 'wave stop')):
        rows.append(dict(set=nm, stop=lab, **row(g, c)))
print(pd.DataFrame(rows).to_markdown(index=False), '\n')
print('## by year and session (wave stop)\n')
rows = []
for (grp, k), g in F.groupby([F.news.map({True: 'news', False: 'no news'}), 'yr']):
    rows.append(dict(set=grp, key=k, **row(g, 'r_stop')))
for (grp, k), g in F.groupby([F.news.map({True: 'news', False: 'no news'}), 'sess']):
    rows.append(dict(set=grp, key=k, **row(g, 'r_stop')))
print(pd.DataFrame(rows).to_markdown(index=False), '\n')
print('## no news, by spike size (high / previous close) and ADV (wave stop)\n')
nn = F[~F.news].copy(); nn['jump'] = pd.cut(nn.hi2 / nn.pcl - 1, [0.1, 0.15, 0.25, 0.5, 9], right=False)
nn['adv'] = pd.cut(nn.adv20_prior, [0, 1e6, 5e6, 20e6], right=False)
rows = [dict(key=f'jump {k}', **row(g, 'r_stop')) for k, g in nn.groupby('jump', observed=True)]
rows += [dict(key=f'adv {k}', **row(g, 'r_stop')) for k, g in nn.groupby('adv', observed=True)]
print(pd.DataFrame(rows).to_markdown(index=False))
F.to_parquet('data/news/price_spike/fades.parquet', index=False)
