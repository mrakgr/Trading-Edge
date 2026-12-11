#!/usr/bin/env python3
r"""EDGAR — the ACCEPTANCE → VISIBLE lag on the free live feed (user 2026-12-11: "is it erratic or does it always take around
30s?"; the 22-30 s figure was an observation of 12-09, never measured). Polls the Latest Filings Atom feed
(www.sec.gov/cgi-bin/browse-edgar?action=getcurrent&output=atom&count=100 — the free path the live pipeline would use) every
--every seconds with the declared User-Agent from $SEC_USER_AGENT (never written anywhere), and logs each accession the FIRST
time it appears: first_seen (local UTC, ms), the server's Date header of that response (the clock check), and the entry's
<updated> = the acceptance time (to the second). lag = first_seen − accepted. A filing accepted before the poll started
(its lag would be the poll's start) is flagged `pre_start`.
    cd research && python3 -u scripts/news/edgar_poll_lag.py --minutes 90 > logs/news_edgar_poll_lag.log 2>&1
writes data/news/edgar_poll_lag/<UTC start>.ndjson (one line per accession).
"""
import argparse, datetime as dt, email.utils, json, os, re, time, urllib.request

ap = argparse.ArgumentParser()
ap.add_argument('--minutes', type=float, default=90)
ap.add_argument('--every', type=float, default=1.0)
a = ap.parse_args()
UA = os.environ['SEC_USER_AGENT']
URL = 'https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent&output=atom&count=100'
ENTRY = re.compile(r'<entry>(.*?)</entry>', re.S)
FIELD = lambda tag, s: (re.search(rf'<{tag}[^>]*>(.*?)</{tag}>', s, re.S) or [None, None])[1]
os.makedirs('data/news/edgar_poll_lag', exist_ok=True)
start = dt.datetime.now(dt.timezone.utc)
out = open(f'data/news/edgar_poll_lag/{start:%Y%m%dT%H%M%SZ}.ndjson', 'a')
seen, polls, errs, t_end = set(), 0, 0, time.time() + a.minutes * 60
while time.time() < t_end:
    t0 = time.time()
    try:
        req = urllib.request.Request(URL, headers={'User-Agent': UA, 'Accept-Encoding': 'identity'})
        with urllib.request.urlopen(req, timeout=10) as r:
            body = r.read().decode('utf-8', 'replace'); sdate = r.headers.get('Date')
        now = dt.datetime.now(dt.timezone.utc); polls += 1
        srv = email.utils.parsedate_to_datetime(sdate) if sdate else None
        for e in ENTRY.findall(body):
            idm = re.search(r'accession-number=(\d{10}-\d{2}-\d{6})', e) or re.search(r'(\d{10}-\d{2}-\d{6})', e)
            if not idm or idm.group(1) in seen: continue
            acc = idm.group(1); seen.add(acc)
            upd = dt.datetime.fromisoformat(FIELD('updated', e))
            cat = re.search(r'<category[^>]*term="([^"]+)"', e)
            out.write(json.dumps(dict(acc=acc, form=cat.group(1) if cat else None, accepted=upd.astimezone(dt.timezone.utc).isoformat(),
                                      first_seen=now.isoformat(timespec='milliseconds'), server_date=srv.isoformat() if srv else None,
                                      lag_s=round((now - upd).total_seconds(), 3), pre_start=upd < start, polls=polls)) + '\n')
        out.flush()
    except Exception as ex:
        errs += 1; print(f'{dt.datetime.now():%H:%M:%S} error {ex}', flush=True)
    if polls % 300 == 0: print(f'{dt.datetime.now():%H:%M:%S} polls {polls}, accessions {len(seen)}, errors {errs}', flush=True)
    time.sleep(max(0.0, a.every - (time.time() - t0)))
print(f'done: polls {polls}, accessions {len(seen)}, errors {errs}', flush=True)
