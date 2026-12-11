#!/usr/bin/env python3
r"""§28i — the OTHER filing setups of §28's list (user 2026-12-11: "It seems the SEC fillings don't give much of an edge so far.
What about the other ideas in this post?"), on the v3 labels 2024-01 → 2026-11 (178,844 8-K / 6-K / 424B filings):

  family            side   from the labels (the filing's PRIMARY event_type)
  reverse_split     short  reverse_split with reverse_split_stage = ratio_set_or_effective
  rs_proposed       short  reverse_split, stage proposed_or_meeting_called / approved_range_only
  buyout_cash       long   the_company_is_being_acquired, acquisition_consideration cash, acquisition_price_per_share_usd > 0
  buyout_stock      long   … consideration stock / cash_and_stock
  bid_deficiency    short  listing_compliance_or_delisting_notice, listing_notice_kind bid_price_deficiency
  equity_deficiency short  … equity_or_market_value_deficiency
  late_report       short  … late_periodic_report
  delisting         short  … delisting_determination_or_suspension
  regained          long   … regained_compliance
  bankruptcy        short  bankruptcy_or_insolvency
  default           short  debt_default_or_acceleration
  restatement       short  restatement_or_non_reliance_on_financials
One EVENT per (issuer, family) per 20 days: its first filing. The signal = EDGAR receipt (acceptance + 30 s, §28c). Measured
with pr_tape_study.py's event features (the 1 s tape): the FAST trade = the side's return from the \$5k VWAP from +5 s to the
\$5k VWAP from +30 min (tradeable: the +5 s fill completes within 60 s); the SLOW drift = the side's return from p_0 (the last
print before the signal) to the next regular open / that day's close / the close 5 trading days on (daily stats: the pilot's
from 2024-01, pr_study's from 2025-11-24). pre1h = p_0 / p_{−3600} − 1 (how far it moved BEFORE the filing — a buyout the wire
carried first has already jumped). CONTROL for the 5-day drift: §28g's no-event cells (run-up bin × price band; a short beats
its cell when its 5-day short return beats the cell's median, a long when the long return beats the cell's long median).
No fills on the slow legs, no borrow.

    cd research && python3 scripts/news/edgar_events.py > data/news/edgar_llm/events_2024_26.md 2> logs/news_edgar_events.log
"""
import glob, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import duckdb, numpy as np, pandas as pd
import pr_tape_report as R
from pr_tape_study import place, event_features, TAPE, TAIL, PRE0, RTH1

LABELS = ['data/news/edgar_llm/haiku55_2024_25v3', 'data/news/edgar_llm/haiku55_2026v3']
INPUTS = ['data/news/edgar_llm/input_2024_25v2.parquet', 'data/news/edgar_llm/input_2026v2.parquet']
OUT = 'data/news/edgar_llm/events_2024_26'
LAG_S = 30
FAM = {  # family: (side, mask builder)
    'reverse_split': (-1, lambda r: (r.event_type == 'reverse_split') & (r.reverse_split_stage == 'ratio_set_or_effective')),
    'rs_proposed': (-1, lambda r: (r.event_type == 'reverse_split') & r.reverse_split_stage.isin(['proposed_or_meeting_called', 'approved_range_only'])),
    'buyout_cash': (1, lambda r: (r.event_type == 'the_company_is_being_acquired') & (r.acquisition_consideration == 'cash') & (r.acquisition_price_per_share_usd > 0)),
    'buyout_stock': (1, lambda r: (r.event_type == 'the_company_is_being_acquired') & r.acquisition_consideration.isin(['stock', 'cash_and_stock'])),
    'bid_deficiency': (-1, lambda r: (r.event_type == 'listing_compliance_or_delisting_notice') & (r.listing_notice_kind == 'bid_price_deficiency')),
    'equity_deficiency': (-1, lambda r: (r.event_type == 'listing_compliance_or_delisting_notice') & (r.listing_notice_kind == 'equity_or_market_value_deficiency')),
    'late_report': (-1, lambda r: (r.event_type == 'listing_compliance_or_delisting_notice') & (r.listing_notice_kind == 'late_periodic_report')),
    'delisting': (-1, lambda r: (r.event_type == 'listing_compliance_or_delisting_notice') & (r.listing_notice_kind == 'delisting_determination_or_suspension')),
    'regained': (1, lambda r: (r.event_type == 'listing_compliance_or_delisting_notice') & (r.listing_notice_kind == 'regained_compliance')),
    'bankruptcy': (-1, lambda r: r.event_type == 'bankruptcy_or_insolvency'),
    'default': (-1, lambda r: r.event_type == 'debt_default_or_acceleration'),
    'restatement': (-1, lambda r: r.event_type == 'restatement_or_non_reliance_on_financials'),
}


