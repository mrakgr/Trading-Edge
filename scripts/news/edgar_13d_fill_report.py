#!/usr/bin/env python3
r"""§29c — REAL FILLS and the WIRE OVERLAP for the 13D take-private proposals (user 2026-12-11: "Run the real-fill sim and
check the wire overlap"). Events: the 65 CLEAN proposals of §29b (data/news/edgar13d/fill_long_events.parquet), pr_fill_sim.py
--side long --delays 3 (→ data/news/pr_fill_13d/sim.parquet: Massive NBBO quotes, the bulk prints, the queue model, latency
216 ms; overnight signals skipped). P&L at IBKR Pro Tiered fees (pr_book_ibkr_fees.py), \$5k a signal, exit at +30 min.
Wire overlap: any press release on the same ticker in llm_tape_events.parquet (the labelled wire, 2025-11-24 →) from 24 h
before to 1 h after the 13D's acceptance.
    cd research && python3 scripts/news/edgar_13d_fill_report.py > data/news/pr_fill_13d/report.md
"""
import sys
sys.argv = sys.argv[:1]
import numpy as np, pandas as pd
exec(open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0])     # pl_ib(), pf(), ld()
E = pd.read_parquet('data/news/edgar13d/fill_long_events.parquet')


def newest(s):
    if not isinstance(s, str) or not s: return pd.NaT
    return max(pd.to_datetime(s.split('|'), format='%B %d, %Y', errors='coerce'))


E['age'] = (pd.to_datetime(E.day) - E.dates_near.map(newest)).dt.days
E['fresh'] = E.age.isna() | (E.age <= 10)
S = ld('data/news/pr_fill_13d/sim.parquet').merge(E[['id', 'prem', 'fresh', 'acceptance_utc', 'filer', 'offer_px', 'p_0', 'adv20_prior']], on='id')
S['year'] = S.day.str[:4]

# ---- the wire overlap ----
W = pd.read_parquet('data/news/pr_study/llm_tape_events.parquet', columns=['ticker', 't_et', 'event', 'title', 'wire'])
W['t_utc'] = pd.to_datetime(W.t_et).dt.tz_localize('America/New_York', ambiguous='NaT', nonexistent='NaT').dt.tz_convert('UTC') \
    if pd.to_datetime(W.t_et).dt.tz is None else pd.to_datetime(W.t_et).dt.tz_convert('UTC')
ov = []
for r in E.itertuples():
    acc = pd.Timestamp(r.acceptance_utc)
    if acc < pd.Timestamp('2025-11-24', tz='UTC'): ov.append(('no wire data', np.nan, '', '')); continue
    w = W[(W.ticker == r.ticker) & (W.t_utc >= acc - pd.Timedelta(hours=24)) & (W.t_utc <= acc + pd.Timedelta(hours=1))]
    if not len(w): ov.append(('filing only', np.nan, '', '')); continue
    w = w.assign(lag=(w.t_utc - acc).dt.total_seconds()).sort_values('lag')
    x = w.iloc[0]
    ov.append(('wire first' if x.lag < 30 else 'filing first', x.lag, x.event, str(x.title)[:90]))
# ⚠ a same-ticker release in the window need not be the proposal (YI 09-17 = earnings, DIN 11-03 = a promotion): read the titles
E[['wire', 'wire_lag_s', 'wire_event', 'wire_title']] = pd.DataFrame(ov, index=E.index)
S = S.merge(E[['id', 'wire', 'wire_lag_s']], on='id')

print('# §29c — 13D take-private proposals: real fills (IBKR fees, \\$5k, +30 min) and the wire overlap\n')
print(f'{len(E)} clean proposal events; {len(S)} simulated (overnight skipped).\n')
rows = []
for k in ('take|500bp', 'take1 3s|200bp', 'step 3s|500bp', 'join touch 60s|50bp'):
    for x in ('step10 fb300', 'step30 fb300', 'bid'):
        r = pl_ib(S, k, x, 'long')
        for nm, m in (('fresh ≥ 10 %', S.fresh & (S.prem >= 0.1)), ('all clean', S.prem.notna()), ('premium < 10 %', S.prem < 0.1)):
            g = r[m.values & r.f.astype(bool).values].ib; s = g.sort_values(ascending=False)
            rows.append(dict(entry=k, exit=x, set=nm, fills=len(g), of=int(m.sum()), usd=round(g.sum()), mean_pct=round(g.sum() / 5000 / max(len(g), 1) * 100, 2),
                             PF=round(pf(g), 2), PF_wo_top3=round(pf(s.iloc[3:]), 2), win=f'{(g > 0).mean() * 100:.0f}%', worst=round(g.min()) if len(g) else np.nan))
T = pd.DataFrame(rows)
print('## Entry × exit (IBKR fees)\n'); print(T.to_markdown(index=False), '\n')
r = pl_ib(S, 'take|500bp', 'step10 fb300', 'long'); S['pnl'] = r.ib.values; S['filled'] = r.f.astype(bool).values
F = S[S.fresh & (S.prem >= 0.1)]
print('## fresh ≥ 10 %, TAKE ≤ +5 % / exit step10 fb300 (the best entry) — by year, by wire\n')
for by in ('year', 'wire', 'sess'):
    print(F.groupby(by).apply(lambda g: pd.Series(dict(events=len(g), fills=int(g.filled.sum()), usd=round(g.pnl[g.filled].sum()),
                                                       PF=round(pf(g.pnl[g.filled]), 2), win=(g.pnl[g.filled] > 0).mean() * 100)), include_groups=False).round(1).to_markdown(), '\n')
print('## wire overlap (all clean events from 2025-11-24)\n')
X = E[E.wire != 'no wire data']
print(X.wire.value_counts().to_markdown(), '\n')
for r in X.sort_values('day').itertuples():
    print(f'- {r.day} {r.ticker} prem {r.prem * 100:+.0f}% fresh {r.fresh}: {r.wire}' + (f' ({r.wire_lag_s:+.0f} s, {r.wire_event}: {r.wire_title})' if r.wire_title else ''))
print('\n## per fill (fresh ≥ 10 %)\n')
for r in F.sort_values('day').itertuples():
    print(f'- {r.day} {r.sess} {r.ticker} p0 {r.p_0:.2f} offer {r.offer_px:.2f} ({r.prem * 100:+.0f}%) {r.wire}: ' + (f'\\${r.pnl:+,.0f}' if r.filled else 'no fill'))
