#!/usr/bin/env python3
r"""§49p — SpikeFader's ENTRY RULES on the real ≥ +50 % after-hours spikers' D+1 (2026-12-24, user: "The thing we should try next is using rules from the SpikeFader
system for entries. That system looks for persistent trends to the upside before fading them"; "Yes, make the engine change and run it").
The research engine (TradingEdge.SpikeFader, + --session-start-sec / --allow-premarket-entry) on our 3,570 D+1 sessions from 04:00 (the candidate file
data/news/ah_spikers/sf_candidates.parquet: the v2 candidate build with NO 09:45 floors, cand_nofloor/), then the full SPEC (spikefader_reference.py --tag ah:
8,458 SPEC trips on 278 days, the mc=1 book 336). Here: those SPEC entries managed with OUR exits — per day, greedy in signal order: the short at the trip's entry
(the engine's next-bar fill); the stop min(the signal's high (signal_vwap) × 1.10, the entry × 1.15) on the 1 s VWAP, covered at the $5k VWAP from the next second;
exit = the 1st up-halt from 11:00 or 15:00; after a stop, the next SPEC signal after it (≤ 2 re-entries). vs §49n (k 3 · c 90 · the same stop · 2) on the same days.
    cd research && python3 scripts/news/ah_spikers_sf.py > data/news/ah_spikers/sf.md 2> logs/news_ah_spikers_sf.log"""
import os, sys
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
_a2 = list(sys.argv); sys.argv = ['x']
exec(open('scripts/news/ah_spikers_stops.py').read().split("if len(sys.argv) > 1 and sys.argv[1] == 'build':")[0])
_a = open('scripts/news/ah_spikers_add.py').read(); exec(_a[_a.index('OUT5 = '):_a.index('def manage')])
sys.argv = _a2
T = pd.read_parquet('data/news/ah_spikers/spikefader_reference_trips_ah.parquet')
Bk = pd.read_parquet('data/news/ah_spikers/spikefader_reference_book_ah.parquet')
def sim(args):
    d1, G = args
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    B = con.execute(f"SELECT ticker, bucket, vwap, volume FROM 'data/intraday_1s_slim/{d1}.parquet' WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0 "
                    f"AND bucket >= {PM0} AND bucket < {CLOSE} ORDER BY ticker, bucket", [list(G.symbol.unique())]).df()
    out = []
    for t, g in G.groupby('symbol'):
        b = B[B.ticker == t]; sec, px, vol = b.bucket.values, b.vwap.values.astype(float), b.volume.values.astype(float)
        if not len(sec): continue
        close = float(px[sec < CLOSE][-1]); ups = upmarks(sec, px); legs = []; tfree = 0; hrs = []
        for r in g.sort_values('signal_sec').itertuples():
            if r.signal_sec < tfree or r.entry_sec >= 55800: continue
            te = int(r.entry_sec); e = fill(sec, px, vol, te, close); k0 = int(np.searchsorted(sec, te))
            lvl = min(r.signal_vwap * 1.10, e * 1.15); hit = np.nonzero(px[k0:] >= lvl)[0]
            ts = int(sec[k0 + hit[0]]) + 1 if len(hit) else 10 ** 9
            tend = min([S15] + [u for u in ups if u >= E11 and u > te]); hrs.append(te)
            if ts < tend:
                legs.append(100 * (1 - fill(sec, px, vol, ts, close) / e)); tfree = ts
                if len(legs) > 2: break
            else:
                x = close if tend >= CLOSE else fill(sec, px, vol, tend, close); legs.append(100 * (1 - x / e)); break
        if legs: out.append(dict(ticker=t, day1=d1, y=sum(legs), n=len(legs), leg=min(legs), t_first=hrs[0]))
    return out
if __name__ == '__main__':
    res = []
    with Pool(3) as p:
        for r in p.imap_unordered(sim, [(d, g) for d, g in T.groupby('trade_date')], chunksize=4): res.extend(r)
    R = pd.DataFrame(res)
    A = book().merge(pd.read_parquet('data/news/ah_spikers/hi2.parquet')[['ticker', 'day', 'q15_dx_r2']], on=['ticker', 'day'])
    R = R.merge(A[['ticker', 'day1', 'q15_dx_r2']], on=['ticker', 'day1'], how='left')
    def pf(x):
        x = x.dropna(); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
    def cvar(x): x = x.dropna(); q = x.quantile(0.01); return x[x <= q].mean()
    yb = 100 * Bk.ret_exit
    print(f'# §49p SpikeFader\'s entries on the real ≥ +50 % after-hours spikers\' D+1 ({len(A):,} days; the engine from 04:00)\n')
    print('| book | days | trades | Σ % | PF | worst | CVaR 1 % |\n|---|---|---|---|---|---|---|')
    print(f'| SpikeFader spec + its 9-min-low exit, mc = 1 (the reference book) | {Bk[["symbol","trade_date"]].drop_duplicates().shape[0]} | {len(Bk)} | {yb.sum():,.0f} | {pf(yb):.2f} | {yb.min():.0f} | {cvar(yb):.1f} |')
    print(f'| SpikeFader spec + OUR exits (capped stop, ≤ 2 re-entries, halt 11 + 15:00) | {len(R)} | {R.n.sum()} | {R.y.sum():,.0f} | {pf(R.y):.2f} | {R.y.min():.0f} | {cvar(R.y):.1f} |')
    print(f'| §49n session-high short on the SAME days | {R.q15_dx_r2.notna().sum()} | | {R.q15_dx_r2.sum():,.0f} | {pf(R.q15_dx_r2):.2f} | {R.q15_dx_r2.min():.0f} | {cvar(R.q15_dx_r2):.1f} |')
    print(f'| §49n session-high short, all days | {A.q15_dx_r2.notna().sum():,} | | {A.q15_dx_r2.sum():,.0f} | {pf(A.q15_dx_r2):.2f} | {A.q15_dx_r2.min():.0f} | {cvar(A.q15_dx_r2):.1f} |')
    print('\n## SpikeFader spec + our exits, by the first entry\'s time\n\n| first entry | days | mean | PF | §49n on the same days: PF |\n|---|---|---|---|---|')
    R['h'] = pd.cut(R.t_first, [14400, 25200, 34200, 39600, 46800, 55800], labels=['04–07', '07–09:30', '09:30–11', '11–13', '13–15:30'])
    for h, g in R.groupby('h', observed=True): print(f'| {h} | {len(g)} | {g.y.mean():+.2f} % | {pf(g.y):.2f} | {pf(g.q15_dx_r2):.2f} |')
    R.to_parquet('data/news/ah_spikers/sf_ours.parquet', index=False)
