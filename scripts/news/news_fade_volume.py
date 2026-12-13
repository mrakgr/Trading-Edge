#!/usr/bin/env python3
r"""§30v — VOLUME SLOPE for the news fade (user 2026-12-14, the list: "Volume slope as well"). Per-minute share volume from the
spike scans (data/news/second_wave{,_nw}/minutes.parquet; minute k = [T + 60k, T + 60(k + 1)), the signal at the end of
minute 8). Features, all known at the signal:
  vslope    OLS slope of ln(1 + shares) over minutes 2-8 (per minute; negative = the volume is draining)
  v8_ref    minute 8's shares / REF = max(minute 0, minute 1)   (how much of the spike's volume is left)
  v78_26    shares in minutes 7-8 / shares in minutes 2-6 per minute (the latest volume vs the fade's earlier volume)
  v8_avg    minute 8's shares / the mean minute 0-8
The causal book (§30t), both eras; reported on all fills and inside the SPEC (§30u: gap_since < 60 and z_since ≤ −1.15).
    cd research && python3 scripts/news/news_fade_volume.py > data/news/fade_volume.md
"""
import sys
sys.argv = ['x', 'report']
import io, contextlib
import numpy as np, pandas as pd
s = open('scripts/news/news_fade_retail.py').read().split("\nC = S[S.core]\nprint(f'# §30q")[0]
with contextlib.redirect_stdout(io.StringIO()):
    exec(s)                                                   # S: fills, causal borrow, all features, p = the trade's \$
M = pd.concat([pd.read_parquet('data/news/second_wave/minutes.parquet'), pd.read_parquet('data/news/second_wave_nw/minutes.parquet')])
M['id'] = M.id.astype(str); M = M[M.k <= 8]
W = M.pivot_table(index='id', columns='k', values='sh', aggfunc='sum').reindex(columns=range(9)).fillna(0)
ln = np.log1p(W[list(range(2, 9))].values); x = np.arange(2, 9) - 5.0
V = pd.DataFrame(index=W.index)
V['vslope'] = (ln * x).sum(axis=1) / (x ** 2).sum()
ref = np.maximum(W[0], W[1]).replace(0, np.nan)
V['v8_ref'] = W[8] / ref
V['v78_26'] = (W[[7, 8]].sum(axis=1) / 2) / (W[[2, 3, 4, 5, 6]].sum(axis=1) / 5).replace(0, np.nan)
V['v8_avg'] = W[8] / W.mean(axis=1).replace(0, np.nan)
S = S.drop(columns=[c for c in V.columns if c in S]).merge(V, left_on='base', right_index=True, how='left')
S['spec'] = (S.gap_since < 60) & (S.z_since <= -1.15)
C = S[S.spec]
print(f'# §30v — volume slope for the news fade (causal book: {len(S)} fills, PF {pf(S.p):.2f}; SPEC {len(C)} fills, PF {pf(C.p):.2f})\n')
for col in ('vslope', 'v8_ref', 'v78_26', 'v8_avg'):
    print(f'## {col}\n\nall fills:\n'); print(tab(S, col, 5), '\n')
    print('inside the SPEC:\n'); print(tab(C, col, 3), '\n')
