#!/usr/bin/env python3
r"""SpringFlyer S17 — er10 measured FROM THE CLOSING LOW (user 2026-12-11: "Instead of calculating the er10 from the last 10
days, I wonder if calculating it from the closing low of the last 10 days would have worked better instead? That would have
detected JEM more cleanly." JEM 2026-12-02: er10 0.886 missed the 0.9 knife by the 11-30 drop 3.20 → 1.85 two sessions
before; from that low the path is straight, erlow10 = 1.0).

  er10_signed (SPEC v2) = (C_D − C_{D−10}) / Σ |ΔC| over the 10 changes ending at D
  erlow10               = (C_D − L) / Σ |ΔC| from the day of L to D,  L = the lowest close of D−10 … D−1
  low_age               = sessions from L to D (1 = yesterday was the low: a one-day move, erlow10 = 1 trivially)
Closes = close × n (daily_episodes_causal, causal); every other SPEC v2 condition and the frame unchanged (er20 > 0.6,
20-session close range > 200 %, a new 20-session closing high, dv20_prior ≥ \$5M, raw \$2 floor, the bad-print stub, the
phantom-suspect exclusion); the 10-day exact-session book (springflyer_signals.py's mc=1 rule). Short returns in bp.

    cd research && python3 scripts/equity/springflyer_erlow.py > data/equity/springflyer/erlow.md 2> logs/springflyer_erlow.log
"""
import numpy as np, pandas as pd, duckdb
import data_v2

FEAT = 'data/springflyer_daily_2026-10-30.parquet'
con = data_v2.attach(duckdb.connect(), 'main')
con.execute("SET memory_limit='6GB'; SET threads=8")
FRAME = "f.dv20_prior >= 5e6 AND f.prev_close_raw >= 2 AND f.close > 0.1 * f.prev_close AND f.atr20_prior > 0"
REST = "f.er20_signed > 0.6 AND f.rng20c_d > 2.0 AND p.cn >= p.hi20c"
d = con.execute(f"""
WITH p AS (
  SELECT ticker, date, episode, close * n AS cn,
    MAX(close * n) OVER (w ROWS BETWEEN 19 PRECEDING AND 1 PRECEDING) AS hi20c,
    LIST(close * n) OVER (w ROWS BETWEEN 10 PRECEDING AND CURRENT ROW) AS c11,
    ROW_NUMBER() OVER w AS rn
  FROM daily_episodes_causal WHERE date >= '2004-06-01'
  WINDOW w AS (PARTITION BY ticker, episode ORDER BY date))
SELECT f.ticker, f.date, f.yr, f.barnum, f.close, f.dv20_prior, f.er10_signed, f.er20_signed, f.rng20c_d, f.chg20,
       f.r5, f.r10, f.mfe5, p.c11, p.rn, p.episode
FROM read_parquet('{FEAT}') f JOIN p ON p.ticker = f.ticker AND p.date = f.date
WHERE {FRAME} AND {REST}
ORDER BY f.ticker, f.date""").df()
d['date'] = pd.to_datetime(d.date)


def erlow(c):
    c = np.asarray(c, float)
    if len(c) < 11: return np.nan, np.nan
    j = int(np.argmin(c[:-1]))
    path = np.abs(np.diff(c[j:])).sum()
    return ((c[-1] - c[j]) / path if path > 0 else np.nan), len(c) - 1 - j


e = [erlow(c) for c in d.c11]
d['erlow10'] = [x[0] for x in e]; d['low_age'] = [x[1] for x in e]

# the phantom suspects (springflyer_signals.py's rule: a >= 3x one-day jump on < 3x median volume inside the 20 sessions)
con.register('sig', d[['ticker', 'date']])
ph = con.execute("""
WITH t AS (SELECT DISTINCT ticker FROM sig),
p AS (SELECT x.ticker, x.date, x.close * x.n / LAG(x.close * x.n) OVER w AS jump,
        x.volume / MEDIAN(x.volume) OVER (w ROWS BETWEEN 20 PRECEDING AND 1 PRECEDING) AS vol_rel,
        ROW_NUMBER() OVER w AS rn, x.episode
      FROM daily_episodes_causal x JOIN t USING (ticker) WHERE x.date >= '2004-06-01'
      WINDOW w AS (PARTITION BY x.ticker, x.episode ORDER BY x.date)),
s AS (SELECT sig.ticker, sig.date, p.rn, p.episode FROM sig JOIN p ON p.ticker = sig.ticker AND p.date = sig.date)
SELECT s.ticker, s.date, MAX(CASE WHEN (p.jump >= 3 OR p.jump <= 1.0 / 3) AND p.vol_rel < 3 THEN 1 ELSE 0 END) AS phantom
FROM s JOIN p ON p.ticker = s.ticker AND p.episode = s.episode AND p.rn BETWEEN s.rn - 19 AND s.rn
GROUP BY 1, 2""").df()
ph['date'] = pd.to_datetime(ph.date)
d = d.merge(ph, on=['ticker', 'date'], how='left')
d = d[~d.phantom.fillna(0).astype(bool)].reset_index(drop=True)


