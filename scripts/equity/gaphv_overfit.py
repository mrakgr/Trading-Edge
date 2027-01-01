#!/usr/bin/env python3
r"""GH-72 — OVERFIT CHECKS on the two opening-short rules (2027-01-01, user: "I'd like to do a review of these systems in research. I am a
bit suspicious about D0930 in particular and I am wondering if we could do some overfit checks?").

The rules as decided (GH-45/46, models/gapfader/gaphv_open_rules.json), earnings gaps (Item 2.02 8-K, 16:00 D−1 … 09:25) out, production
exits (gaphv_open_prod.prod, gross %):
  D0930  gap ≤ −2 %, rv25 ≥ 0.25; FALLING (pm trend ≤ −2.56 %, pm volat ≥ 10.9 bp); at least one of pm volat > 57 bp · rv25 > 1.28 ·
         pm trend ≤ −5.8 %. Six cutoffs: the two 20th percentiles of the 2016–20 pool, the three top thirds of its falling book.
  U0930  gap ≥ +2 %, rv25 ≥ 0.5; the 4-feature OLS score (fit 2016–20) ≥ +3 %.
Eras: 2016–20 (the fit) · 2021 … 09-04 (the features and the combination were CHOSEN on it: not out of sample) · held out (09-05 … 12-23).

Checks:
  1  the DECISION at 09:25, as the Oms: the gap at the last 1 s VWAP before 09:25 (pm_marks p0925), not the official open. ⚠ The census
     holds open gaps ≥ 2 % only, so the names the Oms adds (past −2 % at 09:25, not at the open) are not here — only those it drops.
  2  one cutoff at a time swept, the others as decided: a plateau or a spike at the chosen value
  3  WALK-FORWARD: the cutoffs re-derived by the same recipe (D0930: the quantiles; U0930: the OLS refit) on everything before year Y,
     traded in Y
  4  D0930: every "any one of three" rule from 13 premarket features × {top, bottom third} (cut on the 2016–20 falling book) — the chosen
     rule's rank, and whether the 2016–20 ranking predicts the 2021+ one; plus random subsets of the falling book at its selectivity.
     U0930: the score refit on SHUFFLED returns (200 times) — what a gate on noise earns
  5  D0930 step by step (the pool → pm volat floor → falling → one of three), year by year, and a day-clustered bootstrap of PF − 1
     2021 … 12-23 for each step and its gain
    cd research && python3 scripts/equity/gaphv_overfit.py > data/equity/gaphv/overfit.md 2> logs/gaphv_overfit.log"""
import sys, itertools, numpy as np, pandas as pd
sys.path.insert(0, 'scripts/equity')
from gaphv_open_prod import prod

rng = np.random.default_rng(20270101)
P = prod()
E = pd.read_parquet('data/equity/gaphv/events.parquet'); F = pd.read_parquet('data/equity/gaphv/features.parquet')
M = pd.read_parquet('data/equity/gaphv/pm_marks.parquet')[['ticker', 'd', 'p0925']]
X = (P.merge(E[['ticker', 'd', 'gap', 'open', 'vol60', 'dv60']], on=['ticker', 'd'])
      .merge(F[['ticker', 'd', 'pm_volat', 'pm_rate', 'pm_pos', 'pm_trend', 'pm_vol25', 'pm_nb', 'pm_inten', 'pm_tsize', 'pm_retail']], on=['ticker', 'd'])
      .merge(M, on=['ticker', 'd'], how='left'))
X['rv25'] = X.pm_vol25 / X.vol60; X['dd'] = pd.to_datetime(X.d); X['day'] = X.dd.dt.strftime('%Y-%m-%d'); X['yr'] = X.dd.dt.year
X['gap25'] = (1 + X.gap) * X.p0925 / X.open - 1          # the holder's return at 09:25 (the dividend term rescaled: negligible)
K = pd.read_parquet('data/options/pead/earnings_md500k.parquet', columns=['ticker', 'accept_et']).drop_duplicates(); K['accept_et'] = pd.to_datetime(K.accept_et)
days = sorted(pd.read_parquet('data/equity/gapfader/census_1223/census.parquet', columns=['date']).date.astype(str).unique()); prev = dict(zip(days[1:], days[:-1]))
X['lo'] = pd.to_datetime(X.day.map(prev)) + pd.Timedelta(hours=16); X['hi'] = X.dd + pd.Timedelta(hours=9, minutes=25)
j = X.reset_index()[['index', 'ticker', 'lo', 'hi']].merge(K, on='ticker'); j = j[(j.accept_et > j.lo) & (j.accept_et <= j.hi)]
X['earn'] = X.index.isin(j['index'])

