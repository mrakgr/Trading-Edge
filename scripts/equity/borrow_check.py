#!/usr/bin/env python3
r"""IBKR BORROW for any short signal list (user 2026-11-30: "do the borrow cost research on ShortSnoozer and SpikeFader …
make a list of FlushFader exits that could serve as short signals"). Generalises springflyer_borrow.py (S19 there has
the data notes); one shared cache (data/borrow_ibkr/) — a (window, symbol) bought once serves every system, and the
SpringFlyer cache (data/equity/springflyer/borrow/) is read too.

Steps per signal (ticker, date D, exit date):
  1 LINE    free /securities?q=<ticker> → the line quoted under the ticker around D (the newest one starting ≤ D whose
            span reaches D − 5); none → a NAME search (Massive's name on D; the line's symbol = ticker + Q/F/Y/D/I, or the
            same first word — never preferreds / units). The request id = the line's `requestable_as` (a ticker, `T.OLD`,
            or a FIGI → sent as `figis`); null = not requestable.
  2 DATA    paid /api/v2/daily/borrow on a grid of 365-day windows (one every 340 days from 2015-07-13; a signal's D−7 …
            D+16 fits one) → 1 unit a (window, symbol); only pairs not in any cached file are bought; `--max-units` caps
            the run (resumable). Free legacy /api/ticker/<T> (only with --free) when D − 7 ≥ 2025-12-01 and the line is the ticker's current.
  3 STATE   a day missing inside the line's span = NOTHING available that day (no row is ever zero; the climax day
            borrows names out — SpringFlyer S19). Per signal: `prev` = the last snapshot of the previous trading day
            (~16:39); D's `open` (first snapshot, ~08:50 — before an RTH signal; NaN on the legacy endpoint often),
            `low`, `close`; `known` = D open if present else prev (the best snapshot known before an RTH signal).
            fee (annual %) at D's close (else prev); borrow cost of the hold = fee × calendar days D → exit / 360
            (IBKR: none on a short covered the same day).
Systems (--system): shortsnoozer (the §S50 production short book, 15:59 → next open), spikefader (the §S50 reference
book, intraday), exitshort (FlushFader's S49am exit shorts, intraday; --subset all | strong = bounce > 465 bp or the
long made > 300 bp), file (any list: --signals PATH; written as signals_file_<its name>.parquet).
    cd research && python3 scripts/equity/borrow_check.py --system shortsnoozer --plan
    cd research && python3 scripts/equity/borrow_check.py --system shortsnoozer --max-units 500 2> logs/borrow_shortsnoozer.log
"""
import argparse, glob, gzip, hashlib, json, os, re, sys, time, urllib.request
sys.path.insert(0, 'scripts/news')
import numpy as np, pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument('--system', required=True, choices=['shortsnoozer', 'spikefader', 'exitshort', 'file'])
ap.add_argument('--signals', help='--system file: a parquet of signals (ticker, date, px, ret, weight, tag, exit_date; 2026-12-08: the live OMS\'s refused shorts)')
ap.add_argument('--subset', default='strong', choices=['all', 'strong'])
ap.add_argument('--since', default='', help='exitshort: only signals on/after this date (default: the last 365 days of the data)')
ap.add_argument('--cred', default='~/.config/iborrowdesk/credentials', help='the key file (KEY=...); 2026-11-30: a second account in ~/.config/iborrowdesk-2/')
ap.add_argument('--free', action='store_true', help='use the free legacy endpoint for recent signals (one request per ticker; 2026-11-30 a burst of them got the IP blocked: HTTP 444)')
ap.add_argument('--plan', action='store_true')
ap.add_argument('--max-units', type=int, default=0, help='stop buying past this many units this run (0 = no cap)')
ap.add_argument('--out', default='data/borrow_ibkr')
a = ap.parse_args()
FLOOR = pd.Timestamp('2015-07-13'); FREE_FROM = pd.Timestamp('2025-12-01'); PRE, POST = 7, 16
CACHES = [a.out, 'data/equity/springflyer/borrow']


