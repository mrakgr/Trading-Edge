#!/usr/bin/env python3
r"""§34c — the death-spiral short book with the borrow FEE PATH, a FEE STOP, and a realistic ENTRY (user 2026-12-11: "test …
with the fee tracked over the whole hold. We might also want to close out the trade if it rises above a certain threshold";
earlier: "a realistic entry (the next open after the filing)"). Events: §34b's 642 (floating convertibles + toxic-warrant
offerings). Daily IBKR borrow series (IBorrowDesk, the cached windows of borrow_check.py: data/borrow_ibkr/{daily,free} +
the SpringFlyer cache; all windows of a symbol merged, the last known fee carried forward past a window's end — coverage
reported). Per short (\$5k):
  entry   'close'  the first close after the acceptance (§33-34) | 'open'  the next regular open after the acceptance
          (the same day's open if accepted before 09:30 ET)
  borrow  'entry'  the entry fee × calendar days / 360 × \$5k (§34b) | 'path'  Σ over the hold's days of that day's fee ×
          calendar days to the next trading day / 360 × the short's market value that day
  stop    cover at the close of the first day the fee exceeds FEE_STOP (%/yr) — or (recall) the shares available fall to 0
  hold    cover at the close +20 / +60 trading days after the entry day
IBKR commissions as taker both sides. Universe: borrowable (≥ \$5k available before the entry), the entry fee ≤ 50 %, one short
per name at a time.
    cd research && python3 scripts/news/edgar_deathspiral_path.py > data/news/edgar_llm/deathspiral_path.md 2> logs/news_deathspiral_path.log
"""
import glob, gzip, json, os, re, sys
sys.argv = sys.argv[:1]
import duckdb, numpy as np, pandas as pd
exec(open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0])     # side_fee(), pf()
V, YRS = 5000.0, 2.87
FLOOR = pd.Timestamp('2015-07-13')


def load_series():
    paid = {}
    for p in glob.glob('data/borrow_ibkr/daily/*.json.gz') + glob.glob('data/equity/springflyer/borrow/daily/*.json.gz'):
        d = json.load(gzip.open(p, 'rt'))
        for sym, v in (d.get('data') or {}).items():
            for x in (v or {}).get('observations') or []:
                paid.setdefault(sym.upper(), {})[x['date']] = (x['fee']['close'], x['available']['close'])
    free = {}
    for p in glob.glob('data/borrow_ibkr/free/*.json.gz') + glob.glob('data/equity/springflyer/borrow/free/*.json.gz'):
        t = os.path.basename(p)[:-8]; d = json.load(gzip.open(p, 'rt'))
        for x in d.get('daily') or []:
            free.setdefault(t.upper(), {})[x['date'][:10]] = (x['fee'], x['available'])
    return paid, free


def prices():
    q = """select ticker, regexp_extract(filename, '(\\d{4}-\\d{2}-\\d{2})', 1) as day, open_px, close_px from read_parquet('%s/stats/*.parquet', filename = true)"""
    s = pd.concat([duckdb.sql(q % 'data/news/pilot').df().assign(src=1), duckdb.sql(q % 'data/news/pr_study').df().assign(src=0)])
    return s.sort_values('src').drop_duplicates(['ticker', 'day']).drop(columns='src')


