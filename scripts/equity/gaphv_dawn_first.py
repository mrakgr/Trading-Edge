#!/usr/bin/env python3
r"""GH-62f — the move and the slope measured from the FIRST DawnFader entry, not 07:00 (2027-01-02, user: "What if we measure the move since the
first DawnFader entry instead of 7 ET for the move and slope features?"). GH-62d/e's liquid DawnFader days (premarket $ ≥ $10M, open ≥ $1). Per day:
the first leg's entry (dawnfader_mae: t_in its time, e180 its price);
  rf      = p0925 / e_first − 1  (the move since the first entry: < 0 = the stock fell after it, the first short is winning)
  slope_f = the OLS slope of ln vwap on time (per hour) over the present 1 s bars from t_in to 09:25 (research/data/intraday_1s_slim, raw)
and their absolute values, against GH-62e's 07:00 versions (r7, slope7) and the losing legs by 09:25. o2x = the first 09:30 1 s VWAP → 15:30.
    cd research && python3 scripts/equity/gaphv_dawn_first.py build > logs/gaphv_dawn_first_build.log 2>&1
    cd research && python3 scripts/equity/gaphv_dawn_first.py > data/equity/gaphv/dawn_first.md 2> logs/gaphv_dawn_first.log"""
import sys, io, os, time, contextlib, duckdb, pandas as pd, numpy as np
OUTP = 'data/equity/gaphv/dawn_first.parquet'
if len(sys.argv) > 1 and sys.argv[1] == 'build':
    L = pd.read_parquet('data/news/ah_spikers/dawnfader_mae.parquet', columns=['ticker', 'day1', 't_in', 'e180'])
    F = L.sort_values('t_in').groupby(['ticker', 'day1'], as_index=False).first().rename(columns={'t_in': 't_first', 'e180': 'e_first'})
    F['day1'] = F.day1.astype(str)
    out = []; t0 = time.time()
    con = duckdb.connect(); con.execute("SET memory_limit='3GB'"); con.execute("SET threads=4")
    for i, (d, g) in enumerate(F.groupby('day1'), 1):
        f = f'data/intraday_1s_slim/{d}.parquet'
        if not os.path.exists(f): continue
        con.register('g', g[['ticker', 't_first']])
        r = con.execute(f"""
          WITH b AS (SELECT s.ticker, (s.bucket - g.t_first) / 3600.0 AS h, ln(s.vwap) AS lp FROM read_parquet('{f}') s JOIN g USING (ticker)
                     WHERE s.bucket >= g.t_first AND s.bucket <= 33900 AND s.volume > 0)
          SELECT ticker, regr_slope(lp, h) AS slope_f, count(*) AS nb_f FROM b GROUP BY ticker""").df()
        con.unregister('g')
        out.append(r.assign(day1=d))
        if i % 200 == 0: print(i, d, f'{time.time() - t0:.0f}s', flush=True)
    R = F.merge(pd.concat(out), on=['ticker', 'day1'], how='left')
    R.to_parquet(OUTP, index=False); print('done', len(R), R.slope_f.notna().sum(), f'{time.time() - t0:.0f}s')
    sys.exit()
with contextlib.redirect_stdout(io.StringIO()):
    exec(open('scripts/equity/gaphv_dawn_feats.py').read().split("print('# GH-62e")[0])
D = D.merge(pd.read_parquet(OUTP), on=['ticker', 'day1'], how='left')
D['rf'] = D.p0925 / D.e_first - 1; D['abs_rf'] = D.rf.abs(); D['abs_slope_f'] = D.slope_f.abs()
n3 = int((D.lose >= 3).sum())
lb = pd.cut(D.lose, [-1, 0, 2, 99], labels=['0 losing', '1–2', '≥ 3'])
def sel_row(lab, m):
    print(f'| {lab} | {cell(D[m & (D.era == "2020–23")].o2x)} | {cell(D[m & (D.era == "2024–26")].o2x)} | {cell(D[m].o2x)} | {cell(D[~m].o2x)} |')
