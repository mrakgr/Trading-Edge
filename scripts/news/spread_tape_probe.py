#!/usr/bin/env python3
r"""Per-minute VOLUME and QUOTED SPREAD for one ticker and window, from the Massive REST quotes + trades (works for TODAY,
before the flat files exist). User 2026-12-11 (QXL): "if after 7:49 the bid/ask spread started to tighten up after the
volume started to pick up" — the SMB 'spread tightening in a bull move' idea.
    cd research && python3 scripts/news/spread_tape_probe.py --ticker QXL --day 2026-12-11 --start 07:40 --end 09:00
Spread = ask − bid of the NBBO, in bp of the mid; time-weighted within each minute (each quote weighted by how long it stood).
"""
import argparse, datetime, json, os, urllib.request, zoneinfo
import numpy as np, pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument('--ticker', required=True); ap.add_argument('--day', required=True)
ap.add_argument('--start', default='07:00'); ap.add_argument('--end', default='10:00')
ap.add_argument('--out', default='')
a = ap.parse_args()
NY = zoneinfo.ZoneInfo('America/New_York')
KEY = json.load(open(os.path.expanduser('~/.config/massive/credentials')))['massive_api_key']


def ns(hhmm):
    h, m = map(int, hhmm.split(':')); y, mo, d = map(int, a.day.split('-'))
    return int(datetime.datetime(y, mo, d, h, m, tzinfo=NY).timestamp() * 1e9)


def pull(kind):
    url = f'https://api.massive.com/v3/{kind}/{a.ticker}?timestamp.gte={ns(a.start)}&timestamp.lt={ns(a.end)}&limit=50000&sort=timestamp&order=asc'
    rows = []
    while url:
        d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={'Authorization': f'Bearer {KEY}'}), timeout=120))
        rows += d.get('results', []); url = d.get('next_url')
    return pd.DataFrame(rows)


Q, T = pull('quotes'), pull('trades')
Q['t'] = pd.to_datetime(Q.sip_timestamp, unit='ns', utc=True).dt.tz_convert(NY)
T['t'] = pd.to_datetime(T.sip_timestamp, unit='ns', utc=True).dt.tz_convert(NY)
Q = Q[(Q.bid_price > 0) & (Q.ask_price >= Q.bid_price)].copy()
Q['spread_bp'] = (Q.ask_price - Q.bid_price) / ((Q.ask_price + Q.bid_price) / 2) * 1e4
Q['dur'] = Q.t.shift(-1).sub(Q.t).dt.total_seconds().fillna(0).clip(upper=60)
Q['min'] = Q.t.dt.floor('min'); T['min'] = T.t.dt.floor('min')
T['dv'] = T.price * T['size']
q = Q.groupby('min').apply(lambda g: pd.Series(dict(
    spread_bp_tw=np.average(g.spread_bp, weights=g.dur) if g.dur.sum() > 0 else g.spread_bp.median(),
    spread_c=np.average(g.ask_price - g.bid_price, weights=g.dur) * 100 if g.dur.sum() > 0 else np.nan,
    quotes=len(g), bid_sz=g.bid_size.median(), ask_sz=g.ask_size.median())), include_groups=False)
t = T.groupby('min').agg(trades=('price', 'size'), shares=('size', 'sum'), dollars=('dv', 'sum'), lo=('price', 'min'), hi=('price', 'max'), last=('price', 'last'))
X = t.join(q, how='outer')
X.index = X.index.strftime('%H:%M')
if a.out: X.to_csv(a.out)
pd.set_option('display.width', 200)
print(X.round({'spread_bp_tw': 0, 'spread_c': 2, 'dollars': 0, 'bid_sz': 0, 'ask_sz': 0}).to_string())
