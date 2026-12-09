#!/usr/bin/env python3
"""News — the LIVE classifier vs the batch labels (2026-12-09). `pick`: a fixed sample of releases with Haiku batch labels
(full_haiku55*), stratified (offerings, reverse splits, contracts, earnings, random), with research's own masked title and
text as the input — written for TradingEdge.Oms/probe/news_classifier_check.fsx, which runs the OMS's classifier on them.
`compare`: its answers against the batch labels, field by field, the rule fields (post()) included.
    cd research && python3 scripts/news/pr_llm_live_check.py pick --out data/news/pr_llm/live_check_in.jsonl
    cd research && python3 scripts/news/pr_llm_live_check.py compare --inp data/news/pr_llm/live_check_in.jsonl --ans data/news/pr_llm/live_check_out.jsonl
"""
import argparse, glob, json
import numpy as np, pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument('cmd', choices=['pick', 'compare'])
ap.add_argument('--out', default='data/news/pr_llm/live_check_in.jsonl')
ap.add_argument('--inp', default='data/news/pr_llm/live_check_in.jsonl')
ap.add_argument('--ans', default='data/news/pr_llm/live_check_out.jsonl')
a = ap.parse_args()
NUMS = ['offering_gross_proceeds_usd', 'offering_price_per_share_usd', 'offering_shares', 'warrants_offered',
        'warrant_exercise_price_usd', 'warrant_zero_price_or_cashless_shares_per_warrant', 'additional_purchase_right_usd',
        'acquisition_price_per_share_usd', 'deal_or_contract_value_usd', 'reverse_split_ratio', 'revenue_quarter_usd', 'revenue_full_year_usd']
CATS = ['event_type', 'offering_kind', 'agreement_status', 'fda_action', 'trial_phase', 'trial_primary_endpoint',
        'counterparty_named', 'counterparty_is_large_well_known_company', 'revenue_or_guidance_quantified']
RULES = ['offering_kind_rule', 'zero_price_clause', 'zero_price_formula', 'zero_price_shares_per_warrant']


def labels():
    L = pd.concat([pd.read_parquet(f) for f in glob.glob('data/news/pr_llm/full_haiku55*/part_*.parquet')], ignore_index=True)
    return L[L.stop_reason == 'end_turn'].drop_duplicates('id')


if a.cmd == 'pick':
    L = labels()
    X = pd.concat([pd.read_parquet(f, columns=['id', 'ticker', 'title', 'text']) for f in
                   ('data/news/pr_llm/full_input.parquet', 'data/news/pr_llm/full_input_liquid.parquet')]).drop_duplicates('id')
    L = L.merge(X, on='id')
    rng = np.random.default_rng(20261209)
    take = lambda d, k: d.iloc[rng.choice(len(d), size=min(k, len(d)), replace=False)]
    parts = [take(L[L.event_type.isin(['offering_priced', 'offering_proposed', 'offering_closed'])], 15),
             take(L[L.event_type == 'reverse_split'], 8), take(L[L.event_type == 'contract_or_purchase_order'], 8),
             take(L[L.event_type == 'earnings_results'], 4)]
    used = set(pd.concat(parts).id)
    parts.append(take(L[~L.id.isin(used)], 15))
    S = pd.concat(parts)
    with open(a.out, 'w') as o:
        for r in S.itertuples(index=False):
            lab = {c: (None if (isinstance(getattr(r, c), float) and np.isnan(getattr(r, c))) else getattr(r, c)) for c in NUMS + CATS + RULES}
            lab = {k: (v.item() if hasattr(v, 'item') else v) for k, v in lab.items()}
            o.write(json.dumps(dict(id=int(r.id), ticker=r.ticker, title=r.title, text=r.text, label=lab), ensure_ascii=False) + '\n')
    print(f'{len(S)} releases -> {a.out}; batch event types {S.event_type.value_counts().to_dict()}')
else:
    I = {j['id']: j for j in map(json.loads, open(a.inp))}
    rows, tok_in, tok_out, cache_r, ms = [], 0, 0, 0, []
    for j in map(json.loads, open(a.ans)):
        lab, ans = I[j['id']]['label'], json.loads(j['json']) if j['json'] else {}
        tok_in += j['input_tokens']; tok_out += j['output_tokens']; cache_r += j['cache_read_tokens']; ms.append(j['ms'])
        r = {'id': j['id'], 'stop': j['stop_reason']}
        for c in CATS: r[c] = ans.get(c) == lab.get(c)
        for c in NUMS:
            x, y = ans.get(c), lab.get(c)
            r[c] = (x is None and y is None) or (x is not None and y is not None and abs(x - y) <= 0.01 * max(abs(y), 1e-9))
        for c, k in zip(RULES, ['kind', 'clause', 'formula', 'mult']):
            x, y = j['post'][k], lab.get(c)
            r[c] = (x == y) if c != 'zero_price_shares_per_warrant' else ((x is None and y is None) or (x is not None and y is not None and abs(x - y) < 1e-9))
        r['ev_live'], r['ev_batch'] = ans.get('event_type'), lab.get('event_type')
        rows.append(r)
    R = pd.DataFrame(rows)
    print(f"{len(R)} answers; stop reasons {R.stop.value_counts().to_dict()}; latency median {np.median(ms):.0f} ms, p90 {np.quantile(ms, 0.9):.0f} ms")
    print(f"tokens: input {tok_in:,} (cache reads {cache_r:,}), output {tok_out:,}")
    print('\nagreement with the batch label (numbers within 1 %):')
    for c in CATS + NUMS + RULES: print(f'  {c:52s} {R[c].mean():6.0%}')
    bad = R[~R.event_type]
    print(f'\nevent_type disagreements ({len(bad)}):'); print(bad[['id', 'ev_batch', 'ev_live']].to_string(index=False))
