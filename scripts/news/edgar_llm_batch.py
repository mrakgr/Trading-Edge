#!/usr/bin/env python3
"""News — FILING fact extraction with Claude Haiku 5.5 through the Message Batches API (2026-12-10).

The press-release pass (pr_llm_extract.py SYSTEM / SCHEMA, pr_llm_haiku_batch.py settings) adapted to SEC filings: the
same facts-first schema and the same 31 event types, plus the filing-only events (a resale prospectus, meeting results,
bankruptcy, a debt default, a restatement, an auditor change, a periodic report) and three fields for the setups to test
(user 2026-12-10): the shares outstanding the filing states (dilution size), the buyout's consideration (cash / stock) and
the kind of exchange listing notice. Same call settings: thinking off, effort low, JSON-schema output, max_tokens 1500,
the system prompt cached. Input: edgar_llm_input.py (8-K / 6-K / 424B, masked, capped at 18,000 characters).

    cd research && PY=~/venvs/vllm/bin/python
    $PY scripts/news/edgar_llm_batch.py count   --inp data/news/edgar_llm/input.parquet                 # free: token estimate
    $PY scripts/news/edgar_llm_batch.py submit  --inp data/news/edgar_llm/input.parquet --out data/news/edgar_llm/haiku55
    $PY scripts/news/edgar_llm_batch.py status  --out data/news/edgar_llm/haiku55
    $PY scripts/news/edgar_llm_batch.py collect --inp data/news/edgar_llm/input.parquet --out data/news/edgar_llm/haiku55
"""
import argparse, copy, json, os, sys, time
import numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pr_llm_extract import EVENTS, SCHEMA as PR_SCHEMA, NUM, post
from pr_llm_haiku_batch import MODEL, PRICE_IN, PRICE_OUT, client, load_state, save_state, cmd_status

# the press-release types (kept, so the labels compare) + what only filings carry; 'other' stays last
EVENTS_F = [e for e in EVENTS if e != 'other'] + [
    'resale_registration_by_selling_holders', 'shareholder_meeting_or_vote_results', 'bankruptcy_or_insolvency',
    'debt_default_or_acceleration', 'restatement_or_non_reliance_on_financials', 'auditor_change',
    'periodic_report_or_financial_statements', 'other']

SCHEMA = copy.deepcopy(PR_SCHEMA)
props = {}
for k, v in SCHEMA['properties'].items():
    if k == 'reverse_split_ratio':                     # the filing-only fields go before the labels (facts first)
        props['shares_outstanding_stated'] = NUM
        # v3 2026-12-10, THE SUPPLY (user: "determine the actual supply of the shares waiting to be sold into these
        # run-ups"; JEM's 11-13 units: freely tradable, warrants immediately exercisable at par, cashless allowed)
        props['pre_funded_warrants_offered'] = NUM
        props['resale_shares_registered'] = NUM
        props['securities_tradability'] = {'enum': ['not_applicable', 'registered_freely_tradable',
                                                    'restricted_with_resale_registration', 'restricted_no_registration_rights',
                                                    'not_stated']}
        props['warrants_immediately_exercisable'] = {'enum': ['not_applicable', 'yes', 'no_later_or_on_approval', 'not_stated']}
        props['warrant_cashless_exercise'] = {'enum': ['not_applicable', 'none_stated', 'cashless_net_exercise',
                                                       'alternative_cashless_or_zero_price']}
        props['warrant_price_reset'] = {'enum': ['not_applicable', 'none_stated', 'reset_or_anti_dilution_ratchet']}
        props['acquisition_consideration'] = {'enum': ['not_applicable', 'cash', 'stock', 'cash_and_stock', 'other']}
        props['reverse_split_stage'] = {'enum': ['none', 'proposed_or_meeting_called', 'approved_range_only',
                                                 'ratio_set_or_effective']}
        props['listing_notice_kind'] = {'enum': ['none', 'bid_price_deficiency', 'equity_or_market_value_deficiency',
                                                 'late_periodic_report', 'other_deficiency',
                                                 'delisting_determination_or_suspension', 'regained_compliance']}
    props[k] = v
props['event_type'] = {'enum': EVENTS_F}
props['other_event_types'] = {'type': 'array', 'items': {'enum': EVENTS_F}, 'maxItems': 3}
SCHEMA['properties'] = props
SCHEMA['required'] = list(props)

