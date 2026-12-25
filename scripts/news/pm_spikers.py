#!/usr/bin/env python3
r"""§49ah — the PREMARKET spikers with and WITHOUT yesterday's after-hours spike (2026-12-25, user: "if a stock only spikes in the premarket and reaches past our
gate, but not yesterday's after hours would that perform worse or better given the same distance from yesterday's close?").
PASS 1 (build): each pair of trading days (D, D+1) of the 1 s bars: every ticker whose D+1 PREMARKET high (the max 1 s VWAP in [04:00, 09:30)) is ≥ +40 % over D's
last RTH 1 s VWAP; its D after-hours high / $ / traded seconds ([16:00, 20:00)), its D+1 premarket $ / traded seconds; then D's OFFICIAL close (daily_prices), kept
at a premarket high ≥ +50 % over it; the type (CS / ADRC), a split between D and D+1 (daily_adjusted n) out, the premarket ≥ $50k and ≥ 60 traded seconds.
PASS 2 (build): §49ag's system (§49v + the 20 % cover cap) with the +50 % gate (entry ≥ D's close × 1.5), leg by leg, on every one of them.
The groups: ah_ret = D's after-hours high / D's close − 1: ≥ +50 % (the §49 universe's spike) / +20–50 % / < +20 % (premarket only).
    cd research && python3 scripts/news/pm_spikers.py build > logs/news_pm_spikers.log 2>&1
    cd research && python3 scripts/news/pm_spikers.py > data/news/ah_spikers/pm_spikers.md 2>> logs/news_pm_spikers.log"""
import os, sys, glob, time
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
_b11 = list(sys.argv); sys.argv = ['x']
_c = open('scripts/news/ah_spikers_capcover.py').read(); exec(_c[_c.index('import os, sys'):_c.index("if __name__ == '__main__':")])
sys.argv = _b11
TAPE, OUTD = 'data/intraday_1s_slim', 'data/news/ah_spikers'
PM_MIN = float(os.environ.get('PM_MIN', '0.5')); NODV = os.environ.get('NODV') == '1'
SUF = ('' if PM_MIN == 0.5 else f'_{int(PM_MIN * 100)}') + ('_nodv' if NODV else '')   # NODV (§49ar): the control without the whole-premarket \$ / seconds filter (a lookahead for premarket entries)   # §49aq: a wider universe (PM_MIN=0.2)
DAYS = sorted(os.path.basename(f)[:10] for f in glob.glob(f'{TAPE}/*.parquet')); NXT = dict(zip(DAYS[:-1], DAYS[1:]))
def pass1(d):
    d1 = NXT[d]; con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    return con.execute(f"""
        WITH a AS (SELECT ticker, max(vwap) FILTER (WHERE bucket >= 57600 AND bucket < 72000) AS ah_hi,
                          sum(vwap * volume) FILTER (WHERE bucket >= 57600 AND bucket < 72000) AS ah_dv,
                          count(*) FILTER (WHERE bucket >= 57600 AND bucket < 72000) AS ah_secs,
                          arg_max(vwap, bucket) FILTER (WHERE bucket >= 34200 AND bucket < 57600) AS rth_last
                   FROM read_parquet('{TAPE}/{d}.parquet') WHERE volume > 0 AND vwap > 0 GROUP BY ticker),
             b AS (SELECT ticker, max(vwap) FILTER (WHERE bucket >= 14400 AND bucket < 34200) AS pm_hi,
                          arg_max(bucket, vwap) FILTER (WHERE bucket >= 14400 AND bucket < 34200) AS pm_hi_sec,
                          sum(vwap * volume) FILTER (WHERE bucket >= 14400 AND bucket < 34200) AS pm_dv,
                          count(*) FILTER (WHERE bucket >= 14400 AND bucket < 34200) AS pm_secs,
                          arg_max(vwap, bucket) FILTER (WHERE bucket >= 34200 AND bucket <= 57600) AS close1
                   FROM read_parquet('{TAPE}/{d1}.parquet') WHERE volume > 0 AND vwap > 0 GROUP BY ticker)
        SELECT b.*, a.ah_hi, a.ah_dv, a.ah_secs, a.rth_last, '{d}' AS day, '{d1}' AS day1 FROM b JOIN a USING (ticker)
        WHERE b.pm_hi >= {min(1.4, 0.95 * (1 + PM_MIN))} * a.rth_last""").df()
