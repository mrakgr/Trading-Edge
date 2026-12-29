#!/usr/bin/env python3
r"""GH-62 — DawnFader's MANY-LOSING-LEG days after the open: does U0930 trade them? (2026-12-29, user: "During the DawnFader research we observed that
those trades which have had many legs in the premarket and were losers faded nicely after the open. Do the current rules capture those adequately?")
The days: DawnFader's one-position book (§49bp's legs, dawnfader_mae.parquet: 04:00–07:00 entries, the capped 3-sd stop; y180 = the leg's %,
tx180 > 0 = stopped). Per ticker-day: legs, losing legs, Σ %. After the open: the short from the official-open proxy (the first 09:30 1 s VWAP)
to the last 1 s VWAP before 15:30 (o2x, gross %), for EVERY day; and, where the day is a GapFader HV event, U0930's universe / rule and its
production-exit return. PF − 1 (n) / mean, by era where it matters.
    cd research && python3 scripts/equity/gaphv_dawn_legs.py > data/equity/gaphv/dawn_legs.md 2> logs/gaphv_dawn_legs.log
"""
import io, contextlib, sys, os, numpy as np, pandas as pd, duckdb
from multiprocessing import Pool
sys.path.insert(0, 'scripts/equity')
with contextlib.redirect_stdout(io.StringIO()):
    from gaphv_exits import pf
TAPE = 'data/intraday_1s_slim'
L = pd.read_parquet('data/news/ah_spikers/dawnfader_mae.parquet')
G = L.groupby(['ticker', 'day1']).agg(legs=('y180', 'size'), losers=('y180', lambda x: int((x < 0).sum())), stopped=('tx180', lambda x: int((x > 0).sum())),
                                        dawn=('y180', 'sum')).reset_index()
def job(args):
    d, tick = args
    f = f'{TAPE}/{d}.parquet'
    if not os.path.exists(f): return None
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=2")
    R = con.execute(f"""SELECT ticker, arg_min(vwap, bucket) FILTER (WHERE bucket >= 34200) AS o, arg_max(vwap, bucket) FILTER (WHERE bucket < 55800 AND bucket >= 34200) AS x,
                               arg_max(vwap, bucket) FILTER (WHERE bucket < 34200) AS pre FROM read_parquet('{f}')
                        WHERE ticker IN (SELECT unnest(?)) AND volume > 0 AND vwap > 0 AND bucket >= 14400 AND bucket < 55800 GROUP BY ticker""", [tick]).df()
    con.close(); R['day1'] = d; return R
if __name__ == '__main__':
    with Pool(6) as p: R = pd.concat([r for r in p.map(job, [(d, list(g.ticker)) for d, g in G.groupby('day1')]) if r is not None])
    G = G.merge(R, on=['ticker', 'day1'], how='left'); G['o2x'] = 100 * (1 - G.x / G.o)
    G['d'] = pd.to_datetime(G.day1).dt.date
    A = pd.read_parquet('data/equity/gaphv/ewma_books.parquet'); U = A[A.side == 'U0930'][['ticker', 'd', 'y', 'rule']]
    E = pd.read_parquet('data/equity/gaphv/events.parquet', columns=['ticker', 'd', 'gap', 'rvpm', 'dv60', 'open', 'u0930']); E['d'] = pd.to_datetime(E.d).dt.date
    G = G.merge(E, on=['ticker', 'd'], how='left').merge(U, on=['ticker', 'd'], how='left')
    G['event'] = G.gap.notna(); G['univ'] = G.y.notna(); G['rule'] = G.rule.fillna(False).astype(bool)
    G['yr'] = pd.to_datetime(G.day1).dt.year
    G['lb'] = pd.cut(G.losers, [-1, 0, 1, 2, 4, 99], labels=['0', '1', '2', '3–4', '5+'])
    print('# GH-62 — DawnFader\'s losing-leg days after the open, and U0930\n')
    print(__doc__.split('\n\n')[0].split('\n', 1)[1].replace('\n', ' ') + '\n')
    print(f'{len(G):,} DawnFader ticker-days ({G.day1.min()} … {G.day1.max()}), {G.legs.sum():,} legs.\n')
    def s(x): x = x[np.isfinite(x)]; return f'{pf(x) - 1:+.2f} · {x.mean():+.2f} %' if len(x) else '—'
    print('| losing legs before 07:00 | days | the DawnFader day Σ % | open → 15:30 short: PF − 1 · mean | a GapFader HV event | in U0930\'s universe | in U0930\'s rule | U0930 rule, production y |')
    print('|---|---|---|---|---|---|---|---|')
    for k, g in G.groupby('lb', observed=True):
        print(f'| {k} | {len(g):,} | {g.dawn.mean():+.1f} | {s(g.o2x.values)} | {g.event.mean():.0%} | {g.univ.mean():.0%} | {g.rule.mean():.0%} | {s(g[g.rule].y.values)} ({g.rule.sum()}) |')
    print('\n**Why not in the universe** (the days with ≥ 2 losing legs):\n')
    H = G[G.losers >= 2]
    print(f'- not a GapFader HV event at all: {(~H.event).mean():.0%} (open < \\$1 on {((~H.event) & (H.o < 1)).mean():.0%} of all; the rest: dv60 < \\$500k / no gap event)')
    print(f'- an event but not U0930 (gap < +2 % or pm rvol < 0.5, or a gap-down): {(H.event & ~H.univ).mean():.0%}')
    print(f'- in the universe, not the rule (score < +3 % / earnings / takeover): {(H.univ & ~H.rule).mean():.0%}')
    print(f'- in the rule: {H.rule.mean():.0%}\n')
    print('**The ≥ 2-losing-leg days\' open → 15:30 short by group**\n\n| group | days | PF − 1 · mean |\n|---|---|---|')
    for lab, m in (('all', H.o2x.notna()), ('not an event, open ≥ \\$1', ~H.event & (H.o >= 1)), ('not an event, open < \\$1', ~H.event & (H.o < 1)),
                   ('event, not U0930', H.event & ~H.univ), ('U0930 universe, not rule', H.univ & ~H.rule), ('U0930 rule', H.rule)):
        g = H[m]; print(f'| {lab} | {len(g):,} | {s(g.o2x.values)} |')
    print('\n**By year (≥ 2 losing legs, open → 15:30)**\n\n| year | days | PF − 1 · mean |\n|---|---|---|')
    for y, g in H.groupby('yr'): print(f'| {y} | {len(g)} | {s(g.o2x.values)} |')
    G.to_parquet('data/equity/gaphv/dawn_legs.parquet', index=False)
