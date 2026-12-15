#!/usr/bin/env python3
r"""News — REAL FILLS for the release longs (user 2026-11-29): taking the ask vs the Oms's NBBO-step ratchet at 1 / 3 / 5 s.

Events: the LLM-labelled releases of names with prior-20-day ADV \$20-100M (pr_llm_tape.py --adv-min 20e6 --adv-max
100e6 → llm_tape_events_20_100.parquet), types --types (default: contracts, acquisitions, partnerships), the tape not dark
(overnight releases out: their entry is the 04:00 open, another problem).

Data (cached, resumable):
  quotes  <cache>/quotes/<id>.parquet   Massive /v3/quotes NBBO, release − 30 s → release + --post s (41 min: the exits)
  prints  <cache>/prints/<day>.parquet  the bulk trades tape (key = id, ts, price, size, lit = not TRF),
          the excluded conditions of flushfader_print_cache.py
The fill core is `run()` of scripts/equity/flushfader_entry_sim.py, EXECUTED from that file (one copy of the logic):
the QUEUE model (we join behind the displayed size; a lit print at our price eats the queue first, a print through us
fills), latency --lat per re-price, the NBBO step = the live Oms rule (each step one tick above max(our price, the
bid), never above ask − 1 tick, never above the ceiling; the clock restarts on a fill), `nbbo-take1` = the same but a
ONE-TICK spread is taken.

The signal lands at release + D s (D = --delays: ~1 s a headline keyword rule, ~3 s the LLM). s = the NBBO mid then; the
order starts at the bid (c0 = s rounded up), steps every T s, ceiling s + X bp, and is cancelled at signal + --life s.
TAKE = a marketable limit at the ask up to s + X bp (extended hours takes no market orders), walking later quotes.
Exit at release + 30 min: (a) the bid then (a taker sell), (b) the \$5k VWAP f_1800 of the study, (c) MAKER exits (user
2026-11-29): a sell joining the ask, the live NBBO step every T s (one tick below min(our price, the ask), never below
bid + 1 tick), the rest TAKEN at the bid after a fallback F s — the same `run()` on the MIRRORED book (price' = K − price,
K > every price: a sell is a buy there; run() skips prices ≤ 0, so a plain negation would not do). Fees: maker +0.20c,
taker −0.30c a share (the FlushFader sim's venue fees).

    cd research && python3 -u scripts/news/pr_fill_sim.py > logs/news_pr_fill_sim.log 2>&1; echo "exit $?" >> logs/news_pr_fill_sim.log

SHORTS (--side short, 2026-11-29; the user has a live IBKR account): the short candidates of pr_borrow_join.py that IBKR
could lend before the release (data/news/borrow/short_events.parquet: borrowable, the tape not dark, a print within 2
min). The ENTRY is the same rules on the MIRRORED book (a sell joining the ask, the NBBO step one tick below min(ours,
the ask), never below bid + 1 tick — SSR-compliant; floor s − X bp; `take` = hit the bid ≥ s − X bp, which Rule 201
forbids once the stock is 10% below the prior close); the EXIT a cover: a buy joining the bid, stepping up, the rest
taken at the ask after F s (`bid` = take the ask at +30 min).
    cd research && python3 -u scripts/news/pr_fill_sim.py --side short --types all --cache data/news/pr_fill_short \
        --out data/news/pr_fill_short/sim.parquet --delays 3 > logs/news_pr_fill_sim_short.log 2>&1
"""
import argparse, datetime, json, math, os, re, time, urllib.request, zoneinfo
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np, pandas as pd, duckdb
from numba import njit

