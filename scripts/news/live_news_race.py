#!/usr/bin/env python3
r"""The live race: NewsWare's WebSocket vs Benzinga's news stream vs RTPR's alerts socket, side by side (2026-12-01).

Both archives cannot say when the OTHER vendor's live clients got a release (Benzinga's `created` is a whole-minute
dated stamp; NewsWare's `receivedTime` is its own receipt), so this records both live streams on one machine and stamps
every message with the local arrival time (time.time_ns(), the host clock — run it on an NTP-synced box).

Streams:
  NewsWare  wss://api.newsware.com/ws/v3?apikey=…, then {"method":"subscribe","id":"all","value":{"fields":[…]}}
            (all entitled sources; WITHOUT `fields` only the id arrives; schema from the npm `newsware` client). Library-level WebSocket pings keep it alive.
  Benzinga  wss://api.benzinga.com/api/v1/news/stream?token=… (docs.benzinga.com/ws-reference); a text "ping" every
            30 s (it answers "pong").
  RTPR      wss://ws.rtpr.io/ws-alerts?apiKey=… (rtpr.io/docs; added 12-01): every article only with "All articles" ON in
            the RTPR app's Alerts page, no subscribe message; frames = ticker, headline, article_published_at,
            article_url (no body, no wire); the server sends {"type":"ping"} every 30 s and closes without a
            {"type":"pong"} within 90 s — answered here, pings not recorded.
Each feed runs its own reconnect loop (backoff 1 s → 10 min; an HTTP 429 waits ≥ 2 min: Benzinga allows ONE stream per key). Connect / disconnect / error events are recorded too, so a
gap in coverage is visible.

Output: <out>/<UTC day>.jsonl — one line per event: {"t": arrival ns, "feed": "nw"|"bz"|"rtpr", "ev": "msg"|"open"|"close"|
"error", "raw": the message text}. Plain text, line-flushed (a kill loses nothing); compress afterwards. The keys are
read from ~/.config/newsware/credentials and ~/.config/benziga-trial/credentials (KEY=) and are never printed: error
text is scrubbed of them.

    cd research && python3 scripts/news/live_news_race.py --out data/news/race > logs/news_live_race.log 2>&1
"""
import argparse, asyncio, json, os, sys, time
from datetime import datetime, timezone

import websockets

ap = argparse.ArgumentParser()
ap.add_argument('--out', default='data/news/race')
ap.add_argument('--nw-cred', default='~/.config/newsware/credentials')
ap.add_argument('--bz-cred', default='~/.config/benziga-trial/credentials')
ap.add_argument('--rtpr-cred', default='~/.config/rtpr/credentials')
ap.add_argument('--until', default=None, help='stop at this UTC time (ISO, e.g. 2026-12-10T00:00)')
a = ap.parse_args()


def key(p):
    return [l.split('=', 1)[1].strip() for l in open(os.path.expanduser(p)) if l.startswith('KEY=')][0]


KEYS = {'nw': key(a.nw_cred), 'bz': key(a.bz_cred), 'rtpr': key(a.rtpr_cred)}
os.makedirs(a.out, exist_ok=True)
_fh = {'day': None, 'f': None}
counts = {'nw': 0, 'bz': 0, 'rtpr': 0}


def scrub(s):
    s = str(s)
    for k in KEYS.values(): s = s.replace(k, '<key>')
    return s[:500]


def record(feed, ev, raw=''):
    t = time.time_ns()
    day = datetime.fromtimestamp(t / 1e9, timezone.utc).strftime('%Y-%m-%d')
    if day != _fh['day']:
        if _fh['f']: _fh['f'].close()
        _fh['day'], _fh['f'] = day, open(os.path.join(a.out, f'{day}.jsonl'), 'a', buffering=1)
    _fh['f'].write(json.dumps({'t': t, 'feed': feed, 'ev': ev, 'raw': raw}, separators=(',', ':')) + '\n')
    if ev != 'msg': print(f'{datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S} {feed} {ev} {raw}', flush=True)


async def run(feed, url, on_open, keepalive):
    backoff = 1
    while True:
        try:
            async with websockets.connect(url, open_timeout=20, ping_interval=20, ping_timeout=20,
                                          max_size=2**24) as ws:
                record(feed, 'open'); backoff = 1
                await on_open(ws)
                ka = asyncio.create_task(keepalive(ws)) if keepalive else None
                try:
                    async for m in ws:
                        if m == 'pong': continue
                        if feed == 'rtpr' and '"ping"' in m and len(m) < 200:
                            try: is_ping = json.loads(m).get('type') == 'ping'
                            except ValueError: is_ping = False
                            if is_ping:
                                await ws.send('{"type":"pong"}'); continue
                        record(feed, 'msg', m if isinstance(m, str) else m.decode('utf-8', 'replace'))
                        counts[feed] += 1
                finally:
                    if ka: ka.cancel()
            record(feed, 'close', 'server closed')
        except asyncio.CancelledError:
            raise
        except Exception as e:
            record(feed, 'error', scrub(f'{type(e).__name__}: {e}'))
            if '429' in str(e):   # too many connections / requests: one stream per key — never hammer it
                backoff = max(backoff, 120)
        await asyncio.sleep(backoff); backoff = min(backoff * 2, 600)


NW_FIELDS = ['id', 'source', 'tickers', 'headline', 'body', 'publicationTime', 'receivedTime', 'creationTime',
             'categoryCodes', 'industryCodes', 'regionCodes', 'ciks', 'link']


async def nw_open(ws):   # without `fields` NewsWare sends the id only
    await ws.send(json.dumps({'method': 'subscribe', 'id': 'all', 'value': {'fields': NW_FIELDS}}))


async def bz_open(ws):
    pass


async def bz_ping(ws):
    while True:
        await asyncio.sleep(30)
        await ws.send('ping')


async def heartbeat():
    while True:
        await asyncio.sleep(600)
        print(f'{datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S} alive: nw {counts["nw"]} bz {counts["bz"]} rtpr {counts["rtpr"]} messages', flush=True)


async def main():
    tasks = [asyncio.create_task(run('nw', 'wss://api.newsware.com/ws/v3?apikey=' + KEYS['nw'], nw_open, None)),
             asyncio.create_task(run('bz', 'wss://api.benzinga.com/api/v1/news/stream?token=' + KEYS['bz'], bz_open, bz_ping)),
             asyncio.create_task(run('rtpr', 'wss://ws.rtpr.io/ws-alerts?apiKey=' + KEYS['rtpr'], bz_open, None)),
             asyncio.create_task(heartbeat())]
    if a.until:
        end = datetime.fromisoformat(a.until).replace(tzinfo=timezone.utc)
        await asyncio.sleep(max(0, (end - datetime.now(timezone.utc)).total_seconds()))
        for t in tasks: t.cancel()
        print('until reached', flush=True)
    else:
        await asyncio.gather(*tasks)


asyncio.run(main())
