#!/usr/bin/env python3
r"""§49bc — the spike short with 20-MINUTE-HIGH setups, and the price SLOPES / ACCELERATION per setup (2026-12-26, user: "do the spike-short slopes … the
15,20,25,30m price OLS slopes … acceleration using a 5m OLS slope and a 3m slope of OLS slope … test the system using 3m since the last 20m high entries. In
particular in SpikeFader entries below the session high that match the setup do a lot better than those at the session high").
§49ay's build (pm_ewma_book.py: the whole market, mc = 0, the stop's capped cover and the time exit per setup, the EWMA gate on the decision price) with:
  · THE SETUP: a 20-minute high — a 1 s VWAP above every bar of the previous 20 min (since 04:00) — that no higher bar beats for 3 min; entry 3 min after it.
    sess_hi = it was also a SESSION high (above every bar since 04:00) — §49ay's setups are exactly these; below = hp / the session max before it − 1.
  · THE FEATURES at the decision second (the last bar before the entry), present bars since 04:00, wall-clock windows: s_W = the OLS slope of ln(VWAP) over
    (t − W, t] in % per minute, W = 5 / 10 / 15 / 20 / 25 / 30 min; a_300 / a_600 = the OLS slope over (t − 180, t] of s_300 / s_600 evaluated at every present bar
    there, in (% per min) per min (< 0 = the rise decelerating, > 0 = accelerating). NaN under 10 bars / 5 slope points.
GATE = 0.10 (only setups at the +10 % gate are kept).
    cd research && python3 scripts/news/pm_ewma_h20.py build > logs/news_pm_ewma_h20.log 2>&1
    cd research && python3 scripts/news/pm_ewma_h20.py test 2025-06-16"""
import os, sys
os.environ.setdefault('GATE', '0.10')
import numpy as np, pandas as pd
_s = open('scripts/news/pm_ewma_book.py').read(); exec(_s[_s.index('import os, sys, time'):_s.index('COLS = ')])
OUT = 'data/news/ah_spikers/pm_ewma_h20_legs.parquet'
WS = (300, 600, 900, 1200, 1500, 1800)
def setups(sec, px, k):
    """(the high's second, its price, the signal second, sess_hi, the session max before it) for every 20-min high that stands k minutes, in time order"""
    t = pd.to_datetime(sec, unit='s'); s = pd.Series(px, index=t)
    back = s.rolling('1200s', closed='left').max().to_numpy()                     # the max of the previous 20 min (excl. this bar)
    smax = np.concatenate([[-np.inf], np.maximum.accumulate(px)[:-1]])            # the session max before this bar
    r = pd.Series(px[::-1], index=pd.to_datetime(-sec[::-1] + 10 ** 6, unit='s'))
    fwd = r.rolling(f'{60 * k}s', closed='left').max().to_numpy()[::-1]          # the max of the next k min (excl. this bar)
    nh = np.nonzero((px > np.nan_to_num(back, nan=-np.inf)) & ~(np.nan_to_num(fwd, nan=-np.inf) > px))[0]
    return [(int(sec[i]), float(px[i]), int(sec[i]) + 60 * k, bool(px[i] > smax[i]), float(smax[i])) for i in nh if sec[i] + 60 * k <= LAST_IN]
def feats(sec, ly, cs, j):
    """the slopes at index j and the accelerations over (sec[j] − 180, sec[j]]"""
    def sl(jj, W):
        i = int(np.searchsorted(sec, sec[jj] - W, side='right')); n = jj + 1 - i
        if n < 10: return np.nan
        sx, sy, sxx, sxy = (c[jj + 1] - c[i] for c in cs); d = n * sxx - sx * sx
        return (n * sxy - sx * sy) / d * 6000 if d > 0 else np.nan
    f = {f's_{W}': sl(j, W) for W in WS}
    j0 = int(np.searchsorted(sec, sec[j] - 180, side='right'))
    for W in (300, 600):
        u = np.array([sl(jj, W) for jj in range(j0, j + 1)]); ok = np.isfinite(u)
        if ok.sum() >= 5:
            x = sec[j0:j + 1][ok].astype(float); x -= x.mean(); f[f'a_{W}'] = (x * (u[ok] - u[ok].mean())).sum() / (x * x).sum() * 60
        else: f[f'a_{W}'] = np.nan
    return f
def legs_g(sec, px, vol, close1, ups, SU, gate_px):
    L = []; x = (sec - 28800).astype(float); ly = np.log(px)
    cs = [np.concatenate([[0.0], np.cumsum(v)]) for v in (x, ly, x * x, x * ly)]
    for th, hp, ts, shi, smax in SU:
        te = ts + 1
        if te >= 43200: break
        a = int(np.searchsorted(sec, ts - 180, side='right')); bb = int(np.searchsorted(sec, ts, side='right'))
        if bb - a < 162 or px[bb - 1] < gate_px: continue
        e = fill(sec, px, vol, te, close1)
        lv, w = np.log(px[a:bb]), vol[a:bb]; mu = np.average(lv, weights=w); sd = np.sqrt(np.average((lv - mu) ** 2, weights=w))
        k0 = int(np.searchsorted(sec, te)); lvl = e * (1 + min(np.exp(3 * sd) - 1, 0.20))
        tend = min([S15] + [u for u in ups if u >= E11 and u > te])
        xt = close1 if tend >= CLOSE else fill(sec, px, vol, tend, close1)
        hit = np.nonzero((px[k0:] >= lvl) & (sec[k0:] < tend))[0]; xx = xt; t0 = -1; tx = -1
        if len(hit):
            t0 = int(sec[k0 + hit[0]]); r = cfill(sec, px, vol, t0, lvl, 0.2, tend, close1)
            if r is not None: xx, tx = r
        f = feats(sec, ly, cs, bb - 1)
        L.append((len(L) + 1, int(th), te, float(px[bb - 1]), e, lvl, 100 * (1 - xx / e), 100 * (1 - xt / e), t0, tx, int(tend), shi, hp, smax,
                  *(f[c] for c in FC)))
    return L
FC = [f's_{W}' for W in WS] + ['a_300', 'a_600']
COLS = ['ticker', 'day', 'day1', 'setup', 't_hi', 't_in', 'p_dec', 'entry', 'stop', 'y', 'y_ns', 't_stop', 't_out', 't_end', 'sess_hi', 'hp', 'smax', *FC,
        'ewma', 'close', 'close_m1', 'ah_ret', 'ah_dv', 'dv0']
_m = _s[_s.index("if __name__ == '__main__' and len(sys.argv) > 2"):]; exec(_m)
