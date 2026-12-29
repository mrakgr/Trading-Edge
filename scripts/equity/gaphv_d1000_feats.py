#!/usr/bin/env python3
r"""GH-53 — D1000 and its relation to D0930 (2026-12-29, user: "What about D1000. How does it relate to D0930?").

The book: D1000 (gap ≤ −4 %, rvol30 ≥ 1, dv60_med ≥ $500k, open ≥ $1), eligible when z > −2 (GH-16) and the one 09:30 volatility EWMA
(volstop6 pinf_a700_b500) has NOT fired before 10:00 (GH-24 ruling). Short the 10:00 $5k VWAP; GH-24's D1000 exits: that EWMA's first
firing after 10:00, or the 1s break of M2 (max of the 09:30 and 10:00 bars' VWAPs) from 13:00 (d1000.parquet brk_M2_1300), else out at
15:30. Gross, % of the entry. "D0930's days" = the stock-days GH-45's D0930 rule (falling + one of three) shorts (the borrow signal list,
tag D0930). The features are GH-51's, all known at 10:00. Eras: 2016–20 / 2021 … 2026-09-04 / held out 09-05 … 12-23.
    cd research && python3 scripts/equity/gaphv_d1000.py > logs/gaphv_d1000.log 2>&1      (the M2 table, to 12-23)
    cd research && python3 scripts/equity/gaphv_d1000_feats.py > data/equity/gaphv/d1000_feats.md 2> logs/gaphv_d1000_feats.log
"""
import io, contextlib, sys, numpy as np, pandas as pd
sys.path.insert(0, 'scripts/equity')
with contextlib.redirect_stdout(io.StringIO()):
    from gaphv_exits import X, pf
ERAS = ['2016–20', '2021 … 09-04', 'held out']

def book():
    A = (X[X.d1000].merge(pd.read_parquet('data/equity/gaphv/entry10.parquet'), on=['ticker', 'd'], how='left')
          .merge(pd.read_parquet('data/equity/gaphv/d1000.parquet')[['ticker', 'd', 'M2', 'brk_M2_1300_t', 'brk_M2_1300_x']], on=['ticker', 'd'], how='left')
          .merge(pd.read_parquet('data/equity/gaphv/stops.parquet')[['ticker', 'd', 'bv1000']], on=['ticker', 'd'], how='left')
          .merge(pd.read_parquet('data/equity/gaphv/volstop6.parquet')[['ticker', 'd', 'pinf_a700_b500_t', 'pinf_a700_b500_x']], on=['ticker', 'd'], how='left')
          .merge(pd.read_parquet('data/equity/gaphv/features.parquet'), on=['ticker', 'd'], how='left'))
    st = A.pinf_a700_b500_t.values.astype(float)
    A = A[~(A.z < -2.0) & ~((st > 0) & (st < 36000)) & np.isfinite(A.x1000) & (A.x1000 > 0)].copy().reset_index(drop=True)
    e = A.x1000.values
    st = A.pinf_a700_b500_t.values.astype(float); sx = A.pinf_a700_b500_x.values
    v = (st > 0) & np.isfinite(sx) & (st < 55800)
    ex_t = np.where(v, st, 55800.0); ex_x = np.where(v, sx, A.x1530.values)
    ex_x = np.where(np.isfinite(ex_x), ex_x, A.close.values); how = np.where(v, 'vol', '1530').astype(object)
    bt = A.brk_M2_1300_t.values.astype(float); bx = A.brk_M2_1300_x.values
    fired = (bt > 0) & np.isfinite(bx) & (bt < ex_t)
    ex_x = np.where(fired, bx, ex_x); how = np.where(fired, 'level', how)
    A['y'] = 100 * (1 - ex_x / e); A['exit'] = how
    dd = pd.to_datetime(A.d)
    A['era'] = np.where(dd.dt.year <= 2020, '2016–20', np.where(dd <= '2026-09-04', '2021 … 09-04', 'held out'))
    A['lrv30'] = np.log(A.rv30); A['lrvpm'] = np.log(A.rvpm.clip(lower=1e-3)); A['ldv60'] = np.log(A.dv60)
    A['lpx'] = np.log(A.open); A['run10'] = 100 * (A.x1000 / A.open - 1); A['vs_v30'] = 100 * (A.x1000 / A.bv1000 - 1)
    A['late'] = A.lrv30 - A.lrvpm
    S = pd.read_parquet('data/equity/gaphv/gaphv_borrow_signals.parquet'); S = S[S.tag == 'D0930']
    key = set(zip(S.ticker, pd.to_datetime(S.date).dt.date))
    A['in_d0930'] = [(t, pd.Timestamp(d).date()) in key for t, d in zip(A.ticker, A.d)]
    return A

