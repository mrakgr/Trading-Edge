#!/usr/bin/env python3
r"""§47b — REAL FILLS for the after-hours news fade (user 2026-12-22: "Yes" to the real-fill run of §47's 60-min and next-close
variants). The legs of §47 (data/news/fade_post/post.parquet) with signals 16:00-18:00 (the OMS's after-hours entry window):
  ENTRY   pr_fill_sim --side short, the production step ratchet ('step 5s|500bp': a sell joining the ask, one tick below
          min(ours, the ask) every 5 s, floor s − 5 %, cancelled after 60 s), signal = the leg's signal + 3 s
  STOP    recomputed on the REAL entry price: the first 1 s VWAP ≥ px × exp(4 sd) after the fill, over the evening and the next
          day's tape (to its close); the cover 'take|500bp' (a marketable buy up to the ask + 5 %) from that second
  EXIT    (a) m60: entry signal + 5 s + 60 min, a maker cover 'step 1s|500bp' (60 s), the unfilled rest at the $5k VWAP model
          from then; (b) nclose: the next day's MOC (its last 1 s VWAP <= 16:00, taker fees)
IBKR fees (pr_book_ibkr_fees.side_fee + SEC on the short sale), $5k a leg, NO borrow check (iBorrowDesk has no after-hours
signals bought; an upper bound) — the by-day book dropped ~half of its legs on borrow (§30t).
    cd research && python3 scripts/news/news_fade_post_fills.py events
    python3 -u scripts/news/pr_fill_sim.py --side short --types all --short-events data/news/fade_post/entry_events.parquet \
        --cache data/news/fade_post/fill --out data/news/fade_post/sim.parquet --delays 3 --post 300 > logs/news_fade_post_fill.log 2>&1
    python3 scripts/news/news_fade_post_fills.py stops
    python3 -u scripts/news/pr_fill_sim.py --side long --types all --events data/news/fade_post/cover_events.parquet \
        --cache data/news/fade_post/cover --out data/news/fade_post/cover_sim.parquet --delays 3 --post 300 > logs/news_fade_post_cover.log 2>&1
    python3 scripts/news/news_fade_post_fills.py report > data/news/fade_post/fills_report.md"""
import glob, os, sys
CMD = sys.argv[1]; sys.argv = sys.argv[:1]
import duckdb, numpy as np, pandas as pd
D, TAPE = 'data/news/fade_post', 'data/intraday_1s_slim'
K = 'step 5s|500bp'
NX, CLOSE = 86400, 57600
L = pd.read_parquet(f'{D}/post.parquet'); L = L[L.leg.notna() & (L.sig < 64800)].copy()
L['lid'] = L.leg + ':' + L.id.astype(str)
DAYS = sorted(os.path.basename(f)[:10] for f in glob.glob(f'{TAPE}/*.parquet')); NXT = dict(zip(DAYS[:-1], DAYS[1:]))

if CMD == 'events':
    E = L.assign(id=L.lid, t0=L.sig, sess='post', borrowable=True, w_0=0.0, sig='fadepost', f_5=np.nan, f_1800=np.nan, w_5=np.nan)
    E[['id', 'ticker', 'day', 't0', 'sess', 'borrowable', 'w_0', 'sig', 'f_5', 'f_1800', 'w_5', 'adv20_prior']].to_parquet(f'{D}/entry_events.parquet', index=False)
    print(f'{len(E)} entry events ({E.leg.value_counts().to_dict()}), {E.day.nunique()} days'); sys.exit()

S = pd.read_parquet(f'{D}/sim.parquet'); S['id'] = S.id.astype(str)
S = S.rename(columns={'id': 'lid'}).merge(L[['lid', 'id', 'leg', 'sd', 'sig', 'era', 'adv20_prior', 'split_next']], on='lid', how='left')
S = S[S.get('err').isna() if 'err' in S else slice(None)] if 'err' in S else S
S['q'] = S['q_' + K]; S['epx'] = S['px_' + K]; S['tf'] = S.t0 + S['t_' + K]
F = S[S.q > 0].copy()

if CMD == 'stops':
    con = duckdb.connect(); con.execute("SET memory_limit='3GB'")
    rows = []
    for d, g in F.groupby('day'):
        tk = g[['ticker']].drop_duplicates(); con.register('tk', tk)
        B = con.execute(f"select ticker, bucket, vwap from read_parquet('{TAPE}/{d}.parquet') join tk using (ticker) where volume > 0 and bucket >= 57600 order by 1, 2").df()
        if d in NXT:
            B2 = con.execute(f"select ticker, bucket + {NX} as bucket, vwap from read_parquet('{TAPE}/{NXT[d]}.parquet') join tk using (ticker) where volume > 0 and bucket <= {CLOSE} order by 1, 2").df()
            B = pd.concat([B, B2])
        con.unregister('tk')
        for r in g.itertuples():
            b = B[(B.ticker == r.ticker) & (B.bucket > r.tf)]
            if r.split_next: b = b[b.bucket < NX]
            j = np.flatnonzero(b.vwap.values >= r.epx * np.exp(4 * r.sd))
            st = int(b.bucket.values[j[0]]) if len(j) else np.nan
            nc = b[(b.bucket > NX) & (b.bucket <= NX + CLOSE)]
            rows.append(dict(lid=r.lid, stop_t=st, nclose=float(nc.vwap.values[-1]) if len(nc) and not r.split_next else np.nan))
    Z = pd.DataFrame(rows); Z.to_parquet(f'{D}/stops.parquet', index=False)
    F = F.merge(Z, on='lid')
    C = []
    for r in F.itertuples():
        C.append(dict(id=f'm60:{r.lid}', ticker=r.ticker, day=r.day, t0=int(r.sig + 5 + 3600)))
        if r.stop_t == r.stop_t:
            st = int(r.stop_t); dd, t = (NXT.get(r.day), st - NX) if st >= NX else (r.day, st)
            if dd: C.append(dict(id=f'st:{r.lid}', ticker=r.ticker, day=dd, t0=t + 1))
    C = pd.DataFrame(C).assign(sess='post', event='cover', adv20_prior=np.nan, f_5=np.nan, f_1800=np.nan, w_5=np.nan)
    C.to_parquet(f'{D}/cover_events.parquet', index=False)
    print(f'{len(F)} filled legs of {len(S)}; stops {Z.stop_t.notna().sum()} ({(Z.stop_t >= NX).sum()} on the next day); cover events {len(C)}'); sys.exit()

