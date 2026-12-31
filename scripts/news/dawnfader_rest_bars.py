#!/usr/bin/env python3
r"""§49bw — can REST v3 trades rebuild the research 1 s bars? (2026-12-27, user: "I'd rather you just get the trades data
from REST and build the 1s bars from that.")

The 2026-08-21 note said REST truncates `size` to an integer (19 % size 0), which made REST unusable for bars. The
endpoint now also returns `decimal_size` (a string). This rebuilds D's 09:30-20:00 1 s bars from REST with the bar rule
of TradingEdge.Orb/Bars.fs keepByMask (size > 0, price > 0, no marker 15/16; an open/close print 8/17/19/25 always; else
sip - participant <= 50 ms and none of the exclude set) and compares them bar by bar with data/intraday_1s_slim/D, and
D's EWMA (half-life 30 min, anchored at 20:00) with the corpus's.

    python3 scripts/news/dawnfader_rest_bars.py [--day 2026-12-23] [--n 40]
"""
import argparse, json, os, random, urllib.request, urllib.parse, time
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo
from datetime import datetime
import duckdb, numpy as np, pandas as pd

EXCL = {2, 7, 10, 13, 20, 21, 22, 29, 32, 52, 53}; OC = {17, 25, 19, 8}; MARK = {15, 16}
T0, T1, HL = 34200, 72000, 1800.0

def key():
    k = json.load(open(os.path.expanduser('~/.config/massive/credentials')))
    return k.get('api_key') or k.get('apiKey') or k.get('key') or next(v for v in k.values() if isinstance(v, str) and len(v) > 20)
KEY = key()

def get(url):
    for a in range(5):
        try:
            req = urllib.request.Request(url, headers={'Authorization': f'Bearer {KEY}'})
            return json.load(urllib.request.urlopen(req, timeout=120))
        except Exception as e:
            if a == 4: raise
            time.sleep(2 * (a + 1))

def rest_bars(t, day, base_ns):
    q = urllib.parse.urlencode({'timestamp.gte': base_ns + T0 * 10**9, 'timestamp.lt': base_ns + T1 * 10**9, 'limit': 50000, 'sort': 'timestamp', 'order': 'asc'})
    url = f'https://api.massive.com/v3/trades/{urllib.parse.quote(t)}?{q}'
    rows, pages = [], 0
    while url:
        j = get(url); pages += 1
        for r in j.get('results', []):
            c = set(r.get('conditions') or []); p = r['price']; s = float(r.get('decimal_size') or r['size'])
            sip, par = r.get('sip_timestamp', 0), r.get('participant_timestamp', 0)
            if not (s > 0 and p > 0) or c & MARK or r.get('correction') in (10, 12): continue   # no cancel record / corrected copy (2026-12-31)
            if not (c & OC or ((sip == 0 or par == 0 or sip - par <= 50_000_000) and not c & EXCL)): continue
            ts = sip if sip else par
            rows.append(((ts - base_ns) // 10**9, p * s, s))
        url = j.get('next_url')
    if not rows: return pd.DataFrame(columns=['bucket', 'vwap', 'volume', 'n']), pages
    d = pd.DataFrame(rows, columns=['bucket', 'pv', 'v']).groupby('bucket').agg(pv=('pv', 'sum'), volume=('v', 'sum'), n=('v', 'size')).reset_index()
    d['vwap'] = d.pv / d.volume
    return d[['bucket', 'vwap', 'volume', 'n']], pages

def ewma(b):
    b = b[(b.bucket >= T0) & (b.bucket < T1) & (b.volume > 0)]
    if b.empty: return np.nan
    w = b.volume * 2.0 ** (-(T1 - b.bucket) / HL)
    return float((w * b.vwap).sum() / w.sum())

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--day', default='2026-12-23'); ap.add_argument('--n', type=int, default=40)
    a = ap.parse_args()
    base_ns = int(datetime.fromisoformat(a.day).replace(tzinfo=ZoneInfo('America/New_York')).timestamp()) * 10**9
    C = duckdb.sql(f"SELECT ticker, bucket, vwap::DOUBLE vwap, volume::DOUBLE volume, trade_count n FROM 'data/intraday_1s_slim/{a.day}.parquet' WHERE bucket >= {T0} AND bucket < {T1}").df()
    cnt = C.groupby('ticker').size()
    random.seed(7)
    pick = random.sample(list(cnt[cnt >= 2000].index), a.n // 2) + random.sample(list(cnt[(cnt >= 20) & (cnt < 2000)].index), a.n - a.n // 2)
    with ThreadPoolExecutor(8) as ex: res = dict(zip(pick, ex.map(lambda t: rest_bars(t, a.day, base_ns), pick)))
    out = []
    for t in pick:
        R, pages = res[t]; K = C[C.ticker == t]
        m = K.merge(R, on='bucket', how='outer', suffixes=('_c', '_r'), indicator=True)
        both = m[m._merge == 'both']
        out.append(dict(ticker=t, bars_c=len(K), bars_r=len(R), only_c=int((m._merge == 'left_only').sum()), only_r=int((m._merge == 'right_only').sum()),
                        vol_c=K.volume.sum(), vol_r=R.volume.sum(), n_c=int(K.n.sum()), n_r=int(R.n.sum()),
                        vwap_maxrel=float((both.vwap_r / both.vwap_c - 1).abs().max()) if len(both) else np.nan,
                        vol_mismatch=int(((both.volume_r - both.volume_c).abs() > 1e-3 * both.volume_c.clip(lower=1)).sum()),
                        ewma_c=ewma(K), ewma_r=ewma(R), pages=pages))
    O = pd.DataFrame(out); O['ewma_rel'] = O.ewma_r / O.ewma_c - 1
    pd.set_option('display.width', 250)
    print(O.round(6).to_string(index=False))
    print(f"\nbars: corpus {O.bars_c.sum():,} REST {O.bars_r.sum():,}; only corpus {O.only_c.sum():,}, only REST {O.only_r.sum():,}; "
          f"volume-mismatched bars {O.vol_mismatch.sum():,}; trades {O.n_c.sum():,} vs {O.n_r.sum():,}; max |EWMA rel| {O.ewma_rel.abs().max():.2e}")
    O.to_parquet('data/news/ah_spikers/dawnfader_rest_bars.parquet', index=False)

main()
