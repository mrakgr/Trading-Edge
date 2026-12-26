#!/usr/bin/env python3
r"""§49bi — VOLUME TAPER at the highs (2026-12-26, user: "how often the market continues making new highs after the volume starts to taper off. If we take all
the anchor highs in our trading system, how often is the preceding 1m a peak in volume compared to say the last 20m? … entries when the stock is still making new
highs, but the volume starts to decline off its peak would be better than waiting 3m for the price confirmation"; "an EWMA of volume with a half life of 1m at
the anchor and compare it to the max of that EWMA over the last 20m").
DawnFader's universe (the whole market, every common stock / ADR on every D+1, the +10 % EWMA gate, entries 04:00–07:00). Per ticker-day:
  · E = the volume EWMA, half-life 60 s, updated at every 1 s bar (E_i = v_i + E_{i−1} · 2^(−Δt / 60)); r = E at the bar / the max of E over the last 20 min (incl.).
  · EVERY 20-minute high (§49bc: a bar above every bar of the previous 20 min) from 04:00 to 07:00 whose price passes the gate and with ≥ 162 bars in the 180 s
    up to it: r, sess_hi, below, conf (no higher bar in the next 3 min = a DawnFader anchor), up3 / up30 (the max of the next 3 / 30 min over it, %), and y_ns =
    a short at the next second (the $5k VWAP), held to the time exit (the 1st up-halt from 11:00, or 15:00), no stop.
  · BOOKS, one position per ticker (§49bf's sequence, the stop's capped cover frees the ticker, ≤ 9 legs, stop = entry × exp(3 sd of the 180 s before the entry)
    ≤ +20 %, the 20 % cover cap): '3m' = DawnFader (the anchor, entry 3 min later, gate and continuity at the decision second); 'now' = short AT every 20-min high
    (no volume condition); 'r≤0.3 / 0.5 / 0.7' = short at a 20-min high only when r is at most that. All restricted to rule (C): a session high or ≥ 10 % below it.
    cd research && python3 scripts/news/dawnfader_taper.py build > logs/news_dawnfader_taper.log 2>&1
    cd research && python3 scripts/news/dawnfader_taper.py test 2025-06-16"""
import os, sys, time
os.environ.setdefault('GATE', '0.10')
import numpy as np, pandas as pd
_h = open('scripts/news/pm_ewma_h20.py').read(); exec(_h[_h.index('import numpy as np, pandas as pd'):_h.index('FC = [')])
END = 25200; VHL = 60.0
VARS = {'now': lambda C: True, 'r≤0.7': lambda C: C.r <= 0.7, 'r≤0.5': lambda C: C.r <= 0.5, 'r≤0.3': lambda C: C.r <= 0.3,
        # §49bj (user: "What when the 5-minute price slope is decelerating based on the 3m OLS slope of it? Would shorting into a big breakout be viable if the
        # price slope is decelerating and the volume is starting to come off the peak even if the stock itself is making new highs?")
        'dec': lambda C: C.a_300 < 0, 'dec·r≤0.7': lambda C: (C.a_300 < 0) & (C.r <= 0.7), 'dec·r≤0.5': lambda C: (C.a_300 < 0) & (C.r <= 0.5)}
def slopes(sec, px):
    """s_300 (the OLS slope of ln VWAP over (t − 300, t], % per min, ≥ 10 bars) and a_300 (its OLS slope over (t − 180, t], ≥ 5 points, (% per min) per min)
    at every bar — §49bc's feats(), vectorized"""
    x = (sec - 28800).astype(float); y = np.log(px); n = len(sec); j = np.arange(n)
    cs = [np.concatenate([[0.0], np.cumsum(v)]) for v in (x, y, x * x, x * y)]
    i = np.searchsorted(sec, sec - 300, side='right'); m = j + 1 - i
    sx, sy, sxx, sxy = (c[j + 1] - c[i] for c in cs); d = m * sxx - sx * sx
    s3 = np.where((m >= 10) & (d > 0), (m * sxy - sx * sy) / np.where(d > 0, d, 1) * 6000, np.nan)
    ok = np.isfinite(s3); u = np.where(ok, s3, 0.0); w = ok * 1.0; xc = x - x.mean()
    ck = [np.concatenate([[0.0], np.cumsum(v)]) for v in (w, w * xc, w * u, w * xc * xc, w * xc * u)]
    i2 = np.searchsorted(sec, sec - 180, side='right')
    k, sx, su, sxx, sxu = (c[j + 1] - c[i2] for c in ck); d = k * sxx - sx * sx
    a3 = np.where((k >= 5) & (d > 0), (k * sxu - sx * su) / np.where(d > 0, d, 1) * 60, np.nan)
    return s3, a3
