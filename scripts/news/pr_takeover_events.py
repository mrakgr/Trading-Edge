#!/usr/bin/env python3
r"""News §39 — CASH TAKEOVER announcements (the target's long), both eras (user 2026-12-13: "Let's not forget the cash offer
longs from the Benzinga book, we need to verify those in the Newsware book as well"). §20 built the set inline from the
multi-ticker pass only; this script builds it from BOTH label sets, so it is written down:

  single-ticker  the main Haiku pass (event_type the_company_is_being_acquired, acquisition_price_per_share_usd stated,
                 agreement_status definitive_or_signed) on the tape rows of every ADV tier (llm_tape_events*.parquet).
                 The schema has no consideration field: a stated per-share price is almost always a cash price (stock
                 deals state an exchange ratio).
  multi-ticker   pr_llm_multi_batch.py (role target_being_acquired, consideration cash, definitive_or_signed, a price)
                 on the raw tape rows of 2-5-ticker releases (pr_study*/events).
  then           follow-up titles out (results, litigation, go-shop, tender commencement, closing, votes);
                 premium = deal / p_0 − 1 ≥ 10 % (p_0 = the last trade before the release; drops follow-ups after the
                 stock already repriced); law-firm / litigation / "fair deal" spam out; the FIRST release per target
                 (no earlier qualifying release in the previous 60 days); gap LEFT at +5 s = deal / f_5 − 1.
Writes the events in the llm_tape_events shape (event = 'cash_takeover') for pr_fill_sim.py --side long.
    cd research && python3 scripts/news/pr_takeover_events.py --era bz|nw > data/news/pr_study[_nw]/takeover.md
"""
import argparse, glob, json, sys
sys.path.insert(0, 'scripts/news')
import numpy as np, pandas as pd
import pr_tape_report as R

ap = argparse.ArgumentParser(); ap.add_argument('--era', choices=['bz', 'nw'], required=True); a = ap.parse_args()
STUDY = 'data/news/pr_study_nw' if a.era == 'nw' else 'data/news/pr_study'
LAB = 'nw_full_haiku55' if a.era == 'nw' else 'full_haiku55'
MULTI = 'data/news/pr_llm/nw_multi_haiku55/facts.parquet' if a.era == 'nw' else 'data/news/pr_llm/multi_haiku55/facts.parquet'
SPAM = (r'(?i)fair deal|investigat|shareholder alert|investor alert|law firm|class action|halper sadeh|ademi|monteverde|'
        r'brodsky|kahn swick|rowley|levi & korsinsky|rigrodsky|juan monteverde|attention .* shareholders|deadline|lawsuit|'
        r'encourages .* shareholders|on behalf of')
# follow-ups of an earlier deal, not the announcement (an AMENDED / revised price is kept: a raised bid is news)
FOLLOW = (r'(?i)results|quarter|litigation|court|expiration|go-shop|commence|complet|closing of|closes|approv|vote|'
          r'special meeting|remind|proxy|files|extends|update on|receipt of')

# ---- single-ticker
T = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f'{STUDY}/llm_tape_events*.parquet'))], ignore_index=True)
T['id'] = T.id.astype(str)
F = pd.concat([pd.read_parquet(f, columns=['id', 'acquisition_price_per_share_usd', 'agreement_status'])
               for f in sorted(glob.glob(f'data/news/pr_llm/{LAB}*/part_*.parquet'))]).drop_duplicates('id')
F['id'] = F.id.astype(str)
T = T.drop(columns=[c for c in ('acquisition_price_per_share_usd', 'agreement_status') if c in T]).merge(F, on='id', how='left')
s1 = T[T.event_type.eq('the_company_is_being_acquired') & T.acquisition_price_per_share_usd.gt(0)
       & T.agreement_status.eq('definitive_or_signed')].copy()
s1['deal_px'] = s1.acquisition_price_per_share_usd; s1['src'] = 'single'

# ---- multi-ticker
ev = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f'{STUDY}/events/*.parquet'))], ignore_index=True)
ev = ev[ev.n_tickers.between(2, 5) & (ev.n_bars > 0) & ev.p_0.notna()]
ev['id'] = ev.id.astype(str)
M = pd.read_parquet(MULTI); M = M[M.result == 'succeeded']; M['id'] = M.id.astype(str)
M = M[(M.consideration == 'cash') & M.deal_price_per_share_usd.gt(0) & (M.agreement_status == 'definitive_or_signed')]
tgt = {}
for r in M.itertuples():
    try: tgt[r.id] = {x['ticker'] for x in json.loads(r.roles) if x['role'] == 'target_being_acquired'}
    except Exception: pass
