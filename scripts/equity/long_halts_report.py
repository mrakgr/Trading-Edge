#!/usr/bin/env python3
r"""LONG HALTS by liquidity, and whether our stops got out first (2026-12-29, user: "check if trading stocks with high 60d dollar volume makes these
long gap halts less likely … I think PGHL and ZJYL were both pretty illiquid stocks" + "take every halt of 30 minutes or more in the GapFader HV and
SpikeFader books, and see whether the volatility stop had fired before each one").
Events: data/equity/long_halts.parquet (long_halts.py: a ≥ 30 min regular-hours silence after ≥ 60 traded seconds in the 600 s before). A HALT = such an
event whose reopen moved ≥ 10 % (|p1 / p0 − 1|; "no reopen" counted apart) — a quiet stock that simply stopped trading reopens where it left.
Denominator: every common stock / ADR ticker-day with open ≥ $1 and ≥ 20 prior sessions; dv60 = the median close × volume and vol60 = the median
shares of the 60 sessions before (causal). Part 2: the GapFader HV rule books (U0930 / D0930), U1000 / D1000 and SpikeFader's reference book — for every
long silence inside a trade's holding window, whether the trade's exit (the volatility stop or any exit) came before the silence began.
    cd research && python3 scripts/equity/long_halts_report.py > data/equity/long_halts.md 2> logs/long_halts_report.log
"""
import io, contextlib, sys, duckdb, numpy as np, pandas as pd
H = pd.read_parquet('data/equity/long_halts.parquet')
H['jump'] = H.p1 / H.p0 - 1; H['dur'] = (H.t1.astype(float) - H.t0) / 60
con = duckdb.connect(); con.execute("SET memory_limit='3GB'"); con.execute("SET threads=4")
D = con.execute("""WITH p AS (SELECT ticker, CAST(date AS VARCHAR) d, open, volume,
                                median(close * volume) OVER w AS dv60, median(volume) OVER w AS vol60, count(*) OVER w AS n60
                         FROM 'data/v2/daily_prices.parquet' WHERE date >= DATE '2016-05-01' WINDOW w AS (PARTITION BY ticker ORDER BY date ROWS BETWEEN 60 PRECEDING AND 1 PRECEDING)),
                    t AS (SELECT DISTINCT ticker FROM 'data/v2/ticker_reference.parquet' WHERE type IN ('CS', 'ADRC'))
                   SELECT p.ticker, p.d, p.open, p.dv60, p.vol60 FROM p JOIN t USING (ticker) WHERE p.open >= 1 AND p.n60 >= 20 AND p.d >= '2016-08-08'""").df()
