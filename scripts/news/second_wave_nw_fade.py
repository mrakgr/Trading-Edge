#!/usr/bin/env python3
r"""§30m — the MINUTE-8 FADE with the WAVE STOP on the NewsWare years, 2023-09 → 2025-11 (user 2026-12-14: "Was the testing we
did before only on the Benzinga book?" — yes, §30-30l used only the labelled Benzinga year). Same rules as §30e-k:
  events  second_wave.py scan on pr_study_nw/llm_tape_events.parquet (thin names < \$20M ADV, pre / RTH, one ticker; spike ≥ +10 %
          and ≥ \$300k in minutes 0-1) → data/news/second_wave_nw/; the CAUSAL fade = no second wave BY minute 8 (late waves in),
          short signal at the release + 540 s (fade_events.parquet)
  borrow  IBorrowDesk acct 2 (signals_file_wavefade_nw_signals.parquet): ≥ \$5k available
  entry   maker: step 5 s ratchet ≤ s − 5 %, or join touch 60 s; price ≥ \$1
  stop    block minutes 9-38 after the release: shares > max(minute 0, minute 1) and the minute closes above the previous one;
          the cover at the end of that minute + 3 s (pr_fill_sim.py --side long, fresh cache data/news/pr_fill_wavestop_nw):
          marketable (take ≤ +5 %) or the 1 s maker ratchet (≤ +5 %; its unfilled part exits with the normal cover)
  exit    maker step30 with the 300 s fallback from +30 min; IBKR fees, \$5k
    cd research && python3 scripts/news/second_wave_nw_fade.py stops    # → data/news/second_wave_nw/stop_cover_events.parquet
    python3 -u scripts/news/pr_fill_sim.py --side long --events data/news/second_wave_nw/stop_cover_events.parquet --types wave_stop \
        --cache data/news/pr_fill_wavestop_nw --out data/news/pr_fill_wavestop_nw/sim.parquet --delays 3
    python3 scripts/news/second_wave_nw_fade.py report > data/news/pr_fill_wavefade_nw/report.md
"""
import sys
CMD = sys.argv[1]; sys.argv = sys.argv[:1]
import numpy as np, pandas as pd
exec(open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0])     # pl_ib(), side_fee(), pf(), ld()
D = 'data/news/second_wave_nw'
X = pd.read_parquet(f'{D}/events.parquet'); X['id'] = X.id.astype(str)
M = pd.read_parquet(f'{D}/minutes.parquet'); M['id'] = M.id.astype(str)
F = pd.read_parquet(f'{D}/fade_events.parquet'); F['base'] = F.id.str[5:]
F = F.merge(X[['id', 't0', 'ref_sh']].rename(columns={'id': 'base', 't0': 'base_t0'}), on='base')


def stop_rel(base, ref):
    m = MG.get(base)
    if m is None: return np.nan
    for k in range(9, 39):
        if k not in m.index or k - 1 not in m.index: continue
        sh, cl, pc = m.at[k, 'sh'], m.at[k, 'cl'], m.at[k - 1, 'cl']
        if sh > ref and cl == cl and pc == pc and cl > pc: return 60 * (k + 1)
    return np.nan


MG = {i: g.set_index('k') for i, g in M[M.id.isin(F.base)].groupby('id')}
F['stop_rel'] = [stop_rel(b, r) for b, r in zip(F.base, F.ref_sh)]
if CMD == 'stops':
    s = F[F.stop_rel.notna() & (F.p_0 >= 0.8)]
    E = pd.DataFrame(dict(ticker=s.ticker, day=s.day, t0=(s.base_t0 + s.stop_rel).astype(int), sess=s.sess, adv20_prior=s.adv20_prior))
    E = E.drop_duplicates(['ticker', 'day', 't0'])
    E['id'] = 'stopn:' + E.ticker + ':' + E.day + ':' + E.t0.astype(str); E['event'] = 'wave_stop'
    for c in ('f_5', 'f_1800', 'w_5'): E[c] = np.nan
    E.to_parquet(f'{D}/stop_cover_events.parquet', index=False)
    print(f'{len(F)} fade events, {F.stop_rel.notna().sum()} with a wave stop; {len(E)} cover events (price ≥ 0.8)')
    sys.exit()

