#!/usr/bin/env python3
r"""§49bi report — volume taper at the highs (dawnfader_taper.py's output). Busted days out (every busts*.parquet, n_bust ≥ 100). Group AH = D's after-hours
high ≥ +20 % over D's close. r = the 60 s-half-life volume EWMA at the high / its max over the last 20 min.
    cd research && python3 scripts/news/dawnfader_taper_report.py > data/news/ah_spikers/dawnfader_taper.md 2> logs/news_dawnfader_taper_report.log"""
import glob, numpy as np, pandas as pd
bad = set()
for f in glob.glob('data/news/ah_spikers/busts*.parquet'):
    B = pd.read_parquet(f); bad |= set(B[B.n_bust >= 100][['ticker', 'day1']].itertuples(index=False, name=None))
def prep(X):
    X = X[[(t, d) not in bad for t, d in zip(X.ticker, X.day1)]].copy()
    X['grp'] = np.where(X.ah_ret >= 0.2, 'AH', 'PM'); X['yr'] = X.day1.str[:4].astype(int)
    X['era'] = np.where(X.yr <= 2023, '2016–23', '2024–26'); return X
def pf(x):
    x = np.asarray(x, float); l = -x[x < 0].sum(); return x[x > 0].sum() / l if l > 0 else np.nan
H = prep(pd.read_parquet('data/news/ah_spikers/dawnfader_taper_highs.parquet')); K = prep(pd.read_parquet('data/news/ah_spikers/dawnfader_taper_books.parquet'))
H['elig'] = H.sess_hi | (H.below >= 10)
VS = ('3m', 'now', 'r≤0.7', 'r≤0.5', 'r≤0.3', 'dec', 'dec·r≤0.7', 'dec·r≤0.5')
RB = [0, 0.1, 0.2, 0.3, 0.5, 0.7, 0.9, 0.95, 1.0001]; lab = lambda i: f'{i.left:g}–{min(i.right, 1):g}'
print('# §49bi Volume taper at the highs (DawnFader: 04:00–07:00, the +10 % EWMA gate, rule C: session highs or ≥ 10 % below)\n')
print('r = the volume EWMA (half-life 60 s) at the high ÷ its max over the last 20 min. r = 1: volume is at its 20-min peak right at the high; small r: the high '
      'prints on fading volume.\n')
# ---- 1. the anchors
A = H[H.elig & H.conf]
L = pd.read_parquet('data/news/ah_spikers/pm_ewma_h20_legs.parquet', columns=['ticker', 'day1', 't_hi', 't_in', 'y', 'y_ns'])
L = L[L.t_in < 25200]
A = A.merge(L.rename(columns={'t_hi': 't'}), on=['ticker', 'day1', 't'], how='left', suffixes=('_now', ''))
print(f'## 1. The anchors — highs that stand 3 min ({len(A):,}; {A.y.notna().sum():,} became DawnFader setups: the gate and continuity at the entry second)\n')
print('| group | anchors | r ≥ 0.95 (the volume peak AT the high) | r ≥ 0.7 | r < 0.5 | r < 0.3 | median r |\n|---|---|---|---|---|---|---|')
for g in ('AH', 'PM', 'all'):
    x = A if g == 'all' else A[A.grp == g]
    print(f'| {g} | {len(x):,} | {(x.r >= 0.95).mean():.0%} | {(x.r >= 0.7).mean():.0%} | {(x.r < 0.5).mean():.0%} | {(x.r < 0.3).mean():.0%} | {x.r.median():.2f} |')
print('\n**The DawnFader setups by r at their anchor** — PF of the 3-min entry, stopped · unstopped (setups, mc = 0)\n')
S = A[A.y.notna()]; b = pd.cut(S.r, RB, right=False)
print('| r at the anchor | AH | PM | 2016–23 / 2024–26 (both groups, stopped) |\n|---|---|---|---|')
for i in b.cat.categories:
    x = S[b == i]
    print(f'| {lab(i)} | ' + ' | '.join(f'{pf(x.y[x.grp == g]):.2f} · {pf(x.y_ns[x.grp == g]):.2f} ({(x.grp == g).sum():,})' for g in ('AH', 'PM'))
          + f' | {pf(x.y[x.era == "2016–23"]):.2f} / {pf(x.y[x.era == "2024–26"]):.2f} |')
# ---- 2. every 20-min high
E = H[H.elig]
print(f'\n## 2. Every 20-min high (rule C, {len(E):,} high bars): does the price keep going after the volume fades?\n')
print('conf = no higher bar in the next 3 min (the high becomes an anchor). up3 / up30 = how far the next 3 / 30 min go above it (median, p90). '
      'short now = a short at the next second, no stop, to the time exit (PF over high bars — overlapping, so read it as a ranking, not a book).\n')
print('| group | r at the high | high bars | conf | up3 median · p90 | up30 median · p90 | short now: PF · mean % |\n|---|---|---|---|---|---|---|')
for g in ('AH', 'PM'):
    X = E[E.grp == g]; b = pd.cut(X.r, RB, right=False)
    for i in b.cat.categories:
        x = X[b == i]
        if not len(x): continue
        print(f'| {g} | {lab(i)} | {len(x):,} | {x.conf.mean():.0%} | {x.up3.median():.1f} · {x.up3.quantile(.9):.1f} | {x.up30.median():.1f} · {x.up30.quantile(.9):.1f} | '
              f'{pf(x.y_ns):.2f} · {x.y_ns.mean():+.2f} |')
