#!/usr/bin/env python3
r"""Bankruptcy and delisting PRESS RELEASES as intraday shorts, held ≤ 60 min (user 2026-12-01: "holding my trades for at
most an hour"; "trading them off press releases rather than SEC filings").

Events: the single-ticker, non-ad releases of the PR × tape study with the LLM labels, all three liquidity files
(llm_tape_events.parquet < \$20M ADV, _20_100, _100plus; Benzinga's trial year 2025-11-24 → 2026-11-27).
  BK  bankruptcy: title or the LLM's own-words topic names Chapter 11 / Chapter 7 / bankruptcy / CCAA / creditor
      protection / receivership — minus emergence, court approval of a sale TO the company, "acquires … assets out of
      bankruptcy" (the buyer), and the law-firm ads.
  DL  the LLM's listing_compliance_or_delisting_notice, split by the title/topic: SUSPENSION/DETERMINATION (delisting
      decided, trading suspended, Form 25, hearing denied, voluntary delisting) vs NOTICE (bid price, equity, late filing
      — a deficiency with a cure period) vs REGAINED (compliance regained: a control).
Fill model (user 2026-11-21): every fill = the \$5k VWAP after the signal (f_x, needing \$5k within 60 s: w_x ≤ 60).
Entry f_5 (the release + 5 s: an LLM/keyword label's latency) → exits f_300 / f_1800 / f_3600. The SHORT's return
1 − exit / entry (+ = the short made money), no fees, no borrow yet.
CONTROL: every other non-ad single-ticker release in the same liquidity tier × session (the typical drift after a release).
Also: the bankruptcy press release vs the 8-K item 1.03 (EDGAR acceptance) — which comes first?

    cd research && python3 scripts/news/pr_bk_delist.py > data/news/pr_study/pr_bk_delist.md 2> logs/news_pr_bk_delist.log
"""
import re
import duckdb, numpy as np, pandas as pd

F = ['data/news/pr_study/llm_tape_events.parquet', 'data/news/pr_study/llm_tape_events_20_100.parquet',
     'data/news/pr_study/llm_tape_events_100plus.parquet']
cols = ['id', 'wire', 'title', 'ticker', 'day', 't0', 'overnight', 'sess', 'liq', 'adv20_prior', 'ad', 'event', 'topic_in_own_words',
        'other_event_types', 'p_m3600', 'p_0', 'p_5', 'f_5', 'w_5', 'f_300', 'w_300', 'f_1800', 'w_1800', 'f_3600', 'w_3600',
        'hi_3600', 'lo_3600']
E = pd.concat([pd.read_parquet(f, columns=cols).assign(src=f.split('/')[-1]) for f in F], ignore_index=True)
E = E.drop_duplicates('id')
E = E[E.ad != True].copy()   # overnight releases (20:00-04:00) enter at the 04:00 open: sess 'overnight'
E['txt'] = (E.title.fillna('') + ' || ' + E.topic_in_own_words.fillna('')).str.lower()

BK = r'chapter 11|chapter 7\b|bankrupt|\bccaa\b|creditor protection|receivership|restructuring support agreement'
BK_NOT = r'emerg|exits? chapter|completes? (its )?(chapter|reorgani)|acquir|purchase of .* assets|buy(s|ing)? .* assets|' \
         r'stalking horse bid(der)? for|successful bidder|investor alert|class action|law firm'
SUSP = r'suspen|delisting determination|determin(ation|ed) to delist|form 25|will be delisted|to delist|voluntar\w* delist|' \
       r'hearing panel (denied|determined)|panel determined|delisted from'
REGAIN = r'regain'
E['kind'] = ''
E.loc[E.txt.str.contains(BK) & ~E.txt.str.contains(BK_NOT), 'kind'] = 'BK bankruptcy (keywords)'
# The bankruptcy ANNOUNCEMENT located by the company's own 8-K item 1.03 (filed later — the release usually leads): the
# FIRST release of that ticker from 3 days before the 8-K's day up to its acceptance. Research labelling only: live, the
# LLM must recognise it from the text (titles are euphemistic: "strengthen capital structure", "strategic transaction").
_K = duckdb.connect().execute("""select ticker, day::varchar as kday, t0 as kt0 from read_parquet('data/news/pilot/events/*.parquet',
                                  union_by_name=true) where form like '8-K%' and items like '%1.03%'""").df()
_K['kday'] = pd.to_datetime(_K.kday)
_E = E[['id', 'ticker', 'day', 't0']].assign(d=pd.to_datetime(E.day)).merge(_K, on='ticker')
_E = _E[(_E.d >= _E.kday - pd.Timedelta(days=3)) & ((_E.d < _E.kday) | ((_E.d == _E.kday) & (_E.t0 <= _E.kt0)))]
_first = _E.sort_values(['d', 't0']).drop_duplicates(['ticker', 'kday']).id
E.loc[E.id.isin(_first), 'kind'] = 'BK bankruptcy (by the 8-K)'
dl = (E.event == 'listing_compliance_or_delisting_notice') & (E.kind == '')
E.loc[dl & E.txt.str.contains(REGAIN), 'kind'] = 'DL regained compliance (control)'
E.loc[dl & ~E.txt.str.contains(REGAIN) & E.txt.str.contains(SUSP), 'kind'] = 'DL suspension / delisting decided'
E.loc[dl & (E.kind == ''), 'kind'] = 'DL deficiency notice'

