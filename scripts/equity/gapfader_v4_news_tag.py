#!/usr/bin/env python3
r"""GF-108 (2026-12-21, user: "Let's check the news first for those losing trades … news should have volume in the premarket")
— v4's gated LONG book (model B ≥ 0.5 % at the cross, Nasdaq stocks, rvol < 0.02, 2016 … 2026-12-04) tagged by what came
out between the previous close (16:00) and 09:30: an Item 2.02 8-K (earnings_md500k, point-in-time ticker → CIK), any
8-K / 6-K (data/sec/filings.parquet via the same CIK), any Polygon news (/v2/reference/news on the ticker; cached).
No-news gap-downs on low premarket volume are suspected CORPORATE ACTIONS (spin-off / merger ex-dates: the previous close
is not comparable — daily_adjusted handles splits and dividends, not spin-offs).
    cd research && python3 -u scripts/equity/gapfader_v4_news_tag.py > data/equity/gapfader/v4news/report.md 2> logs/gapfader_v4_news_tag.log
"""
import json, os, time, urllib.request, urllib.parse, concurrent.futures as cf
import pandas as pd, numpy as np, duckdb
OUT = "data/equity/gapfader/v4news"; os.makedirs(f"{OUT}/polygon", exist_ok=True)
M = json.load(open('models/gapfader/gf_v4_loo_coefficients.json'))
P = pd.read_parquet('data/equity/gapfader/v4c/pool.parquet')
ty = duckdb.sql("SELECT ticker, from_date, to_date FROM 'data/v2/ticker_types.parquet' WHERE is_stock").df()
c = duckdb.connect(); c.register("P0", P[["ticker", "date"]].drop_duplicates()); c.register("ty", ty)
ok = c.execute("""SELECT P0.ticker, P0.date FROM P0 WHERE EXISTS (SELECT 1 FROM ty WHERE ty.ticker = P0.ticker
    AND CAST(P0.date AS DATE) BETWEEN ty.from_date AND coalesce(ty.to_date, DATE '2100-01-01'))""").df()
P = P.merge(ok, on=["ticker", "date"])
P = P[(P.listing == 'XNAS') & (P.rvol < 0.02) & np.isfinite(P.y) & P.gap_pre.notna() & (P.date >= '2016-01-01') & (P.date <= '2026-12-04')]
G1 = pd.read_parquet(M['gauge'])[['date', 'share_pre_late']]
G2 = pd.read_parquet('data/equity/gapfader/universe60/gauges_short_loo_cs.parquet')[['date', 'med_gap']]
days = sorted(P.date.unique()); prev = dict(zip(days[1:], days[:-1]))
P = P.merge(G1, on='date').merge(G2, on='date')
li = (np.clip(np.log(np.maximum(-P.gap_cross, 0.005)), M['li']['lo'], M['li']['hi']) - M['li']['mean']) / M['li']['sd']
dp = (np.clip(np.maximum(np.log(P.cross_px / P.pre), 0), M['dp']['lo'], M['dp']['hi']) - M['dp']['mean']) / M['dp']['sd']
X = np.c_[np.ones(len(P)), li, (P.share_pre_late >= 50).astype(float), dp]
p = 1 / (1 + np.exp(-(X @ M['beta_p']))); W = np.exp(X @ M['beta_W']); L = np.exp(X @ M['beta_L'])
P['mu'] = p * W - (1 - p) * L; P['pf1'] = p * W / ((1 - p) * L) - 1
B = P[(P.mu >= 0.5) & (P.gap_cross <= -0.03) & P.date.isin(prev)].copy().reset_index(drop=True)
B['lo'] = pd.to_datetime(B.date.map(prev)) + pd.Timedelta(hours=16); B['hi'] = pd.to_datetime(B.date) + pd.Timedelta(hours=9, minutes=30)
E = pd.read_parquet("data/options/pead/earnings_md500k.parquet")[["ticker", "cik", "accept_et"]].drop_duplicates()
E["accept_et"] = pd.to_datetime(E.accept_et)
m = B[["ticker", "date", "lo", "hi"]].merge(E, on="ticker"); m = m[(m.accept_et > m.lo) & (m.accept_et <= m.hi)]
B["earn"] = B.set_index(["ticker", "date"]).index.isin(m.set_index(["ticker", "date"]).index)
cik = E.drop_duplicates("ticker").set_index("ticker").cik
F = pd.read_parquet("data/sec/filings.parquet"); F = F[F.form.isin(["8-K", "6-K", "8-K/A"])].copy()
F["acc"] = pd.to_datetime(F.accept_utc, utc=True, errors="coerce").dt.tz_convert("America/New_York").dt.tz_localize(None)
B["cik"] = B.ticker.map(cik)
m = B[["ticker", "date", "lo", "hi", "cik"]].dropna().merge(F[["cik", "acc", "items"]], on="cik"); m = m[(m.acc > m.lo) & (m.acc <= m.hi)]
it = m.groupby(["ticker", "date"])["items"].agg(lambda s: ";".join(s.astype(str)))
B = B.merge(it.rename("items").reset_index(), on=["ticker", "date"], how="left"); B["items"] = B["items"].fillna("")
B["has_cik"] = B.cik.notna()
key = json.load(open(os.path.expanduser('~/.config/massive/credentials')))['massive_api_key']
def news(r):
    f = f"{OUT}/polygon/{r.date}_{r.ticker}.json"
    if os.path.exists(f): return json.load(open(f))
    q = urllib.parse.urlencode({"ticker": r.ticker, "published_utc.gte": r.lo.tz_localize("America/New_York").tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ"),
                                "published_utc.lte": r.hi.tz_localize("America/New_York").tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ"),
                                "limit": 50, "order": "asc", "apiKey": key})
    for att in range(4):
        try:
            with urllib.request.urlopen(f"https://api.polygon.io/v2/reference/news?{q}", timeout=30) as h:
                res = [dict(t=x.get("published_utc"), title=x.get("title", "")[:160], pub=x.get("publisher", {}).get("name")) for x in json.load(h).get("results", [])]
            json.dump(res, open(f, "w")); return res
        except Exception as ex:
            time.sleep(2 * (att + 1))
    return None
