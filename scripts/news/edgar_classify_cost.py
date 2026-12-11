# WHAT WOULD CLASSIFYING THE FILINGS COST? (user 2026-12-10: "we've never really looked into how much volume we need to go
# through on the SEC filings side" — the JEM case: the offering was EDGAR-only, a 6-K and a 424B4.)
#
# Over a sample of days of data/news/edgar/docs (the main document + every EX-99.* of the 8-K, 6-K and 424B1/3/4/5/7
# filings of listed issuers, 2026-05-18 -> 11-17): each filing's text (html stripped, entities decoded, whitespace
# collapsed), its length whole and capped as the press releases are (18,000 characters), and whether it trips a cheap
# offering keyword screen. Tokens ~ characters / 4 (Claude's tokenizer on English prose; checked against the press
# release batch's usage in news_results.md).
#
#   cd research && python3 scripts/news/edgar_classify_cost.py --every 6 > logs/news_edgar_classify_cost.log 2>&1
import argparse, glob, html, os, re
from multiprocessing import Pool
import pyarrow.parquet as pq

ap = argparse.ArgumentParser()
ap.add_argument('--docs', default='data/news/edgar/docs')
ap.add_argument('--every', type=int, default=6, help='every Nth filing day')
ap.add_argument('--cap', type=int, default=18000, help='characters sent per filing (the press releases: 18,000)')
ap.add_argument('--out', default='data/news/edgar/classify_cost.parquet')
a = ap.parse_args()

TAG = re.compile(r'<(script|style)[^>]*>.*?</\1>|<[^>]+>', re.S | re.I)
WS = re.compile(r'\s+')
# an offering's words: a priced deal, a placement, an ATM, a purchase agreement, warrants with terms
KW = re.compile(r'public offering|registered direct|private placement|securities purchase agreement|underwriting agreement|'
                r'placement agent|at[- ]the[- ]market|equity distribution agreement|sales agreement|pre-funded warrant|'
                r'offering price|purchase price of \$|gross proceeds|unit consists', re.I)

def text(b):
    s = b.decode('utf-8', 'replace') if isinstance(b, (bytes, bytearray)) else (b or '')
    return WS.sub(' ', html.unescape(TAG.sub(' ', s))).strip()

def day(d):
    rows = {}
    for p in sorted(glob.glob(os.path.join(d, '*.parquet'))):
        t = pq.read_table(p, columns=['accession', 'form', 'acceptance_utc', 'doc_type', 'seq', 'html'])
        for acc, form, ts, dt, seq, h in zip(*(t.column(c).to_pylist() for c in t.column_names)):
            if h is None: continue
            x = text(h)
            r = rows.setdefault(acc, {'accession': acc, 'form': form, 'acc_utc': ts, 'day': os.path.basename(d),
                                      'chars': 0, 'main_chars': 0, 'ndocs': 0, 'kw': False, 'parts': []})
            r['chars'] += len(x); r['ndocs'] += 1
            if not str(dt or '').upper().startswith('EX-'): r['main_chars'] += len(x)
            r['parts'].append((str(seq or ''), x))
    out = []
    for r in rows.values():
        # what would be sent: the documents in filing order, joined and capped
        joined = ' '.join(x for _, x in sorted(r.pop('parts'), key=lambda p: (len(p[0]), p[0])))
        r['sent_chars'] = min(len(joined), a.cap)
        r['kw'] = bool(KW.search(joined[:a.cap]))
        r['kw_any'] = bool(KW.search(joined))
        out.append(r)
    return out

if __name__ == '__main__':
    days = sorted(glob.glob(os.path.join(a.docs, '*')))[::a.every]
    print(f'{len(days)} sample days of {len(glob.glob(os.path.join(a.docs, "*")))}', flush=True)
    rows = []
    with Pool(6) as pool:
        for i, r in enumerate(pool.imap_unordered(day, days)):
            rows += r; print(f'  {i + 1}/{len(days)} days, {len(rows)} filings', flush=True)
    import pandas as pd
    df = pd.DataFrame(rows); df.to_parquet(a.out)
    n_days = len(days)
    g = df.groupby('form').agg(n=('accession', 'size'), med_chars=('chars', 'median'), p90_chars=('chars', lambda s: s.quantile(.9)),
                               sent_mean=('sent_chars', 'mean'), kw=('kw', 'mean'), kw_any=('kw_any', 'mean'))
    g['per_day'] = g.n / n_days
    print(g.sort_values('n', ascending=False).round(2).to_string())
    print(f'\nper day: {len(df) / n_days:.0f} filings; mean sent {df.sent_chars.mean():.0f} chars; '
          f'keyword screen passes {df.kw.mean():.1%} ({df.kw.sum() / n_days:.0f}/day)')
