#!/usr/bin/env python3
"""News — the FILING fact-extraction input (2026-12-10): every 8-K, 6-K and 424B1/3/4/5/7 (+ /A) of data/news/edgar/docs
(listed issuers, 2026-05-18 -> 11-17), cleaned and masked like the press releases (pr_llm_sample.py), one row a filing.

The text sent: the main document, then the EX-99.* exhibits in filing order, capped at 18,000 characters (the press
releases' cap). Cuts, so the cap is spent on content:
  8-K   the cover page (check boxes, the 12(b) table, the emerging-growth box) up to the first "Item N.NN";
        the main document's SIGNATURES block and anything after it
  6-K   the cover page up to the "Form 20-F … Form 40-F" check box
  EX-99 the release's boilerplate tail, as a press release (About … / forward-looking statements / contacts, past 25%)
  424B  nothing: the cover page carries the price, the shares and the warrants
Masking (the model must not recognise the company): every ticker of the CIK -> XYZ; the SEC name and the listing names
(share-class words and corporate suffixes stripped, distinctive first words) -> "the Company".
The message's header line: the form and, for an 8-K, its item numbers (the filings index).

    cd research && python3 scripts/news/edgar_llm_input.py > logs/news_edgar_llm_input.log 2>&1
"""
import argparse, glob, os, re, sys
from multiprocessing import Pool
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pr_llm_sample import clean, names_for, first_words, mask, body_cut

ap = argparse.ArgumentParser()
ap.add_argument('--edgar', default='data/news/edgar')
ap.add_argument('--out', default='data/news/edgar_llm/input.parquet')
ap.add_argument('--maxchars', type=int, default=18000)
ap.add_argument('--workers', type=int, default=6)
ap.add_argument('--from', dest='lo', default='', help='first filing day (docs/<day>)')
ap.add_argument('--to', dest='hi', default='9999', help='last filing day')
ap.add_argument('--head', type=int, default=12000, help='a filing longer than --maxchars: its first --head characters + excerpts')
a = ap.parse_args()

ITEM = re.compile(r'\bItem\s*\d\.\d{2}\b', re.I)
SIG = re.compile(r'\bSIGNATURES?\b')
F40 = re.compile(r'Form\s*40-F', re.I)
# the cover's remaining check boxes ("Indicate by check mark if the registrant is submitting the Form 6-K in paper …: ☐")
CHECK = re.compile(r'Indicate by check mark[^:]{0,300}:?\s*[☐☒xX□■þ¨]?\s*', re.I)
# a multi-word name is masked without a closing word boundary (pr_llm_sample.mask): "the Companyoration" -> "the Company"
GLUED = re.compile(r'\bthe Company[a-z]+')
# v2 2026-12-10 — THE SUPPLY TERMS sit deep in a long prospectus (JEM's 424B4: "will be immediately exercisable",
# "cashless exercise", "freely tradable" at 40k-300k of 389k characters, past the 18k cap): a filing longer than the cap
# sends its first --head characters + windows around these phrases (≤ 2 per phrase, in this priority, to the cap)
SUPPLY = [re.compile(p, re.I) for p in (
    r'(immediately|upon issuance) exercisable|exercisable (immediately|upon issuance|beginning|commencing|on or after|at any time)',
    r'alternative cashless|zero[- ](cash|price)[- ]exercise|cashless exercise',
    r'freely trad(e)?able',
    r'registration rights|resale registration|register (the )?(re)?sale',
    r'Regulation S\b|Section 4\(a\)\(2\)|restricted securities',
    r'outstanding (immediately )?(before|after|prior to) (this|the) offering|shares outstanding as of',
    r'reset|anti-dilution|price protection|ratchet',
    r'pre-funded warrants? (to purchase|exercisable)',
    r'(public )?offering price of|purchase price of \$')]

ISS = pd.concat(pd.read_parquet(f, columns=['cik', 'sec_name', 'sec_tickers']) for f in glob.glob(f'{a.edgar}/issuers/*.parquet'))
UNI = pd.read_parquet(f'{a.edgar}/universe.parquet')
NAMES, TICKERS = {}, {}
for cik, g in UNI.groupby('cik'):
    TICKERS[cik] = sorted(set(g.ticker), key=len, reverse=True)
    NAMES[cik] = set(n for nm in g.name for n in names_for(nm))
for r in ISS.itertuples():
    NAMES.setdefault(r.cik, set()).update(names_for(r.sec_name))
    for t in str(r.sec_tickers or '').replace(',', ' ').split():
        if t not in TICKERS.setdefault(r.cik, []): TICKERS[r.cik].append(t)


