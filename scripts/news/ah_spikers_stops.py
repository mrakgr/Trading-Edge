#!/usr/bin/env python3
r"""§49b — STOPS for the 04:00 short of the after-hours spikers (2026-12-24, user: "Let's do the stop study next"; §49's tail: TPST −952 %, TDIC −663 % …).
The book: §49's ≥ +50 % spikes (CS / ADRC, no split, ≥ $50k and ≥ 60 traded seconds after hours), short at the $5k VWAP from 04:00 on D+1 (to 09:30),
covered at D+1's last 1 s VWAP ≤ 16:00 unless a stop fires first. Every stop is watched from the second after the entry fill; its exit fills at the $5k VWAP
from the second after the trigger, no time cap (a shortfall fills at the close — GH-13's fill), so a gap through the stop costs what it costs.
  cap c      the first 1 s VWAP ≥ entry × (1 + c), c = 25 / 50 / 75 / 100 / 150 %
  ew·any th  GH-13's volatility stop: 30-PRESENT-bar slots, the bias-corrected EWMA of |slot-VWAP log return| (hl 10 slots), ≥ th bp after W = 3 returns
  ew·up th   the same, only when the slot VWAP is above the one 10 slots back (the window moved against the short)
  th = 350 / 500 / 700 / 1000 / 1500 bp
    cd research && python3 scripts/news/ah_spikers_stops.py build > logs/news_ah_spikers_stops.log 2>&1
    cd research && python3 scripts/news/ah_spikers_stops.py > data/news/ah_spikers/stops.md 2>> logs/news_ah_spikers_stops.log"""
import os, sys, time
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
TAPE, OUT = 'data/intraday_1s_slim', 'data/news/ah_spikers/stops.parquet'
CAPS = (0.25, 0.50, 0.75, 1.00, 1.50); THS = (350, 500, 700, 1000, 1500); W, HL, BACK = 3, 10.0, 10
PM0, OPEN, CLOSE, LAST, INF = 14400, 34200, 57600, 55800, 10 ** 9

def fill(sec, px, vol, t, close):
    a = np.searchsorted(sec, t)
    if a >= len(sec): return close
    dv = np.cumsum(px[a:] * vol[a:]); k = np.searchsorted(dv, 5000.0)
    if k < len(dv): return dv[k] / vol[a:a + k + 1].sum()
    return 5000.0 / (vol[a:].sum() + (5000.0 - dv[-1]) / close)

def ew_series(sec, px, vol, a):
    n = (len(sec) - a) // 30
    if n < 2: return np.array([]), np.array([]), np.array([], int), np.array([], bool)
    p, v = px[a:a + 30 * n].reshape(n, 30), vol[a:a + 30 * n].reshape(n, 30)
    sv = (p * v).sum(1) / v.sum(1); tdec = sec[a + 30 * np.arange(n) + 29]
    ar = np.abs(np.diff(np.log(sv))); al = 1 - 0.5 ** (1 / HL); num = den = 0.0; ew = np.empty(n - 1)
    for i, x in enumerate(ar):
        num = (1 - al) * num + al * x; den = (1 - al) * den + al; ew[i] = 1e4 * num / den
    k = np.arange(1, n); up = sv[k] > sv[np.maximum(k - BACK, 0)]
    return tdec[k], ew, k, up

