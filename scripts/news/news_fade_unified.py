#!/usr/bin/env python3
r"""§40n — ONE RULESET for the news fade, re-checked each minute, with a ROLLING continuity window (user 2026-12-15: "Let's see
whether rechecking 6m after the spike lets more of them in, we'll repeat the experiment from yesterday. If possible, I'd like to
have a single ruleset that handles all of the cases. And rather than use a continuity measure that is anchored to the spike, it
might be good to use a 60s or a 120s continuity feature instead … If it's anchored to the spike, the later entries will always
have more gaps than the earlier ones simply because we'd be measuring a longer window").

Universe: every news spike of both eras and every tier — thin (news_drop_scan.py scan spike thin → data/news/thin_spikes) and
liquid (… liquid → data/news/liquid_spikes); the spike = max 1 s VWAP over minutes 0-1 ≥ +10 % over p_0 with ≥ \$300k traded.
Check at k = 6 … 15 minutes after the release T (signal second T + 60k), from the 1 s tape over (T, T + 60k]:
  no wave     no block minute j in 4 … k − 1 with shares > max(minute 0, minute 1) closing up
  gap60/120   missing seconds in the last 60 / 120 s before the signal (a rate, the same at every k)
  z           VW z of ln(last) vs ln(1 s VWAP) since T;  sd = the VW sd (frozen for the z + 4 stop)
Candidates passing z ≤ −1.15, gap120 ≤ 60 and last ≥ \$0.80 are simulated (pr_fill_sim --side short, cache
data/news/fade_unified/fill — quotes copied from the §30w timing cache where the id matches); the report applies the rules, enters
once per spike at the first qualifying k ≥ k0, holds to the close (MOC) with the z + 4 stop (take cover; covers simulated in
data/news/fade_unified/cover), causal borrow, IBKR fees, \$5k.
    cd research && python3 scripts/news/news_fade_unified.py events
    python3 -u scripts/news/pr_fill_sim.py --side short --types all --short-events data/news/fade_unified/events.parquet \
        --cache data/news/fade_unified/fill --out data/news/fade_unified/sim.parquet --delays 3
    python3 scripts/news/news_fade_unified.py stops        # → close + stop cover events
    python3 -u scripts/news/pr_fill_sim.py --side long --types all --events data/news/fade_unified/cover_events.parquet \
        --cache data/news/fade_unified/cover --out data/news/fade_unified/cover_sim.parquet --delays 3
    python3 scripts/news/news_fade_unified.py report > data/news/fade_unified/report.md
"""
import glob, os, shutil, sys
CMD = sys.argv[1]; sys.argv = sys.argv[:1]
import duckdb, numpy as np, pandas as pd
D = 'data/news/fade_unified'; os.makedirs(D, exist_ok=True)
KS = tuple(range(2, 16))      # §40o: k = 5 added (caches fill_k5 / cover_k5); §40p: k = 2-4 (fill_k234 / cover_k234)
TAPE = 'data/intraday_1s_slim'


def spikes():
    out = []
    for tier in ('thin', 'liquid'):
        E = pd.read_parquet(f'data/news/{tier}_spikes/events.parquet'); E['id'] = E.id.astype(str); E['src'] = tier
        M = pd.read_parquet(f'data/news/{tier}_spikes/minutes.parquet'); M['id'] = M.id.astype(str)
        out.append((E, M))
    return pd.concat([e for e, _ in out], ignore_index=True), pd.concat([m for _, m in out], ignore_index=True)


