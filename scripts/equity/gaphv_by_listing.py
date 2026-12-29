#!/usr/bin/env python3
r"""GH-65 — the decided opening books BY LISTING VENUE (2026-12-29, user: "these high-volume variants are based on a different principle, so I think
even NYSE stocks will have an edge … Let's see if when broken down by venue whether NYSE listings have an edge").
The listing per trade: the opening cross's tape in data/equity/cross_prints (tape 1 = NYSE, 3 = Nasdaq; built 2016-08 … 2023-05-12, Tape B was not
built), else the 2026-10-17 listing snapshot (XNYS / XNAS / XASE; survivors only), else "unknown". A pre-2023-05-13 trade with no cross-print row but
a snapshot XASE is NYSE American. GH-45/46's rule books, production exits (GH-54's ewma_books). Also NYSE by how late the DMM opened it (the cross
print's time; descriptive — not known at the entry). PF − 1 (n) · mean %, 2016–20 / 2021 … 09-04 / held out.
    cd research && python3 scripts/equity/gaphv_by_listing.py > data/equity/gaphv/by_listing.md 2> logs/gaphv_by_listing.log
"""
import io, contextlib, sys, numpy as np, pandas as pd, duckdb
sys.path.insert(0, 'scripts/equity')
with contextlib.redirect_stdout(io.StringIO()):
    from gaphv_exits import pf
ERAS = ['2016–20', '2021 … 09-04', 'held out']
def cell(g): return ' | '.join(f'{pf(g[g.era == e].y.values) - 1:+.2f} ({(g.era == e).sum()}) · {g[g.era == e].y.mean():+.2f}' if (g.era == e).any() else '—' for e in ERAS)
A = pd.read_parquet('data/equity/gaphv/ewma_books.parquet'); A = A[A.rule & A.side.isin(['U0930', 'D0930'])].copy()
k = A[['ticker', 'd']].drop_duplicates().assign(d=lambda x: x.d.astype(str))
con = duckdb.connect(); con.register('k', k)
C = con.execute("""SELECT c.ticker, CAST(c.date AS VARCHAR) AS d, c.tape, c.open_ts FROM read_parquet('data/equity/cross_prints/*.parquet') c
                   JOIN k ON k.ticker = c.ticker AND k.d = CAST(c.date AS VARCHAR)""").df()
A['ds'] = A.d.astype(str)
A = A.merge(C.rename(columns={'d': 'ds'}), on=['ticker', 'ds'], how='left')
S = pd.read_parquet('data/equity/gapfader/listing_2026-10-17.parquet')
A = A.merge(S, on='ticker', how='left')
A['venue'] = np.select([A.tape == 1, A.tape == 3, A.primary_exchange == 'XNYS', A.primary_exchange == 'XNAS', A.primary_exchange == 'XASE'],
                       ['NYSE', 'Nasdaq', 'NYSE', 'Nasdaq', 'NYSE American'], 'unknown')
A['src'] = np.where(A.tape.notna(), 'cross print', np.where(A.primary_exchange.notna(), 'snapshot', '—'))
print('# GH-65 — the opening books by listing venue\n')
print(__doc__.split('\n\n')[0].split('\n', 1)[1].replace('\n', ' ') + '\n')
for side in ('U0930', 'D0930'):
    B = A[A.side == side]
    print(f'## {side} rule — {len(B):,} trades; the listing from the cross prints {(B.src == "cross print").mean():.0%}, the snapshot {(B.src == "snapshot").mean():.0%}\n')
    print(f'| venue | {" | ".join(ERAS)} |\n|---|---|---|---|')
    for v in ('Nasdaq', 'NYSE', 'NYSE American', 'unknown'):
        print(f'| {v} | {cell(B[B.venue == v])} |')
    print(f'| all | {cell(B)} |\n')
    N = B[(B.venue == 'NYSE') & B.open_ts.notna()].copy()
    if len(N):
        t = pd.to_datetime(N.open_ts, unit='ns', utc=True).dt.tz_convert('America/New_York')
        N['late'] = (t.dt.hour * 3600 + t.dt.minute * 60 + t.dt.second) - 34200
        print(f'NYSE (cross-print era, {len(N)} trades) by how late the DMM opened it:\n\n| opened | trades | PF − 1 · mean |\n|---|---|---|')
        for lab, m in (('within 5 s', N.late < 5), ('5–60 s late', (N.late >= 5) & (N.late < 60)), ('1–5 min late', (N.late >= 60) & (N.late < 300)), ('≥ 5 min late', N.late >= 300)):
            g = N[m]; print(f'| {lab} | {len(g)} | {pf(g.y.values) - 1:+.2f} · {g.y.mean():+.2f} % |' if len(g) else f'| {lab} | 0 | — |')
        print()
