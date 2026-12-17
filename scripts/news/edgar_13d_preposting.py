#!/usr/bin/env python3
r"""§44e — does a 13D proposal move the stock BEFORE EDGAR posts it? (user 2026-12-17: "whether some market participants can
get access to the 13d fillings before they get posted to the EDGAR site? If so, the move should start on the timestamp
instead of 30s later"). The §29e events (data/news/edgar13d/llm_events.parquet; t0 = acceptance + 30 s, research's EDGAR
receipt). From the 1 s tape: the last print at or before acceptance (P_acc), acceptance + 10 / 20 / 30 s, + 60 s, + 300 s;
the $ traded acceptance → + 30 s vs the 30 s before it. A move inside acceptance → + 30 s is the pre-posting move.
    cd research && python3 scripts/news/edgar_13d_preposting.py > data/news/edgar13d/preposting.md 2> logs/news_edgar_13d_preposting.log
"""
import os
import duckdb, numpy as np, pandas as pd

E = pd.read_parquet('data/news/edgar13d/llm_events.parquet')
E = E[~E.overnight.fillna(False).astype(bool)].copy()
E['acc'] = E.t0 - 30
con = duckdb.connect(); con.execute("SET memory_limit='3GB'")
OFF = (-30, 0, 10, 20, 30, 60, 300)
rows = []
for day, g in E.groupby('day'):
    f = f'data/intraday_1s_slim/{day}.parquet'
    if not os.path.exists(f): continue
    tk = "','".join(g.ticker.unique())
    b = con.execute(f"select ticker, bucket, vwap, volume from read_parquet('{f}') where ticker in ('{tk}') and volume > 0 order by ticker, bucket").df()
    for r in g.itertuples():
        x = b[b.ticker == r.ticker]
        if len(x) == 0: continue
        bk, px, dv = x.bucket.to_numpy(), x.vwap.to_numpy(), (x.vwap * x.volume).to_numpy()
        def last(t):
            i = np.searchsorted(bk, t, side='right') - 1
            return px[i] if i >= 0 else np.nan
        o = dict(id=r.id, ticker=r.ticker, day=day, sess=r.sess, prem=r.prem)
        for k in OFF: o[f'p{k}'] = last(r.acc + k)
        o['dv_pre30'] = dv[(bk > r.acc - 30) & (bk <= r.acc)].sum()
        o['dv_acc30'] = dv[(bk > r.acc) & (bk <= r.acc + 30)].sum()
        o['n_acc30'] = int(((bk > r.acc) & (bk <= r.acc + 30)).sum())
        rows.append(o)
D = pd.DataFrame(rows)
for k in OFF[2:]: D[f'r{k}'] = D[f'p{k}'] / D.p0 - 1          # from the last print at or before acceptance
D['share_pre'] = (D.r30 / D.r300).where(D.r300.abs() > 0.01)

def tab(nm, x):
    m = lambda c: f'{x[c].median() * 100:+.1f} / {x[c].mean() * 100:+.1f}'
    return (f'| {nm} | {len(x)} | {m("r10")} | {m("r20")} | {m("r30")} | {m("r60")} | {m("r300")} | '
            f'{(x.n_acc30 > 0).mean():.0%} | {x.dv_acc30.median():,.0f} / {x.dv_pre30.median():,.0f} |')
print('# §44e The 13D proposal BEFORE EDGAR posts it (acceptance → + 30 s)\n')
print(f'{len(D)} proposals with a tape (not overnight). Moves from the last print at or before ACCEPTANCE, median / mean; research '
      'signals at acceptance + 33 s.\n')
print('| proposals | n | + 10 s | + 20 s | + 30 s (posted) | + 60 s | + 5 min | any trade in acc → + 30 s | $ traded acc → + 30 s / the 30 s before (median) |')
print('|---|---|---|---|---|---|---|---|---|')
hi = D.prem >= 0.10
print(tab('premium ≥ 10 %', D[hi])); print(tab('… premarket', D[hi & (D.sess == 'pre')])); print(tab('… regular hours', D[hi & (D.sess == 'rth')]))
print(tab('… after the close', D[hi & (D.sess == 'post')])); print(tab('premium < 10 % (control)', D[~hi]))
x = D[hi & (D.r300 > 0.01)]
print(f'\nOf the ≥ 10 % proposals up > 1 % by + 5 min ({len(x)}): the share of that move already made by + 30 s (the posting), '
      f'median {x.share_pre.median():.0%}; ≥ half of it before posting on {(x.share_pre >= 0.5).mean():.0%}; none of it (< 10 %) on {(x.share_pre < 0.1).mean():.0%}.\n')
print(D[hi].sort_values('r30', ascending=False)[['day', 'ticker', 'sess', 'prem', 'r10', 'r20', 'r30', 'r60', 'r300', 'n_acc30', 'dv_acc30']]
      .head(15).to_markdown(index=False, floatfmt='.3f'))
D.to_parquet('data/news/edgar13d/preposting.parquet', index=False)
