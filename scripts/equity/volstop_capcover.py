#!/usr/bin/env python3
r"""§49ae / GF-107o / GH-50 — the CAPPED COVER (dawnfader_results.md §49ac) on the VOLATILITY STOP (2026-12-25, user: "add the cap to
VolatilityStop. We'll have to make sure that the cap doesn't break any of the existing triggers").
The stop fires on volatility, not a level: the cap's level = the 1 s VWAP of the slot-completing second that fired (the Oms's
VolatilityStop signal price, GapV4.OnBar). The cover from the next second: uncapped = the $5k VWAP (the studies' fill); capped =
the $5k VWAP of the seconds whose 1 s VWAP ≤ L × (1 + 0.20 × 2^((s − t0) / 1200)), to the close (a shortfall: the close).
Books: (1) GF-107n's gap-up short (v4s/short_volstop.parquet, 11 fires); (2) the GapFader HV opening shorts U0930 / D0930
with the ruled stop (GH-13g, volstop6 pinf_a700_b500: 629 fires) — ZJYL / PGHL's halts among them.
    cd research && python3 scripts/equity/volstop_capcover.py > data/equity/gaphv/volstop_capcover.md 2> logs/volstop_capcover.log"""
import os, sys
import duckdb, numpy as np, pandas as pd
sys.path.insert(0, 'scripts/equity')
from gaphv_volstop3 import fill
C, HALF, CLOSE = 0.20, 1200.0, 57600
def cfill(sec, px, vol, t, lvl, close):
    a = int(np.searchsorted(sec, t))
    if a >= len(sec): return close, np.nan
    s = sec[a:]; cap = lvl * (1 + C * np.power(2.0, (s - (t - 1)) / HALF)); m = px[a:] <= cap
    dv = np.cumsum(np.where(m, px[a:] * vol[a:], 0.0)); k = int(np.searchsorted(dv, 5000.0))
    if k < len(dv): return dv[k] / np.where(m[:k + 1], vol[a:a + k + 1], 0.0).sum(), int(s[k]) - (t - 1)
    got = dv[-1] if len(dv) else 0.0; sh = np.where(m, vol[a:], 0.0).sum() if len(dv) else 0.0
    return 5000.0 / (sh + (5000.0 - got) / close), np.nan
G = pd.read_parquet('data/equity/gapfader/v4s/short_volstop.parquet'); G = G[G.fired].copy()
G = G.merge(pd.read_parquet('data/equity/gapfader/v4s/pool.parquet', columns=['ticker', 'date', 'cross_px', 'x5k_1550']), on=['ticker', 'date']).rename(columns={'x5k_1550': 'close'})
G = G.assign(book='GF-107n gap-up short', d=G.date, t=G.t.astype(int), entry=G.cross_px)
E = pd.read_parquet('data/equity/gaphv/events.parquet', columns=['ticker', 'd', 'u0930', 'd0930', 'open', 'close']); E = E[E.u0930 | E.d0930]
H = E.merge(pd.read_parquet('data/equity/gaphv/volstop6.parquet', columns=['ticker', 'd', 'pinf_a700_b500_t']), on=['ticker', 'd'])
H = H[H.pinf_a700_b500_t > 0].copy(); H['d'] = H.d.astype(str)
H = H.assign(book=np.where(H.u0930, 'HV U0930', 'HV D0930'), t=H.pinf_a700_b500_t.astype(int), entry=H.open)
A = pd.concat([G[['book', 'ticker', 'd', 't', 'entry', 'close']], H[['book', 'ticker', 'd', 't', 'entry', 'close']]], ignore_index=True)
rows = []
for d, g in A.groupby('d'):
    f = f'data/intraday_1s_slim/{d}.parquet'
    if not os.path.exists(f): continue
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'")
    B = con.execute(f"SELECT ticker, bucket, vwap, volume FROM '{f}' WHERE ticker IN (SELECT unnest(?)) AND bucket >= 34200 AND bucket < {CLOSE} "
                    "AND volume > 0 AND vwap > 0 ORDER BY ticker, bucket", [list(g.ticker.unique())]).df()
    Bt = {t: x for t, x in B.groupby('ticker')}
    for r in g.itertuples():
        x = Bt.get(r.ticker)
        if x is None: continue
        sec, px, vol = x.bucket.values, x.vwap.values.astype(float), x.volume.values.astype(float)
        j = np.searchsorted(sec, r.t - 1, side='right') - 1; lvl = px[j] if j >= 0 else np.nan
        u = fill(sec, px, vol, r.t, r.close); c, w = cfill(sec, px, vol, r.t, lvl, r.close)
        rows.append(dict(book=r.book, ticker=r.ticker, d=d, t=r.t, entry=r.entry, lvl=lvl, x_u=u, x_c=c, wait=w,
                         y_u=100 * (1 - u / r.entry), y_c=100 * (1 - c / r.entry)))
R = pd.DataFrame(rows); R.to_parquet('data/equity/gaphv/volstop_capcover.parquet', index=False)
R['ch'] = ~np.isclose(R.x_u, R.x_c, rtol=1e-9)
print('# The capped cover on the volatility stop (cap = the trigger second\'s 1 s VWAP × (1 + 20 % × 2^(min / 20)))\n')
print('| book | fires | covers the cap changed | Σ % uncapped | Σ % capped | worst uncapped | worst capped | max cover / trigger, uncapped |\n|---|---|---|---|---|---|---|---|')
for b, g in R.groupby('book'):
    print(f'| {b} | {len(g)} | {int(g.ch.sum())} | {g.y_u.sum():+,.1f} | {g.y_c.sum():+,.1f} | {g.y_u.min():+.1f} | {g.y_c.min():+.1f} | {(g.x_u / g.lvl).max():.3f} |')
z = R[R.ch | R.ticker.isin(['ZJYL', 'PGHL'])].copy()
z['at'] = z.t.map(lambda s: f'{(s - 1) // 3600:02d}:{(s - 1) // 60 % 60:02d}:{(s - 1) % 60:02d}')
print('\n## The covers the cap changed, and ZJYL / PGHL\n')
print(z[['book', 'd', 'ticker', 'at', 'entry', 'lvl', 'x_u', 'x_c', 'wait', 'y_u', 'y_c']].round(3).to_markdown(index=False))
q = (R.x_u / R.lvl)
print(f'\nthe uncapped cover over the trigger price: p50 {q.median():.3f}, p90 {q.quantile(.9):.3f}, p99 {q.quantile(.99):.3f}, max {q.max():.3f}')
