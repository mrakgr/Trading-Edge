#!/usr/bin/env python3
"""News — LLM FACT EXTRACTION from press releases with a local open model on vLLM (2026-11-28).

Runs in the vLLM environment (~/venvs/vllm), NOT ~/.venv:
    cd research && ~/venvs/vllm/bin/python scripts/news/pr_llm_extract.py --inp data/news/pr_llm/pilot_input.parquet \
        --out data/news/pr_llm/pilot_qwen3_14b_awq.parquet > logs/news_pr_llm_extract_pilot.log 2>&1

FACTS ONLY — the model states what the text says (event type, amounts, offering and warrant terms, counterparty, binding
or not, FDA / trial outcome as stated); it is never asked whether the news is good or what the stock will do. The text is
masked (company → "the Company", ticker → XYZ) by pr_llm_sample.py. Model: Qwen3-14B-AWQ (released 2025-04, before the
data window 2025-11-24 → — it cannot know how these releases played out). Greedy decoding (temperature 0), thinking off,
output constrained to the JSON schema below (vLLM structured outputs), so every answer parses.
"""
import argparse, json, os, sys, time
import numpy as np, pandas as pd

EVENTS = ['offering_proposed', 'offering_priced', 'offering_closed', 'atm_or_equity_line', 'warrant_inducement_or_exercise',
          'debt_or_convertible_financing', 'the_company_is_being_acquired', 'the_company_acquires_a_business_or_asset', 'merger_or_spac_combination',
          'contract_or_purchase_order', 'partnership_or_collaboration', 'fda_or_regulatory_decision', 'clinical_trial_results',
          'product_launch_or_milestone', 'earnings_results', 'guidance_or_preliminary_results', 'leadership_change',
          'reverse_split', 'listing_compliance_or_delisting_notice', 'crypto_or_digital_asset_treasury', 'share_buyback',
          'dividend', 'legal_or_investigation', 'conference_or_presentation', 'shareholder_letter_or_corporate_update',
          # v2 2026-11-28 — missing categories the pilot forced into wrong labels (6 of 40 hand-checked were earnings DATES)
          'earnings_date_or_call_announcement', 'insider_or_officer_share_purchase', 'restructuring_or_cost_cuts',
          'expansion_or_new_location', 'equity_grants_or_compensation', 'other']
# 2026-11-28 smoke tests: a STRING-with-pattern number makes xgrammar return null for every value (it cannot match the
# pattern) — plain numbers are used. The "000000…" digit loops seen first happened with whitespace allowed (backend auto);
# with xgrammar + disable_any_whitespace they are watched for via finish_reason = length.
NUM = {'type': ['number', 'null']}
SCHEMA = {
    'type': 'object', 'additionalProperties': False,
    'properties': {
        # ORDER MATTERS (the model writes top to bottom): describe first, then the facts, the labels LAST — with the
        # label first, WFF's registered direct came out as atm_or_equity_line (2026-11-28)
        'summary': {'type': 'string', 'maxLength': 160},
        # v2: a FREE-TEXT label first — with only the enum, a label the model wanted but the list lacked was forced onto
        # an unrelated entry (a store opening → the_company_is_being_acquired, a CFO change → crypto treasury)
        'topic_in_own_words': {'type': 'string', 'maxLength': 60},
        # offerings
        'offering_gross_proceeds_usd': NUM, 'offering_price_per_share_usd': NUM, 'offering_shares': NUM,
        'warrants_offered': NUM, 'warrant_exercise_price_usd': NUM,
        'warrant_zero_price_or_cashless_shares_per_warrant': NUM,
        'additional_purchase_right_usd': NUM,
        'offering_in_own_words': {'type': 'string', 'maxLength': 50},
        'offering_kind': {'enum': ['no_offering', 'registered_direct', 'underwritten_public_offering', 'private_placement',
                                   'at_the_market_program', 'equity_line_of_credit', 'warrant_inducement',
                                   'convertible_notes_or_debt', 'other_offering']},
        # deals and contracts
        'acquisition_price_per_share_usd': NUM, 'deal_or_contract_value_usd': NUM,
        'counterparty_named': {'type': 'boolean'}, 'counterparty_is_large_well_known_company': {'type': 'boolean'},
        'agreement_status': {'enum': ['not_applicable', 'definitive_or_signed', 'non_binding_loi_mou_or_term_sheet',
                                      'completed_or_closed', 'unspecified']},
        # regulatory / clinical
        'fda_action': {'enum': ['none', 'approval', 'complete_response_or_rejection', 'clearance_510k',
                                'designation_fast_track_orphan_breakthrough', 'ind_clearance', 'other']},
        'trial_phase': {'enum': ['none', 'preclinical', 'phase_1', 'phase_2', 'phase_3', 'other']},
        'trial_primary_endpoint': {'enum': ['none', 'met', 'not_met', 'not_stated']},
        # numbers
        'reverse_split_ratio': NUM,
        'revenue_or_guidance_quantified': {'type': 'boolean'},
        # v5: quarterly and annual apart (v4's single field — Haiku and Qwen picked different periods)
        'revenue_quarter_usd': NUM, 'revenue_full_year_usd': NUM,
        'event_type': {'enum': EVENTS},
        'other_event_types': {'type': 'array', 'items': {'enum': EVENTS}, 'maxItems': 3},
    },
}
SCHEMA['required'] = list(SCHEMA['properties'])

