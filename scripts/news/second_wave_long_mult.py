#!/usr/bin/env python3
r"""§30m — the second wave as a LONG momentum entry with a VOLUME BAR (user 2026-12-12: "What if for momentum entries on the long side
we required the volume to be 1.5x the reference volume? That could be something to that."). Events: §30's 709 thin-name news spikes.
Entry: the first block minute k in 4-38 with share volume ≥ m × max(minute 0, minute 1) and the close above the previous minute's,
m = 1.0 / 1.5 / 2 / 3; the long at the end of minute k + 3 s (pr_fill_sim.py --side long → data/news/pr_fill_wavelong2/, a fresh
cache); exit the maker step30 fb300 at +30 min; IBKR fees; \$5k; no stop.
    cd research && python3 scripts/news/second_wave_long_mult.py events && <the sim> && python3 scripts/news/second_wave_long_mult.py report
"""
import sys
CMD = sys.argv[1]; sys.argv = sys.argv[:1]
import numpy as np, pandas as pd
exec(open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0])     # pl_ib(), pf(), ld()
X = pd.read_parquet('data/news/second_wave/events.parquet'); X['id'] = X.id.astype(str)
M = pd.read_parquet('data/news/second_wave/minutes.parquet'); M['id'] = M.id.astype(str)
MG = {i: g.set_index('k') for i, g in M.groupby('id')}
MULTS = (1.0, 1.5, 2.0, 3.0)


def entry_minute(x, mult):
    m = MG.get(x.id)
    if m is None: return np.nan
    for k in range(4, 39):
        if k not in m.index or k - 1 not in m.index: continue
        if m.at[k, 'sh'] >= mult * x.ref_sh and m.at[k, 'cl'] == m.at[k, 'cl'] and m.at[k, 'cl'] > m.at[k - 1, 'cl']: return k
    return np.nan


rows = []
for x in X.itertuples():
    for mult in MULTS:
        k = entry_minute(x, mult)
        if k == k: rows.append(dict(base=x.id, mult=mult, k=int(k), ticker=x.ticker, day=x.day, t0=int(x.t0 + 60 * (k + 1)), sess=x.sess, adv20_prior=x.adv20_prior))
T = pd.DataFrame(rows)
if CMD == 'events':
    print(T.groupby('mult').size().to_dict(), 'entries by m')
    E = T.drop_duplicates(['ticker', 'day', 't0'])[['ticker', 'day', 't0', 'sess', 'adv20_prior']].copy()
    E['id'] = 'wl2:' + E.ticker + ':' + E.day + ':' + E.t0.astype(str); E['event'] = 'wave_long'
    for c in ('f_5', 'f_1800', 'w_5'): E[c] = np.nan
    E.to_parquet('data/news/second_wave/long_events2.parquet', index=False); print(len(E), 'entry signals'); sys.exit()

SIM = ld('data/news/pr_fill_wavelong2/sim.parquet')
D = T.merge(SIM, on=['ticker', 'day', 't0'], how='inner', suffixes=('', '_s')).reset_index(drop=True)
D['year_half'] = np.where(D.day < '2026-05-25', 'H1', 'H2')
print('# §30m — the second-wave LONG with a volume bar (first minute 4-38 with ≥ m × the spike\'s busiest minute, closing up; IBKR fees, \\$5k, +30 min)\n')
out = []
for k in ('take|500bp', 'take1 3s|200bp', 'step 1s|500bp', 'step 3s|500bp'):
    r = pl_ib(D, k, 'step30 fb300', 'long'); D['p'] = r.ib.values; D['f'] = r.f.astype(bool).values
    for mult in MULTS:
        for nm, m in (('all', D.s > 0), ('≥ \\$1', D.s >= 1), ('< \\$1', D.s < 1), ('entry minute 4-8', D.k <= 8), ('entry minute 9-38', D.k >= 9)):
            g = D[(D.mult == mult) & m & D.f]; p = g.p; s = p.sort_values(ascending=False)
            out.append(dict(entry=k, m=mult, set=nm, fills=len(p), usd=round(p.sum()), mean_pct=round(p.mean() / 50, 2) if len(p) else np.nan,
                            PF=round(pf(p), 2), PF_wo3=round(pf(s.iloc[3:]), 2), win=round((p > 0).mean() * 100) if len(p) else np.nan,
                            PF_H1=round(pf(p[g.year_half == 'H1']), 2), PF_H2=round(pf(p[g.year_half == 'H2']), 2)))
print(pd.DataFrame(out).to_markdown(index=False))
