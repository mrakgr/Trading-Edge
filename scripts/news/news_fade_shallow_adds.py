#!/usr/bin/env python3
r"""§46c — SHALLOWER ADDS for the spike fade (user 2026-12-17: "Yes [the −1.6 add rule], but this makes me wonder whether we
should try even more shallow adds like z < -0.5?"). The unified book only ever simulated minutes 5-9 at z ≤ −1.15, so the
shallower candidates (−1.15 < z ≤ 0, gap60 < 5, gap120 ≤ 60, ≥ \$0.80, on a spike with a minute-3 first leg) are added the
way §40q added the minute-3 set: appended to data/news/fade_unified/events.parquet (+ events_kshallow.parquet), their SSR state
appended to ssr.parquet, fills → sim_kshallow.parquet, covers → cover_sim_kshallow.parquet (registered in news_fade_unified.py).
    cd research && python3 scripts/news/news_fade_shallow_adds.py events
    python3 scripts/news/pr_ssr_state.py data/news/fade_unified/events_kshallow.parquet data/news/fade_unified/ssr_kshallow.parquet
    python3 scripts/news/news_fade_shallow_adds.py ssr
    python3 -u scripts/news/pr_fill_sim.py --side short --types all --short-events data/news/fade_unified/events_kshallow.parquet \
        --cache data/news/fade_unified/fill_kshallow --out data/news/fade_unified/sim_kshallow.parquet --delays 3
    python3 scripts/news/news_fade_unified.py stops
    python3 -u scripts/news/pr_fill_sim.py --side long --types all --events data/news/fade_unified/cover_events_new.parquet \
        --cache data/news/fade_unified/cover_kshallow --out data/news/fade_unified/cover_sim_kshallow.parquet --delays 3
"""
import sys
import numpy as np, pandas as pd
D = 'data/news/fade_unified'
if sys.argv[1] == 'events':
    C = pd.read_parquet(f'{D}/candidates.parquet')
    first = set(C[(C.k == 3) & (C.gap60 < 5)].base)
    S = C[(C.k >= 5) & (C.k <= 9) & (C.z > -1.15) & (C.z <= 0) & (C.gap60 < 5) & (C.gap120 <= 60) & (C.last_px >= 0.8)
          & C.base.isin(first)].copy()
    S['sig'] = 'unified_k' + S.k.astype(str); S['borrowable'] = True; S['w_0'] = 0.0; S['w_5'] = 0.0
    S['f_5'] = np.nan; S['f_1800'] = np.nan; S['event'] = S.sig
    E = pd.read_parquet(f'{D}/events.parquet')
    S = S[~S.id.isin(set(E.id))]
    S.to_parquet(f'{D}/events_kshallow.parquet', index=False)
    pd.concat([E, S[E.columns.intersection(S.columns)]], ignore_index=True).to_parquet(f'{D}/events.parquet', index=False)
    print(f'{len(S)} shallow add candidates from {S.base.nunique()} spikes, by k {S.k.value_counts().sort_index().to_dict()}; '
          f'z bands {pd.cut(S.z, [-1.15, -1.0, -0.75, -0.5, -0.25, 0]).value_counts().sort_index().to_dict()}')
elif sys.argv[1] == 'ssr':
    a, b = pd.read_parquet(f'{D}/ssr.parquet'), pd.read_parquet(f'{D}/ssr_kshallow.parquet')
    pd.concat([a, b[~b.id.isin(set(a.id))]], ignore_index=True).to_parquet(f'{D}/ssr.parquet', index=False)
    print(f'ssr: {len(a)} + {len(b)} shallow ({b.ssr.mean():.0%} under SSR)')
if sys.argv[1] == 'report':
    import io, contextlib
    src = open('scripts/news/news_portfolio_sim.py').read().split("T = pd.concat(T, ignore_index=True)")[0]
    g = {}
    with contextlib.redirect_stdout(io.StringIO()): exec(src, g)
    X, A, pf = g['X'].copy(), g['A'], g['pf']
    X['yr'] = X.day.astype(str).str[:4]
    base = set(A.base)
    def adds(T, lo=-99):
        d = X[(X.z <= T) & (X.gap60 < 5) & (X.k >= 5) & (X.k <= 9) & X.base.isin(base)].sort_values('k').drop_duplicates('base')
        return d[d.z > lo]
    def row(nm, d):
        x = d.p.dropna(); s = x.sort_values(ascending=False)
        yrs = ' / '.join(f"{pf(d[d.yr == y].p):.2f}" for y in ('2024', '2025', '2026'))
        print(f"| {nm} | {len(x)} | {x.sum():,.0f} | {x.mean() / 50:+.2f} % | {pf(x):.2f} ({pf(s.iloc[3:]):.2f}) | {pf(s.iloc[5:]) - 1:.2f} "
              f"| {pf(d[d.era == 'Benzinga'].p):.2f} / {pf(d[d.era == 'NewsWare'].p):.2f} | {yrs} |")
    H = '| rule | adds | $ | per add | PF (w/o top 3) | PF − 1 w/o top 5 | Benzinga / NewsWare | 2024 / 2025 / 2026 |\n|---|---|---|---|---|---|---|---|'
    print('# §46c Shallower adds\n')
    print(f'Control: first legs {len(A)} (871 before); the −1.15 adds {len(adds(-1.15))} (274 before).\n')
    print('## The add line: the first mark 5-9 at or below it\n'); print(H)
    for T in (0.0, -0.25, -0.5, -0.75, -1.0, -1.15): row(f'z ≤ {T}', adds(T))
    print('\n## At the first mark with z ≤ 0, by its z band\n'); print(H)
    d = adds(0.0)
    for lo, hi in ((-0.25, 0.0), (-0.5, -0.25), (-0.75, -0.5), (-1.0, -0.75), (-1.15, -1.0), (-1.6, -1.15), (-9, -1.6)):
        row(f'{lo} < z ≤ {hi}', d[(d.z > lo) & (d.z <= hi)])
    print('\n## Band rules: the first mark at or below the line, added only above −1.6\n'); print(H)
    for T in (0.0, -0.25, -0.5, -0.75, -1.0, -1.15): row(f'first z ≤ {T}, add if z > −1.6', adds(T, -1.6))
