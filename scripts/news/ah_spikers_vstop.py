#!/usr/bin/env python3
r"""§49f — a VOLUME-CONFIRMED premarket cap for the 04:00 short of the real ≥ +50 % after-hours spikers (2026-12-24, user: "put a volume requirement on the
stop so that it doesn't cover the entries on noise prints. We should only cover if 100k-1m has traded above our stop price"). The stop = the entry × (1 + c),
c = +25 / 50 / 100 %; it fires once $V (100k / 250k / 500k / 1M) has traded at or above it since the entry (1 s VWAPs ≥ the stop, their $ summed); the
cover = the $5k VWAP from the next second (no time cap). Variants:
  PRE       armed 04:00–09:30 only; a stopped trade is flat for the day, an unstopped one held to the close
  PRE + RE  the same, and a stopped trade RE-SHORTS at the open ($5k VWAP from 09:30 → the close, §49e's session leg — PF 2.93 after a > 25 % squeeze)
  ALL DAY   armed to the close
Two legs (PRE + RE) count as two equal-$ positions: Σ % adds them. Gross, no fees / borrow; no other stop.
    cd research && python3 scripts/news/ah_spikers_stops.py build > logs/news_ah_spikers_stops.log 2>&1
    cd research && python3 scripts/news/ah_spikers_vstop.py > data/news/ah_spikers/vstop.md 2> logs/news_ah_spikers_vstop.log"""
import sys
import numpy as np, pandas as pd
sys.argv = ['x']
exec(open('scripts/news/ah_spikers_stops.py').read().split("print('# §49b")[0])
A['ses'] = 100 * (1 - A.close1 / A.px_0930)
def cvar(x): q = x.quantile(0.01); return x[x <= q].mean()
def line(lab, y, fired, n2=0):
    eras = ' / '.join(f'{pf(y[m.loc[y.index]]):.2f}' for _, m in ERA)
    return (f'| {lab} | {y.sum():,.0f} | {pf(y):.2f} | {pf(y.sort_values().iloc[:-3]):.2f} | {y.min():.0f} | {cvar(y):.1f} | {(y < -100).sum()} | '
            f'{fired.mean():.1%} | {eras} |')
print(f'# §49f A volume-confirmed cap on the 04:00 short ({len(A):,} real ≥ +50 % spikes)\n')
print('Σ % · PF · PF w/o top 3 · worst · CVaR 1 % · trades losing > 100 % · fired · PF by era. "+RE": the stopped names re-shorted at the open (their '
      'premarket loss + the session leg, two positions).\n')
print('| stop | Σ % | PF | w/o top 3 | worst | CVaR 1 % | < −100 % | fired | 2016–20 / 2021–23 / 2024–26 |\n|---|---|---|---|---|---|---|---|---|')
print(line('none (§49)', A.y0, pd.Series(False, index=A.index)))
for c in (25, 50, 100):
    print(line(f'plain cap +{c} % (§49b, all day)', A[f'y_cap{c}'], A[f'cap{c}_t'] >= 0))
    for V in (100, 250, 500, 1000):
        k = f'vcap{c}_{V}k'; t = A[k + '_t']; xr = 100 * (1 - A[k + '_x'] / A.entry)
        pre = (t >= 0) & (t < OPEN)
        y_pre = np.where(pre, xr, A.y0); y_pre = pd.Series(y_pre, index=A.index)
        y_all = pd.Series(np.where(t >= 0, xr, A.y0), index=A.index)
        y_re = y_pre + np.where(pre, A.ses.fillna(0), 0)
        print(line(f'+{c} % · ${V}k · PRE', y_pre, pre))
        print(line(f'+{c} % · ${V}k · PRE + RE', y_re, pre))
        print(line(f'+{c} % · ${V}k · ALL DAY', y_all, t >= 0))
    print('| | | | | | | | | |')
print('\n## The stopped trades (PRE, +50 %): held vs stopped vs stopped + re-short\n')
print('| $V | n | held 04:00 → close: mean · Σ | stopped: mean · Σ | + the re-short: mean · Σ | re-short alone: PF |\n|---|---|---|---|---|---|')
for V in (100, 250, 500, 1000):
    k = f'vcap50_{V}k'; t = A[k + '_t']; m = (t >= 0) & (t < OPEN); xr = 100 * (1 - A[k + '_x'] / A.entry)
    print(f'| ${V}k | {m.sum()} | {A.y0[m].mean():+.1f} · {A.y0[m].sum():,.0f} | {xr[m].mean():+.1f} · {xr[m].sum():,.0f} | '
          f'{(xr + A.ses)[m].mean():+.1f} · {(xr + A.ses)[m].sum():,.0f} | {pf(A.ses[m]):.2f} |')
print('\n## When the confirmed stop fires (+50 % · $250k), by hour\n')
t = A['vcap50_250k_t']; t = t[t >= 0]
print(pd.cut(t, [PM0, 18000, 21600, 25200, 28800, OPEN, 36000, 39600, 46800, CLOSE + 1], right=False,
             labels=['04–05', '05–06', '06–07', '07–08', '08–09:30', '09:30–10', '10–11', '11–13', '13–16']).value_counts(normalize=True).sort_index().round(2).to_dict())
