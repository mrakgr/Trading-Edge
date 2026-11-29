#!/usr/bin/env python3
r"""News — the FAST BURST FADE in names under \$20M ADV (user 2026-11-29: "for stocks that are under 20m dollar volume, but
up 10% in 1-10s, how about we simply try selling them on the ask, and using halfway to the pre-burst level as the target
with a 5m time stop? After the time stop instead of crossing the spread we should use a ratchet maker order to exit …
getting in at the ask only for 10-30s and otherwise giving up on the trade").

Events: the short candidates IBKR could lend before the release (data/news/borrow/short_events.parquet), not overnight,
whose last trade at release + 1 / 2 / 5 / 10 s is ≥ 10% above p_0 (the last trade before); the signal = the first such
second. Quotes + prints: the cache of `pr_fill_sim.py --side short` (data/news/pr_fill_short; release − 30 s … + 31 min).
  ENTRY   a sell resting AT THE ASK (the mirror book, JOIN: it follows the ask up, never below the ask at the signal), live
          --lives seconds, then cancelled (whatever filled is the position) — never hits the bid: SSR-legal
  TARGET  a resting buy at entry − H × (entry − p_0) (H = 0.5: halfway back to the pre-burst level), from the fill
  STOP    at fill + T s (T = 300) the rest is covered by the NBBO-step ratchet MAKER (a buy joining the bid, one tick up
          every S s, never above ask − 1 tick); still open at the end of the data (release + 31 min) → taken at the ask
Fill model: the queue model of flushfader_entry_sim's `run()` (executed from that file). Fees: maker +0.20c, taker −0.30c.
\$5k a signal; UNCLIPPED dollars.
    cd research && python3 scripts/news/pr_burst_fade.py > data/news/pr_study/burst_fade.md 2> logs/news_pr_burst_fade.log
"""
import argparse, datetime, math, os, sys, zoneinfo
from multiprocessing import Pool
sys.path.insert(0, 'scripts/news')
import numpy as np, pandas as pd
from numba import njit
import pr_tape_report as R

ap = argparse.ArgumentParser()
ap.add_argument('--cache', default='data/news/pr_fill_short')
ap.add_argument('--lives', default='10,20,30')
ap.add_argument('--halves', default='0.5,0.33,1.0')
ap.add_argument('--stops', default='300,180,600')
ap.add_argument('--steps', default='10,3')
ap.add_argument('--burst', type=float, default=0.10)
ap.add_argument('--notional', type=float, default=5000.0)
ap.add_argument('--lat', type=float, default=0.216)
a = ap.parse_args()
NY = zoneinfo.ZoneInfo('America/New_York')
_src = open('scripts/equity/flushfader_entry_sim.py').read()
exec(_src[_src.index('JOIN, MID, RATCHET'):_src.index('    return got, cost, tfill, taken') + len('    return got, cost, tfill, taken')]
     .replace('@njit(cache=True)', '@njit'), globals())
QUEUE = 1
MAKE, TAKE = 0.0020, 0.0030


def ns_at(d, sec):
    y, m, dd = map(int, d.split('-')); return int(datetime.datetime(y, m, dd, tzinfo=NY).timestamp() * 1e9) + int(sec * 1e9)