if CMD == 'events':
    E, M = spikes()
    MG = {i: g.set_index('k') for i, g in M[M.k <= 16].groupby('id')}
    con = duckdb.connect(); con.execute("SET memory_limit='3GB'; SET threads=8")
    out = []
    for d, g in E.groupby('day'):
        w = g[['ticker', 't0']].copy(); con.register('w', w)
        B = con.execute(f"""select b.ticker, w.t0, b.bucket, b.vwap, b.volume from read_parquet('{TAPE}/{d}.parquet') b
                            join w using (ticker) where b.volume > 0 and b.bucket > w.t0 and b.bucket <= w.t0 + 60 * {max(KS)} order by 1, 2, 3""").df()
        con.unregister('w')
        for r in g.itertuples():
            b = B[(B.ticker == r.ticker) & (B.t0 == r.t0)]; m = MG.get(r.id)
            if m is None or len(b) < 5: continue
            rel = (b.bucket - r.t0).values; lv = np.log(b.vwap.values.astype(float)); q = b.volume.values.astype(float)
            ref = max(m.sh.get(0, 0), m.sh.get(1, 0))
            for k in KS:
                s = rel <= 60 * k
                if s.sum() < 5: continue
                if any(m.sh.get(j, 0) > ref and m.cl.get(j, np.nan) > m.cl.get(j - 1, np.nan) for j in range(4, k)): break   # a wave: done
                mu = np.average(lv[s], weights=q[s]); sd = np.sqrt(np.average((lv[s] - mu) ** 2, weights=q[s]))
                out.append(dict(id=f'ek{k}:{r.id}', base=r.id, k=k, src=r.src, era=r.era, ticker=r.ticker, day=d, t0=int(r.t0 + 60 * k),
                                rel_t0=int(r.t0), sess=r.sess, adv20_prior=r.adv20_prior, p_0=r.p_0,
                                gap60=60 - int((s & (rel > 60 * k - 60)).sum()), gap120=120 - int((s & (rel > 60 * k - 120)).sum()),
                                gap_since=60 * k - int(s.sum()), z=(lv[s][-1] - mu) / sd if sd > 0 else np.nan, sd=sd,
                                last_px=float(np.exp(lv[s][-1]))))
    X = pd.DataFrame(out); X.to_parquet(f'{D}/candidates.parquet', index=False)
    S = X[(X.z <= -1.15) & (X.gap120 <= 60) & (X.last_px >= 0.8)].copy()
    S['sig'] = 'unified_k' + S.k.astype(str); S['borrowable'] = True; S['w_0'] = 0.0; S['w_5'] = 0.0
    S['f_5'] = np.nan; S['f_1800'] = np.nan; S['event'] = S.sig
    S.to_parquet(f'{D}/events.parquet', index=False); S[S.k == 5].to_parquet(f'{D}/events_k5.parquet', index=False); S[S.k <= 4].to_parquet(f'{D}/events_k234.parquet', index=False)
    os.makedirs(f'{D}/fill/quotes', exist_ok=True); n = 0
    for src in ('data/news/fade_timing/fill', 'data/news/fade_timing/fill_k9', 'data/news/fade_timing/fill_k11'):
        for i in S.id:
            p = f'{src}/quotes/{i}.parquet'
            if os.path.exists(p) and not os.path.exists(f'{D}/fill/quotes/{i}.parquet'): shutil.copy(p, f'{D}/fill/quotes/'); n += 1
    print(f'{len(X)} (spike, k) candidates from {X.base.nunique()} spikes; simulated (z ≤ −1.15, gap120 ≤ 60, ≥ \\$0.80): {len(S)} '
          f'from {S.base.nunique()} spikes, by k {S.k.value_counts().sort_index().to_dict()}; quotes reused {n}')
    sys.exit()

