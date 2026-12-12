#!/usr/bin/env python3
r"""LongSnoozer §S55 — a trade that OPENS DOWN: sell at the open (production) or GapFader's exits? (user 2026-12-12: "With LongSnoozer if
the trade opens down would we be better off using the GapFader exits instead?"). The production long book (S50 reference, 2016-08 →
2026-08; entry px_lim_1559_1600, weights per cell). For every trade, on the next session's 1 s tape (data/intraday_1s_slim; no book
trade has a split between its entry and the next open — §S50 audit, 12-12):
  open       the official next open (open_p1 + div_p1) — production
  half-gap   GapFader: a resting sell at open + ½ (entry − open) [opened down; = the gap toward the entry], filled when a 1 s VWAP from
             09:30:01 trades strictly above it; else the \$5k VWAP from 10:00 (GF-106's 10:00 stop)
  entry      the same with the target at the entry price (breakeven)
  10:00      no target: the \$5k VWAP from 10:00 (GF-106's preferred variant)
Returns vs the entry, + dividends; no fees. Opened-down and opened-up trades reported separately.
    cd research && python3 scripts/equity/snoozer_gapdown_exit.py > data/equity/snoozer_gapdown_exit.md 2> logs/snoozer_gapdown_exit.log
"""
import os, re
import duckdb, numpy as np, pandas as pd

B = pd.read_parquet('data/flushfader_gate_review/snoozer_reference_book.parquet')
L = B[B.side == 'long'].copy(); L['d'] = L.trade_date.astype(str).str[:10]
days = sorted(f[:10] for f in os.listdir('data/intraday_1s_slim') if re.match(r'\d{4}-\d{2}-\d{2}\.parquet$', f))
nxt = {d: days[i + 1] for i, d in enumerate(days[:-1])}
L['d1'] = L.d.map(nxt); L = L[L.d1.notna()]
L['entry'] = L.px_lim_1559_1600; L['op'] = L.open_p1 + L.div_p1
con = duckdb.connect(); con.execute("set memory_limit='3GB'; set threads=8")
rows = []
for d1, g in L.groupby('d1'):
    tk = "', '".join(g.symbol.unique())
    bars = con.execute(f"select ticker, bucket, vwap, volume from read_parquet('data/intraday_1s_slim/{d1}.parquet') "
                       f"where ticker in ('{tk}') and bucket between 34200 and 39600 and volume > 0 order by 1, 2").df()
    for r in g.itertuples():
        b = bars[bars.ticker == r.symbol]
        def vwap5k(t0):
            x = b[b.bucket >= t0]
            if not len(x): return np.nan
            dv = (x.vwap * x.volume).cumsum().values; j = min(np.searchsorted(dv, 5000), len(x) - 1)
            y = x.iloc[:j + 1]; return float((y.vwap * y.volume).sum() / y.volume.sum())
        x10 = vwap5k(36000)
        out = dict(symbol=r.symbol, d=r.d, cell=r.cell, weight=r.weight, entry=r.entry, op=r.op, div=r.div_p1, x10=x10)
        for nm, tgt in (('half', r.op + 0.5 * (r.entry - r.op)), ('entry', r.entry)):
            hit = b[(b.bucket >= 34201) & (b.bucket < 36000) & (b.vwap > tgt)]
            out[f'x_{nm}'] = (tgt if len(hit) else x10) if r.op < r.entry else r.op - r.div_p1   # opened up: sell at the open as production
            out[f'hit_{nm}'] = bool(len(hit)) and r.op < r.entry
        rows.append(out)
X = pd.DataFrame(rows)
X['r_open'] = (X.op / X.entry - 1) * 100
for c in ('x10', 'x_half', 'x_entry'): X['r_' + c] = ((X[c] + X['div']) / X.entry - 1) * 100
X.to_parquet('data/equity/snoozer_gapdown_exit.parquet', index=False)


def pf(x): x = np.asarray(x); l = -x[x < 0].sum(); return np.inf if l == 0 else x[x > 0].sum() / l


print('# LongSnoozer §S55 — the exit when the trade opens down (2016-08 → 2026-08, the production long book)\n')
for nm, m in (('OPENED DOWN (open < entry)', X.op < X.entry), ('opened up / flat', X.op >= X.entry), ('all', X.op > 0)):
    S = X[m & X.x10.notna()]
    print(f'## {nm}: {len(S)} trades\n')
    rows = []
    for lab, c in (('sell at the open (production)', 'r_open'), ('½-gap target, else 10:00', 'r_x_half'),
                   ('entry target, else 10:00', 'r_x_entry'), ('10:00 ($5k VWAP), no target', 'r_x10')):
        w = S[c] * S.weight; s = w.sort_values(ascending=False)
        rows.append(dict(exit=lab, mean=round(S[c].mean(), 2), median=round(S[c].median(), 2), win=round((S[c] > 0).mean() * 100, 1),
                         weighted_net=round(w.sum(), 1), PF=round(pf(w), 2), PF_wo3=round(pf(s.iloc[3:]), 2),
                         worst=round(S[c].min(), 1)))
    print(pd.DataFrame(rows).to_markdown(index=False))
    if 'DOWN' in nm:
        print(f"\nthe ½-gap target filled before 10:00 on {S.hit_half.mean():.0%}, the entry target on {S.hit_entry.mean():.0%}")
        S = S.assign(gap=pd.cut(S.r_open, [-100, -10, -5, -2, 0]))
        print('\nby the opening gap (mean %): open vs 10:00 vs ½-gap')
        print(S.groupby('gap', observed=True).agg(n=('r_open', 'size'), open=('r_open', 'mean'), at_1000=('r_x10', 'mean'), half=('r_x_half', 'mean')).round(2).to_markdown())
        print('\nby year, opened down (weighted net: open / 10:00 / ½-gap)')
        S['y'] = S.d.str[:4]
        print(S.groupby('y').apply(lambda g: pd.Series(dict(n=len(g), open=(g.r_open * g.weight).sum(), at_1000=(g.r_x10 * g.weight).sum(),
                                                            half=(g.r_x_half * g.weight).sum())), include_groups=False).round(1).to_markdown())
    print()
