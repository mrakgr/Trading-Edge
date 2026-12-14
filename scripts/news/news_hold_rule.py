#!/usr/bin/env python3
r"""§41a — the HOLD RULE for the other news shorts (user 2026-12-15: "Let's do the 3 research checks first" — 1: the close hold that
nearly doubled the spike fade, never tested for the deep-discount offering (held to the close in the OMS on the user's 12-09 call),
the reverse-split or the guidance-lowered short, all researched at +30 min).
Books (both eras; their own entries and fees, assembled as stops_all_books.py / offering_short_stop.py): reverse-split short
(take ≤ −5 % / peg inside 300 s under SSR), guidance-lowered short (step 3 s), deep-discount offering short (eff ≤ −30 %; take / peg).
Exits compared, per fill (q shares at the entry fill px; the 30-min trade's fees kept, as §36c / §36f):
  +30 min      the book's own simulated maker exit (step30 fb1800)
  +60 / +120 min   the 1 s VWAP then (model, × 1.005 slippage on the cover)
  close        the closing print (the 1 s VWAP of 16:00:00, else the last before it)
  stops on the close hold, walked on the 1 s tape from the entry to 15:59; a bar's VWAP above the level → cover at the next bar's
  VWAP × 1.01: OWN (RS: 1.40 × ref10, armed at release + 10 s; offering: min(1.10 × H2, 1.25 × ref10); guidance: none) and +100 %
  of the entry price
    cd research && python3 scripts/news/news_hold_rule.py > data/news/hold_rule.md 2> logs/news_hold_rule.log
"""
import io, contextlib, sys
sys.argv = sys.argv[:1]
import duckdb, numpy as np, pandas as pd
src = open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0]
src = src.replace("'ib': (g - fee).where(f, 0.0).values,", "'ib': (g - fee).where(f, 0.0).values, 'g': g.where(f, 0.0).values, 'fee': fee.where(f, 0.0).values,")
with contextlib.redirect_stdout(io.StringIO()): exec(src)
XS = 'step30 fb1800'; TK, PG = 'take|500bp', 'peg inside 300s|500bp'


def ids(df): df = df.copy(); df['id'] = df.id.astype(str); return df


def mk(d, rule, x, era, book, rule_ssr=None):
    d = d.reset_index(drop=True)
    if rule_ssr is None:
        r = pl_ib(d, rule, x, 'short'); tin = d[f't_{rule}']; q = d[f'q_{rule}']
    else:
        r = ssr_ib(d, rule, rule_ssr, x); tin = np.where(d.ssr, d[f't_{rule_ssr}'], d[f't_{rule}']); q = np.where(d.ssr, d[f'q_{rule_ssr}'], d[f'q_{rule}'])
    r['t_in'] = np.asarray(tin) + d.t0.values; r['q'] = np.asarray(q)
    for c in ('ticker', 'day', 't0'): r[c] = d[c].values
    r['era'] = era; r['book'] = book
    return r[r.f.astype(bool)].reset_index(drop=True)


R = []
nwb = pd.read_parquet('data/news/pr_fill_nw/book.parquet')
# reverse split
keep = set(nwb[(nwb.book == 'reverse_split') & nwb.borrowable].id)
S = ids(ld('data/news/pr_fill_nw/sim.parquet')); S = S[S.id.isin(keep)].merge(ids(pd.read_parquet('data/news/pr_fill_nw/short_ssr.parquet'))[['id', 'ssr']], on='id')
Z = ids(ld('data/news/pr_fill_short_rs/sim_peg.parquet')).merge(ids(pd.read_parquet('data/news/borrow/reverse_split_ssr.parquet'))[['id', 'ssr']], on='id')
R += [mk(S, TK, XS, 'newsware', 'reverse split', PG), mk(Z, TK, XS, 'benzinga', 'reverse split', PG)]
# guidance lowered
R += [mk(ld('data/news/pr_fill_nw_gl/sim.parquet'), 'step 3s|500bp', XS, 'newsware', 'guidance lowered'),
      mk(ld('data/news/pr_fill_gl/sim.parquet'), 'step 3s|500bp', XS, 'benzinga', 'guidance lowered')]