def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else np.nan
ERAS = [('2016–20', lambda d: d <= '2020-12-31', 4.4), ('2021 … 09-04', lambda d: (d > '2020-12-31') & (d <= '2026-09-04'), 5.68),
        ('held out', lambda d: d > '2026-09-04', 0.30)]
POST = lambda d: d > '2020-12-31'
def cell(r, yrs): return f'{len(r) / yrs:.0f} · {pf(r) - 1:+.2f}' if len(r) else '—'
def cells(S): return ' | '.join(cell(S[w(S.dd)].r_prod, y) for _, w, y in ERAS)
HDR = '| ' + ' | '.join(n for n, _, _ in ERAS) + ' |'

# ----- D0930
DEC = dict(gap_max=-0.02, rv_floor=0.25, trend_max=-0.0256, volat_min=10.9, volat_hi=57.0, rv_hi=1.282317396956768, trend_lo=-0.058)
DX = X[(X.side == 'D0930') & ~X.earn].dropna(subset=['pm_volat', 'pm_trend', 'rv25']).copy()
def d_rule(D, p, gapcol='gap'):
    b = D[(D[gapcol] <= p['gap_max']) & (D.rv25 >= p['rv_floor'])]
    f = b[(b.pm_trend <= p['trend_max']) & (b.pm_volat >= p['volat_min'])]
    return f[(f.pm_volat > p['volat_hi']) | (f.rv25 > p['rv_hi']) | (f.pm_trend <= p['trend_lo'])]
def d_cuts(D):
    """the recipe on a fit window: the pool's 20th pcts, then its falling book's top thirds"""
    b = D[(D.gap <= -0.02) & (D.rv25 >= 0.25)]
    tm, vm = b.pm_trend.quantile(0.2), b.pm_volat.quantile(0.2)
    f = b[(b.pm_trend <= tm) & (b.pm_volat >= vm)]
    return dict(gap_max=-0.02, rv_floor=0.25, trend_max=tm, volat_min=vm, volat_hi=f.pm_volat.quantile(2 / 3),
                rv_hi=f.rv25.quantile(2 / 3), trend_lo=f.pm_trend.quantile(1 / 3))

# ----- U0930
UX = X[(X.side == 'U0930') & ~X.earn].dropna(subset=['pm_volat', 'pm_rate', 'pm_pos', 'rv25']).copy()
UX = UX[UX.rv25 >= 0.5].copy()
UX['lrv'] = np.log(UX.rv25); UX['lvol'] = np.log(UX.pm_volat.clip(lower=1)); UX['rate'] = UX.pm_rate; UX['pos'] = UX.pm_pos
FE = ['lrv', 'lvol', 'rate', 'pos']
def u_fit(U, tr, y=None):
    y = U.r_prod.values if y is None else y
    lo, hi = np.quantile(y[tr], [0.01, 0.99]); cl = {f: U[f][tr].quantile([0.01, 0.99]).values for f in FE}
    Zc = pd.DataFrame({f: U[f].clip(*cl[f]) for f in FE}); mu, sd = Zc[tr].mean(), Zc[tr].std(); Z = ((Zc - mu) / sd).values
    A = np.column_stack([np.ones(tr.sum()), Z[tr]]); b, *_ = np.linalg.lstsq(A, np.clip(y[tr], lo, hi), rcond=None)
    return b[0] + Z @ b[1:], b
U_TR = (UX.dd <= '2020-12-31').values
UX['pred'], U_B = u_fit(UX, U_TR)

