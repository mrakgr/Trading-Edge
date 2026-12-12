#!/usr/bin/env python3
"""News — press releases × the tape: the report out of `pr_tape_study.py` (2026-11-28). Markdown to stdout.

Universe: one event per (ticker, release second); releases naming ONE US ticker; no split that day; law-firm "investor
alert" ads flagged and dropped (`AD`). Liquidity = mean daily dollar volume of the 20 PRIOR trading days (never day D's).
Sessions: pre (04:00–09:30; `overnight` = released while the tape was dark, t0 = the 04:00 open), rth, post (16:00–20:00).

Fills: entries at f_L = the VWAP of the first \\$5k traded from t0 + L (the user's fill rule), allowed only if that \\$5k
traded within MAXWAIT s; exits f_X the same way at t0 + X. Returns are log, per trade.

  1. Reaction size vs the placebo (same ticker, same clock time, 5 trading days earlier, no release that day).
  2. THE LATENCY CURVE — side = the sign of the 30-min move (p_1800 vs p_0): a deliberate LOOKAHEAD, an upper bound on
     what perfect direction is worth after entering L s late. The placebo's oracle is the floor any random walk gives;
     the news edge is the gap. If the gap is gone by L = 2–10 s, the edge is too fast.
  3. FOLLOW the first reaction (causal): side = sign of ln p_L/p_0 when |·| ≥ θ.
  4. Feasibility: how often \\$5k trades within 10 / 60 / 300 s of the release.
  5. Coverage from the mover side: big pre/post moves with a press release / an EDGAR filing at the onset.

    cd research && python3 scripts/news/pr_tape_report.py > data/news/pr_study/report.md 2> logs/news_pr_tape_report.log
"""
import argparse, glob
import duckdb, numpy as np, pandas as pd

RTH0, RTH1 = 34200, 57600
LIQ = [0, 1e6, 5e6, 20e6, 100e6, np.inf]
LIQ_LBL = ['<1M', '1-5M', '5-20M', '20-100M', '>100M']
ENTRIES = [0, 1, 2, 5, 10, 30, 60, 120, 300]
AD = (r'(?i)class action|shareholder alert|investor alert|investors? (who|that) (lost|purchased|bought)|'
      r'securities (fraud|litigation)|lawsuit|law firm|investigat(ion|ing) (on behalf|of|into)|rosen law|pomerantz|'
      r'bragar|levi & korsinsky|faruqi|kessler topaz|bronstein|glancy|schall law|gross law|howard g\. smith|'
      r'portnoy|robbins (geller|llp)|kahn swick|halper sadeh|ademi|monteverde|johnson fistel|block & leviton|'
      r'deadline|lead plaintiff')


def md(df, fmt='{:.4f}'):
    cols = list(df.columns)
    out = ['| ' + ' | '.join(map(str, cols)) + ' |', '|' + '---|' * len(cols)]
    for r in df.itertuples(index=False):
        out.append('| ' + ' | '.join('' if isinstance(v, float) and np.isnan(v) else fmt.format(v) if isinstance(v, float)
                                     else str(v) for v in r) + ' |')
    return '\n'.join(out)


def stats(r):
    r = r.dropna()
    if len(r) == 0: return dict(n=0)
    pos, neg = r[r > 0].sum(), -r[r < 0].sum()
    return dict(n=len(r), mean=r.mean(), median=r.median(), win=(r > 0).mean(), pf=pos / neg if neg > 0 else np.inf,
                net1=(r - 0.01).mean())


def liquidity():
    q = """select ticker, regexp_extract(filename, '(\\d{4}-\\d{2}-\\d{2})', 1) as day, dv_pre + dv_rth + dv_post as dv
           from read_parquet('%s/stats/*.parquet', filename = true)"""
    s = pd.concat([duckdb.sql(q % 'data/news/pilot').df().assign(src=1), duckdb.sql(q % 'data/news/pr_study').df().assign(src=0)]
                  # §36: the NewsWare tape study's whole-market stats (2023-09 → 2025-11), last priority — adds only days
                  # the other two lack (2023-09 → 2023-12), so the Benzinga year's adv20 is unchanged
                  + ([duckdb.sql(q % 'data/news/pr_study_nw').df().assign(src=2)] if glob.glob('data/news/pr_study_nw/stats/*.parquet') else []))
    s = s.sort_values('src').drop_duplicates(['ticker', 'day']).drop(columns='src')
    return duckdb.sql("""select ticker, day, avg(dv) over (partition by ticker order by day
                         rows between 20 preceding and 1 preceding) as adv20_prior from s""").df()


