#!/usr/bin/env python3
r"""§49bk — THE DAWNFADER REFERENCE BOOK (2026-12-26, user: "make a new reference book for this type of research. Every 20m high from 4-7ET, and how the
stock behaved 1,2 and 3m after that. We'd note down the count of new highs from the anchor to the marks, and the slopes, the volume ratio and so on. The current
DawnFader system would be a subset of that … the system that has no intermediate highs between the 3m mark since the anchor"; "what if we only armed the stops
3m after the high is made the same as DawnFader?"; "entered a minute or 2 earlier if the volume at the last high was fading?"; "how the 20m volume (we can use
the EWMA with a 20m half life) compares to the 60d median volume … the absolute dollar volume in that period"; "the 20m volatility like FlushFader does").
Universe: §49bi's (the whole market, every common stock / ADR on every D+1, no split between D and D+1). ONE ROW PER ANCHOR = every 1 s bar from 04:00 to 07:00
that is a 20-minute high (above every bar of the previous 20 min) and passes the +10 % EWMA gate (DawnFader's gate at its decision price implies it at the
anchor). Kept when some mark has ≥ 162 bars in its 180 s window.
  ANCHOR: sess_hi, below (% under the session max), conf (no higher bar in the next 3 min), r (the 60 s-half-life volume EWMA ÷ its 20-min max), s_300 / a_300
    (§49bj's 5-min slope and its 3-min slope), rv20 = the 20-min-half-life volume EWMA × ln 2 (≈ the last 20 min's shares) ÷ the median daily volume of the 60
    sessions through D (on D's share basis: × n_D / n_t), dv20 = the same in \$ (the \$ traded ≈ in the last 20 min), volat = FlushFader's volat_20m (30-bar
    slot VWAPs from 04:00, |ln V_k / V_k−1|, the bias-corrected EWMA with a 40-slot half-life; bp), sd20 / vsd20 = the EWMA (half-life 20 min) standard deviation of ln price
    at the anchor, per bar / volume-weighted (%; §49bm), er / erl / lage / run {20, 30, 45, 60} = the efficiency ratio over the window
    and from the window's low, the low's age, the run from it (30 s slot VWAPs; §49bn), cont_hi (bars in the 180 s up to the anchor), med60_sh, med60_dv (the median daily \$ volume).
  PER MARK m = 0 / 60 / 120 / 180 s (the decision bar = the last bar at or before anchor + m; the entry at anchor + m + 1 s, the \$5k VWAP):
    nn{m} = new highs above the anchor in (anchor, anchor + m] (bars above the running max), up{m} / ret{m} = the max / the decision price over the anchor (%),
    r{m}, s{m}, a{m} at the decision bar, cont{m} (bars in its 180 s), gate{m} (the decision price ≥ the gate), y_ns{m} (no stop, to the time exit),
    y{m} / tx{m} = the stop armed AT THE ENTRY (entry × exp(3 sd of the 180 s up to the decision bar) ≤ +20 %, the 20 % cover cap; tx = the cover's fill
    second, −1 = not stopped), ya{m} / txa{m} = the stop ARMED 3 MIN AFTER THE ANCHOR (sd of the 180 s after the anchor, the same level formula on this
    entry; it triggers at the first bar from anchor + 181 s at or above it). m = 180: y = ya. y = NaN where cont{m} < 162.
  DawnFader (mc = 0) = sess_hi | below ≥ 10, nn180 = 0, gate180, cont180 ≥ 162, anchor + 181 < 07:00.
    cd research && python3 scripts/news/dawnfader_ref.py build > logs/news_dawnfader_ref.log 2>&1
    cd research && python3 scripts/news/dawnfader_ref.py test 2025-06-16"""
import os, sys, time
os.environ.setdefault('GATE', '0.10')
import numpy as np, pandas as pd
_h = open('scripts/news/pm_ewma_h20.py').read(); exec(_h[_h.index('import numpy as np, pandas as pd'):_h.index('FC = [')])
_t = open('scripts/news/dawnfader_taper.py').read(); exec(_t[_t.index('def slopes('):_t.index('def stopped(')])                              # §49bj's slopes()
END = 25200; MARKS = (0, 60, 120, 180); LN2 = np.log(2.0)
def dsum(sec, v, hl):
    """the decayed sum Σ v_j 2^(−(t_i − t_j) / hl) at every bar"""
    z = (sec - PM0) / hl; return np.cumsum(v * np.power(2.0, z)) / np.power(2.0, z)