ok = E.f_5.notna() & (E.w_5 <= 60)
for x in (300, 1800, 3600):
    E[f's{x}'] = np.where(ok & E[f'f_{x}'].notna(), 1 - E[f'f_{x}'] / E.f_5, np.nan)
E['pre'] = E.p_0 / E.p_m3600 - 1
E['mfe'] = np.where(ok, 1 - E.lo_3600 / E.f_5, np.nan)     # best price for the short within the hour (lo after t0)
E['mae'] = np.where(ok, 1 - E.hi_3600 / E.f_5, np.nan)     # worst


def pf(x):
    x = x.dropna(); w = x[x > 0].sum(); l = -x[x < 0].sum(); return w / l if l > 0 else np.inf


def st(x):
    x = x.dropna()
    if not len(x): return dict(n=0)
    return dict(n=len(x), mean=f'{x.mean() * 100:+.2f}%', median=f'{x.median() * 100:+.2f}%', win=f'{(x > 0).mean() * 100:.0f}%',
                PF=round(pf(x), 2), PF_clip50=round(pf(x.clip(-.5, .5)), 2))


print('# Bankruptcy and delisting PRESS RELEASES as intraday shorts (≤ 60 min)\n')
print(f'{len(E):,} single-ticker non-ad releases (pre / regular / post), {E.day.min()} → {E.day.max()}. Short entry = the \\$5k VWAP from '
      'release + 5 s (filled within 60 s), exits the \\$5k VWAP from +5 / +30 / +60 min; + = the short made money. No fees, no borrow.\n')
print('| kind | releases | tickers | entry filled ≤ 60 s | overnight | pre | regular | post |\n|---|---|---|---|---|---|---|---|')
for k, g in E[E.kind != ''].groupby('kind'):
    print(f'| {k} | {len(g)} | {g.ticker.nunique()} | {(ok[g.index]).sum()} | {(g.sess == "overnight").sum()} | {(g.sess == "pre").sum()} | {(g.sess == "rth").sum()} | {(g.sess == "post").sum()} |')
print()
for k, g in E[E.kind != ''].groupby('kind'):
    print(f'## {k}\n')
    print(f'The hour before the release (not tradeable): median {g.pre.median() * 100:+.1f}%.\n')
    print(pd.DataFrame([dict(exit=lab, **st(g[c])) for c, lab in (('s300', '+5 min'), ('s1800', '+30 min'), ('s3600', '+60 min'))]).to_markdown(index=False), '\n')
    gg = g[ok[g.index]]
    if len(gg):
        print(f'Within the hour: best for the short (to the low) median {gg.mfe.median() * 100:+.1f}%, worst (to the high) median '
              f'{gg.mae.median() * 100:+.1f}%, p10 {gg.mae.quantile(.1) * 100:+.1f}%.\n')
    # the control: other releases in the same liquidity tier × session, weighted to this kind's mix
    C = E[(E.kind == '') & ok]
    mix = gg.groupby(['liq', 'sess']).size()
    cs = []
    for (lq, se), n in mix.items():
        c = C[(C.liq == lq) & (C.sess == se)].s3600.dropna()
        if len(c): cs.append(c.sample(min(len(c), n * 20), random_state=1, replace=len(c) < n * 20))
    if cs: print('CONTROL, other releases of the same liquidity × session mix, +60 min: ' + ', '.join(f'{k2} {v}' for k2, v in st(pd.concat(cs)).items()) + '\n')
    print('By session / liquidity (+60 min):\n')
    print(pd.DataFrame([dict(bucket=f'{a} / {b}', **st(h.s3600)) for (a, b), h in gg.groupby(['sess', 'liq'])]).to_markdown(index=False), '\n')
    print('The releases (+60 min short return; ✗ = no entry fill):\n')
    for r in g.sort_values('day').itertuples():
        v = '✗' if not ok[r.Index] else (f'{r.s3600 * 100:+.1f}%' if pd.notna(r.s3600) else 'n/a')
        print(f'- {r.day} {r.sess} {r.ticker} ({r.liq}) {v}: {r.title[:110]}')
    print()

# PR vs 8-K 1.03 timing
B = E[E.kind.str.startswith('BK')][['ticker', 'day', 't0', 'title']].copy()
con = duckdb.connect()
K = con.execute("""select ticker, day, t0 as t0_8k, accept_et from read_parquet('data/news/pilot/events/*.parquet', union_by_name=true)
                   where form like '8-K%' and items like '%1.03%'""").df()
K['day'] = pd.to_datetime(K.day).dt.strftime('%Y-%m-%d'); B['day'] = pd.to_datetime(B.day).dt.strftime('%Y-%m-%d')
J = B.merge(K, on=['ticker', 'day'])
print('## The press release vs the 8-K (item 1.03), same ticker, same day\n')
if len(J):
    J['lead_min'] = (J.t0_8k - J.t0) / 60
    print(f'{len(J)} pairs: the 8-K came AFTER the release in {(J.lead_min > 0).sum()}, same minute {(J.lead_min.abs() < 1).sum()}, '
          f'before {(J.lead_min < -1).sum()}; release lead median {J.lead_min.median():.0f} min, p25 {J.lead_min.quantile(.25):.0f}, '
          f'p75 {J.lead_min.quantile(.75):.0f}.\n')
    print(J[['ticker', 'day', 'lead_min', 'title']].assign(title=J.title.str[:80]).to_markdown(index=False), '\n')
E[E.kind != ''].drop(columns=['txt']).to_parquet('data/news/pr_study/pr_bk_delist_events.parquet', index=False)
