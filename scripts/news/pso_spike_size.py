#!/usr/bin/env python3
r"""§30z — can the no-news fade be revived by the news fade's spec + the spike's size? (user 2026-12-14: "I wonder if the
no-news trades could be revived by looking at just the larger spikes?"). §30s's real-fill sims of the no-news core
(data/news/pr_fill_pso_core/: continuous + retrace ≤ −5 %, all sessions — it contains every continuous fade with z ≤ −1.15,
which is ≈ always retraced) with the CAUSAL borrow (§30t), step-5 s ratchet, exit step30 fb300, IBKR fees, \$5k. Per event from
the 1 s tape: z_since at T + 540 (volume-weighted, since the scan's anchor minute T) and spike_mag = the minute 0-1 high / the
previous traded minute's close − 1 (the scan's own spike measure; the news book uses p_0, the last trade before the release).
    cd research && python3 scripts/news/pso_spike_size.py > data/news/pr_fill_pso_core/spike_size.md
"""
import duckdb, numpy as np, pandas as pd
exec(open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0])     # pl_ib(), pf(), ld()
E = pd.read_parquet('data/news/price_spike/pso_core_events.parquet')
X = pd.read_parquet('data/news/price_spike/fades_core.parquet')
X['id'] = 'pso:' + X.ticker + ':' + X.day + ':' + X.t0.astype(str)
E = E.merge(X[['id', 'hi2', 'pcl']], on='id', how='left')
con = duckdb.connect(); con.execute("SET memory_limit='3GB'; SET threads=8")
zz = {}
for d, g in E.groupby('day'):
    w = g[['ticker', 'base_t0']].rename(columns={'base_t0': 't0'}); con.register('w', w)
    B = con.execute(f"""select b.ticker, w.t0, b.bucket, b.vwap, b.volume from read_parquet('data/intraday_1s_slim/{d}.parquet') b join w using (ticker)
                        where b.volume > 0 and b.bucket > w.t0 and b.bucket <= w.t0 + 540 order by 1, 2, 3""").df()
    con.unregister('w')
    for r in g.itertuples():
        b = B[(B.ticker == r.ticker) & (B.t0 == r.base_t0)]
        if len(b) < 5: continue
        lv = np.log(b.vwap.values.astype(float)); q = b.volume.values.astype(float)
        m = np.average(lv, weights=q); sd = np.sqrt(np.average((lv - m) ** 2, weights=q))
        zz[r.id] = (lv[-1] - m) / sd if sd > 0 else np.nan
E['z_since'] = E.id.map(zz); E['spike_mag'] = E.hi2 / E.pcl - 1
S = ld('data/news/pr_fill_pso_core/sim.parquet'); S['id'] = S.id.astype(str)
S = S.merge(E[['id', 'z_since', 'spike_mag']], on='id', how='left')
B = pd.read_parquet('data/borrow_ibkr/signals_file_pso_core_signals.parquet'); B['day'] = pd.to_datetime(B.date).dt.strftime('%Y-%m-%d')
B = B[['ticker', 'day', 'status', 'px', 'avail_prev', 'avail_open', 'avail_close']].drop_duplicates(['ticker', 'day'])
S = S.merge(B, on=['ticker', 'day'], how='left')
av = np.select([S.t0 < 8 * 3600 + 50 * 60, S.t0 <= 16 * 3600 + 39 * 60], [S.avail_prev, S.avail_open], S.avail_close)
S['borrow'] = (S.status == 'ok') & (av * S.px >= 5000)
r = pl_ib(S.reset_index(drop=True), 'step 5s|500bp', 'step30 fb300', 'short'); S['p'] = r.ib.values
S = S[r.f.astype(bool).values & (S.s >= 1) & S.borrow].copy()
YRS = 3.2


def show(nm, g):
    q = g.p.sort_values(ascending=False)
    yr = ' / '.join(f'{pf(z.p):.2f}' for _, z in g.groupby(g.day.str[:4]))
    return f'| {nm} | {len(g)} | {g.p.sum() / YRS:,.0f} | {g.p.mean() / 50:+.2f} % | {pf(g.p):.2f} ({pf(q.iloc[3:]):.2f}) | {yr} |'


print('# §30z — the no-news core fade × z-score × spike size (causal borrow; step 5 s, IBKR fees, \\$5k)\n')
print('| set | fills | \\$ / yr | per fill | PF (w/o top 3) | PF 2023 / 24 / 25 / 26 |'); print('|---|---|---|---|---|---|')
z = S.z_since <= -1.15; pre = S.sess == 'pre'
for nm, m in [('no-news core, all', S.index == S.index), ('… z ≤ −1.15 (the news spec)', z), ('… z > −1.15', ~z),
              ('… z ≤ −1.15, premarket', z & pre), ('… z ≤ −1.15, regular hours', z & ~pre)]:
    print(show(nm, S[m]))
for lo, hi in ((0.1, 0.3), (0.3, 0.5), (0.5, 9), (1.0, 9)):
    m = S.spike_mag.between(lo, hi, inclusive='left')
    print(show(f'spike +{lo:.0%}-{hi:.0%}, all' if hi < 9 else f'spike ≥ +{lo:.0%}, all', S[m]))
    print(show(f'spike +{lo:.0%}-{hi:.0%}, z ≤ −1.15' if hi < 9 else f'spike ≥ +{lo:.0%}, z ≤ −1.15', S[m & z]))
print('\ntercile edges of spike_mag inside z ≤ −1.15:', S[z].spike_mag.quantile([1 / 3, 2 / 3]).round(3).tolist())
print(tab_ := pd.Series({str(k): f'{len(g)} · PF {pf(g.p):.2f}' for k, g in S[z].groupby(pd.qcut(S[z].spike_mag, 3), observed=True)}).to_markdown())
