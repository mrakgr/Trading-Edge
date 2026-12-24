#!/usr/bin/env python3
r"""§49r — the session-high short (§49n: k 3 · continuity 90 % · stop min(high +10 %, entry +15 %) · ≤ 2 re-entries · halt 11 + 15:00) leg by leg (2026-12-24, user:
"test the persistence counters as a stand-aside signal. Besides that I am wondering if the distance from the 4am price could serve as a sizing feature").
STAND ASIDE: SpikeFader's persistence state, read from its engine's sampler trips (§49p run: one at every new 1200-bar high that passes the engine's volat / speed /
eff gates; features from 04:00) — the first trip meeting a rule fixes t_aside; no session-high entry at or after it (the sequence is deterministic, so this truncates
the day's legs). FLAT = also cover a leg open at t_aside (the $5k VWAP from t_aside). SIZING: each leg's entry vs the 04:00 short's entry (the $5k VWAP from 04:00).
    cd research && python3 scripts/news/ah_spikers_aside.py > data/news/ah_spikers/aside.md 2> logs/news_ah_spikers_aside.log"""
import os, sys, glob
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
_a4 = list(sys.argv); sys.argv = ['x']
_h = open('scripts/news/ah_spikers_hi.py').read(); exec(_h[:_h.rindex("if len(sys.argv) > 1 and sys.argv[1] == 'build':\n    t0")])
sys.argv = _a4
con0 = duckdb.connect(); con0.execute("SET memory_limit='4GB'")
S = con0.execute("""SELECT symbol, trade_date, signal_sec, highs_since_first_high_300 AS k300, highs_since_first_high_600 AS k600, highs_since_first_high_180 AS k180,
                           ols_slope_1200 AS sl20, ols_slope_300 AS sl5 FROM read_parquet('data/news/ah_spikers/sf_trips/*.parquet')""").df()
SPEC = pd.read_parquet('data/news/ah_spikers/spikefader_reference_trips_ah.parquet')[['symbol', 'trade_date', 'signal_sec']]
RULES = {'any new 20-min high (the engine gates)': S.k300 >= 0,
         'k300 ≥ 20 · k600 ≥ 45': (S.k300 >= 20) & (S.k600 >= 45),
         'k300 ≥ 40': S.k300 >= 40, 'k600 ≥ 90': S.k600 >= 90,
         'k300 ≥ 40 · k600 ≥ 90 · k180 ≥ 15 (the spec\'s counters)': (S.k300 >= 40) & (S.k600 >= 90) & (S.k180 >= 15),
         'the counters · slope 20 min ≥ 30 bp/min': (S.k300 >= 40) & (S.k600 >= 90) & (S.k180 >= 15) & (S.sl20 >= 5e-5),
         'slope 20 min ≥ 30 bp/min · slope 5 min ≥ 0': (S.sl20 >= 5e-5) & (S.sl5 >= 0)}
TA = {}
for k, m in RULES.items(): TA[k] = S[m].groupby(['symbol', 'trade_date']).signal_sec.min()
TA['the full SpikeFader SPEC (§49p)'] = SPEC.groupby(['symbol', 'trade_date']).signal_sec.min()
def day(args):
    d1, G = args
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    B = con.execute(f"SELECT ticker, bucket, vwap, volume FROM 'data/intraday_1s_slim/{d1}.parquet' WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0 "
                    f"AND bucket >= {PM0} AND bucket < {CLOSE} ORDER BY ticker, bucket", [list(G.ticker)]).df()
    out = []
    for row in G.itertuples():
        b = B[B.ticker == row.ticker]; sec, px, vol = b.bucket.values, b.vwap.values.astype(float), b.volume.values.astype(float)
        if not len(sec): continue
        close = row.close1; ups = upmarks(sec, px); tfree = 14400; legs = []
        for th, hp, ts in setups(sec, px, 3):
            if ts < tfree: continue
            bb = int(np.searchsorted(sec, ts, side='right'))
            if bb - int(np.searchsorted(sec, ts - 180, side='right')) < 162: continue
            te = ts + 1; e = fill(sec, px, vol, te, close); k0 = int(np.searchsorted(sec, te))
            hit = np.nonzero(px[k0:] >= min(hp * 1.10, e * 1.15))[0]; tst = int(sec[k0 + hit[0]]) + 1 if len(hit) else 10 ** 9
            tend = min([S15] + [u for u in ups if u >= E11 and u > te])
            if tst < tend: x, tx, stopped = fill(sec, px, vol, tst, close), tst, True
            else: x, tx, stopped = (close if tend >= CLOSE else fill(sec, px, vol, tend, close)), tend, False
            flat = {}
            for k, ta in TA.items():                              # the cover at t_aside if this leg is open then
                t_a = ta.get((row.ticker, d1))
                if t_a is not None and ts < t_a < tx: flat[k] = 100 * (1 - fill(sec, px, vol, int(t_a) + 1, close) / e)
            legs.append(dict(ticker=row.ticker, day=row.day, day1=d1, leg=len(legs) + 1, ts=ts, e=e, dist04=e / row.entry - 1, hp=hp, y=100 * (1 - x / e), tx=tx, flat=flat))
            tfree = tx
            if not stopped or len(legs) > 2: break
        out.extend(legs)
    return out
