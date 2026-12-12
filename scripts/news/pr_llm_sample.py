#!/usr/bin/env python3
"""News — the LLM fact-extraction PILOT input (2026-11-28): 500 small-name press releases, cleaned and masked.

Sample (fixed seed; stratified for the pilot, NOT for statistics): small names (prior-20-day ADV < \\$20M), one US ticker,
law-firm ads excluded — 150 big reactions (|30-min move| ≥ 10%), 100 offering headlines, the rest random; WFF 10-14 and
AMOD 10-21 always in (the offering-guard cases).
Text: html stripped; cut at the first boilerplate section past 25% of the text (About <company> / Forward-Looking
Statements / Safe Harbor / Contact); capped at 18,000 characters (~4.5k tokens).
MASKING (lookahead: the model must not recognise the company): the ticker → XYZ, the issuer's name (Massive's name, its
share-class words stripped, plus the name without the corporate suffix) → "the Company".

    cd research && python3 scripts/news/pr_llm_sample.py --out data/news/pr_llm/pilot_input.parquet
"""
import argparse, glob, html, json, os, re, sys
import numpy as np, pandas as pd, zstandard

sys.path.insert(0, 'scripts/news')
import pr_tape_report as R

# "About" is case-SENSITIVE (the section heading); the rest not (2026-11-28: a global (?i) cut at "about their …" mid-text)
CUT = re.compile(r'(\bAbout (the Company|XYZ)\b|\bAbout [A-Z][\w&.,\'’\-]*|(?i:forward[- ]looking statements?|'
                 r'safe harbor|cautionary (note|statement)|investor (relations )?contacts?:|media contacts?:|\bcontacts?:\s))')
CLASS = re.compile(r'(?i)\s+(class [a-z] )?(ordinary shares?|common stock|common shares?|american depositary shares?|'
                   r'depositary shares?|units?|ads|shares)\b.*$')
SUFFIX = re.compile(r'(?i)[,\s]+(inc\.?|incorporated|corp\.?|corporation|ltd\.?|limited|plc|n\.?v\.?|s\.?a\.?|ag|holdings?|'
                    r'group|co\.?|company|l\.?p\.?|llc)\.?$')


def clean(body):
    t = re.sub(r'<(script|style)[^>]*>.*?</\1>', ' ', body or '', flags=re.S | re.I)
    t = html.unescape(re.sub(r'<[^>]+>', ' ', t))
    return re.sub(r'\s+', ' ', t).strip()


EXCH = r'\(\s*(?:NASDAQ|Nasdaq|NYSE(?: American| Arca)?|AMEX|Cboe|OTC(?:QB|QX|\s?Markets)?|TSX(?:V|-V)?)\s*:\s*{tk}\b[^)]*\)'
DEFINED = re.compile(r'\s*\(\s*(?:the\s+)?["“]([^"”]{2,40})["”]')
# a first word too common to mask on its own (single words are masked case-sensitively, whole-word)
STOP = set('''global international american first united general national digital green energy health bio china
capital group holdings media technologies technology pacific golden new blue smart advanced applied quantum north south
east west world power solar life gold silver nova star alpha beta prime future next one data cloud network networks
medical pharma therapeutics bioscience biosciences sciences financial bank trust real estate fusion'''.split())


def names_from_text(t, ticker):
    """The issuer's name as the release writes it: the words before '(NASDAQ: TICKER)' and the short name it then defines
    ("Fusion Fuel"). 2026-11-28: Massive's listing name missed 'Fusion Fuel', 'SRx Health', 'Satellos', 'Baosheng'."""
    out = set()
    for m in re.finditer(r'((?:[A-Z][\w&.\'’\-]*,?\s){1,6})' + EXCH.format(tk=re.escape(ticker)), t):
        n = re.sub(r'^.*--\s*', '', m.group(1)).strip(' ,')                # drop a dateline "... (GLOBE NEWSWIRE) --"
        n = re.sub(r'^(?:The)\s+', '', n)
        if len(n) >= 3: out.add(n)
        short, prev = n, None
        while short != prev:
            prev, short = short, SUFFIX.sub('', short).strip(' ,')
        if len(short) >= 4: out.add(short)
        d = DEFINED.match(t, m.end())
        if d and d.group(1).lower() not in ('company', 'issuer', 'group', 'corporation'): out.add(d.group(1).strip())
    return out


def first_words(names):
    """Short forms: a distinctive first word (4+ letters, not in STOP; masked case-sensitively) and the first two words
    of a longer name ('SRx Health' of 'SRx Health Solutions, Inc.', 'TEN Holdings')."""
    out = set()
    for n in names:
        w = n.replace(',', '').split()
        if w and len(w[0]) >= 4 and w[0].isalpha() and w[0].lower() not in STOP: out.add(w[0])
        if len(w) >= 3 and w[0].lower() not in STOP: out.add(' '.join(w[:2]))
    return out


def names_for(name):
    if not isinstance(name, str) or not name: return []
    full = CLASS.sub('', name).strip(' ,')
    short, prev = full, None
    while short != prev:
        prev, short = short, SUFFIX.sub('', short).strip(' ,')
    return sorted({n for n in (full, short) if len(n) >= 4}, key=len, reverse=True)