def volat20(px, vol):
    """FlushFader's volat_20m at every bar (bp): 30-bar slot VWAPs from the first bar, |slot log return|, the bias-corrected EWMA, half-life 40 slots"""
    n = len(px); K = n // 30; out = np.full(n, np.nan)
    if K < 2: return out
    pv = (px[:K * 30] * vol[:K * 30]).reshape(K, 30).sum(1); vv = vol[:K * 30].reshape(K, 30).sum(1); V = pv / vv
    r = np.abs(np.diff(np.log(V))); al = 1 - 0.5 ** (1 / 40); num = den = 0.0; vk = np.full(K, np.nan)
    for k in range(1, K):
        num = (1 - al) * num + al * r[k - 1]; den = (1 - al) * den + al; vk[k] = num / den
    c = (np.arange(n) + 1) // 30; ok = c >= 2; out[ok] = vk[c[ok] - 1] * 1e4
    return out
def tday(sec, px, vol, c1, ups, gate_px, med_sh, med_dv):
    n = len(sec); cdv = np.concatenate([[0.0], np.cumsum(px * vol)]); cv = np.concatenate([[0.0], np.cumsum(vol)])
    def ff(t):
        a = int(np.searchsorted(sec, t))
        if a >= n: return c1
        k = int(np.searchsorted(cdv, cdv[a] + 5000.0, side='left'))
        if k <= n: return (cdv[k] - cdv[a]) / (cv[k] - cv[a])
        return 5000.0 / (cv[-1] - cv[a] + (5000.0 - (cdv[-1] - cdv[a])) / c1)
    E = dsum(sec, vol, 60.0); t = pd.to_datetime(sec, unit='s')
    r = E / pd.Series(E, index=t).rolling('1200s').max().to_numpy()
    s3, a3 = slopes(sec, px)
    v20 = dsum(sec, vol, 1200.0) * LN2; d20 = dsum(sec, px * vol, 1200.0) * LN2; vt = volat20(px, vol)
    # §49bm (user: "Would 20m volatility the FlushFader way be better than using the 20m standard deviation calculated using the same EWMA? … the volume weighted
    # standard deviation"): the EWMA (half-life 20 min) standard deviation of ln price, per bar (sd20) and volume-weighted (vsd20), in %
    lx = np.log(px) - np.log(px[0]); one = np.ones(n)
    def esd(w):
        s0, s1, s2 = dsum(sec, w, 1200.0), dsum(sec, w * lx, 1200.0), dsum(sec, w * lx * lx, 1200.0); m = s1 / s0
        return 100 * np.sqrt(np.maximum(s2 / s0 - m * m, 0.0))
    sd20 = esd(one); vsd20 = esd(vol)
    # §49bn (user: "test the efficiency ratio as a feature … use the 20-60m low as the anchor for it since that worked much better for SpringFlyer, but let's also
    # test the regular 20-60m variants"): on 30 s wall-clock slot VWAPs from 04:00 (an empty slot carries the last VWAP: |r| = 0), the series = the slots
    # completed before the anchor + the anchor's own price. er_W = ln(P / V at t − W) / Σ |Δ ln| since then (signed); erl_W = the same from the window's LOWEST
    # slot VWAP (SpringFlyer's erlow); lage_W = the low's age (min); run_W = ln(P / that low), %. The window is cut at 04:00 (the first slot).
    kb = ((sec - PM0) // 30).astype(int); K = int(kb.max()) + 1
    spv = np.bincount(kb, weights=px * vol, minlength=K); sv = np.bincount(kb, weights=vol, minlength=K)
    lV = pd.Series(np.where(sv > 0, np.log(np.where(sv > 0, spv, 1.0) / np.where(sv > 0, sv, 1.0)), np.nan)).ffill().to_numpy()
    k_first = int(np.argmax(np.isfinite(lV))); dl = np.abs(np.diff(np.nan_to_num(lV, nan=lV[k_first])))
    csl = np.concatenate([[0.0], np.cumsum(dl)])            # csl[k] = Σ |Δ ln V| over slots 1..k
    def ers(t, p):
        kt = (t - PM0) // 30; lp = np.log(p); out = []
        for W in (1200, 1800, 2700, 3600):
            k0 = max(kt - W // 30, k_first)
            if kt - 1 < k0: out += [np.nan] * 4; continue
            tail = abs(lp - lV[kt - 1]); den = csl[kt - 1] - csl[k0] + tail
            seg = lV[k0:kt]; kl = k0 + int(np.argmin(seg)); dl_ = csl[kt - 1] - csl[kl] + tail
            out += [(lp - lV[k0]) / den if den > 0 else np.nan, (lp - lV[kl]) / dl_ if dl_ > 0 else np.nan, (t - (PM0 + 30 * kl)) / 60, 100 * (lp - lV[kl])]
        return out
    back = pd.Series(px, index=t).rolling('1200s', closed='left').max().to_numpy()
    smax = np.concatenate([[-np.inf], np.maximum.accumulate(px)[:-1]])
    rv = pd.Series(px[::-1], index=pd.to_datetime(-sec[::-1] + 10 ** 6, unit='s')); f3 = rv.rolling('180s', closed='left').max().to_numpy()[::-1]
    ia = np.searchsorted(sec, sec - 180, side='right'); cnt = np.arange(n) + 1 - ia
    cand = np.nonzero((px > np.nan_to_num(back, nan=-np.inf)) & (sec >= PM0) & (sec < END) & (px >= gate_px))[0]
    tcache = {}
    def tend_of(te):
        return min([S15] + [u for u in ups if u >= E11 and u > te])
    def xt_of(tend):
        if tend not in tcache: tcache[tend] = c1 if tend >= CLOSE else ff(tend)
        return tcache[tend]
    def leg(te, arm, j_lo, j_hi, tend):
        """a stopped short entered at te: the stop's sd from bars j_lo..j_hi (incl.), armed from second arm; (entry, y, tx)"""
        e = ff(te); lv, w = np.log(px[j_lo:j_hi + 1]), vol[j_lo:j_hi + 1]
        mu = np.average(lv, weights=w); sd = np.sqrt(np.average((lv - mu) ** 2, weights=w)); lvl = e * (1 + min(np.exp(3 * sd) - 1, 0.20))
        k0 = int(np.searchsorted(sec, max(te, arm))); x = xt_of(tend); tx = -1
        hit = np.nonzero((px[k0:] >= lvl) & (sec[k0:] < tend))[0]
        if len(hit):
            rr = cfill(sec, px, vol, int(sec[k0 + hit[0]]), lvl, 0.2, tend, c1)
            if rr is not None: x, tx = rr
        return e, 100 * (1 - x / e), tx
    rows = []
    for i in cand:
        t0 = int(sec[i]); p0 = float(px[i]); js = [int(np.searchsorted(sec, t0 + m, side='right')) - 1 for m in MARKS]
        if max(cnt[j] for j in js) < 162: continue
        rec = [t0, p0, bool(p0 > smax[i]), 0.0 if p0 > smax[i] else 100 * (1 - p0 / smax[i]), not (np.nan_to_num(f3[i], nan=-np.inf) > p0),
               r[i], s3[i], a3[i], v20[i] / med_sh if med_sh > 0 else np.nan, d20[i], vt[i], sd20[i], vsd20[i], int(cnt[i])] + ers(t0, p0)
        # the arm-3-min stop's sd window: the bars in (t0, t0 + 180] — the anchor's 180 s after
        j_a0 = i + 1; j_a1 = js[3]
        for m, j in zip(MARKS, js):
            seg = px[i + 1:j + 1]
            if len(seg): rm = np.maximum.accumulate(np.concatenate([[p0], seg]))[:-1]; nn = int((seg > rm).sum()); up = 100 * (max(seg.max(), p0) / p0 - 1)
            else: nn, up = 0, 0.0
            te = t0 + m + 1; tend = tend_of(te); e = ff(te); yns = 100 * (1 - xt_of(tend) / e)
            y = tx = ya = txa = np.nan
            if cnt[j] >= 162:
                _, y, tx = leg(te, te, int(ia[j]), j, tend)
                if m == 180: ya, txa = y, tx
                elif j_a1 - j_a0 >= 1: _, ya, txa = leg(te, t0 + 181, j_a0, j_a1, tend)
            rec += [nn, up, 100 * (px[j] / p0 - 1), r[j], s3[j], a3[j], int(cnt[j]), bool(px[j] >= gate_px), e, yns, y, tx, ya, txa]
        rows.append(rec)
    return rows
PER = ['nn', 'up', 'ret', 'r', 's', 'a', 'cont', 'gate', 'e', 'y_ns', 'y', 'tx', 'ya', 'txa']
COLS = ['t', 'px', 'sess_hi', 'below', 'conf', 'r', 's_300', 'a_300', 'rv20', 'dv20', 'volat', 'sd20', 'vsd20', 'cont_hi'] + [f'{c}{w}' for w in (20, 30, 45, 60) for c in ('er', 'erl', 'lage', 'run')] + [f'{c}{m}' for m in MARKS for c in PER]
def job(d1):
    d0 = PRV.get(d1)
    if d0 is None: return None
    con = duckdb.connect(); con.execute("SET memory_limit='1500MB'"); con.execute("SET threads=2")
    Cq = con.execute(f"""WITH ew AS (SELECT ticker, sum(power(2.0, -(72000 - bucket) / {HL}) * volume * vwap) / sum(power(2.0, -(72000 - bucket) / {HL}) * volume) AS ewma
                                    FROM read_parquet('{TAPE}/{d0}.parquet') WHERE volume > 0 AND vwap > 0 AND bucket >= 34200 AND bucket < 72000 GROUP BY ticker),
                             b AS (SELECT ticker, bucket, vwap FROM read_parquet('{TAPE}/{d1}.parquet') WHERE volume > 0 AND vwap > 0 AND bucket >= 14220 AND bucket < {END + 180}),
                             w AS (SELECT ticker, vwap, bucket, count(*) OVER (PARTITION BY ticker ORDER BY bucket RANGE BETWEEN 179 PRECEDING AND CURRENT ROW) n FROM b)
                        SELECT w.ticker, any_value(ew.ewma) AS ewma FROM w JOIN ew USING (ticker) GROUP BY w.ticker
                        HAVING max(w.n) >= 162 AND max(CASE WHEN w.bucket < {END} THEN w.vwap END) >= {1 + GATE} * any_value(ew.ewma)""").df()
    if not len(Cq): con.close(); return None
    D = con.execute(f"""SELECT p.ticker, p.close, p.close * p.volume AS dv0, a.n AS n0, b.n AS n1 FROM 'data/v2/daily_prices.parquet' p
                        LEFT JOIN 'data/v2/daily_adjusted.parquet' a ON a.ticker = p.ticker AND CAST(a.date AS VARCHAR) = '{d0}'
                        LEFT JOIN 'data/v2/daily_adjusted.parquet' b ON b.ticker = p.ticker AND CAST(b.date AS VARCHAR) = '{d1}'
                        WHERE CAST(p.date AS VARCHAR) = '{d0}' AND p.ticker IN (SELECT unnest(?))""", [list(Cq.ticker)]).df().drop_duplicates('ticker')
    D = D[~((D.n0 != D.n1) & D.n0.notna() & D.n1.notna()) & (D.close > 0)].merge(REF, on='ticker', how='left'); D = D[D.type.isin(['CS', 'ADRC'])]
    if not len(D): con.close(); return None
    M = con.execute(f"""WITH a AS (SELECT ticker, date, volume, close, n, row_number() OVER (PARTITION BY ticker ORDER BY date DESC) k FROM 'data/v2/daily_adjusted.parquet'
                                   WHERE ticker IN (SELECT unnest(?)) AND date <= DATE '{d0}' AND date > DATE '{d0}' - 120),
                             l AS (SELECT ticker, n AS nl FROM a WHERE k = 1)
                        SELECT a.ticker, median(a.volume * l.nl / a.n) AS med60_sh, median(a.volume * a.close) AS med60_dv FROM a JOIN l USING (ticker)
                        WHERE a.k <= 60 AND a.n > 0 GROUP BY a.ticker""", [list(D.ticker)]).df()
    AH = con.execute(f"""SELECT ticker, max(vwap) AS ah_hi FROM read_parquet('{TAPE}/{d0}.parquet') WHERE ticker IN (SELECT unnest(?))
                         AND volume > 0 AND vwap > 0 AND bucket >= 57600 AND bucket < 72000 GROUP BY ticker""", [list(D.ticker)]).df()
    D = D.merge(AH, on='ticker', how='left').merge(Cq, on='ticker').merge(M, on='ticker', how='left').set_index('ticker')
    B = con.execute(f"SELECT ticker, bucket, vwap, volume FROM read_parquet('{TAPE}/{d1}.parquet') WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0 "
                    f"AND bucket >= {PM0} AND bucket < {CLOSE} ORDER BY ticker, bucket", [list(D.index)]).df(); con.close()
    tk = B.ticker.to_numpy(); cut = np.nonzero(tk[1:] != tk[:-1])[0] + 1; starts = np.concatenate([[0], cut]); ends = np.concatenate([cut, [len(tk)]])
    S, P, V = B.bucket.to_numpy(), B.vwap.to_numpy(float), B.volume.to_numpy(float); out = []
    for a0, a1 in zip(starts, ends):
        if a1 <= a0: continue
        t = tk[a0]; sec, px, vol = S[a0:a1], P[a0:a1], V[a0:a1]
        if len(sec) < 200: continue
        r = D.loc[t]; c0 = float(r.close); ah = (r.ah_hi / c0 - 1) if np.isfinite(r.ah_hi) else np.nan
        rth = (sec >= 34200) & (sec <= 57600); c1 = px[rth][-1] if rth.any() else px[-1]
        msh = float(r.med60_sh) if np.isfinite(r.med60_sh) else np.nan; mdv = float(r.med60_dv) if np.isfinite(r.med60_dv) else np.nan
        for row in tday(sec, px, vol, c1, upmarks(sec, px), (1 + GATE) * float(r.ewma), msh, mdv):
            out.append((t, d1, *row, float(r.ewma), c0, ah, float(r.dv0), msh, mdv))
    return pd.DataFrame(out, columns=['ticker', 'day1'] + COLS + ['ewma', 'close', 'ah_ret', 'dv0', 'med60_sh', 'med60_dv']) if out else None
def shrink(X):
    for c in X.columns:
        if X[c].dtype == 'float64' and not c.startswith(('tx', 'txa', 'e')) and c not in ('px', 'ewma', 'close'): X[c] = X[c].astype('float32')
    return X
if __name__ == '__main__' and len(sys.argv) > 2 and sys.argv[1] == 'test':
    init(); t0 = time.time(); X = job(sys.argv[2]); print(f'{len(X)} anchors, {time.time() - t0:.1f}s')
    X['elig'] = X.sess_hi | (X.below >= 10); DF = X[X.elig & (X.nn180 == 0) & X.gate180 & (X.cont180 >= 162) & (X.t + 181 < 25200)]
    L = pd.read_parquet('data/news/ah_spikers/pm_ewma_h20_legs.parquet'); L = L[(L.day1 == sys.argv[2]) & (L.t_in < 25200)]
    L = L[L.sess_hi | (100 * (1 - L.hp / L.smax) >= 10)]
    J = DF.merge(L[['ticker', 't_hi', 'y', 'y_ns']], left_on=['ticker', 't'], right_on=['ticker', 't_hi'], how='outer', indicator=True)
    print(J._merge.value_counts().to_dict(), '| max |Δy|', float((J.y180 - J.y).abs().max()), '| max |Δy_ns|', float((J.y_ns180 - J.y_ns).abs().max()))
    print(X[['ticker', 't', 'px', 'r', 'rv20', 'dv20', 'volat', 'nn60', 'nn180', 'y0', 'ya0', 'y60', 'ya60', 'y180']].head(12).round(3).to_string()); sys.exit(0)
if __name__ == '__main__' and len(sys.argv) > 1 and sys.argv[1] == 'build':
    t0 = time.time(); R = []
    with Pool(3, initializer=init) as p:
        for i, x in enumerate(p.imap_unordered(job, DAYS[1:], chunksize=2)):
            if x is not None: R.append(shrink(x))
            if i % 100 == 0: print(f'{i}/{len(DAYS) - 1} days, {sum(len(x) for x in R):,} anchors, {time.time() - t0:.0f}s', flush=True)
    X = pd.concat(R, ignore_index=True); X.to_parquet('data/news/ah_spikers/dawnfader_ref.parquet', index=False); print(f'wrote {len(X):,} anchors, {time.time() - t0:.0f}s')
