#!/usr/bin/env python3
r"""HALT GAPS by LENGTH and LIQUIDITY (2026-12-29, user: "are we not counting the halts of 5m?"). The halt-like gaps of halt_gaps_grid.py (≥ 8 empty
30 s slots, after an active / burst / chained stretch), common stocks and ADRs, open ≥ \$1, ≥ 20 prior sessions; artifacts out: early-close days, a slot
in which ≥ 10 tickers start a gap (a feed / market-wide event: circuit breakers, 2024-06-03's NYSE glitch …), 2024-06-03 itself. The reopen jump =
p1 / p0 − 1 (the first 1 s VWAP after / the last before). By the gap's length (8 slots = 4 min: a 5-min LULD pause reads as 4–5 min on the grid) and
by the 60-session median $ volume: the median |jump|, the 99th percentile, the share of reopens ≥ +30 % (a short's loss) and the largest.
    cd research && python3 scripts/equity/halt_gaps_report.py > data/equity/halt_gaps.md 2> logs/halt_gaps_report.log
"""
import duckdb, numpy as np, pandas as pd
G = pd.read_parquet('data/equity/halt_gaps.parquet')
con = duckdb.connect(); con.execute("SET memory_limit='3GB'"); con.execute("SET threads=4")
D = con.execute("""WITH p AS (SELECT ticker, CAST(date AS VARCHAR) d, open, median(close * volume) OVER w AS dv60, count(*) OVER w AS n60
                         FROM 'data/v2/daily_prices.parquet' WHERE date >= DATE '2016-05-01' WINDOW w AS (PARTITION BY ticker ORDER BY date ROWS BETWEEN 60 PRECEDING AND 1 PRECEDING)),
                    t AS (SELECT DISTINCT ticker FROM 'data/v2/ticker_reference.parquet' WHERE type IN ('CS', 'ADRC'))
                   SELECT p.ticker, p.d, p.dv60 FROM p JOIN t USING (ticker) WHERE p.open >= 1 AND p.n60 >= 20 AND p.d >= '2016-08-08'""").df()
EC = set(pd.read_parquet('data/equity/gapfader/census_1223/census.parquet', columns=['date', 'early_close']).query('early_close').date.astype(str).unique())
G = G.merge(D, on=['ticker', 'd'], how='inner')
cnt = G.groupby(['d', 'k0']).ticker.transform('size'); n0 = len(G)
G = G[~G.d.isin(EC) & (cnt < 10) & (G.d != '2024-06-03') & G.p1.notna()].copy()
G['jump'] = 100 * (G.p1 / G.p0 - 1); G['mins'] = G.gap * 0.5
LB = [4, 6, 11, 16, 30, 60, 120, 1e9]; LL = ['4–6 min (the 5-min pause)', '6–11 (one extension)', '11–16', '16–30', '30–60', '60–120', '≥ 120']
DB = [0, 5e5, 2e6, 1e7, 5e7, np.inf]; DL = ['< $0.5M', '$0.5–2M', '$2–10M', '$10–50M', '≥ $50M']
G['lb'] = pd.cut(G.mins, LB, labels=LL, right=False); G['db'] = pd.cut(G.dv60, DB, labels=DL, right=False)
print('# Halt gaps by length and liquidity (the 30 s grid)\n')
print(__doc__.split('\n\n')[0].split('\n', 1)[1].replace('\n', ' ') + '\n')
print(f'{len(G):,} gaps that reopened ({n0 - len(G):,} dropped: artifacts or no reopen), 2016-08 … 2026-12.\n')
def cell(x):
    if len(x) < 5: return f'({len(x)})'
    return f'{len(x):,} · {np.median(np.abs(x)):.1f} % · {np.percentile(np.abs(x), 99):.0f} % · {100 * (x >= 30).mean():.2f} % · {x.max():+.0f} %'
print('## By length (all liquidity): n · median |jump| · p99 |jump| · share ≥ +30 % · the largest up\n\n| gap | all |\n|---|---|')
for l in LL: print(f'| {l} | {cell(G[G.lb == l].jump.values)} |')
print('\n## Length × the 60-session median $ volume (the same cells)\n\n| gap | ' + ' | '.join(DL) + ' |\n|---|' + '---|' * len(DL))
for l in LL:
    print(f'| {l} | ' + ' | '.join(cell(G[(G.lb == l) & (G.db == b)].jump.values) for b in DL) + ' |')
print('\n## The largest UP reopens of the SHORT gaps (< 16 min)\n\n| ticker | day | gap | jump | dv60 |\n|---|---|---|---|---|')
for r in G[G.mins < 16].sort_values('jump', ascending=False).head(12).itertuples():
    print(f'| {r.ticker} | {r.d} | {r.mins:.1f} min | {r.jump:+.0f} % | ${r.dv60 / 1e6:.2f}M |')
