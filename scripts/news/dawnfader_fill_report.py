#!/usr/bin/env python3
r"""§49bh report — DawnFader's real premarket fills (dawnfader_fill.py) vs the model's $5k VWAP. PF per leg on the filled shares (y × the filled fraction), net of
maker / taker fees; the model on the SAME legs (y × the same fraction).
    cd research && python3 scripts/news/dawnfader_fill_report.py > data/news/dawnfader_fill/report.md 2> logs/news_dawnfader_fill_report.log"""
import numpy as np, pandas as pd
R = pd.read_parquet('data/news/dawnfader_fill/sim.parquet'); R = R[R.err.isna()] if 'err' in R else R
def pf(x):
    x = np.asarray(x)[~np.isnan(np.asarray(x, float))]; g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
KS = ['step 3s|100bp', 'step 3s|500bp', 'step 1s|500bp', 'peg inside|500bp', 'join ask|100bp', 'take bid|500bp']
R['tier'] = pd.cut(R.s, [0, 1, 5, 1e9], right=False, labels=['< $1', '$1–5', '≥ $5'])
print(f'# §49bh DawnFader\'s real premarket fills — {len(R):,} legs (2024–26), entries 04:00–07:00\n')
print(f'At the signal: the spread median {R.spread_bp.median():.0f} bp (p25 {R.spread_bp.quantile(.25):.0f}, p75 {R.spread_bp.quantile(.75):.0f}, p90 {R.spread_bp.quantile(.9):.0f}); '
      f'the quote age median {R.quote_age.median():.1f} s. The model\'s PF on these legs {pf(R.y):.2f}.\n')
print('## The entry rules (the exit: the ratchet cover — 3 s steps, the ask after 60 s on a stop / 300 s on a time exit)\n')
print('| entry | filled (any) | filled shares | seconds to fill (median) | taker share | entry vs the model (median bp, + = higher = better) | real PF | the model on the same legs | real mean % | model mean % |\n|---|---|---|---|---|---|---|---|---|---|')
for k in KS:
    q = R[f'q_{k}'].fillna(0); y = R[f'y_{k}|ratchet'] * q; m = R.y * q; f = q > 0
    print(f'| {k} | {f.mean():.0%} | {q.mean():.0%} | {R[f"t_{k}"].median():.1f} | {R[f"tk_{k}"].mean():.0%} | {1e4 * (R[f"px_{k}"] / R.entry - 1).median():+.0f} | '
          f'**{pf(y[f]):.2f}** | {pf(m[f]):.2f} | {y[f].mean():+.2f} | {m[f].mean():+.2f} |')
k = 'step 3s|500bp'; q = R[f'q_{k}'].fillna(0); f = q > 0
print(f'\n## The OMS\'s ratchet (step 3 s, floor −500 bp) by slice — real PF / model PF (legs)\n')
def sl(lab, m):
    mm = m & f; y = R[f'y_{k}|ratchet'] * q; y2 = R[f'y_{k}|ask'] * q; mo = R.y * q
    return (f'| {lab} | {pf(y[mm]):.2f} / {pf(mo[mm]):.2f} ({mm.sum():,}) | {y[mm].mean():+.2f} / {mo[mm].mean():+.2f} | {pf(y2[mm]):.2f} · {y2[mm].mean():+.2f} | '
            f'{R.spread_bp[mm].median():.0f} |')
print('| slice | ratchet cover: PF real / model (legs) | mean % real / model | cover TAKEN at the ask: PF · mean % | spread at entry (median bp) |\n|---|---|---|---|---|')
for lab, m in [('all', f | True), ('stopped (the cover at the trigger)', R.t_stop >= 0), ('time exit (11:00+ up-halt / 15:00)', R.t_stop < 0),
               ('AH', R.grp == 'AH'), ('PM', R.grp == 'PM'), ('< $1', R.tier == '< $1'), ('$1–5', R.tier == '$1–5'), ('≥ $5', R.tier == '≥ $5'),
               ('04:00–05:00', R.t_in < 18000), ('05:00–06:00', (R.t_in >= 18000) & (R.t_in < 21600)), ('06:00–07:00', R.t_in >= 21600),
               ('2024', R.yr == 2024), ('2025', R.yr == 2025), ('2026', R.yr == 2026)]:
    print(sl(lab, m))
xs = R[f & (R.t_stop >= 0)]; xp = xs[f'xpx_{k}|ratchet']
print(f'\nThe stop covers: the real cover vs the model\'s ($5k VWAP after the trigger, capped): median {1e4 * (xp / (xs.entry * (1 - xs.y / 100)) - 1).median():+.0f} bp '
      f'(+ = paid more); p90 {1e4 * (xp / (xs.entry * (1 - xs.y / 100)) - 1).quantile(.9):+.0f} bp.')
