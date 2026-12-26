#!/usr/bin/env python3
r"""§49bf — DAWNFADER, ONE POSITION PER TICKER (2026-12-26, user: "Run the one-position-per-ticker sim first"). The production Fader holds one want per ticker, so
the research's mc = 0 (every setup its own trade) becomes a SEQUENCE per ticker-day: the first eligible setup is entered; a stop frees the ticker at the cover's
fill second, and the next setup after it may be entered; a time exit (the 1st up-halt from 11:00, or 15:00) ends the ticker's day; ≤ 9 legs.
Exact from §49bc's setups (pm_ewma_h20_legs.parquet: each setup's stopped result depends only on its own entry). DawnFader = entries 04:00–07:00, the +10 %
EWMA gate. Setup rules: (A) session highs only (§49ay's), (B) every 20-min high, (C) session highs + 20-min highs ≥ 10 % below the session high (§49bc).
Busted days out. Flat size (1 unit a leg); the distance-sized book = §49be's dist model fitted on the odd / even years (each predicted by the other).
    cd research && python3 scripts/news/dawnfader_seq.py > data/news/ah_spikers/dawnfader_seq.md 2> logs/news_dawnfader_seq.log"""
import numpy as np, pandas as pd
src = open('scripts/news/pm_ewma_fit.py').read(); exec(src[:src.index("TERMS = [")])
D = L[L.t_in < 25200].copy()
RULES = {'(A) session highs': D.sess_hi, '(B) every 20-min high': pd.Series(True, index=D.index), '(C) session highs + ≥ 10 % below': D.sess_hi | (D.below >= 10)}
def sequence(X):
    """the one-position-per-ticker book: the chosen setups' index"""
    keep = []
    for _, g in X.sort_values(['ticker', 'day1', 't_in']).groupby(['ticker', 'day1'], sort=False):
        tfree = 0; n = 0
        for i, t_in, t_out in zip(g.index, g.t_in.to_numpy(), g.t_out.to_numpy()):
            if t_in < tfree: continue
            keep.append(i); n += 1
            if t_out < 0 or n >= 9: break
            tfree = t_out
    return keep
def dist_size(X):
    """§49be's dist model, odd / even years cross-fitted, on the given setups"""
    R = X.y.to_numpy(); WIN = R > 0; YR = X.yr.to_numpy(); d = np.log(X.p_dec / X.ewma).to_numpy(); sz = np.full(len(X), np.nan)
    for fit, ap in ((YR % 2 == 1, YR % 2 == 0), (YR % 2 == 0, YR % 2 == 1)):
        Xm = np.column_stack([np.ones(len(X)), zs(d, fit)])
        bp = fit_logistic(Xm[fit], WIN[fit] * 1.0); bw = fit_loglink(Xm[fit & WIN], R[fit & WIN]); bl = fit_loglink(Xm[fit & ~WIN], -R[fit & ~WIN])
        p = 1 / (1 + np.exp(-(Xm @ bp))); sz[ap] = np.clip(p * np.exp(Xm @ bw) / ((1 - p) * np.exp(Xm @ bl)) - 1, 0.125, 2.0)[ap]
    return sz
print('# §49bf DawnFader — one position per ticker (entries 04:00–07:00, the +10 % EWMA gate)\n')
print('Per leg: PF, mean %. mc = 0 = every setup its own trade (the research so far); seq = one position per ticker. Busted days out.\n')
print('| group | setups | mc = 0: setups · PF | seq: legs · ticker-days · legs / day | seq PF | seq mean % | net PF 0.3 % / 1 % | 2016–23 / 2024–26 PF | worst ticker-day Σ % | '
      'stopped | seq PF distance-sized | days with a leg · mean legs a day |\n|---|---|---|---|---|---|---|---|---|---|---|---|')
BOOK = {}
for g in ('AH', 'PM'):
    for rn, rm in RULES.items():
        X = D[(D.grp == g) & rm]; S = X.loc[sequence(X)].copy(); S['sz'] = dist_size(S); BOOK[(g, rn)] = S
        T = S.groupby(['ticker', 'day1']).y.sum()
        print(f'| {g} | {rn} | {len(X):,} · {pf(X.y):.2f} | {len(S):,} · {len(T):,} · {len(S) / len(T):.2f} | {pf(S.y):.2f} | {S.y.mean():+.2f} | '
              f'{pf(S.y - 0.3):.2f} / {pf(S.y - 1):.2f} | {pf(S.y[S.era == "2016–23"]):.2f} / {pf(S.y[S.era == "2024–26"]):.2f} | {T.min():.0f} | {(S.t_out >= 0).mean():.0%} | '
              f'{pf(S.y * S.sz):.2f} | {S.day1.nunique():,} · {S.groupby("day1").size().mean():.1f} |')
print('\n## The chosen book — (C) — by the distance over the EWMA (seq, stopped PF · legs)\n')
edges = [10, 15, 20, 30, 50, 100, 1e9]
rows = []
for g in ('AH', 'PM'):
    S = BOOK[(g, '(C) session highs + ≥ 10 % below')]; b = pd.cut(S.dew, edges, right=False)
    rows.append(pd.Series({f'+{i.left:g}…{"" if i.right > 1e8 else f"{i.right:g}"} %': f'{pf(S.y[b == i]):.2f} ({(b == i).sum():,})' for i in b.cat.categories}, name=g))
print(pd.DataFrame(rows).T.to_markdown(), '\n')
print('## The chosen book (C), both groups together — by year (seq, flat)\n\n| year | legs | ticker-days | PF | Σ % | mean legs a day | the best day Σ % / the worst |\n|---|---|---|---|---|---|---|')
C = pd.concat([BOOK[(g, '(C) session highs + ≥ 10 % below')] for g in ('AH', 'PM')])
for y, x in C.groupby('yr'):
    dd = x.groupby('day1').y.sum()
    print(f'| {y} | {len(x):,} | {x.groupby(["ticker", "day1"]).ngroups:,} | {pf(x.y):.2f} | {x.y.sum():,.0f} | {x.groupby("day1").size().mean():.1f} | {dd.max():.0f} / {dd.min():.0f} |')
C.to_parquet('data/news/ah_spikers/dawnfader_seq_book.parquet')
print(f'\nAll: {len(C):,} legs, PF {pf(C.y):.2f}, distance-sized {pf(C.y * C.sz):.2f}; concurrent positions at a time (04:00–07:00 entries, held to the exit): '
      f'max {max(((C.t_in <= t) & (np.where(C.t_out >= 0, C.t_out, C.t_end) > t)).groupby(C.day1).sum().max() for t in (18000, 21600, 25200))}')