def mask(t, ticker, names):
    for n in names:
        if ' ' in n:                                                     # a multi-word name: any case
            t = re.sub(re.escape(n) + r'(\'s|’s)?', 'the Company', t, flags=re.I)
        else:                                                            # one word: exact case, whole word
            t = re.sub(r'\b' + re.escape(n) + r'\b(\'s|’s)?', 'the Company', t)
    t = re.sub(r'\b' + re.escape(ticker) + r'\b', 'XYZ', t)
    return t


def body_cut(t):
    lo = int(len(t) * 0.25)
    m = CUT.search(t, lo)
    return t[:m.start()] if m else t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='data/news/pr_llm/pilot_input.parquet')
    ap.add_argument('--n', type=int, default=500)
    ap.add_argument('--maxchars', type=int, default=18000)
    # §36 (2026-12-13): the NewsWare history in Benzinga's shape — --study data/news/pr_study_nw --src data/news/nwbz/pr
    ap.add_argument('--study', default='data/news/pr_study')
    ap.add_argument('--src', default='data/news/benzinga/pr')
    ap.add_argument('--all', action='store_true', help='every small-name release (the full run), not the 500 pilot sample')
    # 2026-11-29: the liquid tiers too (upside follow-through is best at \$20-100M ADV) — --adv-min 20e6 --adv-max inf
    ap.add_argument('--adv-min', type=float, default=0)
    ap.add_argument('--adv-max', type=float, default=20e6)
    a = ap.parse_args()
    liq = R.liquidity()
    ev = R.load(a.study, liq)
    must = ev[((ev.ticker == 'WFF') & (ev.day == '2026-10-14')) | ((ev.ticker == 'AMOD') & (ev.day == '2026-10-21'))]
    must = must[must.title.str.contains('Offering')]          # taken BEFORE the size filter (both sat above \$20M ADV)
    ev = ev[(ev.adv20_prior >= a.adv_min) & (ev.adv20_prior < a.adv_max) & ~ev.ad].copy()
    off = ev.title.str.contains(r'(?i)registered direct|public offering|private placement|at[- ]the[- ]market|warrant inducement')
    rng = np.random.default_rng(20261128)
    pick = lambda d, k: d.iloc[rng.choice(len(d), size=min(k, len(d)), replace=False)]
    big = pick(ev[ev.post.abs() >= 0.10], 150)
    offs = pick(ev[off & ~ev.id.isin(big.id)], 100)
    rest = ev[~ev.id.isin(set(big.id) | set(offs.id) | set(must.id))]
    if a.all:
        s = pd.concat([must, ev] if a.adv_min == 0 else [ev]).drop_duplicates('id').sort_values(['day', 't0'])
        s['stratum'] = 'all'
    else:
        s = pd.concat([must, big, offs, pick(rest, a.n - len(must) - len(big) - len(offs))]).drop_duplicates('id')
        s['stratum'] = np.where(s.id.isin(must.id), 'guard', np.where(s.id.isin(big.id), 'big', np.where(s.id.isin(offs.id), 'offering', 'random')))
    uni = pd.read_parquet('data/news/edgar/universe.parquet')[['ticker', 'name']].drop_duplicates('ticker')
    s = s.merge(uni, on='ticker', how='left')

    want = set(s.id)
    bodies, dz = {}, zstandard.ZstdDecompressor()
    for f in sorted(glob.glob(f'{a.src}/*.jsonl.zst')):
        for line in dz.decompress(open(f, 'rb').read(), max_output_size=2 ** 31).decode().split('\n'):
            if not line: continue
            x = json.loads(line)
            if x['id'] in want: bodies[x['id']] = x.get('body') or ''
    rows = []
    for r in s.itertuples(index=False):
        raw = clean(bodies.get(r.id, ''))
        nm = set(names_for(r.name)) | names_from_text(raw, r.ticker)
        names = sorted(nm | first_words(nm), key=len, reverse=True)
        txt = mask(body_cut(raw), r.ticker, names)[:a.maxchars]
        rows.append(dict(id=r.id, ticker=r.ticker, day=r.day, t0=r.t0, sess=r.sess, stratum=r.stratum, post=r.post,
                         adv20_prior=r.adv20_prior, title_raw=r.title, title=mask(r.title, r.ticker, names), text=txt,
                         n_raw=len(raw), n_text=len(txt), names='|'.join(names)))
    out = pd.DataFrame(rows)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    out.to_parquet(a.out, index=False)
    print(f'{len(out)} releases -> {a.out}; strata {out.stratum.value_counts().to_dict()}')
    print(f'chars raw median {out.n_raw.median():.0f}, kept median {out.n_text.median():.0f}, p95 {out.n_text.quantile(.95):.0f}')
    leak = sum(bool(re.search(r'\b' + re.escape(t) + r'\b', x)) for t, x in zip(out.ticker, out.text))
    print(f'ticker still present in {leak} texts; empty texts {int((out.n_text == 0).sum())}')


if __name__ == '__main__':
    main()
