#!/usr/bin/env python3
r"""GH-61 — D0930's FALLING rule refit on the distance from the 07:30 anchor (2026-12-29, user: "we did find that the 7:30 price works better than
the later ones, so it might make sense to replace the premarket trend feature with it" … "Yes" to refitting D0930's falling rule on it).
The current rule (GH-45/46): gap ≤ −2 %, rv25 ≥ 0.25, no earnings (8-K), FALLING pm trend ≤ −2.56 %, pm volat ≥ 10.9 bp, and ONE of pm volat > 57 bp ·
rv25 > 1.28 · pm trend ≤ −5.8 %. pm trend = the 09:25 price / the premarket VWAP − 1.
The replacement: e = the open / the 1 h-half-life volume-weighted EWMA of the 04:00–07:30 tape − 1 (GH-58/59, pm_ewma2 v0730_1h; a stock with no
bar before 07:30 has no e and is not falling). Its cuts by the SAME procedure as the trend's, checked here: the falling cut = the 2016–20 quantile
of the D universe that −2.56 % is for the trend; the deep cut = the falling book's 2016–20 quantile that −5.8 % is. Also the matched-count cut.
GH-61b (user: "Let's also measure the 7:30 EWMA from 9:25 instead of the open"): e25 = the last 1 s VWAP before 09:25 (pm trend's own
numerator; pm_marks p0925) / the same EWMA − 1, refit the same way. Production exits. trades/yr · PF − 1 · mean %, 2016–20 / 2021 … 09-04 / held out.
    cd research && python3 scripts/equity/gaphv_d0930_0730.py > data/equity/gaphv/d0930_0730.md 2> logs/gaphv_d0930_0730.log
"""
import io, contextlib, sys, numpy as np, pandas as pd
sys.path.insert(0, 'scripts/equity')
with contextlib.redirect_stdout(io.StringIO()):
    src = open('scripts/equity/gaphv_rvol25.py').read(); exec(src[src.index('import sys, json'):src.index("def pf(x):")])
D = X[(X.side == 'D0930') & (X.rv25 >= 0.25) & ~X.earn].dropna(subset=['pm_volat', 'pm_trend']).copy()
D['d'] = pd.to_datetime(D.d).dt.date
W2 = pd.read_parquet('data/equity/gaphv/pm_ewma2.parquet')[['ticker', 'd', 'v0730_1h']]
D = D.merge(W2, on=['ticker', 'd'], how='left').merge(E[['ticker', 'd', 'open']].assign(d=lambda x: pd.to_datetime(x.d).dt.date), on=['ticker', 'd'], how='left')
D['e_open'] = D.open / D.v0730_1h - 1
P25 = pd.read_parquet('data/equity/gaphv/pm_marks.parquet')[['ticker', 'd', 'p0925']]
D = D.merge(P25, on=['ticker', 'd'], how='left'); D['e25'] = D.p0925 / D.v0730_1h - 1
D['era'] = np.where(D.dd.dt.year <= 2020, 0, np.where(D.dd <= '2026-09-04', 1, 2)); YRS = [4.4, 5.68, 0.30]
def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
def row(lab, S):
    return f'| {lab} | ' + ' | '.join(f'{(S.era == k).sum() / YRS[k]:.0f} · {pf(S.r_prod[S.era == k].values) - 1:+.2f} · {S.r_prod[S.era == k].mean():+.2f}' for k in range(3)) + ' |'
print('# GH-61 — D0930\'s falling rule on the 07:30 anchor\n')
print(__doc__.split('\n\n')[0].split('\n', 1)[1].replace('\n', ' ') + '\n')
for EC, ELAB in (('e_open', 'the open'), ('e25', 'the 09:25 price')):
    D['e'] = D[EC]
    print(f'## e measured from {ELAB}\n')
    fit = D[D.era == 0]
    q_fall = (fit.pm_trend <= -0.0256).mean()
    Bk = D[(D.pm_trend <= -0.0256) & (D.pm_volat >= 10.9)]; q_deep = (Bk[Bk.era == 0].pm_trend <= -0.058).mean()
    rvc = 1.282317396956768
    ef = np.nanquantile(fit.e, q_fall); 
    Be = D[(D.e <= ef) & (D.pm_volat >= 10.9)]; ed = np.nanquantile(Be[Be.era == 0].e, q_deep)
    print(f'The trend cuts are quantiles: −2.56 % = the {q_fall:.1%} quantile of the 2016–20 D universe ({len(fit):,} trades); −5.8 % = the {q_deep:.1%} '
          f'quantile of the falling book\'s 2016–20. The same quantiles of e: falling ≤ **{100 * ef:+.1f} %**, deep ≤ **{100 * ed:+.1f} %**. '
          f'e missing for {D.e.isna().mean():.1%} of the universe. ρ(e, pm trend) = {D[["e", "pm_trend"]].corr("spearman").iloc[0, 1]:+.2f}.\n')
    print('| rule | 2016–20 | 2021 … 09-04 | held out |\n|---|---|---|---|')
    print(row('the D universe (rv25 ≥ 0.25, no earnings)', D))
    cur_f = D[(D.pm_trend <= -0.0256) & (D.pm_volat >= 10.9)]
    cur = cur_f[(cur_f.pm_volat > 57) | (cur_f.rv25 > rvc) | (cur_f.pm_trend <= -0.058)]
    print(row('**current**: falling book (trend ≤ −2.56 %, volat ≥ 10.9)', cur_f))
    print(row('**current**: + one of three (the decided rule)', cur))
    new_f = D[(D.e <= ef) & (D.pm_volat >= 10.9)]
    new = new_f[(new_f.pm_volat > 57) | (new_f.rv25 > rvc) | (new_f.e <= ed)]
    print(row(f'07:30: falling book (e ≤ {100 * ef:+.1f} %, volat ≥ 10.9)', new_f))
    print(row(f'**07:30: + one of three** (deep = e ≤ {100 * ed:+.1f} %)', new))
    mix = new_f[(new_f.pm_volat > 57) | (new_f.rv25 > rvc) | (new_f.pm_trend <= -0.058)]
    print(row('07:30 falling + the trend\'s deep cut', mix))
    mix2 = cur_f[(cur_f.pm_volat > 57) | (cur_f.rv25 > rvc) | (cur_f.e <= ed)]
    print(row('the trend\'s falling + the 07:30 deep cut', mix2))
    # matched count: the e cut giving the decided rule's size
    for ecut in np.arange(-0.02, -0.16, -0.01):
        f_ = D[(D.e <= ecut) & (D.pm_volat >= 10.9)]; r_ = f_[(f_.pm_volat > 57) | (f_.rv25 > rvc) | (f_.e <= ed)]
        if len(r_) <= len(cur): break
    print(row(f'07:30, matched count to the decided rule (falling e ≤ {100 * ecut:+.0f} %)', r_))
    both = D.index.isin(cur.index) & D.index.isin(new.index)
    print(row('in both rules', D[both])); print(row('current only', D[D.index.isin(cur.index) & ~both])); print(row('07:30 only', D[D.index.isin(new.index) & ~both]))
    print(f'\nOverlap: {both.sum():,} trades in both; current {len(cur):,}, 07:30 {len(new):,}.')
