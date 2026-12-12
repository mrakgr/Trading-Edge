#!/usr/bin/env python3
r"""SpringFlyer S18 — er20 and the NEW-HIGH condition measured FROM THE 20-SESSION LOW (user 2026-12-12, BYND 2026-10: "In order
to include trades like BYND, we should also try calculating the er20 from the 20d low. After that we should try calculating the
new high indicator from the 20d low as well. Instead of just looking at the 20d high, it might be worth tracking it from the
low."). BYND fell 79 → 15 (10-06 → 10-16) and then ran 15 → 190 in four sessions: from D−20 the path holds the whole down leg
(er20 low), from the 20-session low it is a straight line.

  erlow20     = (C_D − L20) / Σ |ΔC| from the day of L20 to D,  L20 = the lowest close of D−20 … D−1   (S17's erlow10 on 20)
  hi_low      = the highest close from the day after L20 to D−1 (−∞ when L20 is yesterday)
  newhigh_low = C_D ≥ hi_low  (a new high SINCE the 20-session low)    vs  SPEC v2's C_D ≥ the 19-session closing high
Closes = close × n (daily_episodes_causal); the frame and every other SPEC v2 condition unchanged (er10 > 0.9, 20-session close
range > 200 %, dv20_prior ≥ \$5M, raw \$2 floor, bad-print stub, phantom exclusion); the 10-day exact-session book (S17's
book_exact). Short returns in bp.
    cd research && python3 scripts/equity/springflyer_erlow20.py > data/equity/springflyer/erlow20.md 2> logs/springflyer_erlow20.log
"""
import numpy as np, pandas as pd, duckdb
import data_v2

FEAT = 'data/springflyer_daily_2026-10-30.parquet'
con = data_v2.attach(duckdb.connect(), 'main')
con.execute("SET memory_limit='6GB'; SET threads=8")
FRAME = "f.dv20_prior >= 5e6 AND f.close > 0.1 * f.prev_close AND f.atr20_prior > 0 AND f.rng20c_d > 2.0 AND (f.prev_close_raw >= 2 OR f.close >= 2)"
d = con.execute(f"""
WITH p AS (
  SELECT ticker, date, episode, close * n AS cn,
    MAX(close * n) OVER (w ROWS BETWEEN 19 PRECEDING AND 1 PRECEDING) AS hi20c,
    LIST(close * n) OVER (w ROWS BETWEEN 20 PRECEDING AND CURRENT ROW) AS c21
  FROM daily_episodes_causal WHERE date >= '2004-06-01'
  WINDOW w AS (PARTITION BY ticker, episode ORDER BY date))
SELECT f.ticker, f.date, f.yr, f.barnum, f.close, f.prev_close_raw, f.er10_signed, f.er20_signed, f.rng20c_d, f.r5, f.r10, p.cn, p.hi20c, p.c21
FROM read_parquet('{FEAT}') f JOIN p ON p.ticker = f.ticker AND p.date = f.date
WHERE {FRAME}
ORDER BY f.ticker, f.date""").df()
d['date'] = pd.to_datetime(d.date)


def from_low(c, w):
    c = np.asarray(c, float)[-(w + 1):]
    if len(c) < w + 1: return np.nan, np.nan, np.nan
    j = int(np.argmin(c[:-1])); path = np.abs(np.diff(c[j:])).sum()
    er = (c[-1] - c[j]) / path if path > 0 else np.nan
    hi = c[j + 1:-1].max() if j + 1 < len(c) - 1 else -np.inf
    return er, c[-1] >= hi, len(c) - 1 - j


x20 = [from_low(c, 20) for c in d.c21]; x10 = [from_low(c, 10) for c in d.c21]
d['erlow20'] = [a[0] for a in x20]; d['newhigh_low'] = [bool(a[1]) for a in x20]; d['low20_age'] = [a[2] for a in x20]
d['erlow10'] = [a[0] for a in x10]
d['newhigh20'] = d.cn >= d.hi20c
d = d.drop(columns=['c21'])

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
    return dict(trades=len(b), per_yr=len(b) / yrs, win=(r10 > 0).mean() * 100, mean10=r10.mean(), med10=r10.median(), sum10=r10.sum(),
                pf10=pf(r10), pf5=pf(r5), worst10=r10.min(), years_pf_below_1=f'{int((by < 1).sum())}/{len(by)}')


