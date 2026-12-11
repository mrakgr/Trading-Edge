#!/usr/bin/env python3
r"""§30b — PYRAMIDING into the post-spike moves (user 2026-12-11: "What if we were constantly averaging up into the winners
every 30-60s? … we make a new buy every 30s if that buy is higher than the previous buy … our losers would be quite small").
Events: §30's 709 thin-name news spikes (data/news/second_wave/events.parquet), the start = the second-wave signal (end of
the wave minute + 5 s) or minute 8 without a wave. From the 1 s tape:
  start    one \$1k clip at the \$1k VWAP from the start
  add      every STEP s (30 / 60): if the last 1 s VWAP > the last buy price, one more \$1k clip (≤ MAXC clips in all)
  stop     checked every second: the 1 s VWAP < (last buy × (1 − s)) [stop=last] or < (average cost × (1 − s)) [stop=avg]
  exit     the stop, else +30 min; the exit fills at the VWAP of the position's full dollar size from that second
CONTROLS: the same rule with no adds (one clip, same stop); RANDOM adds (each STEP a coin flip instead of "above the last buy",
same number of adds on average). No fees.
    cd research && python3 scripts/news/second_wave_pyramid.py > data/news/second_wave/pyramid.md 2> logs/news_second_wave_pyramid.log
    cd research && python3 scripts/news/second_wave_pyramid.py --nostop > data/news/second_wave/pyramid_nostop.md   # §30c
"""
import glob, os, sys
import duckdb, numpy as np, pandas as pd

TAPE = 'data/intraday_1s_slim'
CLIP, HOLD = 1000.0, 1800


def vwap_usd(t, px, vol, i0, usd):
    dv = np.cumsum(px[i0:] * vol[i0:]); j = np.searchsorted(dv, usd)
    if j >= len(dv): j = len(dv) - 1
    return float(dv[j] / np.sum(vol[i0:i0 + j + 1]))


def run(t, px, vol, t_in, step, maxc, stop, s, mode, rng, hold=HOLD):
    i = np.searchsorted(t, t_in)
    if i >= len(t): return None
    buys = [vwap_usd(t, px, vol, i, CLIP)]; sh = [CLIP / buys[0]]
    nxt = t_in + step; end = t_in + hold
    j = i
    while j < len(t) and t[j] < end:
        cost = CLIP * len(buys) / sum(sh)
        ref = buys[-1] if stop == 'last' else cost
        if stop != 'none' and px[j] < ref * (1 - s): break
        if t[j] >= nxt:
            nxt += step
            go = (px[j] > buys[-1]) if mode == 'up' else (mode == 'rand' and rng.random() < 0.5)
            if go and len(buys) < maxc:
                b = vwap_usd(t, px, vol, j, CLIP); buys.append(b); sh.append(CLIP / b)
        j += 1
    j = min(j, len(t) - 1)
    pos = sum(sh); xv = vwap_usd(t, px, vol, j, pos * px[j])
    return dict(clips=len(buys), cost=CLIP * len(buys), pnl=pos * xv - CLIP * len(buys), stopped=t[j] < end)


def main():
    X = pd.read_parquet('data/news/second_wave/events.parquet')
    con = duckdb.connect(); con.execute("set memory_limit='3GB'; set threads=8")
    rng = np.random.default_rng(1)
    NOSTOP = '--nostop' in sys.argv          # §30c (user: "What if we did it without price stops?"): no stop, exit at +30 / +60 min
    CFG = ([(step, 10, 'none', 0.0, mode, hold) for step in (30, 60) for mode in ('up', 'none', 'rand') for hold in (1800, 3600)] if NOSTOP else
           [(step, maxc, stop, s, mode, HOLD) for step in (30, 60) for maxc in (10,) for stop in ('last', 'avg') for s in (0.05, 0.10)
            for mode in ('up', 'none', 'rand')])
    rows = []
    for d, g in X.groupby('day'):
        w = g[['ticker', 't0', 'k_in']].copy(); w['lo'] = w.t0 + 60 * (w.k_in + 1); w['hi'] = w.lo + 3600 + 900
        con.register('w', w)
        B = con.execute(f"select b.ticker, w.t0, b.bucket, b.vwap, b.volume from read_parquet('{TAPE}/{d}.parquet') b join w using (ticker) "
                        f"where b.bucket between w.lo and w.hi and b.volume > 0 order by 1, 2, 3").df()
        con.unregister('w')
        for r in g.itertuples():
            b = B[(B.ticker == r.ticker) & (B.t0 == r.t0)]
            if len(b) < 5: continue
            t, px, vol = b.bucket.values.astype(float), b.vwap.values.astype(float), b.volume.values.astype(float)
            t_in = r.t0 + 60 * (r.k_in + 1) + 5
            for c in CFG:
                o = run(t, px, vol, t_in, *c[:5], rng, c[5])
                if o: rows.append(dict(id=r.id, wave=pd.notna(r.wave), step=c[0], maxc=c[1], stop=c[2], s=c[3], mode=c[4], hold=c[5], **o))
    R = pd.DataFrame(rows); R.to_parquet('data/news/second_wave/pyramid' + ('_nostop' if NOSTOP else '') + '.parquet', index=False)

    def pf(x):
        l = -x[x < 0].sum(); return np.inf if l == 0 else x[x > 0].sum() / l

    def summ(g):
        p = g.pnl; s = p.sort_values(ascending=False)
        return pd.Series(dict(n=len(g), usd=p.sum(), per_trade=p.mean(), ret_on_cost=p.sum() / g.cost.sum() * 100, PF=pf(p), PF_wo3=pf(s.iloc[3:]),
                              win=(p > 0).mean() * 100, avg_win=p[p > 0].mean(), avg_loss=p[p < 0].mean(), worst=p.min(), clips=g.clips.mean(),
                              stopped=g.stopped.mean() * 100))
    print('# §30b — pyramiding into post-spike moves (\\$1k clips, ≤ 10, exit +30 min or the stop; no fees)\n')
    for nm, m in (('second wave (311)', R.wave), ('all spikes (709)', R.wave | ~R.wave)):
        print(f'## {nm}\n')
        T = R[m].groupby(['step', 'stop', 's', 'hold', 'mode']).apply(summ, include_groups=False)
        print(T.round(2).to_markdown(), '\n')


if __name__ == '__main__':
    main()