S = ld('data/news/pr_fill_wavefade_nw/sim.parquet'); S['id'] = S.id.astype(str)
S = S.merge(F[['id', 'base_t0', 'stop_rel', 'sig']], on='id', how='left', suffixes=('', '_f'))
B = pd.read_parquet('data/borrow_ibkr/signals_file_wavefade_nw_signals.parquet')
B['day'] = pd.to_datetime(B.date).dt.strftime('%Y-%m-%d'); B['borrow'] = (B.status == 'ok') & (B.avail_known * B.px >= 5000)
S = S.merge(B[['ticker', 'day', 'borrow']].drop_duplicates(['ticker', 'day']), on=['ticker', 'day'], how='left')
S['borrow'] = S.borrow.fillna(False).astype(bool)
CV = ld('data/news/pr_fill_wavestop_nw/sim.parquet').set_index(['ticker', 'day', 't0'])
YRS = (pd.to_datetime(S.day).max() - pd.to_datetime(S.day).min()).days / 365.25
print(f'# §30m — the minute-8 fade + wave stop on NewsWare ({S.day.min()} → {S.day.max()}, {YRS:.1f} yrs; maker entries, IBKR fees, \\$5k)\n')
print(f'{len(S)} causal fade events ({S.sig.value_counts().to_dict()}); price ≥ \\$1 at the signal {int((S.s >= 1).sum())}; '
      f'of those borrowable {S[S.s >= 1].borrow.mean():.0%}; wave stop present {S.stop_rel.notna().mean():.0%}.\n')
rows = []
for k in ('step 5s|500bp', 'join touch 60s|50bp'):
    r = pl_ib(S.reset_index(drop=True), k, 'step30 fb300', 'short')
    for stop_nm, cov in (('none', '-'), ('wave stop', 'take|500bp'), ('wave stop', 'step 1s|500bp')):
        out = []
        for i, x in enumerate(S.itertuples()):
            q, px, tf = S['q_' + k].iloc[i], S['px_' + k].iloc[i], S['t_' + k].iloc[i]
            if not (q > 0) or not (x.s >= 1 and x.borrow): continue
            base_p = r.ib.iloc[i]; p, stopped = base_p, False
            sr = x.stop_rel if stop_nm != 'none' else np.nan
            if sr == sr:
                if tf == tf and tf > sr - 540: continue
                key = (x.ticker, x.day, int(x.base_t0 + sr))
                if key in CV.index and CV.loc[key, 'q_' + cov] > 0:
                    c = CV.loc[key]; pc = c['px_' + cov]
                    frac = min(1.0, c['q_' + cov] / (5000.0 / c['s'])) if cov != 'take|500bp' else 1.0
                    V0, V1 = px * q * frac, pc * q * frac
                    taken = c['tk_' + cov] / max(c['q_' + cov], 1)
                    part = V0 - V1 - side_fee(pd.Series([q * frac]), pd.Series([V0]), pd.Series([0.0]), pd.Series([q * frac]), pd.Series([px])).iloc[0] \
                           - side_fee(pd.Series([q * frac]), pd.Series([V1]), pd.Series([q * frac * taken]), pd.Series([q * frac * (1 - taken)]), pd.Series([pc])).iloc[0] - 0.0000206 * V0
                    p = part + (1 - frac) * base_p; stopped = True
            out.append(dict(p=p, stopped=stopped, day=x.day, sig=x.sig))
        g = pd.DataFrame(out); p = g.p; s = p.sort_values(ascending=False)
        yr = {y: round(pf(p[g.day.str[:4] == y]), 2) for y in sorted(g.day.str[:4].unique())}
        rows.append(dict(entry=k, stop=stop_nm, cover=cov, fills=len(p), stopped=int(g.stopped.sum()), usd=round(p.sum()),
                         usd_yr=round(p.sum() / YRS), PF=round(pf(p), 2), PF_wo3=round(pf(s.iloc[3:]), 2), win=round((p > 0).mean() * 100),
                         worst=round(p.min()), late_wave_usd=round(p[g.sig == 'late_wave_min8'].sum()), PF_by_year=yr))
print(pd.DataFrame(rows).to_markdown(index=False))
