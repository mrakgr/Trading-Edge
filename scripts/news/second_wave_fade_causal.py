#!/usr/bin/env python3
r"""§30e — the CAUSAL "no second wave by minute 8" fade (fixes §30d's lookahead: §30d's no-wave group was defined by no wave in
minutes 4-20 while shorting at minute 8; here the spikes whose wave came AFTER minute 8 are included, shorted at minute 8 too —
pr_fill_sim.py on data/news/second_wave/fade_events_latewave.parquet → data/news/pr_fill_wavefade/sim_latewave.parquet).
Maker-only entries (step 5 s ratchet ≤ s − 5 %, join touch 60 s), maker cover step30 with the 300 s fallback, +30 min, IBKR
fees, \$5k. Borrow: IBorrowDesk (acct 2) for both lists; borrowable = ≥ \$5k available before the signal; an intraday short pays
no borrow fee.
    cd research && python3 scripts/news/second_wave_fade_causal.py > data/news/pr_fill_wavefade/causal.md
"""
import sys
sys.argv = sys.argv[:1]
import numpy as np, pandas as pd
exec(open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0])     # pl_ib(), pf(), ld()
A = ld('data/news/pr_fill_wavefade/sim.parquet').merge(pd.read_parquet('data/news/second_wave/fade_events.parquet')[['id', 'sig']], on='id', how='left', suffixes=('', '_e'))
L = ld('data/news/pr_fill_wavefade/sim_latewave.parquet'); L['sig'] = 'late_wave_min8'
S = pd.concat([A[A.sig == 'no_wave_min8'], L], ignore_index=True)
B = pd.concat([pd.read_parquet(f'data/borrow_ibkr/signals_file_{n}.parquet') for n in ('nowave_fade_signals', 'latewave_fade_signals')])
B['day'] = pd.to_datetime(B.date).dt.strftime('%Y-%m-%d'); B['borrow'] = (B.status == 'ok') & (B.avail_known * B.px >= 5000)
S = S.merge(B[['ticker', 'day', 'borrow']].drop_duplicates(['ticker', 'day']), on=['ticker', 'day'], how='left')
S['borrow'] = S.borrow.fillna(False).astype(bool)
print('# §30e — the causal fade: spikes with no second wave by minute 8, shorted at minute 8 (maker ratchets, IBKR fees, \\$5k)\n')
print(f'{len(S)} events ({S.sig.value_counts().to_dict()}); borrowable {S.borrow.mean() * 100:.0f} %.\n')
rows = []
for k in ('step 5s|500bp', 'step 3s|500bp', 'join touch 60s|50bp', 'join touch 300s|50bp'):
    r = pl_ib(S, k, 'step30 fb300', 'short'); S['p'] = r.ib.values; S['f'] = r.f.astype(bool).values
    for nm, m in [('all', S.f), ('price ≥ \\$1', S.f & (S.s >= 1)), ('≥ \\$1, borrowable', S.f & (S.s >= 1) & S.borrow),
                  ('< \\$1', S.f & (S.s < 1)), ('late waves only', S.f & (S.sig == 'late_wave_min8'))]:
        g = S[m]; s = g.p.sort_values(ascending=False)
        rows.append(dict(entry=k, set=nm, fills=len(g), usd=round(g.p.sum()), mean_pct=round(g.p.mean() / 50, 2) if len(g) else np.nan,
                         PF=round(pf(g.p), 2), PF_wo3=round(pf(s.iloc[3:]), 2), win=round((g.p > 0).mean() * 100) if len(g) else np.nan,
                         worst=round(g.p.min()) if len(g) else np.nan, PF_H1=round(pf(g[g.day < '2026-05-25'].p), 2), PF_H2=round(pf(g[g.day >= '2026-05-25'].p), 2)))
print(pd.DataFrame(rows).to_markdown(index=False))
