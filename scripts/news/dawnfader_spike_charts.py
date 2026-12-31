#!/usr/bin/env python3
r"""DawnFader's three tail spikes charted for the market-maker call (2026-12-31, user: "let's also have some charts of the spikes ready.
PLYX, ENSC and BIYA"). From the RAW trades (not the 1 s corpus): every print as it appeared live (the cancel records, correction 10,
left out), with the 1 s corpus's trade filter; the originals later cancelled (correction 8) marked in red. 1-minute candles on a log
scale, the $ volume a minute split into kept and later-cancelled prints, D's close and D's EWMA, and each DawnFader leg: the entry,
the stop, the capped cover's ceiling (stop × (1 + 20 % × 2^(t / 20 min))) and the cover.
Legs: PLYX from dawnfader_seq_book.parquet (with its stop); ENSC / BIYA (busted days, not in that book) from dawnfader_mae.parquet.
    cd research && python3 scripts/news/dawnfader_spike_charts.py > logs/dawnfader_spike_charts.log 2>&1
    → data/news/ah_spikers/charts_call/<T>_<day>.html (+ .png)"""
import os
import duckdb, numpy as np, pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

OUTD = 'data/news/ah_spikers/charts_call'; os.makedirs(OUTD, exist_ok=True)
POST = open('scripts/visualization/chart_controls.js').read()
DAYS = [('PLYX', '2026-02-17', 'a real move, no prints cancelled'), ('ENSC', '2026-05-11', 'busted prints at 05:47, before our entry'),
        ('BIYA', '2026-10-07', 'busted prints at 08:20–08:23, while leg 3 was open')]
EXCL = '[2,7,10,13,20,21,22,29,32,52,53]'
con = duckdb.connect(); con.execute("SET memory_limit='3GB'")
SEQ = pd.read_parquet('data/news/ah_spikers/dawnfader_seq_book.parquet'); SEQ['day1'] = SEQ.day1.astype(str)
MAE = pd.read_parquet('data/news/ah_spikers/dawnfader_mae.parquet'); MAE['day1'] = MAE.day1.astype(str)
hm = lambda s: f'{int(s // 3600):02d}:{int(s % 3600 // 60):02d}:{int(s % 60):02d}'

