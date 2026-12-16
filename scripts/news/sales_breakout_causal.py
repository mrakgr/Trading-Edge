#!/usr/bin/env python3
r"""§44a — the sales breakout's LAST 4 QUARTERS, causal (2026-12-17, the live build of the sales-breakout long).

Massive's income statements RESTAMP a quarter's `filing_date` with the latest filing that reports it (next year's 10-Q
repeats it as the year-ago column): ASYS's 2025-09-30 quarter read "filed 2025-12-10" in research's cache, "2026-12-09"
today. pr_sales_breakout.py's "filed before the release" therefore skipped quarters that WERE known (restamped later)
and fell back to older ones, and kept foreign filers' years-old quarters. Live, on the release day, the true last 4
quarters all carry dates before it — a DIFFERENT feature from the one the book was measured on.
The causal version from period ends only: the release's quarter Q = the latest quarter ending ≥ 10 days before the
release (releases come 14-90 days after the quarter end: 1 % / 95 %, matched by revenue on 12,237 releases); the last 4 =
the 4 quarters before Q, the newest ending ≤ 200 days before the release (else none: stale history).
    cd research && python3 scripts/news/sales_breakout_causal.py > data/news/sales_breakout_causal.md 2> logs/news_sales_breakout_causal.log
"""
import json, os, sys
import numpy as np, pandas as pd

ERAS = [('Benzinga', 'data/news/pr_study/sales_breakout_events.parquet'), ('NewsWare', 'data/news/pr_study_nw/sales_breakout_events.parquet')]
H = {}


def hist(t):
    if t not in H:
        p = f'data/news/pr_study/financials/{t}.json'
        h = pd.DataFrame(json.load(open(p))) if os.path.exists(p) else pd.DataFrame()
        if len(h) == 0: h = pd.DataFrame(columns=['period_end', 'filing_date', 'revenue'])
        h = h[pd.to_numeric(h.revenue, errors='coerce').gt(0)].drop_duplicates('period_end').sort_values('period_end')
        H[t] = (h.period_end.to_numpy(dtype=str), h.revenue.to_numpy(dtype=float))
    return H[t]


def causal(t, day, k0=1, k1=4):
    """the max revenue of the quarters k0..k1 before Q (Q = the latest quarter ending ≤ the release − 10 days); NaN when
    fewer exist or the newest of them ended > 200 + 91 (k0 − 1) days before the release"""
    pe, rev = hist(t)
    d = pd.Timestamp(day)
    cut = str((d - pd.Timedelta(days=10)).date())
    i = np.searchsorted(pe, cut, side='right') - 1
    if i - k1 < 0: return np.nan
    sl = slice(i - k1, i - k0 + 1)
    if (d - pd.Timestamp(str(pe[i - k0]))).days > 200 + 91 * (k0 - 1): return np.nan
    return rev[sl].max()


rows = []
for era, f in ERAS:
    E = pd.read_parquet(f); E['era'] = era; rows.append(E)
E = pd.concat(rows, ignore_index=True)
E['last4_causal'] = [causal(t, d) for t, d in zip(E.ticker, E.day)]
E['breakout_causal'] = E.revenue / E.last4_causal - 1
# the variants (§44a): quarters 5-8 back (what research mostly measured), the max of all 8, year over year (Q−4 alone)
for nm, k0, k1 in (('q58', 5, 8), ('q18', 1, 8), ('yoy', 4, 4)):
    E[f'b_{nm}'] = E.revenue / np.array([causal(t, d, k0, k1) for t, d in zip(E.ticker, E.day)]) - 1
E.to_parquet('data/news/sales_breakout_causal.parquet', index=False)

T = E[E.tier == '$20-100M']
old, new = T.breakout >= 0.5, T.breakout_causal >= 0.5
print('# §44a The sales breakout with the CAUSAL last 4 quarters\n')
print(f'{len(E)} releases (both eras); a causal last 4 for {int(E.last4_causal.notna().sum())}, research\'s for {int(E.last4_max.notna().sum())}; '
      f'the two maxes equal on {int(np.isclose(E.last4_causal, E.last4_max, rtol=1e-6).sum())}.\n')
