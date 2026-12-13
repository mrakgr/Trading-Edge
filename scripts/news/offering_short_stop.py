#!/usr/bin/env python3
r"""§36c — a STOP for the deep-discount offering short at "the other side of the range" (user 2026-12-13, after the SBET
2025-05-27 chart: "Maybe we could put in a stop at the other side of the range just so to avoid this happening again").

The book: the eff ≤ −30 % offering short, borrowable, SSR-aware (take ≤ −5 % / peg inside 300 s), \$5k, exit step30
fb1800, IBKR fees — NewsWare 2023-09 → 2025-11 (pr_fill_nw, floored stamps) + Benzinga 2025-11 → 2026-11 (pr_fill_ot).
The stop: from the entry second to release + 1,800 s, walk the 1 s tape; the first bar whose vwap is ABOVE the stop
triggers a cover at the NEXT bar's vwap × 1.01 (a marketable buy in a squeeze, conservative). Fees are kept as the
original trade's (the cover side is ≈ the same size). Variants:
  pre-high       the high of the day before the release (04:00 → t0; the 1 s vwaps)
  pre-high, ≥ +5 %   max(pre-high, entry × 1.05) — never closer than 5 % to the entry
  entry +10 % / +20 % / +30 %   a fixed stop
    cd research && python3 scripts/news/offering_short_stop.py > data/news/pr_fill_nw/offering_stop.md 2> logs/news_offering_short_stop.log
"""
import io, contextlib, sys
sys.argv = sys.argv[:1]
import duckdb, numpy as np, pandas as pd

src = open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0]
src = src.replace("'ib': (g - fee).where(f, 0.0).values,", "'ib': (g - fee).where(f, 0.0).values, 'g': g.where(f, 0.0).values, 'fee': fee.where(f, 0.0).values,")
with contextlib.redirect_stdout(io.StringIO()):
    exec(src)
X = 'step30 fb1800'; TK, PG = 'take|500bp', 'peg inside 300s|500bp'


def build(S, E):
    d = S.merge(E, on='id').reset_index(drop=True)
    r = ssr_ib(d, TK, PG, X)
    r['t_in'] = np.where(d.ssr, d[f't_{PG}'], d[f't_{TK}']) + d.t0
    r['q'] = np.where(d.ssr, d[f'q_{PG}'], d[f'q_{TK}'])
    for c in ('id', 'ticker', 'day', 't0', 'era', 'title', 'eff_discount'): r[c] = d[c].values
    return r[r.f.astype(bool)].reset_index(drop=True)


# NewsWare era (borrowable joined after the sim)
B = pd.read_parquet('data/news/pr_fill_nw/book.parquet')
ids = set(B[(B.book == 'offering eff ≤ −30 %') & B.borrowable].id)
S = ld('data/news/pr_fill_nw/sim.parquet'); S['id'] = S.id.astype(str); S = S[S.id.isin(ids)]
E = pd.read_parquet('data/news/pr_fill_nw/short_events.parquet')[['id', 'title', 'eff_discount']].assign(id=lambda x: x.id.astype(str))
E = E.merge(pd.read_parquet('data/news/pr_fill_nw/short_ssr.parquet')[['id', 'ssr']].assign(id=lambda x: x.id.astype(str)), on='id').assign(era='newsware')
A = build(S, E)
# Benzinga year (the sim's events were borrowable-only already)
S = ld('data/news/pr_fill_ot/sim_peg.parquet'); S = S[S.event == 'offering_priced']; S['id'] = S.id.astype(str)
D = pd.read_parquet('data/news/pr_study/dilution_events.parquet')[['id', 'eff_discount', 'title']].assign(id=lambda x: x.id.astype(str))
D = D.merge(pd.read_parquet('data/news/borrow/offering_ssr.parquet')[['id', 'ssr']].assign(id=lambda x: x.id.astype(str)), on='id', how='left')
D['ssr'] = D.ssr.fillna(False).astype(bool)
S = S[S.id.isin(D[D.eff_discount <= -0.3].id)]
Bz = build(S.drop(columns=[c for c in ('title',) if c in S.columns]), D.assign(era='benzinga'))
R = pd.concat([A, Bz], ignore_index=True)

