#!/usr/bin/env python3
r"""§49k — an UP-HALT stop for the 04:00 short of the real ≥ +50 % after-hours spikers (2026-12-24, user: "Test the up-halt stop next"; §49h: the worst losers are
LULD halt chains — TPST 45 pauses of ~5 min). An UP-HALT (proxy, the research tape has no halt messages): a pause with no print ≥ 240 s inside 09:30–16:00 (LULD
runs in the session only), the last 1 s VWAP before it ≥ 5 % over the 1 s VWAP 5 minutes earlier (the last at or before). The stop covers at the $5k VWAP from the
REOPEN (the first print after the pause). Variants: after the 1st / 2nd / 3rd up-halt; only if the short is underwater at the reopen (the reopen's price > the
entry); armed from 11:00; and with M2 · BRK from 13:00 (§49d) — the first exit wins. Gross.
    cd research && python3 scripts/news/ah_spikers_halt.py build > logs/news_ah_spikers_halt.log 2>&1
    cd research && python3 scripts/news/ah_spikers_halt.py > data/news/ah_spikers/halt.md 2>> logs/news_ah_spikers_halt.log"""
import os, sys, time
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
argv = list(sys.argv); sys.argv = ['x']
exec(open('scripts/news/ah_spikers_stops.py').read().split("if len(sys.argv) > 1 and sys.argv[1] == 'build':")[0])
sys.argv = argv
OUT4 = 'data/news/ah_spikers/halt.parquet'; PAUSE, UP = 240, 0.05

def one(sec, px, vol, close, entry):
    m = (sec >= OPEN) & (sec < CLOSE); i = np.nonzero(m)[0]
    r = dict(n_up=0, n_dn=0)
    if len(i) < 2: return r
    g = np.diff(sec[i]); k = np.nonzero(g >= PAUSE)[0]                     # pauses between consecutive session prints
    ups = []
    for kk in k:
        b, a = i[kk], i[kk + 1]                                             # the last print before, the reopen
        j = np.searchsorted(sec, sec[b] - 300, side='right') - 1
        ref = px[j] if j >= 0 else px[0]
        if px[b] >= ref * (1 + UP): ups.append((int(sec[b]), int(sec[a]), float(px[b]), float(px[a])))
        elif px[b] <= ref * (1 - UP): r['n_dn'] += 1
    r['n_up'] = len(ups); r['pause_total'] = int(g[k].sum()) if len(k) else 0
    for n in (1, 2, 3):
        for tag, cond in (('any', lambda u: True), ('uw', lambda u: u[3] > entry), ('11', lambda u: u[1] >= 39600)):
            q = [u for u in ups if cond(u)]
            kk_ = f'h{n}{tag}'
            if len(q) >= n: t = q[n - 1][1]; r[kk_ + '_t'] = t; r[kk_ + '_x'] = fill(sec, px, vol, t, close)
            else: r[kk_ + '_t'] = -1; r[kk_ + '_x'] = np.nan
    if ups: r['first_up_t'] = ups[0][0]; r['first_reopen_px'] = ups[0][3]
    return r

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
        r.update(ticker=row.ticker, day=row.day); out.append(r)
    return out

if len(sys.argv) > 1 and sys.argv[1] == 'build':
    t0 = time.time(); A = book(); res = []
    with Pool(3) as p:
        for r in p.imap_unordered(day, [(d1, g) for d1, g in A.groupby('day1')], chunksize=8): res.extend(r)
    pd.DataFrame(res).to_parquet(OUT4, index=False); print(f'wrote {len(res):,}, {time.time() - t0:.0f}s', flush=True); sys.exit(0)

