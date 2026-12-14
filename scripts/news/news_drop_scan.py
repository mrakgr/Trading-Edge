#!/usr/bin/env python3
r"""§40 — NEWS DROPS: the mirror of the spike fade (user 2026-12-15: "It's time that we look into the drops. Maybe it will turn
out to be like with GapFader HV variants where high volume drops lead to further selling down the line"). Both directions are
measured: the LONG (the drop bounces, the mirror of the §30u fade) and the SHORT (the drop continues, the GapFader HV analogue).

Events: the labelled wire, both eras — Benzinga (pr_study/llm_tape_events, 2025-11-24 →) and NewsWare (pr_study_nw, 2023-09 →
2025-11) — thin names (prior-20-day ADV < \$20M), pre / RTH, one ticker, no split today, the first release of the day per name.
From the 1 s tape, minute k = [t0 + 60k, t0 + 60(k + 1)) after the release:
  DROP      the min 1 s VWAP over minutes 0-1 ≤ −10 % under p_0, ≥ \$300k traded in minutes 0-1, and NOT a spike (the max over
            minutes 0-1 < +10 %)
  WAVE      the first minute k in 4..20 whose SHARE volume beats max(minute 0, minute 1) and closes DOWN (the mirror of §30)
  FEATURES  at the signal T + 540 (all known then): gap_since (missing seconds in (T, T + 540]), dv_since, z_since (VW z of
            ln last vs ln 1 s vwap since T), bounce (last / the drop low − 1), above_pre (last / p_0 − 1), slope300 (bp / min)
  PRICES    the \$5k VWAP from T + 545 (entry), then from entry + 30 / 60 min, from 15:59:00 (the close), the next day's open
            and the close 5 trading days later (daily_adjusted, split-causal: P n / n_D; ends 2026-10-30)
    cd research && python3 scripts/news/news_drop_scan.py scan > logs/news_drop_scan.log 2>&1   # → data/news/drops/events.parquet
§40d (user 2026-12-15: "What above that level for both systems?"): scan <kind> <tier> <out> — kind drop | spike (the §30
SPIKE: max ≥ +10 %, ≥ \$300k; its WAVE closes UP), tier thin | liquid (the \$20-100M and \$100M+ labelled tiers):
    python3 scripts/news/news_drop_scan.py scan spike liquid data/news/liquid_spikes
"""
import glob, os, sys
import duckdb, numpy as np, pandas as pd

TAPE, OUT = 'data/intraday_1s_slim', 'data/news/drops'
NMIN = 90


def vwap_from(b, t, usd=5000.0):
    x = b[b.bucket >= t]
    if not len(x): return np.nan
    dv = (x.vwap * x.volume).cumsum().values
    i = np.searchsorted(dv, usd)
    if i >= len(x): return np.nan
    y = x.iloc[:i + 1]
    return float((y.vwap * y.volume).sum() / y.volume.sum())


def load_events(tier='thin'):
    out = []
    sfx = [''] if tier == 'thin' else ['_20_100', '_100plus']
    for f, era in [(f'data/news/pr_study{e}/llm_tape_events{x}.parquet', n) for e, n in (('', 'Benzinga'), ('_nw', 'NewsWare')) for x in sfx]:
        E = pd.read_parquet(f, columns=['id', 'ticker', 'day', 't0', 'sess', 'event', 'title', 'p_0', 'adv20_prior', 'n_tickers', 'split_today'])
        E = E[((E.adv20_prior < 20e6) if tier == 'thin' else (E.adv20_prior >= 20e6)) & E.sess.isin(['pre', 'rth']) & (E.n_tickers == 1) & E.p_0.gt(0)
              & ~E.split_today.astype(str).isin(['True', 'true', '1'])]
        E = E.sort_values('t0').drop_duplicates(['ticker', 'day']).assign(era=era)
        out.append(E)
    E = pd.concat(out, ignore_index=True); E['id'] = E.id.astype(str)
    return E


