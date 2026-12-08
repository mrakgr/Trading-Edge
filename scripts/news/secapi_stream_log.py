#!/usr/bin/env python3
r"""sec-api.io Stream API logger (user 2026-12-08, paid plan): stamps every filing the websocket pushes, so its arrival
races our own poll of EDGAR's Latest Filings feed (edgar_latency.py, the same out dir) filing by filing.

  socket    wss://stream.sec-api.io?apiKey=…; each frame = a JSON array of filings (accessionNo, formType, filedAt =
            EDGAR's acceptance time ET, cik, ticker, companyName, links, entities, …). Key from
            ~/.config/sec-api/credentials (KEY=), never printed (the URL is scrubbed from error text).
  first     2026-12-08 08:34 ET: a 6-K accepted 08:31:31 arrived here 13:34:18.83 UTC and in our poll 13:34:19.01 —
            the 168 s was EDGAR's acceptance -> dissemination, not either feed.
Output: <out>/<UTC day>.jsonl, {"ev":"stream","seen":ISO-UTC ms,"acc":..,"delay":s,"form":..,"accno":..,"cik":..,
"ticker":..,"title":..} and {"ev":"stream_open"|"stream_close"|"stream_error", ...}
    cd research && python3 scripts/news/secapi_stream_log.py --out ~/te/edgar/out
"""
import argparse, asyncio, json, os, re
from datetime import datetime, timezone
import websockets

ap = argparse.ArgumentParser()
ap.add_argument('--out', required=True)
ap.add_argument('--cred', default='~/.config/sec-api/credentials')
a = ap.parse_args()
KEY = dict(l.strip().split('=', 1) for l in open(os.path.expanduser(a.cred)) if '=' in l)['KEY']
os.makedirs(a.out, exist_ok=True)


def now(): return datetime.now(timezone.utc)
def iso(t): return t.isoformat(timespec='milliseconds')
def scrub(s): return re.sub(r'apiKey=[^\s&"\']+', 'apiKey=***', s)


def emit(rec):
    with open(os.path.join(a.out, now().strftime('%Y-%m-%d') + '.jsonl'), 'a') as f:
        f.write(json.dumps(rec) + '\n')


async def main():
    backoff = 1
    while True:
        try:
            async with websockets.connect('wss://stream.sec-api.io?apiKey=' + KEY, ping_interval=20, ping_timeout=20) as ws:
                emit(dict(ev='stream_open', t=iso(now()))); backoff = 1
                async for m in ws:
                    t = now()
                    try: fs = json.loads(m)
                    except ValueError: emit(dict(ev='stream_error', t=iso(t), err='bad frame: ' + scrub(str(m))[:200])); continue
                    for f in (fs if isinstance(fs, list) else [fs]):
                        if not isinstance(f, dict): continue
                        fa = f.get('filedAt')
                        emit(dict(ev='stream', seen=iso(t), acc=fa,
                                  delay=round((t - datetime.fromisoformat(fa)).total_seconds(), 3) if fa else None,
                                  form=f.get('formType'), accno=f.get('accessionNo'), cik=f.get('cik'), ticker=f.get('ticker'),
                                  title=(f.get('companyName') or '')[:120]))
            emit(dict(ev='stream_close', t=iso(now())))
        except Exception as ex:   # never die: log (scrubbed) and reconnect with backoff
            emit(dict(ev='stream_error', t=iso(now()), err=scrub(f'{type(ex).__name__}: {ex}')[:300]))
        await asyncio.sleep(backoff); backoff = min(300, backoff * 2)


asyncio.run(main())
