#!/usr/bin/env python3
r"""§30q — the BJZZ RETAIL SHARE for the news minute-8 fade (user 2026-12-14: "the retail participation rule that was so
effective in FlushFader … the amount of volume that is at subtick prices and away from the subtick midpoints"). The 1 s
corpus's retail_volume = TRF prints with Z = (100·price) mod 1 in (0, 0.4) ∪ (0.6, 1) (BJZZ: wholesaler fills of retail orders);
mid_volume = TRF prints at Z in [0.4, 0.6] (midpoint crosses); total_volume = all volume (lit + TRF). At the signal (T + 540):
  rshare_1200  Σ retail / Σ total over the last 1,200 PRESENT 1 s bars (FlushFader's production feature; its gate ≥ 0.153)
  rshare_since over (T, T + 540];  rshare_pre  over the 1,200 present bars before the release;  rshare_120  the last 120 s
  mshare_since the midpoint-cross share since the release
Same book as §30o/p (both eras, the causal fade, ≥ \$1, borrowable, step-5 s ratchet, IBKR fees, \$5k, no wave stop).
    cd research && python3 scripts/news/news_fade_retail.py build && python3 scripts/news/news_fade_retail.py report
"""
import sys
CMD = sys.argv[1]; sys.argv = sys.argv[:1]
import duckdb, numpy as np, pandas as pd
OUT = 'data/news/fade_features3.parquet'

if CMD == 'build':
    F = pd.read_parquet('data/news/fade_features2.parquet')
    con = duckdb.connect(); con.execute("SET memory_limit='3GB'; SET threads=8")
    rows = []
    for d, g in F.groupby('day'):
        w = g[['ticker', 't0']].copy(); con.register('w', w)
        B = con.execute(f"""select b.ticker, w.t0, b.bucket, b.total_volume tv, b.retail_volume rv, b.mid_volume mv
                            from read_parquet('data/intraday_1s_slim/{d}.parquet') b join w using (ticker)
                            where b.total_volume > 0 and b.bucket <= w.t0 + 540 order by 1, 2, 3""").df()
        con.unregister('w')
        for r in g.itertuples():
            b = B[(B.ticker == r.ticker) & (B.t0 == r.t0)]
            sh = lambda x, c='rv': float(x[c].sum() / x.tv.sum()) if len(x) and x.tv.sum() > 0 else np.nan
            since = b[b.bucket > r.t0]; pre = b[b.bucket <= r.t0].tail(1200)
            rows.append(dict(id=r.id, rshare_1200=sh(b.tail(1200)), rshare_since=sh(since), rshare_pre=sh(pre),
                             rshare_120=sh(b[b.bucket > r.t0 + 420]), mshare_since=sh(since, 'mv'), pre_bars=len(pre)))
    F.merge(pd.DataFrame(rows), on='id').to_parquet(OUT, index=False); print(len(rows), 'events')
    sys.exit()

fsrc = open('scripts/news/news_fade_features2.py').read()
fsrc = fsrc[fsrc.index("fsrc = open"):fsrc.index("C = S[S.core]")].replace("'data/news/fade_features2.parquet'", f"'{OUT}'")
exec(fsrc.replace("pd.read_parquet('{OUT}')", f"pd.read_parquet('{OUT}')"))
C = S[S.core]
print(f'# §30q — BJZZ retail share for the news minute-8 fade (step 5 s entry; all {len(S)} fills, PF {pf(S.p):.2f}; CORE {len(C)}, PF {pf(C.p):.2f})\n')
print(f'medians: rshare_1200 {S.rshare_1200.median():.3f}, since {S.rshare_since.median():.3f}, pre {S.rshare_pre.median():.3f}, '
      f'last 120 s {S.rshare_120.median():.3f}, midpoint since {S.mshare_since.median():.3f}\n')
for col in ('rshare_1200', 'rshare_since', 'rshare_pre', 'rshare_120', 'mshare_since'):
    print(f'## {col}\n\nall fills:\n'); print(tab(S, col, 5), '\n')
    print('inside the CORE:\n'); print(tab(C, col, 4), '\n')
print('## FlushFader\'s fixed line, rshare_1200 ≥ 0.153\n')
for nm, x in (('all', S), ('core', C)):
    for lab, m in (('≥ 0.153', x.rshare_1200 >= 0.153), ('< 0.153', x.rshare_1200 < 0.153)):
        g = x[m]; s = g.p.sort_values(ascending=False)
        print(f'- {nm}, {lab}: {len(g)} fills, \\${g.p.sum():,.0f}, PF {pf(g.p):.2f} ({pf(s.iloc[3:]):.2f}), ' +
              ', '.join(f'{e} {pf(y.p):.2f}/{len(y)}' for e, y in g.groupby('era')))
