#!/usr/bin/env python3
r"""§40f — the WAVE STOP on the fade held to the close (user 2026-12-15: "Yes. If you recall from the previous session, we were
testing out record volume stops with the price up in the last minute"). §30h-l's stop, watched over the WHOLE hold:
  minutes are blocks aligned to the release r0 (minute k = [r0 + 60k, r0 + 60(k + 1))); ref = max(shares of minute 0, minute 1);
  the stop fires at the end of the first minute k, starting at the first minute after the entry fill, whose shares > ref × mult
  and whose last 1 s VWAP closes above the previous minute's; watched until 15:55 (the close cover's start)
  cover: from the stop minute's end + 3 s (pr_fill_sim --side long on data/news/thin_spikes/stop_cover_events.parquet, cache
  data/news/pr_fill_closestop): the 1 s maker ratchet (≤ +5 %, 60 s) — its unfilled part at the closing print — or a take ≤ +5 %
  not stopped: MOC (the closing print), as §40e
    cd research && python3 scripts/news/news_fade_close_stop.py build     # stop minutes → data/news/thin_spikes/close_stops.parquet
    python3 -u scripts/news/pr_fill_sim.py --side long --types all --events data/news/thin_spikes/stop_cover_events.parquet \
        --cache data/news/pr_fill_closestop --out data/news/pr_fill_closestop/sim.parquet --delays 3
    python3 scripts/news/news_fade_close_stop.py report > data/news/fade_close_stop.md
"""
import io, contextlib, sys
CMD = sys.argv[1]
src = open('scripts/news/news_fade_close_report.py').read().split("print('# §40e")[0]
with contextlib.redirect_stdout(io.StringIO()): exec(src)          # T (thin), L (liquid), C (close covers), moc, close_pl, book, side_fee, pf
MULTS = (1.0, 1.5)
PX = (0.3, 0.5, 1.0)
SDN = (2, 3, 4)
K = 'step 5s|500bp'


def entries():
    a = T.assign(book='thin', ek=K); b = L.assign(book='liquid', ek=np.where(L.ssr, 'join touch 60s|50bp', K))
    D = pd.concat([a, b], ignore_index=True)
    D['tf'] = [D.t0[i] + D.loc[i, 't_' + k] for i, k in zip(D.index, D.ek)]     # absolute second of the entry fill (t_ = s after the signal)
    D['r0'] = D.t0 - 540
    D['epx'] = [D.loc[i, 'px_' + k] for i, k in zip(D.index, D.ek)]
    return D


