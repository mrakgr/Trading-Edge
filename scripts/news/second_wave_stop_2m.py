#!/usr/bin/env python3
r"""§30i — the wave stop on 2-MINUTE windows (user 2026-12-12: "We'll keep the initial spike detector the same, but I'd like to test
out using 2m windows to find the max volume inside the initial 4m window. Then I'd like to test the stops using the same rule,
but 2m windows instead of the 1m." — toward GapFader HV). The §30e fade unchanged (spike, no wave by minute 8 on 1-minute bars,
maker short at minute 8, ≥ \$1, borrowable, IBKR fees, \$5k); the stop variants, all watched to minute 38:
  '1m'          §30g: a minute with more shares than max(minute 0, minute 1), closing above the previous minute's close
  '2m rolling'  REF2 = the most shares in any 2-minute window inside minutes 0-3 ({0,1}, {1,2}, {2,3}); every minute k ≥ 10, the
                window {k−1, k}: more shares than REF2 and its close (minute k's) above the close of the window before ({k−3, k−2})
  '2m blocks'   REF2 as above; the non-overlapping windows {9,10}, {11,12}, … checked at their end: more shares than REF2, close up
The cover = a marketable buy 3 s after the stop window ends (pr_fill_sim.py --side long at every needed stop signal, a fresh cache
data/news/pr_fill_wavestop3/).
    cd research && python3 scripts/news/second_wave_stop_2m.py events && <the sim> && python3 scripts/news/second_wave_stop_2m.py report
"""
import os, sys
CMD = sys.argv[1]; sys.argv = sys.argv[:1]
import numpy as np, pandas as pd
exec(open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0])     # pl_ib(), side_fee(), pf(), ld()
src = open('scripts/news/second_wave_stop_entry.py').read()
exec(src[src.index("X = pd.read_parquet('data/news/second_wave/events.parquet')"):src.index('def stop_minute')])   # S, MG, ENTRIES


def ref2(m):
    sh = [m.at[k, 'sh'] if k in m.index else 0 for k in range(4)]
    return max(sh[0] + sh[1], sh[1] + sh[2], sh[2] + sh[3])


def stop_minute(x, rule):
    m = MG.get(x.base)
    if m is None: return np.nan
    g = lambda k, c: m.at[k, c] if k in m.index else np.nan
    if rule == '1m':
        for k in range(9, 39):
            if g(k, 'sh') > x.ref_sh and g(k, 'cl') > g(k - 1, 'cl'): return k
        return np.nan
    R2 = ref2(m)
    ks = range(10, 39) if rule == '2m rolling' else range(10, 39, 2)
    for k in ks:
        v = (g(k - 1, 'sh') or 0) + (g(k, 'sh') or 0)
        if v > R2 and g(k, 'cl') > g(k - 2, 'cl'): return k
    return np.nan


RULES = ('1m', '2m rolling', '2m blocks')
if CMD == 'events':
    need = set()
    for x in S.itertuples():
        for rule in RULES:
            sk = stop_minute(x, rule)
            if sk == sk: need.add((x.ticker, x.day, int(x.base_t0 + 60 * (sk + 1)), x.sess, x.adv20_prior))
    E = pd.DataFrame(sorted(need), columns=['ticker', 'day', 't0', 'sess', 'adv20_prior'])
    E['id'] = 'stop3:' + E.ticker + ':' + E.day + ':' + E.t0.astype(str); E['event'] = 'wave_stop'
    for c in ('f_5', 'f_1800', 'w_5'): E[c] = np.nan
    E.to_parquet('data/news/second_wave/stop_cover_events3.parquet', index=False); print(len(E), 'cover events'); sys.exit()

CV = ld('data/news/pr_fill_wavestop3/sim.parquet').set_index(['ticker', 'day', 't0'])
print('# §30i — the wave stop on 2-minute windows vs 1-minute (≥ \\$1, borrowable; watched to minute 38; IBKR fees, \\$5k)\n')
rows = []
for k in ENTRIES:
    r = pl_ib(S.reset_index(drop=True), k, 'step30 fb300', 'short')
    for rule in ('none',) + RULES:
        out = []
        for i, x in enumerate(S.itertuples()):
            q, px, tf = S['q_' + k].iloc[i], S['px_' + k].iloc[i], S['t_' + k].iloc[i]
            if not (q > 0) or not (x.s >= 1 and x.borrow): continue
            p, stopped = r.ib.iloc[i], False
            sk = stop_minute(x, rule) if rule != 'none' else np.nan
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
