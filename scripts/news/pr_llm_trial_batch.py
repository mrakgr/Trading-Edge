#!/usr/bin/env python3
r"""News — the TRIAL-READOUT facts, a third Claude Haiku 5.5 pass (user 2026-11-29: "see how much a successful phase 3 trial
could add in sales to the company and compare that to the market cap", after MRNA 2026-08-19).

Input: the phase-2 / phase-3 readouts and every release with a stated primary-endpoint outcome (first pass), all tiers
(masked texts of full_input.parquet + full_input_liquid.parquet). Two kinds of field, kept apart:
  STATED   what the release says — indication, therapeutic area, the market size / patient population IT states, pivotal
           or not, endpoint type, hazard ratio, p-value, plan to file, a large named partner, lead program
  ESTIMATE `peak_sales_estimate_usd`: the model's own estimate of the drug's peak annual sales in this indication — a
           JUDGEMENT (and the model may know later news about a recognisable drug); analysed separately from the facts
Batch API, thinking off, the system prompt cached.
    cd research && ~/venvs/vllm/bin/python scripts/news/pr_llm_trial_batch.py submit|status|collect
"""
import argparse, json, os, time
import pandas as pd

MODEL = 'claude-haiku-5-5'
OUT = 'data/news/pr_llm/trials_haiku55'
PRICE_IN, PRICE_OUT = 0.05, 0.25
NUM = {'type': ['number', 'null']}
SCHEMA = {
    'type': 'object', 'additionalProperties': False,
    'properties': {
        'indication_in_own_words': {'type': 'string', 'description': 'at most 60 characters'},
        'therapeutic_area': {'type': 'string', 'enum': ['oncology', 'neurology_psychiatry', 'cardiometabolic_obesity', 'immunology_inflammation',
                                                        'infectious_disease_vaccine', 'rare_genetic', 'ophthalmology', 'dermatology',
                                                        'respiratory', 'other']},
        'trial_phase': {'type': 'string', 'enum': ['phase_1', 'phase_2', 'phase_3', 'other', 'none']},
        'pivotal_or_registrational': {'type': 'boolean'},
        'primary_endpoint_outcome': {'type': 'string', 'enum': ['met', 'not_met', 'mixed', 'not_stated', 'no_results']},
        'endpoint_type': {'type': 'string', 'enum': ['overall_survival', 'progression_or_recurrence_free_survival', 'response_rate',
                                                     'symptom_or_function_score', 'biomarker_or_lab', 'safety_only', 'other']},
        'hazard_ratio': NUM, 'p_value': NUM,
        'plans_regulatory_filing': {'type': 'boolean'},
        'large_pharma_partner_named': {'type': 'boolean'},
        'is_lead_program': {'type': 'boolean', 'description': 'the release presents it as the company\'s lead or most advanced program'},
        'stated_market_size_usd': NUM, 'stated_patient_population': NUM,
        'stated_peak_sales_usd': NUM,
        'company_has_approved_products': {'type': 'boolean'},
        'peak_sales_estimate_usd': NUM,
    },
}
SCHEMA['required'] = list(SCHEMA['properties'])
SYSTEM = ("You read a drug or device company's press release about clinical trial results. The company is masked as "
          "'the Company' (ticker XYZ). Report the facts the text states — never guess them: stated_market_size_usd, "
          "stated_patient_population and stated_peak_sales_usd ONLY if the text gives a number (\"$5 billion market\" -> "
          "5000000000; \"affects 200,000 patients in the US\" -> 200000), else null. hazard_ratio and p_value as stated "
          "(null if not). pivotal_or_registrational: the text calls the trial pivotal, registrational or Phase 3 intended "
          "for approval. primary_endpoint_outcome: whether the primary endpoint was met as stated. "
          "large_pharma_partner_named: a large pharmaceutical company is named as partner or collaborator. "
          "company_has_approved_products: the text says the Company already markets approved products. "
          "The ONE judgement field: peak_sales_estimate_usd = your own estimate of this drug's peak annual worldwide sales "
          "in this indication if it is approved, from the disease and the result as described (null if it is not a drug "
          "or device that could be sold). Do not use any knowledge of how the Company's stock or the drug fared later.")
