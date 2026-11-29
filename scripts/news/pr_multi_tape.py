#!/usr/bin/env python3
r"""News — the MULTI-TICKER releases × the tape (user 2026-11-29: M&A). Facts and per-ticker ROLES from
pr_llm_multi_batch.py (data/news/pr_llm/multi_haiku55/facts.parquet); the tape rows of every tagged ticker from
pr_tape_study.py (data/news/pr_study/events — the rows pr_tape_report.load() drops with n_tickers > 1).

  TARGETS (role target_being_acquired, a stated per-share deal price): premium = deal / p_0 − 1 (p_0 = the last trade
           before the release); the gap LEFT at entry = deal / f_5 − 1; long +5 s → +5 / +30 min, → the 16:00 close
  ACQUIRERS: the same returns, long (a short is the mirror)
  ISSUERS with a listed counterparty (customer / partner): the issuer's returns
UNCLIPPED simple returns; prior-20-day ADV tiers.
    cd research && python3 scripts/news/pr_multi_tape.py > data/news/pr_study/multi_tape.md 2> logs/news_pr_multi_tape.log
"""
import glob, json, os, sys
sys.path.insert(0, 'scripts/news')
import duckdb, numpy as np, pandas as pd
import pr_tape_report as R

SPLIT = '2026-05-25'


def load():
    ev = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob('data/news/pr_study/events/*.parquet'))], ignore_index=True)
    ev['split_today'] = ev.split_today.astype('boolean').fillna(False).astype(bool)
    ev = ev[ev.n_tickers.between(2, 5) & (ev.n_bars > 0) & ev.p_0.notna() & ~ev.split_today]
    ev = ev[~ev.title.str.contains(R.AD, regex=True, na=False)]
    ev = ev.merge(R.liquidity(), on=['ticker', 'day'], how='left')
    ev['sess'] = np.select([ev.overnight, ev.t0 < R.RTH0, ev.t0 < R.RTH1], ['overnight', 'pre', 'rth'], 'post')
    ev['tier'] = pd.cut(ev.adv20_prior, [0, 20e6, 100e6, np.inf], labels=['<$20M', '$20-100M', '>$100M'], right=False)
    ev['id'] = ev.id.astype(str)
    F = pd.read_parquet('data/news/pr_llm/multi_haiku55/facts.parquet'); F = F[F.result == 'succeeded']
    ev = ev.merge(F, on='id', how='inner')
    role = []
    for r in ev.itertuples():
        try: m = {x['ticker']: x['role'] for x in json.loads(r.roles)}
        except Exception: m = {}
        role.append(m.get(r.ticker, 'unknown'))
    ev['role'] = role
    ok = (ev.w_5 <= 60) & ev.f_5.gt(0)
    ev['R5'] = (ev.f_300 / ev.f_5 - 1).where(ok); ev['R30'] = (ev.f_1800 / ev.f_5 - 1).where(ok & ev.f_1800.gt(0))
    ev['jump'] = ev.f_5 / ev.p_0 - 1
    con = duckdb.connect(); cl = []
    for d, g in ev[ev.sess.isin(['pre', 'rth'])].groupby('tape_day'):
        f = f'data/intraday_1s_slim/{d}.parquet'
        if not os.path.exists(f): continue
        tk = "','".join(g.ticker.unique())
        x = con.execute(f"select ticker, arg_max(vwap, bucket) as c16 from read_parquet('{f}') where ticker in ('{tk}') and volume > 0 and bucket <= 57600 group by 1").df()
        cl.append(g[['id', 'ticker']].merge(x, on='ticker', how='left'))
    ev = ev.merge(pd.concat(cl, ignore_index=True), on=['id', 'ticker'], how='left')
    ev['to_close'] = (ev.c16 / ev.f_300 - 1).where(ev.f_300.gt(0))
    return ev.sort_values(['ticker', 'day', 't0']).drop_duplicates(['ticker', 'day'])


