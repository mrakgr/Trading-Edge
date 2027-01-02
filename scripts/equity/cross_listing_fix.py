#!/usr/bin/env python3
r"""The LISTING EXCHANGE for the Tape-A/B-merged trades files (2027-01-02). The bulk trades files before 2026-09-22 record Tapes A and B both as
tape 1 (SPY, GDX, IWM: tape 1 on 2026-09-18, tape 2 on 2026-09-22), so build_cross_prints.py took every NYSE American / Arca / Cboe listing for NYSE
and its open from NYSE's own opening print. Every exchange prints its own official open (condition 16); the listing exchange's auction crosses by far
the most shares (2023-03-14: SPY Arca 387,160 vs Nasdaq 39; IBM NYSE 74,712 vs Arca 10). Rule: the listing = the exchange, of 10 NYSE, 1 NYSE
American, 11 Arca, 19 Cboe BZX, 23 (the Tape-B venues' ids as the 09-22+ cross prints have them), whose largest condition-16 print is the largest.
  validate  on 30 days from 2026-09-22 (true tapes): the rule against the cross prints' listing_exch for every tape 1/2 ticker
  fix       the ticker-days GH-65 needs (the U0930/D0930 rule trades on tape 1 before 2026-09-22): listing, open (the first condition-16 print on
            the listing exchange), its time and size → data/equity/gaphv/listing_fix.parquet
Reads only the wanted tickers' row groups (the files are sorted by ticker): about 2 s a cold day.
    cd research && python3 scripts/equity/cross_listing_fix.py validate > logs/cross_listing_validate.log 2>&1
    cd research && python3 scripts/equity/cross_listing_fix.py fix > logs/cross_listing_fix.log 2>&1
"""
import sys, time, duckdb, pandas as pd
SRC, CP = 'data/bulk/trades', 'data/equity/cross_prints'
VEN = [10, 1, 11, 19, 23]
def prints(d, tickers):
    con = duckdb.connect(); con.execute("SET memory_limit='2GB'"); con.execute("SET threads=4")
    return con.execute(f"""
      WITH p AS (SELECT ticker, exchange, size, price, sip_timestamp ts FROM read_parquet('{SRC}/{d}.parquet')
                 WHERE ticker IN (SELECT unnest(?)) AND list_contains(conditions, 16::UTINYINT) AND correction NOT IN (10, 12)
                   AND exchange IN (SELECT unnest(?))),
      e AS (SELECT ticker, exchange, max(size) mx, arg_min(price, ts) px, min(ts) ts, arg_min(size, ts) sh FROM p GROUP BY 1, 2)
      SELECT ticker, arg_max(exchange, mx) listing_exch, arg_max(px, mx) open_px, arg_max(ts, mx) open_ts, arg_max(sh, mx) open_sh,
             max(mx) / greatest(1, sum(mx) - max(mx)) dominance
      FROM e GROUP BY 1""", [list(tickers), VEN]).df().assign(d=d)
mode = sys.argv[1]
if mode == 'validate':
    C = duckdb.sql(f"SELECT ticker, date d, tape, listing_exch FROM read_parquet('{CP}/*.parquet') WHERE tape IN (1, 2) AND date >= '2026-09-22'").df()
    days = sorted(C.d.unique()); days = days[::max(1, len(days) // 30)][:30]
    out = []
    for d in days:
        t = time.time(); g = C[C.d == d]; r = prints(d, g.ticker).merge(g, on=['ticker', 'd'], suffixes=('', '_cp'))
        out.append(r); print(d, len(g), len(r), f'{time.time() - t:.1f}s', flush=True)
    R = pd.concat(out); R['ok'] = R.listing_exch == R.listing_exch_cp
    print(f'\nagree {R.ok.mean():.2%} of {len(R):,} ticker-days')
    print(pd.crosstab(R.listing_exch_cp, R.listing_exch, margins=True).to_string())
    print('\nthe disagreements, by the cross prints\' listing (dominance = the largest print / all the other venues\' largest):')
    print(R[~R.ok].groupby('listing_exch_cp').dominance.describe().to_string())
    print(R[~R.ok].head(15).to_string())
elif mode == 'fix':
    A = pd.read_parquet('data/equity/gaphv/ewma_books.parquet'); A = A[A.rule & A.side.isin(['U0930', 'D0930'])]
    k = A[['ticker', 'd']].drop_duplicates().assign(d=lambda x: x.d.astype(str))
    C = duckdb.sql(f"SELECT ticker, date d, tape FROM read_parquet('{CP}/*.parquet')").df()
    k = k.merge(C, on=['ticker', 'd']); k = k[(k.tape == 1) & (k.d < '2026-09-22')]
    print(len(k), 'ticker-days on tape 1 before 2026-09-22', flush=True)
    out = []; t0 = time.time()
    for i, (d, g) in enumerate(k.groupby('d'), 1):
        out.append(prints(d, g.ticker))
        if i % 100 == 0: print(i, d, f'{time.time() - t0:.0f}s', flush=True)
    R = pd.concat(out); R.to_parquet('data/equity/gaphv/listing_fix.parquet', index=False)
    print(f'done {len(R):,} rows, {time.time() - t0:.0f}s'); print(R.listing_exch.value_counts().to_string())
