#!/usr/bin/env python3
r"""News — the burst fade with the FADER exit (user 2026-11-29: "what if we solely used the 5m-10m lows as our trailing exit
as in the fader systems? Remove the timestop and the halfway to the start as exits").

Entries exactly as pr_burst_fade.py (a sell resting at the ask for 10 / 20 / 30 s after a < \$20M name is up ≥ 10% within
1-10 s of a release; IBKR-borrowable; the queue model on the cached NBBO + prints). The ONLY exit: a resting buy at the
trailing W-second LOW (W = 300 / 600) of the 1 s tape (data/intraday_1s_slim VWAPs, the seconds strictly before) — at
the fill the window still holds the pre-burst prices; as it rolls past the burst the level rises to the recent lows.
Covered at that level the first second whose VWAP trades BELOW it (a resting order hit as the price passes: maker). No
time stop: still open at the last second of the tape day (20:00) → covered at that VWAP + half the entry spread (taker).
\$5k a signal; UNCLIPPED dollars; fees maker +0.20c, taker −0.30c.
    cd research && python3 scripts/news/pr_burst_trail.py > data/news/pr_study/burst_trail.md 2> logs/news_pr_burst_trail.log
"""
import datetime, math, os, sys, zoneinfo
from multiprocessing import Pool
sys.path.insert(0, 'scripts/news')
import duckdb, numpy as np, pandas as pd
from numba import njit
import pr_tape_report as R

NY = zoneinfo.ZoneInfo('America/New_York')
CACHE = 'data/news/pr_fill_short'
LAT = 0.216
MAKE, TAKE = 0.0020, 0.0030
LIVES = (10.0, 20.0, 30.0)
WINDOWS = (300, 600)
_src = open('scripts/equity/flushfader_entry_sim.py').read()
exec(_src[_src.index('JOIN, MID, RATCHET'):_src.index('    return got, cost, tfill, taken') + len('    return got, cost, tfill, taken')]
     .replace('@njit(cache=True)', '@njit'), globals())
QUEUE = 1


def ns_at(d, sec):
    y, m, dd = map(int, d.split('-')); return int(datetime.datetime(y, m, dd, tzinfo=NY).timestamp() * 1e9) + int(sec * 1e9)


@njit(cache=True)
def trail_cover(sec, vw, t_fill, W):
    """The first second after t_fill whose VWAP is below the min of the VWAPs in (t − W, t): (second, level) or (-1, -1)."""
    n = len(sec)
    for i in range(n):
        t = sec[i]
        if t <= t_fill + 1: continue
        lo = 1e18
        j = i - 1
        while j >= 0 and sec[j] > t - W:
            if vw[j] < lo: lo = vw[j]
            j -= 1
        if lo < 1e17 and vw[i] < lo:
            return t, lo
    return -1.0, -1.0


def sim_day(job):
    d, g = job
    P = pd.read_parquet(os.path.join(CACHE, 'prints', f'{d}.parquet'))
    tk = "','".join(g.ticker.unique())
    B = duckdb.connect().execute(f"select ticker, bucket, vwap from read_parquet('data/intraday_1s_slim/{d}.parquet') "
                                 f"where ticker in ('{tk}') and volume > 0 order by ticker, bucket").df()
    mid = ns_at(d, 0); out = []
    for r in g.itertuples():
        qp = os.path.join(CACHE, 'quotes', f'{r.id}.parquet')
        if not os.path.exists(qp): continue
        Q = pd.read_parquet(qp).dropna(); Q = Q[(Q.bid > 0) & (Q.ask > 0) & (Q.ask >= Q.bid)]
        if len(Q) == 0: continue
        if Q.bid_size.median() < 50: Q = Q.assign(bid_size=Q.bid_size * 100, ask_size=Q.ask_size * 100)
        F = P[P.key == r.id]
        fs = (F.ts.values - mid) / 1e9; qs = (Q.ts.values - mid) / 1e9
        et = np.concatenate([np.zeros(len(qs), np.int8), np.ones(len(fs), np.int8)]); ets = np.concatenate([qs, fs]); o = np.lexsort((et, ets))
        et, ets = et[o], ets[o]; z = np.zeros(len(fs))
        eb = np.concatenate([Q.bid.values, z])[o]; ea = np.concatenate([Q.ask.values, z])[o]
        ebs = np.concatenate([Q.bid_size.values.astype(float), z])[o]; eas = np.concatenate([Q.ask_size.values.astype(float), z])[o]
        ep = np.concatenate([np.zeros(len(qs)), F.price.values])[o]; es = np.concatenate([np.zeros(len(qs)), F['size'].values.astype(float)])[o]
        elit = np.concatenate([np.zeros(len(qs), np.bool_), F.lit.values.astype(np.bool_)])[o]
        K = float(math.ceil(10.0 * max(float(Q.ask.max()), float(F.price.max()) if len(F) else 0.0, 1.0)))
        isq = et == 0
        mb = np.where(isq, K - ea, 0.0); ma = np.where(isq, K - eb, 0.0); mp = np.where(isq, 0.0, K - ep)
        s0 = r.t0 + r.sig_L
        qi = np.flatnonzero(isq & (ets <= s0))
        if len(qi) == 0: continue
        j = qi[-1]; bid0, bsz0, ask0, asz0 = eb[j], ebs[j], ea[j], eas[j]
        tick = 0.01 if ask0 >= 1 else 0.0001
        n = float(max(1, math.floor(5000.0 / ask0)))
        i0 = int(np.searchsorted(ets, s0, side='right'))
        b = B[B.ticker == r.ticker]
        sec = b.bucket.values.astype(np.float64); vw = b.vwap.values.astype(np.float64)
        if len(sec) == 0: continue
        half_spread = (ask0 - bid0) / 2
        for life in LIVES:
            cj = K - ask0
            got, cost, tf, tkn = run(et, ets, mb, eas, ma, ebs, mp, es, elit, i0, s0 + LAT, s0 + life, cj, cj, -1.0, JOIN,
                                     False, False, 0.0, 10 ** 6, True, tick, n, QUEUE, LAT, K - ask0, asz0, K - bid0, bsz0)
            if got <= 0:
                out.append(dict(id=r.id, day=d, sess=r.sess, life=life, q=0.0)); continue
            px = K - cost / got
            fee_in = MAKE * (got - tkn) - TAKE * tkn
            for W in WINDOWS:
                tc, lvl = trail_cover(sec, vw, tf, float(W))
                if tc > 0:
                    cover = lvl; fee_out = MAKE * got; how = 'trailing low'; t_held = tc - tf
                else:
                    cover = vw[-1] + half_spread; fee_out = -TAKE * got; how = 'end of day'; t_held = sec[-1] - tf
                pl = (px - cover) * got + fee_in + fee_out
                out.append(dict(id=r.id, ticker=r.ticker, day=d, sess=r.sess, life=life, W=W, q=got, px=px, cover=cover, pl=pl,
                                how=how, held_min=t_held / 60, burst=ask0 / r.p_0 - 1, spread_bp=(ask0 - bid0) / ((ask0 + bid0) / 2) * 1e4))
    return pd.DataFrame(out)


