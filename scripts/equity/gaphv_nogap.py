#!/usr/bin/env python3
r"""GH-74 build — the NO-GAP universe: heavy premarket volume WITHOUT a gap (2027-01-01, user: "Let's build the no-gap universe first").
The test of the continuation theory's prediction 4 (GH-73): if the opening shorts sell a high-attention name whose premarket is already
fading, the gap is not needed — a stock opening within ±2 % on heavy premarket volume should short the same way.

1. the daily part = gapfader_census.py's (CS / ADRC by the dated ticker_types, the Oms's mislabel exclusions, the previous session ≤ 4 days
   back, 20 prior sessions in the episode, dv20_prior ≥ \$250k, open ≥ \$0.50), the holder's-return gap, but |gap| < 2 % (the census's
   complement); not an early close; to 2026-12-23
2. a full-market premarket scan per 1 s file: shares 04:00–09:25 per ticker; kept when ≥ 5 % of avgvol20_prior (a loose prefilter:
   the mean ≥ the median)
3. the 60-session median volume / dollar volume (gaphv_wide's join); kept: rv25 ≥ 0.1, dv60 ≥ \$500k, open ≥ \$1
4. per event: gaphv_wide.day() — rv25, p0925, pm trend, the VW z's, pm retail, D's after-hours EWMA, r_hold, r_vs
    cd research && python3 -u scripts/equity/gaphv_nogap.py > logs/gaphv_nogap.log 2>&1
Output: data/equity/gaphv/nogap.parquet (the wide table's columns)"""
import os, re, sys, time, duckdb, numpy as np, pandas as pd
from multiprocessing import Pool
import tempfile; TMPD = os.path.join(tempfile.gettempdir(), 'gaphv_duck'); os.makedirs(TMPD, exist_ok=True)   # per process: DuckDB's spill names collide in a shared dir
sys.path.insert(0, 'scripts/equity')
import gaphv_wide as W

OUT = 'data/equity/gaphv/nogap.parquet'; TO = '2026-12-23'
EARLY = {"2016-11-25", "2017-07-03", "2017-11-24", "2018-07-03", "2018-11-23", "2018-12-24", "2019-07-03", "2019-11-29", "2019-12-24",
         "2020-11-27", "2020-12-24", "2021-11-26", "2022-11-25", "2023-07-03", "2023-11-24", "2024-07-03", "2024-11-29", "2024-12-24",
         "2025-07-03", "2025-11-28", "2025-12-24", "2026-11-27", "2026-12-24"}
CEF = {"CCD", "CGO", "CHI", "CHW", "CHY", "CPZ", "CSQ", "HERZ", "SDHY", "VCX", "RVII", "BPRE", "CFND"}
RX = {k: re.compile(p, re.I) for k, p in {
    "warrant": r"\bwarrants?\b|\(adw\)|\bwts?\b", "rights": r"\brights\b", "units": r"\bunits?\b|\buts\b",
    "equity_units": r"common units|\bcom (uts|units?)\b|limited partner|ltd partner|partnership|\bpartners\b|\bl\.? ?p\.? (uts|units?)\b|units of bene|\btr (uts|units?)\b|\btrust\b.*\bunits?\b|paired",
    "preferred": r"\bpreferred (stock|shares?|units?|securities)\b|\bcumulative\b|\bperpetual\b|depositary shares.*\bpreferred\b",
    "adr": r"american depositary"}.items()}
T0 = time.time()
def log(*a): print(f'[{time.time() - T0:7.1f}s]', *a, flush=True)

def excluded(t, name):
    name = name or ''
    if t in CEF: return 'closed-end fund'
    if t.endswith('.WS') or RX['warrant'].search(name): return 'warrant'
    if t.endswith('.RT') or RX['rights'].search(name): return 'rights'
    if RX['preferred'].search(name) and not RX['adr'].search(name): return 'preferred'
    if t.endswith('.U') or (RX['units'].search(name) and not RX['equity_units'].search(name)): return 'units'
    return None

def daily():
    """gapfader_census.py's daily part, |gap| < 2 %"""
    con = duckdb.connect(); con.execute("SET memory_limit='4GB'"); con.execute("SET threads=6"); con.execute(f"SET temp_directory='{TMPD}/{os.getpid()}'")
    ref = con.execute("SELECT ticker, from_date, to_date, coalesce(name,'') AS name FROM 'data/v2/ticker_types.parquet' WHERE is_stock").df()
    ref['why'] = [excluded(t, n) for t, n in zip(ref.ticker, ref.name)]
    con.register('uni', ref[ref.why.isna()][['ticker', 'from_date', 'to_date']])
    G = con.execute(f"""
        WITH e0 AS (SELECT a.*, CASE WHEN a.date - lag(a.date) OVER (PARTITION BY a.ticker ORDER BY a.date) > 45 THEN 1 ELSE 0 END AS brk
                    FROM 'data/v2/daily_adjusted.parquet' a JOIN uni u ON u.ticker = a.ticker AND a.date BETWEEN u.from_date AND u.to_date),
        ep AS (SELECT *, sum(brk) OVER (PARTITION BY ticker ORDER BY date) AS episode FROM e0),
        d AS (SELECT a.ticker, a.date, a.open, a.close, a.n, a.cum_div,
                     lag(a.date) OVER w AS prev_date, lag(a.close) OVER w AS prev_close_raw, lag(a.n) OVER w AS n_prev,
                     lag(a.cum_div) OVER w AS cd_prev,
                     avg(a.volume / a.n) OVER (we ROWS BETWEEN 20 PRECEDING AND 1 PRECEDING) * a.n AS avgvol20_prior,
                     avg(a.volume * a.close) OVER (we ROWS BETWEEN 20 PRECEDING AND 1 PRECEDING) AS dv20_prior,
                     count(*) OVER (we ROWS BETWEEN 20 PRECEDING AND 1 PRECEDING) AS n_prior
              FROM ep a WINDOW w AS (PARTITION BY a.ticker ORDER BY a.date), we AS (PARTITION BY a.ticker, a.episode ORDER BY a.date))
        SELECT ticker, CAST(date AS VARCHAR) AS d, open, close, n AS n_cen, n_prev, avgvol20_prior,
               (open - (cd_prev - cum_div) / n) / (prev_close_raw * n_prev / n) - 1.0 AS gap
        FROM d WHERE date BETWEEN '2016-08-08' AND '{TO}' AND prev_date IS NOT NULL AND date - prev_date <= 4
          AND n_prior = 20 AND dv20_prior >= 250000 AND open >= 1""").df()
    con.close()
    G = G[np.isfinite(G.gap) & (G.gap.abs() < 0.02) & ~G.d.isin(EARLY) & G.close.notna()]
    return G.reset_index(drop=True)

