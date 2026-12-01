#!/usr/bin/env python3
r"""NewsWare vs Benzinga clocks, per release (2026-11-30): when NewsWare received a release g >= 20 s after Benzinga's
`created`, did the tape move in the 20 s after Benzinga's stamp (before NewsWare had it) or in the 20 s after NewsWare's
receipt? Excess dollar volume over a 180 s baseline, > \$5k. Placebo: the stamps-agree releases with a fake stamp 40 / 60 s
earlier. Input: newsware_vs_benzinga.py's matched.parquet.
    cd research && python3 scripts/news/newsware_clock_split.py > data/news/newsware/clock_split.md
"""
import os, duckdb, numpy as np, pandas as pd
M = pd.read_parquet('data/news/newsware/matched.parquet')
M = M[M.nw_tickers.map(len) == 1].copy(); M['ticker'] = M.nw_tickers.map(lambda t: t[0])
M['et'] = M.recv_t.dt.tz_convert('America/New_York'); M['day'] = M.et.dt.strftime('%Y-%m-%d')
M['sec'] = M.et.dt.hour*3600 + M.et.dt.minute*60 + M.et.dt.second + M.et.dt.microsecond/1e6
M['gap'] = (M.recv_t - M.bz_t).dt.total_seconds()
M['pub_gap'] = (M.recv_t - M.pub_t).dt.total_seconds()
M = M[((M.sec >= 4*3600+400) & (M.sec < 9.5*3600-120)) | ((M.sec >= 16*3600+400) & (M.sec < 20*3600-120))]
LO, HI = -360, 60
con = duckdb.connect(); con.execute("set memory_limit='4GB'")
P = []
for day, g in M.groupby('day'):
    f = f'data/intraday_1s_slim/{day}.parquet'
    if not os.path.exists(f): continue
    w = g[['nw_id','ticker','sec']].copy(); w['s0'] = np.floor(w.sec).astype(int); con.register('w', w)
    P.append(con.execute(f"select w.nw_id, b.bucket - w.s0 as off, b.vwap*b.volume as dv from read_parquet('{f}') b join w on b.ticker=w.ticker where b.bucket between w.s0+{LO} and w.s0+{HI}").df())
    con.unregister('w')
P = pd.concat(P); E = M.set_index('nw_id'); E = E.loc[E.index.intersection(P.nw_id.unique())]
grid = pd.DataFrame(0.0, index=E.index, columns=range(LO, HI+1))
for (i,o), v in P.groupby(['nw_id','off']).dv.sum().items(): grid.at[i,o] = v
keep = grid.loc[:, -180:HI].sum(axis=1) > 20000; grid, E = grid[keep], E[keep]
G = grid.values; cols = np.arange(LO, HI+1)
def ws(i, a, b):  # sum over offsets [a, b)
    return G[i, (cols >= a) & (cols < b)].sum()
rows = []
for k, (nid, e) in enumerate(E.iterrows()):
    for lab, gg in (('real', e.gap),) + ((('placebo40', 40.0), ('placebo60', 60.0)) if e.gap < 2 else ()):
        if lab == 'real' and e.gap < 20: continue
        g0 = -int(np.ceil(gg)); base = ws(k, g0-200, g0-20) / 180
        A = ws(k, g0, min(g0+20, 0)) - base*min(20, -g0); B = ws(k, 0, 20) - base*20
        rows.append(dict(nw_id=nid, kind=lab, wire=e.wire, gap=gg, pub_gap=e.pub_gap, A=A, B=B, base=base))
R = pd.DataFrame(rows)
thr = 5000
R['moved_after_bz'] = (R.A > thr) & (R.A > R.B)
R['moved_after_nw'] = (R.B > thr) & (R.B >= R.A)
R['bin'] = np.where(R.kind != 'real', R.kind, pd.cut(R.gap, [20, 30, 60, 120, 1e9], right=False).astype(str))
print(R.groupby('bin').agg(n=('A','size'), after_bz=('moved_after_bz','mean'), after_nw=('moved_after_nw','mean')).round(3).to_markdown())
r = R[R.kind == 'real']
print('\nreal g>=20 by wire:'); print(r.groupby('wire').agg(n=('A','size'), after_bz=('moved_after_bz','mean'), after_nw=('moved_after_nw','mean')).round(3).to_markdown())
# does NW's own publicationTime agree with BZ (wire said minute X; NW received late) or with its receipt?
r = r.assign(pub_eq_bz=(r.pub_gap - r.gap).abs() < 1)
print('\nreal g>=20 by whether NW publicationTime == BZ stamp:'); print(r.groupby('pub_eq_bz').agg(n=('A','size'), after_bz=('moved_after_bz','mean'), after_nw=('moved_after_nw','mean')).round(3).to_markdown())
s = R[R.kind == 'real']; exc_bz = s.moved_after_bz.mean() - R[R.kind.str.startswith('placebo')].moved_after_bz.mean()
print(f'\nexcess over placebo, moved after BZ stamp first: {exc_bz*100:.1f} pp of g>=20 releases ({len(s)})')
