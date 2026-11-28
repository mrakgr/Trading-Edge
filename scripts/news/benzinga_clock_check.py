#!/usr/bin/env python3
"""Benzinga PR clock check (2026-11-28): every `created` carries "-0400", winter included. Is the wall-clock part ET?

For single-ticker releases out of regular hours, the share of the ticker's dollar volume in each minute from −90 to
+90 min around the release's WALL-CLOCK time (the label's hh:mm, read as ET). If the wall clock is ET, the volume spike
sits at minute 0 in winter as in summer; if "-0400" is literal, the winter spike sits at −60.

    cd research && python3 scripts/news/benzinga_clock_check.py > logs/news_benzinga_clock_check.log 2>&1
"""
import glob, json, os
import duckdb, numpy as np, pandas as pd, zstandard

W = 90 * 60
dz = zstandard.ZstdDecompressor()
rows = []
for f in sorted(glob.glob('data/news/benzinga/pr/*.jsonl.zst')):
    for line in dz.decompress(open(f, 'rb').read(), max_output_size=2**31).decode().split('\n'):
        if not line: continue
        x = json.loads(line)
        st = [s['name'] for s in (x.get('stocks') or []) if s.get('name')]
        if len(st) != 1: continue
        c = x['created']                                     # 'Mon, 23 Nov 2026 08:00:00 -0400'
        t = pd.to_datetime(c[5:-6], format='%d %b %Y %H:%M:%S')
        w = t.hour * 3600 + t.minute * 60 + t.second
        if not (4.5 * 3600 <= w <= 8 * 3600 or 16.5 * 3600 <= w <= 18.5 * 3600): continue
        rows.append((t.strftime('%Y-%m-%d'), st[0], w))
ev = pd.DataFrame(rows, columns=['day', 'ticker', 'w']).drop_duplicates()
ev['month'] = ev.day.str[:7]
winter = ev.day.between('2025-12-01', '2026-03-06') | ev.day.between('2026-11-02', '2026-12-31')
summer = ev.day.between('2026-03-16', '2026-10-30')
ev['season'] = np.where(winter, 'winter', np.where(summer, 'summer', 'skip'))
ev = ev[ev.season != 'skip']
print('events', ev.groupby('season').size().to_dict(), flush=True)
con = duckdb.connect(); con.sql("set memory_limit='4GB'")
prof = {s: np.zeros(181) for s in ('winter', 'summer')}; cnt = {s: 0 for s in prof}
for d, g in ev.groupby('day'):
    p = f'data/intraday_1s_slim/{d}.parquet'
    if not os.path.exists(p): continue
    con.register('e', g[['ticker', 'w', 'season']])
    r = con.sql(f"""select e.ticker, e.w, e.season, ((b.bucket - e.w + {W}) // 60)::int as m, sum(b.vwap * b.volume) as dv
                    from read_parquet('{p}') b join e on b.ticker = e.ticker
                    where b.bucket between e.w - {W} and e.w + {W} - 1 group by all""").df()
    for (tk, w, s), h in r.groupby(['ticker', 'w', 'season']):
        v = np.zeros(181); v[h.m.clip(0, 180).to_numpy()] = h.dv.to_numpy()
        if v.sum() <= 0: continue
        prof[s] += v / v.sum(); cnt[s] += 1
for s in prof:
    p = prof[s] / max(cnt[s], 1); top = np.argsort(p)[::-1][:5] - 90
    print(f'{s}: n={cnt[s]}; top minutes (offset from the wall clock): {list(top)}; share at -60 {p[30]:.4f}, '
          f'at 0 {p[90]:.4f}, at +1 {p[91]:.4f}, median {np.median(p):.4f}')
