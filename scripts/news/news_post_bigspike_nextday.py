#!/usr/bin/env python3
r"""§47e — after-hours spikes ≥ +50 % the NEXT DAY (user 2026-12-22: "How do the after hours spikers above 50% do from the next
open to next close? Would shorting them at the next open do well?"). Every after-hours spike of §47 (post.parquet, one row per
spike; the leg rules not required), split at +50 % over p_0. Next day: a SHORT at the $5k VWAP from 09:30 (and from 09:35 /
09:45), cover at the close (the last 1 s VWAP <= 16:00); also with a stop at +20 / +30 % over the entry ($5k VWAP after the
first print through it). Gross model, no fees / borrow. A split before the next open (daily_adjusted n) drops the row.
    cd research && python3 scripts/news/news_post_bigspike_nextday.py > data/news/fade_post/bigspike_nextday.md 2> logs/news_post_bigspike_nextday.log"""
import glob, os
import duckdb, numpy as np, pandas as pd
src = open('scripts/news/news_fade_post.py').read(); exec(src[src.index('def vwap_from'):src.index('def load_events')])
TAPE = 'data/intraday_1s_slim'
DAYS = sorted(os.path.basename(f)[:10] for f in glob.glob(f'{TAPE}/*.parquet')); NXT = dict(zip(DAYS[:-1], DAYS[1:]))
A = pd.read_parquet('data/news/fade_post/post.parquet').drop_duplicates('id')
A['spike'] = A.spike_hi / A.p_0 - 1
con = duckdb.connect(); con.execute("set memory_limit='4GB'; set threads=8"); dcon = duckdb.connect('data/trading.db', read_only=True)
rows = []
for d, g in A.groupby('day'):
    if d not in NXT: continue
    tk = g[['ticker']].drop_duplicates(); con.register('tk', tk)
    ev = con.execute(f"select ticker, last(vwap order by bucket) ev_last from read_parquet('{TAPE}/{d}.parquet') join tk using (ticker) where volume > 0 and bucket < 72000 group by 1").df()
    B = con.execute(f"select ticker, bucket, vwap, volume from read_parquet('{TAPE}/{NXT[d]}.parquet') join tk using (ticker) where volume > 0 and bucket <= 57600 order by 1, 2").df()
    con.unregister('tk')
    tl = "', '".join(g.ticker.unique())
    DA = dcon.execute(f"""with x as (select ticker, n, row_number() over (partition by ticker order by date) rn from daily_adjusted
                          where ticker in ('{tl}') and date >= DATE '{d}' and date <= DATE '{d}' + 10) select ticker, rn, n from x where rn <= 2""").df()
    DA = {(t, int(k)): n for t, k, n in DA.itertuples(index=False)}
    EV = dict(zip(ev.ticker, ev.ev_last)); BT = {t: x for t, x in B.groupby('ticker')}
    for r in g.itertuples():
        a, nx = DA.get((r.ticker, 1)), DA.get((r.ticker, 2))
        if a and nx and abs(nx / a - 1) > 1e-3: continue
        b = BT.get(r.ticker)
        if b is None: continue
        bk = b.bucket.values.astype(np.int64); v = b.vwap.values.astype(float); q = b.volume.values.astype(float)
        m = bk <= 57600
        if not (bk >= 34200).any(): continue
        cl = float(v[m][-1]); pre = v[bk < 34200]
        o = dict(id=r.id, era=r.era, ticker=r.ticker, day=d, spike=r.spike, p_0=r.p_0, spike_hi=r.spike_hi, ev_last=EV.get(r.ticker, np.nan),
                 pre_last=float(pre[-1]) if len(pre) else np.nan, close=cl, adv20=r.adv20_prior, event=r.event,
                 open_dv=float((v[(bk >= 34200) & (bk < 34500)] * q[(bk >= 34200) & (bk < 34500)]).sum()))
        for nm, t in (('o', 34200), ('o5', 34500), ('o15', 35100)):
            px = vwap_from(bk, v, q, t)[0]; o['px_' + nm] = px
            for sp in (None, 0.2, 0.3):
                y = 1 - cl / px
                if sp is not None and px == px:
                    j = np.flatnonzero((bk > t) & (v >= px * (1 + sp)))
                    if len(j): y = 1 - vwap_from(bk, v, q, int(bk[j[0]]) + 1)[0] / px
                o[f'y_{nm}_{"none" if sp is None else int(sp * 100)}'] = y * 100
        rows.append(o)
X = pd.DataFrame(rows); X.to_parquet('data/news/fade_post/bigspike_nextday.parquet', index=False)


def pf(x):
    x = x.dropna(); return x[x > 0].sum() / -x[x < 0].sum() if (x < 0).any() else float('inf')


def cell(y):
    y = y.dropna(); s = y.sort_values(ascending=False)
    return f"{y.mean():+.2f} · {y.median():+.2f} · {pf(y):.2f} ({pf(s.iloc[3:]):.2f}) · {(y > 0).mean():.0%} · {len(y)}" if len(y) else '—'


print('# §47e — after-hours spikes, the NEXT DAY: short at the open, cover at the close (model, gross)\n')
print('Cells: mean % · median % · PF (w/o top 3) · win · n. The entry = the $5k VWAP from 09:30 / 09:35 / 09:45.\n')
X['band'] = pd.cut(X.spike, [0.1, 0.3, 0.5, 1.0, 100], labels=['+10-30 %', '+30-50 %', '+50-100 %', '> +100 %'], right=False)
X['big'] = X.spike >= 0.5
cols = [(f'y_{e}_{s}', f'{lab}{"" if s == "none" else f", stop +{s} %"}') for e, lab in (('o', '09:30'), ('o5', '09:35'), ('o15', '09:45')) for s in ('none', '20', '30')]
print('| spikes | ' + ' | '.join(c[1] for c in cols) + ' |\n|---|' + '---|' * len(cols))
groups = [(f'spike {b}', X[X.band == b]) for b in X.band.cat.categories] + [('≥ +50 %, Benzinga', X[X.big & (X.era == 'Benzinga')]),
          ('≥ +50 %, NewsWare', X[X.big & (X.era == 'NewsWare')]), ('≥ +50 %, open $ ≥ $100k in 5 min', X[X.big & (X.open_dv >= 1e5)]),
          ('≥ +50 %, price ≥ $1 at the open', X[X.big & (X.px_o >= 1)])]
for nm, g in groups:
    print(f'| {nm} | ' + ' | '.join(cell(g[c]) for c, _ in cols) + ' |')
B = X[X.big]
print(f"\nThe ≥ +50 % spikes: {len(B)} ({len(B) / 3.2:.0f} a year). Where they stand: the evening's last print vs p_0 median "
      f"{(B.ev_last / B.p_0 - 1).median():+.0%}; the next open vs the evening's last {(B.px_o / B.ev_last - 1).median():+.1%}; the close vs the "
      f"open {(B.close / B.px_o - 1).median():+.1%} (median); open $ traded in the first 5 min median ${B.open_dv.median():,.0f}.")
