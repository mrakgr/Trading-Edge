#!/usr/bin/env python3
r"""SPIKEFADER WITH A STOP (2026-12-29, user: "Given that we want stops for all our shorts systems, maybe we should introduce them to SpikeFader … maybe we
could cap the losses if we introduce a volatility stop"). SpikeFader has NO stop: its one exit is the profit-taking cover (vwap < the prior 540-bar
low), so a runaway is held until it dips (VERU 2022-04-11 −83 % after 92 min, CAR 2021-11-02 −77 %). The reference book
(data/flushfader_gate_review/spikefader_reference_book.parquet, 3,067 shorts 2020-01 … 2026-07) with a stop added, the FIRST exit winning:
  vs<th>   GapFader HV's volatility stop (gaphv_volstop3.ew_series: the EWMA, half-life 10 slots, of |ln| moves between 30-present-bar slots) from
           the ENTRY, armed at 3 returns, firing at ≥ th bp (300 / 350 / 500 / 700); its level = the 1 s VWAP of the firing second (GH-50)
  ps<k>    a price stop: the first 1 s VWAP ≥ entry × (1 + k), k = 10 / 20 / 30 / 50 %; its level = entry × (1 + k)
Every stop covers with the CAPPED COVER (the OMS's: never above level × (1 + 20 % × 2^(min since the fire / 20))): the $5k VWAP of the seconds at or
below the cap from the second after the fire; a shortfall at the close fills at the close. Prices on the TAPE (data/intraday_1s_slim): the entry =
the tape's 1 s VWAP at the book's entry second (the book's own scale may differ: its loader adjusts); the book's own exit return is kept as is.
Returns short-signed, %; PF, Σ, the worst, CVaR 1 %, the share stopped, by era.
    cd research && python3 scripts/equity/spikefader_stops.py > data/equity/spikefader_stops.md 2> logs/spikefader_stops.log
"""
import io, contextlib, sys, os, time, numpy as np, pandas as pd, duckdb
from multiprocessing import Pool
sys.path.insert(0, 'scripts/equity')
with contextlib.redirect_stdout(io.StringIO()):
    from gaphv_volstop3 import ew_series
BARS = 'data/intraday_1s_slim'; CLOSE = 57600
VS = (300, 350, 500, 700); PS = (10, 20, 30, 50)

def capped(sec, px, vol, t, level, close):
    """the $5k VWAP of the seconds from t whose price is at or below the cap level × (1 + 0.2 × 2^((s − t) / 1200)); the close fills a shortfall"""
    a = np.searchsorted(sec, t)
    if a >= len(sec): return close
    s, p, v = sec[a:], px[a:], vol[a:]
    ok = p <= level * (1 + 0.2 * 2.0 ** ((s - t) / 1200.0))
    pv, vv = (p * v)[ok], v[ok]
    if not len(pv): return close
    dv = np.cumsum(pv); k = np.searchsorted(dv, 5000.0)
    if k < len(dv): return dv[k] / vv[:k + 1].sum()
    sh = 5000.0 - dv[-1]; return 5000.0 / (vv.sum() + sh / close)

def one(sec, px, vol, e_sec, x_sec):
    a = np.searchsorted(sec, e_sec)
    if a >= len(sec): return None
    e = px[min(a, len(px) - 1)] if sec[a] == e_sec else px[max(a - 1, 0)]
    close = px[-1]
    r = {'e_tape': e}
    win = (sec > e_sec) & (sec < x_sec)
    for k in PS:
        lvl = e * (1 + k / 100); hit = np.where(win & (px >= lvl))[0]
        if len(hit): t = int(sec[hit[0]]); r[f'ps{k}_t'] = t; r[f'ps{k}_x'] = capped(sec, px, vol, t + 1, lvl, close)
        else: r[f'ps{k}_t'] = -1; r[f'ps{k}_x'] = np.nan
    t, ew, kk = ew_series(sec, px, vol, e_sec)
    for th in VS:
        hit = (ew >= th) & (kk >= 3) & (t < x_sec) if len(t) else np.array([], bool)
        if len(hit) and hit.any():
            i = int(np.argmax(hit)); tt = int(t[i])
            j = np.searchsorted(sec, tt); lvl = px[min(j, len(px) - 1)]
            r[f'vs{th}_t'] = tt + 1; r[f'vs{th}_x'] = capped(sec, px, vol, tt + 1, lvl, close)
        else: r[f'vs{th}_t'] = -1; r[f'vs{th}_x'] = np.nan
    return r

