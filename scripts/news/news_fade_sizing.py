#!/usr/bin/env python3
r"""§46 — SIZING the spike fade by the SPIKE's size (user 2026-12-17: "Before we deploy let's do the sizing feature for the news
spike short."). §30y found spike magnitude a clean sizing feature on the OLD (minute-9) spec; this re-measures it on the FINAL
book (§40t-u, §43: news_portfolio_sim.py's first legs at minute 3 and z adds, z + 4 stops, the step ratchet, out 15:55).
spike_mag = the max 1 s VWAP in minutes 0-1 / P0 − 1 (the spike scans' spike_hi — the live engine's own spike check, known
at minute 2, before the minute-3 entry).
    cd research && python3 scripts/news/news_fade_sizing.py > data/news/fade_sizing.md 2> logs/news_fade_sizing.log
"""
import io, contextlib, sys
import numpy as np, pandas as pd
src = open('scripts/news/news_portfolio_sim.py').read().split("T = pd.concat(T, ignore_index=True)")[0]
g = {}
with contextlib.redirect_stdout(io.StringIO()): exec(src, g)
pf = g['pf']
SP = pd.concat([pd.read_parquet(f'data/news/{t}_spikes/events.parquet')[['id', 'p_0', 'spike_hi']] for t in ('thin', 'liquid')])
SP['id'] = SP.id.astype(str); SP = SP.drop_duplicates('id').rename(columns={'id': 'base'})
def book(X, leg):
    X = X.copy(); X['base'] = X.base.astype(str); X = X.merge(SP, on='base', how='left')
    X['mag'] = X.spike_hi / X.p_0 - 1; X['leg'] = leg; return X
A, AD = book(g['A'], 'first'), book(g['AD'], 'add')
B = pd.concat([A, AD], ignore_index=True)
print('# §46 Sizing the spike fade by the spike\'s size (the final book)\n')
print(f'first legs {len(A)} (spike known {A.mag.notna().sum()}), adds {len(AD)} ({AD.mag.notna().sum()}); spike size median '
      f'{A.mag.median():.0%}, quintiles {", ".join(f"{q:.0%}" for q in A.mag.quantile([.2, .4, .6, .8]))}\n')
EDGES = [0.10, 0.15, 0.20, 0.30, 0.50, 1.0, 99]
def tab(X, nm):
    print(f'## {nm}\n')
    print('| spike | trades | $ | per trade | PF (w/o top 3) | PF − 1 w/o top 5 | Benzinga / NewsWare PF |'); print('|---|---|---|---|---|---|---|')
    b = pd.cut(X.mag, EDGES, right=False)
    for k, x in X.groupby(b, observed=True):
        s = x.p.sort_values(ascending=False)
        print(f'| {k.left:.0%}-{k.right:.0%} | {len(x)} | {x.p.sum():,.0f} | {x.p.mean() / 50:+.2f} % | {pf(x.p):.2f} ({pf(s.iloc[3:]):.2f}) '
              f'| {pf(s.iloc[5:]) - 1 if len(x) > 5 else np.nan:.2f} | {pf(x[x.era == "Benzinga"].p):.2f} / {pf(x[x.era == "NewsWare"].p):.2f} |')
    s = X.p.sort_values(ascending=False)
    print(f'| all | {len(X)} | {X.p.sum():,.0f} | {X.p.mean() / 50:+.2f} % | {pf(X.p):.2f} ({pf(s.iloc[3:]):.2f}) | {pf(s.iloc[5:]) - 1:.2f} | |\n')
tab(A, 'First legs (minute 3)')
tab(AD, 'Adds (minutes 5-9, z ≤ −1.15)')
print('## By year, first legs: PF of spikes < 30 % vs ≥ 30 %\n')
A['yr'] = A.day.astype(str).str[:4]
print(A.groupby('yr').apply(lambda x: pd.Series(dict(n_lo=(x.mag < 0.3).sum(), pf_lo=pf(x[x.mag < 0.3].p), n_hi=(x.mag >= 0.3).sum(), pf_hi=pf(x[x.mag >= 0.3].p))), include_groups=False).round(2).to_markdown(), '\n')
B.to_parquet('data/news/fade_sizing.parquet', index=False)

