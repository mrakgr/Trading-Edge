#!/usr/bin/env python3
r"""Bankruptcy and delisting filings as SHORT setups — a first look (user 2026-12-01).

Events: the EDGAR 8-Ks of the tape pilot (edgar_tape_pilot.py → data/news/pilot/events, 2024-01 → 2026-11) with
item 1.03 (bankruptcy or receivership) → BK, or item 3.01 (notice of delisting / failure to satisfy a listing rule /
transfer of listing) without 1.03 → DL. One event per ticker × day (the first filing).

Outcomes, all as the SHORT's return (+ = the short made money), no fill model yet (prices, not fills):
  intraday, from the tape around the acceptance time t0: entry p_5 (the last price 5 s after t0) → +1 / +5 / +30 /
  +60 min;  `pre` = the move into the filing, p_0 / p_m3600 − 1 (not a return we could take).
  days, from daily_adjusted (CAUSAL n: reverse splits — common in this population — do not fake a move): entry = D's
  close (t0 before 16:00) or D+1's close (after hours / overnight) → +1 / +5 / +20 trading days. ERA BREAKS: a gap
  > 20 calendar days or a ≥ 8× jump that holds 5 days = the old equity ended (reorganized equity under the same
  ticker: WW, WOLF, OPI, VRM 2025 read as −8,000% shorts before this); the short covers at the old equity's last close
  (`cut`), as it does when the ticker simply ends (`gone`: delisted to OTC) — conservative, a cancelled equity is ~0.
CONTROL: the same ticker, the same horizons, from the close 30 trading days BEFORE the event day (no filing then) —
these are distressed names; a short on any of them may drift in the money, the event must beat that.

    cd research && python3 scripts/news/bk_delist_study.py > data/news/pr_study/bk_delist.md 2> logs/news_bk_delist.log
"""
import duckdb, numpy as np, pandas as pd

con = duckdb.connect(); con.execute("set memory_limit='4GB'")
E = con.execute("""select ticker, day, t0, overnight, items, form, accept_et, p_m3600, p_0, p_5, p_60, p_300, p_1800, p_3600,
                          dv_m3600_m300 + dv_m300_m60 + dv_m60_0 as dv_pre1h
                   from read_parquet('data/news/pilot/events/*.parquet', union_by_name=true)
                   where form like '8-K%' and (items like '%1.03%' or items like '%3.01%') and ticker is not null""").df()
E['kind'] = np.where(E['items'].str.contains('1.03', regex=False), 'BK', 'DL')
E = E.sort_values(['ticker', 'day', 't0']).drop_duplicates(['ticker', 'day']).reset_index(drop=True)
E['day'] = pd.to_datetime(E.day)
E['sess'] = np.select([E.overnight, E.t0 < 34200, E.t0 < 57600], ['overnight', 'pre', 'rth'], 'post')

tick = sorted(E.ticker.unique())
db = duckdb.connect('data/trading.db', read_only=True)
db.execute("set memory_limit='4GB'")
D = db.execute(f"""select ticker, date, close, n, volume from daily_adjusted
                   where date >= '2023-10-01' and ticker in ({','.join("'" + t + "'" for t in tick)})
                   order by ticker, date""").df()
D['date'] = pd.to_datetime(D.date); D['pn'] = D.close * D.n
D['dv'] = D.close * D.volume
D['adv20_prior'] = D.groupby('ticker').dv.transform(lambda s: s.shift(1).rolling(20, min_periods=10).mean())
last_day = D.date.max()
G = {}
for t, g in D.groupby('ticker'):
    g = g.reset_index(drop=True)
    # ERA BREAKS — the old equity ends: a gap > 20 calendar days (delisted, back later as a new listing: WW 2025) or a
    # jump ≥ 8× that holds 5 days (the reorganized equity under the same ticker the next day: WOLF 2025-09-29).
    br = np.zeros(len(g), bool)
    gap = g.date.diff().dt.days.values
    pn = g.pn.values
    for j in range(1, len(g)):
        if gap[j] > 20 or (pn[j] / pn[j - 1] >= 8 and pn[j:j + 5].min() / pn[j - 1] >= 5): br[j] = True
    g['era'] = br.cumsum()
    g['era_end'] = g.groupby('era').date.transform('max')
    g['era_last'] = g.groupby('era').cumcount(ascending=False) == 0
    G[t] = g

H = (1, 5, 20)


def outcome(g, i0, h):
    """The short's return from close i0 to close i0 + h within i0's era; if the era (the old equity) ends first and the
    ticker did not just run out of data, the short covers at the era's LAST close (conservative: a cancelled equity is
    worth ~0). Returns (ret, flag) with flag '' | 'cut' (era break) | 'gone' (no later rows at all)."""
    e = g.era[i0]; last = g.index[(g.era == e)][-1]
    j = i0 + h
    if j <= last: return -(g.pn[j] / g.pn[i0] - 1), ''
    if last < len(g) - 1: return -(g.pn[last] / g.pn[i0] - 1), 'cut'
    if g.date[last] < last_day: return -(g.pn[last] / g.pn[i0] - 1), 'gone'
    return np.nan, ''


