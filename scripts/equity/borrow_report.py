#!/usr/bin/env python3
r"""Report for borrow_check.py's per-signal output (data/borrow_ibkr/signals_<system>.parquet): how much of a short book IBKR
could have lent, at what fee, and the book's edge on the borrowable part, gross and net of the borrow fee.
`ret` is the SHORT's return in bp (+ = the short made money); weighted = × the book's sizing weight.
    cd research && python3 scripts/equity/borrow_report.py shortsnoozer > data/borrow_ibkr/report_shortsnoozer.md
"""
import sys
import numpy as np, pandas as pd

tag = sys.argv[1]
X = pd.read_parquet(f'data/borrow_ibkr/signals_{tag}.parquet')
SIZES = (5e3, 10e3, 25e3)


def md(df, f='{:.2f}'):
    df = df.copy()
    for c in df.columns:
        if df[c].dtype.kind == 'f': df[c] = df[c].map(lambda x: '' if pd.isna(x) else f.format(x))
    return '| ' + ' | '.join(map(str, df.columns)) + ' |\n|' + '---|' * len(df.columns) + '\n' + \
        '\n'.join('| ' + ' | '.join(map(str, r)) + ' |' for r in df.values)


def pf(x):
    w = x[x > 0].sum(); l = -x[x < 0].sum(); return w / l if l > 0 else np.inf


def edge(g):
    r = g.ret; rw = g.ret * g.weight; n = g.ret - g.cost_bp.fillna(0); nw = n * g.weight
    return dict(n=len(g), win=(r > 0).mean() * 100, mean_bp=r.mean(), median_bp=r.median(), pf=pf(r), pf_w=pf(rw),
                cost_mean_bp=g.cost_bp.mean(), pf_net=pf(n), pf_w_net=pf(nw), net_mean_bp=n.mean())


ok = X[X.status == 'ok'].copy()
for c in ('known', 'prev', 'low', 'close'):
    ok[f'usd_{c}'] = ok[f'avail_{c}'] * ok.px
print(f'# IBKR borrow: {tag}\n')
print(f'{len(X)} signals {X.date.min().date()} … {X.date.max().date()}; status {X.status.value_counts().to_dict()}.\n')
print('`known` = D\'s first snapshot (~08:50) if present, else the previous evening\'s (~16:39) — the state known before an '
      'RTH signal; `low` = the lowest snapshot on D (available ALL day); `close` = D\'s last (~16:39). $ = shares × the '
      'signal price.\n')
rows = []
for c in ('known', 'prev', 'low', 'close'):
    v = ok[f'usd_{c}']
    rows.append(dict(snapshot=c, n=int(v.notna().sum()), zero=(v == 0).mean() * 100, **{f'>= ${int(k / 1e3)}k': (v >= k).mean() * 100 for k in SIZES}))
print('## Borrowable, % of the resolved signals\n'); print(md(pd.DataFrame(rows), '{:.1f}'), '\n')
b = ok[ok.usd_known >= 5e3]
print('## Fee (annual %) where ≥ $5k was available\n')
print(md(pd.DataFrame([dict(n=len(b), **{f'p{q}': b.fee.quantile(q / 100) for q in (10, 25, 50, 75, 90)},
                            over_20=(b.fee > 20).mean() * 100, over_100=(b.fee > 100).mean() * 100)]), '{:.1f}'), '\n')
X['usd_known'] = X.avail_known * X.px
groups = [('all signals', X), ('resolved', ok), ('≥ $5k known', ok[ok.usd_known >= 5e3]), ('≥ $25k known', ok[ok.usd_known >= 25e3]),
          ('< $5k or none', ok[~(ok.usd_known >= 5e3)]), ('no data', X[X.status != 'ok']),
          ('≥ $5k, fee < 20 %', ok[(ok.usd_known >= 5e3) & (ok.fee < 20)]), ('≥ $5k, fee ≥ 20 %', ok[(ok.usd_known >= 5e3) & (ok.fee >= 20)])]
print('## The edge: borrowable vs not (bp; pf_w = sized by the book weight; net = after the IBKR borrow fee)\n')
print(md(pd.DataFrame([dict(group=nm, **edge(g)) for nm, g in groups])), '\n')
print('## By tag (cell / grade), ≥ $5k known vs the rest\n')
rows = []
for t, g in ok.groupby('tag'):
    for nm, h in (('≥ $5k', g[g.usd_known >= 5e3]), ('rest', g[~(g.usd_known >= 5e3)])):
        if len(h): rows.append(dict(tag=t, part=nm, **edge(h)))
print(md(pd.DataFrame(rows)), '\n')
print('## By year: % with ≥ $5k known; the borrowable part\'s PF gross / net\n')
rows = []
for y, g in ok.groupby('yr'):
    bb = g[g.usd_known >= 5e3]
    rows.append(dict(yr=y, n=len(g), ge5k=(g.usd_known >= 5e3).mean() * 100, fee_med=bb.fee.median(), pf_borrowable=pf(bb.ret),
                     pf_borrowable_net=pf(bb.ret - bb.cost_bp.fillna(0)), pf_rest=pf(g[~(g.usd_known >= 5e3)].ret)))
print(md(pd.DataFrame(rows)), '\n')
