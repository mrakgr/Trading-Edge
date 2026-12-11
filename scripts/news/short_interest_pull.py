#!/usr/bin/env python3
r"""FINRA short interest, all tickers, every settlement date in a range, from Massive (/stocks/v1/short-interest; one call per
settlement date returns every ticker; see the reference memory). → data/short_interest/si_<from>_<to>.parquet
(ticker, settlement_date, short_interest, avg_daily_volume, days_to_cover). FINRA settles on the 15th and the month's last
business day (≈ 24 a year); the dates are found by asking for each candidate day of the range.
    cd research && python3 scripts/news/short_interest_pull.py --from 2023-11-01 --to 2026-11-30
"""
import argparse, json, os, urllib.request
import pandas as pd

ap = argparse.ArgumentParser(); ap.add_argument('--from', dest='a', required=True); ap.add_argument('--to', dest='b', required=True)
a = ap.parse_args()
KEY = json.load(open(os.path.expanduser('~/.config/massive/credentials')))['massive_api_key']
os.makedirs('data/short_interest', exist_ok=True)
rows = []
for d in pd.bdate_range(a.a, a.b):
    if not (d.day in (13, 14, 15) or d.is_month_end or (d + pd.offsets.BDay(1)).month != d.month): continue
    url = f'https://api.polygon.io/stocks/v1/short-interest?settlement_date={d:%Y-%m-%d}&limit=50000&apiKey={KEY}'
    n = 0
    while url:
        r = json.load(urllib.request.urlopen(url, timeout=120))
        res = r.get('results') or []; rows += res; n += len(res)
        url = r.get('next_url'); url = url + f'&apiKey={KEY}' if url else None
    if n: print(f'{d:%Y-%m-%d}: {n} tickers', flush=True)
X = pd.DataFrame(rows)
X.to_parquet(f'data/short_interest/si_{a.a}_{a.b}.parquet', index=False)
print(len(X), X.settlement_date.nunique(), 'settlement dates')
