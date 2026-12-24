#!/usr/bin/env python3
r"""§49h — the BIG LOSERS of the 04:00 short of the real ≥ +50 % after-hours spikers, charted (2026-12-24, user: "Generate some charts of the big losers. I need
to get a sense whether these are liquid moves with a lot of volume coming in or illiquid drifts up").
For the worst trades (04:00 → the close, held): D 16:00–20:00 and D+1 04:00–16:00 as 1-minute candles of the 1 s VWAPs, the $ volume a minute, and the
traded seconds a minute (60 = a print every second: a liquid tape; a few = a drift on thin prints). Lines: D's close, the 04:00 entry, the 04:00–04:30 range.
And a table for the worst 30: the run-up from the entry to the day's high — its minutes, $, the share of its seconds with a print, the $ in the 30 minutes
to the high vs the 04:00–04:30 range's 30 minutes.
    cd research && python3 scripts/news/ah_spikers_losers.py > data/news/ah_spikers/losers.md 2> logs/news_ah_spikers_losers.log
    → data/news/ah_spikers/charts/<rank>_<ticker>_<day>.html"""
import os, sys
import duckdb, numpy as np, pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
sys.argv = ['x']
exec(open('scripts/news/ah_spikers_stops.py').read().split("print('# §49b")[0])       # A: the real ≥ +50 % book (entry, y0, close1 …)
NCH, NTAB, OUTD = 12, 30, 'data/news/ah_spikers/charts'
POST = open('scripts/visualization/chart_controls.js').read()
con = duckdb.connect(); con.execute("SET memory_limit='2GB'")
def bars(day, t, lo, hi):
    return con.execute(f"SELECT bucket, vwap, volume FROM 'data/intraday_1s_slim/{day}.parquet' WHERE ticker = ? AND volume > 0 AND vwap > 0 "
                       f"AND bucket >= {lo} AND bucket < {hi} ORDER BY bucket", [t]).df()
def minute(b, day):
    b = b.assign(m=b.bucket // 60, dv=b.vwap * b.volume)
    g = b.groupby('m').agg(o=('vwap', 'first'), h=('vwap', 'max'), l=('vwap', 'min'), c=('vwap', 'last'), dv=('dv', 'sum'), secs=('vwap', 'size')).reset_index()
    g['ts'] = pd.Timestamp(day) + pd.to_timedelta(g.m * 60, unit='s'); return g
L = A.nsmallest(NTAB, 'y0').reset_index(drop=True)
rows = []
for i, r in L.iterrows():
    d0, d1 = r.day, r.day1
    b0, b1 = bars(d0, r.ticker, 57600, 72000), bars(d1, r.ticker, PM0, CLOSE)
    a = b1[b1.bucket > r.t_entry]
    j = a.vwap.idxmax(); thi = int(a.bucket[j]); run = a[a.bucket <= thi]
    rng = b1[(b1.bucket >= 14400) & (b1.bucket < 16200)]; rng_dv = (rng.vwap * rng.volume).sum()
    pre30 = b1[(b1.bucket > thi - 1800) & (b1.bucket <= thi)]
    rows.append(dict(rank=i + 1, day=d1, ticker=r.ticker, spike=100 * r.ah_ret, entry=r.entry, high=a.vwap[j], t_high=f'{thi // 3600:02d}:{thi % 3600 // 60:02d}',
                     loss=r.y0, run_min=(thi - r.t_entry) / 60, run_dv=(run.vwap * run.volume).sum(), run_secs=len(run) / max(thi - r.t_entry, 1),
                     dv30=(pre30.vwap * pre30.volume).sum(), secs30=len(pre30) / 1800, rng_dv=rng_dv, close1=r.close1))
    if i >= NCH: continue
    m0, m1 = minute(b0, d0), minute(b1, d1); M = pd.concat([m0, m1], ignore_index=True)
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, row_heights=[0.6, 0.25, 0.15], vertical_spacing=0.03,
                        subplot_titles=(f'#{i+1} {r.ticker}: spike {d0} +{100*r.ah_ret:.0f} % after hours · short D+1 {d1} 04:00 @ {r.entry:.3f} · close {r.close1:.3f} → {r.y0:.0f} %',
                                        '$ volume a minute', 'traded seconds a minute (60 = every second)'))
    fig.add_trace(go.Candlestick(x=M.ts, open=M.o, high=M.h, low=M.l, close=M.c, name='1 min (1 s VWAPs)'), row=1, col=1)
    fig.add_trace(go.Bar(x=M.ts, y=M.dv, name='$ / min', marker_color='steelblue'), row=2, col=1)
    fig.add_trace(go.Bar(x=M.ts, y=M.secs, name='secs / min', marker_color='gray'), row=3, col=1)
    x0, x1 = M.ts.min(), M.ts.max()
    for y, lab, col in ((r.close, f"D's close {r.close:.3f}", 'black'), (r.entry, f'04:00 entry {r.entry:.3f}', 'red'),
                        (rng.vwap.max(), '04:00–04:30 high', 'orange'), (rng.vwap.min(), '04:00–04:30 low', 'orange')):
        fig.add_trace(go.Scatter(x=[x0, x1], y=[y, y], mode='lines', name=lab, line=dict(color=col, dash='dot', width=1)), row=1, col=1)
    fig.update_xaxes(rangeslider_visible=False, rangebreaks=[dict(bounds=[20, 4], pattern='hour')])
    fig.update_layout(height=900, showlegend=True, xaxis3_title='ET (20:00–04:00 overnight cut out)')
    fig.write_html(f'{OUTD}/{i+1:02d}_{r.ticker}_{d1}.html', config={'scrollZoom': True, 'displayModeBar': True}, post_script=POST)
T = pd.DataFrame(rows)
print('# §49h The worst 30 trades of the 04:00 short (real ≥ +50 % after-hours spikes), held to the close\n')
print('The run-up = from the 04:00 entry fill to D+1\'s high. secs = the share of seconds with a print (1.0 = every second). The 30 min to the high vs the '
      '04:00–04:30 range: $ ratio. Charts 1–12: `data/news/ah_spikers/charts/`.\n')
print('| # | D+1 | ticker | AH spike | entry | high (at) | close | loss | run-up: min · $ · secs | 30 min to the high: $ · secs | × the range\'s $ |\n|---|---|---|---|---|---|---|---|---|---|---|')
for r in T.itertuples():
    print(f'| {r.rank} | {r.day} | {r.ticker} | +{r.spike:.0f} % | {r.entry:.3f} | {r.high:.3f} ({r.t_high}) | {r.close1:.3f} | {r.loss:.0f} % | '
          f'{r.run_min:.0f} · ${r.run_dv/1e6:.1f}M · {r.run_secs:.2f} | ${r.dv30/1e6:.2f}M · {r.secs30:.2f} | {r.dv30 / r.rng_dv if r.rng_dv > 0 else np.nan:.1f} |')
print(f'\nMedians (30 trades): run-up {T.run_min.median():.0f} min, ${T.run_dv.median()/1e6:.1f}M, a print in {T.run_secs.median():.0%} of its seconds; '
      f'the 30 minutes to the high ${T.dv30.median()/1e6:.2f}M, a print in {T.secs30.median():.0%} of its seconds, {(T.dv30 / T.rng_dv).median():.1f} × the range\'s $.')
