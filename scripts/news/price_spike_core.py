#!/usr/bin/env python3
r"""§30r — do the §30o CORE features rescue the PRICE-ONLY fade? (user 2026-12-14: "Would the gap count and distance from high
features rescue those trades?"). price_spike_scan.py's fades (data/news/price_spike/fades.parquet: ≥ \$1, no wave by minute 8,
the model \$5k-VWAP entry at T + 545 and exit +30 min / the wave-stop cover); per fade from the 1 s tape over (T, T + 540]:
  gap_since  missing seconds of the 540;  retrace  the last 1 s vwap / the spike high (max 1 s vwap in minutes 0-1) − 1
Gross model (no fees, no fill model, no borrow) — the same scale as §30n, news vs no news.
    cd research && python3 scripts/news/price_spike_core.py > data/news/price_spike/core.md
"""
import os
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd

F = pd.read_parquet('data/news/price_spike/fades.parquet')


def day(d):
    g = F[F.day == d][['ticker', 't0']]
    con = duckdb.connect(); con.execute("SET memory_limit='1500MB'; SET threads=2"); con.register('w', g)
    B = con.execute(f"""select b.ticker, w.t0, b.bucket, b.vwap from read_parquet('data/intraday_1s_slim/{d}.parquet') b join w using (ticker)
                        where b.volume > 0 and b.bucket > w.t0 and b.bucket <= w.t0 + 540 order by 1, 2, 3""").df()
    out = []
    for r in g.itertuples():
        b = B[(B.ticker == r.ticker) & (B.t0 == r.t0)]
        rel = (b.bucket - r.t0).values
        hi = b.vwap[rel <= 120].max() if len(b) else np.nan
        out.append(dict(ticker=r.ticker, day=d, t0=r.t0, gap_since=540 - len(b), retrace=float(b.vwap.iloc[-1] / hi - 1) if len(b) and hi > 0 else np.nan))
    return out


if __name__ == '__main__':
    with Pool(4) as p:
        R = pd.DataFrame([x for xs in p.map(day, sorted(F.day.unique())) for x in xs])
    X = F.merge(R, on=['ticker', 'day', 't0'])
    X.to_parquet('data/news/price_spike/fades_core.parquet', index=False)
    pf = lambda x: x[x > 0].sum() / -x[x < 0].sum() if (x < 0).any() else np.inf
    YRS = (pd.to_datetime(X.day).max() - pd.to_datetime(X.day).min()).days / 365.25
    X['core'] = (X.gap_since < 60) & (X.retrace <= -0.05)
    X['g'] = np.where(X.news, 'news', np.where(X.news_before, 'no news now (release earlier)', 'no news that day'))
    print('# §30r — the core features on the price-only fade (gross \\$5k-VWAP model, ≥ \\$1)\n')
    print('| set | core? | n / yr | mean (no stop) | PF (w/o top 3) | mean (wave stop) | PF wave stop | PF by year (wave stop) |')
    print('|---|---|---|---|---|---|---|---|')
    for g, x in [('all', X)] + list(X.groupby('g')):
        for lab, m in (('core', x.core), ('not core', ~x.core)):
            y = x[m]; s = y.r.sort_values(ascending=False)
            yr = ' / '.join(f'{pf(z.r_stop):.2f}' for _, z in y.groupby(y.day.str[:4]))
            print(f'| {g} | {lab} | {len(y) / YRS:.0f} | {y.r.mean():+.2%} | {pf(y.r):.2f} ({pf(s.iloc[3:]):.2f}) | {y.r_stop.mean():+.2%} | {pf(y.r_stop):.2f} | {yr} |')
    print('\n## no news that day: gap_since × retrace (wave stop; n / mean / PF)\n')
    nn = X[X.g == 'no news that day']
    t = nn.groupby([pd.cut(nn.gap_since, [0, 30, 60, 150, 541], right=False), pd.cut(nn.retrace, [-1, -0.2, -0.1, -0.05, 0, 9], right=False)], observed=True) \
          .r_stop.agg(lambda r: f'{len(r)} / {r.mean():+.1%} / {pf(r):.2f}').unstack()
    print(t.to_markdown())
