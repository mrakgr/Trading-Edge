#!/usr/bin/env python3
r"""GH-51 — U1000's TRADE SELECTION (2026-12-29, user: "the gap up system hasn't been worked on recently. Many weeks ago, we worked a
lot on the stops for it and decided on that, but we were using loose gates at the time and could probably do better with stricter
trade selection").

The book: U1000 (gap ≥ +4 %, rvol30 ≥ 1, dv60_med ≥ $500k, open ≥ $1), eligible when z > −2 (GH-16) and the one 09:30 volatility
EWMA (700 · 500 · 350, volstop6 pinf_a700_b500) has NOT fired before 10:00 (GH-24 ruling). Short the 10:00 $5k VWAP; the GH-24
exits: that EWMA's first firing after 10:00, or at a half-hour mark from 11:00 the 30m bar's VWAP above V30 (the 09:30–10:00
VWAP = stops.bv1000), else out at 15:30. Gross, % of the entry. (The halt filter, GH-26 S40x, is left out: 41 flags in the
whole book.)
Every feature is known at 10:00. Eras: 2016–20 (fit) / 2021 … 2026-09-04 / held out 09-05 … 12-23.
    cd research && python3 scripts/equity/gaphv_u1000_feats.py > data/equity/gaphv/u1000_feats.md 2> logs/gaphv_u1000_feats.log
"""
import io, contextlib, sys, numpy as np, pandas as pd
sys.path.insert(0, 'scripts/equity')
with contextlib.redirect_stdout(io.StringIO()):
    from gaphv_exits import X, CHK, pf, f2
    from gaphv_volstop import hm2s

def book():
    A = (X[X.u1000].merge(pd.read_parquet('data/equity/gaphv/entry10.parquet'), on=['ticker', 'd'], how='left')
          .merge(pd.read_parquet('data/equity/gaphv/stops.parquet').filter(regex='^(ticker|d|bv.*)$'), on=['ticker', 'd'], how='left')
          .merge(pd.read_parquet('data/equity/gaphv/volstop6.parquet')[['ticker', 'd', 'pinf_a700_b500_t', 'pinf_a700_b500_x']], on=['ticker', 'd'], how='left')
          .merge(pd.read_parquet('data/equity/gaphv/features.parquet'), on=['ticker', 'd'], how='left'))
    st = A.pinf_a700_b500_t.values.astype(float)
    A = A[~(A.z < -2.0) & ~((st > 0) & (st < 36000)) & np.isfinite(A.x1000) & (A.x1000 > 0)].copy().reset_index(drop=True)
    e = A.x1000.values
    st = A.pinf_a700_b500_t.values.astype(float); sx = A.pinf_a700_b500_x.values
    v = (st > 0) & np.isfinite(sx) & (st < 55800)
    ex_t = np.where(v, st, 55800.0); ex_x = np.where(v, sx, A.x1530.values)
    ex_x = np.where(np.isfinite(ex_x), ex_x, A.close.values); how = np.where(v, 'vol', '1530').astype(object)
    lvl = A.bv1000.values; mt = np.full(len(A), -1.0); mx = np.full(len(A), np.nan)
    for m in CHK:
        if hm2s(m) < hm2s('1100'): continue
        val = A['bv' + m].values
        go = (mt < 0) & np.isfinite(val) & (val > lvl) & np.isfinite(A[f'x{m}'].values)
        mt[go] = hm2s(m); mx[go] = A[f'x{m}'].values[go]
    fired = (mt > 0) & (mt < ex_t)
    ex_x = np.where(fired, mx, ex_x); how = np.where(fired, 'level', how)
    A['y'] = 100 * (1 - ex_x / e); A['exit'] = how
    dd = pd.to_datetime(A.d)
    A['era'] = np.where(dd.dt.year <= 2020, '2016–20', np.where(dd <= '2026-09-04', '2021 … 09-04', 'held out'))
    # features known at 10:00
    A['lrv30'] = np.log(A.rv30); A['lrvpm'] = np.log(A.rvpm.clip(lower=1e-3)); A['ldv60'] = np.log(A.dv60)
    A['lpx'] = np.log(A.open); A['run10'] = 100 * (A.x1000 / A.open - 1)          # the open → 10:00
    A['vs_v30'] = 100 * (A.x1000 / A.bv1000 - 1)
    return A