def summ(g):
    d = dict(n=len(g))
    for c in ('jump', 'R5', 'R30', 'to_close'):
        r = g[c].dropna(); d[c] = r.mean() * 100 if len(r) else np.nan
    r = g.R30.dropna(); dd = g.loc[r.index, 'day']; s = r.sort_values(ascending=False)
    d.update(R30_n=len(r), R30_median=r.median() * 100 if len(r) else np.nan, R30_win=(r > 0).mean() * 100 if len(r) else np.nan,
             R30_wo_top3=s.iloc[3:].mean() * 100 if len(s) > 3 else np.nan, R30_h1=r[dd < SPLIT].mean() * 100, R30_h2=r[dd >= SPLIT].mean() * 100)
    return pd.Series(d)


def main():
    ev = load(); ev.to_parquet('data/news/pr_study/multi_events.parquet', index=False)
    print('# Multi-ticker releases × the tape\n')
    print(f'{len(ev)} (ticker, release-day) rows; roles {ev.role.value_counts().to_dict()}.\n')
    print('Long, % (unclipped): jump = p_0 → f_5 (not capturable); R5 / R30 = +5 s → +5 / +30 min; to_close = +5 min → 16:00.\n')
    print('## By role\n'); print(R.md(ev.groupby('role').apply(summ).reset_index(), '{:.2f}'), '\n')

    t = ev[(ev.role == 'target_being_acquired')].copy()
    t['premium'] = t.deal_price_per_share_usd / t.p_0 - 1
    t['gap_left'] = t.deal_price_per_share_usd / t.f_5 - 1
    print(f'## TARGETS: {len(t)}; with a per-share deal price {int(t.deal_price_per_share_usd.notna().sum())}\n')
    print('### by consideration\n'); print(R.md(t.groupby('consideration').apply(summ).reset_index(), '{:.2f}'), '\n')
    c = t[t.deal_price_per_share_usd.notna() & (t.consideration == 'cash')]
    print(f'### CASH deals with a price ({len(c)}): premium at the last trade median {c.premium.median():+.1%}; gap LEFT at +5 s '
          f'median {c.gap_left.median():+.2%} (p25 {c.gap_left.quantile(.25):+.2%}, p75 {c.gap_left.quantile(.75):+.2%})\n')
    print('#### by the gap left at +5 s\n')
    print(R.md(c.groupby(pd.cut(c.gap_left, [-1, 0, 0.02, 0.05, 0.1, 0.25, 9]), observed=True).apply(summ).reset_index(), '{:.2f}'), '\n')
    print('#### by tier\n'); print(R.md(c.groupby('tier', observed=True).apply(summ).reset_index(), '{:.2f}'), '\n')
    print('#### by session\n'); print(R.md(c.groupby('sess').apply(summ).reset_index(), '{:.2f}'), '\n')
    pd.set_option('display.width', 250)
    print('#### the largest gaps left at +5 s\n')
    x = c.sort_values('gap_left', ascending=False)[['ticker', 'day', 'sess', 'tier', 'p_0', 'f_5', 'deal_price_per_share_usd', 'gap_left', 'R30', 'to_close', 'title']].head(15)
    print(R.md(x.assign(title=x.title.str[:60]), '{:.3f}'), '\n')

    a = ev[ev.role == 'acquirer']
    print(f'## ACQUIRERS: {len(a)}\n')
    print(R.md(a.groupby(['consideration']).apply(summ).reset_index(), '{:.2f}'), '\n')
    print(R.md(a.groupby('tier', observed=True).apply(summ).reset_index(), '{:.2f}'), '\n')

    i = ev[ev.role == 'issuer_or_coissuer']
    print(f'## ISSUERS (a listed counterparty named): {len(i)}\n')
    print(R.md(i.groupby(['event_type']).apply(summ).reset_index().sort_values('n', ascending=False).head(12), '{:.2f}'), '\n')
    print(R.md(i[i.event_type == 'contract_or_purchase_order'].groupby('tier', observed=True).apply(summ).reset_index(), '{:.2f}'), '\n')

    j = ev[(ev.event_type == 'clinical_trial_results') & (ev.primary_endpoint == 'met') & (ev.trial_phase == 'phase_3')]
    print(f'## Joint PHASE 3 MET readouts: {len(j)} rows\n')
    print(R.md(j.groupby('tier', observed=True).apply(summ).reset_index(), '{:.2f}'), '\n')


if __name__ == '__main__':
    main()