def load(d, liq, drop_keys=None):
    ev = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f'{d}/events/*.parquet'))], ignore_index=True)
    ev['split_today'] = ev.split_today.astype('boolean').fillna(False).astype(bool)
    ev = ev[(ev.n_bars > 0) & ev.p_0.notna() & ~ev.split_today & (ev.n_tickers == 1)]
    ev = ev.sort_values('id').drop_duplicates(['ticker', 'day', 't0'])
    if drop_keys is not None:
        ev = ev[~pd.MultiIndex.from_arrays([ev.ticker, ev.tape_day]).isin(drop_keys)]
    ev = ev.merge(liq, on=['ticker', 'day'], how='left')
    ev['liq'] = pd.cut(ev.adv20_prior, LIQ, labels=LIQ_LBL, right=False)
    ev['sess'] = np.select([ev.overnight, ev.t0 < RTH0, ev.t0 < RTH1], ['overnight', 'pre', 'rth'], 'post')
    ev['ad'] = ev.title.str.contains(AD, regex=True, na=False)
    ev['post'] = np.log(ev.p_1800 / ev.p_0)
    ev['pre'] = np.log(ev.p_0 / ev.p_m1800)
    return ev


def react_table(ev, plc, key):
    rows = []
    for k, g in ev.groupby(key, observed=True):
        pg = plc[plc[key] == k]
        if len(g) < 50: continue
        rows.append(dict(group=k, n=len(g), post_med=g.post.abs().median(), post5=(g.post.abs() >= .05).mean(),
                         post10=(g.post.abs() >= .10).mean(), pre10=(g.pre.abs() >= .10).mean(),
                         n_plc=len(pg), plc_med=pg.post.abs().median(), plc10=(pg.post.abs() >= .10).mean()))
    return pd.DataFrame(rows)


