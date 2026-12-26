#!/usr/bin/env python3
r"""§49bo — HOW SCALABLE IS DAWNFADER? (2026-12-26, user: "how scalable are the trades we're taking here based on the ~20m dollar volume feature? … Scalability
should be important once our account starts getting bigger.") §49bh's fill sim (dawnfader_fill.py: the real NBBO + prints, the queue model, 2024–26, 8,278
legs) rerun at \$5k / \$25k / \$50k / \$100k a leg: the OMS's rules — entry = the 3 s ratchet (floor −500 bp, live 300 s; the unfilled rest is not traded), cover
= the never-cross ratchet ('patient', 840 s before anything is taken), a stop's under the OMS's 20 % cover cap ('capped', dawnfader_fill.py's exit_cover_cap). Each leg joined to the reference book's dv20 (the \$ traded in the ~20 min before the
anchor, the 20-min-half-life EWMA × ln 2). Real % = on the shares filled; \$ P&L = real % × the \$ filled; the model = the research's \$5k VWAP result.
    cd research && python3 scripts/news/dawnfader_scale.py > data/news/ah_spikers/dawnfader_scale.md 2> logs/news_dawnfader_scale.log"""
import numpy as np, pandas as pd
def pf(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]; l = -x[x < 0].sum(); return x[x > 0].sum() / l if l > 0 else np.nan
R = pd.read_parquet('data/news/ah_spikers/dawnfader_ref.parquet', columns=['ticker', 'day1', 't', 'dv20', 'nn180'])
R = R[R.nn180 == 0]; R['leg_id'] = R.ticker + '_' + R.day1 + '_' + (R.t + 181).astype(str); R = R.drop_duplicates('leg_id').set_index('leg_id')
K = 'step 3s|500bp'; NS = (5000, 25000, 50000, 100000)
S = {}
for N in NS:
    X = pd.read_parquet(f'data/news/dawnfader_fill/sim3_{N}.parquet'); X['dv20'] = R.dv20.reindex(X.leg_id).to_numpy(); X['q'] = X[f'q_{K}'].fillna(0)
    X['yr_'] = X[f'y_{K}|capped']; X['yr_unc'] = X[f'y_{K}|patient']
    X['pnl'] = X.yr_.fillna(0) / 100 * X.q * N; X['dep'] = X.q * N; S[N] = X
X0 = S[5000]
print(f'# §49bo How scalable is DawnFader? (the fill sim at \\$5k–100k a leg, 2024–26)\n\n{len(X0):,} legs; dv20 joined for {X0.dv20.notna().mean():.1%}. '
      f'The median leg\'s dv20 = \\${X0.dv20.median() / 1e6:.2f}M (p25 \\${X0.dv20.quantile(.25) / 1e6:.2f}M, p75 \\${X0.dv20.quantile(.75) / 1e6:.2f}M).\n')
BANDS = [0, 2e5, 1e6, 5e6, 2e7, 1e18]; LAB = ['< \\$200k', '\\$200k–1M', '\\$1–5M', '\\$5–20M', '≥ \\$20M']
for X in S.values(): X['band'] = pd.cut(X.dv20, BANDS, right=False, labels=LAB)
print('Without the cover cap the sim chases runaways: PLYX 2026-02-17 (\\$2.39 → \\$76.29, a real move) covered at \\$25–39 on a \\$3.48 short. All PFs below use the CAPPED cover; '
      'the uncapped all-legs PF for comparison: ' + ' · '.join(f'\\${N // 1000}k {pf(S[N].yr_unc):.2f} → {pf(S[N].yr_):.2f}' for N in NS) + '.\n')
print('## By the 20-min \\$ volume — real PF on the filled shares (filled share of the order) · the \\$ P&L PF\n')
print('| dv20 | legs | the model (\\$5k VWAP) PF | ' + ' | '.join(f'\\${N // 1000}k' for N in NS) + ' |\n|---|---|---|' + '---|' * len(NS))
for b in LAB + ['all']:
    m = (X0.band == b) if b != 'all' else X0.dv20.notna() | X0.dv20.isna()
    cells = [f'{pf(S[N].yr_[m]):.2f} ({S[N].q[m].mean():.0%}) · {pf(S[N].pnl[m]):.2f}' for N in NS]
    print(f'| {b} | {m.sum():,} | {pf(X0.y[m]):.2f} | ' + ' | '.join(cells) + ' |')