def one(sec, px, vol, close, ah_hi):
    m = sec < OPEN; dv = np.cumsum(px[m] * vol[m])
    if not len(dv) or dv[-1] < 5000.0: return None
    k = int(np.searchsorted(dv, 5000.0)); e = dv[k] / vol[:k + 1].sum(); te = int(sec[k])
    r = dict(entry=e, t_entry=te); a = k + 1
    if a < len(sec): j = a + int(np.argmax(px[a:])); r.update(hi_after=float(px[j]), t_hi=int(sec[j]))  # D+1's high after the entry, and WHEN
    for c in CAPS:
        hit = np.nonzero(px[a:] >= e * (1 + c))[0]
        r[f'cap{int(c*100)}_t'] = int(sec[a + hit[0]]) + 1 if len(hit) else -1
        r[f'cap{int(c*100)}_x'] = fill(sec, px, vol, int(sec[a + hit[0]]) + 1, close) if len(hit) else np.nan
    for c in (0.0, 0.25, 0.5):                                 # the evening's high taken out (by c): the fade's thesis broken
        hit = np.nonzero(px[a:] >= ah_hi * (1 + c))[0]
        r[f'hi{int(c*100)}_t'] = int(sec[a + hit[0]]) + 1 if len(hit) else -1
        r[f'hi{int(c*100)}_x'] = fill(sec, px, vol, int(sec[a + hit[0]]) + 1, close) if len(hit) else np.nan
    for c in (0.5, 1.0):                                       # the cap from 09:30 only (the premarket's moves ignored)
        hit = np.nonzero((px[a:] >= e * (1 + c)) & (sec[a:] >= OPEN))[0]
        r[f'rcap{int(c*100)}_t'] = int(sec[a + hit[0]]) + 1 if len(hit) else -1
        r[f'rcap{int(c*100)}_x'] = fill(sec, px, vol, int(sec[a + hit[0]]) + 1, close) if len(hit) else np.nan
    for hm, tt in (('1030', 37800), ('1200', 43200), ('1300', 46800), ('1400', 50400), ('1500', 54000)):   # a TIME stop: cover at the $5k VWAP from tt
        r[f'time{hm}_x'] = fill(sec, px, vol, tt, close); r[f'time{hm}_t'] = tt
    # ---- §49d the GapFader HV stops (user 2026-12-24: "What if we only armed the volatility stop after the open the same as in the HV systems? Also, we had
    # separate price stops that would only be armed past 11 ET"): GH-13g's EWMA from 09:30 (off < 09:35 · 700 · 500 · 350 from 09:45, to 15:30), flat 700 / 1000
    # from 09:30; GH-22/24's levels: H30 = the 09:30–10:00 high, V30 = that bar's VWAP, M2 = max(V30, the 10:00–10:30 bar's VWAP); BAR = the 30 m bar's VWAP
    # above the level at a half-hour mark (the $5k fill from the mark), LAST = the last price at a mark, BRK = a 1 s break (the $5k fill from the next second).
    o = max(a, int(np.searchsorted(sec, OPEN)))
    t9, ew9, k9, _ = ew_series(sec, px, vol, o)
    sched = np.where(t9 < 34500, INF, np.where(t9 < 34800, 700, np.where(t9 < 35100, 500, 350))) if len(t9) else np.array([])
    for nm_, thr in (('hvvol', sched), ('hvvol700', 700), ('hvvol1000', 1000)):
        hit = (k9 >= W) & (t9 < LAST) & (ew9 >= thr) if len(t9) else np.array([], bool)
        if len(hit) and hit.any():
            i = int(np.argmax(hit)); tt = int(t9[i]) + 1; r[nm_ + '_t'] = tt; r[nm_ + '_x'] = fill(sec, px, vol, tt, close)
        else: r[nm_ + '_t'] = -1; r[nm_ + '_x'] = np.nan
    def bvw(lo, hi):
        m = (sec >= lo) & (sec < hi); return (px[m] * vol[m]).sum() / vol[m].sum() if m.any() else np.nan
    w1 = (sec >= OPEN) & (sec < 36000); v1, v2 = bvw(OPEN, 36000), bvw(36000, 37800)
    lv = dict(H30=px[w1].max() if w1.any() else np.nan, V30=v1, M2=np.nanmax([v1, v2]) if np.isfinite([v1, v2]).any() else np.nan)
    aft = sec > sec[k]                                         # only after the entry fill
    for L, trig, arm in (('V30', 'bar', 37800), ('V30', 'bar', 39600), ('V30', 'last', 37800), ('H30', 'brk', 39600), ('M2', 'brk', 46800)):
        kk_ = f'{trig}{L}_{arm // 3600}{arm % 3600 // 60:02d}'; r[kk_ + '_t'] = -1; r[kk_ + '_x'] = np.nan
        if not np.isfinite(lv[L]): continue
        if trig == 'brk':
            hit = np.nonzero(aft & (sec >= arm) & (sec < LAST) & (px > lv[L]))[0]
            if len(hit): tt = int(sec[hit[0]]) + 1; r[kk_ + '_t'] = tt; r[kk_ + '_x'] = fill(sec, px, vol, tt, close)
            continue
        for mk in range(arm, LAST, 1800):
            if trig == 'bar': v = bvw(mk - 1800, mk)
            else:
                j = np.searchsorted(sec, mk) - 1; v = px[j] if j >= 0 and sec[j] >= mk - 1800 else np.nan
            if np.isfinite(v) and v > lv[L]: r[kk_ + '_t'] = mk; r[kk_ + '_x'] = fill(sec, px, vol, mk, close); break
    r['time1530_t'] = LAST; r['time1530_x'] = fill(sec, px, vol, LAST, close)
    # ---- §49f a VOLUME-CONFIRMED cap (user 2026-12-24: "only cover if 100k-1m has traded above our stop price"): the stop = entry × (1 + c); it fires
    # once $V has traded (1 s VWAP ≥ the stop, its $ summed from the entry on) — the second it is reached; the cover = the $5k VWAP from the next second
    for c in (0.25, 0.5, 1.0):
        cum = np.cumsum(np.where(px[a:] >= e * (1 + c), px[a:] * vol[a:], 0.0))
        for V in (1e5, 2.5e5, 5e5, 1e6):
            kk_ = f'vcap{int(c*100)}_{int(V/1e3)}k'; j = int(np.searchsorted(cum, V)) if len(cum) else 0
            if len(cum) and j < len(cum): tt = int(sec[a + j]) + 1; r[kk_ + '_t'] = tt; r[kk_ + '_x'] = fill(sec, px, vol, tt, close)
            else: r[kk_ + '_t'] = -1; r[kk_ + '_x'] = np.nan
    t, ew, kk, up = ew_series(sec, px, vol, a)
    for th in THS:
        for tag, cond in (('any', np.ones(len(t), bool)), ('up', up)):
            hit = (kk >= W) & (ew >= th) & cond if len(t) else np.array([], bool)
            if len(hit) and hit.any():
                i = int(np.argmax(hit)); tt = int(t[i]) + 1
                r[f'ew{tag}{th}_t'] = tt; r[f'ew{tag}{th}_x'] = fill(sec, px, vol, tt, close)
            else:
                r[f'ew{tag}{th}_t'] = -1; r[f'ew{tag}{th}_x'] = np.nan
    return r

