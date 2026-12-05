#!/usr/bin/env python3
r"""SpringFlyer × IBKR BORROW (user 2026-11-30: "go over the SpringFlyer signals using the iBorrowDesk data to see if IBKR
had borrows on them"). The signals: data/equity/springflyer/signals_spec_v2.parquet (SPEC v2, short at D's close), from
IBorrowDesk's daily floor 2015-07-13 on.

Data (IBKR's stock-loan feed via IBorrowDesk; see scripts/news/borrow_fetch.py for the API):
  paid    /api/v2/daily/borrow — 1 unit = 365 days of one symbol. Signals are put on a grid of 365-day windows (one every
          340 days, so a signal's D−7 … D+16 always fits one); a request = one window × ≤ 100 tickers → 1 unit a (ticker,
          window). The response names the security (date-resolved symbol; `first_date` / `last_date` checked against D).
  free    /api/ticker/<T> (the legacy endpoint, ~the last year, no key) for signals whose D−7 ≥ 2025-12-01.
Per signal: the D−1 close snapshot (~16:39 the evening before: known before the signal), D's open / low / close of
`available` and `fee`; the fee path D … exit_date_10 (the borrow cost of the 10-day hold: mean daily close fee × calendar
days / 360). "Borrowable at $X" = available shares × D's raw close ≥ $X.
    cd research && python3 scripts/equity/springflyer_borrow.py --plan
    cd research && python3 scripts/equity/springflyer_borrow.py > data/equity/springflyer/borrow.md 2> logs/springflyer_borrow.log
"""
import argparse, datetime as dt, gzip, json, math, os, sys, time, urllib.request
sys.path.insert(0, 'scripts/news')
import numpy as np, pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument('--plan', action='store_true')
ap.add_argument('--out', default='data/equity/springflyer/borrow')
a = ap.parse_args()
FLOOR = pd.Timestamp('2015-07-13')
FREE_FROM = pd.Timestamp('2025-12-01')
PRE, POST = 7, 16


