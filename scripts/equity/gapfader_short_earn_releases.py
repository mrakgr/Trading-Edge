#!/usr/bin/env python3
r"""GF-107q step 1 (2026-12-23) — the earnings RELEASE behind each 2024–26 earnings trade of the gap-up short (production
book, GF-107p's flags): NewsWare (data/news/newsware/pr/<day>.jsonl.zst, from 2023-09) items tagged with the ticker,
published in (D−1 16:00 ET, D 09:30 ET], headline like a results release; the longest body wins.
Memory: each day file is STREAMED once and only the items tagged with a ticker wanted that day are kept (the first
version cached whole days and was OOM-killed).
→ data/equity/gapfader/v4s/short_earn_releases.parquet (ticker, date, y, g, headline, text)."""
import json, re, html, io
from collections import defaultdict
import pandas as pd, zstandard
Q = pd.read_parquet("data/equity/gapfader/v4s/short_earnings_quality.parquet")
Q = Q[Q.yr >= 2024].reset_index(drop=True)
RES = re.compile(r"result|report|quarter|fiscal|earnings|revenue|q[1-4]\b|first|second|third|fourth|full.year", re.I)
NOT = re.compile(r"class action|lawsuit|law firm|investor alert|shareholder alert|to (host|hold|report|announce)|conference call|will (report|announce|host)|\bdate\b", re.I)
TAG = re.compile(r"<[^>]+>")
def clean(b): return re.sub(r"\s+", " ", html.unescape(TAG.sub(" ", b or ""))).strip()
days = sorted(set(pd.read_parquet("data/equity/gapfader/v4s/pool.parquet", columns=["date"]).date.astype(str)))
prev = dict(zip(days[1:], days[:-1]))
want = defaultdict(set)          # file day -> tickers wanted from it
win = {}
for i, r in Q.iterrows():
    lo = pd.Timestamp(prev[r.date] + " 16:00", tz="America/New_York"); hi = pd.Timestamp(r.date + " 09:30", tz="America/New_York")
    win[i] = (lo, hi)
    for d in pd.date_range(lo.tz_convert("UTC").date(), hi.tz_convert("UTC").date()):
        want[str(d.date())].add(r.ticker)
best = {}
for d in sorted(want):
    try: f = open(f"data/news/newsware/pr/{d}.jsonl.zst", "rb")
    except FileNotFoundError: continue
    with f:
        for l in io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(f), encoding="utf-8"):
            r = json.loads(l)
            tk = {t.upper() for t in (r.get("tickers") or [])} & want[d]
            if not tk or not RES.search(r["headline"]) or NOT.search(r["headline"]): continue
            ts = pd.Timestamp(r["publicationTime"]).tz_convert("America/New_York")
            for i in Q.index[Q.ticker.isin(tk)]:
                lo, hi = win[i]
                if lo < ts <= hi and (i not in best or len(r["body"]) > best[i][0]):
                    best[i] = (len(r["body"]), str(ts), r["headline"], clean(r["body"]))
Q["t_et"] = [best[i][1] if i in best else None for i in Q.index]
Q["headline"] = [best[i][2] if i in best else None for i in Q.index]
Q["text"] = [best[i][3] if i in best else None for i in Q.index]
Q.to_parquet("data/equity/gapfader/v4s/short_earn_releases.parquet")
print(f"{len(Q)} trades; a release found for {Q.headline.notna().sum()}; text chars median {Q.text.str.len().median():.0f}")
print(Q[Q.headline.isna()][["date", "ticker"]].to_string(index=False))
print(Q[Q.headline.notna()].sample(12, random_state=1)[["date", "ticker", "t_et", "headline"]].to_string(index=False))
