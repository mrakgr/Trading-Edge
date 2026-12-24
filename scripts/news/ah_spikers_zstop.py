#!/usr/bin/env python3
r"""§49v — a Z-SCORE STOP on the session-high short (2026-12-24, user: "let's use a z score based stop next. 3m since the high is enough data to calculate the standard
deviations and place a stop 1-4 units above the entry"). At the entry (the high + 3 min): sd = the volume-weighted s.d. of ln(1 s VWAP) over the 3 minutes since the
high (the news fade's z statistic); the stop = the entry × exp(k · sd), k = 1 / 2 / 3 / 4 (also with the high +5 % cap); re-entries 2 / 5 / 8; k 3 · continuity 90 % ·
halt 11 + 15:00 as §49n. Days with busted trades are excluded (data/news/ah_spikers/busts.parquet when present, else POM 11-27 and BIYA 10-07).
    cd research && python3 scripts/news/ah_spikers_zstop.py > data/news/ah_spikers/zstop.md 2> logs/news_ah_spikers_zstop.log"""
import os, sys
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
_a9 = list(sys.argv); sys.argv = ['x']
_h = open('scripts/news/ah_spikers_hi.py').read(); exec(_h[:_h.rindex("if len(sys.argv) > 1 and sys.argv[1] == 'build':\n    t0")])
sys.argv = _a9
KS, RS = (1.0, 2.0, 3.0, 4.0), (2, 5, 8)
def run(sec, px, vol, close, ups, SU, k, cap, maxre, dist):
    tfree = 14400; legs = []
    for th, hp, ts in SU:
        if ts < tfree: continue
        a = int(np.searchsorted(sec, ts - 180, side='right')); bb = int(np.searchsorted(sec, ts, side='right'))
        if bb - a < 162: continue
        lv, w = np.log(px[a:bb]), vol[a:bb]; mu = np.average(lv, weights=w); sd = np.sqrt(np.average((lv - mu) ** 2, weights=w))
        te = ts + 1; e = fill(sec, px, vol, te, close); k0 = int(np.searchsorted(sec, te))
        lvl = e * np.exp(k * sd)
        if cap: lvl = min(lvl, hp * 1.05)
        dist.append(lvl / e - 1)
        hit = np.nonzero(px[k0:] >= lvl)[0]; tst = int(sec[k0 + hit[0]]) + 1 if len(hit) else 10 ** 9
        tend = min([S15] + [u for u in ups if u >= E11 and u > te])
        if tst < tend: legs.append(100 * (1 - fill(sec, px, vol, tst, close) / e)); tfree = tst
        else: legs.append(100 * (1 - (close if tend >= CLOSE else fill(sec, px, vol, tend, close)) / e)); break
        if len(legs) > maxre: break
    return (sum(legs), len(legs), min(legs)) if legs else (np.nan, 0, np.nan)
def day(args):
    d1, G = args
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    B = con.execute(f"SELECT ticker, bucket, vwap, volume FROM 'data/intraday_1s_slim/{d1}.parquet' WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0 "
                    f"AND bucket >= {PM0} AND bucket < {CLOSE} ORDER BY ticker, bucket", [list(G.ticker)]).df()
    out = []
    for row in G.itertuples():
        b = B[B.ticker == row.ticker]; sec, px, vol = b.bucket.values, b.vwap.values.astype(float), b.volume.values.astype(float)
        if len(sec) < 30: continue
        ups = upmarks(sec, px); SU = setups(sec, px, 3); r = dict(ticker=row.ticker, day=row.day, day1=d1)
        for k in KS:
            for cap in (False, True):
                if cap and k not in (2.0, 3.0): continue
                for m in RS:
                    dist = []; key = f'z{k:g}{"c" if cap else ""}_r{m}'
                    r[key], r[key + '_n'], r[key + '_leg'] = run(sec, px, vol, row.close1, ups, SU, k, cap, m, dist)
                    if m == 2: r[key + '_dist'] = np.median(dist) if dist else np.nan
        out.append(r)
    return out
