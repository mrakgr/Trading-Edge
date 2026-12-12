#!/usr/bin/env python3
r"""§30f — the SECOND WAVE as a LONG entry, and as the STOP of the minute-8 fade (user 2026-12-12: "[the late waves'] profit factor
seems quite extreme. Could we take advantage of this on the long side?" + "We could also consider using the start of the second
wave as a stop for the short trade."). Long: pr_fill_sim.py --side long --delays 3 on the 311 second waves (the signal = the end
of the wave minute; data/news/second_wave/long_events.parquet → data/news/pr_fill_wavelong/sim.parquet), early (minutes 4-8)
vs late (9-20) waves; maker exit step30 fb300 at +30 min; IBKR fees; \$5k. Stopped short: §30e's minute-8 fade, but for the
spikes whose wave comes after minute 8 the short is COVERED at the wave signal — bought back at the long sim's marketable
fill there (take ≤ +5 %: a stop is a taker); the rest exit at +30 min as before.
    cd research && python3 scripts/news/second_wave_long_stop.py > data/news/pr_fill_wavefade/long_stop.md
"""
import sys
sys.argv = sys.argv[:1]
import numpy as np, pandas as pd
exec(open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0])     # pl_ib(), side_fee(), pf(), ld()
Lg = ld('data/news/pr_fill_wavelong/sim.parquet')
Ev = pd.read_parquet('data/news/second_wave/long_events.parquet')[['id', 'event', 'wave']]
Lg = Lg.merge(Ev, on='id', how='left', suffixes=('', '_e'))
print('# §30f — the second wave long, and the second wave as the stop of the minute-8 fade (IBKR fees, \\$5k)\n')
print('## LONG at the second-wave signal (exit step30 fb300 at +30 min)\n')
rows = []
for k in ('take|500bp', 'take|200bp', 'take1 3s|200bp', 'step 3s|500bp', 'join touch 60s|50bp'):
    r = pl_ib(Lg, k, 'step30 fb300', 'long')
    for nm, m in [('early wave (4-8)', Lg.event_e == 'early_wave'), ('late wave (9-20)', Lg.event_e == 'late_wave'),
                  ('late wave, ≥ \\$1', (Lg.event_e == 'late_wave') & (Lg.s >= 1)), ('all waves, ≥ \\$1', Lg.s >= 1)]:
        mm = m.values & r.f.astype(bool).values; p = r.ib[mm]; s = p.sort_values(ascending=False)
        rows.append(dict(entry=k, set=nm, fills=int(mm.sum()), usd=round(p.sum()), mean_pct=round(p.mean() / 50, 2) if len(p) else np.nan,
                         PF=round(pf(p), 2), PF_wo3=round(pf(s.iloc[3:]), 2), win=round((p > 0).mean() * 100) if len(p) else np.nan))
print(pd.DataFrame(rows).to_markdown(index=False), '\n')

# ---- the stopped short
A = ld('data/news/pr_fill_wavefade/sim.parquet').merge(pd.read_parquet('data/news/second_wave/fade_events.parquet')[['id', 'sig']], on='id', how='left', suffixes=('', '_e'))
N = A[A.sig == 'no_wave_min8'].copy()
L8 = ld('data/news/pr_fill_wavefade/sim_latewave.parquet')
B = pd.concat([pd.read_parquet(f'data/borrow_ibkr/signals_file_{n}.parquet') for n in ('nowave_fade_signals', 'latewave_fade_signals')])
B['day'] = pd.to_datetime(B.date).dt.strftime('%Y-%m-%d'); B['borrow'] = (B.status == 'ok') & (B.avail_known * B.px >= 5000)
bmap = B.drop_duplicates(['ticker', 'day']).set_index(['ticker', 'day']).borrow
cover = Lg.assign(base=Lg.id.str.replace('swL:', '', regex=False)).set_index('base')
print('## the minute-8 fade with the second wave as the STOP (late waves covered at the wave signal, marketable)\n')
rows = []
for k in ('step 5s|500bp', 'join touch 60s|50bp'):
    rN = pl_ib(N.reset_index(drop=True), k, 'step30 fb300', 'short')
    base_n = pd.DataFrame({'p': rN.ib.values, 'f': rN.f.astype(bool).values, 's': N.s.values, 'day': N.day.values, 'ticker': N.ticker.values, 'grp': 'no wave'})
    rL = pl_ib(L8.reset_index(drop=True), k, 'step30 fb300', 'short')
    q, px = L8['q_' + k].values, L8['px_' + k].values
    stopped = []
    for i, r in enumerate(L8.itertuples()):
        b = r.id.replace('swl8:', '')
        c = cover.loc[b] if b in cover.index else None
        if not (q[i] > 0) or c is None or not (c['q_take|500bp'] > 0):
            stopped.append(np.nan if not (q[i] > 0) else rL.ib.iloc[i]); continue
        pc = c['px_take|500bp']; V0, V1 = px[i] * q[i], pc * q[i]
        fee = side_fee(pd.Series([q[i]]), pd.Series([V0]), pd.Series([q[i] * 0]), pd.Series([q[i]]), pd.Series([px[i]])).iloc[0] + \
              side_fee(pd.Series([q[i]]), pd.Series([V1]), pd.Series([q[i]]), pd.Series([0.0]), pd.Series([pc])).iloc[0] + 0.0000206 * V0
        stopped.append(V0 - V1 - fee)
    base_l = pd.DataFrame({'p': stopped, 'p_nostop': rL.ib.values, 'f': q > 0, 's': L8.s.values, 'day': L8.day.values, 'ticker': L8.ticker.values, 'grp': 'late wave'})
    X = pd.concat([base_n, base_l], ignore_index=True)
    X['borrow'] = [bool(bmap.get((t, d), False)) for t, d in zip(X.ticker, X.day)]
    X = X[X.f & X.p.notna()]
    for nm, m in [('late waves: no stop (§30e)', None), ('late waves: STOPPED at the wave', X.grp == 'late wave'),
                  ('book ≥ \\$1, borrowable, NO stop', 'nostop'), ('book ≥ \\$1, borrowable, WAVE STOP', (X.s >= 1) & X.borrow),
                  ('book all prices, WAVE STOP', X.grp.notna())]:
        if m is None:
            g = X[X.grp == 'late wave']; p = g.p_nostop
        elif isinstance(m, str):
            g = X[(X.s >= 1) & X.borrow]; p = g.p.where(g.grp == 'no wave', g.p_nostop)
        else:
            g = X[m]; p = g.p
        s = p.sort_values(ascending=False)
        rows.append(dict(entry=k, set=nm, fills=len(p), usd=round(p.sum()), mean_pct=round(p.mean() / 50, 2), PF=round(pf(p), 2),
                         PF_wo3=round(pf(s.iloc[3:]), 2), win=round((p > 0).mean() * 100), worst=round(p.min()),
                         PF_H1=round(pf(p[g.day < '2026-05-25']), 2), PF_H2=round(pf(p[g.day >= '2026-05-25']), 2)))
print(pd.DataFrame(rows).to_markdown(index=False))
