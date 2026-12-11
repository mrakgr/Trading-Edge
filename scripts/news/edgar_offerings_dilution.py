# §28d: Massive shares outstanding (the day before, pr_dilution.shares_out, cached) for every filing deal -> offering_deals_so.parquet
#   cd research && python3 scripts/news/edgar_offerings_dilution.py > logs/news_edgar_offerings_dilution.log 2>&1
import json, os, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, 'scripts/news')
import numpy as np, pandas as pd
from pr_dilution import shares_out
D = pd.read_parquet('data/news/edgar_llm/offering_deals.parquet')
key = json.load(open(os.path.expanduser('~/.config/massive/credentials')))['massive_api_key']
D = D[D.day.notna()].reset_index(drop=True)
with ThreadPoolExecutor(8) as ex:
    so = list(ex.map(lambda r: shares_out(r[0], r[1], key), zip(D.ticker, D.day)))
D['shares_out'] = [x.get('sc') or x.get('w') for x in so]
D.to_parquet('data/news/edgar_llm/offering_deals_so.parquet', index=False)
print('shares_out found', D.shares_out.notna().mean())
