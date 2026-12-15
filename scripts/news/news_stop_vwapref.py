#!/usr/bin/env python3
r"""§36j follow-up — the live stop's multiples on a ROBUST reference: ref = the VWAP from the release to release + W (W = 10 / 30 /
60 s) instead of ref10, the last single print at + 10 s (user 2026-12-15: "a single second could have significant noise"). Armed at
release + W: reverse split above 1.40 × ref; offering above 1.10 × H2 from the entry, min(1.10 × H2, 1.25 × ref) from + W. Same
books and taker model as news_stop_vol.py.
    cd research && python3 scripts/news/news_stop_vwapref.py > data/news/stop_maker/vwapref_stop.md 2> logs/news_stop_vwapref.log
"""
import io, contextlib, sys
sys.argv = sys.argv[:1]
import duckdb, numpy as np, pandas as pd
g = {}
with contextlib.redirect_stdout(io.StringIO()):
    exec(open('scripts/news/news_stop_maker.py').read().split("if MYCMD == 'build':")[0].replace("MYCMD = sys.argv[1]; ", ""), g)
T = g['books']().merge(pd.read_parquet('data/news/stop_maker/stops.parquet')[['tid', 'taker_px', 't_stop', 'H2']], on='tid', how='left')
def pf(x):
    x = np.asarray(x, float); l = -x[x < 0].sum()
    return x[x > 0].sum() / l if l > 0 else np.inf
con = duckdb.connect(); rows = []
for r in T.itertuples():
    bb = con.execute(f"select bucket, vwap, volume from read_parquet('data/intraday_1s_slim/{r.day}.parquet') where ticker = '{r.ticker}' "
                     f"and bucket >= {max(14400, int(r.t0) - 1800)} and bucket <= {r.t0 + 1800} and volume > 0 order by bucket").df()
    b = bb[bb.bucket >= r.t0]
    bb0 = con.execute(f"select bucket, vwap, volume from read_parquet('data/intraday_1s_slim/{r.day}.parquet') where ticker = '{r.ticker}' "
                      f"and bucket >= 14400 and bucket <= {int(r.t0) + 10} and volume > 0 order by bucket").df()
    o = dict(tid=r.tid, book=r.book, era=r.era, no_stop=r.ib, live=((r.px - r.taker_px) * r.q - r.fee) if r.t_stop == r.t_stop else r.ib)
    p0 = con.execute(f"select arg_max(vwap, bucket) from read_parquet('data/intraday_1s_slim/{r.day}.parquet') where ticker = '{r.ticker}' "
                     f"and bucket >= 14400 and bucket < {int(r.t0)} and volume > 0").fetchone()[0]
    for W in (10, 30, 60, '10fb', '10first', 'pre5', 'pre10', 'pre30', 'ew5', 'ew10', 'ew30', 'sw10', 'sw30'):
        Wn = 10 if isinstance(W, str) else W
        w = b[b.bucket <= r.t0 + Wn]
        ref = (w.vwap * w.volume).sum() / w.volume.sum() if len(w) and w.volume.sum() > 0 else np.nan
        o[f'empty{W}'] = len(w) == 0
        if W == '10fb' and ref != ref: ref = p0 if p0 is not None else np.nan      # no print in the window: P0, the last before the release
        arm_at = r.t0 + Wn
        if W == '10first' and ref != ref and len(b):                              # no print in the window: the 10 s from the FIRST print
            f0 = b.bucket.iloc[0]; w = b[b.bucket <= f0 + 10]
            ref = (w.vwap * w.volume).sum() / w.volume.sum(); arm_at = f0 + 10
        if isinstance(W, str) and W.startswith('pre'):                            # the window from X min BEFORE the release to + 10 s
            X = int(W[3:]); w = bb[(bb.bucket >= r.t0 - 60 * X) & (bb.bucket <= r.t0 + 10)]
            ref = (w.vwap * w.volume).sum() / w.volume.sum() if len(w) and w.volume.sum() > 0 else np.nan; arm_at = r.t0 + 10
        if isinstance(W, str) and W.startswith('ew'):                             # a time-decayed VWAP of the day from 04:00 to + 10 s
            H = 60.0 * int(W[2:]); w = bb0[bb0.bucket <= r.t0 + 10]
            if len(w):
                wt = w.volume.values * np.power(0.5, (r.t0 + 10 - w.bucket.values) / H)
                ref = float((wt * w.vwap.values).sum() / wt.sum())
            else: ref = np.nan
            o[f'stale{W}'] = not (len(w) and w.bucket.values[-1] >= r.t0 - 1800)     # no print in the 30 min before + 10 s
        if isinstance(W, str) and W.startswith('sw'):                             # the decayed VWAP, and no ref stop when STALE
            H = 60.0 * int(W[2:]); w = bb0[bb0.bucket <= r.t0 + 10]
            fresh = len(w) and w.bucket.values[-1] >= r.t0 - 1800
            if fresh:
                wt = w.volume.values * np.power(0.5, (r.t0 + 10 - w.bucket.values) / H)
                ref = float((wt * w.vwap.values).sum() / wt.sum())
            else: ref = np.nan
            arm_at = r.t0 + 10
            arm_at = r.t0 + 10
        W = Wn if W not in ('10fb', '10first') and not str(W).startswith(('pre', 'ew', 'sw')) else W
        arm = arm_at
        after = b[b.bucket > r.t_in].reset_index(drop=True)
        if r.book == 'offering':
            lvl = np.where(after.bucket > arm, np.minimum(1.10 * r.H2, 1.25 * ref if ref == ref else np.inf), 1.10 * r.H2)
        else:
            lvl = np.where(after.bucket > arm, 1.40 * ref if ref == ref else np.inf, np.inf)
        hit = np.flatnonzero(after.vwap.values > lvl)
        if len(hit):
            i = hit[0]; c = after.vwap.values[min(i + 1, len(after) - 1)] * 1.01; o[f'W{W}'] = (r.px - c) * r.q - r.fee
        else: o[f'W{W}'] = r.ib
    rows.append(o)