def main():
    C = pd.read_parquet('data/news/edgar_llm/convertible_events.parquet'); C = C[C.kind == 'floating'].assign(family='floating convertible')
    W = pd.read_parquet('data/news/edgar_llm/offering_drift_events.parquet'); W = W[W.toxic].assign(family='toxic warrants')
    E = pd.concat([C[['ticker', 'acc', 'entry_day', 'family']], W[['ticker', 'acc', 'entry_day', 'family']]], ignore_index=True)
    S = pd.concat([pd.read_parquet(f'data/borrow_ibkr/signals_file_{n}.parquet') for n in ('convertible_signals', 'toxicwarrant_signals')])
    S['entry_day'] = pd.to_datetime(S.date).dt.strftime('%Y-%m-%d')
    E = E.merge(S[['ticker', 'entry_day', 'status', 'avail_known', 'fee', 'req', 'how', 'px']].drop_duplicates(['ticker', 'entry_day']), on=['ticker', 'entry_day'], how='left')
    E = E[(E.status == 'ok') & (E.avail_known * E.px >= 5000) & (E.fee <= 50)].reset_index(drop=True)
    paid, free = load_series()
    Px = prices(); days = sorted(Px.day.unique()); pos = {d: i for i, d in enumerate(days)}
    O = Px.pivot(index='day', columns='ticker', values='open_px'); Cl = Px.pivot(index='day', columns='ticker', values='close_px')
    sp = pd.read_csv('data/splits.csv', usecols=['ticker', 'execution_date', 'split_ratio']).query('split_ratio > 0')
    spl = {t: g.sort_values('execution_date')[['execution_date', 'split_ratio']].values for t, g in sp.groupby('ticker')}
    caldays = np.diff(pd.to_datetime(days).values).astype('timedelta64[D]').astype(int).tolist() + [1]
    rows = []
    for r in E.itertuples():
        ser = (free if str(r.how).startswith('free') else paid).get(str(r.req).upper(), {})
        if r.ticker not in Cl.columns: continue
        a = r.acc; d = a.strftime('%Y-%m-%d')
        i_close = pos[d] if (a.hour < 16 and d in pos) else int(np.searchsorted(days, d, side='right'))
        pre_open = a.hour < 9 or (a.hour == 9 and a.minute < 30)
        i_open = pos[d] if (pre_open and d in pos) else int(np.searchsorted(days, d, side='right'))
        for entry, i0 in (('close', i_close), ('open', i_open)):
            if i0 >= len(days): continue
            p0 = Cl.at[days[i0], r.ticker] if entry == 'close' else O.at[days[i0], r.ticker]
            if not (p0 > 0): continue
            for h in (20, 60):
                if i0 + h >= len(days): continue
                mult, fee_last, avail_last, covered, path_cost = 1.0, r.fee, np.nan, 0, 0.0
                res = {}
                stop_hit = {s: None for s in (100, 150, 200, 'recall')}
                for k in range(0, h + 1):
                    dd = days[i0 + k]
                    for x, rr in spl.get(r.ticker, []):
                        if x == dd and k > 0: mult *= rr
                    pc = Cl.at[dd, r.ticker]
                    if not (pc > 0): continue
                    val = V * pc * mult / p0
                    f = ser.get(dd)
                    if f is not None and f[0] is not None:
                        fee_last = f[0]; covered += 1
                        avail_last = f[1]
                    path_cost += fee_last / 100 * caldays[i0 + k] / 360 * val
                    for s in (100, 150, 200):
                        if stop_hit[s] is None and fee_last > s and k > 0: stop_hit[s] = (k, val, path_cost)
                    if stop_hit['recall'] is None and k > 0 and avail_last == 0: stop_hit['recall'] = (k, val, path_cost)
                    if k == h: res['end'] = (k, val, path_cost)
                if 'end' not in res: continue
                q = V / p0
                def net(k, val, pcost, fee_model):
                    cost = pcost if fee_model == 'path' else r.fee / 100 * (k * 1.45) / 360 * V
                    fees = side_fee(pd.Series([q]), pd.Series([V]), pd.Series([q]), pd.Series([0.0]), pd.Series([p0])).iloc[0] + \
                           side_fee(pd.Series([q]), pd.Series([max(val, 1)]), pd.Series([q]), pd.Series([0.0]), pd.Series([max(val, 1) / q])).iloc[0] + 0.0000206 * V
                    return V - val - cost - fees
                base = dict(ticker=r.ticker, family=r.family, entry=entry, h=h, i0=i0, year=days[i0][:4], fee0=r.fee, cover=covered / (h + 1))
                k, val, pc_ = res['end']
                rows.append(dict(base, rule='hold, entry fee', pnl=net(k, val, pc_, 'entry')))
                rows.append(dict(base, rule='hold, fee path', pnl=net(k, val, pc_, 'path')))
                for s in (100, 150, 200, 'recall'):
                    k2, v2, c2 = stop_hit[s] or res['end']
                    rows.append(dict(base, rule=f'fee path, stop {s}' + ('' if s == 'recall' else ' %'), pnl=net(k2, v2, c2, 'path'), stopped=stop_hit[s] is not None))
    R = pd.DataFrame(rows)
    R = R.sort_values(['entry', 'h', 'rule', 'ticker', 'i0'])
    keep = []
    for (en, h, ru), g in R.groupby(['entry', 'h', 'rule'], sort=False):                       # one short per name at a time
        last = {}
        for idx, x in zip(g.index, g.itertuples()):
            ok = x.ticker not in last or x.i0 >= last[x.ticker] + h
            keep.append((idx, ok))
            if ok: last[x.ticker] = x.i0
    R['one'] = pd.Series(dict(keep))
    R = R[R.one]
    R.to_parquet('data/news/edgar_llm/deathspiral_path.parquet', index=False)

    def summ(g):
        n = g.pnl; s = n.sort_values(ascending=False)
        return pd.Series(dict(trades=len(n), usd_per_year=n.sum() / YRS, mean_pct=n.mean() / V * 100, PF=pf(n), PF_wo3=pf(s.iloc[3:]),
                              win=(n > 0).mean() * 100, worst_pct=n.min() / V * 100, stopped=g.stopped.mean() * 100 if 'stopped' in g and g.stopped.notna().any() else np.nan,
                              fee_cover=g.cover.mean() * 100))
    print('# §34c — the death-spiral short: fee path, fee stops, next-open entry (borrowable, entry fee ≤ 50 %, \\$5k, one per name)\n')
    print(f'{len(E)} borrowable events with the entry fee ≤ 50 %.\n')
    for h in (20, 60):
        print(f'## hold {h} trading days\n')
        print(R[R.h == h].groupby(['entry', 'rule']).apply(summ, include_groups=False).round(2).to_markdown(), '\n')
        print(f'### by year (entry open, fee path, no stop / stop 150 %)\n')
        for ru in ('hold, fee path', 'fee path, stop 150 %'):
            print(f'- {ru}\n'); print(R[(R.h == h) & (R.entry == 'open') & (R.rule == ru)].groupby('year').apply(summ, include_groups=False).round(2).to_markdown(), '\n')
        print(f'### by family (entry open, fee path, stop 150 %)\n')
        print(R[(R.h == h) & (R.entry == 'open') & (R.rule == 'fee path, stop 150 %')].groupby('family').apply(summ, include_groups=False).round(2).to_markdown(), '\n')


if __name__ == '__main__':
    main()
