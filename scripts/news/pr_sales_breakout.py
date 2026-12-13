#!/usr/bin/env python3
r"""News — SALES BREAKOUT: this quarter's revenue vs the last 4 quarters (user 2026-11-29: "I'd be very interested if sales
exceed the last 4 quarters by 50% or more"; "sales acceleration works better than earnings").

Current quarter: the revenue the release states (pr_llm_earnings_batch.py, period_type quarter / preliminary_quarter,
currency USD). History: Massive /stocks/financials/v1/income-statements (quarterly), ONLY statements FILED before the
release day and with a period end before the release (knowable); the last 4 such quarters (cached per ticker in
data/news/pr_study/financials/). breakout = revenue / max(last 4) − 1; vs_mean = revenue / mean(last 4) − 1.
Long outcomes (UNCLIPPED simple): +5 s → +5 / +30 min (the \$5k VWAPs), +5 min → the 16:00 close (pre / RTH releases).
    cd research && python3 scripts/news/pr_sales_breakout.py > data/news/pr_study/sales_breakout.md 2> logs/news_pr_sales_breakout.log
"""
import json, os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, 'scripts/news')
import duckdb, numpy as np, pandas as pd
import pr_tape_report as R

CACHE = 'data/news/pr_study/financials'
TIERS = {'<$20M': 'data/news/pr_study/llm_tape_events.parquet', '$20-100M': 'data/news/pr_study/llm_tape_events_20_100.parquet',
         '>$100M': 'data/news/pr_study/llm_tape_events_100plus.parquet'}
SPLIT = '2026-05-25'


def fin(t, key):
    os.makedirs(CACHE, exist_ok=True)
    p = f'{CACHE}/{t}.json'
    if os.path.exists(p): return json.load(open(p))
    url = f'https://api.massive.com/stocks/financials/v1/income-statements?tickers={t}&timeframe=quarterly&limit=100'
    rows = []
    while url:
        d = None
        for attempt in range(4):
            try:
                d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={'Authorization': f'Bearer {key}'}), timeout=60)); break
            except Exception:
                time.sleep(2 * (attempt + 1))
        if d is None: break
        rows += [dict(period_end=x.get('period_end'), filing_date=x.get('filing_date'), revenue=x.get('revenue')) for x in d.get('results', [])]
        url = d.get('next_url')
    json.dump(rows, open(p, 'w'))
    return rows


