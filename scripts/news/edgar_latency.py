#!/usr/bin/env python3
r"""EDGAR latency logger (user 2026-12-08): how long after EDGAR ACCEPTS a filing does it show up in the free Latest
Filings feed? Decides between polling that feed and paying for a push stream (sec-api.io's websocket; the SEC's PDS).

  feed      https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent&owner=include&count=100&output=atom
            newest first; every entry's <updated> IS the acceptance time (= ACCEPTANCE-DATETIME in the filing's
            .hdr.sgml, checked 2026-12-08: 07:40:51 ET both), whole seconds, ET with offset.
  stamps    seen = our wall clock (NTP-synced VPS) when the poll that first contained the accession RETURNED.
            delay = seen - accepted, so it carries +0..1 s from the whole-second acceptance and +0..poll interval
            from the polling.
  pacing    one request a second 05:55-22:05 ET on weekdays (EDGAR accepts 06:00-22:00; fair access = 10 req/s),
            one a minute otherwise. A declared User-Agent is required (www.sec.gov 403s a generic one): read from
            ~/.config/sec/user_agent, never printed.
  results   2026-12-08 first hour: acceptance -> feed 22-47 s (median ~32), the SAME in a cache-busted, a type-filtered
            and a count-less variant: the lag is EDGAR's, not a cache. The CGI stalls (>2 s, then never answers) about one poll in 25.
  gaps      a poll whose 100 entries are ALL unseen may have missed filings in between: recorded as a "gap" event.

Output: <out>/<UTC day>.jsonl, one line per event:
  {"ev":"new","seen":ISO-UTC ms,"acc":ISO-ET,"delay":s,"form":..,"accno":..,"cik":..,"title":..,"size":..,"rank":i}
  {"ev":"gap"|"error"|"start", ...}
    cd research && python3 scripts/news/edgar_latency.py --out ~/te/edgar/out
"""
import argparse, gzip, json, os, re, sys, time, urllib.request, html
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo

ap = argparse.ArgumentParser()
ap.add_argument('--out', required=True)
ap.add_argument('--ua-file', default='~/.config/sec/user_agent')
ap.add_argument('--fast', type=float, default=1.0, help='seconds between polls in EDGAR hours')
ap.add_argument('--slow', type=float, default=60.0, help='seconds between polls outside them')
a = ap.parse_args()
ET = ZoneInfo('America/New_York')
URL = 'https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent&type=&company=&dateb=&owner=include&start=0&count=100&output=atom'
UA = open(os.path.expanduser(a.ua_file)).read().strip()
os.makedirs(a.out, exist_ok=True)
ENTRY = re.compile(r'<entry>(.*?)</entry>', re.S)
F = {k: re.compile(p, re.S) for k, p in dict(
    title=r'<title>(.*?)</title>', acc=r'<updated>(.*?)</updated>', form=r'term="([^"]*)"',
    accno=r'accession-number=([0-9-]+)', cik=r'/data/(\d+)/', size=r'Size:</b>\s*([^<&]+)').items()}


def emit(rec):
    day = datetime.now(timezone.utc).strftime('%Y-%m-%d')
    with open(os.path.join(a.out, day + '.jsonl'), 'a') as f:
        f.write(json.dumps(rec) + '\n')


def fast_now():
    n = datetime.now(ET)
    return n.weekday() < 5 and (5, 55) <= (n.hour, n.minute) < (22, 5)


def poll():
    req = urllib.request.Request(URL, headers={'User-Agent': UA, 'Accept-Encoding': 'gzip'})   # 5 KB instead of 61 KB
    with urllib.request.urlopen(req, timeout=2) as r:      # a normal answer takes 0.1-0.3 s; the CGI stalls ~1 poll in 25: retry fast
        raw = r.read()
        body = (gzip.decompress(raw) if r.headers.get('Content-Encoding') == 'gzip' else raw).decode('utf-8', 'replace')
    seen = datetime.now(timezone.utc)
    out = []
    for e in ENTRY.findall(body):
        g = {k: (m.group(1).strip() if (m := p.search(e)) else None) for k, p in F.items()}
        if g['accno']: out.append(g)
    return seen, out


known = {}                     # accno -> seen day ordinal; pruned to 3 days
emit(dict(ev='start', t=datetime.now(timezone.utc).isoformat(timespec='milliseconds'), fast=a.fast, slow=a.slow))
first, errors, last_alive, n_new = True, 0, 0.0, 0
while True:
    t0 = time.monotonic()
    try:
        seen, entries = poll(); errors = 0
        fresh = [(i, g) for i, g in enumerate(entries) if g['accno'] not in known]
        if first:              # the backlog on start: remember it, measure nothing
            for _, g in fresh: known[g['accno']] = seen.toordinal()
            first = False
        else:
            if entries and len(fresh) == len(entries):
                emit(dict(ev='gap', t=seen.isoformat(timespec='milliseconds'), n=len(entries)))
            for i, g in fresh:
                if g['accno'] in known: continue   # a Form 3/4/5 is listed twice (Reporting + Issuer): keep the first
                known[g['accno']] = seen.toordinal()
                acc = datetime.fromisoformat(g['acc']) if g['acc'] else None
                emit(dict(ev='new', seen=seen.isoformat(timespec='milliseconds'), acc=g['acc'],
                          delay=round((seen - acc).total_seconds(), 3) if acc else None, form=html.unescape(g['form'] or ''),
                          accno=g['accno'], cik=g['cik'], title=html.unescape(g['title'] or ''), size=g['size'], rank=i))
                n_new += 1
        if len(known) > 50000:
            cut = seen.toordinal() - 3
            known = {k: v for k, v in known.items() if v >= cut}
    except Exception as ex:   # a stall: retry in 1 s; an HTTP error (403/429) or an outage: back off; never die
        errors += 1
        emit(dict(ev='error', t=datetime.now(timezone.utc).isoformat(timespec='milliseconds'), err=f'{type(ex).__name__}: {ex}'[:300]))
        stall = isinstance(ex, TimeoutError) or 'timed out' in str(ex)
        time.sleep(1.0 if stall and errors <= 5 else min(300, 5 * 2 ** min(errors, 6)))
    if time.monotonic() - last_alive > 600:
        print(f'{datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S} alive: {n_new} new filings, {len(known)} known', flush=True)
        last_alive = time.monotonic()
    time.sleep(max(0.0, (a.fast if fast_now() else a.slow) - (time.monotonic() - t0)))
