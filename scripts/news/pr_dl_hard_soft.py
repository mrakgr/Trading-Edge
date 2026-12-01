#!/usr/bin/env python3
r"""The delisting release shorts regrouped by the HEADLINE (2026-12-01): HARD (delisting notice / determination /
decision, a move to OTC, suspension, Form 25, voluntary delisting) vs SOFT (bid price, late filing, compliance plan,
extension) vs POSITIVE / irrelevant (uplisting, dual listing, hearing granted, favourable decision, regained). Input:
pr_bk_delist_borrow.py's joined shorts (borrow state before the release). ⚠ The rule was written AFTER reading these
titles — it needs out-of-sample confirmation (the paid archive, or live).
    cd research && python3 scripts/news/pr_dl_hard_soft.py > data/news/pr_study/pr_dl_hard_soft.md
"""
import re
import numpy as np, pandas as pd
m = pd.read_parquet('data/news/pr_study/pr_bk_delist_borrow.parquet')
m = m[m.kind.str.startswith('DL')].copy()
t = m.title.str.lower()
POS = r'uplist|dual[- ]?(primary )?listing|begins trading|russell|granted continued listing|favorable decision|regain|restores compliance|maintains compliance|confirms compliance|compliance with nasdaq.s new|warrant expiration|operating licenses|business update|trading halt'
HARD = r'delist|determination|decision from the nasdaq hearings panel|delisting decision|to otc|otcqb|otcqx|otc market|suspen|form 25'
SOFT = r'minimum bid|bid price|late|10-q|10-k|20-f|compliance plan|extension|180-day|grace period|warning letter|deficiency|non-?compliance|market value|stockholders.? equity|notification|notice|appeal|hearing'


def cls(s):
    if re.search(POS, s): return 'positive / irrelevant'
    if re.search(HARD, s) and not re.search(r'voluntar\w* delist from the tsx|delist preferred|from the tsx', s): return 'HARD: delisting decided / OTC / suspension'
    if re.search(SOFT, s): return 'SOFT: deficiency / extension / plan'
    return 'positive / irrelevant'


m['cls'] = t.map(cls)


def pf(x):
    x = x.dropna(); w = x[x > 0].sum(); l = -x[x < 0].sum(); return round(w / l, 2) if l > 0 else np.inf


def st(x):
    x = x.dropna(); return f'{len(x)}: {x.mean() * 100:+.1f}% / {x.median() * 100:+.1f}% / {pf(x)}' if len(x) else '0'


m['half'] = np.where(m.day < '2026-05-25', 'H1', 'H2')
print('| group | shorts | borrowable / not / no data | +5 min n: mean / median / PF | +30 min | +60 min | +5 min PF H1 / H2 |')
print('|---|---|---|---|---|---|---|')
for c, g in m.groupby('cls'):
    b = g.borrowable.sum(); nb = (~g.borrowable & g.avail.notna()).sum(); nd = g.avail.isna().sum()
    print(f'| {c} | {len(g)} | {b} / {nb} / {nd} | {st(g.s300)} | {st(g.s1800)} | {st(g.s3600)} | {pf(g[g.half == "H1"].s300)} / {pf(g[g.half == "H2"].s300)} |')
    if c.startswith('HARD'):
        gb = g[g.borrowable]
        print(f'| ↳ HARD, borrowable only | {len(gb)} | fee median {gb.fee.median():.0f}% | {st(gb.s300)} | {st(gb.s1800)} | {st(gb.s3600)} | {pf(gb[gb.half == "H1"].s300)} / {pf(gb[gb.half == "H2"].s300)} |')
m.to_parquet('data/news/pr_study/pr_dl_hard_soft.parquet', index=False)
