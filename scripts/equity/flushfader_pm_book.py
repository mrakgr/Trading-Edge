#!/usr/bin/env python3
r"""§49av — FlushFaderV2's RULES on the PREMARKET (2026-12-25, user: "taking the FlushFader system rules and applying them the stocks that are active in the premarket
to see if there is any edge there"). The engine (TradingEdge.FlushFaderV2 + --session-start-sec / --allow-premarket-entry) in BASE mode (every gate off) with entries
04:00–09:30 on data/equity/flushfader/pm_candidates.parquet; here the production mask of flushfaderv2_reference.py applied post hoc, unchanged except:
  · no retail-share gate (BJZZ reads 0 in the extended hours, §49an) — and no 09:45 column anywhere (lookaheads before 09:45)
  · no sizing (equal units); the book = raw px ≥ \$1 + mc = 1 greedy per ticker-day, as production
Return = ret_exit + 2 × 0.1c credit / entry (the reference's), %. Compared with the production RTH reference book where it exists.
    cd research && python3 scripts/equity/flushfader_pm_book.py [trips glob] > data/equity/flushfader/pm_book.md"""
import sys, numpy as np, pandas as pd, duckdb
TR = sys.argv[1] if len(sys.argv) > 1 else 'data/equity/flushfader/base_pm/*.parquet'
con = duckdb.connect(); con.execute("SET memory_limit='6GB'")
D = con.execute(f"""
    SELECT symbol, trade_date::VARCHAR AS trade_date, signal_sec, entry_sec, exit_sec, entry_px, exit_px, ret_exit, signal_vwap,
           volat_20m * 1e4 AS volat, gap_60, halts_today AS ht, secs_since_halt AS ssh, chg_since_run_first_low AS crf, consol_5m_lag1m,
           abs(eff_10m) AS eff10a, bars_since_high, vol_10_bar, vol_60_bar, vol_1200_bar, dlv_1200, dlv2_1200, sess_low
    FROM read_parquet('{TR}') WHERE gap_60 < 40 AND lows_since_first_low_300 >= 6 AND lows_since_first_low_180 >= 3 AND signal_sec < 34200
    ORDER BY symbol, trade_date, signal_sec""").df()
def nz(m): return np.where(np.isnan(m.astype(float)), False, m).astype(bool)
with np.errstate(divide='ignore', invalid='ignore'):
    v10r = (D.vol_10_bar.values / 10.0) / (D.vol_60_bar.values / 60.0)
    mean = D.dlv_1200.values / D.vol_1200_bar.values; var = D.dlv2_1200.values / D.vol_1200_bar.values - mean * mean
    z20 = np.where(var > 0, (np.log(D.signal_vwap.values) - mean) / np.sqrt(np.where(var > 0, var, 1.0)), np.nan)
    dslo = D.signal_vwap.values / D.sess_low.values - 1.0
M = (~np.isnan(D.ret_exit.values.astype(float)) & nz(D.volat.values >= 40) & nz(D.eff10a.values >= 0.15) & nz(v10r >= 0.75) & nz(z20 < -1.5)
     & nz(D.crf.values <= -0.002) & nz(D.consol_5m_lag1m.values <= 0.22))
M &= ~(nz(D.volat.values >= 140) & nz(D.gap_60.values >= 4)); M &= ~(nz(D.ht.values >= 4) & nz(D.ssh.values < 300))
M &= ~(nz(dslo > 0) & nz(dslo <= 0.03)); M &= nz(D.bars_since_high.values >= 300)
T = D[M].reset_index(drop=True)
keep = np.zeros(len(T), bool); last_key = None; last_ext = -1
for i, r in enumerate(T.itertuples()):
    key = (r.symbol, r.trade_date)
    if key != last_key: last_key = key; last_ext = -1
    if r.entry_px >= 1.0 and r.entry_sec >= last_ext: keep[i] = True; last_ext = r.exit_sec
B = T[keep].copy(); B['R'] = (B.ret_exit + 2 * 0.001 / B.entry_px) * 100
B['era'] = np.select([B.trade_date <= '2020-12-31', B.trade_date <= '2023-12-31'], ['2016–20', '2021–23'], '2024–26')
B['win'] = np.where(B.signal_sec < 25200, '04:00–07:00', '07:00–09:30'); B['held'] = (B.exit_sec - B.entry_sec) / 60
B['over'] = B.exit_sec < B.entry_sec          # the next-open exit (exit_sec of the next session)
def pf(x):
    x = np.asarray(x); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
def line(lab, x): return f'| {lab} | {len(x):,} | {x.R.mean():+.2f} | {pf(x.R):.2f} | {(x.R > 0).mean():.0%} | {x.R.min():.0f} | {x.held.median():.0f} |'
print(f'# §49av FlushFaderV2\'s rules on the premarket ({TR}): {len(D):,} engine trips → {len(T):,} through the mask → {len(B):,} in the mc = 1 book\n')
print('| slice | trades | mean % | PF | win | worst | median held, min |\n|---|---|---|---|---|---|---|')
print(line('all', B))
for k, x in B.groupby('era'): print(line(k, x))
for k, x in B.groupby('win'): print(line(k, x))
for k, x in B.groupby(pd.cut(B.entry_px, [1, 2, 5, 10, 1e9], right=False), observed=True): print(line(f'entry ${k.left:g}–{"" if k.right > 1e8 else f"${k.right:g}"}', x))
try:
    P = pd.read_parquet('data/flushfaderv2/flushfaderv2_reference_book.parquet'); P['R'] = (P.ret_exit + 2 * 0.001 / P.entry_px) * 100
    P['held'] = (P.exit_sec - P.entry_sec) / 60; print(line('(the production RTH book, for reference)', P))
except Exception as ex: print(f'(no production book: {ex})')
