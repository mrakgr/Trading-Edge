#!/usr/bin/env python3
r"""§49ad — the CAPPED COVER (§49ac) on the deep-discount offering short (2026-12-25, user: "How would the 20 and 40% caps work on the deep discount news
shorts which did have some squeezes in the past?").
The book: §36c's (eff ≤ −30 %, borrowable, SSR-aware, \$5k, step30 fb1800, IBKR fees; NewsWare 2023-09 → 2025-11 + the Benzinga year). The production stop
(§36f): a 1 s vwap above min(1.10 × H2, 1.25 × ref10) after the entry. Uncapped: cover at the next bar's vwap × 1.01 (§36c). Capped: from the trigger
second t0, the first second whose vwap ≤ cap(t) = stop × (1 + c × 2^((t − t0) / 1200)), at min(vwap × 1.01, cap(t)) — searched to 20:00 if needed.
    cd research && python3 scripts/news/offering_short_capcover.py > data/news/pr_fill_nw/offering_capcover.md 2> logs/news_offering_capcover.log"""
import sys
_s = open('scripts/news/offering_short_stop.py').read(); exec(_s[_s.index('import io, contextlib'):_s.index('con = duckdb.connect()')])
con = duckdb.connect(); rows = []
for r in R.itertuples():
    b = con.execute(f"select bucket, vwap from read_parquet('data/intraday_1s_slim/{r.day}.parquet') where ticker = '{r.ticker}' "
                    f"and bucket >= 14400 and bucket < 72000 order by bucket").df()
    pre = b[b.bucket < r.t0].vwap; H = pre.max() if len(pre) else np.inf
    rel = b[(b.bucket >= r.t0) & (b.bucket <= r.t_in)].vwap; H2 = max(H, rel.max()) if len(rel) else H
    w = b[b.bucket < r.t0 + 10].vwap; ref10 = w.iloc[-1] if len(w) else r.px
    lvl = min(1.10 * H2, 1.25 * ref10)
    after = b[(b.bucket > r.t_in)].reset_index(drop=True); win = after[after.bucket <= r.t0 + 1800]
    hit = win.index[win.vwap > lvl]
    o = dict(stop=lvl, tstop=np.nan, base=r.ib, base_px=np.nan, peak=np.nan)
    for c in (0.2, 0.4): o[f'c{int(c * 100)}'] = r.ib; o[f'c{int(c * 100)}_px'] = np.nan; o[f'c{int(c * 100)}_wait'] = np.nan
    if len(hit):
        i = hit[0]; t0 = int(after.bucket.iloc[i]); o['tstop'] = t0
        px = (after.vwap.iloc[i + 1] if i + 1 < len(after) else after.vwap.iloc[i]) * 1.01
        o['base'] = (r.px - px) * r.q - r.fee; o['base_px'] = px
        o['peak'] = win.vwap.iloc[i:].max()
        s = after.bucket.values[i + 1:]; v = after.vwap.values[i + 1:]
        for c in (0.2, 0.4):
            cap = lvl * (1 + c * np.power(2.0, (s - t0) / 1200.0)); ok = np.nonzero(v <= cap)[0]
            if len(ok): j = ok[0]; p = min(v[j] * 1.01, cap[j]); wt = s[j] - t0
            else: p = v[-1] * 1.01 if len(v) else px; wt = np.nan
            o[f'c{int(c * 100)}'] = (r.px - p) * r.q - r.fee; o[f'c{int(c * 100)}_px'] = p; o[f'c{int(c * 100)}_wait'] = wt
    rows.append(o)
R = pd.concat([R, pd.DataFrame(rows)], axis=1)
def agg(x):
    s = x.sort_values(ascending=False); return f'\\${x.sum():,.0f} · PF {pf(x):.2f} ({pf(s.iloc[3:]):.2f}) · worst {x.min():,.0f}'
print(f'# §49ad The capped cover on the deep-discount offering short ({len(R)} fills, {R.era.value_counts().to_dict()})\n')
print('| cover | \\$ · PF (w/o top 3) · worst | stopped |\n|---|---|---|')
print(f'| no stop | {agg(R.ib)} | 0 |')
st = R.tstop.notna()
for k, lab in (('base', 'stop, uncapped (§36f)'), ('c20', 'stop, cap c = 20 %'), ('c40', 'stop, cap c = 40 %')):
    print(f'| {lab} | {agg(R[k])} | {int(st.sum())} |')
print('\n## The stopped trades\n')
z = R[st][['day', 'ticker', 'era', 'px', 'stop', 'peak', 'ib', 'base', 'base_px', 'c20', 'c20_px', 'c20_wait', 'c40', 'c40_px', 'c40_wait']].copy()
z['stop at'] = R[st].tstop.map(lambda t: f'{int(t) // 3600:02d}:{int(t) // 60 % 60:02d}:{int(t) % 60:02d}')
z = z.rename(columns={'px': 'entry', 'ib': 'no stop $', 'base': 'uncapped $', 'base_px': 'uncapped px', 'c20_wait': 'c20 wait s', 'c40_wait': 'c40 wait s'})
print(z.round(3).to_markdown(index=False))