print('\n## The \\$ deployed and earned per leg (mean) — and the mean real %\n')
print('| dv20 | ' + ' | '.join(f'\\${N // 1000}k: \\$ filled · \\$ P&L · mean %' for N in NS) + ' |\n|---|' + '---|' * len(NS))
for b in LAB + ['all']:
    m = (X0.band == b) if b != 'all' else X0.dv20.notna() | X0.dv20.isna()
    print(f'| {b} | ' + ' | '.join(f'\\${S[N].dep[m].mean():,.0f} · \\${S[N].pnl[m].mean():+,.0f} · {S[N].yr_[m].mean():+.2f}' for N in NS) + ' |')
print('\n## The size\'s cost — the real mean % vs \\$5k on the same legs, and the time to fill the entry (median s)\n')
print('| dv20 | ' + ' | '.join(f'\\${N // 1000}k: Δ mean % vs \\$5k · entry s · cover taker share' for N in NS[1:]) + ' |\n|---|' + '---|' * (len(NS) - 1))
for b in LAB + ['all']:
    m = (X0.band == b) if b != 'all' else X0.dv20.notna() | X0.dv20.isna()
    cells = []
    for N in NS[1:]:
        both = m & S[N].yr_.notna() & X0.yr_.notna()
        cells.append(f'{(S[N].yr_[both] - X0.yr_[both]).mean():+.2f} · {S[N][f"t_{K}"][m].median():.0f} · {S[N][f"xtk_{K}|patient"][m].mean():.0%}')
    print(f'| {b} | ' + ' | '.join(cells) + ' |')
print('\n## The day\'s \\$ P&L at each size (the sum over the legs of a day; the 5 % short cap not applied)\n')
print('| size | days | mean \\$/day | median | the worst day | the best day | days > 0 |\n|---|---|---|---|---|---|---|')
for N in NS:
    d = S[N].groupby('day1').pnl.sum()
    print(f'| \\${N // 1000}k | {len(d):,} | \\${d.mean():+,.0f} | \\${d.median():+,.0f} | \\${d.min():+,.0f} | \\${d.max():+,.0f} | {(d > 0).mean():.0%} |')
print('\n## The cost of size by PARTICIPATION — the leg ÷ dv20, pooled over the four sizes\n')
print('Δ = the real mean % at that size − the real mean % at \\$5k on the same leg (pp; the \\$5k fill itself is ~0.25 pp off the model, §49bh); PF = the real PF '
      'of those legs at that size.\n\n| leg ÷ dv20 | legs × sizes | Δ mean % vs \\$5k (median · mean) | real PF | cover taker share |\n|---|---|---|---|---|')
P = pd.concat([S[N].assign(N=N, part=N / S[N].dv20, d=S[N].yr_ - X0.yr_) for N in NS[1:]])
pb = pd.cut(P.part, [0, 0.0025, 0.005, 0.01, 0.025, 0.05, 0.1, 1e9], labels=['< 0.25 %', '0.25–0.5 %', '0.5–1 %', '1–2.5 %', '2.5–5 %', '5–10 %', '> 10 %'])
for b in pb.cat.categories:
    x = P[pb == b]
    print(f'| {b} | {len(x):,} | {x.d.median():+.2f} · {x.d.mean():+.2f} | {pf(x.yr_):.2f} | {x[f"xtk_{K}|capped"].mean():.0%} |')
print('\n**The worst days** are correlated squeezes, not sim artifacts: 2026-08-03 = 23 legs, 19 stopped, mostly sub-\\$1 (RITR \\$0.10: one tick = 10 %); '
      'at \\$100k a leg that day is \\$2.3M of shorts — far past the 5 % per-position cap, which this table does not apply.')
