#!/usr/bin/env python3
r"""§40b — REAL FILLS for the news-drop SHORT at release + 540 s (news_drop_scan.py events; pr_fill_sim.py --side short on
data/news/drops/short_events.parquet, cache data/news/pr_fill_drop). Price ≥ \$1 at the signal; CAUSALLY borrowable (§30t:
the snapshot before the signal second, ≥ \$5k available; data/borrow_ibkr/signals_file_drop_borrow_signals.parquet); SSR state
from pr_ssr_state.py (data/news/drops/short_ssr.parquet). Entry rules: the step-5 s maker ratchet; SSR-aware = the step ratchet
without SSR, `join touch 60 s` (rests at the ask: legal under Rule 201) with it; exit the maker step30 with the 300 s fallback
from +30 min; IBKR fees, \$5k.
    cd research && python3 scripts/news/news_drop_report.py > data/news/pr_fill_drop/report.md
"""
import sys
sys.argv = sys.argv[:1]
import numpy as np, pandas as pd
exec(open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0])     # pl_ib(), ssr_ib(), pf(), ld()
X = pd.read_parquet('data/news/drops/events.parquet'); X['id'] = 'drop9:' + X.id.astype(str)
S = ld('data/news/pr_fill_drop/sim.parquet'); S['id'] = S.id.astype(str)
S = S.merge(X[['id', 'era', 'event', 'gap_since', 'z_since', 'bounce', 'drop_lo', 'p_0', 'wave', 'r5d', 'p_in', 'p_no', 'n_ratio_next', 'p_cl']]
            .rename(columns={'event': 'news_event'}), on='id')
S = S.merge(pd.read_parquet('data/news/drops/short_ssr.parquet')[['id', 'ssr']], on='id', how='left'); S['ssr'] = S.ssr.fillna(False).astype(bool)
B = pd.read_parquet('data/borrow_ibkr/signals_file_drop_borrow_signals.parquet')
B['day'] = pd.to_datetime(B.date).dt.strftime('%Y-%m-%d')
S = S.merge(B[['ticker', 'day', 'status', 'px', 'fee', 'avail_prev', 'avail_open', 'avail_close']].drop_duplicates(['ticker', 'day']),
            on=['ticker', 'day'], how='left', suffixes=('', '_b'))
_av = np.select([S.t0 < 8 * 3600 + 50 * 60, S.t0 <= 16 * 3600 + 39 * 60], [S.avail_prev, S.avail_open], S.avail_close)
S['borrow'] = (S.status == 'ok') & (_av * S.px >= 5000)
YRS = (pd.to_datetime(S.day).max() - pd.to_datetime(S.day).min()).days / 365.25
A = S[S.s >= 1].reset_index(drop=True)
print(f'# §40b — news-drop short at release + 540 s, real fills ({S.day.min()} → {S.day.max()}, {YRS:.1f} yrs; IBKR fees, \\$5k)\n')
print(f'{len(S)} drops; ≥ \\$1 at the signal {len(A)}; of those causally borrowable {A.borrow.mean():.0%} '
      f'(borrow status {A.status.value_counts().to_dict()}); SSR at the signal {A.ssr.mean():.0%}; '
      f'median fee among the borrowable {A[A.borrow].fee.median():.1f} %/yr.\n')
off = A.news_event.isin(['offering_priced', 'warrant_inducement_or_exercise'])
sets = [('all', np.ones(len(A), bool)), ('continuous (gap < 60)', (A.gap_since < 60).values), ('z ≤ −1.15', (A.z_since <= -1.15).values),
        ('offerings + warrant deals', off.values), ('everything else', (~off).values), ('everything else, continuous', ((~off) & (A.gap_since < 60)).values),
        ('premarket', (A.sess == 'pre').values), ('regular hours', (A.sess == 'rth').values)]
for nm, p in (('step 5 s ratchet everywhere', pl_ib(A, 'step 5s|500bp', 'step30 fb300', 'short')),
              ('SSR-aware (step; join touch 60 s under SSR)', ssr_ib(A, 'step 5s|500bp', 'join touch 60s|50bp', 'step30 fb300')),
              ('join touch 60 s everywhere', pl_ib(A, 'join touch 60s|50bp', 'step30 fb300', 'short'))):
    rows = []
    for sn, m in sets:
        f = p.f.astype(bool).values & A.borrow.values & m
        x = p.ib[f]; s = x.sort_values(ascending=False); e = {k: f'{pf(y):.2f}/{len(y)}' for k, y in x.groupby(A.era[f])}
        rows.append(dict(set=sn, fills=len(x), usd=round(x.sum()), usd_yr=round(x.sum() / YRS), per_fill=f'{x.mean() / 50:+.2f} %' if len(x) else '',
                         PF=round(pf(x), 2), PF_wo3=round(pf(s.iloc[3:]), 2), win=f'{(x > 0).mean():.0%}' if len(x) else '', worst=round(x.min()) if len(x) else 0,
                         Benzinga=e.get('Benzinga'), NewsWare=e.get('NewsWare')))
    print(f'## {nm}\n'); print(pd.DataFrame(rows).to_markdown(index=False), '\n')
