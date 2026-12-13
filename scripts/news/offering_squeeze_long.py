#!/usr/bin/env python3
r"""§36e — STOP AND REVERSE: go LONG the deep-discount offering that squeezes through the short's stop (user 2026-12-13:
"Could we maybe take the deep discount offering that hit our stops on the long side?").

A long needs no borrow, so every eff ≤ −30 % offering with tape counts (all tiers, both eras: NewsWare 2023-09 → 2025-11
floored stamps + Benzinga 2025-11 → 2026-11), not only the 93 borrowable shorts. Everything is anchored to the RELEASE:
  H     the day's high before the release (1 s vwaps, 04:00 → t0)
  H2    max(H, the high in [t0, t0 + 10 s])     ref10  the last print before t0 + 10 s
  stop  min(1.10 × H2, 1.25 × ref10)             (§36c's capped short stop, made lag-free)
TRIGGER: the first 1 s bar in (t0 + 10, t0 + 1,800] whose vwap exceeds the stop. BUY at the next bar's vwap × 1.01.
EXIT: the last print at t0 + 1,800 / t0 + 3,600 / 16:00 (or the day's last before it), × 0.99 (marketable both ways).
Returns are simple, after the 2 × 1 % slippage, before commissions (IBKR's 1 % cap matters only under ~\$1).
    cd research && python3 scripts/news/offering_squeeze_long.py > data/news/pr_fill_nw/squeeze_long.md 2> logs/news_offering_squeeze_long.log
"""
import glob
import duckdb, numpy as np, pandas as pd

g = open('scripts/news/offerday_guard.py').read(); ns = {}; exec(g.split("E = events()")[0], ns)
E = ns['events']()
E = E[(E.eff_discount <= -0.3) & (E.sess != 'overnight')].copy()
E['t0'] = (E.t_rel - pd.to_datetime(E.day)).dt.total_seconds()
E = E.drop_duplicates(['ticker', 'day']).reset_index(drop=True)
con = duckdb.connect(); rows = []
for r in E.itertuples():
    f = f'data/intraday_1s_slim/{r.day}.parquet'
    b = con.execute(f"select bucket, vwap, volume from read_parquet('{f}') where ticker = '{r.ticker}' and bucket >= 14400 order by bucket").df()
    if b.empty: continue
    pre = b[b.bucket < r.t0].vwap
    first10 = b[(b.bucket >= r.t0) & (b.bucket < r.t0 + 10)].vwap
    if pre.empty: continue
    H = pre.max(); H2 = max(H, first10.max() if len(first10) else H)
    w = b[b.bucket < r.t0 + 10].vwap; ref10 = w.iloc[-1]
    stop = min(1.10 * H2, 1.25 * ref10)
    win = b[(b.bucket > r.t0 + 10) & (b.bucket <= r.t0 + 1800)].reset_index(drop=True)
    hit = win.index[win.vwap > stop]
    out = dict(day=r.day, ticker=r.ticker, era=r.era, sess=r.sess, eff=r.eff_discount, H=H, ref10=ref10, stop=stop, title=r.title, trig=len(hit) > 0)
    if len(hit):
        i = hit[0]; t_in = win.bucket.iloc[min(i + 1, len(win) - 1)]; px_in = win.vwap.iloc[min(i + 1, len(win) - 1)] * 1.01
        out.update(t_trig=win.bucket.iloc[i] - r.t0, px_in=px_in)
        for nm, T in (('r30', r.t0 + 1800), ('r60', r.t0 + 3600), ('rclose', 57600)):
            x = b[(b.bucket <= T) & (b.bucket >= t_in)].vwap
            out[nm] = (x.iloc[-1] * 0.99 / px_in - 1) if len(x) else np.nan
    rows.append(out)
R = pd.DataFrame(rows)
T = R[R.trig].copy()
T['yr'] = T.day.str[:4]


def pf(x):
    x = x.dropna(); w, l = x[x > 0].sum(), -x[x < 0].sum(); return round(w / l, 2) if l > 0 else np.inf


def agg(t):
    d = dict(n=len(t))
    for c in ('r30', 'r60', 'rclose'):
        x = t[c].dropna(); s = x.sort_values(ascending=False)
        d[c] = f'{x.mean() * 100:+.1f}% · med {x.median() * 100:+.1f}% · PF {pf(x)} ({pf(s.iloc[3:]) if len(s) > 3 else np.nan})'
    return pd.Series(d)


print('# §36e Stop-and-reverse: LONG the deep-discount offering that squeezes through the stop\n')
print(f'{len(E)} eff ≤ −30 % offerings (not overnight); {len(R)} with tape and a pre-release print; the stop TRIGGERED on {len(T)} '
      f'({len(T) / len(R) * 100:.0f} %), a median {T.t_trig.median():.0f} s after the release.\n')
print('Cells: mean · median · PF (w/o top 3), after 1 % slippage each way, before commissions.\n')
print(pd.DataFrame({'all triggered': agg(T)}).T.to_markdown(), '\n')
for k, nm in (('yr', 'year'), ('era', 'era'), ('sess', 'session')):
    print(f'## By {nm}\n'); print(T.groupby(k).apply(agg, include_groups=False).to_markdown(), '\n')
T['band'] = pd.cut(T.px_in, [0, 1, 5, 1e9], labels=['<$1', '$1-5', '>$5'])
print('## By price\n'); print(T.groupby('band', observed=True).apply(agg, include_groups=False).to_markdown(), '\n')
T['when'] = pd.cut(T.t_trig, [0, 60, 300, 1800], labels=['≤ 1 min', '1-5 min', '5-30 min'])
print('## By trigger time after the release\n'); print(T.groupby('when', observed=True).apply(agg, include_groups=False).to_markdown(), '\n')
print('## The triggered trades\n')
print(T.sort_values('day')[['day', 'ticker', 'sess', 'eff', 'stop', 't_trig', 'px_in', 'r30', 'r60', 'rclose', 'title']]
      .assign(eff=lambda z: z.eff.round(2), r30=lambda z: (z.r30 * 100).round(1), r60=lambda z: (z.r60 * 100).round(1),
              rclose=lambda z: (z.rclose * 100).round(1), title=lambda z: z.title.str.slice(0, 50)).round(3).to_markdown(index=False))
