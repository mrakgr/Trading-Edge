#!/usr/bin/env python3
r"""GH-70 — EARNINGS-LED gaps in the decided opening shorts (2026-12-30, user: "One thing that we should test before we move on to the
production implementation is how positive setups like earnings-led breakouts behave. I think if the stock is gapping up on record earnings
we should likely avoid shorting it … a deeper review of this should be something we do").

GH-45/46's rule books (rvol to 09:25, production exits) rebuilt WITH the earnings gaps put back (the U0930 score fit unchanged: on the
no-earnings 2016–20 sample, as decided), every trade tagged:
  timing     today = an Item 2.02 8-K in (D−1 16:00, D 09:25] (the current exclusion); recent = the last one 1 / 2–5 / 6–20 sessions earlier
  content    the release behind today's gap (NewsWare 2023-09-08 … 2025-11-21, Benzinga to 2026-11-27; Haiku 5.5 event type + the earnings
             pass's facts): record revenue claimed, revenue growth YoY, guidance raised / lowered, gross margin up
  sales      the CAUSAL sales breakout (data/v2/quarterly_revenue, filed before D): the newest quarter's revenue / the max of the 4 before it
             − 1, and the days since the newest quarter was filed
  live tag   what the live filter sees (the news pipeline's event type + guidance) against the 8-K, for the recall question
PF − 1 · trades (· mean %) by era: 2016–20 / 2021 … 09-04 / held out 09-05 … (the content tags exist only from 2023-09).
    cd research && python3 scripts/equity/gaphv_earn_quality.py > data/equity/gaphv/earn_quality.md 2> logs/gaphv_earn_quality.log"""
import sys, glob, io, contextlib, numpy as np, pandas as pd
DOC = __doc__
sys.path.insert(0, 'scripts/equity')
src = open('scripts/equity/gaphv_open_timing.py').read().split("\nprint('# GH-47")[0].replace("if len(sys.argv) > 1 and sys.argv[1] == 'build':", "if False:")
with contextlib.redirect_stdout(io.StringIO()):
    exec(src)                                    # X (production exits, features, earn = the 8-K), rv_0925, W, pf, FE0

def rules_all(rv):
    """GH-45/46's rules; the U0930 score fit on the no-earnings sample as decided, then applied to every row (earnings included)."""
    U = X[(X.side == 'U0930') & (X[rv] >= 0.5)].dropna(subset=['pm_volat', 'pm_rate', 'pm_pos', rv]).copy()
    U['lrv'] = np.log(U[rv]); U['lvol'] = np.log(U.pm_volat.clip(lower=1)); U['rate'] = U.pm_rate; U['pos'] = U.pm_pos
    fit = W[0][1](U.dd) & ~U.earn
    lo, hi = U.r_prod[fit].quantile([0.01, 0.99]); cl = {f: U[f][fit].quantile([0.01, 0.99]).values for f in FE0}
    Zc = pd.DataFrame({f: U[f].clip(*cl[f]) for f in FE0}); Z = (Zc - Zc[fit].mean()) / Zc[fit].std()
    b, *_ = np.linalg.lstsq(np.column_stack([np.ones(fit.sum()), Z[fit].values]), U.r_prod[fit].clip(lo, hi).values, rcond=None)
    U['pred'] = b[0] + Z.values @ b[1:]
    D = X[(X.side == 'D0930') & (X[rv] >= 0.25)].dropna(subset=['pm_volat', 'pm_trend', rv]).copy()
    Bk = D[(D.pm_trend <= -0.0256) & (D.pm_volat >= 10.9)]
    cr = Bk[W[0][1](Bk.dd) & ~Bk.earn][rv].quantile(2 / 3)
    return U[U.pred >= 3], Bk[(Bk.pm_volat > 57) | (Bk[rv] > cr) | (Bk.pm_trend <= -0.058)]

u, d = rules_all('rv_0925')
B = pd.concat([u.assign(book='U0930'), d.assign(book='D0930')], ignore_index=True)
B['y'] = B.r_prod * 100 if B.r_prod.abs().max() < 5 else B.r_prod
B['era'] = np.select([B.dd <= '2020-12-31', B.dd <= '2026-09-04'], ['2016–20', '2021 … 09-04'], 'held out')
ERAS = ['2016–20', '2021 … 09-04', 'held out']

# --- timing: the most recent earlier 8-K (before today's window), in sessions
K = pd.read_parquet('data/options/pead/earnings_md500k.parquet', columns=['ticker', 'accept_et']).drop_duplicates(); K['accept_et'] = pd.to_datetime(K.accept_et)
cal = pd.Index(pd.to_datetime(days)); pos = {d_: i for i, d_ in enumerate(cal)}
def session_of(ts):                               # the session an 8-K belongs to: after 16:00 → the next session
    dd = ts.normalize(); i = cal.searchsorted(dd)
    if i < len(cal) and cal[i] == dd and ts.hour < 16: return i
    return cal.searchsorted(dd + pd.Timedelta(days=1))
