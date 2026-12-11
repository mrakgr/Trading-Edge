#!/usr/bin/env python3
r"""News — THE SUPPLY waiting to be sold into a run-up (user 2026-12-10: "put in some serious work into determining what
the actual supply of the shares waiting to be sold into these runups is"; JEM 12-03: \$0.24 registered, immediately
exercisable, cashless warrants for 8M shares against 0.66M before the deal, the stock at \$16-21).

From the 2026 filing deals (edgar_offerings.py --tag _2026: share count, pre-funded warrants, warrants, strike,
tradability, immediately exercisable, cashless, reset), per issuer and instant t, over the deals ACCEPTED BEFORE t in the
previous 180 days, every count and strike carried through the splits between the deal and t (data/splits.csv:
count × ratio, strike / ratio):
  itm       warrant shares with strike ≤ p_t  (in the money at the price at t)
  deep      warrant shares with strike ≤ 0.5 p_t
  deep_reg  … of deals whose securities are registered / freely tradable or immediately exercisable
  new30     shares + pre-funded warrants issued in the deals of the last 30 days
each / shares outstanding (Massive, the day before t; pr_dilution.shares_out, cached).
⚠ Left-censored: deals before 2026-01 are not in the labels — supply in Jan-Mar is understated. Exercises are not
tracked (a warrant exercised months ago still counts) — overstated with age; hence the 180-day window.

Applied to (1) the FlushFader reference trips 2026-01 → 08-21 and JEM's live 12-03 signals, crossed with the opening z10
(flushfader_open_z.py); (2) the 2026 offering deals at their own signal, crossed with the run-up (the short's drift).

    cd research && python3 scripts/news/edgar_supply.py > data/news/edgar_llm/supply.md 2> logs/news_edgar_supply.log
    (2026-12-11, 2024-01 → 2026-11 labels:) … --deals data/news/edgar_llm/offering_deals_2024_26.parquet --from 2024-07-01
        --tag _2024_26 > data/news/edgar_llm/supply_2024_26.md — trips from 2024-07 have a full 180-day window behind them.
"""
import argparse, json, os, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pr_tape_report as R
from pr_dilution import shares_out

WINDOW_D, NEW_D = 180, 30
SP = pd.read_csv('data/splits.csv', usecols=['ticker', 'execution_date', 'split_ratio'])
SPLITS = {t: g.sort_values('execution_date')[['execution_date', 'split_ratio']].values.tolist() for t, g in SP.groupby('ticker')}


def split_factor(t, d0, d1):
    """Π split_ratio over executions in (d0, d1] — how many shares one share at d0 has become by d1."""
    f = 1.0
    for ex, r in SPLITS.get(t, []):
        if d0 < ex <= d1: f *= r
    return f


def supply_at(D, ticker, t_et, p):
    """The supply measures for `ticker` at ET instant t_et and price p, from the deals accepted before t_et."""
    x = D[(D.ticker == ticker) & (D.sig_et < t_et) & (D.sig_et >= t_et - pd.Timedelta(days=WINDOW_D))]
    out = dict(itm=0.0, deep=0.0, deep_reg=0.0, new30=0.0, n_deals=len(x))
    d1 = t_et.strftime('%Y-%m-%d')
    for r in x.itertuples():
        f = split_factor(ticker, r.sig_et.strftime('%Y-%m-%d'), d1)
        w = (r.warrants if r.warrants == r.warrants else 0) * f
        k = r.wx / f if r.wx == r.wx else np.nan
        reg = (getattr(r, 'tradability', '') == 'registered_freely_tradable') or (getattr(r, 'immediate', '') == 'yes')
        if w > 0 and k == k:
            if k <= p: out['itm'] += w
            if k <= 0.5 * p:
                out['deep'] += w
                if reg: out['deep_reg'] += w
        if r.sig_et >= t_et - pd.Timedelta(days=NEW_D):
            sh = r.shares if r.shares == r.shares else 0
            pf_ = r.pre_funded if getattr(r, 'pre_funded', np.nan) == getattr(r, 'pre_funded', np.nan) else 0
            out['new30'] += (sh + pf_) * f
    return out


