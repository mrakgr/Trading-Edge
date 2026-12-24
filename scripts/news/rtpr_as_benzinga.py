#!/usr/bin/env python3
r"""RTPR's archive (rtpr_archive_download.py, data/news/rtpr/pr) in BENZINGA's record shape (newsware_as_benzinga.py's role), so the
press-release pipeline (pr_tape_study.py -> pr_llm_sample.py -> pr_llm_haiku_batch.py / pr_llm_earnings_batch.py) runs on it unchanged.
  id       'rt' + RTPR's article id (unique; ≤ 64 characters for the Batch API)
  created  RTPR's article_published_at FLOORED to its second, "%a, %d %b %Y %H:%M:%S +0000" (the Benzinga / NewsWare convention)
  author   the wire from the dateline ("(GLOBE NEWSWIRE)", "/PRNewswire/", "(BUSINESS WIRE)", "ACCESS Newswire", "Newsfile"), else ''
  title    the page's h1;  body  the article-body HTML;  stocks  [{'name': T}] the PAGE's tickers (the live SingleTicker's), else the
           tickers the feed listed it under
Default range 2026-11-28 → (the day after the labelled Benzinga set ends, so the label sets never overlap).
    cd research && python3 scripts/news/rtpr_as_benzinga.py > logs/news_rtpr_as_benzinga.log 2>&1"""
import argparse, glob, io, json, os, re, datetime as dt
import zstandard
ap = argparse.ArgumentParser(); ap.add_argument('--from', dest='lo', default='2026-11-28'); ap.add_argument('--to', dest='hi', default='2099-01-01')
ap.add_argument('--src', default='data/news/rtpr/pr'); ap.add_argument('--out', default='data/news/rtbz/pr')
a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
WIRE = [('GLOBE NEWSWIRE', 'Globe Newswire'), ('PRNEWSWIRE', 'PRNewswire'), ('BUSINESS WIRE', 'Business Wire'), ('ACCESS NEWSWIRE', 'ACCESS Newswire'),
        ('ACCESSWIRE', 'ACCESS Newswire'), ('NEWSFILE', 'Newsfile')]
n = 0
for f in sorted(glob.glob(f'{a.src}/*.jsonl.zst')):
    day = os.path.basename(f)[:10]
    if not (a.lo <= day <= a.hi): continue
    out = []
    with open(f, 'rb') as fh:
        for l in io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(fh), encoding='utf-8'):
            x = json.loads(l)
            t = dt.datetime.fromisoformat(x['published'].replace('Z', '+00:00')).replace(microsecond=0)
            head = (x.get('body') or '')[:600].upper()
            wire = next((w for k, w in WIRE if k in head), '')
            tk = x.get('tickers') or x.get('listed') or [x['ticker']]
            out.append(dict(id='rt' + x['id'], created=t.strftime('%a, %d %b %Y %H:%M:%S +0000'), author=wire, title=x.get('title', ''),
                            body=x.get('body') or '', stocks=[{'name': s} for s in tk], url=x.get('url', '')))
    with open(f'{a.out}/{day}.jsonl.zst', 'wb') as fh:
        w = zstandard.ZstdCompressor(level=10).stream_writer(fh)
        for r in out: w.write((json.dumps(r) + '\n').encode())
        w.flush(zstandard.FLUSH_FRAME)
    n += len(out); print(f'{day}: {len(out)}', flush=True)
print(f'{n} releases -> {a.out}')
