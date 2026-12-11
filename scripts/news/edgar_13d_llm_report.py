#!/usr/bin/env python3
r"""§29e — the LLM-built take-private proposal book: real fills (IBKR fees, \$5k, exit +30 min) and the wire overlap.
Events: edgar_13d_llm_book.py → data/news/edgar13d/llm_events.parquet; fills: pr_fill_sim.py --side long --delays 3
--post 4400 → data/news/pr_fill_13d_llm/sim.parquet. Compared with the keyword (clean-rule) book of §29b-c.
    cd research && python3 scripts/news/edgar_13d_llm_report.py > data/news/pr_fill_13d_llm/report.md
"""
import sys
sys.argv = sys.argv[:1]
import numpy as np, pandas as pd
exec(open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0])     # pl_ib(), pf(), ld()
E = pd.read_parquet('data/news/edgar13d/llm_events.parquet')
E['age'] = (pd.to_datetime(E.day) - pd.to_datetime(E.proposal_date, errors='coerce')).dt.days
E['kw'] = E.id.str.replace('llm13d:', '').isin(set(pd.read_parquet('data/news/edgar13d/fill_long_events.parquet').accession))
E['year'] = E.day.str[:4]
E['prem_bin'] = pd.cut(E.prem, [-9, 0, 0.1, 0.25, 0.5, 99], labels=['≤ 0', '0-10%', '10-25%', '25-50%', '> 50%']).astype(str)
S = ld('data/news/pr_fill_13d_llm/sim.parquet')
S = S.merge(E[['id', 'prem', 'prem_bin', 'acquisition_proposal', 'age', 'kw', 'year', 'acceptance_utc', 'offer_px']], on='id')

# wire overlap (llm_tape_events, 2025-11-24 →), same rule as §29c
W = pd.read_parquet('data/news/pr_study/llm_tape_events.parquet', columns=['ticker', 't_et', 'event', 'title'])
t = pd.to_datetime(W.t_et)
W['t_utc'] = t.dt.tz_localize('America/New_York', ambiguous='NaT', nonexistent='NaT').dt.tz_convert('UTC') if t.dt.tz is None else t.dt.tz_convert('UTC')
W = W[W.event.isin(['takeover_with_price', 'merger_or_spac_combination', 'other', 'shareholder_letter_or_corporate_update'])]
ov = []
for r in E.itertuples():
    acc = pd.Timestamp(r.acceptance_utc)
    if acc < pd.Timestamp('2025-11-24', tz='UTC'): ov.append('no wire data'); continue
    w = W[(W.ticker == r.ticker) & (W.t_utc >= acc - pd.Timedelta(hours=24)) & (W.t_utc <= acc + pd.Timedelta(hours=1))]
    w = w[w.title.str.contains('propos|offer|acquir|take.?private|going.?private|buyout', case=False, na=False)]
    ov.append('filing only' if not len(w) else ('wire first' if ((w.t_utc - acc).dt.total_seconds() < 30).any() else 'filing first'))
E['wire'] = ov
S = S.merge(E[['id', 'wire']], on='id')

print('# §29e — LLM-built take-private proposal book (2024-01 → 2026-11)\n')
print(f'{len(E)} events with a tape ({E.acquisition_proposal.value_counts().to_dict()}); {E.kw.sum()} also in the keyword book; '
      f'{len(S)} simulated (overnight skipped). IBKR fees, \\$5k, exit +30 min.\n')
print('## the \\$5k-VWAP model (all events): by premium\n')
print(E.groupby('prem_bin').apply(lambda g: pd.Series(dict(events=len(g), tradeable=int(g.fast.notna().sum()), fast_mean=g.fast.mean() * 100,
      fast_med=g.fast.median() * 100, close_med=g.m_close.median() * 100, close_win=(g.m_close > 0).mean() * 100)), include_groups=False).round(1).to_markdown(), '\n')


def tab(by, entry='take|500bp', x='step10 fb300', m=None):
    r = pl_ib(S, entry, x, 'long'); d = S.assign(p=r.ib.values, f=r.f.astype(bool).values)
    if m is not None: d = d[m(d)]
    def g(z):
        p = z.p[z.f]; s = p.sort_values(ascending=False)
        return pd.Series(dict(events=len(z), fills=int(z.f.sum()), usd=round(p.sum()), mean_pct=p.sum() / 5000 / max(len(p), 1) * 100,
                              PF=pf(p), PF_wo3=pf(s.iloc[3:]), win=(p > 0).mean() * 100))
    T = g(d).to_frame('all').T if by is None else d.groupby(by).apply(g, include_groups=False)
    return T.round(2).to_markdown()


ge10 = lambda d: d.prem >= 0.1
print('## real fills, take ≤ +5 % / exit step10 fb300 — by premium\n'); print(tab('prem_bin'), '\n')
print('## premium ≥ 10 %: entry × exit\n')
for k in ('take|500bp', 'take|200bp', 'take1 3s|200bp', 'step 3s|500bp'):
    for x in ('step10 fb300', 'bid'):
        print(f'- {k} / {x}:\n'); print(tab(None, k, x, ge10), '\n')
for by in ('year', 'acquisition_proposal', 'sess', 'kw', 'wire'):
    print(f'## premium ≥ 10 %, take ≤ +5 %, by {by}\n'); print(tab(by, m=ge10), '\n')
r = pl_ib(S, 'take|500bp', 'step10 fb300', 'long'); S['pnl'] = r.ib.values; S['filled'] = r.f.astype(bool).values
print('## per fill, premium ≥ 10 % (take ≤ +5 %)\n')
for z in S[S.prem >= 0.1].sort_values('day').itertuples():
    print(f'- {z.day} {z.sess} {z.ticker} {z.acquisition_proposal} offer {z.offer_px:.2f} ({z.prem * 100:+.0f}%) kw={z.kw} {z.wire}: '
          + (f'\\${z.pnl:+,.0f}' if z.filled else 'no fill'))