def pf(x):
    x = np.asarray(x); x = x[np.isfinite(x)]; g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
def legs_g(sec, px, vol, close1, close0, ups, SU, g=0.5):
    tfree = 14400; L = []
    for th, hp, ts in SU:
        if ts < tfree: continue
        a = int(np.searchsorted(sec, ts - 180, side='right')); bb = int(np.searchsorted(sec, ts, side='right'))
        if bb - a < 162: continue
        te = ts + 1; e = fill(sec, px, vol, te, close1)
        if e < close0 * (1 + g): continue
        lv, w = np.log(px[a:bb]), vol[a:bb]; mu = np.average(lv, weights=w); sd = np.sqrt(np.average((lv - mu) ** 2, weights=w))
        k0 = int(np.searchsorted(sec, te)); lvl = e * (1 + min(np.exp(3 * sd) - 1, 0.20))
        tend = min([S15] + [u for u in ups if u >= E11 and u > te])
        hit = np.nonzero((px[k0:] >= lvl) & (sec[k0:] < tend))[0]; x = None; tx = None
        if len(hit):
            r = cfill(sec, px, vol, int(sec[k0 + hit[0]]), lvl, 0.2, tend, close1)
            if r is not None: x, tx = r
        if x is None: x = close1 if tend >= CLOSE else fill(sec, px, vol, tend, close1)
        L.append(dict(leg=len(L) + 1, t_in=te, entry=e, y=100 * (1 - x / e)))
        if tx is None or len(L) > 8: break
        tfree = tx
    return L
def pass2(args):
    d1, G = args; B = load(d1, G.ticker); out = []
    for row in G.itertuples():
        b = B[B.ticker == row.ticker]; sec, px, vol = b.bucket.values, b.vwap.values.astype(float), b.volume.values.astype(float)
        if len(sec) < 30: continue
        c1 = row.close1 if np.isfinite(row.close1) else px[-1]
        for L in legs_g(sec, px, vol, c1, row.close, upmarks(sec, px), setups(sec, px, 3)):
            out.append(dict(ticker=row.ticker, day=row.day, day1=d1, **L))
    return out
if len(sys.argv) > 1 and sys.argv[1] == 'build':
    t0 = time.time(); res = []
    with Pool(4) as p:
        for i, r in enumerate(p.imap_unordered(pass1, DAYS[:-1], chunksize=4)):
            res.append(r)
            if i % 250 == 0: print(f'pass 1: {i}/{len(DAYS) - 1} days, {time.time() - t0:.0f}s', flush=True)
    A = pd.concat(res, ignore_index=True)
    con = duckdb.connect(); con.execute("SET memory_limit='3GB'"); con.register('a', A[['ticker', 'day', 'day1']].drop_duplicates())
    C = con.execute("SELECT p.ticker, CAST(p.date AS VARCHAR) AS day, p.close FROM 'data/v2/daily_prices.parquet' p JOIN a ON a.ticker = p.ticker AND CAST(p.date AS VARCHAR) = a.day").df()
    A = A.merge(C, on=['ticker', 'day'], how='inner'); A['pm_ret'] = A.pm_hi / A.close - 1; A['ah_ret'] = A.ah_hi / A.close - 1
    A = A[A.pm_ret >= PM_MIN].copy()
    S = con.execute("""WITH s AS (SELECT ticker, CAST(date AS VARCHAR) AS d, n FROM 'data/v2/daily_adjusted.parquet' WHERE ticker IN (SELECT DISTINCT ticker FROM a))
                       SELECT a.ticker, a.day, s0.n AS n0, s1.n AS n1 FROM a LEFT JOIN s s0 ON s0.ticker = a.ticker AND s0.d = a.day
                       LEFT JOIN s s1 ON s1.ticker = a.ticker AND s1.d = a.day1""").df()
    A = A.merge(S, on=['ticker', 'day'], how='left'); A['split'] = (A.n0 != A.n1) & A.n0.notna() & A.n1.notna()
    A = A.merge(pd.read_parquet('data/v2/ticker_reference.parquet')[['ticker', 'type']], on='ticker', how='left')
    A = A[A.type.isin(['CS', 'ADRC']) & ~A.split & (NODV | ((A.pm_dv >= 50e3) & (A.pm_secs >= 60)))].copy()
    A.to_parquet(f'{OUTD}/pm_spikers{SUF}.parquet', index=False)
    print(f'pass 1 done: {len(A):,} premarket spikers ≥ +50 % (ah_ret ≥ 0.5: {(A.ah_ret >= 0.5).sum():,}), {time.time() - t0:.0f}s', flush=True)
    if os.environ.get('SKIP2') == '1': sys.exit(0)                 # the universe only (§49aq)
    res = []
    with Pool(4) as p:
        for r in p.imap_unordered(pass2, [(d, g) for d, g in A.groupby('day1')], chunksize=8): res.extend(r)
    pd.DataFrame(res).to_parquet(f'{OUTD}/pm_spikers_legs{SUF}.parquet', index=False); print(f'wrote {len(res):,} legs, {time.time() - t0:.0f}s'); sys.exit(0)
