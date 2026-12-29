#!/usr/bin/env python3
r"""GH-66 — the opening shorts' DAILY P&L against the other books (2026-12-29, GH-45's open item: "the daily P&L correlation with the other books").
Daily P&L per book, in units × % (each trade's return × its book weight; a day without trades = 0), on the common calendar (the 1 s corpus's days):
  U0930 / D0930   GH-45/46's rule books, production exits (ewma_books), units 1 (and U0930 × 2 when pm trend ≤ −4.4 %, the GH-60 ruling)
  FlushFader      data/flushfaderv2/flushfaderv2_reference_book.parquet: ret_exit × multiplier (long)
  LowFader / SpikeFader / Snoozer   data/flushfader_gate_review/*_reference_book.parquet: ret × weight (Snoozer: the side-signed `ret`, by trade date)
  News            data/news/portfolio_trades.parquet: p5k / 5,000 (2023-09 …)
Pearson ρ of the daily series (all days; and the days both traded), and the others' P&L on U0930 + D0930's worst 5 % days.
    cd research && python3 scripts/equity/gaphv_book_corr.py > data/equity/gaphv/book_corr.md 2> logs/gaphv_book_corr.log
"""
import glob, os, numpy as np, pandas as pd
G = 'data/flushfader_gate_review'
cal = sorted(os.path.basename(f)[:10] for f in glob.glob('data/intraday_1s_slim/*.parquet'))
S = {}
A = pd.read_parquet('data/equity/gaphv/ewma_books.parquet'); A = A[A.rule & A.side.isin(['U0930', 'D0930'])].copy()
F = pd.read_parquet('data/equity/gaphv/features.parquet', columns=['ticker', 'd', 'pm_trend']); F['d'] = pd.to_datetime(F.d).dt.date
A = A.merge(F, on=['ticker', 'd'], how='left'); A['ds'] = A.d.astype(str)
for side in ('U0930', 'D0930'):
    B = A[A.side == side]; w = np.where((side == 'U0930') & (B.pm_trend <= -0.0441), 2.0, 1.0)
    S[side] = pd.Series(w * B.y.values, index=B.ds.values).groupby(level=0).sum()
f = pd.read_parquet('data/flushfaderv2/flushfaderv2_reference_book.parquet'); S['FlushFader'] = pd.Series(100 * f.ret_exit.values * f.multiplier.values, index=f.trade_date.astype(str).values).groupby(level=0).sum()
for nm, fn, rc in (('LowFader', 'lowfader', 'ret_exit'), ('SpikeFader', 'spikefader', 'ret_exit'), ('Snoozer', 'snoozer', 'ret')):
    d = pd.read_parquet(f'{G}/{fn}_reference_book.parquet'); S[nm] = pd.Series(100 * d[rc].values * d.weight.values, index=d.trade_date.astype(str).str[:10].values).groupby(level=0).sum()
n = pd.read_parquet('data/news/portfolio_trades.parquet'); S['News'] = pd.Series(100 * n.p5k.values / 5000, index=pd.to_datetime(n.day).dt.strftime('%Y-%m-%d').values).groupby(level=0).sum()
span = {k: (v.index.min(), v.index.max()) for k, v in S.items()}
print('# GH-66 — the opening shorts\' daily P&L against the other books\n')
print(__doc__.split('\n\n')[0].split('\n', 1)[1].replace('\n', ' ') + '\n')
print('| book | span | trade days | mean daily P&L on its days (units × %) |\n|---|---|---|---|')
for k, v in S.items(): print(f'| {k} | {span[k][0]} … {span[k][1]} | {len(v):,} | {v.mean():+.2f} |')
print()
OPEN = ['U0930', 'D0930']; OTH = ['FlushFader', 'LowFader', 'SpikeFader', 'Snoozer', 'News']
def frame(a, b):
    lo, hi = max(span[a][0], span[b][0]), min(span[a][1], span[b][1]); days = [d for d in cal if lo <= d <= hi]
    return pd.DataFrame({a: S[a].reindex(days).fillna(0), b: S[b].reindex(days).fillna(0)})
print('**ρ of the daily P&L** — all days of the common span (no trade = 0) · the days both traded (n)\n')
print('| | ' + ' | '.join(OTH + ['the other opening book']) + ' |\n|---|' + '---|' * (len(OTH) + 1))
for o in OPEN:
    cells = []
    for b in OTH + [('D0930' if o == 'U0930' else 'U0930')]:
        X = frame(o, b); both = (X[o] != 0) & (X[b] != 0)
        cells.append(f'{X[o].corr(X[b]):+.3f} · {X[both][o].corr(X[both][b]):+.2f} ({both.sum()})' if both.sum() >= 10 else f'{X[o].corr(X[b]):+.3f} · — ({both.sum()})')
    print(f'| {o} | ' + ' | '.join(cells) + ' |')
# the bad days
O = (S['U0930'].add(S['D0930'], fill_value=0))
lo, hi = '2020-01-02', '2026-07-17'; days = [d for d in cal if lo <= d <= hi]
Ob = O.reindex(days).fillna(0); traded = Ob[Ob != 0]; worst = traded[traded <= traded.quantile(0.05)].index
print(f'\n**The other books on the opening shorts\' WORST 5 % days** ({len(worst)} of {len(traded):,} traded days, {lo} … {hi}; the opening books\' mean '
      f'{Ob[worst].mean():+.1f} on them)\n\n| book | its mean P&L on those days | its mean on all its traded days | share of those days it lost |\n|---|---|---|---|')
for b in OTH:
    v = S[b].reindex(days).fillna(0); vt = v[v != 0]; w_ = v[worst]
    print(f'| {b} | {w_.mean():+.2f} | {vt.mean() * len(vt) / len(days):+.2f} (per calendar day) | {(w_ < 0).mean():.0%} (traded {(w_ != 0).mean():.0%}) |')
tot = sum(S[b].reindex(days).fillna(0) for b in OTH)
print(f'| all five | {tot[worst].mean():+.2f} | {tot.mean():+.2f} | {(tot[worst] < 0).mean():.0%} |')
