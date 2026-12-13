#!/usr/bin/env python3
r"""News §39 — the CASH TAKEOVER long with real fills (pr_fill_sim.py --side long on pr_takeover_events.py's set), both eras.
Entry: buy at the signal (+3 s) — take ≤ s + 500 bp, take1 3 s ≤ s + 200 bp, or the step-3 s maker ≤ s + 500 bp;
exit the step-10 s maker ratchet from +30 min (fallback take after 300 s). IBKR Tiered fees, \$5k a trade.
The gap LEFT is measured at the SIGNAL price s (known at the decision): deal / s − 1.
    cd research && python3 scripts/news/pr_takeover_fills.py > data/news/pr_fill_takeover_bz/report.md 2> logs/news_pr_takeover_fills.log
"""
import io, contextlib, os, sys
sys.argv = sys.argv[:1]
import numpy as np, pandas as pd

src = open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0]
with contextlib.redirect_stdout(io.StringIO()):
    exec(src)
pfx = lambda x: x[x > 0].sum() / -x[x < 0].sum() if (x < 0).any() else np.inf
X = 'step10 fb300'
ERAS = [('Benzinga 2025-12 → 2026-11', 'data/news/pr_fill_takeover_bz/sim.parquet', 'data/news/pr_study/takeover_events.parquet'),
        ('NewsWare 2023-09 → 2025-11', 'data/news/pr_fill_takeover_nw/sim.parquet', 'data/news/pr_study_nw/takeover_events.parquet')]


def agg(x):
    s = x.sort_values(ascending=False)
    return f'{len(x)} · {x.sum():,.0f} · {x.mean() / 50:+.1f} % · {pfx(x):.2f} ({pfx(s.iloc[3:]):.2f}) · {(x > 0).mean():.0%} · {x.min():,.0f}' if len(x) else '0'


for era, simf, evf in ERAS:
    if not os.path.exists(simf): print(f'## {era}: no sim yet\n'); continue
    d = ld(simf)
    E = pd.read_parquet(evf)[['id', 'deal_px', 'premium', 'tier', 'src', 'title']]; E['id'] = E.id.astype(str); d['id'] = d.id.astype(str)
    d = d.merge(E, on='id', how='left')
    d['gap_s'] = d.deal_px / d.s - 1
    d['gb'] = pd.cut(d.gap_s, [-9, 0.02, 0.05, 0.10, 9], labels=['≤ 2 %', '2-5 %', '5-10 %', '≥ 10 %'])
    print(f'## {era}: {len(d)} simulated (quote at the signal)\n')
    print('| entry rule | gap left at the signal | fills · \\$ · per fill · PF (w/o top 3) · win · worst |')
    print('|---|---|---|')
    for rule in ('take|500bp', 'take1 3s|200bp', 'step 3s|500bp'):
        r = pl_ib(d, rule, X, 'long'); f = r.f.astype(bool).values
        for g in ['≤ 2 %', '2-5 %', '5-10 %', '≥ 10 %']:
            m = f & (d.gb == g).values
            print(f'| {rule} | {g} | {agg(r.ib[m])} |')
        m = f & (d.gap_s > 0.05).values
        print(f'| {rule} | **> 5 %** | **{agg(r.ib[m])}** |')
    r = pl_ib(d, 'take|500bp', X, 'long'); m = r.f.astype(bool).values & (d.gap_s > 0.05).values
    t = d[m].assign(ib=r.ib[m].values).sort_values('ib')
    print('\n' + t[['day', 'ticker', 'sess', 'tier', 'src', 's', 'deal_px', 'gap_s', 'ib', 'title']].assign(title=t.title.str[:60]).to_markdown(index=False, floatfmt='.3f') + '\n')