FEATS = [('gap', 'the gap'), ('lrv30', 'ln rvol30'), ('lrvpm', 'ln pm rvol'), ('late', 'ln(rvol30 / pm rvol)'), ('volat30', 'volat30 (bp)'),
         ('run10', 'open → 10:00, %'), ('vs_v30', 'entry vs V30, %'), ('pos30', 'pos30'), ('z', 'z'), ('slope', 'slope 09:30–10:00'),
         ('er30', 'er30'), ('nb30', 'traded seconds 09:30–10:00'), ('retail30', 'retail30'), ('pm_volat', 'pm volat'), ('pm_rate', 'pm rate'),
         ('pm_pos', 'pm pos'), ('pm_trend', 'pm trend'), ('ldv60', 'ln dv60'), ('lpx', 'ln price')]
def cell(g): return ' | '.join(f'{pf(g[g.era == e].y.values) - 1:+.2f} ({(g.era == e).sum()})' for e in ERAS)

if __name__ == '__main__':
    A = book()
    print('# GH-53 — D1000 and its relation to D0930\n')
    print('PF − 1 (n) by era: ' + ' / '.join(ERAS) + '. The production exits; see the script for the rules.\n')
    print(f'| book | {" | ".join(ERAS)} | exits vol / level / 15:30 |\n|---|---|---|---|---|')
    for lab, g in (('D1000, all', A), ('on D0930\'s days', A[A.in_d0930]), ('**the rest**', A[~A.in_d0930])):
        ex = g.exit.value_counts(normalize=True)
        print(f'| {lab} | {cell(g)} | {ex.get("vol", 0):.0%} / {ex.get("level", 0):.0%} / {ex.get("1530", 0):.0%} |')
    print()
    # how much of D1000 is D0930's universe at all (gap ≤ −2 %, rvol_pm ≥ 0.25)?
    A['d0930_univ'] = A.d0930.fillna(False).astype(bool)
    print(f'| D1000 in D0930\'s UNIVERSE (gap ≤ −2 %, pm rvol ≥ 0.25) | {cell(A[A.d0930_univ])} |\n| … not in it | {cell(A[~A.d0930_univ])} |\n')
    for sub, lab in ((A[~A.in_d0930], 'the rest (not D0930\'s days)'), (A[A.in_d0930], 'D0930\'s days')):
        fit = sub[sub.era == '2016–20']
        print(f'## {lab} — each feature by quintile (cuts on this subset\'s 2016–20)\n')
        for c, nm in FEATS:
            g = sub[np.isfinite(sub[c])]; f = fit[np.isfinite(fit[c])]
            if len(f) < 50: continue
            q = np.nanquantile(f[c], [0.2, 0.4, 0.6, 0.8]); b = np.searchsorted(q, g[c].values, side='right'); ed = [-np.inf] + list(q) + [np.inf]
            print(f'### {nm} (`{c}`)\n\n| quintile | range | {" | ".join(ERAS)} |\n|---|---|---|---|---|')
            for k in range(5): print(f'| Q{k+1} | {ed[k]:.3g} … {ed[k+1]:.3g} | {cell(g[b == k])} |')
            print()
    A[['ticker', 'd', 'era', 'y', 'exit', 'in_d0930', 'd0930_univ'] + [c for c, _ in FEATS]].to_parquet('data/equity/gaphv/d1000_book.parquet', index=False)
