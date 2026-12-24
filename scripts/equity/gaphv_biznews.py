#!/usr/bin/env python3
r"""GH-42 (2026-12-24, user: "move on to the business-news feature") — the BUSINESS-news gaps (a contract / purchase order, partnership,
product launch or milestone overnight; GH-36's tagging, 2023-09-08 … 2026-11-27) inside each side's FINAL rule, as a sizing tilt:
  U0930  pred ≥ +3 % (GH-31's model), no earnings gaps, no takeover target ('being acquired')
  D0930  rvol ≥ 0.25, no earnings gaps, pm volat ≥ its 2016–20 20th pct, 2 units when pm trend ≤ its 2016–20 20th pct (GH-38)
Business vs the rest by era and inside the score / feature bands; then units × 1 / 1.5 / 2 on the business gaps (and on an acquirer's).
Production exits; account: 1 unit = 15 %, ≤ 10 units a day.
    cd research && python3 scripts/equity/gaphv_biznews.py > data/equity/gaphv/biznews.md 2> logs/gaphv_biznews.log"""
import sys, glob, numpy as np, pandas as pd
N = pd.read_parquet('data/equity/gaphv/open_news.parquet'); N['dd'] = pd.to_datetime(N.d); N['day'] = N.dd.dt.strftime('%Y-%m-%d')
F = pd.read_parquet('data/equity/gaphv/features.parquet')[['ticker', 'd', 'pm_volat', 'pm_trend']]
N = N.merge(F, on=['ticker', 'd'], how='left')
# the M&A kind (GH-36's split): the takeover target out of U0930
R = []
for pre in ('nw_', ''):
    for liq in ('', '_liquid'):
        I = pd.read_parquet(f'data/news/pr_llm/{pre}full_input{liq}.parquet', columns=['id', 'ticker', 'day', 't0'])
        L = pd.concat([pd.read_parquet(p, columns=['id', 'event_type']) for p in sorted(glob.glob(f'data/news/pr_llm/{pre}full_haiku55{liq}/part_*.parquet'))])
        R.append(I.merge(L, on='id', how='left'))
R = pd.concat(R).drop_duplicates('id'); R['day'] = R.day.astype(str)
days = sorted(pd.read_parquet('data/equity/gapfader/census_1223/census.parquet', columns=['date']).date.astype(str).unique()); prev = dict(zip(days[1:], days[:-1]))
M = N[N.news == 'M&A'].copy(); M['prev'] = M.day.map(prev)
a = M.reset_index()[['index', 'ticker', 'day', 'prev']].merge(R, on='ticker'); a = a[((a.day_y == a.prev) & (a.t0 >= 57600)) | ((a.day_y == a.day_x) & (a.t0 < 33900))]
N['ma_kind'] = a.groupby('index').event_type.apply(lambda s: 'target' if 'the_company_is_being_acquired' in set(s) else ('merger' if 'merger_or_spac_combination' in set(s) else 'acquirer')).reindex(N.index)
EARN = {'earnings (other)', 'guidance raised', 'guidance lowered'}
# D0930's feature cuts on 2016–20 (the GH-38 frame)
src = open('scripts/equity/gaphv_d0930_lowrvol.py').read().split("def pf(x):")[0]
exec(src)                                              # X: every D0930 trade from rvol 0.1
X = X.merge(F, on=['ticker', 'd'], how='left'); D = X[(X.rvpm >= 0.25) & ~X.earn & (X.dd <= '2020-12-31')]
VQ, TQ = D.pm_volat.quantile(0.2), D.pm_trend.quantile(0.2)
U = N[(N.side == 'U0930') & (N.pred >= 3) & ~N.news.isin(EARN) & (N.ma_kind != 'target')].copy(); U['u0'] = 1.0
Dn = N[(N.side == 'D0930') & (N.rvpm >= 0.25) & ~N.news.isin(EARN) & (N.pm_volat >= VQ)].copy(); Dn['u0'] = np.where(Dn.pm_trend <= TQ, 2.0, 1.0)
def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
def cell(x):
    if len(x) < 8: return f'({len(x)})'
    s = x.sort_values(ascending=False); return f'{len(x)} · {pf(x):.2f} ({pf(s.iloc[3:]):.2f}) · {x.mean():+.2f}'
NW = lambda S: S.day <= '2025-11-21'
print('# GH-42 The business-news gaps inside the final rules (2023-09-08 … 2026-11-27)\n\nn · PF (w/o top 3) · mean %\n')
for side, S, band, bl in (('U0930 (pred ≥ 3 %, no earnings, no target)', U, lambda S: pd.qcut(S.pred, 3, labels=['score low', 'mid', 'high']), 'score third'),
                          ('D0930 (rvol ≥ 0.25, no earnings, volat ≥ Q1)', Dn, lambda S: pd.Series(np.where(S.pm_trend <= TQ, 'falling (2 units)', 'other'), index=S.index), 'trend')):
    print(f'## {side}: {len(S):,} trades\n\n| news | all | NewsWare era | Benzinga era |\n|---|---|---|---|')
    for lab, m in (('business', S.news == 'business'), ('M&A: acquirer', S.ma_kind == 'acquirer'), ('the rest', (S.news != 'business') & (S.ma_kind != 'acquirer'))):
        print(f'| {lab} | {cell(S[m].r_prod)} | {cell(S[m & NW(S)].r_prod)} | {cell(S[m & ~NW(S)].r_prod)} |')
    b = band(S)
    print(f'\n**by {bl}: business vs the rest (PF)**\n\n| {bl} | business | the rest |\n|---|---|---|')
    for k in pd.unique(b):
        print(f'| {k} | {cell(S[(b == k) & (S.news == "business")].r_prod)} | {cell(S[(b == k) & (S.news != "business")].r_prod)} |')
    print('\n**the tilt** (units × r PF · per unit % · Σ units × r %/yr · account %/yr · worst day %), NewsWare era / Benzinga era\n')
    print('| units on business | NewsWare era | Benzinga era |\n|---|---|---|')
    for t, acq in ((1, False), (1.5, False), (2, False), (2, True)):
        u = S.u0 * np.where((S.news == 'business') | ((S.ma_kind == 'acquirer') & acq), t, 1.0)
        cells = []
        for m, yrs in ((NW(S), 2.21), (~NW(S), 1.01)):
            T = S[m]; uu = u[m]; x = T.r_prod * uu
            tot = uu.groupby(T.d).transform('sum'); acc = 0.15 * uu * np.minimum(1, 10 / tot) * T.r_prod / 100
            cells.append(f'{pf(x):.2f} · {x.sum() / uu.sum():+.2f} · {x.sum() / yrs:+.0f} · {100 * acc.sum() / yrs:+.0f} · {100 * acc.groupby(T.d).sum().min():+.1f}')
        print(f'| × {t:g}{" (+ acquirers)" if acq else ""} | ' + ' | '.join(cells) + ' |')
    print()
