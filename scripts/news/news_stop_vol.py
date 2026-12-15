#!/usr/bin/env python3
r"""§36j — a VOLATILITY stop for the news shorts instead of ref10 (user 2026-12-15: "I am not sure how I feel about using a 1s print
to set the stop. We should have tried letting the trade run for 30-120s and place a z score based stop 4 stddevs away from the
reference price. In these thin stocks during premarket trading a single second could have significant noise to it.")

The books: the reverse-split (472) and deep-discount offering (89) shorts of both eras (news_stop_maker.py's), \$5k, IBKR fees, the
30-min hold. Per trade, over the 1 s bars from the release to release + W (W = 30 / 60 / 120 s): mu, sd = the VOLUME-WEIGHTED mean
and standard deviation of ln(vwap) (the fade's z, §30x). The stop arms at release + W (or at the entry, if later) — nothing before
it — at
  z + n       exp(mu + n·sd)          (n sd above the window's VW mean)
  entry + n   entry · exp(n·sd)       (n sd above our entry, as the fade's z + 4)
n = 3 / 4 / 5; optionally never closer than +F % to the anchor (a floor for a window with too few bars to measure). A 1 s bar's
vwap above it -> cover at the next bar's vwap × 1.01 (the taker model of §36c / §36f, so the rows compare with them), walked to
release + 1,800 s. Controls: no stop, and the LIVE rule (1.40 × ref10 / min(1.10 × H2, 1.25 × ref10)) on the same model.
    cd research && python3 scripts/news/news_stop_vol.py > data/news/stop_maker/vol_stop.md 2> logs/news_stop_vol.log
"""
import io, contextlib, sys
sys.argv = sys.argv[:1]
import duckdb, numpy as np, pandas as pd

g = {}
with contextlib.redirect_stdout(io.StringIO()):
    exec(open('scripts/news/news_stop_maker.py').read().split("if MYCMD == 'build':")[0].replace("MYCMD = sys.argv[1]; ", ""), g)
T = g['books']()
Z = pd.read_parquet('data/news/stop_maker/stops.parquet')[['tid', 'taker_px', 't_stop']]
T = T.merge(Z, on='tid', how='left')
WS, NS, FLOORS = (30, 60, 120), (3, 4, 5), (0.0, 0.05)


def pf(x):
    x = np.asarray(x, float); l = -x[x < 0].sum()
    return x[x > 0].sum() / l if l > 0 else np.inf


con = duckdb.connect(); rows = []
for r in T.itertuples():
    b = con.execute(f"select bucket, vwap, volume from read_parquet('data/intraday_1s_slim/{r.day}.parquet') where ticker = '{r.ticker}' "
                    f"and bucket >= {int(r.t0)} and bucket <= {r.t0 + 1800} and volume > 0 order by bucket").df()
    o = dict(tid=r.tid, book=r.book, era=r.era, no_stop=r.ib,
             live=((r.px - r.taker_px) * r.q - r.fee) if r.t_stop == r.t_stop else r.ib)
    for W in WS:
        w = b[b.bucket < r.t0 + W]
        o[f'bars{W}'] = len(w)
        if len(w) >= 2 and w.volume.sum() > 0:
            lx = np.log(w.vwap.values); wt = w.volume.values / w.volume.sum()
            mu = float((wt * lx).sum()); sd = float(np.sqrt((wt * (lx - mu) ** 2).sum()))
        else:
            mu, sd = (np.log(w.vwap.iloc[0]) if len(w) else np.log(r.px)), 0.0
        o[f'sd{W}'] = sd
        arm = max(r.t0 + W, r.t_in)
        after = b[b.bucket > arm].reset_index(drop=True)
        for n in NS:
            for anchor in ('z', 'entry'):
                base = np.exp(mu) if anchor == 'z' else r.px
                for F in FLOORS:
                    lvl = base * max(np.exp(n * sd), 1.0 + F)
                    hit = np.flatnonzero(after.vwap.values > lvl)
                    k = f'{anchor}+{n} W{W}' + (f' ≥+{F:.0%}' if F else '')
                    if len(hit):
                        i = hit[0]; c = after.vwap.values[min(i + 1, len(after) - 1)] * 1.01
                        o[k] = (r.px - c) * r.q - r.fee
                    else:
                        o[k] = r.ib
    rows.append(o)
R = pd.DataFrame(rows)

print('# §36j A volatility stop for the news shorts (armed after a W-second window) vs the live ref10 stop\n')
print('Both eras, \\$5k, IBKR fees, 30-min hold, every stop covered by the taker model (next 1 s bar × 1.01). Cells: \\$ total · PF '
      '(w/o top 3) · worst · trades the stop changed.\n')
for bk, x in R.groupby('book'):
    print(f'## {bk}: {len(x)} trades\n')
    print('bars in the window (median / share with < 3): ' + ', '.join(f'W{W}: {x[f"bars{W}"].median():.0f} / {(x[f"bars{W}"] < 3).mean():.0%}' for W in WS)
          + '; sd (median): ' + ', '.join(f'W{W}: {x[f"sd{W}"].median():.3f}' for W in WS) + '\n')
    def cell(c):
        s = x[c].sort_values(ascending=False)
        return f"\\${x[c].sum():,.0f} · {pf(x[c]):.2f} ({pf(s.iloc[3:]):.2f}) · {x[c].min():,.0f} · {int((x[c] != x.no_stop).sum())}"
    print('| stop | ' + ' | '.join(f'W {W} s' for W in WS) + ' |'); print('|---|' + '---|' * len(WS))
    print('| none | ' + ' | '.join(cell('no_stop') for _ in WS) + ' |')
    print('| LIVE (ref10) | ' + ' | '.join(cell('live') for _ in WS) + ' |')
    for anchor in ('z', 'entry'):
        for n in NS:
            for F in FLOORS:
                k = lambda W: f'{anchor}+{n} W{W}' + (f' ≥+{F:.0%}' if F else '')
                print(f'| {anchor} + {n}' + (f', ≥ +{F:.0%}' if F else '') + ' | ' + ' | '.join(cell(k(W)) for W in WS) + ' |')
    print()
R.to_parquet('data/news/stop_maker/vol_stop.parquet', index=False)
