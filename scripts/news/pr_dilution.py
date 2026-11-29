#!/usr/bin/env python3
r"""News — HOW DILUTIVE is a priced offering? (user 2026-11-29: "isolate the really heavily dilutive offerings … WFF
allowed buying 1 share at 1.5 and 8 shares at 0 … the average of that was 0.166").

Per offering_priced release (every tier; the first pass's facts + the 1 s tape):
  shares_out     Massive /v3/reference/tickers/{T}?date=<the previous calendar day> — share_class_shares_outstanding
                 (else weighted_shares_outstanding): the count as known BEFORE the release (cached per ticker-date)
  new_shares     offering_shares (else proceeds / price) + warrants × the zero-price multiplier (pr_llm_extract's gated
                 zero_price_shares_per_warrant: only where the text has the clause and 1 < m ≤ 100)
  dilution       new_shares / shares_out;   full_dilution adds every other warrant share
  discount       offer price / p_0 − 1 (p_0 = the last trade before the release)
  eff_price      the cash per share the buyer can end up with: price × offering_shares / new_shares; eff_discount vs p_0
Outcome: the study's short model (\$5k VWAPs, +5 s → +30 min, UNCLIPPED simple), and the fill sim's SSR-aware dollars
where the release was simulated (pr_fill_ot / pr_fill_short_rs style sims: data/news/pr_fill_ot/sim_peg.parquet).

    cd research && python3 scripts/news/pr_dilution.py > data/news/pr_study/dilution.md 2> logs/news_pr_dilution.log
"""
import datetime as dt, json, math, os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, 'scripts/news')
import numpy as np, pandas as pd
import pr_tape_report as R

CACHE = 'data/news/pr_study/shares_out'
TIERS = {'<$20M': 'data/news/pr_study/llm_tape_events.parquet', '$20-100M': 'data/news/pr_study/llm_tape_events_20_100.parquet',
         '>$100M': 'data/news/pr_study/llm_tape_events_100plus.parquet'}
SPLIT = '2026-05-25'


def shares_out(t, d, key):
    os.makedirs(CACHE, exist_ok=True)
    day = (pd.Timestamp(d) - pd.Timedelta(days=1)).strftime('%Y-%m-%d')
    p = f'{CACHE}/{t}_{day}.json'
    if os.path.exists(p): return json.load(open(p))
    url = f'https://api.massive.com/v3/reference/tickers/{t}?date={day}'
    r = {}
    for attempt in range(4):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={'Authorization': f'Bearer {key}'}), timeout=60)).get('results', {}) or {}
            break
        except urllib.error.HTTPError as e:
            if e.code == 404: break
            time.sleep(2 * (attempt + 1))
        except Exception:
            time.sleep(2 * (attempt + 1))
    out = dict(sc=r.get('share_class_shares_outstanding'), w=r.get('weighted_shares_outstanding'), mc=r.get('market_cap'))
    json.dump(out, open(p, 'w'))
    return out


def load():
    E = []
    for tier, f in TIERS.items():
        e = pd.read_parquet(f); e['tier'] = tier; e['id'] = e.id.astype(str)
        E.append(e[e.event == 'offering_priced'])
    E = pd.concat(E, ignore_index=True)
    facts = pd.concat([pd.read_parquet(f) for f in __import__('glob').glob('data/news/pr_llm/full_haiku55*/part_*.parquet')])
    facts['id'] = facts.id.astype(str)
    cols = ['id', 'offering_gross_proceeds_usd', 'offering_price_per_share_usd', 'offering_shares', 'warrants_offered',
            'warrant_exercise_price_usd', 'zero_price_shares_per_warrant', 'zero_price_clause', 'zero_price_formula', 'offering_kind_rule']
    E = E.drop(columns=[c for c in cols if c != 'id' and c in E.columns])
    return E.merge(facts[cols].drop_duplicates('id'), on='id', how='left')


def main():
    E = load()
    key = json.load(open(os.path.expanduser('~/.config/massive/credentials')))['massive_api_key']
    with ThreadPoolExecutor(8) as ex:
        so = list(ex.map(lambda r: shares_out(r[0], r[1], key), zip(E.ticker, E.day)))
    E['shares_out'] = [x.get('sc') or x.get('w') for x in so]
    px = E.offering_price_per_share_usd.where(E.offering_price_per_share_usd > 0)
    sh = E.offering_shares.where(E.offering_shares > 0)
    sh = sh.where(sh.notna(), E.offering_gross_proceeds_usd / px)
    m = E.zero_price_shares_per_warrant.fillna(0)
    w = E.warrants_offered.fillna(0)
    E['new_shares'] = sh + w * m
    E['dilution'] = E.new_shares / E.shares_out
    E['full_dilution'] = (E.new_shares + w * (m == 0)) / E.shares_out
    E['discount'] = px / E.p_0 - 1
    E['eff_price'] = px * sh / E.new_shares
    E['eff_discount'] = E.eff_price / E.p_0 - 1
    E['zero_price'] = m > 0
    E['short'] = (1 - E.f_1800 / E.f_5).where((E.w_5 <= 60) & E.f_5.gt(0) & E.f_1800.gt(0))
    E['short5'] = (1 - E.f_300 / E.f_5).where((E.w_5 <= 60) & E.f_5.gt(0) & E.f_300.gt(0))
    E.to_parquet('data/news/pr_study/dilution_events.parquet', index=False)

    def summ(g):
        s = g.short.dropna()
        return pd.Series(dict(n=len(g), tradeable=len(s), short5=g.short5.mean() * 100, short30=s.mean() * 100, median=s.median() * 100,
                              win=(s > 0).mean() * 100, worst=s.min() * 100 if len(s) else np.nan,
                              h1=s[g.loc[s.index, 'day'] < SPLIT].mean() * 100, h2=s[g.loc[s.index, 'day'] >= SPLIT].mean() * 100))
    print('# Dilution of priced offerings × the short\n')
    print(f'{len(E)} priced offerings; shares outstanding found {E.shares_out.notna().mean():.0%}, price {px.notna().mean():.0%}, '
          f'dilution computable {E.dilution.notna().mean():.0%}; zero-price warrants {int(E.zero_price.sum())}.\n')
    print('Short model: +5 s → +5 / +30 min, the \\$5k VWAPs, UNCLIPPED simple returns (%), every session.\n')
    B = [('dilution (new shares / shares outstanding)', pd.cut(E.dilution, [0, 0.1, 0.25, 0.5, 1.0, 1e9])),
         ('full dilution (+ every warrant share)', pd.cut(E.full_dilution, [0, 0.1, 0.25, 0.5, 1.0, 1e9])),
         ('discount to the last trade', pd.cut(E.discount, [-1, -0.3, -0.2, -0.1, 0.0, 9])),
         ('EFFECTIVE discount (zero-price shares counted)', pd.cut(E.eff_discount, [-1, -0.5, -0.3, -0.2, -0.1, 9])),
         ('zero-price warrants', E.zero_price), ('tier', E.tier), ('session', E.sess)]
    for nm, b in B:
        print(f'## {nm}\n'); print(R.md(E.groupby(b, observed=True).apply(summ).reset_index(), '{:.2f}'), '\n')
    print('## dilution × tier\n')
    print(R.md(E.groupby([pd.cut(E.dilution, [0, 0.25, 0.5, 1e9]), 'tier'], observed=True).apply(summ).reset_index(), '{:.2f}'), '\n')


if __name__ == '__main__':
    main()
