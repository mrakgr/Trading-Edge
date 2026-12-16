#!/usr/bin/env python3
r"""§43c — the spike fade's z ADD checked EVERY SECOND instead of at the minute marks (user 2026-12-16: "Did the research check
adding only at 1m marks, or at 1s marks?" — only at the marks: news_fade_unified.py evaluates k = 5 … 9 at t0 + 60k).
Base: the §40t / §40u book's first legs (step ratchet everywhere, z + 4, close hold) — news_portfolio_sim.py's A.
For each first leg, every second s = 300 … 540 after the release (the marks' span) with a trade in it:
  no wave     no COMPLETE minute j = 4 … s // 60 − 1 out-trading max(minute 0, minute 1) and closing up (the marks' rule at s = 60k)
  gap60       < 5: the seconds (s − 60, s] without a trade
  z           (ln L − μ) / σ ≤ −1.15, μ / σ the VW mean / sd of ln 1 s VWAP over (t0, t0 + s] (σ frozen for the add's stop), L =
              VARIANT  s1    the last 1 s VWAP (the marks' L)
                       s30   the VWAP of the trades in (s − 30, s]
                       mark  s1, but only at s = 300, 360 … 540 (the marks, recomputed here: the control)
The first qualifying second is a second \$5k short (step 5 s ≤ 500 bp, as every leg), its own stop at its fill × exp(4 σ), MOC.
    cd research && python3 scripts/news/news_fade_sec_adds.py build > logs/news_fade_sec_adds_build.log 2>&1
    python3 -u scripts/news/pr_fill_sim.py --side short --types all --short-events data/news/fade_secadd/events.parquet \
        --cache data/news/fade_secadd/fill --out data/news/fade_secadd/sim.parquet --delays 3 > logs/news_fade_sec_adds_sim.log 2>&1
    python3 scripts/news/news_fade_sec_adds.py stops > logs/news_fade_sec_adds_stops.log 2>&1
    python3 -u scripts/news/pr_fill_sim.py --side long --types all --events data/news/fade_secadd/cover_events.parquet \
        --cache data/news/fade_secadd/cover --out data/news/fade_secadd/cover_sim.parquet --delays 3 > logs/news_fade_sec_adds_cover.log 2>&1
    python3 scripts/news/news_fade_sec_adds.py report > data/news/fade_secadd/report.md 2> logs/news_fade_sec_adds_report.log
"""
import io, contextlib, os, sys
MYCMD = sys.argv[1]
usrc = open('scripts/news/news_fade_unified.py').read().split("rows = []\nfor k0, k1 in")[0].replace("CMD = sys.argv[1]; sys.argv = sys.argv[:1]", "CMD = 'report'")
with contextlib.redirect_stdout(io.StringIO()): exec(usrc)             # S_step, pnl(), CV, moc, ld(), pf, K, YRS, TAPE
D2 = 'data/news/fade_secadd'; os.makedirs(D2, exist_ok=True)
X = S_step.assign(t_in=S_step.t0 + S_step['t_' + K])
A = X[(X.gap60 < 5) & (X.k == 3)].sort_values('k').drop_duplicates('base').copy()
ADD = X[(X.z <= -1.15) & (X.gap60 < 5) & (X.k >= 5) & (X.k <= 9) & X.base.isin(set(A.base))].sort_values('k').drop_duplicates('base')
VARS = ('s1', 's30', 'mark')
con = duckdb.connect(); con.execute("SET memory_limit='3GB'; SET threads=8")


def tape(g, hi):
    w = g[['ticker', 'rel_t0']].drop_duplicates(); con.register('w', w)
    B = con.execute(f"""select b.ticker, w.rel_t0, b.bucket, b.vwap, b.volume from read_parquet('{TAPE}/{g.day.iloc[0]}.parquet') b
                        join w using (ticker) where b.volume > 0 and b.bucket >= w.rel_t0 and b.bucket <= {hi} order by 1, 2, 3""").df()
    con.unregister('w'); return B


