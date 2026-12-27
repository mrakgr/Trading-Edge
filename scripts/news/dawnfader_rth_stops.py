#!/usr/bin/env python3
r"""§49br — the GapFader HV REGULAR-HOURS STOPS on top of DawnFader's own stop (2026-12-27, user: "What happened to volatility based stops during the RTH?
… Yes, run the stop comparison on the reference book"). §49d tested them on the UNSTOPPED 04:00 short; this is DawnFader (§49bf's one-position book,
dawnfader_seq_book.parquet: its 3 sd stop ≤ +20 %, the 20 % capped cover, out at the first up-halt from 11:00 or 15:00). Every leg enters before 07:00 and a
ticker holds one position, so a stop armed from 09:30 changes only how the leg OPEN AT THE OPEN ends, never which legs exist.
The added stops (§49d's definitions, ah_spikers_stops.py): hvvol = GH-13g's EWMA of |30-bar slot returns| from 09:30 (off < 09:35, 700 bp to 09:40, 500 to
09:45, 350 after; to 15:30); V30 · BAR 11:00 = the 30-min bar's VWAP above the 09:30–10:00 VWAP at a half-hour mark from 11:00; H30 · BRK 11:00 = a 1 s break of
the 09:30–10:00 high from 11:00; M2 · BRK 13:00 = a 1 s break of max(V30, the 10:00–10:30 VWAP) from 13:00; out 13:00 / 14:00 = an earlier time exit. A fired
added stop covers at the \$5k VWAP from the next second; DawnFader's own stop, when it fires first, keeps its result.
    cd research && python3 scripts/news/dawnfader_rth_stops.py build > logs/news_dawnfader_rth_stops.log 2>&1
    cd research && python3 scripts/news/dawnfader_rth_stops.py > data/news/ah_spikers/dawnfader_rth_stops.md 2>> logs/news_dawnfader_rth_stops.log"""
import sys, time
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
OPEN, LAST, CLOSE, INF = 34200, 55800, 57600, 10 ** 9
HL, W = 10.0, 3
BOOK, OUT, TAPE = 'data/news/ah_spikers/dawnfader_seq_book.parquet', 'data/news/ah_spikers/dawnfader_rth_stops.parquet', 'data/intraday_1s_slim'
KEYS = ['hvvol', 'barV30_1100', 'brkH30_1100', 'brkM2_1300', 'time1300', 'time1400']

def fill(sec, px, vol, t, close):
    a = np.searchsorted(sec, t)
    if a >= len(sec): return close
    dv = np.cumsum(px[a:] * vol[a:]); k = np.searchsorted(dv, 5000.0)
    if k < len(dv): return dv[k] / vol[a:a + k + 1].sum()
    return 5000.0 / (vol[a:].sum() + (5000.0 - dv[-1]) / close)

def triggers(sec, px, vol):
    """the added stops' trigger seconds for the day (−1 = none), from 09:30 (the leg's own window is applied by the caller)"""
    r = {}
    o = int(np.searchsorted(sec, OPEN)); n = (len(sec) - o) // 30
    r['hvvol'] = -1
    if n >= 2:
        p, v = px[o:o + 30 * n].reshape(n, 30), vol[o:o + 30 * n].reshape(n, 30)
        sv = (p * v).sum(1) / v.sum(1); tdec = sec[o + 30 * np.arange(n) + 29]
        ar = np.abs(np.diff(np.log(sv))); al = 1 - 0.5 ** (1 / HL); num = den = 0.0
        for i, x in enumerate(ar):
            num = (1 - al) * num + al * x; den = (1 - al) * den + al; ew = 1e4 * num / den; t9 = tdec[i + 1]
            thr = INF if t9 < 34500 else 700 if t9 < 34800 else 500 if t9 < 35100 else 350
            if i + 1 >= W and t9 < LAST and ew >= thr: r['hvvol'] = int(t9) + 1; break
    def bvw(lo, hi):
        m = (sec >= lo) & (sec < hi); return (px[m] * vol[m]).sum() / vol[m].sum() if m.any() else np.nan
    w1 = (sec >= OPEN) & (sec < 36000); v1, v2 = bvw(OPEN, 36000), bvw(36000, 37800)
    lv = dict(H30=px[w1].max() if w1.any() else np.nan, V30=v1, M2=np.nanmax([v1, v2]) if np.isfinite([v1, v2]).any() else np.nan)
    for L, trig, arm, key in (('V30', 'bar', 39600, 'barV30_1100'), ('H30', 'brk', 39600, 'brkH30_1100'), ('M2', 'brk', 46800, 'brkM2_1300')):
        r[key] = -1
        if not np.isfinite(lv[L]): continue
        if trig == 'brk':
            hit = np.nonzero((sec >= arm) & (sec < LAST) & (px > lv[L]))[0]
            if len(hit): r[key] = int(sec[hit[0]]) + 1
            continue
        for mk in range(arm, LAST, 1800):
            v = bvw(mk - 1800, mk)
            if np.isfinite(v) and v > lv[L]: r[key] = mk; break
    r['time1300'] = 46800; r['time1400'] = 50400
    return r