exec(open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0])     # pl_ib(), side_fee(), pf(), ld()
K = 'step 5s|500bp'
E = pd.read_parquet(f'{D}/events.parquet')
S = pd.concat([ld(f) for f in (f'{D}/sim.parquet', f'{D}/sim_k5.parquet', f'{D}/sim_k234.parquet', f'{D}/sim_k3all.parquet', f'{D}/sim_kshallow.parquet') if os.path.exists(f)], ignore_index=True); S['id'] = S.id.astype(str)
S = S.merge(E[['id', 'base', 'k', 'src', 'era', 'rel_t0', 'adv20_prior', 'gap60', 'gap120', 'gap_since', 'z', 'sd']], on='id', how='left')
# §40p fix (2026-12-15): SSR-AWARE entries — under Rule 201 a short may not sell at the bid, so the step ratchet is replaced by
# `join touch 60 s` (rests at the ask); the state from pr_ssr_state.py (data/news/fade_unified/ssr.parquet; 22 % under SSR,
# almost all carried from the previous day). 'step' = the old step-everywhere book, kept for comparison.
S = S.merge(pd.read_parquet(f'{D}/ssr.parquet')[['id', 'ssr']], on='id', how='left'); S['ssr'] = S.ssr.fillna(False).astype(bool)
def set_mode(mode):
    S['ek'] = np.where(S.ssr, 'join touch 60s|50bp', K) if mode == 'ssr' else K
    S['tf'] = [S.t0.iat[i] + S['t_' + k].iat[i] for i, k in enumerate(S.ek)]
    S['epx'] = [S['px_' + k].iat[i] for i, k in enumerate(S.ek)]
set_mode('ssr')

if CMD == 'stops':
    con = duckdb.connect(); con.execute("SET memory_limit='3GB'")
    Zs = []
    for mode in ('ssr', 'step'):
      set_mode(mode)
      F = S[[S['q_' + k].iat[i] > 0 for i, k in enumerate(S.ek)]]; rows = []
      for d, g in F.groupby('day'):
        w = g[['ticker', 'rel_t0']].drop_duplicates(); con.register('w', w)
        B = con.execute(f"""select b.ticker, w.rel_t0, b.bucket, b.vwap from read_parquet('{TAPE}/{d}.parquet') b join w using (ticker)
                            where b.volume > 0 and b.bucket > w.rel_t0 and b.bucket < 57300 order by 1, 2, 3""").df()
        con.unregister('w')
        for r in g.itertuples():
            b = B[(B.ticker == r.ticker) & (B.rel_t0 == r.rel_t0) & (B.bucket > r.tf)]
            j = np.flatnonzero(b.vwap.values >= r.epx * np.exp(4 * r.sd))
            rows.append(dict(id=r.id, **{f'stop_{mode}': int(b.bucket.values[j[0]]) if len(j) else np.nan}))
      Zs.append(pd.DataFrame(rows).set_index('id'))
    Z = pd.concat(Zs, axis=1).reset_index(); Z.to_parquet(f'{D}/stops.parquet', index=False)
    F = S.merge(Z, on='id'); F['stop_sd4'] = F.stop_ssr
    cl = F[['ticker', 'day']].drop_duplicates().assign(t0=57300)
    st = pd.concat([F[F[c].notna()][['ticker', 'day', c]].rename(columns={c: 't0'}) for c in ('stop_ssr', 'stop_step')]).astype({'t0': int}).drop_duplicates()
    C = pd.concat([cl.assign(id='cl:' + cl.ticker + ':' + cl.day), st.assign(id='cs:' + st.ticker + ':' + st.day + ':' + st.t0.astype(str))])
    C = C.assign(sess='rth', event='cover', adv20_prior=np.nan, f_5=np.nan, f_1800=np.nan, w_5=np.nan)
    C.to_parquet(f'{D}/cover_events.parquet', index=False)
    if os.path.exists(f'{D}/cover_sim.parquet'):                     # §40o: only the covers not simulated yet → cover_k5
        done = set(pd.concat([pd.read_parquet(f, columns=['id']) for f in (f'{D}/cover_sim.parquet', f'{D}/cover_sim_k5.parquet', f'{D}/cover_sim_k234.parquet', f'{D}/cover_sim_k3all.parquet', f'{D}/cover_sim_kshallow.parquet') if os.path.exists(f)]).id)
        C[~C.id.isin(done)].to_parquet(f'{D}/cover_events_new.parquet', index=False)
    os.makedirs(f'{D}/cover/quotes', exist_ok=True); n = 0
    for src in ('data/news/pr_fill_closecover', 'data/news/pr_fill_closestop'):
        for i in C.id:
            p = f'{src}/quotes/{i}.parquet'
            if os.path.exists(p) and not os.path.exists(f'{D}/cover/quotes/{i}.parquet'): shutil.copy(p, f'{D}/cover/quotes/'); n += 1
    print(f'{len(F)} entries; z + 4 stops ssr-aware {Z.stop_ssr.notna().sum()}, step {Z.stop_step.notna().sum()}; cover events {len(C)} (quotes reused {n})')
    sys.exit()

