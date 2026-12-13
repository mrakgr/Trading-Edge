#!/usr/bin/env python3
r"""§36b — are NewsWare's OLDER receipt stamps late? (user 2026-12-13: "We need to make sure that the older Newsware data
has accurate timestamps" — NewsWare's latency was poor until recent months.)

If the stamp t0 is LATE, the market has moved before it: the move sits in the seconds BEFORE t0. Per release with a
real reaction (single US ticker, not a law-firm ad, tape around t0, |ln p_300 / p_m60| ≥ 10 %), by era-year × wire:
  pre_share   ln(p_0 / p_m60) / ln(p_300 / p_m60) — the share of the first ~6 minutes' move done before the stamp
  jump10      |ln(p_0 / p_m10)| ≥ 3 % in the direction of the move — it jumped in the 10 s BEFORE the stamp
  post10      |ln(p_10 / p_0)| ≥ 3 % in the direction of the move — it jumped in the 10 s AFTER the stamp
  vol ratio   dollar volume per second in [t0 − 60, t0) over [t0, t0 + 10)
Reference: the Benzinga year (data/news/pr_study, t0 = Benzinga `created`), where for Business Wire and GlobeNewswire
Benzinga's stamp and NewsWare's receipt agree to ~0.1 s (§23); Benzinga's PR Newswire stamps are whole-minute and EARLY.

    cd research && python3 scripts/news/newsware_stamp_check.py > data/news/newsware/stamp_check.md 2> logs/news_newsware_stamp_check.log
"""
import glob
import numpy as np, pandas as pd

AD = r'(?i)class action|investors? (?:who|with|are encouraged)|securities (?:fraud|litigation)|lead plaintiff|shareholder alert|investigation on behalf|law firm|rosen|pomerantz|levi & korsinsky|bragar|faruqi|kessler topaz|bronstein'
WIRE = {'PRNewswire': 'PR Newswire', 'Globe Newswire': 'GlobeNewswire', 'Business Wire': 'Business Wire',
        'ACCESS Newswire': 'Accesswire', 'Accesswire': 'Accesswire', 'Newsfile': 'Newsfile'}
COLS = ['id', 'wire', 'title', 'ticker', 'n_tickers', 'day', 't0', 'overnight', 'n_bars', 'p_m60', 'p_m10', 'p_0', 'p_10',
        'p_300', 'dv_m60_0', 'dv_0_10']


def load(study, era):
    E = [pd.read_parquet(f) for f in sorted(glob.glob(f'{study}/events/*.parquet'))]
    E = pd.concat([x[COLS] for x in E if set(COLS) <= set(x.columns)], ignore_index=True)   # days with no tape lack the features
    E = E[(E.n_tickers == 1) & (E.n_bars > 0) & ~E.overnight & E.p_m60.gt(0) & E.p_0.gt(0) & E.p_300.gt(0) & E.p_m10.gt(0) & E.p_10.gt(0)]
    E = E[~E.title.str.contains(AD, na=False)]
    E['era'] = era + ' ' + E.day.str[:4]
    E['wire'] = E.wire.map(WIRE).fillna(E.wire)
    return E


E = pd.concat([load('data/news/pr_study_nw', 'NewsWare'), load('data/news/pr_study', 'Benzinga')], ignore_index=True)
tot = np.log(E.p_300 / E.p_m60)
E = E[tot.abs() >= 0.10].copy()
tot = np.log(E.p_300 / E.p_m60); s = np.sign(tot)
E['pre_share'] = np.log(E.p_0 / E.p_m60) / tot
E['jump10'] = s * np.log(E.p_0 / E.p_m10) >= 0.03
E['post10'] = s * np.log(E.p_10 / E.p_0) >= 0.03
E['vr'] = (E.dv_m60_0 / 60) / (E.dv_0_10 / 10).replace(0, np.nan)


def summ(g):
    return pd.Series(dict(n=len(g), pre_share_med=round(g.pre_share.median(), 2), pre_share_gt_half=f'{(g.pre_share > 0.5).mean() * 100:.0f}%',
                          jump_before_10s=f'{g.jump10.mean() * 100:.0f}%', jump_after_10s=f'{g.post10.mean() * 100:.0f}%',
                          vol_rate_before_over_after=round(g.vr.median(), 2)))


print('# §36b NewsWare receipt stamps vs the tape — are the older stamps late?\n')
print('Releases with |ln p_300 / p_m60| ≥ 10 %, single ticker, no law-firm ads, not overnight. A late stamp shows as a high '
      'pre-stamp share, frequent jumps in the 10 s BEFORE the stamp, and a before/after volume rate near or above 1.\n')
print('## By era and year\n')
print(E.groupby('era').apply(summ, include_groups=False).to_markdown(), '\n')
for w in ('Business Wire', 'GlobeNewswire', 'PR Newswire', 'Accesswire', 'Newsfile'):
    print(f'## {w}\n')
    print(E[E.wire == w].groupby('era').apply(summ, include_groups=False).to_markdown(), '\n')
E['half'] = E.era + np.where(E.day.str[5:7] <= '06', ' H1', ' H2')
print('## By half-year (all wires)\n')
print(E.groupby('half').apply(summ, include_groups=False).to_markdown(), '\n')