con = duckdb.connect()
rows = []
for r in R.itertuples():
    b = con.execute(f"select bucket, vwap, volume from read_parquet('data/intraday_1s_slim/{r.day}.parquet') where ticker = '{r.ticker}' "
                    f"and bucket >= 14400 and bucket <= {r.t0 + 1800} order by bucket").df()
    pre = b[b.bucket < r.t0].vwap
    after = b[b.bucket > r.t_in].reset_index(drop=True)
    entry = r.px
    out = dict(pre_high=pre.max() if len(pre) else np.nan, entry=entry)
    for nm, stop in (('pre-high', pre.max() if len(pre) else np.inf), ('pre-high, ≥ +5 %', max(pre.max() if len(pre) else 0, entry * 1.05)),
                     ('entry +10 %', entry * 1.10), ('entry +20 %', entry * 1.20), ('entry +30 %', entry * 1.30)):
        hit = after.index[after.vwap > stop]
        if len(hit):
            i = hit[0]; cover = (after.vwap.iloc[i + 1] if i + 1 < len(after) else after.vwap.iloc[i]) * 1.01
            out[nm] = (entry - cover) * r.q - r.fee
        else:
            out[nm] = r.ib
    # user 2026-12-13: stops anchored to the MARKET, not to our entry (live lags move the entry, not the pre-release high H)
    H = pre.max() if len(pre) else np.inf
    # the high KNOWN at the entry: the pre-release high, or the release → entry high if higher (BNED was entered above H)
    H2 = max(H, b[(b.bucket >= r.t0) & (b.bucket <= r.t_in)].vwap.max() if ((b.bucket >= r.t0) & (b.bucket <= r.t_in)).any() else H)
    out['H2'] = H2
    def cover_at(i):                        # the next bar after index i of `after`, × 1.01
        c = (after.vwap.iloc[i + 1] if i + 1 < len(after) else after.vwap.iloc[i]) * 1.01
        return (entry - c) * r.q - r.fee
    for k in (0.05, 0.10, 0.20):
        hit = after.index[after.vwap > H * (1 + k)]
        out[f'H +{k * 100:.0f} %'] = cover_at(hit[0]) if len(hit) else r.ib
    above, bk = (after.vwap > H).values, after.bucket.values
    for n in (30, 60, 120):                 # above H for n s: the last print stays above H from the first cross to cross + n
        res, start = r.ib, None
        for i in range(len(after)):
            if not above[i]: start = None; continue
            if start is None: start = bk[i]
            if bk[i] - start >= n: res = cover_at(i); break
        out[f'H held {n} s'] = res
    # 1-minute block bars (clock minutes) after the entry: close above H; and close above H on a new volume record since t0
    m = b[b.bucket >= r.t0].assign(mn=lambda z: z.bucket // 60)
    M = m.groupby('mn').agg(c=('vwap', 'last'), v=('volume', 'sum'), last=('bucket', 'max')).reset_index()
    M['rec'] = M.v > M.v.shift(1).cummax().fillna(0)
    for nm, cond in (('min closes > H', M.c > H), ('min closes > H on record vol', (M.c > H) & M.rec)):
        sel = M[cond & (M['last'] > r.t_in)]
        if len(sel):
            k = after.index[after.bucket > sel['last'].iloc[0]]
            out[nm] = cover_at(k[0] - 1) if len(k) else r.ib
        else:
            out[nm] = r.ib
    # user 2026-12-13: a TIME STOP of 2-3 min before the price stop is armed (no stop at all before entry + arm)
    for arm in (120, 180):
        for lab, lvl in (('> H2', H2), ('> H2 +5 %', H2 * 1.05), ('> H', H)):
            hit = after.index[(after.vwap > lvl) & (after.bucket >= r.t_in + arm)]
            out[f'armed {arm // 60} min, {lab}'] = cover_at(hit[0]) if len(hit) else r.ib
    # user 2026-12-13: cap the H2 +10 % stop's distance — by a LAG-FREE reference (the last print 10 s after the wire
    # release; the same live and in the backtest) or by our entry
    w = b[b.bucket < r.t0 + 10].vwap
    ref10 = w.iloc[-1] if len(w) else entry
    out['ref10'] = ref10
    for lab, cap in (('ref10 +20 %', ref10 * 1.20), ('ref10 +25 %', ref10 * 1.25), ('ref10 +30 %', ref10 * 1.30), ('entry +25 %', entry * 1.25)):
        lvl = min(H2 * 1.10, cap)
        hit = after.index[after.vwap > lvl]
        out[f'H2 +10 %, cap {lab}'] = cover_at(hit[0]) if len(hit) else r.ib
    for k in (0.05, 0.10):
        hit = after.index[after.vwap > H2 * (1 + k)]
        out[f'H2 +{k * 100:.0f} %'] = cover_at(hit[0]) if len(hit) else r.ib
    for nm, cond in (('min closes > H2', M.c > H2), ('min closes > H2 on record vol', (M.c > H2) & M.rec)):
        sel = M[cond & (M['last'] > r.t_in)]
        k = after.index[after.bucket > sel['last'].iloc[0]] if len(sel) else []
        out[nm] = cover_at(k[0] - 1) if len(k) else r.ib
    rows.append(out)
R = pd.concat([R, pd.DataFrame(rows)], axis=1)
R['yr'] = R.day.str[:4]
V = ['ib', 'pre-high', 'H +5 %', 'H +10 %', 'H +20 %', 'H held 30 s', 'H held 60 s', 'H held 120 s', 'min closes > H', 'min closes > H on record vol', 'H2 +5 %', 'H2 +10 %', 'min closes > H2', 'min closes > H2 on record vol', 'armed 2 min, > H2', 'armed 2 min, > H2 +5 %', 'armed 2 min, > H', 'armed 3 min, > H2', 'armed 3 min, > H2 +5 %', 'armed 3 min, > H', 'H2 +10 %, cap ref10 +20 %', 'H2 +10 %, cap ref10 +25 %', 'H2 +10 %, cap ref10 +30 %', 'H2 +10 %, cap entry +25 %', 'entry +10 %', 'entry +20 %', 'entry +30 %']


def agg(x):
    s = x.sort_values(ascending=False)
    return pd.Series(dict(usd=round(x.sum()), PF=round(pf(x), 2), PF_wo3=round(pf(s.iloc[3:]), 2), worst=round(x.min()), win=f'{(x > 0).mean() * 100:.0f}%'))


print('# §36c A stop for the deep-discount offering short\n')
print(f'{len(R)} borrowable fills ({R.era.value_counts().to_dict()}), {R.day.min()} → {R.day.max()}; entry already ABOVE the pre-release high on '
      f'{int((R.entry > R.pre_high).sum())} (the pre-high stop then fires at once).\n')
T = pd.DataFrame({('no stop' if v == 'ib' else v): agg(R[v]) for v in V}).T
T['stopped'] = [0] + [int((R[v] != R.ib).sum()) for v in V[1:]]
print(T.to_markdown(), '\n')
print('## By year (\\$)\n')
print(R.groupby('yr')[V].sum().round(0).rename(columns={'ib': 'no stop'}).to_markdown(), '\n')
print('## The trades the market-anchored stops change\n')
K = ['H2 +10 %', 'H2 +10 %, cap ref10 +25 %', 'H2 +10 %, cap entry +25 %']
z = R[(R[K].ne(R.ib, axis=0)).any(axis=1)][['day', 'ticker', 'era', 'entry', 'ref10', 'H2', 'ib'] + K + ['title']].copy()
z['title'] = z.title.str.slice(0, 55)
print(z.round(2).to_markdown(index=False))
