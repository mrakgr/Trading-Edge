#!/usr/bin/env python3
r"""§30k — the ROLLING 60 s wave stop, and MAKER covers (user 2026-12-12: "What about a rolling version of the 60s stop? Would covering
using ratchet maker orders be better?"). The §30e fade unchanged (≥ \$1, borrowable, maker short at minute 8, IBKR fees, \$5k).
  block 60 s   §30g / §30j: fixed minutes from the release; a minute with more shares than REF = max(minute 0, minute 1), closing up
  rolling 60 s every second t from the minute-8 signal to the exit: the shares in [t − 60, t) > REF and the 1 s VWAP at t above
               the one at t − 60 → the stop signal at t
COVERS at the stop signal + 3 s (pr_fill_sim.py --side long; block stops: data/news/pr_fill_wavestop4/, rolling: a fresh
data/news/pr_fill_wavestop5/): 'take ≤ +5 %' (marketable, §30g), or a MAKER buy — 'step 1s|500bp' / 'step 3s|500bp' (the
ratchet, ≤ +5 %), 'join touch 60s' (rest at the bid for 60 s). The part a maker cover leaves unfilled (its fill fraction of the
position) exits with the normal +30 min maker cover.
    cd research && python3 scripts/news/second_wave_stop_roll.py events && <the sim> && python3 scripts/news/second_wave_stop_roll.py report
"""
import sys
CMD = sys.argv[1]; sys.argv = sys.argv[:1]
import duckdb, numpy as np, pandas as pd
exec(open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0])     # pl_ib(), side_fee(), pf(), ld()
src = open('scripts/news/second_wave_stop_entry.py').read()
exec(src[src.index("X = pd.read_parquet('data/news/second_wave/events.parquet')"):src.index("M = pd.read_parquet")])   # S
ENTRIES = ('step 5s|500bp', 'join touch 60s|50bp')
ROLL = 'data/news/second_wave/wave_stops_roll.parquet'

if CMD == 'events':
    con = duckdb.connect(); con.execute("set memory_limit='3GB'; set threads=8")
    ev = S[['base', 'ticker', 'day', 'base_t0', 'ref_sh', 'sess', 'adv20_prior']].drop_duplicates('base')
    out = []
    for d, g in ev.groupby('day'):
        w = g[['ticker', 'base_t0']].rename(columns={'base_t0': 't0'}).copy(); w['hi'] = w.t0 + 540 + 1800 + 10
        con.register('w', w)
        Bk = con.execute(f"select b.ticker, w.t0, b.bucket, b.vwap, b.volume from read_parquet('data/intraday_1s_slim/{d}.parquet') b join w using (ticker) "
                         f"where b.bucket >= w.t0 + 400 and b.bucket < w.hi and b.volume > 0 order by 1, 2, 3").df()
        con.unregister('w')
        for r in g.itertuples():
            b = Bk[(Bk.ticker == r.ticker) & (Bk.t0 == r.base_t0)]
            hit = None
            if len(b):
                rel = (b.bucket - r.base_t0).values
                full = np.arange(400, 540 + 1800 + 11)
                vol = np.zeros(len(full)); px = np.full(len(full), np.nan)
                ix = rel - 400; vol[ix] = b.volume.values; px[ix] = b.vwap.values
                px = pd.Series(px).ffill().values
                cs = np.concatenate([[0], np.cumsum(vol)])
                for t in range(540 + 1, 540 + 1800 + 1):           # window [t-60, t) = indices t-60-400 .. t-1-400
                    i1, i0 = t - 400, t - 60 - 400
                    v = cs[i1] - cs[i0]
                    if v > r.ref_sh and px[i1 - 1] == px[i1 - 1] and px[i0] == px[i0] and px[i1 - 1] > px[i0]:
                        hit = t; break
            out.append(dict(base=r.base, stop_rel=hit, ticker=r.ticker, day=r.day, base_t0=r.base_t0, sess=r.sess, adv20_prior=r.adv20_prior))
    T = pd.DataFrame(out); T.to_parquet(ROLL, index=False)
    print(int(T.stop_rel.notna().sum()), 'rolling stops')
    T = T[T.stop_rel.notna()]
    E = pd.DataFrame(dict(ticker=T.ticker, day=T.day, t0=(T.base_t0 + T.stop_rel).astype(int), sess=T.sess, adv20_prior=T.adv20_prior)).drop_duplicates(['ticker', 'day', 't0'])
    E['id'] = 'stop5:' + E.ticker + ':' + E.day + ':' + E.t0.astype(str); E['event'] = 'wave_stop'
    for c in ('f_5', 'f_1800', 'w_5'): E[c] = np.nan
    E.to_parquet('data/news/second_wave/stop_cover_events5.parquet', index=False); print(len(E), 'cover events'); sys.exit()

