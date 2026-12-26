#!/usr/bin/env python3
r"""§49bp — DAWNFADER's MAXIMUM ADVERSE EXCURSION (2026-12-26, user: "look into what the maximum adverse excursion is for this system. Depending on the answer we
might have to restrict the positions to 1 or 2% of the account instead of the intended 5%"). The book: the reference book's DawnFader (rule C, no new high in
the 3 min, the gate and continuity at +3 min, entries before 07:00), one position per ticker (§49bf's sequence), BUSTED DAYS KEPT (flagged) — a broker can
liquidate on prints that are cancelled later. Per leg, the window = the entry second → the cover's fill second (stopped) or the time exit:
  mae_1s  = the max 1 s VWAP in the window ÷ the entry − 1 (%);
  mae_raw = the max TRADE PRINT in the window ÷ the entry − 1 (the bulk trades, correction 0), for the legs with mae_1s > 15 % — what a last-trade mark sees;
  t_mae   = the seconds from the entry to that max; loss = the leg's stopped result (the capped cover), %.
    cd research && python3 scripts/news/dawnfader_mae.py build > logs/news_dawnfader_mae.log 2>&1
    cd research && python3 scripts/news/dawnfader_mae.py report > data/news/ah_spikers/dawnfader_mae.md 2> logs/news_dawnfader_mae_report.log"""
import glob, os, sys, time
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
OUT = 'data/news/ah_spikers/dawnfader_mae.parquet'
def book():
    X = pd.read_parquet('data/news/ah_spikers/dawnfader_ref.parquet', columns=['ticker', 'day1', 't', 'sess_hi', 'below', 'nn180', 'gate180', 'cont180', 'y180', 'tx180',
                                                                                 'e180', 'ah_ret', 'dv20', 'ewma'])
    X = X[(X.sess_hi | (X.below >= 10)) & (X.nn180 == 0) & X.gate180 & (X.cont180 >= 162) & (X.t + 181 < 25200) & X.y180.notna()].copy()
    X['t_in'] = X.t + 181
    keep = []
    for _, g in X.sort_values(['ticker', 'day1', 't_in']).groupby(['ticker', 'day1'], sort=False):
        tfree = 0; n = 0
        for i, ti, to in zip(g.index, g.t_in.to_numpy(), g.tx180.to_numpy()):
            if ti < tfree: continue
            keep.append(i); n += 1
            if to < 0 or n >= 9: break
            tfree = to
    B = X.loc[keep].reset_index(drop=True)
    bad = set()
    for f in glob.glob('data/news/ah_spikers/busts*.parquet'):
        b = pd.read_parquet(f); bad |= set(b[b.n_bust >= 100][['ticker', 'day1']].itertuples(index=False, name=None))
    B['busted'] = [(t, d) in bad for t, d in zip(B.ticker, B.day1)]
    return B
def job(arg):
    d1, G = arg
    con = duckdb.connect(); con.execute("SET memory_limit='1500MB'"); con.execute("SET threads=2")
    T = con.execute(f"""SELECT ticker, bucket, vwap FROM read_parquet('data/intraday_1s_slim/{d1}.parquet') WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0
                        AND bucket >= 14400 AND bucket < 57600 ORDER BY ticker, bucket""", [sorted(G.ticker.unique())]).df()
    out = []
    for r in G.itertuples():
        x = T[T.ticker == r.ticker]; s, p = x.bucket.to_numpy(), x.vwap.to_numpy(float)
        # the 1 s tape's time exit: 15:00 or the first up-halt from 11:00 — tx180 < 0 means held to it; approximate the window's end by 15:00 then
        t_end = int(r.tx180) if r.tx180 >= 0 else 54000
        m = (s >= r.t_in) & (s <= t_end)
        if not m.any(): out.append((r.Index, np.nan, -1)); continue
        k = int(np.argmax(np.where(m, p, -np.inf))); out.append((r.Index, 100 * (p[k] / r.e180 - 1), int(s[k] - r.t_in)))
    con.close(); return out
def raw_job(arg):
    d1, G = arg
    f = f'/mnt/d/trading-edge-bulk/trades/{d1}.parquet'
    if not os.path.exists(f): f = f'data/bulk/trades/{d1}.parquet'
    if not os.path.exists(f): return [(i, np.nan) for i in G.index]
    con = duckdb.connect(); con.execute("SET memory_limit='2GB'"); con.execute("SET threads=2"); out = []
    for r in G.itertuples():
        t_end = int(r.tx180) if r.tx180 >= 0 else 54000
        a = pd.Timestamp(f'{d1}', tz='America/New_York') + pd.Timedelta(seconds=int(r.t_in)); b = pd.Timestamp(f'{d1}', tz='America/New_York') + pd.Timedelta(seconds=t_end + 1)
        mx = con.execute(f"SELECT max(price) FROM read_parquet('{f}') WHERE ticker = ? AND correction = 0 AND sip_timestamp >= ? AND sip_timestamp < ?",
                         [r.ticker, a.value, b.value]).fetchone()[0]
        out.append((r.Index, 100 * (mx / r.e180 - 1) if mx else np.nan))
    con.close(); return out
