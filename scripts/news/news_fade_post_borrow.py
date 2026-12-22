#!/usr/bin/env python3
r"""§47f — BORROW for the after-hours fade (§47b-d) and the next-morning short of the big after-hours spikes (§47e) (user
2026-12-22: "Let's research the borrows for these trades before we make any changes to the OMS"). IBKR via iBorrowDesk
(scripts/equity/borrow_check.py --system file; signals data/news/fade_post/borrow_signals_{fadepost,bigspike}.parquet →
data/borrow_ibkr/signals_file_borrow_signals_*.parquet). 2026-12-22 the accounts had 59 units: the big-spike list complete
(21), the fade list 331 of 454 legs (37 units + the cache; 108 'no data' mostly 2025-26, ~90 units after the 12-29/30 renewals).
  KNOWN at the signal: the big-spike open (09:30) → D's first snapshot (~08:50; else the previous day's last); the fade (16:00-
  18:00) → the same rule as the day book (§30t): before 16:39 D's first snapshot, after it D's last.
  BORROWABLE = a line with data and known shares × price ≥ $5k. FEE = annual % at D's close; the fade holds one night (IBKR
  charges a short held over a settlement night: fee × calendar days to the exit / 360).
    cd research && python3 scripts/news/news_fade_post_borrow.py > data/news/fade_post/borrow.md"""
import sys, io, contextlib
import numpy as np, pandas as pd


def pf(x):
    x = x.dropna(); return x[x > 0].sum() / -x[x < 0].sum() if (x < 0).any() else float('inf')


def cell(y, yrs=3.2, usd=False):
    y = y.dropna(); s = y.sort_values(ascending=False)
    if not len(y): return '—'
    return (f"\\${y.sum() / yrs:,.0f}/yr · " if usd else '') + f"{(y.mean() / 50 if usd else y.mean()):+.2f} % · PF {pf(y):.2f} ({pf(s.iloc[3:]):.2f}) · {len(y)}"


print('# §47f — IBKR borrow for the after-hours fade and the next-morning big-spike short\n')
# ---- the big spikes (model, gross, % per trade)
B = pd.read_parquet('data/borrow_ibkr/signals_file_borrow_signals_bigspike.parquet')
X = pd.read_parquet('data/news/fade_post/bigspike_nextday.parquet'); X = X[X.spike >= 0.5]
B['y'] = B.ret / 100
B['ok'] = (B.status == 'ok') & (B.avail_known * B.px >= 5000)
B['easy'] = B.ok & (B.fee < 5)
print('## the next-morning short of after-hours spikes ≥ +50 % (short at the 09:30 $5k VWAP → close; model, gross)\n')
print(f"{len(B)} signals: status {B.status.value_counts().to_dict()}; known shares ≥ $5k on {B.ok.sum()} ({B.ok.mean():.0%}).\n")
print('| borrow | mean % · PF (w/o top 3) · n |\n|---|---|')
for nm, g in (('all', B), ('borrowable (≥ $5k known before the open)', B[B.ok]), ('… fee < 5 %', B[B.easy]), ('… fee ≥ 5 %', B[B.ok & ~B.easy]),
              ('NOT borrowable (no line / no data / < $5k)', B[~B.ok])):
    print(f'| {nm} | {cell(g.y)} |')
k = B[B.ok]
print(f"\nThe borrowable ones: fee at D's close median {k.fee.median():.1f} %, p75 {k.fee.quantile(.75):.1f} %, p90 {k.fee.quantile(.9):.1f} % "
      f"(a same-day cover pays none at IBKR); known shares median {k.avail_known.median():,.0f} (× price median ${(k.avail_known * k.px).median():,.0f}).")
print('\n' + B.sort_values('date')[['date', 'ticker', 'px', 'y', 'status', 'avail_known', 'fee']].assign(
    y=lambda d: d.y.round(1), px=lambda d: d.px.round(2), fee=lambda d: d.fee.round(1)).to_markdown(index=False))

# ---- the after-hours fade (real fills, $ per $5k leg)
argv = sys.argv; sys.argv = ['x', 'report']
src = open('scripts/news/news_fade_post_fills.py').read(); src = src[:src.index("YRS = 3.2")]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
sys.argv = argv
A = pd.read_parquet('data/news/fade_post/post.parquet')[['id', 'spike_hi', 'p_0']].drop_duplicates('id')
F = F.merge(A, on='id', how='left'); F['spike'] = F.spike_hi / F.p_0 - 1
W = pd.read_parquet('data/borrow_ibkr/signals_file_borrow_signals_fadepost.parquet')
W['day'] = W.date.dt.strftime('%Y-%m-%d')
F = F.merge(W[['ticker', 'day', 'status', 'avail_open', 'avail_close', 'avail_prev', 'fee', 'hold_days']], on=['ticker', 'day'], how='left')
av = np.where(F.sig < 16 * 3600 + 39 * 60, F.avail_open.fillna(F.avail_prev), F.avail_close)
F['has'] = F.status.isin(['ok', 'no line', 'not requestable'])            # 'no data' = the window not bought yet
F['ok'] = (F.status == 'ok') & (av * F.epx >= 5000)
F['fee_usd'] = np.where(F.ok, F.fee.fillna(0) / 100 * F.hold_days.fillna(1).clip(lower=1) / 360 * F.epx * F.q, 0.0)
F['p_net'] = F.p_nclose - F.fee_usd
H = F[F.has]
yrs = 3.2 * len(H) / len(F)                      # the legs with borrow data, as a share of the 3.2 years
print(f"\n## the after-hours fade (real fills, held to the next close; {len(H)} of {len(F)} legs have borrow data, every year — \$/yr scaled to that share)\n")
print(f"Known shares ≥ $5k at the signal: {H.ok.sum()} of {len(H)} ({H.ok.mean():.0%}); 'no line' {(H.status == 'no line').sum()}. "
      f"Fee at D's close (the borrowable): median {H[H.ok].fee.median():.1f} %, p90 {H[H.ok].fee.quantile(.9):.1f} %; one night costs median "
      f"${H[H.ok].fee_usd.median():.2f} a $5k leg (p90 ${H[H.ok].fee_usd.quantile(.9):.2f}).\n")
print(f'| book | all with data | borrowable, net of the fee | not borrowable |\n|---|---|---|---|')
for nm, g in (('all legs', H), ('spike < +50 %', H[H.spike < 0.5]), ('spike < +50 %, first legs', H[(H.spike < 0.5) & (H.leg == 'first')]),
              ('spike < +50 %, adds', H[(H.spike < 0.5) & (H.leg == 'add')]), ('spike ≥ +50 %', H[H.spike >= 0.5])):
    print(f"| {nm} | {cell(g.p_nclose, yrs, True)} | {cell(g[g.ok].p_net, yrs, True)} | {cell(g[~g.ok].p_nclose, yrs, True)} |")
