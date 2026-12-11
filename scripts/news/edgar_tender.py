#!/usr/bin/env python3
r"""§35 — TENDER OFFERS and GOING-PRIVATE schedules (user 2026-12-11, the remaining-setups list #2: a priced bid made straight
to the holders — the mechanism of the 13D take-private proposals in another form). Filings 2024-01 → 2026-11 (downloaded by
edgar_filing_docs.py --forms 'SC TO-T,SC TO-C,SC 13E3,SC TO-I,SC14D9C,SC 14D9' --keep-index → data/news/edgar_tender/docs):
896 filings. The subject company from the index page; the text = the form's own document + the first press-release exhibit
(EX-99.1 / EX-99.(A)(5)(A)…), ≤ 15,000 characters. Haiku 5.5 (the §29d batch helpers) labels the transaction, whether it is
agreed (a signed merger) or unsolicited, the stage, and the price.
    cd research && python3 scripts/news/edgar_tender.py build
    PY=~/venvs/vllm/bin/python; $PY scripts/news/edgar_tender.py count | submit | status | collect
"""
import glob, html as H, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd
import edgar_13d_llm as M

INP, OUT = 'data/news/edgar_tender/llm_input.parquet', 'data/news/edgar_tender/haiku55'
NUM = {'type': ['number', 'null']}
M.SCHEMA = {'type': 'object', 'additionalProperties': False, 'properties': {
    'summary': {'type': 'string', 'description': 'one short factual sentence'},
    'transaction': {'type': 'string', 'enum': ['third_party_tender_offer', 'issuer_self_tender_buyback', 'going_private_transaction',
                                               'exchange_offer', 'merger_communication_only', 'other']},
    'agreement': {'type': 'string', 'enum': ['pursuant_to_signed_merger_agreement', 'unsolicited_or_hostile', 'issuer_own_offer', 'not_stated']},
    'stage': {'type': 'string', 'enum': ['pre_commencement_announcement', 'commencement', 'amendment_or_extension', 'price_increase',
                                         'results_or_completion', 'target_recommendation', 'other']},
    'price_per_share': NUM,
    'price_unit': {'type': 'string', 'enum': ['per_common_share_usd', 'per_ads_usd', 'range_low_given', 'non_usd_or_stock', 'not_stated']},
}, 'required': ['summary', 'transaction', 'agreement', 'stage', 'price_per_share', 'price_unit']}
M.SYSTEM = ("You read an SEC tender-offer or going-private filing (Schedule TO-T / TO-C / TO-I, Schedule 13E-3, Schedule 14D-9 "
            "and its press-release exhibits). Report only what the text states. transaction: third_party_tender_offer = someone "
            "other than the company offers to buy its shares; issuer_self_tender_buyback = the company buys back its own shares "
            "(including a Dutch auction); going_private_transaction = a 13E-3 going-private deal; exchange_offer = shares offered "
            "in exchange; merger_communication_only = communications about a merger without an offer to purchase. agreement: "
            "pursuant_to_signed_merger_agreement when the offer follows a merger agreement the company signed; "
            "unsolicited_or_hostile when the board has not agreed; issuer_own_offer for a self-tender. stage: what this filing "
            "is. price_per_share = the cash offer price per share (the high end for a Dutch auction range: give the range's "
            "low end and price_unit range_low_given); null if not stated.")


def params(r):
    from pr_llm_haiku_batch import MODEL
    return dict(model=MODEL, max_tokens=400, thinking={'type': 'disabled'},
                system=[{'type': 'text', 'text': M.SYSTEM, 'cache_control': {'type': 'ephemeral'}}],
                output_config={'effort': 'low', 'format': {'type': 'json_schema', 'schema': M.SCHEMA}},
                messages=[{'role': 'user', 'content': f"Form {r.form}\n\n{r.text}"}])


M.params = params
txt = lambda b: re.sub(r'\s+', ' ', H.unescape(re.sub(r'<[^>]+>', ' ', b.decode('utf8', 'replace'))))


def build(a):
    from edgar_13d import SUBJ                     # (duckdb: not in the batch venv)
    rows = []
    for f in sorted(glob.glob('data/news/edgar_tender/docs/*/*.parquet')):
        d = pd.read_parquet(f); d = d[d.status == 'ok']
        for acc, g in d.groupby('accession'):
            r = dict(id=acc, form=g.form.iloc[0], acceptance_utc=g.acceptance_utc.iloc[0])
            idx = g[g.doc_type == 'INDEX']
            if len(idx):
                for name, role, cik in SUBJ.findall(idx.iloc[0].html.decode('utf8', 'replace')):
                    if role == 'Subject': r['subject_cik'], r['subject'] = int(cik), name; break
            main = g[g.doc_type == r['form']]
            ex = g[g.doc_type.str.match(r'EX-99\.(1|\(A\)\(5\)\(A\)|\(a\)\(5\)\(A\))$', na=False)]
            t = (txt(main.iloc[0].html)[:9000] if len(main) else '') + ('\n\nEXHIBIT: ' + txt(ex.iloc[0].html)[:6000] if len(ex) else '')
            r['text'] = t; rows.append(r)
    X = pd.DataFrame(rows); X = X[X.text.str.len() > 200]
    X.to_parquet(INP, index=False); print(f'{len(X)} filings → {INP}; subject found {X.subject_cik.notna().mean():.0%}')


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument('cmd'); ap.add_argument('--inp', default=INP); ap.add_argument('--out', default=OUT)
    a = ap.parse_args()
    if a.cmd == 'build': build(a)
    else: getattr(M, 'cmd_' + a.cmd)(a)
