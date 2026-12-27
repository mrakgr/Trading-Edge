#!/usr/bin/env python3
r"""§49bt — DAWNFADER at the ACCOUNT level (2026-12-27, user: "Run the account-level simulation on the DawnFader book").
Will IBKR's maintenance margin liquidate the account on a DawnFader spike?

The book: §49bp's legs (one position per ticker, ≤ 9 legs, entries 04:00–07:00, BUSTED DAYS KEPT and flagged), with the \$1 floor (entry ≥ \$1).
Each leg is sized at the SAME fraction f of the whole account, E, at the start of the day: the worst case, every leg at the 2 % cap. All terms are linear in f,
so the run is done at f = 1 and scaled.

For every second from the first entry to the last exit, the consumption of the account is:
  C(t) = ( −realized P&L − open P&L + Σ_open n · req(p) ) / E,
  p      = the leg's 1 s VWAP, carried forward (a stand-in for IBKR's mark: the last trade clipped into the quote);
  req(p) = IBKR's Reg T short maintenance per share: 0.30 p above \$16.67; \$5 from \$5 to \$16.67; p (100 %) from \$2.50 to \$5; \$2.50 at \$2.50 and below;
           a HOUSE scenario h uses max(req(p), h · p) (IBKR: house margin "can be up to 500 %").
C > 1 means the account (DawnFader's positions alone, nothing else held) is in a maintenance deficit, and IBKR liquidates.
Exits: the leg's stopped cover (§49bf's capped cover; tx180, realized = y180), else the 13:00 time exit (decided §49br; the V30·BAR exit is left out, the
conservative side). After 13:00 nothing is open.
Reported per day: the peak C, the peak in the premarket (before 09:30) and in regular hours, and C at 09:30 (IBKR's default: it schedules U.S. stock
liquidations near the open).
    cd research && python3 scripts/news/dawnfader_account.py build > logs/news_dawnfader_account.log 2>&1
    cd research && python3 scripts/news/dawnfader_account.py report > data/news/ah_spikers/dawnfader_account.md 2> logs/news_dawnfader_account_report.log"""
import sys, time
from multiprocessing import Pool
import duckdb, numpy as np, pandas as pd
OUT = 'data/news/ah_spikers/dawnfader_account.parquet'
HS = (0.0, 1.0, 2.0, 3.0, 5.0)                     # the house scenarios: 0 = the plain table
T_END, OPEN = 46800, 34200

def req(p, h):
    r = np.where(p > 16.67, 0.30 * p, np.where(p >= 5.0, 5.0, np.where(p > 2.5, p, 2.5)))
    return np.maximum(r, h * p)

def job(arg):
    d1, G = arg
    con = duckdb.connect(); con.execute("SET memory_limit='1500MB'"); con.execute("SET threads=2")
    T = con.execute(f"""SELECT ticker, bucket, vwap FROM read_parquet('data/intraday_1s_slim/{d1}.parquet') WHERE ticker IN (SELECT unnest(?)) AND volume > 0
                        AND vwap > 0 AND bucket >= 14400 AND bucket <= {T_END} ORDER BY ticker, bucket""", [sorted(G.ticker.unique())]).df()
    con.close()
    t0 = int(G.t_in.min()); grid = np.arange(t0, T_END + 1); N = len(grid)
    pnl = np.zeros(N); mmr = {h: np.zeros(N) for h in HS}; nopen = np.zeros(N, int)
    for r in G.itertuples():
        n = 1.0 / r.e180                                            # shares for a notional of 1 (× f × E)
        stopped = r.tx180 >= 0 and r.tx180 < T_END
        t_x = int(r.tx180) if stopped else T_END
        x = T[T.ticker == r.ticker]; s, p = x.bucket.to_numpy(), x.vwap.to_numpy(float)
        a, b = int(r.t_in) - t0, t_x - t0
        # the carried-forward 1 s VWAP over the grid (the entry price until the first print after it)
        idx = np.searchsorted(s, grid[a:b + 1], side='right') - 1
        pp = np.where((idx >= 0) & (s[np.clip(idx, 0, None)] >= r.t_in), p[np.clip(idx, 0, None)], r.e180)
        pnl[a:b + 1] += n * (r.e180 - pp)                          # a short's open P&L
        for h in HS: mmr[h][a:b + 1] += n * req(pp, h)
        nopen[a:b + 1] += 1
        real = r.y180 / 100 if stopped else (r.e180 - pp[-1]) / r.e180
        pnl[b + 1:] += real                                         # realized after the exit
    pre = grid < OPEN; k930 = OPEN - t0
    rows = []
    for h in HS:
        C = -pnl + mmr[h]
        i = int(np.argmax(C))
        rows.append(dict(day1=d1, h=h, c_max=C[i], t_max=int(grid[i]), open_at_max=int(nopen[i]),
                         c_pre=C[pre].max() if pre.any() else np.nan, c_rth=C[~pre].max() if (~pre).any() else np.nan,
                         c_930=C[k930] if 0 <= k930 < N else np.nan, loss_max=(-pnl).max(), mmr_max=mmr[h].max(), legs=len(G),
                         max_open=int(nopen.max()), busted=bool(G.busted.any()), day_pnl=pnl[-1]))
    return rows