def stopped(sec, px, vol, cdv, te, tend, close1):
    """the stopped short entered at te: (entry, y, t_out) — None if fewer than 162 bars in the 180 s before te"""
    a = int(np.searchsorted(sec, te - 181, side='right')); bb = int(np.searchsorted(sec, te - 1, side='right'))
    if bb - a < 162: return None
    e = ffill(sec, px, vol, cdv, te, close1)
    lv, w = np.log(px[a:bb]), vol[a:bb]; mu = np.average(lv, weights=w); sd = np.sqrt(np.average((lv - mu) ** 2, weights=w))
    k0 = int(np.searchsorted(sec, te)); lvl = e * (1 + min(np.exp(3 * sd) - 1, 0.20))
    xt = close1 if tend >= CLOSE else ffill(sec, px, vol, cdv, tend, close1)
    hit = np.nonzero((px[k0:] >= lvl) & (sec[k0:] < tend))[0]; x = xt; tx = -1
    if len(hit):
        r = cfill(sec, px, vol, int(sec[k0 + hit[0]]), lvl, 0.2, tend, close1)
        if r is not None: x, tx = r
    return e, 100 * (1 - x / e), tx
def ffill(sec, px, vol, cdv, t, close):
    """fill() on the day's cumulative $ volume (the $5k VWAP from t)"""
    a = int(np.searchsorted(sec, t))
    if a >= len(sec): return close
    base = cdv[a]; k = int(np.searchsorted(cdv, base + 5000.0, side='left'))
    if k <= len(sec): return (cdv[k] - base) / (CV[k] - CV[a])
    return 5000.0 / (CV[-1] - CV[a] + (5000.0 - (cdv[-1] - base)) / close)
def tday(sec, px, vol, c1, ups, gate_px):
    global CV
    n = len(sec); cdv = np.concatenate([[0.0], np.cumsum(px * vol)]); CV = np.concatenate([[0.0], np.cumsum(vol)])
    E = np.empty(n); dt = np.diff(sec, prepend=sec[0]); g = np.power(2.0, -dt / VHL); acc = 0.0
    for i in range(n): acc = vol[i] + acc * g[i]; E[i] = acc
    t = pd.to_datetime(sec, unit='s')
    Emax = pd.Series(E, index=t).rolling('1200s').max().to_numpy()
    back = pd.Series(px, index=t).rolling('1200s', closed='left').max().to_numpy()
    smax = np.concatenate([[-np.inf], np.maximum.accumulate(px)[:-1]])
    rv = pd.Series(px[::-1], index=pd.to_datetime(-sec[::-1] + 10 ** 6, unit='s'))
    f3 = rv.rolling('180s', closed='left').max().to_numpy()[::-1]; f30 = rv.rolling('1800s', closed='left').max().to_numpy()[::-1]
    ia = np.searchsorted(sec, sec - 180, side='right'); cont = (np.arange(n) + 1 - ia) >= 162
    s3, a3 = slopes(sec, px)
    cand = np.nonzero((px > np.nan_to_num(back, nan=-np.inf)) & (sec >= PM0) & (sec < END) & (px >= gate_px) & cont)[0]
    rows = []; tends = {}
    def tend_of(te):
        return min([S15] + [u for u in ups if u >= E11 and u > te])
    for i in cand:
        te = int(sec[i]) + 1; tend = tend_of(te)
        if tend not in tends: tends[tend] = close1x(sec, px, vol, cdv, tend, c1)
        e = ffill(sec, px, vol, cdv, te, c1); hi = bool(px[i] > smax[i]); below = 100 * (1 - px[i] / smax[i]) if not hi else 0.0
        rows.append((int(sec[i]), float(px[i]), hi, below, E[i] / Emax[i], not (np.nan_to_num(f3[i], nan=-np.inf) > px[i]),
                     100 * (np.nan_to_num(f3[i], nan=px[i]) / px[i] - 1), 100 * (np.nan_to_num(f30[i], nan=px[i]) / px[i] - 1), 100 * (1 - tends[tend] / e), s3[i], a3[i]))
    C = pd.DataFrame(rows, columns=['t', 'px', 'sess_hi', 'below', 'r', 'conf', 'up3', 'up30', 'y_ns', 's_300', 'a_300'])
    book = []
    if not len(C): return C, book
    elig = C.sess_hi | (C.below >= 10)
    # the books, one position per ticker
    base = C[elig & C.conf]
    variants = {'3m': [(int(t) + 181, int(t)) for t in base.t if int(t) + 180 < END]}
    for k, fn in VARS.items():
        m = elig & fn(C)
        variants[k] = [(int(t) + 1, int(t)) for t in C.t[m]]
    for k, L in variants.items():
        tfree = 0; nl = 0
        for te, th in L:
            if te < tfree: continue
            if k == '3m':
                jj = int(np.searchsorted(sec, te - 1, side='right')) - 1
                if px[jj] < gate_px: continue
            r = stopped(sec, px, vol, cdv, te, tend_of(te), c1)
            if r is None: continue
            e, y, tx = r; nl += 1
            book.append((k, nl, th, te, e, y, tx))
            if tx < 0 or nl >= 9: break
            tfree = tx
    return C, book