print('# GH-72 Overfit checks on the opening shorts (D0930, U0930)\n')
print('trades/yr · PF − 1, production exits, gross; earnings gaps out. 2021 … 09-04 is where the features and the combination were chosen;')
print('only "held out" (09-05 … 12-23) is untouched.\n')
print('## 0 The rules as decided (GH-46\'s reproduction)\n\n| rule | ' + HDR[2:] + '\n|---|---|---|---|')
print(f'| D0930 pool (gap ≤ −2 %, rv25 ≥ 0.25) | {cells(DX[(DX.gap <= -0.02) & (DX.rv25 >= 0.25)])} |')
print(f'| **D0930 as decided** | {cells(d_rule(DX, DEC))} |')
print(f'| U0930 pool (rv25 ≥ 0.5) | {cells(UX)} |')
print(f'| **U0930 score ≥ +3 %** | {cells(UX[UX.pred >= 3])} |')

# ----- 1
print('\n## 1 The decision at 09:25 (the Oms\'s gap price)\n')
print('| rule | ' + HDR[2:] + '\n|---|---|---|---|')
R_o, R_25 = d_rule(DX, DEC), d_rule(DX.dropna(subset=['gap25']), DEC, 'gap25')
drop = R_o[~R_o.index.isin(R_25.index)]
print(f'| D0930, the gap at the open (research) | {cells(R_o)} |')
print(f'| D0930, the gap at 09:25 (the Oms; within the census) | {cells(R_25)} |')
print(f'| the trades the 09:25 gap DROPS (open ≤ −2 %, 09:25 > −2 %) | {cells(drop)} |')
U25 = UX[(UX.gap25 >= 0.02) & (UX.p0925 >= 1)]
print(f'| U0930 +3 %, the gap at the open | {cells(UX[UX.pred >= 3])} |')
print(f'| U0930 +3 %, the gap at 09:25 and p0925 ≥ \\$1 | {cells(U25[U25.pred >= 3])} |')
print(f'| the trades the 09:25 gap drops | {cells(UX[(UX.pred >= 3) & ~UX.index.isin(U25.index)])} |')
print(f'\n{len(drop):,} of {len(R_o):,} D0930 trades drop. The names the Oms ADDS (past the cutoff at 09:25 but not at the open) are outside the census.')

# ----- 2
print('\n## 2 One cutoff at a time (the others as decided; ⭐ = decided)\n')
GRID = dict(gap_max=[-0.02, -0.03, -0.04, -0.05, -0.07], rv_floor=[0.1, 0.15, 0.25, 0.35, 0.5, 0.75, 1.0],
            trend_max=[-0.01, -0.015, -0.02, -0.0256, -0.03, -0.035, -0.04, -0.05],
            volat_min=[0.0, 5.0, 8.0, 10.9, 14.0, 18.0, 25.0],
            volat_hi=[35.0, 45.0, 57.0, 70.0, 85.0, 100.0, np.inf], rv_hi=[0.8, 1.0, DEC['rv_hi'], 1.6, 2.0, 3.0, np.inf],
            trend_lo=[-0.04, -0.05, -0.058, -0.07, -0.08, -0.10, -np.inf])
NOTE = dict(gap_max='the gap at most', rv_floor='rv25 at least', trend_max='FALLING: pm trend at most', volat_min='pm volat at least (bp)',
            volat_hi='one of: pm volat above (bp; ∞ = that condition off)', rv_hi='one of: rv25 above', trend_lo='one of: pm trend at most (−∞ = off)')
for k, vals in GRID.items():
    print(f'**{k}** — {NOTE[k]}\n\n| value | ' + HDR[2:] + '\n|---|---|---|---|')
    for v in vals:
        p = dict(DEC, **{k: v}); mark = ' ⭐' if np.isclose(v, DEC[k]) else ''
        lab = f'{v:+.2%}' if k in ('gap_max', 'trend_max', 'trend_lo') and np.isfinite(v) else f'{v:g}'
        print(f'| {lab}{mark} | {cells(d_rule(DX, p))} |')
    print()
print('**U0930\'s gate** (score ≥ g %)\n\n| gate | ' + HDR[2:] + '\n|---|---|---|---|')
for g in [-99, 0, 1, 2, 2.5, 3, 3.5, 4, 5, 6]:
    print(f'| {"none" if g == -99 else f"{g:+g} %"}{" ⭐" if g == 3 else ""} | {cells(UX[UX.pred >= g])} |')