def day(args):
    d1, G = args
    f = f'{TAPE}/{d1}.parquet'
    if not os.path.exists(f): return []
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    B = con.execute(f"SELECT ticker, bucket, vwap, volume FROM '{f}' WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0 "
                    f"AND bucket >= {PM0} AND bucket < {CLOSE} ORDER BY ticker, bucket", [list(G.ticker)]).df()
    H = {t: g for t, g in B.groupby('ticker')}; out = []
    for row in G.itertuples():
        g = H.get(row.ticker)
        if g is None: continue
        r = one(g.bucket.values, g.vwap.values.astype(float), g.volume.values.astype(float), row.close1, row.ah_hi)
        if r: r.update(ticker=row.ticker, day=row.day); out.append(r)
    return out

def book():
    A = pd.read_parquet('data/news/ah_spikers/events.parquet').drop_duplicates(['ticker', 'day'])
    A = A[A.type.isin(['CS', 'ADRC']) & ~A.split & (A.ah_dv >= 50e3) & (A.ah_secs >= 60) & A.close1.notna() & (A.ah_ret >= 0.5) & A.px_0400.notna()].copy()
    if os.environ.get('AH_ALL') == '1': return A                 # §49b as first run: every ≥ +50 % spike
    P = pd.read_parquet('data/news/ah_spikers/persist.parquet')[['ticker', 'day', 'real']]   # §49c: the REAL spikes only (the default from §49d)
    return A.merge(P, on=['ticker', 'day'], how='left').loc[lambda x: x.real.fillna(False).astype(bool)].copy()

