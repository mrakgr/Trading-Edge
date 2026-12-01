#!/usr/bin/env python3
r"""The news book's fills (pr_book_pf.py, executed with its per-fill pnl captured) split by the clock gap g = NewsWare
received − Benzinga created, over the NewsWare overlap (2026-05-31…11-26). A fill keyed to an EARLY Benzinga stamp may
enter before the release reached the market (a lookahead).
    cd research && python3 scripts/news/newsware_book_gap.py
"""
import sys, pandas as pd, numpy as np
sys.argv=['x']; src=open('scripts/news/pr_book_pf.py').read()
rows_out=[]
src=src.replace("rows.append(dict(system=name","OUT.append((name,d[f].id.astype(str).values,x.values)); rows.append(dict(system=name")
src=src.split("T=pd.DataFrame(rows)")[0]
OUT=[]; exec(src)
Mt=pd.read_parquet('data/news/newsware/matched.parquet',columns=['bz_id','wire','recv_t','bz_t']); Mt['bz_id']=Mt.bz_id.astype(str)
Mt['g']=(Mt.recv_t-Mt.bz_t).dt.total_seconds()
for name,ids,x in OUT:
    F=pd.DataFrame(dict(id=ids,pnl=x)).merge(Mt,left_on='id',right_on='bz_id',how='left')
    o=F[F.g.notna()]
    def s(m): v=o.pnl[m]; return f'{m.sum()} ${v.sum():,.0f} PF {pf(v):.2f}'
    print(f'{name}: fills {len(F)}, matched in overlap {len(o)} | g<2: {s(o.g<2)} | 2-10: {s((o.g>=2)&(o.g<10))} | g>=10: {s(o.g>=10)} | wires {o.wire.value_counts().to_dict()}')