ev = ev[ev.id.isin(tgt)]
ev = ev[[t in tgt[i] for i, t in zip(ev.id, ev.ticker)]].merge(M[['id', 'deal_price_per_share_usd']], on='id')
ev = ev.merge(R.liquidity(), on=['ticker', 'day'], how='left')
ev['sess'] = np.select([ev.overnight, ev.t0 < R.RTH0, ev.t0 < R.RTH1], ['overnight', 'pre', 'rth'], 'post')
ev['deal_px'] = ev.deal_price_per_share_usd; ev['src'] = 'multi'

# ---- combine
cols = list(dict.fromkeys([c for c in s1.columns if c in ev.columns] + ['deal_px', 'src', 'sess', 'adv20_prior']))
X = pd.concat([s1[[c for c in cols if c in s1]], ev[[c for c in cols if c in ev]]], ignore_index=True)
X['split_today'] = X.split_today.map(lambda v: str(v).lower() in ('true', '1', '1.0'))
X = X[~X.split_today & X.p_0.gt(0) & ~X.title.str.contains(SPAM, regex=True, na=False)
      & ~X.title.str.contains(FOLLOW, regex=True, na=False)]
X['premium'] = X.deal_px / X.p_0 - 1
n_all = len(X)
X = X[X.premium.between(0.10, 3.0)]
X['ts'] = pd.to_datetime(X.day) + pd.to_timedelta(X.t0, unit='s')
X = X.sort_values('ts').drop_duplicates('id')
keep, last = [], {}
for r in X.itertuples():                     # the FIRST qualifying release per target in 60 days
    p = last.get(r.ticker)
    keep.append(p is None or (r.ts - p).days > 60)
    if p is None or (r.ts - p).days > 60: last[r.ticker] = r.ts
X = X[keep].copy()
X['gap_left'] = X.deal_px / X.f_5 - 1
X['event'] = 'cash_takeover'
X['tier'] = pd.cut(X.adv20_prior, [0, 20e6, 100e6, np.inf], labels=['<$20M', '$20-100M', '>$100M'], right=False)
ok = (X.w_5 <= 60) & X.f_5.gt(0)
X['R30'] = (X.f_1800 / X.f_5 - 1).where(ok & X.f_1800.gt(0))
out = f'{STUDY}/takeover_events.parquet'
X.drop(columns=['ts']).to_parquet(out, index=False)
yrs = (pd.to_datetime(X.day).max() - pd.to_datetime(X.day).min()).days / 365.25

print(f'# Cash takeover announcements, {a.era} ({X.day.min()} → {X.day.max()}, {yrs:.1f} yrs)\n')
print(f'- {n_all} candidate rows after spam → {len(X)} first announcements with premium 10-300 % ({len(X) / yrs:.0f} a year); '
      f'sources {X.src.value_counts().to_dict()}; sessions {X.sess.value_counts().to_dict()}; tiers {X.tier.value_counts().to_dict()}')
print(f'- premium median {X.premium.median():+.1%}; share priced by +5 s median {((X.f_5 / X.p_0 - 1) / X.premium).median():.0%}; '
      f'gap left at +5 s median {X.gap_left.median():+.1%}\n')
g = X[X.sess != 'overnight']
print('| gap left at +5 s | n | tradeable (w_5 ≤ 60) | +30 min mean | median | win |')
print('|---|---|---|---|---|---|')
for lab, m in [('≤ 2 %', g.gap_left <= 0.02), ('2-5 %', g.gap_left.between(0.02, 0.05, inclusive='right')),
               ('5-10 %', g.gap_left.between(0.05, 0.10, inclusive='right')), ('≥ 10 %', g.gap_left > 0.10)]:
    x = g[m].R30.dropna()
    print(f'| {lab} | {int(m.sum())} | {len(x)} | {x.mean():+.1%} | {x.median():+.1%} | {(x > 0).mean():.0%} |' if len(x) else f'| {lab} | {int(m.sum())} | 0 | | | |')
print()
x = X.sort_values('gap_left', ascending=False)[['day', 'ticker', 'sess', 'tier', 'src', 'p_0', 'f_5', 'deal_px', 'premium', 'gap_left', 'R30', 'title']]
print(x.assign(title=x.title.str[:70]).head(25).to_markdown(index=False, floatfmt='.3f'))