def job(d1):
    B = BK[BK.day1 == d1]
    con = duckdb.connect(); con.execute("SET memory_limit='1000MB'"); con.execute("SET threads=1")
    T = con.execute(f"SELECT ticker, bucket, vwap, volume FROM read_parquet('{TAPE}/{d1}.parquet') WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0 "
                    f"AND bucket >= 14400 AND bucket < {CLOSE} ORDER BY ticker, bucket", [list(B.ticker.unique())]).df(); con.close()
    out = []
    for t, g in T.groupby('ticker', sort=False):
        sec, px, vol = g.bucket.to_numpy(), g.vwap.to_numpy(float), g.volume.to_numpy(float)
        rth = (sec >= OPEN) & (sec <= CLOSE); c1 = px[rth][-1] if rth.any() else px[-1]
        tr = None
        for _, L in B[B.ticker == t].iterrows():
            rec = {'ticker': t, 'day1': d1, 't_in': int(L.t_in)}
            own = int(L.t_stop) if L.t_stop >= 0 and L.t_stop < L.t_end else INF   # DawnFader's own stop's trigger
            for k in KEYS:
                rec[k + '_t'] = -1; rec[k + '_y'] = np.nan
            if own >= OPEN and L.t_end > OPEN:                                    # the leg is open at the open
                if tr is None: tr = triggers(sec, px, vol)
                for k in KEYS:
                    tt = tr[k]
                    if tt >= 0 and tt >= OPEN and tt > L.t_in and tt < L.t_end and tt < own:
                        rec[k + '_t'] = tt; rec[k + '_y'] = 100 * (1 - fill(sec, px, vol, tt, c1) / L.entry)
            out.append(rec)
    return out

BK = pd.read_parquet(BOOK)
if __name__ == '__main__' and len(sys.argv) > 1 and sys.argv[1] == 'build':
    t0 = time.time(); RES = []; days = sorted(BK.day1.unique())
    with Pool(4) as p:
        for i, r in enumerate(p.imap_unordered(job, days, chunksize=4)):
            RES.extend(r)
            if i % 200 == 0: print(f'{i}/{len(days)} days, {len(RES):,} legs, {time.time() - t0:.0f}s', flush=True)
    pd.DataFrame(RES).to_parquet(OUT, index=False); print(f'wrote {len(RES):,} legs, {time.time() - t0:.0f}s'); sys.exit(0)

# ---------------- the report
A = BK.merge(pd.read_parquet(OUT), on=['ticker', 'day1', 't_in'], how='left')
A['grp2'] = np.where(A.ewma / A.close >= 1.2, 'AH', 'PM'); A['floor'] = A.entry >= 1.0
def pf(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]; l = -x[x < 0].sum(); return x[x > 0].sum() / l if l > 0 else np.nan
def cvar(x): q = np.quantile(x, 0.01); return x[x <= q].mean()
VAR = [('DawnFader as built (its own stop, the up-halt from 11:00 / 15:00)', []), ('+ HV vol from 09:30 (off · 700 · 500 · 350)', ['hvvol']),
       ('+ V30 · BAR from 11:00', ['barV30_1100']), ('+ H30 · BRK from 11:00', ['brkH30_1100']), ('+ M2 · BRK from 13:00', ['brkM2_1300']),
       ('+ out 13:00', ['time1300']), ('+ out 14:00', ['time1400']), ('+ HV vol + V30 · BAR 11:00', ['hvvol', 'barV30_1100']),
       ('+ V30 · BAR 11:00 + out 13:00', ['barV30_1100', 'time1300']), ('+ HV vol + V30 · BAR 11:00 + out 13:00 (≈ U0930 prod)', ['hvvol', 'barV30_1100', 'time1300'])]
