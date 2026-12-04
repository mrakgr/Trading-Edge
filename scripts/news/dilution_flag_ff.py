#!/usr/bin/env python3
r"""Dilution awareness for FlushFader — do the trips in a stock with a recent offering filing lose? (2026-12-04)

Motivation: JEM 2026-12-03 — FlushFader bought the dips all day (−\$656 live) while the company's own filings priced it at
\$0.53–2.60 a share: a 424B4 on 11-13 (best-efforts units at \$2.60 + four \$0.24 warrants each) and a Reg S PIPE 6-K at
10:30 ET (67k shares at \$2 + 335k warrants at \$0.24). None of it went out on the PR wires; all of it was on EDGAR.

For each trip of the FlushFader reference book (data/equity/buildup/trips_ff_retail.parquet) the issuer's EDGAR filings
ACCEPTED BEFORE the entry second (acceptance time in ET, to the second — causal by construction) are looked up, by
category, over trailing windows of W calendar days:
  prosp   424B1 / 424B3 / 424B4 / 424B5 / 424B7   (a priced offering, a shelf takedown, a resale prospectus)
  effect  EFFECT                                  (a registration statement declared effective)
  reg     S-1 / F-1 / S-3 / F-3 (+ /A, MEF)       (an offering being registered)
  pipe    8-K or 8-K/A with item 3.02             (unregistered sale of equity: a PIPE, a warrant deal)
  sixk    6-K (any)                               (foreign issuers report PIPEs here, but also everything else)
  dil     prosp | effect | reg | pipe
Ticker → CIK: data/news/edgar*/universe.parquet (Massive's reference, active + delisted since the index start); a ticker
used by several issuers goes to the one listed on the trade date (not delisted before it, earliest delisting first).

Output (stdout, markdown): mapping coverage; per category × window: n flagged, share of trips, PF flagged / PF rest /
PF all (raw ret_exit and sized by `multiplier`); a year table and a random-removal control for the chosen flags.
    cd research && python3 scripts/news/dilution_flag_ff.py --edgar data/news/edgar > data/news/dilution/ff_2024.md \
        2> logs/news_dilution_flag_ff.log
"""
import argparse, glob, os
import numpy as np, pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument('--edgar', default='data/news/edgar')
ap.add_argument('--book', default='data/equity/buildup/trips_ff_retail.parquet')
ap.add_argument('--from', dest='frm', default=None, help='first trade date (default: the EDGAR index start)')
ap.add_argument('--windows', default='1,3,7,30,90')
ap.add_argument('--out', default='data/news/dilution/ff_trips_flags.parquet')
a = ap.parse_args()
W = [int(x) for x in a.windows.split(',')]

F = pd.concat(pd.read_parquet(p, columns=['cik', 'accession', 'acceptance_utc', 'form', 'items'])
              for p in glob.glob(os.path.join(a.edgar, 'filings', '*.parquet')))
F['acc'] = pd.to_datetime(F.acceptance_utc, utc=True).dt.tz_convert('America/New_York').dt.tz_localize(None)
start = F.acc.min().normalize() + pd.Timedelta(days=max(W))      # every window fully inside the index
frm = pd.Timestamp(a.frm) if a.frm else start
form = F.form.fillna('')
cat = pd.Series('', index=F.index)
cat[form.isin(['424B1', '424B3', '424B4', '424B5', '424B7'])] = 'prosp'
cat[form == 'EFFECT'] = 'effect'
cat[form.str.match(r'^(S-1|F-1|S-3|F-3)(/A|MEF)?$')] = 'reg'
cat[form.isin(['8-K', '8-K/A']) & F['items'].fillna('').str.contains('3.02', regex=False)] = 'pipe'
cat[form.isin(['6-K', '6-K/A'])] = 'sixk'
F = F.assign(cat=cat)[cat != ''][['cik', 'acc', 'cat']]

U = pd.read_parquet(os.path.join(a.edgar, 'universe.parquet'))
U['delisted'] = pd.to_datetime(U.delisted, utc=True, errors='coerce').dt.tz_localize(None)

T = pd.read_parquet(a.book)
T['trade_date'] = pd.to_datetime(T.trade_date)
T = T[T.trade_date >= frm].reset_index(drop=True)
T['entry_dt'] = T.trade_date + pd.to_timedelta(T.entry_sec, unit='s')
m = T[['key', 'symbol', 'trade_date']].merge(U[['ticker', 'cik', 'delisted']], left_on='symbol', right_on='ticker', how='left')
m = m[m.delisted.isna() | (m.delisted >= m.trade_date) | m.cik.isna()]
m = m.sort_values(['key', 'delisted'], na_position='last').drop_duplicates('key')
T = T.merge(m[['key', 'cik']], on='key', how='left')
print(f'# FlushFader × EDGAR dilution filings\n')
print(f'Book {a.book}: {len(T):,} trips from {frm:%Y-%m-%d} to {T.trade_date.max():%Y-%m-%d}; EDGAR index {a.edgar} '
      f'(acceptances {F.acc.min():%Y-%m-%d} → {F.acc.max():%Y-%m-%d}). Trips mapped to a CIK: {T.cik.notna().mean() * 100:.1f}%.\n')


