#!/usr/bin/env python3
r"""§30n — the minute-8 fade on PRICE ACTION ONLY (user 2026-12-14: "we should try out a price action only version to see if it
does better"). The news version (§30e-m) needs a labelled release; this one finds the same spikes on the 1 s tape alone and
tags afterwards whether a release was there.

  universe  every ticker on the 1 s tape that is a STOCK on the day (data/v2/ticker_types, dated), prior-20-day dollar volume
            < \$20M (daily_adjusted close × volume, the 20 rows ending BEFORE the day — causal, as-of: past the table's end the
            last 20 rows), 04:00-16:00, 2023-09 → the tape's end
  SPIKE     minute m (bucket // 60) with max(high of m, m + 1) ≥ 1.10 × the close of the previous traded minute, ≥ \$300k traded
            in m and m + 1, that previous close ≥ \$0.80; not the 09:30 minute (the opening cross is not a spike); the FIRST
            per ticker-day. T = the start of minute m plays the release's part (k = 0 the spike minute).
  then      §30's rules on minutes k from T: REF = max(shares k0, k1); a WAVE = a minute k with shares > REF closing above k − 1;
            wave by minute 8 (k 4-8) → not a fade (that is the failed second-wave short); else the FADE signal at T + 540;
            the wave STOP = the first such minute in 9-38, the cover signal at its end
  model     the \$5k VWAP after the signal (+5 s) → the \$5k VWAP from +30 min after the entry (or the stop cover, +3 s)
  news tag  a tagged release (Benzinga / NewsWare tape-study rows, any ticker count) for the ticker in [T − 180 s, T + 60 s]
    cd research && python3 scripts/news/price_spike_scan.py prep && python3 scripts/news/price_spike_scan.py scan
      → data/news/price_spike/{adv.parquet, days/*.parquet}; report: price_spike_report.py
"""
import glob, os, sys
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd

TAPE, OUT = 'data/intraday_1s_slim', 'data/news/price_spike'
START = '2023-09-01'
os.makedirs(f'{OUT}/days', exist_ok=True)


def prep():
    con = duckdb.connect('data/trading.db', read_only=True); con.execute("SET memory_limit='5GB'")
    A = con.execute(f"""select ticker, date, avg(close * volume) over (partition by ticker order by date rows between 19 preceding and current row) adv
                        from daily_adjusted where date >= date '{START}' - interval 60 day""").df()
    A = A[A.date >= pd.Timestamp(START) - pd.Timedelta(days=20)]
    A.to_parquet(f'{OUT}/adv.parquet', index=False)
    ev = []
    for st in ('data/news/pr_study', 'data/news/pr_study_nw'):
        for f in sorted(glob.glob(f'{st}/events/*.parquet')):
            ev.append(pd.read_parquet(f, columns=['ticker', 'day', 't0']))
    pd.concat(ev).drop_duplicates().to_parquet(f'{OUT}/releases.parquet', index=False)
    print(f'adv rows {len(A)}; releases', file=sys.stderr)


def vwap_from(b, t, usd=5000.0):
    x = b[b.bucket >= t]
    if not len(x): return np.nan
    dv = (x.vwap * x.volume).cumsum().values
    i = np.searchsorted(dv, usd)
    if i >= len(x): return np.nan
    y = x.iloc[:i + 1]
    return float((y.vwap * y.volume).sum() / y.volume.sum())