def oracle(ev, X, maxwait):
    side = np.sign(ev.p_1800 - ev.p_0)
    rows = {}
    for L in ENTRIES:
        ok = (ev[f'w_{L}'] <= maxwait) & ev[f'f_{X}'].notna() & (side != 0)
        rows[L] = side[ok] * np.log(ev.loc[ok, f'f_{X}'] / ev.loc[ok, f'f_{L}'])
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--maxwait', type=float, default=60, help='an entry counts only if \\$5k traded within this many s')
    a = ap.parse_args()
    liq = liquidity()
    ev = load('data/news/pr_study', liq)
    keys = pd.MultiIndex.from_frame(ev[['ticker', 'day']].drop_duplicates())
    plc = load('data/news/pr_study_placebo5', liq, drop_keys=keys)
    print('# Press releases × the 1s tape — capturable or too fast?\n')
    print(f'{len(ev)} events ({ev.day.min()} → {ev.day.max()}; one ticker named, one per ticker × second, no split days); '
          f'{int(ev.ad.sum())} law-firm ads flagged. Placebo {len(plc)}. Fill = VWAP of the first \\$5k after the signal; '
          f'an entry needs that \\$5k within {a.maxwait:g} s.\n')

    print('## 1. Reaction size (|ln p(+30m)/p(0)|) vs the placebo — non-ad releases\n')
    e1, p1 = ev[~ev.ad].copy(), plc[~plc.ad].copy()
    for d in (e1, p1): d['liq_sess'] = d.liq.astype(str) + ' / ' + d.sess
    print(md(react_table(e1, p1, 'liq_sess')), '\n')

    small = lambda d: d[(d.adv20_prior < 20e6) & d.sess.isin(['pre', 'post']) & ~d.ad]
    es, ps = small(ev), small(plc)
    print(f'## 2. The latency curve — small names (prior ADV < \\$20M), pre + post (not overnight), non-ad: '
          f'{len(es)} events, placebo {len(ps)}\n')
    print('Side = the sign of the 30-min move: a LOOKAHEAD by design (the most perfect direction can earn after entering '
          'L s late). `news − placebo` is the part the release adds.\n')
    for X in (300, 1800, 3600):
        oe, op = oracle(es, X, a.maxwait), oracle(ps, X, a.maxwait)
        rows = [dict(entry_L=L, n=len(oe[L]), mean=oe[L].mean(), median=oe[L].median(), n_plc=len(op[L]),
                     mean_plc=op[L].mean(), news_minus_plc=oe[L].mean() - op[L].mean()) for L in ENTRIES]
        print(f'### exit +{X // 60} min\n'); print(md(pd.DataFrame(rows)), '\n')

    big = es[es.post.abs() >= 0.10]
    print(f'### The big reactions (|30-min move| ≥ 10%, n = {len(big)}): the share of the move still ahead at entry\n')
    side = np.sign(big.post)
    rows = []
    for L in ENTRIES:
        ok = big[f'w_{L}'] <= a.maxwait
        left = side[ok] * np.log(big.loc[ok, 'f_1800'] / big.loc[ok, f'f_{L}']) / big.post[ok].abs()
        rows.append(dict(entry_L=L, n_fillable=int(ok.sum()), share_fillable=ok.mean(), left_median=left.median(),
                         left_p25=left.quantile(.25), left_p75=left.quantile(.75)))
    print(md(pd.DataFrame(rows)), '\n')

    print('## 3. Follow the first reaction (causal) — same universe; side = sign of ln p_L/p_0 when |·| ≥ θ\n')
    rows = []
    for L in (2, 5, 10, 30, 60):
        for th in (0.02, 0.05, 0.10):
            for X in (300, 1800, 3600):
                for nm, d in (('news', es), ('placebo', ps)):
                    sig = np.log(d[f'p_{L}'] / d.p_0)
                    m = (sig.abs() >= th) & (d[f'w_{L}'] <= a.maxwait)
                    r = np.sign(sig[m]) * np.log(d.loc[m, f'f_{X}'] / d.loc[m, f'f_{L}'])
                    rows.append(dict(set=nm, L=L, theta=th, exit=X, **stats(r)))
    t3 = pd.DataFrame(rows)
    piv = t3[t3.set == 'news'].merge(t3[t3.set == 'placebo'][['L', 'theta', 'exit', 'n', 'mean', 'pf']],
                                     on=['L', 'theta', 'exit'], suffixes=('', '_plc')).drop(columns='set')
    print(md(piv), '\n')

    print('## 4. Feasibility — share of releases where \\$5k traded within W s of the release (L = 0), by liquidity '
          '× session (non-ad)\n')
    rows = []
    for (lq, s), g in e1.groupby(['liq', 'sess'], observed=True):
        if len(g) < 50: continue
        rows.append(dict(liq=lq, sess=s, n=len(g), **{f'within_{W}s': (g.w_0 <= W).mean() for W in (10, 60, 300)},
                         median_wait=g.w_0.median()))
    print(md(pd.DataFrame(rows)), '\n')

    print('## 5. Coverage from the mover side (days ' + ev.day.min() + ' → 2026-11-16, the pilot\'s mover files)\n')
    uni = pd.read_parquet('data/news/edgar/universe.parquet')
    mv = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob('data/news/pilot/movers/*.parquet'))
                    if f.split('/')[-1][:10] >= ev.day.min()], ignore_index=True)
    mv = mv[mv.ticker.isin(set(uni.ticker)) & ~mv.split_today.fillna(False).astype(bool)]
    mv = mv.merge(liq, on=['ticker', 'day'], how='left')
    allpr = pd.concat([pd.read_parquet(f, columns=['ticker', 'day', 't0']) for f in glob.glob('data/news/pr_study/events/*.parquet')])
    eg = pd.concat([pd.read_parquet(f, columns=['ticker', 'day', 't0']) for f in glob.glob('data/news/pilot/events/*.parquet')
                    if f.split('/')[-1][:10] >= ev.day.min()])
    by_pr = {k: g.t0.to_numpy() for k, g in allpr.groupby(['ticker', 'day'])}
    by_eg = {k: g.t0.to_numpy() for k, g in eg.groupby(['ticker', 'day'])}
    rows = []
    for X, cu, cd in ((0.10, 't_up10', 't_dn10'), (0.20, 't_up20', 't_dn20')):
        m = mv[(mv.dv >= 1e6) & (mv.adv20_prior < 20e6)].copy()
        m['onset'] = np.fmin(m[cu].astype(float), m[cd].astype(float))
        m = m[m.onset.notna() & ~((m.sess == 'pre') & (m.onset == 14400))]     # onset at 04:00 = news in the dark
        for s in ('pre', 'post'):
            ms = m[m.sess == s]
            lo_s = 0 if s == 'pre' else RTH0
            cat = []
            for r in ms.itertuples(index=False):
                tp, te = by_pr.get((r.ticker, r.day), np.array([])), by_eg.get((r.ticker, r.day), np.array([]))
                at = lambda t: ((t >= r.onset - 900) & (t <= r.onset + 300)).any()
                early = lambda t: ((t >= lo_s) & (t < r.onset - 900)).any()
                cat.append('PR at onset' if at(tp) else 'filing at onset' if at(te) else
                           'PR earlier' if early(tp) else 'filing earlier' if early(te) else 'none')
            c = pd.Series(cat, dtype=object)
            rows.append(dict(move=f'±{X:.0%}', sess=s, n=len(ms), **{k: (c == k).mean() for k in
                        ('PR at onset', 'filing at onset', 'PR earlier', 'filing earlier', 'none')}))
    print('Movers: session dollar volume ≥ \\$1M, prior ADV < \\$20M, onset not at the 04:00 open. Onset window = '
          '15 min before to 5 min after the first minute across X.\n')
    print(md(pd.DataFrame(rows)), '\n')


if __name__ == '__main__':
    main()
