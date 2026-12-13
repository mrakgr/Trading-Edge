#!/usr/bin/env python3
r"""A news trade on the 1 s tape — price + volume around the release, with the entry / exit and the ranges marked (user
2026-12-13: "I want to see the chart of this", the SBET 2025-05-27 deep-discount short that squeezed).

    cd research && python3 scripts/news/news_trade_chart.py --ticker SBET --day 2025-05-27 --t0 28800 \
        --entry 28803:11.62 --exit 30600:23.52 --title "SBET $425M PIPE, eff. discount −46 %"

--t0 / entry / exit times are seconds since 00:00 ET. Draws the session from --start to --end (default 04:00 → 16:00),
the previous trading day's high / low, the high / low before the release, and writes data/news/charts/<T>_<day>.html
with chart_controls.js (middle-click pan, a/s/d dragmodes).
"""
import argparse, glob, os
import duckdb, pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def hms(s): return f'{int(s // 3600):02d}:{int(s % 3600 // 60):02d}:{int(s % 60):02d}'


ap = argparse.ArgumentParser()
ap.add_argument('--ticker', required=True); ap.add_argument('--day', required=True); ap.add_argument('--t0', type=float, required=True)
ap.add_argument('--entry', default=''); ap.add_argument('--exit', default=''); ap.add_argument('--title', default='')
ap.add_argument('--start', type=float, default=4 * 3600); ap.add_argument('--end', type=float, default=16 * 3600)
ap.add_argument('--bar', type=int, default=10, help='seconds per plotted bar')
a = ap.parse_args()
days = sorted(os.path.basename(f)[:10] for f in glob.glob('data/intraday_1s_slim/*.parquet'))
prev = days[days.index(a.day) - 1]
con = duckdb.connect()
q = "select bucket, vwap, volume from read_parquet('data/intraday_1s_slim/{d}.parquet') where ticker = '{t}' order by bucket"
b = con.execute(q.format(d=a.day, t=a.ticker)).df()
p = con.execute(q.format(d=prev, t=a.ticker)).df()
b = b[(b.bucket >= a.start) & (b.bucket <= a.end)].copy()
b['k'] = (b.bucket // a.bar) * a.bar
g = b.groupby('k').agg(o=('vwap', 'first'), h=('vwap', 'max'), l=('vwap', 'min'), c=('vwap', 'last'), v=('volume', 'sum')).reset_index()
g['t'] = pd.to_datetime(a.day) + pd.to_timedelta(g.k, unit='s')
pre = b[b.bucket < a.t0]
ts = lambda s: pd.to_datetime(a.day) + pd.to_timedelta(s, unit='s')

fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.75, 0.25], vertical_spacing=0.03)
fig.add_trace(go.Candlestick(x=g.t, open=g.o, high=g.h, low=g.l, close=g.c, name=f'{a.bar}s vwap bars', increasing_line_color='#2e7d32',
                             decreasing_line_color='#c62828'), row=1, col=1)
fig.add_trace(go.Bar(x=g.t, y=g.v, name='volume', marker_color='#607d8b'), row=2, col=1)
lines = [('prev-day high', p.vwap.max(), '#9e9e9e', 'dot'), ('prev-day low', p.vwap.min(), '#9e9e9e', 'dot')]
if len(pre): lines += [('pre-release high', pre.vwap.max(), '#ef6c00', 'dash'), ('pre-release low', pre.vwap.min(), '#ef6c00', 'dash')]
for nm, y, col, dash in lines:
    fig.add_hline(y=y, line_color=col, line_dash=dash, annotation_text=f'{nm} {y:.2f}', annotation_position='right', row=1, col=1)
fig.add_vline(x=ts(a.t0), line_color='#1565c0', line_width=1)
fig.add_annotation(x=ts(a.t0), y=1.02, yref='paper', text=f'release {hms(a.t0)}', showarrow=False, font=dict(color='#1565c0'))
for spec, nm, sym, col in ((a.entry, 'entry', 'triangle-down', '#c62828'), (a.exit, 'exit', 'triangle-up', '#2e7d32')):
    if spec:
        t, px = map(float, spec.split(':'))
        fig.add_trace(go.Scatter(x=[ts(t)], y=[px], mode='markers+text', marker=dict(symbol=sym, size=14, color=col), text=[f'{nm} {px:.2f}'],
                                 textposition='top center', name=nm), row=1, col=1)
fig.update_layout(title=f'{a.ticker} {a.day} — {a.title}', xaxis_rangeslider_visible=False, height=800, template='plotly_white', showlegend=False)
os.makedirs('data/news/charts', exist_ok=True)
out = f'data/news/charts/{a.ticker}_{a.day}.html'
post = open('scripts/visualization/chart_controls.js').read()
fig.write_html(out, config={'scrollZoom': True}, post_script=post)
print(out, f'| prev day {prev}: high {p.vwap.max():.2f} low {p.vwap.min():.2f} | before the release: high {pre.vwap.max():.2f} low {pre.vwap.min():.2f} | day high {b.vwap.max():.2f}')
