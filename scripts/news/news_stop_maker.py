#!/usr/bin/env python3
r"""§36h — the news shorts' STOP covered by the MAKER RATCHET (user 2026-12-15: "Not sure whether I want the NewsTake to be the
stop cover. I only want the NewsTake for entries in the fast-breaking news trades, for stop exits we could just use the ratchet
maker orders with a 3s step." → the OMS's NewsStop policy). §36c / §36f modelled every stop cover as a TAKER: the next 1 s bar's
vwap × 1.01. This re-prices the stopped trades with the live cover instead.

The books: the reverse-split short (stops_all_books.py's) and the deep-discount offering short (eff ≤ −30 %,
offering_short_stop.py's), both eras, SSR-aware entries, \$5k, IBKR fees, the 30-min hold. The LIVE stop rule
(Engine/NewsSystem.fs): ref10 = the last 1 s vwap at or before the release second + 10 s;
  reverse split   above 1.40 × ref10, from release + 10 s
  offering        above 1.10 × H2 from the entry (H2 = the high known at the entry); from release + 10 s above min(1.10 × H2,
                  1.25 × ref10)
walked on the 1 s tape from the entry to release + 1,800 s (the hold's end). The cover starts at the stop's bar:
  taker  the next bar's vwap × 1.01 (§36c's model, for reference)
  maker  pr_fill_sim --side long at the stop second: the live NBBO step, a tick above max(ours, the bid) every 3 s, never past
         the ask − 1 tick, NO ceiling (--ceils 100000bp), queue model; alive 30 min (--life 1800). What is still short then is
         covered at the ask (marked at the 1 s vwap × 1.01). The same sim's `take` (the ask, no ceiling) = a realistic taker.
    cd research && python3 scripts/news/news_stop_maker.py build > logs/news_stop_maker_build.log 2>&1
    python3 -u scripts/news/pr_fill_sim.py --side long --types all --events data/news/stop_maker/cover_events.parquet \
        --cache data/news/stop_maker/fill --out data/news/stop_maker/sim.parquet --delays 0 --life 1800 --post 1900 \
        --ceils 100000bp > logs/news_stop_maker_sim.log 2>&1
    python3 scripts/news/news_stop_maker.py report > data/news/stop_maker/report.md 2> logs/news_stop_maker_report.log
"""
import io, contextlib, os, sys
MYCMD = sys.argv[1]; sys.argv = sys.argv[:1]
import duckdb, numpy as np, pandas as pd

D = 'data/news/stop_maker'
os.makedirs(D, exist_ok=True)


def preamble(path):
    g = {}
    with contextlib.redirect_stdout(io.StringIO()):
        exec(open(path).read().split('con = duckdb.connect()')[0], g)
    return g


def books():
    o = preamble('scripts/news/offering_short_stop.py')['R'].assign(book='offering')
    rs = preamble('scripts/news/stops_all_books.py')['B']['reverse-split short'].assign(book='reverse split')
    cols = ['book', 'ticker', 'day', 't0', 't_in', 'px', 'q', 'fee', 'ib', 'era']
    T = pd.concat([o[cols], rs[cols]], ignore_index=True)
    T['tid'] = T.book.str[:2] + ':' + T.ticker + ':' + T.day + ':' + T.t0.astype(int).astype(str)
    return T


if MYCMD == 'build':
    T = books(); con = duckdb.connect(); rows = []
    for r in T.itertuples():
        b = con.execute(f"select bucket, vwap from read_parquet('data/intraday_1s_slim/{r.day}.parquet') where ticker = '{r.ticker}' "
                        f"and bucket >= 14400 and bucket <= {r.t0 + 1800} and volume > 0 order by bucket").df()
        t_ref = int(r.t0) + 10                                     # the release second (t0 is whole seconds) + 10 s
        w = b[b.bucket <= t_ref].vwap; ref10 = w.iloc[-1] if len(w) else np.nan
        pre = b[b.bucket < r.t0].vwap; rel = b[(b.bucket >= r.t0) & (b.bucket <= r.t_in)].vwap
        H2 = max([x for x in (pre.max() if len(pre) else None, rel.max() if len(rel) else None, r.px) if x is not None])
        after = b[b.bucket > r.t_in]
        if r.book == 'offering':
            lvl = np.where(after.bucket > t_ref, np.minimum(1.10 * H2, 1.25 * ref10 if ref10 == ref10 else np.inf), 1.10 * H2)
        else:
            lvl = np.where(after.bucket > t_ref, 1.40 * ref10 if ref10 == ref10 else np.inf, np.inf)
        hit = np.flatnonzero(after.vwap.values > lvl)
        o = dict(tid=r.tid, ref10=ref10, H2=H2, t_stop=np.nan, taker_px=np.nan, stop_lvl=np.nan)
        if len(hit):
            i = hit[0]; o['t_stop'] = int(after.bucket.values[i]); o['stop_lvl'] = float(lvl[i])
            o['taker_px'] = after.vwap.values[min(i + 1, len(after) - 1)] * 1.01
            m = b[b.bucket <= o['t_stop'] + 1800].vwap        # the 30-min mark of the cover (an unfilled rest is taken then)
            o['mark30'] = (m.iloc[-1] if len(m) else np.nan) * 1.01
        rows.append(o)
    Z = T.merge(pd.DataFrame(rows), on='tid')
    Z.to_parquet(f'{D}/stops.parquet', index=False)
    s = Z[Z.t_stop.notna()]
    E = pd.DataFrame(dict(id=s.tid, ticker=s.ticker, day=s.day, t0=s.t_stop.astype(int), sess='rth', event='news_stop',
                          adv20_prior=np.nan, f_5=np.nan, f_1800=np.nan, w_5=np.nan))
    E.to_parquet(f'{D}/cover_events.parquet', index=False)
    print(f'{len(Z)} trades ({Z.book.value_counts().to_dict()}); stopped {len(s)} ({s.book.value_counts().to_dict()})')
    sys.exit()