R = pd.DataFrame(rows)
print('# §36j follow-up — the live multiples on a VWAP reference (release → + W) instead of the + 10 s print\n')
print('| book | stop | $ total | PF (w/o 3) | worst | changed | B / N |'); print('|---|---|---|---|---|---|---|')
R.to_parquet('data/news/stop_maker/vwapref_stop.parquet', index=False)
for bk, x in R.groupby('book'):
    for c, nm in (('no_stop', 'none'), ('live', 'LIVE: ref10 = the + 10 s print'), ('W10', 'ref = VWAP release → + 10 s (no print: no ref stop)'),
                  ('W10fb', 'ref = VWAP release → + 10 s (no print: P0, the last before the release)'),
                  ('W10first', 'ref = VWAP release → + 10 s (no print: the 10 s from the first print after the release)'),
                  ('Wpre5', 'ref = VWAP release − 5 min → + 10 s'), ('Wpre10', 'ref = VWAP release − 10 min → + 10 s'), ('Wpre30', 'ref = VWAP release − 30 min → + 10 s'),
                  ('Wew5', 'ref = time-decayed VWAP from 04:00 to + 10 s, half-life 5 min'), ('Wew10', '… half-life 10 min'), ('Wew30', '… half-life 30 min'),
                  ('Wsw10', 'decayed VWAP, half-life 10 min; no print in the 30 min before + 10 s: no ref stop'), ('Wsw30', '… half-life 30 min, the same staleness rule'), ('W30', 'ref = VWAP → + 30 s'), ('W60', 'ref = VWAP → + 60 s')):
        s = x[c].sort_values(ascending=False); e = ' / '.join(f'{pf(y[c]):.2f}' for _, y in x.groupby('era') if len(y) > 5)
        print(f'| {bk} | {nm} | {x[c].sum():,.0f} | {pf(x[c]):.2f} ({pf(s.iloc[3:]):.2f}) | {x[c].min():,.0f} | {int((x[c] != x.no_stop).sum())} | {e} |')