K['sess'] = [session_of(t) for t in K.accept_et]
kd = {t: np.sort(g.sess.values) for t, g in K.groupby('ticker')}
def since(t, dd):
    a = kd.get(t); i = pos.get(dd)
    if a is None or i is None: return np.nan
    j = a[a < i]                                  # sessions strictly before D (today's own is the 'today' tag)
    return i - j[-1] if len(j) else np.nan
B['k_since'] = [since(t, pd.Timestamp(dd)) for t, dd in zip(B.ticker, B.dd)]
B['timing'] = np.where(B.earn, 'today (8-K: excluded now)', pd.cut(B.k_since, [0, 1, 5, 20, np.inf], labels=['1 session ago', '2–5 ago', '6–20 ago', '> 20 / none']).astype(str))
B.loc[B.timing == 'nan', 'timing'] = '> 20 / none'

# --- content: the releases (D−1 16:00, D 09:25], the news era only
R = []
for pre in ('nw_', ''):
    for liq in ('', '_liquid'):
        I = pd.read_parquet(f'data/news/pr_llm/{pre}full_input{liq}.parquet', columns=['id', 'ticker', 'day', 't0'])
        L = pd.concat([pd.read_parquet(p, columns=['id', 'event_type']) for p in sorted(glob.glob(f'data/news/pr_llm/{pre}full_haiku55{liq}/part_*.parquet'))])
        R.append(I.merge(L, on='id', how='left'))
R = pd.concat(R, ignore_index=True).drop_duplicates('id')
Fc = pd.concat([pd.read_parquet(f'data/news/pr_llm/{p}earnings_haiku55/facts.parquet') for p in ('nw_', '')]).drop_duplicates('id')
R = R.merge(Fc[['id', 'guidance', 'revenue', 'revenue_year_ago', 'revenue_growth_pct_stated', 'gross_margin_pct', 'gross_margin_pct_year_ago', 'record_revenue_claimed', 'period_type', 'currency']], on='id', how='left')
R['t0'] = pd.to_datetime(R.day.astype(str)) + pd.to_timedelta(R.t0, unit='s')   # t0 = seconds after midnight ET
EARN = {'earnings_results', 'guidance_or_preliminary_results'}
R['is_earn'] = R.event_type.isin(EARN) | R.guidance.isin(['raised', 'lowered'])
NEWS_LO, NEWS_HI = pd.Timestamp('2023-09-08'), pd.Timestamp('2026-11-27')
B['in_news'] = (B.dd >= NEWS_LO) & (B.dd <= NEWS_HI)
j = B.reset_index()[['index', 'ticker', 'lo', 'hi']].merge(R[R.is_earn], on='ticker')
j = j[(j.t0 > j.lo) & (j.t0 <= j.hi)]
g = j.groupby('index')
growth = np.where(j.revenue_growth_pct_stated.notna(), j.revenue_growth_pct_stated, 100 * (j.revenue / j.revenue_year_ago - 1))
j = j.assign(growth=growth, gm_up=(j.gross_margin_pct - j.gross_margin_pct_year_ago) > 0)
g = j.groupby('index')
C = pd.DataFrame({'news_earn': True, 'record': g.record_revenue_claimed.max().fillna(False).astype(bool),
                  'growth': g.growth.max(), 'raised': g.guidance.apply(lambda s: (s == 'raised').any()),
                  'lowered': g.guidance.apply(lambda s: (s == 'lowered').any()), 'gm_up': g.gm_up.max().fillna(False).astype(bool)})
B = B.join(C)
B['news_earn'] = B.news_earn.fillna(False).astype(bool)
for c in ('record', 'raised', 'lowered', 'gm_up'): B[c] = B[c].astype('boolean').fillna(False).astype(bool)

# --- the causal sales breakout
Q = pd.read_parquet('data/v2/quarterly_revenue.parquet').dropna(subset=['revenue', 'filing_date', 'period_end'])
Q['filing_date'] = pd.to_datetime(Q.filing_date); Q['period_end'] = pd.to_datetime(Q.period_end)
Q = Q.sort_values(['ticker', 'period_end']).drop_duplicates(['ticker', 'period_end'], keep='first')
qd = {t: (g_.filing_date.values, g_.period_end.values, g_.revenue.values) for t, g_ in Q.groupby('ticker')}
def brk(t, dd):
    q = qd.get(t)
    if q is None: return (np.nan, np.nan)
    fd, pe, rv = q; m = fd < np.datetime64(dd)
    if m.sum() < 5: return (np.nan, np.nan)
    pe_, rv_, fd_ = pe[m], rv[m], fd[m]; o = np.argsort(pe_); pe_, rv_, fd_ = pe_[o], rv_[o], fd_[o]
    if rv_[-5:-1].max() <= 0: return (np.nan, np.nan)
    return (100 * (rv_[-1] / rv_[-5:-1].max() - 1), (np.datetime64(dd) - fd_[-1]).astype('timedelta64[D]').astype(int))