# ----- 3
print('\n## 3 Walk-forward: the recipe re-run on everything before year Y, traded in Y\n')
print('D0930 (the cutoffs fitted each year; "decided" = the fixed 2016–20 cutoffs; trades · PF − 1 in Y):\n')
print('| Y | trend_max | volat_min | volat_hi | rv_hi | trend_lo | walk-forward | decided | the falling book (walk-fwd) | the pool |\n|---|---|---|---|---|---|---|---|---|---|')
wf = []
for Y in range(2017, 2027):
    fitw, test = DX[DX.dd < f'{Y}-01-01'], DX[DX.yr == Y]
    c = d_cuts(fitw); R = d_rule(test, c)
    fb = test[(test.gap <= -0.02) & (test.rv25 >= 0.25) & (test.pm_trend <= c['trend_max']) & (test.pm_volat >= c['volat_min'])]
    pool = test[(test.gap <= -0.02) & (test.rv25 >= 0.25)]; Rd = d_rule(test, DEC); wf.append(R)
    f = lambda r: f'{len(r)} · {pf(r.r_prod) - 1:+.2f}'
    print(f'| {Y} | {c["trend_max"]:+.2%} | {c["volat_min"]:.1f} | {c["volat_hi"]:.0f} | {c["rv_hi"]:.2f} | {c["trend_lo"]:+.2%} | {f(R)} | {f(Rd)} | {f(fb)} | {f(pool)} |')
W = pd.concat(wf); print(f'\n2021 … 12-23 walk-forward: {cell(W[POST(W.dd)].r_prod, 5.98)} (trades/yr · PF − 1); the decided cutoffs: {cell(d_rule(DX, DEC)[POST(d_rule(DX, DEC).dd)].r_prod, 5.98)}\n')
c0 = d_cuts(DX[DX.dd <= '2020-12-31'])
print('The recipe on 2016–20 itself gives: ' + ', '.join(f'{k} {v:.4g}' for k, v in c0.items() if k not in ('gap_max', 'rv_floor')) + ' (decided: 57, 1.28, −5.8 %, −2.56 %, 10.9)\n')
print('U0930 (the OLS refit each year, gate +3 %):\n\n| Y | b_rv | b_volat | b_rate | b_pos | walk-forward | decided | the pool |\n|---|---|---|---|---|---|---|---|')
wu = []
for Y in range(2017, 2027):
    tr = (UX.dd < f'{Y}-01-01').values; pr, b = u_fit(UX, tr); t = (UX.yr == Y).values
    R = UX[t & (pr >= 3)]; wu.append(R); f = lambda r: f'{len(r)} · {pf(r.r_prod) - 1:+.2f}'
    print(f'| {Y} | {b[1]:+.2f} | {b[2]:+.2f} | {b[3]:+.2f} | {b[4]:+.2f} | {f(R)} | {f(UX[t & (UX.pred >= 3)])} | {f(UX[t])} |')
WU = pd.concat(wu); print(f'\n2021 … 12-23 walk-forward: {cell(WU[POST(WU.dd)].r_prod, 5.98)}; the decided model: {cell(UX[(UX.pred >= 3) & POST(UX.dd)].r_prod, 5.98)}')

# ----- 4
print('\n## 4 Controls\n')
FB = DX[(DX.gap <= -0.02) & (DX.rv25 >= 0.25) & (DX.pm_trend <= DEC['trend_max']) & (DX.pm_volat >= DEC['volat_min'])].copy()
FB['lrv'] = np.log(FB.rv25); FB['ldv'] = np.log(FB.dv60); FB['lpx'] = np.log(FB.open); FB['negap'] = -FB.gap25
CF = ['pm_volat', 'rv25', 'pm_trend', 'pm_rate', 'pm_pos', 'pm_nb', 'pm_inten', 'pm_tsize', 'pm_retail', 'ldv', 'lpx', 'negap', 'vol60']
fit = (FB.dd <= '2020-12-31').values; post = POST(FB.dd).values; r = FB.r_prod.values
conds = {}
for c in CF:
    x = FB[c].values; ok = np.isfinite(x)
    lo, hi = np.nanquantile(x[fit & ok], [1 / 3, 2 / 3])
    conds[(c, 'top')] = ok & (x > hi); conds[(c, 'bottom')] = ok & (x <= lo)
