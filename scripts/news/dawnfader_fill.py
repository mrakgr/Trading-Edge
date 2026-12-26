#!/usr/bin/env python3
r"""§49bh — DAWNFADER's REAL FILLS in the premarket (2026-12-26, user: "run the premarket fill sim"). §49bf's one-position-per-ticker legs (entries 04:00–07:00),
on Massive's NBBO quotes (/v3/quotes, with the prevailing quote at each window's start) and the bulk trades' lit / TRF prints (the excluded conditions of
flushfader_print_cache.py). The fill core is `run()` of scripts/equity/flushfader_entry_sim.py, EXECUTED from that file (pr_fill_sim.py's pattern): the QUEUE
model, the latency per re-price, the live OMS's NBBO step.
  ENTRY (a short = the mirrored book: a sell joining the ask, stepping one tick below min(ours, the ask), never below bid + 1 tick — SSR-compliant), from the entry
        second t_in (the model's te), live --life s, rules: step 3 s (the OMS's ratchet), step 1 s, peg one tick inside (above the bid), join the ask (no chase),
        take (hit the bid; forbidden under SSR); the floor = the signal mid − 100 bp / − 500 bp.
  EXIT  the model's exit second: the stop's TRIGGER second (t_stop) when stopped, else the time exit (t_end: the 1st up-halt from 11:00, or 15:00) — a cover:
        joining the bid, the NBBO step up every 3 s, the rest TAKEN at the ask after 60 s (stops) / 300 s (time exits); `ask` = take the ask at once.
        `patient` = the 3 s ratchet for 840 s before anything is taken (the OMS's never-cross cover). The 20 % cover cap is modelled only in `capped`
        (§49bo: a stop's patient cover whose ceiling is the cap; the rest after the quote window on the 1 s tape under the cap) — the others chase a runaway.
Fees a share: maker +0.20c, taker −0.30c. Per leg: the entry fill (shares, price), the exit cash; y_real = the short's % on the filled shares, net of fees.
    cd research && python3 -u scripts/news/dawnfader_fill.py > logs/news_dawnfader_fill.log 2>&1; echo "exit $?" >> logs/news_dawnfader_fill.log"""
import argparse, datetime, json, math, os, time, types, zoneinfo
from concurrent.futures import ThreadPoolExecutor, as_completed
from multiprocessing import Pool
import numpy as np, pandas as pd, duckdb
from numba import njit
ap = argparse.ArgumentParser()
ap.add_argument('--book', default='data/news/ah_spikers/dawnfader_seq_book.parquet')
ap.add_argument('--cache', default='data/news/dawnfader_fill')
ap.add_argument('--trades', default='/mnt/d/trading-edge-bulk/trades')
ap.add_argument('--out', default='data/news/dawnfader_fill/sim.parquet')
ap.add_argument('--since', default='2024-01-01')
ap.add_argument('--life', type=float, default=300.0)
ap.add_argument('--win', type=float, default=900.0, help='each quote window: from 30 s before to this many s after')
ap.add_argument('--notional', type=float, default=5000.0)
ap.add_argument('--lat', type=float, default=0.216)
ap.add_argument('--workers', type=int, default=8)
ap.add_argument('--mem', default='3GB')
a = ap.parse_args()
NY = zoneinfo.ZoneInfo('America/New_York'); EXCL = "[2, 7, 10, 13, 20, 21, 22, 29, 32, 52, 53, 8, 15, 19]::UTINYINT[]"; T0 = time.time()
def log(*x): print(f'[{time.time() - T0:7.1f}s]', *x, flush=True)
def ns_at(d, sec):
    y, m, dd = map(int, d.split('-')); return int(datetime.datetime(y, m, dd, tzinfo=NY).timestamp() * 1e9) + int(sec * 1e9)
