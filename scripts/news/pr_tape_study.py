#!/usr/bin/env python3
"""News — Benzinga press releases × the 1s tape: is the reaction capturable, or too fast? (2026-11-28)

One pass per trading day D over `data/intraday_1s_slim/<D>.parquet` (raw prices, 04:00–20:00 ET, bucket = seconds since
00:00 ET). Outputs under <out>/:

  events/<D>.parquet  one row per (release, US ticker) whose first tradable second falls on D:
                        p_<h>      the last print before t0 + h, h = −1 h … +1 h (h = 0: the last print before release);
                        f_<L>      THE FILL MODEL (user rule 2026-11-21): the VWAP of the first \\$5k traded from t0 + L on,
                                   L = 0, 1, 2, 5, 10, 30, 60, 120, 300 (entries) and 900, 1800, 3600 (exits);
                        w_<L>      seconds from t0 + L until that \\$5k had traded (NaN: not within the loaded window);
                        dv_<a>_<b> dollar volume in [t0 + a, t0 + b); hi/lo after t0; age0; first_after.
  stats/<D>.parquet   per ticker: first/open/close/last price, dollar volume pre/regular/post (liquidity buckets).

Release time t0: Benzinga `created`, a FIXED "-0400" offset all year — parsed as an instant and converted to ET (the
wall clock read as ET is an hour late in winter; see benzinga_clock_check.py). ~90% of stamps are whole minutes.
Session-time axis as in edgar_tape_pilot.py: D−1's after-hours map onto [0, 4 h) before D's 04:00, and a release while
the tape is dark (20:00–04:00, weekends, holidays) gets t0 = 04:00 of the next trading day, `overnight = True`.
`--placebo-lag N`: D's events measured on the tape of the trading day N days earlier (same ticker, same clock time).

    cd research && python3 scripts/news/pr_tape_study.py > logs/news_pr_tape_study.log 2>&1; echo "exit $?" >> logs/news_pr_tape_study.log
"""
import argparse, glob, json, os, sys, time
import duckdb, numpy as np, pandas as pd, zstandard

PRE0, RTH0, RTH1, POST1 = 14400, 34200, 57600, 72000
OFFS = [-3600, -1800, -600, -300, -60, -10, 0, 1, 2, 5, 10, 30, 60, 120, 300, 600, 900, 1800, 3600]
FILLS = [0, 1, 2, 5, 10, 30, 60, 120, 300, 900, 1800, 3600]
DVW = [(-3600, -300), (-300, -60), (-60, 0), (0, 10), (10, 60), (60, 300), (300, 1800), (1800, 3600)]
FILL_USD, TAIL = 5000.0, 1800            # the fill size; the window extends this far past t0 + 1 h for the exit fill
TAPE = 'data/intraday_1s_slim'


def oname(h): return f'm{-h}' if h < 0 else str(h)


def load_releases(src):
    dz, rows = zstandard.ZstdDecompressor(), []
    for f in sorted(glob.glob(f'{src}/*.jsonl.zst')):
        for line in dz.decompress(open(f, 'rb').read(), max_output_size=2 ** 31).decode().split('\n'):
            if not line: continue
            x = json.loads(line)
            st = sorted({s['name'] for s in (x.get('stocks') or []) if s.get('name') and ':' not in s['name']})
            for t in st:
                rows.append((x['id'], x['created'], x.get('author', ''), x.get('title', ''), t, len(st)))
    ev = pd.DataFrame(rows, columns=['id', 'created', 'wire', 'title', 'ticker', 'n_tickers']).drop_duplicates(['id', 'ticker'])
    ev['t_utc'] = pd.to_datetime(ev.created, format='%a, %d %b %Y %H:%M:%S %z', utc=True)
    return ev.drop(columns=['created'])