SYSTEM = ("You extract facts from SEC filings: a Form 8-K or 6-K current report with any press-release exhibits, or a "
          "424B prospectus or prospectus supplement. The filing company is masked as 'the Company' and its ticker as XYZ. "
          "Report only what the text explicitly states — never guess, never judge whether the news is good or bad, never "
          "predict prices. Amounts are plain US-dollar numbers (\"$18 million\" -> 18000000); use null when a value is "
          "not stated. event_type is the filing's main subject; other_event_types lists any further subjects. "
          "OFFERINGS: offering_priced = the price and size are set (a final prospectus stating the public offering price, "
          "a securities purchase or underwriting agreement, or 'pricing of'); a 424B4 or a prospectus supplement that states "
          "the public offering price is offering_priced, also for a best-efforts offering of 'up to' N shares or units; "
          "offering_proposed = a preliminary prospectus ('subject to completion', price blank) or a launch without a price; "
          "offering_closed = the filing reports the closing. The offering_* types are for the Company selling common or "
          "ordinary shares, ADSs, units or pre-funded warrants (with or without warrants); notes, bonds, debentures and "
          "preferred stock are debt_or_convertible_financing with offering_kind convertible_notes_or_debt. "
          "offering_price_per_share_usd is the price per share or per unit paid by investors; warrants_offered is the "
          "number of warrants sold with the offering (all of them, e.g. four per unit), warrant_exercise_price_usd their "
          "exercise price. For warrants with a zero-price or alternative cashless exercise that yields a fixed number of "
          "shares per warrant, give that number — only when the text explicitly describes such a zero-price or alternative "
          "cashless exercise; otherwise null, and pre-funded warrants never count. "
          "resale_registration_by_selling_holders = a prospectus registering shares that existing holders may resell (the "
          "Company sells nothing itself; offering_kind no_offering unless the Company also sells); resale_shares_registered = "
          "the number of shares it registers for resale. pre_funded_warrants_offered = the pre-funded warrants (nominal "
          "exercise price such as $0.0001) sold in the offering; warrants_offered never includes them. "
          "securities_tradability: registered_freely_tradable when the securities sold are registered or the text says they "
          "are freely tradable; restricted_with_resale_registration when they are restricted (private placement, Regulation "
          "S, Section 4(a)(2)) but the Company agrees to register them for resale; restricted_no_registration_rights when "
          "restricted without such rights; not_applicable without an offering. warrants_immediately_exercisable: yes when the "
          "warrants are exercisable upon issuance / immediately; no_later_or_on_approval when only after a date or "
          "shareholder approval. warrant_cashless_exercise: alternative_cashless_or_zero_price for a zero-price or "
          "alternative cashless exercise giving shares for no payment; cashless_net_exercise for an ordinary cashless "
          "(net) exercise. warrant_price_reset: reset_or_anti_dilution_ratchet when the exercise price resets later or "
          "adjusts down on cheaper issuances (beyond plain split adjustments). An at-the-market sales "
          "agreement or ATM prospectus is atm_or_equity_line. offering_kind is no_offering unless the filing is about the "
          "Company selling its own securities; equity_line_of_credit only for an equity line / standby equity purchase "
          "agreement. shares_outstanding_stated: the Company's shares outstanding as the text states them (e.g. 'shares "
          "outstanding before this offering', 'as of <date> there were N shares outstanding'), else null. "
          "DEALS: acquisition_price_per_share_usd and acquisition_consideration are only for the Company itself being "
          "acquired (the_company_is_being_acquired); the_company_acquires_a_business_or_asset = the Company buys another "
          "company, business or asset; merger_or_spac_combination = a merger of equals or a SPAC business combination. "
          "counterparty_is_large_well_known_company is true only for a widely known large company or government agency "
          "named in the text; unnamed 'institutional investors' are not a named counterparty. "
          "LISTING: listing_notice_kind classifies an exchange notice about the listing standards (none otherwise); "
          "delisting_determination_or_suspension = the exchange decided to delist or suspend, not a notice with time to "
          "regain compliance; regained_compliance only when the exchange confirmed it; a delisting because the Company was "
          "acquired, merged or chose to delist is none. A reverse split of 1-for-20 has ratio 20 (for a range, the largest); "
          "reverse_split_stage: proposed_or_meeting_called (a board proposal or a meeting notice), approved_range_only "
          "(holders approved a range, the ratio not yet set), ratio_set_or_effective (the ratio is fixed, with or without an "
          "effective date), none. A change of the independent accountant is auditor_change. "
          "An 8-K that only reports meeting vote results is shareholder_meeting_or_vote_results; an officer or director "
          "change is leadership_change; a filing that furnishes quarterly or annual financial statements without a "
          "release is periodic_report_or_financial_statements. other_event_types is empty unless the filing clearly has "
          "another subject; never repeat an entry. topic_in_own_words and offering_in_own_words: a few words of your own, "
          "written before choosing the labels ('none' when there is no offering). summary: one short factual sentence.")


def user_msg(r):
    return f"{r.title}\n\nFiling text:\n{r.text}"


