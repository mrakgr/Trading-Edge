#!/usr/bin/env python3
r"""§40s — the minute-3 fade (§40r: short at release + 180 s if gap60 < 5, close hold, z + 4 stop, SSR-aware): a TIME EXIT and
ADDS ABOVE THE ENTRY (user 2026-12-15: "Yes [test covering the minute-3 leg at minute 9-10 if no add has triggered]. Also I
wonder if entries 1-3 standard deviations above the 3m mark work better?").
  TIME EXIT   the minute-3 leg is covered at release + 540 s (right after the add window's last check) or + 600 s when no §40r
              add (first k in 5-9 with z ≤ −1.15 & gap60 < 5) has triggered and its z + 4 stop has not fired; cover = the 1 s
              maker ratchet ≤ +5 % (its unfilled part keeps the leg's normal outcome) or a take ≤ +5 %
  SD ADDS     a second \$5k short at the first 1 s VWAP ≥ entry × exp(n · sd3), n = 1, 2, 3 (sd3 = the VW sd of ln price over the
              first 180 s, frozen), before the leg's own stop and before 15:30; its own stop at its entry × exp(4 · sd3); close
              hold (MOC); SSR-aware entry
    cd research && python3 scripts/news/news_fade_adds.py build
    python3 scripts/news/pr_ssr_state.py data/news/fade_unified/adds_events.parquet data/news/fade_unified/adds_ssr.parquet
    python3 -u scripts/news/pr_fill_sim.py --side short --types all --short-events data/news/fade_unified/adds_events.parquet \
        --cache data/news/fade_unified/fill_adds --out data/news/fade_unified/sim_adds.parquet --delays 3
    python3 scripts/news/news_fade_adds.py stops
    python3 -u scripts/news/pr_fill_sim.py --side long --types all --events data/news/fade_unified/adds_cover_events.parquet \
        --cache data/news/fade_unified/cover_adds --out data/news/fade_unified/cover_sim_adds.parquet --delays 3 --life 240
    python3 scripts/news/news_fade_adds.py report > data/news/fade_unified/adds_report.md
"""
import io, contextlib, os, shutil, sys
MYCMD = sys.argv[1]
usrc = open('scripts/news/news_fade_unified.py').read().split("rows = []\nfor k0, k1 in")[0].replace("CMD = sys.argv[1]; sys.argv = sys.argv[:1]", "CMD = 'report'")
with contextlib.redirect_stdout(io.StringIO()): exec(usrc)            # S (SSR-aware entries, borrowable, P&L p), book(), pnl(), moc, CV, pf
CMD = MYCMD                                                            # the preamble sets its own CMD (and trims sys.argv)
NS = (1, 2, 3)
A = book(S.gap60 < 5, 3, 3).copy()                                     # the §40r base book (one row per spike)
ADD = S[(S.z <= -1.15) & (S.gap60 < 5) & (S.k >= 5) & (S.k <= 9) & S.base.isin(set(A.base))].sort_values('k').drop_duplicates('base')
A['has_add'] = A.base.isin(set(ADD.base))
con = duckdb.connect(); con.execute("SET memory_limit='3GB'")


def tape(g):
    w = g[['ticker', 'rel_t0']].drop_duplicates(); con.register('w', w)
    B = con.execute(f"""select b.ticker, w.rel_t0, b.bucket, b.vwap from read_parquet('{TAPE}/{g.day.iloc[0]}.parquet') b join w using (ticker)
                        where b.volume > 0 and b.bucket > w.rel_t0 and b.bucket < 57300 order by 1, 2, 3""").df()
    con.unregister('w'); return B


