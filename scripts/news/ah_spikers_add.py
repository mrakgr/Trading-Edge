#!/usr/bin/env python3
r"""§49l — two other ENTRIES for the real ≥ +50 % after-hours spikers on D+1 (2026-12-24, user: "maybe it is a sign that we should actually be entering up 50%
from 4am and putting a stop 50-100% above that … I'd like to keep my losses under 100% if possible … should we be looking for a lot of trading activity in the
premarket spikers and only entering when it starts to fade like we do with news spikers?").
A — SHORT THE SQUEEZE: the trigger = the first 1 s VWAP ≥ the 04:00 entry × (1 + T) after the 04:00 fill (T = +25 / 50 / 100 %; or $250k traded at or above that
    level, §49f); the short at the $5k VWAP from the next second (≤ 15:30). A hard stop: a 1 s VWAP ≥ the new entry × (1 + s), s = +50 / +100 % (or none), covered
    at the $5k VWAP from the next second (a gap through fills where it fills). Exits: the close; or the 1st up-halt from 11:00 (§49k) + out 15:00. Alone, and
    with the 04:00 short (both positions, equal $).
B — THE NEWS-FADE ENTRY: at every minute mark from 04:09 to 09:30 (or to 11:00), z = (ln the last 1 s VWAP − the volume-weighted mean of ln price) / its VW s.d.,
    over the window since 04:00 / the past 9 min / the past 30 min; continuous = < 60 seconds without a print in the past 9 min. The first mark with z ≤ −1.15
    (and continuous, if required) → short at the $5k VWAP from the mark + 1; the same stops and exits.
Gross. ⚠ Many variants on one book: compare families, not decimals.
    cd research && python3 scripts/news/ah_spikers_add.py build > logs/news_ah_spikers_add.log 2>&1
    cd research && python3 scripts/news/ah_spikers_add.py > data/news/ah_spikers/add.md 2>> logs/news_ah_spikers_add.log"""
import os, sys, time
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
argv = list(sys.argv); sys.argv = ['x']
exec(open('scripts/news/ah_spikers_stops.py').read().split("if len(sys.argv) > 1 and sys.argv[1] == 'build':")[0])
sys.argv = argv
OUT5 = 'data/news/ah_spikers/add.parquet'; S15, E11 = 54000, 39600

def upmarks(sec, px):
    """§49k's up-halt proxy: the reopen seconds of the session pauses ≥ 240 s after a ≥ +5 % 5-minute move"""
    m = (sec >= OPEN) & (sec < CLOSE); i = np.nonzero(m)[0]; out = []
    if len(i) < 2: return out
    g = np.diff(sec[i])
    for kk in np.nonzero(g >= 240)[0]:
        b, a = i[kk], i[kk + 1]; j = np.searchsorted(sec, sec[b] - 300, side='right') - 1
        if px[b] >= (px[j] if j >= 0 else px[0]) * 1.05: out.append(int(sec[a]))
    return out

def manage(sec, px, vol, close, te, e, s, ups):
    """the short from te at e: hard stop s (None = none); exits 'c' = the close, 'h' = the 1st up-halt reopen from 11:00 or 15:00"""
    k0 = int(np.searchsorted(sec, te)); r = {}
    ts = -1
    if s is not None:
        hit = np.nonzero(px[k0:] >= e * (1 + s))[0]
        if len(hit): ts = int(sec[k0 + hit[0]]) + 1
    for tag in ('c', 'h'):
        cands = [CLOSE] if tag == 'c' else [S15] + [u for u in ups if u >= E11 and u > te]
        tx = min(cands); kind = 'end'
        if ts >= 0 and ts < tx: tx, kind = ts, 'stop'
        x = close if tx >= CLOSE else fill(sec, px, vol, tx, close)
        r[tag] = 100 * (1 - x / e)
    return r

def one(sec, px, vol, close, entry, te0):
    ups = upmarks(sec, px); out = {}
    # the 04:00 short's own exits (for the combination)
    m0 = manage(sec, px, vol, close, te0, entry, None, ups); out['base_c'], out['base_h'] = m0['c'], m0['h']
    a = int(np.searchsorted(sec, te0))
    dv = px * vol
    for T in (0.25, 0.5, 1.0):
        for V in (0, 250e3):
            lvl = entry * (1 + T)
            if V == 0:
                hit = np.nonzero((px[a:] >= lvl) & (sec[a:] < 55800))[0]; j = a + hit[0] if len(hit) else None
            else:
                cum = np.cumsum(np.where(px[a:] >= lvl, dv[a:], 0.0)); jj = int(np.searchsorted(cum, V))
                j = a + jj if jj < len(cum) and sec[a + jj] < 55800 else None
            tag = f'A{int(T*100)}_{int(V/1e3)}'
            out[tag + '_on'] = j is not None
            if j is None: continue
            te = int(sec[j]) + 1; e = fill(sec, px, vol, te, close); out[tag + '_t'] = te
            for s in (0.5, 1.0, None):
                m = manage(sec, px, vol, close, te, e, s, ups)
                for k, v in m.items(): out[f'{tag}_s{"x" if s is None else int(s*100)}_{k}'] = v
    # B: the news-fade entry
    lv = np.log(px); w = vol
    cw, cwx, cwx2 = np.concatenate([[0], np.cumsum(w)]), np.concatenate([[0], np.cumsum(w * lv)]), np.concatenate([[0], np.cumsum(w * lv * lv)])
    cnt = np.arange(len(sec) + 1)
    for win in ('all', '9', '30'):
        for cont in (False, True):
            for until in (OPEN, E11):
                tag = f'B{win}_{"c" if cont else "n"}_{"pre" if until == OPEN else "11"}'; out[tag + '_on'] = False
                for mk in range(14940, until, 60):
                    b = int(np.searchsorted(sec, mk, side='right'))
                    lo = int(np.searchsorted(sec, 14400 if win == 'all' else mk - (540 if win == '9' else 1800), side='right' if win != 'all' else 'left'))
                    if b - lo < 5: continue
                    W = cw[b] - cw[lo]; mu = (cwx[b] - cwx[lo]) / W; var = (cwx2[b] - cwx2[lo]) / W - mu * mu
                    if var <= 0: continue
                    z = (lv[b - 1] - mu) / np.sqrt(var)
                    if z > -1.15: continue
                    if cont:
                        n9 = b - int(np.searchsorted(sec, mk - 540, side='right'))
                        if n9 < 480: continue
                    te = mk + 1; e = fill(sec, px, vol, te, close); out[tag + '_on'] = True; out[tag + '_t'] = te; out[tag + '_px'] = e / entry - 1
                    for s in (0.5, 1.0, None):
                        m = manage(sec, px, vol, close, te, e, s, ups)
                        for k, v in m.items(): out[f'{tag}_s{"x" if s is None else int(s*100)}_{k}'] = v
                    break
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
        r = one(g.bucket.values, g.vwap.values.astype(float), g.volume.values.astype(float), row.close1, row.entry, row.t_entry + 1)
        r.update(ticker=row.ticker, day=row.day); out.append(r)
    return out

