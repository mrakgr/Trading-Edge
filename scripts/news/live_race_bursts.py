#!/usr/bin/env python3
r"""The live race in BURSTS — is NewsWare ahead of RTPR when many releases land at once, on every day? (2026-12-05)

Input: data/news/race/items.parquet (written by live_race_report.py; run that first). Burst size k = RTPR releases (one
per normalised headline) arriving within ±5 s of a release, itself included: burst k ≥ 5, mid 3–4, quiet ≤ 2. Pairs
matched as in live_race_report.py (same normalised headline within ±15 min, nearest arrival). Per class and per ET day:
the NewsWare − RTPR arrival quantiles, % RTPR first, % RTPR ≥ 2 s behind; then whether RTPR's ≥ 2 s lags sit in bursts
more often than releases do in general (base rate); Benzinga − RTPR and Benzinga − NewsWare split the same way.

    cd research && python3 scripts/news/live_race_bursts.py > data/news/race/bursts.md
"""
import pandas as pd, numpy as np, re, html
X=pd.read_parquet('data/news/race/items.parquet')
X['n']=X.h.map(lambda s: re.sub(r'[^a-z0-9]','',html.unescape(s or '').lower())[:70])
R=X[X.feed=='rtpr'].sort_values('t').drop_duplicates('n')
# burst size: RTPR releases arriving within ±5 s (incl. itself)
ts=np.sort(R.t.values)
R['k']=np.searchsorted(ts,R.t.values+5e9,side='right')-np.searchsorted(ts,R.t.values-5e9,side='left')
R['et']=pd.to_datetime(R.t,utc=True).dt.tz_convert('America/New_York')
R['day']=R.et.dt.strftime('%m-%d'); R['tom']=R.et.dt.second<15   # within 15 s after the top of a minute
def match(ref,fd):
    O=X[X.feed==fd][['t','n']].rename(columns={'t':'to'})
    M=ref.merge(O,on='n'); M=M[(M.to-M.t).abs()<=15*60e9]
    return M.assign(ad=(M.to-M.t).abs()).sort_values('ad').drop_duplicates('n').assign(d=lambda m:(m.to-m.t)/1e9)
M=match(R,'nw')   # d = NW − RTPR; + = RTPR first
M['burst']=np.where(M.k>=5,'burst ≥5','quiet ≤2')
M.loc[(M.k>=3)&(M.k<5),'burst']='mid 3-4'
def stats(g):
    d=g.d; return pd.Series(dict(n=len(d),median=d.median(),p10=d.quantile(.1),rtpr_first=(d>0).mean()*100,rtpr_lag2=(d<=-2).mean()*100))
print('## NewsWare − RTPR by burst class (s; + = RTPR first; rtpr_lag2 = % RTPR ≥ 2 s behind)\n')
print(M.groupby('burst').apply(stats,include_groups=False).round(2).to_markdown(),'\n')
print('## by day × class\n')
t=M.groupby(['day','burst']).apply(stats,include_groups=False).round(2); print(t.to_markdown(),'\n')
print('## Are RTPR’s ≥ 2 s lags concentrated in bursts? (per day: share of lags in bursts ≥5 vs share of all matches in bursts ≥5)\n')
rows=[]
for day,g in M.groupby('day'):
    lag=g[g.d<=-2]
    rows.append(dict(day=day,matches=len(g),lags2=len(lag),lags_in_burst=(lag.k>=5).mean()*100 if len(lag) else np.nan,
                     base_in_burst=(g.k>=5).mean()*100,lags_tom=lag.tom.mean()*100 if len(lag) else np.nan,base_tom=g.tom.mean()*100))
print(pd.DataFrame(rows).round(1).to_markdown(index=False),'\n')
# the other pairs in bursts: is NewsWare ahead of both?
B=match(R,'bz'); B['burst']=np.where(B.k>=5,'burst ≥5','other')
print('## Benzinga − RTPR, burst vs other\n'); print(B.groupby('burst').apply(stats,include_groups=False).round(2).to_markdown(),'\n')
N=X[X.feed=='nw'].sort_values('t').drop_duplicates('n').copy()
tn=np.sort(N.t.values)
N['k']=np.searchsorted(tn,N.t.values+5e9,side='right')-np.searchsorted(tn,N.t.values-5e9,side='left')
N['day']=pd.to_datetime(N.t,utc=True).dt.tz_convert('America/New_York').dt.strftime('%m-%d')
NB=match(N,'bz'); NB['burst']=np.where(NB.k>=5,'burst ≥5 (NW count)','other')
print('## Benzinga − NewsWare, burst vs other (+ = NewsWare first)\n'); print(NB.groupby(['burst']).apply(stats,include_groups=False).round(2).to_markdown(),'\n')
print(NB[NB.k>=5].groupby('day').apply(stats,include_groups=False).round(2).to_markdown())
