#!/usr/bin/env python3
r"""§27d — the DEEP-DISCOUNT OFFERING-DAY guard for FlushFader over 3 years (user 2026-12-13, after the registration veto
was set aside: "Yes" to testing it on the NewsWare years). §27 part 2 saw it on 11 trips in nine months (PF 0.28 at an
effective discount ≤ −30 % within 1 day); the NewsWare labels (§36) extend the event set to 2023-09.

Events: every offering_priced release, all liquidity tiers, in both eras — NewsWare 2023-09-05 → 2025-11-21
(pr_study_nw + nw_full_haiku55*, t0 = NewsWare receipt) and Benzinga 2025-11-24 → (pr_study + full_haiku55*).
Effective discount as pr_dilution.py: price = offering_price_per_share_usd; shares = offering_shares (else proceeds /
price); new shares = shares + warrants × the gated zero-price multiplier; eff_price = price × shares / new shares;
eff_discount = eff_price / p_0 − 1 (p_0 = the last trade before the release).
Book: the production FlushFader book as §27c (V2-49 + retail gate, 28,953 trades 2020-01 → 2026-08; r with the maker
credit, sr = r × multiplier, % eq = 15 × Σ sr). A trade is FLAGGED when an offering of the issuer (same ticker) was
released STRICTLY BEFORE the entry second and within W days of it. Test window = the event coverage: 2023-09-05 → 2026-08.

    cd research && python3 scripts/news/offerday_guard.py > data/news/dilution/offerday_guard.md 2> logs/news_offerday_guard.log
"""
import glob
import numpy as np, pandas as pd

BOOK = 'data/flushfaderv2/rshare153_apply/flushfaderv2_reference_book.parquet'
ERAS = [('newsware', 'data/news/pr_study_nw', 'data/news/pr_llm/nw_full_haiku55*/part_*.parquet'),
        ('benzinga', 'data/news/pr_study', 'data/news/pr_llm/full_haiku55*/part_*.parquet')]
TIERS = ('llm_tape_events.parquet', 'llm_tape_events_20_100.parquet', 'llm_tape_events_100plus.parquet')
COLS = ['id', 'offering_gross_proceeds_usd', 'offering_price_per_share_usd', 'offering_shares', 'warrants_offered',
        'zero_price_shares_per_warrant']
rng = np.random.default_rng(20261213)


def events():
    out = []
    for era, study, facts in ERAS:
        E = pd.concat([pd.read_parquet(f'{study}/{t}') for t in TIERS], ignore_index=True)
        E = E[E.event == 'offering_priced'].copy(); E['id'] = E.id.astype(str)
        F = pd.concat([pd.read_parquet(f, columns=COLS) for f in sorted(glob.glob(facts))]); F['id'] = F.id.astype(str)
        E = E.drop(columns=[c for c in COLS if c != 'id' and c in E.columns]).merge(F.drop_duplicates('id'), on='id', how='left')
        E['era'] = era
        out.append(E)
    E = pd.concat(out, ignore_index=True)
    px = E.offering_price_per_share_usd.where(E.offering_price_per_share_usd > 0)
    sh = E.offering_shares.where(E.offering_shares > 0)
    sh = sh.where(sh.notna(), E.offering_gross_proceeds_usd / px)
    new = sh + E.warrants_offered.fillna(0) * E.zero_price_shares_per_warrant.fillna(0)
    E['discount'] = px / E.p_0 - 1
    E['eff_discount'] = (px * sh / new) / E.p_0 - 1
    E['t_rel'] = pd.to_datetime(E.day) + pd.to_timedelta(E.t0, unit='s')       # session time: ≥ the true release instant
    return E[['era', 'id', 'ticker', 'day', 't_rel', 'sess', 'title', 'discount', 'eff_discount']]


def pf(x):
    w, l = x[x > 0].sum(), -x[x < 0].sum()
    return round(w / l, 2) if l > 0 else np.inf