SYSTEM = ("You extract facts from corporate press releases. The issuing company is masked as 'the Company' and its "
          "ticker as XYZ. Report only what the text explicitly states — never guess, never judge whether the news is "
          "good or bad, never predict prices. Amounts are plain US-dollar numbers (\"$18 million\" -> 18000000); use "
          "null when a value is not stated. event_type is the release's main subject; other_event_types lists any "
          "further subjects. For warrants with a zero-price or alternative cashless exercise that yields a fixed number "
          "of shares per warrant, give that number — only when the text explicitly describes such a zero-price or "
          "alternative cashless exercise; otherwise null, and pre-funded warrants never count. A reverse split of 1-for-20 has ratio 20. "
          "counterparty_is_large_well_known_company is true only for a widely known large company or government "
          "agency named in the text; unnamed 'institutional investors' are not a named counterparty. "
          "offering_priced = the price and size are set (a definitive or securities purchase agreement, or 'pricing of'); "
          "offering_proposed = launched or proposed without a price; offering_closed = the release reports the closing. "
          "acquisition_price_per_share_usd is only for the Company itself being acquired. other_event_types is empty "
          "unless the release clearly has another subject; never repeat an entry. "
          "the_company_acquires_a_business_or_asset = the Company buys or agrees to buy another company, business or "
          "asset; the_company_is_being_acquired = another party buys the Company; merger_or_spac_combination = a merger "
          "of equals or a SPAC business combination. offering_kind is no_offering unless the release is about the Company "
          "selling its own securities; equity_line_of_credit only for an equity line / standby equity purchase agreement. "
          "topic_in_own_words and offering_in_own_words: a few words of your own, written before choosing the labels "
          "('none' when there is no offering). An announcement of WHEN results will be reported is "
          "earnings_date_or_call_announcement, not earnings_results. summary: one short factual sentence.")


CLS_SYSTEM = ("Classify a corporate press release into exactly one category by its main subject. Categories: "
              + ', '.join(EVENTS) + ". Answer with the category name only. Hiring or departure of an executive or "
              "director is leadership_change; an officer or insider buying shares is insider_or_officer_share_purchase; "
              "a date for upcoming results is earnings_date_or_call_announcement.")


def user_msg(r):
    return f"Headline: {r.title}\n\nRelease text:\n{r.text}"


def _loads(t):
    try: return json.loads(t)
    except ValueError: return {}


