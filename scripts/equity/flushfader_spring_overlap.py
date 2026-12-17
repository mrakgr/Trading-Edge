#!/usr/bin/env python3
r"""S49as (2026-12-17) — FlushFader on SPRINGFLYER CANDIDATES (user: "I think JEM should be one of our SpringFader [SpringFlyer]
candidates now. Much like WFF, these stocks only exist to rob the shareholders … Let's test first if the stock is one of the
SpringFlyer candidates whether FlushFader is profitable.").

SpringFlyer shorts a run-up at day D's close and holds 10 sessions. A FlushFader trip on day D whose ticker had a SpringFlyer
SIGNAL at one of the 10 closes before D (causal: known before D's open) is a dip bought against a stock SpringFlyer is short.
JEM: the from-the-low rule signalled at 2026-12-02's close; FlushFader bought it 12-03 (the losing day).
Signals: data/equity/springflyer/erlow20_candidates.parquet (the frame + range > 200 % + phantoms out; ends 2026-10-30):
  SPEC v2   er10 > 0.9 (prev close ≥ \$2), er20 > 0.6, a 20-session closing high      (live)
  FROM LOW  erlow10 > 0.9, erlow20 > 0.8, a 20-session closing high, D's close ≥ \$2  (S18, the SPEC v3 candidate; JEM's)
The book: the V2-49 production book with the retail gate (as S49ar follow-up 5): r raw, sr sized (A3), eq = 15 × Σ sr.
    cd research && python3 scripts/equity/flushfader_spring_overlap.py > data/equity/flushfader_spring_overlap.md 2> logs/flushfader_spring_overlap.log
"""
import duckdb, numpy as np, pandas as pd

def pf(x):
    x = np.asarray(x, float); w = x[x > 0].sum(); l = -x[x < 0].sum()
    return np.inf if l == 0 else w / l

B = pd.read_parquet('data/flushfaderv2/retail_gate_book.parquet')
B = B[B.rshare >= 0.153].reset_index(drop=True)
B['day'] = pd.to_datetime(B.trade_date)
C = pd.read_parquet('data/equity/springflyer/erlow20_candidates.parquet')
C['date'] = pd.to_datetime(C.date)
V2 = (C.er10_signed > 0.9) & (C.prev_close_raw >= 2) & (C.er20_signed > 0.6) & C.newhigh20
LOW = (C.erlow10 > 0.9) & (C.erlow20 > 0.8) & C.newhigh20 & (C.close >= 2)
# the trading sessions (to count 10 sessions back)
con = duckdb.connect('data/trading.db', read_only=True); con.execute("SET memory_limit='3GB'")
S = con.execute("select distinct date from daily_adjusted where date >= '2019-11-01' and ticker = 'SPY' order by 1").df().date
S = pd.to_datetime(S).reset_index(drop=True); pos = {d: i for i, d in enumerate(S)}
B = B[B.day.isin(pos)].reset_index(drop=True); B['si'] = B.day.map(pos)

def flag(mask, lookback=10):
    sig = C[mask & C.date.isin(pos)][['ticker', 'date']].copy(); sig['si'] = sig.date.map(pos)
    m = B[['symbol', 'si']].reset_index().merge(sig.rename(columns={'ticker': 'symbol', 'si': 'sig_si'}), on='symbol')
    m = m[(m.sig_si < m.si) & (m.sig_si >= m.si - lookback)]
    return B.index.isin(m['index'])

B['year'] = B.trade_date.str[:4]
rng = np.random.default_rng(7)
def summary(nm, f):
    x, k = B[f], B[~f]
    null = [pf(B.sr.drop(rng.choice(len(B), f.sum(), replace=False)).values) for _ in range(500)] if f.sum() else [np.nan]
    yrs = ' '.join(f'{pf(x[x.year == y].r):.2f}({(x.year == y).sum()})' for y in sorted(B.year.unique()))
    print(f'| {nm} | {f.sum()} | {pf(x.r):.2f} | {x.r.mean() * 1e4:+.0f} bp | {pf(x.sr):.2f} | {15 * x.sr.sum():+.1f} | {pf(k.sr):.3f} '
          f'| {(np.array(null) < pf(k.sr)).mean():.0%} | {yrs} |')

print('# S49as FlushFader on SpringFlyer candidates (the production book, V2-49 + retail gate, 2020-01 → 2026-08-21)\n')
print(f'{len(B):,} trips; raw PF {pf(B.r):.3f}, sized PF {pf(B.sr):.3f}, eq {15 * B.sr.sum():,.0f} %.\n')
print('| trips whose ticker had a SpringFlyer signal in the 10 sessions before | n | PF raw | mean | PF sized | eq of these (%) | sized PF of the rest | vs random removal | raw PF by year (n) |')
print('|---|---|---|---|---|---|---|---|---|')
for nm, m in (('SPEC v2 (live)', V2), ('FROM LOW (S18, JEM\'s rule)', LOW), ('either', V2 | LOW)):
    for lb in (10, 5, 2):
        summary(f'{nm}, {lb} sessions', flag(m, lb))
B['f_low'] = flag(LOW, 10); B['f_v2'] = flag(V2, 10)
x = B[B.f_low | B.f_v2]
print('\nThe flagged trips (either rule, 10 sessions), by the sessions since the signal and the signal time:\n')
B.loc[x.index].to_parquet('data/equity/flushfader_spring_overlap.parquet', index=False)