_src = open('scripts/equity/flushfader_entry_sim.py').read()
exec(_src[_src.index('JOIN, MID, RATCHET'):_src.index('    return got, cost, tfill, taken') + len('    return got, cost, tfill, taken')].replace('@njit(cache=True)', '@njit'), globals())
QUEUE = 1
_p = open('scripts/news/pr_fill_sim.py').read()
exec(_p[_p.index('@njit(cache=True)\ndef take('):_p.index('EXITS = [')].replace('@njit(cache=True)', '@njit'), globals())     # take, take_sell, peg_inside
exec(_p[_p.index('def exit_cover('):_p.index('def exit_fill(')], globals())                                                    # the cover (uses a.lat)

def exit_cover_cap(B, tx, n, tk, lvl, tend, ticker, day, chunk=300.0):
    """§49bo (2026-12-26): a STOP's cover under the OMS's cover cap (user 12-25: the buy limit ≤ stop × (1 + 0.2 · 2^((t − trigger) / 1200 s))): the 3 s never-cross
    ratchet in `chunk`-s pieces up to the quote window's end − 60 s, each piece's ceiling = the cap at its start (each restarts from the bid: a little slow);
    the shares left then fill on the 1 s tape from the bars UNDER the cap (all their volume, the research model's cfill rule), else at the time exit's 1 s
    VWAP. (cash PAID, maker shares, taker shares, nan)."""
    et, ets, eb, ebs, ea, eas, ep, es, elit, mb, mbs, ma, mas, mp, K = B
    cash = mk = tkn = 0.0; rem = n; t = tx; t_win = tx + a.win - 60.0
    while t < t_win and rem > 1e-9:
        cap = lvl * (1 + 0.2 * 2.0 ** ((t - tx) / 1200.0)); t2 = min(t + chunk, t_win)
        qj = np.flatnonzero((et == 0) & (ets <= t))
        if len(qj) == 0: break
        j = qj[-1]; i0 = int(np.searchsorted(ets, t, side='right'))
        got, cost, tf, tk2 = run(et, ets, eb, ebs, ea, eas, ep, es, elit, i0, t + a.lat, t2, cap, cap, 3.0, NBBO_STEP,
                                 False, False, 3.0, 10 ** 6, True, tk, rem, QUEUE, a.lat, eb[j], ebs[j], ea[j], eas[j])
        cash += cost; mk += got - tk2; tkn += tk2; rem -= got; t = t2
    if rem > 1e-9:
        T = duckdb.sql(f"SELECT bucket, vwap, volume FROM read_parquet('data/intraday_1s_slim/{day}.parquet') WHERE ticker = '{ticker}' AND volume > 0 AND vwap > 0 "
                       f"AND bucket >= {int(t)} AND bucket < 57600 ORDER BY bucket").df()
        s_, p_, v_ = T.bucket.to_numpy(), T.vwap.to_numpy(float), T.volume.to_numpy(float)
        ok_ = (s_ < tend) & (p_ <= lvl * (1 + 0.2 * np.power(2.0, (s_ - tx) / 1200.0)))
        cv = np.cumsum(np.where(ok_, v_, 0.0)); k_ = int(np.searchsorted(cv, rem))
        if k_ < len(cv):
            vv = np.where(ok_[:k_ + 1], v_[:k_ + 1], 0.0); vv[-1] -= cv[k_] - rem
            cash += (vv * p_[:k_ + 1]).sum(); mk += rem; rem = 0.0
        else:
            took = np.where(ok_, v_, 0.0); cash += (took * p_).sum(); mk += took.sum(); rem -= took.sum()
            a_ = int(np.searchsorted(s_, tend)); px_end = p_[a_] if a_ < len(p_) else (p_[-1] if len(p_) else lvl)
            cash += rem * px_end; mk += rem; rem = 0.0
    return cash, mk, tkn, math.nan

def windows():
    C = pd.read_parquet(a.book); C = C[C.day1 >= a.since].reset_index(drop=True)
    C['leg_id'] = C.ticker + '_' + C.day1 + '_' + C.t_in.astype(int).astype(str)
    C['t_x'] = np.where(C.t_stop >= 0, C.t_stop, C.t_end).astype(float); C['x_kind'] = np.where(C.t_stop >= 0, 'stop', 'time')
    W = pd.concat([pd.DataFrame(dict(wid=C.leg_id + '_in', ticker=C.ticker, day=C.day1, t=C.t_in.astype(float))),
                   pd.DataFrame(dict(wid=C.leg_id + '_x', ticker=C.ticker, day=C.day1, t=C.t_x))], ignore_index=True)
    return C, W

