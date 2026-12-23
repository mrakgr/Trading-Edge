#!/usr/bin/env python3
r"""§47g — the big after-hours spikes (≥ +50 %) SHORTED IN THE EVENING, when IBKR still lends them (user 2026-12-22/23: "I wonder
if reserving them in the after-hours at IBKR could improve our availability"). iBorrowDesk is daily (first snapshot ~08:50, last
~16:39): $5k known at D's last snapshot on 82 % of the 78 spikes vs 47 % at D+1's first — the median goes 100,000 shares → 0
overnight. Here: a short at the $5k VWAP from 19:30 / 19:45 / 19:50 on D (the flow there is to 20:00), covered at the next
close (D+1's last 1 s VWAP ≤ 16:00), optionally stopped at +30 / +50 % over the entry (a $5k VWAP after the first print through
it, the evening and D+1 watched); vs the 09:30 → close short of §47e. Borrow = $5k at D's last snapshot (evening) / D+1's
first (open). Model, gross; no fees.
    cd research && python3 scripts/news/news_post_bigspike_evening.py > data/news/fade_post/bigspike_evening.md 2> logs/news_post_bigspike_evening.log"""
import glob, os
import duckdb, numpy as np, pandas as pd
src = open('scripts/news/news_fade_post.py').read(); exec(src[src.index('def vwap_from'):src.index('def load_events')])
TAPE, NX = 'data/intraday_1s_slim', 86400
DAYS = sorted(os.path.basename(f)[:10] for f in glob.glob(f'{TAPE}/*.parquet')); NXT = dict(zip(DAYS[:-1], DAYS[1:]))
X = pd.read_parquet('data/news/fade_post/bigspike_nextday.parquet'); X = X[X.spike >= 0.5].copy()
B = pd.read_parquet('data/borrow_ibkr/signals_file_borrow_signals_bigspike.parquet').rename(columns={'date': 'd1'})
X['d1'] = pd.to_datetime(X.day.map(NXT))
X = X.merge(B[['ticker', 'd1', 'status', 'avail_prev', 'avail_open', 'fee']], on=['ticker', 'd1'], how='left')
con = duckdb.connect(); con.execute("set memory_limit='3GB'")
rows = []
for r in X.itertuples():
    b = con.execute(f"select bucket, vwap, volume from read_parquet('{TAPE}/{r.day}.parquet') where ticker = '{r.ticker}' and volume > 0 and bucket >= 68400 and bucket < 72000 order by 1").df()
    n = con.execute(f"select bucket + {NX} as bucket, vwap, volume from read_parquet('{TAPE}/{NXT[r.day]}.parquet') where ticker = '{r.ticker}' and volume > 0 and bucket <= 57600 order by 1").df()
    a = pd.concat([b, n]); bk = a.bucket.values.astype(np.int64); v = a.vwap.values.astype(float); q = a.volume.values.astype(float)
    o = dict(id=r.id, ticker=r.ticker, day=r.day, spike=r.spike, era=r.era, close=r.close, px_o=r.px_o, y_open=r.y_o_none,
             ok_eve=(r.status == 'ok') and r.avail_prev * r.ev_last >= 5000,
             ok_open=(r.status == 'ok') and (r.avail_open if r.avail_open == r.avail_open else r.avail_prev) * r.px_o >= 5000,
             dv_1945=float((v * q)[(bk >= 71100) & (bk < 72000)].sum()))
    for nm, t in (('1930', 70200), ('1945', 71100), ('1950', 71400)):
        px = vwap_from(bk, v, q, t, until=72000)[0]; o['px_' + nm] = px
        for sp in (None, 0.3, 0.5):
            y = 1 - r.close / px
            if sp is not None and px == px:
                j = np.flatnonzero((bk > t) & (v >= px * (1 + sp)))
                if len(j): y = 1 - vwap_from(bk, v, q, int(bk[j[0]]) + 1)[0] / px
            o[f'y_{nm}_{"none" if sp is None else int(sp * 100)}'] = y * 100
    rows.append(o)
R = pd.DataFrame(rows); R.to_parquet('data/news/fade_post/bigspike_evening.parquet', index=False)


def pf(x):
    x = x.dropna(); return x[x > 0].sum() / -x[x < 0].sum() if (x < 0).any() else float('inf')


def cell(y):
    y = y.dropna(); s = y.sort_values(ascending=False)
    return f"{y.mean():+.2f} · {y.median():+.2f} · {pf(y):.2f} ({pf(s.iloc[3:]):.2f}) · {y.min():+.0f} · {len(y)}" if len(y) else '—'


print('# §47g — the big after-hours spikes shorted IN THE EVENING (model, gross)\n')
print('Cells: mean % · median % · PF (w/o top 3) · worst % · n. Short at the $5k VWAP from the time on D (to 20:00), cover at D+1\'s close.\n')
cols = [(f'y_{t}_{s}', f'{t[:2]}:{t[2:]}{"" if s == "none" else f", stop +{s} %"}') for t in ('1930', '1945', '1950') for s in ('none', '30', '50')]
print('| spikes | 09:30 → close (§47e) | ' + ' | '.join(c[1] for c in cols) + ' |\n|---|---|' + '---|' * len(cols))
for nm, g in (('all', R), ('borrowable in the evening (D 16:39)', R[R.ok_eve]), ('… but NOT at D+1 08:50', R[R.ok_eve & ~R.ok_open]),
              ('borrowable at D+1 08:50', R[R.ok_open]), ('Benzinga', R[R.era == 'Benzinga']), ('NewsWare', R[R.era == 'NewsWare'])):
    print(f'| {nm} | {cell(g.y_open)} | ' + ' | '.join(cell(g[c]) for c, _ in cols) + ' |')
print(f"\n$ traded 19:45-20:00 on D: median ${R.dv_1945.median():,.0f}, < $5k on {(R.dv_1945 < 5000).mean():.0%} (the model then takes the flow there is). "
      f"The 19:45 entry vs the next open: median {(R.px_o / R.px_1945 - 1).median():+.1%}.")
print('\n' + R.sort_values('y_1945_none')[['day', 'ticker', 'spike', 'ok_eve', 'ok_open', 'px_1945', 'px_o', 'close', 'y_1945_none', 'y_1945_30', 'y_open']].head(12).round(2).to_markdown(index=False))
