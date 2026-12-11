#!/usr/bin/env python3
r"""§33 — DEATH-SPIRAL CONVERTIBLES, step 2: the DRIFT after the filing. Events from edgar_convertible_llm.py's labels: a NEW
issuance or tranche of a convertible by a listed small cap (prior-20-day ADV < \$20M), first per issuer per 90 days:
  floating   conversion_price_type variable_discount_to_market or fixed_or_lower_market_based (the death-spiral kind)
  fixed      conversion_price_type fixed (the comparison group)
ENTRY = the first close after the acceptance (same day if accepted before 16:00 ET); returns to the close h = 1, 5, 20, 60,
120 trading days later, SPLIT-ADJUSTED (data/splits.csv share multipliers between entry and h — reverse splits are common
here). CONTROL: for every event 30 no-event names on the entry day in the same price band × prior-ADV band (no convertible
event of their own within ±120 days), their median return over the same h; excess = event − control median. Daily closes:
the pilot + pr_study daily stats (2024-01 → 2026-11). SHORT P&L view: −return.
    cd research && python3 scripts/news/edgar_convertible_drift.py > data/news/edgar_llm/convertible_drift.md
"""
import glob, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import duckdb, numpy as np, pandas as pd
import pr_tape_report as R

H = (1, 5, 20, 60, 120)


def closes():
    q = """select ticker, regexp_extract(filename, '(\\d{4}-\\d{2}-\\d{2})', 1) as day, close_px from read_parquet('%s/stats/*.parquet', filename = true)"""
    s = pd.concat([duckdb.sql(q % 'data/news/pilot').df().assign(src=1), duckdb.sql(q % 'data/news/pr_study').df().assign(src=0)])
    s = s.sort_values('src').drop_duplicates(['ticker', 'day']).drop(columns='src')
    s = s[s.close_px > 0]
    return s


