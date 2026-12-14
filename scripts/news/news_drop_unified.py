#!/usr/bin/env python3
r"""§40v — the news-DROP short rebuilt on the fade's final machinery (user 2026-12-15: "we changed the way we estimate the daily
dollar volume from 20d mean to 60d median. Besides that we're entering at the end of minute 3 instead of minute 9 … We might be
able to squeeze more juice out of the drops. We should also test shorting 1.15 stds above the 3m mark").
Universe: every news DROP of both eras and every tier — thin (data/news/drops) + liquid (data/news/liquid_drops): the min 1 s VWAP
over minutes 0-1 ≤ −10 % under p_0, ≥ \$300k traded, not a spike. From the 1 s tape:
  M3      short at release + 180 s if gap60 < 5 (any z)                                       — the fade's §40t entry
  ZADD    a second leg at the first k = 5 … 9 with gap60 < 5 and VW z since the release ≤ −1.15  — the fade's add (continuation)
  BOUNCE  short at the first 1 s VWAP ≥ p3 × exp(1.15 · sd3) after release + 180 s (p3 = the last price at minute 3, sd3 = the VW sd
          of ln price over the first 180 s), before 15:30 — as the ENTRY instead of M3, and as an ADD on an M3 leg
Every leg: the OMS step ratchet (§40u), its own stop at its entry × exp(4 · sd frozen at its signal), the close (MOC); borrow causal;
IBKR fees, \$5k a leg; tiers reported by the 60-day median.
    cd research && python3 scripts/news/news_drop_unified.py events
    python3 -u scripts/news/pr_fill_sim.py --side short --types all --short-events data/news/drop_unified/events.parquet \
        --cache data/news/drop_unified/fill --out data/news/drop_unified/sim.parquet --delays 3
    python3 scripts/news/news_drop_unified.py stops
    python3 -u scripts/news/pr_fill_sim.py --side long --types all --events data/news/drop_unified/cover_events.parquet \
        --cache data/news/drop_unified/cover --out data/news/drop_unified/cover_sim.parquet --delays 3 --life 240
    python3 scripts/news/news_drop_unified.py report > data/news/drop_unified/report.md
"""
import glob, os, sys
MYCMD = sys.argv[1]; sys.argv = sys.argv[:1]
import duckdb, numpy as np, pandas as pd
D = 'data/news/drop_unified'; os.makedirs(D, exist_ok=True)
TAPE = 'data/intraday_1s_slim'
K = 'step 5s|500bp'
con = duckdb.connect(); con.execute("SET memory_limit='3GB'; SET threads=8")


def drops():
    out = []
    for src, p in (('thin', 'data/news/drops'), ('liquid', 'data/news/liquid_drops')):
        E = pd.read_parquet(f'{p}/events.parquet'); E['id'] = E.id.astype(str); E['src'] = src; out.append(E)
    return pd.concat(out, ignore_index=True)


if MYCMD == 'events9':
    # §40w (user: "Would entering on minute 9 still be profitable with the current rules?"): every drop at k = 9 (signal release +
    # 540 s), kind 'm9' with its gap60 / z / sd — the report applies continuity or not; caches fill9 / cover9
    E = drops(); out = []
    for d, g in E.groupby('day'):
        w = g[['ticker', 't0']].copy(); con.register('w', w)
        B = con.execute(f"""select b.ticker, w.t0, b.bucket, b.vwap, b.volume from read_parquet('{TAPE}/{d}.parquet') b
                            join w using (ticker) where b.volume > 0 and b.bucket > w.t0 and b.bucket <= w.t0 + 540 order by 1, 2, 3""").df()
        con.unregister('w')
        for r in g.itertuples():
            b = B[(B.ticker == r.ticker) & (B.t0 == r.t0)]
            if len(b) < 5: continue
            rel = (b.bucket - r.t0).values; lv = np.log(b.vwap.values.astype(float)); q = b.volume.values.astype(float)
            mu = np.average(lv, weights=q); sd = np.sqrt(np.average((lv - mu) ** 2, weights=q))
            out.append(dict(base=r.id, src=r.src, era=r.era, ticker=r.ticker, day=d, rel_t0=int(r.t0), sess=r.sess, adv20_prior=r.adv20_prior,
                            event_type=r.event, id=f'm9:{r.id}', kind='m9', k=9, t0=int(r.t0 + 540), gap60=60 - int((rel > 480).sum()),
                            z=(lv[-1] - mu) / sd if sd > 0 else np.nan, sd=sd, last_px=float(np.exp(lv[-1]))))
    X = pd.DataFrame(out); X = X[X.last_px >= 0.8]
    X = X.assign(sig=X.kind, borrowable=True, w_0=0.0, w_5=0.0, f_5=np.nan, f_1800=np.nan, event=X.kind)
    X.to_parquet(f'{D}/events9.parquet', index=False)
    Ea = pd.read_parquet(f'{D}/events.parquet'); pd.concat([Ea[Ea.kind != 'm9'], X]).to_parquet(f'{D}/events.parquet', index=False)
    print(f'{len(X)} minute-9 drop events; gap60 < 5: {(X.gap60 < 5).sum()}')
    sys.exit()