print(f'$20-100M, breakout ≥ 50 %: research {int(old.sum())}, causal {int(new.sum())}, both {int((old & new).sum())}, '
      f'research only {int((old & ~new).sum())}, causal only {int((~old & new).sum())}.\n')
ok = T.R30.notna()
def row(nm, m):
    x = T[m & ok].R30; s = x.sort_values(ascending=False)
    return f'| {nm} | {int(m.sum())} | {len(x)} | {x.mean()*100:+.2f} % | {x.median()*100:+.2f} % | {s.iloc[3:].mean()*100:+.2f} % | {(x>0).mean():.0%} |'
print('Model R30 (+5 s → +30 min, the $5k VWAPs; unclipped), $20-100M:\n')
print('| set | releases | with R30 | mean | median | mean w/o top 3 | win |'); print('|---|---|---|---|---|---|---|')
for nm, m in [('research ≥ 50 %', old), ('causal ≥ 50 %', new), ('both', old & new), ('research only', old & ~new), ('causal only', ~old & new)]:
    print(row(nm, m))
for era in ('Benzinga', 'NewsWare'):
    print(row(f'causal ≥ 50 %, {era}', new & (T.era == era)))

print('\n## The variants, $20-100M, ≥ 50 % (model R30)\n')
print('| variant | releases | with R30 | mean | median | mean w/o top 3 | win |'); print('|---|---|---|---|---|---|---|')
for nm, c in (('last 4 (Q−1..Q−4)', 'breakout_causal'), ('quarters 5-8 back', 'b_q58'), ('max of the last 8', 'b_q18'), ('year over year (Q−4)', 'b_yoy'), ('research (restamped)', 'breakout')):
    print(row(nm, T[c] >= 0.5))
print('\n## The variants at ≥ 20 % and ≥ 100 %\n')
print('| variant | releases | with R30 | mean | median | mean w/o top 3 | win |'); print('|---|---|---|---|---|---|---|')
for nm, c in (('last 4', 'breakout_causal'), ('quarters 5-8 back', 'b_q58'), ('year over year', 'b_yoy'), ('research', 'breakout')):
    for th in (0.2, 1.0): print(row(f'{nm} ≥ {th:.0%}', T[c] >= th))

# ---- REAL FILLS (pr_fill_sim.py: the book's step 3 s ≤ s + 500 bp entry, step10 fb300 exit, IBKR fees, $5k; the 36 causal
# releases research's ≥ 20 % never simulated: data/news/pr_fill_sales_causal/)
import io, contextlib
_argv = sys.argv; sys.argv = sys.argv[:1]
with contextlib.redirect_stdout(io.StringIO()):
    exec(open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0])
sys.argv = _argv
S = pd.concat([ld(f) for f in ('data/news/pr_fill_sales/sim.parquet', 'data/news/pr_fill_nw_sales/sim.parquet',
                               'data/news/pr_fill_sales_causal/sim.parquet', 'data/news/pr_fill_sales_causal2/sim.parquet')], ignore_index=True)
S['id'] = S.id.astype(str); S = S.drop_duplicates('id')
E['id'] = E.id.astype(str)
S = S.merge(E[['id', 'era', 'tier', 'breakout', 'breakout_causal', 'b_yoy', 'guidance', 'sess']].rename(columns={'sess': 'session'}), on='id', how='inner')
r = pl_ib(S, 'step 3s|500bp', 'step10 fb300', 'long')
S['f'] = r.f.astype(bool).values; S['ib'] = r.ib.values
S = S[S.f & (S.tier == '$20-100M')]
pf = lambda x: x[x > 0].sum() / -x[x < 0].sum() if (x < 0).any() else np.inf
def frow(nm, x):
    s = x.ib.sort_values(ascending=False)
    eras = ' / '.join(f'{pf(x[x.era == e].ib):.2f}' for e in ('Benzinga', 'NewsWare'))
    return (f'| {nm} | {len(x)} | {x.ib.sum():,.0f} | {x.ib.sum() / 3.2:,.0f} | {x.ib.mean() / 50:+.2f} % | {pf(x.ib):.2f} ({pf(s.iloc[3:]):.2f}) '
            f'| {(x.ib > 0).mean():.0%} | {x.ib.min():,.0f} | {eras} |')
