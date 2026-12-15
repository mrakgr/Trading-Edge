# §36i (2026-12-15): the deep-discount offering short by liquidity — spread at the signal vs dollar volume (cd research && python3 scripts/news/news_offering_liquidity.py)
import io, contextlib, sys
sys.argv = ['x', 'report']
import numpy as np, pandas as pd
g = {}
with contextlib.redirect_stdout(io.StringIO()):
    exec(open('scripts/news/news_stop_maker.py').read(), g)
R = g['R']; pf = g['pf']
off = R[R.book == 'offering'].copy()
# the entries' spread at the signal: the entry sims (both eras)
sims = []
for f in ('data/news/pr_fill_nw/sim.parquet', 'data/news/pr_fill_ot/sim_peg.parquet'):
    s = pd.read_parquet(f, columns=['ticker', 'day', 't0', 'delay', 'spread_bp', 'bid0', 'ask0'])
    sims.append(s[s.delay == 3])
SP = pd.concat(sims).drop_duplicates(['ticker', 'day', 't0'])
SP['tid'] = 'of:' + SP.ticker + ':' + SP.day + ':' + SP.t0.astype(int).astype(str)
off = off.merge(SP[['tid', 'spread_bp']], on='tid', how='left')
rsrc = open('scripts/news/news_retier_books.py').read()
i = rsrc.index('def med60'); j = rsrc.index('ALL = med60(ALL)')
gg = {'duckdb': __import__('duckdb'), 'pd': pd}; exec(rsrc[i:j], gg)
off = gg['med60'](off)
off.to_parquet('data/news/stop_maker/offering_liquidity.parquet', index=False)
print(len(off), 'trades; spread found', off.spread_bp.notna().sum(), '; adv20 found', off.adv20.notna().sum(), '; med60 found', off.med60.notna().sum())
def tab(col, bins, lab):
    print(f'\n### by {lab}\n'); print('| bucket | trades | $ | per trade | PF (w/o 3) | worst | stopped | B / N |'); print('|---|---|---|---|---|---|---|---|')
    for k, x in off.groupby(pd.cut(off[col], bins, right=False), observed=True):
        s = x.maker.sort_values(ascending=False); e = ' / '.join(f'{pf(y.maker):.2f}·{len(y)}' for _, y in x.groupby('era'))
        print(f'| {k} | {len(x)} | {x.maker.sum():,.0f} | {x.maker.mean()/50:+.2f} % | {pf(x.maker):.2f} ({pf(s.iloc[3:]):.2f}) | {x.maker.min():,.0f} | {int(x.stopped.sum())} | {e} |')
tab('adv20', [0, 0.5e6, 1e6, 2e6, 5e6, 20e6, 1e13], '20-day MEAN $ volume (before the release)')
tab('med60', [0, 0.25e6, 0.5e6, 1e6, 2e6, 5e6, 1e13], '60-day MEDIAN $ volume (before the release)')
tab('spread_bp', [0, 50, 100, 200, 500, 1e6], 'spread at the signal, bp')
print('\nELOG:', off[off.ticker == 'ELOG'][['day', 'adv20', 'med60', 'spread_bp', 'maker']].round(0).to_dict('records'))