# ---- the report ----
A = book().merge(pd.read_parquet(OUT), on=['ticker', 'day']).merge(pd.read_parquet(OUT4), on=['ticker', 'day'])
A['y0'] = 100 * (1 - A.close1 / A.entry)
def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
def cvar(x): q = x.quantile(0.01); return x[x <= q].mean()
ERA = [('2016–20', A.day <= '2020-12-31'), ('2021–23', (A.day > '2020-12-31') & (A.day <= '2023-12-31')), ('2024–26', A.day > '2023-12-31')]
print(f'# §49k An up-halt stop on the 04:00 short ({len(A):,} real ≥ +50 % spikes)\n')
q = A.y0.rank(pct=True)
print('## How often the up-halts (proxy) come, by the trade\'s result held to the close\n')
print('| trades | n | ≥ 1 up-halt | ≥ 2 | ≥ 3 | mean up-halts | ≥ 1 down-halt |\n|---|---|---|---|---|---|---|')
for lab, m in (('worst 1 %', q <= .01), ('worst 1–5 %', (q > .01) & (q <= .05)), ('worst 5–25 %', (q > .05) & (q <= .25)), ('best 75 %', q > .25), ('all', q > 0)):
    x = A[m]; print(f'| {lab} | {m.sum():,} | {(x.n_up >= 1).mean():.0%} | {(x.n_up >= 2).mean():.0%} | {(x.n_up >= 3).mean():.0%} | {x.n_up.mean():.2f} | {(x.n_dn >= 1).mean():.0%} |')
def comb(keys):
    T = np.column_stack([np.where(A[k + '_t'] >= 0, A[k + '_t'], np.inf) for k in keys]); j = T.argmin(1); tm = T.min(1)
    X = np.column_stack([A[k + '_x'] for k in keys])[np.arange(len(A)), j]
    return pd.Series(np.where(np.isfinite(tm), 100 * (1 - X / A.entry), A.y0), index=A.index), pd.Series(np.isfinite(tm), index=A.index)
print('\n## The stops (Σ % · PF · PF w/o top 3 · worst · CVaR 1 % · < −100 % · fired · held → stopped (the fired trades\' mean) · PF by era)\n')
print('| stop | Σ % | PF | w/o top 3 | worst | CVaR 1 % | < −100 % | fired | held → stopped | 2016–20 / 2021–23 / 2024–26 |\n|---|---|---|---|---|---|---|---|---|---|')
V = [('none', []), ('1st up-halt', ['h1any']), ('2nd up-halt', ['h2any']), ('3rd up-halt', ['h3any']), ('1st up-halt, underwater', ['h1uw']),
     ('2nd up-halt, underwater', ['h2uw']), ('1st up-halt from 11:00', ['h111']), ('2nd up-halt from 11:00', ['h211']),
     ('M2 · BRK 13:00 (§49d)', ['brkM2_1300']), ('1st up-halt, underwater + M2 · BRK 13:00', ['h1uw', 'brkM2_1300']),
     ('2nd up-halt + M2 · BRK 13:00', ['h2any', 'brkM2_1300']), ('1st up-halt, underwater + out 13:00', ['h1uw', 'time1300']),
     ('⭐ 1st up-halt from 11:00 + M2 · BRK 13:00', ['h111', 'brkM2_1300']), ('1st up-halt from 11:00 + out 13:00', ['h111', 'time1300']),
     ('1st up-halt from 11:00 + out 15:00', ['h111', 'time1500'])]
for lab, ks in V:
    if ks: y, f = comb(ks)
    else: y, f = A.y0, pd.Series(False, index=A.index)
    st = f'{A.y0[f].mean():+.1f} → {y[f].mean():+.1f} %' if f.any() else '—'
    print(f'| {lab} | {y.sum():,.0f} | {pf(y):.2f} | {pf(y.sort_values().iloc[:-3]):.2f} | {y.min():.0f} | {cvar(y):.1f} | {(y < -100).sum()} | {f.mean():.1%} | {st} | '
          + ' / '.join(f'{pf(y[m.loc[A.index]]):.2f}' for _, m in ERA) + ' |')
print('\n## The worst 15 held, under the up-halt stops\n')
y1, _ = comb(['h111']); y2, _ = comb(['h111', 'brkM2_1300']); y3, _ = comb(['h111', 'time1300'])
W = A.assign(a=y1, b=y2, c=y3).nsmallest(15, 'y0')
print('| D+1 | ticker | up-halts | held | 1st up-halt from 11:00 | + M2 · BRK 13:00 | + out 13:00 |\n|---|---|---|---|---|---|---|')
for r in W.itertuples(): print(f'| {r.day1} | {r.ticker} | {r.n_up} | {r.y0:.0f} | {r.a:.0f} | {r.b:.0f} | {r.c:.0f} |')
