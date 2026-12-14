#!/usr/bin/env python3
r"""§40m — the fade books RE-TIERED by the 60-day MEDIAN \$ volume (user 2026-12-15: "Is the liquid tier using a 60d median dollar
volume ceiling?" → §40l → "Yes"). med60 = the median of total daily \$ volume (pre + RTH + post, the tape studies' whole-market
stats) over the 60 days before D (rows 60 preceding → 1 preceding; fewer early in 2023-09). New tiers: THIN = med60 < \$20M,
LIQUID = med60 ≥ \$20M, over the union of the old thin book (adv20 mean < \$20M) and the old liquid book (≥ \$20M). Entries,
close covers (MOC) and the z + 4 stop (take cover) as §40f-h.
    cd research && python3 scripts/news/news_fade_retier.py > data/news/fade_retier.md
"""
import io, contextlib, sys, duckdb
sys.argv = ['x', 'report']
src = open('scripts/news/news_fade_close_stop.py').read().split("print('# §40f")[0]
with contextlib.redirect_stdout(io.StringIO()): exec(src)          # D (entries), base (close P&L), stopped_pl, pf
ok = base.moc.notna()
P = base.moc.copy(); nst = pd.Series(False, index=D.index)
for i in D.index[ok]:
    st = D.at[i, 'stop_sd4']
    if st == st:
        v = stopped_pl(i, D.loc[i], st, 'take|500bp')
        if v == v: P.at[i] = v; nst.at[i] = True
X = D[ok].assign(p=P[ok], stopped=nst[ok], p_nostop=base.moc[ok])
tl = "', '".join(X.ticker.unique())
q = ("select ticker, regexp_extract(filename, '(\\d{4}-\\d{2}-\\d{2})', 1) as day, dv_pre + dv_rth + dv_post as dv "
     "from read_parquet('%s/stats/*.parquet', filename = true) where ticker in ('" + tl + "')")
s = pd.concat([duckdb.sql(q % d).df().assign(src=i) for i, d in enumerate(('data/news/pilot', 'data/news/pr_study', 'data/news/pr_study_nw'))])
s = s.sort_values('src').drop_duplicates(['ticker', 'day'])
m = duckdb.sql("""select ticker, day, median(dv) over w as med60, count(*) over w as n60 from s
                  window w as (partition by ticker order by day rows between 60 preceding and 1 preceding)""").df()
X = X.merge(m, on=['ticker', 'day'], how='left')
X['tier'] = np.where(X.med60 < 20e6, 'thin', 'liquid')
print('# §40m — the fade books re-tiered by the 60-day median \\$ volume (close hold, MOC, z + 4 stop; IBKR fees, \\$5k, ~3.2 yrs)\n')
print(f'{len(X)} entries; med60 found {X.med60.notna().mean():.0%} (n60 median {X.n60.median():.0f}, < 20 days for {(X.n60 < 20).mean():.0%}). '
      f'Old book → new tier: {pd.crosstab(X.book, X.tier).to_dict()}\n')


def row(nm, m):
    x = X.p[m]; s = x.sort_values(ascending=False); e = {k: f'{pf(y):.2f}/{len(y)}' for k, y in x.groupby(X.era[m])}
    yr = {y: round(pf(z), 2) for y, z in x.groupby(X.day[m].str[:4])}
    return dict(set=nm, fills=len(x), stopped=int(X.stopped[m].sum()), usd_yr=round(x.sum() / 3.2), per_fill=f'{x.mean() / 50:+.2f} %',
                PF=round(pf(x), 2), PF_wo3=round(pf(s.iloc[3:]), 2), PF_nostop=round(pf(X.p_nostop[m]), 2), worst=round(x.min()),
                Benzinga=e.get('Benzinga'), NewsWare=e.get('NewsWare'), by_year=yr)


th, lq = X.tier == 'thin', X.tier == 'liquid'
z, g = X.z_since <= -1.15, X.gap_since
rows = [row('THIN (med60 < \\$20M): all', th), row('THIN: gap < 60 & z ≤ −1.15 (the spec)', th & (g < 60) & z),
        row('… of which from the old liquid book', th & (g < 60) & z & (X.book == 'liquid')),
        row('THIN: gap < 120 & z ≤ −1.15', th & (g < 120) & z), row('THIN: gap < 60 (no z)', th & (g < 60)), row('THIN: gap < 120 (no z)', th & (g < 120)),
        row('LIQUID (med60 ≥ \\$20M): all', lq), row('LIQUID: gap < 120', lq & (g < 120)), row('LIQUID: gap < 60', lq & (g < 60)),
        row('LIQUID: gap < 120 & z ≤ −1.15', lq & (g < 120) & z),
        row('LIQUID \\$20-100M: gap < 120', lq & (g < 120) & (X.med60 < 100e6)), row('LIQUID ≥ \\$100M: gap < 120', lq & (g < 120) & (X.med60 >= 100e6)),
        row('old thin spec (adv20 mean < \\$20M), for reference', (X.book == 'thin') & (g < 60) & z)]
print(pd.DataFrame(rows).to_markdown(index=False))