def common_ticker(uni):
    u = uni[uni.type.isin(['CS', 'ADRC'])].copy()
    u['rank'] = (u.type != 'CS').astype(int) * 10 + u.ticker.str.len()
    return u.sort_values(['cik', 'rank']).drop_duplicates('cik').set_index('cik').ticker


def events():
    r = pd.concat(pd.read_parquet(f) for d in LABELS for f in sorted(glob.glob(f'{d}/part_*.parquet')))
    i = pd.concat(pd.read_parquet(f, columns=['id', 'cik', 'form', 'acceptance_utc']) for f in INPUTS)
    r = r.merge(i, on='id')
    r['acceptance_utc'] = pd.to_datetime(r.acceptance_utc, utc=True)
    out = []
    for fam, (side, mk) in FAM.items():
        x = r[mk(r).fillna(False)].sort_values(['cik', 'acceptance_utc'])
        last = {}
        for row in x.itertuples():
            t0 = last.get(row.cik)
            if t0 is not None and (row.acceptance_utc - t0).days < 20: continue
            last[row.cik] = row.acceptance_utc
            out.append(dict(id=f'{fam}:{row.id}', fam=fam, side=side, cik=row.cik, form=row.form, first_utc=row.acceptance_utc,
                            deal_px=row.acquisition_price_per_share_usd, ratio=row.reverse_split_ratio, summary=row.summary))
    E = pd.DataFrame(out)
    tk = common_ticker(pd.read_parquet('data/news/edgar/universe.parquet'))
    E['ticker'] = E.cik.map(tk)
    return E[E.ticker.notna()].reset_index(drop=True)


def tape(E):
    os.makedirs(f'{OUT}/events', exist_ok=True)
    days = sorted(os.path.basename(f)[:10] for f in glob.glob(f'{TAPE}/*.parquet'))
    prev = {d: days[i - 1] for i, d in enumerate(days) if i > 0}
    ev = E[['id', 'ticker']].copy(); ev['t_utc'] = E.first_utc + pd.Timedelta(seconds=LAG_S)
    ev = place(ev, days)
    splits = pd.read_csv('data/splits.csv', usecols=['ticker', 'execution_date'])
    split_set = set(zip(splits.ticker, splits.execution_date))
    con = duckdb.connect(); con.execute("set memory_limit='3GB'; set threads=4")
    for n, d in enumerate(sorted(set(ev.day) & set(prev))):
        fe = f'{OUT}/events/{d}.parquet'
        if os.path.exists(fe): continue
        fD, fP = f'{TAPE}/{d}.parquet', f'{TAPE}/{prev[d]}.parquet'
        ev_d = ev[ev.day == d].reset_index(drop=True)
        w = ev_d.groupby('ticker').t0.agg(['min', 'max']).reset_index()
        w['lo'] = w['min'] - 3600; w['hi'] = w['max'] + 3600 + TAIL
        con.register('w', w[['ticker', 'lo', 'hi']])
        bars = con.execute(f"""
            select b.ticker, b.bucket - {RTH1} as bucket, b.vwap, b.volume from read_parquet('{fP}') b join w using (ticker)
              where w.lo < {PRE0} and b.bucket >= {RTH1}
            union all
            select b.ticker, b.bucket, b.vwap, b.volume from read_parquet('{fD}') b join w using (ticker)
              where b.bucket between w.lo and w.hi
            union all
            select b.ticker, max(b.bucket), arg_max(b.vwap, b.bucket), 0 from read_parquet('{fD}') b join w using (ticker)
              where b.bucket < w.lo group by 1
            union all
            select b.ticker, greatest(max(b.bucket) - {RTH1}, -1), arg_max(b.vwap, b.bucket), 0
              from read_parquet('{fP}') b join w using (ticker) group by 1
            order by 1, 2""").df()
        con.unregister('w')
        res = pd.concat([ev_d, event_features(ev_d, bars)], axis=1)
        if 'n_bars' not in res: res['n_bars'] = 0
        res['split_today'] = [(t, d) in split_set for t in res.ticker]
        res.to_parquet(fe + '.tmp', index=False); os.replace(fe + '.tmp', fe)
        if n % 100 == 0: print(f'{d}: {len(res)} events', file=sys.stderr, flush=True)
    X = pd.concat(pd.read_parquet(f) for f in glob.glob(f'{OUT}/events/*.parquet'))
    return X.drop(columns=['ticker'])


