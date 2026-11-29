#!/usr/bin/env python3
r"""News — IBKR stock-loan history from IBorrowDesk's API v2 (user subscribed 2026-11-29: the API plan, 5,000 units a
billing month). For the SHORT side of the release fades: was the name borrowable, at what fee, BEFORE the release?

  daily     /api/v2/daily/borrow     open/high/low/close of fee, rebate, available per trading day (from 2015-07-13);
            1 unit = 365 days of one symbol (priced on the span returned) → the window is kept ≤ 365 days
  intraday  /api/v2/intraday/borrow  15-min fee / rebate / available (from 2026-07-17; ≤ 31 days a request);
            1 unit per symbol that returns data → fixed 31-day windows, a ticker only in the windows holding its releases

Tickers: every SHORT-CANDIDATE release of the extraction universe (ADV < \$20M; offering priced / proposed, reverse
split, trial results, FDA / regulatory, or up ≥ 5% at +10 s) — data/news/pr_study/llm_tape_events.parquet.
Raw responses cached per request (data/news/borrow/{daily,intraday}/<name>.json.gz; resumable). The key is read from
~/.config/iborrowdesk/credentials (KEY=...), never printed. `--plan` prints the requests and their worst-case units only.

    cd research && python3 scripts/news/borrow_fetch.py --plan
    cd research && python3 scripts/news/borrow_fetch.py > logs/news_borrow_fetch.log 2>&1; echo "exit $?" >> logs/news_borrow_fetch.log
"""
import argparse, datetime as dt, gzip, json, os, time, urllib.error, urllib.parse, urllib.request
import numpy as np, pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument('--events', default='data/news/pr_study/llm_tape_events.parquet')
ap.add_argument('--out', default='data/news/borrow')
ap.add_argument('--daily-start', default='2025-12-01')     # → 2026-11-27 = 362 days: 1 unit a symbol
ap.add_argument('--daily-end', default='2026-11-27')
ap.add_argument('--intraday-floor', default='2026-07-17')
ap.add_argument('--plan', action='store_true')
ap.add_argument('--only', choices=['daily', 'intraday'])
a = ap.parse_args()
API = 'https://www.iborrowdesk.com/api/v2'
SHORT = ['offering_priced', 'offering_proposed', 'reverse_split', 'clinical_trial_results', 'fda_or_regulatory_decision']


def key():
    return [l.split('=', 1)[1].strip() for l in open(os.path.expanduser('~/.config/iborrowdesk/credentials')) if l.startswith('KEY=')][0]


def get(path, params, k):
    url = f'{API}/{path}?' + urllib.parse.urlencode(params)
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers={'Authorization': f'Bearer {k}', 'Accept-Encoding': 'gzip',
                                                       'User-Agent': 'research-client'})
            with urllib.request.urlopen(req, timeout=180) as r:
                raw = r.read()
                if r.headers.get('Content-Encoding') == 'gzip': raw = gzip.decompress(raw)
                return json.loads(raw)
        except urllib.error.HTTPError as e:
            body = e.read()[:300].decode(errors='replace')
            if e.code in (400, 401, 402, 403): raise RuntimeError(f'{path} HTTP {e.code}: {body}')
            time.sleep(3 * (attempt + 1))
        except Exception:
            time.sleep(3 * (attempt + 1))
    raise RuntimeError(f'{path}: failed 5 times')


def tickers():
    ev = pd.read_parquet(a.events)
    up5 = np.log(ev.p_10 / ev.p_0) >= 0.05
    s = ev[ev.event.isin(SHORT) | up5]
    return s


def windows(floor, last):
    out, d = [], pd.Timestamp(floor)
    while d <= pd.Timestamp(last):
        e = min(d + pd.Timedelta(days=30), pd.Timestamp(last))
        out.append((d.strftime('%Y-%m-%d'), e.strftime('%Y-%m-%d'))); d = e + pd.Timedelta(days=1)
    return out


def main():
    s = tickers()
    daily_syms = sorted(s.ticker.unique())
    daily_reqs = [(f'daily_{i:03d}', daily_syms[i * 100:(i + 1) * 100]) for i in range((len(daily_syms) + 99) // 100)]
    W = windows(a.intraday_floor, a.daily_end)
    intra_reqs = []
    for ws, we in W:
        # a release on day D needs the snapshots of D and of the evening before: a ticker joins a window holding D or D + 1
        syms = sorted(s[(s.day >= ws) & (s.day <= we) | (s.day == (pd.Timestamp(we) + pd.Timedelta(days=1)).strftime('%Y-%m-%d'))].ticker.unique())
        intra_reqs += [(f'intra_{ws}_{i:02d}', ws, we, syms[i * 100:(i + 1) * 100]) for i in range((len(syms) + 99) // 100)]
    n_d = len(daily_syms); n_i = sum(len(x[3]) for x in intra_reqs)
    print(f'{len(s)} short-candidate releases, {n_d} tickers')
    print(f'daily: {len(daily_reqs)} requests, worst case {n_d} units ({a.daily_start} → {a.daily_end})')
    print(f'intraday: windows {W}; {len(intra_reqs)} requests, worst case {n_i} units')
    if a.plan: return
    k = key()
    u = get('usage', {}, k); print('units left before:', sum(b['remaining'] for b in u['buckets']), flush=True)
    for kind, reqs in (('daily', daily_reqs), ('intraday', intra_reqs)):
        if a.only and a.only != kind: continue
        os.makedirs(os.path.join(a.out, kind), exist_ok=True)
        billed = 0
        for r in reqs:
            name = r[0]; path = os.path.join(a.out, kind, f'{name}.json.gz')
            if os.path.exists(path): continue
            if kind == 'daily':
                d = get('daily/borrow', dict(symbols=','.join(r[1]), start=a.daily_start, end=a.daily_end), k)
            else:
                d = get('intraday/borrow', dict(symbols=','.join(r[3]), start=r[1], end=r[2]), k)
            with gzip.open(path + '.tmp', 'wt') as f: json.dump(d, f)
            os.replace(path + '.tmp', path)
            b = (d.get('meta') or {}).get('units_billed', 0); billed += b or 0
            print(f'{kind} {name}: {len(d.get("data") or {})} series, billed {b}, unresolved {len((d.get("meta") or {}).get("unresolved") or [])}', flush=True)
        print(f'{kind}: billed {billed} units this run', flush=True)
    u = get('usage', {}, k); print('units left after:', sum(b['remaining'] for b in u['buckets']), flush=True)


if __name__ == '__main__':
    main()
