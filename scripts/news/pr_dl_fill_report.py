#!/usr/bin/env python3
r"""Real fills for the HARD delisting short (2026-12-01): pr_fill_sim.py --side short on delisting_hard_short.parquet
(→ data/news/pr_fill_dl/sim.parquet), the SSR state from pr_ssr_state.py, the per-fill pnl of pr_book_pf.py (fees: maker
+0.20c, taker −0.30c a share; \$5k a signal; exit at release + 30 min). SSR-aware = TAKE the bid (≥ s − 5%) when SSR is off,
PEG one tick inside the bid for 300 s when it is on (Rule 201 forbids hitting the bid) — the reverse-split book's rule.
    cd research && python3 scripts/news/pr_dl_fill_report.py > data/news/pr_fill_dl/report.md
"""
import sys
sys.argv = sys.argv[:1]
import numpy as np, pandas as pd
src = open('scripts/news/pr_book_pf.py').read().split('# 1 reverse split')[0]
exec(src)                                      # MAKE, TAKE, pl(), ld(), ssr_aware(), pf()
d = ld('data/news/pr_fill_dl/sim.parquet').merge(pd.read_parquet('data/news/borrow/delisting_hard_ssr.parquet')[['id', 'ssr']], on='id')
d = d.merge(pd.read_parquet('data/news/borrow/delisting_hard_short.parquet')[['id', 'ibkr_borrowable', 'ibkr_fee', 'title']], on='id')
d['ibkr'] = np.where(d.ibkr_borrowable, 'borrowable', 'not / no data')


def row(name, p, f, sub=None):
    m = f if sub is None else (f & sub)
    x = p[m]; s = x.sort_values(ascending=False)
    return dict(rule=name, fills=int(m.sum()), of=int(len(p) if sub is None else sub.sum()), usd=round(x.sum()), PF=round(pf(x), 2),
                PF_wo_top3=round(pf(s.iloc[3:]), 2), win=f'{(x > 0).mean() * 100:.0f}%', worst=round(x.min()) if len(x) else np.nan)


rows = []
for ex in ('step30 fb1800', 'step10 fb300', 'bid'):
    p, f = ssr_aware(d, 'take|500bp', 'peg inside 300s|500bp', ex); rows.append(row(f'SSR-aware (take / peg 300 s), exit {ex}', p, f))
    for k in ('peg inside 300s|500bp', 'peg inside 60s|500bp', 'step 3s|500bp', 'join mid 300s|50bp'):
        p, f = pl(d, k, ex, 'short'); rows.append(row(f'{k} always, exit {ex}', p, f))
print('# The HARD delisting short — real fills (quotes, queue model, SSR), \\$5k a signal, exit +30 min\n')
print(f'{len(d)} signals ({d.ssr.sum()} with SSR on at the signal); IBKR borrowable {d.ibkr_borrowable.sum()}. '
      '\\$ = the year (Benzinga trial 2025-11-24 → 2026-11-27), fees in.\n')
print(pd.DataFrame(rows).to_markdown(index=False), '\n')
p, f = ssr_aware(d, 'take|500bp', 'peg inside 300s|500bp', 'step30 fb1800')
print('## SSR-aware, exit step30 fb1800 — by IBKR borrow\n')
print(pd.DataFrame([row(nm, p, f, d.ibkr == nm) for nm in ('borrowable', 'not / no data')]).to_markdown(index=False), '\n')
print('## Per signal (SSR-aware, exit step30 fb1800)\n')
for r, pp, ff in zip(d.itertuples(), p, f):
    print(f'- {r.day} {r.sess} {r.ticker} SSR {"on " if r.ssr else "off"} IBKR {r.ibkr}: {"$%+.0f" % pp if ff else "no fill"} — {r.title[:80]}')