if MYCMD == 'build':
    out = []
    for d, g in A.groupby('day'):
        B = tape(g, 'w.rel_t0 + 540')
        for r in g.itertuples():
            b = B[(B.ticker == r.ticker) & (B.rel_t0 == r.rel_t0)]
            rel = (b.bucket - r.rel_t0).values.astype(int); px = b.vwap.values.astype(float); v = b.volume.values.astype(float)
            # the minutes (bucket ≥ t0): share volume, the last 1 s VWAP (forward-filled)
            mk = rel // 60
            sh = np.bincount(mk, weights=v, minlength=10)[:10]
            cl = np.full(10, np.nan)
            for j in range(10):
                x = px[mk == j]
                if len(x): cl[j] = x[-1]
            cl = pd.Series(cl).ffill().values
            ref = max(sh[0], sh[1])
            wave_at = next((j for j in range(4, 10) if sh[j] > ref and cl[j] > cl[j - 1]), 99)   # the first wave minute
            pos = rel > 0; rp, pp, vp = rel[pos], px[pos], v[pos]
            lv = np.log(pp); cw = np.cumsum(vp); cwx = np.cumsum(vp * lv); cwxx = np.cumsum(vp * lv * lv)
            done = set()
            for i in range(len(rp)):
                s = int(rp[i])
                if s < 300 or s > 540: continue
                if wave_at <= s // 60 - 1: break                          # a complete wave minute before s: no add from here
                if i + 1 < len(rp) and rp[i + 1] == s: continue           # (one bar a second; defensive)
                mu = cwx[i] / cw[i]; sd = np.sqrt(max(0.0, cwxx[i] / cw[i] - mu * mu))
                if not sd > 0: continue
                gap = 60 - int(((rp > s - 60) & (rp <= s)).sum())
                if gap >= 5: continue
                w30 = (rp > s - 30) & (rp <= s)
                L = {'s1': pp[i], 's30': (pp[w30] * vp[w30]).sum() / vp[w30].sum(), 'mark': pp[i]}
                for var in VARS:
                    if var in done or (var == 'mark' and s % 60 != 0): continue
                    z = (np.log(L[var]) - mu) / sd
                    if z <= -1.15 and pp[i] >= 0.8:
                        done.add(var)
                        out.append(dict(id=f'sa{var}:{r.base}', base=r.base, var=var, ticker=r.ticker, day=d, t0=int(r.rel_t0 + s),
                                        rel_t0=int(r.rel_t0), s_rel=s, z=z, sd=sd, gap60=gap, sess=r.sess, adv20_prior=r.adv20_prior,
                                        era=r.era))
            # the marks also see a minute with no trade at its last second: s = 60k with no bar (z from the last bar before)
            if 'mark' not in done:
                for k in range(5, 10):
                    s = 60 * k
                    if wave_at <= k - 1: break
                    if (rp == s).any(): continue                       # evaluated above
                    m = rp <= s
                    if m.sum() < 5: continue
                    i = int(np.flatnonzero(m)[-1]); mu = cwx[i] / cw[i]; sd = np.sqrt(max(0.0, cwxx[i] / cw[i] - mu * mu))
                    gap = 60 - int(((rp > s - 60) & (rp <= s)).sum())
                    z = (lv[i] - mu) / sd if sd > 0 else np.nan
                    if gap < 5 and z <= -1.15 and pp[i] >= 0.8:
                        out.append(dict(id=f'samark:{r.base}', base=r.base, var='mark', ticker=r.ticker, day=d, t0=int(r.rel_t0 + s),
                                        rel_t0=int(r.rel_t0), s_rel=s, z=z, sd=sd, gap60=gap, sess=r.sess, adv20_prior=r.adv20_prior, era=r.era))
                        break
    E = pd.DataFrame(out)
    E = E.assign(sig='secadd_' + E['var'], borrowable=True, w_0=0.0, w_5=0.0, f_5=np.nan, f_1800=np.nan, event='secadd_' + E['var'])
    E.to_parquet(f'{D2}/events.parquet', index=False)
    mk = E[E['var'] == 'mark']
    agree = len(set(mk.base) & set(ADD.base))
    print(f'{len(A)} first legs; adds: {E["var"].value_counts().to_dict()}; the recomputed marks vs the book\'s adds: {len(mk)} vs {len(ADD)}, '
          f'{agree} spikes in both; median second s1 {E[E["var"] == "s1"].s_rel.median():.0f}, s30 {E[E["var"] == "s30"].s_rel.median():.0f}')
    sys.exit()

AS = ld(f'{D2}/sim.parquet'); AS['id'] = AS.id.astype(str)
AS = AS.merge(pd.read_parquet(f'{D2}/events.parquet')[['id', 'base', 'var', 'rel_t0', 's_rel', 'z', 'sd', 'era']], on='id', how='left')
AS['ek'] = K
AS['tf'] = AS.t0 + AS['t_' + K]
AS['epx'] = AS['px_' + K]

if MYCMD == 'stops':
    rows = []
    F = AS[AS['q_' + K] > 0]
    for d, g in F.groupby('day'):
        B = tape(g, 57299)
        for r in g.itertuples():
            b = B[(B.ticker == r.ticker) & (B.rel_t0 == r.rel_t0) & (B.bucket > r.tf)]
            j = np.flatnonzero(b.vwap.values >= r.epx * np.exp(4 * r.sd))
            rows.append(dict(id=r.id, stop_add=int(b.bucket.values[j[0]]) if len(j) else np.nan))
    Z = pd.DataFrame(rows); Z.to_parquet(f'{D2}/stops.parquet', index=False)
    st = Z.merge(AS[['id', 'ticker', 'day']], on='id').dropna(subset=['stop_add'])
    C = pd.DataFrame(dict(id='cs:' + st.ticker + ':' + st.day + ':' + st.stop_add.astype(int).astype(str), ticker=st.ticker, day=st.day,
                          t0=st.stop_add.astype(int))).drop_duplicates('id')
    cl = F[['ticker', 'day']].drop_duplicates().assign(t0=57300)
    C = pd.concat([C, cl.assign(id='cl:' + cl.ticker + ':' + cl.day)]).drop_duplicates('id')
    have = set(CV.index)
    C = C[[(t, d, x) not in have for t, d, x in zip(C.ticker, C.day, C.t0)]]
    C = C.assign(sess='rth', event='cover', adv20_prior=np.nan, f_5=np.nan, f_1800=np.nan, w_5=np.nan)
    C.to_parquet(f'{D2}/cover_events.parquet', index=False)
    print(f'{len(F)} filled adds; stops {Z.stop_add.notna().sum()}; new cover events {len(C)}')
    sys.exit()

