#!/usr/bin/env python3
r"""§40e — the spike FADE held to the CLOSE, real fills, thin and liquid (user 2026-12-15: "These results are amazing. Be sure to
test the thin spike fade short to 15:59 while you're doing this").
  thin    the §30o-u book (news_fade_features.py: both eras, causal borrow, ≥ \$1, step-5 s maker entry at release + 540 s);
          the spec = continuous (gap_since < 60) & VW z_since ≤ −1.15 (fade_features2.parquet)
  liquid  news_drop_scan.py scan spike liquid → data/news/liquid_spikes (≥ \$20M ADV, both eras, no wave by minute 8);
          pr_fill_sim --side short (cache data/news/pr_fill_liqfade); borrow causal (signals_file_liqfade_borrow_signals);
          SSR-aware entry (step 5 s; join touch 60 s under SSR, data/news/liquid_spikes/short_ssr.parquet)
  exits   (a) the §30 exit: maker step30 fb300 from release + 540 + 1800 s
          (b) CLOSE, maker: the 1 s step ratchet (≤ +5 %) from 15:55:00 for 240 s, the unfilled part at the closing print
          (c) CLOSE, marketable from 15:55:00 (take ≤ +5 %)
          (d) MOC: the closing print (the 1 s VWAP of 16:00:00, else the last before it)
          close covers: pr_fill_sim --side long on data/news/thin_spikes/close_cover_events.parquet (cache pr_fill_closecover),
          the cover-sim fill ratio applied to our shares; IBKR fees both legs + the SEC fee; \$5k
    cd research && python3 scripts/news/news_fade_close_report.py > data/news/fade_close_report.md
"""
import io, contextlib, sys
sys.argv = ['x', 'report']
import duckdb, numpy as np, pandas as pd
exec(open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0])      # pl_ib(), ssr_ib(), side_fee(), pf(), ld()
fsrc = open('scripts/news/news_fade_features.py').read(); fsrc = fsrc[fsrc.index("F = pd.read_parquet(OUT)"):fsrc.index("def tab(")]
OUT = 'data/news/fade_features.parquet'
with contextlib.redirect_stdout(io.StringIO()): exec(fsrc)                         # S: the thin fade fills universe
T = S.merge(pd.read_parquet('data/news/fade_features2.parquet')[['id', 'z_since']].rename(columns={'id': 'base'}), on='base', how='left')
T['tier'] = 'thin'; T['ssr'] = False

L = ld('data/news/pr_fill_liqfade/sim.parquet'); L['id'] = L.id.astype(str)
LX = pd.read_parquet('data/news/liquid_spikes/events.parquet'); LX['id'] = 'lsp9:' + LX.id.astype(str)
L = L.merge(LX[['id', 'era', 'gap_since', 'z_since', 'adv20_prior']], on='id')
L = L.merge(pd.read_parquet('data/news/liquid_spikes/short_ssr.parquet')[['id', 'ssr']], on='id', how='left'); L['ssr'] = L.ssr.fillna(False).astype(bool)
B = pd.read_parquet('data/borrow_ibkr/signals_file_liqfade_borrow_signals.parquet'); B['day'] = pd.to_datetime(B.date).dt.strftime('%Y-%m-%d')
L = L.merge(B[['ticker', 'day', 'status', 'px', 'avail_prev', 'avail_open', 'avail_close']].drop_duplicates(['ticker', 'day']), on=['ticker', 'day'], how='left')
_av = np.select([L.t0 < 8 * 3600 + 50 * 60, L.t0 <= 16 * 3600 + 39 * 60], [L.avail_prev, L.avail_open], L.avail_close)
L['borrow'] = (L.status == 'ok') & (_av * L.px >= 5000)
L = L[(L.s >= 1) & L.borrow].reset_index(drop=True); L['tier'] = np.where(L.adv20_prior < 100e6, '\\$20-100M', '\\$100M+')

C = ld('data/news/pr_fill_closecover/sim.parquet').drop_duplicates(['ticker', 'day']).set_index(['ticker', 'day'])
con = duckdb.connect(); con.execute("set memory_limit='3GB'")
moc = {}
for d, g in pd.concat([T[['ticker', 'day']], L[['ticker', 'day']]]).drop_duplicates().groupby('day'):
    tk = g[['ticker']]; con.register('tk', tk)
    r = con.execute(f"""select ticker, arg_max(vwap, bucket) from read_parquet('data/intraday_1s_slim/{d}.parquet') join tk using (ticker)
                        where bucket <= 57600 and volume > 0 group by 1""").fetchall()
    con.unregister('tk'); moc.update({(t, d): p for t, p in r})


