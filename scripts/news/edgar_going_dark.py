#!/usr/bin/env python3
r"""§32 — GOING DARK: a listed company files to DEREGISTER (Form 15-12G / 15-12B / 15-15D) or to DELIST ITSELF (Form 25 filed by
the issuer) while its stock still trades (user 2026-12-11, the remaining-setups list: "companies going dark … usually
collapse when a small cap stops reporting"). Metadata only (data/news/edgar/filings), 2024-01 → 2026-11. Most of these
forms follow a completed merger (the stock is gone), so an EVENT needs prints on the filing day or the next and at the
5th trading day after. The first such filing per issuer; SHORT side, signal = acceptance + 30 s; tape / drift as
edgar_events.py (fast = \$5k VWAP +5 s → +30 min; close / c5 from p_0); the §28g no-event run-up cells as the control.
    cd research && python3 scripts/news/edgar_going_dark.py > data/news/edgar_dark/events.md 2> logs/news_edgar_going_dark.log
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import duckdb, numpy as np, pandas as pd
import edgar_events as EV
import pr_tape_report as R

EV.OUT = 'data/news/edgar_dark/events_2024_26'


def main():
    os.makedirs('data/news/edgar_dark', exist_ok=True)
    F = duckdb.sql("""select cik, accession, form, acceptance_utc from read_parquet('data/news/edgar/filings/*.parquet')
                      where form in ('15-12G', '15-12B', '15-15D', '25')""").df()
    tk = EV.common_ticker(pd.read_parquet('data/news/edgar/universe.parquet'))
    F['ticker'] = F.cik.map(tk); F = F[F.ticker.notna()].sort_values('acceptance_utc').drop_duplicates('cik')
    F['kind'] = np.where(F.form == '25', 'self-delist (25)', 'deregister (15)')
    F['id'] = 'dark:' + F.accession; F['first_utc'] = F.acceptance_utc
    print(f'first filing per listed issuer: {len(F)} ({F.form.value_counts().to_dict()})', file=sys.stderr, flush=True)
    X = EV.tape(F[['id', 'ticker', 'first_utc']])
    D = F.merge(X, on='id', how='left')
    D = D[D.p_0.notna() & ~D.split_today.fillna(False).astype(bool)].reset_index(drop=True)
    D = D.merge(R.liquidity(), on=['ticker', 'day'], how='left')
    D = EV.drift(D, EV.stats_index())
    D = D[D.m_close5.notna()].reset_index(drop=True)                        # still trading 5 days later (not a closed merger)
    D['fast'] = -(D.f_1800 / D.f_5 - 1).where((D.w_5 <= 60) & D.f_5.gt(0) & D.f_1800.gt(0))
    D['s_close'], D['s_close5'], D['s_open'] = -D.m_close, -D.m_close5, -D.m_open
    D['sess'] = np.select([D.overnight.fillna(False).astype(bool), D.t0 < 34200, D.t0 < EV.RTH1], ['overnight', 'pre', 'rth'], 'post')
    C = pd.read_parquet('data/news/edgar_llm/runup_baseline_cells.parquet'); C['ru2'] = C.ru2.astype(str); C['px'] = C.px.astype(str)
    D['ru2'] = pd.cut(D.runup5, [0, 1.1, 1.25, 1.5, 2, 3, 1e9], labels=['< 1.1x', '1.1-1.25x', '1.25-1.5x', '1.5-2x', '2-3x', '≥ 3x']).astype(str)
    D['px'] = pd.cut(D.p_0, [0, 1, 5, 20, 1e9], labels=['< $1', '$1-5', '$5-20', '≥ $20']).astype(str)
    D = D.merge(C[['ru2', 'px', 'base_med']], on=['ru2', 'px'], how='left')
    D['beat'] = np.where(D.base_med.notna(), (D.s_close5 > D.base_med).astype(float), np.nan)
    D['year'] = D.day.str[:4]
    D.to_parquet(f'{EV.OUT}.parquet', index=False)

    def summ(g):
        f = g.fast.dropna(); s = f.sort_values(ascending=False)
        return pd.Series(dict(events=len(g), tradeable=len(f), fast_mean=f.mean() * 100, fast_med=f.median() * 100, fast_pf=EV.pf(f),
                              open_med=g.s_open.median() * 100, close_med=g.s_close.median() * 100, close_win=(g.s_close > 0).mean() * 100,
                              c5_med=g.s_close5.median() * 100, c5_mean=g.s_close5.mean() * 100, c5_win=(g.s_close5 > 0).mean() * 100,
                              beat=g.beat.mean() * 100, px_med=g.p_0.median(), adv_med=g.adv20_prior.median() / 1e6))
    print('# §32 — going dark (Form 15 deregistration / Form 25 self-delisting), SHORT, still trading 5 days later\n')
    print(f'{len(D)} events (+ = the short made money).\n')
    for by in (None, 'kind', 'year', 'sess', 'px'):
        T = summ(D).to_frame('all').T if by is None else D.groupby(by).apply(summ, include_groups=False)
        print(f'## {by or "all"}\n'); print(T.round(2).to_markdown(), '\n')
    print('## events\n')
    for r in D.sort_values('day').itertuples():
        print(f'- {r.day} {r.sess} {r.ticker} {r.form} p0 {r.p_0:.2f} adv \\${(r.adv20_prior or 0) / 1e6:.2f}M: open {r.s_open * 100:+.0f}% '
              f'close {r.s_close * 100:+.0f}% c5 {r.s_close5 * 100:+.0f}% (short)')


if __name__ == '__main__':
    main()