def scan(args):
    d, g = args
    f = f'{W.BARS}/{d}.parquet'
    if not os.path.exists(f): return None
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2"); con.execute(f"SET temp_directory='{TMPD}/{os.getpid()}'")
    V = con.execute(f"""SELECT ticker, sum(volume) AS pmv FROM read_parquet('{f}') WHERE bucket >= {W.PM0} AND bucket < {W.D25}
                        AND volume > 0 AND vwap > 0 GROUP BY ticker""").df()
    con.close()
    m = g.merge(V, on='ticker'); return m[m.pmv >= 0.05 * m.avgvol20_prior]

def med60(C):
    con = duckdb.connect(); con.execute("SET memory_limit='4GB'"); con.execute("SET threads=4"); con.execute(f"SET temp_directory='{TMPD}/{os.getpid()}'")
    con.register('c0', C[['ticker', 'd']]); con.execute("CREATE TEMP TABLE c AS SELECT ticker, CAST(d AS DATE) d FROM c0")
    con.execute("""CREATE TEMP TABLE s AS SELECT ticker, date d, volume / n AS vn, close * volume AS dv, n,
                   row_number() OVER (PARTITION BY ticker ORDER BY date) i FROM 'data/v2/daily_adjusted.parquet'
                   WHERE ticker IN (SELECT DISTINCT ticker FROM c)""")
    out = []
    for y in range(2016, 2027):
        out.append(con.execute(f"""SELECT c.ticker, CAST(c.d AS VARCHAR) AS d, median(p.vn) * any_value(x.n) AS vol60, median(p.dv) AS dv60, count(*) k
            FROM c JOIN s x ON x.ticker = c.ticker AND x.d = c.d JOIN s p ON p.ticker = c.ticker AND p.i BETWEEN x.i - 60 AND x.i - 1
            WHERE year(c.d) = {y} GROUP BY c.ticker, c.d""").df())
    con.close(); return pd.concat(out, ignore_index=True)

if __name__ == '__main__':
    lim = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    G = daily(); log(f'daily |gap| < 2 %: {len(G):,} ticker-days, {G.d.nunique():,} days')
    days = sorted(G.d.unique()); days = days[-lim:] if lim else days
    keep = set(days)
    jobs = [(d, g) for d, g in G[['ticker', 'd', 'gap', 'open', 'close', 'n_cen', 'n_prev', 'avgvol20_prior']].groupby('d') if d in keep]; del G
    C = []
    with Pool(4) as p:
        for i, r in enumerate(p.imap_unordered(scan, jobs, chunksize=4)):
            if r is not None: C.append(r)
            if (i + 1) % 250 == 0: log(f'scan {i + 1}/{len(jobs)} days, {sum(map(len, C)):,} candidates')
    C = pd.concat(C, ignore_index=True); log(f'scan done: {len(C):,} candidates (pm shares ≥ 5 % of avgvol20)')
    C = C.merge(med60(C), on=['ticker', 'd'])
    C['rv25'] = C.pmv / C.vol60
    C = C[(C.k >= 20) & (C.vol60 > 0) & (C.dv60 >= 5e5) & (C.rv25 >= 0.1)].reset_index(drop=True)
    log(f'kept (rv25 ≥ 0.1, dv60 ≥ $500k): {len(C):,} events, {C.d.nunique():,} days')
    res = []
    with Pool(4) as p:
        for i, r in enumerate(p.imap_unordered(W.day, [(d, g) for d, g in C.groupby('d')], chunksize=2)):
            res.extend(r)
            if (i + 1) % 250 == 0: log(f'events {i + 1} days, {len(res):,} rows')
    R = pd.DataFrame(res); R['rv25'] = R.pm_vol25 / R.vol60; R['gap25'] = (1 + R.gap) * R.p0925 / R.open - 1; R['dew25'] = R.p0925 / R.ewma - 1
    out = OUT if not lim else OUT.replace('.parquet', f'_test{lim}.parquet')
    R.to_parquet(out, index=False); log(f'wrote {out}: {len(R):,} events')
