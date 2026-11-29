#!/usr/bin/env python3
r"""News — the release SHORTS with a STOP (2026-11-29): pr_fill_sim.py --side short showed squeezes (SCKT 0.41 → 2.66 in
30 min: −\$29k on a \$5k short) that the ±50% clip of the model tables hid. Each filled short (the sim's entry rule) is
re-walked on its quotes (data/news/pr_fill_short/quotes): from the fill, the FIRST quote whose ask ≥ entry × (1 + stop)
covers there by TAKING that ask (a gap through the stop is paid in full; a halt shows as the first quote after it);
else the sim's 30-min cover. Fees: the entry's, a taker cover −0.30c. Unclipped dollars, \$5k a signal.

    cd research && python3 scripts/news/pr_short_stops.py > data/news/pr_fill_short/stops.md 2> logs/news_pr_short_stops.log
"""
import math, os
import numpy as np, pandas as pd

S = pd.read_parquet('data/news/pr_fill_short/sim.parquet')
S = S[S.err.isna()] if 'err' in S else S
MAKE, TAKE = 0.0020, 0.0030
ENTRIES = ['step 3s|500bp', 'step 5s|500bp', 'take1 3s|200bp']
COVER = 'step10 fb300'
STOPS = [None, 0.30, 0.20, 0.10, 0.05]


def md(df):
    cols = list(df.columns)
    out = ['| ' + ' | '.join(cols) + ' |', '|' + '---|' * len(cols)]
    for r in df.itertuples(index=False):
        out.append('| ' + ' | '.join(f'{v:,.2f}' if isinstance(v, float) else str(v) for v in r) + ' |')
    return '\n'.join(out)


def pl_with_stop(r, k, stop, Q):
    q, px, tk = getattr(r, 'q'), getattr(r, 'px'), getattr(r, 'tk')
    fee_in = MAKE * (q - tk) - TAKE * tk
    base = px * q - r.xc + fee_in + MAKE * r.xm - TAKE * r.xt
    if stop is None or Q is None: return base, False
    t_fill = r.t0 + r.tf
    w = Q[(Q.t > t_fill) & (Q.t < r.t0 + 1800)]
    hit = w[w.ask >= px * (1 + stop)]
    if len(hit) == 0: return base, False
    a = hit.ask.iloc[0]
    return px * q - a * q + fee_in - TAKE * q, True


def main():
    d = S[S.delay == 3].copy()
    cache = {}
    def quotes(i, day):
        if i in cache: return cache[i]
        p = f'data/news/pr_fill_short/quotes/{i}.parquet'
        if not os.path.exists(p): cache[i] = None; return None
        Q = pd.read_parquet(p).dropna()
        Q = Q[(Q.bid > 0) & (Q.ask > 0) & (Q.ask >= Q.bid)]
        y, m, dd = map(int, day.split('-'))
        import datetime, zoneinfo
        mid = int(datetime.datetime(y, m, dd, tzinfo=zoneinfo.ZoneInfo('America/New_York')).timestamp() * 1e9)
        cache[i] = Q.assign(t=(Q.ts - mid) / 1e9)[['t', 'ask']]
        return cache[i]
    print('# News shorts with a stop — real fills, unclipped dollars\n')
    print(f'Entry at release + 3 s (the sim\'s rules), cover {COVER} at +30 min unless the stop (ask ≥ entry × (1 + stop)) '
          'is hit first — then the ask is taken. \\$5k a signal.\n')
    for k in ENTRIES:
        kx = f'{k}|{COVER}'
        g = d[(d['q_' + k] > 0) & d['xc_' + kx].notna()].copy()
        g = g.assign(q=g['q_' + k], px=g['px_' + k], tk=g['tk_' + k], tf=g['t_' + k], xc=g['xc_' + kx], xm=g['xm_' + kx], xt=g['xt_' + kx])
        rows = []
        for sig, gg in list(g.groupby('event')) + [('ALL', g)]:
            for st in STOPS:
                res = [pl_with_stop(r, k, st, quotes(r.id, r.day)) for r in gg.itertuples()]
                pl = pd.Series([x[0] for x in res], index=gg.index); hit = np.array([x[1] for x in res])
                p = pl.sort_values(ascending=False)
                bd = pl.groupby(gg.day).sum(); t = bd.mean() / (bd.std(ddof=1) / math.sqrt(len(bd))) if len(bd) > 1 and bd.std() > 0 else 0.0
                rows.append(dict(signal=sig[:30], stop='none' if st is None else f'{st:.0%}', fills=len(gg), usd=pl.sum(),
                                 per_fill=pl.mean(), win=(pl > 0).mean() * 100, stopped=hit.mean() * 100, worst=pl.min(),
                                 wo_top10=p.iloc[10:].sum(), h1=pl[gg.day < '2026-05-25'].sum(), h2=pl[gg.day >= '2026-05-25'].sum(), t_day=t))
        print(f'## entry {k}\n')
        print(md(pd.DataFrame(rows)), '\n')


if __name__ == '__main__':
    main()