def main():
    L = pd.read_parquet('data/news/edgar_llm/convertible_haiku55/labels.parquet')
    I = pd.read_parquet('data/news/edgar_llm/convertible_input.parquet', columns=['id', 'ticker', 'day', 'form', 'acceptance_utc', 'adv20_prior'])
    D = I.merge(L, on='id')
    D = D[D.convertible_issued.isin(['new_issuance_or_agreement', 'additional_tranche'])].copy()
    D['kind'] = np.select([D.conversion_price_type.isin(['variable_discount_to_market', 'fixed_or_lower_market_based']),
                           D.conversion_price_type == 'fixed'], ['floating', 'fixed'], 'other')
    D = D[D.kind != 'other']
    D['acc'] = pd.to_datetime(D.acceptance_utc, utc=True).dt.tz_convert('America/New_York')
    D = D.sort_values(['ticker', 'acc'])
    keep, last = [], {}
    for r in D.itertuples():
        t0 = last.get((r.ticker, r.kind)); keep.append(t0 is None or (r.acc - t0).days >= 90)
        if keep[-1]: last[(r.ticker, r.kind)] = r.acc
    E = D[keep].reset_index(drop=True)

    C = closes()
    days = sorted(C.day.unique()); pos = {d: i for i, d in enumerate(days)}
    P = C.pivot(index='day', columns='ticker', values='close_px')
    sp = pd.read_csv('data/splits.csv', usecols=['ticker', 'execution_date', 'split_ratio'])
    sp = sp[sp.split_ratio > 0]
    spl = {t: g.sort_values('execution_date')[['execution_date', 'split_ratio']].values for t, g in sp.groupby('ticker')}

    def ret(t, i0, h):
        if i0 + h >= len(days) or t not in P.columns: return np.nan
        p0, p1 = P.at[days[i0], t], P.at[days[i0 + h], t]
        if not (p0 > 0 and p1 > 0): return np.nan
        m = 1.0
        for d, r in spl.get(t, []):
            if days[i0] < d <= days[i0 + h]: m *= r
        return p1 * m / p0 - 1

    E['i0'] = [pos.get(r.acc.strftime('%Y-%m-%d') if r.acc.hour < 16 else None, np.nan) if r.acc.hour < 16 else
               next((pos[d] for d in days[pos.get(r.acc.strftime('%Y-%m-%d'), -1) + 1:][:1]), np.nan) if r.acc.strftime('%Y-%m-%d') in pos else
               next((i for i, d in enumerate(days) if d > r.acc.strftime('%Y-%m-%d')), np.nan) for r in E.itertuples()]
    E = E[E.i0.notna()].copy(); E['i0'] = E.i0.astype(int)
    E['entry_day'] = [days[i] for i in E.i0]
    E['p0'] = [P.at[days[r.i0], r.ticker] if r.ticker in P.columns else np.nan for r in E.itertuples()]
    E = E[E.p0 > 0]
    liq = R.liquidity(); liq = liq[liq.day.isin(set(E.entry_day))]
    liq = liq.merge(C, on=['ticker', 'day'])
    band = lambda px, adv: (np.digitize(np.log10(px), np.log10([0.5, 1, 2, 5, 10])), np.digitize(adv, [1e6, 5e6, 20e6]))
    liq['pb'], liq['ab'] = band(liq.close_px.values, liq.adv20_prior.fillna(0).values)
    evt = {}
    for r in E.itertuples(): evt.setdefault(r.ticker, []).append(r.i0)
    rng = np.random.default_rng(3)
    for h in H:
        E[f'r{h}'] = [ret(r.ticker, r.i0, h) for r in E.itertuples()]
    E['adv_entry'] = E.merge(liq[['ticker', 'day', 'adv20_prior']].rename(columns={'day': 'entry_day', 'adv20_prior': 'a'}), on=['ticker', 'entry_day'], how='left').a.values
    E['pb'], E['ab'] = band(E.p0.values, E.adv_entry.fillna(0).values)
    G = {k: g for k, g in liq.groupby(['day', 'pb', 'ab'])}
    for h in H: E[f'c{h}'] = np.nan
    for j, r in enumerate(E.itertuples()):
        g = G.get((r.entry_day, r.pb, r.ab))
        if g is None: continue
        g = g[(g.ticker != r.ticker) & ~g.ticker.map(lambda t: any(abs(i - r.i0) <= 85 for i in evt.get(t, [])))]
        if not len(g): continue
        s = g.sample(min(30, len(g)), random_state=int(rng.integers(1e9)))
        for h in H:
            E.iloc[j, E.columns.get_loc(f'c{h}')] = np.nanmedian([ret(t, r.i0, h) for t in s.ticker])
    for h in H: E[f'x{h}'] = E[f'r{h}'] - E[f'c{h}']
    E.to_parquet('data/news/edgar_llm/convertible_events.parquet', index=False)

    def summ(g):
        o = dict(events=len(g))
        for h in H:
            r, x = g[f'r{h}'].dropna(), g[f'x{h}'].dropna()
            o[f'r{h}_med'] = r.median() * 100; o[f'x{h}_med'] = x.median() * 100; o[f'down{h}'] = (r < 0).mean() * 100
        return pd.Series(o)
    print('# §33 — convertibles of small caps: the drift after the filing (split-adjusted closes; x = minus the matched no-event median)\n')
    print(summ(E).to_frame('all').T.round(1).to_markdown(), '\n')
    print('## floating vs fixed\n'); print(E.groupby('kind').apply(summ, include_groups=False).round(1).to_markdown(), '\n')
    F = E[E.kind == 'floating'].copy()
    F['disc'] = pd.cut(F.conversion_discount_pct, [-99, 9.99, 19.99, 99], labels=['< 10 %', '10-20 %', '≥ 20 %']).astype(str)
    F['px'] = pd.cut(F.p0, [0, 1, 5, 1e9], labels=['< $1', '$1-5', '≥ $5']).astype(str)
    F['year'] = F.entry_day.str[:4]
    for by in ('disc', 'px', 'year', 'conversion_start', 'form'):
        print(f'## floating, by {by}\n'); print(F.groupby(by).apply(summ, include_groups=False).round(1).to_markdown(), '\n')


if __name__ == '__main__':
    main()