# ---- report
def pf(x):
    x = np.asarray(x, float); l = -x[x < 0].sum()
    return x[x > 0].sum() / l if l > 0 else np.inf


Z = pd.read_parquet(f'{D}/stops.parquet')
S = pd.read_parquet(f'{D}/sim.parquet').drop_duplicates('id').set_index('id')
MK, TK = 'step 3s|100000bp', 'take|100000bp'


def cover_pl(r, rule):
    """the stopped short's P&L with the cover by `rule`: its filled share at its average, the rest at the 30-min mark"""
    if r.tid not in S.index: return np.nan, np.nan, np.nan
    x = S.loc[r.tid]; n = x.n if x.n == x.n else np.nan
    f = min(1.0, (x['q_' + rule] / n)) if n and x['q_' + rule] == x['q_' + rule] else 0.0
    px = x['px_' + rule] if f > 0 else np.nan
    avg = (f * px + (1 - f) * r.mark30) if f > 0 else r.mark30
    return (r.px - avg) * r.q - r.fee, f, x['t_' + rule]


rows = []
for r in Z.itertuples():
    o = dict(tid=r.tid, book=r.book, era=r.era, day=r.day, ticker=r.ticker, no_stop=r.ib, stopped=r.t_stop == r.t_stop)
    if o['stopped']:
        o['taker_model'] = (r.px - r.taker_px) * r.q - r.fee
        o['take_sim'], o['take_fill'], o['take_t'] = cover_pl(r, TK)
        o['maker'], o['maker_fill'], o['maker_t'] = cover_pl(r, MK)
        o['entry'] = r.px; o['stop_lvl'] = r.stop_lvl; o['taker_px'] = r.taker_px; o['mark30'] = r.mark30
    else:
        o['taker_model'] = o['take_sim'] = o['maker'] = r.ib
    rows.append(o)
R = pd.DataFrame(rows)
print('# §36h The news shorts\' stop covered by the 3 s maker ratchet (NewsStop) vs a taker\n')
print('Both eras, \\$5k, IBKR fees, 30-min hold; the live stop rule (1.40 × ref10 / min(1.10 × H2, 1.25 × ref10)). Unstopped trades are '
      'identical in every column. A maker cover still unfilled 30 min after the stop is covered at the 1 s vwap × 1.01 then.\n')
print('| book | trades | stopped | no stop | stop, taker (next bar × 1.01) | stop, taker (sim: the ask) | stop, 3 s maker (NewsStop) |')
print('|---|---|---|---|---|---|---|')
for bk, g in R.groupby('book'):
    cell = lambda c: f"\\${g[c].sum():,.0f} · PF {pf(g[c]):.2f} · worst {g[c].min():,.0f}"
    print(f"| {bk} | {len(g)} | {int(g.stopped.sum())} | {cell('no_stop')} | {cell('taker_model')} | {cell('take_sim')} | {cell('maker')} |")
st = R[R.stopped]
print(f"\n## The {len(st)} stopped trades\n")
print(st[['book', 'era', 'day', 'ticker', 'no_stop', 'taker_model', 'take_sim', 'maker', 'maker_fill', 'maker_t', 'entry', 'stop_lvl', 'taker_px', 'mark30']]
      .round(3).sort_values('maker').to_markdown(index=False))
print(f"\nMaker cover: fully filled {int((st.maker_fill >= 0.999).sum())} of {len(st)}; median time to its last fill "
      f"{st.maker_t.median():.0f} s; the stopped trades' sum: taker model \\${st.taker_model.sum():,.0f}, sim taker \\${st.take_sim.sum():,.0f}, "
      f"maker \\${st.maker.sum():,.0f}, no stop \\${st.no_stop.sum():,.0f}.")