keys = list(conds); rows = []
for a, b, c in itertools.combinations(keys, 3):
    if len({a[0], b[0], c[0]}) < 3: continue
    m = conds[a] | conds[b] | conds[c]
    rows.append((a, b, c, m.mean(), pf(r[m & fit]) - 1, pf(r[m & post]) - 1))
T = pd.DataFrame(rows, columns=['a', 'b', 'c', 'kept', 'is', 'oos'])
chosen = {('pm_volat', 'top'), ('rv25', 'top'), ('pm_trend', 'bottom')}
ch = T[[{x, y, z} == chosen for x, y, z in zip(T.a, T.b, T.c)]].iloc[0]
name = lambda t: f'{t[0]} {t[1]}'
print(f'D0930: {len(T):,} "any one of three" rules over the falling book (13 premarket features × top / bottom third, 2016–20 cuts).\n')
print(f'The chosen (pm volat top · rv25 top · pm trend bottom): keeps {ch.kept:.0%}, PF − 1 2016–20 {ch["is"]:+.2f}, 2021+ {ch.oos:+.2f}')
print(f'— rank {int((T["is"] > ch["is"]).sum()) + 1} of {len(T):,} on 2016–20, {int((T.oos > ch.oos).sum()) + 1} on 2021+.')
print(f'Spearman of the rules\' 2016–20 vs 2021+ PF − 1: {T["is"].corr(T.oos, method="spearman"):+.2f}. The top 20 on 2016–20 earn a median {T.nlargest(20, "is").oos.median():+.2f} on 2021+ '
      f'(all rules: median {T.oos.median():+.2f}; p90 {T.oos.quantile(0.9):+.2f}; the falling book itself {pf(r[post]) - 1:+.2f}).\n')
print('The top 10 on 2021+:\n\n| rule | kept | 2016–20 | 2021+ |\n|---|---|---|---|')
for _, t in T.nlargest(10, 'oos').iterrows(): print(f'| {name(t.a)} · {name(t.b)} · {name(t.c)} | {t.kept:.0%} | {t["is"]:+.2f} | {t.oos:+.2f} |')
print('\nThe top 10 on 2016–20, and what they did after:\n\n| rule | kept | 2016–20 | 2021+ |\n|---|---|---|---|')
for _, t in T.nlargest(10, 'is').iterrows(): print(f'| {name(t.a)} · {name(t.b)} · {name(t.c)} | {t.kept:.0%} | {t["is"]:+.2f} | {t.oos:+.2f} |')
ho = POST(FB.dd).values & (FB.dd > '2026-09-04').values
T['ho'] = [pf(r[(conds[x] | conds[y] | conds[z]) & ho]) - 1 for x, y, z in zip(T.a, T.b, T.c)]
ch = T[[{x, y, z} == chosen for x, y, z in zip(T.a, T.b, T.c)]].iloc[0]
print(f'HELD OUT (09-05 … 12-23, the only untouched months; the falling book {pf(r[ho]) - 1:+.2f} on {ho.sum()} trades): the chosen {ch.ho:+.2f}; '
      f'every rule median {T.ho.median():+.2f}; the top 20 on 2016–20 {T.nlargest(20, "is").ho.median():+.2f}; '
      f'the top 20 on 2021 … 12-23 (a pick like ours) {T.nlargest(20, "oos").ho.median():+.2f}.\n')
sub = np.array([pf(r[post][rng.random(post.sum()) < ch.kept]) - 1 for _ in range(2000)])
print(f'\nRandom {ch.kept:.0%} subsets of the falling book (2,000), 2021+: PF − 1 median {np.median(sub):+.2f}, p95 {np.quantile(sub, 0.95):+.2f}, p99 {np.quantile(sub, 0.99):+.2f} (the chosen {ch.oos:+.2f}).\n')
sh = []
yv = UX.r_prod.values; pu = POST(UX.dd).values
for _ in range(200):
    ys = yv.copy(); ys[U_TR] = rng.permutation(ys[U_TR]); pr, _ = u_fit(UX, U_TR, ys); m = pu & (pr >= 3)
    sh.append((m.sum() / pu.sum(), pf(yv[m]) - 1 if m.any() else np.nan))
