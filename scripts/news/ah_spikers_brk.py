#!/usr/bin/env python3
r"""§49j — a LONG on breakouts to new session highs after a busy tape, on D+1 of the real ≥ +50 % after-hours spikers (2026-12-24, user: "we should test a long
system on all of the premarket fader candidates, and we should be looking at breakouts to new session highs when the past tape activity was very high over the
past 1-2 hours. Often, it seems the tape picks up before the breakout"; "Yes, build the long-breakout study that way").
A BREAKOUT at second t (04:30–15:30): a 1 s VWAP above every 1 s VWAP since 04:00, the previous session high having stood ≥ 10 minutes (`stale`, kept per signal:
the 30-minute variant is a cut). Features, all from (… , t]: act60 / act120 = the share of seconds with a print in the past 60 / 120 minutes; dv60 = the past
hour's $, pick = dv60 / the hour before's $ (the tape picking up); run = the price / the 04:00 short's entry − 1. The long: the $5k VWAP from t + 1, out at the
$5k VWAP from t + 5 / 15 / 30 / 60 minutes (capped at the close) or at the close (the last 1 s VWAP ≤ 16:00). Gross. Several signals a day overlap (an event
study). AS AN EXIT: cover the 04:00 short at the first signal meeting a rule, at the same fill.
    cd research && python3 scripts/news/ah_spikers_brk.py build > logs/news_ah_spikers_brk.log 2>&1
    cd research && python3 scripts/news/ah_spikers_brk.py > data/news/ah_spikers/brk.md 2>> logs/news_ah_spikers_brk.log"""
import os, sys, time
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
argv = list(sys.argv); sys.argv = ['x']
exec(open('scripts/news/ah_spikers_stops.py').read().split("if len(sys.argv) > 1 and sys.argv[1] == 'build':")[0])     # fill, book, constants
sys.argv = argv
OUT3 = 'data/news/ah_spikers/brk.parquet'; STALE, S0, S1 = 600, 16200, 55800; HZ = (5, 15, 30, 60)

def one(sec, px, vol, close, entry04):
    if len(sec) < 30: return []
    rm = np.maximum.accumulate(px); prev = np.concatenate([[np.inf], rm[:-1]])
    nh = np.nonzero(px > prev)[0]
    if not len(nh): return []
    tlast = np.concatenate([[sec[0]], sec[nh[:-1]]])            # when the high it breaks was made (the previous new high, or the first bar)
    gap = sec[nh] - tlast
    sig = nh[(gap >= STALE) & (sec[nh] >= S0) & (sec[nh] <= S1)]
    if not len(sig): return []
    dv = px * vol; cdv = np.concatenate([[0.0], np.cumsum(dv)]); cnt = np.arange(len(sec) + 1)
    def win(t, w):                                              # (t − w, t]: the bars and their $
        a, b = np.searchsorted(sec, t - w, side='right'), np.searchsorted(sec, t, side='right'); return cnt[b] - cnt[a], cdv[b] - cdv[a]
    out = []
    for i in sig:
        t = int(sec[i]); g = int(gap[np.searchsorted(nh, i)])
        n60, d60 = win(t, 3600); n120, d120 = win(t, 7200); _, dprev = win(t - 3600, 3600)
        e = fill(sec, px, vol, t + 1, close)
        r = dict(t=t, stale=g, act60=n60 / min(3600, t - 14400), act120=n120 / min(7200, t - 14400), dv60=d60, pick=d60 / dprev if dprev > 0 else np.inf,
                 run=px[i] / entry04 - 1, e=e, y_close=100 * (close / e - 1), short_cover=100 * (1 - e / entry04))
        for h in HZ:
            tt = t + 1 + 60 * h; r[f'y{h}'] = 100 * ((fill(sec, px, vol, tt, close) if tt < CLOSE else close) / e - 1)
        out.append(r)
    return out

def day(args):
    d1, G = args
    f = f'{TAPE}/{d1}.parquet'
    if not os.path.exists(f): return []
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    B = con.execute(f"SELECT ticker, bucket, vwap, volume FROM '{f}' WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0 "
                    f"AND bucket >= {PM0} AND bucket < {CLOSE} ORDER BY ticker, bucket", [list(G.ticker)]).df()
    Hh = {t: g for t, g in B.groupby('ticker')}; out = []
    for row in G.itertuples():
        g = Hh.get(row.ticker)
        if g is None: continue
        for r in one(g.bucket.values, g.vwap.values.astype(float), g.volume.values.astype(float), row.close1, row.px_0400):
            r.update(ticker=row.ticker, day=row.day); out.append(r)
    return out

if len(sys.argv) > 1 and sys.argv[1] == 'build':
    t0 = time.time(); A = book(); res = []
    with Pool(3) as p:
        for r in p.imap_unordered(day, [(d1, g) for d1, g in A.groupby('day1')], chunksize=8): res.extend(r)
    pd.DataFrame(res).to_parquet(OUT3, index=False); print(f'wrote {len(res):,} signals for {len(A):,} trades, {time.time() - t0:.0f}s', flush=True); sys.exit(0)

# ---- the report ----
A = book(); A['y0'] = 100 * (1 - A.close1 / A.px_0400)
S = pd.read_parquet(OUT3).merge(A[['ticker', 'day', 'y0']], on=['ticker', 'day'])
def pf(x):
    x = x.dropna(); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
