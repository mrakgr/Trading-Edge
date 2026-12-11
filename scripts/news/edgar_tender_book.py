#!/usr/bin/env python3
r"""§35 — the tender-offer / going-private book: events from edgar_tender.py's labels, the tape, and the premium left. An
EVENT = the first priced filing per subject company per 60 days with a cash price per share (per share / per ADS USD, a
range's low end), grouped by transaction × agreement; the subject must be a listed common stock. LONG, signal = acceptance +
30 s; tape / drift as edgar_events.py (fast = \$5k VWAP +5 s → +30 min; close / c5 from p_0); premium = price / p_0 − 1.
    cd research && python3 scripts/news/edgar_tender_book.py > data/news/edgar_tender/events.md 2> logs/news_edgar_tender_book.log
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
import edgar_events as EV
import pr_tape_report as R

EV.OUT = 'data/news/edgar_tender/events_2024_26'


def main():
    L = pd.read_parquet('data/news/edgar_tender/haiku55/labels.parquet')
    I = pd.read_parquet('data/news/edgar_tender/llm_input.parquet', columns=['id', 'form', 'acceptance_utc', 'subject_cik', 'subject'])
    D = I.merge(L, on='id')
    print(f'labels: {D.transaction.value_counts().to_dict()} | {D.agreement.value_counts().to_dict()}', file=sys.stderr)
    D = D[D.price_per_share.gt(0) & D.price_unit.isin(['per_common_share_usd', 'per_ads_usd', 'range_low_given'])].copy()
    D['ticker'] = D.subject_cik.map(EV.common_ticker(pd.read_parquet('data/news/edgar/universe.parquet')))
    D['acceptance_utc'] = pd.to_datetime(D.acceptance_utc, utc=True)
    D = D[D.ticker.notna()].sort_values(['subject_cik', 'acceptance_utc'])
    keep, last = [], {}
    for r in D.itertuples():
        t0 = last.get(r.subject_cik); keep.append(t0 is None or (r.acceptance_utc - t0).days >= 60)
        if keep[-1]: last[r.subject_cik] = r.acceptance_utc
    E = D[keep].reset_index(drop=True)
    E['id'] = 'tnd:' + E.id; E['first_utc'] = E.acceptance_utc; E['offer_px'] = E.price_per_share
    X = EV.tape(E[['id', 'ticker', 'first_utc']])
    T = E.merge(X, on='id', how='left')
    T = T[T.p_0.notna() & ~T.split_today.fillna(False).astype(bool)].reset_index(drop=True)
    T = T.merge(R.liquidity(), on=['ticker', 'day'], how='left')
    T = EV.drift(T, EV.stats_index())
    T['fast'] = (T.f_1800 / T.f_5 - 1).where((T.w_5 <= 60) & T.f_5.gt(0) & T.f_1800.gt(0))
    T['prem'] = T.offer_px / T.p_0 - 1
    T['sess'] = np.select([T.overnight.fillna(False).astype(bool), T.t0 < 34200, T.t0 < EV.RTH1], ['overnight', 'pre', 'rth'], 'post')
    T['event'] = 'tender'
    T['grp'] = T.transaction + ' / ' + T.agreement
    T['prem_bin'] = pd.cut(T.prem, [-9, 0, 0.05, 0.1, 0.25, 99], labels=['≤ 0', '0-5%', '5-10%', '10-25%', '> 25%']).astype(str)
    T.to_parquet('data/news/edgar_tender/events.parquet', index=False)

    def summ(g):
        f = g.fast.dropna(); s = f.sort_values(ascending=False)
        return pd.Series(dict(events=len(g), tradeable=len(f), fast_mean=f.mean() * 100, fast_med=f.median() * 100, fast_pf=EV.pf(f),
                              pf_wo3=EV.pf(s.iloc[3:]), close_med=g.m_close.median() * 100, close_win=(g.m_close > 0).mean() * 100,
                              c5_med=g.m_close5.median() * 100, prem_med=g.prem.median() * 100))
    print('# §35 — tender offers / going-private: the first priced filing per subject, LONG (\\$5k-VWAP model)\n')
    print(f'{len(T)} events with a tape.\n')
    for by in ('grp', 'stage', 'prem_bin', 'form'):
        print(f'## by {by}\n'); print(T.groupby(by).apply(summ, include_groups=False).round(2).to_markdown(), '\n')
    U = T[T.agreement == 'unsolicited_or_hostile']
    print('## unsolicited / hostile — per event\n')
    for r in U.sort_values('day').itertuples():
        print(f'- {r.day} {r.sess} {r.ticker} {r.form} {r.transaction} {r.stage} offer {r.offer_px:.2f} ({r.prem * 100:+.0f}%): fast '
              f'{r.fast * 100 if r.fast == r.fast else float("nan"):+.1f}% close {r.m_close * 100:+.1f}% — {r.summary[:100]}')


if __name__ == '__main__':
    main()
