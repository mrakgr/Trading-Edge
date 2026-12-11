#!/usr/bin/env python3
r"""§31 — take-private / acquisition PROPOSALS in 8-K and 6-K filings (user 2026-12-11: after §29e, "let's do this work":
the same unsolicited offers a company reports itself — "received a preliminary non-binding proposal", typical of Chinese
ADR take-privates in a 6-K). §28i's buyout test mixed these with signed mergers (always on the wire first).
Input: every v3-labelled 8-K / 6-K / 424B with the_company_is_being_acquired as its event or a further event (3,611),
the filing text of edgar_llm_input (masked, ≤ 18,000 chars). Labelled with §29d's 13D prompt adapted to a company's own
report (Haiku 5.5 batch, same schema: new_proposal / revised_proposal / recount / signed / withdrawn / generic / none,
whole-company, the price and unit, the proposal date).
    cd research && python3 scripts/news/edgar_proposal_8k.py build
    PY=~/venvs/vllm/bin/python; $PY scripts/news/edgar_proposal_8k.py count | submit | status | collect
"""
import glob, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd
import edgar_13d_llm as M

INP, OUT = 'data/news/edgar_llm/proposal_8k_input.parquet', 'data/news/edgar_llm/proposal_8k_haiku55'
M.SYSTEM = ("You read an SEC current report (Form 8-K or 6-K, with any press-release exhibits) of a listed company; the "
            "company is masked as 'the Company'. Decide whether it discloses an offer to ACQUIRE THE COMPANY (all of its shares, "
            "or all shares the offeror does not already own: a take-private, going-private, merger or buyout proposal). Report "
            "only what the text states. acquisition_proposal: new_proposal = the filing discloses a proposal / offer / "
            "indication of interest / proposal letter RECEIVED recently and not yet agreed (not one the filing says was "
            "disclosed before); revised_proposal = an increased or changed price or terms of an earlier proposal; "
            "recount_of_earlier_proposal = only repeats a proposal reported before (e.g. a special committee formed for it); "
            "signed_definitive_agreement = a merger or purchase agreement was entered into, completed or voted on; "
            "proposal_withdrawn_or_rejected = withdrawn, terminated or rejected; generic_possibility_only = only a strategic "
            "review or the possibility of a sale; none = nothing about acquiring the Company (the Company buying a business is "
            "none). whole_company = the offer is for the Company itself. proposer: reporting_person = an existing holder, "
            "insider or management; third_party = anyone else. price_per_share = the offered price per share as a plain number "
            "(null if not stated); price_unit says what it is per and the currency. proposal_date = the date of the proposal.")


def params(r):
    from pr_llm_haiku_batch import MODEL
    return dict(model=MODEL, max_tokens=400, thinking={'type': 'disabled'},
                system=[{'type': 'text', 'text': M.SYSTEM, 'cache_control': {'type': 'ephemeral'}}],
                output_config={'effort': 'low', 'format': {'type': 'json_schema', 'schema': M.SCHEMA}},
                messages=[{'role': 'user', 'content': f"Form {r.form}\n\nFiling text:\n{r.text}"}])


M.params = params


def build(a):
    L = pd.concat(pd.read_parquet(f, columns=['id', 'event_type', 'other_event_types']) for d in
                  ['data/news/edgar_llm/haiku55_2024_25v3', 'data/news/edgar_llm/haiku55_2026v3'] for f in sorted(glob.glob(f'{d}/part_*.parquet')))
    m = (L.event_type == 'the_company_is_being_acquired') | L.other_event_types.fillna('').str.contains('the_company_is_being_acquired')
    ids = set(L[m].id)
    I = pd.concat(pd.read_parquet(f) for f in ['data/news/edgar_llm/input_2024_25v2.parquet', 'data/news/edgar_llm/input_2026v2.parquet'])
    X = I[I.id.isin(ids)].copy()
    X['subject'] = 'the Company (masked)'
    X['text'] = X.title.fillna('') + '\n\n' + X.text
    X[['id', 'cik', 'form', 'acceptance_utc', 'subject', 'text']].to_parquet(INP, index=False)
    print(f'{len(X)} filings → {INP} ({X.form.value_counts().to_dict()})')


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument('cmd'); ap.add_argument('--inp', default=INP); ap.add_argument('--out', default=OUT)
    a = ap.parse_args()
    if a.cmd == 'build': build(a)
    else: getattr(M, 'cmd_' + a.cmd)(a)