def sim_day(job):
    d, g = job
    P = pd.read_parquet(os.path.join(a.cache, 'prints', f'{d}.parquet'))
    mid = ns_at(d, 0); out = []
    for r in g.itertuples():
        qp = os.path.join(a.cache, 'quotes', f'{r.id}.parquet')
        if not os.path.exists(qp): continue
        Q = pd.read_parquet(qp).dropna(); Q = Q[(Q.bid > 0) & (Q.ask > 0) & (Q.ask >= Q.bid)]
        if len(Q) == 0: continue
        if Q.bid_size.median() < 50: Q = Q.assign(bid_size=Q.bid_size * 100, ask_size=Q.ask_size * 100)
        F = P[P.key == r.id]
        fs = (F.ts.values - mid) / 1e9; qs = (Q.ts.values - mid) / 1e9
        et = np.concatenate([np.zeros(len(qs), np.int8), np.ones(len(fs), np.int8)]); ets = np.concatenate([qs, fs]); o = np.lexsort((et, ets))
        et, ets = et[o], ets[o]; z = np.zeros(len(fs))
        eb = np.concatenate([Q.bid.values, z])[o]; ebs = np.concatenate([Q.bid_size.values.astype(float), z])[o]
        ea = np.concatenate([Q.ask.values, z])[o]; eas = np.concatenate([Q.ask_size.values.astype(float), z])[o]
        ep = np.concatenate([np.zeros(len(qs)), F.price.values])[o]; es = np.concatenate([np.zeros(len(qs)), F['size'].values.astype(float)])[o]
        elit = np.concatenate([np.zeros(len(qs), np.bool_), F.lit.values.astype(np.bool_)])[o]
        K = float(math.ceil(10.0 * max(float(Q.ask.max()), float(F.price.max()) if len(F) else 0.0, 1.0)))
        isq = et == 0
        mb = np.where(isq, K - ea, 0.0); ma = np.where(isq, K - eb, 0.0); mp = np.where(isq, 0.0, K - ep)
        s0 = r.t0 + r.sig_L
        qi = np.flatnonzero(isq & (ets <= s0))
        if len(qi) == 0: continue
        j = qi[-1]; bid0, bsz0, ask0, asz0 = eb[j], ebs[j], ea[j], eas[j]
        if not (bid0 > 0 and ask0 >= bid0): continue
        tk = 0.01 if ask0 >= 1 else 0.0001
        n = float(max(1, math.floor(a.notional / ask0)))
        i0 = int(np.searchsorted(ets, s0, side='right'))
        end_data = r.t0 + 1850
        base = dict(id=r.id, ticker=r.ticker, day=d, sess=r.sess, sig_L=r.sig_L, p_0=r.p_0, bid0=bid0, ask0=ask0,
                    spread_bp=(ask0 - bid0) / ((ask0 + bid0) / 2) * 1e4, burst=ask0 / r.p_0 - 1, n=n)
        for life in map(float, a.lives.split(',')):
            # ENTRY: the mirror book's bid = the real ask; c0 = the mirror of the signal's ask → never below it
            cj = K - ask0
            got, cost, tf, tkn = run(et, ets, mb, eas, ma, ebs, mp, es, elit, i0, s0 + a.lat, s0 + life, cj, cj, -1.0, JOIN,
                                     False, False, 0.0, 10 ** 6, True, tk, n, QUEUE, a.lat, K - ask0, asz0, K - bid0, bsz0)
            if got <= 0:
                out.append(dict(base, life=life, q=0.0)); continue
            px = K - cost / got                                       # the average sale price
            fee_in = MAKE * (got - tkn) - TAKE * tkn
            for H in map(float, a.halves.split(',')):
                tgt = math.floor((px - H * (px - r.p_0)) / tk + 1e-6) * tk
                for T in map(float, a.stops.split(',')):
                    i1 = int(np.searchsorted(ets, tf, side='right'))
                    # TARGET: a resting buy at tgt (JOIN capped at tgt: it sits at min(bid, tgt))
                    g1, c1, tf1, tk1 = run(et, ets, eb, ebs, ea, eas, ep, es, elit, i1, tf + a.lat, tf + T, tgt, tgt, -1.0, JOIN,
                                           False, False, 0.0, 10 ** 6, True, tk, got, QUEUE, a.lat, eb[i1 - 1] if i1 > 0 else bid0,
                                           ebs[i1 - 1] if i1 > 0 else bsz0, ea[i1 - 1] if i1 > 0 else ask0, eas[i1 - 1] if i1 > 0 else asz0)
                    rem = got - g1; cash_out = c1; mk = g1 - tk1; tkx = tk1
                    for S in map(float, a.steps.split(',')):
                        rem2, cash2, mk2, tkx2, how = rem, cash_out, mk, tkx, 'target' if rem <= 1e-9 else ''
                        if rem2 > 1e-9:
                            ts_ = tf + T
                            qj = np.flatnonzero(isq & (ets <= ts_))
                            if len(qj):
                                jj = qj[-1]; i2 = int(np.searchsorted(ets, ts_, side='right'))
                                g2, c2, tf2, tk2 = run(et, ets, eb, ebs, ea, eas, ep, es, elit, i2, ts_ + a.lat, end_data, 1e9, 1e9, S, NBBO_STEP,
                                                       False, False, S, 10 ** 6, True, tk, rem2, QUEUE, a.lat, eb[jj], ebs[jj], ea[jj], eas[jj])
                                rem2 -= g2; cash2 += c2; mk2 += g2 - tk2; tkx2 += tk2; how = 'ratchet'
                            if rem2 > 1e-9:                          # the data ends: taken at the last ask
                                jj = np.flatnonzero(isq)[-1]; cash2 += rem2 * ea[jj]; tkx2 += rem2; how = 'end: taken'
                        pl = px * got - cash2 + fee_in + MAKE * mk2 - TAKE * tkx2
                        out.append(dict(base, life=life, H=H, T=T, S=S, q=got, px=px, tgt=tgt, pl=pl, how=how,
                                        cover_avg=cash2 / got))
    return pd.DataFrame(out)