FEATS = [('gap', 'the gap, %'), ('lrv30', 'ln rvol, first 30 min'), ('lrvpm', 'ln premarket rvol'), ('volat30', 'volat30 (bp)'),
         ('range30', 'range30'), ('ret30', 'ret30'), ('run10', 'open → 10:00 entry, %'), ('vs_v30', 'entry vs V30, %'),
         ('pos30', 'pos30 (place in 09:30–10:00 range)'), ('z', 'z (entry in the 30-min distribution)'), ('slope', 'slope 09:30–10:00, bp/min'),
         ('er30', 'er30 (efficiency)'), ('inten30', 'inten30'), ('nb30', 'nb30 (traded seconds)'), ('retail30', 'retail30'),
         ('hi30_min', 'minute of the 30-min high'), ('pm_volat', 'pm volat'), ('pm_rate', 'pm rate'), ('pm_pos', 'pm pos'),
         ('pm_trend', 'pm trend'), ('ldv60', 'ln dv60'), ('lpx', 'ln price')]
ERAS = ['2016–20', '2021 … 09-04', 'held out']

if __name__ == '__main__':
    A = book()
    print('# GH-51 — U1000\'s trade selection: the features at 10:00 on the production exits\n')
    print(__doc__.split('\n\n')[1].replace('\n', ' ') + '\n')
    print('**The book** (n · PF − 1 · mean %):\n')
    print('| era | n | PF − 1 | mean | worst | exits vol / level / 15:30 |\n|---|---|---|---|---|---|')
    for era in ERAS + ['all']:
        g = A if era == 'all' else A[A.era == era]
        ex = g.exit.value_counts(normalize=True)
        print(f'| {era} | {len(g):,} | {pf(g.y.values) - 1:+.2f} | {g.y.mean():+.2f} | {g.y.min():.0f} | '
              f'{ex.get("vol", 0):.0%} / {ex.get("level", 0):.0%} / {ex.get("1530", 0):.0%} |')
    print()
    print('**Each feature by quintile** (the cuts from 2016–20): PF − 1 per era, n in the first; the Spearman ρ with y per era\n')
    for c, lab in FEATS:
        g = A[np.isfinite(A[c])]
        q = np.nanquantile(g[g.era == '2016–20'][c], [0.2, 0.4, 0.6, 0.8])
        b = np.searchsorted(q, g[c].values, side='right')
        rho = ' / '.join(f'{g[g.era == e][[c, "y"]].corr("spearman").iloc[0, 1]:+.3f}' for e in ERAS)
        print(f'### {lab} (`{c}`) — ρ {rho}\n')
        print('| quintile | range | ' + ' | '.join(ERAS) + ' |\n|---|---|' + '---|' * len(ERAS))
        edges = [-np.inf] + list(q) + [np.inf]
        for k in range(5):
            m = b == k; cells = []
            for e in ERAS:
                y = g.y.values[m & (g.era == e).values]
                cells.append(f'{pf(y) - 1:+.2f} ({len(y)})' if len(y) else '—')
            print(f'| Q{k + 1} | {edges[k]:.3g} … {edges[k + 1]:.3g} | ' + ' | '.join(cells) + ' |')
        print()
    cols = [c for c, _ in FEATS]
    C = A[A.era != 'held out'][cols].corr('spearman')
    print('**The features\' Spearman correlations** (2016 … 09-04; |ρ| ≥ 0.4 listed)\n')
    pairs = [(a, b, C.loc[a, b]) for i, a in enumerate(cols) for b in cols[i + 1:] if abs(C.loc[a, b]) >= 0.4]
    for a, b, r in sorted(pairs, key=lambda t: -abs(t[2])): print(f'- {a} × {b}: {r:+.2f}')
    A[['ticker', 'd', 'era', 'y', 'exit'] + cols].to_parquet('data/equity/gaphv/u1000_book.parquet', index=False)