if MYCMD in ('eventspk', 'eventspk2'):          # eventspk2 (§40ab): k = 10 … 15 → eventspk2.parquet, cache fillpk2
    KR, OUTF = (range(3, 10), 'eventspk') if MYCMD == 'eventspk' else (range(10, 16), 'eventspk2')
    # §40aa (user: "Would entering earlier than 9 minutes be better, as long as the price is at the bottom of the range?"): at k = 3 … 9
    # the range position pos = (last − low) / (high − low) over (release − 60 s, release + 60k]; an event where pos ≤ 0.25
    # (cache fillpk; exit +30 min from the sim)
    E = drops(); out = []
    for d, g in E.groupby('day'):
        w = g[['ticker', 't0']].copy(); con.register('w', w)
        B = con.execute(f"""select b.ticker, w.t0, b.bucket, b.vwap from read_parquet('{TAPE}/{d}.parquet') b
                            join w using (ticker) where b.volume > 0 and b.bucket > w.t0 - 60 and b.bucket <= w.t0 + {60 * max(KR)} order by 1, 2, 3""").df()
        con.unregister('w')
        for r in g.itertuples():
            b = B[(B.ticker == r.ticker) & (B.t0 == r.t0)]
            rel = (b.bucket - r.t0).values; v = b.vwap.values.astype(float)
            for k in KR:
                m = rel <= 60 * k
                if m.sum() < 3: continue
                lo, hi, last = v[m].min(), v[m].max(), v[m][-1]
                pos = (last - lo) / (hi - lo) if hi > lo else np.nan
                if pos == pos and pos <= 0.25 and last >= 0.8:
                    out.append(dict(base=r.id, src=r.src, era=r.era, ticker=r.ticker, day=d, rel_t0=int(r.t0), sess=r.sess, adv20_prior=r.adv20_prior,
                                    event_type=r.event, id=f'pk{k}:{r.id}', kind='pk', k=k, t0=int(r.t0 + 60 * k), pos=pos, last_px=last))
    X = pd.DataFrame(out)
    X = X.assign(sig='pk', borrowable=True, w_0=0.0, w_5=0.0, f_5=np.nan, f_1800=np.nan, event='pk', gap60=np.nan, z=np.nan, sd=np.nan)
    X.to_parquet(f'{D}/{OUTF}.parquet', index=False)
    print(f'{len(X)} (drop, k) events with pos ≤ 0.25 from {X.base.nunique()} drops; by k {X.k.value_counts().sort_index().to_dict()}')
    sys.exit()

