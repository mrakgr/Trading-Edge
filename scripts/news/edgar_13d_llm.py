#!/usr/bin/env python3
r"""§29d — how good is the FREE keyword rule for take-private proposals? Haiku 5.5 labels item 4 of (a) every 13D / 13D/A
the keyword regex of edgar_13d_proposals.py hits (671) and (b) a random sample of the filings it misses — giving the
regex's precision and recall (user 2026-12-11: "Would we need an LLM to parse the 13D data …?" → "Do it.").
Batch API, thinking off, effort low, JSON schema, the system prompt cached; item 4 capped at 15,000 characters.

    cd research && PY=~/venvs/vllm/bin/python
    python3 scripts/news/edgar_13d_llm.py build                       # → data/news/edgar13d/llm_input.parquet (local)
    $PY scripts/news/edgar_13d_llm.py count | submit | status | collect
    python3 scripts/news/edgar_13d_llm.py build_rest                  # the remaining filings → llm_input_rest.parquet
    $PY scripts/news/edgar_13d_llm.py submit --inp data/news/edgar13d/llm_input_rest.parquet --out data/news/edgar13d/haiku55_rest
"""
import argparse, glob, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd

INP, OUT = 'data/news/edgar13d/llm_input.parquet', 'data/news/edgar13d/haiku55'
NUM = {'type': ['number', 'null']}
SCHEMA = {'type': 'object', 'additionalProperties': False, 'properties': {
    'topic_in_own_words': {'type': 'string', 'description': 'at most 12 words'},
    'acquisition_proposal': {'type': 'string', 'enum': [
        'none', 'generic_possibility_only', 'new_proposal', 'revised_proposal', 'recount_of_earlier_proposal',
        'signed_definitive_agreement', 'proposal_withdrawn_or_rejected']},
    'proposer': {'type': 'string', 'enum': ['reporting_person', 'third_party', 'not_applicable']},
    'whole_company': {'type': 'boolean'},
    'price_per_share': NUM,
    'price_unit': {'type': 'string', 'enum': ['per_common_share_usd', 'per_ads_usd', 'range_low_given', 'non_usd', 'not_stated']},
    'proposal_date': {'type': ['string', 'null'], 'description': 'YYYY-MM-DD of the proposal this filing is about, or null'},
}, 'required': ['topic_in_own_words', 'acquisition_proposal', 'proposer', 'whole_company', 'price_per_share', 'price_unit', 'proposal_date']}
SYSTEM = ("You read Item 4 (Purpose of Transaction) of a Schedule 13D or 13D/A filed by a holder of a listed company's "
          "shares. Decide whether it discloses an offer to ACQUIRE THE COMPANY (all of its shares, or all shares the "
          "holder does not already own: a take-private, going-private, merger or buyout proposal). Report only what the text "
          "states. acquisition_proposal: new_proposal = this filing discloses a proposal / offer / indication of interest / "
          "letter made recently (not one the filing says was disclosed before); revised_proposal = an increased or changed "
          "price or terms of an earlier proposal; recount_of_earlier_proposal = the text only repeats a proposal reported "
          "in an earlier filing; signed_definitive_agreement = a merger or purchase agreement was entered into; "
          "proposal_withdrawn_or_rejected = withdrawn, terminated or rejected; generic_possibility_only = only the "
          "standard list of things the holder MAY do (e.g. 'a merger, reorganization or take-private transaction'); "
          "none = nothing about acquiring the company (buying or selling shares in the market, board seats, a loan, "
          "an offering, buying a subsidiary or asset are none). price_per_share = the offered price per share as a plain "
          "number (null if not stated); price_unit says what it is per and the currency. proposal_date = the date of "
          "the proposal the filing is about.")


def item4_all():
    from edgar_13d_proposals import item4, KEY
    from edgar_13d import SUBJ
    out = []
    for root in ('data/news/edgar13d/docs', 'data/news/edgar13da/docs'):
        for f in sorted(glob.glob(f'{root}/*/*.parquet')):
            d = pd.read_parquet(f); d = d[d.status == 'ok']
            for acc, g in d.groupby('accession'):
                txt, fmt = item4(g)
                if len(txt.strip()) < 40: continue
                r = dict(id=acc, form=g.form.iloc[0], acceptance_utc=g.acceptance_utc.iloc[0], fmt=fmt, hit=bool(KEY.search(txt)), text=txt[:15000])
                idx = g[g.doc_type == 'INDEX']
                if len(idx):
                    for name, role, cik in SUBJ.findall(idx.iloc[0].html.decode('utf8', 'replace')):
                        if role == 'Subject': r['subject'] = name; break
                out.append(r)
    return pd.DataFrame(out)


