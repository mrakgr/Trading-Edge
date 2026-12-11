#!/usr/bin/env python3
r"""Long-horizon DRIFT after an event, with a matched no-event control (the §33 machinery, shared).
add_drift(E, ...): E has ticker + acc (a tz-aware ET timestamp of the event). ENTRY = the first close after acc (same day if
before 16:00 ET); r{h} = the split-adjusted return to the close h trading days later (data/splits.csv share multipliers);
c{h} = the median r{h} of up to 30 no-event names on the entry day in the same price band × prior-ADV band (excluding names
with an event of their own within ±85 trading days); x{h} = r{h} − c{h}. Daily closes: the pilot + pr_study daily stats.
"""
import duckdb, numpy as np, pandas as pd
import pr_tape_report as R

H = (1, 5, 20, 60, 120)


def _closes():
    q = """select ticker, regexp_extract(filename, '(\\d{4}-\\d{2}-\\d{2})', 1) as day, close_px from read_parquet('%s/stats/*.parquet', filename = true)"""
    s = pd.concat([duckdb.sql(q % 'data/news/pilot').df().assign(src=1), duckdb.sql(q % 'data/news/pr_study').df().assign(src=0)])
    return s.sort_values('src').drop_duplicates(['ticker', 'day']).drop(columns='src').query('close_px > 0')


def add_drift(E, exclude_events=None, n_ctrl=30, seed=3):
    C = _closes(); days = sorted(C.day.unique()); pos = {d: i for i, d in enumerate(days)}
    P = C.pivot(index='day', columns='ticker', values='close_px')
    sp = pd.read_csv('data/splits.csv', usecols=['ticker', 'execution_date', 'split_ratio']).query('split_ratio > 0')
    spl = {t: g.sort_values('execution_date')[['execution_date', 'split_ratio']].values for t, g in sp.groupby('ticker')}

    def ret(t, i0, h):
        if i0 + h >= len(days) or t not in P.columns: return np.nan
        p0, p1 = P.at[days[i0], t], P.at[days[i0 + h], t]
        if not (p0 > 0 and p1 > 0): return np.nan
        m = 1.0
        for d, r in spl.get(t, []):
            if days[i0] < d <= days[i0 + h]: m *= r
        return p1 * m / p0 - 1

    def entry(acc):
        d = acc.strftime('%Y-%m-%d')
        if acc.hour < 16 and d in pos: return pos[d]
        j = np.searchsorted(days, d, side='right')
        return j if j < len(days) else np.nan
    E = E.copy()
    E['i0'] = [entry(a) for a in E.acc]
    E = E[E.i0.notna()].copy(); E['i0'] = E.i0.astype(int); E['entry_day'] = [days[i] for i in E.i0]
    E['p0'] = [P.at[days[r.i0], r.ticker] if r.ticker in P.columns else np.nan for r in E.itertuples()]
    E = E[E.p0 > 0].copy()
    liq = R.liquidity(); liq = liq[liq.day.isin(set(E.entry_day))].merge(C, on=['ticker', 'day'])
    band = lambda px, adv: (np.digitize(np.log10(px), np.log10([0.5, 1, 2, 5, 10])), np.digitize(adv, [1e6, 5e6, 20e6]))
    liq['pb'], liq['ab'] = band(liq.close_px.values, liq.adv20_prior.fillna(0).values)
    ev = {}
    X = E if exclude_events is None else pd.concat([E[['ticker', 'acc']], exclude_events[['ticker', 'acc']]])
    for t, a in zip(X.ticker, X.acc):
        i = entry(a)
        if i == i: ev.setdefault(t, []).append(int(i))
    for h in H: E[f'r{h}'] = [ret(r.ticker, r.i0, h) for r in E.itertuples()]
    a = E.merge(liq[['ticker', 'day', 'adv20_prior']].rename(columns={'day': 'entry_day', 'adv20_prior': 'adv_entry'}), on=['ticker', 'entry_day'], how='left')
    E['adv_entry'] = a.adv_entry.values
    E['pb'], E['ab'] = band(E.p0.values, E.adv_entry.fillna(0).values)
    G = {k: g for k, g in liq.groupby(['day', 'pb', 'ab'])}
    rng = np.random.default_rng(seed)
    out = {h: [] for h in H}
    for r in E.itertuples():
        g = G.get((r.entry_day, r.pb, r.ab))
        if g is not None:
            g = g[(g.ticker != r.ticker) & ~g.ticker.map(lambda t: any(abs(i - r.i0) <= 85 for i in ev.get(t, [])))]
        if g is None or not len(g):
            for h in H: out[h].append(np.nan)
            continue
        s = g.sample(min(n_ctrl, len(g)), random_state=int(rng.integers(1e9)))
        for h in H: out[h].append(np.nanmedian([ret(t, r.i0, h) for t in s.ticker]))
    for h in H: E[f'c{h}'] = out[h]; E[f'x{h}'] = E[f'r{h}'] - E[f'c{h}']
    return E


def summ(g):
    o = dict(events=len(g))
    for h in H:
        r, x = g[f'r{h}'].dropna(), g[f'x{h}'].dropna()
        o[f'r{h}'] = r.median() * 100; o[f'x{h}'] = x.median() * 100; o[f'dn{h}'] = (r < 0).mean() * 100
    return pd.Series(o)
