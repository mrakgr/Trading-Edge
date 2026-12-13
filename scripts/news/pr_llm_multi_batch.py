#!/usr/bin/env python3
r"""News — the MULTI-TICKER releases (2-5 tagged tickers, law-firm ads out), a fourth Claude Haiku 5.5 pass (user 2026-11-29:
"why were multi ticker releases excluded?" … "we'll look into M&As"). pr_tape_report.load() keeps n_tickers == 1 only;
the tape for every tagged ticker of these releases already exists in data/news/pr_study/events — what is missing is WHO
each ticker is in the story, and the facts.

Text: the Benzinga body, cleaned and cut like pr_llm_sample.py (the boilerplate after 25%), 12,000 characters, NOT
masked — the counterparty's name ("Walmart", "Merck") is part of the information, and with several companies a mask
cannot hide them all. The tagged tickers are given; the model assigns each a ROLE and extracts the deal / readout facts.
⚠ Lookahead: an unmasked large company can be recognised — the facts are stated in the text; no judgement fields here.
    cd research && ~/venvs/vllm/bin/python scripts/news/pr_llm_multi_batch.py inputs|count|submit|status|collect
--nw (2026-12-14, §39): the NewsWare years (pr_study_nw/events + nwbz/pr) → data/news/pr_llm/nw_multi_haiku55. NewsWare
tags ~7× more multi-ticker releases (104,769 in 2.2 years), so only the M&A-looking ones go in: an M&A word in the title
or "per share in cash" in the body (recall on the Benzinga year's 110 definitive cash target releases: 90 %, and all 11
misses are follow-ups — votes, earnings, spam — not announcements; 13 % of releases pass).
"""
import argparse, glob, json, os, sys, time
sys.path.insert(0, 'scripts/news')
import pandas as pd

MODEL = 'claude-haiku-5-5'
OUT = 'data/news/pr_llm/multi_haiku55'
PRICE_IN, PRICE_OUT = 0.05, 0.25
NUM = {'type': ['number', 'null']}
ROLES = ['issuer_or_coissuer', 'target_being_acquired', 'acquirer', 'merger_partner', 'customer_or_buyer', 'supplier_or_vendor',
         'partner_or_collaborator', 'investor_or_lender', 'subject_of_investment', 'mentioned_only', 'not_in_text']
EVENTS = ['the_company_is_being_acquired_cash', 'the_company_is_being_acquired_stock_or_mixed', 'merger_of_equals', 'spac_combination',
          'asset_or_business_sale', 'contract_or_purchase_order', 'partnership_or_collaboration', 'licensing_deal',
          'clinical_trial_results', 'fda_or_regulatory_decision', 'investment_or_financing', 'offering_priced', 'earnings_results',
          'product_launch_or_milestone', 'legal_or_investigation', 'other']
SCHEMA = {
    'type': 'object', 'additionalProperties': False,
    'properties': {
        'summary': {'type': 'string', 'description': 'one short factual sentence, at most 160 characters'},
        'event_type': {'type': 'string', 'enum': EVENTS},
        'roles': {'type': 'array', 'items': {'type': 'object', 'additionalProperties': False,
                                             'properties': {'ticker': {'type': 'string'}, 'role': {'type': 'string', 'enum': ROLES}},
                                             'required': ['ticker', 'role']}},
        'deal_price_per_share_usd': NUM, 'deal_value_usd': NUM,
        'consideration': {'type': 'string', 'enum': ['none', 'cash', 'stock', 'cash_and_stock', 'cvr_included', 'unspecified']},
        'agreement_status': {'type': 'string', 'enum': ['not_applicable', 'definitive_or_signed', 'non_binding_loi_mou_or_term_sheet',
                                                        'completed_or_closed', 'unspecified']},
        'premium_pct_stated': NUM,
        'contract_value_usd': NUM,
        'trial_phase': {'type': 'string', 'enum': ['none', 'phase_1', 'phase_2', 'phase_3', 'other']},
        'primary_endpoint': {'type': 'string', 'enum': ['none', 'met', 'not_met', 'not_stated']},
    },
}
SCHEMA['required'] = list(SCHEMA['properties'])
SYSTEM = ("You read a corporate press release that names several listed companies. For EACH tagged ticker give its role "
          "in this release (issuer_or_coissuer = a company issuing or co-issuing the release about its own business; "
          "target_being_acquired = the company being bought; acquirer = the buyer; customer_or_buyer / supplier_or_vendor "
          "for a contract; mentioned_only = only mentioned; not_in_text = the ticker's company is not in the text). "
          "Report only facts stated: deal_price_per_share_usd is the price per share paid for an acquired company; "
          "deal_value_usd the total value; premium_pct_stated only if the text states a premium; contract_value_usd for a "
          "contract or order. Amounts are plain US-dollar numbers (\"$320 million\" -> 320000000). event_type: the main "
          "subject; an acquisition of a listed company is the_company_is_being_acquired_cash or _stock_or_mixed by its "
          "consideration. summary: one short factual sentence.")


MA_TITLE = r'acqui|merger|merge\b|bought|buyout|taken? private|go(ing)? private|tender offer|combin|purchase|definitive agreement'
MA_BODY = r'per share in cash|in cash per share|cash per share|per share, in cash|per ordinary share in cash|per ads in cash'


