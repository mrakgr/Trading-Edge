#!/usr/bin/env python3
r"""§42 — the NEWS PORTFOLIO on one margin account (user 2026-12-15: "Before we deploy these systems, we're going to have to do a whole
portfolio sim to make sure that reverse splits aren't blocking any of the other news trades due to lack of margin").
Every news book's real-fill trades (both eras) on one timeline, sized and admitted by the OMS L2 rules (TradingEdge.Oms/Sizer.fs):
  units      min(pf1, ClipHi 2), pf1 = the book's PF − 1 (the spike fade: 0.58 on the minute-3 leg, the z add raising it to 1.40)
  notional   units × 15 % × equity (constant equity per scenario — no compounding)
  capacity   Σ units ≤ MaxUnits 13 and Σ notional × marginRequired ≤ MarginBudget 1.0 × equity; marginRequired (`houseMargin`): short
             < \$5 max(\$2.50/sh, 100 %), ≥ \$5 max(\$5/sh, 30 %); long 50 %, 100 % under \$3
  admission  in time order; a signal that does not fit is SCALED to what fits; below MinNotional \$2,500 it is refused
  P&L        the research P&L at \$5k × the admitted notional / \$5k
Holds: the spike fade from its entry fill to its z + 4 stop or 16:00; the 30-min shorts (RS, offering, guidance: exit step30 fb1800)
until signal + 60 min (conservative); the 30-min longs (contract, sales breakout, 13D, cash takeover: step10 fb300) until signal + 35 min.
    cd research && python3 scripts/news/news_portfolio_sim.py > data/news/portfolio_sim.md 2> logs/news_portfolio_sim.log
"""
import io, contextlib, sys
sys.argv = sys.argv[:1]
import numpy as np, pandas as pd

# ---- the books ----
usrc = open('scripts/news/news_fade_unified.py').read().split("rows = []\nfor k0, k1 in")[0].replace("CMD = sys.argv[1]; sys.argv = sys.argv[:1]", "CMD = 'report'")
g1 = {}
with contextlib.redirect_stdout(io.StringIO()): exec(usrc, g1)
X = g1['S_step']; KS = g1['K']; pf = g1['pf']
X = X.assign(t_in=X.t0 + X['t_' + KS], px_in=X['px_' + KS], t_out=X.stop_step.fillna(57600).clip(upper=57600))
A = X[(X.gap60 < 5) & (X.k == 3)].sort_values('k').drop_duplicates('base')
AD = X[(X.z <= -1.15) & (X.gap60 < 5) & (X.k >= 5) & (X.k <= 9) & X.base.isin(set(A.base))].sort_values('k').drop_duplicates('base')
u1, u2 = pf(A.p) - 1, pf(AD.p) - 1
T = [pd.DataFrame(dict(book='spike fade', leg='first', day=A.day, t_in=A.t_in, t_out=A.t_out, side='short', px=A.px_in, p5k=A.p, units=u1, era=A.era.str.lower())),
     pd.DataFrame(dict(book='spike fade', leg='add', day=AD.day, t_in=AD.t_in, t_out=AD.t_out, side='short', px=AD.px_in, p5k=AD.p, units=u2 - u1, era=AD.era.str.lower()))]
hsrc = open('scripts/news/news_hold_rule.py').read().split("con = duckdb.connect()")[0]
g2 = {}
with contextlib.redirect_stdout(io.StringIO()): exec(hsrc, g2)
R = g2['R']
for bk, nm in (('reverse split', 'reverse-split short'), ('deep-discount offering', 'deep-discount offering short'), ('guidance lowered', 'guidance-lowered short')):
    g = R[R.book == bk]
    T.append(pd.DataFrame(dict(book=nm, leg='', day=g.day, t_in=g.t_in, t_out=g.t0 + 3600, side='short', px=g.px, p5k=g.ib, units=np.nan, era=g.era)))
ssrc = open('scripts/news/stops_all_books.py').read().split("con = duckdb.connect()")[0]
g3 = {}
with contextlib.redirect_stdout(io.StringIO()): exec(ssrc, g3)
for k in ('sales breakout long (≥ 50 %)', '13D take-private long'):
    g = g3['B'][k]
    T.append(pd.DataFrame(dict(book=k.replace(' (≥ 50 %)', ''), leg='', day=g.day, t_in=g.t_in, t_out=g.t0 + 2100, side='long', px=g.px, p5k=g.ib, units=np.nan, era=g.era)))
