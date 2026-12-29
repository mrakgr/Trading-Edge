#!/usr/bin/env python3
r"""GH-59 — the volume-weighted premarket EWMA's END TIME, swept every half hour 04:30 … 09:00, half-life 1 h and 2 h (2026-12-29, user: "Let's do a
sweep over every half hour for both 1h and 2h EWMA to figure out which one is best. I wonder if we should be considering times earlier or later
than 7:30?"). ew = Σ w·v·p / Σ w·v over d's 1 s bars from 04:00 to the end, w = 2^(−(end − t) / h). As GH-58: each anchor's faded group = the
same share of the book as the 07:30 price's ≤ −5 % group (U0930 rule 17.6 %), at its own threshold; a stock with no bar before the end is not
faded. PF − 1 (n), 2016–20 / 2021 … 09-04 / held out.
    cd research && python3 scripts/equity/gaphv_pm_ewma_sweep.py build > logs/gaphv_pm_ewma_sweep.log 2>&1
    cd research && python3 scripts/equity/gaphv_pm_ewma_sweep.py > data/equity/gaphv/pm_ewma_sweep.md 2>> logs/gaphv_pm_ewma_sweep.log
"""
import os, sys, time, io, contextlib
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
TAPE = 'data/intraday_1s_slim'; OUT = 'data/equity/gaphv/pm_ewma_sweep.parquet'
ENDS = {f'{h:02d}{m:02d}': h * 3600 + m * 60 for h in range(4, 10) for m in (0, 30) if 4 * 3600 + 1800 <= h * 3600 + m * 60 <= 9 * 3600}
HL = {'1h': 3600, '2h': 7200}
def job(args):
    d, tick = args
    f = f'{TAPE}/{d}.parquet'
    if not os.path.exists(f): return None
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    cols = ', '.join(f"sum(CASE WHEN bucket < {T} THEN power(2.0, -({T} - bucket) / {h}.0) * volume * vwap END) / "
                     f"sum(CASE WHEN bucket < {T} THEN power(2.0, -({T} - bucket) / {h}.0) * volume END) AS w{e}_{k}"
                     for e, T in ENDS.items() for k, h in HL.items())
    R = con.execute(f"SELECT ticker, {cols} FROM read_parquet('{f}') WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0 "
                    f"AND bucket >= 14400 AND bucket < 32400 GROUP BY ticker", [tick]).df()
    con.close(); R['d'] = d; return R
if sys.argv[1:2] == ['build']:
    t0 = time.time()
    E = pd.read_parquet('data/equity/gaphv/events.parquet', columns=['ticker', 'd']); E['d'] = pd.to_datetime(E.d).dt.strftime('%Y-%m-%d')
    res = []
    with Pool(6) as p:
        for i, r in enumerate(p.imap_unordered(job, [(d, list(g.ticker)) for d, g in E.groupby('d')], chunksize=8)):
            if r is not None and len(r): res.append(r)
            if i % 500 == 0: print(f'{i} {time.time() - t0:.0f}s', flush=True)
    R = pd.concat(res, ignore_index=True); R['d'] = pd.to_datetime(R.d).dt.date
    R.to_parquet(OUT, index=False); print(f'wrote {len(R):,} of {len(E):,}, {time.time() - t0:.0f}s'); sys.exit()
sys.path.insert(0, 'scripts/equity')
with contextlib.redirect_stdout(io.StringIO()):
    from gaphv_exits import pf
ERAS = ['2016–20', '2021 … 09-04', 'held out']
def cell(g): return ' / '.join(f'{pf(g[g.era == e].y.values) - 1:+.2f} ({(g.era == e).sum()})' for e in ERAS)
A = (pd.read_parquet('data/equity/gaphv/ewma_books.parquet').merge(pd.read_parquet(OUT), on=['ticker', 'd'], how='left')
     .merge(pd.read_parquet('data/equity/gaphv/pm_marks.parquet')[['ticker', 'd', 'p0730', 'v0730']], on=['ticker', 'd'], how='left'))
A['e_p0730'] = np.where(A.v0730 > 0, 100 * (A.px / A.p0730 - 1), np.nan)
print('# GH-59 — the premarket EWMA\'s end time, every half hour, half-life 1 h and 2 h\n')
print(__doc__.split('\n\n')[0].split('\n', 1)[1].replace('\n', ' ') + '\n')
for side, book in (('U0930', 'rule'), ('U0930', 'universe'), ('U1000', 'universe'), ('D0930', 'universe'), ('D1000', 'universe')):
    B = A[(A.side == side) & (A.rule if book == 'rule' else True)]
    share = (B.e_p0730 <= -5).mean()
    print(f'## {side} {book} — {len(B):,} trades; the faded share {share:.1%}\n')
    print('| end | half-life | covered | threshold | faded | the rest |\n|---|---|---|---|---|---|')
    f = B.e_p0730 <= -5
    print(f'| 07:30 price | — | {B.e_p0730.notna().mean():.0%} | ≤ −5.0 % | {cell(B[f])} | {cell(B[~f])} |')
    for e in ENDS:
        for k in HL:
            c = 100 * (B.px / B[f'w{e}_{k}'] - 1); q = min(1.0, share * len(B) / max(1, c.notna().sum()))
            thr = np.nanquantile(c, q); f = c <= thr
            print(f'| {e[:2]}:{e[2:]} | {k} | {c.notna().mean():.0%} | ≤ {thr:+.1f} % | {cell(B[f])} | {cell(B[~f])} |')
    print()