def main():
    e = pd.read_parquet('data/news/borrow/short_events.parquet'); e['id'] = e.id.astype(str)
    L = [1, 2, 5, 10]
    up = np.column_stack([(e[f'p_{l}'] / e.p_0 - 1).values for l in L]); hit = up >= 0.10
    e['sig_L'] = [L[int(np.argmax(h))] if h.any() else np.nan for h in hit]
    e = e[e.sig_L.notna() & (e.sess != 'overnight') & e.borrowable & (e.adv20_prior < 20e6)]
    with Pool(6) as p:
        Rs = pd.concat(p.map(sim_day, list(e.groupby('day'))), ignore_index=True)
    Rs.to_parquet('data/news/pr_study/burst_trail_sim.parquet', index=False)
    F = Rs[Rs.q > 0]
    print('# The burst fade with the fader exit (the trailing 5 / 10-min low only; no time stop)\n')
    print(f'{Rs.id.nunique()} bursts simulated; \\$5k a signal; unclipped.\n')
    rows = []
    for (life, W), g in F.groupby(['life', 'W']):
        p = g.pl; s = p.sort_values(ascending=False)
        bd = p.groupby(g.day).sum(); t = bd.mean() / (bd.std(ddof=1) / math.sqrt(len(bd))) if len(bd) > 1 and bd.std() > 0 else 0.0
        rows.append(dict(entry_life=life, window_s=W, fills=len(g), usd=p.sum(), per_fill=p.mean(), win=(p > 0).mean() * 100,
                         worst=p.min(), wo_top5=s.iloc[5:].sum(), wo_worst5=s.iloc[:-5].sum(), end_of_day_pct=(g.how == 'end of day').mean() * 100,
                         held_min_median=g.held_min.median(), h1=p[g.day < '2026-05-25'].sum(), h2=p[g.day >= '2026-05-25'].sum(), t=t))
    print(R.md(pd.DataFrame(rows), '{:.2f}'), '\n')
    g = F[(F.life == 30) & (F.W == 300)]
    print('## live 30 s, 5-min low: by how it ended, session, burst size\n')
    print(R.md(g.groupby('how').agg(n=('pl', 'size'), usd=('pl', 'sum'), mean=('pl', 'mean'), worst=('pl', 'min')).reset_index(), '{:.2f}'), '\n')
    print(R.md(g.groupby('sess').agg(n=('pl', 'size'), usd=('pl', 'sum'), mean=('pl', 'mean'), win=('pl', lambda x: (x > 0).mean() * 100)).reset_index(), '{:.2f}'), '\n')
    print(R.md(g.groupby(pd.cut(g.burst, [0.1, 0.15, 0.25, 0.5, 9]), observed=True).agg(n=('pl', 'size'), usd=('pl', 'sum'), win=('pl', lambda x: (x > 0).mean() * 100)).reset_index(), '{:.2f}'), '\n')


if __name__ == '__main__':
    main()
