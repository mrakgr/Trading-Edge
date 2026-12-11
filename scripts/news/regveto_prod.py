#!/usr/bin/env python3
r"""§27c — the REGISTRATION-STATEMENT VETO on the PRODUCTION book (user 2026-12-11: "those offering articles at the start of
yesterday ... they only need the metadata and we were looking into FlushFader entries within 1-3 day of their release").
§27 1b found it on the old reference book (37,243 trips): a registration statement (S-1 / F-1 / S-3 / F-3, + /A, MEF)
accepted ≤ 3 days before the entry — 619 trips, PF 1.148 vs 1.487, worse in 7/7 years. Here on the book the Oms trades,
SIZED, with the controls that sank the z10 / distance vetoes (S49ar follow-ups 5-6: the A3 multiplier had already priced them).

The book: V2-49 + the retail gate (data/flushfaderv2/rshare153_apply, 28,953 trades); r = ret_exit + 2 × \$0.001 / entry,
sr = r × multiplier, % eq = 15 × Σ sr. EDGAR: data/news/edgar_2020 (acceptance to the second, ET; a filing counts only if
accepted STRICTLY BEFORE the entry second — causal). Ticker → CIK as dilution_flag_ff.py (the issuer listed on the date).
Families: shelf = S-3 / F-3 (+ /A, MEF); ipo-style = S-1 / F-1 (+ /A, MEF); original vs amendment (/A).

    cd research && python3 scripts/news/regveto_prod.py > data/news/dilution/regveto_prod.md 2> logs/news_regveto_prod.log
"""
import glob, os
import numpy as np, pandas as pd

EDGAR = 'data/news/edgar_2020'
BOOK = 'data/flushfaderv2/rshare153_apply/flushfaderv2_reference_book.parquet'
WS = (1, 2, 3, 5, 7)

F = pd.concat(pd.read_parquet(p, columns=['cik', 'acceptance_utc', 'form']) for p in glob.glob(f'{EDGAR}/filings/*.parquet'))
F['acc'] = pd.to_datetime(F.acceptance_utc, utc=True).dt.tz_convert('America/New_York').dt.tz_localize(None)
form = F.form.fillna('')
reg = form.str.match(r'^(S-1|F-1|S-3|F-3)(/A|MEF)?$')
F = F[reg].assign(shelf=form[reg].str.match(r'^(S-3|F-3)'), amend=form[reg].str.endswith('/A'))[['cik', 'acc', 'form', 'shelf', 'amend']]

U = pd.read_parquet(f'{EDGAR}/universe.parquet')
U['delisted'] = pd.to_datetime(U.delisted, utc=True, errors='coerce').dt.tz_localize(None)
T = pd.read_parquet(BOOK)
T['trade_date'] = pd.to_datetime(T.trade_date)
T['key'] = np.arange(len(T))
T['entry_dt'] = T.trade_date + pd.to_timedelta(T.entry_sec, unit='s')
m = T[['key', 'symbol', 'trade_date']].merge(U[['ticker', 'cik', 'delisted']], left_on='symbol', right_on='ticker', how='left')
m = m[m.delisted.isna() | (m.delisted >= m.trade_date) | m.cik.isna()]
m = m.sort_values(['key', 'delisted'], na_position='last').drop_duplicates('key')
T = T.merge(m[['key', 'cik']], on='key', how='left')
T = T.sort_values('entry_dt').reset_index(drop=True)
for nm, f in [('reg', F), ('shelf', F[F.shelf]), ('ipo', F[~F.shelf]), ('orig', F[~F.amend]), ('amend', F[F.amend])]:
    x = pd.merge_asof(T[['key', 'cik', 'entry_dt']].dropna(subset=['cik']).astype({'cik': 'int64'}).sort_values('entry_dt'),
                      f[['cik', 'acc']].astype({'cik': 'int64'}).sort_values('acc'), left_on='entry_dt', right_on='acc', by='cik',
                      allow_exact_matches=False, direction='backward')
    x[f'age_{nm}'] = (x.entry_dt - x.acc).dt.total_seconds() / 86400
    T = T.merge(x[['key', f'age_{nm}']], on='key', how='left')
T['r'] = T.ret_exit + 2 * 0.001 / T.entry_px
T['sr'] = T.r * T.multiplier
T['year'] = T.trade_date.dt.year
N = len(T); eq0 = 15 * T.sr.sum()