# ---------------------------------------------------------------- the signal lists
def load_signals():
    if a.system == 'shortsnoozer':
        L = pd.read_parquet('data/equity/flushfader/snoozer_liquidity.parquet'); L = L[L.side == 'short']
        s = pd.DataFrame(dict(ticker=L.ticker, date=pd.to_datetime(L.date), px=L.p1559, ret=L.ret * 1e4, weight=L.weight, tag=L.cell))
        cal = np.array(sorted(pd.to_datetime(pd.read_parquet('data/equity/flushfader/snoozer_1559.parquet', columns=['date']).date.unique())), dtype='datetime64[ns]')
        s['exit_date'] = [pd.Timestamp(cal[min(np.searchsorted(cal, np.datetime64(d), side='right'), len(cal) - 1)]) for d in s.date]
    elif a.system == 'spikefader':
        B = pd.read_parquet('data/flushfader_gate_review/spikefader_reference_book.parquet')
        s = pd.DataFrame(dict(ticker=B.symbol, date=pd.to_datetime(B.trade_date), px=B.entry_px, ret=B.ret_exit * 1e4, weight=B.weight,
                              tag=B.grade, sec=B.signal_sec))
        s['exit_date'] = s.date
    elif a.system == 'file':
        s = pd.read_parquet(a.signals)
        s['date'] = pd.to_datetime(s.date); s['exit_date'] = pd.to_datetime(s.exit_date)
    else:
        X = pd.read_parquet('data/equity/flushfader_exit_sim/exit_short.parquet').merge(
            pd.read_parquet('data/equity/flushfader_exit_sim/sim.parquet', columns=['key', 'symbol', 'trade_date']), on='key')
        if a.subset == 'strong': X = X[(X.tgt_dist > 465) | (X.long_ret > 300)]
        d = pd.to_datetime(X.trade_date); since = pd.Timestamp(a.since) if a.since else d.max() - pd.Timedelta(days=365)
        X = X[d >= since]
        s = pd.DataFrame(dict(ticker=X.symbol, date=pd.to_datetime(X.trade_date), px=X.short_px, ret=X.ret, weight=1.0,
                              tag=np.select([(X.tgt_dist > 465) & (X.long_ret > 300), X.tgt_dist > 465, X.long_ret > 300], ['both', 'bounce>465', 'long>300'], 'neither'),
                              tgt_dist=X.tgt_dist, long_ret=X.long_ret, sec=X.short_sec))
        s['exit_date'] = s.date
    s = s[s.date - pd.Timedelta(days=PRE) >= FLOOR].reset_index(drop=True)
    s['lo'] = s.date - pd.Timedelta(days=PRE); s['w'] = ((s.lo - FLOOR).dt.days // 340).astype(int)
    assert (s.date + pd.Timedelta(days=POST) <= FLOOR + pd.to_timedelta(s.w * 340 + 364, 'D')).all()
    s['yr'] = s.date.dt.year
    return s


# ---------------------------------------------------------------- the API
def _bf():
    argv = sys.argv; sys.argv = [argv[0], '--plan']                # borrow_fetch parses argv at import
    try:
        import borrow_fetch as B
    finally:
        sys.argv = argv
    return B


def key():
    return [l.split('=', 1)[1].strip() for l in open(os.path.expanduser(a.cred)) if l.startswith('KEY=')][0]


def api(path, params, k):
    return _bf().get(path, params, k)


def cached(sub, name):
    for c in CACHES:
        p = os.path.join(c, sub, name)
        if os.path.exists(p): return p
    return None


def securities(tickers, k):
    os.makedirs(f'{a.out}/securities', exist_ok=True); out = {}
    for i, t in enumerate(sorted(tickers)):
        p = cached('securities', f'{t}.json')
        if p is None:
            p = f'{a.out}/securities/{t}.json'; json.dump(api('securities', {'q': t}, k), open(p, 'w')); time.sleep(0.15)
            if i % 200 == 0: print(f'securities {i}/{len(tickers)}', file=sys.stderr, flush=True)
        out[t] = [x for x in json.load(open(p))['data'] if x['symbol'] in (t, t + '.OLD') and x['first_date'] and x['last_date']]
    return out


def pick_line(lines, d):
    ds = d.strftime('%Y-%m-%d'); lo = (d - pd.Timedelta(days=5)).strftime('%Y-%m-%d')
    c = [x for x in lines if x['first_date'] <= ds and x['last_date'] >= lo]
    return sorted(c, key=lambda x: x['first_date'])[-1] if c else None


def name_line(t, d, k, mk):
    ds = str(d.date()); os.makedirs(f'{a.out}/names', exist_ok=True)
    p = cached('names', f'{t}_{ds}.json')
    if p is None:
        p = f'{a.out}/names/{t}_{ds}.json'
        try: j = json.load(urllib.request.urlopen(urllib.request.Request(f'https://api.massive.com/v3/reference/tickers/{t}?date={ds}',
                                                                         headers={'Authorization': f'Bearer {mk}'}), timeout=30))
        except Exception as e: j = {'error': str(e)}
        json.dump(j, open(p, 'w'))
    nm = (json.load(open(p)).get('results') or {}).get('name')
    if not nm: return None
    words = re.sub(r'[^A-Za-z0-9 ]', ' ', nm).upper().split(); q = ' '.join(words[:2])
    sp = cached('securities', f'name_{q.replace(" ", "_")}.json')
    if sp is None:
        sp = f'{a.out}/securities/name_{q.replace(" ", "_")}.json'; json.dump(api('securities', {'q': q}, k), open(sp, 'w')); time.sleep(0.15)
    c = []
    for x in json.load(open(sp))['data']:
        sym = x['symbol']; base = sym[:-4] if sym.endswith('.OLD') else sym
        if not (x['first_date'] and x['requestable_as'] and x['first_date'] <= ds <= x['last_date']) or '.' in base: continue
        if base.startswith(t):
            if len(base) == len(t) + 1 and base[-1] in 'QFYDI': c.append(x)
        elif re.sub(r'[^A-Z0-9 ]', ' ', x['name'].upper()).split()[:1] == words[:1]: c.append(x)
    return sorted(c, key=lambda x: x['first_date'])[-1] if c else None


def resolve(s, k):
    sec = securities(s.ticker.unique(), k)
    mk = json.load(open(os.path.expanduser('~/.config/massive/credentials')))['massive_api_key']
    req, how, nm, lf, ll = [], [], [], [], []
    memo = {}
    for r in s.itertuples():
        mkey = (r.ticker, r.date)
        if mkey not in memo:
            L = pick_line(sec.get(r.ticker, []), r.date); h = 'ticker'
            if L is None:
                L = name_line(r.ticker, r.date, k, mk); h = 'name'
            if L is None: memo[mkey] = (None, 'no line', None, None, None)
            elif not L['requestable_as']: memo[mkey] = (None, 'not requestable', L['name'], L['first_date'], L['last_date'])
            else:
                cur = max(sec[r.ticker], key=lambda x: x['last_date']) if sec.get(r.ticker) else None
                free = r.lo >= FREE_FROM and cur is not None and L is cur and L['requestable_as'] == r.ticker and (a.free or cached('free', f'{r.ticker}.json.gz') is not None)
                memo[mkey] = (L['requestable_as'], ('free' if free else 'paid') + '/' + h, L['name'], L['first_date'], L['last_date'])
        q, h_, n_, f_, l_ = memo[mkey]
        req.append(q); how.append(h_); nm.append(n_); lf.append(f_); ll.append(l_)
    s = s.copy(); s['req'] = req; s['how'] = how; s['line_name'] = nm; s['line_first'] = lf; s['line_last'] = ll
    return s


def have_pairs():
    """(w, symbol) already in a cached daily file (data keys + unresolved), across the caches."""
    have = {}
    for c in CACHES:
        for p in glob.glob(f'{c}/daily/*.json.gz'):
            m = re.search(r'w(\d\d)_', os.path.basename(p))
            if not m: continue
            w = int(m.group(1)); d = json.load(gzip.open(p, 'rt'))
            for sym in list(d.get('data') or {}) + list((d.get('meta') or {}).get('unresolved') or []):
                have.setdefault((w, sym.upper()), p)
    return have


def plan(s, have):
    p = s[s.how.str.startswith('paid')]
    need = sorted({(r.w, r.req.upper()) for r in p.itertuples()} - set(have))
    reqs = []
    for w in sorted({x[0] for x in need}):
        t = [x[1] for x in need if x[0] == w]; st = FLOOR + pd.Timedelta(days=340 * w); en = st + pd.Timedelta(days=364)
        for i in range(0, len(t), 100):
            ch = t[i:i + 100]; h = hashlib.sha1(','.join(ch).encode()).hexdigest()[:10]
            reqs.append((f'w{w:02d}_{h}', st.strftime('%Y-%m-%d'), en.strftime('%Y-%m-%d'), ch))
    return reqs


def fetch(s, reqs, k):
    os.makedirs(f'{a.out}/daily', exist_ok=True); os.makedirs(f'{a.out}/free', exist_ok=True)
    left = sum(b['remaining'] for b in api('usage', {}, k)['buckets']); print('units left before:', left, file=sys.stderr, flush=True)
    billed = 0
    for name, st, en, syms in reqs:
        if a.max_units and billed + len(syms) > a.max_units:
            print(f'STOP: the next request could pass --max-units {a.max_units} (billed {billed} this run)', file=sys.stderr); break
        figis = [x for x in syms if x.startswith('BBG')]; tick = [x for x in syms if not x.startswith('BBG')]
        prm = dict(start=st, end=en)
        if tick: prm['symbols'] = ','.join(tick)
        if figis: prm['figis'] = ','.join(figis)
        d = api('daily/borrow', prm, k)
        p = f'{a.out}/daily/{name}.json.gz'
        with gzip.open(p + '.tmp', 'wt') as f: json.dump(d, f)
        os.replace(p + '.tmp', p)
        m = d.get('meta') or {}; billed += m.get('units_billed') or 0
        print(f'{name} {st}..{en}: {len(d.get("data") or {})}/{len(syms)} series, billed {m.get("units_billed")} (run {billed}), '
              f'unresolved {len(m.get("unresolved") or [])}', file=sys.stderr, flush=True)
    for t in sorted(s[s.how.str.startswith('free')].req.unique()):
        if cached('free', f'{t}.json.gz'): continue
        try:
            d = json.loads(urllib.request.urlopen(urllib.request.Request(f'https://www.iborrowdesk.com/api/ticker/{t}', headers={'User-Agent': 'research-client'}), timeout=60).read())
        except Exception as e:                                       # an outage: never cache it, the rerun retries
            print(f'free {t}: {e}', file=sys.stderr, flush=True); time.sleep(0.5); continue
        with gzip.open(f'{a.out}/free/{t}.json.gz', 'wt') as f: json.dump(d, f)
        time.sleep(0.5)
    print('units left after:', sum(b['remaining'] for b in api('usage', {}, k)['buckets']), file=sys.stderr, flush=True)


# ---------------------------------------------------------------- the state at each signal
COLS = ['date', 'avail_o', 'avail_l', 'avail_c', 'fee_c']


def series(s, have):
    out = {}
    files = {}
    for (w, sym), p in have_pairs().items(): files[(w, sym)] = p
    loaded = {}
    for r in s[s.how.str.startswith('paid')][['w', 'req']].drop_duplicates().itertuples():
        p = files.get((r.w, r.req.upper()))
        if p is None: continue
        if p not in loaded: loaded[p] = json.load(gzip.open(p, 'rt'))
        v = (loaded[p].get('data') or {}).get(r.req) or (loaded[p].get('data') or {}).get(r.req.upper())
        o = (v or {}).get('observations') or []
        out[('paid', r.w, r.req)] = pd.DataFrame([dict(date=x['date'], avail_o=x['available']['open'], avail_l=x['available']['low'],
                                                       avail_c=x['available']['close'], fee_c=x['fee']['close']) for x in o], columns=COLS)
    for t in s[s.how.str.startswith('free')].req.unique():
        p = cached('free', f'{t}.json.gz'); d = json.load(gzip.open(p, 'rt')) if p else {}
        out[('free', t)] = pd.DataFrame([dict(date=x['date'], avail_o=x.get('open_available'), avail_l=x.get('low_available'),
                                              avail_c=x['available'], fee_c=x['fee']) for x in d.get('daily') or []], columns=COLS)
    for v in out.values(): v['date'] = pd.to_datetime(v.date)
    return out


def state(s, ser):
    cal = np.array(sorted(set().union(*[set(v.date) for v in ser.values() if len(v)]) | set(s.date)), dtype='datetime64[ns]')
    idx = {k: v.set_index('date') for k, v in ser.items()}
    rows = []
    for r in s.itertuples():
        base = dict(status=r.how.split('/')[0] if r.req is None else 'ok')
        if r.req is None: rows.append(base); continue
        kk = ('free', r.req) if r.how.startswith('free') else ('paid', r.w, r.req)
        df = idx.get(kk)
        if df is None or len(df) == 0:
            rows.append(dict(status='no data')); continue
        lf, ll = pd.Timestamp(r.line_first), pd.Timestamp(r.line_last)
        i = np.searchsorted(cal, np.datetime64(r.date)); prev = pd.Timestamp(cal[i - 1])
        def at(day, c):
            if not (lf <= day <= ll + pd.Timedelta(days=5)): return np.nan
            if day not in df.index: return 0.0 if c.startswith('avail') else np.nan
            v = df.at[day, c]; return float(v) if pd.notna(v) else np.nan
        ap_, ao, al, ac = at(prev, 'avail_c'), at(r.date, 'avail_o'), at(r.date, 'avail_l'), at(r.date, 'avail_c')
        fee = at(r.date, 'fee_c'); fee = at(prev, 'fee_c') if np.isnan(fee) else fee
        days = (r.exit_date - r.date).days
        rows.append(dict(status='ok', avail_prev=ap_, avail_open=ao, avail_low=al, avail_close=ac,
                         avail_known=ao if not np.isnan(ao) else ap_, fee=fee, hold_days=days,
                         cost_bp=fee / 100 * days / 360 * 1e4 if days > 0 and not np.isnan(fee) else 0.0))
    return pd.concat([s.reset_index(drop=True), pd.DataFrame(rows)], axis=1)


def main():
    s = load_signals(); k = key()
    print(f'{a.system}: {len(s)} signals, {s.ticker.nunique()} tickers', file=sys.stderr, flush=True)
    s = resolve(s, k)
    print(f'resolve: {s.how.value_counts().to_dict()}', file=sys.stderr, flush=True)
    have = have_pairs(); reqs = plan(s, have)
    print(f'plan: {len(reqs)} requests, worst case {sum(len(r[3]) for r in reqs)} units; free tickers '
          f'{s[s.how.str.startswith("free")].req.nunique()}', file=sys.stderr, flush=True)
    if a.plan: return
    fetch(s, reqs, k)
    X = state(s, series(s, have))
    tag = a.system + ('_' + a.subset if a.system == 'exitshort' else '_' + os.path.splitext(os.path.basename(a.signals))[0] if a.system == 'file' else '')
    X.drop(columns=['lo']).to_parquet(f'{a.out}/signals_{tag}.parquet', index=False)
    print(f'wrote {a.out}/signals_{tag}.parquet; status {X.status.value_counts().to_dict()}', file=sys.stderr)


if __name__ == '__main__':
    main()
