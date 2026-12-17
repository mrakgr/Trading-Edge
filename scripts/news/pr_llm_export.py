#!/usr/bin/env python3
"""News — the LIVE classifier's requests, exported (2026-12-09; user: the news systems live in the OMS, in F#). The OMS
(TradingEdge.Oms/News/Classifier.fs) builds its Haiku requests from these files, so the live labels come from exactly
the requests the research labels came from — one source: the constants below are imported from the research scripts
that made the labels, never copied.
  models/news/pr_extract.json    the first pass (pr_llm_haiku_batch.py: SYSTEM / claude_schema() / user_msg / params)
  models/news/pr_earnings.json   the earnings pass (pr_llm_earnings_batch.py), for earnings_results /
                                 guidance_or_preliminary_results releases; its text cut to 12,000 code points
  models/news/pr_13d.json        (2026-12-17) the 13D take-private pass (edgar_13d_llm.py, §29d-e): Item 4 of a Schedule 13D /
                                 13D/A; its user message has {form} / {subject} / {text}; the text cut to 15,000 code points
    cd research && python3 scripts/news/pr_llm_export.py
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pr_llm_extract as X
import pr_llm_haiku_batch as H
import pr_llm_earnings_batch as E
import edgar_13d_llm as D13

os.makedirs('models/news', exist_ok=True)
ex = H.params(type('R', (), {'title': '{title}', 'text': '{text}'})(), H.claude_schema())
er = E.params(type('R', (), {'title': '{title}', 'text': '{text}'})())
dr = D13.params(type('R', (), {'form': '{form}', 'subject': '{subject}', 'text': '{text}'})())
for path, p, extra in [('models/news/pr_extract.json', ex, {'events': X.EVENTS}),
                       ('models/news/pr_earnings.json', er, {'text_max_chars': 12000, 'for_event_types': E.TYPES}),
                       ('models/news/pr_13d.json', dr, {'text_max_chars': 15000})]:
    out = {'model': p['model'], 'max_tokens': p['max_tokens'], 'thinking': p['thinking']['type'],
           'effort': p['output_config']['effort'], 'system': p['system'][0]['text'],
           'system_cached': 'cache_control' in p['system'][0],
           'user_template': p['messages'][0]['content'],          # {title} / {text}: the masked title and text
           'schema': p['output_config']['format']['schema'], **extra}
    json.dump(out, open(path, 'w'), indent=1, ensure_ascii=False)
    print(f"{path}: model {out['model']}, max_tokens {out['max_tokens']}, system {len(out['system'])} chars, "
          f"{len(out['schema']['properties'])} schema fields")