# ---- report ----
exec(open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0])     # side_fee(), pf()
Z = pd.read_parquet(f'{D}/stops.parquet'); F = F.merge(Z, on='lid', how='left')
CV = pd.read_parquet(f'{D}/cover_sim.parquet'); CV['id'] = CV.id.astype(str); CV = CV.set_index('id')
con = duckdb.connect(); con.execute("SET memory_limit='3GB'")


def model5k(ticker, day, t):
    x = con.execute(f"select vwap, volume from read_parquet('{TAPE}/{day}.parquet') where ticker = '{ticker}' and bucket >= {t} and volume > 0 order by bucket limit 3000").df()
    if not len(x): return np.nan
    dv = (x.vwap * x.volume).cumsum().values; i = min(np.searchsorted(dv, 5000.0), len(x) - 1)
    y = x.iloc[:i + 1]; return float((y.vwap * y.volume).sum() / y.volume.sum())


def fee(q, V, taken, px):
    return side_fee(pd.Series([q]), pd.Series([V]), pd.Series([taken]), pd.Series([q - taken]), pd.Series([px])).iloc[0]


def pnl(r, exit_name):
    q, px, tk = r.q, r.epx, r['tk_' + K]; V0 = px * q
    f0 = fee(q, V0, tk, px) + 0.0000206 * V0
    stop_by = (r.sig + 5 + 3600) if exit_name == 'm60' else NX + CLOSE
    if r.stop_t == r.stop_t and r.stop_t <= stop_by:
        key, rule = f'st:{r.lid}', 'take|500bp'
    elif exit_name == 'm60':
        key, rule = f'm60:{r.lid}', 'step 1s|500bp'
    else:
        if r.nclose != r.nclose: return np.nan
        V1 = r.nclose * q; return V0 - V1 - f0 - fee(q, V1, q, r.nclose)
    if key not in CV.index: return np.nan
    c = CV.loc[key]; cq = c.get('q_' + rule, np.nan)
    fr = min(1.0, cq / q) if cq == cq and cq > 0 else 0.0
    qa, qb = q * fr, q * (1 - fr)
    rest = 0.0
    if qb > 0:
        t = int(c.t0) + 60; pm = model5k(r.ticker, c.day, t)
        if pm != pm: return np.nan
        rest = pm * qb
    V1 = (c['px_' + rule] * qa if qa > 0 else 0.0) + rest
    taken = (c['tk_' + rule] / cq * qa if qa > 0 else 0.0) + qb
    return V0 - V1 - f0 - fee(q, V1, taken, V1 / q)


F['p_m60'] = [pnl(r, 'm60') for _, r in F.iterrows()]
F['p_nclose'] = [pnl(r, 'nclose') for _, r in F.iterrows()]
F['tier'] = np.select([F.adv20_prior < 20e6, F.adv20_prior < 100e6], ['< $20M', '$20-100M'], '$100M+')
F = F[F.epx >= 1]
YRS = 3.2
print('# §47b — REAL FILLS for the after-hours news fade (signals 16:00-18:00; IBKR fees, $5k a leg, NO borrow check)\n')
print(f"{len(S)} legs simulated; filled {(S.q > 0).sum()} ({(S.q > 0).mean():.0%}); ≥ $1 at the fill {len(F)}. Spread at the signal: "
      f"median {S.spread_bp.median():.0f} bp (p75 {S.spread_bp.quantile(.75):.0f}). Stopped: by +60 min "
      f"{((F.stop_t <= F.sig + 3605)).mean():.0%}, by the next close {F.stop_t.notna().mean():.0%}.\n")
print('| book | legs | m60: $/yr · mean % · PF (w/o top 3) | next close: $/yr · mean % · PF (w/o top 3) |\n|---|---|---|---|')


def c(x):
    x = x.dropna(); s = x.sort_values(ascending=False)
    return f"\\${x.sum() / YRS:,.0f} · {x.mean() / 50:+.2f} % · {pf(x):.2f} ({pf(s.iloc[3:]):.2f})" if len(x) else '—'


for nm, g in [('all legs', F), ('first legs', F[F.leg == 'first']), ('adds', F[F.leg == 'add']), ('Benzinga', F[F.era == 'Benzinga']),
              ('NewsWare', F[F.era == 'NewsWare'])] + [(f'tier {t}', F[F.tier == t]) for t in ('< $20M', '$20-100M', '$100M+')] + \
             [('first legs, tier $20-100M', F[(F.leg == 'first') & (F.tier == '$20-100M')]), ('adds + tier $20-100M first legs',
               F[(F.leg == 'add') | (F.tier == '$20-100M')])]:
    print(f'| {nm} | {len(g)} | {c(g.p_m60)} | {c(g.p_nclose)} |')
