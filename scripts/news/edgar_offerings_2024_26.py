#!/usr/bin/env python3
r"""§28g: the filing offerings over 2024-01 → 2026-11 (edgar_offerings.py --tag _2024_26, the v3 labels with the supply
fields) — the deep-discount × run-up × tradability question of §28e, with 2½ years instead of 10½ months.

  · deals: a common ticker, tape at the signal, no split that day, no unit mismatch; IPOs OUT (the "discount" of an IPO is
    the first trade's pop over the offer price, not a discount: CGON 2024-01-25 \$19 vs \$37.94), kind no_offering OUT;
  · runup5 = p_0 / the lowest open or close of the 5 trading days before the signal day (daily stats: data/news/pilot from
    2024-01, data/news/pr_study from 2025-11-24, the study's own preferred) — every value known before the signal;
  · tradability = the label's (registered_freely_tradable / restricted_with_resale_registration / restricted_no_registration_rights);
  · the outcome = the SHORT's return from p_0 to the next regular close (s_close) and the close 5 trading days on (s_close5);
    no fills, no borrow: an upper bound on what a short could take.

    cd research && python3 scripts/news/edgar_offerings_2024_26.py > data/news/edgar_llm/offerings_runup_2024_26.md 2> logs/news_edgar_offerings_runup_2024_26.log
"""
import glob, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd, pr_tape_report as R

st = {os.path.basename(f)[:10]: f for f in glob.glob('data/news/pilot/stats/*.parquet')}
st.update({os.path.basename(f)[:10]: f for f in glob.glob('data/news/pr_study/stats/*.parquet')})
days = sorted(st); pos = {d: i for i, d in enumerate(days)}
cache = {}


def lowest(t, ds):
    v = []
    for d in ds:
        if d not in cache: cache[d] = pd.read_parquet(st[d], columns=['ticker', 'open_px', 'close_px']).set_index('ticker')
        x = cache[d]
        if t in x.index: v += [x.at[t, 'open_px'], x.at[t, 'close_px']]
    v = [float(a) for a in v if a == a and a > 0]
    return min(v) if v else np.nan


def slow(g):
    return pd.Series(dict(n=len(g), close_med=g.s_close.median() * 100, close_win=(g.s_close > 0).mean() * 100,
                          c5_mean_clip=g.s_close5.clip(-1, 1).mean() * 100, c5_med=g.s_close5.median() * 100,
                          c5_win=(g.s_close5 > 0).mean() * 100, c5_worst=g.s_close5.min() * 100))


