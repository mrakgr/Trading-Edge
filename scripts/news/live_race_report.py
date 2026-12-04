#!/usr/bin/env python3
r"""The live race report: who delivers a press release first — RTPR, NewsWare or Benzinga (2026-12-02).

Input: live_news_race.py's recordings (rsync'd from the VPS ~/te/newsrace/out/ to data/news/race/<UTC day>.jsonl): every
frame stamped with the VPS arrival time `t` (ns, one host clock — so arrival DIFFERENCES between feeds are exact up to the
network path from each vendor).
Per feed, the FIRST arrival of each item (Benzinga revisions / NewsWare repeats dropped):
  rtpr  alert frames: ticker, headline, article_published_at, dispatched_at_ms (one frame per ticker of a release)
  nw    data frames: id, headline, tickers, source, publicationTime, receivedTime
  bz    News/v1 frames with action Created: content id, title, securities, authors (the wire), created_at
MATCH: the RTPR release (one per headline) ↔ the other feed's item with the same normalised headline (HTML entities
decoded, lowercase, letters and digits only, the first 70 characters) arriving within ±15 min; nearest in time if several.
COVERAGE windows: a feed counts as UP from its `open` to the next `close`/`error`; an RTPR release that arrived while a feed
was down is excluded from that feed's comparison (Benzinga drops and waits 2 min on a 429 several times a day).

    cd research && python3 scripts/news/live_race_report.py > data/news/race/report.md
"""
import glob, html, json, re, sys
import numpy as np, pandas as pd

FILES = sorted(glob.glob('data/news/race/*.jsonl'))


def norm(s):
    return re.sub(r'[^a-z0-9]', '', html.unescape(s or '').lower())[:70]


rows, ev = [], []
for f in FILES:
    for l in open(f):
        d = json.loads(l); t = d['t']; fd = d['feed']
        if d['ev'] != 'msg':
            ev.append((fd, d['ev'], t)); continue
        try: j = json.loads(d['raw'])
        except ValueError: continue
        if fd == 'rtpr':
            if j.get('type') != 'alert': continue
            rows.append(dict(feed='rtpr', t=t, key=j['article_url'].split('/a/')[1].split('?')[0], h=j.get('headline'), tick=j.get('ticker'),
                             src='', pub=pd.Timestamp(j['article_published_at']).value, disp=j.get('dispatched_at_ms', np.nan) * 1e6))
        elif fd == 'nw':
            v = j.get('value')
            if j.get('type') != 'data' or not isinstance(v, dict) or not v.get('headline'): continue
            rows.append(dict(feed='nw', t=t, key=v['id'], h=v['headline'], tick=','.join(v.get('tickers') or []), src=v.get('source'),
                             pub=pd.Timestamp(v['publicationTime']).value, disp=pd.Timestamp(v['receivedTime']).value))
        elif fd == 'bz':
            dd = j.get('data') or {}; c = dd.get('content') or {}
            if dd.get('action') != 'Created' or not c.get('title'): continue
            rows.append(dict(feed='bz', t=t, key=str(c['id']), h=c['title'], tick=','.join(s.get('symbol', '') for s in (c.get('securities') or []) if isinstance(s, dict)),
                             src=','.join(c.get('authors') or []), pub=pd.Timestamp(c['created_at']).value, disp=np.nan))
X = pd.DataFrame(rows).sort_values('t').drop_duplicates(['feed', 'key'])
X['n'] = X.h.map(norm)
E = pd.DataFrame(ev, columns=['feed', 'ev', 't']).sort_values('t')

# coverage: up intervals per feed
up = {}
for fd, g in E.groupby('feed'):
    iv, o = [], None
    for r in g.itertuples():
        if r.ev == 'open': o = r.t if o is None else o
        elif o is not None: iv.append((o, r.t)); o = None
    if o is not None: iv.append((o, int(X.t.max())))
    up[fd] = iv


def is_up(fd, t):
    return any(a <= t <= b for a, b in up.get(fd, []))


R = X[X.feed == 'rtpr'].sort_values('t').drop_duplicates('n')       # one row per release (first ticker frame)
t0, t1 = R.t.min(), R.t.max()
print('# The live race: RTPR vs NewsWare vs Benzinga, arrival on the VPS\n')
print(f'{pd.Timestamp(t0, tz="UTC").tz_convert("America/New_York"):%Y-%m-%d %H:%M} → {pd.Timestamp(t1, tz="UTC").tz_convert("America/New_York"):%Y-%m-%d %H:%M} ET; '
      f'items (first arrival): RTPR {len(R)} releases ({(X.feed == "rtpr").sum()} ticker frames), NewsWare {(X.feed == "nw").sum()}, Benzinga {(X.feed == "bz").sum()}.\n')
for fd in ('nw', 'bz', 'rtpr'):
    gaps = [(b - a) for a, b in zip([x[1] for x in up[fd][:-1]], [x[0] for x in up[fd][1:]])]
    print(f'- {fd}: {len(up[fd])} connections, {len(gaps)} reconnects, down {sum(gaps) / 1e9:.0f} s in all')
print()

