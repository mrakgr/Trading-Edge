#!/usr/bin/env python3
r"""§28g follow-up (user 2026-12-11: "Maybe a year is enough to digest it, and we should only be looking at the last few
months"): edgar_supply.py's deep-ITM warrant overhang with a SHORTER window — only the deals accepted in the last W days
(W = 30, 60, 90, 180; 180 = §28g) — on the same FlushFader trips (2024-07 → 2026-08), with the year control.

    cd research && python3 scripts/news/edgar_supply_windows.py > data/news/edgar_llm/supply_windows_2024_26.md 2> logs/news_edgar_supply_windows.log
"""
import json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edgar_supply as S
import pr_tape_report as R

key = json.load(open(os.path.expanduser('~/.config/massive/credentials')))['massive_api_key']
D = pd.read_parquet('data/news/edgar_llm/offering_deals_2024_26.parquet')
D = D[D.ticker.notna() & D.sig_et.notna()].copy()
T0 = pd.read_parquet('data/news/edgar_llm/supply_ff_trips_2024_26.parquet')
T0 = T0[['key', 'ticker', 'day', 't_et', 'p', 'z10', 'ret_exit', 'multiplier']]


def summ(x):
    return pd.Series(dict(n=len(x), mean=x.ret_exit.mean() * 100, pf=S.pf(x.ret_exit)))


print('# The deep-ITM warrant overhang by WINDOW — FlushFader trips 2024-07 → 2026-08\n')
print('deep_r = warrant shares (strike ≤ ½ the price at the signal) from the deals of the last W days / shares outstanding.\n')
rows = []
for W in (30, 60, 90, 180):
    S.WINDOW_D = W
    T = S.attach(T0.copy(), D, key)
    T['deep_r'] = T.deep_r.fillna(0); T['deep_reg_r'] = T.deep_reg_r.fillna(0)
    T['y'] = T.day.str[:4]
    print(f'## W = {W} days\n')
    b = pd.cut(T.deep_r, [-1, 0, 0.5, 1, np.inf], labels=['none', '≤ 50%', '50-100%', '> 100%'])
    print(R.md(T.groupby(['y', b], observed=True).apply(summ, include_groups=False).reset_index(), '{:.3f}'), '\n')
    for y, g in T.groupby('y'):
        for lbl, m in (('any', g.deep_r > 0), ('> 100%', g.deep_r > 1), ('registered > 50%', g.deep_reg_r > 0.5)):
            rows.append(dict(W=W, year=y, overhang=lbl, n=int(m.sum()), pf=S.pf(g[m].ret_exit) if m.any() else np.nan,
                             pf_rest=S.pf(g[~m].ret_exit)))
print('## Summary — PF of the trips WITH the overhang vs the rest, by window and year\n')
P = pd.DataFrame(rows)
print(R.md(P, '{:.3f}'))
