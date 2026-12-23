#!/usr/bin/env python3
r"""§47h — the big after-hours spikes (≥ +50 %) shorted in the NEXT PREMARKET (user 2026-12-23: "would it be possible to enter
these trades at 4 ET, or at least pre-borrow during that time in order to short the open?"). A short at the $5k VWAP from 04:00 /
06:00 / 07:00 / 08:00 / 09:00 on D+1 (the flow there is to 09:30), covered at D+1's close, vs the 09:30 entry of §47e. The
premarket's $ traded and the price path vs the evening's last are recorded. Borrow as §47g: $5k known at D's last snapshot (~16:39,
the evening) / D+1's first (~08:50). Model, gross.
    cd research && python3 scripts/news/news_post_bigspike_premarket.py > data/news/fade_post/bigspike_premarket.md 2> logs/news_post_bigspike_premarket.log"""
import glob, os
import duckdb, numpy as np, pandas as pd
src = open('scripts/news/news_fade_post.py').read(); exec(src[src.index('def vwap_from'):src.index('def load_events')])
TAPE = 'data/intraday_1s_slim'
DAYS = sorted(os.path.basename(f)[:10] for f in glob.glob(f'{TAPE}/*.parquet')); NXT = dict(zip(DAYS[:-1], DAYS[1:]))
R = pd.read_parquet('data/news/fade_post/bigspike_evening.parquet')
X = pd.read_parquet('data/news/fade_post/bigspike_nextday.parquet')[['id', 'ev_last']]
R = R.merge(X, on='id', how='left')
con = duckdb.connect(); con.execute("set memory_limit='3GB'")
T = {'0400': 14400, '0600': 21600, '0700': 25200, '0800': 28800, '0900': 32400}
rows = []
for r in R.itertuples():
    b = con.execute(f"select bucket, vwap, volume from read_parquet('{TAPE}/{NXT[r.day]}.parquet') where ticker = '{r.ticker}' and volume > 0 and bucket <= 57600 order by 1").df()
    bk = b.bucket.values.astype(np.int64); v = b.vwap.values.astype(float); q = b.volume.values.astype(float)
    o = dict(id=r.id)
    for nm, t in T.items():
        px, dv = vwap_from(bk, v, q, t, until=34199)
        o['px_' + nm] = px; o['y_' + nm] = (1 - r.close / px) * 100 if px == px else np.nan
        o['dv_' + nm] = float((v * q)[(bk >= t) & (bk < t + 1800)].sum())        # $ traded in the 30 min from t
    pre = bk < 34200
    o['pm_dv'] = float((v * q)[pre].sum()); o['first_pm'] = int(bk[pre][0]) if pre.any() else -1
    rows.append(o)
R = R.merge(pd.DataFrame(rows), on='id')
R.to_parquet('data/news/fade_post/bigspike_premarket.parquet', index=False)


def pf(x):
    x = x.dropna(); return x[x > 0].sum() / -x[x < 0].sum() if (x < 0).any() else float('inf')


def cell(y):
    y = y.dropna(); s = y.sort_values(ascending=False)
    return f"{y.mean():+.2f} · {y.median():+.2f} · {pf(y):.2f} ({pf(s.iloc[3:]):.2f}) · {y.min():+.0f} · {len(y)}" if len(y) else '—'


print('# §47h — the big after-hours spikes shorted in the NEXT PREMARKET (model, gross)\n')
print("Cells: mean % · median % · PF (w/o top 3) · worst % · n. Short at the $5k VWAP from the time on D+1 (the flow there is to 09:30), cover at D+1's close.\n")
cols = [('y_' + k, f'{k[:2]}:{k[2:]}') for k in T] + [('y_open', '09:30 (§47e)')]
print('| spikes | ' + ' | '.join(c[1] for c in cols) + ' |\n|---|' + '---|' * len(cols))
for nm, g in (('all', R), ('borrowable in the evening (D 16:39)', R[R.ok_eve]), ('… but NOT at D+1 08:50', R[R.ok_eve & ~R.ok_open]),
              ('borrowable at D+1 08:50', R[R.ok_open]), ('Benzinga', R[R.era == 'Benzinga']), ('NewsWare', R[R.era == 'NewsWare'])):
    print(f'| {nm} | ' + ' | '.join(cell(g[c]) for c, _ in cols) + ' |')
print('\n## the premarket\'s liquidity and price (medians)\n')
print('| from | $ traded in the next 30 min | spikes with < $5k in it | the entry vs the evening\'s last |\n|---|---|---|---|')
for k in T:
    print(f"| {k[:2]}:{k[2:]} | ${R['dv_' + k].median():,.0f} | {(R['dv_' + k] < 5000).mean():.0%} | {(R['px_' + k] / R.ev_last - 1).median():+.1%} |")
print(f"\nThe whole premarket's $ traded (04:00-09:30): median ${R.pm_dv.median():,.0f}; the first print median "
      f"{int(R.first_pm[R.first_pm > 0].median()) // 3600:02d}:{int(R.first_pm[R.first_pm > 0].median()) % 3600 // 60:02d}. The 09:30 entry vs the evening's last: "
      f"median {(R.px_o / R.ev_last - 1).median():+.1%}.")