for t, d, note in DAYS:
    f = f'data/bulk/trades/{d}.parquet'
    if not os.path.exists(f): f = f'/mnt/d/trading-edge-bulk/trades/{d}.parquet'
    P = con.execute(f"""SELECT sip_timestamp, price, size, correction FROM '{f}' WHERE ticker = ? AND price > 0 AND size > 0 AND correction <> 10
        AND (list_has_any(conditions, [17,25,19,8]::UTINYINT[])
             OR ((participant_timestamp = 0 OR sip_timestamp - participant_timestamp <= 50000000)
                 AND NOT list_has_any(conditions, {EXCL}::UTINYINT[])))
        AND NOT list_has_any(conditions, [15,16]::UTINYINT[]) ORDER BY sip_timestamp""", [t]).df()
    et = pd.to_datetime(P.sip_timestamp, unit='ns', utc=True).dt.tz_convert('America/New_York')
    P['sec'] = (et - et.dt.normalize()).dt.total_seconds(); P = P[(P.sec >= 4 * 3600) & (P.sec < 16 * 3600)].copy()
    P['bust'] = P.correction == 8; P['dv'] = P.price * P['size']; P['m'] = (P.sec // 60).astype(int)
    G = P.groupby('m').agg(o=('price', 'first'), h=('price', 'max'), l=('price', 'min'), c=('price', 'last')).reset_index()
    V = P.groupby(['m', 'bust']).dv.sum().unstack(fill_value=0.0).reindex(columns=[False, True], fill_value=0.0).reset_index()
    ts = lambda s: pd.Timestamp(d) + pd.to_timedelta(np.atleast_1d(s), unit='s')   # always an index (plotly's PNG export can't take a bare Timestamp)
    G['ts'] = ts(G.m * 60); V['ts'] = ts(V.m * 60)
    B = P[P.bust]
    # the exchange's CANCEL messages (correction 10): not trades, but our 1 s corpus counts them as prints at the cancel time (ENSC's
    # research MAE of +2,656 % is these, 3.5 h after the busted prints)
    C = con.execute(f"SELECT sip_timestamp, price FROM '{f}' WHERE ticker = ? AND correction = 10", [t]).df()
    ec = pd.to_datetime(C.sip_timestamp, unit='ns', utc=True).dt.tz_convert('America/New_York')
    C['sec'] = (ec - ec.dt.normalize()).dt.total_seconds(); C = C[(C.sec >= 4 * 3600) & (C.sec < 16 * 3600)]
    # the legs
    S = SEQ[(SEQ.ticker == t) & (SEQ.day1 == d)]
    if len(S):
        legs = [dict(t_in=r.t_in, e=r.entry, stop=r.stop, t_stop=r.t_stop if r.t_stop > 0 else None,
                     t_out=r.t_out if r.t_out > 0 else r.t_end, y=r.y) for r in S.itertuples()]
        ewma, close = S.ewma.iloc[0], S.close.iloc[0]
    else:
        M = MAE[(MAE.ticker == t) & (MAE.day1 == d)]
        legs = [dict(t_in=r.t_in, e=r.e180, stop=None, t_stop=None, t_out=r.tx180 if r.tx180 > 0 else 54000, y=r.y180) for r in M.itertuples()]
        ewma, close = M.ewma.iloc[0], np.nan
    # the 1 s corpus is split-adjusted: put the legs on the raw scale (ratio of raw prints to the entry in the minute after it)
    k = np.nanmedian([P[(P.sec >= L['t_in']) & (P.sec < L['t_in'] + 60) & ~P.bust].price.median() / L['e'] for L in legs])
    k = 1.0 if not np.isfinite(k) or abs(k - 1) < 0.15 else k
    print(f'{t} {d}: {len(P):,} prints, {len(B):,} later cancelled (${B.dv.sum():,.0f}); raw/adjusted {k:.3f}; '
          f'day {P.price.min():.3f}–{P.price.max():.3f}; kept-only high {P[~P.bust].price.max():.3f}')

    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.75, 0.25], vertical_spacing=0.03)
    fig.add_trace(go.Candlestick(x=G.ts, open=G.o, high=G.h, low=G.l, close=G.c, name='1-min (all prints as printed)',
                                 increasing_line_color='#2ca02c', decreasing_line_color='#555555'), 1, 1)
    if len(B):
        Bm = B.groupby('m').price.agg(['min', 'max']).reset_index(); Bm['ts'] = ts(Bm.m * 60)
        fig.add_trace(go.Scatter(x=pd.concat([Bm.ts, Bm.ts]), y=pd.concat([Bm['max'], Bm['min']]), mode='markers',
                                 marker=dict(color='red', size=4), name='prints later cancelled (min / max a minute)'), 1, 1)
    xx = ts([4 * 3600, 16 * 3600])
    if len(C):
        fig.add_trace(go.Scatter(x=ts(C.sec.values), y=C.price, mode='markers', marker=dict(symbol='x', size=4, color='#999999'),
                                 name=f'cancel messages ({len(C):,}; not trades, but in our 1 s data as prints)'), 1, 1)
    if np.isfinite(close):
        fig.add_trace(go.Scatter(x=xx, y=[close, close], mode='lines', line=dict(color='gray', dash='dot'), name=f"D's close {close:.2f}"), 1, 1)
    e_raw = ewma * k
    fig.add_trace(go.Scatter(x=xx, y=[e_raw, e_raw], mode='lines', line=dict(color='purple', dash='dot'), name=f"D's EWMA {e_raw:.2f}"), 1, 1)
    for i, L in enumerate(legs, 1):
        e = L['e'] * k; x = e * (1 - L['y'] / 100)
        fig.add_trace(go.Scatter(x=ts(L['t_in']), y=[e], mode='markers', marker=dict(symbol='triangle-down', size=13, color='orange'), name=f'leg {i}: short {hm(L["t_in"])} @ {e:.2f}'), 1, 1)
        fig.add_trace(go.Scatter(x=ts(L['t_out']), y=[x], mode='markers', marker=dict(symbol='triangle-up', size=13, color='blue'),
                                 name=f'leg {i}: cover {hm(L["t_out"])} @ {x:.2f}, {L["y"]:+.1f} %'), 1, 1)
        if L['stop'] is not None:
            s = L['stop'] * k; te = L['t_stop'] or L['t_out']
            fig.add_trace(go.Scatter(x=ts([L['t_in'], te]), y=[s, s], mode='lines', line=dict(color='red', dash='dash'),
                                     name=f'leg {i}: stop {s:.2f}'), 1, 1)
            if L['t_stop']:
                tt = np.arange(L['t_stop'], min(L['t_stop'] + 3600, 16 * 3600), 10)
                fig.add_trace(go.Scatter(x=ts(tt), y=s * (1 + 0.2 * 2 ** ((tt - L['t_stop']) / 1200)), mode='lines',
                                         line=dict(color='red', width=1), name=f'leg {i}: the cover ceiling (+20 %, doubling every 20 min)'), 1, 1)
    fig.add_trace(go.Bar(x=V.ts, y=V[False], name='$ a minute (kept)', marker_color='#1f77b4'), 2, 1)
    fig.add_trace(go.Bar(x=V.ts, y=V[True], name='$ a minute (later cancelled)', marker_color='red'), 2, 1)
    fig.update_layout(barmode='stack', title=f'{t} {d} — {note}  (raw prints, 04:00–16:00 ET, log price)', height=850,
                      xaxis_rangeslider_visible=False, legend=dict(font=dict(size=10)), template='plotly_white')
    fig.update_yaxes(type='log', title='price', row=1, col=1); fig.update_yaxes(title='$ / min', row=2, col=1)
    out = f'{OUTD}/{t}_{d}'
    fig.write_html(out + '.html', post_script=POST)
    try: fig.write_image(out + '.png', width=1600, height=900, scale=1)
    except Exception as ex: print('  png failed:', str(ex)[:200])
    print('  →', out + '.html')