def pf(x):
    x = np.asarray(x, float); w = x[x > 0].sum(); l = -x[x < 0].sum()
    return np.inf if l == 0 else w / l


print('# §27c — the registration-statement veto on the PRODUCTION book\n')
print(f'{N:,} trades {T.trade_date.min():%Y-%m-%d} → {T.trade_date.max():%Y-%m-%d}; mapped to a CIK {T.cik.notna().mean():.1%}; '
      f'EDGAR registrations {len(F):,} ({F.acc.min():%Y-%m-%d} → {F.acc.max():%Y-%m-%d}); book PF {pf(T.r):.3f}, sized {pf(T.sr):.3f}, '
      f'eq {eq0:.0f} %.\n')
rng = np.random.default_rng(20261211)
rows, yrs = [], []
for fam in ('reg', 'shelf', 'ipo', 'orig', 'amend'):
    for w in WS:
        fl = (T[f'age_{fam}'] <= w).values; k = int(fl.sum())
        if k == 0: continue
        null = np.array([pf(np.delete(T.r.values, rng.choice(N, k, replace=False))) for _ in range(500)])
        snull = np.array([pf(np.delete(T.sr.values, rng.choice(N, k, replace=False))) for _ in range(300)])
        g = T[fl].groupby('year')
        ypf = g.r.apply(pf); rest = T[~fl].groupby('year').r.apply(pf)
        rows.append(dict(family=fam, W=w, n=k, pct=k / N * 100, tickers=T.symbol[fl].nunique(), pf_flag=pf(T.r[fl]), pf_rest=pf(T.r[~fl]),
                         mean_flag_bp=T.r[fl].mean() * 1e4, spf_flag=pf(T.sr[fl]), spf_kept=pf(T.sr[~fl]), d_eq=-15 * T.sr[fl].sum(),
                         rand_pct=(null < pf(T.r[~fl])).mean() * 100, rand_pct_sized=(snull < pf(T.sr[~fl])).mean() * 100,
                         years_worse=f'{int((ypf < rest.reindex(ypf.index)).sum())}/{len(ypf)}'))
        if fam == 'reg' or w == 3:
            for y in sorted(T.year.unique()):
                d = T[(T.year == y) & fl]
                yrs.append(dict(rule=f'{fam} ≤ {w} d', year=y, cell=f'{pf(d.r):.2f} ({len(d)})' if len(d) else '—'))
print('## The vetoes (d_eq = % of equity gained by removing the flagged trades; rand = the kept PF\'s percentile among random removals of the same n)\n')
print(pd.DataFrame(rows).round(3).to_markdown(index=False), '\n')
print('## Flagged PF by year (n) — rest of the book: ' + ', '.join(f'{y} {pf(T.r[T.year == y]):.2f}' for y in sorted(T.year.unique())) + '\n')
print(pd.DataFrame(yrs).pivot(index='rule', columns='year', values='cell').to_markdown(), '\n')

# leave-one-out and the worst names for reg ≤ 3 d; the time of the entry relative to the filing
fl = T.age_reg <= 3
D = T[fl]
print('## reg ≤ 3 d — per year without its worst trade, and the worst names\n')
lo = []
for y, g in D.groupby('year'):
    w = g.nsmallest(3, 'r')
    lo.append(dict(year=y, n=len(g), pf=pf(g.r), pf_ex_worst=pf(g.drop(g.r.idxmin()).r), tickers=g.symbol.nunique(),
                   worst=', '.join(f'{a} {b:%m-%d} {c * 100:.0f}%' for a, b, c in zip(w.symbol, w.trade_date, w.r))))
print(pd.DataFrame(lo).round(3).to_markdown(index=False), '\n')
print('## reg ≤ 7 d by the filing\'s age (days before the entry)\n')
a7 = T[T.age_reg <= 7]
print(a7.groupby(pd.cut(a7.age_reg, [0, 0.5, 1, 2, 3, 5, 7])).apply(lambda g: pd.Series(dict(n=len(g), pf=pf(g.r), spf=pf(g.sr),
      d_eq=-15 * g.sr.sum())), include_groups=False).round(3).to_markdown(), '\n')
T[['symbol', 'trade_date', 'signal_sec', 'cik', 'r', 'sr', 'multiplier'] + [c for c in T.columns if c.startswith('age_')]]\
    .to_parquet('data/news/dilution/regveto_prod.parquet', index=False)