def place(ev, days):
    """Trading day + session-time t0 for each release (the edgar_tape_pilot.py rule)."""
    et = ev.t_utc.dt.tz_convert('America/New_York')
    ev['t_et'] = et.dt.tz_localize(None)
    sec = (et.dt.hour * 3600 + et.dt.minute * 60 + et.dt.second).to_numpy()
    date = et.dt.strftime('%Y-%m-%d').to_numpy()
    td, tdset = np.array(sorted(days)), set(days)
    on_day = np.array([d in tdset for d in date]) & (sec >= PRE0) & (sec < POST1)
    nxt_ge = td[np.minimum(np.searchsorted(td, date, 'left'), len(td) - 1)]
    nxt_gt = td[np.minimum(np.searchsorted(td, date, 'right'), len(td) - 1)]
    ev['day'] = np.where(on_day, date, np.where(sec < PRE0, nxt_ge, nxt_gt))
    ev['t0'] = np.where(on_day, sec, PRE0)
    ev['overnight'] = ~on_day
    beyond = np.where(sec < PRE0, np.searchsorted(td, date, 'left'), np.searchsorted(td, date, 'right')) >= len(td)
    return ev[~(beyond & ~on_day)].drop(columns=['t_utc'])


def fill(b, p, v, cdv, cv, i, usd):
    """VWAP of the first `usd` traded from bar index i on, and the bucket at which it completed (NaN, NaN if never)."""
    need = cdv[i] + usd
    k = int(np.searchsorted(cdv, need, 'left'))         # cdv[k] >= need: the fill completes inside bar k - 1
    if k > len(p): return np.nan, np.nan
    j = k - 1                                            # the completing bar
    dol_before = cdv[j] - cdv[i]
    sh = (cv[j] - cv[i]) + (usd - dol_before) / p[j]
    return usd / sh, b[j]


def event_features(ev_d, bars):
    out, g = [], {t: x for t, x in bars.groupby('ticker', sort=False)}
    for r in ev_d.itertuples(index=False):
        row = {}
        x = g.get(r.ticker)
        if x is None or len(x) == 0:
            row['n_bars'] = 0; out.append(row); continue
        b = x.bucket.to_numpy(); p = x.vwap.to_numpy(np.float64); v = x.volume.to_numpy(np.float64)
        dv = p * v
        cdv = np.concatenate([[0.0], np.cumsum(dv)]); cv = np.concatenate([[0.0], np.cumsum(v)])
        t0 = r.t0
        ix = lambda t: int(np.searchsorted(b, t, 'left'))
        i0 = ix(t0)
        row['n_bars'] = len(b)
        for h in OFFS:
            k = ix(t0 + h)
            row[f'p_{oname(h)}'] = p[k - 1] if k > 0 else np.nan
        for L in FILLS:
            f_, tb = fill(b, p, v, cdv, cv, ix(t0 + L), FILL_USD)
            row[f'f_{L}'] = f_; row[f'w_{L}'] = tb - (t0 + L) if tb == tb else np.nan
        for lo, hi in DVW:
            row[f'dv_{oname(lo)}_{oname(hi)}'] = cdv[ix(t0 + hi)] - cdv[ix(t0 + lo)]
        row['age0'] = t0 - b[i0 - 1] if i0 > 0 else np.nan
        row['first_after'] = b[i0] - t0 if i0 < len(b) else np.nan
        for H in (300, 1800, 3600):
            s = p[i0:ix(t0 + H)]
            row[f'hi_{H}'] = s.max() if len(s) else np.nan
            row[f'lo_{H}'] = s.min() if len(s) else np.nan
        out.append(row)
    return pd.DataFrame(out)