print('\n## Real fills, $20-100M (step 3 s ≤ s + 500 bp, exit step10 fb300, IBKR fees, $5k; 3.2 years)\n')
print('| set | fills | $ | $ / yr | per fill | PF (w/o top 3) | win | worst | Benzinga / NewsWare PF |'); print('|---|---|---|---|---|---|---|---|---|')
for nm, m in [('research ≥ 50 % (the old book)', S.breakout >= 0.5), ('**last 4 ≥ 20 %**', S.breakout_causal >= 0.2),
              ('last 4 20-50 %', S.breakout_causal.between(0.2, 0.5, inclusive='left')), ('last 4 ≥ 50 %', S.breakout_causal >= 0.5),
              ('last 4 ≥ 30 %', S.breakout_causal >= 0.3), ('last 4 ≥ 20 %, premarket', (S.breakout_causal >= 0.2) & (S.session == 'pre')),
              ('last 4 ≥ 20 %, after hours', (S.breakout_causal >= 0.2) & (S.session == 'post')),
              ('last 4 ≥ 20 %, guidance raised', (S.breakout_causal >= 0.2) & (S.guidance == 'raised')),
              ('last 4 ≥ 20 %, guidance not raised', (S.breakout_causal >= 0.2) & (S.guidance != 'raised'))]:
    print(frow(nm, S[m]))

# ---- §44c THE LINE on the true breakout (user 2026-12-17: the old-only trades with a true breakout 0-20 % paid, PF 5.39):
# every release with a true breakout ≥ 0 % now simulated (data/news/pr_fill_sales_causal2/: the 862 never simulated)
print('\n## §44c The line on the true breakout (every release ≥ 0 % simulated)\n')
print('| set | fills | $ | $ / yr | per fill | PF (w/o top 3) | win | worst | Benzinga / NewsWare PF |'); print('|---|---|---|---|---|---|---|---|---|')
b = S.breakout_causal
for nm, m in [('≥ 0 %', b >= 0), ('≥ 5 %', b >= 0.05), ('≥ 10 %', b >= 0.10), ('≥ 15 %', b >= 0.15), ('≥ 20 %', b >= 0.20),
              ('0-5 %', b.between(0, 0.05, inclusive='left')), ('5-10 %', b.between(0.05, 0.10, inclusive='left')),
              ('10-20 %', b.between(0.10, 0.20, inclusive='left')), ('20-50 %', b.between(0.20, 0.50, inclusive='left')), ('≥ 50 %', b >= 0.5),
              ('below 0 (control: < the recent peak), simulated only', b < 0)]:
    print(frow(nm, S[m]))
print('\n### with the two-year growth (quarters 5-8 back, research\'s old feature) on top\n')
print('| set | fills | $ | $ / yr | per fill | PF (w/o top 3) | win | worst | Benzinga / NewsWare PF |'); print('|---|---|---|---|---|---|---|---|---|')
for nm, m in [('≥ 0 %, two-year ≥ 50 %', (b >= 0) & (S.breakout >= 0.5)), ('≥ 0 %, two-year < 50 %', (b >= 0) & (S.breakout < 0.5)),
              ('0-20 %, two-year ≥ 50 %', b.between(0, 0.2, inclusive='left') & (S.breakout >= 0.5)),
              ('0-20 %, two-year < 50 %', b.between(0, 0.2, inclusive='left') & (S.breakout < 0.5))]:
    print(frow(nm, S[m]))
print('\n### by session, ≥ 0 %\n')
print('| set | fills | $ | $ / yr | per fill | PF (w/o top 3) | win | worst | Benzinga / NewsWare PF |'); print('|---|---|---|---|---|---|---|---|---|')
for sess in ('pre', 'post'):
    for nm, m in [(f'{sess}, ≥ 0 %', b >= 0), (f'{sess}, 0-20 %', b.between(0, 0.2, inclusive='left')), (f'{sess}, ≥ 20 %', b >= 0.2)]:
        print(frow(nm, S[m & (S.session == sess)]))
for th in (0.0, 0.1, 0.2):
    x = S[b >= th].ib; s_ = x.sort_values(ascending=False)
    print(f'\nL2 at ≥ {th:.0%}: PF w/o top 5 {pf(s_.iloc[5:]):.2f} → Pf1 {pf(s_.iloc[5:]) - 1:.2f}, mean {x.mean() / 50:.2f} %', end='')
print()