if MYCMD == 'events':
    E = drops(); out = []
    for d, g in E.groupby('day'):
        w = g[['ticker', 't0']].copy(); con.register('w', w)
        B = con.execute(f"""select b.ticker, w.t0, b.bucket, b.vwap, b.volume from read_parquet('{TAPE}/{d}.parquet') b
                            join w using (ticker) where b.volume > 0 and b.bucket > w.t0 and b.bucket < 55800 order by 1, 2, 3""").df()
        con.unregister('w')
        for r in g.itertuples():
            b = B[(B.ticker == r.ticker) & (B.t0 == r.t0)]
            if len(b) < 5: continue
            rel = (b.bucket - r.t0).values; lv = np.log(b.vwap.values.astype(float)); q = b.volume.values.astype(float)
            base = dict(base=r.id, src=r.src, era=r.era, ticker=r.ticker, day=d, rel_t0=int(r.t0), sess=r.sess, adv20_prior=r.adv20_prior,
                        event_type=r.event)
            st = {}
            for k in (3, 5, 6, 7, 8, 9):
                s = rel <= 60 * k
                if s.sum() < 5: continue
                mu = np.average(lv[s], weights=q[s]); sd = np.sqrt(np.average((lv[s] - mu) ** 2, weights=q[s]))
                z = (lv[s][-1] - mu) / sd if sd > 0 else np.nan
                gap60 = 60 - int((s & (rel > 60 * k - 60)).sum())
                last = float(np.exp(lv[s][-1])); st[k] = (last, sd)
                kind = 'm3' if k == 3 else 'zadd'
                if (k == 3 and gap60 < 5) or (k >= 5 and gap60 < 5 and z <= -1.15):
                    out.append(dict(base, id=f'{kind}{k}:{r.id}', kind=kind, k=k, t0=int(r.t0 + 60 * k), gap60=gap60, z=z, sd=sd, last_px=last))
            if 3 in st and st[3][1] > 0:                                  # the BOUNCE trigger after minute 3
                p3, sd3 = st[3]
                j = np.flatnonzero((rel > 180) & (np.exp(lv) >= p3 * np.exp(1.15 * sd3)))
                if len(j):
                    out.append(dict(base, id=f'bounce:{r.id}', kind='bounce', k=0, t0=int(b.bucket.values[j[0]]), gap60=np.nan, z=np.nan,
                                    sd=sd3, last_px=float(b.vwap.values[j[0]])))
    X = pd.DataFrame(out); X = X[X.last_px >= 0.8]
    X = X.assign(sig=X.kind, borrowable=True, w_0=0.0, w_5=0.0, f_5=np.nan, f_1800=np.nan, event=X.kind)
    X.to_parquet(f'{D}/events.parquet', index=False)
    print(f'{E.id.nunique()} drops; events {X.kind.value_counts().to_dict()}')
    # borrow coverage
    Bf = pd.concat([pd.read_parquet(f) for f in glob.glob('data/borrow_ibkr/signals_file_*.parquet')])
    Bf['day'] = pd.to_datetime(Bf.date).dt.strftime('%Y-%m-%d'); have = set(zip(Bf.ticker, Bf.day))
    td = X[X.last_px >= 1][['ticker', 'day', 'last_px']].drop_duplicates(['ticker', 'day'])
    miss = td[[(t, dd) not in have for t, dd in zip(td.ticker, td.day)]]
    T = pd.read_parquet('data/news/fade_unified/unified_borrow_signals.parquet').iloc[:1]
    S = pd.DataFrame({c: T[c].iloc[0] for c in T.columns}, index=range(len(miss)))
    S['ticker'] = miss.ticker.values; S['date'] = pd.to_datetime(miss.day.values); S['exit_date'] = S.date; S['px'] = miss.last_px.values
    S['tag'] = 'dropuni'; S.to_parquet(f'{D}/dropuni_borrow_signals.parquet', index=False)
    print(f'{len(miss)} ticker-days without a borrow row → {D}/dropuni_borrow_signals.parquet')
    sys.exit()

exec(open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0])     # side_fee(), pf(), ld()
E = pd.read_parquet(f'{D}/events.parquet')
S = pd.concat([ld(f) for f in (f'{D}/sim.parquet', f'{D}/sim9.parquet') if os.path.exists(f)], ignore_index=True); S['id'] = S.id.astype(str)
S = S.merge(E[['id', 'base', 'kind', 'k', 'src', 'era', 'rel_t0', 'adv20_prior', 'gap60', 'z', 'sd', 'event_type']], on='id', how='left')
S['tf'] = S.t0 + S['t_' + K]; S['epx'] = S['px_' + K]


def tape(g):
    w = g[['ticker', 'rel_t0']].drop_duplicates(); con.register('w', w)
    B = con.execute(f"""select b.ticker, w.rel_t0, b.bucket, b.vwap from read_parquet('{TAPE}/{g.day.iloc[0]}.parquet') b join w using (ticker)
                        where b.volume > 0 and b.bucket > w.rel_t0 and b.bucket < 57300 order by 1, 2, 3""").df()
    con.unregister('w'); return B


