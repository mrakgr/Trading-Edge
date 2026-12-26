#!/usr/bin/env python3
r"""§49ay — THE STOPPED SYSTEM with the EWMA +10 % gate INSIDE the entry rule (2026-12-26; user 12-25: "That's a really good idea … we'll try it out tomorrow").
The whole market (every common stock / ADR on every D+1, no split between D and D+1), §49ak's system: k 3, continuity ≥ 162 of 180 s, stop = entry × exp(3 sd)
capped at +20 %, the 20 % cover cap (doubling every 20 min), out at the 1st up-halt from 11:00 or 15:00, entries before 12:00, and the gate of §49ax: the
DECISION price (the last 1 s VWAP before the entry second) vs the 30-min-half-life volume-weighted EWMA of D's 09:30–20:00 tape.
⭐ mc = 0 (user: "we can run it with mc = 0. We should just write down the exit marks for the stop and otherwise simulate it as unstopped"): EVERY setup is its own
trade, independent of the others, so a gate / sizing applied post hoc is EXACT. Per setup: the stopped result (y; the stop's capped cover, else the time exit)
and the unstopped one (y_ns, the time exit), the stop's mark (t_stop, the trigger second; t_out, the cover's fill second). Kept: decision price ≥ EWMA × (1 + GATE),
GATE = 0 by default (so any gate ≥ 0 % can be applied after).
Causal: the EWMA ends at D's 20:00; the SQL prefilter (some 1 s VWAP before 12:00 ≥ 1.10 × EWMA, and ≥ 162 bars in some 180 s window) only drops tickers the
rule could never trade. Kept per leg: the EWMA, D's close, D−1's close (D's own move), D's after-hours high (the group: AH = ≥ +20 % over D's close), D's $ volume.
    cd research && python3 scripts/news/pm_ewma_book.py build > logs/news_pm_ewma_book.log 2>&1
    cd research && python3 scripts/news/pm_ewma_book.py test 2025-06-16"""
import os, sys, time
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
_b20 = list(sys.argv); sys.argv = ['x']
_c = open('scripts/news/pm_all.py').read(); exec(_c[_c.index('import os, sys, glob, time'):_c.index('REF = None')])
sys.argv = _b20
GATE = float(os.environ.get('GATE', '0.0')); HL = 1800.0
OUT = f'data/news/ah_spikers/pm_ewma_legs{os.environ.get("SUF", "")}.parquet'
def legs_g(sec, px, vol, close1, ups, SU, gate_px):
    L = []
    for th, hp, ts in SU:
        te = ts + 1
        if te >= 43200: break
        a = int(np.searchsorted(sec, ts - 180, side='right')); bb = int(np.searchsorted(sec, ts, side='right'))
        if bb - a < 162 or px[bb - 1] < gate_px: continue
        e = fill(sec, px, vol, te, close1)
        lv, w = np.log(px[a:bb]), vol[a:bb]; mu = np.average(lv, weights=w); sd = np.sqrt(np.average((lv - mu) ** 2, weights=w))
        k0 = int(np.searchsorted(sec, te)); lvl = e * (1 + min(np.exp(3 * sd) - 1, 0.20))
        tend = min([S15] + [u for u in ups if u >= E11 and u > te])
        xt = close1 if tend >= CLOSE else fill(sec, px, vol, tend, close1)
        hit = np.nonzero((px[k0:] >= lvl) & (sec[k0:] < tend))[0]; x = xt; t0 = -1; tx = -1
        if len(hit):
            t0 = int(sec[k0 + hit[0]]); r = cfill(sec, px, vol, t0, lvl, 0.2, tend, close1)
            if r is not None: x, tx = r
        L.append((len(L) + 1, int(th), te, float(px[bb - 1]), e, lvl, 100 * (1 - x / e), 100 * (1 - xt / e), t0, tx, int(tend)))
    return L
REF = None
def init():
    global REF
    REF = pd.read_parquet('data/v2/ticker_reference.parquet')[['ticker', 'type']].drop_duplicates('ticker')
