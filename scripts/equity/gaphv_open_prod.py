#!/usr/bin/env python3
r"""GH-31 helper — the opening shorts' PRODUCTION-exit returns per trade (GH-24's ruling, 2026-11-23): short the official open; the
ONE volatility-stop EWMA from 09:30 (off < 09:35 · 700 · 500 · 350 bp: volstop6's pinf_a700_b500); out at 15:30 otherwise; plus
U0930: cover at a half-hour mark from 11:00 when the 30m bar's VWAP is above V30 (the 09:30–10:00 bar's VWAP; GH-22's V30·BAR) /
D0930: the 1s break of M2 (max of the 09:30 and 10:00 bars' VWAPs) from 13:00. The first exit wins. Gross, % of the entry.
Returns a frame: ticker, d, side, r_prod (%), exit ('vol' | 'level' | '1530'), yr.
    import: from gaphv_open_prod import prod   (cwd research)"""
import io, contextlib, sys, numpy as np, pandas as pd
sys.path.insert(0, 'scripts/equity')
def prod():
    with contextlib.redirect_stdout(io.StringIO()):
        from gaphv_exits import X, CHK
        from gaphv_volstop import hm2s
    X = (X.merge(pd.read_parquet('data/equity/gaphv/stops0930.parquet'), on=['ticker', 'd'])
          .merge(pd.read_parquet('data/equity/gaphv/stops.parquet').filter(regex='^(ticker|d|bv.*)$'), on=['ticker', 'd'], how='left')
          .merge(pd.read_parquet('data/equity/gaphv/volstop6.parquet')[['ticker', 'd', 'pinf_a700_b500_t', 'pinf_a700_b500_x']], on=['ticker', 'd'], how='left'))
    out = []
    for side, flag in (('U0930', 'u0930'), ('D0930', 'd0930')):
        A = X[X[flag] & np.isfinite(X.open) & (X.open > 0)].copy().reset_index(drop=True)
        e = A.open.values
        st = A.pinf_a700_b500_t.values.astype(float); sx = A.pinf_a700_b500_x.values
        px, bsec = A.x1530.values, np.full(len(A), 55800.0)
        v = (st > 0) & np.isfinite(sx) & (st < bsec)
        ex_t = np.where(v, st, bsec); ex_x = np.where(v, sx, px); ex_x = np.where(np.isfinite(ex_x), ex_x, A.close.values)
        how = np.where(v, 'vol', '1530').astype(object)
        if side == 'U0930':                      # V30 · BAR from 11:00
            lvl = A['V30'].values; mt = np.full(len(A), -1.0); mx = np.full(len(A), np.nan)
            for m in CHK:
                if hm2s(m) < hm2s('1100'): continue
                val = A['bv' + m].values
                go = (mt < 0) & np.isfinite(val) & (val > lvl) & np.isfinite(A[f'x{m}'].values)
                mt[go] = hm2s(m); mx[go] = A[f'x{m}'].values[go]
            fired = (mt > 0) & (mt < ex_t)
        else:                                    # M2 · BRK from 13:00
            bt = A['brk_M2_1300_t'].values.astype(float); mx = A['brk_M2_1300_x'].values
            fired = (bt > 0) & np.isfinite(mx) & (bt < ex_t)
        ex_x = np.where(fired, mx, ex_x); how = np.where(fired, 'level', how)
        out.append(pd.DataFrame(dict(ticker=A.ticker, d=A.d, side=side, r_prod=100 * (1 - ex_x / e), exit=how, yr=A.yr)))
    return pd.concat(out, ignore_index=True)
if __name__ == '__main__':
    P = prod()
    for s, g in P.groupby('side'):
        old = g[pd.to_datetime(g.d) <= '2026-09-04']; r = old.r_prod
        print(s, 'to 09-04:', len(old), 'Σ', round(r.sum()), 'PF', round(r[r > 0].sum() / -r[r < 0].sum(), 2), 'worst', round(r.min()), '| exits', g.exit.value_counts().to_dict())
