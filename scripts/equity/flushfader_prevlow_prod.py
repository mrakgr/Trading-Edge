#!/usr/bin/env python3
r"""S49ar follow-up 5 (user 2026-12-11: "Good idea, let's do this"): the z10 × BELOW-YESTERDAY'S-LOW veto on the PRODUCTION
book, with the full controls (memory: three controls before a feature; iso-trip control for stacked features).

The book: the V2-49 production reference book with the live retail gate (data/flushfaderv2/retail_gate_book.parquet,
rshare ≥ 0.153: 28,614 trips 2020-01 → 2026-08-21) — the rules and the exit the Oms trades; r = ret_exit + the reference's
maker credit (2 × \$0.001 / entry price), sr = r × the A3 multiplier (sized), eq = 15 × Σ sr (% of equity, V2-26's metric).
z10 recomputed on THIS book (flushfader_open_z.day_stats: the 1 s price at the signal vs the volume-weighted mean / std of
09:30 → 09:40, causal); dist = p_signal × n_D / (yesterday's low × n) − 1 (daily_adjusted, causal).

Controls: (1) the year table with n; (2) ISO-TRIP — z10 alone tightened to the candidate's trip count; (3) the random-removal
null (1,000 draws); (4) TIME — corr with the signal time, and the veto inside time-of-day buckets; (5) leave-one-out — the
flagged trips' worst names per year.

    cd research && python3 scripts/equity/flushfader_prevlow_prod.py > data/equity/flushfader_prevlow_prod.md 2> logs/flushfader_prevlow_prod.log
"""
import os, sys
from concurrent.futures import ProcessPoolExecutor
import duckdb, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flushfader_open_z import day_stats, TAPE

ZOUT = 'data/equity/flushfader_open_z_prod.parquet'


def pf(x):
    x = np.asarray(x, float); w = x[x > 0].sum(); l = -x[x < 0].sum()
    return np.inf if l == 0 else w / l