if MYCMD == 'stops':
    F = S[S['q_' + K] > 0]; rows = []
    for d, g in F.groupby('day'):
        B = tape(g)
        for r in g.itertuples():
            b = B[(B.ticker == r.ticker) & (B.rel_t0 == r.rel_t0) & (B.bucket > r.tf)]
            j = np.flatnonzero(b.vwap.values >= r.epx * np.exp(4 * r.sd))
            rows.append(dict(id=r.id, stop_sd4=int(b.bucket.values[j[0]]) if len(j) else np.nan))
    Z = pd.DataFrame(rows); Z.to_parquet(f'{D}/stops.parquet', index=False)
    F = F.merge(Z, on='id')
    cl = F[['ticker', 'day']].drop_duplicates().assign(t0=57300)
    st = F[F.stop_sd4.notna()][['ticker', 'day', 'stop_sd4']].rename(columns={'stop_sd4': 't0'}).astype({'t0': int}).drop_duplicates()
    C = pd.concat([cl.assign(id='cl:' + cl.ticker + ':' + cl.day), st.assign(id='cs:' + st.ticker + ':' + st.day + ':' + st.t0.astype(str))])
    C = C.assign(sess='rth', event='cover', adv20_prior=np.nan, f_5=np.nan, f_1800=np.nan, w_5=np.nan)
    C.to_parquet(f'{D}/cover_events.parquet', index=False)
    if os.path.exists(f'{D}/cover_sim.parquet'):
        done = set(pd.read_parquet(f'{D}/cover_sim.parquet', columns=['id']).id)
        C[~C.id.isin(done)].to_parquet(f'{D}/cover_events_new.parquet', index=False)
    print(f'{len(F)} filled legs; stops {Z.stop_sd4.notna().sum()}; cover events {len(C)}')
    sys.exit()

# ---- report ----
S = S.merge(pd.read_parquet(f'{D}/stops.parquet'), on='id', how='left')
CV = pd.concat([ld(f) for f in (f'{D}/cover_sim.parquet', f'{D}/cover_sim9.parquet') if os.path.exists(f)], ignore_index=True).drop_duplicates(['ticker', 'day', 't0']).set_index(['ticker', 'day', 't0'])
Bf = pd.concat([pd.read_parquet(f) for f in glob.glob('data/borrow_ibkr/signals_file_*.parquet')])
Bf['day'] = pd.to_datetime(Bf.date).dt.strftime('%Y-%m-%d')
Bf = Bf[['ticker', 'day', 'status', 'px', 'avail_prev', 'avail_open', 'avail_close']].drop_duplicates(['ticker', 'day'])
S = S.merge(Bf, on=['ticker', 'day'], how='left', suffixes=('', '_b'))
av = np.select([S.t0 < 8 * 3600 + 50 * 60, S.t0 <= 16 * 3600 + 39 * 60], [S.avail_prev, S.avail_open], S.avail_close)
S['borrow'] = (S.status == 'ok') & (av * S.px >= 5000)
moc = {}
for d, g in S[['ticker', 'day']].drop_duplicates().groupby('day'):
    con.register('tk', g[['ticker']])
    moc.update({(t, d): p for t, p in con.execute(f"""select ticker, arg_max(vwap, bucket) from read_parquet('{TAPE}/{d}.parquet') join tk using (ticker)
                                                     where bucket <= 57600 and volume > 0 group by 1""").fetchall()})
    con.unregister('tk')
tl = "', '".join(S.ticker.unique())
qq = ("select ticker, regexp_extract(filename, '(\\d{4}-\\d{2}-\\d{2})', 1) as day, dv_pre + dv_rth + dv_post as dv "
      "from read_parquet('%s/stats/*.parquet', filename = true) where ticker in ('" + tl + "')")
sv = pd.concat([duckdb.sql(qq % p).df().assign(o=i) for i, p in enumerate(('data/news/pilot', 'data/news/pr_study', 'data/news/pr_study_nw'))])
sv = sv.sort_values('o').drop_duplicates(['ticker', 'day'])
S = S.merge(duckdb.sql("""select ticker, day, median(dv) over (partition by ticker order by day rows between 60 preceding and 1 preceding) as med60
                          from sv""").df(), on=['ticker', 'day'], how='left')
S['tier'] = np.where(S.med60 < 20e6, 'thin', 'liquid')