FF = ['rf', 'abs_rf', 'slope_f', 'abs_slope_f', 'r7', 'abs_r7', 'slope7', 'abs_slope7']
print('# GH-62f The move and the slope since the FIRST DawnFader entry, against the 07:00 versions\n')
print(f'{len(D):,} liquid DawnFader days; the first entry a median {((D.t_first - 14400) / 60).median():.0f} min after 04:00 '
      f'(p10 {((D.t_first - 14400) / 60).quantile(.1):.0f}, p90 {((D.t_first - 14400) / 60).quantile(.9):.0f}); slope_f on a median {D.nb_f.median():.0f} bars. '
      f'Cells: PF − 1 · mean %, open → 15:30 (o2x).\n')
print(f'ρ (Spearman): rf ~ r7 {D.rf.corr(D.r7, method="spearman"):+.2f}, abs_rf ~ abs_r7 {D.abs_rf.corr(D.abs_r7, method="spearman"):+.2f}, '
      f'slope_f ~ slope7 {D.slope_f.corr(D.slope7, method="spearman"):+.2f}; with the losing legs: ' +
      ', '.join(f'{f} {D.lose.corr(D[f], method="spearman"):+.2f}' for f in ('rf', 'abs_rf', 'slope_f', 'abs_slope_f')) + '\n')
print('## 1 By quintile — o2x\n\n| feature | Q1 | Q2 | Q3 | Q4 | Q5 | ρ with o2x | its Q1 / Q5 cut |\n|---|---|---|---|---|---|---|---|')
for f in FF:
    x = D[[f, 'o2x']].dropna(); q = pd.qcut(x[f].rank(method='first'), 5, labels=False)
    e = [x[f][q == k] for k in (0, 4)]
    print(f'| {f} | {" | ".join(cell(g.o2x) for _, g in x.groupby(q))} | {x[f].corr(x.o2x, method="spearman"):+.2f} | ≤ {e[0].max():+.3f} / ≥ {e[1].min():+.3f} |')
print('\n## 2 The open short with the volatility stop (r_vs)\n\n| feature | Q1 | Q2 | Q3 | Q4 | Q5 |\n|---|---|---|---|---|---|')
for f in FF:
    x = D[[f, 'r_vs']].dropna(); q = pd.qcut(x[f].rank(method='first'), 5, labels=False)
    print(f'| {f} | {" | ".join(cell(g.r_vs) for _, g in x.groupby(q))} |')
print(f'\n## 3 The same number of days as "≥ 3 losing legs" ({n3}), each feature\'s better tail — o2x\n\n| selection | 2020–23 | 2024–26 | all | the rest |\n|---|---|---|---|---|')
sel_row('≥ 3 losing legs', D.lose >= 3)
for f in FF:
    x = D[f]; lo = x.rank(method='first') <= n3; hi = x.rank(method='first', ascending=False) <= n3
    m = lo if pf(D[lo].o2x) >= pf(D[hi].o2x) else hi
    sel_row(f'{f} {"lowest" if m is lo else "highest"} {n3}', m & x.notna())
print('\n## 4 |rf| × the losing legs — o2x (days)\n\n| | 0 losing | 1–2 | ≥ 3 |\n|---|---|---|---|')
qa = pd.qcut(D.abs_rf.rank(method='first'), 3, labels=['|rf| low third', 'mid third', 'high third'])
for a, g in D.groupby(qa, observed=True):
    print(f'| {a} ({100 * g.abs_rf.min():.0f}–{100 * g.abs_rf.max():.0f} %) | ' + ' | '.join(f'{cell(h.o2x)} ({len(h)})' for _, h in g.groupby(lb.loc[g.index], observed=True)) + ' |')
print('\n## 5 The signed move since the first entry, in bands — o2x (days)\n\n| rf | days | o2x | r_vs | mean losing legs |\n|---|---|---|---|---|')
for b, g in D.groupby(pd.cut(D.rf, [-1, -.5, -.3, -.15, -.05, .05, .15, .3, .6, 1e9]), observed=True):
    print(f'| {b} | {len(g)} | {cell(g.o2x)} | {cell(g.r_vs)} | {g.lose.mean():.2f} |')