# ---- 3. the books
print('\n## 3. The books — one position per ticker, stopped (z 3 sd ≤ +20 %, the 20 % cover cap, ≤ 9 legs)\n')
print('3m = DawnFader (wait 3 min for the high to stand); now = short AT every 20-min high; r ≤ x = short at a 20-min high only when r ≤ x; dec = only when the 5-min slope is decelerating (a_300 < 0, §49bj).\n')
print('| group | entry | legs | ticker-days | PF | mean % | net PF 0.3 % / 1 % | 2016–23 / 2024–26 | stopped | worst ticker-day Σ % | Σ % |\n|---|---|---|---|---|---|---|---|---|---|---|')
for g in ('AH', 'PM'):
    for v in VS:
        x = K[(K.grp == g) & (K['var'] == v)]
        if not len(x): continue
        T = x.groupby(['ticker', 'day1']).y.sum()
        print(f'| {g} | {v} | {len(x):,} | {len(T):,} | {pf(x.y):.2f} | {x.y.mean():+.2f} | {pf(x.y - 0.3):.2f} / {pf(x.y - 1):.2f} | '
              f'{pf(x.y[x.era == "2016–23"]):.2f} / {pf(x.y[x.era == "2024–26"]):.2f} | {(x.t_out >= 0).mean():.0%} | {T.min():.0f} | {x.y.sum():,.0f} |')
print('\n**The first leg of a ticker-day only** (the entry decision itself, before any re-entry)\n')
print('| group | entry | first legs | PF | mean % | stopped | entry minutes before / after 3m\'s first entry (median, same ticker-days) |\n|---|---|---|---|---|---|---|')
F = K[K.leg == 1]; F3 = F[F['var'] == '3m'].set_index(['ticker', 'day1']).t_in
for g in ('AH', 'PM'):
    for v in VS:
        x = F[(F.grp == g) & (F['var'] == v)]
        if not len(x): continue
        j = x.set_index(['ticker', 'day1']).t_in; dd = (j - F3.reindex(j.index)).dropna() / 60
        print(f'| {g} | {v} | {len(x):,} | {pf(x.y):.2f} | {x.y.mean():+.2f} | {(x.t_out >= 0).mean():.0%} | {dd.median():+.1f} ({len(dd):,}) |')

# ---- §49bj: deceleration
print('\n# §49bj Deceleration at the highs\n')
print('s_300 = the OLS slope of ln VWAP over the last 5 min (% per min); a_300 = the OLS slope of s_300 over the last 3 min ((% per min) per min); '
      'dec = a_300 < 0: the stock makes a new 20-min high while its 5-min rise slows.\n')
E = H[H.elig & H.a_300.notna()].copy()
E['acc'] = np.where(E.a_300 < 0, 'dec', 'acc'); E['rb'] = pd.cut(E.r, [0, 0.5, 0.7, 0.95, 1.0001], right=False, labels=['< 0.5', '0.5–0.7', '0.7–0.95', '≥ 0.95'])
print(f'Of {len(E):,} 20-min high bars, {(E.acc == "dec").mean():.0%} are decelerating.\n')
print('## Every 20-min high: slope × volume — conf (stands 3 min) · up3 median % · short now (no stop): PF · mean %\n')
print('| group | volume r | accelerating | decelerating |\n|---|---|---|---|')
for g in ('AH', 'PM'):
    for rb in E.rb.cat.categories:
        x = E[(E.grp == g) & (E.rb == rb)]
        print(f'| {g} | {rb} | ' + ' | '.join(f'{(y := x[x.acc == a]).conf.mean():.1%} · {y.up3.median():.1f} · {pf(y.y_ns):.2f} · {y.y_ns.mean():+.1f} ({len(y):,})'
                                           for a in ('acc', 'dec')) + ' |')
print('\n## The breakout\'s strength: s_300 quintile × slope (both groups) — conf · up3 median · short now PF\n')
E['sq'] = pd.qcut(E.s_300, 5); print('| s_300 (% per min) | accelerating | decelerating |\n|---|---|---|')
for q in E.sq.cat.categories:
    x = E[E.sq == q]
    print(f'| {q.left:.2f}…{q.right:.2f} | ' + ' | '.join(f'{(y := x[x.acc == a]).conf.mean():.1%} · {y.up3.median():.1f} · {pf(y.y_ns):.2f} ({len(y):,})' for a in ('acc', 'dec')) + ' |')
print('\n## The DawnFader setups by the slope at their ANCHOR — the 3-min entry, stopped PF (setups, mc = 0)\n')
S = A[A.y.notna()].merge(H[['ticker', 'day1', 't', 'a_300', 's_300']], on=['ticker', 'day1', 't'], how='left', suffixes=('', '_h'))
S['acc'] = np.where(S.a_300 < 0, 'dec', np.where(S.a_300.notna(), 'acc', 'n/a'))
print('| at the anchor | AH | PM | 2016–23 / 2024–26 |\n|---|---|---|---|')
for a in ('acc', 'dec'):
    x = S[S.acc == a]
    print(f'| {a} | ' + ' | '.join(f'{pf(x.y[x.grp == g]):.2f} ({(x.grp == g).sum():,})' for g in ('AH', 'PM')) + f' | {pf(x.y[x.era == "2016–23"]):.2f} / {pf(x.y[x.era == "2024–26"]):.2f} |')