TYPES_EV = ['clinical_trial_results']


def client():
    import anthropic
    return anthropic.Anthropic()


def inputs():
    ids = []
    for f in ('data/news/pr_study/llm_tape_events.parquet', 'data/news/pr_study/llm_tape_events_20_100.parquet',
              'data/news/pr_study/llm_tape_events_100plus.parquet'):
        e = pd.read_parquet(f, columns=['id', 'event', 'trial_phase', 'trial_primary_endpoint'])
        c = e[(e.event.isin(TYPES_EV)) | e.trial_primary_endpoint.isin(['met', 'not_met'])]
        c = c[c.trial_phase.isin(['phase_2', 'phase_3']) | c.trial_primary_endpoint.isin(['met', 'not_met'])]
        ids += c.id.astype(str).tolist()
    ids = set(ids)
    x = pd.concat([pd.read_parquet(f, columns=['id', 'ticker', 'day', 'title', 'text']) for f in
                   ('data/news/pr_llm/full_input.parquet', 'data/news/pr_llm/full_input_liquid.parquet')])
    x['id'] = x.id.astype(str)
    x = x[x.id.isin(ids)].drop_duplicates('id').copy(); x['text'] = x.text.str.slice(0, 12000)
    return x.reset_index(drop=True)


def params(r):
    return dict(model=MODEL, max_tokens=600, thinking={'type': 'disabled'},
                system=[{'type': 'text', 'text': SYSTEM, 'cache_control': {'type': 'ephemeral'}}],
                output_config={'effort': 'low', 'format': {'type': 'json_schema', 'schema': SCHEMA}},
                messages=[{'role': 'user', 'content': f'Headline: {r.title}\n\nRelease text:\n{r.text}'}])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['submit', 'status', 'collect']); a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True); c = client()
    f = os.path.join(OUT, 'batches.json'); st = json.load(open(f)) if os.path.exists(f) else []
    if a.cmd == 'submit':
        from anthropic.types.messages.batch_create_params import Request
        if st: print('already submitted', st); return
        d = inputs(); print(f'{len(d)} trial releases', flush=True)
        b = c.messages.batches.create(requests=[Request(custom_id=str(r.id), params=params(r)) for r in d.itertuples()])
        st = [dict(k=0, batch_id=b.id, n=len(d), submitted=time.strftime('%Y-%m-%d %H:%M:%S'))]
        json.dump(st, open(f, 'w'), indent=1); print('->', b.id)
    elif a.cmd == 'status':
        for b in st:
            x = c.messages.batches.retrieve(b['batch_id']); rc = x.request_counts
            print(x.processing_status, 'processing', rc.processing, 'succeeded', rc.succeeded, 'errored', rc.errored)
    else:
        rows, n_in, n_out = [], 0, 0
        for b in st:
            for res in c.messages.batches.results(b['batch_id']):
                row = dict(id=res.custom_id, result=res.result.type)
                if res.result.type == 'succeeded':
                    m = res.result.message
                    txt = next((bl.text for bl in m.content if bl.type == 'text'), '')
                    try: row.update(json.loads(txt))
                    except ValueError: pass
                    n_in += m.usage.input_tokens; n_out += m.usage.output_tokens
                rows.append(row)
        R = pd.DataFrame(rows); R.to_parquet(os.path.join(OUT, 'facts.parquet'), index=False)
        print(f'{len(R)} results {R.result.value_counts().to_dict()}; ${n_in / 1e6 * PRICE_IN + n_out / 1e6 * PRICE_OUT:.2f} (+ cache reads)')


if __name__ == '__main__':
    main()
