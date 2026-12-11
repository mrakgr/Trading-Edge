#!/usr/bin/env python3
r"""News — the OFFERINGS in the filings: deals, their effective discount, and the wire's timing (2026-12-10, §28c).

1. DEALS. The filing labels (edgar_llm_batch.py, data/news/edgar_llm/haiku55) whose event_type or other_event_types is
   offering_priced / offering_closed, with a per-share price > 0 and an equity offering kind (no notes, no debt). One
   deal = the same CIK at the same price (within 2%) within 10 calendar days; its facts = the largest share and warrant
   counts any of its filings states, the lowest warrant exercise price, the largest zero-price multiplier.
2. THE SIGNAL = the first filing's RECEIPT: its acceptance + 30 s (EDGAR publishes ~22-30 s after acceptance, measured
   2026-12-08). The tape around it is measured exactly as for the press releases (pr_tape_study.py: place(),
   event_features(); p_0 = the last print before the signal; f_L = the \$5k VWAP from signal + L).
3. THE DISCOUNT, as pr_dilution.py: eff_price = price × shares / (shares + warrants × zero-price multiplier);
   eff_discount = eff_price / p_0 − 1. Plus ALL-IN (JEM 11-13: units at \$2.60 with four warrants at \$0.24 — the
   par value): warrants whose exercise price is nominal (0.01 ≤ x ≤ 10% of the offer price; pre-funded warrants at
   0.0001 are excluded) count as shares bought for that price: (price × shares + warrants × x) / (shares + warrants).
4. THE WIRE. Every Benzinga offering release (offering_proposed / priced / closed, all three liquidity tiers of the
   press-release study) of the same ticker within 3 days either side: wire_first (a release before the signal),
   filing_first (releases only after), filing_only (none). ⚠ Benzinga stamps some wires EARLY (§23): "wire_first" can
   be flattered, never "filing_only".
Outcome as pr_dilution.py: short = 1 − f_1800 / f_5 (UNCLIPPED, only where the \$5k at +5 s filled within 60 s).

    cd research && python3 scripts/news/edgar_offerings.py > data/news/edgar_llm/offerings.md 2> logs/news_edgar_offerings.log
"""
import glob, json, os, sys, time
import duckdb, numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pr_tape_report as R
from pr_tape_study import place, event_features, TAPE, TAIL, PRE0, RTH1

import argparse
ap = argparse.ArgumentParser()
ap.add_argument('--labels', default='data/news/edgar_llm/haiku55', help='batch output directories (part_*.parquet), comma-separated')
ap.add_argument('--input', default='data/news/edgar_llm/input.parquet', help='input parquets, comma-separated')
ap.add_argument('--tag', default='', help='output suffix: offerings<tag>/, offering_deals<tag>.parquet')
A = ap.parse_args()
OUT = f'data/news/edgar_llm/offerings{A.tag}'
EDGAR_LAG_S = 30
EQUITY = {'registered_direct', 'underwritten_public_offering', 'private_placement', 'other_offering', 'no_offering',
          'at_the_market_program', 'equity_line_of_credit', 'warrant_inducement'}
TIERS = ['data/news/pr_study/llm_tape_events.parquet', 'data/news/pr_study/llm_tape_events_20_100.parquet',
         'data/news/pr_study/llm_tape_events_100plus.parquet']


def labels():
    r = pd.concat(pd.read_parquet(f) for d in A.labels.split(',') for f in sorted(glob.glob(f'{d}/part_*.parquet')))
    i = pd.concat(pd.read_parquet(f, columns=['id', 'cik', 'tickers', 'form', 'acceptance_utc']) for f in A.input.split(','))
    r = r.merge(i, on='id')
    # the PRIMARY event (v1 also took other_event_types: a results 6-K restating a PIPE from months before — ENGS, DKI)
    # a 424B4 / 424B1 IS the final prospectus: with a price it is priced, whatever the label (2026-12-10: Haiku called
    # JEM's 11-13 424B4, "up to 2,000,000 units at \$2.60", offering_proposed in two of three prompt versions)
    final = r.form.isin(['424B4', '424B1']) & (r.offering_price_per_share_usd > 0) & (r.event_type == 'offering_proposed')
    r.loc[final, 'event_type'] = 'offering_priced'
    off = r.event_type.isin(['offering_priced', 'offering_closed'])
    px = r.offering_price_per_share_usd
    # preferred stock sold as depositary shares (GOOG / META / MTB: \$50 or \$25 a depositary share), tokens (CRCL)
    junk = r.summary.fillna('').str.contains(r'(?i)preferred|\btokens?\b') & ~r.summary.fillna('').str.contains(r'(?i)pre-funded')
    return r[off & (px > 0) & r.offering_kind.isin(EQUITY) & ~junk].copy()


