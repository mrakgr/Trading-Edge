#!/usr/bin/env python3
r"""News — the PROFIT FACTOR of each book candidate, recomputed per fill from the fill sims with the exact rules of
news_results.md (the dollar totals match the doc). Venue fees in (maker +0.20c, taker -0.30c), \$5k a signal; H1/H2 split 2026-05-25.
    cd research && python3 scripts/news/pr_book_pf.py
"""
import pandas as pd, numpy as np
MAKE,TAKE=0.002,0.003
def pl(d,k,x,side):
    q,px,tk=d['q_'+k],d['px_'+k],d['tk_'+k]; kx=f'{k}|{x}'; f=(q>0)&d['xc_'+kx].notna()
    fee=MAKE*(q-tk)-TAKE*tk+MAKE*d['xm_'+kx]-TAKE*d['xt_'+kx]
    g=(px*q-d['xc_'+kx]) if side=='short' else (d['xc_'+kx]-px*q)
    return (g+fee).where(f,0.0), f
def ld(f):
    S=pd.read_parquet(f); return S[S.err.isna()] if 'err' in S else S
def ssr_aware(d,tk,mk,x='step30 fb1800'):
    pt,ft=pl(d,tk,x,'short'); pm,fm=pl(d,mk,x,'short'); return pt.where(~d.ssr,pm), ft.where(~d.ssr,fm)
def pf(x):
    w=x[x>0].sum(); l=-x[x<0].sum(); return w/l if l>0 else np.inf
rows=[]
def add(name,p,f,d):
    x=p[f]; s=x.sort_values(ascending=False)
    rows.append(dict(system=name,fills=int(f.sum()),usd=round(x.sum()),pf=pf(x),pf_wo_top5=pf(s.iloc[5:]),win=(x>0).mean()*100,
                     avg_win=x[x>0].mean(),avg_loss=x[x<0].mean(),pf_h1=pf(x[d.day[f]<'2026-05-25']),pf_h2=pf(x[d.day[f]>='2026-05-25'])))
# 1 reverse split short, SSR-aware (take ≤ s−500 / SSR: peg inside 300 s) — doc $42,507
d=ld('data/news/pr_fill_short_rs/sim_peg.parquet').merge(pd.read_parquet('data/news/borrow/reverse_split_ssr.parquet')[['id','ssr']],on='id')
p,f=ssr_aware(d,'take|500bp','peg inside 300s|500bp'); add('reverse split short (SSR-aware)',p,f,d)
d0=ld('data/news/pr_fill_short_rs/sim.parquet'); p,f=pl(d0,'join mid 300s|50bp','step60 fb2400','short'); add('  reverse split, maker only (join mid)',p,f,d0)
# 2 guidance lowered short — doc $20,539
d=ld('data/news/pr_fill_gl/sim.parquet'); p,f=pl(d,'step 3s|500bp','step30 fb1800','short'); add('guidance-lowered short',p,f,d)
# 3 deep-discount offering ≤ −30% — doc $20,811
S=ld('data/news/pr_fill_ot/sim_peg.parquet'); S=S[S.event=='offering_priced']
D=pd.read_parquet('data/news/pr_study/dilution_events.parquet')[['id','eff_discount']]
S=S.merge(D,on='id',how='left').merge(pd.read_parquet('data/news/borrow/offering_ssr.parquet')[['id','ssr']],on='id',how='left'); S['ssr']=S.ssr.fillna(False)
for nm,m in [('deep-discount offering short (eff ≤ −30%)',S.eff_discount<=-0.3),('  CONTROL mild discount (> −10%)',S.eff_discount>-0.1)]:
    d=S[m]; p,f=ssr_aware(d,'take|500bp','peg inside 300s|500bp'); add(nm,p,f,d)
# 4 RTH offering short (SSR-aware take1 / step 3 s) — doc $13,334
d=ld('data/news/pr_fill_ot/sim.parquet').query("sess=='rth' and event=='offering_priced'").merge(pd.read_parquet('data/news/borrow/offer_trial_rth_ssr.parquet')[['id','ssr']],on='id')
p,f=ssr_aware(d,'take1 3s|200bp','step 3s|500bp'); add('RTH offering short (SSR-aware)',p,f,d)
# 5 contract long, premarket, +3 s, step 3 s ≤ s+500, maker exit step10 fb300 — doc $17,738
v=ld('data/news/pr_fill_v2/sim.parquet'); d=v[(v.delay==3)&(v.sess=='pre')&(v.event=='contract_or_purchase_order')]
p,f=pl(d,'step 3s|500bp','step10 fb300','long'); add('contract long (premarket)',p,f,d)
# 6 sales breakout $20-100M (+ guidance raised) — doc $8,001 / $6,048
S=ld('data/news/pr_fill_sales/sim.parquet'); E=pd.read_parquet('data/news/pr_study/sales_breakout_sim_events.parquet')[['id','tier','breakout','guidance']]; E['id']=E.id.astype(str)
S=S.merge(E.drop_duplicates('id'),on='id',how='left'); b=S[(S.breakout>=0.2)&(S.tier=='$20-100M')]
p,f=pl(b,'step 3s|500bp','step10 fb300','long'); add('sales breakout long ($20-100M)',p,f,b)
g=b[b.guidance=='raised']; p,f=pl(g,'step 3s|500bp','step10 fb300','long'); add('  … with guidance raised',p,f,g)
T=pd.DataFrame(rows); pd.set_option('display.width',250); print(T.round(2).to_string(index=False))
