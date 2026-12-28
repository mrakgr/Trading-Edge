#!/usr/bin/env python3
r"""§49bv — D's EWMA from Massive's REST MINUTE bars vs our 1 s bars (2026-12-27, user: build D's EWMA in the backfill; the fallback
when the OMS did not run on D and its own 1 s bars are missing is Massive's minute aggregates by REST, if they are close enough).

D's EWMA (§49ax, the production formula): Σ v·vwap·2^(−(72000 − t)/1800) / Σ v·2^(…), over the bars in [09:30, 20:00) ET with v > 0.
  1 s:  t = the second's bucket (our slim corpus, `data/intraday_1s_slim/D.parquet`);
  1 m:  t = the minute's start + 30 s (the middle), vwap = Massive's `vw`, v = `v` (REST /v2/aggs/ticker/T/range/1/minute/D/D, adjusted=false);
        also t = the minute's start, to see that the choice does not matter.
The sample: DawnFader's legs (§49bp book, entry ≥ \$1) from 2023, one (ticker, day) each, D = the previous trading day of the corpus.
Reported: |m/s − 1|, and how often the gate (decision ≥ 1.10 × EWMA) flips.
    cd research && python3 scripts/news/dawnfader_ewma_minute.py > data/news/ah_spikers/dawnfader_ewma_minute.md 2> logs/news_dawnfader_ewma_minute.log"""
import glob, json, os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
import duckdb, numpy as np, pandas as pd

HL, FROM, TO = 1800.0, 34200, 72000
days = sorted(os.path.basename(f)[:10] for f in glob.glob('data/intraday_1s_slim/*.parquet'))
prev = {d: days[i - 1] for i, d in enumerate(days) if i > 0}

k = json.load(open(os.path.expanduser('~/.config/massive/credentials')))
KEY = k.get('api_key') or k.get('apiKey') or k.get('key') or next(v for v in k.values() if isinstance(v, str) and len(v) > 20)

def minute_bars(t, d):
    for host in ('api.massive.com', 'api.polygon.io'):
        u = f'https://{host}/v2/aggs/ticker/{t}/range/1/minute/{d}/{d}?adjusted=false&sort=asc&limit=50000&apiKey={KEY}'
        for attempt in range(4):
            try:
                return json.load(urllib.request.urlopen(u, timeout=60)).get('results', [])
            except Exception as e:
                last = e; time.sleep(1 + attempt)
    print(f'  {t} {d}: {last}', file=sys.stderr); return None

def ew(t, p, v):
    m = (t >= FROM) & (t < TO) & (v > 0) & (p > 0)
    if not m.any(): return np.nan
    w = v[m] * np.exp2(-(TO - t[m]) / HL)
    return float((w * p[m]).sum() / w.sum())

B = pd.read_parquet('data/news/ah_spikers/dawnfader_mae.parquet')
B = B[(B.e180 >= 1) & (B.day1 >= '2023-01-01')].drop_duplicates(['ticker', 'day1'])
B = B[B.day1.isin(prev)].copy(); B['D'] = B.day1.map(prev)
S = B.sample(min(600, len(B)), random_state=7).reset_index(drop=True)
print(f'{len(S)} (ticker, D) pairs sampled from {len(B):,}', file=sys.stderr)

# the 1 s EWMA, per D
s_ew = {}
con = duckdb.connect(); con.execute("SET memory_limit='3GB'")
for d, g in S.groupby('D'):
    T = con.execute(f"SELECT ticker, bucket, vwap, volume FROM read_parquet('data/intraday_1s_slim/{d}.parquet') WHERE ticker IN (SELECT unnest(?)) "
                    f"AND bucket >= {FROM} AND bucket < {TO}", [sorted(g.ticker.unique())]).df()
    for t, x in T.groupby('ticker'):
        s_ew[(t, d)] = ew(x.bucket.to_numpy(float), x.vwap.to_numpy(float), x.volume.to_numpy(float))

def job(r):
    R = minute_bars(r.ticker, r.D)
    if R is None: return (r.Index, np.nan, np.nan, -1)
    if not R: return (r.Index, np.nan, np.nan, 0)
    ts = pd.to_datetime([x['t'] for x in R], unit='ms', utc=True).tz_convert('America/New_York')
    sec = (ts.hour * 3600 + ts.minute * 60 + ts.second).to_numpy(float)
    p = np.array([x.get('vw', np.nan) for x in R], float); v = np.array([x.get('v', 0) for x in R], float)
    return (r.Index, ew(sec + 30, p, v), ew(sec, p, v), len(R))
with ThreadPoolExecutor(8) as ex:
    res = list(ex.map(job, S.itertuples()))
S['ew_s'] = [s_ew.get((t, d), np.nan) for t, d in zip(S.ticker, S.D)]
S['ew_m'] = np.nan; S['ew_m0'] = np.nan; S['nbars'] = 0
for i, a, b, n in res: S.loc[i, ['ew_m', 'ew_m0', 'nbars']] = (a, b, n)
S.to_parquet('data/news/ah_spikers/dawnfader_ewma_minute.parquet', index=False)

ok = S.ew_s.notna() & S.ew_m.notna()
x = S[ok].copy(); x['err'] = x.ew_m / x.ew_s - 1; x['err0'] = x.ew_m0 / x.ew_s - 1
x['ref_err'] = x.ewma / x.ew_s - 1 if 'ewma' in x else np.nan
a = x.err.abs()
print(f'# §49bv D\'s EWMA: Massive REST minute bars vs our 1 s bars\n\n{len(S)} DawnFader (ticker, D) pairs, entries from 2023; both EWMAs for {ok.sum()} '
      f'(1 s missing {S.ew_s.isna().sum()}, minute missing {S.ew_m.isna().sum()}, REST errors {(S.nbars < 0).sum()}).\n')
print('| | p50 | p90 | p99 | max | share within 0.5 % | within 1 % | within 2 % |\n|---|---|---|---|---|---|---|---|')
for nm, e in (('minute, t = the middle', x.err.abs()), ('minute, t = the start', x.err0.abs())):
    print(f'| {nm} | {100 * e.median():.2f} % | {100 * e.quantile(.9):.2f} % | {100 * e.quantile(.99):.2f} % | {100 * e.max():.1f} % | '
          f'{(e < .005).mean():.0%} | {(e < .01).mean():.0%} | {(e < .02).mean():.0%} |')
print(f'\nSigned bias (middle): median {100 * x.err.median():+.3f} %. Our 1 s EWMA vs the reference book\'s `ewma` column (a check of the formula): '
      f'median |diff| {100 * x.ref_err.abs().median():.3f} %, p99 {100 * x.ref_err.abs().quantile(.99):.3f} %.\n')
# the gate: decision price ≥ 1.10 × EWMA — how many legs flip, using the leg's own decision price (e180 as the proxy)
g_s = x.e180 >= 1.10 * x.ew_s; g_m = x.e180 >= 1.10 * x.ew_m
print(f'**The gate** (entry ≥ 1.10 × EWMA, on the sampled leg): it passes on the 1 s EWMA for {g_s.sum()} and on the minute EWMA for {g_m.sum()}; '
      f'{(g_s != g_m).sum()} flip ({(g_s != g_m).mean():.1%}).\n')
print('**The 10 largest differences:**\n')
print(x.assign(err_pct=100 * x.err).reindex(a.sort_values(ascending=False).index).head(10)[['ticker', 'D', 'ew_s', 'ew_m', 'err_pct', 'nbars']].round(4).to_markdown(index=False))