rows = []
for r in E.itertuples():
    g = G.get(r.ticker)
    rec = dict(ticker=r.ticker, day=r.day, kind=r.kind, sess=r.sess, pre=r.p_0 / r.p_m3600 - 1 if r.p_m3600 else np.nan,
               **{f'i{x}': -(getattr(r, f'p_{x}') / r.p_5 - 1) if r.p_5 else np.nan for x in (60, 300, 1800, 3600)})
    if g is not None:
        k = g.index[g.date >= r.day]
        if len(k):
            i0 = k[0] + (0 if (g.date[k[0]] == r.day and r.sess in ('pre', 'rth')) else (1 if g.date[k[0]] == r.day else 0))
            if i0 < len(g):
                rec.update(px=g.close[i0], adv=g.adv20_prior[i0], entry_date=g.date[i0])
                for h in H:
                    rec[f'd{h}'], fl = outcome(g, i0, h)
                    rec[f'flag{h}'] = fl
                c0 = i0 - 30                                   # the control: 30 trading days earlier, same era
                if c0 >= 0 and g.era[c0] == g.era[i0]:
                    for h in H:
                        if c0 + h < i0: rec[f'c{h}'] = -(g.pn[c0 + h] / g.pn[c0] - 1)
    rows.append(rec)
R = pd.DataFrame(rows)
for h in H: R[f'flag{h}'] = R[f'flag{h}'].fillna('')


def pf(x):
    x = x.dropna(); w = x[x > 0].sum(); l = -x[x < 0].sum(); return w / l if l > 0 else np.inf


def stats(x):
    x = x.dropna()
    if len(x) == 0: return dict(n=0)
    c = x.clip(-0.5, 0.5)
    return dict(n=len(x), mean=f'{x.mean() * 100:+.1f}%', median=f'{x.median() * 100:+.1f}%', win=f'{(x > 0).mean() * 100:.0f}%',
                PF=round(pf(x), 2), PF_clip50=round(pf(c), 2))


def table(sub, cols, labels):
    return pd.DataFrame([dict(horizon=lab, **stats(sub[c])) for c, lab in zip(cols, labels) if c in sub]).to_markdown(index=False)


print('# Bankruptcy (8-K 1.03) and delisting (8-K 3.01) filings as SHORTS — first look (prices, no fills)\n')
print(f'{len(R):,} events (one per ticker × day), {R.day.min():%Y-%m-%d} → {R.day.max():%Y-%m-%d}; daily data to {last_day:%Y-%m-%d}. '
      'Returns are the SHORT\'s (+ = the short made money). PF_clip50 = each return clipped to ±50%.\n')
print(pd.crosstab(R.kind, R.sess, margins=True).to_markdown(), '\n')
for kind, lab in (('BK', 'BANKRUPTCY (1.03)'), ('DL', 'DELISTING / LISTING-RULE NOTICE (3.01)')):
    S = R[R.kind == kind]
    print(f'## {lab}: {len(S)} events, {S.ticker.nunique()} tickers\n')
    print('The move INTO the filing (the hour before t0; not tradeable): median '
          f'{S.pre.median() * 100:+.1f}%, mean {S.pre.mean() * 100:+.1f}% (n {S.pre.notna().sum()}).\n')
    print('### Intraday, short at p_5 (5 s after the acceptance time)\n')
    print(table(S, ['i60', 'i300', 'i1800', 'i3600'], ['+1 min', '+5 min', '+30 min', '+60 min']), '\n')
    print('### Days: short at the first close after the filing\n')
    print(table(S, ['d1', 'd5', 'd20'], ['+1 day', '+5 days', '+20 days']), '\n')
    print('Covered at the old equity\'s last close (the series broke — reorganized equity under the same ticker — or '
          'ended: delisted): ' + ', '.join(f'+{h} d: cut {(S[f"flag{h}"] == "cut").sum()} / gone {(S[f"flag{h}"] == "gone").sum()}' for h in H) + '\n')
    print('### Days, WITHOUT the covered-at-last-close events (only stocks still trading at the horizon)\n')
    print(table(S.assign(**{f'x{h}': S[f'd{h}'].where(S[f'flag{h}'] == '') for h in H}), ['x1', 'x5', 'x20'], ['+1 day', '+5 days', '+20 days']), '\n')
    print('### CONTROL: the same tickers, 30 trading days before the event\n')
    print(table(S, ['c1', 'c5', 'c20'], ['+1 day', '+5 days', '+20 days']), '\n')
    print('### +5 days by price, liquidity, session, half\n')
    S = S.assign(pxb=pd.cut(S.px, [0, 1, 5, 1e9], labels=['< $1', '$1-5', '≥ $5']),
                 advb=pd.cut(S.adv, [0, 1e5, 1e6, 1e12], labels=['ADV < $100k', '$100k-1M', '≥ $1M']),
                 half=np.where(S.day < '2025-06-01', '2024-01 → 2025-05', '2025-06 → 2026-11'))
    for col in ('pxb', 'advb', 'sess', 'half'):
        print(pd.DataFrame([dict(bucket=str(b), **{f'+5 d {k}': v for k, v in stats(g.d5).items()},
                                 **{f'ctrl {k}': v for k, v in stats(g.c5).items() if k in ('mean', 'PF_clip50')})
                            for b, g in S.groupby(col, observed=True)]).to_markdown(index=False), '\n')
R.to_parquet('data/news/pr_study/bk_delist_events.parquet', index=False)