def stats_index():
    st = {os.path.basename(f)[:10]: f for f in glob.glob('data/news/pilot/stats/*.parquet')}
    st.update({os.path.basename(f)[:10]: f for f in glob.glob('data/news/pr_study/stats/*.parquet')})
    return st


def drift(D, st):
    days = sorted(st); pos = {d: i for i, d in enumerate(days)}; cache = {}
    def px(d, t, col):
        if d is None or d not in st: return np.nan
        if d not in cache: cache[d] = pd.read_parquet(st[d], columns=['ticker', 'open_px', 'close_px']).set_index('ticker')
        x = cache[d]; return float(x.at[t, col]) if t in x.index else np.nan
    def lowest(t, ds):
        v = []
        for d in ds:
            if d not in cache: cache[d] = pd.read_parquet(st[d], columns=['ticker', 'open_px', 'close_px']).set_index('ticker')
            x = cache[d]
            if t in x.index: v += [x.at[t, 'open_px'], x.at[t, 'close_px']]
        v = [float(a) for a in v if a == a and a > 0]; return min(v) if v else np.nan
    sp = pd.read_csv('data/splits.csv', usecols=['ticker', 'execution_date'])
    spl = sp.groupby('ticker').execution_date.apply(sorted).to_dict()
    o, c, c5, lo5, s1, s5 = [], [], [], [], [], []
    for r in D.itertuples():
        if not isinstance(r.day, str) or r.day not in pos:
            o.append(np.nan); c.append(np.nan); c5.append(np.nan); lo5.append(np.nan); s1.append(False); s5.append(False); continue
        i = pos[r.day]; j = i if r.t0 < 34200 else i + 1
        dj = days[j] if j < len(days) else None; d5 = days[i + 5] if i + 5 < len(days) else None
        xs = spl.get(r.ticker, [])
        s1.append(any(r.day < x <= (dj or r.day) for x in xs)); s5.append(any(r.day < x <= (d5 or '9999') for x in xs))
        o.append(px(dj, r.ticker, 'open_px')); c.append(px(dj, r.ticker, 'close_px')); c5.append(px(d5, r.ticker, 'close_px'))
        lo5.append(lowest(r.ticker, days[max(0, i - 5):i]))
    D['m_open'] = np.array(o) / D.p_0 - 1; D['m_close'] = np.array(c) / D.p_0 - 1; D['m_close5'] = np.array(c5) / D.p_0 - 1
    D['runup5'] = D.p_0 / np.array(lo5)
    # ⚠ a split between the signal and the horizon makes the raw prices incomparable (a reverse split's own filing: −360 %)
    s1, s5 = np.array(s1), np.array(s5)
    D.loc[s1, ['m_open', 'm_close']] = np.nan; D.loc[s5, 'm_close5'] = np.nan
    D['split_in_open'], D['split_in_5d'] = s1, s5
    return D


def pf(x):
    x = np.asarray(x, float); x = x[~np.isnan(x)]; l = -x[x < 0].sum(); return np.inf if l == 0 else x[x > 0].sum() / l