def job(d1):
    d0 = PRV.get(d1)
    if d0 is None: return []
    con = duckdb.connect(); con.execute("SET memory_limit='1500MB'"); con.execute("SET threads=2")
    C = con.execute(f"""WITH ew AS (SELECT ticker, sum(power(2.0, -(72000 - bucket) / {HL}) * volume * vwap) / sum(power(2.0, -(72000 - bucket) / {HL}) * volume) AS ewma
                                    FROM read_parquet('{TAPE}/{d0}.parquet') WHERE volume > 0 AND vwap > 0 AND bucket >= 34200 AND bucket < 72000 GROUP BY ticker),
                             b AS (SELECT ticker, bucket, vwap FROM read_parquet('{TAPE}/{d1}.parquet') WHERE volume > 0 AND vwap > 0 AND bucket >= 14220 AND bucket < 43200),
                             w AS (SELECT ticker, vwap, count(*) OVER (PARTITION BY ticker ORDER BY bucket RANGE BETWEEN 179 PRECEDING AND CURRENT ROW) n FROM b)
                        SELECT w.ticker, any_value(ew.ewma) AS ewma FROM w JOIN ew USING (ticker) GROUP BY w.ticker
                        HAVING max(w.n) >= 162 AND max(w.vwap) >= {1 + GATE} * any_value(ew.ewma)""").df()
    if not len(C): con.close(); return []
    D = con.execute(f"""WITH p AS (SELECT ticker, CAST(date AS VARCHAR) AS d, close, volume, lag(close) OVER (PARTITION BY ticker ORDER BY date) AS close_m1,
                                          lag(CAST(date AS VARCHAR)) OVER (PARTITION BY ticker ORDER BY date) AS d_m1
                                   FROM 'data/v2/daily_prices.parquet' WHERE ticker IN (SELECT unnest(?)) AND date <= DATE '{d0}')
                        SELECT p.ticker, p.close, p.close * p.volume AS dv0, p.close_m1, a.n AS n0, b.n AS n1, m.n AS nm FROM p
                        LEFT JOIN 'data/v2/daily_adjusted.parquet' a ON a.ticker = p.ticker AND CAST(a.date AS VARCHAR) = '{d0}'
                        LEFT JOIN 'data/v2/daily_adjusted.parquet' b ON b.ticker = p.ticker AND CAST(b.date AS VARCHAR) = '{d1}'
                        LEFT JOIN 'data/v2/daily_adjusted.parquet' m ON m.ticker = p.ticker AND CAST(m.date AS VARCHAR) = p.d_m1
                        WHERE p.d = '{d0}'""", [list(C.ticker)]).df().drop_duplicates('ticker')
    D = D[~((D.n0 != D.n1) & D.n0.notna() & D.n1.notna()) & (D.close > 0)].merge(REF, on='ticker', how='left'); D = D[D.type.isin(['CS', 'ADRC'])]
    D['dsplit'] = (D.n0 != D.nm) & D.n0.notna() & D.nm.notna()          # a split between D−1 and D: D's own move undefined
    if not len(D): con.close(); return []
    AH = con.execute(f"""SELECT ticker, max(vwap) AS ah_hi, sum(vwap * volume) AS ah_dv FROM read_parquet('{TAPE}/{d0}.parquet') WHERE ticker IN (SELECT unnest(?))
                         AND volume > 0 AND vwap > 0 AND bucket >= 57600 AND bucket < 72000 GROUP BY ticker""", [list(D.ticker)]).df()
    D = D.merge(AH, on='ticker', how='left').merge(C, on='ticker').set_index('ticker')
    B = con.execute(f"SELECT ticker, bucket, vwap, volume FROM read_parquet('{TAPE}/{d1}.parquet') WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0 "
                    f"AND bucket >= {PM0} AND bucket < {CLOSE} ORDER BY ticker, bucket", [list(D.index)]).df(); con.close()
    tk = B.ticker.to_numpy(); cut = np.nonzero(tk[1:] != tk[:-1])[0] + 1; starts = np.concatenate([[0], cut]); ends = np.concatenate([cut, [len(tk)]])
    S, P, V = B.bucket.to_numpy(), B.vwap.to_numpy(float), B.volume.to_numpy(float); out = []
    for a0, a1 in zip(starts, ends):
        if a1 <= a0: continue
        t = tk[a0]; sec, px, vol = S[a0:a1], P[a0:a1], V[a0:a1]
        if len(sec) < 200: continue
        r = D.loc[t]; c0 = float(r.close); ah = (r.ah_hi / c0 - 1) if np.isfinite(r.ah_hi) else np.nan
        rth = (sec >= 34200) & (sec <= 57600); c1 = px[rth][-1] if rth.any() else px[-1]
        for L in legs_g(sec, px, vol, c1, upmarks(sec, px), setups(sec, px, 3), (1 + GATE) * float(r.ewma)):
            out.append((t, d0, d1, *L, float(r.ewma), c0, float(r.close_m1) if np.isfinite(r.close_m1) and not r.dsplit else np.nan,
                        ah, float(r.ah_dv) if np.isfinite(r.ah_dv) else 0.0, float(r.dv0)))
    return out
COLS = ['ticker', 'day', 'day1', 'setup', 't_hi', 't_in', 'p_dec', 'entry', 'stop', 'y', 'y_ns', 't_stop', 't_out', 't_end', 'ewma', 'close', 'close_m1', 'ah_ret', 'ah_dv', 'dv0']
if __name__ == '__main__' and len(sys.argv) > 2 and sys.argv[1] == 'test':
    init(); t = time.time(); L = job(sys.argv[2]); print(pd.DataFrame(L, columns=COLS).round(3).to_string()); print(f'{len(L)} legs, {time.time() - t:.1f}s'); sys.exit(0)
if __name__ == '__main__' and len(sys.argv) > 1 and sys.argv[1] == 'build':
    t0 = time.time(); RES = []
    with Pool(3, initializer=init) as p:
        for i, r in enumerate(p.imap_unordered(job, DAYS[1:], chunksize=2)):
            RES.extend(r)
            if i % 100 == 0: print(f'{i}/{len(DAYS) - 1} days, {len(RES):,} legs, {time.time() - t0:.0f}s', flush=True)
    pd.DataFrame(RES, columns=COLS).to_parquet(OUT, index=False); print(f'wrote {len(RES):,} legs, {time.time() - t0:.0f}s')
