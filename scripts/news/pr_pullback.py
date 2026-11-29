#!/usr/bin/env python3
r"""News — BUY THE PULLBACK after a release spike (user 2026-11-29): "if a lot of them spike 10%, then maybe putting some
limit orders in case they pull back to 5% or so might be profitable".

Events: the press releases of pr_tape_study.py (one US ticker, law-firm ads out, first per ticker-day, the tape not dark),
by liquidity (prior-20-day ADV). The 1 s tape (data/intraday_1s_slim, VWAP per second) from the release to +2 h.
  SPIKE  the first second within --spike-window s of the release whose VWAP ≥ p_0 × (1 + S)   (p_0 = the last price before)
  ORDER  from then (+1 s), a resting buy limit at p_0 × (1 + P), live --life s
  FILL   the first second whose VWAP is BELOW the limit, at the limit (a resting order is filled as the price passes it)
  EXIT   the VWAP of the second at fill + H (a taker sell; `net1` = −1% for the spread + fees of a small name)
CONTROL: the placebo days (pr_study_placebo5: the same ticker and clock time 5 trading days earlier, no release) through the
same rule — a spike WITHOUT news.

    cd research && python3 scripts/news/pr_pullback.py > data/news/pr_study/pullback.md 2> logs/news_pr_pullback.log
"""
import argparse, glob, os, sys
from multiprocessing import Pool
sys.path.insert(0, 'scripts/news')
import numpy as np, pandas as pd, duckdb
import pr_tape_report as R

ap = argparse.ArgumentParser()
ap.add_argument('--spike-window', type=float, default=300)
ap.add_argument('--workers', type=int, default=4)
a = ap.parse_args()
TAPE = 'data/intraday_1s_slim'
SPLIT = '2026-05-25'
GRID = [(0.10, 0.05), (0.10, 0.02), (0.10, 0.0), (0.20, 0.10), (0.20, 0.05), (0.20, 0.0), (0.05, 0.02), (0.05, 0.0)]
LIFE = [600, 1800]
HOLD = [300, 900, 1800, 3600]


def day_paths(job):
    """For one tape day: {event id: (seconds since release, vwap)} over [t0, t0 + 2 h]."""
    d, g = job
    f = f'{TAPE}/{d}.parquet'
    if not os.path.exists(f): return {}
    con = duckdb.connect(); con.execute("SET memory_limit='2GB'"); con.execute('SET threads=2')
    w = pd.DataFrame(dict(id=g.id.astype(str).values, ticker=g.ticker.values, t0=g.t0.astype(int).values))
    con.register('w', w)
    b = con.execute(f"""select w.id, b.bucket - w.t0 as s, b.vwap from read_parquet('{f}') b join w on b.ticker = w.ticker
                        and b.bucket >= w.t0 and b.bucket <= w.t0 + 7200 where b.volume > 0 order by 1, 2""").df()
    con.close()
    return {k: (v.s.values, v.vwap.values) for k, v in b.groupby('id')}


def simulate(ev, paths):
    rows = []
    for r in ev.itertuples():
        p = paths.get(str(r.id))
        if p is None or not (r.p_0 > 0): continue
        s, v = p
        for S, P in GRID:
            hit = np.flatnonzero((s <= a.spike_window) & (v >= r.p_0 * (1 + S)))
            if len(hit) == 0: continue
            ts = s[hit[0]]; lim = r.p_0 * (1 + P)
            for life in LIFE:
                fi = np.flatnonzero((s > ts) & (s <= ts + life) & (v < lim))
                rec = dict(id=r.id, ticker=r.ticker, day=r.day, sess=r.sess, liq=r.liq, S=S, P=P, life=life, t_spike=ts,
                           peak=v[(s >= ts) & (s <= ts + 60)].max() / r.p_0 - 1, filled=len(fi) > 0)
                if len(fi):
                    tf = s[fi[0]]; rec['t_fill'] = tf
                    for H in HOLD:
                        j = np.flatnonzero(s <= tf + H)
                        rec[f'r_{H}'] = np.log(v[j[-1]] / lim) if (len(j) and s[j[-1]] >= tf + H - 120) else np.nan
                rows.append(rec)
    return pd.DataFrame(rows)


def load(d, liq, drop_keys=None):
    ev = R.load(d, liq, drop_keys=drop_keys)
    ev = ev[~ev.ad & ~ev.overnight].sort_values(['ticker', 'day', 't0']).drop_duplicates(['ticker', 'day'])
    return ev


def run_set(ev):
    with Pool(a.workers) as pool:
        parts = pool.map(day_paths, list(ev.groupby('tape_day' if 'tape_day' in ev else 'day')))
    paths = {}
    for x in parts: paths.update(x)
    return simulate(ev, paths)


def summary(t, label):
    rows = []
    for (liq, S, P, life), g in t.groupby(['liq', 'S', 'P', 'life'], observed=True):
        f = g[g.filled]
        d = dict(liq=liq, spike=f'+{S:.0%}', limit=f'+{P:.0%}', life=life, spikes=len(g), fill_pct=100 * len(f) / max(len(g), 1))
        for H in HOLD:
            r = f[f'r_{H}'].dropna()
            d[f'h{H}'] = r.clip(-.5, .5).mean() * 100 if len(r) >= 10 else np.nan
        r = f['r_1800'].dropna().clip(-.5, .5)
        d.update(win1800=(r > 0).mean() * 100 if len(r) else np.nan, med1800=r.median() * 100 if len(r) else np.nan,
                 h1=r[f.loc[r.index, 'day'] < SPLIT].mean() * 100, h2=r[f.loc[r.index, 'day'] >= SPLIT].mean() * 100)
        rows.append(d)
    print(f'## {label}\n')
    print('Returns in % (log, clipped ±50%) from the limit price to the 1 s VWAP H s after the fill; −1% for costs not taken.\n')
    print(R.md(pd.DataFrame(rows), '{:.2f}'), '\n')


def main():
    liq = R.liquidity()
    ev = load('data/news/pr_study', liq)
    keys = pd.MultiIndex.from_frame(ev[['ticker', 'day']].drop_duplicates())
    plc = load('data/news/pr_study_placebo5', liq, drop_keys=keys)
    print('# Buying the pullback after a release spike\n')
    print(f'{len(ev)} releases, {len(plc)} placebo windows; spike within {a.spike_window:.0f} s of the release.\n')
    t = run_set(ev); t.to_parquet('data/news/pr_study/pullback_events.parquet', index=False)
    summary(t[t.sess != 'rth'], 'RELEASES, extended hours')
    summary(t[t.sess == 'rth'], 'RELEASES, regular hours')
    tp = run_set(plc)
    summary(tp[tp.sess != 'rth'], 'PLACEBO (no release), extended hours')


if __name__ == '__main__':
    main()