# ---- §46b the OTHER sizing candidates (user: "Let's check them"): at each leg's own entry second (t0 = release + 60 k)
#   z          the leg's VW z at its minute (the book's; the first leg has no z rule, the add needs ≤ −1.15)
#   slope120 / slope300   OLS of ln vwap (1 s bars) over the last 120 / 300 s, bp a minute (§30p's slope300; negative = still falling)
#   vlast_ref  the last complete minute's shares / max(minute 0, minute 1) (how much of the spike's volume is left)
import duckdb, os
con = duckdb.connect(); con.execute("SET memory_limit='3GB'")
sl = []
for day, g in B.groupby('day'):
    f = f'data/intraday_1s_slim/{day}.parquet'
    if not os.path.exists(f): continue
    tk = "','".join(g.ticker.unique())
    b = con.execute(f"select ticker, bucket, vwap from read_parquet('{f}') where ticker in ('{tk}') and volume > 0 order by ticker, bucket").df()
    for r in g.itertuples():
        x = b[b.ticker == r.ticker]; bk, lp = x.bucket.to_numpy(), np.log(x.vwap.to_numpy())
        o = {'base': r.base, 'leg': r.leg}
        for w in (120, 300):
            m = (bk > r.t0 - w) & (bk <= r.t0)
            if m.sum() >= 10:
                t = (bk[m] - bk[m].mean()) / 60.0
                o[f'slope{w}'] = (t * (lp[m] - lp[m].mean())).sum() / (t * t).sum() * 1e4
        sl.append(o)
B = B.merge(pd.DataFrame(sl), on=['base', 'leg'], how='left')
MN = pd.concat([pd.read_parquet(f'data/news/{t}_spikes/minutes.parquet')[['id', 'k', 'sh']] for t in ('thin', 'liquid')])
MN['id'] = MN.id.astype(str); MN = MN.drop_duplicates(['id', 'k'])
W = MN.pivot_table(index='id', columns='k', values='sh', aggfunc='sum').reindex(columns=range(10)).fillna(0)
ref = np.maximum(W[0], W[1]).replace(0, np.nan)
B['vlast_ref'] = [W.at[b, k - 1] / ref[b] if b in W.index and np.isfinite(ref.get(b, np.nan)) else np.nan for b, k in zip(B.base, B.k)]
B.to_parquet('data/news/fade_sizing.parquet', index=False)

def qtab(X, col, nm, q=5):
    x = X.dropna(subset=[col])
    b = pd.qcut(x[col], q, duplicates='drop')
    print(f'### {nm}: {col} ({len(x)} of {len(X)})\n')
    print('| quintile | trades | per trade | PF (w/o top 3) | PF − 1 w/o top 5 | Benzinga / NewsWare PF |'); print('|---|---|---|---|---|---|')
    for k, g in x.groupby(b, observed=True):
        s = g.p.sort_values(ascending=False)
        print(f'| {k.left:.2f} … {k.right:.2f} | {len(g)} | {g.p.mean() / 50:+.2f} % | {pf(g.p):.2f} ({pf(s.iloc[3:]):.2f}) | {pf(s.iloc[5:]) - 1:.2f} '
              f'| {pf(g[g.era == "Benzinga"].p):.2f} / {pf(g[g.era == "NewsWare"].p):.2f} |')
    print()
print('\n## §46b The other candidates, by quintile, at each leg\'s entry\n')
for leg, nm in (('first', 'First legs'), ('add', 'Adds')):
    X = B[B.leg == leg]
    for col in ('z', 'slope120', 'slope300', 'vlast_ref'):
        qtab(X, col, nm)
