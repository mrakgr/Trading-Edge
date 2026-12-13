#!/usr/bin/env python3
r"""§30w — ENTRY TIMING for the news fade (user 2026-12-14, the list: "tune our timings to see if we could enter the trade
earlier in its lifecycle"). The spec (§30u) at minute 8 = continuous (gap_since < 60 of 540 s) AND z_since ≤ −1.15. Here the
same rules at an entry minute k ∈ {3, 4, 5, 6, 7, 8, 10, 12}: the signal at T + 60k (the end of minute k − 1 … i.e. after k
full minutes), from the 1 s tape over (T, T + 60k]:
  continuous  missing seconds < 60k / 9 (the same 11 % share as 60 of 540)
  z           z of ln(last) vs the volume-weighted mean / sd of ln(1 s vwap) since the release ≤ −1.15
  no wave     no minute in 4 … k − 1 with shares > max(minute 0, minute 1) closing up (§30's wave; k ≤ 4: none to check)
Events: every spike of both eras (data/news/second_wave{,_nw}/events.parquet), one candidate per (spike, k) that passes, price
≥ \$0.80 → data/news/fade_timing/events.parquet → `pr_fill_sim.py --side short` (a fresh cache) → the causal borrow (§30t)
and the same fees / exit (maker step30 fb300 from +30 min after the signal), \$5k.
    cd research && python3 scripts/news/news_fade_timing.py events
    python3 -u scripts/news/pr_fill_sim.py --side short --short-events data/news/fade_timing/events.parquet --types all \
        --cache data/news/fade_timing/fill --out data/news/fade_timing/sim.parquet --delays 3
    python3 scripts/news/news_fade_timing.py report > data/news/fade_timing/report.md
"""
import os, sys
CMD = sys.argv[1]; sys.argv = sys.argv[:1]
import duckdb, numpy as np, pandas as pd
D = 'data/news/fade_timing'; os.makedirs(D, exist_ok=True)
KS = (3, 4, 5, 6, 7, 8, 9, 10, 11, 12)      # k = minutes ELAPSED: the signal at T + 60k; the §30u spec's 'minute 8' entry (T + 540) is k = 9

if CMD == 'events':
    E = pd.concat([pd.read_parquet('data/news/second_wave/events.parquet').assign(era='Benzinga'),
                   pd.read_parquet('data/news/second_wave_nw/events.parquet').assign(era='NewsWare')], ignore_index=True)
    E['id'] = E.id.astype(str)
    M = pd.concat([pd.read_parquet('data/news/second_wave/minutes.parquet'), pd.read_parquet('data/news/second_wave_nw/minutes.parquet')])
    M['id'] = M.id.astype(str); MG = {i: g.set_index('k') for i, g in M[M.k <= 13].groupby('id')}
    con = duckdb.connect(); con.execute("SET memory_limit='3GB'; SET threads=8")
    out = []
    for d, g in E.groupby('day'):
        w = g[['ticker', 't0']].copy(); con.register('w', w)
        B = con.execute(f"""select b.ticker, w.t0, b.bucket, b.vwap, b.volume from read_parquet('data/intraday_1s_slim/{d}.parquet') b
                            join w using (ticker) where b.volume > 0 and b.bucket > w.t0 and b.bucket <= w.t0 + 720 order by 1, 2, 3""").df()
        con.unregister('w')
        for r in g.itertuples():
            b = B[(B.ticker == r.ticker) & (B.t0 == r.t0)]
            m = MG.get(r.id)
            if m is None or len(b) < 5: continue
            rel = (b.bucket - r.t0).values; lv = np.log(b.vwap.values.astype(float)); q = b.volume.values.astype(float)
            ref = max(m.sh.get(0, 0), m.sh.get(1, 0))
            for k in KS:
                s = rel <= 60 * k
                if s.sum() < 5: continue
                wave = any(m.sh.get(j, 0) > ref and m.cl.get(j, np.nan) > m.cl.get(j - 1, np.nan) for j in range(4, k))
                if wave: continue
                gap = 60 * k - int(s.sum())
                mu = np.average(lv[s], weights=q[s]); sd = np.sqrt(np.average((lv[s] - mu) ** 2, weights=q[s]))
                z = (lv[s][-1] - mu) / sd if sd > 0 else np.nan
                last = float(np.exp(lv[s][-1]))
                out.append(dict(id=f'ek{k}:{r.id}', base=r.id, k=k, era=r.era, ticker=r.ticker, day=d, t0=int(r.t0 + 60 * k), rel_t0=int(r.t0),
                                sess=r.sess, gap=gap, cont=gap < 60 * k / 9, z=z, last_px=last))
    X = pd.DataFrame(out)
    X.to_parquet(f'{D}/candidates.parquet', index=False)
    S = X[X.cont & (X.z <= -1.15) & (X.last_px >= 0.8)].copy()
    S['sig'] = 'fade_k' + S.k.astype(str); S['borrowable'] = True; S['w_0'] = 0.0; S['w_5'] = 0.0
    S['f_5'] = np.nan; S['f_1800'] = np.nan; S['event'] = S.sig
    S.to_parquet(f'{D}/events.parquet', index=False)
    print(f'{len(X)} (spike, k) candidates; spec-passing ≥ \\$0.80: {len(S)}', S.k.value_counts().sort_index().to_dict())
    sys.exit()

