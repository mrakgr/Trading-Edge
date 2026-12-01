#!/usr/bin/env python3
r"""The bankruptcy / delisting release SHORTS × IBKR borrow (user 2026-12-01: "let's check the borrows").

Events: pr_bk_delist.py's fillable shorts (entry \$5k within 60 s) — SUSPENSION / DELISTING DECIDED, DEFICIENCY NOTICE,
BANKRUPTCY (by the 8-K, by keywords). Borrow: IBorrowDesk v2, the cache of borrow_fetch.py (data/news/borrow/daily +
intraday) topped up for the tickers it lacks — daily 2025-12-01 → 2026-11-27 (1 unit a symbol), intraday 15-min windows
from 2026-07-17 (1 unit a symbol that returns data). The state BEFORE each release and BORROWABLE (≥ the shares of a \$5k
short) by pr_borrow_join.py's own rules (imported: one copy of the logic). Requests are sequential, ≥ 2 s apart (the
11-30 IP block came from a burst). The key: --cred (KEY=…), never printed.

    cd research && python3 scripts/news/pr_bk_delist_borrow.py --plan
    cd research && python3 scripts/news/pr_bk_delist_borrow.py > data/news/pr_study/pr_bk_delist_borrow.md 2> logs/news_pr_bk_delist_borrow.log
"""
import argparse, gzip, json, os, sys, time
sys.path.insert(0, 'scripts/news')
import numpy as np, pandas as pd
import borrow_fetch as BF                     # get(): the paced, retrying IBorrowDesk GET
import pr_borrow_join as J                    # daily(), intraday(), state(), parse_avail()

ap = argparse.ArgumentParser()
ap.add_argument('--plan', action='store_true')
ap.add_argument('--cred', default='~/.config/iborrowdesk-2/credentials')
ap.add_argument('--max-units', type=int, default=400)
a, _ = ap.parse_known_args()
sys.argv = sys.argv[:1]                       # borrow_fetch parses its own argv at import time — already done above

KINDS = ['DL suspension / delisting decided', 'DL deficiency notice', 'BK bankruptcy (by the 8-K)', 'BK bankruptcy (keywords)']
X = pd.read_parquet('data/news/pr_study/pr_bk_delist_events.parquet')
X = X[X.kind.isin(KINDS) & X.f_5.notna() & (X.w_5 <= 60)].copy()
X['day'] = X.day.astype(str)

D, I = J.daily(), J.intraday()
have_d = set(D.ticker); need_d = sorted(set(X.ticker) - have_d)
W = BF.windows('2026-07-17', '2026-11-27')
need_i = []
for ws, we in W:
    nxt = (pd.Timestamp(we) + pd.Timedelta(days=1)).strftime('%Y-%m-%d')
    s = X[((X.day >= ws) & (X.day <= we)) | (X.day == nxt)]
    have = set(I[(I.dt >= ws) & (I.dt <= pd.Timestamp(we) + pd.Timedelta(days=1))].ticker)
    t = sorted(set(s.ticker) - have)
    if t: need_i.append((ws, we, t))
print(f'{len(X)} fillable short events, {X.ticker.nunique()} tickers; daily cached {X.ticker.nunique() - len(need_d)}, to fetch {len(need_d)}; '
      f'intraday to fetch {sum(len(x[2]) for x in need_i)} symbol-windows in {len(need_i)} windows', file=sys.stderr)
if a.plan: sys.exit(0)

k = [l.split('=', 1)[1].strip() for l in open(os.path.expanduser(a.cred)) if l.startswith('KEY=')][0]
u = BF.get('usage', {}, k); left0 = sum(b['remaining'] for b in u['buckets']); print('units left before:', left0, file=sys.stderr, flush=True)
billed = 0
reqs = [('daily', f'bkdl_{i:02d}', need_d[i * 100:(i + 1) * 100]) for i in range((len(need_d) + 99) // 100)]
reqs += [('intraday', f'bkdl_{ws}_{i:02d}', (ws, we, t[i * 100:(i + 1) * 100])) for ws, we, t in need_i for i in range((len(t) + 99) // 100)]
for kind, name, arg in reqs:
    path = f'data/news/borrow/{kind}/{name}.json.gz'
    if os.path.exists(path): continue
    if billed >= a.max_units: print('unit cap reached', file=sys.stderr); break
    time.sleep(2)
    d = BF.get('daily/borrow', dict(symbols=','.join(arg), start='2025-12-01', end='2026-11-27'), k) if kind == 'daily' else \
        BF.get('intraday/borrow', dict(symbols=','.join(arg[2]), start=arg[0], end=arg[1]), k)
    with gzip.open(path + '.tmp', 'wt') as f: json.dump(d, f)
    os.replace(path + '.tmp', path)
    b = (d.get('meta') or {}).get('units_billed', 0) or 0; billed += b
    print(f'{kind} {name}: {len(d.get("data") or {})} series, billed {b}', file=sys.stderr, flush=True)
u = BF.get('usage', {}, k); print('units left after:', sum(b['remaining'] for b in u['buckets']), f'(billed {billed})', file=sys.stderr, flush=True)

D, I = J.daily(), J.intraday()
m = J.state(X, D, I)
m['avail'] = m.avail.map(J.parse_avail).astype(float)
m['borrowable'] = m.avail >= 5000 / m.f_5


def pf(x):
    x = x.dropna(); w = x[x > 0].sum(); l = -x[x < 0].sum(); return round(w / l, 2) if l > 0 else np.inf


def st(x):
    x = x.dropna(); return f'n {len(x)}, mean {x.mean() * 100:+.1f}%, median {x.median() * 100:+.1f}%, PF {pf(x)}' if len(x) else 'n 0'


print('# Bankruptcy / delisting release shorts × IBKR borrow\n')
print(f'{len(m)} fillable shorts; borrow state from {m.bsrc.value_counts().to_dict()}. BORROWABLE = IBKR available ≥ the '
      'shares of a \\$5k short, in the last snapshot before the release.\n')
for kd, g in m.groupby('kind'):
    b = g[g.borrowable]; nb = g[~g.borrowable & g.avail.notna()]; nd = g[g.avail.isna()]
    print(f'## {kd}: {len(g)} shorts — borrowable {len(b)}, not {len(nb)}, no data {len(nd)}\n')
    if len(b): print(f'Fee where borrowable (annual): median {b.fee.median():.1f}%, p75 {b.fee.quantile(.75):.1f}%; available shares × price median \\${(b.avail * b.f_5).median():,.0f}.\n')
    print('| | +5 min | +30 min | +60 min |\n|---|---|---|---|')
    for nm, h in (('borrowable', b), ('not borrowable', nb), ('no data', nd)):
        print(f'| {nm} | {st(h.s300)} | {st(h.s1800)} | {st(h.s3600)} |')
    print()
    for r in g.sort_values('day').itertuples():
        bs = '—' if pd.isna(r.avail) else ('✓' if r.borrowable else '✗')
        print(f'- {r.day} {r.sess} {r.ticker} borrow {bs} avail {r.avail if pd.notna(r.avail) else "?"} fee {r.fee if pd.notna(r.fee) else "?"} '
              f'| +5 m {r.s300 * 100:+.1f}% +30 m {r.s1800 * 100:+.1f}%: {r.title[:90]}')
    print()
m.to_parquet('data/news/pr_study/pr_bk_delist_borrow.parquet', index=False)