BL = pd.read_parquet('data/news/second_wave/wave_stops_sec.parquet'); BL = BL[BL.W == 60].set_index('base').stop_rel
RO = pd.read_parquet(ROLL).set_index('base').stop_rel
CVB = ld('data/news/pr_fill_wavestop4/sim.parquet').set_index(['ticker', 'day', 't0'])
CVR = ld('data/news/pr_fill_wavestop5/sim.parquet').set_index(['ticker', 'day', 't0'])
COVERS = ('take|500bp', 'step 1s|500bp', 'step 3s|500bp', 'join touch 60s|50bp')
print('# §30k — rolling vs block 60 s wave stop × marketable vs maker covers (≥ \\$1, borrowable; IBKR fees, \\$5k)\n')
rows = []
for k in ENTRIES:
    r = pl_ib(S.reset_index(drop=True), k, 'step30 fb300', 'short')
    for stop_nm, ST, CV in (('no stop', None, None), ('block 60 s', BL, CVB), ('rolling 60 s', RO, CVR)):
        for cov in (COVERS if ST is not None else ('-',)):
            out = []
            for i, x in enumerate(S.itertuples()):
                q, px, tf = S['q_' + k].iloc[i], S['px_' + k].iloc[i], S['t_' + k].iloc[i]
                if not (q > 0) or not (x.s >= 1 and x.borrow): continue
                base_p = r.ib.iloc[i]; p, stopped = base_p, False
                sr = ST.get(x.base, np.nan) if ST is not None else np.nan
                if sr == sr:
                    if tf == tf and tf > sr - 540: continue
                    key = (x.ticker, x.day, int(x.base_t0 + sr))
                    if key in CV.index and CV.loc[key, 'q_' + cov] > 0:
                        c = CV.loc[key]; pc = c['px_' + cov]
                        frac = min(1.0, c['q_' + cov] / (5000.0 / c['s'])) if cov != 'take|500bp' else 1.0
                        V0, V1 = px * q * frac, pc * q * frac
                        taken = c['tk_' + cov] / max(c['q_' + cov], 1)
                        part = V0 - V1 - side_fee(pd.Series([q * frac]), pd.Series([V0]), pd.Series([0.0]), pd.Series([q * frac]), pd.Series([px])).iloc[0] \
                               - side_fee(pd.Series([q * frac]), pd.Series([V1]), pd.Series([q * frac * taken]), pd.Series([q * frac * (1 - taken)]), pd.Series([pc])).iloc[0] - 0.0000206 * V0
                        p = part + (1 - frac) * base_p; stopped = True
                out.append(dict(p=p, stopped=stopped, day=x.day))
            g = pd.DataFrame(out); p = g.p; s = p.sort_values(ascending=False)
            rows.append(dict(entry=k, stop=stop_nm, cover=cov, fills=len(p), stopped=int(g.stopped.sum()), usd=round(p.sum()),
                             PF=round(pf(p), 2), PF_wo3=round(pf(s.iloc[3:]), 2), win=round((p > 0).mean() * 100), worst=round(p.min()),
                             stopped_mean_pct=round(g.p[g.stopped].mean() / 50, 2) if g.stopped.any() else np.nan,
                             PF_H1=round(pf(p[g.day < '2026-05-25']), 2), PF_H2=round(pf(p[g.day >= '2026-05-25']), 2)))
print(pd.DataFrame(rows).to_markdown(index=False))