if CMD == 'build':
    adds, txc = [], []
    for d, g in A.groupby('day'):
        B = tape(g)
        for r in g.itertuples():
            b = B[(B.ticker == r.ticker) & (B.rel_t0 == r.rel_t0) & (B.bucket > r.tf)]
            end = min(r.stop_sd4 if r.stop_sd4 == r.stop_sd4 else 57300, 55800)
            for n in NS:
                j = np.flatnonzero((b.vwap.values >= r.epx * np.exp(n * r.sd)) & (b.bucket.values < end))
                if len(j):
                    adds.append(dict(id=f'sdadd{n}:{r.base}', base=r.base, n=n, ticker=r.ticker, day=d, t0=int(b.bucket.values[j[0]]),
                                     rel_t0=r.rel_t0, sess=r.sess, sd=r.sd, adv20_prior=r.adv20_prior, era=r.era))
            for tx in (540, 600):
                txc.append(dict(id=f'tx:{r.ticker}:{d}:{int(r.rel_t0 + tx)}', ticker=r.ticker, day=d, t0=int(r.rel_t0 + tx)))
    X = pd.DataFrame(adds)
    X = X.assign(sig='sdadd' + X.n.astype(str), borrowable=True, w_0=0.0, w_5=0.0, f_5=np.nan, f_1800=np.nan, event='sdadd')
    X.to_parquet(f'{D}/adds_events.parquet', index=False)
    T = pd.DataFrame(txc).drop_duplicates('id').assign(sess='pre', event='cover', adv20_prior=np.nan, f_5=np.nan, f_1800=np.nan, w_5=np.nan)
    T.to_parquet(f'{D}/tx_cover_events.parquet', index=False)
    print(f'{len(A)} base trades ({A.has_add.sum()} with a §40r add); sd adds triggered: {X.n.value_counts().sort_index().to_dict()}; time-exit covers {len(T)}')
    sys.exit()

AS = ld(f'{D}/sim_adds.parquet'); AS['id'] = AS.id.astype(str)
AS = AS.merge(pd.read_parquet(f'{D}/adds_events.parquet')[['id', 'base', 'n', 'rel_t0', 'sd', 'era']].rename(columns={'n': 'nsd'}), on='id', how='left')
AS = AS.merge(pd.read_parquet(f'{D}/adds_ssr.parquet')[['id', 'ssr']], on='id', how='left'); AS['ssr'] = AS.ssr.fillna(False).astype(bool)
AS['ek'] = np.where(AS.ssr, 'join touch 60s|50bp', K)
AS['tf'] = [AS.t0.iat[i] + AS['t_' + k].iat[i] for i, k in enumerate(AS.ek)]
AS['epx'] = [AS['px_' + k].iat[i] for i, k in enumerate(AS.ek)]

if CMD == 'stops':
    rows = []
    F = AS[[AS['q_' + k].iat[i] > 0 for i, k in enumerate(AS.ek)]]
    for d, g in F.groupby('day'):
        B = tape(g)
        for r in g.itertuples():
            b = B[(B.ticker == r.ticker) & (B.rel_t0 == r.rel_t0) & (B.bucket > r.tf)]
            j = np.flatnonzero(b.vwap.values >= r.epx * np.exp(4 * r.sd))
            rows.append(dict(id=r.id, stop_add=int(b.bucket.values[j[0]]) if len(j) else np.nan))
    Z = pd.DataFrame(rows); Z.to_parquet(f'{D}/adds_stops.parquet', index=False)
    st = Z.merge(AS[['id', 'ticker', 'day']], on='id').dropna(subset=['stop_add'])
    C = pd.concat([pd.DataFrame(dict(id='cs:' + st.ticker + ':' + st.day + ':' + st.stop_add.astype(int).astype(str), ticker=st.ticker, day=st.day,
                                     t0=st.stop_add.astype(int))),
                   pd.read_parquet(f'{D}/tx_cover_events.parquet')[['id', 'ticker', 'day', 't0']]]).drop_duplicates('id')
    have = set(CV.index)
    C = C[[(t, d, x) not in have for t, d, x in zip(C.ticker, C.day, C.t0)]]
    C = C.assign(sess='pre', event='cover', adv20_prior=np.nan, f_5=np.nan, f_1800=np.nan, w_5=np.nan)
    C.to_parquet(f'{D}/adds_cover_events.parquet', index=False)
    print(f'{len(F)} filled adds; stops {Z.stop_add.notna().sum()}; new cover events {len(C)}')
    sys.exit()

# ---- report ----
CV2 = ld(f'{D}/cover_sim_adds.parquet').drop_duplicates(['ticker', 'day', 't0']).set_index(['ticker', 'day', 't0'])
CVa = pd.concat([CV, CV2[~CV2.index.isin(CV.index)]])
Z = pd.read_parquet(f'{D}/adds_stops.parquet'); AS = AS.merge(Z, on='id', how='left'); AS['stop_sd4'] = AS.stop_add
CV = CVa                                                              # pnl() reads the global CV
AS['p'] = [pnl(r) for _, r in AS.iterrows()]
AS = AS[AS.p.notna()]


