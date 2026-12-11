#!/usr/bin/env python3
r"""§28j follow-up (user 2026-12-11: "the EDGAR receipt isn't accurate and there is a lag between it and when the filing gets
posted on the sec website ... as much as 30s. Do these experiments account for that?"). The events' t0 is ALREADY acceptance
+ 30 s (§28c's dissemination lag); pr_fill_sim.py adds the decision delay D. Here D = 3 / 30 / 60 / 120 s — the signal at
acceptance + 33 / 60 / 90 / 150 s — each with the SSR state at its own signal second (pr_ssr_state.py delay=30+…); the same
rules as edgar_fill_report.py (SSR-aware entry, maker cover step30 fb300; \$5k; fees in; exit at t0 + 30 min).
    cd research && python3 scripts/news/edgar_fill_delays.py > data/news/pr_fill_edgar/delays.md
"""
import sys
sys.argv = sys.argv[:1]
import numpy as np, pandas as pd
src = open('scripts/news/pr_book_pf.py').read().split('# 1 reverse split')[0]
exec(src)
E = pd.read_parquet('data/news/edgar_llm/fill_short_events.parquet')[['id', 'fam', 'wire']]
S = ld('data/news/pr_fill_edgar/sim_delays.parquet').merge(E, on='id')
SSR = {3: 'data/news/edgar_llm/fill_short_ssr.parquet', 30: 'data/news/edgar_llm/fill_short_ssr_d30.parquet',
       60: 'data/news/edgar_llm/fill_short_ssr_d60.parquet', 120: 'data/news/edgar_llm/fill_short_ssr_d120.parquet'}
rows = []
for D, f in SSR.items():
    d = S[S.delay == D].merge(pd.read_parquet(f)[['id', 'ssr']], on='id').reset_index(drop=True)
    for fam in ('delisting', 'reverse_split'):
        for lab, m in (('all', d.fam == fam), ('not wire-first', (d.fam == fam) & (d.wire != 'wire_first'))):
            x = d[m].reset_index(drop=True)
            p, fl = ssr_aware(x, 'take|500bp', 'peg inside 300s|500bp', 'step30 fb300')
            v = p[fl]; s = v.sort_values(ascending=False)
            rows.append(dict(family=fam, subset=lab, signal_after_acceptance=f'{30 + D} s', ssr_on=f'{x.ssr.mean():.0%}', fills=int(fl.sum()),
                             of=len(x), usd_per_yr=round(v.sum() / 2.87), PF=round(pf(v), 2), PF_wo_top3=round(pf(s.iloc[3:]), 2),
                             win=f'{(v > 0).mean():.0%}'))
print('# The EDGAR shorts — real fills by the signal\'s delay after acceptance\n')
print(pd.DataFrame(rows).sort_values(['family', 'subset', 'signal_after_acceptance'], key=lambda c: c.str.zfill(6) if c.name == 'signal_after_acceptance' else c).to_markdown(index=False))