def common_ticker(uni):
    """CIK -> its common-stock ticker (CS, else ADRC; the shortest when a CIK lists several)."""
    u = uni[uni.type.isin(['CS', 'ADRC'])].copy()
    u['rank'] = (u.type != 'CS').astype(int) * 10 + u.ticker.str.len()
    return u.sort_values(['cik', 'rank']).drop_duplicates('cik').set_index('cik').ticker


def deals(f):
    f = f.sort_values(['cik', 'acceptance_utc']).reset_index(drop=True)
    did, cur = [], {}
    for r in f.itertuples():
        d = cur.get(r.cik)
        if d and abs(r.offering_price_per_share_usd / d['px'] - 1) <= 0.02 and (r.acceptance_utc - d['t']).days <= 10:
            did.append(d['id'])
        else:
            cur[r.cik] = d = dict(id=r.id, px=r.offering_price_per_share_usd, t=r.acceptance_utc)
            did.append(d['id'])
    f['deal'] = did
    g = f.groupby('deal')
    D = g.agg(cik=('cik', 'first'), first_utc=('acceptance_utc', 'min'), forms=('form', lambda s: '|'.join(s)),
              n_filings=('id', 'size'), px=('offering_price_per_share_usd', 'median'), shares=('offering_shares', 'max'),
              proceeds=('offering_gross_proceeds_usd', 'max'), warrants=('warrants_offered', 'max'),
              wx=('warrant_exercise_price_usd', 'min'), zmult=('zero_price_shares_per_warrant', 'max'),
              shares_out_stated=('shares_outstanding_stated', 'max'), kind=('offering_kind', 'first'),
              summary=('summary', 'first')).reset_index()
    # v3 labels: THE SUPPLY fields (the strongest statement any filing of the deal makes)
    if 'securities_tradability' in f:
        rank = lambda col, order: g[col].agg(lambda s: next((o for o in order if (s == o).any()), 'not_stated'))
        D = D.merge(g.agg(pre_funded=('pre_funded_warrants_offered', 'max'),
                          resale_registered=('resale_shares_registered', 'max')).reset_index(), on='deal')
        D['tradability'] = rank('securities_tradability', ['registered_freely_tradable', 'restricted_with_resale_registration',
                                                            'restricted_no_registration_rights']).values
        D['immediate'] = rank('warrants_immediately_exercisable', ['yes', 'no_later_or_on_approval']).values
        D['cashless'] = rank('warrant_cashless_exercise', ['alternative_cashless_or_zero_price', 'cashless_net_exercise']).values
        D['reset'] = rank('warrant_price_reset', ['reset_or_anti_dilution_ratchet']).values
    D['first_form'] = D.forms.str.split('|').str[0]
    return D


def tape(D):
    """pr_tape_study.py's day loop over the deals (one event per deal, at the first filing's receipt)."""
    os.makedirs(f'{OUT}/events', exist_ok=True)
    days = sorted(os.path.basename(f)[:10] for f in glob.glob(f'{TAPE}/*.parquet'))
    prev = {d: days[i - 1] for i, d in enumerate(days) if i > 0}
    ev = D[['deal', 'ticker']].rename(columns={'deal': 'id'}).copy()
    ev['t_utc'] = D.first_utc + pd.Timedelta(seconds=EDGAR_LAG_S)
    ev = place(ev, days)
    splits = pd.read_csv('data/splits.csv', usecols=['ticker', 'execution_date'])
    split_set = set(zip(splits.ticker, splits.execution_date))
    con = duckdb.connect(); con.execute("set memory_limit='3GB'; set threads=4")
    for d in sorted(set(ev.day) & set(prev)):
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
        print(f'{d}: {len(res)} deals, {len(bars)} bars', file=sys.stderr, flush=True)
    E = pd.concat(pd.read_parquet(f) for f in glob.glob(f'{OUT}/events/*.parquet'))
    return E.rename(columns={'id': 'deal'})