def main():
    global TIERS
    import argparse
    ap = argparse.ArgumentParser()
    # §36 (2026-12-13): --nw = the NewsWare history (its tape events + the raw earnings facts; the financials cache is shared)
    ap.add_argument('--nw', action='store_true'); a = ap.parse_args()
    out = 'data/news/pr_study/sales_breakout_events.parquet'
    if a.nw:
        TIERS = {k: v.replace('data/news/pr_study/', 'data/news/pr_study_nw/') for k, v in TIERS.items()}
        out = 'data/news/pr_study_nw/sales_breakout_events.parquet'
    F = pd.read_parquet('data/news/pr_llm/nw_earnings_haiku55/facts.parquet' if a.nw else 'data/news/pr_llm/earnings_haiku55/facts_growth.parquet')
    F['id'] = F.id.astype(str)
    F = F[F.period_type.isin(['quarter', 'preliminary_quarter']) & (F.currency == 'USD') & (F.revenue > 0)]
    E = pd.concat([pd.read_parquet(f).assign(tier=k) for k, f in TIERS.items()], ignore_index=True); E['id'] = E.id.astype(str)
    E = E[[c for c in E.columns if c not in F.columns or c == 'id']].merge(F, on='id', how='inner')
    key = json.load(open(os.path.expanduser('~/.config/massive/credentials')))['massive_api_key']
    tick = sorted(E.ticker.unique())
    with ThreadPoolExecutor(8) as ex: H = dict(zip(tick, ex.map(lambda t: fin(t, key), tick)))
    mx, mn, n4 = [], [], []
    for r in E.itertuples():
        h = pd.DataFrame(H.get(r.ticker) or [])
        if len(h) == 0: mx.append(np.nan); mn.append(np.nan); n4.append(0); continue
        h = h[(h.filing_date < r.day) & (h.period_end < r.day) & h.revenue.gt(0)].drop_duplicates('period_end').sort_values('period_end').tail(4)
        n4.append(len(h)); mx.append(h.revenue.max() if len(h) == 4 else np.nan); mn.append(h.revenue.mean() if len(h) == 4 else np.nan)
    E['last4_max'] = mx; E['last4_mean'] = mn; E['n_prior'] = n4
    E['breakout'] = E.revenue / E.last4_max - 1; E['vs_mean'] = E.revenue / E.last4_mean - 1
    ok = (E.w_5 <= 60) & E.f_5.gt(0)
    E['R5'] = (E.f_300 / E.f_5 - 1).where(ok); E['R30'] = (E.f_1800 / E.f_5 - 1).where(ok & E.f_1800.gt(0))
    con = duckdb.connect(); cl = []
    for d, g in E[E.sess.isin(['pre', 'rth'])].groupby('tape_day'):
        f = f'data/intraday_1s_slim/{d}.parquet'
        if not os.path.exists(f): continue
        tk = "','".join(g.ticker.unique())
        x = con.execute(f"select ticker, arg_max(vwap, bucket) as c16 from read_parquet('{f}') where ticker in ('{tk}') and volume > 0 and bucket <= 57600 group by 1").df()
        cl.append(g[['id', 'ticker']].merge(x, on='ticker', how='left')[['id', 'c16']])
    E = E.merge(pd.concat(cl, ignore_index=True), on='id', how='left')
    E['to_close'] = (E.c16 / E.f_300 - 1).where(E.f_300.gt(0))
    E.to_parquet(out, index=False)

    def summ(g):
        d = dict(n=len(g))
        for c in ('R5', 'R30', 'to_close'):
            r = g[c].dropna(); d[c] = r.mean() * 100 if len(r) else np.nan; d[c + '_n'] = len(r)
        r = g.R30.dropna(); dd = g.loc[r.index, 'day']; s = r.sort_values(ascending=False)
        d.update(R30_median=r.median() * 100, R30_win=(r > 0).mean() * 100, R30_wo_top3=s.iloc[3:].mean() * 100 if len(s) > 3 else np.nan,
                 R30_h1=r[dd < SPLIT].mean() * 100, R30_h2=r[dd >= SPLIT].mean() * 100)
        return pd.Series(d)
    print('# Sales breakout: this quarter vs the last 4 quarters\n')
    print(f'{len(E)} quarterly USD earnings releases with revenue; 4 prior quarters filed before the release: '
          f'{int(E.breakout.notna().sum())}.\n')
    print('Long, % (unclipped): R5 / R30 = +5 s → +5 / +30 min; to_close = +5 min → 16:00.\n')
    for nm, b in [('revenue vs the MAX of the last 4 quarters', pd.cut(E.breakout, [-1, -0.2, 0, 0.2, 0.5, 1.0, 1e9])),
                  ('revenue vs the MEAN of the last 4 quarters', pd.cut(E.vs_mean, [-1, 0, 0.25, 0.5, 1.0, 1e9]))]:
        print(f'## {nm}\n'); print(R.md(E.groupby(b, observed=True).apply(summ).reset_index(), '{:.2f}'), '\n')
    print('## breakout ≥ 50% vs the max × tier\n')
    b = E[E.breakout >= 0.5]
    print(R.md(b.groupby('tier').apply(summ).reset_index(), '{:.2f}'), '\n')
    print(R.md(E.groupby([pd.cut(E.breakout, [-1, 0, 0.5, 1e9]), 'tier'], observed=True).apply(summ).reset_index(), '{:.2f}'), '\n')


if __name__ == '__main__':
    main()