if CMD == 'build':
    D = entries(); rows = []
    for d, g in D.groupby('day'):
        w = g[['ticker', 'r0']].drop_duplicates(); con.register('w', w)
        Bt = con.execute(f"""select b.ticker, w.r0, b.bucket, b.vwap, b.volume from read_parquet('data/intraday_1s_slim/{d}.parquet') b join w using (ticker)
                             where b.volume > 0 and b.bucket >= w.r0 and b.bucket < 57300 order by 1, 2, 3""").df()
        con.unregister('w')
        for r in g.itertuples():
            b = Bt[(Bt.ticker == r.ticker) & (Bt.r0 == r.r0)]
            o = dict(id=r.id, ticker=r.ticker, day=d, r0=r.r0)
            if len(b):
                k = ((b.bucket - r.r0) // 60).values
                m = pd.DataFrame(dict(k=k, sh=b.volume.values, cl=b.vwap.values)).groupby('k').agg(sh=('sh', 'sum'), cl=('cl', 'last'))
                m = m.reindex(range(int((57300 - r.r0) // 60))); m['sh'] = m.sh.fillna(0); m['cl'] = m.cl.ffill()
                ref = m.sh.iloc[:2].max()
                k0 = int(np.ceil((r.tf - r.r0) / 60)) if r.tf == r.tf else 9
                end = r.r0 + 60 * (m.index.values + 1)                     # each block minute's end second
                up = (m.cl > m.cl.shift(1)).values
                for mu in MULTS:
                    hit = (m.sh.values > ref * mu) & up; hit[:max(k0, 2)] = False
                    ks = np.flatnonzero(hit)
                    o[f'stop_{mu:g}'] = int(end[ks[0]]) if len(ks) else np.nan
                # §40f open-aware (user: "whether we should be stopping out at the open"): skip the block minutes ending in the
                # first ~5 RTH minutes (34200, 34560]; 'openref' also raises the bar after them to max(ref, the opening minutes' shares)
                op = (end > 34200) & (end <= 34560)
                hit = (m.sh.values > ref) & up & ~op; hit[:max(k0, 2)] = False
                ks = np.flatnonzero(hit); o['stop_open5'] = int(end[ks[0]]) if len(ks) else np.nan
                ref2 = max(ref, m.sh.values[op].max()) if op.any() else ref
                hit = (m.sh.values > np.where(end > 34560, ref2, ref)) & up & ~op; hit[:max(k0, 2)] = False
                ks = np.flatnonzero(hit); o['stop_openref'] = int(end[ks[0]]) if len(ks) else np.nan
                # §40g PRICE stops (user: "a simple price stop 100% away"): the first 1 s VWAP ≥ entry × (1 + X) after the fill
                if r.tf == r.tf and r.epx == r.epx:
                    a = b[b.bucket > r.tf]
                    for X in PX:
                        j = np.flatnonzero(a.vwap.values >= r.epx * (1 + X))
                        o[f'stop_px{int(X * 100)}'] = int(a.bucket.values[j[0]]) if len(j) else np.nan
                    # §40h VOLATILITY stop (user: "the price stop at z score on entry + 2's level"): the VW sd of ln 1 s VWAP over
                    # (r0, r0 + 540], frozen at the signal; z(stop) = z(entry fill) + n  ⇔  stop = entry fill × exp(n · sd)
                    w9 = b[(b.bucket > r.r0) & (b.bucket <= r.r0 + 540)]
                    if len(w9) >= 5:
                        lv = np.log(w9.vwap.values); q9 = w9.volume.values.astype(float)
                        mu = np.average(lv, weights=q9); sd = float(np.sqrt(np.average((lv - mu) ** 2, weights=q9))); o['sd9'] = sd
                        for nn in SDN:
                            j = np.flatnonzero(a.vwap.values >= r.epx * np.exp(nn * sd))
                            o[f'stop_sd{nn}'] = int(a.bucket.values[j[0]]) if len(j) else np.nan
            rows.append(o)
    Z = pd.DataFrame(rows); Z.to_parquet('data/news/thin_spikes/close_stops.parquet', index=False)
    s = pd.concat([Z[['ticker', 'day', c]].rename(columns={c: 't0'}) for c in [f'stop_{mu:g}' for mu in MULTS] + ['stop_open5', 'stop_openref'] + [f'stop_px{int(X * 100)}' for X in PX] + [f'stop_sd{nn}' for nn in SDN]]).dropna()
    s['t0'] = s.t0.astype(int); s = s.drop_duplicates()
    E = pd.DataFrame(dict(id='cs:' + s.ticker + ':' + s.day + ':' + s.t0.astype(str), ticker=s.ticker, day=s.day, t0=s.t0, sess='rth',
                          event='close_stop', adv20_prior=np.nan, f_5=np.nan, f_1800=np.nan, w_5=np.nan))
    E.to_parquet('data/news/thin_spikes/stop_cover_events.parquet', index=False)
    print('2 sd in % (exp(2 sd) − 1), quantiles:', ((np.exp(2 * Z.sd9) - 1) * 100).quantile([.1, .25, .5, .75, .9]).round(1).to_dict())
    print(f"{len(Z)} entries; stopped: " + ', '.join(f'{c} {Z[c].notna().sum()}' for c in Z.columns if c.startswith('stop_')) + f'; {len(E)} cover events')
    sys.exit()

D = entries(); Z = pd.read_parquet('data/news/thin_spikes/close_stops.parquet'); D = D.merge(Z.drop(columns=['ticker', 'day', 'r0']), on='id', how='left')
CS = ld('data/news/pr_fill_closestop/sim.parquet').drop_duplicates(['ticker', 'day', 't0']).set_index(['ticker', 'day', 't0'])
PT = book(T, K); PL = book(L, K, 'join touch 60s|50bp')
base = pd.concat([PT.assign(book='thin'), PL.assign(book='liquid')], ignore_index=True)


def stopped_pl(i, r, st, cov):
    k = r.ek; q, px, tk = r['q_' + k], r['px_' + k], r['tk_' + k]
    key = (r.ticker, r.day, int(st))
    if key not in CS.index: return np.nan
    c = CS.loc[key]; V0 = px * q; pm = moc.get((r.ticker, r.day), np.nan)
    cq, cp, ctk = c['q_' + cov], c['px_' + cov], c['tk_' + cov]
    fr = min(1.0, cq / (5000.0 / c['s'])) if cq == cq and cq > 0 else 0.0
    qa, qb = q * fr, q * (1 - fr)
    V1 = (cp * qa if qa > 0 else 0.0) + (pm * qb if qb > 0 else 0.0)
    taken = (ctk / cq * qa if qa > 0 else 0.0) + qb
    f0 = side_fee(pd.Series([q]), pd.Series([V0]), pd.Series([tk]), pd.Series([q - tk]), pd.Series([px])).iloc[0] + 0.0000206 * V0
    return V0 - V1 - f0 - side_fee(pd.Series([q]), pd.Series([V1]), pd.Series([taken]), pd.Series([q - taken]), pd.Series([V1 / q])).iloc[0]


print('# §40f — the wave stop on the fade held to the close (real fills, both eras, IBKR fees, \\$5k)\n')
spec = (D.book == 'thin') & (D.gap_since < 60) & (D.z_since <= -1.15)
sets = [('thin, the spec', spec), ('thin, all fades', D.book == 'thin'), ('liquid, all fades', D.book == 'liquid'),
        ('liquid, continuous', (D.book == 'liquid') & (D.gap_since < 60))]
for sn, m in sets:
    rows = []
    ok = m & base.moc.notna()
    for stop, mu, cov in (('none', None, None), ('wave 1.0×, 1 s ratchet', 1.0, 'step 1s|500bp'), ('wave 1.0×, take', 1.0, 'take|500bp'),
                          ('wave 1.5×, 1 s ratchet', 1.5, 'step 1s|500bp'), ('wave 1.0×, skip the open, ratchet', 'open5', 'step 1s|500bp'),
                          ('wave 1.0×, skip the open + beat it after, ratchet', 'openref', 'step 1s|500bp'),
                          ('price +30 %, take', 'px30', 'take|500bp'), ('price +50 %, take', 'px50', 'take|500bp'),
                          ('price +100 %, take', 'px100', 'take|500bp'), ('z + 2 (vol stop), take', 'sd2', 'take|500bp'),
                          ('z + 3, take', 'sd3', 'take|500bp'), ('z + 4, take', 'sd4', 'take|500bp')):
        p = base.moc.copy(); n_st = 0
        if mu:
            for i in D.index[ok]:
                st = D.at[i, f'stop_{mu:g}' if isinstance(mu, float) else f'stop_{mu}']
                if st == st:
                    v = stopped_pl(i, D.loc[i], st, cov)
                    if v == v: p.at[i] = v; n_st += 1
        x = p[ok]; s = x.sort_values(ascending=False); e = {k: f'{pf(y):.2f}' for k, y in x.groupby(D.era[ok])}
        rows.append(dict(stop=stop, fills=len(x), stopped=n_st, usd_yr=round(x.sum() / 3.2), per_fill=f'{x.mean() / 50:+.2f} %', PF=round(pf(x), 2),
                         PF_wo3=round(pf(s.iloc[3:]), 2), worst=round(x.min()), worst5=[round(v) for v in x.nsmallest(5)],
                         Benzinga=e.get('Benzinga'), NewsWare=e.get('NewsWare')))
    print(f'### {sn} (exit at the close, MOC)\n'); print(pd.DataFrame(rows).to_markdown(index=False), '\n')
