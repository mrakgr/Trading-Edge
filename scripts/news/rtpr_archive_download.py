#!/usr/bin/env python3
r"""RTPR's ARCHIVE (2026-12-24, user: "Let's take a look at the RTPR archive … get the up to date news data and label it … then use it as a
backfill source for the overnight session"). Probed 12-24:
  - the list: GET https://api.rtpr.io/feed/articles?limit=500[&next_token=…] (newest first, every ticker; Authorization: Bearer <key>);
    an item = {ticker, article_published_at, article_url} — no headline, no body; the archive begins May 2026, 365-day retention;
    60 list calls a minute (RTPR's pricing page).
  - the text: the article page (https://rtpr.io/a/<id>) with the SAME bearer header returns the full page (unsigned without it it
    redirects to the sign-in); 70 page fetches at 5/s got no 429. Parsed as the Oms does (News/Sources.fs): h1.title, div.article-body,
    div.tickers.
  - volume: ~1,100-1,500 items a weekday, ~200 a weekend day.
Writes data/news/rtpr/pr/<ET day>.jsonl.zst (one line an item: id, ticker, published, title, body (the article-body HTML), tickers, url) +
manifest.csv; resumable (items already stored are skipped). The key: ~/.config/rtpr/credentials (never printed).
    cd research && python3 scripts/news/rtpr_archive_download.py --since 2026-11-20 > logs/rtpr_archive.log 2>&1"""
import argparse, json, os, re, time, html as H, io, urllib.request, urllib.error, urllib.parse, datetime as dt, zoneinfo
import zstandard
from concurrent.futures import ThreadPoolExecutor
ap = argparse.ArgumentParser(); ap.add_argument('--since', required=True, help='ET date: list back to this day (inclusive)')
ap.add_argument('--until', default=None, help='ET date: skip items after this day'); ap.add_argument('--pace', type=float, default=0.25)
ap.add_argument('--workers', type=int, default=2, help='parallel page fetches (each paced by --pace)')
a = ap.parse_args()
OUT = 'data/news/rtpr/pr'; os.makedirs(OUT, exist_ok=True); NY = zoneinfo.ZoneInfo('America/New_York')
raw = open(os.path.expanduser('~/.config/rtpr/credentials')).read().strip()
try:
    j = json.loads(raw); KEY = j.get('api_key') or j.get('apiKey') or j.get('key') or next(iter(j.values()))
except Exception:
    m = re.search(r'([A-Za-z0-9_\-]{20,})', raw); KEY = m.group(1) if m else raw
HDR = {'Authorization': f'Bearer {KEY}', 'User-Agent': 'research-client'}
def get(u, tries=5):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=HDR), timeout=60) as h: return h.read()
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(20 * (i + 1)); continue
            if e.code in (500, 502, 503, 504): time.sleep(5 * (i + 1)); continue
            raise
        except (urllib.error.URLError, TimeoutError): time.sleep(5 * (i + 1))
    raise RuntimeError('gave up')
def et_day(iso): return dt.datetime.fromisoformat(iso.replace('Z', '+00:00')).astimezone(NY).date().isoformat()
# 1. the list, newest first, to --since
items, tok, calls = [], None, 0
while True:
    d = json.loads(get('https://api.rtpr.io/feed/articles?limit=500' + (f'&next_token={urllib.parse.quote(tok)}' if tok else '')))
    calls += 1; items += d['articles']; tok = d.get('next_token')
    old = et_day(d['articles'][-1]['article_published_at']) if d['articles'] else None
    if calls % 20 == 0: print(f'list: {calls} calls, {len(items):,} items, back to {old}', flush=True)
    if not tok or (old and old < a.since): break
    time.sleep(1.05)                                               # 60 list calls a minute
items = [i for i in items if et_day(i['article_published_at']) >= a.since and (a.until is None or et_day(i['article_published_at']) <= a.until)]
print(f'list done: {calls} calls, {len(items):,} items from {a.since}', flush=True)
# 2. the pages, oldest day first, resumable
def aid(u): return u.split('?')[0].rsplit('/', 1)[1]
# ⭐ a release with several tickers is listed once per ticker under ONE id (12-23: 1,069 items, 895 ids): fetched once, every
# listed ticker kept (`listed`; the first listed one is `ticker`)
uniq = {}
for i in items:
    k = aid(i['article_url'])
    if k in uniq: uniq[k]['listed'].append(i['ticker'])
    else: uniq[k] = dict(i, listed=[i['ticker']])
by = {}
for i in uniq.values(): by.setdefault(et_day(i['article_published_at']), []).append(i)
TITLE = re.compile(r'<h1 class="title">(.*?)</h1>', re.S); TICK = re.compile(r'<span class="ticker">([^<]+)</span>')
def parse(page):
    t = TITLE.search(page); title = H.unescape(re.sub(r'<[^>]+>', '', t.group(1))).strip() if t else ''
    b0 = page.find('<div class="article-body">'); body = None
    if b0 >= 0:
        s = b0 + len('<div class="article-body">'); e = page.find('</div>', s); body = page[s:e] if e >= 0 else None
    h = page.find('<div class="tickers">'); e = page.find('</div>', h) if h >= 0 else -1
    tks = [m.strip() for m in TICK.findall(page[h:e])] if h >= 0 and e >= 0 else []
    return title, body, tks
man = open(f'{OUT}/manifest.csv', 'a')
for day in sorted(by):
    p = f'{OUT}/{day}.jsonl.zst'; have = set()
    if os.path.exists(p):
        with open(p, 'rb') as f:
            for l in io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(f), encoding='utf-8'): have.add(json.loads(l)['id'])
    t0 = time.time()
    def one(i):
        try:
            title, body, tks = parse(get(i['article_url']).decode('utf-8', 'replace'))
            r = dict(id=aid(i['article_url']), ticker=i['ticker'], listed=i['listed'], published=i['article_published_at'], title=title,
                     body=body, tickers=tks, url=i['article_url'].split('?')[0])
        except Exception: r = None
        time.sleep(a.pace)
        return r
    todo = [i for i in by[day] if aid(i['article_url']) not in have]
    with ThreadPoolExecutor(a.workers) as ex: got = list(ex.map(one, todo))
    rows = [r for r in got if r]; fail = len(got) - len(rows)
    if rows:
        old = []
        if os.path.exists(p):
            with open(p, 'rb') as f: old = [l for l in io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(f), encoding='utf-8')]
        with open(p + '.tmp', 'wb') as f:
            w = zstandard.ZstdCompressor(level=10).stream_writer(f)
            for l in old: w.write(l.encode() if l.endswith('\n') else (l + '\n').encode())
            for r in rows: w.write((json.dumps(r) + '\n').encode())
            w.flush(zstandard.FLUSH_FRAME)
        os.replace(p + '.tmp', p)
    nobody = sum(r['body'] is None for r in rows)
    man.write(f'{day},{len(by[day])},{len(rows)},{len(have)},{fail},{nobody}\n'); man.flush()
    print(f'{day}: {len(by[day])} listed, {len(rows)} fetched, {len(have)} had, {fail} failed, {nobody} without a body, {time.time() - t0:.0f}s', flush=True)