def drift(D):
    """The SLOW outcome (most filings land after hours, where \$5k does not fill within a minute): the short's return from
    p_0 to the first regular open after the signal (the same day's for a premarket signal), that day's close, and the close
    5 trading days after the signal day — 1 − X / p_0, from the whole-market daily stats (pr_tape_study.py)."""
    st = {os.path.basename(f)[:10]: f for f in glob.glob('data/news/pilot/stats/*.parquet')}
    st.update({os.path.basename(f)[:10]: f for f in glob.glob('data/news/pr_study/stats/*.parquet')})   # the study's own win
    days = sorted(st)
    pos = {d: i for i, d in enumerate(days)}
    cache = {}
    def px(d, t, col):
        if d not in st: return np.nan
        if d not in cache: cache[d] = pd.read_parquet(st[d], columns=['ticker', 'open_px', 'close_px']).set_index('ticker')
        x = cache[d]
        return float(x.at[t, col]) if t in x.index else np.nan
    o, c, c5 = [], [], []
    for r in D.itertuples():
        if not isinstance(r.day, str) or r.day not in pos: o.append(np.nan); c.append(np.nan); c5.append(np.nan); continue
        i = pos[r.day]
        j = i if (r.t0 < 34200) else i + 1
        dj = days[j] if j < len(days) else None
        d5 = days[i + 5] if i + 5 < len(days) else None
        o.append(px(dj, r.ticker, 'open_px') if dj else np.nan)
        c.append(px(dj, r.ticker, 'close_px') if dj else np.nan)
        c5.append(px(d5, r.ticker, 'close_px') if d5 else np.nan)
    D['s_open'] = 1 - np.array(o) / D.p_0
    D['s_close'] = 1 - np.array(c) / D.p_0
    D['s_close5'] = 1 - np.array(c5) / D.p_0
    return D


def wire():
    W = pd.concat(pd.read_parquet(f, columns=['id', 'ticker', 't_et', 'event', 'title']) for f in TIERS)
    return W[W.event.isin(['offering_proposed', 'offering_priced', 'offering_closed'])].drop_duplicates(['id', 'ticker'])


