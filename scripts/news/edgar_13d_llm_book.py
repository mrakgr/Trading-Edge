#!/usr/bin/env python3
r"""§29e — the take-private proposal book rebuilt from the LLM labels (user 2026-12-11: "Yes" to labelling every 13D / 13D/A
and rebuilding). Labels: data/news/edgar13d/haiku55 (the 671 keyword hits + 1,500 sampled misses) + haiku55_rest (the other
7,559 filings with an item 4) — every 13D / 13D/A 2024-01 → 2026-11 with an item 4. An EVENT = acquisition_proposal
new_proposal or revised_proposal, whole_company, a price per share (per common share or per ADS, USD; a range → its low
end), on a listed common stock; the first filing per issuer within 3 days (several filers file the same offer). A revised
(raised) offer is its own event. LONG, signal = acceptance + 30 s; tape / drift as edgar_events.py.
    cd research && python3 scripts/news/edgar_13d_llm_book.py events      # → data/news/edgar13d/llm_events.parquet (+ tape)
"""
import glob, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import duckdb, numpy as np, pandas as pd
import edgar_events as EV
import pr_tape_report as R
from edgar_13d import SUBJ

EV.OUT = 'data/news/edgar13d/llm_events_2024_26'


def labels():
    L = pd.concat([pd.read_parquet('data/news/edgar13d/haiku55/labels.parquet'), pd.read_parquet('data/news/edgar13d/haiku55_rest/labels.parquet')])
    I = pd.concat([pd.read_parquet('data/news/edgar13d/llm_input.parquet'), pd.read_parquet('data/news/edgar13d/llm_input_rest.parquet')]).drop(columns=['text'])
    return I.merge(L, on='id')


def subject_ciks(ids):
    con = duckdb.connect(); con.execute("set memory_limit='3GB'")
    con.register('ids', pd.DataFrame({'accession': list(ids)}))
    x = con.execute("""select accession, html from read_parquet(['data/news/edgar13d/docs/*/*.parquet', 'data/news/edgar13da/docs/*/*.parquet'])
                       join ids using (accession) where doc_type = 'INDEX'""").df()
    out = {}
    for r in x.itertuples():
        for name, role, cik in SUBJ.findall(r.html.decode('utf8', 'replace')):
            if role == 'Subject': out[r.accession] = int(cik); break
    return out


def main():
    D = labels()
    pos = D[D.acquisition_proposal.isin(['new_proposal', 'revised_proposal']) & D.whole_company.astype(bool)
            & D.price_per_share.gt(0) & D.price_unit.isin(['per_common_share_usd', 'per_ads_usd', 'range_low_given'])].copy()
    print(f'labelled {len(D)}: {D.acquisition_proposal.value_counts().to_dict()}; priced new/revised whole-company {len(pos)}', file=sys.stderr)
    pos['subject_cik'] = pos.id.map(subject_ciks(pos.id))
    tk = EV.common_ticker(pd.read_parquet('data/news/edgar/universe.parquet'))
    pos['ticker'] = pos.subject_cik.map(tk)
    pos['acceptance_utc'] = pd.to_datetime(pos.acceptance_utc, utc=True)
    pos = pos[pos.ticker.notna()].sort_values(['subject_cik', 'acceptance_utc'])
    keep, last = [], {}
    for r in pos.itertuples():
        t0 = last.get(r.subject_cik); keep.append(t0 is None or (r.acceptance_utc - t0).total_seconds() > 3 * 86400)
        last[r.subject_cik] = r.acceptance_utc
    E = pos[keep].reset_index(drop=True)
    E['id'] = 'llm13d:' + E.id; E['first_utc'] = E.acceptance_utc; E['offer_px'] = E.price_per_share
    print(f'events on listed common stock: {len(E)}', file=sys.stderr, flush=True)
    X = EV.tape(E[['id', 'ticker', 'first_utc']])
    D = E.merge(X, on='id', how='left')
    D = D[D.p_0.notna() & ~D.split_today.fillna(False).astype(bool)].reset_index(drop=True)
    D = D.merge(R.liquidity(), on=['ticker', 'day'], how='left')
    D = EV.drift(D, EV.stats_index())
    D['fast'] = (D.f_1800 / D.f_5 - 1).where((D.w_5 <= 60) & D.f_5.gt(0) & D.f_1800.gt(0))
    D['prem'] = D.offer_px / D.p_0 - 1
    D['sess'] = np.select([D.overnight.fillna(False).astype(bool), D.t0 < 34200, D.t0 < EV.RTH1], ['overnight', 'pre', 'rth'], 'post')
    D['event'] = 'take_private_proposal'
    D.to_parquet('data/news/edgar13d/llm_events.parquet', index=False)
    print(f'with a tape: {len(D)}; premium ≥ 10 %: {(D.prem >= 0.1).sum()}', file=sys.stderr)


if __name__ == '__main__':
    main()
