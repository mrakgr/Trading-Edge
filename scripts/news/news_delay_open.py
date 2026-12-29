#!/usr/bin/env python3
r"""§51 — the PRE-MARKET news shorts entered AT THE OPEN instead (2026-12-29, user: "I wouldn't expect this to have any edge
whatsoever but give it a try"). Shorts are off outside regular hours (IBKR declined in writing on 12-29 to hold off margin
liquidations until the open), so: would the spike fade's and the reverse-split short's PRE-MARKET signals still pay if
shorted only once regular trading starts?
  legs      the portfolio book's legs (news_portfolio_sim.py) whose entry fill was before 09:30 ET: the spike fade's FIRST leg
            (minute 3, gap60 < 5) and the reverse-split short
  entry     the $5k VWAP of the 1 s bars from 09:30:00 (the opening cross included), and from 09:31:00 (after it)
  exit      the spike fade: held to the close, the $5k VWAP from 15:59:00 (the book's z + 4 stop is NOT modelled: it was set
            off the pre-market entry); the reverse split: 30 minutes after the entry second, the $5k VWAP from there
            (the book's step30 exit)
  P&L       GROSS, short: $5k × (entry − exit) / entry — no fees, no borrow; the book's own P&L (p5k, with IBKR's fees) beside
            it on the same legs, and the move from the book's pre-market entry to the 09:30 price (the part a delayed short
            gives up)
    cd research && python3 scripts/news/news_delay_open.py > data/news/delay_open.md 2> logs/news_delay_open.log
"""
import io, contextlib, sys
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
sys.argv = sys.argv[:1]

# ---- the legs (news_portfolio_sim.py's selections) ----
usrc = open('scripts/news/news_fade_unified.py').read().split("rows = []\nfor k0, k1 in")[0].replace("CMD = sys.argv[1]; sys.argv = sys.argv[:1]", "CMD = 'report'")
g1 = {}
with contextlib.redirect_stdout(io.StringIO()): exec(usrc, g1)
X = g1['S_step']; KS = g1['K']
X = X.assign(t_in=X.t0 + X['t_' + KS], px_in=X['px_' + KS])
A = X[(X.gap60 < 5) & (X.k == 3)].sort_values('k').drop_duplicates('base')
L1 = pd.DataFrame(dict(book='spike fade', ticker=A.ticker, day=A.day.astype(str), t_in=A.t_in, px=A.px_in, p5k=A.p, era=A.era.str.lower()))
hsrc = open('scripts/news/news_hold_rule.py').read().split("con = duckdb.connect()")[0]
g2 = {}
with contextlib.redirect_stdout(io.StringIO()): exec(hsrc, g2)
R = g2['R']; R = R[R.book == 'reverse split']
L2 = pd.DataFrame(dict(book='reverse split', ticker=R.ticker, day=R.day.astype(str), t_in=R.t_in, px=R.px, p5k=R.ib, era=R.era))
L = pd.concat([L1, L2], ignore_index=True).dropna(subset=['t_in', 'px', 'p5k'])
L = L[L.t_in < 34200].reset_index(drop=True)
print(f'{len(L)} pre-market legs', file=sys.stderr)

DV = 5000.0
def vw5k(b, t, s0):
    """the $5k VWAP of the bars from second s0 on (what traded, if short of $5k by the close); NaN if nothing traded"""
    i = np.searchsorted(t, s0)
    if i >= len(t): return np.nan, np.nan
    pv = np.cumsum(b[i:, 0] * b[i:, 1]); v = np.cumsum(b[i:, 1])
    j = int(np.searchsorted(pv, DV)); j = min(j, len(pv) - 1)
    return pv[j] / v[j], t[i + j]

def day_job(args):
    day, g = args
    c = duckdb.connect(); c.execute("SET threads=1")
    tk = sorted(set(g.ticker))
    B = c.execute(f"SELECT ticker, bucket, vwap, volume FROM 'data/intraday_1s_slim/{day}.parquet' WHERE ticker IN ({','.join('?' * len(tk))}) "
                  "AND bucket >= 34200 AND bucket <= 57600 AND volume > 0 ORDER BY ticker, bucket", tk).df()
    out = []
    for r in g.itertuples():
        b = B[B.ticker == r.ticker]
        if b.empty: out.append(dict(idx=r.Index)); continue
        t = b.bucket.to_numpy(); arr = b[['vwap', 'volume']].to_numpy(float)
        o = dict(idx=r.Index)
        for k, s0 in (('o930', 34200), ('o931', 34260)):
            e, te = vw5k(arr, t, s0)
            if r.book == 'spike fade': x, _ = vw5k(arr, t, 57540)
            else: x, _ = vw5k(arr, t, te + 1800) if te == te else (np.nan, np.nan)
            o['e_' + k], o['x_' + k] = e, x
        out.append(o)
    return out

if __name__ == '__main__':
    days = sorted(L.day.unique())
    with Pool(8) as p:
        res = [o for part in p.imap_unordered(day_job, [(d, L[L.day == d]) for d in days]) for o in part]
    O = pd.DataFrame(res).set_index('idx').sort_index()
    L = L.join(O)
    L.to_parquet('data/news/delay_open.parquet', index=False)

    def pf(x):
        x = np.asarray(x, float); x = x[np.isfinite(x)]; w, l = x[x > 0].sum(), -x[x < 0].sum()
        return w / l if l > 0 else np.inf
    print('# §51 — the pre-market news shorts entered at the open\n')
    print('GROSS P&L at \\$5k (no fees, no borrow); the book\'s own P&L has IBKR\'s fees. `pre-open move` = the short\'s gain from the book\'s '
          'pre-market entry to the 09:30 \\$5k price.\n')
    print('| book | era | legs | the book (pre-market entry) PF · $ | pre-open move PF · $ | entered 09:30 PF · $ · mean | entered 09:31 PF · $ · mean |')
    print('|---|---|---|---|---|---|---|')
    for (bk, era), g in list(L.groupby(['book', 'era'])) + [((bk, 'all'), g) for bk, g in L.groupby('book')]:
        ok = g.e_o930.notna() & g.x_o930.notna()
        g = g[ok]
        pre = DV * (g.px - g.e_o930) / g.px
        a = DV * (g.e_o930 - g.x_o930) / g.e_o930; b = DV * (g.e_o931 - g.x_o931) / g.e_o931
        print(f'| {bk} | {era} | {len(g):,} | {pf(g.p5k):.2f} · {g.p5k.sum():+,.0f} | {pf(pre):.2f} · {pre.sum():+,.0f} | '
              f'{pf(a):.2f} · {a.sum():+,.0f} · {a.mean():+.1f} | {pf(b):.2f} · {b.sum():+,.0f} · {b.mean():+.1f} |')
    print(f'\nlegs without an RTH price (no trades from 09:30): {int((L.e_o930.isna()).sum())} of {len(L)}')
