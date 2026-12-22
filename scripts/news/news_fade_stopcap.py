#!/usr/bin/env python3
r"""§47c — the z + 4 stop CAPPED at a fixed % (user 2026-12-22: "Yes, test the capped stop on both books"). §47's four big after-
hours losers (VTYX, MSW, BACK, PEPG) lost the stop's full width: 4 sd of the prices since the release, measured right after a
+30-160 % spike, puts the line 25-77 % above the entry. Here each leg's line = entry x min(exp(4 sd), 1 + cap), cap in
{none, 25, 30, 40, 50 %}; the cover = the $5k VWAP from the next second. $5k-VWAP MODEL, gross (the §47 legs):
  pre / RTH: exit MOC (the stop watched to 16:00);  after hours (signals 16:00-18:00): the next close (the stop watched over the
  evening and the next day) and +60 min.
    cd research && python3 -u scripts/news/news_fade_stopcap.py > data/news/fade_post/stopcap.md 2> logs/news_fade_stopcap.log"""
import glob, os
import duckdb, numpy as np, pandas as pd
src = open('scripts/news/news_fade_post.py').read()
exec(src[src.index('def vwap_from'):src.index('def load_events')])          # vwap_from()
TAPE, NX, CLOSE = 'data/intraday_1s_slim', 86400, 57600
CAPS = [None, 0.25, 0.30, 0.40, 0.50]
DAYS = sorted(os.path.basename(f)[:10] for f in glob.glob(f'{TAPE}/*.parquet')); NXT = dict(zip(DAYS[:-1], DAYS[1:]))
con = duckdb.connect(); con.execute("set memory_limit='4GB'; set threads=8")


def run(X, post):
    rows = []
    for d, g in X.groupby('day'):
        tk = g[['ticker']].drop_duplicates(); con.register('tk', tk)
        lo = int(g.t0.min())
        B = con.execute(f"select ticker, bucket, vwap, volume from read_parquet('{TAPE}/{d}.parquet') join tk using (ticker) "
                        f"where bucket >= {lo} and volume > 0 and bucket < {72000 if post else CLOSE + 1} order by 1, 2").df()
        if post and d in NXT:
            B = pd.concat([B, con.execute(f"select ticker, bucket + {NX} as bucket, vwap, volume from read_parquet('{TAPE}/{NXT[d]}.parquet') "
                                          f"join tk using (ticker) where volume > 0 and bucket <= {CLOSE} order by 1, 2").df()])
        con.unregister('tk')
        BT = {t: x for t, x in B.groupby('ticker')}
        for r in g.itertuples():
            b = BT.get(r.ticker)
            if b is None: continue
            if post and r.split_next: b = b[b.bucket < NX]
            bk = b.bucket.values.astype(np.int64); v = b.vwap.values.astype(float); q = b.volume.values.astype(float)
            ent = r.sig + 5
            if post:
                nc = bk[(bk > NX) & (bk <= NX + CLOSE)]
                ex = {'nclose': (NX + CLOSE, float(v[bk == nc[-1]][0]) if len(nc) else np.nan),
                      'm60': (ent + 3600, vwap_from(bk, v, q, ent + 3600, until=72000)[0])}
            else:
                m = bk <= CLOSE; ex = {'moc': (CLOSE, float(v[m][-1]) if m.any() else np.nan)}
            o = dict(id=r.id, leg=r.leg, day=d, ticker=r.ticker, adv20_prior=r.adv20_prior, era=r.era, event=r.event,
                     w4=np.exp(4 * r.sd) - 1)
            for cap in CAPS:
                line = r.px * (np.exp(4 * r.sd) if cap is None else min(np.exp(4 * r.sd), 1 + cap))
                j = np.flatnonzero((bk > ent) & (v >= line)); st = int(bk[j[0]]) if len(j) else None
                cov = vwap_from(bk, v, q, st + 1)[0] if st else np.nan
                for nm, (et, epx) in ex.items():
                    y = (1 - cov / r.px) if (st is not None and st <= et) else (1 - epx / r.px)
                    o[f'{nm}_{"none" if cap is None else int(cap * 100)}'] = y * 100
            rows.append(o)
    return pd.DataFrame(rows)


def pf(x):
    x = x.dropna(); return x[x > 0].sum() / -x[x < 0].sum() if (x < 0).any() else float('inf')


P = pd.read_parquet('data/news/fade_post/prerth.parquet'); P = P[P.leg.notna()]
A = pd.read_parquet('data/news/fade_post/post.parquet'); A = A[A.leg.notna() & (A.sig < 64800)]
RP, RA = run(P, False), run(A, True)
RP.to_parquet('data/news/fade_post/stopcap_prerth.parquet', index=False); RA.to_parquet('data/news/fade_post/stopcap_post.parquet', index=False)
for R in (RP, RA):
    R['tier'] = np.select([R.adv20_prior < 20e6, R.adv20_prior < 100e6], ['< $20M', '$20-100M'], '$100M+')
print('# §47c — the z + 4 stop capped at a fixed % ($5k-VWAP model, gross)\n')
print('Cells: mean % · PF (w/o top 3) · worst %. The stop line = entry × min(exp(4 sd), 1 + cap).\n')
cols = ['none'] + [str(int(c * 100)) for c in CAPS[1:]]


def cell(y):
    y = y.dropna(); s = y.sort_values(ascending=False)
    return f"{y.mean():+.2f} · {pf(y):.2f} ({pf(s.iloc[3:]):.2f}) · {y.min():+.0f}"


def tab(title, R, ex, groups):
    print(f'## {title}\n\n| book | legs | ' + ' | '.join('z + 4' if c == 'none' else f'cap {c} %' for c in cols) + ' |\n|---|---|' + '---|' * len(cols))
    for nm, g in groups:
        print(f'| {nm} | {len(g)} | ' + ' | '.join(cell(g[f'{ex}_{c}']) for c in cols) + ' |')
    print()


def G(R):
    return [('all legs', R), ('first legs', R[R.leg == 'first']), ('adds', R[R.leg == 'add']),
            ('adds < $20M', R[(R.leg == 'add') & (R.tier == '< $20M')]), ('tier < $20M', R[R.tier == '< $20M']),
            ('tier $20-100M', R[R.tier == '$20-100M']), ('tier $100M+', R[R.tier == '$100M+']),
            ('Benzinga', R[R.era == 'Benzinga']), ('NewsWare', R[R.era == 'NewsWare'])]


tab('pre / RTH, exit MOC (the production day book)', RP, 'moc', G(RP))
U = RA[(RA.leg == 'add') | (RA.tier == '$20-100M')]
tab('after hours, the next close', RA, 'nclose', G(RA) + [('the proposed book: adds + $20-100M first legs', U)])
tab('after hours, +60 min', RA, 'm60', G(RA) + [('the proposed book: adds + $20-100M first legs', U)])
print(f"The uncapped line's width exp(4 sd) − 1: pre / RTH median {RP.w4.median():.0%} (p90 {RP.w4.quantile(.9):.0%}); "
      f"after hours {RA.w4.median():.0%} (p90 {RA.w4.quantile(.9):.0%}). Share of legs where a cap binds: "
      + ', '.join(f"{c} % {(RP.w4 > c / 100).mean():.0%} / {(RA.w4 > c / 100).mean():.0%}" for c in (25, 30, 40, 50)))
