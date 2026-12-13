#!/usr/bin/env python3
r"""§30 — the SECOND WAVE after a news spike (user 2026-12-11, QXL 12-03: the 07:48 news spike, a fade, then 07:56 out-traded
the spike's 07:49 minute and 08:00 out-traded 07:56; "look for similar such patterns where we aren't trading the immediate
news, but the unexpected reaction to it after the first 5m" — and whether the SPREAD tightens as the volume returns).
Events: the labelled wire (pr_study/llm_tape_events.parquet, 2025-11-24 → the tape's end), thin names (prior-20-day ADV <
\$20M), pre / RTH, one ticker. From the 1 s tape, minute k = [t0 + 60k, t0 + 60(k+1)) after the release (k = 0 the spike):
  SPIKE        the max 1 s VWAP over minutes 0-1 ≥ +10 % over p_0, and ≥ \$300k traded in minutes 0-1
  SECOND WAVE  the first minute k in 4..20 whose SHARE volume beats max(minute 0, minute 1) and closes up (last 1 s VWAP of
               the minute above the previous minute's)
  ENTRY        the \$5k VWAP from the end of minute k + 5 s; exits the \$5k VWAP from +30 / +60 min after the entry
  CONTROL      every spike event entered at the same minute (the wave's minute where it has one, else minute 8)
    cd research && python3 scripts/news/second_wave.py scan     # → data/news/second_wave/{events,minutes}.parquet
    python3 scripts/news/second_wave.py quotes | spread          # Massive REST quotes → spread.parquet
"""
import glob, os, sys
import duckdb, numpy as np, pandas as pd

TAPE, OUT = 'data/intraday_1s_slim', 'data/news/second_wave'
NMIN = 90


def vwap_from(b, t, usd=5000.0):
    x = b[b.bucket >= t]
    if not len(x): return np.nan, np.nan
    dv = (x.vwap * x.volume).cumsum().values
    i = np.searchsorted(dv, usd)
    if i >= len(x): return np.nan, np.nan
    y = x.iloc[:i + 1]
    return float((y.vwap * y.volume).sum() / y.volume.sum()), float(y.bucket.iloc[-1] - t)