C = pd.read_parquet('data/news/contract_heat/deal_book.parquet')
C = C[(C.adv20 >= 20e6) & (C.adv20 < 100e6) & (C.h5 >= 1.5) & ~(C.deal_mc < 0.03)]
T.append(pd.DataFrame(dict(book='contract long', leg='', day=C.day, t_in=C.t_in, t_out=C.t0 + 2100, side='long', px=C.px, p5k=C.ib, units=np.nan, era=C.era)))
pl_ib, ld = g3['pl_ib'], g3['ld']
for simf, evf, era in (('data/news/pr_fill_takeover_bz/sim.parquet', 'data/news/pr_study/takeover_events.parquet', 'benzinga'),
                       ('data/news/pr_fill_takeover_nw/sim.parquet', 'data/news/pr_study_nw/takeover_events.parquet', 'newsware')):
    d = ld(simf); d['id'] = d.id.astype(str)
    E = pd.read_parquet(evf)[['id', 'deal_px']]; E['id'] = E.id.astype(str)
    d = d.merge(E, on='id'); d = d[(d.deal_px / d.s - 1) >= 0.10].reset_index(drop=True)
    r = pl_ib(d, 'take|500bp', 'step10 fb300', 'long'); f = r.f.astype(bool).values
    T.append(pd.DataFrame(dict(book='cash-takeover long', leg='', day=d.day[f], t_in=(d.t0 + d['t_take|500bp'])[f], t_out=d.t0[f] + 2100, side='long',
                               px=d['px_take|500bp'][f], p5k=r.ib[f], units=np.nan, era=era)))
T = pd.concat(T, ignore_index=True).dropna(subset=['t_in', 'px', 'p5k'])
for bk, g in T[T.book != 'spike fade'].groupby('book'):
    T.loc[g.index, 'units'] = min(2.0, max(0.0, pf(g.p5k) - 1))
T.to_parquet('data/news/portfolio_trades.parquet', index=False)
YRS = 3.2


def req(side, px):
    if side == 'short': return max(1.0, 2.5 / px) if px < 5 else max(0.30, 5.0 / px)
    return 1.0 if px < 3 else 0.5


def simulate(T, equity, rs_cap=None, rs_reserve=None):
    """replay day by day; rs_cap = the most margin one reverse-split short may hold, as a fraction of equity (None = no cap)"""
    out = []
    for d, g in T.groupby('day'):
        ev = sorted([(r.t_in, 1, i) for i, r in g.iterrows()] + [(r.t_out, 0, i) for i, r in g.iterrows()])
        used_m = used_u = 0.0; open_ = {}
        for t, kind, i in ev:
            r = g.loc[i]
            if kind == 0:
                if i in open_: m, u = open_.pop(i); used_m -= m; used_u -= u
                continue
            want = r.units * 0.15 * equity; rq = req(r.side, r.px)
            if rs_cap is not None and r.book == 'reverse-split short': want = min(want, rs_cap * equity / rq)
            room = equity - used_m
            if rs_reserve is not None and r.book == 'reverse-split short': room = rs_reserve * equity - used_m   # RS only below the reserve line
            fit = min(1.0, max(0.0, room / (want * rq)) if want > 0 else 0, max(0.0, (13 - used_u) / r.units) if r.units > 0 else 0)
            got = want * fit
            if got < 2500 or r.units <= 0:
                out.append(dict(i=i, notional=0.0, scaled=fit < 1, refused=True)); continue
            m, u = got * rq, r.units * fit
            used_m += m; used_u += u; open_[i] = (m, u)
            out.append(dict(i=i, notional=got, scaled=fit < 0.999, refused=False))
    O = pd.DataFrame(out).set_index('i')
    S = T.join(O)
    S['pnl'] = S.p5k * S.notional / 5000
    S['pnl_free'] = S.p5k * (S.units * 0.15 * equity) / 5000                 # what it would make with no capacity limit
    return S


print('# §42 — the news portfolio on one margin account (OMS L2 sizing and capacity; real-fill trades 2023-09 → 2026-11)\n')
print('pf1 by book: ' + ', '.join(f'{b} {g.units.iloc[0]:.2f}' for b, g in T.groupby('book') if b != 'spike fade') + f'; spike fade {u1:.2f} → {u2:.2f} at the add.\n')
for eq in (50000, 75000):
    for nm, TT, cap in (('all books', T, None), ('without the reverse split', T[T.book != 'reverse-split short'], None),
                        ('reverse split capped at 25 % of equity in margin', T, 0.25), ('reverse split only while margin in use < 50 %', T, 'r50'),
                        ('reverse split only while margin in use < 70 %', T, 'r70')):
        S = simulate(TT, eq, cap if not isinstance(cap, str) else None, int(cap[1:]) / 100 if isinstance(cap, str) else None)
        rows = []
        for bk, g in S.groupby('book'):
            rows.append(dict(book=bk, trades=len(g), refused=int(g.refused.sum()), scaled=int((g.scaled & ~g.refused).sum()),
                             usd_yr=round(g.pnl.sum() / YRS), usd_yr_no_limit=round(g.pnl_free.sum() / YRS), kept=f'{g.pnl.sum() / g.pnl_free.sum():.0%}' if g.pnl_free.sum() else ''))
        rows.append(dict(book='TOTAL', trades=len(S), refused=int(S.refused.sum()), scaled=int((S.scaled & ~S.refused).sum()),
                         usd_yr=round(S.pnl.sum() / YRS), usd_yr_no_limit=round(S.pnl_free.sum() / YRS), kept=f'{S.pnl.sum() / S.pnl_free.sum():.0%}'))
        print(f'## equity \\${eq // 1000}k — {nm}\n'); print(pd.DataFrame(rows).to_markdown(index=False), '\n')