def fetch_quotes(r, key):
    path = os.path.join(a.cache, 'quotes', f'{r.wid}.parquet')
    if os.path.exists(path): return 0
    def get(url):
        for attempt in range(6):
            try: return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={'Authorization': f'Bearer {key}'}), timeout=120))
            except Exception as e:
                if attempt == 5: raise RuntimeError(f'{r.wid}: {type(e).__name__}')
                time.sleep(2 * (attempt + 1))
    rows = []; url = (f'https://api.massive.com/v3/quotes/{r.ticker}?timestamp.gte={ns_at(r.day, r.t - 30)}&timestamp.lt={ns_at(r.day, r.t + a.win)}'
                      f'&limit=50000&sort=timestamp&order=asc')
    while url:
        dd = get(url); rows += [(q.get('sip_timestamp'), q.get('bid_price'), q.get('bid_size'), q.get('ask_price'), q.get('ask_size')) for q in dd.get('results', [])]
        url = dd.get('next_url')
    dd = get(f'https://api.massive.com/v3/quotes/{r.ticker}?timestamp.lt={ns_at(r.day, r.t - 30)}&timestamp.gte={ns_at(r.day, max(r.t - 30 - 6 * 3600, 0))}'
             f'&limit=1&sort=timestamp&order=desc')
    rows = [(q.get('sip_timestamp'), q.get('bid_price'), q.get('bid_size'), q.get('ask_price'), q.get('ask_size')) for q in dd.get('results', [])] + rows
    Q = pd.DataFrame(rows, columns=['ts', 'bid', 'bid_size', 'ask', 'ask_size']); Q.to_parquet(path + '.tmp', index=False); os.replace(path + '.tmp', path)
    return len(Q)

def fetch_prints(d, g):
    path = os.path.join(a.cache, 'prints', f'{d}.parquet')
    if os.path.exists(path): return
    f = os.path.join(a.trades, d + '.parquet')
    if not os.path.exists(f): f = f'data/bulk/trades/{d}.parquet'
    Wd = pd.DataFrame(dict(key=g.wid.values, ticker=g.ticker.values, lo=[ns_at(d, t - 30) for t in g.t], hi=[ns_at(d, t + a.win) for t in g.t]))
    con = duckdb.connect(); con.execute(f"SET memory_limit='{a.mem}'"); con.execute('SET threads=4'); con.register('w', Wd)
    lst = ', '.join(f"'{s}'" for s in Wd.ticker.unique())
    con.execute(f"""COPY (SELECT w.key, t.sip_timestamp AS ts, t.price, t.size::DOUBLE AS size, t.exchange <> 4 AS lit FROM read_parquet('{f}') t
        JOIN w ON t.ticker = w.ticker AND t.sip_timestamp >= w.lo AND t.sip_timestamp < w.hi
        WHERE t.ticker IN ({lst}) AND t.size > 0 AND NOT list_has_any(t.conditions, {EXCL}) ORDER BY w.key, t.sip_timestamp) TO '{path}.tmp' (FORMAT parquet)""")
    con.close(); os.replace(path + '.tmp', path)

