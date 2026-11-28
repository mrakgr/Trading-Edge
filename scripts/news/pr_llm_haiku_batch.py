#!/usr/bin/env python3
"""News — LLM FACT EXTRACTION with Claude Haiku 5.5 through the Message Batches API (2026-11-28).

Same prompt, schema and rule-based post-processing as the local run (pr_llm_extract.py: SYSTEM, SCHEMA, post()), ONE call
per release (the category is the in-JSON event_type — the separate category pass was a fix for the 14B local model).
Why Haiku: the live system will call an API from the VPS, so the backtest labels should come from the model that labels
live (user 2026-11-28, after the RTX 5080 run crashed twice on GPU contention). Thinking off (facts, not reasoning),
effort low. Batch API = half price; Anthropic runs it, the PC can be off. Auth: the `ant auth login` profile.

Runs in ~/venvs/vllm (it has the anthropic SDK; no GPU is used):
    cd research && PY=~/venvs/vllm/bin/python
    $PY scripts/news/pr_llm_haiku_batch.py count  --inp data/news/pr_llm/full_input.parquet            # free: token estimate
    $PY scripts/news/pr_llm_haiku_batch.py submit --inp data/news/pr_llm/pilot_input.parquet --out data/news/pr_llm/pilot_haiku55
    $PY scripts/news/pr_llm_haiku_batch.py status --out data/news/pr_llm/pilot_haiku55
    $PY scripts/news/pr_llm_haiku_batch.py collect --inp data/news/pr_llm/pilot_input.parquet --out data/news/pr_llm/pilot_haiku55
<out>/batches.json records every submitted batch (submit skips the chunks already there, so it resumes); collect writes
<out>/part_NNNN.parquet per ended batch — the same columns as the local run's parts, plus stop_reason and usage.
"""
import argparse, copy, json, os, sys, time
import numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pr_llm_extract import SYSTEM, SCHEMA, post, user_msg

MODEL = 'claude-haiku-5-5'
# USD per MTok, Batch API, prompts <= 100k tokens (platform.claude.com pricing, read 2026-11-28)
PRICE_IN, PRICE_OUT = 0.05, 0.25


def claude_schema():
    """SCHEMA for the API's structured outputs: length / count limits go into the description (the API's JSON-schema
    subset may not take maxLength / maxItems), enums get an explicit type."""
    s = copy.deepcopy(SCHEMA)
    for k, v in s['properties'].items():
        if 'maxLength' in v: v['description'] = f"at most {v.pop('maxLength')} characters"
        if 'maxItems' in v: v['description'] = f"at most {v.pop('maxItems')} entries"
        if 'enum' in v: v['type'] = 'string'
        if 'items' in v and 'enum' in v['items']: v['items']['type'] = 'string'
    return s


def params(r, schema):
    # the fixed prefix (system 646 + schema 2,537 tokens of a 4,687 mean, counted 2026-11-28) is cached: reads at 0.1x
    return dict(model=MODEL, max_tokens=1500, thinking={'type': 'disabled'},
                system=[{'type': 'text', 'text': SYSTEM, 'cache_control': {'type': 'ephemeral'}}],
                output_config={'effort': 'low', 'format': {'type': 'json_schema', 'schema': schema}},
                messages=[{'role': 'user', 'content': user_msg(r)}])


def client():
    import anthropic
    return anthropic.Anthropic()


def load_state(out):
    f = os.path.join(out, 'batches.json')
    return json.load(open(f)) if os.path.exists(f) else []


def save_state(out, st):
    f = os.path.join(out, 'batches.json')
    json.dump(st, open(f + '.tmp', 'w'), indent=1); os.replace(f + '.tmp', f)


def cmd_count(a):
    """count_tokens on a random sample (free) -> the input estimate; output from the local run's mean (×1.3 tokenizer)."""
    d = pd.read_parquet(a.inp)
    s = d.sample(min(a.n, len(d)), random_state=1)
    c, sch, n = client(), claude_schema(), []
    for r in s.itertuples():
        p = params(r, sch)
        n.append(c.messages.count_tokens(model=p['model'], system=p['system'], messages=p['messages'],
                                         output_config={'format': p['output_config']['format']}).input_tokens)
    n = np.array(n)
    out_tok = 278 * 1.3
    tot_in, tot_out = n.mean() * len(d), out_tok * len(d)
    print(f'{len(s)} sampled: input tokens mean {n.mean():.0f}, median {np.median(n):.0f}, max {n.max()}')
    print(f'{len(d)} releases: input ~{tot_in / 1e6:.0f}M (\\${tot_in / 1e6 * PRICE_IN:.2f}), output ~{tot_out / 1e6:.0f}M '
          f'(\\${tot_out / 1e6 * PRICE_OUT:.2f}) -> ~\\${tot_in / 1e6 * PRICE_IN + tot_out / 1e6 * PRICE_OUT:.2f} at batch prices')


