#!/usr/bin/env python3
r"""§34f — the death-spiral short: STOPS against the squeeze tail, and SHORTING THE SQUEEZE itself (user 2026-12-11: "Let's
try stops. But … we might be better off waiting for them to happen and then short into the squeeze itself."). Events: §34c's
642 (floating convertibles + toxic-warrant offerings). Daily closes / opens (the daily stats), split-adjusted; the IBKR fee
path from the cached IBorrowDesk series (edgar_deathspiral_path.load_series); IBKR commissions as taker; \$5k a short.
  A  BASE + STOPS: short at the next open after the filing (borrowable ≥ \$5k and fee ≤ 50 % on the entry day), hold 20
     trading days; a stop covers at the first CLOSE ≥ entry × (1 + s), s = 30 / 50 / 100 %, or ≥ entry × (1 + k σ), σ = the
     daily close-to-close vol of the 20 days before the entry, k = 3 / 5.
  B  SHORT THE SQUEEZE: from that same next-open reference price P, the first close within 20 trading days ≥ P × (1 + q),
     q = 30 / 50 / 100 %; short at the NEXT open if borrowable that day (≥ \$5k, fee ≤ 50 %); hold 20 trading days; no stop.
One short per name at a time (per rule).
    cd research && python3 scripts/news/edgar_deathspiral_squeeze.py > data/news/edgar_llm/deathspiral_squeeze.md 2> logs/news_deathspiral_squeeze.log
    cd research && python3 scripts/news/edgar_deathspiral_squeeze.py --q 0.6,0.8,1.0,1.5 --window 40 --tag _q > data/news/edgar_llm/deathspiral_squeeze_q.md   # §34h
"""
import os, sys
ARGV = sys.argv[1:]; sys.argv = sys.argv[:1]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
exec(open('scripts/news/pr_book_ibkr_fees.py').read().split('rows = []')[0])     # side_fee(), pf()
from edgar_deathspiral_path import load_series, prices
V, YRS, H = 5000.0, 2.87, 20
# §34h (user: "What if we shorted these squeezes at 80% or higher instead of 30%?"): --q 0.6,0.8,1.0,1.5 --window 40 --tag _q
QS = [float(x) for x in (ARGV[ARGV.index('--q') + 1] if '--q' in ARGV else '0.3,0.5,1.0').split(',')]
WIN = int(ARGV[ARGV.index('--window') + 1]) if '--window' in ARGV else 20
TAG = ARGV[ARGV.index('--tag') + 1] if '--tag' in ARGV else ''
# §34i (user: "try relaxing the fee limit"): --feemax for the squeeze short (B) only; the entry fee and the reason are kept
FEEMAX = float(ARGV[ARGV.index('--feemax') + 1]) if '--feemax' in ARGV else 50.0


