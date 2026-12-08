#!/usr/bin/env python3
"""NewsWare — download the trial's press-release archive, one file per UTC day (2026-11-30).

`POST api.newsware.com/api/v3/news` (header x-api-key), body {publishedAfter, publishedBefore (epoch ms), filter,
pagination {limit <= 100, cursor}}; the response's `pagination.cursor` pages backwards in time (`total` caps at 10,000,
so it is not a count). Schema from the official client's types (npm `newsware`, dist/index.d.ts).

⚠ 2026-11-30, the trial key: history starts 2026-05-30 (a rolling ~6 months, as Bill said) — so OLDEST FIRST.
Each item carries THREE times: `publicationTime` (the wire's own stamp: whole seconds on GlobeNewswire, whole MINUTES
on PR Newswire / Accesswire), `receivedTime` and `creationTime` (NewsWare's receipt / processing, nanoseconds).
Sources (the trial's entitlement): pn PR Newswire, pz GlobeNewswire, ar Accesswire, bw Business Wire, newsfile.

Output (gitignored; the trial's terms: delete when the trial ends): <out>/<D>.jsonl.zst — the raw items, one per line;
<out>/manifest.csv — day, n_items, n_pages, bytes, first_pub, last_pub, origin (api; race days: newsware_from_race.py). A day is written atomically (tmp + rename) and a
day already in the manifest is skipped, so a killed run resumes. Every request start is spaced >= --interval s.
The key is read from ~/.config/newsware/credentials (KEY=); it is never printed or logged.

    cd research && python3 scripts/news/newsware_download.py > logs/news_newsware_download.log 2>&1; echo "exit $?" >> logs/news_newsware_download.log
"""
import argparse, csv, json, os, sys, time, urllib.error, urllib.request
from datetime import date, datetime, timedelta, timezone

import zstandard

API = 'https://api.newsware.com/api/v3/news'
FIELDS = ['id', 'source', 'tickers', 'headline', 'body', 'publicationTime', 'receivedTime', 'creationTime',
          'categoryCodes', 'industryCodes', 'regionCodes', 'ciks', 'link']

ap = argparse.ArgumentParser()
ap.add_argument('--start', default='2026-05-30')
ap.add_argument('--end', default=None, help='last day (default: yesterday UTC)')
ap.add_argument('--sources', default='pn,pz,ar,bw,newsfile')
ap.add_argument('--interval', type=float, default=1.0)
ap.add_argument('--out', default='data/news/newsware/pr')
ap.add_argument('--cred', default='~/.config/newsware/credentials')
a = ap.parse_args()

KEY = [l.split('=', 1)[1].strip() for l in open(os.path.expanduser(a.cred)) if l.startswith('KEY=')][0]
os.makedirs(a.out, exist_ok=True)
MAN = os.path.join(a.out, 'manifest.csv')
done = set()
if os.path.exists(MAN):
    done = {r['day'] for r in csv.DictReader(open(MAN))}
last = [0.0]


def post(body):
    for attempt in range(6):
        w = last[0] + a.interval - time.time()
        if w > 0: time.sleep(w)
        last[0] = time.time()
        req = urllib.request.Request(API, data=json.dumps(body).encode(), method='POST',
                                     headers={'x-api-key': KEY, 'content-type': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=60) as f:
                return json.loads(f.read())
        except urllib.error.HTTPError as e:
            msg = e.read()[:300]
            print(f'  HTTP {e.code} {msg!r} (attempt {attempt + 1})', flush=True)
            if e.code in (400, 401, 403): sys.exit(f'fatal HTTP {e.code}')
        except Exception as e:
            print(f'  {type(e).__name__}: {e} (attempt {attempt + 1})', flush=True)
        time.sleep(10 * 2 ** attempt)
    sys.exit('giving up after 6 attempts')


def ms(d): return int(datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp() * 1000)


end = date.fromisoformat(a.end) if a.end else (datetime.now(timezone.utc).date() - timedelta(days=1))
d = date.fromisoformat(a.start)
flt = {'type': 'source', 'action': 'any', 'value': a.sources.split(',')}
cz = zstandard.ZstdCompressor(level=10)
t0 = time.time()
while d <= end:
    D = d.isoformat()
    if D in done:
        d += timedelta(days=1); continue
    items, cursor, pages = [], None, 0
    while True:
        body = {'publishedAfter': ms(d), 'publishedBefore': ms(d + timedelta(days=1)), 'filter': flt,
                'fields': FIELDS, 'pagination': {'limit': 100, **({'cursor': cursor} if cursor else {})}}
        r = post(body); pages += 1
        got = r.get('data') or []
        items += got
        cursor = (r.get('pagination') or {}).get('cursor')
        if len(got) < 100 or not cursor: break
    ids = set(); uniq = []
    for x in items:
        if x['id'] in ids: continue
        ids.add(x['id']); uniq.append(x)
    raw = '\n'.join(json.dumps(x, separators=(',', ':')) for x in uniq).encode()
    p = os.path.join(a.out, f'{D}.jsonl.zst')
    open(p + '.tmp', 'wb').write(cz.compress(raw)); os.replace(p + '.tmp', p)
    pubs = sorted(x['publicationTime'] for x in uniq)
    new = not os.path.exists(MAN)
    with open(MAN, 'a', newline='') as f:
        w = csv.writer(f)
        if new: w.writerow(['day', 'n_items', 'n_pages', 'bytes', 'first_pub', 'last_pub', 'origin'])
        w.writerow([D, len(uniq), pages, os.path.getsize(p), pubs[0] if pubs else '', pubs[-1] if pubs else '', 'api'])
    print(f'{D}: {len(uniq)} items, {pages} pages ({len(items) - len(uniq)} dup), {time.time() - t0:.0f}s elapsed', flush=True)
    d += timedelta(days=1)
print('done')