def cmd_submit(a):
    from anthropic.types.messages.batch_create_params import Request
    d = pd.read_parquet(a.inp)
    if a.limit: d = d.head(a.limit)
    os.makedirs(a.out, exist_ok=True)
    st, sch, c = load_state(a.out), claude_schema(), client()
    have = {b['k'] for b in st}
    chunks = [(k, d.iloc[s:s + a.per_batch]) for k, s in enumerate(range(0, len(d), a.per_batch))]
    for k, ch in chunks:
        if k in have: continue
        reqs = [Request(custom_id=str(r.id), params=params(r, sch)) for r in ch.itertuples()]
        b = c.messages.batches.create(requests=reqs)
        st.append(dict(k=k, batch_id=b.id, n=len(ch), first_id=str(ch.id.iloc[0]), submitted=time.strftime('%Y-%m-%d %H:%M:%S')))
        save_state(a.out, st)
        print(f'chunk {k:04d}: {len(ch)} requests -> {b.id}', flush=True)
    print(f'{len(st)} batches recorded in {a.out}/batches.json')


def cmd_status(a):
    c = client()
    for b in load_state(a.out):
        x = c.messages.batches.retrieve(b['batch_id'])
        rc = x.request_counts
        print(f"chunk {b['k']:04d} {b['batch_id']}: {x.processing_status}; processing {rc.processing}, succeeded "
              f"{rc.succeeded}, errored {rc.errored}, expired {rc.expired}, canceled {rc.canceled}")


def cmd_collect(a):
    d = pd.read_parquet(a.inp)
    d.index = d.id.astype(str)
    c = client()
    n_in = n_out = 0
    for b in load_state(a.out):
        f = os.path.join(a.out, f"part_{b['k']:04d}.parquet")
        if os.path.exists(f): continue
        x = c.messages.batches.retrieve(b['batch_id'])
        if x.processing_status != 'ended':
            print(f"chunk {b['k']:04d}: {x.processing_status} — not collected"); continue
        rows = []
        for res in c.messages.batches.results(b['batch_id']):
            row = dict(id=res.custom_id, result=res.result.type)
            if res.result.type == 'succeeded':
                m = res.result.message
                txt = next((bl.text for bl in m.content if bl.type == 'text'), '')
                try: j = json.loads(txt)
                except ValueError: j = {}
                row.update(raw=txt, stop_reason=m.stop_reason, n_prompt=m.usage.input_tokens, n_gen=m.usage.output_tokens,
                           **{k: (json.dumps(v) if isinstance(v, list) else v) for k, v in j.items()})
                n_in += m.usage.input_tokens; n_out += m.usage.output_tokens
            else:
                row['error'] = str(getattr(res.result, 'error', ''))[:300]
            rows.append(row)
        r = pd.DataFrame(rows)
        dd = d.loc[r.id].reset_index(drop=True)
        r['id'] = dd.id.values                                   # back to the input's id type
        for col in SCHEMA['properties']:
            if col not in r: r[col] = None
        r = post(r.reset_index(drop=True), dd)
        r.to_parquet(f + '.tmp', index=False); os.replace(f + '.tmp', f)
        print(f"chunk {b['k']:04d}: {len(r)} results {r.result.value_counts().to_dict()}, stop {r.get('stop_reason', pd.Series()).value_counts().to_dict()} -> {f}")
    if n_in:
        print(f'this collect: input {n_in:,} tokens, output {n_out:,} -> \\${n_in / 1e6 * PRICE_IN + n_out / 1e6 * PRICE_OUT:.2f} at batch prices')


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('count'); p.add_argument('--inp', required=True); p.add_argument('--n', type=int, default=200)
    p = sub.add_parser('submit'); p.add_argument('--inp', required=True); p.add_argument('--out', required=True)
    p.add_argument('--limit', type=int, default=0)
    p.add_argument('--per-batch', type=int, default=5000, help='requests per batch (a batch is capped at 256 MB)')
    p = sub.add_parser('status'); p.add_argument('--out', required=True)
    p = sub.add_parser('collect'); p.add_argument('--inp', required=True); p.add_argument('--out', required=True)
    a = ap.parse_args()
    dict(count=cmd_count, submit=cmd_submit, status=cmd_status, collect=cmd_collect)[a.cmd](a)


if __name__ == '__main__':
    main()
