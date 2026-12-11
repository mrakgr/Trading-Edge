#!/usr/bin/env python3
r"""§31 — the 8-K / 6-K take-private PROPOSAL book: events from the labels of edgar_proposal_8k.py, the tape, and (after
pr_fill_sim.py) the real-fill report. An event = new or revised proposal, whole company, a price (per share / per ADS USD, a
range's low end), the company's own filing (cik → listed common ticker), the first per issuer within 3 days. Overlap with
the 13D book (§29e: the same issuer within ±3 days) marks what the 8-K / 6-K adds. LONG, signal = acceptance + 30 s.
    cd research && python3 scripts/news/edgar_proposal_8k_book.py events
    python3 -u scripts/news/pr_fill_sim.py --side long --events data/news/edgar_llm/proposal_8k_events.parquet --types all \
        --cache data/news/pr_fill_prop8k --post 4400 --out data/news/pr_fill_prop8k/sim.parquet --delays 3
    python3 scripts/news/edgar_proposal_8k_book.py report > data/news/pr_fill_prop8k/report.md
"""
import os, sys
sys.argv_ = sys.argv[:]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
import edgar_events as EV
import pr_tape_report as R

EV.OUT = 'data/news/edgar_llm/proposal_8k_events_2024_26'
EVF = 'data/news/edgar_llm/proposal_8k_events.parquet'


def events():
    L = pd.read_parquet('data/news/edgar_llm/proposal_8k_haiku55/labels.parquet')
    I = pd.read_parquet('data/news/edgar_llm/proposal_8k_input.parquet', columns=['id', 'cik', 'form', 'acceptance_utc'])
    D = I.merge(L, on='id')
    P = D[D.acquisition_proposal.isin(['new_proposal', 'revised_proposal']) & D.whole_company.astype(bool) & D.price_per_share.gt(0)
          & D.price_unit.isin(['per_common_share_usd', 'per_ads_usd', 'range_low_given'])].copy()
    P['ticker'] = P.cik.map(EV.common_ticker(pd.read_parquet('data/news/edgar/universe.parquet')))
    P['acceptance_utc'] = pd.to_datetime(P.acceptance_utc, utc=True)
    P = P[P.ticker.notna()].sort_values(['cik', 'acceptance_utc'])
    keep, last = [], {}
    for r in P.itertuples():
        t0 = last.get(r.cik); keep.append(t0 is None or (r.acceptance_utc - t0).total_seconds() > 3 * 86400); last[r.cik] = r.acceptance_utc
    E = P[keep].reset_index(drop=True)
    E['id'] = 'p8k:' + E.id; E['first_utc'] = E.acceptance_utc; E['offer_px'] = E.price_per_share
    X = EV.tape(E[['id', 'ticker', 'first_utc']])
    D = E.merge(X, on='id', how='left')
    D = D[D.p_0.notna() & ~D.split_today.fillna(False).astype(bool)].reset_index(drop=True)
    D = D.merge(R.liquidity(), on=['ticker', 'day'], how='left')
    D = EV.drift(D, EV.stats_index())
    D['fast'] = (D.f_1800 / D.f_5 - 1).where((D.w_5 <= 60) & D.f_5.gt(0) & D.f_1800.gt(0))
    D['prem'] = D.offer_px / D.p_0 - 1
    D['sess'] = np.select([D.overnight.fillna(False).astype(bool), D.t0 < 34200, D.t0 < EV.RTH1], ['overnight', 'pre', 'rth'], 'post')
    D['event'] = 'take_private_proposal'
    T = pd.read_parquet('data/news/edgar13d/llm_events.parquet')[['ticker', 'acceptance_utc']]
    T['acceptance_utc'] = pd.to_datetime(T.acceptance_utc, utc=True)
    D['in_13d'] = [((T.ticker == r.ticker) & ((T.acceptance_utc - r.acceptance_utc).abs() <= pd.Timedelta(days=3))).any() for r in D.itertuples()]
    D['first_vs_13d'] = [np.nan if not r.in_13d else
                         ((T[(T.ticker == r.ticker) & ((T.acceptance_utc - r.acceptance_utc).abs() <= pd.Timedelta(days=3))].acceptance_utc - r.acceptance_utc).dt.total_seconds().min())
                         for r in D.itertuples()]
    D.to_parquet(EVF, index=False)
    print(f'{len(E)} events, {len(D)} with a tape; premium ≥ 10 % {(D.prem >= 0.1).sum()}; also a 13D event ±3 d: {D.in_13d.sum()}', file=sys.stderr)


def report():
    sys.argv = sys.argv[:1]
    exec(open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0], globals())
    E = pd.read_parquet(EVF)
    E['year'] = E.day.str[:4]
    E['prem_bin'] = pd.cut(E.prem, [-9, 0, 0.1, 0.25, 0.5, 99], labels=['≤ 0', '0-10%', '10-25%', '25-50%', '> 50%']).astype(str)
    E['src'] = np.where(~E.in_13d, '8-K/6-K only', np.where(E.first_vs_13d > 0, '8-K/6-K first', '13D first'))
    S = ld('data/news/pr_fill_prop8k/sim.parquet').merge(E[['id', 'prem', 'prem_bin', 'acquisition_proposal', 'year', 'src', 'form', 'offer_px']], on='id')
    r = pl_ib(S, 'take|500bp', 'step10 fb300', 'long'); S['p'] = r.ib.values; S['f'] = r.f.astype(bool).values

    def g(z):
        p = z.p[z.f]; s = p.sort_values(ascending=False)
        return pd.Series(dict(events=len(z), fills=int(z.f.sum()), usd=round(p.sum()), mean_pct=p.sum() / 5000 / max(len(p), 1) * 100,
                              PF=pf(p), PF_wo3=pf(s.iloc[3:]), win=(p > 0).mean() * 100))
    print('# §31 — take-private proposals in 8-K / 6-K: real fills (take ≤ +5 % / exit step10 fb300, IBKR fees, \\$5k, +30 min)\n')
    print(f'{len(E)} events with a tape; {len(S)} simulated.\n')
    print('## by premium\n'); print(S.groupby('prem_bin').apply(g, include_groups=False).round(2).to_markdown(), '\n')
    H = S[S.prem >= 0.1]
    print('## premium ≥ 10 %\n'); print(g(H).to_frame('all').T.round(2).to_markdown(), '\n')
    for by in ('year', 'src', 'form', 'sess', 'acquisition_proposal'):
        print(f'### by {by}\n'); print(H.groupby(by).apply(g, include_groups=False).round(2).to_markdown(), '\n')
    print('## per fill, premium ≥ 10 %\n')
    for z in H.sort_values('day').itertuples():
        print(f'- {z.day} {z.sess} {z.ticker} {z.form} {z.src} offer {z.offer_px:.2f} ({z.prem * 100:+.0f}%): ' + (f'\\${z.p:+,.0f}' if z.f else 'no fill'))


if __name__ == '__main__':
    globals()[sys.argv_[1]]()
