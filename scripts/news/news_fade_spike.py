#!/usr/bin/env python3
r"""§30y — the SPIKE's size and volume for the news fade (user 2026-12-14, the list: "We should measure the volume and the magnitude
of the spike"). Causal book (§30t), both eras; on all fills and inside the SPEC (continuous + z_since ≤ −1.15). Known at the
signal:
  spike_mag   the max 1 s vwap in minutes 0-1 / p_0 − 1            spike_dv    dollar volume in minutes 0-1
  spike_rvol  spike_dv / the prior-20-day average daily dollar volume (how big the burst is for THIS name)
  since_rvol  dollar volume since the release / the same ADV       adv         the prior-20-day ADV itself
    cd research && python3 scripts/news/news_fade_spike.py > data/news/fade_spike.md
"""
import sys
sys.argv = ['x', 'report']
import io, contextlib
import numpy as np, pandas as pd
s = open('scripts/news/news_fade_retail.py').read().split("\nC = S[S.core]\nprint(f'# §30q")[0]
with contextlib.redirect_stdout(io.StringIO()):
    exec(s)
S['spike_rvol'] = S.spike_dv / S.adv20_prior; S['since_rvol'] = S.dv_since / S.adv20_prior; S['adv'] = S.adv20_prior
C = S[(S.gap_since < 60) & (S.z_since <= -1.15)]
print(f'# §30y — spike size and volume (causal book {len(S)} fills, PF {pf(S.p):.2f}; SPEC {len(C)} fills, PF {pf(C.p):.2f})\n')
for col in ('spike_mag', 'spike_dv', 'spike_rvol', 'since_rvol', 'adv'):
    print(f'## {col}\n\nall fills:\n'); print(tab(S, col, 5), '\n')
    print('inside the SPEC:\n'); print(tab(C, col, 3), '\n')