def close1x(sec, px, vol, cdv, tend, c1):
    return c1 if tend >= CLOSE else ffill(sec, px, vol, cdv, tend, c1)
def job(d1):
    d0 = PRV.get(d1)
    if d0 is None: return [], []
    con = duckdb.connect(); con.execute("SET memory_limit='1500MB'"); con.execute("SET threads=2")
    Cq = con.execute(f"""WITH ew AS (SELECT ticker, sum(power(2.0, -(72000 - bucket) / {HL}) * volume * vwap) / sum(power(2.0, -(72000 - bucket) / {HL}) * volume) AS ewma
                                    FROM read_parquet('{TAPE}/{d0}.parquet') WHERE volume > 0 AND vwap > 0 AND bucket >= 34200 AND bucket < 72000 GROUP BY ticker),
                             b AS (SELECT ticker, bucket, vwap FROM read_parquet('{TAPE}/{d1}.parquet') WHERE volume > 0 AND vwap > 0 AND bucket >= 14220 AND bucket < {END}),
                             w AS (SELECT ticker, vwap, count(*) OVER (PARTITION BY ticker ORDER BY bucket RANGE BETWEEN 179 PRECEDING AND CURRENT ROW) n FROM b)
                        SELECT w.ticker, any_value(ew.ewma) AS ewma FROM w JOIN ew USING (ticker) GROUP BY w.ticker
                        HAVING max(w.n) >= 162 AND max(w.vwap) >= {1 + GATE} * any_value(ew.ewma)""").df()
    if not len(Cq): con.close(); return [], []
    D = con.execute(f"""SELECT p.ticker, p.close, p.close * p.volume AS dv0, a.n AS n0, b.n AS n1 FROM 'data/v2/daily_prices.parquet' p
                        LEFT JOIN 'data/v2/daily_adjusted.parquet' a ON a.ticker = p.ticker AND CAST(a.date AS VARCHAR) = '{d0}'
                        LEFT JOIN 'data/v2/daily_adjusted.parquet' b ON b.ticker = p.ticker AND CAST(b.date AS VARCHAR) = '{d1}'
                        WHERE CAST(p.date AS VARCHAR) = '{d0}' AND p.ticker IN (SELECT unnest(?))""", [list(Cq.ticker)]).df().drop_duplicates('ticker')
    D = D[~((D.n0 != D.n1) & D.n0.notna() & D.n1.notna()) & (D.close > 0)].merge(REF, on='ticker', how='left'); D = D[D.type.isin(['CS', 'ADRC'])]
    if not len(D): con.close(); return [], []
    AH = con.execute(f"""SELECT ticker, max(vwap) AS ah_hi FROM read_parquet('{TAPE}/{d0}.parquet') WHERE ticker IN (SELECT unnest(?))
                         AND volume > 0 AND vwap > 0 AND bucket >= 57600 AND bucket < 72000 GROUP BY ticker""", [list(D.ticker)]).df()
    D = D.merge(AH, on='ticker', how='left').merge(Cq, on='ticker').set_index('ticker')
    B = con.execute(f"SELECT ticker, bucket, vwap, volume FROM read_parquet('{TAPE}/{d1}.parquet') WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0 "
                    f"AND bucket >= {PM0} AND bucket < {CLOSE} ORDER BY ticker, bucket", [list(D.index)]).df(); con.close()
    tk = B.ticker.to_numpy(); cut = np.nonzero(tk[1:] != tk[:-1])[0] + 1; starts = np.concatenate([[0], cut]); ends = np.concatenate([cut, [len(tk)]])
    S, P, V = B.bucket.to_numpy(), B.vwap.to_numpy(float), B.volume.to_numpy(float); cands, books = [], []
    for a0, a1 in zip(starts, ends):
        if a1 <= a0: continue
        t = tk[a0]; sec, px, vol = S[a0:a1], P[a0:a1], V[a0:a1]
        if len(sec) < 200: continue
        r = D.loc[t]; c0 = float(r.close); ah = (r.ah_hi / c0 - 1) if np.isfinite(r.ah_hi) else np.nan
        rth = (sec >= 34200) & (sec <= 57600); c1 = px[rth][-1] if rth.any() else px[-1]
        C, bk = tday(sec, px, vol, c1, upmarks(sec, px), (1 + GATE) * float(r.ewma))
        if len(C):
            C.insert(0, 'day1', d1); C.insert(0, 'ticker', t); C['ewma'] = float(r.ewma); C['close'] = c0; C['ah_ret'] = ah; cands.append(C)
        books.extend((t, d1, *b, float(r.ewma), c0, ah) for b in bk)
    return cands, books
