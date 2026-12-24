#!/usr/bin/env python3
r"""§49g — the after-hours spikers as an OPENING-RANGE BREAKDOWN (2026-12-24, user: "Maybe we should play this like an ORB system. What if we waited for the
4-4:30 range to be established and went short at the bottom end and put a stop at the higher end? … When these squeezes happen, what is the volume like? …
Maybe we should consider cutting the trade on an influx of volume and getting back in if it goes below the bottom of the range again").
The book: §49c's real ≥ +50 % spikes. D+1's RANGE = the 1 s VWAPs 04:00:00–04:29:59 (H, L; its $ → the range's $ per 5 minutes, B5). From 04:30: SHORT when
a 1 s VWAP < L (the $5k VWAP from the next second); COVER on the stop (the $5k VWAP from the next second); RE-ENTER on a new 1 s VWAP < L (up to 3 times);
the last leg covered at the close (the last 1 s VWAP ≤ 16:00) or at 13:00 (no entries after). Stops:
  none      hold to the exit
  H         a 1 s VWAP > H (the range high)
  H·$250k   $250k traded above H since the leg's entry
  vol k     an INFLUX: the trailing 5-minute $ ≥ k × B5 while the price is above the leg's entry (k = 3 / 5 / 10)
  H|vol 5   either
Each leg's % is of its own entry; a trade's result = the sum of its legs (equal $). Gross, no fees / borrow. Also the volume at the squezes: the trailing 5-minute
$ over B5 at D+1's high (after 04:30), for the trades that lose > 50 % held from 04:00 vs the rest.
    cd research && python3 scripts/news/ah_spikers_orb.py build > logs/news_ah_spikers_orb.log 2>&1
    cd research && python3 scripts/news/ah_spikers_orb.py > data/news/ah_spikers/orb.md 2>> logs/news_ah_spikers_orb.log"""
import os, sys, time
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
sys.argv_ = list(sys.argv); sys.argv = ['x']
exec(open('scripts/news/ah_spikers_stops.py').read().split("if len(sys.argv) > 1 and sys.argv[1] == 'build':")[0])   # fill, book, TAPE, constants
sys.argv = sys.argv_
OUT2 = 'data/news/ah_spikers/orb.parquet'; R0, R1, E13 = 14400, 16200, 46800; MAXRE = 3
STOPS = ['none', 'H', 'H250', 'vol3', 'vol5', 'vol10', 'Hvol5']

def run(sec, px, vol, dv, L, H, stop, infl, close, last_entry, exit_t, maxre):
    i = int(np.searchsorted(sec, R1)); legs = []; first = -1
    while len(legs) <= maxre:
        js = np.nonzero((px[i:] < L) & (sec[i:] < last_entry))[0]
        if not len(js): break
        te = int(sec[i + js[0]]) + 1; e = fill(sec, px, vol, te, close); k0 = int(np.searchsorted(sec, te))
        if first < 0: first = te
        end = int(np.searchsorted(sec, exit_t)); s = None
        if stop != 'none' and k0 < end:
            seg = slice(k0, end); m = np.zeros(end - k0, bool)
            if stop in ('H', 'Hvol5'): m |= px[seg] > H
            if stop == 'H250': m |= np.cumsum(np.where(px[seg] > H, dv[seg], 0.0)) >= 2.5e5
            if stop.startswith('vol') or stop == 'Hvol5': m |= infl[stop][seg] & (px[seg] > e)
            ss = np.nonzero(m)[0]; s = k0 + ss[0] if len(ss) else None
        if s is not None:
            tx = int(sec[s]) + 1; legs.append(100 * (1 - fill(sec, px, vol, tx, close) / e)); i = int(np.searchsorted(sec, tx))
            if i >= len(sec): break
        else:
            x = close if exit_t >= CLOSE else fill(sec, px, vol, exit_t, close)
            legs.append(100 * (1 - x / e)); break
    return (sum(legs) if legs else 0.0), len(legs), first

def one(sec, px, vol, close, entry04):
    r_ = (sec >= R0) & (sec < R1)
    if r_.sum() < 5: return None
    dv = px * vol; H, L = px[r_].max(), px[r_].min(); B5 = dv[r_].sum() / 6
    if B5 <= 0: return None
    c = np.cumsum(dv); lo = np.searchsorted(sec, sec - 300, side='right') - 1
    t5 = c - np.where(lo >= 0, c[np.maximum(lo, 0)], 0.0)                     # the trailing 5-minute $ at each bar
    infl = {f'vol{k}': t5 >= k * B5 for k in (3, 5, 10)}; infl['Hvol5'] = infl['vol5']
    out = dict(H=H, L=L, B5=B5, entry04=entry04)
    aft = sec >= R1
    if aft.any():
        j = np.nonzero(aft)[0][int(np.argmax(px[aft]))]; out.update(t_hi=int(sec[j]), hi=float(px[j]), vr_at_hi=float(t5[j] / B5),
                                                                  vr_max=float((t5[aft] / B5).max()), vr_max_t=int(sec[np.nonzero(aft)[0][int(np.argmax(t5[aft]))]]))
    for st in STOPS:
        for tag, le, ex, mr in (('c', 55800, CLOSE, MAXRE), ('c0', 55800, CLOSE, 0), ('t13', E13, E13, MAXRE)):
            y, n, f0 = run(sec, px, vol, dv, L, H, st, infl, close, le, ex, mr)
            out[f'{st}_{tag}_y'] = y; out[f'{st}_{tag}_n'] = n
            if st == 'none' and tag == 'c': out['t_first'] = f0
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
        r = one(g.bucket.values, g.vwap.values.astype(float), g.volume.values.astype(float), row.close1, row.px_0400)
        if r: r.update(ticker=row.ticker, day=row.day); out.append(r)
    return out