# deep-discount offering (eff ≤ −30 %)
ok = set(nwb[(nwb.book == 'offering eff ≤ −30 %') & nwb.borrowable].id)
S = ids(ld('data/news/pr_fill_nw/sim.parquet')); S = S[S.id.isin(ok)].merge(ids(pd.read_parquet('data/news/pr_fill_nw/short_ssr.parquet'))[['id', 'ssr']], on='id')
Dd = ids(pd.read_parquet('data/news/pr_study/dilution_events.parquet'))[['id', 'eff_discount']]
Dd = Dd.merge(ids(pd.read_parquet('data/news/borrow/offering_ssr.parquet'))[['id', 'ssr']], on='id', how='left'); Dd['ssr'] = Dd.ssr.fillna(False).astype(bool)
Sb = ids(ld('data/news/pr_fill_ot/sim_peg.parquet')); Sb = Sb[(Sb.event == 'offering_priced') & Sb.id.isin(set(Dd[Dd.eff_discount <= -0.3].id))]
Sb = Sb.drop(columns=[c for c in ('ssr',) if c in Sb]).merge(Dd[['id', 'ssr']], on='id')
R += [mk(S, TK, XS, 'newsware', 'deep-discount offering', PG), mk(Sb, TK, XS, 'benzinga', 'deep-discount offering', PG)]
R = pd.concat(R, ignore_index=True)

con = duckdb.connect(); con.execute("SET memory_limit='3GB'")
out = []
for d, g in R.groupby('day'):
    tk = g[['ticker']].drop_duplicates(); con.register('tk', tk)
    B = con.execute(f"""select ticker, bucket, vwap from read_parquet('data/intraday_1s_slim/{d}.parquet') join tk using (ticker)
                        where volume > 0 and bucket >= 14400 and bucket <= 57600 order by 1, 2""").df()
    con.unregister('tk')
    for r in g.itertuples():
        b = B[B.ticker == r.ticker]
        if not len(b): out.append({}); continue
        moc = b[b.bucket <= 57600].vwap.iloc[-1]
        def at(t):
            x = b[b.bucket >= t]
            return x.vwap.iloc[0] if len(x) else np.nan
        pre = b[b.bucket < r.t0].vwap; rel = b[(b.bucket >= r.t0) & (b.bucket <= r.t_in)].vwap
        w = b[b.bucket < r.t0 + 10].vwap; ref10 = w.iloc[-1] if len(w) else r.px
        H2 = max([x for x in (pre.max() if len(pre) else None, rel.max() if len(rel) else None) if x is not None] or [np.inf])
        own = {'reverse split': 1.40 * ref10, 'deep-discount offering': min(1.10 * H2, 1.25 * ref10)}.get(r.book, np.inf)
        o = dict(i=r.Index, close=(r.px - moc) * r.q - r.fee,
                 m60=(r.px - at(r.t0 + 3600) * 1.005) * r.q - r.fee, m120=(r.px - at(r.t0 + 7200) * 1.005) * r.q - r.fee)
        for nm, L, arm in (('own', own, r.t0 + 10 if r.book == 'reverse split' else r.t_in), ('px100', 2.0 * r.px, r.t_in)):
            a = b[(b.bucket > max(arm, r.t_in)) & (b.bucket < 57540)].reset_index(drop=True)
            hit = a.index[a.vwap > L]
            if len(hit):
                c = a.vwap.iloc[min(hit[0] + 1, len(a) - 1)] * 1.01; o[f'close_{nm}'] = (r.px - c) * r.q - r.fee
            else:
                o[f'close_{nm}'] = o['close']
        out.append(o)
O = pd.DataFrame([x for x in out if x]).set_index('i')
R = R.join(O)
# only entries before 15:30 can be held to the same day's close (after-hours releases keep their 30-min exit): compare on those
R = R[R.t_in < 55800].copy()
YRS = {'newsware': 2.2, 'benzinga': 1.0}
print('# §41a — the hold rule for the other news shorts (both eras, entries before 15:30 only, \\$5k, IBKR fees; P&L per fill)\n')
for bk, g in R.groupby('book'):
    rows = []
    for c, lab in (('ib', '+30 min (as researched)'), ('m60', '+60 min'), ('m120', '+120 min'), ('close', 'close, no stop'),
                   ('close_own', 'close + its own stop'), ('close_px100', 'close + a +100 % stop')):
        x = g[c].where(g.m120.notna()).dropna(); s = x.sort_values(ascending=False)      # the same trades in every row
        e = {k: f'{pf(y[c].where(y.m120.notna()).dropna()):.2f} · \\${y[c].where(y.m120.notna()).sum() / YRS[k]:,.0f}/yr' for k, y in g.groupby('era')}
        rows.append(dict(exit=lab, fills=len(x), per_fill=f'{x.mean() / 50:+.2f} %', PF=round(pf(x), 2), PF_wo3=round(pf(s.iloc[3:]), 2),
                         worst=round(x.min()), Benzinga=e.get('benzinga'), NewsWare=e.get('newsware')))
    print(f'## {bk} ({len(g)} fills)\n'); print(pd.DataFrame(rows).to_markdown(index=False), '\n')