if __name__ == '__main__' and sys.argv[1:2] == ['build']:
    t0 = time.time(); B = book(); print(f'{len(B):,} legs ({B.busted.sum()} on busted days), {B.day1.nunique():,} days', flush=True)
    R = {}
    with Pool(3) as pl:
        for i, res in enumerate(pl.imap_unordered(job, list(B.groupby('day1')), chunksize=4)):
            for k, mae, tm in res: R[k] = (mae, tm)
            if i % 200 == 0: print(f'  1 s: {i} days, {time.time() - t0:.0f}s', flush=True)
    B['mae_1s'] = [R[k][0] for k in B.index]; B['t_mae'] = [R[k][1] for k in B.index]
    W = B[B.mae_1s > 15]; print(f"{len(W):,} legs with mae_1s > 15 %: the raw prints", flush=True)
    RR = {}
    with Pool(3) as pl:
        for res in pl.imap_unordered(raw_job, list(W.groupby('day1'))):
            for k, v in res: RR[k] = v
    B['mae_raw'] = [RR.get(k, np.nan) for k in B.index]
    B.to_parquet(OUT, index=False); print(f'wrote {len(B):,} legs, {time.time() - t0:.0f}s')
if __name__ == '__main__' and sys.argv[1:2] == ['report']:
    B = pd.read_parquet(OUT); B['yr'] = B.day1.str[:4].astype(int); B['grp'] = np.where(B.ah_ret >= 0.2, 'AH', 'PM')
    B['mae'] = np.where(B.mae_raw.notna(), np.maximum(B.mae_raw, B.mae_1s), B.mae_1s)          # the raw max where measured, else the 1 s
    yrs = B.yr.max() - B.yr[B.yr >= 2021].min() + 1
    print(f'# §49bp DawnFader\'s maximum adverse excursion\n\n{len(B):,} legs (one position per ticker; {B.busted.sum()} on busted days, KEPT), {B.day1.min()} → {B.day1.max()}. '
          f'MAE = the max price while the leg is open (entry → the cover\'s fill, or the time exit) over the entry. "raw" = the max trade print (measured for the '
          f'{B.mae_raw.notna().sum():,} legs with a 1 s MAE > 15 %); "1 s" = the max 1 s VWAP.\n')
    print('## The distribution\n\n| | p50 | p90 | p99 | p99.9 | max | legs > +50 % | > +100 % | > +200 % | > +500 % | > +1,000 % |\n|---|---|---|---|---|---|---|---|---|---|---|')
    for nm, c in (('MAE, 1 s VWAP', 'mae_1s'), ('MAE, raw print (where > 15 % on 1 s)', 'mae')):
        x = B[c]
        print(f'| {nm} | {x.median():.1f} % | {x.quantile(.9):.1f} % | {x.quantile(.99):.1f} % | {x.quantile(.999):.0f} % | {x.max():,.0f} % | '
              + ' | '.join(f'{(x > t).sum():,}' for t in (50, 100, 200, 500, 1000)) + ' |')
    print('\n**The realized loss (the capped cover), for comparison:** ' + f'worst {B.y180.min():.1f} %, p0.1 {B.y180.quantile(.001):.1f} %, p1 {B.y180.quantile(.01):.1f} %.\n')
    print('## The worst 25 legs by MAE\n')
    W = B.sort_values('mae', ascending=False).head(25).copy()
    W['entry'] = W.e180.round(3); W['max price'] = (W.e180 * (1 + W.mae / 100)).round(2); W['secs to max'] = W.t_mae
    W['dv20 $k'] = (W.dv20 / 1e3).round(0)
    print(W[['ticker', 'day1', 'grp', 'busted', 'entry', 'max price', 'mae_1s', 'mae', 'secs to max', 'y180', 'dv20 $k']].round(1).to_markdown(index=False))
    print('\n## What a position fraction f of the WHOLE account loses on paper at the max (f × MAE) — a last-trade mark\n')
    print('| f | the worst leg | p99.9 leg | legs with a paper loss > 10 % of the account | > 25 % | > 50 % |\n|---|---|---|---|---|---|')
    for f in (0.05, 0.03, 0.02, 0.01, 0.005):
        x = f * B.mae
        print(f'| {f:.1%} | {f * B.mae.max():.0f} % | {f * B.mae.quantile(.999):.1f} % | ' + ' | '.join(f'{(x > t).sum()} ({(x > t).sum() / yrs:.1f}/yr)' for t in (10, 25, 50)) + ' |')
    print(f'\n(Per year over {yrs} years from 2021, the premarket tape\'s era.)')
    print('\n## By the 20-min \\$ volume — the MAE tail\n\n| dv20 | legs | p99 MAE | max MAE | legs > +200 % |\n|---|---|---|---|---|')
    for lo, hi, lab in ((0, 2e5, '< \\$200k'), (2e5, 1e6, '\\$200k–1M'), (1e6, 5e6, '\\$1–5M'), (5e6, 1e18, '≥ \\$5M')):
        x = B[(B.dv20 >= lo) & (B.dv20 < hi)].mae
        print(f'| {lab} | {len(x):,} | {x.quantile(.99):.0f} % | {x.max():,.0f} % | {(x > 200).sum()} |')