def book(P, d, wid):
    """the merged event stream of a window (quotes et = 0, prints et = 1) and its mirror"""
    qp = os.path.join(a.cache, 'quotes', f'{wid}.parquet')
    Q = pd.read_parquet(qp).dropna() if os.path.exists(qp) else pd.DataFrame()
    Q = Q[(Q.bid > 0) & (Q.ask > 0) & (Q.ask >= Q.bid)] if len(Q) else Q
    if len(Q) == 0: return None
    if Q.bid_size.median() < 50: Q = Q.assign(bid_size=Q.bid_size * 100, ask_size=Q.ask_size * 100)
    F = P[P.key == wid]; midnight = ns_at(d, 0)
    fs = (F.ts.values - midnight) / 1e9; qs = (Q.ts.values - midnight) / 1e9
    et = np.concatenate([np.zeros(len(qs), np.int8), np.ones(len(fs), np.int8)]); ets = np.concatenate([qs, fs]); o = np.lexsort((et, ets)); et, ets = et[o], ets[o]
    z = np.zeros(len(fs))
    eb = np.concatenate([Q.bid.values, z])[o]; ebs = np.concatenate([Q.bid_size.values.astype(float), z])[o]
    ea = np.concatenate([Q.ask.values, z])[o]; eas = np.concatenate([Q.ask_size.values.astype(float), z])[o]
    ep = np.concatenate([np.zeros(len(qs)), F.price.values])[o]; es = np.concatenate([np.zeros(len(qs)), F['size'].values.astype(float)])[o]
    elit = np.concatenate([np.zeros(len(qs), np.bool_), F.lit.values.astype(np.bool_)])[o]
    K = float(math.ceil(10.0 * max(float(Q.ask.max()), float(F.price.max()) if len(F) else 0.0, 1.0)))
    isq = et == 0; mb = np.where(isq, K - ea, 0.0); ma = np.where(isq, K - eb, 0.0); mp = np.where(isq, 0.0, K - ep)
    return (et, ets, eb, ebs, ea, eas, ep, es, elit, mb, eas, ma, ebs, mp, K)

