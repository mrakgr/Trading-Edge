#!/usr/bin/env python3
r"""§34g — WHY the death-spiral names squeeze: SHORT CROWDING (user 2026-12-11: "test the short interest idea" + "I thought you'd
use IBKR borrow data as a negative. Maybe add that as a separate feature?"). Events: §34c's 642 (floating convertibles +
toxic-warrant offerings), ALL of them (borrowable or not); entry = the next regular open after the filing (P0).
OUTCOMES over 20 trading days (daily closes, split-adjusted): SQUEEZE = a close ≥ P0 × 1.3 at any point; r20 = the close +20
/ P0 − 1 (a short gains when < 0).
FEATURES (knowable at the entry):
  FINRA short interest (Massive, data/short_interest/si_2023-11-01_2026-11-30.parquet): the latest settlement published before
  the entry (settlement + 10 calendar days ≤ the entry day): days_to_cover, SI / ADV-shares, the SI change vs the snapshot before.
  IBKR borrow (the cached IBorrowDesk series): the fee on the day before the entry, the shares AVAILABLE / FINRA ADV-shares,
  and the availability change over the 10 trading days before (depletion).
    cd research && python3 scripts/news/edgar_deathspiral_crowding.py > data/news/edgar_llm/deathspiral_crowding.md 2> logs/news_deathspiral_crowding.log
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
from edgar_deathspiral_path import load_series, prices

H = 20


def main():
    C = pd.read_parquet('data/news/edgar_llm/convertible_events.parquet'); C = C[C.kind == 'floating'].assign(family='floating convertible')
    W = pd.read_parquet('data/news/edgar_llm/offering_drift_events.parquet'); W = W[W.toxic].assign(family='toxic warrants')
    E = pd.concat([C[['ticker', 'acc', 'entry_day', 'family']], W[['ticker', 'acc', 'entry_day', 'family']]], ignore_index=True)
    S = pd.concat([pd.read_parquet(f'data/borrow_ibkr/signals_file_{n}.parquet') for n in ('convertible_signals', 'toxicwarrant_signals')])
    S['entry_day'] = pd.to_datetime(S.date).dt.strftime('%Y-%m-%d')
    E = E.merge(S[['ticker', 'entry_day', 'req', 'how']].drop_duplicates(['ticker', 'entry_day']), on=['ticker', 'entry_day'], how='left')
    paid, free = load_series()
    Px = prices(); days = sorted(Px.day.unique()); pos = {d: i for i, d in enumerate(days)}
    O = Px.pivot(index='day', columns='ticker', values='open_px'); Cl = Px.pivot(index='day', columns='ticker', values='close_px')
    sp = pd.read_csv('data/splits.csv', usecols=['ticker', 'execution_date', 'split_ratio']).query('split_ratio > 0')
    spl = {t: g.sort_values('execution_date')[['execution_date', 'split_ratio']].values for t, g in sp.groupby('ticker')}
    SI = pd.read_parquet('data/short_interest/si_2023-11-01_2026-11-30.parquet', columns=['ticker', 'settlement_date', 'short_interest', 'avg_daily_volume', 'days_to_cover'])
    SI['pub'] = (pd.to_datetime(SI.settlement_date) + pd.Timedelta(days=10)).dt.strftime('%Y-%m-%d')
    SI = SI.sort_values(['ticker', 'settlement_date']); SI['si_prev'] = SI.groupby('ticker').short_interest.shift()
    SIg = {t: g for t, g in SI.groupby('ticker')}
    rows = []
    for r in E.itertuples():
        if r.ticker not in Cl.columns: continue
        a = r.acc; d = a.strftime('%Y-%m-%d')
        pre_open = a.hour < 9 or (a.hour == 9 and a.minute < 30)
        i0 = pos[d] if (pre_open and d in pos) else int(np.searchsorted(days, d, side='right'))
        if i0 + H >= len(days) or i0 < 11: continue
        p0 = O.at[days[i0], r.ticker]
        if not (p0 > 0): continue
        m, path = 1.0, []
        for k in range(H + 1):
            dd = days[i0 + k]
            for x, q in spl.get(r.ticker, []):
                if x == dd and k > 0: m *= q
            c = Cl.at[dd, r.ticker]; path.append(c * m if c == c else np.nan)
        path = np.array(path)
        if np.isnan(path[-1]): continue
        o = dict(ticker=r.ticker, family=r.family, i0=i0, year=days[i0][:4], squeeze=bool(np.nanmax(path[1:]) >= p0 * 1.3), r20=path[-1] / p0 - 1,
                 maxup=np.nanmax(path[1:]) / p0 - 1)
        g = SIg.get(r.ticker)
        if g is not None:
            g = g[g.pub <= days[i0]]
            if len(g):
                x = g.iloc[-1]
                o.update(dtc=x.days_to_cover, si_adv=x.short_interest / x.avg_daily_volume if x.avg_daily_volume else np.nan,
                         si_chg=x.short_interest / x.si_prev - 1 if x.si_prev and x.si_prev == x.si_prev else np.nan, adv_sh=x.avg_daily_volume)
        ser = (free if str(r.how).startswith('free') else paid).get(str(r.req).upper(), {})
        f1 = ser.get(days[i0 - 1]); f10 = ser.get(days[i0 - 11])
        if f1 and f1[0] is not None:
            o['fee'] = f1[0]; o['avail'] = f1[1]
            if o.get('adv_sh'): o['avail_adv'] = f1[1] / o['adv_sh']
            if f10 and f10[1]: o['avail_chg'] = f1[1] / f10[1] - 1 if f10[1] > 0 else np.nan
        rows.append(o)
    X = pd.DataFrame(rows)
    X.to_parquet('data/news/edgar_llm/deathspiral_crowding.parquet', index=False)

    def summ(g):
        return pd.Series(dict(n=len(g), squeeze_pct=g['squeeze'].mean() * 100, r20_med=g.r20.median() * 100, r20_mean=g.r20.mean() * 100,
                              short_win=(g.r20 < 0).mean() * 100))
    print('# §34g — squeezes vs short crowding (FINRA short interest, IBKR borrow), 20 trading days after the next-open entry\n')
    print(f'{len(X)} events; with SI {X.dtc.notna().sum()}, with an IBKR fee {X.fee.notna().sum()}.\n')
    print(X.groupby('family').apply(summ, include_groups=False).round(1).to_markdown(), '\n')
    feats = [('dtc', 'FINRA days to cover'), ('si_adv', 'FINRA SI / ADV shares'), ('si_chg', 'FINRA SI change vs the prior snapshot'),
             ('fee', 'IBKR fee %/yr (day before)'), ('avail_adv', 'IBKR shares available / ADV shares'), ('avail_chg', 'IBKR availability change, 10 d')]
    for col, nm in feats:
        Y = X[X[col].notna()].copy()
        Y['bin'] = pd.qcut(Y[col].rank(method='first'), 3, labels=['low third', 'middle third', 'high third'])
        print(f'## {nm} (terciles; cut points {Y[col].quantile(1/3):.3g} / {Y[col].quantile(2/3):.3g})\n')
        T = Y.groupby(['family', 'bin'], observed=True).apply(summ, include_groups=False)
        print(T.round(1).to_markdown(), '\n')


if __name__ == '__main__':
    main()