def one(d):
    out = f'{OUT}/days/{d}.parquet'
    if os.path.exists(out): return d, -1
    D = pd.Timestamp(d)
    A = ADV[(ADV.date < D) & (ADV.date >= D - pd.Timedelta(days=20))].sort_values('date').drop_duplicates('ticker', keep='last')
    ty = TY[(TY.from_date <= D) & (TY.to_date >= D)]
    thin = sorted(set(A[A.adv < 20e6].ticker) & set(ty.ticker))
    con = duckdb.connect(); con.execute("SET memory_limit='1500MB'; SET threads=2")
    con.register('t', pd.DataFrame({'ticker': thin}))
    m = con.execute(f"""select b.ticker, b.bucket // 60 m, sum(b.volume) sh, sum(b.vwap * b.volume) dv, max(b.vwap) hi, arg_max(b.vwap, b.bucket) cl
                        from read_parquet('{TAPE}/{d}.parquet') b join t using (ticker)
                        where b.volume > 0 and b.bucket between 14400 and 57599 group by 1, 2 order by 1, 2""").df()
    if not len(m): pd.DataFrame().to_parquet(out); return d, 0
    m['pcl'] = m.groupby('ticker').cl.shift(1)
    nx = m.groupby('ticker')[['m', 'hi', 'dv']].shift(-1)
    adj = nx.m.eq(m.m + 1)
    m['hi2'] = np.where(adj, np.fmax(m.hi, nx.hi), m.hi); m['dv2'] = m.dv + np.where(adj, nx.dv, 0)
    s = m[(m.hi2 >= 1.10 * m.pcl) & (m.dv2 >= 3e5) & (m.pcl >= 0.8) & (m.m != 570)].drop_duplicates('ticker')
    rows = []
    if len(s):
        w = s[['ticker', 'm']].assign(lo=s.m * 60, hi=s.m * 60 + 40 * 60 + 2000)
        con.register('w', w)
        B = con.execute(f"""select b.ticker, b.bucket, b.vwap, b.volume from read_parquet('{TAPE}/{d}.parquet') b join w using (ticker)
                            where b.volume > 0 and b.bucket between w.lo and w.hi order by 1, 2""").df()
        R = REL[REL.day == d]
        for r in s.itertuples():
            T = int(r.m * 60)
            b = B[B.ticker == r.ticker]
            k = (b.bucket - T) // 60
            g = b.assign(k=k, dv=b.vwap * b.volume)
            mm = g[g.k < 40].groupby('k').agg(sh=('volume', 'sum'), cl=('vwap', 'last')).reindex(range(40))
            mm['sh'] = mm.sh.fillna(0); mm['cl'] = mm.cl.ffill()
            ref = mm.sh.iloc[:2].max()
            wave = next((kk for kk in range(4, 21) if mm.sh.iloc[kk] > ref and mm.cl.iloc[kk] > mm.cl.iloc[kk - 1]), None)
            stop = next((kk for kk in range(9, 39) if mm.sh.iloc[kk] > ref and mm.cl.iloc[kk] > mm.cl.iloc[kk - 1]), None)
            rt = R[R.ticker == r.ticker].t0.values
            news = bool(((rt >= T - 180) & (rt <= T + 60)).any())
            news_before = bool((rt < T - 180).any())
            p_in = vwap_from(b, T + 545) if (wave is None or wave > 8) else np.nan
            p30 = vwap_from(b, T + 545 + 1800) if p_in == p_in else np.nan
            pst = vwap_from(b, T + 60 * (stop + 1) + 3) if (stop is not None and p_in == p_in) else np.nan
            rows.append(dict(ticker=r.ticker, day=d, t0=T, pcl=r.pcl, hi2=r.hi2, dv2=r.dv2, ref_sh=ref, wave=wave, stop_k=stop,
                             news=news, news_before=news_before, p_in=p_in, p30=p30, p_stop=pst,
                             adv20_prior=float(A.set_index('ticker').adv.get(r.ticker, np.nan))))
    pd.DataFrame(rows).to_parquet(out, index=False)
    return d, len(rows)


def init():
    global ADV, TY, REL
    ADV = pd.read_parquet(f'{OUT}/adv.parquet')
    TY = duckdb.sql("select ticker, from_date, to_date from 'data/v2/ticker_types.parquet' where is_stock").df()
    TY['from_date'] = pd.to_datetime(TY.from_date.astype(str).str.replace('^0001', '1900', regex=True))
    TY['to_date'] = pd.to_datetime(TY.to_date.astype(str).str.replace('^9999', '2100', regex=True))
    REL = pd.read_parquet(f'{OUT}/releases.parquet')


def scan():
    days = sorted(os.path.basename(f)[:10] for f in glob.glob(f'{TAPE}/*.parquet') if os.path.basename(f)[:10] >= START)
    n = 0
    with Pool(4, initializer=init) as p:
        for d, k in p.imap_unordered(one, days):
            n += 1
            if n % 20 == 0: print(f'{n}/{len(days)} days ({d}: {k} spikes)', file=sys.stderr, flush=True)
    print('done', file=sys.stderr)


if __name__ == '__main__':
    globals()[sys.argv[1]]()
