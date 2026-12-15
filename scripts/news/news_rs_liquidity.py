# §36i (2026-12-15): the reverse-split short by liquidity — spread at the signal, dollar volume, price (cd research && python3 scripts/news/news_rs_liquidity.py)
import io, contextlib, sys
sys.argv = ['x', 'report']
import numpy as np, pandas as pd
g = {}
with contextlib.redirect_stdout(io.StringIO()):
    exec(open('scripts/news/news_stop_maker.py').read(), g)
R = g['R']; pf = g['pf']
rs = R[R.book == 'reverse split'].copy()
sims = []
for f in ('data/news/pr_fill_nw/sim.parquet', 'data/news/pr_fill_short_rs/sim_peg.parquet'):
    s = pd.read_parquet(f, columns=['ticker', 'day', 't0', 'delay', 'spread_bp', 'bid0', 'ask0', 'sess'])
    sims.append(s[s.delay == 3])
SP = pd.concat(sims).drop_duplicates(['ticker', 'day', 't0'])
SP['tid'] = 're:' + SP.ticker + ':' + SP.day + ':' + SP.t0.astype(int).astype(str)
rs = rs.merge(SP[['tid', 'spread_bp', 'bid0', 'sess']], on='tid', how='left')
rsrc = open('scripts/news/news_retier_books.py').read()
i = rsrc.index('def med60'); j = rsrc.index('ALL = med60(ALL)')
gg = {'duckdb': __import__('duckdb'), 'pd': pd}; exec(rsrc[i:j], gg)
rs = gg['med60'](rs)
print(len(rs), 'trades; spread found', rs.spread_bp.notna().sum(), '; med60 found', rs.med60.notna().sum(), '; sessions', rs.sess.value_counts().to_dict())
def tab(df, col, bins, lab):
    print(f'\n### by {lab}\n'); print('| bucket | trades | $ total | per trade | PF (w/o 3) | worst | stopped | Benzinga / NewsWare PF·n |'); print('|---|---|---|---|---|---|---|---|')
    for k, x in df.groupby(pd.cut(df[col], bins, right=False), observed=True):
        s = x.maker.sort_values(ascending=False); e = ' / '.join(f'{pf(y.maker):.2f}·{len(y)}' for _, y in x.groupby('era'))
        print(f'| {k} | {len(x)} | {x.maker.sum():,.0f} | {x.maker.mean()/50:+.2f} % | {pf(x.maker):.2f} ({pf(s.iloc[3:]):.2f}) | {x.maker.min():,.0f} | {int(x.stopped.sum())} | {e} |')
SB = [0, 50, 100, 200, 500, 1000, 1e6]
tab(rs, 'spread_bp', SB, 'spread at the signal, bp (all sessions)')
tab(rs[rs.sess == 'pre'], 'spread_bp', SB, 'spread at the signal, bp — PREMARKET only')
tab(rs, 'med60', [0, 0.25e6, 0.5e6, 1e6, 2e6, 1e13], '60-day MEDIAN $ volume')
tab(rs, 'bid0', [0, 0.1, 0.25, 0.5, 1, 5, 1e6], 'price (the bid at the signal), $')
for cap in (500, 1000):
    k = rs[rs.spread_bp < cap]; d = rs[rs.spread_bp >= cap]
    print(f'\ncap {cap} bp: keep {len(k)} trades ${k.maker.sum():,.0f} PF {pf(k.maker):.2f}; drop {len(d)} trades ${d.maker.sum():,.0f} PF {pf(d.maker):.2f} (stopped {int(d.stopped.sum())})')