def signals():
    s = pd.read_parquet('data/equity/springflyer/signals_spec_v2.parquet')
    s['date'] = pd.to_datetime(s.date); s['exit_date_10'] = pd.to_datetime(s.exit_date_10)
    s = s[(s.date - pd.Timedelta(days=PRE) >= FLOOR) & ~s.phantom_suspect].reset_index(drop=True)
    s['lo'] = s.date - pd.Timedelta(days=PRE); s['hi'] = s.date + pd.Timedelta(days=POST)
    s['free'] = s.lo >= FREE_FROM
    k = ((s.lo - FLOOR).dt.days // 340).astype(int)                 # the window starting at FLOOR + 340k holds lo … lo + 365
    s['w'] = np.where(s.hi <= FLOOR + pd.to_timedelta(k * 340 + 364, 'D'), k, k + 1)
    assert ((FLOOR + pd.to_timedelta(s.w * 340, 'D') <= s.lo) & (s.hi <= FLOOR + pd.to_timedelta(s.w * 340 + 364, 'D'))).all()
    return s


def plan(s):
    reqs = []
    for w, g in s[~s.free].groupby('w'):
        t = sorted(g.ticker.unique()); st = FLOOR + pd.Timedelta(days=340 * w); en = min(st + pd.Timedelta(days=364), FREE_FROM + pd.Timedelta(days=364))
        reqs += [(f'w{w:02d}_{i}', st.strftime('%Y-%m-%d'), en.strftime('%Y-%m-%d'), t[i * 100:(i + 1) * 100]) for i in range((len(t) + 99) // 100)]
    return reqs


def fetch(s, reqs, free=True):
    import borrow_fetch as B
    k = B.key()
    os.makedirs(f'{a.out}/daily', exist_ok=True); os.makedirs(f'{a.out}/free', exist_ok=True)
    print('units left before:', sum(b['remaining'] for b in B.get('usage', {}, k)['buckets']), file=sys.stderr, flush=True)
    for name, st, en, syms in reqs:
        p = f'{a.out}/daily/{name}.json.gz'
        if os.path.exists(p): continue
        d = B.get('daily/borrow', dict(symbols=','.join(syms), start=st, end=en), k)
        with gzip.open(p + '.tmp', 'wt') as f: json.dump(d, f)
        os.replace(p + '.tmp', p)
        m = d.get('meta') or {}
        print(f'{name} {st}..{en}: {len(d.get("data") or {})}/{len(syms)} series, billed {m.get("units_billed")}, '
              f'unresolved {len(m.get("unresolved") or [])}', file=sys.stderr, flush=True)
    for t in (sorted(s[s.free].ticker.unique()) if free else []):
        p = f'{a.out}/free/{t}.json.gz'
        if os.path.exists(p): continue
        try:
            r = urllib.request.urlopen(urllib.request.Request(f'https://www.iborrowdesk.com/api/ticker/{t}', headers={'User-Agent': 'research-client'}), timeout=60)
            d = json.loads(r.read())
        except Exception as e:
            d = {'error': str(e)}
        with gzip.open(p, 'wt') as f: json.dump(d, f)
        time.sleep(0.5)
    print('units left after:', sum(b['remaining'] for b in B.get('usage', {}, k)['buckets']), file=sys.stderr, flush=True)


def securities(s):
    """The free /securities lookup per ticker (cached): every line ever quoted under it, with its span of daily history."""
    import borrow_fetch as B
    k = B.key(); os.makedirs(f'{a.out}/securities', exist_ok=True); out = {}
    for t in sorted(s.ticker.unique()):
        p = f'{a.out}/securities/{t}.json'
        if not os.path.exists(p):
            json.dump(B.get('securities', {'q': t}, k), open(p, 'w')); time.sleep(0.2)
        out[t] = [x for x in json.load(open(p))['data'] if x['symbol'] in (t, t + '.OLD') and x['first_date'] and x['last_date']]
    return out


def pick_line(lines, d):
    """The line quoted under the ticker around D: its span covers D, or ends within 5 days before D (then it was not
    in IBKR's file on D)."""
    ds = d.strftime('%Y-%m-%d'); lo = (d - pd.Timedelta(days=5)).strftime('%Y-%m-%d')
    c = [x for x in lines if x['first_date'] <= ds and x['last_date'] >= lo]
    return sorted(c, key=lambda x: x['first_date'])[-1] if c else None        # a stale old line can linger: the newest wins


def assign(s, sec):
    """Per signal: the line, and where its series comes from — pass 1 (the ticker resolved to this line, or the free
    endpoint's current line) or a FIX request under its `requestable_as`."""
    src, line = [], []
    for r in s.itertuples():
        L = pick_line(sec.get(r.ticker, []), r.date); line.append(L)
        if L is None: src.append(('none', None)); continue
        cur = max(sec[r.ticker], key=lambda x: x['last_date'])            # the line the bare ticker resolves to
        if L is cur and L['requestable_as'] == r.ticker:
            src.append(('free', r.ticker) if r.free else (r.w, r.ticker))
        elif L['requestable_as']:
            src.append((('fix', r.w), L['requestable_as']))
        else:
            src.append(('not requestable', None))
    s = s.copy(); s['src'] = src; s['line_name'] = [L['name'] if L else None for L in line]
    s['line_first'] = [L['first_date'] if L else None for L in line]; s['line_last'] = [L['last_date'] if L else None for L in line]
    return s


def rescue(s):
    """Signals whose ticker has NO line around D: IBorrowDesk keeps a renamed line's history under its LATER symbol (VTNR →
    VTNRQ, ADAP → ADAPY, SES → SYNE, SWIN → AXG). Search /securities by the company's name on D (Massive reference, cached),
    keep a line covering D whose symbol is the ticker + one letter (Q / F / Y / D / I) or whose name starts with the same
    word — never preferreds or units (CHK → CHKDG, TENK → TENKU)."""
    import borrow_fetch as B, re
    k = B.key(); mk = json.load(open(os.path.expanduser('~/.config/massive/credentials')))['massive_api_key']
    os.makedirs(f'{a.out}/names', exist_ok=True); s = s.copy(); n = 0
    for i, r in s.iterrows():
        if r.src[0] != 'none': continue
        ds = str(r.date.date()); p = f'{a.out}/names/{r.ticker}_{ds}.json'
        if not os.path.exists(p):
            try: d = json.load(urllib.request.urlopen(urllib.request.Request(f'https://api.massive.com/v3/reference/tickers/{r.ticker}?date={ds}',
                                                                              headers={'Authorization': f'Bearer {mk}'}), timeout=30))
            except Exception as e: d = {'error': str(e)}
            json.dump(d, open(p, 'w'))
        nm = (json.load(open(p)).get('results') or {}).get('name')
        if not nm: continue
        words = re.sub(r'[^A-Za-z0-9 ]', ' ', nm).upper().split(); q = ' '.join(words[:2])
        sp = f'{a.out}/securities/name_{q.replace(" ", "_")}.json'
        if not os.path.exists(sp): json.dump(B.get('securities', {'q': q}, k), open(sp, 'w')); time.sleep(0.2)
        c = []
        for x in json.load(open(sp))['data']:
            sym = x['symbol']; base = sym[:-4] if sym.endswith('.OLD') else sym
            if not (x['first_date'] and x['requestable_as'] and x['first_date'] <= ds <= x['last_date']) or '.' in base: continue
            if base.startswith(r.ticker):
                if len(base) == len(r.ticker) + 1 and base[-1] in 'QFYDI': c.append(x)
            elif re.sub(r'[^A-Z0-9 ]', ' ', x['name'].upper()).split()[:1] == words[:1]: c.append(x)
        if c:
            L = sorted(c, key=lambda x: x['first_date'])[-1]; n += 1
            s.at[i, 'src'] = (('fix', r.w), L['requestable_as']); s.at[i, 'line_name'] = L['name'] + f' [as {L["symbol"]}]'
            s.at[i, 'line_first'] = L['first_date']; s.at[i, 'line_last'] = L['last_date']
    print(f'rescued {n} signals by name', file=sys.stderr, flush=True)
    return s


def fix_plan(s):
    """One request per window for the symbols not already in that window's cached fix files (resumable, never re-billed)."""
    reqs = []
    f = s[[isinstance(x[0], tuple) for x in s.src]]
    for w, g in f.groupby(f.w):
        st = FLOOR + pd.Timedelta(days=340 * w); en = st + pd.Timedelta(days=364)
        have, n0 = set(), 0
        for p in sorted(os.listdir(f'{a.out}/daily')) if os.path.isdir(f'{a.out}/daily') else []:
            if p.startswith(f'fix_w{w:02d}_'):
                d = json.load(gzip.open(f'{a.out}/daily/{p}', 'rt')); n0 += 1
                have |= set(d.get('data') or {}) | set((d.get('meta') or {}).get('unresolved') or [])
                reqs.append((p[:-len('.json.gz')], st.strftime('%Y-%m-%d'), en.strftime('%Y-%m-%d'), []))
        t = sorted({x[1] for x in g.src} - have)
        reqs += [(f'fix_w{w:02d}_{n0 + i}', st.strftime('%Y-%m-%d'), en.strftime('%Y-%m-%d'), t[i * 100:(i + 1) * 100]) for i in range((len(t) + 99) // 100)]
    return reqs


def obs_frame(o):
    return pd.DataFrame([dict(date=x['date'], avail_o=x['available']['open'], avail_l=x['available']['low'], avail_c=x['available']['close'],
                              fee_o=x['fee']['open'], fee_c=x['fee']['close'], fee_h=x['fee']['high']) for x in o],
                        columns=['date', 'avail_o', 'avail_l', 'avail_c', 'fee_o', 'fee_c', 'fee_h'])


def load_series(s, reqs, fixes):
    """{source key: DataFrame(date, avail_o/l/c, fee_o/c/h)}; a missing day inside a line's span = nothing available."""
    out = {}
    for name, st, en, syms in reqs + fixes:
        fix = name.startswith('fix'); w = int(name[5:7] if fix else name[1:3])
        d = json.load(gzip.open(f'{a.out}/daily/{name}.json.gz', 'rt'))
        for t, v in (d.get('data') or {}).items():
            out[(('fix', w), t) if fix else (w, t)] = obs_frame(v.get('observations') or [])
    for t in s[s.free].ticker.unique():
        d = json.load(gzip.open(f'{a.out}/free/{t}.json.gz', 'rt'))
        out[('free', t)] = pd.DataFrame([dict(date=x['date'], avail_o=x.get('open_available'), avail_l=x.get('low_available'),
                                              avail_c=x['available'], fee_o=x.get('open_fee'), fee_c=x['fee'], fee_h=x.get('high_fee'))
                                         for x in d.get('daily') or []], columns=['date', 'avail_o', 'avail_l', 'avail_c', 'fee_o', 'fee_c', 'fee_h'])
    for v in out.values():
        v['date'] = pd.to_datetime(v.date)
    return out


def per_signal(s, ser):
    cal = np.array(sorted(set().union(*[set(v.date) for v in ser.values()])), dtype='datetime64[ns]')   # IBKR's file days
    rows = []
    for r in s.itertuples():
        base = dict(ticker=r.ticker, date=r.date, line_name=r.line_name, line_first=r.line_first, line_last=r.line_last)
        k = r.src
        if k[0] in ('none', 'not requestable'):
            rows.append(dict(base, status='no line around D' if k[0] == 'none' else 'line not requestable')); continue
        df = ser.get(k)
        if df is None:
            rows.append(dict(base, status='fetch missing')); continue
        i = np.searchsorted(cal, np.datetime64(r.date)); prev_td = pd.Timestamp(cal[i - 1])
        lf, ll = pd.Timestamp(r.line_first), pd.Timestamp(r.line_last)
        def at(day, c):
            if not (lf <= day <= ll + pd.Timedelta(days=5)): return np.nan          # outside the line: unknown
            x = df[df.date == day]
            if len(x) == 0: return 0.0 if c.startswith('avail') else np.nan       # not in the file that day: none
            v = x[c].iloc[0]; return float(v) if pd.notna(v) else np.nan
        hold = df[(df.date >= r.date) & (df.date <= r.exit_date_10)]
        days = max((r.exit_date_10 - r.date).days, 1)
        rows.append(dict(base, status='ok', prev_td=prev_td, avail_prev=at(prev_td, 'avail_c'), fee_prev=at(prev_td, 'fee_c'),
                         avail_o=at(r.date, 'avail_o'), avail_l=at(r.date, 'avail_l'), avail_c=at(r.date, 'avail_c'), fee_c=at(r.date, 'fee_c'),
                         fee_hold_mean=hold.fee_c.mean() if len(hold) else np.nan, fee_hold_max=hold.fee_h.max() if len(hold) else np.nan,
                         borrow_cost_bp=(hold.fee_c.mean() / 100 * days / 360 * 1e4) if len(hold) else np.nan))
    return pd.DataFrame(rows)


def md(df, f='{:.1f}'):
    df = df.copy()
    for c in df.columns:
        if df[c].dtype.kind == 'f': df[c] = df[c].map(lambda x: '' if pd.isna(x) else f.format(x))
    return '| ' + ' | '.join(map(str, df.columns)) + ' |\n|' + '---|' * len(df.columns) + '\n' + \
        '\n'.join('| ' + ' | '.join(map(str, r)) + ' |' for r in df.values)


def pf(x):
    w = x[x > 0].sum(); l = -x[x < 0].sum(); return w / l if l > 0 else np.inf


def report(s, B):
    X = s.merge(B, on=['ticker', 'date'], how='left')
    X['usd_prev'] = X.avail_prev * X.close; X['usd_c'] = X.avail_c * X.close; X['usd_l'] = X.avail_l * X.close
    X.to_parquet('data/equity/springflyer/borrow_signals.parquet', index=False)
    bk = X[X.in_book10]
    print('# SpringFlyer × IBKR borrow (IBorrowDesk daily)\n')
    print(f'{len(X)} SPEC v2 signals from 2015-07 (phantoms out), {len(bk)} in the book (mc=1, 10-day hold).\n')
    print('Snapshots: `prev` = the last IBKR snapshot before D (~16:39 the evening before — known at the signal); `D low` / '
          '`D close` = the lowest / last snapshot on D (the close ~16:39, after the 15:59 short). $ = shares × D close.\n')
    print('## Status of the lookups (book)\n'); print(md(bk.status.value_counts().rename_axis('status').reset_index()), '\n')
    ok = bk[bk.status == 'ok']
    rows = []
    for nm, col in (('prev', 'usd_prev'), ('D low', 'usd_l'), ('D close', 'usd_c')):
        v = ok[col]
        rows.append(dict(snapshot=nm, n=int(v.notna().sum()), zero=(v == 0).mean() * 100, **{f'>= ${k}k': (v >= k * 1e3).mean() * 100 for k in (1, 5, 10, 25, 50, 100)}))
    print('## Borrowable at IBKR, % of the book (status ok)\n'); print(md(pd.DataFrame(rows)), '\n')
    print('## By year (book): % with ≥ $5k / $25k available at the prev snapshot; fee (annual %) median at D\n')
    y = ok.groupby('yr').agg(n=('ticker', 'size'), ge5k=('usd_prev', lambda v: (v >= 5e3).mean() * 100), ge25k=('usd_prev', lambda v: (v >= 25e3).mean() * 100),
                             fee_med=('fee_c', 'median'), fee_p75=('fee_c', lambda v: v.quantile(.75)), cost_med_bp=('borrow_cost_bp', 'median')).reset_index()
    print(md(y), '\n')
    print('## Fee at D (annual %), the book with ≥ $5k available\n')
    b5 = ok[ok.usd_prev >= 5e3]
    print(md(pd.DataFrame([dict(n=len(b5), **{f'p{q}': b5.fee_c.quantile(q / 100) for q in (10, 25, 50, 75, 90)},
                                over_10=(b5.fee_c > 10).mean() * 100, over_50=(b5.fee_c > 50).mean() * 100, over_100=(b5.fee_c > 100).mean() * 100)])), '\n')
    print('## The 10-day SHORT (bp, + = the short made money) net of the borrow fee, book: borrowable vs not\n')
    bk = bk.assign(short=-bk.r10, short_net=-bk.r10 - bk.borrow_cost_bp.fillna(0))
    groups = [('all book', bk), ('≥ $5k at prev', bk[bk.usd_prev >= 5e3]), ('≥ $25k at prev', bk[bk.usd_prev >= 25e3]),
              ('< $5k or none', bk[~(bk.usd_prev >= 5e3)]), ('no data (no line / not requestable)', bk[bk.status != 'ok']),
              ('≥ $5k, fee < 20%', bk[(bk.usd_prev >= 5e3) & (bk.fee_c < 20)]), ('≥ $5k, fee ≥ 20%', bk[(bk.usd_prev >= 5e3) & (bk.fee_c >= 20)])]
    rows = []
    for nm, g in groups:
        rows.append(dict(group=nm, n=len(g), win=(g.short > 0).mean() * 100, mean_bp=g.short.mean(), median_bp=g.short.median(), pf=pf(g.short),
                         cost_bp_median=g.borrow_cost_bp.median(), cost_bp_mean=g.borrow_cost_bp.mean(), mean_net=g.short_net.mean(), pf_net=pf(g.short_net),
                         pf_2020=pf(g[g.yr >= 2020].short)))
    print(md(pd.DataFrame(rows), '{:.2f}'), '\n')
    print('## The latest 25 book signals\n')
    z = bk.sort_values('date').tail(25)[['ticker', 'date', 'close', 'status', 'line_name', 'avail_prev', 'usd_prev', 'avail_c', 'fee_c', 'fee_hold_max', 'short']]
    print(md(z.assign(date=z.date.dt.date, line_name=z.line_name.astype(str).str[:28]), '{:.2f}'), '\n')


def main():
    s = signals(); reqs = plan(s)
    units = sum(len(r[3]) for r in reqs)
    print(f'{len(s)} signals ({int(s.in_book10.sum())} book); paid: {len(reqs)} requests, worst case {units} units; '
          f'free (legacy endpoint): {s[s.free].ticker.nunique()} tickers', file=sys.stderr)
    if a.plan: return
    fetch(s, reqs)
    s = rescue(assign(s, securities(s)))
    fixes = fix_plan(s)
    print(f'fix: {len(fixes)} requests, worst case {sum(len(r[3]) for r in fixes)} units; sources '
          f'{pd.Series([str(x[0]) if not isinstance(x[0], tuple) else "fix" for x in s.src]).value_counts().to_dict()}', file=sys.stderr, flush=True)
    fetch(s, fixes, free=False)
    ser = load_series(s, reqs, fixes)
    report(s.drop(columns=['line_name', 'line_first', 'line_last']).assign(src=s.src.astype(str)), per_signal(s, ser))


if __name__ == '__main__':
    main()
