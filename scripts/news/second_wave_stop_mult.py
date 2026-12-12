#!/usr/bin/env python3
r"""§30l — the wave stop's VOLUME BAR (user 2026-12-12: "What if we required the volume to be 1.2x or 1.5x the reference volume?").
The §30e fade unchanged (≥ \$1, borrowable, maker short at minute 8, IBKR fees, \$5k); the block-minute stop over minutes 9-38 with the
volume condition sh_k > m × max(minute 0, minute 1), m = 0.8 / 1.0 / 1.2 / 1.5, and the close above the previous minute's close.
Covers at the stop minute's end + 3 s: the step-1 s ratchet (≤ +5 %; §30k's spec, the unfilled part rides to the +30 min exit) and
the marketable take (§30g). Cover fills: the existing stop-cover sims (pr_fill_wavestop2/3/4) + the missing signals in a fresh
data/news/pr_fill_wavestop6/.
    cd research && python3 scripts/news/second_wave_stop_mult.py events && <the sim> && python3 scripts/news/second_wave_stop_mult.py report
"""
import os, sys
CMD = sys.argv[1]; sys.argv = sys.argv[:1]
import numpy as np, pandas as pd
exec(open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0])     # pl_ib(), side_fee(), pf(), ld()
src = open('scripts/news/second_wave_stop_entry.py').read()
exec(src[src.index("X = pd.read_parquet('data/news/second_wave/events.parquet')"):src.index('def stop_minute')])   # S, MG, ENTRIES
MULTS = (0.8, 1.0, 1.2, 1.5)


def stop_minute(x, mult):
    m = MG.get(x.base)
    if m is None: return np.nan
    for k in range(9, 39):
        if k not in m.index or k - 1 not in m.index: continue
        if m.at[k, 'sh'] > mult * x.ref_sh and m.at[k, 'cl'] == m.at[k, 'cl'] and m.at[k, 'cl'] > m.at[k - 1, 'cl']: return k
    return np.nan


def caches():
    fs = [f'data/news/pr_fill_wavestop{n}/sim.parquet' for n in ('2', '3', '4', '6')]
    return pd.concat([ld(f) for f in fs if os.path.exists(f)]).drop_duplicates(['ticker', 'day', 't0']).set_index(['ticker', 'day', 't0'])


if CMD == 'events':
    have = caches().index
    need = set()
    for x in S.drop_duplicates('base').itertuples():
        for mult in MULTS:
            sk = stop_minute(x, mult)
            if sk == sk:
                key = (x.ticker, x.day, int(x.base_t0 + 60 * (sk + 1)))
                if key not in have: need.add(key + (x.sess, x.adv20_prior))
    E = pd.DataFrame(sorted(need), columns=['ticker', 'day', 't0', 'sess', 'adv20_prior'])
    E['id'] = 'stop6:' + E.ticker + ':' + E.day + ':' + E.t0.astype(str); E['event'] = 'wave_stop'
    for c in ('f_5', 'f_1800', 'w_5'): E[c] = np.nan
    E.to_parquet('data/news/second_wave/stop_cover_events6.parquet', index=False); print(len(E), 'new cover events'); sys.exit()

CV = caches()
print('# §30l — the wave stop\'s volume bar: m × max(minute 0, minute 1) (≥ \\$1, borrowable; block minutes 9-38; IBKR fees, \\$5k)\n')
rows = []
for k in ENTRIES:
    r = pl_ib(S.reset_index(drop=True), k, 'step30 fb300', 'short')
    for mult in (None,) + MULTS:
        for cov in (('take|500bp', 'step 1s|500bp') if mult else ('-',)):
            out = []
            for i, x in enumerate(S.itertuples()):
                q, px, tf = S['q_' + k].iloc[i], S['px_' + k].iloc[i], S['t_' + k].iloc[i]
                if not (q > 0) or not (x.s >= 1 and x.borrow): continue
                base_p = r.ib.iloc[i]; p, stopped = base_p, False
                sk = stop_minute(x, mult) if mult else np.nan
                if sk == sk:
                    if tf == tf and tf > 60 * (sk - 8): continue
                    key = (x.ticker, x.day, int(x.base_t0 + 60 * (sk + 1)))
                    if key in CV.index and CV.loc[key, 'q_' + cov] > 0:
                        c = CV.loc[key]; pc = c['px_' + cov]
                        frac = 1.0 if cov == 'take|500bp' else min(1.0, c['q_' + cov] / (5000.0 / c['s']))
                        taken = c['tk_' + cov] / max(c['q_' + cov], 1)
                        V0, V1 = px * q * frac, pc * q * frac
                        part = V0 - V1 - side_fee(pd.Series([q * frac]), pd.Series([V0]), pd.Series([0.0]), pd.Series([q * frac]), pd.Series([px])).iloc[0] \
                               - side_fee(pd.Series([q * frac]), pd.Series([V1]), pd.Series([q * frac * taken]), pd.Series([q * frac * (1 - taken)]), pd.Series([pc])).iloc[0] - 0.0000206 * V0
                        p = part + (1 - frac) * base_p; stopped = True
                out.append(dict(p=p, stopped=stopped, day=x.day))
            g = pd.DataFrame(out); p = g.p; s = p.sort_values(ascending=False)
            rows.append(dict(entry=k, vol_bar=f'{mult}×' if mult else 'no stop', cover=cov, fills=len(p), stopped=int(g.stopped.sum()), usd=round(p.sum()),
                             PF=round(pf(p), 2), PF_wo3=round(pf(s.iloc[3:]), 2), win=round((p > 0).mean() * 100), worst=round(p.min()),
                             stopped_mean_pct=round(g.p[g.stopped].mean() / 50, 2) if g.stopped.any() else np.nan,
                             PF_H1=round(pf(p[g.day < '2026-05-25']), 2), PF_H2=round(pf(p[g.day >= '2026-05-25']), 2)))
print(pd.DataFrame(rows).to_markdown(index=False))