def pf(r):
    g, l = r[r > 0].sum(), -r[r < 0].sum()
    return g / l if l > 0 else float('inf')


def book_exact(s, k=10):
    keep = []
    for _, g in s.sort_values(['ticker', 'date']).groupby('ticker'):
        lb, ld = None, None
        for i, r in g.iterrows():
            same_ep = lb is not None and r.barnum > lb and (r.date - ld).days < 120
            if not same_ep or r.barnum >= lb + k:
                keep.append(i); lb, ld = r.barnum, r.date
    return s.loc[keep]


def summ(b, yrs):
    r10 = -b.r10.dropna(); r5 = -b.r5.dropna()
    by = b.assign(s10=-b.r10).groupby('yr').s10.apply(lambda x: pf(x.dropna()))
    return dict(trades=len(b), per_yr=len(b) / yrs, win=(r10 > 0).mean() * 100, mean10=r10.mean(), med10=r10.median(),
                pf10=pf(r10), pf5=pf(r5), worst10=r10.min(), years_pf_below_1=f'{int((by < 1).sum())}/{len(by)}')


print('# SpringFlyer S17 — er10 from the CLOSING LOW of the last 10 sessions\n')
print(f'{len(d):,} candidate days (SPEC v2 without er10, frame, no phantoms), {d.date.min().date()} → {d.date.max().date()}.\n')
rows = []
for since in ('2005-01-01', '2020-01-01'):
    s = d[d.date >= since]; yrs = (s.date.max() - pd.Timestamp(since)).days / 365.25
    for nm, m in [('SPEC v2: er10 > 0.9', s.er10_signed > 0.9), ('erlow10 > 0.9', s.erlow10 > 0.9),
                  ('erlow10 > 0.95', s.erlow10 > 0.95), ('erlow10 > 0.8', s.erlow10 > 0.8),
                  ('erlow10 > 0.9 & low_age ≥ 3', (s.erlow10 > 0.9) & (s.low_age >= 3)),
                  ('erlow10 > 0.9 & low_age ≤ 2', (s.erlow10 > 0.9) & (s.low_age <= 2)),
                  ('NEW: erlow10 > 0.9 & er10 ≤ 0.9', (s.erlow10 > 0.9) & (s.er10_signed <= 0.9)),
                  ('DROPPED: er10 > 0.9 & erlow10 ≤ 0.9', (s.er10_signed > 0.9) & (s.erlow10 <= 0.9)),
                  ('either', (s.er10_signed > 0.9) | (s.erlow10 > 0.9))]:
        rows.append(dict(since=since[:4], rule=nm, signals=int(m.sum()), **summ(book_exact(s[m]), yrs)))
print('## The 10-day exact-session books (short bp; years_pf_below_1 counts the years with a trade)\n')
print(pd.DataFrame(rows).round(2).to_markdown(index=False), '\n')
s = d[d.erlow10 > 0.9]
print('## erlow10 > 0.9 by the low\'s age (the book)\n')
b = book_exact(s)
print(b.groupby(pd.cut(b.low_age, [0, 1, 2, 4, 7, 10])).apply(lambda g: pd.Series(summ(g, 21.8)), include_groups=False).to_markdown(), '\n')
print('## The NEW signals (erlow10 > 0.9, er10 ≤ 0.9) — the book, by year\n')
nb = book_exact(d[(d.erlow10 > 0.9) & (d.er10_signed <= 0.9)])
print(nb.assign(s10=-nb.r10, s5=-nb.r5).groupby('yr').agg(n=('s10', 'size'), pf10=('s10', lambda x: pf(x.dropna())), pf5=('s5', lambda x: pf(x.dropna())),
                                                         med10=('s10', 'median'), worst=('s10', 'min')).round(2).to_markdown(), '\n')
print('## erlow10 vs er10 — the candidates\' joint distribution (count)\n')
print(pd.crosstab(pd.cut(d.er10_signed, [-1, 0.6, 0.8, 0.9, 1.01]), pd.cut(d.erlow10, [-1, 0.6, 0.8, 0.9, 0.95, 1.01])).to_markdown())
d.drop(columns=['c11']).to_parquet('data/equity/springflyer/erlow_candidates.parquet', index=False)
