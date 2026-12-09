#!/usr/bin/env python3
"""News — the TEXT-PREP PARITY CASES for the live classifier (2026-12-09; the OMS's News/TextPrep.fs, a port of
pr_llm_sample.py). A fixed random sample of the research inputs the Haiku labels were made from (full_input.parquet and
full_input_liquid.parquet), each with what the port needs (the raw archive body, the ticker, the listing name, the raw
title) and what research produced (the masked title and text, the names masked). The F# probe
(TradingEdge.Oms/probe/news_textprep_parity.fsx) prepares each case and compares, character for character.

    cd research && python3 scripts/news/pr_textprep_cases.py --n 2500 > logs/news_textprep_cases.log 2>&1
"""
import argparse, glob, json, os
import numpy as np, pandas as pd, zstandard

ap = argparse.ArgumentParser()
ap.add_argument('--n', type=int, default=2500, help='cases per input file')
ap.add_argument('--out', default='data/news/pr_llm/textprep_cases.jsonl')
a = ap.parse_args()
rng = np.random.default_rng(20261209)
parts = []
for f in ['data/news/pr_llm/full_input.parquet', 'data/news/pr_llm/full_input_liquid.parquet']:
    d = pd.read_parquet(f, columns=['id', 'ticker', 'title_raw', 'title', 'text', 'names'])
    parts.append(d.iloc[rng.choice(len(d), size=min(a.n, len(d)), replace=False)].assign(src=os.path.basename(f)))
s = pd.concat(parts).drop_duplicates('id')
uni = pd.read_parquet('data/news/edgar/universe.parquet')[['ticker', 'name']].drop_duplicates('ticker')
s = s.merge(uni, on='ticker', how='left')
want, bodies, dz = set(s.id), {}, zstandard.ZstdDecompressor()
for f in sorted(glob.glob('data/news/benzinga/pr/*.jsonl.zst')):
    for line in dz.decompress(open(f, 'rb').read(), max_output_size=2 ** 31).decode().split('\n'):
        if not line: continue
        x = json.loads(line)
        if x['id'] in want: bodies[x['id']] = x.get('body') or ''
with open(a.out, 'w') as o:
    for r in s.itertuples(index=False):
        o.write(json.dumps(dict(id=int(r.id), src=r.src, ticker=r.ticker, name=r.name if isinstance(r.name, str) else '',
                                title_raw=r.title_raw, body=bodies.get(r.id, ''), title=r.title, text=r.text,
                                names=r.names), ensure_ascii=False) + '\n')
print(f'{len(s)} cases ({s.src.value_counts().to_dict()}), bodies found {sum(i in bodies for i in s.id)} -> {a.out}')