if len(sys.argv) > 1 and sys.argv[1] == 'build':
    t0 = time.time(); A = book(); res = []
    with Pool(4) as p:
        for r in p.imap_unordered(day, [(d1, g) for d1, g in A.groupby('day1')], chunksize=8): res.extend(r)
    pd.DataFrame(res).to_parquet(OUT, index=False); print(f'wrote {len(res):,} of {len(A):,}, {time.time() - t0:.0f}s', flush=True); sys.exit(0)

# ---- the report ----
A = book().merge(pd.read_parquet(OUT), on=['ticker', 'day'], how='inner')
A['y0'] = 100 * (1 - A.close1 / A.entry)
def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
V = [('no stop', None)] + [(f'cap +{int(c*100)} %', f'cap{int(c*100)}') for c in CAPS] + \
    [(f'ew·{tag} {th}', f'ew{tag}{th}') for tag in ('any', 'up') for th in THS] + \
    [(f'the AH high +{c} %', f'hi{c}') for c in (0, 25, 50)] + [(f'cap +{c} % from 09:30', f'rcap{c}') for c in (50, 100)] + \
    [(f'time: cover at {hm[:2]}:{hm[2:]}', f'time{hm}') for hm in ('1030', '1200', '1300', '1400', '1500', '1530')] + \
    [('HV vol from 09:30 (off · 700 · 500 · 350)', 'hvvol'), ('HV vol from 09:30, flat 700', 'hvvol700'), ('HV vol from 09:30, flat 1000', 'hvvol1000'),
     ('V30 · BAR from 10:30', 'barV30_1030'), ('V30 · BAR from 11:00', 'barV30_1100'), ('V30 · LAST from 10:30', 'lastV30_1030'),
     ('H30 · BRK from 11:00', 'brkH30_1100'), ('M2 · BRK from 13:00', 'brkM2_1300')]
COMBOS = [('⭐ U0930 prod: HV vol + V30 · BAR 11:00 + out 15:30', ['hvvol', 'barV30_1100', 'time1530']),
          ('HV vol + V30 · BAR 11:00 (to the close)', ['hvvol', 'barV30_1100']),
          ('HV vol + V30 · BAR 11:00 + out 13:00', ['hvvol', 'barV30_1100', 'time1300']),
          ('HV vol + out 13:00', ['hvvol', 'time1300']),
          ('V30 · BAR 11:00 + out 13:00', ['barV30_1100', 'time1300']),
          ('HV vol + H30 · BRK 11:00 + out 15:30', ['hvvol', 'brkH30_1100', 'time1530']),
          ('cap +100 % from 09:30 + out 13:00', ['rcap100', 'time1300'])]
for lab, ks in COMBOS:                                             # the first exit wins
    k = 'c' + str(abs(hash(lab)) % 10 ** 6); T = np.column_stack([np.where(A[c + '_t'] >= 0, A[c + '_t'], np.inf) for c in ks])
    j = T.argmin(1); tmin = T.min(1); xs = np.column_stack([A[c + '_x'] for c in ks])[np.arange(len(A)), j]
    A[k + '_t'] = np.where(np.isfinite(tmin), tmin, -1); A[k + '_x'] = np.where(np.isfinite(tmin), xs, np.nan); V.append((lab, k))
for lab, k in V:
    if k and 'y_' + k not in A: A['y_' + k] = np.where(A[k + '_t'] >= 0, 100 * (1 - A[k + '_x'] / A.entry), A.y0)
