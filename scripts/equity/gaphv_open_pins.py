#!/usr/bin/env python3
r"""GH-71 (2026-12-30, the Oms build: chunk 2) — PINS for the opening shorts' rules in the Oms (TradingEdge.Oms/Engine/GapHv.fs): 200 U0930
events (rv25 ≥ 0.5) with their features and research's score (models/gapfader/gaphv_open_rules.json, GH-46's formula: lrv = ln rv25,
lvol = ln max(pm volat, 1), each clipped to the fit's 1 / 99 %, z = (x − mu) / sd, the score = const + Σ coef · z), and 200 D0930 events
(rv25 ≥ 0.25) with the rule's two parts (falling; one of three). The Oms tests read the file and must match.
    cd research && python3 scripts/equity/gaphv_open_pins.py > logs/gaphv_open_pins.log 2>&1"""
import json, numpy as np, pandas as pd
M = json.load(open('models/gapfader/gaphv_open_rules.json'))
E = pd.read_parquet('data/equity/gaphv/events.parquet'); F = pd.read_parquet('data/equity/gaphv/features.parquet')
X = E[['ticker', 'd', 'vol60', 'u0930', 'd0930']].merge(F[['ticker', 'd', 'pm_volat', 'pm_rate', 'pm_pos', 'pm_trend', 'pm_vol25']], on=['ticker', 'd'])
X['rv25'] = X.pm_vol25 / X.vol60
u = M['U0930']; FE = ['lrv', 'lvol', 'rate', 'pos']
U = X[X.u0930 & (X.rv25 >= 0.5)].dropna(subset=['pm_volat', 'pm_rate', 'pm_pos']).copy()
U['lrv'] = np.log(U.rv25); U['lvol'] = np.log(U.pm_volat.clip(lower=1)); U['rate'] = U.pm_rate; U['pos'] = U.pm_pos
U['score'] = u['coef']['const'] + sum(u['coef'][f] * (U[f].clip(*u['clip'][f]) - u['mu'][f]) / u['sd'][f] for f in FE)
D = X[X.d0930 & (X.rv25 >= 0.25)].dropna(subset=['pm_volat', 'pm_trend']).copy()
d = M['D0930']; o = d['one_of']
D['falling'] = (D.pm_trend <= d['trend_max']) & (D.pm_volat >= d['volat_min'])
D['one_of'] = (D.pm_volat > o['volat_gt']) | (D.rv25 > o['rv25_gt']) | (D.pm_trend <= o['trend_le'])
# half at random, half from the tails (the clips and the gate's neighbourhood)
def pick(S, key, n=200, seed=71):
    a = S.sample(n // 2, random_state=seed)
    b = pd.concat([S.nsmallest(n // 8, key), S.nlargest(n // 8, key), S.iloc[(S[key] - 3.0).abs().argsort()[:n // 4]]]) if key else S.sample(n // 2, random_state=seed + 1)
    return pd.concat([a, b]).drop_duplicates(['ticker', 'd']).head(n)
Up = pick(U, 'score'); Dp = pick(D[D.falling].copy(), None).head(100)
Dp = pd.concat([Dp, D[~D.falling].sample(100, random_state=72)])
out = {'source': 'research GH-71 (scripts/equity/gaphv_open_pins.py) on gaphv_open_rules.json',
       'U0930': [dict(ticker=r.ticker, d=str(r.d)[:10], rv25=float(r.rv25), pm_volat=float(r.pm_volat), pm_rate=float(r.pm_rate), pm_pos=float(r.pm_pos),
                      score=float(r.score)) for r in Up.itertuples()],
       'D0930': [dict(ticker=r.ticker, d=str(r.d)[:10], rv25=float(r.rv25), pm_volat=float(r.pm_volat), pm_trend=float(r.pm_trend),
                      falling=bool(r.falling), one_of=bool(r.one_of)) for r in Dp.itertuples()]}
json.dump(out, open('models/gapfader/gaphv_open_pins.json', 'w'), indent=1)
print(f"U0930 {len(out['U0930'])} pins (score {Up.score.min():.2f} … {Up.score.max():.2f}, ≥ 3: {(Up.score >= 3).sum()}); "
      f"D0930 {len(out['D0930'])} (falling {Dp.falling.sum()}, + one of three {(Dp.falling & Dp.one_of).sum()}) → models/gapfader/gaphv_open_pins.json")