def day(args):
    d, rows = args
    f = f'{BARS}/{d}.parquet'
    if not os.path.exists(f): return []
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    con.execute(f"SET temp_directory='/tmp/claude-1000/s/224933045302/scratchpad/duckdb_tmp_{os.getpid()}'")
    B = con.execute(f"""SELECT ticker, bucket, vwap, volume FROM read_parquet('{f}') WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0
                        AND bucket >= 34200 AND bucket <= {CLOSE} ORDER BY ticker, bucket""", [list(rows.symbol.unique())]).df(); con.close()
    G = {t: g for t, g in B.groupby('ticker')}; out = []
    for r in rows.itertuples():
        g = G.get(r.symbol)
        if g is None: continue
        x = one(g.bucket.values, g.vwap.values.astype(float), g.volume.values.astype(float), int(r.entry_sec), int(r.exit_sec))
        if x: x['i'] = r.Index; out.append(x)
    return out

if __name__ == '__main__':
    t0 = time.time()
    F = pd.read_parquet('data/flushfader_gate_review/spikefader_reference_book.parquet'); F['d'] = F.trade_date.astype(str).str[:10]
    with Pool(3) as p: R = pd.DataFrame([x for xs in p.map(day, [(d, g) for d, g in F.groupby('d')]) for x in xs]).set_index('i')
    A = F.join(R, how='inner'); print(f'{len(A):,} of {len(F):,} trades on the tape, {time.time() - t0:.0f}s', file=sys.stderr)
    A['base'] = 100 * A.ret_exit
    A['era'] = np.where(pd.to_datetime(A.d).dt.year <= 2022, '2020–22', '2023–26')
    def pf(y): g, l = y[y > 0].sum(), -y[y < 0].sum(); return g / l if l > 0 else np.inf
    def cvar(y): s = np.sort(y); return s[:max(1, len(s) // 100)].mean()
    print('# SpikeFader with a stop\n'); print(__doc__.split('\n\n')[0].split('\n', 1)[1].replace('\n', ' ') + '\n')
    print(f'{len(A):,} trades. Short-signed %, one unit each (and the book\'s weights: PF w).\n')
    print('| exit | stopped | Σ % | PF (w) | PF 2020–22 / 2023–26 | mean | worst | CVaR 1 % | the stopped: mean % (their own exit) |\n|---|---|---|---|---|---|---|---|---|')
    rows = [('the book (no stop)', A.base.values, np.zeros(len(A), bool))]
    for tag in [f'vs{t}' for t in VS] + [f'ps{k}' for k in PS]:
        t = A[f'{tag}_t'].values; x = A[f'{tag}_x'].values
        fired = (t > 0) & np.isfinite(x)
        y = np.where(fired, 100 * (1 - x / A.e_tape.values), A.base.values)
        rows.append((tag, y, fired))
    for lab, y, fired in rows:
        w = A.weight.values; e1 = (A.era == '2020–22').values
        stp = f'{100 * y[fired].mean():.0f}'.replace('nan', '—') if fired.any() else '—'
        print(f'| {lab} | {fired.mean():.1%} | {y.sum():,.0f} | {pf(y):.2f} ({pf(y * w):.2f}) | {pf(y[e1]):.2f} / {pf(y[~e1]):.2f} | {y.mean():+.2f} | {y.min():.0f} % | '
              f'{cvar(y):.1f} % | ' + (f'{y[fired].mean():+.2f} ({A.base.values[fired].mean():+.2f})' if fired.any() else '—') + ' |')
    print('\n**The 10 worst book trades under each stop** (short-signed %)\n')
    W = A.nsmallest(10, 'base')
    print('| ticker | day | book | ' + ' | '.join([f'vs{t}' for t in VS] + [f'ps{k}' for k in PS]) + ' |\n|---|---|---|' + '---|' * (len(VS) + len(PS)))
    for i, r in W.iterrows():
        cells = []
        for tag in [f'vs{t}' for t in VS] + [f'ps{k}' for k in PS]:
            t, x = r[f'{tag}_t'], r[f'{tag}_x']
            cells.append(f'{100 * (1 - x / r.e_tape):+.0f}' if t > 0 and np.isfinite(x) else f'{r.base:+.0f}')
        print(f'| {r.symbol} | {r.d} | {r.base:+.0f} | ' + ' | '.join(cells) + ' |')
    A.to_parquet('data/equity/spikefader_stops.parquet')
