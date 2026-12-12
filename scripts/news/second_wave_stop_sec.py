#!/usr/bin/env python3
r"""§30j — the wave stop on SUB-MINUTE windows (user 2026-12-12: "Since 2m windows are so much worse, maybe 30,40,50s windows could
do even better than 1m windows?"). The §30e fade unchanged (≥ \$1, borrowable, maker short at minute 8, IBKR fees, \$5k). From the
1 s tape, windows of W seconds aligned to the release t0 (window j = [t0 + jW, t0 + (j+1)W)):
  REF_W  = the most shares in one window inside the spike's first 120 s (the span of §30's two 1-minute windows)
  STOP   = the first window starting at or after the minute-8 signal (t0 + 540) and ending by the +30 min exit, with more shares
           than REF_W and its close (the last 1 s VWAP) above the previous window's close; the cover = a marketable buy 3 s after
           the window ends (pr_fill_sim.py --side long at every needed stop signal, a fresh cache data/news/pr_fill_wavestop4/).
W = 30 / 40 / 50 / 60 s (60 s on this grid = §30g's 1-minute rule, recomputed here as the control).
    cd research && python3 scripts/news/second_wave_stop_sec.py events && <the sim> && python3 scripts/news/second_wave_stop_sec.py report
"""
import os, sys
CMD = sys.argv[1]; sys.argv = sys.argv[:1]
import duckdb, numpy as np, pandas as pd
exec(open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0])     # pl_ib(), side_fee(), pf(), ld()
src = open('scripts/news/second_wave_stop_entry.py').read()
exec(src[src.index("X = pd.read_parquet('data/news/second_wave/events.parquet')"):src.index("M = pd.read_parquet")])   # S
WS = (30, 40, 50, 60)
ENTRIES = ('step 5s|500bp', 'join touch 60s|50bp')
STOPS = 'data/news/second_wave/wave_stops_sec.parquet'


def compute_stops():
    con = duckdb.connect(); con.execute("set memory_limit='3GB'; set threads=8")
    ev = S[['base', 'ticker', 'day', 'base_t0']].drop_duplicates('base')
    out = []
    for d, g in ev.groupby('day'):
        w = g[['ticker', 'base_t0']].rename(columns={'base_t0': 't0'}).copy(); w['hi'] = w.t0 + 540 + 1800 + 60
        con.register('w', w)
        Bk = con.execute(f"select b.ticker, w.t0, b.bucket, b.vwap, b.volume from read_parquet('data/intraday_1s_slim/{d}.parquet') b join w using (ticker) "
                         f"where b.bucket >= w.t0 and b.bucket < w.hi and b.volume > 0 order by 1, 2, 3").df()
        con.unregister('w')
        for r in g.itertuples():
            b = Bk[(Bk.ticker == r.ticker) & (Bk.t0 == r.base_t0)]
            if not len(b): continue
            rel = (b.bucket - r.base_t0).values
            for W in WS:
                j = rel // W
                agg = pd.DataFrame({'j': j, 'v': b.volume.values, 'p': b.vwap.values}).groupby('j').agg(sh=('v', 'sum'), cl=('p', 'last'))
                nwin = (2340 + 60) // W + 2
                agg = agg.reindex(range(nwin)); agg['sh'] = agg.sh.fillna(0); agg['cl'] = agg.cl.ffill()
                ref = agg.sh.iloc[:max(1, 120 // W)].max()
                hit = None
                for jj in range(int(np.ceil(540 / W)), nwin):
                    if (jj + 1) * W > 540 + 1800: break
                    if agg.sh.iloc[jj] > ref and agg.cl.iloc[jj] > agg.cl.iloc[jj - 1]: hit = (jj + 1) * W; break
                out.append(dict(base=r.base, W=W, stop_rel=hit))
    T = pd.DataFrame(out); T.to_parquet(STOPS, index=False); return T


if CMD == 'events':
    T = compute_stops().merge(S[['base', 'ticker', 'day', 'base_t0', 'sess', 'adv20_prior']].drop_duplicates('base'), on='base')
    print(T.groupby('W').stop_rel.apply(lambda s: int(s.notna().sum())).to_dict(), 'stops by W')
    T = T[T.stop_rel.notna()]
    E = pd.DataFrame(dict(ticker=T.ticker, day=T.day, t0=(T.base_t0 + T.stop_rel).astype(int), sess=T.sess, adv20_prior=T.adv20_prior)).drop_duplicates(['ticker', 'day', 't0'])
    E['id'] = 'stop4:' + E.ticker + ':' + E.day + ':' + E.t0.astype(str); E['event'] = 'wave_stop'
    for c in ('f_5', 'f_1800', 'w_5'): E[c] = np.nan
    E.to_parquet('data/news/second_wave/stop_cover_events4.parquet', index=False); print(len(E), 'cover events'); sys.exit()

T = pd.read_parquet(STOPS)
CV = ld('data/news/pr_fill_wavestop4/sim.parquet').set_index(['ticker', 'day', 't0'])
print('# §30j — the wave stop on 30 / 40 / 50 / 60-second windows (≥ \\$1, borrowable; the whole hold; IBKR fees, \\$5k)\n')
rows = []
for k in ENTRIES:
    r = pl_ib(S.reset_index(drop=True), k, 'step30 fb300', 'short')
    for W in (None,) + WS:
        st = T[T.W == W].set_index('base').stop_rel if W else None
        out = []
        for i, x in enumerate(S.itertuples()):
            q, px, tf = S['q_' + k].iloc[i], S['px_' + k].iloc[i], S['t_' + k].iloc[i]
            if not (q > 0) or not (x.s >= 1 and x.borrow): continue
            p, stopped = r.ib.iloc[i], False
            sr = st.get(x.base, np.nan) if W else np.nan
            if sr == sr:
                if tf == tf and tf > sr - 540: continue
                key = (x.ticker, x.day, int(x.base_t0 + sr))
                if key in CV.index and CV.loc[key, 'q_take|500bp'] > 0:
                    pc = CV.loc[key, 'px_take|500bp']; V0, V1 = px * q, pc * q
                    p = V0 - V1 - side_fee(pd.Series([q]), pd.Series([V0]), pd.Series([0.0]), pd.Series([q]), pd.Series([px])).iloc[0] \
                        - side_fee(pd.Series([q]), pd.Series([V1]), pd.Series([q]), pd.Series([0.0]), pd.Series([pc])).iloc[0] - 0.0000206 * V0
                    stopped = True
            out.append(dict(p=p, stopped=stopped, day=x.day))
        g = pd.DataFrame(out); p = g.p; s = p.sort_values(ascending=False)
        rows.append(dict(entry=k, window=f'{W} s' if W else 'no stop', fills=len(p), stopped=int(g.stopped.sum()), usd=round(p.sum()),
                         mean_pct=round(p.mean() / 50, 2), PF=round(pf(p), 2), PF_wo3=round(pf(s.iloc[3:]), 2), win=round((p > 0).mean() * 100),
                         worst=round(p.min()), stopped_mean_pct=round(g.p[g.stopped].mean() / 50, 2) if g.stopped.any() else np.nan,
                         PF_H1=round(pf(p[g.day < '2026-05-25']), 2), PF_H2=round(pf(p[g.day >= '2026-05-25']), 2)))
print(pd.DataFrame(rows).to_markdown(index=False))