exec(open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0])     # pl_ib(), pf(), ld()
E = pd.read_parquet(f'{D}/events.parquet')
S = pd.concat([ld(f'{D}/sim.parquet'), ld(f'{D}/sim_k9.parquet'), ld(f'{D}/sim_k11.parquet')], ignore_index=True); S['id'] = S.id.astype(str)
S = S.merge(E[['id', 'k', 'era', 'base', 'z']], on='id', how='left')
B = pd.concat([pd.read_parquet(f'data/borrow_ibkr/signals_file_{n}.parquet') for n in ('nowave_fade_signals', 'latewave_fade_signals', 'wavefade_nw_signals', 'timing_borrow_signals')])
B['day'] = pd.to_datetime(B.date).dt.strftime('%Y-%m-%d')
B = B[['ticker', 'day', 'status', 'px', 'avail_prev', 'avail_open', 'avail_close']].drop_duplicates(['ticker', 'day'])
S = S.merge(B, on=['ticker', 'day'], how='left')
av = np.select([S.t0 < 8 * 3600 + 50 * 60, S.t0 <= 16 * 3600 + 39 * 60], [S.avail_prev, S.avail_open], S.avail_close)
S['borrow'] = (S.status == 'ok') & (av * S.px >= 5000)
nob = S.status.isna().mean()
S = S[(S.s >= 1) & S.borrow].reset_index(drop=True)
YRS = 3.2
print(f'# §30w — entry timing for the news fade (spec at minute k: continuous + z ≤ −1.15; causal borrow, IBKR fees, \\$5k)\n')
print(f'(no borrow row for {nob:.0%} of the simulated candidates; they count as not borrowable)\n')
rows = []
for rule in ('step 5s|500bp', 'join touch 60s|50bp'):
    r = pl_ib(S, rule, 'step30 fb300', 'short'); S['p'] = r.ib.values; f = r.f.astype(bool).values
    for k in KS:
        g = S[f & (S.k == k)]
        if not len(g): continue
        s = g.p.sort_values(ascending=False)
        rows.append(dict(entry=rule, k=k, fills=len(g), usd_yr=round(g.p.sum() / YRS), per_fill=f'{g.p.mean() / 50:+.2f} %', PF=round(pf(g.p), 2),
                         PF_wo3=round(pf(s.iloc[3:]), 2), win=f'{(g.p > 0).mean():.0%}', worst=round(g.p.min()),
                         Benzinga=f"{pf(g[g.era == 'Benzinga'].p):.2f}/{(g.era == 'Benzinga').sum()}",
                         NewsWare=f"{pf(g[g.era == 'NewsWare'].p):.2f}/{(g.era == 'NewsWare').sum()}"))
print(pd.DataFrame(rows).to_markdown(index=False), '\n')
r = pl_ib(S, 'step 5s|500bp', 'step30 fb300', 'short'); S['p'] = r.ib.values; S = S[r.f.astype(bool).values]
print('## first qualifying minute per spike (enter once, at the earliest k ≥ k0 that passes; step 5 s)\n')
for k0 in (3, 4, 5, 6, 8, 9):
    g = S[S.k >= k0].sort_values('k').drop_duplicates('base')
    s = g.p.sort_values(ascending=False)
    print(f'- from minute {k0}: {len(g)} trades, \\${g.p.sum() / YRS:,.0f} a year, PF {pf(g.p):.2f} ({pf(s.iloc[3:]):.2f}), '
          f'entry minutes {g.k.value_counts().sort_index().to_dict()}; ' + ', '.join(f'{e} {pf(y.p):.2f}' for e, y in g.groupby('era')))