BCOLS = ['ticker', 'day1', 'var', 'leg', 't_hi', 't_in', 'entry', 'y', 't_out', 'ewma', 'close', 'ah_ret']
if __name__ == '__main__' and len(sys.argv) > 2 and sys.argv[1] == 'test':
    init(); t0 = time.time(); c, b = job(sys.argv[2]); C = pd.concat(c) if c else pd.DataFrame(); B = pd.DataFrame(b, columns=BCOLS)
    print(len(C), 'candidate highs,', C.groupby(['ticker']).size().to_dict() if len(C) else ''); print(B.round(3).to_string()); print(f'{time.time() - t0:.1f}s'); sys.exit(0)
if __name__ == '__main__' and len(sys.argv) > 1 and sys.argv[1] == 'build':
    t0 = time.time(); CC, BB = [], []
    with Pool(3, initializer=init) as p:
        for i, (c, b) in enumerate(p.imap_unordered(job, DAYS[1:], chunksize=2)):
            CC.extend(c); BB.extend(b)
            if i % 100 == 0: print(f'{i}/{len(DAYS) - 1} days, {sum(len(x) for x in CC):,} highs, {len(BB):,} legs, {time.time() - t0:.0f}s', flush=True)
    C = pd.concat(CC, ignore_index=True)
    for c in ('px', 'below', 'r', 'up3', 'up30', 'y_ns', 's_300', 'a_300', 'ewma', 'close', 'ah_ret'): C[c] = C[c].astype('float32')
    C.to_parquet('data/news/ah_spikers/dawnfader_taper_highs.parquet', index=False)
    pd.DataFrame(BB, columns=BCOLS).to_parquet('data/news/ah_spikers/dawnfader_taper_books.parquet', index=False)
    print(f'wrote {len(C):,} highs, {len(BB):,} legs, {time.time() - t0:.0f}s')