def cut_main(form, t):
    f = form.upper()
    if f.startswith('8-K'):
        m = ITEM.search(t)
        if m: t = t[m.start():]
        s = SIG.search(t, 200)
        if s: t = t[:s.start()]
    elif f.startswith('6-K'):
        m = None
        for m in F40.finditer(t[:8000]): pass
        if m: t = t[m.end():].lstrip(' ☐☒xX□■þ¨')
        t = CHECK.sub('', t)
    return t


def day(d):
    t = pd.concat(pd.read_parquet(p, columns=['cik', 'accession', 'form', 'filing_date', 'acceptance_utc', 'seq', 'doc_type', 'html'])
                  for p in sorted(glob.glob(os.path.join(d, '*.parquet'))))
    out = []
    for acc, g in t.groupby('accession', sort=False):
        g = g[g.html.notna()]
        if g.empty: continue
        form, cik = g.form.iloc[0], int(g.cik.iloc[0])
        main = g[~g.doc_type.fillna('').str.upper().str.startswith('EX-')]
        ex = g[g.doc_type.fillna('').str.upper().str.startswith('EX-')]
        seqkey = lambda s: (len(str(s)), str(s))
        parts, n_raw = [], 0
        for h in main.sort_values('seq', key=lambda s: s.map(seqkey)).html:
            x = clean(h.decode('utf-8', 'replace') if isinstance(h, (bytes, bytearray)) else h); n_raw += len(x)
            parts.append(cut_main(form, x))
        for h in ex.sort_values('seq', key=lambda s: s.map(seqkey)).html:
            x = clean(h.decode('utf-8', 'replace') if isinstance(h, (bytes, bytearray)) else h); n_raw += len(x)
            parts.append(body_cut(x))
        raw = ' '.join(p for p in parts if p)
        if len(raw) > a.maxchars:
            head, rest, wins, used = raw[:a.head], raw[a.head:], [], a.head
            for pat in SUPPLY:
                for m in list(pat.finditer(rest))[:2]:
                    lo, hi = max(0, m.start() - 300), min(len(rest), m.end() + 700)
                    if any(lo < h and hi > l for l, h in wins) or used + (hi - lo) > a.maxchars - 40: continue
                    wins.append((lo, hi)); used += hi - lo + 5
            raw = head + (' [...] EXCERPTS: ' + ' … '.join(rest[l:h] for l, h in sorted(wins)) if wins else '')
        tks = TICKERS.get(cik, [])
        nm = NAMES.get(cik, set())
        names = sorted(nm | first_words(nm), key=len, reverse=True)
        txt = raw[:a.maxchars * 2]                     # mask a margin past the cap (masking shortens a little), then cap
        for tk in tks:
            txt = mask(txt, tk, names)
        txt = GLUED.sub('the Company', txt)
        out.append(dict(id=acc, cik=cik, tickers='|'.join(tks), form=form, filing_date=g.filing_date.iloc[0],
                        acceptance_utc=g.acceptance_utc.iloc[0], ndocs=len(g), n_raw=n_raw, text=txt[:a.maxchars]))
    return out


if __name__ == '__main__':
    days = [d for d in sorted(glob.glob(f'{a.edgar}/docs/*')) if a.lo <= os.path.basename(d) <= a.hi]
    print(f'{len(days)} filing days', flush=True)
    rows = []
    with Pool(a.workers) as pool:
        for i, r in enumerate(pool.imap_unordered(day, days)):
            rows += r
            if (i + 1) % 10 == 0 or i + 1 == len(days): print(f'  {i + 1}/{len(days)} days, {len(rows)} filings', flush=True)
    d = pd.DataFrame(rows)
    idx = pd.concat(pd.read_parquet(f, columns=['accession', 'items']) for f in glob.glob(f'{a.edgar}/filings/*.parquet'))
    d = d.merge(idx.drop_duplicates('accession').rename(columns={'accession': 'id'}), on='id', how='left')
    d['title'] = [f'Form {f}' + (f', items {i}' if isinstance(i, str) and i else '') for f, i in zip(d.form, d['items'])]
    d['n_text'] = d.text.str.len()
    d = d.sort_values('acceptance_utc').reset_index(drop=True)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    d.to_parquet(a.out, index=False)
    print(f'{len(d)} filings -> {a.out}; forms {d.form.value_counts().to_dict()}')
    print(f'chars raw median {d.n_raw.median():.0f}, sent median {d.n_text.median():.0f}, mean {d.n_text.mean():.0f}; '
          f'empty {int((d.n_text < 200).sum())} (< 200 chars); no ticker {int((d.tickers == "").sum())}')
    leak = sum(any(re.search(r'\b' + re.escape(t) + r'\b', x) for t in tk.split('|') if len(t) >= 3)
               for tk, x in zip(d.tickers, d.text) if tk)
    print(f'a ticker (3+ letters) still present in {leak} texts')