# ---- report ----
Z = pd.read_parquet(f'{D}/stops.parquet'); S = S.merge(Z, on='id', how='left')
CV = pd.concat([ld(f) for f in (f'{D}/cover_sim.parquet', f'{D}/cover_sim_k5.parquet', f'{D}/cover_sim_k234.parquet', f'{D}/cover_sim_k3all.parquet', f'{D}/cover_sim_kshallow.parquet') if os.path.exists(f)], ignore_index=True).drop_duplicates(['ticker', 'day', 't0']).set_index(['ticker', 'day', 't0'])
B = pd.concat([pd.read_parquet(f) for f in glob.glob('data/borrow_ibkr/signals_file_*.parquet')
               if any(n in f for n in ('nowave_fade', 'latewave_fade', 'wavefade_nw', 'timing_borrow', 'liqfade', 'unified'))])
B['day'] = pd.to_datetime(B.date).dt.strftime('%Y-%m-%d')
B = B[['ticker', 'day', 'status', 'px', 'avail_prev', 'avail_open', 'avail_close']].drop_duplicates(['ticker', 'day'])
S = S.merge(B, on=['ticker', 'day'], how='left', suffixes=('', '_b'))
nob = S.status.isna()
av = np.select([S.t0 < 8 * 3600 + 50 * 60, S.t0 <= 16 * 3600 + 39 * 60], [S.avail_prev, S.avail_open], S.avail_close)
S['borrow'] = (S.status == 'ok') & (av * S.px >= 5000)
con = duckdb.connect(); con.execute("SET memory_limit='3GB'")
moc = {}
for d, g in S[['ticker', 'day']].drop_duplicates().groupby('day'):
    con.register('tk', g[['ticker']])
    moc.update({(t, d): p for t, p in con.execute(f"""select ticker, arg_max(vwap, bucket) from read_parquet('{TAPE}/{d}.parquet') join tk using (ticker)
                                                     where bucket <= 57600 and volume > 0 group by 1""").fetchall()})
    con.unregister('tk')
# the 60-day MEDIAN $ volume (§40m)
tl = "', '".join(S.ticker.unique())
q = ("select ticker, regexp_extract(filename, '(\\d{4}-\\d{2}-\\d{2})', 1) as day, dv_pre + dv_rth + dv_post as dv "
     "from read_parquet('%s/stats/*.parquet', filename = true) where ticker in ('" + tl + "')")
sv = pd.concat([duckdb.sql(q % p).df().assign(o=i) for i, p in enumerate(('data/news/pilot', 'data/news/pr_study', 'data/news/pr_study_nw'))])
sv = sv.sort_values('o').drop_duplicates(['ticker', 'day'])
S = S.merge(duckdb.sql("""select ticker, day, median(dv) over (partition by ticker order by day rows between 60 preceding and 1 preceding) as med60
                          from sv""").df(), on=['ticker', 'day'], how='left')


def pnl(r):
    q, px, tk = r['q_' + r.ek], r['px_' + r.ek], r['tk_' + r.ek]; pm = moc.get((r.ticker, r.day), np.nan)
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
    if r.stop_sd4 == r.stop_sd4:
        return leg((r.ticker, r.day, int(r.stop_sd4)), 'take|500bp')
    return leg((r.ticker, r.day, 57300), 'step 1s|500bp')