# ---- the report ----
A = pd.read_parquet(f'{OUTD}/pm_spikers.parquet').drop_duplicates(['ticker', 'day'])     # ticker_reference lists some tickers under two types (ADRC + CS)
L = pd.read_parquet(f'{OUTD}/pm_spikers_legs.parquet').drop_duplicates(['ticker', 'day', 't_in'])   # …whose legs pass 2 simulated twice
L = L.merge(A[['ticker', 'day', 'close', 'ah_ret', 'ah_dv', 'pm_ret']], on=['ticker', 'day'])
Bu = pd.read_parquet('data/news/ah_spikers/busts.parquet'); bad = set(Bu[Bu.n_bust >= 100][['ticker', 'day1']].itertuples(index=False, name=None))
L = L[[(t, d) not in bad for t, d in zip(L.ticker, L.day1)]].copy()
L['dcl'] = 100 * (L.entry / L.close - 1)
L['grp'] = np.select([L.ah_ret >= 0.5, L.ah_ret >= 0.2], ['AH ≥ +50 %', 'AH +20–50 %'], 'AH < +20 % (premarket only)')
L['era'] = np.select([L.day <= '2020-12-31', L.day <= '2023-12-31'], ['2016–20', '2021–23'], '2024–26')
A['grp'] = np.select([A.ah_ret >= 0.5, A.ah_ret >= 0.2], ['AH ≥ +50 %', 'AH +20–50 %'], 'AH < +20 % (premarket only)')
print('# §49ah Premarket spikers ≥ +50 % over yesterday\'s close, by yesterday\'s after-hours spike\n')
print(f'{len(A):,} ticker-days (premarket ≥ \\$50k, ≥ 60 s, CS / ADRC, no split): ' + ', '.join(f'{k} {v:,}' for k, v in A.grp.value_counts().items()) + '\n')
print('## The system (+50 % gate), by group\n\n| group | days traded | legs | Σ % | PF | mean % a leg | worst leg | 2016–20 / 2021–23 / 2024–26 PF (legs) |\n|---|---|---|---|---|---|---|---|')
for gname, g in L.groupby('grp'):
    print(f'| {gname} | {g.groupby(["ticker", "day"]).ngroups:,} | {len(g):,} | {g.y.sum():,.0f} | {pf(g.y):.2f} | {g.y.mean():+.2f} | {g.y.min():.0f} | '
          + ' / '.join(f'{pf(g.y[g.era == e]):.2f} ({(g.era == e).sum()})' for e in ('2016–20', '2021–23', '2024–26')) + ' |')
L['bin'] = pd.cut(L.dcl, [50, 100, 150, 200, 300, 1e9], right=False)
T = L.groupby(['bin', 'grp'], observed=True).y.agg(lambda x: f'{pf(x):.2f} ({len(x)})').unstack()
print('\n## PF (legs) at the same distance from yesterday\'s close\n'); print(T.to_markdown())
T2 = L[L.era == '2024–26'].groupby(['bin', 'grp'], observed=True).y.agg(lambda x: f'{pf(x):.2f} ({len(x)})').unstack()
print('\n### 2024–26 only\n'); print(T2.to_markdown())
