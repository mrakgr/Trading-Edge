#!/usr/bin/env python3
r"""§28j — REAL FILLS for the filing shorts of §28i (user 2026-12-11: "Yes" to the SSR-aware fill sim + IBKR borrow):
the delisting determinations and the ratio-set reverse splits from EDGAR, 2024-01 → 2026-11 (fill_short_events.parquet:
not overnight, a print within 120 s), pr_fill_sim.py --side short (→ data/news/pr_fill_edgar/sim.parquet: Massive NBBO
quotes, the bulk prints, the queue model, latency 216 ms, the signal at receipt + 3 s), the SSR state at the signal
(pr_ssr_state.py), IBKR borrow (borrow_check.py → data/borrow_ibkr/signals_file_fill_short_signals.parquet; borrowable =
≥ \$5k available at the snapshot known before the signal). P&L per fill as §25 (pr_book_pf.py: fees maker +0.20c, taker
−0.30c a share; \$5k a signal; exit at +30 min). SSR-aware = TAKE the bid (≥ s − 5 %) with SSR off, PEG one tick inside
the bid for 300 s with it on (Rule 201).
    cd research && python3 scripts/news/edgar_fill_report.py > data/news/pr_fill_edgar/report.md
"""
import sys
sys.argv = sys.argv[:1]
import numpy as np, pandas as pd
src = open('scripts/news/pr_book_pf.py').read().split('# 1 reverse split')[0]
exec(src)                                      # MAKE, TAKE, pl(), ld(), ssr_aware(), pf()
E = pd.read_parquet('data/news/edgar_llm/fill_short_events.parquet')[['id', 'fam', 'wire', 'ticker', 'day', 'p_0', 'adv20_prior', 'summary']]
d = ld('data/news/pr_fill_edgar/sim.parquet').merge(pd.read_parquet('data/news/edgar_llm/fill_short_ssr.parquet')[['id', 'ssr']], on='id')
d = d.merge(E.drop(columns=['ticker', 'day']), on='id')
Bw = pd.read_parquet('data/borrow_ibkr/signals_file_fill_short_signals.parquet')
Bw['day'] = pd.to_datetime(Bw.date).dt.strftime('%Y-%m-%d')
Bw['borrow5k'] = (Bw.status == 'ok') & (Bw.avail_known * Bw.px >= 5000)
Bw = Bw.drop_duplicates(['ticker', 'day'])[['ticker', 'day', 'borrow5k', 'fee', 'status']]
d = d.merge(Bw, on=['ticker', 'day'], how='left')
d['borrow'] = np.where(d.borrow5k.fillna(False), 'borrowable', 'not / no data')
d['year'] = d.day.str[:4]


def row(name, p, f, sub=None):
    m = f if sub is None else (f & sub)
    x = p[m]; s = x.sort_values(ascending=False)
    return dict(rule=name, fills=int(m.sum()), of=int(len(p) if sub is None else sub.sum()), usd=round(x.sum()), usd_per_yr=round(x.sum() / 2.87),
                PF=round(pf(x), 2), PF_wo_top3=round(pf(s.iloc[3:]), 2), win=f'{(x > 0).mean() * 100:.0f}%', worst=round(x.min()) if len(x) else np.nan)


print('# The EDGAR filing shorts — real fills (quotes, queue model, SSR), \\$5k a signal, exit +30 min\n')
print(f'{len(d)} signals 2024-01 → 2026-11 (2.87 years; {d.ssr.sum()} with SSR on at the signal); IBKR borrowable (≥ \\$5k before the '
      f'signal) {int((d.borrow == "borrowable").sum())}. Fees in.\n')
for fam in ('delisting', 'reverse_split'):
    D = d[d.fam == fam].reset_index(drop=True)
    rows = []
    for ex in ('step30 fb300', 'bid'):
        p, f = ssr_aware(D, 'take|500bp', 'peg inside 300s|500bp', ex); rows.append(row(f'SSR-aware, exit {ex}', p, f))
        for k in ('peg inside 300s|500bp', 'peg inside 60s|500bp', 'step 3s|500bp'):
            p, f = pl(D, k, ex, 'short'); rows.append(row(f'{k} always, exit {ex}', p, f))
    print(f'## {fam} — {len(D)} signals ({D.ssr.sum()} SSR on)\n')
    print(pd.DataFrame(rows).to_markdown(index=False), '\n')
    p, f = ssr_aware(D, 'take|500bp', 'peg inside 300s|500bp', 'step30 fb300')
    print(f'### {fam}, SSR-aware, exit step30 fb300 — by IBKR borrow, by the wire, by year\n')
    sub = [row(f'borrow: {b}', p, f, D.borrow == b) for b in ('borrowable', 'not / no data')]
    sub += [row(f'wire: {w}', p, f, D.wire == w) for w in ('filing_only', 'filing_first', 'wire_first', 'no_wire_data')]
    sub += [row(f'borrowable & not wire-first', p, f, (D.borrow == 'borrowable') & (D.wire != 'wire_first'))]
    sub += [row(f'year {y}', p, f, D.year == y) for y in sorted(D.year.unique())]
    sub += [row(f'borrowable, year {y}', p, f, (D.borrow == 'borrowable') & (D.year == y)) for y in sorted(D.year.unique())]
    print(pd.DataFrame(sub).to_markdown(index=False), '\n')
    if fam == 'delisting':
        print('### per signal (SSR-aware, exit step30 fb300)\n')
        for r, pp, ff in zip(D.itertuples(), p, f):
            print(f'- {r.day} {r.sess} {r.ticker} SSR {"on " if r.ssr else "off"} {r.borrow} {r.wire}: {"$%+.0f" % pp if ff else "no fill"} — {str(r.summary)[:90]}')
        print()