NAME = {'rtpr': 'RTPR', 'nw': 'NewsWare', 'bz': 'Benzinga'}
SUMMARY = []
# PAIRS: the reference feed's items (one per normalised headline) ↔ the other feed's, while the other feed was connected
for ref, fd in (('rtpr', 'nw'), ('rtpr', 'bz'), ('nw', 'bz')):
    Rf = R if ref == 'rtpr' else X[(X.feed == ref) & X.t.between(t0, t1)].sort_values('t').drop_duplicates('n')
    Rf = Rf[Rf.t.map(lambda t: is_up(ref, t))]
    O = X[X.feed == fd][['t', 'n', 'h', 'src', 'tick', 'pub']].rename(columns={'t': 'to', 'src': 'osrc', 'tick': 'otick', 'pub': 'opub'})
    M = Rf[['t', 'n', 'h', 'tick', 'pub', 'disp']].merge(O.drop(columns='h'), on='n')
    M = M[(M.to - M.t).abs() <= 15 * 60e9]
    M = M.assign(ad=(M.to - M.t).abs()).sort_values('ad').drop_duplicates('n')
    cov = Rf[Rf.t.map(lambda t: is_up(fd, t))]
    M = M[M.n.isin(cov.n)]
    d = (M.to - M.t) / 1e9          # + = the reference feed first (the other feed later)
    A, B = NAME[ref], NAME[fd]
    print(f'## {A} vs {B}\n')
    print(f'{len(cov)} {A} items while {B} was connected; {len(M)} found in {B} ({len(M) / max(len(cov), 1) * 100:.0f}%).\n')
    q = d.quantile([.05, .1, .25, .5, .75, .9, .95])
    print(f'{B} arrival − {A} arrival (s; + = {A} first): p5 {q[.05]:+.2f}, p10 {q[.1]:+.2f}, p25 {q[.25]:+.2f}, '
          f'**median {q[.5]:+.2f}**, p75 {q[.75]:+.2f}, p90 {q[.9]:+.2f}, p95 {q[.95]:+.2f}.\n')
    SUMMARY.append(dict(pair=f'{B} − {A}', matched=len(M), p10=q[.1], p25=q[.25], median=q[.5], p75=q[.75], p90=q[.9],
                        first=(d > 0).mean() * 100, tie=(d.abs() <= 0.1).mean() * 100, lead10=(d >= 10).mean() * 100,
                        lag10=(d <= -10).mean() * 100))
    bins = [-1e9, -10, -2, -0.5, -0.1, 0.1, 0.5, 2, 10, 1e9]
    labs = [f'{A} ≥ 10 s later', '2–10 s later', '0.5–2 s later', '0.1–0.5 s later', 'within 0.1 s', f'{A} 0.1–0.5 s first',
            '0.5–2 s first', '2–10 s first', '≥ 10 s first']
    c = pd.cut(d, bins, labels=labs).value_counts().reindex(labs)
    print('| | n | % |\n|---|---|---|')
    for k, v in c.items(): print(f'| {k} | {v} | {v / len(d) * 100:.0f}% |')
    print()
    print(f'By {B} source / wire (median s, + = {A} first):\n')
    g = M.assign(d=d).groupby('osrc').d.agg(['size', 'median', lambda x: (x > 0).mean() * 100]).sort_values('size', ascending=False)
    g.columns = ['n', 'median s', f'% {A} first']
    print(g.round(2).head(12).to_markdown(), '\n')
    et = pd.to_datetime(M.t, utc=True).dt.tz_convert('America/New_York')
    hh = et.dt.hour + et.dt.minute / 60
    sess = np.select([hh < 4, hh < 9.5, hh < 16, hh < 20], ['overnight', 'pre', 'rth', 'post'], 'overnight')
    g = pd.DataFrame(dict(d=d.values, s=sess)).groupby('s').d.agg(['size', 'median', lambda x: (x > 0).mean() * 100])
    g.columns = ['n', 'median s', f'% {A} first']
    print('By ET session:\n'); print(g.round(2).to_markdown(), '\n')
    g = pd.DataFrame(dict(d=d.values, day=et.dt.strftime('%m-%d').values)).groupby('day').d.agg(
        ['size', 'median', lambda x: x.quantile(.9), lambda x: (x > 0).mean() * 100])
    g.columns = ['n', 'median s', 'p90 s', f'% {A} first']
    print('By ET day:\n'); print(g.round(2).to_markdown(), '\n')
    big = M.assign(d=d)[d.abs() >= 5].sort_values('d')
    if len(big):
        print(f'Gaps ≥ 5 s ({len(big)}; the 40 with {A} furthest behind):\n')
        for r in big.head(40).itertuples():
            print(f'- {pd.Timestamp(r.t, tz="UTC").tz_convert("America/New_York"):%m-%d %H:%M:%S} ET {r.tick} {r.d:+.1f} s ({r.osrc}): {r.h[:90]}')
        print()
print('## Summary (other − reference, s; + = the reference first)\n')
print(pd.DataFrame(SUMMARY).round(2).to_markdown(index=False), '\n')

# RTPR's own latency: arrival − article_published_at (its stamp of the wire's publication)
lat = (R.t - R.pub) / 1e9
print('## RTPR arrival − its article_published_at\n')
print(f'median {lat.median():.3f} s, p90 {lat.quantile(.9):.3f}, p99 {lat.quantile(.99):.3f} (n {len(lat)}). dispatched → arrival median '
      f'{((R.t - R.disp) / 1e9).median() * 1000:.0f} ms.\n')
# releases Benzinga / NewsWare had with a ticker that RTPR never sent (coverage of RTPR), during RTPR up-time
for fd in ('nw', 'bz'):
    O = X[(X.feed == fd) & (X.tick != '') & X.t.between(t0, t1)]
    O = O[O.t.map(lambda t: is_up('rtpr', t))]
    got = O.n.isin(set(X[X.feed == 'rtpr'].n))
    print(f'{ {"nw": "NewsWare", "bz": "Benzinga"}[fd]} items with a ticker while RTPR was up: {len(O)}; also in RTPR {got.sum()} ({got.mean() * 100:.0f}%).')
X.drop(columns=['n']).to_parquet('data/news/race/items.parquet', index=False)
