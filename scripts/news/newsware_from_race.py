#!/usr/bin/env python3
"""NewsWare — extend the archive from the live race recordings once the API is gone (2026-12-08).

The trial key's archive went dark 2026-12-08 (HTTP 200, zero items even for days it served before), so the API copy
ends 2026-12-02. te-newsrace (live_news_race.py) recorded every NewsWare WebSocket frame 2026-12-01 10:00 UTC →
2026-12-08 12:41 UTC, with the same fields as the API items (body, the three times, tickers, ciks, codes) except
`productCodes`. On 12-02, the one full day in both, the stream had 2,806 unique ids vs the API's 2,800.

Reads data/news/race/<UTC day>.jsonl (feed "nw"), keeps each id once (the first frame), groups by the UTC day of
`publicationTime` (the archive's day key), and writes <out>/<D>.jsonl.zst + a manifest row for every day NOT already in
the manifest, in the archive's format. The manifest gains an `origin` column: api | race | race-partial (the last
recorded day, cut off when the recorder stopped). n_pages = 0 for race days.

    cd research && python3 scripts/news/newsware_from_race.py > logs/news_newsware_from_race.log 2>&1; echo "exit $?" >> logs/news_newsware_from_race.log
"""
import argparse, csv, glob, json, os

import zstandard

ap = argparse.ArgumentParser()
ap.add_argument('--race', default='data/news/race')
ap.add_argument('--out', default='data/news/newsware/pr')
a = ap.parse_args()

MAN = os.path.join(a.out, 'manifest.csv')
COLS = ['day', 'n_items', 'n_pages', 'bytes', 'first_pub', 'last_pub', 'origin']
rows = list(csv.DictReader(open(MAN)))
for r in rows: r['origin'] = r.get('origin') or 'api'
done = {r['day'] for r in rows}

seen, by_day = set(), {}
files = sorted(glob.glob(os.path.join(a.race, '????-??-??.jsonl')))
for p in files:
    for line in open(p):
        if '"feed":"nw"' not in line: continue
        r = json.loads(line)
        if r['ev'] != 'msg': continue
        try: v = json.loads(r['raw']).get('value')
        except (ValueError, AttributeError): continue
        if not isinstance(v, dict) or 'id' not in v or 'publicationTime' not in v or v['id'] in seen: continue
        seen.add(v['id'])
        by_day.setdefault(v['publicationTime'][:10], []).append(v)

last_rec = os.path.basename(files[-1])[:10]
cz = zstandard.ZstdCompressor(level=10)
for D in sorted(by_day):
    if D in done: continue
    items = sorted(by_day[D], key=lambda x: x['publicationTime'])
    raw = '\n'.join(json.dumps(x, separators=(',', ':')) for x in items).encode()
    p = os.path.join(a.out, f'{D}.jsonl.zst')
    open(p + '.tmp', 'wb').write(cz.compress(raw)); os.replace(p + '.tmp', p)
    origin = 'race-partial' if D >= last_rec else 'race'
    rows.append(dict(day=D, n_items=len(items), n_pages=0, bytes=os.path.getsize(p),
                     first_pub=items[0]['publicationTime'], last_pub=items[-1]['publicationTime'], origin=origin))
    print(f'{D}: {len(items)} items ({origin})', flush=True)
print(f'skipped (already in the manifest): {sorted(d for d in by_day if d in done)}')

rows.sort(key=lambda r: r['day'])
with open(MAN + '.tmp', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=COLS); w.writeheader(); w.writerows(rows)
os.replace(MAN + '.tmp', MAN)
print('done')
