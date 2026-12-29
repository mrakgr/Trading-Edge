#!/usr/bin/env python3
r"""GH-60 — the checks on U0930's FADED tilt (2026-12-29, user: "we'll use the 1h EWMA at 7:30 as the reference point for the distance from open.
Let's move on to the checks you've proposed"). faded = the open ≤ −7.5 % under the 1 h-half-life volume-weighted EWMA of d's 04:00–07:30 tape
(GH-58/59; pm_ewma2.parquet v0730_1h). The book: GH-45's U0930 rule (the signal list), production exits (GH-54's ewma_books).
  1. vs the business-news tilt (GH-42; open_news.parquet, 2023-09-08 … 2026-11-25): faded × the news behind the gap.
  2. vs the score (GH-31/46: rv25, pm volat, pm rate, pm pos; gaphv_open_rules.json) and pm trend: correlations, and faded vs not INSIDE
     each feature's terciles.
  3. the tilt as sizing: units × 1 / 1.5 / 2 on the faded trades (and with the business × 2), the unit-weighted PF and the worst day.
PF − 1 (n), 2016–20 / 2021 … 09-04 / held out.
    cd research && python3 scripts/equity/gaphv_fade_checks.py > data/equity/gaphv/fade_checks.md 2> logs/gaphv_fade_checks.log
"""
import io, contextlib, sys, json, numpy as np, pandas as pd
sys.path.insert(0, 'scripts/equity')
with contextlib.redirect_stdout(io.StringIO()):
    from gaphv_exits import pf
ERAS = ['2016–20', '2021 … 09-04', 'held out']
def cell(g): return ' / '.join(f'{pf(g[g.era == e].y.values) - 1:+.2f} ({(g.era == e).sum()})' for e in ERAS)
A = pd.read_parquet('data/equity/gaphv/ewma_books.parquet'); A = A[(A.side == 'U0930') & A.rule].copy()
A = A.merge(pd.read_parquet('data/equity/gaphv/pm_ewma2.parquet')[['ticker', 'd', 'v0730_1h']], on=['ticker', 'd'], how='left')
F = pd.read_parquet('data/equity/gaphv/features.parquet'); F['d'] = pd.to_datetime(F.d).dt.date
E = pd.read_parquet('data/equity/gaphv/events.parquet', columns=['ticker', 'd', 'vol60']); E['d'] = pd.to_datetime(E.d).dt.date
A = A.merge(F[['ticker', 'd', 'pm_vol25', 'pm_volat', 'pm_rate', 'pm_pos', 'pm_trend']], on=['ticker', 'd'], how='left').merge(E, on=['ticker', 'd'], how='left')
A['e'] = 100 * (A.px / A.v0730_1h - 1); A['faded'] = A.e <= -7.5
M = json.load(open('models/gapfader/gaphv_open_rules.json'))['U0930']
raw = {'lrv': np.log(A.pm_vol25 / A.vol60), 'lvol': np.log(A.pm_volat), 'rate': A.pm_rate, 'pos': A.pm_pos}
A['score'] = M['coef']['const'] + sum(M['coef'][k] * (np.clip(v, *M['clip'][k]) - M['mu'][k]) / M['sd'][k] for k, v in raw.items())
print('# GH-60 — the checks on U0930\'s faded tilt\n')
print(__doc__.split('\n\n')[0].split('\n', 1)[1].replace('\n', ' ') + '\n')
print(f'| U0930 rule | {" | ".join(ERAS)} |\n|---|---|---|---|')
print(f'| faded | {cell(A[A.faded]).replace(" / ", " | ")} |\n| not faded | {cell(A[~A.faded]).replace(" / ", " | ")} |\n')
# 1. business news
N = pd.read_parquet('data/equity/gaphv/open_news.parquet'); N = N[N.side == 'U0930'][['ticker', 'd', 'news']]; N['d'] = pd.to_datetime(N.d).dt.date
B = A.merge(N, on=['ticker', 'd'])
print(f'## 1. The news behind the gap (the tagged window, {len(B):,} trades of the rule book)\n')
print(f'business share: faded {(B[B.faded].news == "business").mean():.0%}, not faded {(B[~B.faded].news == "business").mean():.0%}\n')
print('| news | faded: n · PF − 1 · mean | not faded |\n|---|---|---|')
def s(g): return f'{len(g)} · {pf(g.y.values) - 1:+.2f} · {g.y.mean():+.2f} %' if len(g) else '—'
for k in ['business', 'NO release', 'FDA / clinical', 'M&A', 'offering', 'other release']:
    print(f'| {k} | {s(B[B.faded & (B.news == k)])} | {s(B[~B.faded & (B.news == k)])} |')
print(f'| all others | {s(B[B.faded & ~B.news.isin(["business", "NO release"])])} | {s(B[~B.faded & ~B.news.isin(["business", "NO release"])])} |')
print(f'| **all** | {s(B[B.faded])} | {s(B[~B.faded])} |\n')
# 2. the score and its features
print('## 2. Against the score and its features\n')
cols = {'score': 'the score (GH-31, % predicted)', 'pm_pos': 'pm pos', 'pm_trend': 'pm trend', 'lrv25': 'ln rv25', 'pm_volat': 'pm volat', 'pm_rate': 'pm rate'}
A['lrv25'] = np.log(A.pm_vol25 / A.vol60)
print('Spearman ρ of e (the open vs the anchor) with: ' + ' · '.join(f'{v} {A[["e", k]].corr("spearman").iloc[0, 1]:+.2f}' for k, v in cols.items()) + '\n')
for k, v in cols.items():
    q = np.nanquantile(A[k], [1/3, 2/3]); b = np.digitize(A[k].values, q)
    print(f'**{v}** — terciles (cuts {q[0]:.3g}, {q[1]:.3g}): faded share · faded / not faded\n\n| tercile | faded share | faded | not faded |\n|---|---|---|---|')
    for t in range(3):
        g = A[b == t]
        print(f'| T{t + 1} | {g.faded.mean():.0%} | {cell(g[g.faded])} | {cell(g[~g.faded])} |')
    print()
# 3. sizing
print('## 3. The tilt as sizing (the unit-weighted book: PF of Σ units × y; mean units; the worst day in units × %)\n')
A['biz'] = A.set_index(['ticker', 'd']).index.isin(B[B.news == 'business'].set_index(['ticker', 'd']).index)
def book(w, g):
    y = (w * g.y).values; day = pd.Series(y).groupby(g.d.values).sum()
    return f'{pf(y) - 1:+.2f} · {w.mean():.2f} · {day.min():.0f}'
print('| units | ' + ' | '.join(ERAS) + ' |\n|---|---|---|---|')
for lab, w in (('× 1 (no tilt)', np.ones(len(A))), ('faded × 1.5', np.where(A.faded, 1.5, 1)), ('faded × 2', np.where(A.faded, 2, 1)),
               ('business × 2 (GH-45)', np.where(A.biz, 2, 1)), ('faded × 2, business × 2 (max 2)', np.where(A.faded | A.biz, 2, 1)),
               ('faded × 2, business × 2 (× 4 on both)', np.where(A.faded, 2, 1) * np.where(A.biz, 2, 1))):
    w = pd.Series(w, index=A.index)
    print(f'| {lab} | ' + ' | '.join(book(w[A.era == e], A[A.era == e]) for e in ERAS) + ' |')
