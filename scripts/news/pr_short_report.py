#!/usr/bin/env python3
r"""News — the SHORT fill sim's report (pr_fill_sim.py --side short → data/news/pr_fill_short/sim.parquet). Markdown out.

Per signal × entry rule × cover rule: USD for the year at \$5k a signal, net of venue fees (maker +0.20c, taker −0.30c);
`borrow1d` also charges ONE day of IBKR's annual fee on the notional (a 30-min round trip should pay none — the
sensitivity in case it does). Entry = a sell on the mirrored book; `take` hits the bid (⚠ not allowed under SSR).

    cd research && python3 scripts/news/pr_short_report.py > data/news/pr_fill_short/report.md 2> logs/news_pr_short_report.log
"""
import math
import numpy as np, pandas as pd

S = pd.read_parquet('data/news/pr_fill_short/sim.parquet')
S = S[S.err.isna()] if 'err' in S else S
MAKE, TAKE = 0.0020, 0.0030
ENTRIES = ['take|100bp', 'step 1s|500bp', 'step 3s|200bp', 'step 3s|500bp', 'step 5s|500bp', 'take1 3s|200bp']


def md(df):
    cols = list(df.columns)
    out = ['| ' + ' | '.join(cols) + ' |', '|' + '---|' * len(cols)]
    for r in df.itertuples(index=False):
        out.append('| ' + ' | '.join(f'{v:,.2f}' if isinstance(v, float) else str(v) for v in r) + ' |')
    return '\n'.join(out)


def table(d, entries, exits):
    rows = []
    for k in entries:
        q, px, tk = d['q_' + k], d['px_' + k], d['tk_' + k]
        fee_in = MAKE * (q - tk) - TAKE * tk
        for x in exits:
            kx = f'{k}|{x}'
            if 'xc_' + kx not in d: continue
            f = (q > 0) & d['xc_' + kx].notna()
            pl = (px * q - d['xc_' + kx] + fee_in + MAKE * d['xm_' + kx] - TAKE * d['xt_' + kx]).where(f, 0.0)
            borrow = (px * q * d.borrow_fee.fillna(0) / 100 / 365).where(f, 0.0)
            p = pl[f].sort_values(ascending=False)
            bd = pl.groupby(d.day).sum(); t = bd.mean() / (bd.std(ddof=1) / math.sqrt(len(bd))) if bd.std() > 0 else 0.0
            rows.append(dict(entry=k, cover=x, signals=len(d), fills=int(f.sum()), usd=pl.sum(), usd_borrow1d=(pl - borrow).sum(),
                             wo_top10=p.iloc[10:].sum(), wo_bottom10=p.iloc[:-10].sum() if len(p) > 10 else np.nan,
                             win=(p > 0).mean() * 100, per_fill=pl[f].mean(), h1=pl[d.day < '2026-05-25'].sum(),
                             h2=pl[d.day >= '2026-05-25'].sum(), t_day=t))
    return pd.DataFrame(rows)


def main():
    print('# News SHORTS — real fills (IBKR-borrowable before the release)\n')
    print('\\$5k a signal at release + 3 s; queue fill model; the entry cancelled after 60 s; cover from +30 min. '
          '`wo_top10` / `wo_bottom10` = the year without its 10 best / worst fills (a short\'s tail is the squeeze).\n')
    d = S[S.delay == 3]
    exits = ['bid', 'step10 fb300']
    print(f'Spread at the signal, median by signal: {d.groupby("event").spread_bp.median().round(0).to_dict()}\n')
    for sig, g in d.groupby('event'):
        print(f'## {sig}\n')
        print(md(table(g, ENTRIES, exits)), '\n')
    print('## ALL signals together\n')
    print(md(table(d, ENTRIES, exits)), '\n')


if __name__ == '__main__':
    main()