if __name__ == '__main__' and sys.argv[1:2] == ['build']:
    t0 = time.time()
    B = pd.read_parquet('data/news/ah_spikers/dawnfader_mae.parquet')
    B = B[(B.e180 >= 1.0) & B.y180.notna()].copy()
    print(f'{len(B):,} legs ≥ \\$1 on {B.day1.nunique():,} days ({B.busted.sum()} legs on busted days)', flush=True)
    R = []
    with Pool(3) as pl:
        for i, res in enumerate(pl.imap_unordered(job, list(B.groupby('day1')), chunksize=4)):
            R += res
            if i % 200 == 0: print(f'  {i} days, {time.time() - t0:.0f}s', flush=True)
    pd.DataFrame(R).to_parquet(OUT, index=False); print(f'wrote {len(R):,} rows, {time.time() - t0:.0f}s')

if __name__ == '__main__' and sys.argv[1:2] == ['report']:
    R = pd.read_parquet(OUT); R['yr'] = R.day1.str[:4].astype(int)
    days = R[R.h == 0]; yrs = days.yr.max() - days.yr.min() + 1; nd = len(days)
    hm = lambda s: f'{s // 3600:02d}:{s % 3600 // 60:02d}'
    print(f'# §49bt DawnFader at the account level\n\n{nd:,} trading days with a leg, {days.day1.min()} → {days.day1.max()} ({yrs} years); '
          f'{days.legs.sum():,} legs ≥ \\$1; {days.busted.sum()} busted days kept. Every leg at the same fraction f of the whole account. '
          f'C = (realized loss + open loss + maintenance of the open legs) ÷ the account at the day\'s start: **C > 100 % = a maintenance deficit (DawnFader '
          f'alone)**. Mark = the 1 s VWAP.\n')
    print(f'Concurrency: open legs at once, p50 {days.max_open.median():.0f}, p90 {days.max_open.quantile(.9):.0f}, max {days.max_open.max()}.\n')
    for f in (0.02, 0.05):
        print(f'## f = {f:.0%} a leg\n')
        print('| house rate | p50 peak C | p99 | worst day | days C > 50 % | > 75 % | > 100 % (liquidation) | of which the peak is premarket | C at 09:30 > 100 % |\n'
              '|---|---|---|---|---|---|---|---|---|')
        for h in HS:
            x = R[R.h == h]; C = f * x.c_max; liq = C > 1
            print(f'| {"table" if h == 0 else f"≥ {h:.0%}"} | {100 * C.median():.1f} % | {100 * C.quantile(.99):.1f} % | {100 * C.max():.0f} % | '
                  f'{(C > .5).sum()} | {(C > .75).sum()} | **{liq.sum()}** ({liq.sum() / yrs:.2f}/yr) | {(liq & (x.t_max < 34200)).sum()} | {(f * x.c_930 > 1).sum()} |')
        print()
    print('## The 20 worst days (plain table, f = 2 %)\n')
    W = R[R.h == 0].sort_values('c_max', ascending=False).head(20).copy()
    for c in ('c_max', 'c_pre', 'c_rth', 'c_930', 'loss_max', 'mmr_max', 'day_pnl'): W[c] = (2 * W[c]).round(1)       # × f = 2 % → % of the account
    W['t_max'] = W.t_max.map(hm)
    W = W.rename(columns={'c_max': 'peak C %', 'c_pre': 'pre-09:30 %', 'c_rth': 'RTH %', 'c_930': 'at 09:30 %', 'loss_max': 'max loss %', 'mmr_max': 'max maint %',
                          'day_pnl': 'day P&L %', 't_max': 'at', 'open_at_max': 'open'})
    print(W[['day1', 'busted', 'legs', 'open', 'at', 'peak C %', 'pre-09:30 %', 'RTH %', 'at 09:30 %', 'max loss %', 'max maint %', 'day P&L %']].to_markdown(index=False))
    print('\n## Headroom: the largest f with no deficit on any day (DawnFader alone), and without the busted days\n\n| house rate | all days | busted days removed |\n|---|---|---|')
    for h in HS:
        x = R[R.h == h]; nb = x[~x.busted]
        print(f'| {"table" if h == 0 else f"≥ {h:.0%}"} | {100 / x.c_max.max():.2f} % | {100 / nb.c_max.max():.2f} % |')
