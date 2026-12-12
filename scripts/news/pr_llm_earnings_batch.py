#!/usr/bin/env python3
r"""News — the EARNINGS facts, a second Claude Haiku 5.5 pass (user 2026-11-29: "look for acceleration. If a stock has a
sharp increase in either sales or earnings in the latest quarter that could be a positive surprise").

Input: the releases the first pass labelled earnings_results / guidance_or_preliminary_results, every liquidity tier
(the masked texts of full_input.parquet + full_input_liquid.parquet). FACTS ONLY, as the release states them: the
period, revenue / net income / diluted EPS for the period and the same period a year earlier, the growth the release
states, gross margin, guidance. Acceleration is computed later (pr_earnings_tape.py) against the same company's
previous release — nothing here is judged. Batch API, thinking off, the system prompt cached.

Runs in ~/venvs/vllm (anthropic SDK):
    cd research && PY=~/venvs/vllm/bin/python
    $PY scripts/news/pr_llm_earnings_batch.py submit  > logs/news_pr_llm_earnings_submit.log 2>&1
    $PY scripts/news/pr_llm_earnings_batch.py status
    $PY scripts/news/pr_llm_earnings_batch.py collect > logs/news_pr_llm_earnings_collect.log 2>&1
"""
import argparse, json, os, time
import numpy as np, pandas as pd

MODEL = 'claude-haiku-5-5'
OUT = 'data/news/pr_llm/earnings_haiku55'
PRICE_IN, PRICE_OUT = 0.05, 0.25
TYPES = ['earnings_results', 'guidance_or_preliminary_results']
NUM = {'type': ['number', 'null']}
SCHEMA = {
    'type': 'object', 'additionalProperties': False,
    'properties': {
        'period_in_own_words': {'type': 'string', 'description': 'at most 40 characters, e.g. "Q3 2026" or "fiscal year 2026"'},
        'period_type': {'type': 'string', 'enum': ['quarter', 'half_year', 'full_year', 'nine_months', 'preliminary_quarter',
                                                    'preliminary_full_year', 'no_results']},
        'currency': {'type': 'string', 'description': 'ISO code of the amounts, e.g. USD, CNY, EUR'},
        'revenue': NUM, 'revenue_year_ago': NUM, 'revenue_growth_pct_stated': NUM,
        'net_income': NUM, 'net_income_year_ago': NUM,
        'eps_diluted': NUM, 'eps_diluted_year_ago': NUM,
        'gross_margin_pct': NUM, 'gross_margin_pct_year_ago': NUM,
        'guidance': {'type': 'string', 'enum': ['none', 'initiated', 'raised', 'maintained', 'lowered', 'withdrawn']},
        'guidance_revenue_low': NUM, 'guidance_revenue_high': NUM,
        'record_revenue_claimed': {'type': 'boolean'},
    },
}
SCHEMA['required'] = list(SCHEMA['properties'])
SYSTEM = ("You extract the reported financial results from a company's earnings or preliminary-results press release. "
          "The company is masked as 'the Company' (ticker XYZ). Report only numbers the text states, never estimate. "
          "Use the MAIN period the release reports (the latest quarter if it reports a quarter and a year; otherwise the "
          "period it reports). Amounts are plain numbers in the release's currency (\"$18.2 million\" -> 18200000; "
          "\"RMB 1.2 billion\" -> 1200000000 with currency CNY); a loss is negative (net loss of $3 million -> -3000000). "
          "Year-ago values are the same period one year earlier as stated in the text (null if not stated). "
          "revenue_growth_pct_stated: the year-over-year revenue growth in percent if the text states it (\"up 45%\" -> 45, "
          "\"decreased 10%\" -> -10), else null. eps_diluted per share (basic only if diluted is not given). gross margin "
          "in percent. guidance: how the release changes the company's outlook (none if it gives none). "
          "record_revenue_claimed: the text calls the revenue a record.")


def client():
    import anthropic
    return anthropic.Anthropic()


TAPE_EV = ('data/news/pr_study/llm_tape_events.parquet', 'data/news/pr_study/llm_tape_events_20_100.parquet',
           'data/news/pr_study/llm_tape_events_100plus.parquet')