bb = [brk(t, pd.Timestamp(dd)) for t, dd in zip(B.ticker, B.dd)]
B['sales_brk'] = [x[0] for x in bb]; B['sales_age'] = [x[1] for x in bb]

def cells(S):
    out = []
    for e in ERAS:
        x = S[S.era == e].y
        out.append(f'{pf(x.values) - 1:+.2f} · {len(x)} · {x.mean():+.2f}' if len(x) >= 5 else (f'({len(x)})' if len(x) else '—'))
    return ' | '.join(out)
def table(title, groups, note=''):
    print(f'### {title}\n' + (f'\n{note}\n' if note else ''))
    print('| | U0930: 2016–20 | 2021 … 09-04 | held out | D0930: 2016–20 | 2021 … 09-04 | held out |\n|---|---|---|---|---|---|---|')
    for lab, m in groups:
        print(f'| {lab} | {cells(B[m & (B.book == "U0930")])} | {cells(B[m & (B.book == "D0930")])} |')
    print()

print('# GH-70 — earnings-led gaps in the decided opening shorts\n')
print(DOC.split('\n\n')[0].split('\n', 1)[1].replace('\n', ' ') + '\n')
print('Cells: PF − 1 · trades · mean % (production exits). The decided books = the rows with no 8-K today.\n')
table('1. Timing of the earnings (the 8-K)', [(lab, B.timing == lab) for lab in ['today (8-K: excluded now)', '1 session ago', '2–5 ago', '6–20 ago', '> 20 / none']] + [('the decided book (no 8-K today)', ~B.earn)])
N = B.in_news
table('2. Today\'s earnings release by content (2023-09 … 2026-11; earnings gaps by the 8-K or the news label)',
      [('all earnings gaps', N & (B.earn | B.news_earn)),
       ('record revenue claimed', N & B.news_earn & B.record),
       ('revenue growth ≥ +50 %', N & B.news_earn & (B.growth >= 50)),
       ('revenue growth 0 … +50 %', N & B.news_earn & (B.growth >= 0) & (B.growth < 50)),
       ('revenue growth < 0', N & B.news_earn & (B.growth < 0)),
       ('guidance raised', N & B.news_earn & B.raised),
       ('guidance lowered', N & B.news_earn & B.lowered),
       ('gross margin up', N & B.news_earn & B.gm_up),
       ('none of record / ≥ +50 % / raised', N & B.news_earn & ~B.record & ~(B.growth >= 50) & ~B.raised),
       ('the decided book in the news era', N & ~B.earn)])
print('### 3. The live filter against the 8-K (the news era, rule-passing gaps)\n')
print('| | U0930 | D0930 |\n|---|---|---|')
for lab, m in (('8-K and news label', B.earn & B.news_earn), ('8-K only (the live filter misses it)', B.earn & ~B.news_earn),
               ('news label only (research kept it)', ~B.earn & B.news_earn)):
    print('| ' + lab + ' | ' + ' | '.join((lambda S: f'{len(S)} · PF − 1 {pf(S.y.values) - 1:+.2f} · {S.y.mean():+.2f} %')(B[N & m & (B.book == bk)]) for bk in ('U0930', 'D0930')) + ' |')
print()
B.loc[B.dd < '2025-03-01', ['sales_brk', 'sales_age']] = np.nan
SB = ~B.earn & B.sales_brk.notna()
table('4. The causal sales breakout (no 8-K today; newest quarter / max of the 4 before − 1; Massive\'s filing dates start 2025, so 2025-03 … only)',
      [('newest filed ≤ 10 days ago, ≥ +50 %', SB & (B.sales_age <= 10) & (B.sales_brk >= 50)),
       ('newest filed ≤ 10 days ago, +20 … +50 %', SB & (B.sales_age <= 10) & (B.sales_brk >= 20) & (B.sales_brk < 50)),
       ('newest filed ≤ 10 days ago, < +20 %', SB & (B.sales_age <= 10) & (B.sales_brk < 20)),
       ('filed 11–45 days ago, ≥ +20 %', SB & (B.sales_age > 10) & (B.sales_age <= 45) & (B.sales_brk >= 20)),
       ('filed 11–45 days ago, < +20 %', SB & (B.sales_age > 10) & (B.sales_age <= 45) & (B.sales_brk < 20)),
       ('older than 45 days, ≥ +20 %', SB & (B.sales_age > 45) & (B.sales_brk >= 20)),
       ('older than 45 days, < +20 %', SB & (B.sales_age > 45) & (B.sales_brk < 20)),
       ('no revenue history (no 8-K today, 2025-03 …)', ~B.earn & B.sales_brk.isna() & (B.dd >= '2025-03-01'))])
B[['ticker', 'd', 'book', 'y', 'era', 'earn', 'news_earn', 'record', 'growth', 'raised', 'lowered', 'gm_up', 'k_since', 'timing', 'sales_brk', 'sales_age']].to_parquet('data/equity/gaphv/earn_quality.parquet', index=False)
print(f'wrote data/equity/gaphv/earn_quality.parquet ({len(B):,} rows)', file=sys.stderr)