ap = argparse.ArgumentParser()
ap.add_argument('--events', default='data/news/pr_study/llm_tape_events_20_100.parquet')
ap.add_argument('--types', default='contract_or_purchase_order,the_company_acquires_a_business_or_asset,partnership_or_collaboration')
ap.add_argument('--cache', default='data/news/pr_fill_v2')
ap.add_argument('--post', type=float, default=2460.0, help='data to release + this many s (exit at +1800, fallback up to +300, then taking)')
ap.add_argument('--trades', default='/mnt/d/trading-edge-bulk/trades')
ap.add_argument('--out', default='data/news/pr_fill_v2/sim.parquet')
ap.add_argument('--delays', default='1,3')
ap.add_argument('--life', type=float, default=60.0, help='an unfilled order is cancelled this many s after the signal')
ap.add_argument('--notional', type=float, default=5000.0)
ap.add_argument('--lat', type=float, default=0.216)
ap.add_argument('--workers', type=int, default=8)
ap.add_argument('--mem', default='4GB')
ap.add_argument('--side', choices=['long', 'short'], default='long')
ap.add_argument('--sess', default='', help='long side: keep only these sessions (e.g. post)')
ap.add_argument('--adv-max', type=float, default=0, help='long side: prior-20-day ADV below this')
ap.add_argument('--short-events', default='data/news/borrow/short_events.parquet')
ap.add_argument('--ceils', default='50bp,100bp,200bp,500bp', help='the step / take ceilings above s, e.g. 500bp,100000bp (100000bp = none: a stop cover, §36h)')
a = ap.parse_args()
NY = zoneinfo.ZoneInfo('America/New_York')
EXCL = "[2, 7, 10, 13, 20, 21, 22, 29, 32, 52, 53, 8, 15, 19]::UTINYINT[]"
T0 = time.time()
def log(*x): print(f'[{time.time() - T0:7.1f}s]', *x, flush=True)
def ns_at(d, sec):
    y, m, dd = map(int, d.split('-')); return int(datetime.datetime(y, m, dd, tzinfo=NY).timestamp() * 1e9) + int(sec * 1e9)

# ---- the fill core, from the FlushFader entry sim (not a copy: the source is executed) ----
_src = open('scripts/equity/flushfader_entry_sim.py').read()
_core = _src[_src.index('JOIN, MID, RATCHET'):_src.index('    return got, cost, tfill, taken') + len('    return got, cost, tfill, taken')]
exec(_core.replace('@njit(cache=True)', '@njit'), globals())      # numba cannot disk-cache a function from a string
QUEUE = 1


def events():
    if a.side == 'short':
        ev = pd.read_parquet(a.short_events)
        ev = ev[ev.borrowable & (ev.sess != 'overnight') & (ev.w_0 <= 120)].copy()
        if a.types != 'all': ev = ev[ev.sig.isin(a.types.split(','))]
        ev['event'] = ev.sig
    else:
        ev = pd.read_parquet(a.events)
        ev = ev[(ev.event.isin(a.types.split(',')) | (a.types == 'all')) & (ev.sess != 'overnight')].copy()
        if a.sess: ev = ev[ev.sess.isin(a.sess.split(','))]
        if a.adv_max: ev = ev[ev.adv20_prior < a.adv_max]
    ev['id'] = ev.id.astype(str)
    return ev.reset_index(drop=True)