ENTRY = [('step 3s', NBBO_STEP, 3.0), ('step 1s', NBBO_STEP, 1.0), ('peg inside', 'peg', 0.0), ('join ask', JOIN, 0.0), ('take bid', 'take', 0.0)]
FLOORS = {'100bp': 0.01, '500bp': 0.05}
def sim_day(job):
    d, g = job
    pp = os.path.join(a.cache, 'prints', f'{d}.parquet'); P = pd.read_parquet(pp) if os.path.exists(pp) else pd.DataFrame(columns=['key', 'ts', 'price', 'size', 'lit'])
    out = []
    for r in g.itertuples():
        rec = dict(leg_id=r.leg_id); Bi = book(P, d, r.leg_id + '_in'); Bx = book(P, d, r.leg_id + '_x')
        if Bi is None: out.append(dict(rec, err='no entry quotes')); continue
        et, ets, eb, ebs, ea, eas, ep, es, elit, mb, mbs, ma, mas, mp, K = Bi
        s0 = float(r.t_in); qi = np.flatnonzero((et == 0) & (ets <= s0))
        if len(qi) == 0: out.append(dict(rec, err='no quote at the signal')); continue
        j = qi[-1]; bid0, bsz0, ask0, asz0 = eb[j], ebs[j], ea[j], eas[j]; s = (bid0 + ask0) / 2; tk = 0.01 if s >= 1 else 0.0001
        rec.update(bid0=bid0, ask0=ask0, spread_bp=(ask0 - bid0) / s * 1e4, s=s, quote_age=s0 - ets[j])
        n = float(max(1, math.floor(a.notional / s))); i0 = int(np.searchsorted(ets, s0, side='right'))
        s_e = K - s; e_bid0, e_bsz0, e_ask0, e_asz0 = K - ask0, asz0, K - bid0, bsz0; c0 = math.ceil(s_e / tk - 1e-6) * tk
        for fn, fl in FLOORS.items():
            c1 = max(c0, math.ceil((s_e + s * fl) / tk - 1e-6) * tk)
            for name, mode, st in ENTRY:
                if mode == 'take':
                    got, cost, tf = take(et, ets, ma, mas, i0, s0 + a.lat, s0 + a.life, c1, n); tkn = got
                elif mode == 'peg':
                    got, cost, tf = peg_inside(et, ets, mb, mbs, ma, mas, mp, es, elit, i0, s0 + a.lat, s0 + a.life, c1, tk, n, a.lat, e_bid0, e_bsz0, e_ask0, e_asz0); tkn = 0.0
                elif mode == JOIN:
                    if fn != '100bp': continue
                    got, cost, tf, tkn = run(et, ets, mb, mbs, ma, mas, mp, es, elit, i0, s0 + a.lat, s0 + a.life, e_bid0, e_bid0, -1.0, JOIN,
                                             False, False, 0.0, 10 ** 6, True, tk, n, QUEUE, a.lat, e_bid0, e_bsz0, e_ask0, e_asz0)
                else:
                    got, cost, tf, tkn = run(et, ets, mb, mbs, ma, mas, mp, es, elit, i0, s0 + a.lat, s0 + a.life, c0, c1, st, mode,
                                             False, False, st, 10 ** 6, True, tk, n, QUEUE, a.lat, e_bid0, e_bsz0, e_ask0, e_asz0)
                k = f'{name}|{fn}'; rec['q_' + k] = got / n; rec['px_' + k] = K - cost / got if got else math.nan; rec['tk_' + k] = tkn / got if got else math.nan
                rec['t_' + k] = tf - s0 if got else math.nan
                if got > 0 and Bx is not None:
                    fb = 60.0 if r.x_kind == 'stop' else 300.0
                    # 'patient' (user 12-26: "the actual ratchet orders we're using in the OMS don't cross the spread except by accident"): the 3 s ratchet for
                    # up to the quote window's end − 60 s before anything is taken (≈ the OMS's never-cross cover)
                    for xn, st_x, f2 in (('ratchet', 3.0, fb), ('ask', 0.0, 0.0), ('patient', 3.0, a.win - 60.0), ('capped', 3.0, a.win - 60.0)):
                        if xn == 'capped' and r.x_kind == 'stop':
                            cash, xm, xt, _ = exit_cover_cap(Bx, float(r.t_x), got, tk, float(r.stop), float(r.t_end), r.ticker, r.day1)
                        else:
                            cash, xm, xt, _ = exit_cover(Bx, float(r.t_x), st_x, f2, got, tk)
                        px_in = K - cost / got
                        fee = (got - tkn) * 0.002 - tkn * 0.003 + xm * 0.002 - xt * 0.003      # $: maker rebates − taker fees
                        rec[f'y_{k}|{xn}'] = 100 * ((px_in * got - cash) + fee) / (px_in * got)
                        rec[f'xpx_{k}|{xn}'] = cash / got; rec[f'xtk_{k}|{xn}'] = xt / got
        out.append(rec)
    return pd.DataFrame(out)

def main():
    global urllib
    import urllib.request
    C, W = windows(); os.makedirs(os.path.join(a.cache, 'quotes'), exist_ok=True); os.makedirs(os.path.join(a.cache, 'prints'), exist_ok=True)
    log(f'{len(C):,} legs since {a.since} on {C.day1.nunique()} days; {len(W):,} quote windows')
    key = json.load(open(os.path.expanduser('~/.config/massive/credentials')))['massive_api_key']
    with ThreadPoolExecutor(a.workers) as ex:
        fs = [ex.submit(fetch_quotes, r, key) for r in W.itertuples()]
        for i, f in enumerate(as_completed(fs)):
            f.result()
            if (i + 1) % 500 == 0: log(f'  quotes {i + 1:,}/{len(fs):,}')
    log('quotes done')
    for i, (d, g) in enumerate(W.groupby('day')):
        fetch_prints(d, g)
        if (i + 1) % 50 == 0: log(f'  prints {i + 1}/{W.day.nunique()} days')
    log('prints done')
    with Pool(a.workers) as p: R = pd.concat(p.map(sim_day, list(C.groupby('day1'))), ignore_index=True)
    R = C.merge(R, on='leg_id', how='left'); R.to_parquet(a.out, index=False)
    log(f'simulated -> {a.out}: {len(R):,} legs, errors {R.err.value_counts().to_dict() if "err" in R else {}}')

if __name__ == '__main__':
    main()
