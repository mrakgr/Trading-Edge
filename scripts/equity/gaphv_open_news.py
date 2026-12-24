#!/usr/bin/env python3
r"""GH-36 (2026-12-24, user: "we should look at the news … We also have to look into that for U0930") — the opening shorts by the
NEWS behind the gap. Releases: NewsWare 2023-09-08 … 2025-11-21 and Benzinga 2025-11-24 … 2026-11-27, small and liquid files
(data/news/pr_llm/{nw_,}full_input{,_liquid}.parquet), their Haiku 5.5 event types ({nw_,}full_haiku55{,_liquid}/part_*) and the
earnings pass's guidance ({nw_,}earnings_haiku55/facts.parquet). A trade's releases = the ticker's, from the previous trading
day's 16:00 to 09:25 on D (the decision). One category per trade, by priority: offering · guidance lowered · guidance raised ·
earnings (other) · M&A · FDA / clinical · reverse split / compliance · legal · business (contract, partnership, product) · other
release · NO release. Production exits (gaphv_open_prod.py).
    cd research && python3 scripts/equity/gaphv_open_news.py > data/equity/gaphv/open_news.md 2> logs/gaphv_open_news.log"""
import sys, glob, json, numpy as np, pandas as pd
sys.path.insert(0, 'scripts/equity')
from gaphv_open_prod import prod
R = []
for pre in ('nw_', ''):
    for liq in ('', '_liquid'):
        I = pd.read_parquet(f'data/news/pr_llm/{pre}full_input{liq}.parquet', columns=['id', 'ticker', 'day', 't0'])
        L = pd.concat([pd.read_parquet(p, columns=['id', 'event_type']) for p in sorted(glob.glob(f'data/news/pr_llm/{pre}full_haiku55{liq}/part_*.parquet'))])
        R.append(I.merge(L, on='id', how='left').assign(src='newsware' if pre else 'benzinga'))
R = pd.concat(R, ignore_index=True).drop_duplicates('id')
G = pd.concat([pd.read_parquet(f'data/news/pr_llm/{p}earnings_haiku55/facts.parquet', columns=['id', 'guidance']) for p in ('nw_', '')]).drop_duplicates('id')
R = R.merge(G, on='id', how='left'); R['day'] = R.day.astype(str)
P = prod()
E = pd.read_parquet('data/equity/gaphv/events.parquet'); F = pd.read_parquet('data/equity/gaphv/features.parquet')
X = P.merge(E[['ticker', 'd', 'rvpm', 'gap']], on=['ticker', 'd']).merge(F[['ticker', 'd', 'pm_volat', 'pm_rate', 'pm_pos']], on=['ticker', 'd'])
X['day'] = pd.to_datetime(X.d).dt.strftime('%Y-%m-%d')
X = X[(X.day >= '2023-09-08') & (X.day <= '2026-11-27')].reset_index(drop=True)
days = sorted(pd.read_parquet('data/equity/gapfader/census_1223/census.parquet', columns=['date']).date.astype(str).unique())
prev = dict(zip(days[1:], days[:-1]))
X['prev'] = X.day.map(prev)
# the U0930 score (GH-31's model, the +3 % gate)
M = json.load(open('data/equity/gaphv/open_rule_model.json'))['U0930']
Z = pd.DataFrame({'lrv': np.log(X.rvpm), 'lvol': np.log(X.pm_volat.clip(lower=1)), 'rate': X.pm_rate, 'pos': X.pm_pos})
X['pred'] = M['coef']['const'] + sum(M['coef'][f] * (Z[f].clip(*M['clip'][f]) - M['mu'][f]) / M['sd'][f] for f in M['features'])
OFF = {'offering_proposed', 'offering_priced', 'offering_closed', 'atm_or_equity_line', 'warrant_inducement_or_exercise', 'debt_or_convertible_financing'}
EARN = {'earnings_results', 'guidance_or_preliminary_results'}
MA = {'the_company_is_being_acquired', 'the_company_acquires_a_business_or_asset', 'merger_or_spac_combination'}
BIO = {'fda_or_regulatory_decision', 'clinical_trial_results'}
RSC = {'reverse_split', 'listing_compliance_or_delisting_notice'}
BIZ = {'contract_or_purchase_order', 'partnership_or_collaboration', 'product_launch_or_milestone'}
a = X[['ticker', 'day', 'prev']].reset_index().merge(R, on='ticker')
a = a[((a.day_y == a.prev) & (a.t0 >= 57600)) | ((a.day_y == a.day_x) & (a.t0 < 33900))]
def cat(g):
    ev = set(g.event_type.dropna()); gd = set(g.guidance.dropna())
    if ev & OFF: return 'offering'
    if 'lowered' in gd: return 'guidance lowered'
    if 'raised' in gd: return 'guidance raised'
    if ev & EARN: return 'earnings (other)'
    if ev & MA: return 'M&A'
    if ev & BIO: return 'FDA / clinical'
    if ev & RSC: return 'reverse split / compliance'
    if 'legal_or_investigation' in ev: return 'legal'
    if ev & BIZ: return 'business'
    return 'other release'
C = a.groupby('index').apply(cat)
X['news'] = C.reindex(X.index).fillna('NO release')
X['n_rel'] = a.groupby('index').size().reindex(X.index).fillna(0)
def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
def cell(x):
    if len(x) < 8: return f'({len(x)})'
    s = x.sort_values(ascending=False); return f'{len(x)} · {pf(x):.2f} ({pf(s.iloc[3:]):.2f}) · {x.mean():+.2f}'
ORDER = ['offering', 'guidance lowered', 'guidance raised', 'earnings (other)', 'M&A', 'FDA / clinical', 'reverse split / compliance', 'legal', 'business', 'other release', 'NO release']
print('# GH-36 The opening shorts by the news behind the gap (2023-09-08 … 2026-11-27)\n')
print('n · PF (w/o top 3) · per trade %, production exits\n')
for side, extra in (('U0930', ('+3 % gate', lambda S: S.pred >= 3)), ('D0930', ('rvol ≥ 1', lambda S: S.rvpm >= 1))):
    S = X[X.side == side]
    print(f'## {side}: {len(S):,} trades; with a release {(S.news != "NO release").mean():.0%}\n')
    print(f'| news | all | NewsWare era | Benzinga era | {extra[0]} | median rvol | median gap |\n|---|---|---|---|---|---|---|')
    for c in ORDER:
        m = S.news == c
        if m.sum() == 0: continue
        print(f'| {c} | {cell(S[m].r_prod)} | {cell(S[m & (S.day <= "2025-11-21")].r_prod)} | {cell(S[m & (S.day > "2025-11-21")].r_prod)} | '
              f'{cell(S[m & extra[1](S)].r_prod)} | {S[m].rvpm.median():.2f} | {100 * S[m].gap.median():+.1f} % |')
    print(f'| **all** | {cell(S.r_prod)} | {cell(S[S.day <= "2025-11-21"].r_prod)} | {cell(S[S.day > "2025-11-21"].r_prod)} | {cell(S[extra[1](S)].r_prod)} | | |\n')
X[['ticker', 'd', 'side', 'r_prod', 'news', 'n_rel', 'rvpm', 'gap', 'pred']].to_parquet('data/equity/gaphv/open_news.parquet', index=False)
