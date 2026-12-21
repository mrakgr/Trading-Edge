#!/usr/bin/env python3
r"""GF-107m (2026-12-21, user: "Does the short sale restriction really apply to opening auctions?") — Nasdaq (Reg SHO FAQ
3-5/3-6): under Rule 201 a short sale takes part in the opening cross only if the cross price is ABOVE the national best bid at
the time of the cross (marketable short orders are re-priced one tick above the NBB). Per gap-up short (Nasdaq stocks,
rvol < 0.02, cross gap ≥ +10 %) the last NBBO before the cross print (Massive /v3/quotes, sip timestamp < the cross's) →
cross > NBB = a short could have filled. Carried-SSR rows all; the rest as the control.
    cd research && python3 -u scripts/equity/gapfader_short_ssr_nbb.py > data/equity/gapfader/v4s/short_ssr_nbb.md 2> logs/gapfader_short_ssr_nbb.log
"""
import json, os, time, urllib.request, urllib.parse, concurrent.futures as cf
import numpy as np, pandas as pd
key = json.load(open(os.path.expanduser('~/.config/massive/credentials')))['massive_api_key']
S = pd.read_parquet('data/equity/gapfader/v4s/gapshort_borrow_signals.parquet'); S = S[S.rvol < 0.02].reset_index(drop=True)
S = S.join(pd.read_parquet('data/equity/gapfader/v4s/gapshort_ssr.parquet').set_index('id')[['ssr_carried']])
S['date'] = S.date.astype(str)
P = pd.read_parquet('data/equity/gapfader/v4s/pool.parquet', columns=['ticker', 'date', 'cross_px', 'cross_ts'])
S = S.merge(P, on=['ticker', 'date'])
CACHE = 'data/equity/gapfader/v4s/nbb_cache'; os.makedirs(CACHE, exist_ok=True)
def nbb(r):
    f = f'{CACHE}/{r.date}_{r.ticker}.json'
    if os.path.exists(f): return json.load(open(f))
    q = urllib.parse.urlencode({"timestamp.lt": int(r.cross_ts), "order": "desc", "limit": 1, "sort": "timestamp", "apiKey": key})
    for att in range(4):
        try:
            with urllib.request.urlopen(f"https://api.polygon.io/v3/quotes/{urllib.parse.quote(r.ticker)}?{q}", timeout=30) as h:
                res = json.load(h).get("results", [])
            out = dict(bid=res[0]["bid_price"], ask=res[0]["ask_price"], t=res[0]["sip_timestamp"]) if res else {}
            json.dump(out, open(f, "w")); return out
        except Exception: time.sleep(2 * (att + 1))
    return None
with cf.ThreadPoolExecutor(6) as ex: Q = list(ex.map(nbb, S.itertuples()))
S['bid'] = [q.get('bid', np.nan) if q else np.nan for q in Q]; S['ask'] = [q.get('ask', np.nan) if q else np.nan for q in Q]
S['age_s'] = [(r.cross_ts - q['t']) / 1e9 if q and 't' in q else np.nan for r, q in zip(S.itertuples(), Q)]
S['above'] = S.cross_px > S.bid + 1e-9
S['pos'] = (S.cross_px - S.bid) / (S.ask - S.bid)
def pf(x): x = np.asarray(x); g, l = x[x > 0].sum(), -x[x < 0].sum(); return np.inf if l == 0 else g / l
print("# GF-107m — the carried SSR and the opening cross: cross > the NBB?\n")
print(f"{len(S)} gap-up shorts (Nasdaq stocks, rvol < 0.02, cross gap ≥ +10 %); a quote found for {S.bid.notna().mean():.0%}; "
      f"the quote's age before the cross: median {S.age_s.median():.1f} s\n")
print("| rows | n | cross > NBB (a short could fill) | cross = NBB | cross < NBB | 11:00 PF, all | 11:00 PF, cross > NBB | 11:00 PF, cross ≤ NBB |\n|---|---|---|---|---|---|---|---|")
for lab, g in (("SSR carried", S[S.ssr_carried]), ("… 2016–23", S[S.ssr_carried & (S.era == '2016–23')]), ("… 2024–26 + live", S[S.ssr_carried & (S.era != '2016–23')]),
               ("no SSR (control)", S[~S.ssr_carried])):
    g = g[g.bid.notna()]
    a, e, b = g[g.above], g[(g.cross_px - g.bid).abs() <= 1e-9], g[g.cross_px < g.bid - 1e-9]
    print(f"| {lab} | {len(g)} | {len(a)} ({len(a)/max(len(g),1):.0%}) | {len(e)} | {len(b)} | {pf(g.y_none_1100):.2f} | {pf(a.y_none_1100):.2f} | {pf(g[~g.above].y_none_1100):.2f} |")
g = S[S.ssr_carried & S.bid.notna()]
print(f"\nSSR carried: the cross's place in the last NBBO (0 = the bid, 1 = the ask): p10 {g.pos.quantile(.1):.2f}, median {g.pos.median():.2f}, p90 {g.pos.quantile(.9):.2f}; "
      f"the spread median {((g.ask - g.bid) / g.cross_px).median():.2%}")
S.drop(columns=['cross_ts']).to_parquet('data/equity/gapfader/v4s/short_ssr_nbb.parquet', index=False)
