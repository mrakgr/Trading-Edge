#!/usr/bin/env python3
r"""§34d — the CONVERSION-OPENING window of the delayed floating notes (user 2026-12-11: "check when conversion opens for the
delayed notes" / the video: "the stock sells off after the lockup expires"). Events: §33's floating convertibles labelled
conversion_start = after_a_period with conversion_start_days (median 180). The conversion date = the filing day + those
calendar days → the first trading day on/after it (T). Split-adjusted closes: the return over [T−20, T], [T, T+20], [T, T+60]
trading days, against the same windows of the matched no-event names of §33 (drift_lib's bands, measured on T−20).
    cd research && python3 scripts/news/edgar_convertible_window.py > data/news/edgar_llm/convertible_window.md
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
import drift_lib as DL

E = pd.read_parquet('data/news/edgar_llm/convertible_events.parquet')
E = E[(E.kind == 'floating') & (E.conversion_start == 'after_a_period') & E.conversion_start_days.between(20, 400)].copy()
print(f'# §34d — floating notes convertible only after a period: the window around the conversion date\n')
print(f'{len(E)} events; conversion_start_days median {E.conversion_start_days.median():.0f}.\n')
# the event "acc" for drift_lib = the trading day 20 before the conversion date (so r20 = [T−20, T], and r40 / r80 frame T+20 / T+60)
days = sorted(set(pd.read_parquet('data/news/edgar_llm/convertible_events.parquet').entry_day))      # only for the calendar bound
E['conv_date'] = pd.to_datetime(E.acc.dt.strftime('%Y-%m-%d')) + pd.to_timedelta(E.conversion_start_days, unit='D')
E = E[E.conv_date < pd.Timestamp('2026-11-20')]
print(f'{len(E)} with the conversion date inside the data.\n')
import duckdb
cal = sorted(duckdb.sql("select distinct regexp_extract(filename, '(\\d{4}-\\d{2}-\\d{2})', 1) d from read_parquet('data/news/pilot/stats/*.parquet', filename = true)").df().d)
cal = sorted(set(cal) | set(duckdb.sql("select distinct regexp_extract(filename, '(\\d{4}-\\d{2}-\\d{2})', 1) d from read_parquet('data/news/pr_study/stats/*.parquet', filename = true)").df().d))
iT = [int(np.searchsorted(cal, d.strftime('%Y-%m-%d'))) for d in E.conv_date]
E['acc'] = [pd.Timestamp(cal[max(i - 20, 0)] + ' 17:00', tz='America/New_York') - pd.Timedelta(days=1) for i in iT]   # entry close = T−20
DL.H = (20, 40, 80)
X = DL.add_drift(E[['ticker', 'acc', 'conversion_start_days', 'resale_registration_required']])
for a, b, nm in ((None, 20, '[T−20, T]'), (20, 40, '[T, T+20]'), (20, 80, '[T, T+60]')):
    if a is None: r, c = X.r20, X.c20
    else: r = (1 + X[f'r{b}']) / (1 + X[f'r{a}']) - 1; c = (1 + X[f'c{b}']) / (1 + X[f'c{a}']) - 1
    x = (r - c).dropna()
    print(f'- {nm}: n={r.notna().sum()} median return {r.median() * 100:+.1f}% (matched {c.median() * 100:+.1f}%), excess median {x.median() * 100:+.1f}%, down {(r < 0).mean() * 100:.0f}%')