def run(llm, d, a):
    """One batch: the JSON pass, the category pass, the post-processing. Returns (res, stats)."""
    from vllm import SamplingParams
    from vllm.sampling_params import StructuredOutputsParams
    d = d.reset_index(drop=True).copy()
    sp = SamplingParams(temperature=0.0, max_tokens=600, structured_outputs=StructuredOutputsParams(json=SCHEMA))
    # cap the release text by TOKENS (2026-11-28: an 18k-character table-heavy release came to > 8,192 tokens)
    tok = llm.get_tokenizer()
    cut = []
    for i, t in enumerate(d.text):
        ids = tok.encode(t, add_special_tokens=False)
        cut.append(len(ids) > a.max_text_tokens)
        if cut[-1]: d.iat[i, d.columns.get_loc('text')] = tok.decode(ids[:a.max_text_tokens])
    d['text_cut'] = cut
    msgs = [[{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': user_msg(r)}] for r in d.itertuples()]
    t1 = time.time()
    outs = llm.chat(msgs, sp, chat_template_kwargs={'enable_thinking': False}, use_tqdm=False)
    # v3 2026-11-28: the EVENT TYPE from a second, short call restricted to one category name (vLLM `choice`). In v2 the
    # model's own words were right ("Hiring of a new Chief Scientific Officer") while the enum inside the JSON was not
    # (the_company_acquires_a_business_or_asset) — choosing from a long enum inside the JSON grammar is what fails.
    firsts = [_loads(o.outputs[0].text) for o in outs]          # a truncated answer must not kill a long run
    cls_msgs = [[{'role': 'system', 'content': CLS_SYSTEM},
                 {'role': 'user', 'content': f"Headline: {r.title}\nTopic: {j.get('topic_in_own_words', '')}\n"
                                             f"Summary: {j.get('summary', '')}\nCategory:"}]
                for r, j in zip(d.itertuples(), firsts)]
    t_json = time.time() - t1
    # v4: the category call FREE first, the `choice` grammar only for answers that are not a category name — v3 with
    # `choice` on every request ran 0.70 releases/s against 2.0 without it
    t2 = time.time()
    free = llm.chat(cls_msgs, SamplingParams(temperature=0.0, max_tokens=16), chat_template_kwargs={'enable_thinking': False},
                    use_tqdm=False)
    labels = [o.outputs[0].text.strip().strip('"\'`.').strip() for o in free]
    redo = [i for i, x in enumerate(labels) if x not in EVENTS]
    if redo:
        fixed = llm.chat([cls_msgs[i] for i in redo],
                         SamplingParams(temperature=0.0, max_tokens=20, structured_outputs=StructuredOutputsParams(choice=EVENTS)),
                         chat_template_kwargs={'enable_thinking': False}, use_tqdm=False)
        for i, o in zip(redo, fixed): labels[i] = o.outputs[0].text.strip()
    t_cls = time.time() - t2
    t_run = time.time() - t1
    rows, n_in, n_out, bad = [], 0, 0, 0
    for r, o, cls_out in zip(d.itertuples(), outs, labels):
        txt = o.outputs[0].text
        n_in += len(o.prompt_token_ids); n_out += len(o.outputs[0].token_ids)
        try: j = json.loads(txt)
        except ValueError: j, bad = {}, bad + 1
        j['event_type_json'] = j.pop('event_type', None)                  # the in-JSON label, kept for comparison
        j['event_type'] = cls_out
        rows.append(dict(id=r.id, text_cut=r.text_cut, raw=txt, finish=o.outputs[0].finish_reason, n_prompt=len(o.prompt_token_ids),
                         n_gen=len(o.outputs[0].token_ids), **{k: (json.dumps(v) if isinstance(v, list) else v) for k, v in j.items()}))
    res = pd.DataFrame(rows)
    post(res, d)
    return res, dict(n=len(d), t_run=t_run, n_in=n_in, n_out=n_out, bad=bad, t_json=t_json, t_cls=t_cls, redo=len(redo))


def post(res, d):
    """The rule-based fields over the model's answers (shared with pr_llm_haiku_batch.py); d = the inputs, same order."""
    # the OFFERING KIND by keyword over the model's own words + the headline (the enum inside the JSON said
    # equity_line_of_credit for 56 of 100 offerings in v2 while its own words said "public offering")
    hay = (res.get('offering_in_own_words', '').fillna('') + ' | ' + d.title.reset_index(drop=True).fillna('')).str.lower()
    res['offering_kind_rule'] = np.select(
        [hay.str.contains('registered direct'), hay.str.contains('at-the-market|at the market|\\batm\\b') & ~hay.str.contains('priced at'),
         hay.str.contains('equity line|standby equity|equity purchase agreement'), hay.str.contains('private placement|pipe\\b'),
         hay.str.contains('warrant inducement|inducement'), hay.str.contains('convertible|notes offering|senior notes|debentures'),
         hay.str.contains('public offering|underwritten|offering')],
        ['registered_direct', 'at_the_market_program', 'equity_line_of_credit', 'private_placement', 'warrant_inducement',
         'convertible_notes_or_debt', 'underwritten_public_offering'], 'no_offering')
    # the ZERO-PRICE MULTIPLIER only where the text describes such an exercise (v2: 12 values given, 4 real)
    zr = d.text.reset_index(drop=True).str.contains(r'(?i)zero[- ](?:cash|price|exercise[- ]price)[- ]exercise|alternative cashless')
    res['zero_price_clause'] = zr.values
    # a zero-price exercise whose share count is a FORMULA (MI 2026-03-10: "pursuant to the formula defined in the
    # warrants") — no fixed multiplier to extract, and just as dilutive
    res['zero_price_formula'] = (zr & d.text.reset_index(drop=True).str.contains(
        r'(?i)zero[- ](?:cash|price)[^.]{0,200}formula|formula[^.]{0,200}zero[- ](?:cash|price)')).values
    # … and only a plausible multiplier (v3 kept BMGL's "6,000,000" — a warrant count): 1 < m <= 100
    mult = res.warrant_zero_price_or_cashless_shares_per_warrant
    res['zero_price_shares_per_warrant'] = mult.where(zr.values & (mult > 1) & (mult <= 100))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--inp', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--model', default='Qwen/Qwen3-14B-AWQ')
    ap.add_argument('--max-model-len', type=int, default=8192)
    ap.add_argument('--gpu-mem', type=float, default=0.90)
    # 2026-11-28 on the RTX 5080 (16 GB, ~1.4 GB taken by Windows): at 0.80 the KV cache got 0.93 GB < the 1.25 GB one
    # 8k-token request needs. A fixed KV budget + an FP8 KV cache (half the bytes per token) fits ~30k tokens in flight.
    ap.add_argument('--kv-gb', type=float, default=2.5)
    ap.add_argument('--kv-dtype', default='fp8')
    ap.add_argument('--max-seqs', type=int, default=48)
    ap.add_argument('--chunk', type=int, default=0, help='write <out>/part_NNNN.parquet every N releases; done parts are skipped')
    ap.add_argument('--max-hours', type=float, default=0, help='stop cleanly after the chunk that crosses this many hours')
    ap.add_argument('--text-only', action='store_true', help='multimodal checkpoints (Qwen3.5): no images, skip the vision encoder')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--max-text-tokens', type=int, default=6500)
    a = ap.parse_args()
    from vllm import LLM, SamplingParams
    from vllm.sampling_params import StructuredOutputsParams
    d = pd.read_parquet(a.inp)
    if a.limit: d = d.head(a.limit)
    t0 = time.time()
    llm = LLM(model=a.model, max_model_len=a.max_model_len, gpu_memory_utilization=a.gpu_mem, enable_prefix_caching=True,
              kv_cache_memory_bytes=int(a.kv_gb * 2 ** 30), kv_cache_dtype=a.kv_dtype, max_num_seqs=a.max_seqs,
              # whitespace is an ENGINE setting: per request (whitespace_pattern / disable_any_whitespace in the params)
              # it was ignored, and a release could spend its 600 tokens on blanks (2026-11-28)
              structured_outputs_config={'backend': 'xgrammar', 'disable_any_whitespace': True},
              **({'limit_mm_per_prompt': {'image': 0, 'video': 0}} if a.text_only else {}))
    t_load = time.time() - t0
    if not a.chunk:
        res, st = run(llm, d, a)
        os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
        res.to_parquet(a.out, index=False)
        report(a, t_load, st, res)
        return
    # CHUNKED (the full runs, 2026-11-28): <out>/part_NNNN.parquet per chunk, written atomically; a done part is skipped,
    # so a stopped run resumes; --max-hours stops cleanly after the chunk that crosses it
    os.makedirs(a.out, exist_ok=True)
    parts = [(k, d.iloc[s:s + a.chunk]) for k, s in enumerate(range(0, len(d), a.chunk))]
    todo = [(k, c) for k, c in parts if not os.path.exists(os.path.join(a.out, f'part_{k:04d}.parquet'))]
    print(f'{len(d)} releases in {len(parts)} chunks of {a.chunk}; {len(parts) - len(todo)} done, {len(todo)} to run', flush=True)
    t_start, n_done = time.time(), 0
    for i, (k, c) in enumerate(todo):
        res, st = run(llm, c, a)
        f = os.path.join(a.out, f'part_{k:04d}.parquet')
        res.to_parquet(f + '.tmp', index=False); os.replace(f + '.tmp', f)
        n_done += len(c); el = time.time() - t_start
        left = sum(len(x) for _, x in todo[i + 1:])
        print(f'{time.strftime("%H:%M:%S")} part {k:04d}: {len(c)} in {st["t_run"]:.0f} s ({len(c) / st["t_run"]:.2f}/s), '
              f'unparsed {st["bad"]}, finish {res.finish.value_counts().to_dict()} | {n_done} done this run, {left} left, '
              f'ETA {left / (n_done / el) / 3600:.1f} h', flush=True)
        if a.max_hours and el / 3600 >= a.max_hours:
            print(f'--max-hours {a.max_hours} reached: stopping after part {k:04d} (rerun the same command to resume)', flush=True)
            break
    print('done', flush=True)


def report(a, t_load, st, res):
    print(f'model {a.model}: load {t_load:.0f} s; {st["n"]} releases in {st["t_run"]:.0f} s = {st["n"] / st["t_run"]:.2f}/s; '
          f'prompt tokens {st["n_in"]} ({st["n_in"] / st["t_run"]:,.0f}/s), generated {st["n_out"]} '
          f'({st["n_out"] / st["t_run"]:,.0f}/s); unparsed {st["bad"]}; finish {res.finish.value_counts().to_dict()}; '
          f'json pass {st["t_json"]:.0f} s, category pass {st["t_cls"]:.0f} s ({st["redo"]} re-asked with the choice grammar)',
          flush=True)
    print(f'ETA for 60k releases at this rate: {60000 / (st["n"] / st["t_run"]) / 3600:.1f} h', flush=True)


if __name__ == '__main__':
    main()