def main():
    D = pd.read_parquet('data/news/edgar_llm/offering_deals_2024_26.parquet')
    n0 = len(D)
    ipo = D.summary.str.contains(r'\bIPO\b|initial public offering', case=False, na=False)
    D = D[D.p_0.notna() & ~D.split_today.fillna(False).astype(bool) & ~D.unit_mismatch & ~ipo & (D.kind != 'no_offering')].reset_index(drop=True)
    D['low5'] = [lowest(r.ticker, days[max(0, pos[r.day] - 5):pos[r.day]]) if r.day in pos else np.nan for r in D.itertuples()]
    D['runup5'] = D.p_0 / D.low5
    D['year'] = D.day.str[:4]
    D['reg'] = D.tradability.map({'registered_freely_tradable': 'registered', 'restricted_with_resale_registration': 'restricted+resale',
                                  'restricted_no_registration_rights': 'restricted'}).fillna('not stated')
    RU = [0, 1.25, 2, 1e9]; RL = ['< 1.25x', '1.25-2x', '≥ 2x']
    D['ru'] = pd.cut(D.runup5, RU, labels=RL)
    D['disc'] = pd.cut(D.allin_discount, [-1, -.5, -.3, -.1, 9], labels=['≤ −50%', '−50…−30%', '−30…−10%', '> −10%'])
    D.to_parquet('data/news/edgar_llm/offering_deals_runup_2024_26.parquet', index=False)

    print('# §28g — filing offerings 2024-01 → 2026-11: discount × run-up × tradability (the short to the close / +5 days, %)\n')
    print(f'{n0} deals; kept {len(D)} (tape at the signal, no split that day, no unit mismatch, no IPO {int(ipo.sum())}, '
          f'no no_offering); runup5 known for {D.runup5.notna().mean():.0%}, quantiles {D.runup5.quantile([.5, .9, .99]).round(2).to_dict()}\n')
    print('## every deal: all-in discount × run-up\n')
    print(R.md(D.groupby(['disc', 'ru'], observed=True).apply(slow, include_groups=False).reset_index(), '{:.1f}'), '\n')
    deep = D[D.allin_discount <= -0.3]
    print(f'## all-in discount ≤ −30% ({len(deep)}): run-up × tradability\n')
    print(R.md(deep.groupby(['ru', 'reg'], observed=True).apply(slow, include_groups=False).reset_index(), '{:.1f}'), '\n')
    cell = deep[(deep.runup5 >= 1.25) & (deep.reg == 'registered')]
    print(f'## THE CANDIDATE CELL — ≤ −30%, run-up ≥ 1.25x, registered ({len(cell)}): by year (the control)\n')
    print(R.md(cell.groupby('year').apply(slow, include_groups=False).reset_index(), '{:.1f}'), '\n')
    print('## …the same run-up without the deep discount (does the discount add anything?)\n')
    ctl = D[(D.allin_discount > -0.3) & (D.runup5 >= 1.25) & (D.reg == 'registered')]
    print(R.md(ctl.groupby('year').apply(slow, include_groups=False).reset_index(), '{:.1f}'), '\n')
    print('## …by session of the signal (the candidate cell)\n')
    print(R.md(cell.groupby('sess').apply(slow, include_groups=False).reset_index(), '{:.1f}'), '\n')
    # ⭐ THE CONTROL (runup_baseline.py): a run-up with NO offering drifts down too (1.25-2x: median +4 % in 5 days, ≥ 2x +9 %).
    # Each deal against its cell (run-up bin × price band of p_0) of every ticker-day 2024-26: under "the offering adds
    # nothing" a deal beats its cell's median half the time (binomial p).
    from scipy.stats import binomtest
    C = pd.read_parquet('data/news/edgar_llm/runup_baseline_cells.parquet')
    D['ru2'] = pd.cut(D.runup5, [0, 1.1, 1.25, 1.5, 2, 3, 1e9], labels=['< 1.1x', '1.1-1.25x', '1.25-1.5x', '1.5-2x', '2-3x', '≥ 3x']).astype(str)
    D['px'] = pd.cut(D.p_0, [0, 1, 5, 20, 1e9], labels=['< $1', '$1-5', '$5-20', '≥ $20']).astype(str)
    C['ru2'], C['px'] = C.ru2.astype(str), C.px.astype(str)
    M = D[D.s_close5.notna()].merge(C, on=['ru2', 'px'], how='left')
    M['beat'] = M.s_close5 > M.base_med
    M['ex'] = M.s_close5 - M.base_med

    def vs(g):
        k, n = int(g.beat.sum()), len(g)
        return pd.Series(dict(n=n, c5_med=g.s_close5.median() * 100, base_med=g.base_med.mean() * 100, ex_med=g.ex.median() * 100,
                              c5_win=(g.s_close5 > 0).mean() * 100, base_win=g.base_win.mean() * 100,
                              beat=k / n * 100 if n else np.nan, p=binomtest(k, n, 0.5).pvalue if n else np.nan))
    print('## ⭐ THE CONTROL — each deal vs ticker-days with the same run-up and price band and NO offering (runup_baseline.py)\n')
    print('`beat` = the share of deals whose 5-day short beats their cell\'s median (50 % = the offering adds nothing); p = binomial.\n')
    M['ru_hi'] = np.where(M.runup5 >= 1.25, 'run-up ≥ 1.25x', 'run-up < 1.25x')
    print(R.md(M.groupby(['ru_hi', 'disc'], observed=True).apply(vs, include_groups=False).reset_index(), '{:.3f}'), '\n')
    print(R.md(M.groupby(['ru_hi', 'reg'], observed=True).apply(vs, include_groups=False).reset_index(), '{:.3f}'), '\n')
    print('### run-up ≥ 1.25x, registered: by year\n')
    print(R.md(M[(M.runup5 >= 1.25) & (M.reg == 'registered')].groupby('year').apply(vs, include_groups=False).reset_index(), '{:.3f}'), '\n')
    print('### every deal: by year\n')
    print(R.md(M.groupby(['ru_hi', 'year']).apply(vs, include_groups=False).reset_index(), '{:.3f}'), '\n')
    M.to_parquet('data/news/edgar_llm/offering_deals_vs_baseline_2024_26.parquet', index=False)

    cols = ['sig_et', 'ticker', 'first_form', 'kind', 'wire', 'runup5', 'px', 'p_0', 'allin_discount', 's_close', 's_close5', 'summary']
    print('## every deal in the candidate cell\n')
    print(R.md(cell.sort_values('sig_et')[cols], '{:.3f}'))


if __name__ == '__main__':
    main()