H = H.merge(D, on=['ticker', 'd'], how='inner')
# ⚠ ARTIFACTS out: early-close days (the 13:00 close reads as a halt to 16:00), and any minute in which ≥ 10 tickers go silent at once (a feed /
# exchange-wide event: 2024-06-03's NYSE band glitch, 2020-10-14 15:10) — not a single stock's halt
EC = set(pd.read_parquet('data/equity/gapfader/census_1223/census.parquet', columns=['date', 'early_close']).query('early_close').date.astype(str).unique())
H['m'] = (H.t0 // 60).astype(int); cnt = H.groupby(['d', 'm']).ticker.transform('size')
n0 = len(H); H = H[~H.d.isin(EC) & (cnt < 10) & (H.d != '2024-06-03')].copy()     # 2024-06-03: NYSE's LULD glitch (BRK.A at $185 …)
D = D[~D.d.isin(EC)]
H['halt'] = (H.jump.abs() >= 0.10) | H.t1.isna()
print('# Long halts by liquidity, and whether our stops got out first\n')
print(__doc__.split('\n\n')[0].split('\n', 1)[1].replace('\n', ' ') + '\n')
print(f'{len(D):,} ticker-days; {len(H):,} long silences after activity ({n0 - len(H):,} dropped as artifacts: early closes, ≥ 10 tickers silent in one minute), of them {H.halt.sum():,} halts (reopen ≥ ±10 % or none).\n')
def table(col, bins, labels, title):
    D['b'] = pd.cut(D[col], bins, labels=labels, right=False); H['b'] = pd.cut(H[col], bins, labels=labels, right=False)
    print(f'## by {title}\n\n| {title} | ticker-days | halts | per 10,000 days | reopen UP ≥ +30 % (per 10,000) | ≥ +100 % | the largest up |\n|---|---|---|---|---|---|---|')
    for b in labels:
        n = (D.b == b).sum(); h = H[(H.b == b) & H.halt]; up30 = (h.jump >= 0.30).sum(); up100 = (h.jump >= 1.0).sum()
        top = h.sort_values('jump', ascending=False).head(1)
        tops = f'{top.ticker.iloc[0]} {top.d.iloc[0]} {100 * top.jump.iloc[0]:+.0f} %' if len(top) and np.isfinite(top.jump.iloc[0]) else '—'
        print(f'| {b} | {n:,} | {len(h):,} | {1e4 * len(h) / max(n, 1):.1f} | {up30} ({1e4 * up30 / max(n, 1):.2f}) | {up100} | {tops} |')
    print()
table('dv60', [0, 5e5, 2e6, 1e7, 5e7, np.inf], ['< $0.5M', '$0.5–2M', '$2–10M', '$10–50M', '≥ $50M'], 'the 60-session median $ volume')
table('vol60', [0, 1e5, 3e5, 1e6, 5e6, np.inf], ['< 100k sh', '100–300k', '300k–1M', '1–5M', '≥ 5M'], 'the 60-session median share volume')
U = H[H.halt & (H.jump >= 0.30)].sort_values('jump', ascending=False)
print('**The 15 largest reopen jumps UP**\n\n| ticker | day | halted | for | price → reopen | jump | dv60 | vol60 (shares) | open |\n|---|---|---|---|---|---|---|---|---|')
def hms(s): return f'{int(s) // 3600:02d}:{int(s) % 3600 // 60:02d}'
for r in U.head(15).itertuples():
    print(f'| {r.ticker} | {r.d} | {hms(r.t0)} | {r.dur:.0f} min | {r.p0:.2f} → {r.p1:.2f} | {100 * r.jump:+.0f} % | ${r.dv60 / 1e6:.2f}M | {r.vol60 / 1e3:,.0f}k | ${r.open:.2f} |')
print()
# ---- part 2: our books
sys.path.insert(0, 'scripts/equity')
with contextlib.redirect_stdout(io.StringIO()):
    from gaphv_exits import X
V = pd.read_parquet('data/equity/gaphv/volstop6.parquet')[['ticker', 'd', 'pinf_a700_b500_t']]; V['d'] = V.d.astype(str)
S = pd.read_parquet('data/equity/gaphv/gaphv_borrow_signals.parquet'); S['d'] = pd.to_datetime(S.date).dt.strftime('%Y-%m-%d')
E = X[['ticker', 'd', 'u0930', 'd0930', 'u1000', 'd1000']].copy(); E['d'] = E.d.astype(str)
E = E.merge(V, on=['ticker', 'd'], how='left')
rule = {(t, d, s) for t, d, s in zip(S.ticker, S.d, S.tag)}
books = []
for side, flag, t_in in (('U0930', 'u0930', 34200), ('D0930', 'd0930', 34200), ('U1000', 'u1000', 36000), ('D1000', 'd1000', 36000)):
    B = E[E[flag]].copy(); B['book'] = side; B['t_in'] = t_in
    if side.endswith('0930'): B = B[[(t, d, side) in rule for t, d in zip(B.ticker, B.d)]]
    B['t_out'] = np.where(B.pinf_a700_b500_t > 0, B.pinf_a700_b500_t, 55800)     # the volatility stop, else 15:30 (the level stops ignored: later)
    books.append(B[['book', 'ticker', 'd', 't_in', 't_out']])
F = pd.read_parquet('data/flushfader_gate_review/spikefader_reference_book.parquet')
books.append(pd.DataFrame(dict(book='SpikeFader', ticker=F.symbol, d=F.trade_date.astype(str).str[:10], t_in=F.entry_sec, t_out=F.exit_sec)))
Bk = pd.concat(books, ignore_index=True)
J = Bk.merge(H[H.halt], on=['ticker', 'd'])
J = J[(J.t0 >= J.t_in)]                                               # a halt after the entry
J['out_first'] = J.t_out <= J.t0
print('## Part 2 — long halts after OUR entries: did the trade get out first?\n')
print('| book | trades | with a long halt after the entry | out BEFORE it | caught in it | caught: the reopen jump (median / worst up) |\n|---|---|---|---|---|---|')
for b, g in J.groupby('book'):
    n = (Bk.book == b).sum(); g1 = g.sort_values('t0').drop_duplicates(['ticker', 'd'])      # the first long halt after the entry
    c = g1[~g1.out_first]
    print(f'| {b} | {n:,} | {len(g1)} | {g1.out_first.sum()} | {len(c)} | ' + (f'{100 * c.jump.median():+.0f} % / {100 * c.jump.max():+.0f} % |' if len(c) else '— |'))
print('\n**The caught ones** (the short\'s side: an UP jump is a loss)\n\n| book | ticker | day | in | halted | reopen jump |\n|---|---|---|---|---|---|')
C = J[~J.out_first].sort_values('jump', ascending=False).drop_duplicates(['book', 'ticker', 'd'])
for r in C.head(20).itertuples():
    print(f'| {r.book} | {r.ticker} | {r.d} | {hms(r.t_in)} | {hms(r.t0)} → {"close" if pd.isna(r.t1) else hms(r.t1)} | {100 * r.jump:+.0f} % |')
