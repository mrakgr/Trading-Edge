#!/usr/bin/env python3
r"""§30d — FADING the second wave with real fills (user 2026-12-12: "while the second wave was a disappointment from a momentum
perspective, it never occurred to me that the increased liquidity and narrower spreads might make the fade trades … profitable.
We should test that." + "we want to use ratchet [maker] orders for entries and exits. Market order would make anything
unprofitable."). Events: §30's 709 thin-name spikes (data/news/second_wave/fade_events.parquet): the 311 SECOND WAVES (short at
the end of the wave minute) and the 398 spikes without one (short at the end of minute 8). pr_fill_sim.py --side short
--delays 3 (→ data/news/pr_fill_wavefade/sim.parquet: Massive NBBO quotes, the bulk prints, the queue model, latency 216 ms).
MAKER-ONLY entries (a sell resting above the bid is allowed under SSR): step (the ratchet), peg inside, join touch; MAKER
covers stepping every 3/10/30 s with a take only after 300 s (the ratchet's fallback); exit at +30 min. IBKR Tiered fees
(pr_book_ibkr_fees.pl_ib), \$5k a signal, no borrow yet.
    cd research && python3 scripts/news/second_wave_fade_report.py > data/news/pr_fill_wavefade/report.md
"""
import sys
sys.argv = sys.argv[:1]
import numpy as np, pandas as pd
exec(open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0])     # pl_ib(), pf(), ld()
S = ld('data/news/pr_fill_wavefade/sim.parquet')
E = pd.read_parquet('data/news/second_wave/fade_events.parquet')[['id', 'sig']]
S = S.merge(E, on='id', how='left', suffixes=('', '_e'))
S = S.merge(pd.read_parquet('data/news/second_wave/fade_ssr.parquet')[['id', 'ssr']], on='id', how='left')
S['year'] = S.day.str[:4]
rows = []
for k in ('step 3s|500bp', 'step 1s|500bp', 'step 5s|500bp', 'peg inside 300s|500bp', 'peg inside 60s|500bp', 'join touch 60s|50bp', 'join touch 300s|50bp'):
    for x in ('step3 fb300', 'step10 fb300', 'step30 fb300'):
        r = pl_ib(S, k, x, 'short')
        for sig in ('second_wave', 'no_wave_min8'):
            m = (S.sig == sig).values & r.f.astype(bool).values
            p = r.ib[m]; s = p.sort_values(ascending=False)
            rows.append(dict(entry=k, exit=x, set=sig, fills=int(m.sum()), of=int((S.sig == sig).sum()), usd=round(p.sum()),
                             mean_pct=round(p.mean() / 50, 2) if len(p) else np.nan, PF=round(pf(p), 2), PF_wo3=round(pf(s.iloc[3:]), 2),
                             win=round((p > 0).mean() * 100), worst=round(p.min()) if len(p) else np.nan))
T = pd.DataFrame(rows)
print('# §30d — fading thin-name news spikes with maker ratchets (IBKR fees, \\$5k, +30 min; no borrow)\n')
print(T.to_markdown(index=False), '\n')
best = T[T.set == 'second_wave'].sort_values('PF', ascending=False).iloc[0]
r = pl_ib(S, best.entry, best.exit, 'short'); S['p'] = r.ib.values; S['f'] = r.f.astype(bool).values
print(f'## the second waves under {best.entry} / {best.exit}: by year, SSR\n')
W = S[(S.sig == 'second_wave') & S.f]
print(W.groupby('year').p.agg(['size', 'sum', 'mean', pf]).round(2).to_markdown(), '\n')
print(W.groupby('ssr').p.agg(['size', 'sum', 'mean', pf]).round(2).to_markdown(), '\n')
