# §28e: the 5-day RUN-UP before each filing deal (user 2026-12-10: "the offering on JEM, WFF and others comes when they are
# up 5-10x in the past few days"): runup5 = p_0 / the lowest open or close of the 5 trading days before the signal day
# (the whole-market daily stats of pr_tape_study.py). Every value is known before the signal.
#   cd research && python3 scripts/news/edgar_offerings_runup.py > logs/news_edgar_offerings_runup.log 2>&1
import glob, os, sys
sys.path.insert(0, 'scripts/news')
import numpy as np, pandas as pd, pr_tape_report as R

st = {os.path.basename(f)[:10]: f for f in glob.glob('data/news/pr_study/stats/*.parquet')}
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

D = pd.read_parquet('data/news/edgar_llm/offering_deals_so.parquet')
D = D[D.p_0.notna() & ~D.split_today.fillna(False).astype(bool) & ~D.unit_mismatch].reset_index(drop=True)
D['low5'] = [lowest(r.ticker, days[max(0, pos[r.day] - 5):pos[r.day]]) if r.day in pos else np.nan for r in D.itertuples()]
D['runup5'] = D.p_0 / D.low5
reg = D.first_form.str.startswith('424') | D.forms.str.contains('424B') | D.kind.isin(['registered_direct', 'underwritten_public_offering'])
D['reg'] = np.where(reg, 'registered', 'restricted')
D.to_parquet('data/news/edgar_llm/offering_deals_runup.parquet', index=False)

def slow(g):
    return pd.Series(dict(n=len(g), close_mean=g.s_close.mean() * 100, close_med=g.s_close.median() * 100, close_win=(g.s_close > 0).mean() * 100,
                          c5_mean=g.s_close5.clip(-1, 1).mean() * 100, c5_med=g.s_close5.median() * 100, c5_win=(g.s_close5 > 0).mean() * 100))
RU = [0, 1.25, 2, 1e9]; RL = ['< 1.25x', '1.25-2x', '≥ 2x']
print(f'runup5 known for {D.runup5.notna().mean():.0%}; distribution: {D.runup5.quantile([.5, .75, .9, .95]).round(2).to_dict()}\n')
print('## every deal: 5-day run-up × all-in discount\n')
print(R.md(D.groupby([pd.cut(D.runup5, RU, labels=RL), pd.cut(D.allin_discount, [-1, -.3, -.1, 9])], observed=True)
           .apply(slow, include_groups=False).reset_index(), '{:.1f}'), '\n')
print('## every deal: 5-day run-up × registration\n')
print(R.md(D.groupby([pd.cut(D.runup5, RU, labels=RL), 'reg'], observed=True).apply(slow, include_groups=False).reset_index(), '{:.1f}'), '\n')
print('## every deal: 5-day run-up × wire\n')
print(R.md(D.groupby([pd.cut(D.runup5, RU, labels=RL), 'wire'], observed=True).apply(slow, include_groups=False).reset_index(), '{:.1f}'), '\n')
cols = ['sig_et', 'ticker', 'first_form', 'reg', 'wire', 'runup5', 'px', 'p_0', 'allin_discount', 's_close', 's_close5', 'summary']
print('## every deal with run-up ≥ 2x\n')
print(R.md(D[D.runup5 >= 2].sort_values('sig_et')[cols], '{:.3f}'))

# THE WIRE BOOK (§17 / pr_dilution.py: the press-release offerings, the 30-min short model) through the same run-up split
E = pd.read_parquet('data/news/pr_study/dilution_events.parquet')
E = E[E.p_0.notna()].reset_index(drop=True)
E['low5'] = [lowest(r.ticker, days[max(0, pos[r.day] - 5):pos[r.day]]) if r.day in pos else np.nan for r in E.itertuples()]
E['runup5'] = E.p_0 / E.low5
def fast(g):
    s = g.short.dropna()
    return pd.Series(dict(n=len(g), tradeable=len(s), short30=s.mean() * 100, median=s.median() * 100, win=(s > 0).mean() * 100 if len(s) else np.nan))
print('\n## THE WIRE BOOK (press-release offerings, short +5 s -> +30 min): 5-day run-up × effective discount\n')
print(R.md(E.groupby([pd.cut(E.runup5, RU, labels=RL), pd.cut(E.eff_discount, [-1, -.3, -.1, 9])], observed=True)
           .apply(fast, include_groups=False).reset_index(), '{:.1f}'), '\n')