def fetch_quotes(r, key):
    path = os.path.join(a.cache, 'quotes', f'{r.id}.parquet')
    if os.path.exists(path): return 0
    url = (f'https://api.massive.com/v3/quotes/{r.ticker}?timestamp.gte={ns_at(r.day, r.t0 - 30)}'
           f'&timestamp.lt={ns_at(r.day, r.t0 + a.post)}&limit=50000&sort=timestamp&order=asc')
    rows = []
    while url:
        for attempt in range(5):
            try:
                dd = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={'Authorization': f'Bearer {key}'}), timeout=120)); break
            except Exception as e:
                if attempt == 4: raise RuntimeError(f'{r.ticker} {r.day}: {type(e).__name__}')
                time.sleep(2 * (attempt + 1))
        rows += [(q.get('sip_timestamp'), q.get('bid_price'), q.get('bid_size'), q.get('ask_price'), q.get('ask_size'))
                 for q in dd.get('results', [])]
        url = dd.get('next_url')
    # the PREVAILING quote at the window start (2026-11-29: a premarket NBBO can sit unchanged for minutes — without it
    # half the releases had no quote at the signal)
    url = (f'https://api.massive.com/v3/quotes/{r.ticker}?timestamp.lt={ns_at(r.day, r.t0 - 30)}'
           f'&timestamp.gte={ns_at(r.day, max(r.t0 - 30 - 6 * 3600, 0))}&limit=1&sort=timestamp&order=desc')
    for attempt in range(5):
        try:
            dd = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={'Authorization': f'Bearer {key}'}), timeout=120)); break
        except Exception as e:
            if attempt == 4: raise RuntimeError(f'{r.ticker} {r.day} prevailing: {type(e).__name__}')
            time.sleep(2 * (attempt + 1))
    rows = [(q.get('sip_timestamp'), q.get('bid_price'), q.get('bid_size'), q.get('ask_price'), q.get('ask_size'))
            for q in dd.get('results', [])] + rows
    Q = pd.DataFrame(rows, columns=['ts', 'bid', 'bid_size', 'ask', 'ask_size'])
    Q.to_parquet(path + '.tmp', index=False); os.replace(path + '.tmp', path)
    return len(Q)


def fetch_prints(d, g):
    path = os.path.join(a.cache, 'prints', f'{d}.parquet')
    if os.path.exists(path): return
    W = pd.DataFrame(dict(key=g.id.values, ticker=g.ticker.values,
                          lo=[ns_at(d, t - 30) for t in g.t0], hi=[ns_at(d, t + a.post) for t in g.t0]))
    con = duckdb.connect(); con.execute(f"SET memory_limit='{a.mem}'"); con.execute('SET threads=4')
    con.register('w', W)
    lst = ', '.join(f"'{s}'" for s in W.ticker.unique())
    con.execute(f"""COPY (
        SELECT w.key, t.sip_timestamp AS ts, t.price, t.size::DOUBLE AS size, t.exchange <> 4 AS lit
        FROM read_parquet('{os.path.join(a.trades, d + ".parquet")}') t
        JOIN w ON t.ticker = w.ticker AND t.sip_timestamp >= w.lo AND t.sip_timestamp < w.hi
        WHERE t.ticker IN ({lst}) AND t.size > 0 AND NOT list_has_any(t.conditions, {EXCL})
        ORDER BY w.key, t.sip_timestamp) TO '{path}.tmp' (FORMAT parquet)""")
    con.close(); os.replace(path + '.tmp', path)


@njit(cache=True)
def take(et, ets, ea, eas, i0, t_from, end, c1, n):
    """A marketable limit at the ask (≤ c1) from t_from: each quote's displayed ask size is taken once, until n."""
    got = 0.0; cost = 0.0; tf = -1.0; last_a = -1.0; last_as = 0.0
    for i in range(i0, len(et)):
        if ets[i] > end or got >= n: break
        if et[i] != 0 or ea[i] <= 0: continue
        if ets[i] < t_from:
            continue
        if ea[i] > c1 + 1e-9: continue
        sz = eas[i] if abs(ea[i] - last_a) > 1e-9 or eas[i] != last_as else 0.0
        last_a = ea[i]; last_as = eas[i]
        g = min(n - got, sz)
        if g > 0: got += g; cost += g * ea[i]; tf = ets[i]
    return got, cost, tf


@njit(cache=True)
def take_sell(et, ets, eb, ebs, i0, t_from, end, n):
    """A marketable sell at the bid from t_from: each quote's displayed bid size is hit once, until n."""
    got = 0.0; cash = 0.0; last_b = -1.0; last_bs = 0.0
    for i in range(i0, len(et)):
        if ets[i] > end or got >= n: break
        if et[i] != 0 or eb[i] <= 0 or ets[i] < t_from: continue
        sz = ebs[i] if abs(eb[i] - last_b) > 1e-9 or ebs[i] != last_bs else 0.0
        last_b = eb[i]; last_bs = ebs[i]
        g = min(n - got, sz)
        if g > 0: got += g; cash += g * eb[i]
    return got, cash