def pf(r):
    g, l = r[r > 0].sum(), -r[r < 0].sum()
    return np.inf if l == 0 else g / l


# per trip: the latest filing of each category accepted strictly before the entry second → its age in days
T = T.sort_values('entry_dt').reset_index(drop=True)
for c in ['prosp', 'effect', 'reg', 'pipe', 'sixk']:
    f = F[F.cat == c].sort_values('acc')[['cik', 'acc']]
    x = pd.merge_asof(T[['key', 'cik', 'entry_dt']].dropna(subset=['cik']).astype({'cik': 'int64'}).sort_values('entry_dt'),
                      f.astype({'cik': 'int64'}), left_on='entry_dt', right_on='acc', by='cik',
                      allow_exact_matches=False, direction='backward')
    x['age'] = (x.entry_dt - x.acc).dt.total_seconds() / 86400
    T = T.merge(x[['key', 'age']].rename(columns={'age': f'age_{c}'}), on='key', how='left')
T['age_dil'] = T[[f'age_{c}' for c in ['prosp', 'effect', 'reg', 'pipe']]].min(axis=1)
T['r'] = T.ret_exit
T['rs'] = T.ret_exit * T.multiplier
T['gate'] = T.rshare_1200 >= 0.153                                # the production retail gate (V2-54)

rows = []
for book, B in [('all', T), ('retail-gated', T[T.gate])]:
    for c in ['dil', 'prosp', 'effect', 'reg', 'pipe', 'sixk']:
        for w in W:
            fl = B[f'age_{c}'] <= w
            rows.append(dict(book=book, cat=c, W=w, n_flag=int(fl.sum()), pct=fl.mean() * 100,
                             pf_flag=pf(B.r[fl]), pf_rest=pf(B.r[~fl]), pf_all=pf(B.r),
                             mean_flag=B.r[fl].mean() * 100, mean_rest=B.r[~fl].mean() * 100,
                             spf_flag=pf(B.rs[fl]), spf_rest=pf(B.rs[~fl]), spf_all=pf(B.rs)))
R = pd.DataFrame(rows)
for book in ['all', 'retail-gated']:
    print(f'## {book} trips — flagged = a filing of the category accepted within W days before the entry\n')
    print(R[R.book == book].drop(columns='book').round(3).to_markdown(index=False), '\n')

rng = np.random.default_rng(7)
for c, w in [('dil', 30), ('dil', 90), ('prosp', 30), ('prosp', 90), ('pipe', 30), ('sixk', 30)]:
    for book, B in [('all', T), ('retail-gated', T[T.gate])]:
        fl = (B[f'age_{c}'] <= w).values
        k = fl.sum()
        if k == 0: continue
        rest = pf(B.r[~fl]); r = B.r.values
        sims = np.array([pf(pd.Series(np.delete(r, rng.choice(len(r), k, replace=False)))) for _ in range(500)])
        print(f'- control {book} {c} ≤ {w} d: removing the {k} flagged trips → PF {pf(B.r):.3f} → {rest:.3f}; '
              f'removing {k} at random: median {np.median(sims):.3f}, p99 {np.quantile(sims, .99):.3f} '
              f'(flagged beats {(sims < rest).mean() * 100:.1f}% of random draws)')
print()
for c, w in [('dil', 30), ('dil', 90)]:
    B = T.assign(fl=T[f'age_{c}'] <= w, y=T.trade_date.dt.year)
    g = B.groupby('y').apply(lambda d: pd.Series(dict(n=len(d), n_flag=int(d.fl.sum()), pf_flag=pf(d.r[d.fl]),
                                                      pf_rest=pf(d.r[~d.fl]), pf_all=pf(d.r))), include_groups=False)
    print(f'### by year, {c} ≤ {w} d (all trips)\n'); print(g.round(3).to_markdown(), '\n')
os.makedirs(os.path.dirname(a.out), exist_ok=True)
T[['key', 'symbol', 'trade_date', 'entry_dt', 'cik', 'r', 'multiplier', 'gate'] + [c for c in T.columns if c.startswith('age_')]]\
    .to_parquet(a.out, index=False)