def main():
    e = pd.read_parquet('data/news/borrow/short_events.parquet'); e['id'] = e.id.astype(str)
    L = [1, 2, 5, 10]
    up = np.column_stack([(e[f'p_{l}'] / e.p_0 - 1).values for l in L])
    hit = up >= a.burst
    e['sig_L'] = [L[int(np.argmax(h))] if h.any() else np.nan for h in hit]
    e = e[e.sig_L.notna() & (e.sess != 'overnight') & e.borrowable & (e.adv20_prior < 20e6)]
    with Pool(6) as p:
        Rs = pd.concat(p.map(sim_day, list(e.groupby('day'))), ignore_index=True)
    Rs.to_parquet('data/news/pr_study/burst_fade_sim.parquet', index=False)
    sig = Rs.drop_duplicates('id')
    print('# The fast burst fade (< \\$20M names, up ≥ 10% within 1-10 s of a release)\n')
    print(f'{len(e)} borrowable bursts; simulated {sig.id.nunique()} (quotes cached); spread at the signal median {sig.spread_bp.median():.0f} bp; '
          f'the burst at the signal (ask vs p_0) median {sig.burst.median():+.1%}.\n')
    rows = []
    F = Rs[Rs.q > 0]
    for (life, H, T, S), g in F.groupby(['life', 'H', 'T', 'S']):
        sig_n = Rs[(Rs.life == life)].id.nunique()
        p = g.pl; s = p.sort_values(ascending=False)
        bd = p.groupby(g.day).sum(); t = bd.mean() / (bd.std(ddof=1) / math.sqrt(len(bd))) if len(bd) > 1 and bd.std() > 0 else 0.0
        rows.append(dict(life=life, half=H, stop=T, step=S, signals=sig_n, fills=len(g), usd=p.sum(), per_fill=p.mean(), win=(p > 0).mean() * 100,
                         worst=p.min(), wo_top5=s.iloc[5:].sum(), wo_worst5=s.iloc[:-5].sum(), at_target=(g.how == 'target').mean() * 100,
                         end_taken=(g.how == 'end: taken').mean() * 100, h1=p[g.day < '2026-05-25'].sum(), h2=p[g.day >= '2026-05-25'].sum(), t=t))
    T_ = pd.DataFrame(rows)
    print('## All variants (\\$ for the year)\n'); print(R.md(T_, '{:.2f}'), '\n')
    spec = F[(F.H == 0.5) & (F['T'] == 300) & (F.S == 10)]
    print('## The spec (target halfway, stop 5 min, ratchet 10 s) by session × entry life\n')
    rows = []
    for (life, sess), g in spec.groupby(['life', 'sess']):
        p = g.pl; rows.append(dict(life=life, sess=sess, fills=len(g), usd=p.sum(), per_fill=p.mean(), win=(p > 0).mean() * 100, worst=p.min()))
    print(R.md(pd.DataFrame(rows), '{:.2f}'), '\n')


if __name__ == '__main__':
    main()