def close_pl(D, k):
    """(b) maker ratchet, (c) take, (d) MOC — P&L of the short from the entry fill under rule k to the close."""
    out = {'maker': [], 'take': [], 'moc': []}
    for i, r in enumerate(D.itertuples()):
        q, px, tk, tf = D['q_' + k].iloc[i], D['px_' + k].iloc[i], D['tk_' + k].iloc[i], D['t_' + k].iloc[i]
        key = (r.ticker, r.day); pm = moc.get(key, np.nan)
        if not (q > 0) or not (tf == tf) or r.t0 + tf >= 57300 or pm != pm or key not in C.index:     # t_ = seconds after the signal
            for v in out.values(): v.append(np.nan)
            continue
        c = C.loc[key]; V0 = px * q
        fee0 = side_fee(pd.Series([q]), pd.Series([V0]), pd.Series([tk]), pd.Series([q - tk]), pd.Series([px])).iloc[0] + 0.0000206 * V0
        def leg(cq, cp, ctk):
            fr = min(1.0, cq / (5000.0 / c['s'])) if cq == cq and cq > 0 else 0.0
            qa = q * fr; qb = q - qa
            V1 = (cp * qa if qa > 0 else 0.0) + pm * qb
            taken = (ctk / cq * qa if qa > 0 else 0.0) + qb            # the MOC part counted as taken (auction fee ≈ taker)
            return V0 - V1 - fee0 - side_fee(pd.Series([q]), pd.Series([V1]), pd.Series([taken]), pd.Series([q - taken]), pd.Series([V1 / q])).iloc[0]
        out['maker'].append(leg(c['q_step 1s|500bp'], c['px_step 1s|500bp'], c['tk_step 1s|500bp']))
        out['take'].append(leg(c['q_take|500bp'], c['px_take|500bp'], c['tk_take|500bp']))
        out['moc'].append(leg(0.0, np.nan, 0.0))
    return {kk: pd.Series(v, index=D.index) for kk, v in out.items()}


def book(D, k, ssr_k=None):
    p30 = ssr_ib(D, k, ssr_k, 'step30 fb300') if ssr_k else pl_ib(D, k, 'step30 fb300', 'short')
    cl = close_pl(D, k)
    if ssr_k:
        cl2 = close_pl(D, ssr_k)
        for kk in cl: cl[kk] = cl[kk].where(~D.ssr, cl2[kk])
    f30 = p30.f.astype(bool)
    return pd.DataFrame(dict(p30=p30.ib.where(f30), maker=cl['maker'], take=cl['take'], moc=cl['moc']))


YRS = 3.2
def summ(nm, D, P):
    rows = []
    for c, lab in (('p30', '+30 min (maker)'), ('maker', 'close: 15:55 ratchet → close print'), ('take', 'close: take at 15:55'), ('moc', 'close: MOC')):
        m = P[c].notna() & P.maker.notna()                        # the same trades in every column (the entry before 15:55)
        x = P[c][m]; s = x.sort_values(ascending=False); e = {k: f'{pf(y):.2f}/{len(y)}' for k, y in x.groupby(D.era[m])}
        yr = {y: round(pf(z), 2) for y, z in x.groupby(D.day[m].str[:4])}
        rows.append(dict(exit=lab, fills=len(x), usd_yr=round(x.sum() / YRS), per_fill=f'{x.mean() / 50:+.2f} %', PF=round(pf(x), 2),
                         PF_wo3=round(pf(s.iloc[3:]), 2), win=f'{(x > 0).mean():.0%}', worst=round(x.min()), Benzinga=e.get('Benzinga'),
                         NewsWare=e.get('NewsWare'), by_year=yr))
    print(f'### {nm}\n'); print(pd.DataFrame(rows).to_markdown(index=False), '\n')


print('# §40e — the spike fade held to the close, real fills (both eras, 2023-09 → 2026-11, ~3.2 yrs; IBKR fees, \\$5k)\n')
PT = book(T, 'step 5s|500bp'); spec = (T.gap_since < 60) & (T.z_since <= -1.15)
summ('THIN (< \\$20M ADV): all fades', T, PT); summ('THIN: the spec (continuous & z ≤ −1.15)', T[spec], PT[spec])
summ('THIN: continuous, not the spec', T[(T.gap_since < 60) & ~spec], PT[(T.gap_since < 60) & ~spec])
summ('THIN: not continuous', T[T.gap_since >= 60], PT[T.gap_since >= 60])
PL = book(L, 'step 5s|500bp', 'join touch 60s|50bp'); cont = L.gap_since < 60
summ('LIQUID (≥ \\$20M ADV): all fades', L, PL); summ('LIQUID: continuous', L[cont], PL[cont]); summ('LIQUID: not continuous', L[~cont], PL[~cont])
for t, g in L.groupby('tier'): summ(f'LIQUID {t}', g, PL.loc[g.index])
summ('LIQUID: premarket', L[L.sess == 'pre'], PL[L.sess == 'pre']); summ('LIQUID: regular hours', L[L.sess == 'rth'], PL[L.sess == 'rth'])