E = events()
T = pd.read_parquet(BOOK)
T['trade_date'] = pd.to_datetime(T.trade_date)
T['entry_dt'] = T.trade_date + pd.to_timedelta(T.entry_sec, unit='s')
T['r'] = T.ret_exit + 2 * 0.001 / T.entry_px
T['sr'] = T.r * T.multiplier
T['year'] = T.trade_date.dt.year
T = T[(T.trade_date >= '2023-09-05')].reset_index(drop=True)
T['key'] = np.arange(len(T))
lo_book, hi_book = T.trade_date.min().date(), T.trade_date.max().date()

# the most recent offering of each discount class strictly before the entry
CLS = {'eff ≤ −50 %': E.eff_discount <= -0.5, 'eff ≤ −30 %': E.eff_discount <= -0.3, 'eff −30 … −10 %': E.eff_discount.between(-0.3, -0.1, inclusive='right'),
       'eff > −10 % (mild)': E.eff_discount > -0.1, 'any priced offering': pd.Series(True, index=E.index),
       'discount unknown': E.eff_discount.isna()}
for nm, msk in CLS.items():
    x = pd.merge_asof(T[['key', 'symbol', 'entry_dt']].sort_values('entry_dt'),
                      E[msk][['ticker', 't_rel']].rename(columns={'ticker': 'symbol'}).sort_values('t_rel'),
                      left_on='entry_dt', right_on='t_rel', by='symbol', allow_exact_matches=False, direction='backward')
    T = T.merge(x.assign(**{f'age|{nm}': (x.entry_dt - x.t_rel).dt.total_seconds() / 86400})[['key', f'age|{nm}']], on='key')

N, eq0 = len(T), 15 * T.sr.sum()
print('# §27d The deep-discount OFFERING-DAY guard for FlushFader, 2023-09 → 2026-08\n')
print(f'{len(E):,} priced offerings ({E.era.value_counts().to_dict()}), effective discount known for {E.eff_discount.notna().mean():.0%}; '
      f'production book {lo_book} → {hi_book}: {N:,} trades, PF {pf(T.r)}, sized PF {pf(T.sr)}, % eq {eq0:,.0f}.\n')
print('A trade is flagged when the issuer\'s offering (of the class) was released before the entry second and ≤ W days before it.\n')
rows = []
for nm in CLS:
    for W in (1, 3, 7):
        f = T[f'age|{nm}'] <= W
        if f.sum() == 0: continue
        nul = [15 * T.sr.drop(rng.choice(N, f.sum(), replace=False)).sum() - eq0 for _ in range(400)]
        d_eq = 15 * T.sr[~f].sum() - eq0
        yrs = T[f].groupby('year').r.apply(pf)
        worse = sum(pf(T[f & (T.year == y)].r) < pf(T[~f & (T.year == y)].r) for y in yrs.index)
        rows.append(dict(cls=nm, W=f'{W} d', trades=int(f.sum()), PF=pf(T.r[f]), PF_rest=pf(T.r[~f]), sized_PF=pf(T.sr[f]),
                         mean=f'{T.r[f].mean() * 100:+.1f}%', d_eq_if_vetoed=round(d_eq), null_pct=f'{(np.array(nul) < d_eq).mean() * 100:.0f}',
                         by_year=' / '.join(f'{y}: {v} ({int((f & (T.year == y)).sum())})' for y, v in yrs.items()),
                         worse_years=f'{worse}/{len(yrs)}'))
print(pd.DataFrame(rows).to_markdown(index=False), '\n')
print('null_pct: the veto\'s Δ % eq against removing the same number of random trades (high = better than random).\n')
f = T['age|eff ≤ −30 %'] <= 1
cols = ['trade_date', 'symbol', 'entry_px', 'r', 'sr']
print('## The trades within 1 day of an effective discount ≤ −30 %\n')
z = T[f][['key'] + cols + ['age|eff ≤ −30 %']].copy()
z['r'] = (z.r * 100).round(1); z['sr'] = (z.sr * 100).round(1)
print(z.drop(columns='key').to_markdown(index=False))
