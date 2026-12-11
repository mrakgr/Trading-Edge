#!/usr/bin/env python3
r"""§34 — the LONG-TERM drift after small-cap OFFERINGS, by the WARRANT terms (user 2026-12-11: "look more into warrants and
whether they have the same effect … issuing a lot of warrants at a deep discount instead of convertible bonds should have the
same effect … revisit it with the longer-term view … on companies that are cash starved"). Deals: §28g's 5,601 offering deals
2024-01 → 2026-11 (offering_deals_2024_26.parquet: the labelled warrants, exercise price, zero-price multiplier, reset,
cashless, shares outstanding, tradability), small caps (prior-20-day ADV < \$20M), one per issuer per 90 days. Drift and the
matched no-event control by drift_lib.add_drift (as §33: entry = the first close after the first filing, split-adjusted
closes +1..+120 trading days, x = minus the matched names' median). Groups:
  coverage   warrants / (shares + pre-funded) offered: none, < 50 %, 50-100 %, ≥ 100 %
  toxic      a price RESET (ratchet) or a ZERO-PRICE / alternative cashless exercise (JEM's kind)
  dilution   (shares + pre-funded + warrants) / shares outstanding stated
  repeat     another deal by the issuer in the 365 days before (cash-starved proxy)
Floating-price convertibles (§33) shown alongside.
    cd research && python3 scripts/news/edgar_offering_drift.py > data/news/edgar_llm/offering_drift.md 2> logs/news_offering_drift.log
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
import drift_lib as DL


def main():
    D = pd.read_parquet('data/news/edgar_llm/offering_deals_2024_26.parquet')
    D = D[D.ticker.notna() & (D.adv20_prior < 20e6)].copy()
    D['acc'] = pd.to_datetime(D.first_utc, utc=True).dt.tz_convert('America/New_York')
    D = D.sort_values(['ticker', 'acc'])
    keep, last, prior = [], {}, []
    hist = {}
    for r in D.itertuples():
        h = hist.setdefault(r.ticker, []); prior.append(sum((r.acc - a).days <= 365 for a in h)); h.append(r.acc)
        t0 = last.get(r.ticker); keep.append(t0 is None or (r.acc - t0).days >= 90)
        if keep[-1]: last[r.ticker] = r.acc
    D['n_prior_365'] = prior
    E = D[keep].reset_index(drop=True)
    CV = pd.read_parquet('data/news/edgar_llm/convertible_events.parquet')[['ticker', 'acc']]
    E = DL.add_drift(E, exclude_events=CV)
    off = E.shares.fillna(0) + E.pre_funded.fillna(0)
    E['cov'] = E.warrants.fillna(0) / off.where(off > 0)
    E['coverage'] = pd.cut(E['cov'].fillna(0), [-1, 0.001, 0.5, 0.999, 1e9], labels=['none', '< 50 %', '50-100 %', '≥ 100 %']).astype(str)
    E['toxic'] = (E.reset.astype(str).str.contains('reset') | E.cashless.astype(str).str.contains('zero|alternative') | E.zmult.fillna(0).gt(0))
    E['dil'] = (off + E.warrants.fillna(0)) / E.shares_out_stated.where(E.shares_out_stated > 0)
    E['dilution'] = pd.cut(E.dil, [0, 0.25, 0.5, 1, 1e9], labels=['< 25 %', '25-50 %', '50-100 %', '≥ 100 %']).astype(str)
    E['repeat'] = np.where(E.n_prior_365 > 0, 'repeat issuer', 'first in a year')
    E['disc'] = pd.cut(E.allin_discount, [-9, -0.3, -0.1, 9], labels=['≤ −30 %', '−30…−10 %', '> −10 %']).astype(str)
    E['year'] = E.entry_day.str[:4]
    E.to_parquet('data/news/edgar_llm/offering_drift_events.parquet', index=False)
    F = pd.read_parquet('data/news/edgar_llm/convertible_events.parquet')
    print('# §34 — long-term drift after small-cap offerings by warrant terms (median r / excess x vs matched names, %; dn = % down)\n')
    print('## all offerings vs the §33 floating convertibles\n')
    T = pd.concat([DL.summ(E).to_frame('offerings (all)').T, F.groupby('kind').apply(DL.summ, include_groups=False).rename(index=lambda k: f'convertible: {k}')])
    print(T.round(1).to_markdown(), '\n')
    for by in ('coverage', 'toxic', 'dilution', 'repeat', 'disc', 'tradability', 'year'):
        print(f'## by {by}\n'); print(E.groupby(by).apply(DL.summ, include_groups=False).round(1).to_markdown(), '\n')
    W = E[E.coverage.isin(['50-100 %', '≥ 100 %'])]
    print('## warrants ≥ 50 % coverage: toxic × repeat\n'); print(W.groupby(['toxic', 'repeat']).apply(DL.summ, include_groups=False).round(1).to_markdown(), '\n')
    print('## warrants ≥ 50 % coverage × dilution\n'); print(W.groupby('dilution').apply(DL.summ, include_groups=False).round(1).to_markdown(), '\n')


if __name__ == '__main__':
    main()
