#!/usr/bin/env python3
r"""§36l — are the news shorts' release times EARLY? (user 2026-12-15, DTSS's first print 58 s after its release: "I wonder if this is a
sign that our entries might be too early in backtesting because the timestamps are inaccurate?") An early t0 shows as a reaction that
comes systematically LATE after it, even where the stock was trading before. Per trade of the reverse-split and offering books (both
eras; news_stop_maker.py's), from the 1 s bars: the first print after t0; the busiest second of t0 → +120 s (its share of that window's
\$); the pre-release print rate (1 s bars with trades per minute, the 30 min before) — the wait a quiet stock needs anyway.
    cd research && python3 scripts/news/news_onset_check.py > data/news/stop_maker/onset_check.md 2> logs/news_onset_check.log
"""
import io, contextlib, sys
sys.argv = sys.argv[:1]
import duckdb, numpy as np, pandas as pd
g = {}
with contextlib.redirect_stdout(io.StringIO()):
    exec(open('scripts/news/news_stop_maker.py').read().split("if MYCMD == 'build':")[0].replace("MYCMD = sys.argv[1]; ", ""), g)
T = g['books']()
con = duckdb.connect(); rows = []
for r in T.itertuples():
    t0 = int(r.t0)
    b = con.execute(f"select bucket, vwap, volume from read_parquet('data/intraday_1s_slim/{r.day}.parquet') where ticker = '{r.ticker}' "
                    f"and bucket >= {max(14400, t0 - 1800)} and bucket <= {t0 + 120} and volume > 0 order by bucket").df()
    pre = b[b.bucket < t0]; post = b[b.bucket >= t0]
    dv = post.vwap * post.volume
    rows.append(dict(book=r.book, era=r.era, sess=('pre' if t0 < 34200 else 'rth' if t0 < 57600 else 'post'),
                     rate=len(pre) / 30.0, first=(post.bucket.iloc[0] - t0) if len(post) else np.nan,
                     peak=(post.bucket.iloc[int(np.argmax(dv.values))] - t0) if len(post) else np.nan,
                     peak_share=(dv.max() / dv.sum()) if len(post) and dv.sum() > 0 else np.nan,
                     entry=r.t_in - r.t0))
D = pd.DataFrame(rows)
D['activity'] = pd.cut(D.rate, [-1, 0.5, 5, 30, 1e9], labels=['< 1 print / 2 min', '0.5-5 / min', '5-30 / min', '≥ 30 / min'])
print('# §36l Release times vs the tape: the first print and the busiest second after t0 (reverse split + offering, both eras)\n')
print('| era | pre-release activity | trades | first print after t0: median / p75 / p90 s | busiest second of t0 → +120 s: median / p75 s | '
      'its share of the window | simulated entry: median s |')
print('|---|---|---|---|---|---|---|')
for (e, a), x in D.groupby(['era', 'activity'], observed=True):
    q = lambda c, p: x[c].quantile(p)
    print(f'| {e} | {a} | {len(x)} | {q("first", .5):.0f} / {q("first", .75):.0f} / {q("first", .9):.0f} | {q("peak", .5):.0f} / {q("peak", .75):.0f} | '
          f'{x.peak_share.median():.0%} | {x.entry.median():.1f} |')
print('\nBy session (all eras):\n')
print('| session | trades | first print: median / p75 / p90 s | busiest second: median / p75 s |'); print('|---|---|---|---|')
for s_, x in D.groupby('sess'):
    print(f'| {s_} | {len(x)} | {x["first"].quantile(.5):.0f} / {x["first"].quantile(.75):.0f} / {x["first"].quantile(.9):.0f} | {x.peak.quantile(.5):.0f} / {x.peak.quantile(.75):.0f} |')
D.to_parquet('data/news/stop_maker/onset_check.parquet', index=False)