def cvar(x): q = x.quantile(0.01); return x[x <= q].mean()
YS = [f'y{h}' for h in HZ] + ['y_close']; HL = [f'{h} min' for h in HZ] + ['close']
def cell(x): return f'{x.mean():+.2f} · {pf(x):.2f}' if len(x) >= 30 else f'({len(x)})'
def table(lab, groups, D):
    print(f'| {lab} | n | ' + ' | '.join(HL) + ' |\n|---|---|' + '---|' * len(HL))
    for gl, m in groups: print(f'| {gl} | {m.sum():,} | ' + ' | '.join(cell(D[y][m]) for y in YS) + ' |')
    print()
print(f'# §49j Long on breakouts to new session highs after a busy tape ({len(S):,} signals on {S.groupby(["ticker", "day"]).ngroups:,} of {len(A):,} days)\n')
print('A breakout = a new 1 s VWAP session high (since 04:00), the previous high standing ≥ 10 min; 04:30–15:30. The long: mean % · PF at each horizon '
      '($5k fills). act60 = the share of the past hour\'s seconds with a print. Signals overlap within a day.\n')
AB = [('< 20 %', S.act60 < .2), ('20–40 %', (S.act60 >= .2) & (S.act60 < .4)), ('40–60 %', (S.act60 >= .4) & (S.act60 < .6)), ('60–80 %', (S.act60 >= .6) & (S.act60 < .8)), ('≥ 80 %', S.act60 >= .8)]
print('## All breakouts, by the past hour\'s activity\n'); table('act60', AB, S)
S30 = S[S.stale >= 1800]; print('## The high stood ≥ 30 minutes\n')
table('act60', [(l, m[S30.index]) for l, m in AB], S30)
print('## The past 2 hours\' activity (act120)\n')
table('act120', [('< 20 %', S.act120 < .2), ('20–40 %', (S.act120 >= .2) & (S.act120 < .4)), ('40–60 %', (S.act120 >= .4) & (S.act120 < .6)), ('60–80 %', (S.act120 >= .6) & (S.act120 < .8)), ('≥ 80 %', S.act120 >= .8)], S)
print('## The tape picking up: the past hour\'s $ vs the hour before (act60 ≥ 60 %)\n')
H = S.act60 >= .6
table('pick', [('< 1 ×', H & (S.pick < 1)), ('1–2 ×', H & (S.pick >= 1) & (S.pick < 2)), ('2–5 ×', H & (S.pick >= 2) & (S.pick < 5)), ('≥ 5 ×', H & (S.pick >= 5))], S)
print('## Before / after the open, and by how far the price has run over the 04:00 short\'s entry (act60 ≥ 60 %)\n')
table('when · run', [('before 09:30', H & (S.t < OPEN)), ('09:30–11:00', H & (S.t >= OPEN) & (S.t < 39600)), ('11:00–15:30', H & (S.t >= 39600)),
                     ('run < 0 (below the entry)', H & (S.run < 0)), ('run 0–50 %', H & (S.run >= 0) & (S.run < .5)), ('run ≥ 50 %', H & (S.run >= .5))], S)
print('## By era (act60 ≥ 60 % vs < 40 %)\n')
table('era', [(f'{a}–{b} · ≥ 60 %', H & (S.day >= f'{a}') & (S.day <= f'{b}-12-31')) for a, b in ((2016, 2020), (2021, 2023), (2024, 2026))] +
              [(f'{a}–{b} · < 40 %', (S.act60 < .4) & (S.day >= f'{a}') & (S.day <= f'{b}-12-31')) for a, b in ((2016, 2020), (2021, 2023), (2024, 2026))], S)
print('## AS AN EXIT: cover the 04:00 short at the first breakout meeting the rule\n')
print('| rule | covered | book Σ % · PF · worst · CVaR 1 % | covered trades: held → covered (mean) |\n|---|---|---|---|')
print(f'| none (§49) | 0 | {A.y0.sum():,.0f} · {pf(A.y0):.2f} · {A.y0.min():.0f} · {cvar(A.y0):.0f} | — |')
for lab, m in (('any breakout', S.act60 >= 0), ('act60 ≥ 50 %', S.act60 >= .5), ('act60 ≥ 60 %', S.act60 >= .6), ('act60 ≥ 70 %', S.act60 >= .7), ('act60 ≥ 80 %', S.act60 >= .8),
               ('act60 ≥ 60 % · pick ≥ 2', (S.act60 >= .6) & (S.pick >= 2)), ('act60 ≥ 60 % · from 09:30', (S.act60 >= .6) & (S.t >= OPEN)),
               ('act60 ≥ 60 % · from 11:00', (S.act60 >= .6) & (S.t >= 39600)), ('act60 ≥ 80 % · from 11:00', (S.act60 >= .8) & (S.t >= 39600)),
               ('act60 ≥ 60 % · stale ≥ 30 min', (S.act60 >= .6) & (S.stale >= 1800)), ('act60 ≥ 60 % · run ≥ 50 %', (S.act60 >= .6) & (S.run >= .5))):
    F = S[m].sort_values('t').drop_duplicates(['ticker', 'day'])[['ticker', 'day', 'short_cover']]
    B = A.merge(F, on=['ticker', 'day'], how='left'); y = B.short_cover.fillna(B.y0); c = B.short_cover.notna()
    print(f'| {lab} | {c.sum():,} | {y.sum():,.0f} · {pf(y):.2f} · {y.min():.0f} · {cvar(y):.0f} | {B.y0[c].mean():+.1f} → {y[c].mean():+.1f} % |')