def main():
    B = pd.read_parquet('data/flushfaderv2/retail_gate_book.parquet')
    B = B[B.rshare >= 0.153].reset_index(drop=True)
    B['key'] = np.arange(len(B))
    if os.path.exists(ZOUT):
        Z = pd.read_parquet(ZOUT)
    else:
        B2 = B[B.trade_date.map(lambda d: os.path.exists(f'{TAPE}/{d}.parquet'))]
        jobs = [(d, g[['key', 'symbol', 'signal_sec']].copy()) for d, g in B2.groupby('trade_date')]
        out = []
        with ProcessPoolExecutor(6) as ex:
            for i, r in enumerate(ex.map(day_stats, jobs, chunksize=4)):
                out.append(r)
                if (i + 1) % 200 == 0: print(f'  {i + 1}/{len(jobs)} days', file=sys.stderr, flush=True)
        Z = pd.concat(out, ignore_index=True); Z.to_parquet(ZOUT, index=False)
    T = B.merge(Z[['key', 'p_sig', 'z10']], on='key', how='left')
    con = duckdb.connect('data/trading.db', read_only=True); con.execute("set memory_limit='4GB'")
    con.register('k', T[['symbol']].drop_duplicates())
    D = con.execute("""select ticker as symbol, cast(date as varchar) as trade_date, n,
                              lag(low * n) over (partition by ticker order by date) as low1
                       from daily_adjusted where ticker in (select symbol from k)""").df()
    T = T.merge(D, on=['symbol', 'trade_date'], how='left')
    T['dist'] = T.p_sig * T.n / T.low1 - 1
    print(f'{len(T):,} trips; z10 known {T.z10.notna().mean():.1%}, dist known {T.dist.notna().mean():.1%}', file=sys.stderr)
    T = T[T.z10.notna() & T.dist.notna()].reset_index(drop=True)
    T['year'] = T.trade_date.str[:4]
    N = len(T)
    base = dict(pf=pf(T.r), spf=pf(T.sr), eq=15 * T.sr.sum(), mean=T.r.mean() * 1e4)

    print('# FlushFader — the z10 × below-yesterday\'s-low veto on the PRODUCTION book (V2-49 + the retail gate)\n')
    print(f'{N:,} trips 2020-01 → {T.trade_date.max()} with z10 and dist; PF {base["pf"]:.3f}, sized PF {base["spf"]:.3f}, '
          f'eq {base["eq"]:.0f} % (15 × Σ sized r), mean {base["mean"]:.1f} bp.\n')

    V = {'z10 ≤ −15': T.z10 <= -15,
         'z10 ≤ −15 & dist < −10 %': (T.z10 <= -15) & (T.dist < -0.1),
         'z10 ≤ −15 & dist < −20 %': (T.z10 <= -15) & (T.dist < -0.2),
         'z10 ≤ −10 & dist < −20 %': (T.z10 <= -10) & (T.dist < -0.2),
         'dist < −30 %': T.dist < -0.3}
    rng = np.random.default_rng(20261211)
    rows = []
    for nm, m in V.items():
        k = int(m.sum()); kept = T[~m]
        ctl = np.array([pf(np.delete(T.r.values, rng.choice(N, k, replace=False))) for _ in range(1000)])
        sctl = np.array([pf(np.delete(T.sr.values, rng.choice(N, k, replace=False))) for _ in range(300)])
        rows.append(dict(veto=nm, n=k, pct=k / N * 100, pf_flagged=pf(T.r[m]), mean_flagged_bp=T.r[m].mean() * 1e4,
                         pf_kept=pf(kept.r), spf_kept=pf(kept.sr), d_eq=-15 * T.sr[m].sum(),
                         rand_pctile=(ctl < pf(kept.r)).mean() * 100, rand_pctile_sized=(sctl < pf(kept.sr)).mean() * 100))
    print('## 1. The vetoes (d_eq = the change in % of equity from removing the flagged trips; rand = the kept PF\'s percentile among 1,000 random removals of the same n)\n')
    print(pd.DataFrame(rows).round(3).to_markdown(index=False), '\n')

    print('## 2. The YEAR table — flagged trips per year (n, PF, sized Σ)\n')
    yr = []
    for nm, m in V.items():
        for y, g in T.groupby('year'):
            f = g[m[g.index]]
            yr.append(dict(veto=nm, year=y, n=len(f), pf=pf(f.r), sized_sum=f.sr.sum(), pf_year=pf(g.r)))
    Y = pd.DataFrame(yr)
    print(Y.pivot(index='veto', columns='year', values='n').to_markdown(), '\n')
    print(Y.pivot(index='veto', columns='year', values='pf').round(2).to_markdown(), '\n')
    print(Y.pivot(index='veto', columns='year', values='sized_sum').round(2).to_markdown(), '\n')

    print('## 3. ISO-TRIP — z10 alone tightened to each combined veto\'s trip count\n')
    zs = np.sort(T.z10.values)
    iso = []
    for nm in ['z10 ≤ −15 & dist < −10 %', 'z10 ≤ −15 & dist < −20 %', 'z10 ≤ −10 & dist < −20 %']:
        m = V[nm]; k = int(m.sum()); thr = zs[k - 1]; mz = T.z10 <= thr
        dl = np.sort(T.dist.values)[k - 1]; md = T.dist <= dl
        for lbl, mm in ((nm, m), (f'z10 ≤ {thr:.2f} (same n)', mz), (f'dist ≤ {dl:.3f} (same n)', md)):
            iso.append(dict(veto=lbl, n=int(mm.sum()), pf_flagged=pf(T.r[mm]), mean_flagged_bp=T.r[mm].mean() * 1e4,
                            pf_kept=pf(T.r[~mm]), spf_kept=pf(T.sr[~mm]), d_eq=-15 * T.sr[mm].sum(),
                            years_flagged_pf_below_1=int((T[mm].groupby('year').r.apply(pf) < 1).sum())))
    print(pd.DataFrame(iso).round(3).to_markdown(index=False), '\n')

    print('## 4. TIME — correlation with the signal time, and the combined veto inside time-of-day buckets\n')
    print(f'corr(z10, signal_sec) {np.corrcoef(T.z10, T.signal_sec)[0, 1]:.3f}; corr(dist, signal_sec) {np.corrcoef(T.dist.clip(-1, 1), T.signal_sec)[0, 1]:.3f}\n')
    tb = pd.cut(T.signal_sec, [0, 36000, 39600, 46800, 86400], labels=['< 10:00', '10:00-11:00', '11:00-13:00', '≥ 13:00'])
    m = V['z10 ≤ −15 & dist < −10 %']
    tt = T.groupby(tb, observed=True).apply(lambda g: pd.Series(dict(n=len(g), flagged=int(m[g.index].sum()), pf_flagged=pf(g.r[m[g.index]]),
                                                                    pf_rest=pf(g.r[~m[g.index]]))), include_groups=False)
    print(tt.round(3).to_markdown(), '\n')

    print('## 5. LEAVE-ONE-OUT — z10 ≤ −15 & dist < −10 %: per year the flagged PF without its worst trip, and the worst names\n')
    F = T[m]
    lo = []
    for y, g in F.groupby('year'):
        g2 = g.drop(g.r.idxmin())
        w = g.nsmallest(3, 'r')
        lo.append(dict(year=y, n=len(g), pf=pf(g.r), pf_ex_worst=pf(g2.r), worst=', '.join(f'{a} {b} {c * 100:.0f}%' for a, b, c in zip(w.symbol, w.trade_date, w.r)),
                       tickers=g.symbol.nunique()))
    print(pd.DataFrame(lo).round(3).to_markdown(index=False), '\n')
    T.to_parquet('data/equity/flushfader_prevlow_prod.parquet', index=False)


if __name__ == '__main__':
    main()
