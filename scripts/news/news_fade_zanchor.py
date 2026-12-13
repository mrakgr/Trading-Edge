#!/usr/bin/env python3
r"""§30x — WHERE to anchor the z-score of the news fade (user 2026-12-14: "Where are you anchoring the z score? 20m ago or at the
start of the spike?" … "Let's test it. My bet is that it would work worse."). At the minute-9 signal (T + 540), the z of ln(the last
1 s vwap) vs the VOLUME-weighted mean / sd of ln(1 s vwap) over:
  z_since    (T, T + 540]                 — the release-anchored spec feature (§30u)
  z_bar1200  the last 1,200 PRESENT bars  — FlushFader's z20 window (reaches back before the release on a thin name)
  z_wall20   the last 1,200 WALL seconds  — [T − 660, T + 540]: 11 minutes of pre-release tape + the spike
  z_*_eq     the same windows UNWEIGHTED (every present bar once) — the user's volume-weighting question
  z_high     from the spike top (the max 1 s vwap since T) to the signal
Compared inside the continuous trades (gap_since < 60) of the causal book (§30t), each z cut at the line that selects the SAME
number of fills as z_since ≤ −1.15, plus quintiles.
    cd research && python3 scripts/news/news_fade_zanchor.py build && python3 scripts/news/news_fade_zanchor.py report
"""
import sys
CMD = sys.argv[1]; sys.argv = ['x', 'report']
import io, contextlib
import duckdb, numpy as np, pandas as pd
ZOUT = 'data/news/fade_zanchor.parquet'


def z(lv, q):
    if len(lv) < 5: return np.nan
    m = np.average(lv, weights=q); sd = np.sqrt(np.average((lv - m) ** 2, weights=q))
    return float((lv[-1] - m) / sd) if sd > 0 else np.nan


if CMD == 'build':
    F = pd.read_parquet('data/news/fade_features.parquet')[['id', 'ticker', 'day', 't0']]
    con = duckdb.connect(); con.execute("SET memory_limit='3GB'; SET threads=8")
    rows = []
    for d, g in F.groupby('day'):
        w = g[['ticker', 't0']].copy(); con.register('w', w)
        B = con.execute(f"""select b.ticker, w.t0, b.bucket, b.vwap, b.volume from read_parquet('data/intraday_1s_slim/{d}.parquet') b
                            join w using (ticker) where b.volume > 0 and b.bucket <= w.t0 + 540 order by 1, 2, 3""").df()
        con.unregister('w')
        for r in g.itertuples():
            b = B[(B.ticker == r.ticker) & (B.t0 == r.t0)]
            lv = np.log(b.vwap.values.astype(float)); q = b.volume.values.astype(float); t = b.bucket.values
            s = t > r.t0
            o = dict(id=r.id, z_since=z(lv[s], q[s]), z_bar1200=z(lv[-1200:], q[-1200:]))
            ww = t > r.t0 + 540 - 1200; o['z_wall20'] = z(lv[ww], q[ww])
            one = np.ones(len(lv))                       # §30x follow-up: UNWEIGHTED (every present 1 s bar counts once)
            o['z_since_eq'] = z(lv[s], one[s]); o['z_wall20_eq'] = z(lv[ww], one[ww])
            if s.sum() >= 5:
                ih = np.argmax(np.where(s, lv, -np.inf)); o['z_high'] = z(lv[ih:], q[ih:])
            rows.append(o)
    pd.DataFrame(rows).to_parquet(ZOUT, index=False); print(len(rows), 'events')
    sys.exit()

s = open('scripts/news/news_fade_retail.py').read().split("\nC = S[S.core]\nprint(f'# §30q")[0]
with contextlib.redirect_stdout(io.StringIO()):
    exec(s)
Z = pd.read_parquet(ZOUT).rename(columns={'id': 'base', 'z_since': 'z_since_chk'})
S = S.merge(Z, on='base', how='left')
C = S[S.gap_since < 60].copy()
n_ref = int((C.z_since <= -1.15).sum())


def show(nm, g):
    q = g.p.sort_values(ascending=False)
    return (f'| {nm} | {len(g)} | {g.p.sum():,.0f} | {g.p.mean() / 50:+.2f} % | {pf(g.p):.2f} ({pf(q.iloc[3:]):.2f}) | '
            + ' / '.join(f'{pf(y.p):.2f}' for _, y in g.groupby('era')) + ' |')


print(f'# §30x — the z anchor (continuous trades of the causal book: {len(C)} fills, PF {pf(C.p):.2f}; step 5 s, IBKR fees, \\$5k)\n')
print(f'Each z cut at its own line selecting the same {n_ref} fills as z_since ≤ −1.15 (the most stretched-down {n_ref}).\n')
print('| z anchor | fills | \\$ | per fill | PF (w/o top 3) | Benzinga / NewsWare |'); print('|---|---|---|---|---|---|')
for col in ('z_since', 'z_since_eq', 'z_bar1200', 'z_wall20', 'z_wall20_eq', 'z_high'):
    x = C.dropna(subset=[col]).sort_values(col).head(n_ref)
    print(show(f'{col} ≤ {x[col].max():.2f}', x))
print('\n## quintiles inside the continuous trades\n')
for col in ('z_since', 'z_since_eq', 'z_bar1200', 'z_wall20', 'z_wall20_eq', 'z_high'):
    print(f'### {col}\n'); print(tab(C, col, 5), '\n')
print('Spearman among the anchors (continuous trades):\n')
print(C[['z_since', 'z_since_eq', 'z_bar1200', 'z_wall20', 'z_wall20_eq', 'z_high']].corr(method='spearman').round(2).to_markdown())