def scan(kind='drop', tier='thin', out=None):
    global OUT
    OUT = out or OUT; os.makedirs(OUT, exist_ok=True)
    E = load_events(tier)
    days = sorted(os.path.basename(f)[:10] for f in glob.glob(f'{TAPE}/*.parquet'))
    nxt = dict(zip(days[:-1], days[1:]))
    E = E[E.day.isin(set(days))]
    con = duckdb.connect(); con.execute("set memory_limit='4GB'; set threads=8")
    dcon = duckdb.connect('data/trading.db', read_only=True)
    evs, mins = [], []
    for n, (d, g) in enumerate(E.groupby('day')):
        w = g[['ticker', 't0']].copy(); w['lo'] = w.t0 - 60; w['hi'] = w.t0 + 120
        con.register('w', w)
        B = con.execute(f"select b.ticker, w.t0, b.bucket, b.vwap, b.volume from read_parquet('{TAPE}/{d}.parquet') b join w using (ticker) "
                        f"where b.bucket between w.lo and w.hi and b.volume > 0").df()
        con.unregister('w')
        cand = []
        for r in g.itertuples():
            b = B[(B.ticker == r.ticker) & (B.t0 == r.t0) & (B.bucket >= r.t0)]
            if len(b) < 5: continue
            lo, hi, dv = b.vwap.min(), b.vwap.max(), float((b.vwap * b.volume).sum())
            if dv < 3e5: continue
            if (kind == 'drop' and lo <= 0.90 * r.p_0 and hi < 1.10 * r.p_0) or (kind == 'spike' and hi >= 1.10 * r.p_0): cand.append(r)
        if not cand:
            continue
        C = pd.DataFrame(cand)
        w = C[['ticker', 't0']].copy(); w['lo'] = w.t0 - 60; con.register('w', w)
        B = con.execute(f"select b.ticker, w.t0, b.bucket, b.vwap, b.volume from read_parquet('{TAPE}/{d}.parquet') b join w using (ticker) "
                        f"where b.bucket >= w.lo and b.bucket <= 57660 and b.volume > 0 order by 1, 2, 3").df()
        con.unregister('w')
        NO = {}
        if d in nxt:
            tk = C[['ticker']].drop_duplicates(); con.register('tk', tk)
            Nb = con.execute(f"select b.ticker, b.bucket, b.vwap, b.volume from read_parquet('{TAPE}/{nxt[d]}.parquet') b join tk using (ticker) "
                             f"where b.bucket between 34200 and 36000 and b.volume > 0 order by 1, 2").df()
            con.unregister('tk')
            NO = {t: vwap_from(x, 34200) for t, x in Nb.groupby('ticker')}
        tl = "', '".join(C.ticker.unique())
        DA = dcon.execute(f"""with x as (select ticker, date, close, n, row_number() over (partition by ticker order by date) rn
                                         from daily_adjusted where ticker in ('{tl}') and date >= DATE '{d}' and date <= DATE '{d}' + 15)
                              select ticker, rn, close, n from x where rn in (1, 2, 6)""").df()
        DA = {(t, int(k)): (c, nn) for t, k, c, nn in DA.itertuples(index=False)}
        for r in C.itertuples():
            b = B[(B.ticker == r.ticker) & (B.t0 == r.t0)]
            b = b[b.bucket >= r.t0]
            b = b.assign(k=(b.bucket - r.t0) // 60, dv=b.vwap * b.volume)
            m = b[b.k < NMIN].groupby('k').agg(sh=('volume', 'sum'), dv=('dv', 'sum'), hi=('vwap', 'max'), lo=('vwap', 'min'),
                                                cl=('vwap', 'last')).reindex(range(NMIN))
            m['sh'] = m.sh.fillna(0); m['dv'] = m.dv.fillna(0); m['cl'] = m.cl.ffill()
            ref = m.sh.iloc[:2].max(); drop_lo = m.lo.iloc[:2].min(); drop_dv = m.dv.iloc[:2].sum()
            sgn = -1 if kind == 'drop' else 1
            wave = next((k for k in range(4, 21) if m.sh.iloc[k] > ref and sgn * (m.cl.iloc[k] - m.cl.iloc[k - 1]) > 0), None)
            spike_hi = m.hi.iloc[:2].max()
            s = b[(b.bucket > r.t0) & (b.bucket <= r.t0 + 540)]
            o = dict(id=r.id, era=r.era, ticker=r.ticker, day=d, t0=r.t0, sess=r.sess, event=r.event, title=r.title, p_0=r.p_0,
                     adv20_prior=r.adv20_prior, drop_lo=drop_lo, spike_hi=spike_hi, drop_dv=drop_dv, ref_sh=ref, wave=wave)
            if len(s) >= 5:
                v = s.vwap.values.astype(float); q = s.volume.values.astype(float); lv = np.log(v); t = (s.bucket - r.t0).values
                mu = np.average(lv, weights=q); sd = np.sqrt(np.average((lv - mu) ** 2, weights=q))
                o.update(gap_since=540 - len(s), dv_since=float((v * q).sum()), last_px=v[-1], z_since=(lv[-1] - mu) / sd if sd > 0 else np.nan,
                         bounce=v[-1] / drop_lo - 1, retrace=v[-1] / spike_hi - 1, above_pre=v[-1] / r.p_0 - 1)
                k5 = t > 240
                o['slope300'] = float(np.polyfit(t[k5], lv[k5], 1)[0] * 6e5) if k5.sum() >= 5 else np.nan
            t_in = r.t0 + 545
            o['p_in'] = vwap_from(b, t_in); o['p30'] = vwap_from(b, t_in + 1800); o['p60'] = vwap_from(b, t_in + 3600)
            o['p_cl'] = vwap_from(b, 57540) if t_in < 57540 else np.nan
            o['p_no'] = NO.get(r.ticker, np.nan)
            a, z = DA.get((r.ticker, 1)), DA.get((r.ticker, 6))
            o['r5d'] = (z[0] * z[1] / a[1]) / o['p_in'] - 1 if a and z and o['p_in'] == o['p_in'] and a[1] else np.nan
            nx = DA.get((r.ticker, 2))
            o['n_ratio_next'] = nx[1] / a[1] if a and nx and a[1] else np.nan      # ≠ 1 → a split before the next open (p_no unusable)
            evs.append(o)
            mm = m.reset_index(); mm['id'] = r.id; mins.append(mm)
        if n % 25 == 0: print(f'{d}: {len(evs)} {kind} events so far', file=sys.stderr, flush=True)
    X = pd.DataFrame(evs); X.to_parquet(f'{OUT}/events.parquet', index=False)
    pd.concat(mins).to_parquet(f'{OUT}/minutes.parquet', index=False)
    print(f'{len(E)} {tier} pre/RTH releases scanned; {len(X)} {kind}s; {X.wave.notna().sum()} with a second wave', file=sys.stderr)


if __name__ == '__main__':
    globals()[sys.argv[1]](*sys.argv[2:])