def main():
    C = pd.read_parquet('data/news/edgar_llm/convertible_events.parquet'); C = C[C.kind == 'floating'].assign(family='floating convertible')
    W = pd.read_parquet('data/news/edgar_llm/offering_drift_events.parquet'); W = W[W.toxic].assign(family='toxic warrants')
    E = pd.concat([C[['ticker', 'acc', 'entry_day', 'family']], W[['ticker', 'acc', 'entry_day', 'family']]], ignore_index=True)
    S = pd.concat([pd.read_parquet(f'data/borrow_ibkr/signals_file_{n}.parquet') for n in ('convertible_signals', 'toxicwarrant_signals')])
    S['entry_day'] = pd.to_datetime(S.date).dt.strftime('%Y-%m-%d')
    E = E.merge(S[['ticker', 'entry_day', 'req', 'how']].drop_duplicates(['ticker', 'entry_day']), on=['ticker', 'entry_day'], how='left')
    paid, free = load_series()
    Px = prices(); days = sorted(Px.day.unique()); pos = {d: i for i, d in enumerate(days)}
    O = Px.pivot(index='day', columns='ticker', values='open_px'); Cl = Px.pivot(index='day', columns='ticker', values='close_px')
    sp = pd.read_csv('data/splits.csv', usecols=['ticker', 'execution_date', 'split_ratio']).query('split_ratio > 0')
    spl = {t: g.sort_values('execution_date')[['execution_date', 'split_ratio']].values for t, g in sp.groupby('ticker')}
    caldays = np.diff(pd.to_datetime(days).values).astype('timedelta64[D]').astype(int).tolist() + [1]

    def fee_at(ser, d, last):
        f = ser.get(d)
        return (f[0], f[1]) if f is not None and f[0] is not None else last

    def adjpath(t, i0, n):
        """closes days i0..i0+n in the price units of day i0 (split-adjusted forward)."""
        m, out = 1.0, []
        for k in range(n + 1):
            if i0 + k >= len(days): break
            d = days[i0 + k]
            for x, r in spl.get(t, []):
                if x == d and k > 0: m *= r
            c = Cl.at[d, t] if t in Cl.columns else np.nan
            out.append(c * m if c == c else np.nan)
        return np.array(out)

    def short(t, ser, i0, p0, stop=None):
        """short \$5k at p0 (an open of day i0); hold H days or a close-stop; returns (pnl, stopped)."""
        q = V / p0; path = adjpath(t, i0, H)
        if len(path) < H + 1 or np.isnan(path[-1]): return None
        last = (np.nan, np.nan); cost = 0.0; k_end = H
        for k in range(H + 1):
            last = fee_at(ser, days[i0 + k], last)
            if path[k] != path[k]: continue
            val = q * path[k]
            if last[0] == last[0]: cost += last[0] / 100 * caldays[i0 + k] / 360 * val
            if stop is not None and k > 0 and path[k] >= stop: k_end = k; break
        xv = max(q * path[k_end], 1.0)
        fees = side_fee(pd.Series([q]), pd.Series([V]), pd.Series([q]), pd.Series([0.0]), pd.Series([p0])).iloc[0] + \
               side_fee(pd.Series([q]), pd.Series([xv]), pd.Series([q]), pd.Series([0.0]), pd.Series([xv / q])).iloc[0] + 0.0000206 * V
        return V - xv - cost - fees, k_end < H

    rows = []
    for r in E.itertuples():
        if r.ticker not in Cl.columns: continue
        ser = (free if str(r.how).startswith('free') else paid).get(str(r.req).upper(), {})
        a = r.acc; d = a.strftime('%Y-%m-%d')
        pre_open = a.hour < 9 or (a.hour == 9 and a.minute < 30)
        i0 = pos[d] if (pre_open and d in pos) else int(np.searchsorted(days, d, side='right'))
        if i0 + WIN + H + 1 >= len(days): continue
        p0 = O.at[days[i0], r.ticker]
        if not (p0 > 0): continue
        f0 = fee_at(ser, days[i0], fee_at(ser, days[i0 - 1], (np.nan, np.nan)))
        base = dict(ticker=r.ticker, family=r.family, year=days[i0][:4])
        hist = adjpath(r.ticker, max(i0 - 21, 0), 21)[:-1]
        sig = np.nanstd(np.diff(np.log(hist[hist > 0]))) if np.sum(hist > 0) > 5 else np.nan
        if f0[0] == f0[0] and f0[0] <= 50 and f0[1] == f0[1] and f0[1] * p0 >= 5000:      # A: borrowable at the entry
            for nm, stop in [('A no stop', None), ('A stop +30 %', p0 * 1.3), ('A stop +50 %', p0 * 1.5), ('A stop +100 %', p0 * 2.0),
                             ('A stop 3σ', p0 * (1 + 3 * sig) if sig == sig else None), ('A stop 5σ', p0 * (1 + 5 * sig) if sig == sig else None)]:
                o = short(r.ticker, ser, i0, p0, stop)
                if o: rows.append(dict(base, rule=nm, i_in=i0, pnl=o[0], stopped=o[1], sigma=sig))
        path = adjpath(r.ticker, i0, WIN)                                                   # B: wait for the squeeze
        for qq in QS:
            hit = next((k for k in range(1, len(path)) if path[k] == path[k] and path[k] >= p0 * (1 + qq)), None)
            if hit is None or i0 + hit + 1 + H >= len(days): continue
            j = i0 + hit + 1
            pj = O.at[days[j], r.ticker]
            if not (pj > 0): continue
            fj = fee_at(ser, days[j], fee_at(ser, days[j - 1], (np.nan, np.nan)))
            why = ('no fee data' if fj[0] != fj[0] else 'under $5k available' if not (fj[1] == fj[1] and fj[1] * pj >= 5000)
                   else f'fee > {FEEMAX:g} %' if fj[0] > FEEMAX else None)
            if why:
                rows.append(dict(base, rule=f'B squeeze +{qq:.0%} — NOT borrowable', i_in=j, pnl=np.nan, stopped=False, fee_in=fj[0], why=why)); continue
            o = short(r.ticker, ser, j, pj)
            if o: rows.append(dict(base, rule=f'B squeeze +{qq:.0%}', i_in=j, pnl=o[0], stopped=False, fee_in=fj[0]))
    R = pd.DataFrame(rows).sort_values(['rule', 'ticker', 'i_in'])
    keep = []
    for ru, g in R.groupby('rule', sort=False):
        last = {}
        for idx, x in zip(g.index, g.itertuples()):
            ok = x.ticker not in last or x.i_in >= last[x.ticker] + H
            keep.append((idx, ok))
            if ok: last[x.ticker] = x.i_in
    R = R[pd.Series(dict(keep))]
    R.to_parquet(f'data/news/edgar_llm/deathspiral_squeeze{TAG}.parquet', index=False)

    def summ(g):
        n = g.pnl.dropna(); s = n.sort_values(ascending=False)
        return pd.Series(dict(trades=len(n), usd_per_year=n.sum() / YRS, mean_pct=n.mean() / V * 100, PF=pf(n), PF_wo3=pf(s.iloc[3:]),
                              win=(n > 0).mean() * 100, worst_pct=n.min() / V * 100, worst5_usd=n.nsmallest(5).sum(), stopped=g.stopped.mean() * 100))
    print('# §34f — the death-spiral short: stops vs the squeeze tail, and shorting the squeeze (next open, 20 d, path fee, \\$5k)\n')
    for fam in ('floating convertible', 'toxic warrants', None):
        G = R if fam is None else R[R.family == fam]
        print(f'## {fam or "both families"}\n'); print(G.groupby('rule').apply(summ, include_groups=False).round(2).to_markdown(), '\n')
    print('## by year — A no stop / A stop 5σ / B squeeze +50 % (both families)\n')
    for ru in ('A no stop', 'A stop 5σ', f'B squeeze +{QS[1]:.0%}'):
        print(f'- {ru}\n'); print(R[R.rule == ru].groupby('year').apply(summ, include_groups=False).round(2).to_markdown(), '\n')


if __name__ == '__main__':
    main()