def main():
    uni = pd.read_parquet('data/news/edgar/universe.parquet')
    tk = common_ticker(uni)
    f = labels()
    D = deals(f)
    D['ticker'] = D.cik.map(tk)
    print(f'{len(f)} offering filings with a price -> {len(D)} deals; no common ticker {int(D.ticker.isna().sum())}', file=sys.stderr)
    D = D[D.ticker.notna()].reset_index(drop=True)
    E = tape(D)
    D = D.merge(E.drop(columns=['ticker']), on='deal', how='left')
    liq = R.liquidity()
    D = D.merge(liq, on=['ticker', 'day'], how='left')
    D['sess'] = np.select([D.overnight.fillna(False).astype(bool), D.t0 < 34200, D.t0 < RTH1], ['overnight', 'pre', 'rth'], 'post')
    D['sig_et'] = (D.first_utc + pd.Timedelta(seconds=EDGAR_LAG_S)).dt.tz_convert('America/New_York').dt.tz_localize(None)

    sh = D.shares.where(D.shares > 0); sh = sh.where(sh.notna(), D.proceeds / D.px)
    w = D.warrants.fillna(0); m = D.zmult.fillna(0)
    D['eff_price'] = D.px * sh / (sh + w * m)
    D['discount'] = D.px / D.p_0 - 1
    D['eff_discount'] = D.eff_price / D.p_0 - 1
    nominal = (D.wx >= 0.01) & (D.wx <= 0.1 * D.px) & (w > 0)
    D['allin_price'] = np.where(nominal, (D.px * sh + w * D.wx) / (sh + w), D.eff_price)
    D['allin_discount'] = D.allin_price / D.p_0 - 1
    D['nominal_warrants'] = nominal
    D['short'] = (1 - D.f_1800 / D.f_5).where((D.w_5 <= 60) & D.f_5.gt(0) & D.f_1800.gt(0))

    # a price under 1% of the last trade is a unit mismatch, not a discount: per ordinary share vs the ADS (NAAS, VSA),
    # Class B shares at par to an insider (AIOS, AIFU)
    D['unit_mismatch'] = D.px < 0.01 * D.p_0
    D = drift(D)

    W = wire()
    w0 = W.t_et.min() + pd.Timedelta(days=3)   # before it the wire labels do not exist: unknown, not filing_only
    lead, near = [], []
    for r in D.itertuples():
        if r.sig_et < w0: lead.append('no_wire_data'); near.append(0); continue
        x = W[(W.ticker == r.ticker) & (W.t_et >= r.sig_et - pd.Timedelta(days=3)) & (W.t_et <= r.sig_et + pd.Timedelta(days=3))]
        before = x[x.t_et <= r.sig_et]
        near.append(len(x))
        lead.append('wire_first' if len(before) else ('filing_first' if len(x) else 'filing_only'))
    D['wire'] = lead; D['n_wire'] = near
    D.to_parquet(f'data/news/edgar_llm/offering_deals{A.tag}.parquet', index=False)

    ok = D[D.p_0.notna() & ~D.split_today.fillna(False).astype(bool) & ~D.unit_mismatch]
    print('# Offerings in the filings — deals, discounts, the wire (§28c)\n')
    print(f'{len(f)} offering filings with a price -> {len(D)} deals with a common ticker; with tape at the signal {len(ok)}.\n')
    print('## Which filing comes first, and does the wire carry it\n')
    print(R.md(pd.crosstab(ok.first_form.str.replace('/A', ''), ok.wire, margins=True).reset_index(), '{:.0f}'), '\n')

    def summ(g):
        s = g.short.dropna()
        return pd.Series(dict(n=len(g), tradeable=len(s), short30=s.mean() * 100, median=s.median() * 100,
                              win=(s > 0).mean() * 100 if len(s) else np.nan))
    for nm, col in [('EFFECTIVE discount (zero-price warrants counted)', 'eff_discount'), ('ALL-IN discount (nominal warrants counted too)', 'allin_discount')]:
        b = pd.cut(ok[col], [-1, -0.5, -0.3, -0.2, -0.1, 0, 9])
        print(f'## {nm} × the wire — short +5 s -> +30 min (%)\n')
        print(R.md(ok.groupby([b, 'wire'], observed=True).apply(summ).reset_index(), '{:.2f}'), '\n')
    def slow(g):
        return pd.Series(dict(n=len(g), open_mean=g.s_open.mean() * 100, open_med=g.s_open.median() * 100,
                              close_mean=g.s_close.mean() * 100, close_med=g.s_close.median() * 100,
                              close_win=(g.s_close > 0).mean() * 100, close5_mean=g.s_close5.mean() * 100,
                              close5_med=g.s_close5.median() * 100))
    b = pd.cut(ok.allin_discount, [-1, -0.5, -0.3, -0.1, 9])
    print('## The SLOW outcome — short from p_0 to the next regular open / its close / the close 5 days on (%), ALL-IN discount\n')
    print(R.md(ok.groupby([b, 'wire'], observed=True).apply(slow).reset_index(), '{:.2f}'), '\n')
    print('## … by session of the signal, ALL-IN discount ≤ −30%\n')
    dd = ok[ok.allin_discount <= -0.3]
    print(R.md(dd.groupby(['sess', 'wire'], observed=True).apply(slow).reset_index(), '{:.2f}'), '\n')
    deep = ok[(ok.allin_discount <= -0.3) | (ok.eff_discount <= -0.3)].sort_values('sig_et')
    print('## Every deal at ≤ −30% (effective or all-in)\n')
    cols = ['sig_et', 'ticker', 'first_form', 'n_filings', 'wire', 'sess', 'adv20_prior', 'px', 'p_0', 'eff_discount',
            'allin_discount', 'short', 's_open', 's_close', 's_close5', 'summary']
    print(R.md(deep[cols], '{:.3f}'))


if __name__ == '__main__':
    main()
