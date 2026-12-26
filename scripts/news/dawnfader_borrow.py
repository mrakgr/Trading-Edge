#!/usr/bin/env python3
r"""§49bg — DAWNFADER's BORROW (2026-12-26, user: "run the borrow check"). IBKR's borrow (iBorrowDesk; borrow_check.py --system file, 5,638 ticker-days of
§49bf's book) joined to the one-position-per-ticker legs. The signal is before 08:50, so the CAUSAL state is `avail_prev` = the previous trading day's last snapshot
(~16:39 ET; feedback: borrow snapshot timing). D+1's first snapshot (~08:50, `avail_open`) is a lookahead for a 04:00–07:00 entry — shown only to measure the
selection it would add. Same-day covers carry no IBKR borrow fee; the fee is shown as the hard-to-borrow marker.
    cd research && python3 scripts/news/dawnfader_borrow.py > data/news/ah_spikers/dawnfader_borrow.md 2> logs/news_dawnfader_borrow.log"""
import numpy as np, pandas as pd
C = pd.read_parquet('data/news/ah_spikers/dawnfader_seq_book.parquet')
B = pd.read_parquet('data/borrow_ibkr/signals_file_dawnfader_signals.parquet'); B['day1'] = B.date.dt.strftime('%Y-%m-%d')
C = C.merge(B[['ticker', 'day1', 'status', 'avail_prev', 'avail_open', 'avail_low', 'fee', 'line_first']], on=['ticker', 'day1'], how='left')
def pf(x):
    x = np.asarray(x); g, l = x[x > 0].sum(), -x[x < 0].sum(); return g / l if l > 0 else float('inf')
newl = C.line_first.astype(str).str[:10] == C.day1          # a line that starts on D+1 (a new listing / symbol): no previous snapshot
C['dprev'] = C.avail_prev.fillna(0) * C.entry                 # $ available the evening before, at the entry price
C['state'] = np.select([C.status != 'ok', newl & C.avail_prev.isna(), C.avail_prev.fillna(0) <= 0, C.dprev < 5e3, C.dprev < 25e3],
                       ['no IBKR data', 'new line (no evening snapshot)', 'none the evening before', '< $5k the evening before', '$5k–25k'], '≥ $25k')
ORD = ['≥ $25k', '$5k–25k', '< $5k the evening before', 'none the evening before', 'new line (no evening snapshot)', 'no IBKR data']
def row(x): return f'{pf(x.y):.2f} · {x.y.mean():+.1f} % ({len(x):,} legs, {x.groupby(["ticker", "day1"]).ngroups:,} days)' if len(x) else ''
print(f'# §49bg DawnFader\'s borrow — IBKR (iBorrowDesk), the state the evening before (causal for a 04:00–07:00 entry)\n\n{len(C):,} legs on '
      f'{C.groupby(["ticker", "day1"]).ngroups:,} ticker-days. PF · mean % (legs, ticker-days).\n')
print('| the evening before | AH | PM | all | 2024–26 | share of legs |\n|---|---|---|---|---|---|')
for s in ORD:
    x = C[C.state == s]
    print(f'| {s} | {row(x[x.grp == "AH"])} | {row(x[x.grp == "PM"])} | {row(x)} | {row(x[x.era == "2024–26"])} | {len(x) / len(C):.0%} |')
ok = C.state.isin(ORD[:3])
print(f'\n**Borrowable the evening before (any shares): {ok.mean():.0%} of legs, PF {pf(C.y[ok]):.2f} vs the rest {pf(C.y[~ok]):.2f}; the whole book {pf(C.y):.2f}.**\n')
print('## The lookahead the 08:50 snapshot would add (shown, never used)\n\n| evening before → 08:50 | legs | PF |\n|---|---|---|')
for lab, m in (('available → still available', (C.avail_prev > 0) & (C.avail_open > 0)), ('available → 0 by 08:50 (borrowed out)', (C.avail_prev > 0) & (C.avail_open.fillna(0) <= 0)),
               ('none → available by 08:50', (C.avail_prev.fillna(0) <= 0) & (C.avail_open > 0) & (C.status == 'ok')), ('none → none', (C.avail_prev.fillna(0) <= 0) & (C.avail_open.fillna(0) <= 0) & (C.status == 'ok'))):
    print(f'| {lab} | {m.sum():,} | {pf(C.y[m]):.2f} |')
print('\n## The fee (annual %, the hard-to-borrow marker; a same-day cover pays none) — borrowable the evening before\n\n| fee | legs | PF |\n|---|---|---|')
X = C[ok]
for lab, lo, hi in (('< 5 %', 0, 5), ('5–20 %', 5, 20), ('20–50 %', 20, 50), ('50–100 %', 50, 100), ('≥ 100 %', 100, 1e9)):
    m = (X.fee >= lo) & (X.fee < hi); print(f'| {lab} | {m.sum():,} | {pf(X.y[m]):.2f} |')
print('\n## By year — the borrowable share and PF\n\n| year | legs | borrowable the evening before | PF borrowable | PF not | ≥ $25k share |\n|---|---|---|---|---|---|')
for y, x in C.groupby('yr'):
    o = x.state.isin(ORD[:3]); print(f'| {y} | {len(x):,} | {o.mean():.0%} | {pf(x.y[o]):.2f} | {pf(x.y[~o]):.2f} | {(x.state == ORD[0]).mean():.0%} |')
C.to_parquet('data/news/ah_spikers/dawnfader_borrow_book.parquet')