@njit(cache=True)
def peg_inside(et, ets, eb, ebs, ea, eas, ep, es, elit, i0, live_from, end, c1, tick, n, lat, bid0, bsz0, ask0, asz0):
    """PEG one tick inside OUR side of the book (user 2026-11-29, under SSR: "selling a tick above the bid"): in the entry
    book (a short's = the mirror) the order sits at min(c1, ask − 1 tick), never below the bid — inside the spread when it is
    wider than a tick (no queue ahead), ON the bid (a short: the ask) when it is one tick (the displayed size ahead).
    Re-priced on every quote after `lat`. Fills: a lit print at our price eats the queue first; a print through us fills;
    the opposite side moving onto our price fills us (we are the resting order). (shares, cost, last fill time)."""
    got = 0.0; cost = 0.0; tf = -1.0
    def target(b, a):
        p = a - tick
        if p < b: p = b
        if p > c1: p = c1
        return p
    px = target(bid0, ask0); qa = bsz0 if abs(px - bid0) < 1e-9 else 0.0
    pend_t = -1.0; pend_px = 0.0; lb = bid0; lbs = bsz0
    for i in range(i0, len(et)):
        ts = ets[i]
        if ts > end or got >= n: break
        if pend_t >= 0 and ts >= pend_t:
            px = pend_px; pend_t = -1.0; qa = lbs if abs(px - lb) < 1e-9 else 0.0
        if et[i] == 0:
            b = eb[i]; a = ea[i]
            if b <= 0 or a <= 0: continue
            lb = b; lbs = ebs[i]
            if ts >= live_from and a <= px + 1e-9 and eas[i] > 0:          # the other side came onto our resting price
                g = min(n - got, eas[i]); got += g; cost += g * px; tf = ts
                if got >= n: break
            nx = target(b, a)
            if abs(nx - px) > 1e-9:
                if pend_t < 0: pend_t = ts + lat
                pend_px = nx
        else:
            if ts < live_from: continue
            p = ep[i]; q = es[i]; lit = elit[i]
            through = (lit and p < px - 1e-9) or p <= px - tick + 1e-9
            f = 0.0
            if through: f = q
            elif lit and abs(p - px) < 1e-9:
                eat = min(qa, q); qa -= eat; f = q - eat
            if f > 0:
                g = min(f, n - got); got += g; cost += g * px; tf = ts
    return got, cost, tf


EXITS = [('bid', 0.0, 0.0), ('step3 fb60', 3.0, 60.0), ('step3 fb300', 3.0, 300.0), ('step10 fb300', 10.0, 300.0),
         ('step30 fb300', 30.0, 300.0)]
# PATIENT covers (2026-11-29): the maker works 15 / 30 / 40 min before the take (needs --post ≥ 1800 + fb + 120)
EXITS_LONG_WAIT = [('step10 fb900', 10.0, 900.0), ('step30 fb1800', 30.0, 1800.0), ('step60 fb2400', 60.0, 2400.0)]


def exit_cover(B, tx, step, fb, n, tk):
    """BUY back n shares from tx (a short's cover): join the bid, the NBBO step up, the rest taken at the ask after fb s.
    (cash PAID, maker shares, taker shares, nan)."""
    et, ets, eb, ebs, ea, eas, ep, es, elit, mb, mbs, ma, mas, mp, K = B
    qj = np.flatnonzero((et == 0) & (ets <= tx))
    if len(qj) == 0: return math.nan, 0.0, 0.0, math.nan
    j = qj[-1]; i0 = int(np.searchsorted(ets, tx, side='right'))
    cash = 0.0; mk = 0.0; tkn = 0.0; rem = n; t_from = tx
    if step > 0:
        got, cost, tf, tk2 = run(et, ets, eb, ebs, ea, eas, ep, es, elit, i0, tx + a.lat, tx + fb, 1e9, 1e9, step, NBBO_STEP,
                                 False, False, step, 10 ** 6, True, tk, n, QUEUE, a.lat, eb[j], ebs[j], ea[j], eas[j])
        cash += cost; mk += got - tk2; tkn += tk2; rem -= got; t_from = tx + fb
    if rem > 1e-9:
        i1 = int(np.searchsorted(ets, t_from, side='right'))
        g, c, _ = take(et, ets, ea, eas, i1, t_from + a.lat, t_from + 120, 1e9, rem)
        cash += c; tkn += g; rem -= g
    if rem > 1e-9:                                        # no ask size in 2 min: marked at the last ask
        jj = np.flatnonzero((et == 0) & (ets <= t_from + 120))[-1]
        cash += rem * ea[jj]; tkn += rem
    return cash, mk, tkn, math.nan