# ---- report ----
if os.path.exists(f'{D2}/cover_sim.parquet'):
    CV2 = ld(f'{D2}/cover_sim.parquet').drop_duplicates(['ticker', 'day', 't0']).set_index(['ticker', 'day', 't0'])
    CV = pd.concat([CV, CV2[~CV2.index.isin(CV.index)]])
Z = pd.read_parquet(f'{D2}/stops.parquet'); AS = AS.merge(Z, on='id', how='left'); AS['stop_sd4'] = AS.stop_add
# the book's BORROW rule at the add's own time (news_fade_unified: status ok and the snapshot in force — the previous close's before
# 08:50, the open's to 16:39, the close's after — holding ≥ \$5k): a release at ~08:45 has its add after 08:50, where the open's
# snapshot often shows almost nothing left (§43c follow-up: the 10 adds the recomputed marks had and the book did not)
Bw = pd.concat([pd.read_parquet(f) for f in glob.glob('data/borrow_ibkr/signals_file_*.parquet')
                if any(n in f for n in ('nowave_fade', 'latewave_fade', 'wavefade_nw', 'timing_borrow', 'liqfade', 'unified'))])
Bw['day'] = pd.to_datetime(Bw.date).dt.strftime('%Y-%m-%d')
Bw = Bw[['ticker', 'day', 'status', 'px', 'avail_prev', 'avail_open', 'avail_close']].drop_duplicates(['ticker', 'day']).rename(columns={'px': 'bpx'})
AS = AS.drop(columns=[c for c in ('status', 'avail_prev', 'avail_open', 'avail_close') if c in AS]).merge(Bw, on=['ticker', 'day'], how='left')
av = np.select([AS.t0 < 8 * 3600 + 50 * 60, AS.t0 <= 16 * 3600 + 39 * 60], [AS.avail_prev, AS.avail_open], AS.avail_close)
AS['borrow_add'] = (AS.status == 'ok') & (av * AS.bpx >= 5000)
AS = AS[(AS.s >= 1) & AS.borrow_add].copy()
AS['p'] = [pnl(r) for _, r in AS.iterrows()]
AS = AS[AS.p.notna()]
print('# §43c — the z add every second vs at the minute marks (\\$5k a leg, IBKR fees, step ratchet, z + 4, MOC; ~3.2 yrs)\n')
print(f'First legs (§40t): {len(A)}, \\${A.p.sum() / YRS:,.0f} a year, PF {pf(A.p):.2f}.\n')
rows = []
for nm, g in [('the book\'s minute-mark add (news_portfolio_sim AD)', ADD[ADD.p.notna()])] + \
             [({'mark': 'minute marks, recomputed here (control)', 's1': 'every second, the last 1 s VWAP',
                's30': 'every second, the 30 s VWAP'}[v], AS[AS['var'] == v]) for v in ('mark', 's1', 's30')]:
    s = g.p.sort_values(ascending=False); e = {k: f'{pf(y.p):.2f} / {len(y)}' for k, y in g.groupby('era')}
    tot = pd.concat([A.p, g.p])
    sec = g.s_rel.median() if 's_rel' in g else (g.k * 60).median()
    rows.append(dict(add=nm, adds=len(g), median_second=int(sec), usd_yr=round(g.p.sum() / YRS), per_trade=f'{g.p.mean() / 50:+.2f} %',
                     PF=round(pf(g.p), 2), PF_wo3=round(pf(s.iloc[3:]), 2), worst=round(g.p.min()), Benzinga=e.get('Benzinga'),
                     NewsWare=e.get('NewsWare'), book_usd_yr=round(tot.sum() / YRS), book_PF=round(pf(tot), 2)))
print(pd.DataFrame(rows).to_markdown(index=False))
# the adds the marks miss, and the ones a second check takes earlier
M = AS[AS['var'] == 'mark'].set_index('base'); S1 = AS[AS['var'] == 's1'].set_index('base')
only = S1[~S1.index.isin(M.index)]; both = S1[S1.index.isin(M.index)]
print(f'\nEvery-second (1 s) adds on spikes the marks never add to: {len(only)}, \\${only.p.sum() / YRS:,.0f} a year, PF {pf(only.p):.2f}; '
      f'on spikes both add to: {len(both)}, PF {pf(both.p):.2f} (the marks\' own adds there: PF {pf(M.loc[both.index].p):.2f}, '
      f'the 1 s add {(M.loc[both.index].s_rel - both.s_rel).median():.0f} s earlier at the median)')