def cover_leg(r, t, rule):
    """the minute-3 leg covered at second t (rule), its unfilled part keeping the leg's normal outcome r.p"""
    key = (r.ticker, r.day, int(t))
    if key not in CV.index: return np.nan
    c = CV.loc[key]; q, px, tk = r['q_' + r.ek], r['px_' + r.ek], r['tk_' + r.ek]
    cq = c['q_' + rule]; fr = min(1.0, cq / (5000.0 / c['s'])) if cq == cq and cq > 0 else 0.0
    if rule == 'take|500bp' and fr < 1: fr = fr                         # a take that cannot fill all keeps the rest
    qa = q * fr; V0 = px * qa; V1 = c['px_' + rule] * qa if qa > 0 else 0.0
    if qa <= 0: return r.p
    f0 = side_fee(pd.Series([qa]), pd.Series([V0]), pd.Series([tk * fr]), pd.Series([qa - tk * fr]), pd.Series([px])).iloc[0] + 0.0000206 * V0
    taken = c['tk_' + rule] / cq * qa
    f1 = side_fee(pd.Series([qa]), pd.Series([V1]), pd.Series([taken]), pd.Series([qa - taken]), pd.Series([V1 / qa])).iloc[0]
    return (V0 - V1 - f0 - f1) + (1 - fr) * r.p


print('# §40s — the minute-3 fade: time exit and adds above the entry (IBKR fees, \\$5k a leg, ~3.2 yrs)\n')
print(f'Base (§40r): {len(A)} trades, \\${A.p.sum() / YRS:,.0f} a year, PF {pf(A.p):.2f}, +{A.p.mean() / 50:.2f} % a trade; '
      f'{A.has_add.sum()} later get the §40r z add (PF of their minute-3 leg {pf(A.p[A.has_add]):.2f}), {(~A.has_add).sum()} do not '
      f'({pf(A.p[~A.has_add]):.2f}).\n')
rows = []
for tx in (540, 600):
    for rule in ('step 1s|500bp', 'take|500bp'):
        q = A.copy()
        alive = ~q.has_add & ~(q.stop_sd4 < q.rel_t0 + tx)
        q.loc[alive, 'p'] = [cover_leg(r, r.rel_t0 + tx, rule) for _, r in q[alive].iterrows()]
        x = q.p.dropna(); s = x.sort_values(ascending=False); e = {k: f'{pf(y.p):.2f}' for k, y in q.groupby('era')}
        cut = q.p[alive]
        rows.append(dict(change=f'time exit at release + {tx} s ({rule})', covered=int(alive.sum()), covered_pf=round(pf(cut), 2),
                         covered_usd_yr=round(cut.sum() / YRS), book_usd_yr=round(x.sum() / YRS), book_PF=round(pf(x), 2),
                         PF_wo3=round(pf(s.iloc[3:]), 2), per_unit=f'{x.mean() / 50:+.2f} %', Benzinga=e.get('Benzinga'), NewsWare=e.get('NewsWare')))
print('## time exit for the minute-3 leg without an add (the add itself not taken here)\n'); print(pd.DataFrame(rows).to_markdown(index=False), '\n')
rows = []
zadd = ADD[ADD.p.notna()]
for nm, g in [('§40r z add (first k in 5-9, z ≤ −1.15, gap60 < 5)', zadd)] + [(f'add at entry + {n} sd', AS[AS.nsd == n]) for n in NS]:
    s = g.p.sort_values(ascending=False); e = {k: f'{pf(y.p):.2f}/{len(y)}' for k, y in g.groupby('era')}
    tot = pd.concat([A.p, g.p])
    rows.append(dict(add=nm, adds=len(g), add_usd_yr=round(g.p.sum() / YRS), add_per_trade=f'{g.p.mean() / 50:+.2f} %', add_PF=round(pf(g.p), 2),
                     add_PF_wo3=round(pf(s.iloc[3:]), 2), add_worst=round(g.p.min()), Benzinga=e.get('Benzinga'), NewsWare=e.get('NewsWare'),
                     book_usd_yr=round(tot.sum() / YRS), book_PF=round(pf(tot), 2), per_unit=f'{tot.mean() / 50:+.2f} %'))
print('## adds (a second \\$5k leg on the same spike)\n'); print(pd.DataFrame(rows).to_markdown(index=False))