FP, FC = d.prev_close_raw >= 2, d.close >= 2       # BYND 2025-10-21: prev close \$1.47, close \$3.62 — the floor on D's own close is knowable at the close
E10, E20, N20, NL = (d.er10_signed > 0.9) & FP, d.er20_signed > 0.6, d.newhigh20, d.newhigh_low
RULES = [('SPEC v2: er10 > 0.9, er20 > 0.6, 20-d high', E10 & E20 & N20),
         ('erlow20 > 0.6 (for er20), 20-d high', E10 & (d.erlow20 > 0.6) & N20),
         ('erlow20 > 0.8, 20-d high', E10 & (d.erlow20 > 0.8) & N20),
         ('erlow20 > 0.9, 20-d high', E10 & (d.erlow20 > 0.9) & N20),
         ('er20 > 0.6, high since the 20-d low', E10 & E20 & NL),
         ('erlow20 > 0.6, high since the 20-d low', E10 & (d.erlow20 > 0.6) & NL),
         ('erlow20 > 0.8, high since the 20-d low', E10 & (d.erlow20 > 0.8) & NL),
         ('NEW vs v2: erlow20 > 0.6 & 20-d high, not er20 > 0.6', E10 & (d.erlow20 > 0.6) & N20 & ~E20),
         ('NEW vs v2: high since low (er20 > 0.6), not 20-d high', E10 & E20 & NL & ~N20),
         ('S17 erlow10 > 0.95 + erlow20 > 0.6 + high since low', (d.erlow10 > 0.95) & (d.erlow20 > 0.6) & NL & FP),
         # ALL from the low + the \$2 floor on D's close (BYND 2025-10-21)
         ('FROM LOW: erlow10 > 0.9, erlow20 > 0.6, 20-d high, close ≥ \$2', (d.erlow10 > 0.9) & (d.erlow20 > 0.6) & N20 & FC),
         ('FROM LOW: erlow10 > 0.9, erlow20 > 0.8, 20-d high, close ≥ \$2', (d.erlow10 > 0.9) & (d.erlow20 > 0.8) & N20 & FC),
         ('FROM LOW: erlow10 > 0.95, erlow20 > 0.8, 20-d high, close ≥ \$2', (d.erlow10 > 0.95) & (d.erlow20 > 0.8) & N20 & FC),
         ('FROM LOW: erlow10 > 0.9, erlow20 > 0.8, high since low, close ≥ \$2', (d.erlow10 > 0.9) & (d.erlow20 > 0.8) & NL & FC),
         ('SPEC v2 but the floor on D\'s close', (d.er10_signed > 0.9) & E20 & N20 & FC),
         ('NEW from-low signals (erlow10 > 0.9, erlow20 > 0.8, 20-d high, close ≥ \$2) not in SPEC v2',
          (d.erlow10 > 0.9) & (d.erlow20 > 0.8) & N20 & FC & ~(E10 & E20 & N20))]
print('# SpringFlyer S18 — er20 and the new high measured from the 20-session low\n')
print(f'{len(d):,} candidate days (frame + range > 200 % + a \\$2 floor on the prev close OR the close, no phantoms), {d.date.min().date()} → {d.date.max().date()}.\n')
rows = []
for since in ('2005-01-01', '2020-01-01'):
    s_ = d[d.date >= since]; yrs = (s_.date.max() - pd.Timestamp(since)).days / 365.25
    for nm, m in RULES:
        rows.append(dict(since=since[:4], rule=nm, signals=int(m[s_.index].sum()), **summ(book_exact(s_[m[s_.index]]), yrs)))
print('## The 10-day exact-session books (short bp)\n')
print(pd.DataFrame(rows).round(2).to_markdown(index=False), '\n')
print('## BYND, 2025-10-01 → 11-10 (candidate days)\n')
b = d[(d.ticker == 'BYND') & d.date.between('2025-10-01', '2025-11-10')]
print(b[['date', 'close', 'er10_signed', 'er20_signed', 'erlow20', 'low20_age', 'newhigh20', 'newhigh_low', 'rng20c_d', 'r5', 'r10']].round(3).to_markdown(index=False), '\n')
for nm, m in RULES:
    rows = d[m & (d.ticker == 'BYND') & d.date.between('2025-10-01', '2025-11-10')]
    print(f'- {nm}: BYND signals {", ".join(str(x.date()) for x in rows.date) or "none"}')
d.to_parquet('data/equity/springflyer/erlow20_candidates.parquet', index=False)