ERA = [('2016–20', A.day <= '2020-12-31'), ('2021–23', (A.day > '2020-12-31') & (A.day <= '2023-12-31')), ('2024–26', A.day > '2023-12-31')]
print('# §49b/d The 04:00 short of the ≥ +50 % after-hours spikers: stops' + (' (EVERY spike)' if os.environ.get('AH_ALL') == '1' else ' — REAL spikes (§49c)') + '\n')
print(f'{len(A):,} trades ({len(book()):,} in the book; entry = the $5k VWAP from 04:00, the control matches §49: '
      f'median |entry / px_0400 − 1| = {(A.entry / A.px_0400 - 1).abs().median():.1e}). Gross %, no fees / borrow. '
      'Σ % · mean · PF · PF w/o top 3 · worst · CVaR 1 % (the mean of the worst 1 %) · fired %; the stopped trades\' mean had they been held.\n')
def cvar(x): q = x.quantile(0.01); return x[x <= q].mean()
for slab, S in (('all ≥ +50 %', A), ('after-hours $ ≥ $1M', A[A.ah_dv >= 1e6])):
    print(f'## {slab}: {len(S):,} trades\n')
    print('| stop | Σ % | mean | PF | PF w/o top 3 | worst | CVaR 1 % | fired | stopped: as held → stopped | PF 2016–20 / 2021–23 / 2024–26 |\n|---|---|---|---|---|---|---|---|---|---|')
    for lab, k in V:
        y = S.y0 if k is None else S['y_' + k]; fired = (S[k + '_t'] >= 0) if k else pd.Series(False, index=S.index)
        st = f'{S.y0[fired].mean():+.1f} → {y[fired].mean():+.1f} %' if fired.any() else '—'
        eras = ' / '.join(f'{pf(y[m.loc[S.index]]):.2f}' for _, m in ERA)
        print(f'| {lab} | {y.sum():,.0f} | {y.mean():+.2f} | {pf(y):.2f} | {pf(y.sort_values().iloc[:-3]):.2f} | {y.min():.0f} | {cvar(y):.1f} | {fired.mean():.0%} | {st} | {eras} |')
    print()
def slot(t):
    return pd.cut(t, [PM0, 18000, 21600, 25200, 28800, OPEN, 36000, 39600, 46800, CLOSE + 1], right=False,
                  labels=['04–05', '05–06', '06–07', '07–08', '08–09:30', '09:30–10', '10–11', '11–13', '13–16'])
print('## WHEN: the time of D+1\'s high after the entry, and when the stops fire\n')
print('Share of trades by the hour of the high (all, and the trades losing > 50 % unstopped), and of the stop triggers:\n')
cols = [('high: all', A.t_hi), ('high: loss > 50 %', A.t_hi[A.y0 < -50]), ('high: loss > 100 %', A.t_hi[A.y0 < -100])] + \
       [(f'{k} fires', A[k + '_t'][A[k + '_t'] >= 0]) for k in ('cap100', 'ewany700', 'hvvol', 'barV30_1100', 'brkH30_1100')]
T = pd.DataFrame({lab: slot(x).value_counts(normalize=True).sort_index() for lab, x in cols})
print('| hour (ET) | ' + ' | '.join(f'{lab} (n {len(x):,})' for lab, x in cols) + ' |\n|---|' + '---|' * len(cols))
for h, r in T.iterrows(): print(f'| {h} | ' + ' | '.join(f'{v:.0%}' for v in r) + ' |')
D = A.dv_0400_0430
print(f'\nD+1 04:00–04:30 $ volume: median ${D.median():,.0f}; trades losing > 100 %: median ${D[A.y0 < -100].median():,.0f}.\n')
print('## The worst ten unstopped, and what each stop made of them\n')
W10 = A.nsmallest(10, 'y0'); ks = ['cap100', 'hvvol', 'barV30_1100', 'brkH30_1100', 'time1300']
print('| day | ticker | AH spike | high at | no stop | ' + ' | '.join(ks) + ' |\n|---|---|---|---|---|' + '---|' * len(ks))
for r in W10.itertuples():
    print(f'| {r.day} | {r.ticker} | +{100*r.ah_ret:.0f} % | {int(r.t_hi)//3600:02d}:{int(r.t_hi)%3600//60:02d} | {r.y0:.0f} | ' + ' | '.join(f'{getattr(r, "y_" + k):.0f}' for k in ks) + ' |')