STATS_SQL = """
select ticker, arg_min(vwap, bucket) as first_px,
       arg_min(vwap, bucket) filter (where bucket >= {RTH0} and bucket < {RTH1}) as open_px,
       arg_max(vwap, bucket) filter (where bucket >= {RTH0} and bucket < {RTH1}) as close_px,
       arg_max(vwap, bucket) as last_px,
       coalesce(sum(vwap * volume) filter (where bucket < {RTH0}), 0) as dv_pre,
       coalesce(sum(vwap * volume) filter (where bucket >= {RTH0} and bucket < {RTH1}), 0) as dv_rth,
       coalesce(sum(vwap * volume) filter (where bucket >= {RTH1}), 0) as dv_post
from read_parquet('{fD}') group by 1
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', default='data/news/benzinga/pr')
    ap.add_argument('--out', default='data/news/pr_study')
    ap.add_argument('--from', dest='lo', default='2025-11-24')
    ap.add_argument('--to', dest='hi', default='2099-01-01')
    ap.add_argument('--memory', default='3GB')
    ap.add_argument('--placebo-lag', type=int, default=0)
    a = ap.parse_args()
    days = sorted(os.path.basename(f)[:10] for f in glob.glob(f'{TAPE}/*.parquet'))
    prev = {d: days[i - 1] for i, d in enumerate(days) if i > 0}
    pos = {d: i for i, d in enumerate(days)}
    ev = place(load_releases(a.src), days)
    splits = pd.read_csv('data/splits.csv', usecols=['ticker', 'execution_date'])
    split_set = set(zip(splits.ticker, splits.execution_date))
    run = [d for d in days if a.lo <= d <= a.hi and d in prev]
    print(f'{len(ev)} (release, ticker) events, {ev.id.nunique()} releases; {len(run)} days {run[0]}..{run[-1]}', flush=True)
    for k in ('events', 'stats'): os.makedirs(os.path.join(a.out, k), exist_ok=True)
    con = duckdb.connect(); con.execute(f"set memory_limit='{a.memory}'; set threads=4")
    t_start, done = time.time(), 0
    for d in run:
        fe = os.path.join(a.out, 'events', f'{d}.parquet')
        if os.path.exists(fe): continue
        if pos[d] - a.placebo_lag < 1: continue
        tape_d = days[pos[d] - a.placebo_lag]
        fD, fP = f'{TAPE}/{tape_d}.parquet', f'{TAPE}/{prev[tape_d]}.parquet'
        if not a.placebo_lag:
            con.execute(STATS_SQL.format(fD=fD, RTH0=RTH0, RTH1=RTH1)).df().to_parquet(
                os.path.join(a.out, 'stats', f'{d}.parquet'), index=False)
        ev_d = ev[ev.day == d].reset_index(drop=True)
        w = ev_d.groupby('ticker').t0.agg(['min', 'max']).reset_index()
        w['lo'] = w['min'] - 3600; w['hi'] = w['max'] + 3600 + TAIL
        con.register('w', w[['ticker', 'lo', 'hi']])
        bars = con.execute(f"""
            select b.ticker, b.bucket - {RTH1} as bucket, b.vwap, b.volume from read_parquet('{fP}') b join w using (ticker)
              where w.lo < {PRE0} and b.bucket >= {RTH1}
            union all
            select b.ticker, b.bucket, b.vwap, b.volume from read_parquet('{fD}') b join w using (ticker)
              where b.bucket between w.lo and w.hi
            union all   -- zero-volume anchors: the last print before the window (see edgar_tape_pilot.py)
            select b.ticker, max(b.bucket), arg_max(b.vwap, b.bucket), 0 from read_parquet('{fD}') b join w using (ticker)
              where b.bucket < w.lo group by 1
            union all
            select b.ticker, greatest(max(b.bucket) - {RTH1}, -1), arg_max(b.vwap, b.bucket), 0
              from read_parquet('{fP}') b join w using (ticker) group by 1
            order by 1, 2""").df()
        con.unregister('w')
        feat = event_features(ev_d, bars)
        res = pd.concat([ev_d, feat], axis=1)          # row-aligned (one feature row per event, same order)
        if 'n_bars' not in res: res['n_bars'] = 0
        res['split_today'] = [(t, d) in split_set or (t, tape_d) in split_set for t in res.ticker]
        res['tape_day'] = tape_d
        res.to_parquet(fe + '.tmp', index=False); os.replace(fe + '.tmp', fe)
        done += 1
        el = time.time() - t_start
        print(f'{d}: {len(res)} events ({int((res.n_bars > 0).sum())} with tape), {len(bars)} bars | {done}/{len(run)} days, '
              f'{el / 60:.1f} min, ETA {el / done * (len(run) - done) / 60:.0f} min', flush=True)
    print('done', flush=True)


if __name__ == '__main__':
    main()