def yof(D, ks):
    y = D.y.to_numpy(float).copy()
    if not ks: return y, np.zeros(len(D), bool)
    T = np.stack([D[k + '_t'].to_numpy(float) for k in ks]); T = np.where(T >= 0, T, np.inf); j = T.argmin(0); first = T.min(0)
    Y = np.stack([D[k + '_y'].to_numpy(float) for k in ks]); fired = np.isfinite(first)
    y[fired] = Y[j[fired], np.nonzero(fired)[0]]
    return y, fired
print('# §49br The GapFader HV regular-hours stops on top of DawnFader\'s own stop\n')
open_ = (np.where(A.t_stop >= 0, A.t_stop, np.inf) >= OPEN) & (A.t_end > OPEN)
print(f'DawnFader\'s one-position book (§49bf, {len(A):,} legs, 2020-09 … 2026-12, busted days out): {open_.mean():.0%} of the legs are still open at 09:30 '
      f'(PF {pf(A.y[open_]):.2f} · Σ {A.y[open_].sum():,.0f} % on those, vs the rest {pf(A.y[~open_]):.2f} · Σ {A.y[~open_].sum():,.0f} %). '
      'Gross, per leg (% of the leg). The added stop covers at the \\$5k VWAP from its trigger; DawnFader\'s own stop keeps its result when it fires first.\n')
for nm, M in (('all legs', np.ones(len(A), bool)), ('the \\$1 floor (the decided book)', A.floor.to_numpy())):
    D = A[M]
    print(f'## {nm} — {len(D):,} legs\n')
    print('| exits | Σ % | PF | AH / PM (EWMA ≥ +20 %) | 2021–23 / 2024–26 | worst leg | worst day Σ | CVaR 1 % | fired (of the open legs) | the fired legs: held → stopped (mean %) |\n|---|---|---|---|---|---|---|---|---|---|')
    y0 = D.y.to_numpy(float); op = open_[M].to_numpy()
    for vn, ks in VAR:
        y, fired = yof(D, ks); day = pd.Series(y).groupby(D.day1.to_numpy()).sum()
        grp = ' / '.join(f'{pf(y[(D.grp2 == g).to_numpy()]):.2f}' for g in ('AH', 'PM')); era = ' / '.join(f'{pf(y[(D.yr <= 2023).to_numpy()]):.2f}' if e == 0 else f'{pf(y[(D.yr >= 2024).to_numpy()]):.2f}' for e in (0, 1))
        fr = f'{fired[op].mean():.0%}' if ks else ''; hs = f'{y0[fired].mean():+.1f} → {y[fired].mean():+.1f}' if ks and fired.any() else ''
        print(f'| {vn} | {y.sum():,.0f} | {pf(y):.3f} | {grp} | {era} | {y.min():.0f} | {day.min():.0f} | {cvar(y):.1f} | {fr} | {hs} |')
    print()
D = A[A.floor]; y0 = D.y.to_numpy(float)
for vn, ks in VAR[1:2] + VAR[2:3]:
    y, fired = yof(D, ks); t = D[ks[0] + '_t'].to_numpy(float)
    sl = pd.cut(t[fired], [OPEN, 36000, 37800, 39600, 46800, LAST], right=False, labels=['09:30–10:00', '10:00–10:30', '10:30–11:00', '11:00–13:00', '13:00–15:30'])
    tab = pd.DataFrame({'slot': sl, 'held': y0[fired], 'stopped': y[fired]}).groupby('slot', observed=False).agg(n=('held', 'size'), held=('held', 'mean'), stopped=('stopped', 'mean'))
    print(f'**{vn.lstrip("+ ")} — the firings by time (the \\$1-floor book): n · held → stopped mean %**\n')
    print('| slot | n | held | stopped |\n|---|---|---|---|'); [print(f'| {i} | {r.n} | {r.held:+.1f} | {r.stopped:+.1f} |') for i, r in tab.iterrows()]; print()
W10 = D.assign(i=np.arange(len(D))).nsmallest(10, 'y')
print('**The ten worst legs (the \\$1-floor book), as built and with each added stop (%)**\n')
print('| ticker | day | entry | as built | ' + ' | '.join(KEYS) + ' |\n|---|---|---|---|' + '---|' * len(KEYS))
for _, r in W10.iterrows():
    print(f'| {r.ticker} | {r.day1} | {r.entry:.2f} | {r.y:.0f} | ' + ' | '.join(f'{r[k + "_y"]:.0f}' if np.isfinite(r[k + "_y"]) else '—' for k in KEYS) + ' |')