def scan(inp='data/news/pr_study/llm_tape_events.parquet', out=None):
    """§30m-nw (2026-12-14): scan <events> <out dir> runs the same scan on another event set (the NewsWare years)."""
    global OUT
    OUT = out or OUT; os.makedirs(OUT, exist_ok=True)
    E = pd.read_parquet(inp)
    E = E[(E.adv20_prior < 20e6) & E.sess.isin(['pre', 'rth']) & (E.n_tickers == 1) & E.p_0.gt(0) & ~E.split_today.astype('boolean').fillna(False).astype(bool)]
    E = E.sort_values('t0').drop_duplicates(['ticker', 'day'])          # the first release of the day per name
    days = {os.path.basename(f)[:10] for f in glob.glob(f'{TAPE}/*.parquet')}
    E = E[E.day.isin(days)]
    con = duckdb.connect(); con.execute("set memory_limit='3GB'; set threads=8")
    evs, mins = [], []
    for n, (d, g) in enumerate(E.groupby('day')):
        w = g[['ticker', 't0']].copy(); w['lo'] = w.t0 - 60; w['hi'] = w.t0 + (NMIN + 62) * 60
        con.register('w', w)
        B = con.execute(f"select b.ticker, w.t0, b.bucket, b.vwap, b.volume from read_parquet('{TAPE}/{d}.parquet') b join w using (ticker) "
                        f"where b.bucket between w.lo and w.hi and b.volume > 0 order by 1, 2, 3").df()
        con.unregister('w')
        for r in g.itertuples():
            b = B[(B.ticker == r.ticker) & (B.t0 == r.t0)]
            b = b[b.bucket >= r.t0]
            if len(b) < 10: continue
            b = b.assign(k=(b.bucket - r.t0) // 60, dv=b.vwap * b.volume)
            m = b[b.k < NMIN].groupby('k').agg(sh=('volume', 'sum'), dv=('dv', 'sum'), hi=('vwap', 'max'), lo=('vwap', 'min'),
                                                op=('vwap', 'first'), cl=('vwap', 'last')).reindex(range(NMIN))
            m['sh'] = m.sh.fillna(0); m['dv'] = m.dv.fillna(0); m['cl'] = m.cl.ffill()
            spike_hi = m.hi.iloc[:2].max(); spike_dv = m.dv.iloc[:2].sum()
            if not (spike_hi >= 1.10 * r.p_0 and spike_dv >= 3e5): continue
            ref = m.sh.iloc[:2].max()
            wave = next((k for k in range(4, 21) if m.sh.iloc[k] > ref and m.cl.iloc[k] > m.cl.iloc[k - 1]), None)
            kk = wave if wave is not None else 8
            t_in = r.t0 + 60 * (kk + 1) + 5
            pin, win = vwap_from(b, t_in); p30, _ = vwap_from(b, t_in + 1800); p60, _ = vwap_from(b, t_in + 3600)
            fade_lo = m.lo.iloc[2:kk].min() if kk > 2 else np.nan
            evs.append(dict(id=r.id, ticker=r.ticker, day=d, t0=r.t0, sess=r.sess, event=r.event, title=r.title, p_0=r.p_0, adv20_prior=r.adv20_prior,
                            spike_hi=spike_hi, spike_dv=spike_dv, ref_sh=ref, wave=wave, k_in=kk, fade_lo=fade_lo, cl_prev=m.cl.iloc[kk - 1],
                            sh_k=m.sh.iloc[kk], cl_k=m.cl.iloc[kk], p_in=pin, w_in=win, p30=p30, p60=p60))
            mm = m.reset_index(); mm['id'] = r.id; mins.append(mm)
        if n % 25 == 0: print(f'{d}: {len(evs)} spike events so far', file=sys.stderr, flush=True)
    X = pd.DataFrame(evs); X.to_parquet(f'{OUT}/events.parquet', index=False)
    pd.concat(mins).to_parquet(f'{OUT}/minutes.parquet', index=False)
    print(f'{len(E)} thin pre/RTH releases scanned; {len(X)} spikes; {X.wave.notna().sum()} with a second wave', file=sys.stderr)



# ---- stage 2: QUOTES for the second-wave events (Massive REST, t0 − 60 s → t0 + 25 min), per-minute spread ----
def _fetch(r):
    import json, urllib.request, datetime, zoneinfo
    path = f'{OUT}/quotes/{r.id}.parquet'
    if os.path.exists(path): return 0
    NY = zoneinfo.ZoneInfo('America/New_York')
    key = json.load(open(os.path.expanduser('~/.config/massive/credentials')))['massive_api_key']
    y, mo, dd = map(int, r.day.split('-')); base = int(datetime.datetime(y, mo, dd, tzinfo=NY).timestamp() * 1e9)
    url = (f'https://api.massive.com/v3/quotes/{r.ticker}?timestamp.gte={base + int((r.t0 - 60) * 1e9)}'
           f'&timestamp.lt={base + int((r.t0 + 1500) * 1e9)}&limit=50000&sort=timestamp&order=asc')
    rows = []
    while url:
        for attempt in range(5):
            try:
                d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={'Authorization': f'Bearer {key}'}), timeout=120)); break
            except Exception:
                if attempt == 4: raise
        rows += [(q['sip_timestamp'], q.get('bid_price', 0), q.get('ask_price', 0), q.get('bid_size', 0), q.get('ask_size', 0)) for q in d.get('results', [])]
        url = d.get('next_url')
    Q = pd.DataFrame(rows, columns=['ns', 'bid', 'ask', 'bsz', 'asz'])
    Q['sec'] = (Q.ns - base) / 1e9
    Q.drop(columns='ns').to_parquet(path + '.tmp', index=False); os.replace(path + '.tmp', path)
    return len(Q)


def quotes():
    from concurrent.futures import ThreadPoolExecutor
    os.makedirs(f'{OUT}/quotes', exist_ok=True)
    X = pd.read_parquet(f'{OUT}/events.parquet')
    X = X[X.wave.notna() | (np.arange(len(X)) % 2 == 0)]        # every second wave + half the no-wave events (a control)
    with ThreadPoolExecutor(8) as ex:
        for i, n in enumerate(ex.map(_fetch, X.itertuples())):
            if i % 50 == 0: print(f'{i}/{len(X)} fetched', file=sys.stderr, flush=True)


def spread():
    """per event and minute k (0..24): the time-weighted NBBO spread in cents and bp of the mid (crossed / zero quotes dropped)."""
    out = []
    X = pd.read_parquet(f'{OUT}/events.parquet')
    for r in X.itertuples():
        p = f'{OUT}/quotes/{r.id}.parquet'
        if not os.path.exists(p): continue
        Q = pd.read_parquet(p)
        Q = Q[(Q.bid > 0) & (Q.ask > Q.bid)].copy()
        if len(Q) < 5: continue
        Q['dur'] = (Q.sec.shift(-1) - Q.sec).fillna(0).clip(0, 60)
        Q['k'] = ((Q.sec - r.t0) // 60).astype(int)
        Q = Q[(Q.k >= 0) & (Q.k < 25) & (Q.dur > 0)]
        Q['sc'] = (Q.ask - Q.bid) * 100; Q['sbp'] = (Q.ask - Q.bid) / ((Q.ask + Q.bid) / 2) * 1e4
        g = Q.groupby('k').apply(lambda z: pd.Series(dict(sp_c=np.average(z.sc, weights=z.dur), sp_bp=np.average(z.sbp, weights=z.dur),
                                                          nq=len(z))), include_groups=False).reset_index()
        g['id'] = r.id; out.append(g)
    S = pd.concat(out); S.to_parquet(f'{OUT}/spread.parquet', index=False)
    print(f'spreads for {S.id.nunique()} events', file=sys.stderr)


if __name__ == '__main__':
    globals()[sys.argv[1]](*sys.argv[2:])