def cmd_build(a):
    A = item4_all()
    hits, miss = A[A.hit], A[~A.hit]
    s = miss.sample(min(a.n_miss, len(miss)), random_state=7)
    X = pd.concat([hits, s]).reset_index(drop=True)
    X['n_pop_miss'] = len(miss)
    X.to_parquet(INP, index=False)
    print(f'{len(A)} filings with an item 4: {len(hits)} keyword hits, {len(miss)} misses -> input {len(X)} '
          f'({len(hits)} hits + {len(s)} sampled misses), median {X.text.str.len().median():.0f} chars')


def cmd_build_rest(a):
    """§29d follow-up: every remaining filing with an item 4 (the misses not in the first sample) → llm_input_rest.parquet."""
    A = item4_all(); done = set(pd.read_parquet(INP).id)
    R = A[~A.id.isin(done)].reset_index(drop=True); R['n_pop_miss'] = np.nan
    R.to_parquet(INP.replace('.parquet', '_rest.parquet'), index=False)
    print(f'{len(R)} filings not yet labelled ({R.hit.sum()} keyword hits)')


def params(r):
    from pr_llm_haiku_batch import MODEL
    return dict(model=MODEL, max_tokens=400, thinking={'type': 'disabled'},
                system=[{'type': 'text', 'text': SYSTEM, 'cache_control': {'type': 'ephemeral'}}],
                output_config={'effort': 'low', 'format': {'type': 'json_schema', 'schema': SCHEMA}},
                messages=[{'role': 'user', 'content': f"Form {r.form}, issuer: {getattr(r, 'subject', '') or 'not given'}\n\nItem 4:\n{r.text}"}])


def cmd_count(a):
    from pr_llm_haiku_batch import client, PRICE_IN, PRICE_OUT
    d = pd.read_parquet(a.inp); s = d.sample(min(40, len(d)), random_state=1); c = client(); n = []
    for r in s.itertuples():
        p = params(r)
        n.append(c.messages.count_tokens(model=p['model'], system=p['system'], messages=p['messages'],
                                         output_config={'format': p['output_config']['format']}).input_tokens)
    tin, tout = np.mean(n) * len(d), 120 * len(d)
    print(f'{len(d)} requests: input ~{tin / 1e6:.2f}M, output ~{tout / 1e6:.2f}M -> ~${tin / 1e6 * PRICE_IN + tout / 1e6 * PRICE_OUT:.2f} (batch, uncached)')


def cmd_submit(a):
    from anthropic.types.messages.batch_create_params import Request
    from pr_llm_haiku_batch import client, load_state, save_state
    d = pd.read_parquet(a.inp); os.makedirs(a.out, exist_ok=True); st = load_state(a.out); c = client()
    if st: print('already submitted'); return
    b = c.messages.batches.create(requests=[Request(custom_id=str(r.id), params=params(r)) for r in d.itertuples()])
    save_state(a.out, [dict(k=0, batch_id=b.id, n=len(d), submitted=time.strftime('%Y-%m-%d %H:%M:%S'))])
    print(f'{len(d)} requests -> {b.id}')


def cmd_status(a):
    from pr_llm_haiku_batch import cmd_status as cs
    cs(a)


def cmd_collect(a):
    from pr_llm_haiku_batch import client, load_state, PRICE_IN, PRICE_OUT
    c = client(); rows = []; n_in = n_c = n_out = 0
    for b in load_state(a.out):
        for res in c.messages.batches.results(b['batch_id']):
            row = dict(id=res.custom_id, result=res.result.type)
            if res.result.type == 'succeeded':
                m = res.result.message; txt = next((bl.text for bl in m.content if bl.type == 'text'), '')
                try: row.update(json.loads(txt))
                except ValueError: pass
                n_in += m.usage.input_tokens; n_c += getattr(m.usage, 'cache_read_input_tokens', 0) or 0; n_out += m.usage.output_tokens
            rows.append(row)
    r = pd.DataFrame(rows); r.to_parquet(f'{a.out}/labels.parquet', index=False)
    print(f'{len(r)} results {r.result.value_counts().to_dict()}; cost ≈ ${n_in / 1e6 * PRICE_IN + n_c / 1e6 * PRICE_IN * 0.1 + n_out / 1e6 * PRICE_OUT:.2f}')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('cmd'); ap.add_argument('--n-miss', type=int, default=1500); ap.add_argument('--inp', default=INP); ap.add_argument('--out', default=OUT)
    a = ap.parse_args(); globals()['cmd_' + a.cmd](a)