t0 = time.time()
with cf.ThreadPoolExecutor(4) as ex:
    res = list(ex.map(news, B.itertuples()))
print(f"<!-- news requests done in {time.time() - t0:.0f} s; failed {sum(r is None for r in res)} -->")
B["n_news"] = [len(r) if r is not None else np.nan for r in res]
B["headline"] = [(r[0]["title"] if r else "") for r in res]
B["filing"] = B["items"] != ""
B["anynews"] = B.earn | B.filing | (B.n_news > 0)
B["yr"] = B.date.str[:4].astype(int); B["up"] = B.med_gap > 1e-6
B.drop(columns=["lo", "hi"]).to_parquet(f"{OUT}/tagged.parquet", index=False)
def pf(x): x = np.asarray(x); g, l = x[x > 0].sum(), -x[x < 0].sum(); return np.inf if l == 0 else g / l
def row(lab, g):
    a, r = g[g.yr < 2024], g[g.yr >= 2024]
    print(f"| {lab} | {len(g)} ({len(g) / len(B):.0%}) | {pf(g.y):.2f} · {g.y.mean():+.2f} | {len(a)} · {pf(a.y):.2f} · {a.y.mean():+.2f} | {len(r)} · {pf(r.y):.2f} · {r.y.mean():+.2f} | {g.pmvol.median():,.0f} |")
print("# GF-108 — v4's long book tagged by overnight news and filings\n")
print(f"{len(B):,} gated trades (model B ≥ 0.5 % at the cross; y = the pool's exit, research's book uncapped); CIK known for {B.has_cik.mean():.0%}\n")
print("| tag | trades | PF · mean % | 2016–23 n · PF · mean | 2024–26 n · PF · mean | median pm shares |\n|---|---|---|---|---|---|")
row("all", B)
row("earnings 8-K (2.02)", B[B.earn]); row("any 8-K / 6-K", B[B.filing]); row("Polygon news", B[B.n_news > 0])
row("any of these", B[B.anynews]); row("**none**", B[~B.anynews]); row("none, CIK known", B[~B.anynews & B.has_cik])
row("none, up-market day", B[~B.anynews & B.up]); row("none, down-market day", B[~B.anynews & ~B.up])
print("\n## by gap, news vs none\n\n| cross gap | news: n · PF · mean | none: n · PF · mean |\n|---|---|---|")
for lo, hi in ((0.03, 0.05), (0.05, 0.07), (0.07, 0.10), (0.10, 0.15), (0.15, 0.25), (0.25, 1)):
    g = B[(-B.gap_cross >= lo) & (-B.gap_cross < hi)]; a, n = g[g.anynews], g[~g.anynews]
    print(f"| −{lo:.0%}…{hi:.0%} | {len(a)} · {pf(a.y):.2f} · {a.y.mean():+.2f} | {len(n)} · {pf(n.y):.2f} · {n.y.mean():+.2f} |")
print("\n## by premarket shares, no-news trades\n\n| pm shares | n | PF · mean |\n|---|---|---|")
nn = B[~B.anynews]
for lo, hi in ((0, 1), (1, 1000), (1000, 5000), (5000, 20000), (20000, 1e12)):
    g = nn[(nn.pmvol >= lo) & (nn.pmvol < hi)]; print(f"| {lo:,.0f}…{hi:,.0f} | {len(g)} | {pf(g.y):.2f} · {g.y.mean():+.2f} |")
print("\n## the 40 largest no-news gaps (suspected corporate actions)\n")
pd.set_option("display.width", 250)
print(nn.sort_values("gap_cross").head(40)[["date", "ticker", "gap_cross", "y", "pmvol", "rvol"]].round(3).to_string(index=False))
