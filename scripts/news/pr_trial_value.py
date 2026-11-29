#!/usr/bin/env python3
r"""News — a trial readout's OPPORTUNITY vs the company's MARKET CAP × the tape (user 2026-11-29, after MRNA 2026-08-19).

Facts: pr_llm_trial_batch.py (data/news/pr_llm/trials_haiku55/facts.parquet). Market cap: Massive ticker details the day
before (market_cap, else shares outstanding × p_0; pr_dilution.shares_out's cache). Ratios:
  stated_ratio     the market size the RELEASE states / market cap
  estimate_ratio   the model's peak-sales ESTIMATE / market cap (a judgement — reported apart)
Long outcomes (UNCLIPPED simple): +5 s → +5 min and → +30 min (the \$5k VWAPs), +5 min → the 16:00 close (pre / RTH
releases), and the whole day p_0 → close.
    cd research && python3 scripts/news/pr_trial_value.py > data/news/pr_study/trial_value.md 2> logs/news_pr_trial_value.log
"""
import json, os, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, 'scripts/news')
import duckdb, numpy as np, pandas as pd
import pr_tape_report as R
from pr_dilution import shares_out

TIERS = {'<$20M': 'data/news/pr_study/llm_tape_events.parquet', '$20-100M': 'data/news/pr_study/llm_tape_events_20_100.parquet',
         '>$100M': 'data/news/pr_study/llm_tape_events_100plus.parquet'}
SPLIT = '2026-05-25'


def closes(E):
    con = duckdb.connect(); out = []
    for d, g in E.groupby('tape_day'):
        f = f'data/intraday_1s_slim/{d}.parquet'
        if not os.path.exists(f): continue
        tk = "','".join(g.ticker.unique())
        x = con.execute(f"select ticker, arg_max(vwap, bucket) as c16 from read_parquet('{f}') where ticker in ('{tk}') "
                        f"and volume > 0 and bucket <= 57600 group by 1").df()
        out.append(g[['id', 'ticker']].merge(x, on='ticker', how='left')[['id', 'c16']])
    return pd.concat(out, ignore_index=True)


def main():
    F = pd.read_parquet('data/news/pr_llm/trials_haiku55/facts.parquet'); F = F[F.result == 'succeeded']
    E = pd.concat([pd.read_parquet(f).assign(tier=k) for k, f in TIERS.items()], ignore_index=True)
    E['id'] = E.id.astype(str)
    keep = [c for c in E.columns if c not in F.columns or c == 'id']
    E = E[keep].merge(F, on='id', how='inner')
    key = json.load(open(os.path.expanduser('~/.config/massive/credentials')))['massive_api_key']
    with ThreadPoolExecutor(8) as ex:
        so = list(ex.map(lambda r: shares_out(r[0], r[1], key), zip(E.ticker, E.day)))
    sh = pd.Series([x.get('sc') or x.get('w') for x in so], index=E.index, dtype=float)
    mc = pd.Series([x.get('mc') for x in so], index=E.index, dtype=float)
    E['mcap'] = mc.where(mc > 0, sh * E.p_0)
    E['stated_ratio'] = E.stated_market_size_usd / E.mcap
    E['stated_peak_ratio'] = E.stated_peak_sales_usd / E.mcap
    E['estimate_ratio'] = E.peak_sales_estimate_usd / E.mcap
    ok = (E.w_5 <= 60) & E.f_5.gt(0)
    E['R5'] = (E.f_300 / E.f_5 - 1).where(ok); E['R30'] = (E.f_1800 / E.f_5 - 1).where(ok & E.f_1800.gt(0))
    E = E.merge(closes(E[E.sess.isin(['pre', 'rth'])]), on='id', how='left')
    E['to_close'] = (E.c16 / E.f_300 - 1).where(E.f_300.gt(0)); E['day_move'] = E.c16 / E.p_0 - 1
    E.to_parquet('data/news/pr_study/trial_value_events.parquet', index=False)

    def summ(g):
        d = dict(n=len(g))
        for c in ('R5', 'R30', 'to_close', 'day_move'):
            r = g[c].dropna(); d[c] = r.mean() * 100 if len(r) else np.nan
            if c == 'to_close': d['close_median'] = r.median() * 100 if len(r) else np.nan; d['close_win'] = (r > 0).mean() * 100 if len(r) else np.nan
        r = g.to_close.dropna(); dd = g.loc[r.index, 'day']
        d['close_h1'] = r[dd < SPLIT].mean() * 100; d['close_h2'] = r[dd >= SPLIT].mean() * 100
        return pd.Series(d)

    print('# Trial readouts: the opportunity vs the market cap\n')
    print(f'{len(E)} readouts; market cap found {E.mcap.notna().mean():.0%}; a STATED market size {E.stated_market_size_usd.notna().mean():.0%}, '
          f'stated peak sales {E.stated_peak_sales_usd.notna().mean():.0%}, stated patients {E.stated_patient_population.notna().mean():.0%}; '
          f'the model\'s estimate {E.peak_sales_estimate_usd.notna().mean():.0%}.\n')
    print('Long returns, % (unclipped): R5 / R30 = +5 s → +5 / +30 min; to_close = +5 min → 16:00 (pre / RTH); day_move = p_0 → close.\n')
    met3 = E[(E.primary_endpoint_outcome == 'met') & (E.trial_phase == 'phase_3')]
    for nm, d in [('ALL readouts', E), ('Phase 3, primary endpoint MET', met3)]:
        print(f'## {nm}\n')
        B = [('the model\'s PEAK-SALES ESTIMATE / market cap', pd.cut(d.estimate_ratio, [0, 0.1, 0.3, 1, 3, 1e9])),
             ('STATED market size / market cap', pd.cut(d.stated_ratio, [0, 0.3, 1, 3, 10, 1e9])),
             ('tier', d.tier), ('endpoint type', d.endpoint_type), ('large pharma partner', d.large_pharma_partner_named),
             ('pivotal / registrational', d.pivotal_or_registrational), ('company has approved products', d.company_has_approved_products)]
        for bn, b in B:
            t = d.groupby(b, observed=True).apply(summ)
            print(f'### {bn}\n'); print(R.md(t.reset_index(), '{:.2f}'), '\n')
    print('## Phase 3 MET × estimate ratio × tier\n')
    t = met3.groupby([pd.cut(met3.estimate_ratio, [0, 0.3, 1, 1e9]), 'tier'], observed=True).apply(summ)
    print(R.md(t.reset_index(), '{:.2f}'), '\n')


if __name__ == '__main__':
    main()