if __name__ == '__main__':
    A = book().merge(pd.read_parquet(OUT)[['ticker', 'day', 'entry']], on=['ticker', 'day']); res = []
    with Pool(3) as p:
        for r in p.imap_unordered(day, [(d, g) for d, g in A.groupby('day1')], chunksize=8): res.extend(r)
    L = pd.DataFrame(res); L.drop(columns='flat').to_parquet('data/news/ah_spikers/aside_legs.parquet', index=False)
    def pf(x):
        x = x.dropna(); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
    def cvar(x): x = x.dropna(); q = x.quantile(0.01); return x[x <= q].mean()
    era = lambda d: np.select([d <= '2020-12-31', d <= '2023-12-31'], ['2016–20', '2021–23'], '2024–26')
    L['era'] = era(L.day)
    def daybook(y_leg, keep):
        D = L[keep].assign(y=y_leg[keep]).groupby(['ticker', 'day']).y.sum(); return D
    def line(lab, D):
        e = pd.Series(era(D.index.get_level_values('day')), index=D.index)
        return (f'| {lab} | {len(D):,} | {D.sum():,.0f} | {pf(D):.2f} | {D.min():.0f} | {cvar(D):.1f} | ' + ' / '.join(f'{pf(D[e == k]):.2f}' for k in ('2016–20', '2021–23', '2024–26')) + ' |')
    print(f'# §49r The session-high short (§49n) leg by leg: stand aside on SpikeFader\'s persistence, and the distance from the 04:00 price\n')
    print(f'{len(L):,} legs on {L.groupby(["ticker","day"]).ngroups:,} days (the §49n book: 2,103 days, Σ 15,416, PF 1.83 — reproduced: Σ {L.y.sum():,.0f}).\n')
    print('## Stand aside: no new entry from the first moment the rule holds (FLAT: also cover the open leg then)\n')
    print('| rule | days with the rule | days traded | Σ % | PF | worst day | CVaR 1 % | PF 2016–20 / 2021–23 / 2024–26 |\n|---|---|---|---|---|---|---|---|')
    print(line('none (§49n)', daybook(L.y, L.y.notna())))
    for k, ta in TA.items():
        t_a = pd.Series([ta.get((t, d), np.inf) for t, d in zip(L.ticker, L.day1)], index=L.index)
        keep = L.ts < t_a
        print(line(f'{k} · {len(ta):,} days · stand aside', daybook(L.y, keep)))
        yf = pd.Series([r.flat.get(k, r.y) for r in L.itertuples()], index=L.index)
        print(line(f'{k} · FLAT', daybook(yf, keep)))
    print('\n## Sizing: each leg by its entry\'s distance above the 04:00 price\n')
    L['dbin'] = pd.cut(L.dist04, [-9, -0.25, 0, 0.25, 0.5, 1.0, 99], labels=['< −25 %', '−25–0 %', '0–25 %', '25–50 %', '50–100 %', '≥ 100 %'], right=False)
    print('| entry vs 04:00 | legs | mean | PF | worst leg | 2016–20 / 2021–23 / 2024–26 | 1st legs: n · PF | re-entries: n · PF |\n|---|---|---|---|---|---|---|---|')
    for k, g in L.groupby('dbin', observed=True):
        print(f'| {k} | {len(g):,} | {g.y.mean():+.2f} % | {pf(g.y):.2f} | {g.y.min():.0f} | ' + ' / '.join(f'{pf(g.y[g.era == e]):.2f} ({(g.era == e).sum()})' for e in ('2016–20', '2021–23', '2024–26'))
              + f' | {(g.leg == 1).sum()} · {pf(g.y[g.leg == 1]):.2f} | {(g.leg > 1).sum()} · {pf(g.y[g.leg > 1]):.2f} |')
    print('\n## A sizing rule: weight = PF − 1 of the leg\'s distance bin (in-sample; ⚠ fitted on this book) vs equal\n')
    w = L.groupby('dbin', observed=True).y.apply(pf) - 1; L['w'] = L.dbin.map(w).astype(float).clip(lower=0)
    for lab, ww in (('equal', pd.Series(1.0, index=L.index)), ('by the distance bin', L.w / L.w.mean())):
        D = L.assign(yw=L.y * ww).groupby(['ticker', 'day']).yw.sum(); print(line(lab, D) if False else f'- {lab}: Σ {D.sum():,.0f}, PF {pf(D):.2f}, worst day {D.min():.0f}, CVaR {cvar(D):.1f}')