INPUTS = ('data/news/pr_llm/full_input.parquet', 'data/news/pr_llm/full_input_liquid.parquet')


def inputs():
    ids = []
    for f in TAPE_EV:
        e = pd.read_parquet(f, columns=['id', 'event']); ids += e[e.event.isin(TYPES)].id.astype(str).tolist()
    ids = set(ids)
    x = pd.concat([pd.read_parquet(f, columns=['id', 'ticker', 'day', 'title', 'text']) for f in
                   INPUTS])
    x['id'] = x.id.astype(str)
    x = x[x.id.isin(ids)].drop_duplicates('id')
    # cost (user's credit, 2026-11-29): only tickers with at least one TRADEABLE earnings release (\$5k within 60 s) — all
    # their earnings releases kept, the earlier ones give the acceleration; text capped at 12,000 characters
    ev = pd.concat([pd.read_parquet(f, columns=['ticker', 'event', 'w_5', 'f_5', 'f_1800']) for f in TAPE_EV])
    tick = set(ev[ev.event.isin(TYPES) & (ev.w_5 <= 60) & ev.f_5.gt(0) & ev.f_1800.gt(0)].ticker)
    x = x[x.ticker.isin(tick)].copy(); x['text'] = x.text.str.slice(0, 12000)
    return x.reset_index(drop=True)


def params(r):
    return dict(model=MODEL, max_tokens=800, thinking={'type': 'disabled'},
                system=[{'type': 'text', 'text': SYSTEM, 'cache_control': {'type': 'ephemeral'}}],
                output_config={'effort': 'low', 'format': {'type': 'json_schema', 'schema': SCHEMA}},
                messages=[{'role': 'user', 'content': f'Headline: {r.title}\n\nRelease text:\n{r.text}'}])


def state():
    f = os.path.join(OUT, 'batches.json')
    return json.load(open(f)) if os.path.exists(f) else []


def main():
    global OUT, TAPE_EV, INPUTS
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['submit', 'status', 'collect'])
    # §36 (2026-12-13): --nw = the NewsWare history (its own tape events, inputs and output dir)
    ap.add_argument('--nw', action='store_true'); a = ap.parse_args()
    if a.nw:
        OUT = 'data/news/pr_llm/nw_earnings_haiku55'
        TAPE_EV = tuple(f.replace('data/news/pr_study/', 'data/news/pr_study_nw/') for f in TAPE_EV)
        INPUTS = ('data/news/pr_llm/nw_full_input.parquet', 'data/news/pr_llm/nw_full_input_liquid.parquet')
    os.makedirs(OUT, exist_ok=True); c = client(); st = state()
    if a.cmd == 'submit':
        from anthropic.types.messages.batch_create_params import Request
        d = inputs(); print(f'{len(d)} earnings / preliminary releases', flush=True)
        have = {b['k'] for b in st}
        for k, s in enumerate(range(0, len(d), 5000)):
            if k in have: continue
            ch = d.iloc[s:s + 5000]
            b = c.messages.batches.create(requests=[Request(custom_id=str(r.id), params=params(r)) for r in ch.itertuples()])
            st.append(dict(k=k, batch_id=b.id, n=len(ch), submitted=time.strftime('%Y-%m-%d %H:%M:%S')))
            json.dump(st, open(os.path.join(OUT, 'batches.json'), 'w'), indent=1)
            print(f'chunk {k}: {len(ch)} -> {b.id}', flush=True)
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
                    try: row.update(json.loads(txt))
                    except ValueError: pass
                    row.update(stop_reason=m.stop_reason); n_in += m.usage.input_tokens; n_out += m.usage.output_tokens
                rows.append(row)
        R = pd.DataFrame(rows); R.to_parquet(os.path.join(OUT, 'facts.parquet'), index=False)
        print(f'{len(R)} results {R.result.value_counts().to_dict()} -> {OUT}/facts.parquet; input {n_in:,} output {n_out:,} '
              f'tokens -> ${n_in / 1e6 * PRICE_IN + n_out / 1e6 * PRICE_OUT:.2f} (+ cache reads)')


if __name__ == '__main__':
    main()
