#!/usr/bin/env python3
r"""News §36 — NewsWare's history in BENZINGA's record shape, so the whole press-release pipeline (pr_tape_study.py ->
pr_llm_sample.py -> pr_llm_haiku_batch.py -> pr_llm_tape.py -> the fill sims) runs on it unchanged (user 2026-12-13:
"we have the data from Newsware so let's take this chance to label it as well … Newsware generously gave us over a year
more than that").

NewsWare data/news/newsware/pr (2023-09-05 → 2026-12-08) -> data/news/nwbz/pr/<day>.jsonl.zst (one per NewsWare day file), default range
2023-09-05 → 2025-11-23 (the day before the Benzinga archive starts, so the two never overlap):
  id       'nw' + the first 40 hex of NewsWare's 64-hex id (the Batch API caps custom_id at 64 characters; unique);
           ~1 % of the older items carry a NUMERIC id stored as '1.236627e+06' (precision lost) -> sha1(receivedTime|headline|source)
  created  NewsWare receivedTime, FLOORED to its second, as "%a, %d %b %Y %H:%M:%S +0000" — the Benzinga convention: the
           tape's 1 s bar of the receipt second counts as AFTER the release (2026-12-13, §36b: rounding UP put the release
           second's reaction 'before' the stamp and every entry 1 s late) —
           the receipt clock is the honest one (§23: Benzinga's whole-minute PRN stamps run EARLY)
  author   the wire, in Benzinga's spelling (PRNewswire / Globe Newswire / Business Wire / ACCESS Newswire / Newsfile)
  title    headline;  body  body;  stocks  [{'name': TICKER}] from NewsWare's tickers (upper-cased)
PR Newswire continuation chunks ("… -2-", "-3-": one long release split by the wire feed) are dropped; part 1 is kept.

    cd research && python3 scripts/news/newsware_as_benzinga.py > logs/news_newsware_as_benzinga.log 2>&1
"""
import argparse, glob, hashlib, json, os, re
import pandas as pd, zstandard

WIRE = {'pn': 'PRNewswire', 'pz': 'Globe Newswire', 'bw': 'Business Wire', 'ar': 'ACCESS Newswire', 'newsfile': 'Newsfile'}
PART = re.compile(r' -(\d+)-\s*$')
HEX = re.compile(r'^[0-9a-f]{40,}$')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', default='data/news/newsware/pr')
    ap.add_argument('--out', default='data/news/nwbz/pr')
    ap.add_argument('--from', dest='lo', default='2023-09-05')
    ap.add_argument('--to', dest='hi', default='2025-11-23')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    dz, cz = zstandard.ZstdDecompressor(), zstandard.ZstdCompressor(level=3)
    n_in = n_out = n_part = n_tk = 0
    n_days = 0
    for f in sorted(glob.glob(f'{a.src}/*.jsonl.zst')):
        day = os.path.basename(f)[:10]
        if not (a.lo <= day <= a.hi): continue
        rows = []
        for line in dz.decompress(open(f, 'rb').read(), max_output_size=2 ** 31).decode().split('\n'):
            if not line: continue
            x = json.loads(line); n_in += 1
            title = x.get('headline') or ''
            m = PART.search(title)
            if m and int(m.group(1)) >= 2: n_part += 1; continue
            t = pd.Timestamp(x['receivedTime']).floor('s')
            tk = x.get('tickers') or []
            if isinstance(tk, str): tk = re.findall(r"'([^']+)'", tk)
            st = [{'name': s.upper()} for s in tk if s]
            n_tk += bool(st)
            sid = str(x['id'])
            if not HEX.match(sid):     # older items: a numeric id saved as '1.236627e+06' (precision lost, collides)
                sid = hashlib.sha1(f"{x['receivedTime']}|{title}|{x.get('source')}".encode()).hexdigest()
            rows.append(json.dumps(dict(
                id='nw' + sid[:40], author=WIRE.get(x.get('source'), x.get('source') or ''),
                created=t.strftime('%a, %d %b %Y %H:%M:%S +0000'), title=title, body=x.get('body') or '', stocks=st)))
            n_out += 1
        open(f'{a.out}/{day}.jsonl.zst', 'wb').write(cz.compress(('\n'.join(rows) + '\n').encode()))
        n_days += 1
    print(f'{n_in:,} NewsWare items {a.lo} → {a.hi}; {n_part:,} continuation chunks dropped; {n_out:,} written '
          f'({n_tk:,} ticker-tagged) into {n_days} day files under {a.out}')


if __name__ == '__main__':
    main()