def inputs(nw=False):
    import re
    import pr_tape_report as R, zstandard
    from pr_llm_sample import clean, body_cut
    study, src = ('data/news/pr_study_nw', 'data/news/nwbz/pr') if nw else ('data/news/pr_study', 'data/news/benzinga/pr')
    ev = pd.concat([pd.read_parquet(f, columns=['id', 'ticker', 'title', 'n_tickers', 'day']) for f in
                    sorted(glob.glob(f'{study}/events/*.parquet'))], ignore_index=True)
    ev = ev[ev.n_tickers.between(2, 5) & ~ev.title.str.contains(R.AD, regex=True, na=False)]
    want = set(ev.id)
    rows, dz = {}, zstandard.ZstdDecompressor()
    for f in sorted(glob.glob(f'{src}/*.jsonl.zst')):
        for line in dz.decompress(open(f, 'rb').read(), max_output_size=2 ** 31).decode().split('\n'):
            if not line: continue
            x = json.loads(line)
            if x['id'] in want and x['id'] not in rows:
                rows[x['id']] = (x['title'], [s.get('name') for s in x.get('stocks', [])], body_cut(clean(x.get('body') or ''))[:12000])
    d = pd.DataFrame([dict(id=str(k), title=v[0], tickers=','.join(t for t in v[1] if t), text=v[2]) for k, v in rows.items()])
    if nw:
        n0 = len(d)
        d = d[d.title.str.contains(MA_TITLE, case=False, regex=True) | d.text.str.contains(MA_BODY, case=False, regex=True)]
        print(f'M&A prefilter: {len(d)} of {n0}')
    d.to_parquet(os.path.join(OUT, 'input.parquet'), index=False)
    print(f'{len(d)} multi-ticker releases -> {OUT}/input.parquet; text chars median {d.text.str.len().median():.0f}, '
          f'total {d.text.str.len().sum() / 1e6:.1f}M')
    return d


def params(r):
    return dict(model=MODEL, max_tokens=700, thinking={'type': 'disabled'},
                system=[{'type': 'text', 'text': SYSTEM, 'cache_control': {'type': 'ephemeral'}}],
                output_config={'effort': 'low', 'format': {'type': 'json_schema', 'schema': SCHEMA}},
                messages=[{'role': 'user', 'content': f'Tagged tickers: {r.tickers}\nHeadline: {r.title}\n\nRelease text:\n{r.text}'}])


def main():
    global OUT
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['inputs', 'count', 'submit', 'status', 'collect'])
    ap.add_argument('--nw', action='store_true'); a = ap.parse_args()
    if a.nw: OUT = 'data/news/pr_llm/nw_multi_haiku55'
    os.makedirs(OUT, exist_ok=True)
    if a.cmd == 'inputs': inputs(a.nw); return
    import anthropic
    c = anthropic.Anthropic()
    f = os.path.join(OUT, 'batches.json'); st = json.load(open(f)) if os.path.exists(f) else []
    d = pd.read_parquet(os.path.join(OUT, 'input.parquet')) if os.path.exists(os.path.join(OUT, 'input.parquet')) else inputs(a.nw)
    if a.cmd == 'count':
        s = d.sample(min(60, len(d)), random_state=1); n = []
        for r in s.itertuples():
            p = params(r); n.append(c.messages.count_tokens(model=MODEL, system=p['system'], messages=p['messages'],
                                                            output_config={'format': p['output_config']['format']}).input_tokens)
        m = sum(n) / len(n)
        print(f'mean input {m:.0f} tokens; {len(d)} releases -> ~${len(d) * m / 1e6 * PRICE_IN + len(d) * 250 / 1e6 * PRICE_OUT:.2f} at batch prices (before caching)')
    elif a.cmd == 'submit':
        from anthropic.types.messages.batch_create_params import Request
        have = {b['k'] for b in st}
        for k, s0 in enumerate(range(0, len(d), 5000)):
            if k in have: continue
            ch = d.iloc[s0:s0 + 5000]
            b = c.messages.batches.create(requests=[Request(custom_id=str(r.id), params=params(r)) for r in ch.itertuples()])
            st.append(dict(k=k, batch_id=b.id, n=len(ch), submitted=time.strftime('%Y-%m-%d %H:%M:%S')))
            json.dump(st, open(f, 'w'), indent=1); print(f'chunk {k}: {len(ch)} -> {b.id}', flush=True)
    elif a.cmd == 'status':
        for b in st:
            x = c.messages.batches.retrieve(b['batch_id']); rc = x.request_counts
            print(b['k'], x.processing_status, 'processing', rc.processing, 'succeeded', rc.succeeded, 'errored', rc.errored)
    else:
        rows, n_in, n_out = [], 0, 0
        for b in st:
            for res in c.messages.batches.results(b['batch_id']):
                row = dict(id=res.custom_id, result=res.result.type)
                if res.result.type == 'succeeded':
                    m = res.result.message
                    txt = next((bl.text for bl in m.content if bl.type == 'text'), '')
                    try: j = json.loads(txt); j['roles'] = json.dumps(j.get('roles', [])); row.update(j)
                    except ValueError: pass
                    n_in += m.usage.input_tokens; n_out += m.usage.output_tokens
                rows.append(row)
        R = pd.DataFrame(rows); R.to_parquet(os.path.join(OUT, 'facts.parquet'), index=False)
        print(f'{len(R)} results {R.result.value_counts().to_dict()}; ${n_in / 1e6 * PRICE_IN + n_out / 1e6 * PRICE_OUT:.2f} (+ cache reads)')


if __name__ == '__main__':
    main()
