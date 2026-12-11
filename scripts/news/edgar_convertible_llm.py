#!/usr/bin/env python3
r"""§33 — DEATH-SPIRAL CONVERTIBLES (user 2026-12-11, from a video on Hillion & Vermaelen, "Death spiral convertibles", JFE 2004
(2001 WP): a company with little cash sells convertibles at a discount; the conversion price floats with the market, the
holders convert and sell, the stock spirals; "the stock sells off after the lockup expires and the bond holders start
cashing in"). Step 1: the TERMS. Input: every v3-labelled 8-K / 6-K / 424B 2024-01 → 2026-11 about debt or convertible
financing whose text mentions conversion, on a listed small cap (prior-20-day ADV < \$20M): 4,766 filings. Haiku 5.5 batch
(the §29d batch helpers), a terms schema.
    cd research && python3 scripts/news/edgar_convertible_llm.py build
    PY=~/venvs/vllm/bin/python; $PY scripts/news/edgar_convertible_llm.py count | submit | status | collect
"""
import glob, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd
import edgar_13d_llm as M

INP, OUT = 'data/news/edgar_llm/convertible_input.parquet', 'data/news/edgar_llm/convertible_haiku55'
NUM = {'type': ['number', 'null']}
M.SCHEMA = {'type': 'object', 'additionalProperties': False, 'properties': {
    'summary': {'type': 'string', 'description': 'one short factual sentence'},
    'convertible_issued': {'type': 'string', 'enum': ['new_issuance_or_agreement', 'additional_tranche', 'amendment_of_existing',
                                                      'conversions_or_shares_issued_on_conversion', 'resale_registration_only',
                                                      'default_or_redemption', 'no_convertible']},
    'instrument': {'type': 'string', 'enum': ['notes_or_debentures', 'preferred_stock', 'other', 'none']},
    'conversion_price_type': {'type': 'string', 'enum': ['fixed', 'variable_discount_to_market', 'fixed_or_lower_market_based',
                                                         'fixed_with_reset', 'only_on_default_variable', 'not_stated']},
    'conversion_discount_pct': NUM, 'lookback_trading_days': NUM, 'floor_price_usd': NUM, 'fixed_conversion_price_usd': NUM,
    'principal_usd': NUM, 'purchase_price_usd': NUM, 'interest_rate_pct': NUM, 'maturity_months': NUM,
    'conversion_start': {'type': 'string', 'enum': ['immediate', 'after_a_period', 'only_on_default', 'not_stated']},
    'conversion_start_days': NUM,
    'resale_registration_required': {'type': 'string', 'enum': ['yes', 'no', 'not_stated']},
    'holder_name': {'type': ['string', 'null']},
    'company_cash_usd_stated': NUM,
}, 'required': ['summary', 'convertible_issued', 'instrument', 'conversion_price_type', 'conversion_discount_pct',
                'lookback_trading_days', 'floor_price_usd', 'fixed_conversion_price_usd', 'principal_usd', 'purchase_price_usd',
                'interest_rate_pct', 'maturity_months', 'conversion_start', 'conversion_start_days', 'resale_registration_required',
                'holder_name', 'company_cash_usd_stated']}
M.SYSTEM = ("You extract the terms of CONVERTIBLE securities from an SEC filing (8-K, 6-K or a 424B prospectus) of a small listed "
            "company, masked as 'the Company'. Report only what the text states; null when not stated. convertible_issued: what "
            "the filing reports — the Company newly issuing or agreeing to issue convertible notes, debentures or convertible "
            "preferred (new_issuance_or_agreement), a further tranche under an existing agreement, an amendment, holders "
            "converting / shares issued on conversion, a prospectus only registering conversion shares for resale, a default or "
            "redemption, or no_convertible. conversion_price_type: fixed = a set price (adjusted only for splits); "
            "variable_discount_to_market = a percentage of a market price (e.g. '85% of the lowest VWAP in the 10 trading days "
            "before conversion'); fixed_or_lower_market_based = the lower of a fixed price and a market-based price; "
            "fixed_with_reset = fixed but reset down on dates or on cheaper issuances; only_on_default_variable = market-based "
            "only after a default. conversion_discount_pct = the discount to market (85% of the price -> 15). "
            "lookback_trading_days = the days of the market-price window. principal_usd = face amount; purchase_price_usd = what "
            "investors pay (below the principal when there is an original issue discount). conversion_start: immediate, "
            "after_a_period (give conversion_start_days, e.g. 180 days after issuance), only_on_default. "
            "company_cash_usd_stated = the Company's cash as the text states it.")


def params(r):
    from pr_llm_haiku_batch import MODEL
    return dict(model=MODEL, max_tokens=700, thinking={'type': 'disabled'},
                system=[{'type': 'text', 'text': M.SYSTEM, 'cache_control': {'type': 'ephemeral'}}],
                output_config={'effort': 'low', 'format': {'type': 'json_schema', 'schema': M.SCHEMA}},
                messages=[{'role': 'user', 'content': f"Form {r.form}\n\nFiling text:\n{r.text}"}])


M.params = params


def build(a):
    import edgar_events as EV, pr_tape_report as R
    L = pd.concat(pd.read_parquet(f, columns=['id', 'event_type', 'other_event_types', 'offering_kind']) for d in
                  ['data/news/edgar_llm/haiku55_2024_25v3', 'data/news/edgar_llm/haiku55_2026v3'] for f in sorted(glob.glob(f'{d}/part_*.parquet')))
    m = (L.offering_kind == 'convertible_notes_or_debt') | (L.event_type == 'debt_or_convertible_financing') | L.other_event_types.fillna('').str.contains('debt_or_convertible')
    I = pd.concat(pd.read_parquet(f) for f in ['data/news/edgar_llm/input_2024_25v2.parquet', 'data/news/edgar_llm/input_2026v2.parquet'])
    X = I[I.id.isin(set(L[m].id))].copy()
    X = X[X.text.str.contains(r'convertib|conversion price', case=False, regex=True)]
    X['ticker'] = X.cik.map(EV.common_ticker(pd.read_parquet('data/news/edgar/universe.parquet'))); X = X[X.ticker.notna()]
    X['day'] = pd.to_datetime(X.acceptance_utc, utc=True).dt.tz_convert('America/New_York').dt.strftime('%Y-%m-%d')
    X = X.merge(R.liquidity(), on=['ticker', 'day'], how='left')
    X = X[X.adv20_prior < 20e6]
    X['text'] = X.title.fillna('') + '\n\n' + X.text
    X[['id', 'cik', 'ticker', 'day', 'form', 'acceptance_utc', 'adv20_prior', 'text']].to_parquet(INP, index=False)
    print(f'{len(X)} filings → {INP}')


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument('cmd'); ap.add_argument('--inp', default=INP); ap.add_argument('--out', default=OUT)
    a = ap.parse_args()
    if a.cmd == 'build': build(a)
    else: getattr(M, 'cmd_' + a.cmd)(a)