S = S[(S.s >= 1) & S.borrow].reset_index(drop=True)
set_mode('step'); S['stop_sd4'] = S.stop_step; S['p_step'] = [pnl(r) for _, r in S.iterrows()]
set_mode('ssr'); S['stop_sd4'] = S.stop_ssr; S['p'] = [pnl(r) for _, r in S.iterrows()]
S_step = S[S.p_step.notna()].assign(p=lambda x: x.p_step).copy()
S = S[S.p.notna()].copy()
S['tier'] = np.where(S.med60 < 20e6, np.where(S.adv20_prior >= 20e6, 'hot thin', 'thin'), 'liquid')
YRS = 3.2
print('# §40n — one ruleset for the news fade: rolling continuity, re-checked each minute, close hold + z + 4 (IBKR fees, \\$5k)\n')
print(f'{len(E)} simulated candidates; borrow row missing for {nob.mean():.0%} (not borrowable); {len(S)} filled, borrowable, ≥ \\$1, '
      f'entered before 15:55. Tiers by the 60-day median (§40m).\n')


def book(m, k0, k1):
    g = S[m & (S.k >= k0) & (S.k <= k1)].sort_values('k').drop_duplicates('base')
    return g


def show(nm, g, ref=None):
    s = g.p.sort_values(ascending=False); e = {x: f'{pf(y.p):.2f}/{len(y)}' for x, y in g.groupby('era')}
    t = {x: f'{pf(y.p):.2f}/{len(y)}/\\${y.p.sum() / YRS:,.0f}' for x, y in g.groupby('tier')}
    return dict(rule=nm, trades=len(g), usd_yr=round(g.p.sum() / YRS), per_fill=f'{g.p.mean() / 50:+.2f} %', PF=round(pf(g.p), 2),
                PF_wo3=round(pf(s.iloc[3:]), 2), worst=round(g.p.min()), Benzinga=e.get('Benzinga'), NewsWare=e.get('NewsWare'),
                thin=t.get('thin'), hot_thin=t.get('hot thin'), liquid=t.get('liquid'), entry_k=g.k.value_counts().sort_index().to_dict())


rows = []
for k0, k1 in ((9, 9), (5, 9), (6, 9)):                                  # the old step-everywhere book, for comparison
    g = S_step[(S_step.gap120 < 20) & (S_step.z <= -1.15) & (S_step.k >= k0) & (S_step.k <= k1)].sort_values('k').drop_duplicates('base')
    g['tier'] = np.where(g.med60 < 20e6, np.where(g.adv20_prior >= 20e6, 'hot thin', 'thin'), 'liquid')
    rows.append(show(f'OLD (step entry ignoring SSR): gap120 < 20 & z ≤ −1.15, first k in [{k0}, {k1}]', g))
z = S.z <= -1.15
spec_old = (S.k == 9) & (S.gap_since < 60) & z & (S.tier != 'liquid')
rows.append(show('reference: §40m thin spec (k = 9, gap_since < 60, z ≤ −1.15; thin + hot thin)', S[spec_old].drop_duplicates('base')))
for cn, cm in (('gap60 < 5', S.gap60 < 5), ('gap60 < 10', S.gap60 < 10), ('gap60 < 15', S.gap60 < 15),
               ('gap120 < 10', S.gap120 < 10), ('gap120 < 20', S.gap120 < 20), ('gap120 < 30', S.gap120 < 30)):
    for k0, k1 in ((9, 9), (7, 9), (6, 9), (5, 9), (4, 9), (3, 9), (2, 9), (6, 12), (5, 12)):
        rows.append(show(f'{cn} & z ≤ −1.15, first k in [{k0}, {k1}]', book(cm & z, k0, k1)))
# §40q (user: "What if we entered all the trades on minute 3 (as long as they are continuous) without waiting for the z score?")
for cn, cm in (('gap120 < 20', S.gap120 < 20), ('gap120 < 10', S.gap120 < 10), ('gap60 < 5', S.gap60 < 5)):
    for zn, zm in (('any z', S.z.notna()), ('z ≤ 0', S.z <= 0), ('z ≤ −1.15', S.z <= -1.15), ('z > 0', S.z > 0)):
        rows.append(show(f'MINUTE 3 ONLY: {cn}, {zn}', book(cm & zm, 3, 3)))
print(pd.DataFrame(rows).to_markdown(index=False))