def claude_schema():
    s = copy.deepcopy(SCHEMA)
    for k, v in s['properties'].items():
        if 'maxLength' in v: v['description'] = f"at most {v.pop('maxLength')} characters"
        if 'maxItems' in v: v['description'] = f"at most {v.pop('maxItems')} entries"
        if 'enum' in v: v['type'] = 'string'
        if 'items' in v and 'enum' in v['items']: v['items']['type'] = 'string'
    return s


def params(r, schema):
    return dict(model=MODEL, max_tokens=1500, thinking={'type': 'disabled'},
                system=[{'type': 'text', 'text': SYSTEM, 'cache_control': {'type': 'ephemeral'}}],
                output_config={'effort': 'low', 'format': {'type': 'json_schema', 'schema': schema}},
                messages=[{'role': 'user', 'content': user_msg(r)}])


def cmd_count(a):
    """count_tokens on a random sample (free) -> the input estimate; output assumed 400 tokens a filing."""
    d = pd.read_parquet(a.inp)
    s = d.sample(min(a.n, len(d)), random_state=1)
    c, sch, n = client(), claude_schema(), []
    for r in s.itertuples():
        p = params(r, sch)
        n.append(c.messages.count_tokens(model=p['model'], system=p['system'], messages=p['messages'],
                                         output_config={'format': p['output_config']['format']}).input_tokens)
    n = np.array(n)
    tot_in, tot_out = n.mean() * len(d), 400 * len(d)
    print(f'{len(s)} sampled: input tokens mean {n.mean():.0f}, median {np.median(n):.0f}, max {n.max()}')
    print(f'{len(d)} filings: input ~{tot_in / 1e6:.0f}M (\\${tot_in / 1e6 * PRICE_IN:.2f} uncached), output ~{tot_out / 1e6:.0f}M '
          f'(\\${tot_out / 1e6 * PRICE_OUT:.2f}) -> ~\\${tot_in / 1e6 * PRICE_IN + tot_out / 1e6 * PRICE_OUT:.2f} at batch prices')


def cmd_submit(a):
    from anthropic.types.messages.batch_create_params import Request
    d = pd.read_parquet(a.inp)
    if a.limit: d = d.head(a.limit)
    os.makedirs(a.out, exist_ok=True)
    st, sch, c = load_state(a.out), claude_schema(), client()
    have = {b['k'] for b in st}
    for k, s in enumerate(range(0, len(d), a.per_batch)):
        if k in have: continue
        ch = d.iloc[s:s + a.per_batch]
        b = c.messages.batches.create(requests=[Request(custom_id=str(r.id), params=params(r, sch)) for r in ch.itertuples()])
        st.append(dict(k=k, batch_id=b.id, n=len(ch), first_id=str(ch.id.iloc[0]), submitted=time.strftime('%Y-%m-%d %H:%M:%S')))
        save_state(a.out, st)
        print(f'chunk {k:04d}: {len(ch)} requests -> {b.id}', flush=True)
    print(f'{len(st)} batches recorded in {a.out}/batches.json')


def cmd_collect(a):
    d = pd.read_parquet(a.inp)
    d.index = d.id.astype(str)
    c = client()
    n_in = n_cache = n_out = 0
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
                cr = getattr(m.usage, 'cache_read_input_tokens', 0) or 0
                row.update(raw=txt, stop_reason=m.stop_reason, n_prompt=m.usage.input_tokens, n_cache=cr, n_gen=m.usage.output_tokens,
                           **{k: (json.dumps(v) if isinstance(v, list) else v) for k, v in j.items()})
                n_in += m.usage.input_tokens; n_cache += cr; n_out += m.usage.output_tokens
            else:
                row['error'] = str(getattr(res.result, 'error', ''))[:300]
            rows.append(row)
        r = pd.DataFrame(rows)
        dd = d.loc[r.id].reset_index(drop=True)
        for col in SCHEMA['properties']:
            if col not in r: r[col] = None
        r = post(r.reset_index(drop=True), dd)
        r.to_parquet(f + '.tmp', index=False); os.replace(f + '.tmp', f)
        print(f"chunk {b['k']:04d}: {len(r)} results {r.result.value_counts().to_dict()}, "
              f"stop {r.get('stop_reason', pd.Series()).value_counts().to_dict()} -> {f}", flush=True)
    if n_in or n_out:
        usd = n_in / 1e6 * PRICE_IN + n_cache / 1e6 * PRICE_IN * 0.1 + n_out / 1e6 * PRICE_OUT
        print(f'this collect: input {n_in:,} + cache reads {n_cache:,} tokens, output {n_out:,} -> \\${usd:.2f} at batch prices')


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
