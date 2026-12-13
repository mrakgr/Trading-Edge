#!/usr/bin/env python3
r"""§30s — REAL FILLS for the no-news core fade (user 2026-12-14: "Yes" to the real-fill test of §30r). Events: §30r's price-only
spikes with NO release that day, in the core (gap_since < 60, retrace ≤ −5 %), short signal at T + 540
(data/news/price_spike/pso_core_events.parquet, 1,374); borrow IBorrowDesk acct 2 (signals_file_pso_core_signals.parquet, 349
units); entries `pr_fill_sim.py --side short` → data/news/pr_fill_pso_core/; wave-stop covers (block minutes 9-38, shares >
max(min 0, min 1) closing up) `--side long` → data/news/pr_fill_pso_stop/. Same rules as §30m: price ≥ \$1, borrowable, maker
entry, exit step30 fb300 at +30 min, IBKR fees, \$5k.
    cd research && python3 scripts/news/pso_core_report.py > data/news/pr_fill_pso_core/report.md
"""
import numpy as np, pandas as pd
exec(open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0])     # pl_ib(), side_fee(), pf(), ld()
E = pd.read_parquet('data/news/price_spike/pso_core_events.parquet')
S = ld('data/news/pr_fill_pso_core/sim.parquet'); S['id'] = S.id.astype(str)
S = S.merge(E[['id', 'base_t0', 'stop_k']], on='id', how='left')
S['stop_rel'] = 60 * (S.stop_k + 1)
B = pd.read_parquet('data/borrow_ibkr/signals_file_pso_core_signals.parquet')
B['day'] = pd.to_datetime(B.date).dt.strftime('%Y-%m-%d'); B['borrow'] = (B.status == 'ok') & (B.avail_known * B.px >= 5000)
S = S.merge(B[['ticker', 'day', 'borrow']].drop_duplicates(['ticker', 'day']), on=['ticker', 'day'], how='left')
S['borrow'] = S.borrow.fillna(False).astype(bool)
CV = ld('data/news/pr_fill_pso_stop/sim.parquet').set_index(['ticker', 'day', 't0'])
YRS = (pd.to_datetime(S.day).max() - pd.to_datetime(S.day).min()).days / 365.25
print(f'# §30s — real fills, the NO-NEWS core fade ({S.day.min()} → {S.day.max()}, {YRS:.1f} yrs; maker entries, IBKR fees, \\$5k)\n')
print(f'{len(S)} events; price ≥ \\$1 at the signal {int((S.s >= 1).sum())}; of those borrowable {S[S.s >= 1].borrow.mean():.0%}; '
      f'wave stop present {S.stop_k.notna().mean():.0%}\n')
rows = []
for k in ('step 5s|500bp', 'join touch 60s|50bp'):
    r = pl_ib(S.reset_index(drop=True), k, 'step30 fb300', 'short')
    for stop_nm, cov in (('none', '-'), ('wave stop', 'step 1s|500bp')):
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
                    frac = min(1.0, c['q_' + cov] / (5000.0 / c['s']))
                    V0, V1 = px * q * frac, pc * q * frac
                    taken = c['tk_' + cov] / max(c['q_' + cov], 1)
                    part = V0 - V1 - side_fee(pd.Series([q * frac]), pd.Series([V0]), pd.Series([0.0]), pd.Series([q * frac]), pd.Series([px])).iloc[0] \
                           - side_fee(pd.Series([q * frac]), pd.Series([V1]), pd.Series([q * frac * taken]), pd.Series([q * frac * (1 - taken)]), pd.Series([pc])).iloc[0] - 0.0000206 * V0
                    p = part + (1 - frac) * base_p; stopped = True
            out.append(dict(p=p, stopped=stopped, day=x.day, sess=x.sess))
        g = pd.DataFrame(out); p = g.p; s = p.sort_values(ascending=False)
        rows.append(dict(entry=k, stop=stop_nm, fills=len(p), stopped=int(g.stopped.sum()), usd=round(p.sum()), usd_yr=round(p.sum() / YRS),
                         per_fill=f'{p.mean() / 50:+.2f} %', PF=round(pf(p), 2), PF_wo3=round(pf(s.iloc[3:]), 2), win=f'{(p > 0).mean():.0%}',
                         worst=round(p.min()), PF_by_year={y: round(pf(p[g.day.str[:4] == y]), 2) for y in sorted(g.day.str[:4].unique())},
                         PF_pre_rth=f"{pf(p[g.sess == 'pre']):.2f} / {pf(p[g.sess == 'rth']):.2f}"))
print(pd.DataFrame(rows).to_markdown(index=False))