S = pd.DataFrame(sh, columns=['kept', 'oos']).dropna()
real = pf(yv[pu & (UX.pred.values >= 3)]) - 1
kr = (pu & (UX.pred.values >= 3)).sum() / pu.sum()
us = np.array([pf(yv[pu][rng.random(pu.sum()) < kr]) - 1 for _ in range(2000)])
print(f'U0930: random {kr:.0%} subsets of the 2021+ pool (2,000): PF − 1 median {np.median(us):+.2f}, p95 {np.quantile(us, 0.95):+.2f}, p99 {np.quantile(us, 0.99):+.2f}.')
print(f'U0930: the score refit on SHUFFLED 2016–20 returns (200), gated at +3 %, on 2021+: PF − 1 median {S.oos.median():+.2f}, p95 {S.oos.quantile(0.95):+.2f} '
      f'(kept a median {S.kept.median():.0%}); the real score {real:+.2f} (kept {(pu & (UX.pred.values >= 3)).sum() / pu.sum():.0%}); the pool {pf(yv[pu]) - 1:+.2f}.')

# ----- 5
print('\n## 5 D0930 step by step\n')
steps = [('the pool (gap ≤ −2 %, rv25 ≥ 0.25)', lambda D: D[(D.gap <= -0.02) & (D.rv25 >= 0.25)]),
         ('+ pm volat ≥ 10.9 bp', lambda D: D[(D.gap <= -0.02) & (D.rv25 >= 0.25) & (D.pm_volat >= 10.9)]),
         ('+ falling (pm trend ≤ −2.56 %)', lambda D: D[(D.gap <= -0.02) & (D.rv25 >= 0.25) & (D.pm_volat >= 10.9) & (D.pm_trend <= -0.0256)]),
         ('+ one of three (as decided)', lambda D: d_rule(D, DEC))]
yrs = list(range(2016, 2027))
print('| step | ' + ' | '.join(map(str, yrs)) + ' |\n|---|' + '---|' * len(yrs))
for lab, f in steps:
    S = f(DX); print(f'| {lab} | ' + ' | '.join((lambda x: f'{pf(x) - 1:+.2f} ({len(x)})' if len(x) else '—')(S[S.yr == y].r_prod) for y in yrs) + ' |')
PD = DX[POST(DX.dd)]; dl = np.array(sorted(PD.day.unique())); idx = {d: i for i, d in enumerate(dl)}
masks = [PD.index.isin(f(PD).index) for _, f in steps]; di = PD.day.map(idx).values; rr = PD.r_prod.values
G = np.zeros((len(steps), len(dl))); L = np.zeros((len(steps), len(dl)))
for k, m in enumerate(masks):
    np.add.at(G[k], di[m & (rr > 0)], rr[m & (rr > 0)]); np.add.at(L[k], di[m & (rr < 0)], -rr[m & (rr < 0)])
B = []
for _ in range(2000):
    s = rng.integers(0, len(dl), len(dl)); B.append(G[:, s].sum(1) / L[:, s].sum(1) - 1)
B = np.array(B)
print('\nDay-clustered bootstrap, 2021 … 12-23 (2,000 resamples of the days), PF − 1:\n\n| step | point | 5 % | 95 % | the gain over the step before: 5 % … 95 % | P(gain ≤ 0) |\n|---|---|---|---|---|---|')
for k, (lab, _) in enumerate(steps):
    pt = G[k].sum() / L[k].sum() - 1; q = np.quantile(B[:, k], [0.05, 0.95])
    gn = '' if k == 0 else (lambda d: f'{np.quantile(d, 0.05):+.2f} … {np.quantile(d, 0.95):+.2f} | {(d <= 0).mean():.1%}')(B[:, k] - B[:, k - 1])
    print(f'| {lab} | {pt:+.2f} | {q[0]:+.2f} | {q[1]:+.2f} | {gn or "— | —"} |')
