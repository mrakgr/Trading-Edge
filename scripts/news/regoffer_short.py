#!/usr/bin/env python3
r"""§28h: THE SLOW REGISTERED-OFFERING SHORT (user 2026-12-11: "A slow short on registered offerings: enter at the next
open, hold to day five, with fills and IBKR borrow costs. Let's do this first.") — §28g found registered offerings beat a
no-offering run-up baseline (60.8 %, every year); this puts fills on it.

The book: every deal of `offering_deals_runup_2024_26.parquet` (edgar_offerings_2024_26.py: IPOs, splits on the signal
day, unit mismatches and no_offering out) whose securities are REGISTERED / freely tradable (the v3 label).
  · ENTRY day E = the signal's day if the signal is before 09:30 ET (premarket / overnight), else the next trading day
    (EDGAR's receipt = acceptance + 30 s, as §28c) — the signal is always known before E's open;
  · ENTRY fill = the \$5k VWAP from 09:30:00 on E (the 1 s tape, raw prices); EXIT = the \$5k VWAP from 09:30:00 on E + h
    trading days, h ∈ {1, 3, 5} (5 = the headline: five overnight holds). Less than \$5k in the first 30 min: the VWAP of
    what traded (never a scratch: a scratch on thin flow is a lookahead), flagged `thin`;
  · a split executed in (E, E + h] → no trade (the raw prices are not comparable); no tape on E + h → NaN (counted);
  · ONE trade per ticker at a time (a deal while the ticker's earlier trade is still held is skipped, h = 5);
  · ret_h = 1 − exit / entry (the short's return, before borrow); IBKR borrow after (borrow_check.py --system file).

    cd research && python3 scripts/news/regoffer_short.py > logs/news_regoffer_short.log 2>&1
"""
import glob, os, sys
import duckdb, numpy as np, pandas as pd

TAPE, RTH0, FILL, WIN = 'data/intraday_1s_slim', 34200, 5000.0, 1800
HOLDS = (1, 3, 5)


def main():
    D = pd.read_parquet('data/news/edgar_llm/offering_deals_runup_2024_26.parquet')
    D = D[D.reg == 'registered'].copy()
    days = sorted(os.path.basename(f)[:10] for f in glob.glob(f'{TAPE}/*.parquet'))
    pos = {d: i for i, d in enumerate(days)}
    D = D[D.day.isin(pos)].copy()
    D['ei'] = [pos[d] + (0 if t0 < RTH0 else 1) for d, t0 in zip(D.day, D.t0)]
    D = D[D.ei + max(HOLDS) < len(days)].copy()
    D['entry_day'] = [days[i] for i in D.ei]
    for h in HOLDS: D[f'exit_day_{h}'] = [days[i + h] for i in D.ei]
    # one trade per ticker at a time (the 5-day hold)
    D = D.sort_values(['ticker', 'entry_day', 'sig_et'])
    keep, last_exit = [], {}
    for r in D.itertuples():
        ok = r.entry_day > last_exit.get(r.ticker, '')
        keep.append(ok)
        if ok: last_exit[r.ticker] = r.exit_day_5
    D = D[keep].reset_index(drop=True)
    sp = pd.read_csv('data/splits.csv', usecols=['ticker', 'execution_date'])
    spl = sp.groupby('ticker').execution_date.apply(sorted).to_dict()
    D['split_in_hold'] = [any(e < x <= x5 for x in spl.get(t, [])) for t, e, x5 in zip(D.ticker, D.entry_day, D.exit_day_5)]

    # the fills: per tape day, the tickers that need an open fill there
    need = {}
    for c in ['entry_day'] + [f'exit_day_{h}' for h in HOLDS]:
        for t, d in zip(D.ticker, D[c]): need.setdefault(d, set()).add(t)
    con = duckdb.connect(); con.execute("set memory_limit='3GB'; set threads=6")
    fills = {}
    for n, (d, ts) in enumerate(sorted(need.items())):
        con.register('w', pd.DataFrame(dict(ticker=sorted(ts))))
        b = con.execute(f"""select ticker, bucket, vwap, volume from read_parquet('{TAPE}/{d}.parquet') join w using (ticker)
                            where bucket >= {RTH0} and bucket < {RTH0 + WIN} and volume > 0 order by ticker, bucket""").df()
        con.unregister('w')
        for t, g in b.groupby('ticker', sort=False):
            dv = (g.vwap * g.volume).values; cdv = np.cumsum(dv); cv = np.cumsum(g.volume.values)
            k = int(np.searchsorted(cdv, FILL, 'left'))
            if k < len(g):
                # the last bar is taken in part: up to $5k
                part = (FILL - (cdv[k - 1] if k else 0.0)) / dv[k]
                v = (cv[k - 1] if k else 0.0) + part * g.volume.values[k]
                fills[(d, t)] = (FILL / v, int(g.bucket.values[k]) - RTH0, False)
            else:
                fills[(d, t)] = (cdv[-1] / cv[-1], WIN, True)
        if n % 50 == 0: print(f'{n}/{len(need)} days', file=sys.stderr, flush=True)

    def fx(d, t, j):
        f = fills.get((d, t)); return f[j] if f else np.nan
    D['entry_px'] = [fx(d, t, 0) for d, t in zip(D.entry_day, D.ticker)]
    D['entry_sec'] = [fx(d, t, 1) for d, t in zip(D.entry_day, D.ticker)]
    D['thin'] = [bool(fx(d, t, 2)) if (d, t) in fills else np.nan for d, t in zip(D.entry_day, D.ticker)]
    for h in HOLDS:
        D[f'exit_px_{h}'] = [fx(d, t, 0) for d, t in zip(D[f'exit_day_{h}'], D.ticker)]
        D[f'ret_{h}'] = 1 - D[f'exit_px_{h}'] / D.entry_px
        D.loc[D.split_in_hold, f'ret_{h}'] = np.nan
    D['gap_entry'] = D.entry_px / D.p_0 - 1       # the open vs the last print before the signal
    D.to_parquet('data/news/edgar_llm/regoffer_short_trades.parquet', index=False)
    print(f'{len(D)} trades; split in the hold {int(D.split_in_hold.sum())}; no entry fill {int(D.entry_px.isna().sum())}; '
          f'thin entries {int((D.thin == True).sum())}; no exit (5) {int((D.entry_px.notna() & D.exit_px_5.isna()).sum())}', file=sys.stderr)


if __name__ == '__main__':
    main()
