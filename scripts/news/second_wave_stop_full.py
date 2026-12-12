#!/usr/bin/env python3
r"""§30g — the WAVE STOP over the whole hold, and a +5 % close condition (user 2026-12-12: "let's extend this to the entire time
the trade is in force" + "rather [than] just closing above the previous minute's close, maybe we could make it 5%. High volume
just by itself isn't dangerous."). The §30e fade (no wave by minute 8 → short at minute 8, maker entry, ≥ \$1, borrowable, \$5k,
IBKR fees) with the stop watched every minute 9-38 (the +30 min exit lands just after minute 39 starts):
  'up'   a minute with more shares than max(minute 0, minute 1) closing above the previous minute's close (§30f, now to 38)
  'up5'  the same with the close ≥ 1.05 × the previous minute's close
data/news/second_wave/wave_stops.parquet (the stop minute per event); the cover = a marketable buy (take ≤ +5 %) at the end of
the stop minute + 3 s (pr_fill_sim.py --side long → data/news/pr_fill_wavestop/sim.parquet, a fresh cache). A stop before the
maker entry filled = no trade. §30f's 9-20 'up' stop shown for comparison.
    cd research && python3 scripts/news/second_wave_stop_full.py > data/news/pr_fill_wavefade/stop_full.md
"""
import sys
sys.argv = sys.argv[:1]
import numpy as np, pandas as pd
exec(open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0])     # pl_ib(), side_fee(), pf(), ld()
X = pd.read_parquet('data/news/second_wave/events.parquet')[['id', 't0', 'wave']]
A = ld('data/news/pr_fill_wavefade/sim.parquet'); A = A[A.id.str.startswith('sw:')]
A = A.merge(pd.read_parquet('data/news/second_wave/fade_events.parquet')[['id', 'sig']], on='id', how='left', suffixes=('', '_e'))
A = A[A.sig == 'no_wave_min8']; A['base'] = A.id.str[3:]
L = ld('data/news/pr_fill_wavefade/sim_latewave.parquet'); L['base'] = L.id.str[5:]
S = pd.concat([A, L], ignore_index=True)
S['base_t0'] = S.base.map(X.assign(id=X.id.astype(str)).set_index('id').t0)
B = pd.concat([pd.read_parquet(f'data/borrow_ibkr/signals_file_{n}.parquet') for n in ('nowave_fade_signals', 'latewave_fade_signals')])
B['day'] = pd.to_datetime(B.date).dt.strftime('%Y-%m-%d'); B['borrow'] = (B.status == 'ok') & (B.avail_known * B.px >= 5000)
S = S.merge(B[['ticker', 'day', 'borrow']].drop_duplicates(['ticker', 'day']), on=['ticker', 'day'], how='left')
S['borrow'] = S.borrow.fillna(False).astype(bool)
ST = pd.read_parquet('data/news/second_wave/wave_stops.parquet'); ST['id'] = ST.id.astype(str)
CV = ld('data/news/pr_fill_wavestop/sim.parquet').set_index(['ticker', 'day', 't0'])
WAVE = X.assign(id=X.id.astype(str)).set_index('id').wave


def book(k, var, last_k):
    r = pl_ib(S.reset_index(drop=True), k, 'step30 fb300', 'short')
    q, px, tf = S['q_' + k].values, S['px_' + k].values, S['t_' + k].values
    stops = ST[ST['var'] == var].set_index('id').stop_k
    out = []
    for i, x in enumerate(S.itertuples()):
        if not (q[i] > 0): continue
        sk = stops.get(x.base, np.nan) if var != 'v30f' else (WAVE.get(x.base, np.nan) if WAVE.get(x.base, np.nan) == WAVE.get(x.base, np.nan) and WAVE.get(x.base) > 8 else np.nan)
        p = r.ib.iloc[i]; stopped = False
        if sk == sk and sk <= last_k:
            t_stop = 60 * (sk - 8)                                              # seconds after the minute-8 signal
            if tf[i] == tf[i] and tf[i] > t_stop: continue                      # the stop came before the entry filled: no trade
            key = (x.ticker, x.day, int(x.base_t0 + 60 * (sk + 1)))
            if key in CV.index and CV.loc[key, 'q_take|500bp'] > 0:
                pc = CV.loc[key, 'px_take|500bp']; V0, V1 = px[i] * q[i], pc * q[i]
                p = V0 - V1 - side_fee(pd.Series([q[i]]), pd.Series([V0]), pd.Series([0.0]), pd.Series([q[i]]), pd.Series([px[i]])).iloc[0] \
                    - side_fee(pd.Series([q[i]]), pd.Series([V1]), pd.Series([q[i]]), pd.Series([0.0]), pd.Series([pc])).iloc[0] - 0.0000206 * V0
                stopped = True
        out.append(dict(p=p, stopped=stopped, s=x.s, borrow=x.borrow, day=x.day, sk=sk))
    return pd.DataFrame(out)


print('# §30g — the wave stop over the whole hold, and the +5 % close condition (≥ \\$1, borrowable; IBKR fees, \\$5k)\n')
rows = []
for k in ('step 5s|500bp', 'join touch 60s|50bp'):
    for nm, var, last in (('no stop (§30e)', 'none', -1), ('§30f: up, minutes 9-20', 'v30f', 20), ("'up', minutes 9-38", 'up', 38), ("'up5' (+5 %), minutes 9-38", 'up5', 38)):
        R = book(k, var, last) if var != 'none' else book(k, 'up', -1)
        g = R[(R.s >= 1) & R.borrow]; p = g.p; s = p.sort_values(ascending=False)
        rows.append(dict(entry=k, rule=nm, fills=len(p), stopped=int(g.stopped.sum()), usd=round(p.sum()), mean_pct=round(p.mean() / 50, 2),
                         PF=round(pf(p), 2), PF_wo3=round(pf(s.iloc[3:]), 2), win=round((p > 0).mean() * 100), worst=round(p.min()),
                         stopped_mean_pct=round(g.p[g.stopped].mean() / 50, 2) if g.stopped.any() else np.nan,
                         PF_H1=round(pf(p[g.day < '2026-05-25']), 2), PF_H2=round(pf(p[g.day >= '2026-05-25']), 2)))
print(pd.DataFrame(rows).to_markdown(index=False))