def main():
    E = events()
    print(f'events: {E.fam.value_counts().to_dict()}', file=sys.stderr, flush=True)
    X = tape(E)
    D = E.merge(X, on='id', how='left')
    D = D[D.p_0.notna() & ~D.split_today.fillna(False).astype(bool)].reset_index(drop=True)
    D = D.merge(R.liquidity(), on=['ticker', 'day'], how='left')
    D = drift(D, stats_index())
    s = D.side
    D['fast'] = (s * (D.f_1800 / D.f_5 - 1)).where((D.w_5 <= 60) & D.f_5.gt(0) & D.f_1800.gt(0))
    D['s_close'] = s * D.m_close; D['s_close5'] = s * D.m_close5; D['s_open'] = s * D.m_open
    D['pre1h'] = (D.p_0 / D.p_m3600 - 1).where((D.t0 >= 34200 + 3600) & (D.t0 < RTH1))    # only an RTH signal has an RTH hour before it
    D['sess'] = np.select([D.overnight.fillna(False).astype(bool), D.t0 < 34200, D.t0 < RTH1], ['overnight', 'pre', 'rth'], 'post')
    D['prem'] = D.deal_px / D.p_0 - 1
    D['year'] = D.day.str[:4]
    C = pd.read_parquet('data/news/edgar_llm/runup_baseline_cells.parquet'); C['ru2'] = C.ru2.astype(str); C['px'] = C.px.astype(str)
    D['ru2'] = pd.cut(D.runup5, [0, 1.1, 1.25, 1.5, 2, 3, 1e9], labels=['< 1.1x', '1.1-1.25x', '1.25-1.5x', '1.5-2x', '2-3x', '≥ 3x']).astype(str)
    D['px'] = pd.cut(D.p_0, [0, 1, 5, 20, 1e9], labels=['< $1', '$1-5', '$5-20', '≥ $20']).astype(str)
    D = D.merge(C[['ru2', 'px', 'base_med']], on=['ru2', 'px'], how='left')
    # the cell's median is the SHORT's 5-day return; a long beats its cell when −m_close5 < … i.e. its long return > −base_med
    D['beat'] = np.where(D.side < 0, D.s_close5 > D.base_med, D.s_close5 > -D.base_med).astype(float)
    D.loc[D.s_close5.isna() | D.base_med.isna(), 'beat'] = np.nan
    D.to_parquet(f'{OUT}.parquet', index=False)

    def summ(g):
        f = g.fast.dropna(); liq = g[g.adv20_prior >= 1e6].fast.dropna()
        b = g.beat.dropna()
        return pd.Series(dict(events=len(g), tradeable=len(f), fast_mean=f.mean() * 100, fast_med=f.median() * 100, fast_win=(f > 0).mean() * 100,
                              fast_pf=pf(f), liq_n=len(liq), liq_mean=liq.mean() * 100, liq_pf=pf(liq),
                              close_med=g.s_close.median() * 100, close_win=(g.s_close > 0).mean() * 100,
                              c5_med=g.s_close5.median() * 100, c5_win=(g.s_close5 > 0).mean() * 100,
                              beat_cell=b.mean() * 100 if len(b) else np.nan, beat_n=len(b), pre1h_med=g.pre1h.median() * 100))
    print(f'splits between the signal and the 5th close (slow legs dropped): {D.groupby("fam").split_in_5d.sum().to_dict()}\n')
    print('# §28i — the other filing setups, 2024-01 → 2026-11 (side applied: + = the trade made money)\n')
    print(r'fast = \$5k VWAP +5 s → +30 min (tradeable = the entry filled within 60 s); liq = adv20 ≥ \$1M; close / c5 = from p_0 to the '
          'close / the 5th close (no fills); beat_cell = % beating the no-event run-up × price cell\'s median 5-day move (50 % = nothing); '
          'pre1h = the move in the hour BEFORE the filing.\n')
    print(D.groupby('fam').apply(summ, include_groups=False).round(2).to_markdown(), '\n')
    print('## by year — fast PF (tradeable n) · beat_cell %\n')
    t = D.groupby(['fam', 'year']).apply(lambda g: f"{pf(g.fast):.2f} ({g.fast.notna().sum()}) · {100 * g.beat.mean():.0f}", include_groups=False).unstack()
    print(t.to_markdown(), '\n')
    print('## by session of the signal — fast mean % (tradeable n)\n')
    t = D.groupby(['fam', 'sess']).apply(lambda g: f"{100 * g.fast.mean():+.2f} ({g.fast.notna().sum()})", include_groups=False).unstack()
    print(t.to_markdown(), '\n')
    B = D[D.fam == 'buyout_cash']
    print(f'## cash buyouts: premium (deal / p_0 − 1) median {100 * B.prem.median():.1f} %; the hour BEFORE the filing median '
          f'{100 * B.pre1h.median():+.1f} %; premium > 10 % with no prior move (|pre1h| < 2 %): {int(((B.prem > .1) & (B.pre1h.abs() < .02)).sum())} of {len(B)}\n')
    Bx = B[(B.prem > .1) & (B.pre1h.abs() < .02)]
    print(Bx[['day', 'ticker', 'form', 'sess', 'p_0', 'deal_px', 'prem', 'pre1h', 'fast', 's_close', 'adv20_prior', 'summary']]
          .sort_values('day').round(3).to_markdown(index=False))


if __name__ == '__main__':
    main()