if len(sys.argv) > 1 and sys.argv[1] == 'build':
    t0 = time.time(); A = book().merge(pd.read_parquet(OUT)[['ticker', 'day', 'entry', 't_entry']], on=['ticker', 'day']); res = []
    with Pool(3) as p:
        for r in p.imap_unordered(day, [(d1, g) for d1, g in A.groupby('day1')], chunksize=8): res.extend(r)
    pd.DataFrame(res).to_parquet(OUT5, index=False); print(f'wrote {len(res):,}, {time.time() - t0:.0f}s', flush=True); sys.exit(0)

# ---- the report ----
A = book().merge(pd.read_parquet(OUT5), on=['ticker', 'day'])
def pf(x):
    x = x.dropna(); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
def cvar(x): x = x.dropna(); q = x.quantile(0.01); return x[x <= q].mean()
ERA = [('2016–20', A.day <= '2020-12-31'), ('2021–23', (A.day > '2020-12-31') & (A.day <= '2023-12-31')), ('2024–26', A.day > '2023-12-31')]
def line(lab, y):
    y = y.dropna()
    return (f'| {lab} | {len(y):,} | {y.sum():,.0f} | {y.mean():+.2f} | {pf(y):.2f} | {pf(y.sort_values().iloc[:-3]):.2f} | {y.min():.0f} | {cvar(y):.1f} | '
            f'{(y < -100).sum()} | ' + ' / '.join(f'{pf(y[m.loc[y.index]]):.2f}' for _, m in ERA) + ' |')
HD = '| variant | trades | Σ % | mean | PF | w/o top 3 | worst | CVaR 1 % | < −100 % | 2016–20 / 2021–23 / 2024–26 |\n|---|---|---|---|---|---|---|---|---|---|'
print(f'# §49l Other entries for the real ≥ +50 % after-hours spikers ({len(A):,} days)\n')
print('Exit c = the close; h = the 1st up-halt from 11:00 (§49k) or out 15:00. Stop = the hard stop over the variant\'s own entry. Gross.\n')
print('## The 04:00 short (the reference)\n'); print(HD)
print(line('04:00 short · no stop · close', A.base_c)); print(line('04:00 short · no stop · halt 11 + 15:00', A.base_h))
print('\n## A — short the squeeze at +T % over the 04:00 entry (alone)\n'); print(HD)
for T in (25, 50, 100):
    for V in (0, 250):
        for s in ('x', '50', '100'):
            for k in ('c', 'h'):
                c = f'A{T}_{V}_s{s}_{k}'
                if c in A: print(line(f'+{T} %{" · $250k" if V else ""} · stop {"none" if s == "x" else "+" + s + " %"} · {"close" if k == "c" else "halt 11 + 15:00"}', A[c]))
    print('| | | | | | | | | | |')
print('\n## A + the 04:00 short together (every day: the 04:00 short; the squeeze short added when it triggers; equal $; halt 11 + 15:00 on both)\n'); print(HD)
print(line('04:00 short alone', A.base_h))
for T in (50, 100):
    for s in ('50', '100'):
        c = f'A{T}_0_s{s}_h'; print(line(f'04:00 + the +{T} % short (stop +{s} %)', A.base_h + A[c].fillna(0)))
print('\n## B — the news-fade entry: the first minute with z ≤ −1.15\n'); print(HD)
for win, wl in (('all', 'since 04:00'), ('9', 'past 9 min'), ('30', 'past 30 min')):
    for cont in ('n', 'c'):
        for until in ('pre', '11'):
            for s in ('x', '100'):
                for k in ('c', 'h'):
                    c = f'B{win}_{cont}_{until}_s{s}_{k}'
                    if c in A: print(line(f'z {wl}{" · continuous" if cont == "c" else ""} · to {"09:30" if until == "pre" else "11:00"} · stop {"none" if s == "x" else "+100 %"} · {"close" if k == "c" else "halt 11 + 15:00"}', A[c]))
print('\nB: where it enters vs the 04:00 entry (median): ' + ', '.join(f'{w} {100 * A[f"B{w}_c_pre_px"].median():+.1f} % ({A[f"B{w}_c_pre_on"].mean():.0%} trade)' for w in ('all', '9', '30')))