if len(sys.argv) > 1 and sys.argv[1] == 'build':
    t0 = time.time(); A = book(); res = []
    with Pool(3) as p:
        for r in p.imap_unordered(day, [(d1, g) for d1, g in A.groupby('day1')], chunksize=8): res.extend(r)
    pd.DataFrame(res).to_parquet(OUT2, index=False); print(f'wrote {len(res):,} of {len(A):,}, {time.time() - t0:.0f}s', flush=True); sys.exit(0)

# ---- the report ----
A = book().merge(pd.read_parquet(OUT2), on=['ticker', 'day'], how='inner')
A['y04'] = 100 * (1 - A.close1 / A.px_0400)
def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
def cvar(x): q = x.quantile(0.01); return x[x <= q].mean()
ERA = [('2016–20', A.day <= '2020-12-31'), ('2021–23', (A.day > '2020-12-31') & (A.day <= '2023-12-31')), ('2024–26', A.day > '2023-12-31')]
def line(lab, y, n=None, traded=None):
    tr = traded if traded is not None else pd.Series(True, index=y.index); z = y[tr]
    return (f'| {lab} | {tr.sum():,} | {z.sum():,.0f} | {z.mean():+.2f} | {pf(z):.2f} | {z.min():.0f} | {cvar(z):.1f} | {(z < -100).sum()} | '
            + (f'{n[tr].mean():.2f} | ' if n is not None else '1 | ') + ' / '.join(f'{pf(z[m.loc[z.index]]):.2f}' for _, m in ERA) + ' |')
print(f'# §49g The real ≥ +50 % after-hours spikers as an opening-range breakdown ({len(A):,} trades with a 04:00–04:30 range)\n')
tr = A.t_first > 0
print(f'The range: median width (H / L − 1) {100 * (A.H / A.L - 1).median():.1f} %, the 04:00 entry vs L {100 * (A.entry04 / A.L - 1).median():+.1f} % (median); '
      f'a break below L by 15:30 on {tr.mean():.0%} ({100 * (A.t_first[tr] < OPEN).mean():.0f} % of them before 09:30).\n')
print('trades · Σ % · mean · PF · worst · CVaR 1 % · < −100 % · legs a trade · PF by era. The ORB rows count only the trades that broke L.\n')
print('| variant | trades | Σ % | mean | PF | worst | CVaR 1 % | < −100 % | legs | 2016–20 / 2021–23 / 2024–26 |\n|---|---|---|---|---|---|---|---|---|---|')
print(line('§49: short at 04:00, to the close (all)', A.y04))
print(line('§49: short at 04:00, to the close — the trades that broke L', A.y04, traded=tr))
for st, lab in (('none', 'no stop'), ('H', 'stop H'), ('H250', 'stop H · $250k'), ('vol3', 'influx 3×'), ('vol5', 'influx 5×'), ('vol10', 'influx 10×'), ('Hvol5', 'H or influx 5×')):
    for tag, tl in (('c0', 'to the close, no re-entry'), ('c', 'to the close, ≤ 3 re-entries'), ('t13', 'out 13:00, ≤ 3 re-entries')):
        if st == 'none' and tag != 'c' and tag != 't13': continue
        print(line(f'ORB · {lab} · {tl}', A[f'{st}_{tag}_y'], A[f'{st}_{tag}_n'], tr))
print('\n## The volume at the squeezes (the trailing 5-minute $ over the range\'s 5-minute $, B5)\n')
A['loss50'] = A.y04 < -50
print('| trades | n | at D+1\'s high (after 04:30): median · p75 · p90 | the day\'s max ratio: median | the high before 09:30 |\n|---|---|---|---|---|')
for lab, m in (('lose > 50 % held from 04:00', A.loss50), ('lose 0–50 %', (A.y04 < 0) & ~A.loss50), ('win', A.y04 >= 0)):
    v = A.vr_at_hi[m]
    print(f'| {lab} | {m.sum():,} | {v.median():.1f} · {v.quantile(.75):.1f} · {v.quantile(.9):.1f} | {A.vr_max[m].median():.1f} | {(A.t_hi[m] < OPEN).mean():.0%} |')
print('\nShare of trades whose trailing 5-minute $ ever reaches k × B5 after 04:30: ' + ', '.join(
      f'{k}×: losers > 50 % {(A.vr_max[A.loss50] >= k).mean():.0%} vs winners {(A.vr_max[A.y04 >= 0] >= k).mean():.0%}' for k in (3, 5, 10, 20)))