if __name__ == '__main__':
    A = book(); res = []
    with Pool(3) as p:
        for r in p.imap_unordered(day, [(d, g) for d, g in A.groupby('day1')], chunksize=8): res.extend(r)
    R = pd.DataFrame(res).merge(A[['ticker', 'day', 'px_0400']], on=['ticker', 'day']); R.to_parquet('data/news/ah_spikers/zstop.parquet', index=False)
    if os.path.exists('data/news/ah_spikers/busts.parquet'):
        Bu = pd.read_parquet('data/news/ah_spikers/busts.parquet'); Bu = Bu[Bu.n_bust >= 100]; bad = R.set_index(['ticker', 'day1']).index.isin(Bu.set_index(['ticker', 'day1']).index)
        note = f'{bad.sum()} days with ≥ 100 busted trades excluded'
    else:
        bad = (((R.ticker == 'POM') & (R.day == '2026-11-25')) | ((R.ticker == 'BIYA') & (R.day == '2026-10-06'))).values; note = 'POM 11-27 and BIYA 10-07 excluded (the bust scan not done)'
    R = R[~bad]
    T = pd.read_parquet('data/news/ah_spikers/tight2.parquet')[['ticker', 'day', 'a5_r8', 'a5_r8_n', 'a5_r8_leg']].merge(pd.read_parquet('data/news/ah_spikers/tight.parquet')[['ticker', 'day', 'ref', 'ref_n', 'ref_leg']], on=['ticker', 'day'])
    R = R.merge(T, on=['ticker', 'day'], how='left')
    def pf(x):
        x = x.dropna(); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
    def cvar(x): x = x.dropna(); q = x.quantile(0.01); return x[x <= q].mean()
    era = np.select([R.day <= '2020-12-31', R.day <= '2023-12-31'], ['2016–20', '2021–23'], '2024–26')
    print(f'# §49v A z-score stop on the session-high short ({note})\n')
    print('The stop = the entry × exp(k · sd), sd = the VW s.d. of ln price over the 3 minutes since the high. Median stop distance (2 re-entries): ' +
          ', '.join(f'k {k:g}: {100 * R[f"z{k:g}_r2_dist"].median():.1f} % (p10 {100 * R[f"z{k:g}_r2_dist"].quantile(.1):.1f}, p90 {100 * R[f"z{k:g}_r2_dist"].quantile(.9):.1f})' for k in KS) + '\n')
    print('| stop · re-entries | legs (per day) | Σ % | PF | worst day | worst leg | CVaR 1 % | win days | net PF 0.3 / 1 % a leg | ≥ $1: Σ · PF | 2016–20 / 2021–23 / 2024–26 |\n|---|---|---|---|---|---|---|---|---|---|---|')
    def line(lab, k):
        m = R[k].notna(); y = R.loc[m, k]; n = R.loc[m, k + '_n']; f1 = m & (R.px_0400 >= 1)
        return (f'| {lab} | {n.sum():,} ({n.mean():.2f}) | {y.sum():,.0f} | {pf(y):.2f} | {y.min():.0f} | {R.loc[m, k + "_leg"].min():.0f} | {cvar(y):.1f} | {(y > 0).mean():.0%} | '
                f'{pf(y - 0.3 * n):.2f} / {pf(y - n):.2f} | {R.loc[f1, k].sum():,.0f} · {pf(R.loc[f1, k]):.2f} | ' + ' / '.join(f'{pf(y[era[m.values] == e]):.2f}' for e in ('2016–20', '2021–23', '2024–26')) + ' |')
    print(line('§49n: high +10 % ∧ entry +15 % · 2', 'ref')); print(line('high +5 % ∧ entry +5 % · 8 (§49u)', 'a5_r8')); print('| | | | | | | | | | | |')
    for k in KS:
        for cap in (False, True):
            if cap and k not in (2.0, 3.0): continue
            for m in RS: print(line(f'z {k:g} sd{" ∧ high +5 %" if cap else ""} · {m}', f'z{k:g}{"c" if cap else ""}_r{m}'))
            print('| | | | | | | | | | | |')
