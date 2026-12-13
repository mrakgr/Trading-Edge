#!/usr/bin/env python3
r"""News — the Rule 201 (SSR) state at a short's signal, from the 1 s tape (2026-11-29, user: "do the join against the
daily prices"). Per event (ticker, day, signal second):
  prior_close   the last 1 s VWAP at or before 16:00 of the previous tape day (≈ the official close)
  ssr_today     a REGULAR-HOURS second today (09:30-16:00) up to the signal with VWAP ≤ 0.9 × prior_close
  ssr_carried   the same on the PREVIOUS day's regular hours vs its own prior close (SSR lasts the rest of the day and the
                whole next day, extended hours included)
⚠ 2026-12-14 fix: Rule 201 can only be TRIGGERED during regular trading hours (SEC Rule 201 FAQ); once triggered it
applies at all times a national best bid is disseminated, pre-market and after-hours included. Before the fix this
counted every print from 04:00 (and the previous day's after-hours) as a trigger, so many PREMARKET shorts were
marked SSR when they were not — conservative (they were forced onto the maker peg instead of hitting the bid).
SSR on ⇒ a short sale must be priced above the national best bid: hitting the bid is not allowed, a maker sell is.
1 s VWAPs understate the second's low a little, so `ssr_today` misses a few marginal triggers.
    python3 scripts/news/pr_ssr_state.py <events.parquet with id, ticker, day, t0> <out.parquet>
"""
import glob, os, sys
import duckdb, numpy as np, pandas as pd

TAPE = 'data/intraday_1s_slim'


def main(inp, out, delay=3):
    ev = pd.read_parquet(inp)[['id', 'ticker', 'day', 't0']].drop_duplicates('id')
    days = sorted(os.path.basename(f)[:10] for f in glob.glob(f'{TAPE}/*.parquet'))
    prev = dict(zip(days[1:], days[:-1]))
    rows = []
    con = duckdb.connect(); con.execute("SET memory_limit='3GB'")
    for d, g in ev.groupby('day'):
        p1 = prev.get(d); p2 = prev.get(p1) if p1 else None
        tk = "', '".join(sorted(g.ticker.unique()))
        def q(day, sql):
            f = f'{TAPE}/{day}.parquet'
            return con.execute(sql.format(f=f, tk=tk)).df() if day and os.path.exists(f) else pd.DataFrame(columns=['ticker'])
        c1 = q(p1, "select ticker, arg_max(vwap, bucket) pclose from read_parquet('{f}') where ticker in ('{tk}') and bucket <= 57600 and volume > 0 group by 1")
        c2 = q(p2, "select ticker, arg_max(vwap, bucket) pclose from read_parquet('{f}') where ticker in ('{tk}') and bucket <= 57600 and volume > 0 group by 1")
        lo1 = q(p1, "select ticker, min(vwap) lo from read_parquet('{f}') where ticker in ('{tk}') and volume > 0 and bucket between 34200 and 57600 group by 1")
        today = q(d, "select ticker, bucket, vwap from read_parquet('{f}') where ticker in ('{tk}') and volume > 0 and bucket between 34200 and 57600")
        C1 = dict(zip(c1.ticker, c1["pclose"])) if len(c1) else {}; C2 = dict(zip(c2.ticker, c2["pclose"])) if len(c2) else {}
        L1 = dict(zip(lo1.ticker, lo1.lo)) if len(lo1) else {}
        for r in g.itertuples():
            pc = C1.get(r.ticker, np.nan)
            t = today[(today.ticker == r.ticker) & (today.bucket <= r.t0 + delay)] if len(today) else today
            lo = t.vwap.min() if len(t) else np.nan
            carried = bool(L1.get(r.ticker, np.inf) <= 0.9 * C2.get(r.ticker, np.nan)) if r.ticker in C2 else False
            rows.append(dict(id=r.id, prior_close=pc, low_to_signal=lo, ssr_today=bool(lo <= 0.9 * pc) if pc == pc and lo == lo else False,
                             ssr_carried=carried))
    S = pd.DataFrame(rows); S['ssr'] = S.ssr_today | S.ssr_carried
    S.to_parquet(out, index=False)
    print(f'{len(S)} events: prior close found {S.prior_close.notna().mean():.0%}; SSR at the signal {S.ssr.mean():.1%} '
          f'(today {S.ssr_today.mean():.1%}, carried {S.ssr_carried.mean():.1%})')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