def exit_fill(B, tx, step, fb, n, tk):
    """Sell n shares from tx. (cash, maker shares, taker shares, seconds to done)."""
    et, ets, eb, ebs, ea, eas, ep, es, elit, mb, mbs, ma, mas, mp, K = B
    qj = np.flatnonzero((et == 0) & (ets <= tx))
    if len(qj) == 0: return math.nan, 0.0, 0.0, math.nan
    j = qj[-1]; i0 = int(np.searchsorted(ets, tx, side='right'))
    cash = 0.0; mk = 0.0; tkn = 0.0; rem = n; t_from = tx
    if step > 0:
        got, cost, tf, tk2 = run(et, ets, mb, mbs, ma, mas, mp, es, elit, i0, tx + a.lat, tx + fb, 1e9, 1e9, step, NBBO_STEP,
                                 False, False, step, 10 ** 6, True, tk, n, QUEUE, a.lat, mb[j], mbs[j], ma[j], mas[j])
        cash += got * K - cost; mk += got - tk2; tkn += tk2; rem -= got; t_from = tx + fb
    if rem > 1e-9:
        i1 = int(np.searchsorted(ets, t_from, side='right'))
        g, c = take_sell(et, ets, eb, ebs, i1, t_from + a.lat, t_from + 120, rem)
        cash += c; tkn += g; rem -= g
    if rem > 1e-9:                                        # no bid size in 2 min: marked at the last bid
        jj = np.flatnonzero((et == 0) & (ets <= t_from + 120))[-1]
        cash += rem * eb[jj]; tkn += rem
    return cash, mk, tkn, math.nan


RULES = [('take', 'take', 0.0, None)]
for st in (1.0, 3.0, 5.0):
    for mode, mn in ((NBBO_STEP, 'step'), (NBBO_TAKE1, 'take1')):
        RULES.append((f'{mn} {st:g}s', mode, st, None))
# NO-CHASE entries (user 2026-11-29, "we don't want to pay the spread"; the short step chased a falling price 154 bp below
# the signal mid): JOIN our side of the touch and follow it only as far as a fixed limit — `join touch` never past the
# signal's own touch (a short: never below the signal's ASK), `join mid` never past the signal mid; live 60 or 300 s
for life in (60.0, 300.0):
    RULES += [(f'join touch {life:g}s', 'join_touch', 0.0, life), (f'join mid {life:g}s', 'join_mid', 0.0, life)]
    RULES += [(f'peg inside {life:g}s', 'peg_inside', 0.0, life)]      # one tick inside our side (a short: bid + 1 tick)
CEIL = {c: float(c[:-2]) / 1e4 for c in a.ceils.split(',')}      # '500bp' -> 0.05


