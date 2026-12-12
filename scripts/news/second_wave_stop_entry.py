#!/usr/bin/env python3
r"""§30h — the wave stop on "above our ENTRY" (user 2026-12-12: "What if we instead closed out the trade if it's above our entry
price instead of requiring it to be up 5% from the last minute?"). The §30e fade (≥ \$1, borrowable, maker entry at minute 8,
IBKR fees, \$5k), stops watched every minute 9-38, the cover = a marketable buy 3 s after the stop minute ends:
  'up'          more shares than max(minute 0, minute 1) AND the close above the previous minute's close (§30g)
  'vol+entry'   more shares than max(minute 0, minute 1) AND the close above OUR SHORT'S ENTRY price
  'entry only'  the close above the entry price, any volume (a plain breakeven stop — the reference)
The stop minute depends on each trade's own fill price (per entry rule). Covers: `pr_fill_sim.py --side long` at every needed
stop signal (data/news/second_wave/stop_cover_events2.parquet → data/news/pr_fill_wavestop2/sim.parquet, a fresh cache).
    cd research && python3 scripts/news/second_wave_stop_entry.py events     # → the cover events (then run the sim)
    cd research && python3 scripts/news/second_wave_stop_entry.py report > data/news/pr_fill_wavefade/stop_entry.md
"""
import os, sys
CMD = sys.argv[1]; sys.argv = sys.argv[:1]
import numpy as np, pandas as pd
exec(open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0])     # pl_ib(), side_fee(), pf(), ld()
X = pd.read_parquet('data/news/second_wave/events.parquet'); X['id'] = X.id.astype(str)
A = ld('data/news/pr_fill_wavefade/sim.parquet'); A = A[A.id.str.startswith('sw:')]
A = A.merge(pd.read_parquet('data/news/second_wave/fade_events.parquet')[['id', 'sig']], on='id', how='left', suffixes=('', '_e'))
A = A[A.sig == 'no_wave_min8']; A['base'] = A.id.str[3:]
L = ld('data/news/pr_fill_wavefade/sim_latewave.parquet'); L['base'] = L.id.str[5:]
S = pd.concat([A, L], ignore_index=True).merge(X[['id', 't0', 'ref_sh', 'adv20_prior']].rename(columns={'id': 'base', 't0': 'base_t0'}), on='base', how='left')
B = pd.concat([pd.read_parquet(f'data/borrow_ibkr/signals_file_{n}.parquet') for n in ('nowave_fade_signals', 'latewave_fade_signals')])
B['day'] = pd.to_datetime(B.date).dt.strftime('%Y-%m-%d'); B['borrow'] = (B.status == 'ok') & (B.avail_known * B.px >= 5000)
S = S.merge(B[['ticker', 'day', 'borrow']].drop_duplicates(['ticker', 'day']), on=['ticker', 'day'], how='left')
S['borrow'] = S.borrow.fillna(False).astype(bool)
M = pd.read_parquet('data/news/second_wave/minutes.parquet'); M['id'] = M.id.astype(str)
MG = {i: g.set_index('k') for i, g in M[M.id.isin(S.base)].groupby('id')}
ENTRIES = ('step 5s|500bp', 'join touch 60s|50bp')


def stop_minute(x, px, rule):
    m = MG.get(x.base)
    if m is None or not (px > 0): return np.nan
    for k in range(9, 39):
        if k not in m.index or k - 1 not in m.index: continue
        sh, cl, pc = m.at[k, 'sh'], m.at[k, 'cl'], m.at[k - 1, 'cl']
        if cl != cl: continue
        if rule == 'up' and sh > x.ref_sh and pc == pc and cl > pc: return k
        if rule == 'vol+entry' and sh > x.ref_sh and cl > px: return k
        if rule == 'entry only' and cl > px: return k
    return np.nan


RULES = ('up', 'vol+entry', 'entry only')
if CMD == 'events':
    need = set()
    for k in ENTRIES:
        for x in S.itertuples():
            q, px = getattr(x, 'q_' + k.replace(' ', '_').replace('|', '_'), None), None
        for i, x in enumerate(S.itertuples()):
            q, px = S['q_' + k].iloc[i], S['px_' + k].iloc[i]
            if not (q > 0): continue
            for rule in RULES:
                sk = stop_minute(x, px, rule)
                if sk == sk: need.add((x.ticker, x.day, int(x.base_t0 + 60 * (sk + 1)), x.sess, x.adv20_prior))
    E = pd.DataFrame(sorted(need), columns=['ticker', 'day', 't0', 'sess', 'adv20_prior'])
    E['id'] = 'stop2:' + E.ticker + ':' + E.day + ':' + E.t0.astype(str); E['event'] = 'wave_stop'
    for c in ('f_5', 'f_1800', 'w_5'): E[c] = np.nan
    E.to_parquet('data/news/second_wave/stop_cover_events2.parquet', index=False); print(len(E), 'cover events')
    sys.exit()

CV = ld('data/news/pr_fill_wavestop2/sim.parquet').set_index(['ticker', 'day', 't0'])
print('# §30h — the stop on "above our entry" vs "closes up" (≥ \\$1, borrowable; minutes 9-38; IBKR fees, \\$5k)\n')
rows = []
for k in ENTRIES:
    r = pl_ib(S.reset_index(drop=True), k, 'step30 fb300', 'short')
    for rule in ('none',) + RULES:
        out = []
        for i, x in enumerate(S.itertuples()):
            q, px, tf = S['q_' + k].iloc[i], S['px_' + k].iloc[i], S['t_' + k].iloc[i]
            if not (q > 0) or not (x.s >= 1 and x.borrow): continue
            p, stopped = r.ib.iloc[i], False
            sk = stop_minute(x, px, rule) if rule != 'none' else np.nan
            if sk == sk:
                if tf == tf and tf > 60 * (sk - 8): continue
                key = (x.ticker, x.day, int(x.base_t0 + 60 * (sk + 1)))
                if key in CV.index and CV.loc[key, 'q_take|500bp'] > 0:
                    pc = CV.loc[key, 'px_take|500bp']; V0, V1 = px * q, pc * q
                    p = V0 - V1 - side_fee(pd.Series([q]), pd.Series([V0]), pd.Series([0.0]), pd.Series([q]), pd.Series([px])).iloc[0] \
                        - side_fee(pd.Series([q]), pd.Series([V1]), pd.Series([q]), pd.Series([0.0]), pd.Series([pc])).iloc[0] - 0.0000206 * V0
                    stopped = True
            out.append(dict(p=p, stopped=stopped, day=x.day))
        g = pd.DataFrame(out); p = g.p; s = p.sort_values(ascending=False)
        rows.append(dict(entry=k, stop=rule, fills=len(p), stopped=int(g.stopped.sum()), usd=round(p.sum()), mean_pct=round(p.mean() / 50, 2),
                         PF=round(pf(p), 2), PF_wo3=round(pf(s.iloc[3:]), 2), win=round((p > 0).mean() * 100), worst=round(p.min()),
                         stopped_mean_pct=round(g.p[g.stopped].mean() / 50, 2) if g.stopped.any() else np.nan,
                         PF_H1=round(pf(p[g.day < '2026-05-25']), 2), PF_H2=round(pf(p[g.day >= '2026-05-25']), 2)))
print(pd.DataFrame(rows).to_markdown(index=False))