def pf(r):
    g, l = r[r > 0].sum(), -r[r < 0].sum()
    return np.inf if l == 0 else g / l


def attach(E, D, key):
    """E: rows with ticker, t_et, p, day → the supply measures / shares outstanding (asked only where there is supply)."""
    S = [supply_at(D, r.ticker, r.t_et, r.p) for r in E.itertuples()]
    E = pd.concat([E.reset_index(drop=True), pd.DataFrame(S)], axis=1)
    need = (E.itm > 0) | (E.new30 > 0)
    with ThreadPoolExecutor(8) as ex:
        so = list(ex.map(lambda r: shares_out(r[0], r[1], key), zip(E.ticker[need], E.day[need])))
    E['shares_out'] = np.nan
    E.loc[need, 'shares_out'] = [(x.get('sc') or x.get('w')) for x in so]
    for c in ('itm', 'deep', 'deep_reg', 'new30'):
        E[f'{c}_r'] = E[c] / E.shares_out
    return E


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--deals', default='data/news/edgar_llm/offering_deals_2026.parquet')
    ap.add_argument('--from', dest='lo', default='2026-01-01', help='the first FlushFader trip day')
    ap.add_argument('--tag', default='_2026')
    A = ap.parse_args()
    key = json.load(open(os.path.expanduser('~/.config/massive/credentials')))['massive_api_key']
    D = pd.read_parquet(A.deals)
    D = D[D.ticker.notna() & D.sig_et.notna()].copy()
    print(f'# The supply waiting to be sold — warrant overhang and new float ({A.deals})\n')
    print(f'{len(D)} deals {D.sig_et.min():%Y-%m-%d} → {D.sig_et.max():%Y-%m-%d}; with warrants {int((D.warrants > 0).sum())}, registered/immediate '
          f'{int(((D.get("tradability") == "registered_freely_tradable") | (D.get("immediate") == "yes")).sum())}, '
          f'cashless {int(D.get("cashless", pd.Series(dtype=str)).isin(["cashless_net_exercise", "alternative_cashless_or_zero_price"]).sum())}.\n')

    # (1) FlushFader trips 2026 + JEM live
    B = pd.read_parquet('data/equity/buildup/trips_ff_retail.parquet')
    Z = pd.read_parquet('data/equity/flushfader_open_z_w5-60.parquet')
    T = B[B.trade_date >= A.lo].merge(Z, on='key')
    T['t_et'] = pd.to_datetime(T.trade_date) + pd.to_timedelta(T.signal_sec, unit='s')
    T = T.rename(columns={'symbol': 'ticker', 'trade_date': 'day'}).assign(p=lambda x: x.p_sig)
    sys.path.insert(0, 'scripts/equity')
    from flushfader_open_z import jem_live
    J = jem_live().merge(Z[['key', 'p_sig', 'z10']], on='key')
    J['ticker'], J['day'], J['p'] = 'JEM', '2026-12-03', J.p_sig
    J['t_et'] = pd.Timestamp('2026-12-03') + pd.to_timedelta(J.signal_sec, unit='s')
    T = attach(T[['key', 'ticker', 'day', 't_et', 'p', 'z10', 'ret_exit', 'multiplier']], D, key)
    for c in ('itm_r', 'deep_r', 'deep_reg_r', 'new30_r'): T[c] = T[c].fillna(0)
    T['rs'] = T.ret_exit * T.multiplier
    J = attach(J[['key', 'sig_time', 'ticker', 'day', 't_et', 'p', 'z10']], D, key)
    print('## JEM 2026-12-03 — the supply at each live FlushFader signal\n')
    print(R.md(J[['sig_time', 'p', 'z10', 'n_deals', 'itm', 'deep', 'deep_reg', 'shares_out', 'deep_r', 'new30_r']], '{:.3f}'), '\n')
    print(f'## (1) FlushFader trips {A.lo} → {T.day.max()} ({len(T):,}; PF {pf(T.ret_exit):.3f})\n')
    print(f'with any deal in the prior {WINDOW_D} d: {int((T.n_deals > 0).sum())}; deep ITM warrants > 0: {int((T.deep > 0).sum())}\n')

    def summ(x):
        return pd.Series(dict(n=len(x), mean=x.ret_exit.mean() * 100, pf=pf(x.ret_exit), sized_sum=x.rs.sum()))
    b = pd.cut(T.deep_r.fillna(0), [-1, 0, 0.1, 0.5, 1, np.inf], labels=['none', '≤ 10%', '10-50%', '50-100%', '> 100%'])
    print('### by deep-ITM warrant overhang (strike ≤ ½ price) / shares outstanding\n')
    print(R.md(T.groupby(b, observed=True).apply(summ, include_groups=False).reset_index(), '{:.3f}'), '\n')
    b2 = pd.cut(T.new30_r.fillna(0), [-1, 0, 0.1, 0.5, np.inf], labels=['none', '≤ 10%', '10-50%', '> 50%'])
    print('### by new float from the last 30 days / shares outstanding\n')
    print(R.md(T.groupby(b2, observed=True).apply(summ, include_groups=False).reset_index(), '{:.3f}'), '\n')
    b3 = pd.cut(T.deep_reg_r, [-1, 0, 0.5, np.inf], labels=['none', '≤ 50%', '> 50%'])
    print('### by REGISTERED / immediately exercisable deep-ITM overhang / shares outstanding\n')
    print(R.md(T.groupby(b3, observed=True).apply(summ, include_groups=False).reset_index(), '{:.3f}'), '\n')
    print('### the control: any deep-ITM overhang, by year\n')
    print(R.md(T.groupby([T.day.str[:4], T.deep_r > 0]).apply(summ, include_groups=False).reset_index(), '{:.3f}'), '\n')
    print('### z10 ≤ −10 × any deep-ITM overhang\n')
    print(R.md(T.groupby([T.z10 <= -10, T.deep_r.fillna(0) > 0]).apply(summ, include_groups=False).reset_index(), '{:.3f}'), '\n')

    # (2) the offering deals at their own signal: does the overhang left by EARLIER deals predict the short's drift?
    O = D.copy()
    O = O[O.p_0.notna() & ~O.split_today.fillna(False).astype(bool) & ~O.unit_mismatch].copy()
    O['t_et'], O['p'] = O.sig_et, O.p_0
    O = attach(O[['deal', 'ticker', 'day', 't_et', 'p', 'allin_discount', 's_close', 's_close5', 'wire']], D, key)
    print(f'## (2) The offering deals ({len(O)}) — the overhang from EARLIER deals at the new deal\'s signal\n')

    def slow(g):
        return pd.Series(dict(n=len(g), close_med=g.s_close.median() * 100, close_win=(g.s_close > 0).mean() * 100,
                              c5_mean=g.s_close5.clip(-1, 1).mean() * 100, c5_med=g.s_close5.median() * 100, c5_win=(g.s_close5 > 0).mean() * 100))
    print(R.md(O.groupby([pd.cut(O.allin_discount, [-1, -.3, 9]), O.deep_r.fillna(0) > 0], observed=True)
               .apply(slow, include_groups=False).reset_index(), '{:.2f}'), '\n')
    T.to_parquet(f'data/news/edgar_llm/supply_ff_trips{A.tag}.parquet', index=False)
    O.to_parquet(f'data/news/edgar_llm/supply_deals{A.tag}.parquet', index=False)


if __name__ == '__main__':
    main()