def sim_day(job):
    d, g = job
    P = pd.read_parquet(os.path.join(a.cache, 'prints', f'{d}.parquet'))
    midnight = ns_at(d, 0); out = []
    for r in g.itertuples():
        base = dict(id=r.id, ticker=r.ticker, day=d, t0=r.t0, sess=r.sess, event=r.event, f_5=r.f_5, f_1800=r.f_1800,
                    w_5=r.w_5, agreement_status=getattr(r, 'agreement_status', None),
                    counterparty_big=getattr(r, 'counterparty_is_large_well_known_company', None), side=a.side,
                    borrow_fee=getattr(r, 'fee', math.nan), borrow_avail=getattr(r, 'avail', math.nan))
        qp = os.path.join(a.cache, 'quotes', f'{r.id}.parquet')
        Q = pd.read_parquet(qp).dropna() if os.path.exists(qp) else pd.DataFrame()
        Q = Q[(Q.bid > 0) & (Q.ask > 0) & (Q.ask >= Q.bid)] if len(Q) else Q
        if len(Q) == 0: out.append(dict(base, err='no quotes')); continue
        if Q.bid_size.median() < 50: Q = Q.assign(bid_size=Q.bid_size * 100, ask_size=Q.ask_size * 100)
        F = P[P.key == r.id]
        fs = (F.ts.values - midnight) / 1e9; qs = (Q.ts.values - midnight) / 1e9
        et = np.concatenate([np.zeros(len(qs), np.int8), np.ones(len(fs), np.int8)]); ets = np.concatenate([qs, fs]); o = np.lexsort((et, ets))
        et, ets = et[o], ets[o]; z = np.zeros(len(fs))
        eb = np.concatenate([Q.bid.values, z])[o]; ebs = np.concatenate([Q.bid_size.values.astype(float), z])[o]
        ea = np.concatenate([Q.ask.values, z])[o]; eas = np.concatenate([Q.ask_size.values.astype(float), z])[o]
        ep = np.concatenate([np.zeros(len(qs)), F.price.values])[o]; es = np.concatenate([np.zeros(len(qs)), F['size'].values.astype(float)])[o]
        elit = np.concatenate([np.zeros(len(qs), np.bool_), F.lit.values.astype(np.bool_)])[o]
        K = float(math.ceil(10.0 * max(float(Q.ask.max()), float(F.price.max()) if len(F) else 0.0, 1.0)))   # whole dollars: on every tick grid
        isq = et == 0
        mb = np.where(isq, K - ea, 0.0); ma = np.where(isq, K - eb, 0.0); mp = np.where(isq, 0.0, K - ep)
        B = (et, ets, eb, ebs, ea, eas, ep, es, elit, mb, eas, ma, ebs, mp, K)
        # the exit: the bid at release + 1800 s
        qx = np.flatnonzero((et == 0) & (ets <= r.t0 + 1800))
        bid_x = eb[qx[-1]] if len(qx) else math.nan
        ask_x = ea[qx[-1]] if len(qx) else math.nan
        for D in map(float, a.delays.split(',')):
            s0 = r.t0 + D
            qi = np.flatnonzero((et == 0) & (ets <= s0))
            if len(qi) == 0: out.append(dict(base, delay=D, err='no quote at the signal')); continue
            j = qi[-1]; bid0, bsz0, ask0, asz0 = eb[j], ebs[j], ea[j], eas[j]
            s = (bid0 + ask0) / 2
            tk = 0.01 if s >= 1 else 0.0001
            # the ENTRY book: the real one (a buy) or the mirror (a sell is a buy at K − price; bid ↔ ask, sizes swapped)
            if a.side == 'short':
                Eb, Ebs, Ea, Eas, Ep = mb, eas, ma, ebs, mp
                s_e = K - s; e_bid0, e_bsz0, e_ask0, e_asz0 = K - ask0, asz0, K - bid0, bsz0
            else:
                Eb, Ebs, Ea, Eas, Ep = eb, ebs, ea, eas, ep
                s_e = s; e_bid0, e_bsz0, e_ask0, e_asz0 = bid0, bsz0, ask0, asz0
            c0 = math.ceil(s_e / tk - 1e-6) * tk
            n = float(max(1, math.floor(a.notional / s)))
            i0 = int(np.searchsorted(ets, s0, side='right'))
            rec = dict(base, delay=D, bid0=bid0, ask0=ask0, spread_bp=(ask0 - bid0) / s * 1e4, s=s, n=n, bid_x=bid_x, ask_x=ask_x,
                       spread_x_bp=(ask_x - bid_x) / ((ask_x + bid_x) / 2) * 1e4 if bid_x == bid_x else math.nan)
            end = s0 + a.life
            exits = EXITS + ([x for x in EXITS_LONG_WAIT if 1800 + x[2] + 120 <= a.post] if a.side == 'short' else [])
            for cn, cb in CEIL.items():
                c1 = max(c0, math.ceil((s_e + s * cb) / tk - 1e-6) * tk)
                for name, mode, st, life in RULES:
                    if mode == 'peg_inside':
                        if cn != '500bp': continue                       # the floor: the signal mid − 5% (a short)
                        got, cost, tf = peg_inside(et, ets, Eb, Ebs, Ea, Eas, Ep, es, elit, i0, s0 + a.lat, s0 + life, c1, tk, n,
                                                   a.lat, e_bid0, e_bsz0, e_ask0, e_asz0)
                        tkn = 0.0
                    elif mode in ('join_touch', 'join_mid'):
                        if cn != '50bp': continue                       # no ceiling: one copy is enough
                        cj = e_bid0 if mode == 'join_touch' else c0
                        got, cost, tf, tkn = run(et, ets, Eb, Ebs, Ea, Eas, Ep, es, elit, i0, s0 + a.lat, s0 + life, cj, cj, -1.0, JOIN,
                                                 False, False, 0.0, 10 ** 6, True, tk, n, QUEUE, a.lat, e_bid0, e_bsz0, e_ask0, e_asz0)
                    elif mode == 'take':
                        got, cost, tf = take(et, ets, Ea, Eas, i0, s0 + a.lat, end, c1, n); tkn = got
                    else:
                        got, cost, tf, tkn = run(et, ets, Eb, Ebs, Ea, Eas, Ep, es, elit, i0, s0 + a.lat, end, c0, c1, st, mode,
                                                 False, False, st, 10 ** 6, True, tk, n, QUEUE, a.lat, e_bid0, e_bsz0, e_ask0, e_asz0)
                    k = f'{name}|{cn}'
                    px_e = cost / got if got else math.nan
                    rec['q_' + k] = got; rec['px_' + k] = (K - px_e if a.side == 'short' else px_e); rec['tk_' + k] = tkn
                    rec['t_' + k] = tf - r.t0 if got else math.nan
                    if got > 0:
                        for xn, st_x, fb in exits:
                            cash, xm, xt, _ = (exit_cover if a.side == 'short' else exit_fill)(B, r.t0 + 1800, st_x, fb, got, tk)
                            kx = f'{k}|{xn}'
                            rec['xc_' + kx] = cash; rec['xm_' + kx] = xm; rec['xt_' + kx] = xt
            out.append(rec)
    return pd.DataFrame(out)