def pnl(r):
    q, px, tk = r['q_' + K], r['px_' + K], r['tk_' + K]; pm = moc.get((r.ticker, r.day), np.nan)
    if not (q > 0) or not (r.tf < 57300) or pm != pm: return np.nan
    V0 = px * q
    f0 = side_fee(pd.Series([q]), pd.Series([V0]), pd.Series([tk]), pd.Series([q - tk]), pd.Series([px])).iloc[0] + 0.0000206 * V0
    def leg(key, rule):
        if key not in CV.index: return np.nan
        c = CV.loc[key]; cq = c['q_' + rule]
        fr = min(1.0, cq / (5000.0 / c['s'])) if cq == cq and cq > 0 else 0.0
        qa, qb = q * fr, q * (1 - fr); V1 = (c['px_' + rule] * qa if qa > 0 else 0.0) + pm * qb
        taken = (c['tk_' + rule] / cq * qa if qa > 0 else 0.0) + qb
        return V0 - V1 - f0 - side_fee(pd.Series([q]), pd.Series([V1]), pd.Series([taken]), pd.Series([q - taken]), pd.Series([V1 / q])).iloc[0]
    if r.stop_sd4 == r.stop_sd4: return leg((r.ticker, r.day, int(r.stop_sd4)), 'take|500bp')
    return leg((r.ticker, r.day, 57300), 'step 1s|500bp')


S = S[(S.s >= 1) & S.borrow].copy()
S['p'] = [pnl(r) for _, r in S.iterrows()]
S = S[S.p.notna()].copy()
YRS = 3.2


def show(nm, g, ref=None):
    s = g.p.sort_values(ascending=False); e = {x: f'{pf(y.p):.2f}/{len(y)}' for x, y in g.groupby('era')}
    t = {x: f'{pf(y.p):.2f}/{len(y)}/\\${y.p.sum() / YRS:,.0f}' for x, y in g.groupby('tier')}
    out = dict(set=nm, trades=len(g), usd_yr=round(g.p.sum() / YRS), per_fill=f'{g.p.mean() / 50:+.2f} %' if len(g) else '', PF=round(pf(g.p), 2),
               PF_wo3=round(pf(s.iloc[3:]), 2), worst=round(g.p.min()) if len(g) else 0, stopped=int(g.stop_sd4.notna().sum()),
               Benzinga=e.get('Benzinga'), NewsWare=e.get('NewsWare'), thin=t.get('thin'), liquid=t.get('liquid'))
    if ref is not None:
        tot = pd.concat([ref.p, g.p]); out.update(book_usd_yr=round(tot.sum() / YRS), book_PF=round(pf(tot), 2))
    return out


M3 = S[S.kind == 'm3'].drop_duplicates('base')
ZA = S[(S.kind == 'zadd') & S.base.isin(set(M3.base))].sort_values('k').drop_duplicates('base')
BO = S[S.kind == 'bounce'].drop_duplicates('base')
print('# §40v — the news-drop short on the fade machinery (all tiers, OMS step ratchet, own z + 4 stops, close hold; IBKR fees, \\$5k a leg)\n')
print(f'{E.base.nunique()} drops with events; filled, borrowable, ≥ \\$1, before 15:55: {len(S)} legs.\n')
rows = [show('M3: short at minute 3 if gap60 < 5 (any z)', M3), show('ZADD on M3 (first k 5-9, gap60 < 5, z ≤ −1.15)', ZA, M3),
        show('BOUNCE as the entry (p3 × exp(1.15 sd3))', BO), show('BOUNCE as an add on an M3 leg', BO[BO.base.isin(set(M3.base))], M3),
        show('BOUNCE entry on drops NOT continuous at minute 3', BO[~BO.base.isin(set(M3.base))]),
        show('M3 + ZADD + BOUNCE add (book)', pd.concat([M3, ZA, BO[BO.base.isin(set(M3.base))]]))]
M9 = S[S.kind == 'm9'].drop_duplicates('base'); c9 = M9.gap60 < 5
rows += [show('M9: every drop at minute 9 (no continuity), close hold', M9), show('M9 with gap60 < 5, close hold', M9[c9]),
         show('M9 without continuity (gap60 ≥ 5), close hold', M9[~c9]), show('M9, z ≤ −1.15, close hold', M9[M9.z <= -1.15])]
for nm, g in (('M9 all, exit +30 min', M9), ('M9 gap60 < 5, exit +30 min', M9[c9])):
    g = g.reset_index(drop=True); r = pl_ib(g, K, 'step30 fb300', 'short'); x = g.assign(p=r.ib)[r.f.astype(bool)]
    rows.append(show(nm, x))
for e_, g in M3.groupby(M3.event_type.where(M3.event_type.isin(['offering_priced', 'warrant_inducement_or_exercise']), 'other news')):
    rows.append(show(f'M3, {e_}', g))
for t, g in M3.groupby('sess'): rows.append(show(f'M3, session {t}', g))
print(pd.DataFrame(rows).to_markdown(index=False))