def main():
    from multiprocessing import Pool
    ev = events()
    os.makedirs(os.path.join(a.cache, 'quotes'), exist_ok=True); os.makedirs(os.path.join(a.cache, 'prints'), exist_ok=True)
    log(f'{len(ev)} releases ({ev.event.value_counts().to_dict()}), {ev.day.nunique()} days')
    key = json.load(open(os.path.expanduser('~/.config/massive/credentials')))['massive_api_key']
    with ThreadPoolExecutor(a.workers) as ex:
        fs = [ex.submit(fetch_quotes, r, key) for r in ev.itertuples()]
        for i, f in enumerate(as_completed(fs)):
            f.result()
            if (i + 1) % 250 == 0: log(f'  quotes {i + 1}/{len(fs)}')
    log('quotes done')
    for i, (d, g) in enumerate(ev.groupby('day')):
        fetch_prints(d, g)
        if (i + 1) % 25 == 0: log(f'  prints {i + 1}/{ev.day.nunique()} days')
    log('prints done')
    with Pool(a.workers) as p:
        R = pd.concat(p.map(sim_day, list(ev.groupby('day'))), ignore_index=True)
    R.to_parquet(a.out, index=False)
    log(f'simulated -> {a.out}: {len(R)} rows, errors {R.err.value_counts().to_dict() if "err" in R else {}}')


if __name__ == '__main__':
    main()
