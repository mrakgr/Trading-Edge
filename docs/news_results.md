# News trading — sources and the EDGAR pilot dataset

Started 2026-11-18. Goal: breaking news in micro and small caps, premarket and after-hours. This file records what
each news source turned out to allow, the EDGAR dataset collected for the pilot, and the pilot's results (filing
acceptance times × the 1s tape, 2026-11-19 — §Pilot results).

## Approach

1. **Pilot, free:** EDGAR filing metadata joined to the tape. Two measurements:
   - reaction speed: how much of the move happens in the first 1 s / 5 s / 30 s / 5 min after acceptance, and how
     often the price moved *before* the filing (the wire leading EDGAR);
   - coverage from the mover side: of the large premarket / after-hours moves in small caps, how many have a filing
     near them. The rest is the wire-only gap, which decides whether a paid wire feed is needed.
2. **Labels:** an LLM as a structured fact extractor (event type, offering size against market cap, discount,
   warrant coverage, counterparty) — never "is this good for the stock". Bucket tables before any model.
3. **Lookahead traps specific to news:**
   - the LLM may remember what happened after the event: extract only stated facts, run a ticker-anonymised
     control, and treat the window after the model's training cutoff as the only fully clean one;
   - a news timestamp is a signal gate: a vendor time earlier than true publication is a lookahead — validate every
     source's clock against the tape;
   - an 8-K can trail the press release by minutes to days.

## What each source allows (measured 2026-11-18)

| Source | History | Timestamps | Body | Verdict |
|---|---|---|---|---|
| SEC EDGAR `data.sec.gov` (submissions JSON) | complete | acceptance time, to the second, UTC | — | ✅ metadata; generic client name accepted |
| SEC EDGAR `www.sec.gov` (filing documents, daily index, live feed) | complete | — | full | ✅ needs a declared User-Agent with a contact (`$SEC_USER_AGENT`); 403 otherwise |
| Massive `/v2/reference/news` | yes | minute-rounded | ~450-char summary | ❌ a sample: ~100 GlobeNewswire items/day flat across 24 h (GlobeNewswire's own ID range shows 530–1,040/day); a quarter are law-firm ads |
| Massive Benzinga add-on | 2009+ | Benzinga's publish time | Benzinga's articles | ❌ not the releases: no wire name, no wire time (Massive's own knowledge base) |
| GlobeNewswire site / RSS | — | — | — | ❌ 403 to scripted clients, including `robots.txt` |
| ACCESSWIRE | — | — | — | ❌ `robots.txt` disallows `/rss` and `/api` |
| PR Newswire RSS | latest 20 items only | minute-rounded | ~300-char summary | ⚠ forward collection only |
| Benzinga direct API, standard news key | 2015+ (thin) | to the second | full | ❌ Benzinga editorial only; zero wire-authored items; 25 items/page |
| Benzinga press-release product | 2010+ | to the second (meaning unverified) | full | ⭐ the wire corpus; a separate licence — not yet tested |

No wire service sells reader access to its own archive: the issuer is the wire's customer, and history reaches
readers only through licensed aggregators.

## Sizing (sample of 400 of 5,548 listed issuers, 2026-05-18 → 2026-11-17)

- Issuers under \$2B: ~16k 8-Ks and ~9k 6-Ks in six months. **88% of their 8-K/6-K filings are accepted outside
  regular hours** (~70 premarket and ~105 after-hours per trading day).
- Top 8-K items (issuers under \$2B): 9.01, 7.01, 2.02, 8.01, 1.01, 5.02, 5.07, 3.02, 2.03, 5.03, 3.01.
- An 8-K is ~72 KB of raw html per filing (main document + EX-99), ~10 KB of text.

## The dataset — `data/news/edgar/` (not tracked)

| Path | Content | Size |
|---|---|---|
| `universe.parquet` | Massive CS + ADRC tickers: 5,676 active + 1,709 delisted since 2024-01-01 → 6,788 CIKs | |
| `filings/chunk_*.parquet` | **1,496,816 filings since 2024-01-01**, 6,785 issuers: form, filing date, acceptance time (UTC, to the second), 8-K items, submission size, primary document | 50 MB |
| `issuers/chunk_*.parquet` | SEC name, SIC, category, entity type, SEC tickers / exchanges per CIK | |
| `docs/<filing_date>/part_*.parquet` | raw html of the main document + every EX-99.* exhibit, forms 8-K, 6-K, 424B1/3/4/5/7, **2026-05-18 → 2026-11-17: 46,361 filings, 80,483 documents** | 12.9 GB raw, 903 MB zstd |

Not fetched in `docs/`, by design: 102 documents over 8 MB (mostly resale 424B3 prospectuses), 279 non-html
exhibits. One 424B3 answers HTTP 504 on every try. Text extraction from the raw html is a separate, repeatable step.

## Scripts — `scripts/news/`

```bash
cd research && python3 scripts/news/edgar_filings_index.py --out data/news/edgar --since 2024-01-01 \
    > logs/news_edgar_filings_index.log 2>&1; echo "exit $?"          # ~15 min
cd research && python3 scripts/news/edgar_filing_docs.py --meta data/news/edgar --from 2026-05-18 --to 2026-11-17 \
    > logs/news_edgar_filing_docs.log 2>&1; echo "exit $?"            # ~5 h at 8 requests/s; resumes by part
cd research && python3 scripts/news/edgar_filing_docs.py --meta data/news/edgar --from 2026-05-18 --to 2026-11-17 \
    --repair > logs/news_edgar_filing_docs_repair.log 2>&1; echo "exit $?"   # refetch error / index_error rows
```

⚠ The SEC answers 502/504 on every try for ~0.3% of filing index pages. The downloader gives up after four
tries (~70 s), records an `error` / `index_error` row, and for a dead index fetches the primary document named by the
metadata. The first run died at 135 min on a single 504; a later resume crawled at a quarter pace on silent
24-minute backoffs — both fixed, and every retry is now logged.

## Pilot results — EDGAR acceptance × the 1s tape (2026-11-19)

**Data:** 286,583 filings (8-K, 6-K, 424B*, 13D, S-1/F-1/S-3/F-3 and amendments), 2024-01-02 → 2026-11-16,
→ 283,035 events with tape (one per ticker × acceptance second, split days dropped). "Small" = mean daily dollar
volume of the 20 PRIOR days under \$20M (no market caps; day D's own volume never enters). Windows: `pre` = 30 min
before acceptance, `post` = 30 min after, `placebo` = the 30 min an hour before. Tables: `data/news/pilot/report.md`
and `logs/news_edgar_tape_pilot_followups.log`.

### 1. Filings do move small names — but half the time the tape moved first

Small names, outside regular hours (157,596 events):

| form | n | post ≥ 10% | pre ≥ 10% | placebo ≥ 10% |
|---|---|---|---|---|
| 8-K | 93,404 | 3.6% | 3.0% | 0.8% |
| 6-K | 42,312 | 2.7% | 2.3% | 1.0% |
| 424B5 | 4,041 | 4.9% | 4.6% | 2.1% |
| S-1 | 1,201 | 6.5% | 1.2% | 0.8% |
| SC 13D | 526 | 6.8% | 1.0% | 0.6% |

A move after acceptance is ~4× the placebo rate, but for 8-K / 6-K the 30 min BEFORE acceptance moves almost as
often: the news was already out (the wire, or the company's earlier release). Of the 5,134 events that moved ≥ 10%
after acceptance, **45% had a flat 30 min before (|pre| < 2%) — call these EDGAR-first**. This cannot separate
EDGAR-first from a wire release in the same minute; it says EDGAR was not LATE for the market's reaction.

EDGAR-first share among the big movers, by form: SC 13D / SCHEDULE 13D 71–74%, S-1 64%, F-1 65%, 424B5 51%,
8-K 44%, 6-K 40%. 8-K items show the same ~45% almost uniformly (2.02 earnings 46%, 7.01 37%, 8.01 42%,
1.01 45%); no item is mostly EDGAR-first.

Direction is item-specific (share of the big moves that go UP): 3.01 delisting notice 15%, 2.04 triggering event
12%, 1.03 bankruptcy 18%, 2.05 restructuring 26%, 3.03 holder-rights change 30%; 5.01 change of control 70%;
2.02 earnings 44%, 1.01 agreements 55%.

### 2. Speed is not the constraint — liquidity is

Among the EDGAR-first big moves (2,291): share of the 30-min move done by +h seconds:

| | +1 s | +10 s | +60 s | +2 min | +5 min | +10 min |
|---|---|---|---|---|---|---|
| p25 | 0 | 0 | 0 | 0 | 0 | 0.02 |
| median | 0 | 0 | 0 | 0 | 0.22 | 0.50 |
| p75 | 0 | 0 | 0.14 | 0.35 | 0.71 | 0.94 |

The first print after acceptance comes a median **66 s** later (p25 26 s, p75 311 s). These names barely trade out
of hours; the move takes minutes to happen. A pipeline that reads the filing and decides in ~30 s is early,
not late — the binding constraint is how much can be filled, not latency.

### 3. Most big out-of-hours moves have no filing at all

Premarket / after-hours sessions of small common stocks (session dollar volume ≥ \$1M) whose 1-minute VWAP crossed
±X% from the reference (pre: prior regular close; post: the day's close). Window for a filing of ANY form: from the
prior 16:00 (pre) / 09:30 (post) to the onset + 5 min.

| move | session | n | filing at onset (−15 / +5 min) | filing earlier | **no filing** |
|---|---|---|---|---|---|
| ±10% | pre | 16,492 | 5.8% | 22.9% | **71.3%** |
| ±10% | post | 10,841 | 18.3% | 12.0% | **69.8%** |
| ±20% | pre | 13,092 | 5.9% | 23.9% | **70.2%** |
| ±20% | post | 6,519 | 17.5% | 13.0% | **69.5%** |

Counting only the news forms changes little (76–78% none): the 10-Q adds ~3% at onset after hours. 26–34% of the
premarket movers were already across X at the first print (news in the dark hours).

**Reading:** EDGAR explains ~30% of the big out-of-hours moves in small names, and is AT the onset for only 6%
(premarket) to 18% (after hours). The other ~70% is the wire-only gap plus moves with no news (sympathy, sector,
social media). The Benzinga PR Feed trial is what splits those two — that is the measurement to make with it.

**Caveats:** current tickers only (a symbol renamed in the window loses its earlier tape); split days are dropped by
`data/splits.csv` (refreshed by `backfill-daily` the same day, through 2026-11-19 — a split Polygon does not list can
still pose as a premarket mover); a stale last price before acceptance in an
illiquid name makes `pre` and `post` noisy; the 2% / 10% thresholds are first cuts, not tuned.

### 4. EDGAR-first is NOT tradeable on the tape or the category alone (2026-11-19)

`scripts/news/edgar_first_trade.py` → `logs/news_edgar_first_trade.log`. Universe, all known at the acceptance second:
small names, pre/post-market, flat 30 min before (122,808 events). **Control:** the same names at the same clock time
5 trading days earlier with no filing that day (`edgar_tape_pilot.py --placebo-lag 5`, 124,214).

**Rule A — follow the tape's first reaction** (at +30/60/120 s, |move| ≥ 2% / 5% → take that side; exit 5–60 min):
gross mean −1.0% … +0.2% per trade, PF 0.75–1.08; **negative in every cell after a 1% round trip**. The placebo's
first moves REVERSE hard (mean −0.6% … −3.8%, PF 0.03–0.28): a filing-driven move does not revert like noise, but it
does not continue either. Shorts made money in 2024–25 premarket (PF 2.5–2.7) and lost in 2026 — not a rule.

**Rule B — a side fixed per category** (learned on 2024, tested 2025-01 → 2026-11, enter +60 s, exit +30 min): the
directions are REAL — all 9 categories with |train t| ≥ 2 kept their sign out of sample (3.01 delisting notice
short, S-1 / F-1 / 424B5 / S-3 short, 1.01 / 3.02 / 5.07 / SC 13D/A long; PF 1.2–5.4), while the placebo means are
~0. **But the edge lives in filings nobody could trade at entry:**

| dollar volume in the first minute after acceptance (known at entry) | n | mean | PF | net of 1% |
|---|---|---|---|---|
| any | 21,968 | +0.35% | 1.62 | −0.65% |
| ≥ \$10k | 867 | −0.14% | 0.94 | −1.14% |
| ≥ \$50k | 252 | +0.05% | 1.02 | −0.95% |
| ≥ \$250k | 44 | +1.03% | 1.67 | +0.03% |

⚠ A first cut split this by the volume from +1 to +5 min — AFTER the entry — and showed PF 3.2 at ≥ \$250k: a
lookahead (a volume surge after entry goes with the move). Caught before it was reported.

**Reading:** the form / item is too coarse to trade; the drift it carries happens in names too thin to fill. What is
left on the EDGAR side is the CONTENT (offering size against market cap, discount, warrant coverage, counterparty —
the LLM fact extraction), and the time it allows: the reaction takes minutes (§2). The EDGAR live latency — the
floor of any EDGAR-driven trade — is being measured (`scripts/news/edgar_live_latency.py`, from 2026-11-19).

### Scripts

```bash
cd research && python3 scripts/news/edgar_tape_pilot.py --from 2024-01-02 --to 2026-11-16 \
    > logs/news_edgar_tape_pilot.log 2>&1; echo "exit $?"        # ~8 min, resumes by day
cd research && python3 scripts/news/edgar_tape_pilot_report.py > data/news/pilot/report.md
cd research && python3 scripts/news/edgar_tape_pilot_followups.py > logs/news_edgar_tape_pilot_followups.log 2>&1
cd research && python3 scripts/news/edgar_tape_pilot.py --from 2024-01-02 --to 2026-11-16 --placebo-lag 5 \
    --out data/news/pilot_placebo5 > logs/news_edgar_tape_pilot_placebo5.log 2>&1   # the control, ~8 min
cd research && python3 scripts/news/edgar_first_trade.py > logs/news_edgar_first_trade.log 2>&1
cd research && python3 scripts/news/edgar_live_latency.py --until 20:05 > logs/news_edgar_live_latency_<date>.log 2>&1
```

## Press releases × the 1s tape (2026-11-28) — capturable, but only on the SHORT side

Data: Benzinga's press-release channel, the trial's rolling year (2025-11-24 → 2026-11-27): 487k releases, 47% naming a
ticker → 167,192 events (one US ticker named, one per ticker × second, no split days), of which 43,774 are law-firm
"investor alert" ads (flagged by title, dropped). ⚠ The `created` stamp carries "-0400" ALL YEAR: a fixed offset — the
instant is right, the wall clock read as ET is an hour late in winter (`benzinga_clock_check.py`: the winter volume spike
sits at wall clock −60 min, 4.0% of the window's dollar volume vs 0.5% at 0; summer at 0, 4.6%). ~90% of stamps are
whole minutes (wires release on the minute).

Fill model throughout: the VWAP of the first \$5k traded after the signal (entry needs it within 60 s); exits the same.

### 1. Releases move small names; the placebo doesn't

Share with |30-min move| ≥ 10% (non-ad; placebo = same ticker, same clock time, 5 trading days earlier, no release):

| prior ADV | pre | placebo | post | placebo |
|---|---|---|---|---|
| < \$1M | 8.2% | 0.5% | 8.5% | 0.3% |
| \$1-5M | 5.0% | 0.4% | 5.9% | 0.2% |
| \$5-20M | 4.3% | 0.3% | 4.7% | 0.0% |
| \$20-100M | 2.5% | 0.2% | 3.2% | 0.1% |
| > \$100M | 0.9% | 0.1% | 2.7% | 0.0% |

### 2. ⭐ NOT too fast: most of the move is still there 10-60 s later

Small names (prior ADV < \$20M), pre + post, 52,254 events. Big reactions (|30-min move| ≥ 10%, n = 3,183): the share
of the move still AHEAD at entry, with the direction known (a lookahead on purpose: the upper bound of speed alone):

| entry | fillable (\$5k in 60 s) | median share left | p25 | p75 |
|---|---|---|---|---|
| +0 s | 67% | 88% | 71% | 98% |
| +2 s | 60% | 81% | 56% | 97% |
| +10 s | 58% | 72% | 43% | 95% |
| +60 s | 56% | 59% | 20% | 85% |
| +300 s | 58% | 30% | −2% | 62% |

Perfect direction, exit +30 min, over ALL fillable events: mean +6.8% at +0 s, +6.5% at +10 s, +6.1% at +60 s, +4.0% at
+5 min. The race is lost only over minutes, not seconds. **The constraints are direction and liquidity:** only ~20% of
small-name out-of-hours releases see \$5k trade within 60 s (§4 of the report; > \$100M names 33-37%).

### 3. ⭐ The direction rule: down moves continue, up spikes fade

Follow the first reaction (side = sign of ln p_L/p_0, |·| ≥ θ) LOSES almost everywhere (L = 10 s, θ 5%, exit 30 min:
PF 0.78). Split by side, the fade is entirely the up-spike short; the down-move long-fade loses — i.e. both edges are
SHORTS. Exit +30 min, entry \$5k VWAP within 60 s of t0 + L:

| L | θ | half | up → SHORT n | mean | PF | down → long-fade n | mean | PF |
|---|---|---|---|---|---|---|---|---|
| 10 s | 5% | Dec-May | 809 | +2.3% | 1.38 | 188 | −4.9% | 0.41 |
| 10 s | 5% | Jun-Nov | 962 | +4.1% | 1.78 | 202 | −5.3% | 0.39 |
| 30 s | 10% | Dec-May | 624 | +4.4% | 1.72 | 116 | −3.0% | 0.66 |
| 30 s | 10% | Jun-Nov | 624 | +5.3% | 1.77 | 133 | −5.5% | 0.42 |
| 60 s | 10% | Dec-May | 692 | +4.0% | 1.63 | 125 | −3.8% | 0.59 |
| 60 s | 10% | Jun-Nov | 661 | +6.0% | 1.97 | 152 | −5.1% | 0.41 |

⚠ Not yet a system: one year only (one regime); gross of spread and borrow; shorts in small caps premarket need a locate
(HTB fees, SSR after a −10% day); the placebo is too thin to control this rule (a quiet day rarely trades \$5k in
60 s — 2-30 placebo trades per cell); overlap with SpikeFader's spike fades to be checked.

### 4. Coverage: the wire explains a third of premarket movers — EDGAR explained 6%

Big moves (session dv ≥ \$1M, prior ADV < \$20M, onset not at the 04:00 open), 2025-11-24 → 2026-11-16:

| move | session | n | PR at onset | filing at onset | PR earlier | filing earlier | none |
|---|---|---|---|---|---|---|---|
| ±10% | pre | 4,018 | 36% | 2% | 7% | 1% | 53% |
| ±10% | post | 4,564 | 19% | 5% | 9% | 3% | 63% |
| ±20% | pre | 3,577 | 32% | 3% | 11% | 1% | 54% |
| ±20% | post | 2,782 | 18% | 6% | 9% | 4% | 62% |

### 5. Regular hours (09:30-16:00): few releases, slower reactions, the same short-only picture (`pr_rth.py`)

Only **13%** of ticker-tagged releases land in RTH (16,313 of 123,418 non-ad); the day peaks at 08:00 (21%) and 16:00
(23%), and every RTH hour after 10:00 holds 1-3%. Companies keep material news out of market hours.

| prior ADV | RTH releases / yr | ≥ 10% in 30 min | placebo | up / down ≥ 10% | \$5k within 60 s | median wait |
|---|---|---|---|---|---|---|
| < \$5M | 3,590 | 5.7% | 0.3% | 87 / 116 | 36% | 136 s |
| \$5-20M | 2,226 | 2.7% | 0.6% | 23 / 38 | 64% | 35 s |
| \$20-100M | 3,759 | 1.5% | 0.2% | 29 / 29 | 91% | 10 s |
| > \$100M | 6,689 | 0.3% | 0.0% | 13 / 5 | 99.6% | 1 s |

- **Liquidity is there, and the reaction is SLOWER**: big reactions (≥ 5%) in \$20-100M names keep a median 96% of the
  30-min move at +10 s and 86% at +60 s (perfect direction, the upper bound).
- **Direction: again only the short side.** Following a DROP pays (< \$5M, down ≥ 2% at +60 s, short, exit 30 min:
  +8.1%, PF 3.8, n = 77; \$5-20M PF 2-6 on n = 20-26); following a spike up loses (PF 0.65-0.9). No long rule.
- **Too few to trade alone**: ~340 RTH moves ≥ 10% a year across all sizes, ~120 drop signals a year.
- Halts by the proxy (no print 2 min either side of t0, ADV ≥ \$5M): ~1% of releases, as often as the placebo in
  \$5-20M names — the proxy can't separate news halts from quiet tape; not pursued.
- SSR (after a −10% day) allows short sales above the national best bid — a maker short at the offer is compatible.

### 6. The offering guard — the feed as a DEFENSIVE exit (2026-11-28)

Offering headlines (registered direct / public offering / private placement / ATM / equity line / warrant inducement;
closings and IPOs excluded) drop small names hard: 27% fall ≥ 10% within 30 min vs 2.4% of other releases. In the
FlushFader research book (2,631 trades, 2025-11-25 → 2026-08-21) 5 trades had one land mid-trade (−13% … −28%);
flattening at the \$5k VWAP from release + 2 s cut each loss by ~13 points. Skipping ENTRIES after an offering headline
earlier that session has no value (87 trades, mean +0.45%, win 69% vs the book's +0.74%, 68%). The live-account side
of this is in the private repo (`TradingEdge.Oms/scripts/offering_guard.py`).

### 7. LLM fact extraction — a local open model on the RTX 5080 (2026-11-28)

Facts only (event type, offering terms incl. warrant multipliers, deal values, counterparty, FDA / trial outcome as
stated), the company masked ("the Company" / XYZ, 94% of headlines). `pr_llm_sample.py` builds the input,
`pr_llm_extract.py` runs vLLM (environment `~/venvs/vllm`). Pilot = 500 small-name releases, 40 hand-graded.

| model / version | event type correct (40) | speed (GPU otherwise idle) | note |
|---|---|---|---|
| Qwen3-14B-AWQ v1 | 67% | 2.1/s | enum first in the schema; no "earnings date" category |
| v2 | 88% | 2.0/s | free-text label first, categories added |
| v3 / v4 | ~93-95% | 2.0/s | event type from a 2nd short call; offering kind by keyword |
| Qwen3.5-9B FP8 (v5) | ~92-95% | 0.47/s | no better, slower — rejected |
| Claude Haiku 5.5 (subagents) | ~93-95% | — | 85% agreement with Qwen3-14B; fewer offering numbers filled |

Offering numbers, Qwen3-14B vs Haiku where both gave one: proceeds 69/73 within 1%, price 60/62, shares 59/61; Qwen
filled ~10 correct values Haiku left empty. The zero-price warrant multiplier (WFF ×9, MEGL ×9) is right in both;
it is kept only where the text has the clause and 1 < m ≤ 100, and a FORMULA-based zero-cash exercise (no fixed count)
gets its own flag.

vLLM lessons (v0.34, xgrammar): limit whitespace at the ENGINE (`disable_any_whitespace`), or a release can spend its
tokens on blanks or "0000…"; xgrammar returns null for string-pattern numbers; put labels LAST in the schema; a
`choice` grammar on every request is ~3× slower — ask freely, fall back to `choice` for non-matches; cap the text by
tokens (tables tokenize badly).

Full run: 60,147 small-name releases, ~2 releases/s ≈ 8 h, in resumable chunks of 1,000.

```bash
cd research && python3 scripts/news/pr_llm_sample.py --all --out data/news/pr_llm/full_input.parquet
cd research && PATH=~/venvs/vllm/bin:/usr/local/cuda/bin:$PATH ~/venvs/vllm/bin/python scripts/news/pr_llm_extract.py \
    --inp data/news/pr_llm/full_input.parquet --out data/news/pr_llm/full_qwen3_14b_v5 --chunk 1000 \
    >> logs/news_pr_llm_full_qwen3_14b.log 2>&1
```

### 8. The LLM facts × the tape — can the content pick LONGS? (2026-11-29)

Facts from **Claude Haiku 5.5** on all 60,147 small-name releases (`pr_llm_haiku_batch.py`, Batch API, ~25 min, ~\$11.5;
thinking off, the fixed 3.2k-token prefix cached). Haiku vs Qwen3-14B on the 12,000 both did: event type agrees 76%
(the misses are mostly fuzzy neighbours — other / shareholder letter / product launch); offering proceeds 95% and price
97% within 1%. Both models file asset SALES as "being acquired" (no divestiture category): a takeover here = "being
acquired" WITH a per-share price, the rest = asset_sale_or_divestiture. `pr_llm_tape.py` → `data/news/pr_study/llm_tape.md`.

Trade: buy at the \$5k VWAP from release + 5 s (the label is ready ~2-3 s after the release), sell at the \$5k VWAP from
release + 30 min; filled within 60 s; first release per ticker-day; 8,552 tradeable of 57,415.

| | n | mean | without top 5 | H1 / H2 mean | note |
|---|---|---|---|---|---|
| all releases | 8,552 | −1.34% | | | buying after a release loses on average |
| reverse split | 275 | −10.8% | | −13.4 / −8.4% | win 25%, both halves |
| offering priced | 347 | −9.9% | | −9.8 / −10.0% | RTH −27% (n 49) |
| clinical trial results | 467 | −3.9% | | −3.5 / −4.3% | phase 3 −3.3% |
| FDA / regulatory | 260 | −3.0% | | −3.1 / −2.8% | even approvals ≈ −0.9% |
| acquires a business | 711 | −1.5% | | −1.3 / −1.7% | |
| contract (large well-known counterparty) | 121 | −0.8% | | | the "big name" label does not help |
| **definitive partnership, extended hours** | 225 | **+2.6%** | +1.0% | +3.7 / +1.4% | 15% gain ≥ 20%, 5% lose ≥ 20% |
| non-binding LOI / MOU partnership, extended | 122 | −1.4% | | | |
| share buyback | 117 | +1.5% | −0.4% | | five names carry it |
| takeover with a price | 87 | +1.1% | | +1.2 / +1.0% | merger-arb convergence, too small after costs |

**Following the first burst** (up ≥ 2/5/10% at +5/10/30 s, entry then): +0.4 … +0.9% to +30 s, ≈ 0 by +2 min, then
fades — −2 … −7% by 30 min, the bigger the pop the harder (extended hours; RTH n too small). The content does not change
that: "good-news" types fade like the rest. **Verdict on longs: the event type alone does not find buyable news** — the
one candidate is the signed (definitive) partnership in extended hours, a right-skewed lottery (~1 a trading day) that
needs costs and a second year before it is anything. The content's strength is the SHORT / AVOID side: reverse splits,
priced offerings, trial readouts and FDA news fall in both halves of the year.

### 9. ⭐ The LIQUID tiers: contracts in \$20-100M names are a long (2026-11-29)

The user's focus: names we can size up on (a low-float fade may be real, but there is no borrow). Haiku 5.5 on the
63,117 releases of names with prior-20-day ADV ≥ \$20M too (`full_haiku55_liquid`, ~\$12). `pr_llm_tape.py --adv-min
20e6 --adv-max 100e6` → `data/news/pr_study/llm_tape_20_100.md`; `--adv-min 100e6 --adv-max inf` → `llm_tape_100plus.md`.

**Up-burst follow-through by liquidity, no labels** (first move ≥ +2% at +10 s, buy +10 s, extended hours):

| ADV | n | +30 s | +2 min | +5 min | +30 min | win @5 min | +30 min H1 / H2 |
|---|---|---|---|---|---|---|---|
| < \$1M | 1,362 | +0.53% | −0.73% | −2.16% | −4.13% | 33% | −2.99 / −5.06% |
| \$1-5M | 765 | +0.63% | +0.11% | −0.42% | −2.57% | 39% | −2.55 / −2.59% |
| \$5-20M | 674 | +0.84% | +1.21% | +1.09% | −0.05% | 48% | +0.88 / −0.71% |
| **\$20-100M** | 646 | +0.62% | +1.32% | +1.43% | **+1.04%** | 54% | **+1.05 / +1.04%** |
| > \$100M | 667 | −0.01% | −0.02% | +0.06% | −0.03% | 49% | +0.31 / −0.32% |

**By event type, \$20-100M, extended hours** (buy +5 s → +30 min, clipped ±50%; all releases −0.31%, win 50%):

| event | n | +1 min | +5 min | +30 min | win | PF | H1 / H2 |
|---|---|---|---|---|---|---|---|
| **contract / purchase order** | 172 | +1.79% | +2.22% | **+2.57%** | 60% | 3.29 | +2.94 / +2.21% |
| acquires a business | 152 | +1.04% | +1.71% | +1.40% | 53% | 1.86 | +0.32 / +2.25% |
| partnership | 250 | +1.12% | +0.93% | +0.94% | 53% | 1.60 | +1.66 / +0.27% |
| earnings results | 919 | −0.37% | −0.47% | −0.74% | 49% | 0.74 | |
| clinical trial results | 125 | +0.49% | −0.99% | −2.15% | 48% | 0.60 | |
| offering priced | 85 | −3.45% | −5.14% | −6.22% | 46% | 0.31 | −5.68 / −6.63% |

**> \$100M is efficient:** every type within ±0.9% at 30 min (contracts +0.54%, PF 1.82).

**Contracts, \$20-100M, inside** (172 trades, 105 tickers; without the top 5 +1.51%, without the top 10 +0.79%):
- **unknown counterparty +3.93% (n 111, win 65%) vs large well-known +0.12% (n 61)** — the "big name" contract is priced;
- value stated +3.28% vs not +1.77%; premarket +3.41% (n 139) vs post-market −1.39% (n 24);
- the first 10 s up ≥ 1%: +4.95% (n 80); flat: +0.87% (n 90).

**Speed matters** (premarket contracts; buy at release + L s; clip mean, win):

| L | → +5 min | → +30 min | → +60 min |
|---|---|---|---|
| 2 s | +2.71% (68%) | +3.37% (61%) | +2.87% |
| 5 s | +2.69% (68%) | +3.41% (61%) | +2.92% |
| 10 s | +2.38% (64%) | +3.15% (58%) | +2.62% |
| 30 s | +1.78% (56%) | +2.59% (49%) | +1.84% |
| 60 s | +0.82% (53%) | +1.58% (51%) | +0.83% |
| 120 s | 0.00% (50%) | +0.77% (46%) | +0.19% |

A latency-sensitive long: worth it inside ~10 s (a feed + an LLM call ≈ 2-5 s), half gone by 60 s, gone by 2 min.
⏭ Before anything is built: the spread / real fill in premarket, a second year (the trial has one), the year table by
month, and whether a headline keyword rule ("secures … order / contract / award") gets the same trades without an LLM.

### 10. Real fills for the contract long — the Oms ratchet beats taking (2026-11-29)

`pr_fill_sim.py` (Massive NBBO + the bulk trades tape around each release, the prevailing quote included; the fill core =
`flushfader_entry_sim.py`'s `run()`, executed from that file: the QUEUE model, 0.216 s latency, the live NBBO step) →
`data/news/pr_fill/sim.parquet`; `pr_fill_report.py` → `data/news/pr_fill/report.md`. \$5k a signal, the order
cancelled 60 s after the signal, fees maker +0.20c / taker −0.30c, exit at +30 min.

The premarket book is WIDE: the spread at the signal is 441 bp median (853 bp for 06:00 releases, ~280 bp at 04:00 /
08:00); at the +30 min exit 272 bp. Only ~100-200 of the 573 premarket contract releases fill at all within 60 s.

**Premarket contracts, signal at release + 3 s (an LLM label's latency)** — \$ for the year (573 signals):

| rule | fills | exit at the bid | exit at the mid | mid, w/o top 10 | win (mid) | H1 / H2 (mid) | t (by day) |
|---|---|---|---|---|---|---|---|
| take the ask ≤ s + 100 bp | 153 | \$9,360 | \$16,409 | −\$305 | 49% | \$11,010 / \$5,399 | 2.35 |
| take the ask ≤ s + 100 bp, spread ≤ 500 bp | 137 | \$12,750 | \$17,672 | \$958 | 53% | \$11,179 / \$6,493 | 2.55 |
| NBBO step 3 s ≤ s + 200 bp | 110 | \$11,409 | \$14,025 | \$1,264 | 60% | \$4,649 / \$9,377 | 2.80 |
| take1 3 s ≤ s + 200 bp | 111 | \$11,606 | \$14,483 | \$1,240 | 59% | \$4,567 / \$9,917 | 2.86 |
| **NBBO step 3 s ≤ s + 500 bp** | 117 | **\$16,476** | **\$19,588** | \$2,305 | 60% | **\$9,632 / \$9,956** | **3.13** |

(s = the NBBO mid at the signal; step 1 s / 5 s within ~10% of 3 s; a signal at + 1 s instead of + 3 s changes little for
the ratchets. The exit at the mid assumes a maker exit — optimistic; the bid is the floor.)

- **The ratchet beats taking**: the take pays ~45-110 bp over the mid on a 4% book and wins 31-36% at the bid; the
  ratchet waits for the price and wins 60% (mid exit). Adverse selection is small for contracts (the model return of the
  releases filled ≈ of those missed); for partnerships / acquisitions it is large (filled +0.3-0.9% vs missed +2.3-3.6%).
- **Still tail-carried**: without the 10 best fills the year is ~+\$2k. ~117 fills a year at \$5k ≈ \$140 a fill.
- ⚠ The Oms today PASSES entries outside RTH — premarket entries need the extended-hours limit order (Alpaca: limit +
  `extended_hours`), and a maker exit sim is the next refinement.

**Maker exits** (user 2026-11-29; `pr_fill_sim.py` v2 → `data/news/pr_fill_v2/`, report `report.md` there): at +30 min a
sell joins the ask and steps one tick every T s (the live NBBO step, mirrored), the rest taken at the bid after F s.
Premarket contracts, signal + 3 s, entry NBBO step 3 s ≤ s + 500 bp (117 fills):

| exit | \$ year | w/o top 10 | win | exit filled as maker | H1 / H2 | t (day) |
|---|---|---|---|---|---|---|
| the bid (taker) | \$16,554 | −\$317 | 42% | 0% | \$8,276 / \$8,278 | 2.69 |
| step 3 s, take after 60 s | \$17,565 | \$431 | 47% | 61% | \$8,871 / \$8,694 | 2.81 |
| step 3 s, take after 300 s | \$17,654 | \$520 | 48% | 81% | \$8,992 / \$8,662 | 2.83 |
| **step 10 s, take after 300 s** | **\$17,738** | \$634 | 50% | 80% | \$9,162 / \$8,576 | 2.85 |
| step 30 s, take after 300 s | \$17,636 | \$555 | 51% | 79% | \$9,201 / \$8,435 | 2.83 |

A maker exit adds ~\$1.1-1.2k a year (+7%) — less than the mid-exit bound (\$3k): ~20% of the exits still end at the
bid. The step barely matters (3 / 10 / 30 s). The year stays carried by its best ~10 fills. All three types together
(551 fills): \$6,965 at the bid → \$12,592 with the maker exit, but −\$8.9k without the top 10 — only contracts hold.


### 11. Buying the PULLBACK after a release spike — no, in the thin names (2026-11-29)

The user: "if a lot of them spike 10%, then maybe putting some limit orders in case they pull back to 5% or so might be
profitable". `pr_pullback.py` → `data/news/pr_study/pullback.md`: the 1 s tape; a spike = the first second within 5 min
of the release with VWAP ≥ p_0 × (1 + S); from then a resting buy limit at p_0 × (1 + P) for 30 min, filled when a
second's VWAP trades below it (at the limit); exit at the VWAP H s later. Returns BEFORE costs (a thin name's spread +
fees ≈ 1%). Extended hours, 110k releases, first per ticker-day:

| ADV | spike → limit | spikes | filled | +5 min | +30 min | +60 min | win @30 | H1 / H2 @30 |
|---|---|---|---|---|---|---|---|---|
| < \$1M | +10% → +5% | 2,236 | 80% | −1.71% | **−3.05%** | −3.63% | 30% | −2.81 / −3.25% |
| < \$1M | +10% → +0% | 2,236 | 56% | −0.89% | −1.87% | −2.36% | 40% | |
| \$1-5M | +10% → +5% | 857 | 79% | −0.36% | **−1.94%** | −2.64% | 33% | −1.54 / −2.26% |
| \$1-5M | +10% → +0% | 857 | 47% | −0.08% | −1.60% | −2.20% | 41% | |
| \$5-20M | +10% → +5% | 642 | 68% | +0.83% | −0.08% | −0.51% | 42% | +1.96 / −1.40% |
| \$5-20M | +5% → +2% | 1,273 | 65% | +1.18% | +1.08% | +0.63% | 50% | +1.80 / +0.52% |
| \$20-100M | +10% → +2% | 430 | 44% | +1.67% | +0.38% | +0.90% | 55% | −0.57 / +0.95% |
| < \$1M | +20% → +10% | 1,062 | 79% | −2.24% | −4.56% | −6.07% | 27% | |

**The fade does not stop at the limit**: in names under \$5M a +10% spike is filled at +5% four times in five, and
keeps falling (−2 to −3% at 30 min, before costs; the bigger the spike, the worse). The fill is the adverse
selection — the order fills exactly on the spikes that fail. Only \$5-20M with a shallow limit is positive before costs
(+1.1%, halves +1.8 / +0.5%), and that is below a thin name's cost. Regular hours have too few spikes to say (n 10-90).
The placebo (spikes with no release) is too rare (≤ 120) to use as a control.

### 12. ⭐ The fades ARE borrowable at IBKR — at a fee (2026-11-29; ⚠ the clipped means overstate — see §13)

IBorrowDesk API v2 (user subscribed: IBKR stock-loan history; `borrow_fetch.py` → `data/news/borrow/`, 3,503 of 5,000
units): daily OHLC fee / available 2025-12-01 → 2026-11-27 for the 1,846 tickers with a short-candidate release (names
< \$20M ADV), and 15-min snapshots from 2026-07-17 (IBKR updates ~08:50-16:39 ET only — a PREMARKET release is judged
on the previous day's 16:39 snapshot, never the day's open). `pr_borrow_join.py` → `data/news/borrow/report.md`.
Borrowable = IBKR's available ≥ the shares of a \$5k short before the release.

**Calibration** — the IBKR fee vs the Lightspeed ETB list that morning (1,388 releases): fee ≤ 0.5% → 83% on the ETB
list; 0.5-2% → 64%; 2-10% → 45%; 10-50% → 5%; > 50% → 1%. Yet IBKR had the shares for 92-100% of them in EVERY bucket.
An "ETB list" is the free-borrow subset; IBKR lends the rest at a price.

**Short P&L, +5 s → +30 min (the study's \$5k VWAPs), borrowable at IBKR before the release:**

| signal | borrowable / all | tradeable | short mean | median | win | H1 / H2 | fee median (annual) |
|---|---|---|---|---|---|---|---|
| reverse split | 371 / 552 | 176 | **+10.91%** | +9.74% | 74% | +14.81 / +8.94% | 25% |
| offering priced | 589 / 726 | 249 | +5.12% | +2.11% | 63% | +4.06 / +6.31% | 4% |
| clinical trial results | 1,977 / 2,117 | 409 | +3.69% | +2.19% | 68% | +3.71 / +3.67% | 2% |
| FDA / regulatory | 761 / 825 | 231 | +2.86% | +2.15% | 65% | +2.81 / +2.91% | 2% |
| offering proposed | 216 / 239 | 93 | +2.64% | +2.62% | 68% | +2.84 / +2.31% | 1% |
| up ≥ 5% at +10 s (other types) | 2,122 / 2,565 | 1,271 | +2.35% | +4.71% | 68% | +0.54 / +3.34% | 13% |

**The fade lives in the EXPENSIVE borrows**: by fee bucket the short makes ~0 or loses at ≤ 0.5% (reverse split −2.75%
n 5, offering priced −2.63% n 31, spikes −1.16% n 119) and +3 … +13% from 2% up (reverse split 10-50%: +13.1%, win 78%;
offering priced > 50%: +11.6%, win 75%). A free-borrow (ETB) list is close to useless for these shorts; IBKR's priced
borrow is the access. The fee is annual and accrues on positions held overnight — a 30-min round trip should pay none
(⚠ confirm for the broker used). ⚠ The inventory is the state BEFORE the news; it can be gone by the time we short.

**Does the inventory vanish after the release?** (the 2,033 intraday-sourced releases borrowable before; the first
snapshot after: ~54 min later for a premarket release — IBKR's first update is ~08:50 — and ~9 min in RTH.) Mostly no:

| | n | availability halved | below a \$5k short | fee up > 20% |
|---|---|---|---|---|
| CONTROL: 16:39 → next 08:50, no release either day | 24,832 | 9.4% | — | 1.2% |
| premarket release mornings, all | 1,501 | 13.3% | 3.1% | 2.3% |
| — offering priced | 108 | 19.4% | 7.4% | 8.3% |
| — up ≥ 5% at +10 s | 586 | 15.9% | 5.3% | 3.1% |
| — trial results / FDA | 569 / 210 | 10.5 / 11.4% | 0.9 / 1.0% | 1.1 / 1.0% |
| RTH releases (next snapshot ~9 min) | 94 | 2.1% | 1.1% | 2.1% |

A release takes a little more inventory than an ordinary night (13% vs 9% halved), most for priced offerings, but a
\$5k short is still there an hour later in ~97% of cases (offerings 93%). Where it went, the stock had more often ROSE
(gone 9.5% when the short lost vs 3-6% when it won) — the crowd shorts the spike. The first minutes stay unobservable
(15-min snapshots, none before 08:50).


### 13. ⭐ Real fills for the SHORTS: only the REVERSE SPLIT survives — and it is robust (2026-11-29)

`pr_fill_sim.py --side short` (→ `data/news/pr_fill_short/`; `pr_short_report.py` → `report.md`, `pr_short_stops.py` →
`stops.md`): the 3,320 short candidates IBKR could lend before the release (tape not dark, a print within 2 min). Entry
at release + 3 s on the MIRRORED book (a sell joining the ask, the NBBO step down, never below bid + 1 tick; `take1` also
hits a ONE-TICK bid), cancelled after 60 s; cover from +30 min joining the bid, the NBBO step 10 s, the ask taken after
300 s. \$5k a signal, UNCLIPPED dollars, venue fees in.

⚠ **Correction to §12**: its short means clip each return at ±50%, which hides the squeezes — SCKT 2026-08-10 0.41 →
2.66 within the 30 min (−\$29,089 on a \$5k short), GMM −\$17,380, PPCB −\$13,379, RADX −\$12,756, CNSP −\$11,386; the
20 worst fills are −\$186k of the −\$256k. And the model's \$5k VWAPs miss ~2.5 points of a 4-5% premarket spread (the
entry sells ~1% below f_5, the cover pays ~1.4% above f_1800): mean log return per fill +0.25%, not the model's +2.76%.

Entry NBBO step 3 s ≤ s − 500 bp, maker cover (\$ for the year):

| signal | fills | \$ | per fill | win | worst | w/o top 10 | H1 / H2 | t (day) |
|---|---|---|---|---|---|---|---|---|
| **reverse split** | 132 | **+\$17,923** | +\$136 | 64% | −\$1,091 | +\$4,340 | \$12,277 / \$5,646 | 3.55 |
| FDA / regulatory | 297 | +\$184 | +\$1 | 43% | −\$4,418 | −\$16,375 | | 0.02 |
| clinical trial results | 500 | −\$7,550 | −\$15 | 49% | −\$13,374 | | | −0.33 |
| offering proposed | 81 | −\$6,372 | −\$79 | 51% | | | | −1.31 |
| offering priced | 213 | −\$24,932 | −\$117 | 52% | −\$11,384 | | | −1.32 |
| up ≥ 5% at +10 s | 1,432 | −\$219,017 | −\$153 | 59% | −\$29,037 | | | −3.54 |

**Reverse split, entry `take1` 3 s ≤ s − 200 bp: 134 fills, +\$30,803, +\$230 a fill, win 71%, worst −\$479, without the
top 10 +\$16,949, H1 \$12,652 / H2 \$18,151, t 5.64** — no squeeze tail (a 30% stop never fires) and the spread is the
tightest of the signals (235 bp median). ⚠ `take1` hits the bid on a one-tick spread: not allowed under SSR (Rule 201,
the stock 10% below the prior close) — the pure maker step (+\$17.9k) is the SSR-safe floor.

**Stops do not rescue the rest**: covering by taking the ask at entry × (1 + 5 … 30%) makes every signal WORSE (all
signals: −\$240k → −\$311k at 30%, −\$424k at 5%) — in a 4-5% spread book a stop sells the spread on every whipsaw;
reverse split at 30% −\$1.3k (one stop), at 10% −\$7.9k. The thin-name fades are real in the mid prices and gone in the
book: the spread and the squeeze tail eat them.

**No-chase entries and patient covers** (user 2026-11-29: "we don't want to pay the spread"; `pr_fill_sim.py --side
short --types reverse_split --post 4400` → `data/news/pr_fill_short_rs/`, summary.csv): `join touch` = a sell joining
the ask that never goes below the signal's ask, `join mid` never below the signal mid; covers taking the ask only after
15 / 30 / 40 min.

| entry | cover | fills | \$ | per fill | win | worst | w/o top 10 | maker in / out | H1 / H2 | t |
|---|---|---|---|---|---|---|---|---|---|---|
| step 3 s ≤ s − 500 bp | take after 5 min | 132 | \$17,923 | \$136 | 64% | −\$1,091 | \$4,340 | 81 / 61% | 12,277 / 5,646 | 3.48 |
| step 3 s ≤ s − 500 bp | step 60 s, take after 40 min | 132 | \$21,002 | \$159 | 70% | −\$1,052 | \$6,666 | 81 / 83% | 13,258 / 7,744 | 3.91 |
| **join touch, 300 s** | step 30 s, take after 30 min | 57 | \$16,613 | **\$291** | **82%** | −\$362 | \$4,588 | **100 / 88%** | 6,078 / 10,535 | 3.94 |
| join mid, 300 s | step 60 s, take after 40 min | 74 | \$18,431 | \$249 | 76% | −\$553 | \$5,007 | 100 / 86% | 8,107 / 10,324 | 3.96 |
| take1 3 s ≤ s − 200 bp (⚠ SSR) | step 60 s, take after 40 min | 134 | \$34,249 | \$256 | 77% | −\$324 | \$19,781 | 47 / 73% | 14,007 / 20,242 | 5.85 |

The patient cover adds ~\$3k on every entry (83-96% of covers made). The no-chase entries are pure maker and sell
ABOVE the signal mid (+55 … +105 bp) — half the fills, twice the profit a fill. The 3 s step chases the fade (it sells
154 bp below the signal mid): the cost there was the chase, not the spread.


### 14. The big SQUEEZES and the post-market dormant long — not tradeable (2026-11-29)

The user: "is there anything in the reports for some of these big squeezes that indicates they would rip 5x? … take
advantage of these on the long side". 38 of 8,552 tradeable small-name releases doubled from +5 s to +30 min (SCKT ×6.3,
GMM ×4.1 "Indirect Investment in Anthropic", ROLR ×3.7 "Partners with Crypto.com", RADX ×3.4, PPCB ×3.1, …): almost all
DORMANT names (ADV mostly < \$0.5M, often < \$0.1M), under \$5, flat before (prior 30 min ≈ 0), released premarket
07:00-09:00, often up 5-35% at +10 s. **Nothing in the release separates them**: among the 567 dormant (< \$250k ADV)
releases up ≥ 5% at +10 s, 7.8% ran ≥ 50%, and every feature stays at 6.7-13% (named counterparty 8.2%, big name 7.7%,
deal value 9.3%, partnership 6.7%, acquisition 9.9%, trial 7.7%, "hot" words AI / crypto / quantum / defence no better;
first 10 s ≥ 15%: 10.5%, ADV < \$50k: 9.9%). A lottery.

**The post-market pocket was a VWAP artifact.** Model (unclipped, +5 s → +30 min \$5k VWAPs): post-market releases of
names < \$100k ADV +11.2% (n 110, median +3.7%, win 58%, both halves), falling with liquidity (\$100-250k +4.1%, \$250k-1M
+3.5%, \$1-20M +1.0%). Real fills (`pr_fill_sim.py --side long --types all --sess post --adv-max 1e6` →
`data/news/pr_fill_post/`, 5,080 post-market releases < \$1M ADV): the spread is **10.1% at the signal and 9.3% at the
exit** for < \$100k names (7% for \$100k-1M) — every rule LOSES: < \$100k −\$6.6k … −\$20.5k (win 22-30%, t −1.7 …
−3.4), \$100k-1M −\$25.6k … −\$102k; the pure-maker `join` entries buy below the mid (−190 … −340 bp) and still lose —
they fill on the way down.

### 15. Earnings: acceleration, profitability, guidance (2026-11-29)

The user: "look for acceleration. If a stock has a sharp increase in either sales or earnings in the latest quarter that
could be a positive surprise". A second Haiku pass on the earnings / preliminary releases (`pr_llm_earnings_batch.py`
→ `data/news/pr_llm/earnings_haiku55/facts.parquet`; 7,666 releases of the 1,985 tickers with a tradeable earnings
release, \$1.57): revenue / net income / diluted EPS for the period and a year earlier, stated growth, guidance.
`pr_earnings_tape.py` → `data/news/pr_study/earnings_tape.md`: growth = the stated numbers; ACCELERATION = this quarter's
YoY revenue growth − the same company's in its previous quarterly release 60-130 days earlier (3,095 have one). Buy +5 s
→ +30 min, the \$5k VWAPs, UNCLIPPED (a model return, not a fill sim).

| fact | < \$20M | \$20-100M | > \$100M |
|---|---|---|---|
| **guidance LOWERED** | −5.07% (72, win 26%) | **−6.14% (69, win 30%; H1 −7.86 / H2 −5.10)** | **−3.82% (68, win 25%; −5.77 / −3.17)** |
| guidance raised | +2.29% (158; +2.88 / +2.07) | +0.58% (233) | +0.06% (506) |
| net income TURNED positive | **+3.66% (124, win 61%; +3.74 / +3.59)** | +1.16% (72; +1.17 / +1.16) | +0.32% (68) |
| revenue growth > 50% YoY | +1.1% (272) | +2.1% (108; both halves +) | +0.2% (202) |
| revenue growth ≤ 0 | −2.0% (249) | −1.6% (156) | −0.4% (132) |
| revenue accel +10 … +25 pp | +3.32% (57, win 70%; +4.84 / +3.04) | +0.38% (40) | +0.21% (70) |
| revenue accel ≥ +25 pp | +1.4% (57) | +1.2% (32) | +0.7% (48) |
| revenue DECEL ≤ −20 pp | −4.19% (64; −5.46 / −4.05) | −0.2% (34) | −0.5% (43) |
| revenue decel 0 … −20 pp | −1.17% (177) | −2.07% (188; −2.47 / −1.91) | −0.75% (314) |

Acceleration helps at the margin but sharp acceleration (≥ 25 pp) is no better than moderate; the cleanest facts are
**profitability turning** (thin names) and **GUIDANCE LOWERED** — negative in every tier, both halves, 70-75% losers,
the only one that survives into > \$100M names (borrowable, tight books: a short candidate for a fill sim).

**Real fills (2026-11-29).** Borrow: IBorrowDesk daily + intraday for the 258 guidance-lowered tickers (407 units; 1,071
left) — 98-99% borrowable before the release in EVERY tier, fee median 0.3-0.4% (ETB-like). `pr_fill_sim.py --side
short --short-events data/news/borrow/guidance_lowered_short.parquet` → `data/news/pr_fill_gl/` (266 signals);
`--side long --events data/news/pr_study/earnings_long_events.parquet` → `data/news/pr_fill_earn/` (648). \$5k a signal,
signal + 3 s, unclipped dollars, fees in.

**⭐ GUIDANCE LOWERED short — survives in every tier, no squeeze tail** (entry NBBO step 3 s ≤ s − 500 bp, cover maker
step 30 s, the ask taken after 30 min):

| tier | fills | \$ year | per fill | win | worst | w/o top 5 | H1 / H2 | t |
|---|---|---|---|---|---|---|---|---|
| < \$20M | 47 | \$4,933 | \$105 | 72% | −\$548 | \$2,239 | 2,360 / 2,573 | 3.09 |
| \$20-100M | 47 | \$9,547 | \$203 | 72% | −\$206 | \$4,291 | 4,392 / 5,155 | 3.60 |
| > \$100M | 43 | \$6,059 | \$141 | 72% | −\$359 | \$2,065 | 2,454 / 3,605 | 2.72 |
| **all** | **137** | **\$20,539** | \$150 | **72%** | −\$548 | **\$14,533** | **9,206 / 11,333** | **4.60** |

(Taking the bid ≤ s − 100 bp: \$17.7k but one −\$3,030 fill; the no-chase `join mid` 300 s: 103 fills, \$14.8k, win 74%.)

**The earnings LONGS die on the book** (spreads ~5% below \$100M, ~3% above): turned profitable \$20-100M at best
+\$4,439 (47 fills, t 1.24, −\$1,245 without the top 5), < \$20M ≈ 0, > \$100M +\$2,184 (t 0.76); revenue acceleration
+10 … 25 pp −\$2.7k … +\$0.9k in every tier. The model's +3.7% / +3.3% was the spread.


**Sales breakout vs the last 4 quarters** (user 2026-11-29: "sales acceleration works better than earnings … sales exceed
the last 4 quarters by 50% or more"; `pr_sales_breakout.py` → `data/news/pr_study/sales_breakout.md`; the quarter's
revenue from the release, the prior 4 from Massive `/stocks/financials/v1/income-statements` FILED before the release;
4,538 USD quarterly releases with 4 prior quarters). Long, unclipped: revenue vs the MAX of the last 4 quarters ≤ −20%:
R30 −1.72% (382); 0 … 20%: −0.22% (976); 20-50%: +0.86% (250); **≥ 50%: +1.3% (139; 50-100% +1.36%, > 100% +1.31%)**.
By tier for ≥ 50%: \$20-100M **+2.54%** (33, win 58%, H1 +2.75 / H2 +2.18), < \$20M +2.52% (40, H1 +5.97 / H2 +0.44),
> \$100M +0.02% (66). Monotone and the right sign, but ~1-2.5% at 30 min — under the 3-5% spread of the names where it
shows; the earnings longs already failed on the book (above). The sales test is cleaner than EPS, as the user expected
(EPS acceleration was mixed), but not tradeable on its own.

**Real fills for the sales breakout** (user 2026-11-29; `pr_fill_sim.py --side long --events
data/news/pr_study/sales_breakout_sim_events.parquet` → `data/news/pr_fill_sales/` — the 607 releases ≥ 20% plus 700 random
< 20% as the control; \$5k, entry + 3 s, maker exit step 10 s / take after 5 min; `summary.csv`). Model ≥ 20% by tier:
\$20-100M +3.20% @30m (85, w/o top 3 +2.46%, median +1.75%, win 68%, H1 +3.26 / H2 +3.11), < \$20M +1.96% (84, H2 +1.18),
> \$100M −0.28% (217). With fills (spreads ~490 bp below \$100M, 285 bp above):

| set (entry step 3 s ≤ s + 500 bp) | fills | \$ year | per fill | win | worst | w/o top 5 | H1 / H2 | t |
|---|---|---|---|---|---|---|---|---|
| **\$20-100M, breakout ≥ 20%** | 67 | **\$8,001** | \$119 | 61% | −\$499 | \$3,322 | 4,235 / 3,766 | **2.93** |
| — and GUIDANCE RAISED | 22 | \$6,048 | **\$275** | **86%** | −\$303 | \$1,545 | 3,241 / 2,807 | 3.00 |
| — guidance not raised | 45 | \$1,952 | \$43 | 49% | | −\$1,258 | | 1.08 |
| \$20-100M control (< 20%) | 73 | −\$677 | −\$9 | 58% | | | | −0.18 |
| < \$20M, ≥ 20% | 78 | −\$1,815 | | | | | | ≈ −0.6 |
| > \$100M, ≥ 20% | 177 | −\$6,070 | | | | | | ≈ −1.3 |

The first 10 s do not help (up ≥ 0.5%: \$4.1k on 29; down: \$3.2k on 22; flat: \$0.7k). **A sales breakout with raised
guidance in a \$20-100M name is the earnings long** — small (~22 a year) but clean; the rest of the earnings longs do not
pay the spread.

### 16. Offerings priced and trials NOT met as shorts — no out of hours; ⭐ the RTH offering yes (2026-11-29)

The same pipeline (borrow for 173 more tickers + intraday, 233 units, 838 left; `data/news/borrow/offer_trial_short.parquet`;
`pr_fill_sim.py --side short` → `data/news/pr_fill_ot/`; 501 signals borrowable before the release). Borrowable: offerings
76-79% below \$100M (fee median 6.5% under \$20M), 95% above; failed trials 92-100%. Cover: maker step 30 s, the ask
taken after 30 min. \$ for the year at \$5k a signal:

| signal × tier | spread | take ≤ s − 100 bp | take1 3 s | step 3 s ≤ s − 500 bp | join mid 300 s |
|---|---|---|---|---|---|
| offering priced < \$20M (304) | 379 bp | −\$13,951 | −\$7,026 | −\$22,086 (worst −\$11,384) | −\$13,141 |
| offering priced \$20-100M (63) | 132 bp | +\$10,122 (46 fills, win 50%, t 2.08) | **+\$12,250** (47, win 57%, t 2.19; w/o top 5 +\$1,090) | +\$2,583 | +\$1,134 |
| offering priced > \$100M (38) | 60 bp | −\$3,853 | −\$2,498 | −\$2,643 | −\$2,523 |
| trial not met < \$20M (36) | 365 bp | +\$1,093 | +\$1,410 | +\$2,218 (t 1.20) | +\$790 |
| trial not met \$20-100M (40) | 391 bp | −\$4,470 | −\$3,508 | −\$3,583 | −\$2,835 |
| trial not met > \$100M (20) | 138 bp | −\$78 | −\$85 | +\$7 | −\$373 |

The model's −8% (offerings, \$20-100M) and −5% (failed trials, \$20-100M) are not there for a short entered at +3 s:
the drop is in the first seconds. Only the priced offering in \$20-100M names pays — and only by TAKING the bid (the
makers miss the fall), carried by its top 5, with SSR in the way once the stock is 10% under the prior close. Not a system.

**⭐ But the REGULAR-HOURS offering is a short** (user: "what about offerings during RTH?"; the same sim, sess = rth): 47
borrowable signals a year (38 under \$20M, 6 at \$20-100M, 3 above). The book is tight in RTH (spread median 80 bp under
\$20M, 22 bp at \$20-100M), no news halt at the release (0%), and the fall is SLOWER than out of hours — median −1.1% at
+10 s, −5.2% at +60 s, −8.8% at +5 min, −10.2% at +30 min — so an entry at +3 s is in time. Model (+5 s → +30 min,
unclipped): < \$20M +19.7% (49, median +15.7%, win 76%, worst −12.5%), \$20-100M +16.3% (13).

| RTH priced offerings, entry | cover | fills | \$ year | per fill | win | worst | w/o top 5 | H1 / H2 | t |
|---|---|---|---|---|---|---|---|---|---|
| take the bid ≤ s − 500 bp | maker, take after 30 min | 47 | **\$23,532** | \$501 | 60% | −\$1,054 | \$9,652 | 17,639 / 5,893 | 3.47 |
| take1 3 s ≤ s − 200 bp | maker, take after 30 min | 44 | **\$20,548** | \$467 | 64% | −\$776 | \$7,639 | 16,100 / 4,448 | 3.41 |
| step 3 s ≤ s − 500 bp | maker, take after 30 min | 36 | \$10,825 | \$301 | 58% | −\$776 | \$641 | 10,467 / 358 | 2.16 |
| join mid 300 s | maker, take after 30 min | 22 | \$7,905 | \$359 | 59% | −\$195 | −\$231 | 6,937 / 968 | 1.84 |

Extended-hours offerings, the same rules: −\$17.8k … −\$33.0k (worst −\$11.4k). In RTH the bid is cheap to hit and the
maker misses the slide. ⚠ Small (47 a year) and the second half is much weaker (H2 \$4-6k vs H1 \$16-18k); SSR — Rule 201
is triggered by a 10% drop from the PRIOR CLOSE, and a stock already down that much on the day cannot have its bid hit
(not checked yet: the prior close is not in the event table).


**SSR checked** (`pr_ssr_state.py`: the prior close = the last 1 s VWAP ≤ 16:00 of the previous tape day; SSR on if a
second today up to the signal traded ≤ 90% of it, or the previous day did vs its own prior close →
`data/news/borrow/offer_trial_rth_ssr.parquet`): **SSR was ON at 49% of the RTH offering signals** (36% of failed
trials) — and the money was there: hitting the bid made \$20,237 on the 23 SSR-on signals (not allowed) and \$3,295 on the
24 SSR-off ones (t 1.10). SSR-AWARE (hit the bid when allowed, else the maker rule):

| rule | fills | \$ year | per fill | win | worst | w/o top 5 | H1 / H2 | t |
|---|---|---|---|---|---|---|---|---|
| take1 3 s / SSR: step 3 s ≤ s − 500 bp | 39 | \$13,334 | \$342 | 62% | −\$776 | \$3,151 | 11,267 / 2,067 | 2.62 |
| take ≤ s − 500 bp / SSR: step 3 s | 39 | \$12,610 | \$323 | 56% | −\$1,054 | \$1,866 | 11,397 / 1,213 | 2.32 |
| take ≤ s − 500 bp / SSR: join mid 300 s | 34 | \$11,471 | \$337 | 56% | −\$1,054 | \$1,757 | 9,265 / 2,207 | 2.26 |

On SSR days the MAKER works (join mid / touch 300 s: 10 fills, \$8.2-8.3k, \$820 a fill, win 70%) — a stock already
10% down that prices an offering keeps sliding into the resting offer. **Verdict: marginal** — ~\$13k a year, carried by
its top 5, and the second half is nearly flat (\$1-2k). A watch-list item, not the book.
**Failed trials in RTH: no** — 22 signals a year, every rule −\$1.3k … −\$2.1k (win 35-53%), SSR or not.


**SSR-AWARE rules** (user 2026-11-29: "let's give this a try" — hit the bid when allowed, rest an offer under SSR;
`data/news/borrow/ssr_aware_rules.csv`). The reverse-split shorts were SSR-on at 46% of their signals too (today 26%,
carried 28%; `reverse_split_ssr.parquet`). Pre-specified rule ★ = `take1 3 s` / SSR: `join touch 300 s`; neighbours
shown so the choice is not fitted. Cover: maker step 30 s, the ask after 30 min.

| set | rule | fills | \$ year | per fill | win | worst | w/o top 5 | H1 / H2 | t |
|---|---|---|---|---|---|---|---|---|---|
| RTH offerings (47) | take1 everywhere — ILLEGAL under SSR | 44 | \$20,548 | \$467 | 64% | −\$776 | \$7,639 | 16,100 / 4,448 | 3.41 |
| | ★ take1 / SSR: join touch | 34 | \$12,324 | \$362 | 62% | −\$776 | \$3,150 | 9,307 / 3,017 | 2.61 |
| | take1 / SSR: step 3 s | 39 | \$13,334 | \$342 | 62% | −\$776 | \$3,151 | 11,267 / 2,067 | 2.62 |
| reverse splits (254) | take ≤ s − 500 bp everywhere — ILLEGAL | 225 | \$47,158 | \$210 | 64% | −\$832 | \$39,213 | 21,968 / 25,190 | 6.58 |
| | ★ take1 / SSR: join touch | 90 | \$17,682 | \$196 | 74% | −\$362 | \$9,728 | 8,489 / 9,193 | 3.98 |
| | **take ≤ s − 500 bp / SSR: join mid** | **162** | **\$34,534** | \$213 | 66% | −\$743 | **\$25,464** | **17,750 / 16,784** | **5.58** |
| | take ≤ s − 500 bp / SSR: join touch | 153 | \$32,910 | \$215 | 67% | −\$743 | \$24,232 | 15,980 / 16,929 | 5.44 |
| | take ≤ s − 500 bp / SSR: step 3 s | 182 | \$33,197 | \$182 | 63% | −\$743 | \$24,159 | 19,564 / 13,633 | 5.47 |
| | maker only (join mid, legal always) | 74 | \$18,387 | \$248 | 76% | −\$553 | \$9,811 | 7,998 / 10,388 | 3.94 |

**The reverse-split short, SSR-legal: ~\$33-35k a year** — hit the bid down to the mid − 5% when SSR is off, rest a
maker offer when it is on; the three SSR fallbacks agree within \$1.6k, the halves are even and the top 5 carry little
(\$24-25k without them). The RTH offering stays marginal (\$12-13k, second half \$2-3k).


**Under SSR: an offer ONE TICK ABOVE THE BID** (user 2026-11-29; `pr_fill_sim.py` rule `peg inside`: the sell re-pegged to
bid + 1 tick on every quote, never below the mid − 5%, live 60 / 300 s — inside the spread with no queue ahead when it
is wider than a tick, on the ask when it is one tick; `data/news/borrow/ssr_peg_rules.csv`):

| set | SSR-on signals: rule | fills | \$ | per fill | win |
|---|---|---|---|---|---|
| reverse splits (118 SSR-on) | **peg inside 300 s** | 94 | **\$22,280** | \$237 | 69% |
| | join mid 300 s | 44 | \$14,307 | \$325 | 82% |
| | step 3 s | 64 | \$12,970 | \$203 | 69% |
| RTH offerings (23 SSR-on) | peg inside 300 s | 17 | \$10,850 | \$638 | 65% |
| | join mid 300 s | 10 | \$8,176 | \$818 | 70% |

**Reverse split, SSR-aware: take the bid ≤ s − 500 bp / SSR: peg inside 300 s — 212 fills, \$42,507 a year, win 64%,
worst −\$1,335, w/o top 5 \$33,521, H1 \$22,190 / H2 \$20,317, t 5.66** (peg 60 s: \$38,531, worst −\$743). The RTH
offering with the peg: \$14.1-14.9k (H2 \$2.3-3.1k) — still marginal.


### 17. ⭐ The DEEPLY DISCOUNTED offering is a short; the mild one is a squeeze trap (2026-11-29)

The user: "analyze the offerings to see which ones are heavily dilutive like the WFF one … isolate the really heavily
dilutive offerings". `pr_dilution.py` → `data/news/pr_study/dilution.md`, `dilution_events.parquet`: 1,120 priced
offerings, every tier and session; shares outstanding point-in-time from Massive `/v3/reference/tickers/{T}?date=` the day
before (100% found; cached `data/news/pr_study/shares_out/`), the price in 78%. dilution = (offered shares + warrants ×
the zero-price multiplier) / shares outstanding; discount = offer price / the last trade − 1; effective discount counts
the zero-price shares (WFF: \$1.50 / 9 shares = \$0.167 → −90%).

**Model** (short +5 s → +30 min, \$5k VWAPs, unclipped): dilution ≤ 10% −0.1% (119), > 100% **+15.9%** (106, win 75%,
H1 +15.5 / H2 +16.3); discount 0 … −10% +0.5% (123), ≤ −30% **+20.2%** (83, win 77%, +20.2 / +20.2); effective discount
≤ −50% **+26.7%** (41). By session: RTH +18.1% (65), premarket +4.6%, post −1.9%, overnight +0.9%.

**Real fills** (the SSR-aware short: hit the bid ≤ s − 500 bp, under SSR the `peg inside` 300 s offer; maker cover 30 s,
the ask after 30 min; `data/news/pr_study/dilution_fills_discount.csv`). The DILUTION test alone fails — it lets in
big placements at little or no discount, which squeeze (CNSP priced at \$2.30 vs \$2.36 → \$8.25: −\$11,296; SWVL −\$4,760;
ZBAO a placement at a 112% PREMIUM −\$3,701). The DISCOUNT is the separator:

| filter | sessions | signals | fills | \$ year | per fill | win | worst | w/o top 5 | H1 / H2 | t |
|---|---|---|---|---|---|---|---|---|---|---|
| **effective discount ≤ −30%** | all | 48 | 38 | **\$20,811** | \$548 | **76%** | −\$2,211 | \$8,657 | 13,763 / 7,048 | **3.38** |
| | extended | 35 | 28 | \$9,598 | \$343 | 75% | −\$2,211 | \$1,385 | 4,486 / 5,112 | 2.21 |
| | RTH | 13 | 10 | \$11,213 | \$1,121 | 80% | −\$564 | \$900 | 9,277 / 1,936 | 2.69 |
| effective discount ≤ −20% | all | 76 | 62 | \$21,954 | \$354 | 71% | −\$2,211 | \$9,800 | 14,336 / 7,618 | 3.27 |
| eff. discount ≤ −20% & dilution ≥ 25% | all | 41 | 31 | \$20,569 | \$664 | 81% | −\$2,211 | \$8,414 | 14,174 / 6,394 | 3.54 |
| CONTROL: effective discount > −10% | all | 208 | 186 | **−\$50,409** | −\$271 | 38% | −\$11,298 | | −28,279 / −22,129 | −2.95 |

The deep discount works in and out of hours; the mild discount loses \$50k a year — that is where the offering
squeezes live. ⚠ ~50-75 signals a year; the offer price must be read from the text (the LLM's ~3 s, or a regex on
"priced at \$X").

### 18. MRNA 2026-08-19 — one of the year's best news trades, and why it is not a rule (2026-11-29)

Lance named it (the user: "16th August"; 08-16 was a Sunday). The release: **Wed 2026-08-19 06:45 ET, "Merck and Moderna
Announce Phase 3 INTerpath-001 Trial of Intismeran Autogene Plus KEYTRUDA® Met Endpoints of Recurrence-Free Survival"**
— tagged MRK and MRNA, so outside the single-ticker study. MRNA (prior ADV ~\$240M, prior close \$62.96) on the 1 s
tape: +2.0% at +10 s, +9.2% at +60 s, **+10.5% at +5 min**, +41.7% at +10 min, +57.6% at 07:00, +83.6% at the open,
+135% at 11:00, **+177.5% at 15:59** (\$174.74; Business Insider's "Soars 177%"), high \$194.72 at 16:32; \$28.4 bn traded.
Buy at +5 min, sell at the close: **+151%**. Next closes \$133-145.

**Does a liquid name that is already up at +5 min keep going to the close?** (595 releases in \$20M+ names, pre/RTH,
up ≥ 5% at +5 min; buy at the \$5k VWAP from +5 min, sell at the 16:00 last; `momentum_to_close`): NO — the opposite.
\$20-100M up ≥ 20%: **−13.45%** to the close (49, win 18%, H1 −10.0 / H2 −15.5); > \$100M up 10-20%: −3.48% (44, win 27%).
Heavy early volume marks the FADES, not the Modernas: first-5-min dollar volume 10-30% of ADV −9.0% (42), > 30% −19.4%
(15); "still rising from +1 to +5 min" ≥ 5% −3.2% (201). Phase-3 successes (430, single-ticker) up ≥ 10% at +5 min: >
\$100M +3.4% to the close (5, win 80%), \$20-100M +5.4% mean / −7.5% median (8) — KOD 2026-09-28 +117% after +5 min,
CYTK −9.5%. One event does not make a rule; what made MRNA was the readout itself (a pivotal Phase 3 of an mRNA cancer
vaccine with Merck, in a name the market had written off) — judgement, not a tape feature. The data's repeatable
side is the mirror: **big early pops in liquid names fade into the close** (a short candidate — liquid, borrowable).

### 19. A trial's opportunity vs the market cap — priced in the first seconds (2026-11-29)

The user: "see how much a successful phase 3 trial could add in sales to the company and compare that to the market cap".
A third Haiku pass on 2,373 phase-2/3 readouts (`pr_llm_trial_batch.py` → `data/news/pr_llm/trials_haiku55/`, \$0.40):
STATED facts (indication, market size / patients / peak sales as the release states them, pivotal, endpoint type, HR,
p, filing plan, a large-pharma partner, approved products) and ONE judgement, the model's peak-sales estimate.
`pr_trial_value.py` → `data/news/pr_study/trial_value.md` (market cap: Massive the day before).

- Releases almost never state the opportunity: market size 2%, peak sales 1%, patients 18%. The model's estimate: 88%.
- **Phase 3 MET, by estimate / market cap** (long; R30 = +5 s → +30 min; day = the last trade before → close):
  ≤ 0.1× R30 +0.4% (379), day +0.2%; 0.1-0.3× R30 +5.4% (115), day +4.7%; 1-3× R30 **−5.6%** (50), day **+8.7%**;
  > 3× R30 **−12.4%** (33), day +4.1%. The bigger the opportunity vs the company, the bigger the instant jump — and the
  harder it fades after +5 s. The ratio is priced in the first seconds; after that it is a fade signal, not a buy.
- Overall survival as the endpoint: day +9.3% (52), R30 +2.1%, to the close +1.4% (H1 +6.1 / H2 −0.7) — small, unstable.
- A large-pharma partner, pivotal design, approved products: none separates the post-entry return (±1%).
MRNA (the motivating case) is not in this set — a joint MRK/MRNA release (multi-ticker).

### 20. ⭐ Multi-ticker releases: M&A targets close the gap to the deal price (2026-11-29)

The user: "why were multi ticker releases excluded?" — `pr_tape_report.load()` keeps n_tickers == 1 (attribution: Benzinga
tags every company MENTIONED; the LLM mask hides one company; law-firm spam tags dozens). That dropped 17,636 of 216,825
releases — most M&A ("Vertex to Acquire Crinetics": CRNX +101% at +5 min; "EnerSys to Acquire Ultralife … All-Cash": ULBI
+144%), contracts with listed counterparties (EDBL × Walmart +136%) and joint readouts (MRK/MRNA). A fourth Haiku pass
(`pr_llm_multi_batch.py` → `data/news/pr_llm/multi_haiku55/`, 15,259 releases with 2-5 tickers, \$2.19, NOT masked):
each ticker's ROLE (issuer, target, acquirer, merger partner, customer, supplier, partner, investor, mentioned only, not
in text) and the deal / contract / readout facts. `pr_multi_tape.py` → `data/news/pr_study/multi_tape.md`
(26,814 ticker-day rows; 8,241 "mentioned only", 2,510 "not in text" — the attribution problem was real).

⚠ Target rows are dominated by follow-ups (votes, closings) and by merger-investigation spam the ad filter missed ("Are
AUUD, CZR, AIRI Obtaining Fair Deals for their Shareholders?" — old deals, 200%+ "gaps" that never close).

**Cash takeover ANNOUNCEMENTS** (the target, a stated per-share cash price, a definitive agreement, premium ≥ 10% over the
last trade, spam / litigation out, the first release per target): 28 a year (16 premarket, 6 post, 3 overnight; median
premium +30%). **79% of the premium is priced by +5 s**; the median gap LEFT to the deal price is 3.7%. Long +5 s → +30 min:

| gap left at +5 s | n (tradeable) | +5 min | +30 min | win | share of the gap captured |
|---|---|---|---|---|---|
| ≤ 2% | 5 (3) | | −0.9 … +6.0% | | — |
| 2-5% | 9 (3) | +1.2% | +1.2% | 100% | 21% |
| 5-10% | 5 (4) | +5.3% | +3.9% | 75% | 57% |
| **≥ 10%** | 9 (5) | +9.6% | **+10.6%** | **100%** | **88%** |

(Gilead / Arcellx: the gap 27.5% at +5 s, +26.2% by +30 min; Vertex / Crinetics 12.3% → +10.8%; onsemi / Synaptics 11.9% →
+11.1%.) Merger arbitrage on fast-forward: a known price to converge to, in a book that cannot reprice in five seconds.
Tiny (15 tradeable a year) — a rule to wire, not a book. Other roles: acquirers ±1% (stock deals −1.5% median);
issuers naming a listed customer, < \$20M R30 +3.3% (110) but −0.25% without the top 3; joint Phase 3 MET in > \$100M names
to the close +16.0% (10 — MRNA dominates).

### 21. The FAST burst fade in names under \$20M — no: the time-stopped half chases the squeeze (2026-11-29)

The user: "for stocks that are under 20m dollar volume, but up 10% in 1-10s … selling them on the ask … halfway to the
pre-burst level as the target with a 5m time stop … after the time stop … a ratchet maker order to exit … getting in at the
ask only for 10-30s". `pr_burst_fade.py` → `data/news/pr_study/burst_fade.md`, `burst_fade_sim.parquet`: the 1,042
borrowable short candidates (IBKR before the release) whose last trade at +1 / 2 / 5 / 10 s was ≥ 10% over p_0; 899 with
cached quotes + prints (`data/news/pr_fill_short`). Entry: a sell resting AT the ask (following it up, never below the
signal's ask) for 10 / 20 / 30 s — SSR-legal; target a resting buy at entry − H × (entry − p_0); at the stop the NBBO-step
ratchet maker (3 / 10 s), never crossing; open at the end of the data → taken. \$5k, unclipped. Spread at the signal
median 645 bp; the burst at the signal +16.7%.

**Every one of 54 variants loses: −\$48.8k … −\$75.4k a year, win 61-79%, t −1.7 … −3.2.** The spec (H 0.5, stop 5 min,
ratchet 10 s, live 30 s): 484 fills, −\$60,262; **272 hit the target (+\$339 each, +10%), 209 reach the stop and the
ratchet covers a rising stock (−\$730 each; the cover 6.5% above the entry median, 49% at p90; worst −\$9,750)**. A wider
stop (10 min) or a smaller target (⅓) lifts the win rate to 79% and still loses \$49-56k; the tight-spread names (< 500 bp)
lose most (−\$235 a fill) — real interest keeps running. Bursts ≥ 25% at the signal are positive in 52 of 54 variants
(spec live 30 s: 69 fills, +\$11,860, win 80%, H1 \$5.3k / H2 \$6.6k, t 1.85) but ≥ 20% loses in all 54 and ≥ 30% is
weaker — a threshold cliff found after the fact, not a rule. The < \$20M burst stays a guard, not a trade.

**The FADER exit instead** (user: "solely use the 5m-10m lows as our trailing exit as in the fader systems … remove the
timestop and the halfway"; `pr_burst_trail.py` → `data/news/pr_study/burst_trail.md`): the same entries; the only exit a
resting buy at the trailing 5 / 10-min low of the 1 s tape, covered when a second trades below it, held to 20:00 if never.
**Every variant loses again: −\$62.5k … −\$79.5k a year** (win 69-71%, t −2.1 … −3.0, worst −\$14.2k; none reached the end of
the day — median hold 5 / 10 min). A squeeze is not escaped, only realised later: the trailing low rises with the stock
and the first pullback covers far above the entry. Post-market bursts are the worst (−\$257 a fill, win 51%), premarket
−\$113 (win 76%); bursts ≥ 25% again positive (+\$7.9k on 69) — the same post-hoc slice. Verdict unchanged: in names
< \$20M the burst's tail beats any exit tested (time stop + ratchet, the half-way target, the trailing low).

### 22. The PROFIT FACTORS of the book (user 2026-11-30: "for each of our news trading systems, what were their profit factors?")

`pr_book_pf.py`: each candidate's fills recomputed per fill with the exact rules above (the dollar totals match §10-17).
Real fills, venue fees in, \$5k a signal, one year (2025-12 → 2026-11). PF w/o top 5 = the year without its 5 best fills;
H1 / H2 split at 2026-05-25.

| system | fills | \$ year | PF | PF w/o top 5 | win | avg win / loss | PF H1 / H2 |
|---|---|---|---|---|---|---|---|
| reverse split short (SSR-aware: take ≤ s − 500 bp / SSR: peg inside 300 s) | 212 | \$42,507 | **3.85** | 3.25 | 64% | \$422 / −\$196 | 7.80 / 2.75 |
| — maker only (join mid 300 s; legal always) | 74 | \$18,431 | 10.6 | 6.15 | 76% | \$363 / −\$106 | 36.5 / 7.13 |
| guidance-lowered short (step 3 s ≤ s − 500 bp) | 137 | \$20,539 | **5.61** | 4.26 | 72% | \$252 / −\$117 | 8.54 / 4.50 |
| deep-discount offering short (eff. discount ≤ −30%, SSR-aware) | 38 | \$20,811 | **4.59** | 2.49 | 76% | \$918 / −\$644 | 180 / 2.23 |
| — CONTROL: mild discount (> −10%) | 186 | −\$50,409 | 0.36 | 0.24 | 38% | \$411 / −\$682 | 0.22 / 0.48 |
| RTH offering short (SSR-aware) | 39 | \$13,334 | 4.99 | 1.94 | 62% | \$695 / −\$223 | 8.34 / 2.14 |
| contract long, premarket (step 3 s ≤ s + 500 bp, maker exit) | 117 | \$17,738 | **5.83** | 2.67 | 50% | \$369 / −\$62 | 9.63 / 4.29 |
| sales breakout long, \$20-100M | 67 | \$8,001 | 2.97 | 1.82 | 61% | \$294 / −\$156 | 2.57 / 3.75 |
| — with guidance raised | 22 | \$6,048 | 16.2 | 4.89 | 86% | \$339 / −\$132 | 37.2 / 10.1 |

The M&A gap (§20) has no fill sim (15 tradeable a year; the model's ≥ 10% gap won 5 of 5).

- **High, as expected: 3-6 for the main books** — the news shorts and the contract long are small-loss / large-win
  books (the contract long wins only half its trades but loses \$62 on the average loser).
- **⚠ Read them as upper bounds.** One year, and each rule (the SSR fallback, the −30% discount, the 500 bp ceiling,
  guidance raised) was chosen on that same year. Without the top 5 the PFs fall to 1.8-4.3, and **H2 is lower than H1
  in every book but the sales breakout** (the reverse split 7.8 → 2.75, the deep discount 180 → 2.2). The second year
  of history (Benzinga's archive back to 2010, after a license) is the out-of-sample test.
- PFs of 10-16 on 22-74 fills are small samples, not edges of that size.

### 23. NewsWare vs Benzinga — the same wires, side by side (2026-11-30, the NewsWare trial)

NewsWare's trial key reaches back only to **2026-05-30** (a rolling ~6 months); the archive depth of a paid plan is
unknown. `newsware_download.py` (184 UTC days, 608 MB, PR Newswire / GlobeNewswire / Accesswire / Business Wire /
Newsfile) → `newsware_vs_benzinga.py` (match = same wire + normalized headline, nearest within ±2 h) → `compare.md`;
`newsware_tape_check.py` → `tape_check.md`; `newsware_clock_split.py` → `clock_split.md`; `newsware_book_gap.py`.
All in `data/news/newsware/` (⚠ the trial's terms: delete when it ends).

**Coverage, 2026-05-31 → 11-26** (NewsWare's 14,083 PR Newswire continuation chunks "… -2-" set aside):

| wire | NewsWare | Benzinga | matched | Benzinga's in NewsWare |
|---|---|---|---|---|
| Business Wire | 51,786 | 51,792 | 50,436 | 97% |
| GlobeNewswire | 79,356 | 76,541 | 73,314 | 96% |
| PR Newswire | 147,874 | 100,730 | 98,403 | 98% |
| Accesswire | 70,528 | 6,448 | 6,328 | 98% |
| Newsfile | 11,151 | 10,017 | 3,111 | 31% |

- NewsWare's extras are noise for us: Accesswire / GlobeNewswire law-firm ads (90%+), PR Newswire's UK RNS
  ("REG-… Net Asset Value"), foreign-language and international releases, Canadian Newsfile listings.
- Benzinga alone: 13,936, 94% of its Newsfile part law-firm ads. Non-ad, US-style ticker, nothing at NewsWare within
  10 min on the same wire + ticker: **1,676 in six months** (~1.5% of the matched), mostly Canadian juniors and
  foreign ADRs (HUTCHMED, Roche), "NYSE Content Update" fluff; Benzinga's "/C O R R E C T I O N" items carry a
  different headline.
- Tickers: identical sets on 87% of the pairs; NewsWare tags more (56% vs 47% of items). Body: NewsWare 6,320 chars
  median vs 8,023 — long PR Newswire releases come in chunks, to be stitched before an LLM reads them.

**The clocks.** NewsWare carries three: `publicationTime` (the wire's stamp), `receivedTime` and `creationTime`
(its own, nanoseconds). Benzinga's `created` is a whole minute on 90% (100% PR Newswire / Business Wire / Accesswire /
Newsfile). NewsWare received − Benzinga created, matched pairs: Business Wire p50 0.08 s, p95 1.8 s; GlobeNewswire
0.03 / 0.8 s — the same instant. **PR Newswire: only 31% within 2 s, 35% ≥ 30 s** (p50 11 s, p95 89 s); Newsfile
p50 28 s.

Who is right where they differ — the 1s tape, 10,535 single-ticker extended-hours releases (≥ \$20k in the window):

| g = NW received − BZ created | n | mean share of the window's \$ per second: in [−g, 0) | [0, +2] | peak second (vs NW receipt) |
|---|---|---|---|---|
| < 2 s | 8,781 | — | 5.49% | 0 |
| 2-10 s (705 of 1,008 PR Newswire) | 1,008 | 3.92% | 1.45% | **−2** |
| 10-30 s | 386 | 1.04% | 1.40% | 0 |
| ≥ 30 s | 358 | 0.28% | 3.59% | 0 |

Per release, g ≥ 20 s (405): the tape moved first in the 20 s after Benzinga's stamp on 13.8%, after NewsWare's
receipt on ~50% — placebo (stamps agree, a fake stamp 40 / 60 s earlier) 7.1% / 63%. So:
1. **g ≥ 10 s: Benzinga's stamp is EARLY** — the wire's dated minute, not the dissemination; the market reacts at
   NewsWare's receipt (~7 pp excess at the Benzinga stamp: a minority where NewsWare was genuinely late).
2. **g 2-10 s: NewsWare is LATE** — the tape peaks 2 s before its receipt, i.e. somebody had PR Newswire ~2-8 s
   sooner. A live-latency cost on PR Newswire, ~10% of its tradable releases.
3. Seconds-precision is not the issue: `receivedTime` is nanoseconds, the tape is 1 s.

**By month (the vendor said its feed was optimized from August 2026):** PR Newswire `receivedTime − publicationTime`
p75 56 s / 53 s in June / July (22-23% over 60 s), 10.5 s in August, **0.7 s from September on** (0% over 60 s). But
the gap to Benzinga's stamp did not close the same way (≥ 2 s on 91% → 56%, ≥ 30 s 44% → 30%; Benzinga's dated minute
remains), and on the tape the "NewsWare late" bin is only slightly better: g 2-10 s is 23-32% of the tradable PR
Newswire releases every month; Sep-Nov peak at −1 s (Jun-Jul −2 s), the share of the window's \$ per second in [−g, 0)
3.45% vs 1.61% in [0, +2] (Jun-Jul 3.85% vs 1.14%). Somebody still has ~8% of tradable PR Newswire releases 1-4 s
before NewsWare.

**Lookahead, or a slow market?** (user 2026-12-01; `newsware_clock_frame.py` → `clock_frame.md`). A slow reaction to
a release public at Benzinga's stamp would sit at a fixed lag after that stamp; it has no reason to land on the second
NewsWare received it. Volume profiles in both frames, extended-hours single-ticker releases:

| g | n | NW frame: peak s | peak, % of the window's \$ /s | [−g, 0) /s | baseline /s | BZ frame: peak s | peak % |
|---|---|---|---|---|---|---|---|
| 10-20 s | 238 | 0 | 2.39 | 0.97% | 0.15% | +1 | 2.66 |
| 20-40 s | 177 | 0 | 4.54 | 0.43% | 0.15% | +17 | 1.34 |
| 40-60 s | 121 | 0 | 6.77 | 0.27% | 0.12% | +50 | 2.49 |
| 60-90 s | 157 | 0 | 7.97 | 0.20% | 0.15% | −17 | 0.91 |

From 20 s up the reaction is pinned to NewsWare's receipt, gets SHARPER as the gap grows, and wanders with g in the
Benzinga frame; the seconds before the receipt trade near baseline. So the release was not public at Benzinga's stamp:
a sim that enters at stamp + 3 s trades before the news exists — a lookahead, not a slow market. Below ~15 s it is the
other way round (the Benzinga-frame peak at +1 s, heavy trading before NewsWare's receipt): the stamp is about right and
NewsWare is late — there the NewsWare-keyed arm understates. The live race (`live_news_race.py`) will show when
Benzinga's stream actually DELIVERS these releases relative to its `created`.

⚠ **The research consequence — measured** (2026-12-01; `newsware_rekey.py build` → `run.sh` → `report` →
`data/news/newsware/rekey/report.md`). Every book's events NewsWare also has (the overlap), simulated twice with the same
selection, rules and code: t0 = Benzinga `created` (bz) vs NewsWare `receivedTime` (nw). The bz arm reproduces the
book's overlap numbers exactly (reverse split 134 fills, \$20,129).

| system | bz fills | bz \$ | bz PF | nw fills | nw \$ | nw PF | \$ change |
|---|---|---|---|---|---|---|---|
| reverse-split short (SSR-aware) | 134 | 20,129 | 2.76 | 129 | 16,500 | 2.27 | **−18%** |
| guidance-lowered short | 94 | 11,328 | 4.50 | 96 | 12,505 | 4.89 | +10% |
| deep-discount offering short | 20 | 7,198 | 2.29 | 20 | 6,910 | 2.54 | −4% |
| RTH offering short | 17 | 1,283 | 1.71 | 17 | 1,280 | 1.70 | 0% |
| contract long (premarket) | 58 | 8,759 | 4.61 | 60 | 9,301 | 4.85 | +6% |
| sales breakout long | 27 | 3,763 | 3.75 | 29 | 3,283 | 3.10 | −13% |
| control: mild-discount offering | 91 | −20,482 | 0.50 | 91 | −19,789 | 0.52 | |
| **the six systems** | | **52,460** | | | **49,779** | | **−5%** |

The lookahead is real but small: the book keeps ~95% of its dollars and every PF stays well above 1. It concentrates in
the reverse split (its gapped fills \$3,848 → \$2,084; PF 2.76 → 2.27). The nw arm is itself slightly pessimistic:
on the 2-15 s gaps NewsWare was LATE (above), so its later clock enters after the market moved. ⏭ For the months
NewsWare does not cover: haircut the reverse split ~20% and the sales breakout ~15%; the rest stand.

### 24. Bankruptcy (8-K 1.03) and delisting (8-K 3.01) filings as shorts — a first look (user 2026-12-01)

`bk_delist_study.py` → `data/news/pr_study/bk_delist.md` (+ `bk_delist_events.parquet`). The EDGAR tape pilot's 8-Ks,
2024-01 → 2026-11, one event per ticker × day: **226 bankruptcy filings (127 tickers), 5,937 listing-rule filings (2,125
tickers)**. PRICES, not fills; the short's return (+ = the short made money). Intraday: short 5 s after the acceptance
time. Days: short at the first close after the filing, `daily_adjusted` (causal splits). CONTROL: the same tickers, 30
trading days before the event (⚠ itself selected by the future event — the base drift of a dying stock, not a tradeable
rule).

⚠ **Data trap found:** a reorganized company keeps the ticker — WW (gone 53 days, back at \$40), WOLF (\$1.21 → \$22.10 the
next session), OPI, VRM read as −2,000…−10,000% shorts. Rule: an ERA BREAK (a gap > 20 calendar days, or a ≥ 8× jump that
holds 5 days) ends the old equity; the short covers at its last close (`cut`), as when the ticker just ends (`gone`:
delisted, then OTC). Conservative — a cancelled equity is worth ~0 — but it is an assumption: 62 of the 91 bankruptcies
had no exchange price 20 days later.

| | n | +60 min intraday | +1 day | +5 days | +20 days |
|---|---|---|---|---|---|
| **bankruptcy**: mean / median / PF | 94 / 93 | +9.4% / +2.2% / 5.43 | +3.3% / +5.6% / 1.47 | +10.5% / +14.5% / 2.21 | +18.5% / +16.9% / 4.45 |
| control (30 d before) | 75 | | +0.8% / 1.32 | +5.1% / 2.39 | +16.3% / 4.27 |
| bankruptcy, only stocks still listed at the horizon | | | 89: PF 1.47 | 67: 1.32 | 26: **0.60** |
| **listing-rule notice** | 4,730 / 4,712 | +0.2% / 0.0% / 1.10 | +1.1% / 1.42 | +2.0% / 1.33 | +3.9% / 1.35 |
| control | 3,983 | | +0.3% / 1.14 | +2.0% / 1.48 | +7.2% / 1.91 |

- **Listing-rule notices: no edge.** The day returns equal the control (a distressed stock drifts down anyway); the
  intraday tape does not move (median 0). Pre-market notices +5 d PF 2.14 (653) vs control 1.73 — mild. 3.01 mixes the
  routine "below \$1" notice with delisting determinations and suspensions; only the latter can matter — needs the text.
- **Bankruptcy: the intraday reaction is the only thing beyond the drift** — +60 min mean +9.4%, PF 5.4, win 61%, but n
  94 and prices, not fills. The day horizons only match the control (+5 d PF 2.21 vs 2.39), and the 20-day result is
  the delisting assumption: the bankruptcies still listed 20 days later LOSE (PF 0.60 — the survivors squeeze).
- ⏭ If pursued: (1) the bankruptcy press release is usually earlier than the 8-K — time the intraday short from the
  wire; (2) real fills + IBKR borrow (bankrupt names: HTB, fees matter for multi-day holds); (3) what happens to a short
  when the stock is delisted to OTC (the Q ticker); (4) 3.01 subtypes from the filing text.

### 25. Bankruptcy and delisting PRESS RELEASES as intraday trades, held ≤ 60 min (user 2026-12-01)

User: hold news trades at most an hour, trade the press release, not the 8-K. `pr_bk_delist.py` →
`data/news/pr_study/pr_bk_delist.md` (+ `pr_bk_delist_events.parquet`). Benzinga's trial year, single-ticker non-ad
releases of all three liquidity files (109k); entry = the \$5k VWAP from release + 5 s (filled within 60 s), exits the
\$5k VWAP from +5 / +30 / +60 min; no fees, no borrow. Kinds: the LLM's `listing_compliance_or_delisting_notice` split by
title/topic into SUSPENSION/DELISTING DECIDED, DEFICIENCY NOTICE, REGAINED COMPLIANCE; bankruptcy by keywords and,
better, by the company's later 8-K 1.03 (the first release of the ticker in the 3 days before it — titles are
euphemistic: "strategic transaction", "strengthen capital structure"; live, the LLM must read the text).

**The release leads the 8-K:** 6 of 6 same-day pairs, median 150 min earlier (p25 23 min).

| kind (short) | releases / yr | entry fills | +5 min mean / PF | +30 min | +60 min mean / median / PF | +60 min H1 / H2 PF |
|---|---|---|---|---|---|---|
| suspension / delisting decided | 56 | 17 | **+14.8% / 8.1** | +10.7% / 2.31 | +0.3% / +6.1% / 1.01 | 1.19 / 0.94 |
| deficiency notice (bid, equity, late filing) | 499 | 62-76 | +2.2% / 1.78 | +5.4% / 2.87 | +7.5% / +0.8% / 3.61 | **11.7 / 1.33** |
| regained compliance | 284 | 93-103 | −3.5% / 0.27 | −5.0% / 0.27 | **−6.2%** / +0.1% / 0.26 | 0.10 / 0.34 |
| bankruptcy (by the 8-K) | 14 | 7 | +2.9% / 1.26 | +9.2% / 2.45 | +11.3% / +2.8% / 2.78 | inf / 0.63 |
| control: other releases, same liquidity × session | | | | | ~0 / PF 0.9-1.1 | |

- **Suspension / delisting decided: a fast short** — +5 min PF 22.7 / 5.45 by half, +30 min 2.2 / 2.4; gone by +60 min
  (squeezes). ~17 fillable a year. Exit ≤ 30 min.
- **Regained compliance: a LONG** — the short loses in both halves (+60 min mean −6.1% / −6.2%), ~95 fillable a year;
  the mean is the right tail (median ~0).
- **Deficiency notices: unstable** — PF 11.7 in the first half, 1.33 in the second.
- **Bankruptcy: too few to judge** — 14 announcements a year in single-ticker releases, half not fillable (the overnight
  ones open at 04:00 with no \$5k inside 60 s: FAT, TWNP, GOCO, PLCE, MERC); halves opposite. A real test needs the paid
  Benzinga archive (2010+).
- The early-Benzinga-stamp lookahead (§23) barely touches these: mostly GlobeNewswire; 0-2 per kind with g ≥ 10 s.
- ⏭ Borrow (IBKR, IBorrowDesk) for the suspension short; fills with quotes; the regained-compliance long.

**Borrow + a headline regroup** (`pr_bk_delist_borrow.py` → `pr_bk_delist_borrow.md`, 41 IBorrowDesk units;
`pr_dl_hard_soft.py` → `pr_dl_hard_soft.md`). The keyword split above was polluted (uplistings, dual listings, index
adds in "deficiency"; "Announces Nasdaq Delisting", "Delisting Decision", "Transition to OTC" missed). By the headline,
the 101 fillable delisting shorts:

| group | shorts | IBKR borrowable / not / no data | +5 min mean / median / PF | +30 min | +60 min | +5 min PF H1 / H2 |
|---|---|---|---|---|---|---|
| **HARD**: delisting notice / determination / decision, to OTC, suspension, Form 25 | 33 | 16 / 3 / 14 | +15.6% / +10.8% / 7.77 | +18.7% / +18.4% / 4.43 | +15.4% / +22.8% / 2.27 | 11.0 / 5.0 |
| ↳ HARD, borrowable only (fee median 56%/yr — not charged intraday) | 16 | | +12.5% / +2.5% / 5.23 | +11.0% / +5.7% / 2.74 | +10.6% / +11.5% / 2.06 | 3.0 / 12.6 |
| SOFT: bid price, late filing, plan, extension | 34 | 22 / 3 / 9 | −1.8% / +0.1% / 0.50 | +1.8% / 2.26 | +1.6% / 1.90 | 1.5 / 0.4 |
| positive / irrelevant | 34 | 27 / 1 / 6 | −0.8% / 0.65 | −2.2% / 0.51 | −0.2% / 0.96 | |

- **The HARD delisting release is the short** (~33 a year): the stock keeps falling for 30 minutes (median +18% for the
  short) and both halves hold. The routine deficiency notice is nothing.
- **Half of the best are not in IBorrowDesk at all** (CREV, CASI, CAPT, CMBM, ABVE, BHAT: "no data" — likely not
  lendable at IBKR). The borrowable half still works (+30 min PF 2.7), at a lower median.
- Bankruptcy borrow: 4 of 10 borrowable (fees 6-60%); the rest no data — still too few.
- ⚠ The HARD/SOFT rule was written after reading these titles (n 33): it needs confirming out of sample — the paid
  Benzinga archive or the live feed. ⏭ SSR-aware real fills (these stocks trip the short-sale rule within minutes).

**Real fills for the HARD delisting short** (`pr_fill_sim.py --side short` on `delisting_hard_short.parquet` →
`data/news/pr_fill_dl/`; `pr_ssr_state.py` → SSR on at the signal for 20 of 32; `pr_dl_fill_report.py` → `report.md`;
\$5k a signal, fees in, exit +30 min):

| rule | fills / 32 | \$ / yr | PF | PF w/o top 3 | win | worst |
|---|---|---|---|---|---|---|
| SSR-aware (take ≥ s−5% / SSR: peg inside 300 s), maker exit step30 | 26 | +6,172 | 1.75 | **0.79** | 69% | −2,597 |
| peg inside 60 s always | 27 | +3,327 | 1.46 | 0.66 | 78% | −2,597 |
| maker step 3 s | 13 | −3,511 | 0.26 | 0.03 | 62% | |
| SSR-aware, IBKR-borrowable only | 12 / 15 | +1,876 | 1.43 | 0.13 | 58% | −2,597 |

**Not a system.** The real fills keep a PF of 1.75 only through three trades (ASNS +\$3,472, ABVE +\$2,996, PMNT
+\$1,447); without them it loses. The \$5k-VWAP study overstated it: SSR (on for two thirds at the signal) forbids
hitting the bid, so the short fills on the upticks; the maker entries fill only when the stock turns against us. The
borrowable half: +\$1.9k a year. Watch-list: confirm on the paid archive before any build.

## §26 The live race — RTPR vs NewsWare vs Benzinga on one host (2026-12-02)

`live_news_race.py` on the VPS (te-newsrace) records the three live sockets with one host clock; `live_race_report.py`
matches each RTPR release to the same headline (HTML entities decoded) in the other feed within ±15 min.
Window 2026-12-01 05:49 → 12-02 07:15 ET (one trading day + two premarkets): 1,705 RTPR releases, 3,857 NewsWare
items, 2,835 Benzinga. NewsWare and RTPR never dropped; Benzinga reconnected 7 times (385 s down, two HTTP 429 waits).

| other feed − RTPR arrival (s; + = RTPR first) | matched | p10 | p25 | median | p75 | p90 | RTPR first |
|---|---|---|---|---|---|---|---|
| Benzinga (news WebSocket, trial key) | 1,132 | +0.02 | +0.26 | **+1.18** | +14.3 | +23.4 | 92% |
| NewsWare | 1,341 | −1.05 | −0.34 | **−0.12** | +0.23 | +1.35 | 36% |

- **RTPR is never ≥ 10 s behind either feed.** Its worst vs NewsWare: 61 releases 2–10 s later (median 2.5 s), almost all
  in the top-of-the-minute bursts (08:00:03, 09:00:03: NewsWare p10 −1.7 s when ≥ 5 releases land within ±5 s, −0.18 s
  quiet).
- **By wire vs Benzinga:** GlobeNewswire +0.35 s, Business Wire +1.1 s, ACCESS +0.7 s, **PR Newswire +14.6 s, Newsfile
  +24 s** (RTPR first in 100% of both). Benzinga delivers PR Newswire 10–25 s late — the same wire whose `created`
  stamp is EARLY (§23): late delivery, early stamp.
- **By wire vs NewsWare:** NewsWare leads on Business Wire (−0.29 s, RTPR first 0%) and GlobeNewswire (−0.16 s, 5%);
  RTPR leads on PR Newswire (+0.21 s, 81%) and Newsfile (+10.6 s, 100%); ACCESS a tie.
- RTPR's own latency: arrival − its `article_published_at` median 0.10 s, p90 0.42, p99 1.5.
- **Coverage gaps in RTPR:** Benzinga releases with a US ticker 1,137, RTPR missed 89 — mostly law-firm class-action
  ads (fine) and PR Newswire Canada releases of dual-listed names (Scotiabank Q4 results, TD, ABBV/HLT Canadian items),
  but also **Berkshire's Business Wire release of Warren Buffett's death (BRK.A / BRK.B — a dotted class ticker)**, an
  iHeart and an AEP release. ⏭ Ask RTPR about class-share tickers and PRN Canada.
- Benzinga ran on the TRIAL key's news WebSocket. ✅ Benzinga (Emily, 2026-12-02): the trial key "gets the same feed with
  the same latency as a paid subscription" — the only difference is historical data; the PR Newswire / Newsfile timing
  and the disconnects are what a paid licence gets. These numbers are final for Benzinga.
- **The recorder is not the cause** (one asyncio loop, CPUQuota 20%: 33 throttled periods of 14,121, ~66 ms each): RTPR
  frames arrive a median 4 ms after RTPR's own `dispatched_at_ms` (p99 14 ms), also in the 61 cases it trails NewsWare
  (max 10 ms) — there RTPR's dispatch − its `article_published_at` is only 0.4 s, so the lag is at its intake from the
  wire. Benzinga frames arrive ~110 ms after the frame `timestamp`; its `updated_at − created_at` is 18 s on PR Newswire,
  37 s on Newsfile — the delay is in Benzinga's pipeline.

**Reading:** RTPR is not slower than Benzinga — it is faster, by seconds on the main wires and 10–25 s on PR Newswire.
Against NewsWare it is a tie within ~0.3 s outside the bursts. RTPR is the live feed; the gaps above are the check list.

**Update 2026-12-04 — three days (12-01 05:49 → 12-04 05:20 ET), all three pairs** (`live_race_report.py` now also matches
NewsWare ↔ Benzinga directly and prints a per-day table; every pair is stable day to day):

| other − reference (s) | matched | p10 | p25 | median | p75 | p90 | reference first | reference ≥ 10 s ahead | ≥ 10 s behind |
|---|---|---|---|---|---|---|---|---|---|
| NewsWare − RTPR | 3,018 | −0.89 | −0.30 | **−0.12** | +0.24 | +1.53 | 36% | 8% (Newsfile) | 0.1% |
| Benzinga − RTPR | 2,587 | +0.03 | +0.27 | **+1.19** | +13.4 | +23.0 | 93% | 31% | 0.2% |
| Benzinga − NewsWare | 6,274 | +0.20 | +0.54 | **+7.92** | +14.7 | +20.2 | 99% | 43% | 0.2% |

NewsWare vs Benzinga by wire: PR Newswire +14.1 s, Newsfile +18.6 s, Business Wire +1.0 s, GlobeNewswire +0.5 s,
ACCESS +0.6 s. Connections: NewsWare and RTPR never dropped; Benzinga 12 reconnects, 517 s down. NewsWare items with a US
ticker found in RTPR: 73% — the rest mostly law-firm class-action ads, NewsWare's own continuation parts ("… -2-") and PR
Newswire Canada; a few genuine misses (asked RTPR 12-02).

**Bursts, day by day (2026-12-05; `live_race_bursts.py` → `data/news/race/bursts.md`, 12-01 → 12-04).** Burst = ≥ 5 RTPR
releases arriving within ±5 s (the top-of-the-minute wave); quiet = ≤ 2. NewsWare − RTPR (s; + = RTPR first):

| day | burst: n | median | p10 | RTPR first | RTPR ≥ 2 s behind | quiet: n | median | RTPR first | RTPR ≥ 2 s behind |
|---|---|---|---|---|---|---|---|---|---|
| 12-01 | 619 | −0.22 | −1.76 | 31% | 7.9% | 406 | −0.10 | 42% | 0.5% |
| 12-02 | 464 | −0.21 | −1.27 | 27% | 5.8% | 354 | −0.05 | 49% | 2.0% |
| 12-03 | 426 | −0.26 | −1.21 | 26% | 6.1% | 378 | −0.10 | 43% | 0.8% |
| 12-04 (Fri) | 191 | −0.21 | −0.70 | 14% | 3.1% | 224 | −0.10 | 35% | 2.2% |

NewsWare leads RTPR in bursts on every day (median 0.2 s, the tail 0.7–1.8 s). RTPR's ≥ 2 s lags fall in bursts 94% /
68% / 87% / 50% of the time against a base rate of 54% / 49% / 47% / 40% — concentrated on three days, barely on the
lighter Friday (12 lags); 108 of 134 in all (81%). Benzinga stays last in bursts too (NewsWare first 99%, RTPR first 94%).

## §27 Dilution awareness for FlushFader — the OFFERING DAY at a deep discount, not the filing (2026-12-04)

**Trigger:** JEM 2026-12-03, live −\$656. FlushFader bought the dips at \$16.38, \$9.41, \$3.52 and \$2.45 while the
company's own paper priced the stock at \$0.53–2.60: a 424B4 on 11-13 (self-directed best-efforts units at \$2.60, each
with four warrants at \$0.24 = par; 663k Class A shares before it; two consolidations earlier in the year, a third on
the 12-14 ballot) and a Reg S PIPE 6-K accepted **10:30:01 ET** (67k shares at \$2.00 + 335k warrants at \$0.24, all-in
\$0.53 a share, cashless exercise allowed; the stock was ~\$16). The wires carried only promotional PRs (three MOU / pilot
releases at 03:50 ET, GlobeNewswire); the dilution was EDGAR-only. The two losing entries (11:18 −\$277, 13:11 −\$386)
came AFTER the 6-K; the 10:18 and 14:15 entries made +\$1 / +\$6.

**1. The filing FORM is no signal** (`dilution_flag_ff.py` → `data/news/dilution/ff_2024.md`). FlushFader reference book
2024-03-28 → 2026-08-21, 13,881 trips (97.9% mapped to a CIK); a trip is flagged when the issuer had a filing of the
category accepted before the entry second within W days:

| flag (all trips) | W | flagged | PF flagged | PF rest |
|---|---|---|---|---|
| any dilutive form (424B1/3/4/5/7, EFFECT, S-1/F-1/S-3/F-3, 8-K item 3.02) | 30 d | 37% | 1.420 | 1.369 |
| prospectus 424B* | 30 d | 21% | 1.446 | 1.373 |
| 8-K item 3.02 (PIPE) | 30 d | 14% | 1.409 | 1.385 |
| registration S-1/F-1/S-3/F-3 | 7 d | 4% | 1.064 | 1.408 |
| 6-K (foreign issuer, any) | 30 d | 18% | 1.234 | 1.434 |

Small caps file dilutive paper all the time (37% of trips within 30 days); removing them never beats random removal
(27th percentile for the 30-day "any" flag). The 6-K line is the foreign small-cap issuer, not the filing.

**1b. 2020 → 2026** (index extended: `data/news/edgar_2020`, 3.3M filings, 9,480 issuers; 37,243 trips, PF 1.480; →
`data/news/dilution/ff_2020.md`). The forms are, if anything, GOOD: any dilutive form ≤ 30 d PF 1.542 vs 1.452 rest
(prospectus ≤ 30 d 1.582 vs 1.459). The one bad cell, in both halves: **a registration statement (S-1 / F-1 / S-3 / F-3,
+ /A) accepted ≤ 1–3 days before the entry** — an offering about to price:

| registration ≤ W before entry | trips | PF flagged | PF rest | worse in | removal vs random |
|---|---|---|---|---|---|
| ≤ 1 d, 2020–23 / 2024–26 | 165 / 118 | 1.034 / 1.059 | 1.560 / 1.393 | 6 / 7 years | 96th / 85th pct |
| ≤ 3 d, all | 619 (1.7%) | 1.148 | 1.487 | 7 / 7 years | 99th pct |

Real but small: removing 1.7% of the book moves PF 1.480 → 1.487 (proportionate, no disproportion alarm). A cheap
metadata-only veto; the expensive question remains the priced DISCOUNT below.

**2. The deep-discount offering DAY is** (§17's 1,120 wire-priced offerings, 2025-11-25 → 2026-11-25, effective discount =
offer price incl. zero-price warrants / last trade − 1; 4,075 book trips in the overlap, PF 1.339):

| offering priced ≤ W days before the entry | W | trips | PF | mean |
|---|---|---|---|---|
| eff. discount ≤ −50% | 1 d | 5 | **0.070** | −10.0% |
| eff. discount ≤ −30% | 1 d | 11 | **0.282** | −3.5% |
| any priced offering | 1 d | 62 | 0.919 | −0.1% |
| mild, discount > −10% | 1 d | 36 | 3.127 | +1.2% |
| eff. discount ≤ −30% | 3 d / 30 d | 33 / 73 | 1.213 / 1.382 | |
| eff. discount ≤ −50% | 3 d / 30 d | 15 / 40 | 0.438 / 0.838 | |

The damage is on the day the deep discount is known (HAO 2026-07-10, −64%: one trip −51%); from the next day the trips
are ordinary (BATL −80% offer: 31 trips over the following month, PF > 1). A mild offering is a GOOD dip to buy (the
squeeze of §17). ⚠ 11 trips in nine months — a direction, not a rule.

**Next (to make it a rule):** (a) the event set over 3 years — NewsWare's PR history from 2023-09 (§24) through the §17
offer-price extraction; (b) EDGAR text for the issuers that do not press-release (6-K PIPEs like JEM, 8-K item 3.02);
(c) then the gate "no FlushFader entry after a priced offering at effective discount ≤ X% today" against the three controls.


**§27c (2026-12-11) — the registration-statement veto on the PRODUCTION book: the flagged trades are WORSE but still
PROFITABLE — removing them costs equity; no veto.** User: "those offering articles at the start of yesterday … they only
need the metadata and we were looking into FlushFader entries within 1-3 day of their release." `scripts/news/regveto_prod.py`
→ `data/news/dilution/regveto_prod.md`: the V2-49 book with the retail gate (28,953 trades 2020-01 → 2026-08, PF 1.745,
sized 2.035, eq 4,332 %), r with the maker credit, sized by the A3 multiplier; `data/news/edgar_2020` (30,757 S-1 / F-1 /
S-3 / F-3 (+ /A, MEF) acceptances, to the second; a filing counts only if accepted before the entry second); 96.9 % mapped.

| registration accepted ≤ W before the entry | W | trades | PF flagged / rest | sized PF flagged | Δ % eq if vetoed | random null (raw / sized) | worse than the rest |
|---|---|---|---|---|---|---|---|
| any (reg) | 1 d | 241 | 1.14 / 1.75 | 1.73 | −27 | 99th / 80th | 5/7 years |
| any (reg) | 3 d | 530 (1.8 %) | 1.24 / 1.76 | 1.72 | **−61** | 99.8th / 84th | 5/7 |
| any (reg) | 5 d | 885 | 1.37 / 1.76 | 1.72 | −102 | 98th / 87th | 7/7 |
| IPO-style S-1 / F-1 | 3 d | 292 | **1.07** / 1.76 | 1.51 | −30 | 99.8th / 92nd | 5/7 |
| IPO-style S-1 / F-1 | 5 d | 480 | 1.14 / 1.76 | 1.46 | −44 | 99.6th / 97th | 7/7 |
| shelf S-3 / F-3 | 3 d | 238 | 1.62 / 1.75 | 2.18 | −31 | 61st / 46th | 3/7 |

- The §27 1b finding reproduces RAW (reg ≤ 3 d PF 1.24 vs 1.76; the S-1 / F-1 half carries it, the shelf half is
  nothing) — but SIZED the flagged trades are profitable (sized PF 1.46-1.73): every veto LOSES equity (−27 … −102 of
  4,332 %). The model already sizes them (sized PF 1.72 vs the book's 2.04) and what is left is still an edge.
- Flagged PF by year (reg ≤ 3 d): 1.05 (91) / 1.78 (120) / 0.71 (54) / 1.00 (52) / 1.06 (70) / 1.85 (102) / 2.18 (41);
  without each year's worst trade 1.48 / 1.98 / 1.12 / 1.36 / 1.57 / 2.02 / 2.79 — the sub-1 years are single names
  (AGRX 2022-06-30 −43 %, UAVS 2020-04-30 −41 %, NXU 2024-12-31 −41 %).
- **Verdict: no veto** (the third JEM-motivated filter in two days to fail the same way: z10 / distance — S49ar 5-6 — and
  the warrant overhang §28g). At most a SIZING term for the S-1 / F-1 ≤ 5 d cell (raw PF 1.14, 480 trades, worse in 7/7
  years) — but cutting profitable trades' size lowers equity unless the book's unit cap binds.


**§27d (2026-12-13) — the DEEP-DISCOUNT OFFERING-DAY guard over 3 years: it does NOT hold; no guard.** User: "What is
the consistency of these guards year to year?" → test the offering-day guard on the NewsWare years (§36). `scripts/news/
offerday_guard.py` → `data/news/dilution/offerday_guard.md`: 3,464 wire-priced offerings, all tiers (NewsWare 2,344 from
2023-09 + Benzinga 1,120), effective discount as pr_dilution.py (known for 78 %); the production book (§27c) 2023-09-05 →
2026-08-21, 12,139 trades, PF 1.61; a trade is flagged when the issuer's offering was released before the entry second and
≤ W days before it.

| offering class | W | trades | PF flagged / rest | sized PF | Δ % eq if vetoed (of 1,928) | by year |
|---|---|---|---|---|---|---|
| eff. discount ≤ −50 % | 1 d | 47 | 1.87 / 1.61 | 2.96 | −12 | 2024 1.78 · 2025 2.05 · 2026 0.58 (3) |
| eff. discount ≤ −30 % | 1 d | 105 | 1.62 / 1.61 | 2.29 | −19 | 2024 1.10 · 2025 2.08 · 2026 1.35 (4) |
| eff. discount ≤ −30 % | 3 d | 156 | 1.84 / 1.61 | 2.71 | −32 | 2024 0.91 · 2025 2.31 · 2026 10.3 |
| eff. −30 … −10 % | 1 d | 41 | 0.68 / 1.61 | 1.00 | 0 | 0.77 · 0.82 · 0.19 (post hoc cell, n = 41) |
| mild > −10 % | 1 d | 77 | 2.07 / 1.61 | 2.58 | −15 | |
| any priced offering | 1 d | 271 | 1.49 / 1.61 | 2.24 | −46 | 2024 0.99 · 2025 1.71 · 2026 1.78 |

- §27 part 2's PF 0.28 on 11 trips was noise: on 105 trades the deep-discount day is an ORDINARY FlushFader day (PF 1.62
  vs 1.61), and the deepest (≤ −50 %) is better than the book. Every veto costs equity.
- With §27c (registration statement: worse but profitable sized) and §28g (warrant overhang), the three dilution guards
  motivated by JEM all fail on the production book. JEM's 6-K PIPE was EDGAR-only — not in this wire set — but §28g's
  filing-side overhang test covered that class and failed too. → No dilution guard in the deployment.


### Scripts

```bash
cd research && python3 scripts/news/benzinga_pr_download.py --start <day> >> logs/news_benzinga_pr_download.log 2>&1
cd research && python3 scripts/news/benzinga_clock_check.py > logs/news_benzinga_clock_check.log 2>&1
cd research && python3 scripts/news/pr_tape_study.py > logs/news_pr_tape_study_main.log 2>&1               # ~5 min
cd research && python3 scripts/news/pr_tape_study.py --placebo-lag 5 --out data/news/pr_study_placebo5 \
    > logs/news_pr_tape_study_placebo5.log 2>&1
cd research && python3 scripts/news/pr_tape_report.py > data/news/pr_study/report.md 2> logs/news_pr_tape_report.log
cd research && python3 scripts/news/pr_rth.py > data/news/pr_study/rth.md 2> logs/news_pr_rth.log
cd research && ~/venvs/vllm/bin/python scripts/news/pr_llm_haiku_batch.py submit|status|collect --inp data/news/pr_llm/full_input.parquet --out data/news/pr_llm/full_haiku55
cd research && python3 scripts/news/pr_llm_tape.py > data/news/pr_study/llm_tape.md 2> logs/news_pr_llm_tape.log
cd research && python3 -u scripts/news/pr_fill_sim.py > logs/news_pr_fill_sim.log 2>&1                    # ~6 min
cd research && python3 scripts/news/pr_fill_report.py > data/news/pr_fill_v2/report.md 2> logs/news_pr_fill_report.log
cd research && python3 scripts/news/pr_pullback.py > data/news/pr_study/pullback.md 2> logs/news_pr_pullback.log     # ~10 min
cd research && python3 scripts/news/borrow_fetch.py --plan          # then without --plan (spends IBorrowDesk units)
cd research && python3 scripts/news/pr_borrow_join.py > data/news/borrow/report.md 2> logs/news_pr_borrow_join.log
cd research && python3 -u scripts/news/pr_fill_sim.py --side short --types all --cache data/news/pr_fill_short \
    --out data/news/pr_fill_short/sim.parquet --delays 3 > logs/news_pr_fill_sim_short.log 2>&1                 # ~14 min
cd research && python3 scripts/news/pr_short_report.py > data/news/pr_fill_short/report.md 2> logs/news_pr_short_report.log
cd research && python3 scripts/news/pr_short_stops.py > data/news/pr_fill_short/stops.md 2> logs/news_pr_short_stops.log
cd research && python3 -u scripts/news/pr_fill_sim.py --side short --types reverse_split --cache data/news/pr_fill_short_rs \
    --post 4400 --out data/news/pr_fill_short_rs/sim.parquet --delays 3 > logs/news_pr_fill_sim_short_rs.log 2>&1
cd research && python3 -u scripts/news/pr_fill_sim.py --side long --events data/news/pr_study/llm_tape_events.parquet --types all \
    --sess post --adv-max 1e6 --cache data/news/pr_fill_post --post 4400 --out data/news/pr_fill_post/sim.parquet --delays 3
cd research && ~/venvs/vllm/bin/python scripts/news/pr_llm_earnings_batch.py submit|status|collect          # ~\$1.6
cd research && python3 scripts/news/pr_earnings_tape.py > data/news/pr_study/earnings_tape.md 2> logs/news_pr_earnings_tape.log
cd research && python3 scripts/news/pr_ssr_state.py data/news/borrow/offer_trial_rth.parquet data/news/borrow/offer_trial_rth_ssr.parquet
cd research && python3 scripts/news/pr_dilution.py > data/news/pr_study/dilution.md 2> logs/news_pr_dilution.log
cd research && ~/venvs/vllm/bin/python scripts/news/pr_llm_trial_batch.py submit|status|collect           # ~\$0.40
cd research && python3 scripts/news/pr_trial_value.py > data/news/pr_study/trial_value.md 2> logs/news_pr_trial_value.log
cd research && python3 scripts/news/pr_sales_breakout.py > data/news/pr_study/sales_breakout.md 2> logs/news_pr_sales_breakout.log
cd research && python3 scripts/news/pr_llm_multi_batch.py inputs; ~/venvs/vllm/bin/python scripts/news/pr_llm_multi_batch.py submit|status|collect
cd research && python3 scripts/news/pr_multi_tape.py > data/news/pr_study/multi_tape.md 2> logs/news_pr_multi_tape.log
cd research && python3 scripts/news/pr_burst_fade.py > data/news/pr_study/burst_fade.md 2> logs/news_pr_burst_fade.log
cd research && python3 scripts/news/pr_burst_trail.py > data/news/pr_study/burst_trail.md 2> logs/news_pr_burst_trail.log
cd research && python3 scripts/news/newsware_download.py > logs/news_newsware_download.log 2>&1; echo "exit $?" >> logs/news_newsware_download.log   # ~1.5 h, resumes
cd research && python3 scripts/news/newsware_vs_benzinga.py > data/news/newsware/compare.md 2> logs/news_newsware_compare.log
cd research && python3 scripts/news/newsware_tape_check.py > data/news/newsware/tape_check.md 2> logs/news_newsware_tape_check.log
cd research && python3 scripts/news/newsware_clock_split.py > data/news/newsware/clock_split.md
cd research && python3 scripts/news/newsware_book_gap.py
cd research && python3 scripts/news/newsware_clock_frame.py > data/news/newsware/clock_frame.md
cd research && python3 scripts/news/newsware_rekey.py build && bash data/news/newsware/rekey/run.sh > logs/news_newsware_rekey.log 2>&1   # ~20 min
cd research && python3 scripts/news/newsware_rekey.py report > data/news/newsware/rekey/report.md
cd research && python3 scripts/news/live_news_race.py --out data/news/race > logs/news_live_race.log 2>&1      # runs on the VPS: te-newsrace
cd research && python3 scripts/news/bk_delist_study.py > data/news/pr_study/bk_delist.md 2> logs/news_bk_delist.log
cd research && python3 scripts/news/pr_bk_delist.py > data/news/pr_study/pr_bk_delist.md 2> logs/news_pr_bk_delist.log
cd research && python3 scripts/news/pr_bk_delist_borrow.py > data/news/pr_study/pr_bk_delist_borrow.md 2> logs/news_pr_bk_delist_borrow.log
cd research && python3 scripts/news/pr_dl_hard_soft.py > data/news/pr_study/pr_dl_hard_soft.md
cd research && python3 scripts/news/pr_ssr_state.py data/news/borrow/delisting_hard_short.parquet data/news/borrow/delisting_hard_ssr.parquet
cd research && python3 -u scripts/news/pr_fill_sim.py --side short --short-events data/news/borrow/delisting_hard_short.parquet --types all \
    --cache data/news/pr_fill_dl --post 4400 --out data/news/pr_fill_dl/sim.parquet --delays 3 > logs/news_pr_fill_sim_dl.log 2>&1
cd research && python3 scripts/news/pr_dl_fill_report.py > data/news/pr_fill_dl/report.md
rsync -az Trading-Edge-VPS:te/newsrace/out/ data/news/race/   # the live race recordings
# 2026-12-08: the NewsWare API archive went dark (zero items, even for days served before) → the API copy ends 12-02;
# 12-03 → 12-08 12:41 UTC come from the race's NewsWare frames (same fields bar productCodes; 12-02: 2,806 stream ids
# vs 2,800 API). Manifest column `origin` = api | race | race-partial.
cd research && python3 scripts/news/newsware_from_race.py > logs/news_newsware_from_race.log 2>&1
cd research && python3 scripts/news/benzinga_pr_download.py --start 2026-11-28 > logs/news_benzinga_pr_backfill_2026-12-08.log 2>&1   # extends to yesterday
cd research && python3 scripts/news/dilution_flag_ff.py --edgar data/news/edgar --out data/news/dilution/ff_trips_flags_2024.parquet \
    > data/news/dilution/ff_2024.md 2> logs/news_dilution_flag_ff_2024.log      # §27, ~1 min
cd research && python3 -u scripts/news/edgar_filings_index.py --out data/news/edgar_2020 --since 2020-01-01 \
    > logs/news_edgar_filings_index_2020.log 2>&1; echo "exit $?"     # §27, ~19 min
cd research && python3 scripts/news/dilution_flag_ff.py --edgar data/news/edgar_2020 --out data/news/dilution/ff_trips_flags_2020.parquet \
    > data/news/dilution/ff_2020.md 2> logs/news_dilution_flag_ff_2020.log      # §27 1b
cd research && python3 scripts/news/live_race_report.py > data/news/race/report.md 2> logs/news_live_race_report.log
```

## §28 What classifying the filings would cost (2026-12-10)

No filing is classified yet: the live pipeline journals each EDGAR filing (`ev = "filing"`) and sends only the press
releases to Haiku. Sized on every 6th filing day of `data/news/edgar/docs` (21 of 126 days, 7,718 filings: the 8-K, 6-K
and 424B1/3/4/5/7 of listed issuers, the main document + every EX-99.*). Text = html stripped; "sent" = capped at
18,000 characters like a press release; the keyword screen = `KW` in the script (public offering, registered direct,
private placement, purchase / underwriting agreement, placement agent, ATM, pre-funded warrant, offering price,
gross proceeds, unit consists) on the sent text.

| form | per day | median chars | p90 chars | mean sent | keyword screen |
|---|---|---|---|---|---|
| 8-K | 221.8 | 12,261 | 47,264 | 11,841 | 17% |
| 6-K | 104.3 | 8,569 | 119,942 | 9,920 | 13% |
| 424B3 | 20.5 | 14,057 | 285,034 | 14,072 | 30% |
| 424B5 | 11.5 | 221,897 | 401,375 | 17,362 | 88% |
| 8-K/A | 4.9 | 9,450 | 110,988 | 11,350 | 14% |
| 424B4 | 1.8 | 773,423 | 1,084,595 | 18,000 | 95% |
| 424B7 | 1.4 | 153,455 | 369,051 | 17,560 | 66% |
| 6-K/A | 1.2 | 5,917 | 142,446 | 9,158 | 19% |
| **all** | **368** | | | **11,632** | **19% (71/day)** |

At ~4 characters a token that is ~1.1M input tokens a day; ~500 output tokens a call adds ~0.18M. Haiku 5.5 at
\$0.10 / \$0.50 per M (the 12-08 price, Messages API, no batch discount): **≈ \$0.20 a day, ~\$5 a month** for every
filing of these forms; earnings season (8-Ks several × higher) or denser tokenization (tables: ~3 characters a token)
stays under \$1 a day. A keyword pre-filter would cut it to ~\$0.05 a day — not worth its recall risk. Cost is not the
constraint; what the filing classifier must get right is the 424B / 6-K structure (a preliminary 424B5 has no price; a
424B4's price is on the cover; a 6-K PIPE states its terms in its own body, JEM) and the ~30 s EDGAR publication lag.

```bash
cd research && python3 scripts/news/edgar_classify_cost.py --every 6 > logs/news_edgar_classify_cost.log 2>&1   # ~2 min
```

### §28b The filing labels — Haiku 5.5 over six months of filings (submitted 2026-12-10)

`scripts/news/edgar_llm_input.py` → `data/news/edgar_llm/input.parquet`: 46,291 filings (8-K 27,493, 6-K 13,766, 424B3
2,509, 424B5 1,389, 8-K/A 614, 424B4 216, 6-K/A 169, 424B7 130, 424B1 5). Cover pages cut (8-K up to the first
"Item N.NN" and from SIGNATURES; 6-K up to the 20-F/40-F check box), EX-99 boilerplate tails cut like a release, every
ticker of the CIK → XYZ, the issuer's names → "the Company", capped at 18,000 characters: sent median 6,965, mean 8,877.
`scripts/news/edgar_llm_batch.py`: the press-release schema and its 31 event types + resale_registration,
meeting results, bankruptcy, debt default, restatement, auditor change, periodic report; added fields
shares_outstanding_stated, acquisition_consideration, listing_notice_kind, reverse_split_stage. Batch, thinking off,
effort low. Measured on the pilot: 3.5k uncached + ~4.1k cached input and 466 output tokens a filing → ~\$14.5 for all.

Pilot (200 filings: JEM's 8, 100 keyword hits, 92 random), two prompt rounds, read by hand:
- v1 called JEM's 11-13 424B4 (units at \$2.60, four warrants at \$0.24 each) `offering_proposed` — "a self-directed
  best-efforts offering of UP TO 2,000,000 units" read as unpriced — and labelled senior-notes deals (HEI, CARR, H,
  GATX) `offering_priced` / `offering_closed`. v2 rules: a 424B4 / a supplement stating the public offering price is
  priced, best-efforts "up to" included; the offering_* types are for common shares, ADSs, units, pre-funded warrants
  — notes, bonds, preferred are `debt_or_convertible_financing`. Both fixed in v2 (JEM priced at \$2.60; 9 debt deals out).
- v2 also: an acquired company's delisting is no listing notice; `reverse_split_stage` separates a holder-approved range
  (RUBI 1-for-2…250) from a set ratio (OFAL 1-for-10); auditor changes labelled. Left: KFII's 400-holders notice called
  `bid_price_deficiency`.

```bash
cd research && python3 scripts/news/edgar_llm_input.py > logs/news_edgar_llm_input.log 2>&1                    # ~3 min
cd research && PY=~/venvs/vllm/bin/python
$PY scripts/news/edgar_llm_batch.py count   --inp data/news/edgar_llm/input.parquet > logs/news_edgar_llm_count.log 2>&1
$PY scripts/news/edgar_llm_batch.py submit  --inp data/news/edgar_llm/input.parquet --out data/news/edgar_llm/haiku55
$PY scripts/news/edgar_llm_batch.py collect --inp data/news/edgar_llm/input.parquet --out data/news/edgar_llm/haiku55
```

**Result (collected 2026-12-10, \$13.96: 148.8M input + 208.4M cache-read + 21.9M output tokens; 46,291 succeeded, 0
unparsed) → `data/news/edgar_llm/haiku55/part_*.parquet`.** Per filing day: earnings 68, leadership 35, debt 35,
meeting results 33, acquisitions 21, offering_priced 8.7, listing notices 8.2, resale registrations 7.2, ATM / equity
lines 6.8, offering_closed 5.5, reverse splits 5.2, being acquired 4.7. Share offerings priced or closed WITH a price:
1,581 filings (8-K 686, 6-K 362, 424B5 316, 424B4 166, 424B3 41); offering_priced alone 1,099 (1,012 with a price).
Reverse splits with the ratio set: 890 filings; buyouts with a per-share price: 269; listing notices: regained 403,
bid price 330, delisting determination / suspension 292, equity 129, late report 83, other 103.

### §28c The offerings in the filings — deals, discounts, the wire (2026-12-10)

`scripts/news/edgar_offerings.py` → `data/news/edgar_llm/offerings.md`, `offering_deals.parquet`. Filings whose PRIMARY
label is offering_priced / offering_closed with a price, equity kinds only (preferred / depositary preferred and tokens
dropped by the summary); one deal = the same CIK at the same price (±2%) within 10 days; signal = the first filing's
acceptance + 30 s; tape and discount exactly as `pr_dilution.py` (+ ALL-IN: nominal warrants, 0.01 ≤ x ≤ 10% of the
price, counted as shares bought at x — JEM's \$0.24 warrants); a price < 1% of p_0 = a unit mismatch (ADS vs ordinary,
par-value insider shares), dropped. Wire = any Benzinga offering release of the ticker within ±3 days.

**910 deals, 754 with tape at the signal. 332 (44%) never reach the wire; 350 the wire carries first; 72 EDGAR first.**
The filing-only deals are mostly 6-K / 8-K Regulation S private placements by small foreign issuers, filed ~16:30 ET.

The +30 min short model barely applies (most signals are after hours; \$5k rarely fills within 60 s). The SLOW outcome —
the short from p_0 to the next regular open, its close, the close 5 trading days on (no fill model, no borrow):

| all-in discount | wire | n | next close mean | median | win | +5 d close mean | median |
|---|---|---|---|---|---|---|---|
| ≤ −50% | filing_first | 9 | +16.3% | +6.7% | 56% | +29.9% | +32.7% |
| ≤ −50% | **filing_only** | **51** | **−2.7%** | **+1.6%** | **55%** | **−10.2%** | **+3.9%** |
| ≤ −50% | wire_first | 28 | −2.1% | −0.1% | 46% | +10.7% | +8.5% |
| −50…−30% | filing_only | 23 | −1.9% | −0.8% | 43% | −1.0% | −0.6% |
| −30…−10% | filing_only | 61 | −0.8% | +0.5% | 54% | +2.8% | +3.5% |

**Reading: the filing-only deep discount is NOT a short.** The Reg S placements (BGM \$0.06 vs \$0.31, MEGL three times
at \$0.17-0.25 vs ~\$1.15, WXM, GMM, AEHL, MI …) do not drift down: the median is +1-4%, a coin flip, with squeeze tails
(the means). The market does not treat a placement to friendly offshore buyers as news. The 9 EDGAR-first deals (the
wire carried them later) look strong but are 9. ⚠ JEM's 12-03 6-K is outside the window (docs end 11-17).
Still open: the same events as the FlushFader same-day veto (§27: PF 0.07-0.28 on 11 trips) — the filing deals add
events to that test; and the EDGAR-first trigger for wire deals (72 in six months).

### §28d Why the filing-only deep discount does not drift — registration, not size (2026-12-10)

User: "why are filings-only shorts not profitable despite the deep discount? Should we take the share quantity into
account?" Hypothesis: a REGISTERED deal (424B, underwritten, registered direct) delivers free-trading shares at closing —
the buyers can sell or short against the deal at once, which pushes the price to the offer; a Regulation S / private
placement delivers RESTRICTED shares (no resale for months), so its discount creates no supply. Registered = a 424B in the
deal or the kind registered_direct / underwritten; dilution = new shares (nominal warrants counted) / Massive's shares
outstanding the day before (known for 93%). Short from p_0, +5 d clipped at ±100%:

| all-in discount | | n | next close mean / median / win | +5 d mean / median / win |
|---|---|---|---|---|
| ≤ −50% | registered | 31 | +2.9% / −0.2% / 45% | **+14.8% / +10.1% / 77%** |
| ≤ −50% | restricted | 57 | −2.5% / +1.8% / 56% | −1.5% / +3.7% / 58% |
| −50…−30% | registered | 19 | −1.5% / −2.7% / 32% | −0.6% / +6.8% / 58% |
| −50…−30% | restricted | 28 | +0.8% / +0.8% / 57% | −5.3% / +0.8% / 50% |
| > −10% (baseline) | registered | 319 | +1.1% / +0.6% / 55% | +4.0% / +3.6% / 65% |
| > −10% (baseline) | restricted | 159 | −6.7% / −0.5% / 44% | −6.2% / +2.1% / 57% |

- Registration separates, but SLOWLY: a deep registered deal drifts ~+6-10 points beyond the baseline over five days,
  nothing by the next close. The deep RESTRICTED deal — most of the filing-only set — is the baseline.
- Dilution size: no monotone pattern in 4 × 2 cells of 4-50 deals (registered ≥ 50% dilution: +5 d median +9.5%, win
  75%, n 28; restricted ≥ 50%: +2.2%, 52%, n 50). Six months cannot answer it.
- Other reasons the filing-only placements are not news: an 8-K is due 4 business days after the event and many 6-Ks
  report a closing weeks after the agreement (BGM "agreed May 15", filed May 18); the buyers are often insiders or
  affiliates (VCIG's CEO, LHSW's affiliate); the names are thin, after-hours p_0 is stale.
- More history: the offering-relevant filings 2024-01-02 → 2026-05-15 are 6-K 63k + 8-K items 1.01/3.02/8.01 50k +
  424B (not B2) 20k = 133k, ~2.9× the current set: ~14 h of SEC downloads, ~\$40 of Haiku batch.

### §28e The 5-day RUN-UP before the deal (2026-12-10)

User: "the offering on JEM, WFF and others comes when they are up 5-10x in the past few days. It's not an accident that
this happens when it does." runup5 = p_0 / the lowest open or close of the 5 trading days before the signal day (known
before the signal). Median deal 1.04x; p90 1.44x, p95 1.86x. `scripts/news/edgar_offerings_runup.py` →
`logs/news_edgar_offerings_runup.log`, `data/news/edgar_llm/offering_deals_runup.parquet`.

Filing deals, all-in discount ≤ −30%, the SLOW outcome (short from p_0; +5 d clipped ±100%):

| run-up | n | next close mean / median / win | +5 d mean / median / win |
|---|---|---|---|
| < 1.25x | 94 | −1.6% / −0.1% / 47% | −1.1% / +1.9% / 53% |
| 1.25-2x | 18 | +3.0% / +1.9% / 61% | +13.8% / +13.0% / 78% |
| ≥ 2x | 18 | +2.7% / +6.8% / 61% | +0.7% / +11.8% / 72% |

Filing-only deals with run-up ≥ 1.25x (any discount): 43, +5 d median +14.6-17.4%, win 67-71%.

The WIRE book (§17's press-release offerings, the 30-min short model, effective discount ≤ −30%) through the same split:

| run-up | n | tradeable | short +5 s → +30 min mean / median / win |
|---|---|---|---|
| < 1.25x | 60 | 39 | +20.2% / +21.1% / 80% |
| 1.25-2x | 27 | 25 | +12.7% / +15.1% / 72% |
| ≥ 2x | 26 | 22 | **+32.7% / +40.4% / 77%** |

Reading: on the wire the deep discount alone is the signal (+13-33% in 30 minutes at any run-up; the biggest after a ≥ 2x
run). In the filings the deep discount alone is nothing; WITH a run-up the stock drifts down over DAYS (+12-13% median
in five days, ~3/4 winners) — but n = 36 in six months, a multi-day short in the hardest names to borrow, with squeeze
tails (ELPW, CODX). The difference: a wire offering is fresh, usually registered, tradeable supply — it hits within
minutes; a filing-only deal is mostly a restricted placement, often reported days after it was agreed.
⏭ A rule needs n: the offering filings 2024-01 → 2026-05 (§28d: 133k, ~14 h SEC download, ~\$40 Haiku).

### §28f 2026 relabelled with the SUPPLY fields; the warrant overhang (2026-12-10)

**Labels.** 2026-01-01 → 11-17 (filing text 01-01 → 05-17 downloaded from sec-api.io's archive mirror,
`edgar_filing_docs.py --host secapi`: 21,939 filings, 6.56 GB, 45 min, 0 failures; 8-Ks only with items 1.01/3.02/8.01
before 05-18, all 8-Ks after). `edgar_llm_input.py` v2: a filing longer than 18,000 characters sends its first 12,000 +
windows around the supply phrases (immediately exercisable, cashless / zero-price, freely tradable, registration
rights, Regulation S, shares outstanding before/after, reset / ratchet, pre-funded, offering price) — JEM's 11-13
424B4 had "will be immediately exercisable", "cashless exercise" and "freely tradable" at 40k-300k of 389k characters.
Schema v3 (+ pre_funded_warrants_offered, resale_shares_registered, securities_tradability,
warrants_immediately_exercisable, warrant_cashless_exercise, warrant_price_reset). Pilot: JEM's 424B4 now priced,
freely tradable, immediately exercisable, cashless. 68,169 filings, \$21.19 → `data/news/edgar_llm/haiku55_2026v3/`.
`edgar_offerings.py` now treats a 424B4 / 424B1 with a price as priced (Haiku called JEM's "up to" offering proposed in
two of three prompt versions).

**Offerings 2026** (`--tag _2026` → `offerings_2026.md`, `offering_deals_2026.parquet`): 2,911 filings → 1,736 deals,
1,427 with tape; 636 filing-only, 668 wire-first, 123 EDGAR-first. The filing-only deep discount stays a coin flip with
twice the n: ≤ −50%, 115 deals, next close median +1.6% (win 56%), +5 d median +3.9%.

**The supply** (`scripts/news/edgar_supply.py` → `supply.md`): per issuer and instant, over the deals of the prior 180
days (split-adjusted counts and strikes), deep = warrant shares with strike ≤ ½ the price; / Massive's shares outstanding.
⚠ Left-censored (no deals before 2026-01 in the labels), exercises not tracked.
- JEM 12-03: deep overhang **11.5× the shares outstanding** (8M warrants at \$0.24 vs 695k shares), all registered /
  immediately exercisable; new float of the last 30 days 2.9×.
- FlushFader trips 2026-01 → 08-21 (3,617, PF 1.378): 99 with a deep overhang — PF 0.90 vs 1.44 without; split by size
  ≤ 10% PF 0.28 (16), 10-50% 2.00 (51), 50-100% 1.00 (10), > 100% 0.58 (22). z10 ≤ −10 without an overhang: 103,
  PF 0.81; with one: 2. Directionally JEM, but ~100 trips and not monotone: no rule.
- Offering deals at their own signal: a deep discount ON TOP of an existing deep overhang (13 deals) drifted UP (+5 d
  median −13% for the short) — n 13.
Reading: the measure finds JEM as an extreme (no 2026 trip comes close to 11.5×); validating it needs more history —
2024-25 (labels ~\$35; the sec-api download ~30-35 GB of the plan's 50 GB/month, ~7 GB used so far) — which also removes
the left-censoring of 2025 warrants carried into 2026.

### §28g 2024-01 → 2026-11: the labels extended; REGISTERED supply drives the drift, the discount does not; no FlushFader supply veto (2026-12-11)

**Labels.** 2024-25 offering filings (6-K, 8-K items 1.01/3.02/8.01, 424B1/3/4/5/7: 110,675) downloaded from the
sec-api.io archive mirror (31.1 GB, 209 min, 0 failures) and labelled with the v3 schema (`edgar_llm_input.py` excerpt mode,
`edgar_llm_batch.py`): **\$34.17** (input 307M + cache reads 595M, output 63M; the count tool's uncached \$55 was 1.6× high).
With 2026 (§28f): 178,844 filings labelled, 9,604 priced offering filings → **5,601 deals** (`edgar_offerings.py --tag _2024_26`,
which now takes several label/input sets; the slow outcome reads the pilot's daily stats from 2024-01; deals before the wire
labels exist (2025-11-24) are `no_wire_data`, not `filing_only`). Tables: `data/news/edgar_llm/offerings_2024_26.md`.

**The 30-minute fill model (tradeable deals only):** filing-only deep discounts stay a coin flip over 2½ years (≤ −50 %:
18 tradeable filing-only, median +0.6 %, win 56 %; 60 no-wire-data 2024-25, median +0.4 %, 53 %).

**The slow drift — `edgar_offerings_2024_26.py` → `offerings_runup_2024_26.md`.** 4,041 deals (IPOs out: an IPO's
"discount" is the first trade's pop over the offer, CGON \$19 vs \$37.94; `no_offering` out). First cut: the deep discount ×
run-up table looked like §28e (≤ −50 % and run-up ≥ 2x: 5-day median +17.6 %, n 62) — but **the same run-up WITHOUT a deep
discount drifts as much** (registered, run-up ≥ 1.25x, discount > −30 %: median +7.1 / +10.6 / +7.5 %, win 68-71 % in
2024 / 2025 / 2026, steadier than the deep cell's 59-65 %).

⭐ **THE CONTROL — a run-up with NO offering** (`runup_baseline.py`: every ticker-day of the daily stats 2024-01 → 2026-11,
8.06M): a stock up 1.25-2x over its 5-day low is a 5-day short of median **+4.0 %** (win 60 %), ≥ 2x **+9.0 %** (65 %), in
every year — the small-cap overextension reversal, offering or not. Each deal against its cell (run-up bin × price band, no
offering): under "the offering adds nothing" it beats the cell's median half the time.

| deals | n | 5-day short median | its cells' median | beat the cell | binomial p |
|---|---|---|---|---|---|
| **registered, run-up ≥ 1.25x** | 441 | **8.5 %** | 5.2 % | **60.8 %** | < 0.001 |
| … 2024 / 2025 / 2026 | 155 / 169 / 117 | 7.2 / 10.0 / 7.8 % | 5.6 / 5.1 / 5.0 % | 59.4 / 62.1 / 60.7 % | 0.024 / 0.002 / 0.026 |
| registered, run-up < 1.25x | 2,169 | 2.2 % | 0.5 % | 57.4 % | < 0.001 |
| restricted + resale registration, run-up ≥ 1.25x | 211 | 6.5 % | 4.7 % | 52.6 % | 0.49 |
| restricted, run-up ≥ 1.25x | 90 | 4.6 % | 5.0 % | 53.3 % | 0.60 |
| restricted (both kinds), run-up < 1.25x | 1,028 | 0.3-0.9 % | 0.8 % | 48.8-50.1 % | 0.6-1.0 |
| all-in ≤ −50 %, run-up ≥ 1.25x | 117 | 7.7 % | 6.4 % | 53.0 % | 0.58 |
| all-in > −10 %, run-up ≥ 1.25x | 257 | 7.2 % | 4.7 % | 61.1 % | < 0.001 |

**Reading.** The edge is **freely tradable supply arriving** — a registered offering (shelf takedown, registered direct,
underwritten follow-on) is sold into the market at once; a restricted placement (Reg S, 4(a)(2)) is not, even with resale
registration to come. The DISCOUNT carries nothing beyond it (≤ −50 % beats 53 %, > −10 % beats 61 %): a deep discount is
mostly the restricted Reg S placements of §28c. The run-up makes it bigger in points (+3-5 pp of median over the baseline
vs +1.8 pp without) because the baseline itself is already reverting. Caveats: the deal's 5-day short starts at p_0 (the last
print before the signal, often after hours), the baseline's at the close; no fills, no borrow (small caps after a run-up are
HTB: a 5-day borrow can eat most of a 3-5 pp excess); many registered deals are also on the wire (the wire book's 30-minute
short is the faster way to the same supply).

**The supply measure as a FlushFader veto — FAILS the year control** (`edgar_supply.py --deals …_2024_26 --from 2024-07-01
--tag _2024_26` → `supply_2024_26.md`; 12,925 trips 2024-07 → 2026-08, each with a full 180-day window of deals behind it):

| FlushFader trips | 2024 | 2025 | 2026 |
|---|---|---|---|
| no deep-ITM overhang | PF 1.394 (2,672) | 1.391 (6,218) | 1.410 (3,481) |
| any deep-ITM overhang | 1.401 (148) | 1.357 (270) | **0.899** (136) |
| overhang > 100 % of shares outstanding | 1.010 (7) | 1.405 (81) | 0.558 (25) |
| registered overhang > 50 % | 1.850 (24) | 1.605 (98) | 0.606 (29) |
| new float (30 d) > 50 % | 0.542 (53) | 1.329 (218) | 1.081 (150) |

§28f's 2026 result (PF 0.90 vs 1.44) was 2026 alone; 2024-25 trips with the same overhang are as good as the rest.
z10 ≤ −10 with an overhang: 17 trips, PF 4.10. **No supply veto for FlushFader.** JEM's 11.5× registered, cashless \$0.24
overhang is a one-off in 2½ years (the next-largest registered overhangs trade fine).

⏭ Open: (1) a SLOW registered-offering short (enter at the next open after the filing, hold to day 5) with fills and IBKR
borrow (IBorrowDesk) — the drift is real against its control but small after borrow; (2) the same control for the WIRE book
(§17's 30-minute short: is it the offering or the run-up?).

### §28h THE SLOW REGISTERED-OFFERING SHORT with fills and IBKR borrow — NOT a system: the edge lives in what IBKR cannot lend (2026-12-11)

User: "A slow short on registered offerings: enter at the next open, hold to day five, with fills and IBKR borrow costs."
`scripts/news/regoffer_short.py` → `data/news/edgar_llm/regoffer_short_trades.parquet`: every REGISTERED deal of §28g
(2024-01 → 2026-11); entry day E = the signal's day if before 09:30 ET, else the next; ENTRY = the \$5k VWAP from 09:30:00
on E, EXIT = the \$5k VWAP from 09:30:00 on E + h (h = 1, 3, 5); one trade per ticker at a time; a split in the hold → out.
2,530 trades (103 thin entries: < \$5k in 30 min, the VWAP of what traded).

**Gross (the 1 s tape, raw):** h = 5 PF **1.45**, mean +3.2 %, median +2.4 %, win 60 % (h = 1 1.37, h = 3 1.29). By kind:
registered directs 1.83 (970, median +6.1 %), underwritten 1.23 (1,421). By price: < \$1 1.75, \$1-5 1.38, \$5-20 1.36, ≥ \$20
1.09. By the signal's session: premarket 1.82, RTH 2.40, after hours **0.97** (an after-hours deal is priced by the open).
By year 1.06 / 1.47 / 2.12.

**IBKR borrow** (`borrow_check.py --system file --signals data/news/edgar_llm/regoffer_signals.parquet`, account 2:
1,551 units → 1,897 left to 12-30; `borrow_report.py file_regoffer_signals` → `data/borrow_ibkr/report_regoffer.md`):
2,445 resolved; ≥ \$5k available at the snapshot known before the open (~08:50) for 88 %; fee median 4 %, p75 29 %, p90 125 %
a year; the 5-day hold's fee averages 126 bp.

| part | n | PF gross | PF net of the fee | net mean |
|---|---|---|---|---|
| ≥ \$5k borrowable (what could be traded) | 2,151 | 1.19 | **0.99** | −4 bp |
| … fee < 20 % | 1,515 | 1.08 | 1.07 | +28 bp |
| … fee ≥ 20 % | 636 | 1.32 | 0.91 | −81 bp |
| < \$5k or none (NOT tradeable) | 294 | **3.17** | 2.37 | +877 bp |
| borrowable, by year 2024 / 2025 / 2026 | 739 / 763 / 649 | 0.96 / 1.07 / 1.84 | **0.77 / 0.92 / 1.55** | |
| borrowable registered directs, 2024 / 2025 / 2026 | 272 / 266 / 201 | 1.29 / 1.07 / 2.86 | 0.95 / 0.93 / 2.20 | |
| borrowable, signal before the open (pre / RTH / overnight), by year | 346 / 393 / 334 | 1.02 / 1.62 / 2.22 | 0.82 / 1.38 / 1.86 | |
| borrowable, run-up ≥ 1.25x, by year | 106 / 113 / 82 | 1.00 / 1.67 / 2.31 | 0.78 / 1.37 / 1.93 | |

**Verdict.** The drift §28g found is real, but it sits where the short cannot be put on: the unborrowable 12 % carry PF
3.17 gross, the borrowable 88 % PF 1.19 gross and **0.99 net** — limits to arbitrage, the shares nobody can lend are the
ones that fall. Every borrowable slice loses net in 2024 (0.77-0.95) and is marginal in 2025; only 2026 is good, and a
2026-only edge is what §28f taught us to distrust. No slow registered-offering short. The faster version of the same supply
is the wire book's 30-minute short (§17), which needs no overnight borrow (IBKR charges none on a short covered the same day).
⏭ If revisited: the same control (§28g) on the wire book; a 2026-only sub-book is NOT enough to trade.

**§28g follow-up — the overhang WINDOW (user: "maybe … only the last few months").** `edgar_supply_windows.py` →
`supply_windows_2024_26.md`: the deep-ITM overhang from the deals of the last W days, W = 30 / 60 / 90 / 180, same trips.
The picture does not change with W: trips with a registered overhang > 50 % have PF 1.69-2.32 (2024), 1.61-2.65 (2025),
0.44-0.61 (2026) vs ~1.39-1.41 without; > 100 %: 1.01 / 1.28-1.41 / 0.41-0.56. Only 2026 is bad, at every window — the
2025 trips with the same overhang are BETTER than the rest. No window rescues the veto.

### §28i The OTHER filing setups of §28 — delisting determinations and reverse splits show a fast short; buyouts, distress, deficiency notices nothing (2026-12-11)

User: "It seems the SEC fillings don't give much of an edge so far. What about the other ideas in this post?" (§28's list:
reverse split, buyout, delisting notice, distress — the 13D needs its own download). `scripts/news/edgar_events.py` →
`data/news/edgar_llm/events_2024_26.md` (+ `.parquet`, `events_2024_26/events/`): the v3 labels 2024-01 → 2026-11, one event
per (issuer, family) per 20 days (its first filing), the signal = EDGAR receipt (acceptance + 30 s); FAST = the side's return
\$5k VWAP +5 s → +30 min (tradeable = the entry filled within 60 s); SLOW from p_0 to the close / the 5th close (no fills;
a split between the signal and the horizon drops the slow leg — 562 of the reverse-split events, whose raw 5-day return
otherwise read −360 %); the 5-day control = §28g's no-event run-up × price cells.

| family (side) | events | tradeable | fast mean / median / PF | liquid (adv20 ≥ \$1M): n / PF | 5-day: median / beat the no-event cell |
|---|---|---|---|---|---|
| **delisting determination / suspension** (short) | 368 | 64 | **+15.0 % / +12.6 % / 7.31** | 37 / 24.7 | +9.4 % / 71 % |
| **reverse split, ratio set or effective** (short) | 966 | 170 | **+5.7 % / +4.1 % / 5.63** | 121 / 5.28 | +6.6 % / 62 % |
| reverse split proposed / range approved (short) | 214 | 16 | −1.6 % / 0.40 | 14 / 0.75 | +6.6 % / 63 % |
| cash buyout (long) | 746 | 183 | +1.0 % / +0.0 % / 4.36 | 152 / 2.73 | +0.3 % / (pinned) |
| stock buyout (long) | 565 | 107 | −0.3 % / 0.80 | 86 / 1.06 | +0.0 % |
| bid-price deficiency (short) | 711 | 39 | +0.7 % / 1.33 | 21 / 0.46 | +4.1 % / 62 % |
| equity deficiency / late report (short) | 316 / 192 | 10 / 8 | small n | | +6.5 % / +3.1 % |
| regained compliance (long) | 1,205 | 150 | +0.9 % / −0.5 % / 1.38 | 113 / 1.04 | −4.8 % / 40 % (a short?) |
| bankruptcy / default / restatement (short) | 112 / 126 / 55 | 8 / 8 / 6 | too few to fill | | |

By year (fast PF): delisting 7.1 / 22.2 / 5.3 (2024 / 25 / 26); reverse split 5.7 / 4.6 / 6.3.

- **Buyouts: none.** The premium left at the filing is a median 1.3 % — the wire carried the deal first and the price had
  jumped; 3 of 746 cash buyouts had a > 10 % premium with no move in the hour before (EVO, GRFS, AAUC: EUR / C\$ offers, a
  currency mismatch, not a lead).
- **Distress (bankruptcy, default, restatement): too few fill** (8 / 8 / 6 tradeable in 2½ years).
- **The wire overlap** (2025-11-24 → 2026-11, the window with wire labels; a wire release of the same event within 4 days):

| family | wire first: n (tradeable) · fast mean / PF | filing first | filing ONLY |
|---|---|---|---|
| delisting | 30 (7) · +3.1 % / 1.25 | 4 (2) · +8.6 % | **99 (25) · +21.9 % / 19.1** |
| reverse split | 220 (52) · +4.5 % / 3.31 | 17 (3) | **274 (45) · +6.1 % / 12.5** |
| bid deficiency | 117 (9) · −1.2 % | 14 (1) | 213 (5) · +0.7 % |

  The filings ADD events the wire book does not have (mostly 6-K foreign issuers and US issuers whose release our wire set
  misses), and those are the stronger half.
- ⚠ **The \$5k-VWAP fast model overstated exactly this trade before** (§25: the HARD delisting release, +15.6 % / PF 7.8 at
  +5 min in the VWAP model → PF 1.75 with SSR-aware real fills, 0.79 without its top 3; SSR was on at the signal for 20 of
  32). These are sub-\$1 names, mostly not IBKR-lendable. ⏭ Before any build: `pr_fill_sim.py --side short` with
  `pr_ssr_state.py` on the filing-only delisting and reverse-split events, and their IBKR borrow.

### §28j REAL FILLS for the filing shorts — both survive (unlike §25's wire version); the wire-first ones are the losers (2026-12-11)

`fill_short_events.parquet` (§28i's delisting determinations + ratio-set reverse splits, 2024-01 → 2026-11, not overnight, a
print within 120 s: 93 + 237) → `pr_fill_sim.py --side short --delays 3` (Massive NBBO quotes, the bulk prints, the queue
model, 216 ms latency; cache `data/news/pr_fill_edgar/`), `pr_ssr_state.py` (SSR on at the signal for 210 of 330 — 64 %),
IBKR borrow (`borrow_check.py`, 147 units → 1,750 left; borrowable = ≥ \$5k available at the snapshot known before the
signal: 273 of 330). `scripts/news/edgar_fill_report.py` → `data/news/pr_fill_edgar/report.md`: §25's rules (SSR-aware = take
the bid ≥ s − 5 % with SSR off, peg one tick inside the bid for 300 s with it on; fees in; \$5k a signal; exit at +30 min by
the MAKER cover step30 with a 300 s fallback — §25's fb1800 needs quotes to +70 min, this run fetched +41).

| \$5k a signal, fees in, 2.87 years | fills / signals | \$ / yr | PF | PF w/o top 3 | win | worst |
|---|---|---|---|---|---|---|
| **delisting**, SSR-aware, maker exit | 84 / 93 | +9,058 | **2.63** | **1.95** | 68 % | −4,336 |
| … the same, cover by taking the ask | 84 / 93 | +4,865 | 1.75 | 1.23 | 58 % | |
| … IBKR-borrowable | 68 / 76 | +6,106 | 2.22 | 1.59 | 69 % | |
| … borrowable and NOT wire-first | 61 / 68 | +7,111 | **3.54** | **2.42** | 70 % | |
| … wire-first (the release came first) | 10 / 11 | −845 | 0.64 | 0.04 | | |
| … by year 2024 / 2025 / 2026 (borrowable) | 15 / 21 / 32 | | 11.8 / 3.14 / **1.72** | 5.41 / 1.41 / **0.92** | | |
| **reverse split (ratio set)**, SSR-aware, maker exit | 223 / 237 | +11,036 | **2.47** | **2.19** | 57 % | −1,431 |
| … cover by taking the ask | 223 / 237 | +2,903 | 1.29 | 1.09 | 46 % | |
| … IBKR-borrowable | 188 / 197 | +7,169 | 2.11 | 1.84 | 55 % | |
| … filing-only / wire-first | 59 / 72 | +3,142 / +2,947 | 3.77 / 2.05 | 2.56 / 1.56 | | |
| … by year 2024 / 2025 / 2026 (borrowable) | 24 / 56 / 108 | | 2.45 / **1.27** / 2.65 | 0.85 / **0.86** / 2.13 | | |

- **Unlike §25 these survive real fills** (§25's wire delisting short: PF 1.75, 0.79 without its top 3). The difference is
  the wire-first events: on the wire they ARE the book; from EDGAR they are 11 of 93 and lose (PF 0.64) — the release's
  crowd is in before the filing. What EDGAR adds is the delisting the wire never carried (filing-only PF 4.18).
- **The exit matters as much as the entry:** the maker cover doubles the dollars of taking the ask (delisting +9.1k vs
  +4.9k a year; reverse split +11.0k vs +2.9k).
- **Weak spots:** the borrowable delisting book in 2026 (PF 1.72, 0.92 without its top 3, 32 fills) and the borrowable
  reverse splits in 2025 (1.27 / 0.86, 56 fills). Most names are under \$1 (⚠ IBKR's short rules for sub-\$1 names not
  checked). The reverse-split short already exists as a WIRE rule in the news book; the filings add its filing-only half.
- ⏭ To make it a system: the live EDGAR poll already exists (news chunk 3) — a delisting / reverse-split classifier on
  8-K / 6-K text in the live pipeline, these entry / exit rules, and a skip when the wire carried the same event first.

**§28j follow-up — the dissemination lag** (user: "there is a lag between [the EDGAR receipt] and when the filing gets posted
on the sec website … as much as 30s. Do these experiments account for that?"). They do: every event's t0 is acceptance + 30 s
(§28c), and the fill sim's signal is t0 + 3 s. `scripts/news/edgar_fill_delays.py` → `data/news/pr_fill_edgar/delays.md`
reruns the fills at signal = acceptance + 33 / 60 / 90 / 150 s (the SSR state at each signal second: SSR on grows 61 → 81 %
for the delistings), the same rules:

| family, subset | +33 s | +60 s | +90 s | +150 s |
|---|---|---|---|---|
| delisting, all — PF (w/o top 3) · \$/yr | 2.63 (1.95) · 9,058 | 2.10 (1.52) · 6,922 | 2.12 (1.55) · 7,166 | 1.92 (1.37) · 5,836 |
| delisting, not wire-first | 4.05 (2.89) · 9,903 | 2.89 (1.97) · 7,557 | 2.92 (2.04) · 7,901 | 2.54 (1.72) · 6,536 |
| reverse split, all | 2.47 (2.19) · 11,036 | 2.29 (2.05) · 9,283 | 2.12 (1.88) · 8,377 | 2.09 (1.84) · 7,588 |
| reverse split, not wire-first | 2.73 (2.27) · 8,089 | 2.56 (2.19) · 6,669 | 2.44 (2.06) · 6,100 | 1.82 (1.52) · 4,108 |

The edge decays with the delay (a quarter of the dollars by +60 s, a third by +150 s) but every cell keeps PF ≥ 1.8 and ≥ 1.37
without its top 3 — a live pipeline (poll + fetch + classify) that lands within a minute of the posting keeps most of it.

**§28j follow-up 2 — IBKR's short margin makes these small** (user 2026-12-11: "check IBKR's rules for shorting sub-\$1
stocks. How much margin would those take?"). IBKR's US margin table (interactivebrokers.com/en/trading/margin-stocks.php,
US resident, US stocks, Reg T margin account, fetched 2026-12-11) — SHORT positions, initial / maintenance:
31.5 % / 30 % of the value above \$15.87 / \$16.67; **\$5.00 a share** between \$5 and there; **100 % of the value** from
\$2.50 to \$5; **\$2.50 a share at \$2.50 or less**. Plus a \$2,000 minimum equity to hold any short (IBKR FAQ 23599318),
and house margins above these (the paper account's 12-09 shorts BNAI \$16.45 and MBX \$79.34 carried a maintenance of
≈ 2.0× their value). The filing shorts' names: median \$0.33 at the signal, 84 % under \$1, 91 % at or under \$2.50 — a
\$5k short needs a median \$38k of initial margin (p75 \$110k, p90 \$244k). Sized by the margin instead (notional =
min(\$5k, the margin per trade / the requirement per \$), the same per-fill P&L scaled; the queue model was run at \$5k,
so smaller orders would fill a little better):

| margin per trade | delisting: median notional · \$/yr · PF (w/o top 3) | reverse split |
|---|---|---|
| \$5k | \$790 · +1,913 · 2.14 (1.00) | \$608 · +1,425 · 2.10 (1.53) |
| \$10k | \$1,580 · +3,026 · 2.21 (1.17) | \$1,216 · +2,622 · 2.17 (1.66) |
| \$25k | \$3,950 · +3,956 · 2.06 (1.27) | \$3,040 · +5,174 · 2.21 (1.76) |
| (\$5k notional, no margin) | \$5,000 · +9,058 · 2.63 (1.95) | \$5,000 · +11,036 · 2.47 (2.19) |

The edge per dollar stays (PF ≈ 2.1-2.2) but the margin caps the dollars at a few thousand a year each: the margin, not the
signal, is the constraint. (A broker with a lower sub-\$1 short requirement would change this; IBKR's \$2.50 a share is the
binding term.)

**… with a \$50-80k IBKR account** (user 2026-12-11: "we'll have over 50k in the IBKR account, maybe around 70-80k"). The
307 fills hold [signal, +35 min]: **at most 2 are open at once**, so a large share of the equity can back one trade. Per-trade
margin at \$5k notional: median \$39k, p90 \$245k, max \$2.1M (a sub-penny name) — the cap stays essential. Sized by a margin
budget per trade (both families together; per family in `data/news/pr_fill_edgar/`'s run):

| margin per trade | trades at the full \$5k | \$ / yr | PF | PF w/o top 3 |
|---|---|---|---|---|
| \$25k | 38 % | +9,130 | 2.14 | 1.75 |
| \$40k | 52 % | +10,816 | 2.17 | 1.83 |
| \$50k | 57 % | +11,680 | 2.21 | 1.88 |

⚠ The budget is shared with whatever else holds IBKR margin at that minute (GapFader's open, the HTB shorts), and IBKR's
house margin can exceed the \$2.50 a share (the paper shorts of 12-09 carried ≈ 2× their value) — the live sizer must read
the account's own margin (a what-if order) rather than the table.

**… the PRICE FLOOR (user 2026-12-11: "Sub-penny stocks we'll avoid. What if we avoided stocks below 10c?" → "Let's use the
5c floor then.")** Both families, the SSR-aware entry and maker cover, sized by a \$50k margin cap:

| floor (price at the signal) | fills | \$ / yr | PF | PF w/o top 3 | worst single-trade margin at \$5k |
|---|---|---|---|---|---|
| none | 307 | +11,680 | 2.21 | 1.88 | \$2.1M |
| **5¢ — ADOPTED** | 280 | **+11,313** | 2.19 | 1.86 | \$248k |
| 10¢ | 238 | +9,551 | 2.03 | 1.69 | \$124k |
| 20¢ / 50¢ / \$1 | 185 / 113 / 45 | +8,372 / +5,923 / +1,661 | 2.05 / 2.17 / 1.95 | 1.66 / 1.55 / 0.85 | |

By price band at \$5k (no margin): < 5¢ 27 fills PF 3.00; **5-10¢ 42 fills +\$17.3k PF 7.42** (the best band — a 10¢ floor
would cut it); 10-20¢ 1.85; 20-50¢ 1.87; 50¢-\$1 2.29; \$1-2.50 1.39; > \$2.50 2.95. ⭐ The spec so far: EDGAR delisting
determinations + ratio-set reverse splits, signal ≤ ~60 s after posting, price ≥ \$0.05, SSR-aware entry (take ≥ s − 5 %
with SSR off, peg inside the bid 300 s with it on), maker cover step 30 s → taking after 300 s at +30 min, size = min(\$5k,
the margin budget ÷ IBKR's requirement) — the requirement read from the account (what-if), not the table.

**… the EDGAR ACCEPTANCE → VISIBLE LAG, measured (user 2026-12-11: "is it erratic or does it always take around 30s?").**
`scripts/news/edgar_poll_lag.py` polled the free getcurrent Atom feed (the path a live pipeline would use) every ~1.7 s,
06:30-08:30 ET 2026-12-11 (4,228 polls, 70 read timeouts), and stamped each new accession's first sighting against its
acceptance time (to the second). 90 filings accepted after the poll started:

| | n | median | p10 | p25 | p75 | p90 | p95 | max |
|---|---|---|---|---|---|---|---|---|
| lag, s | 90 | 33.1 | 25.9 | 29.4 | 35.8 | 38.7 | 41.5 | 58.6 (a TA-1) |

- STEADY, not erratic: sd 5.8 s, floor ~23 s (no filing ever appeared sooner) — a fixed dissemination pipeline. 8-K
  median 32.8 (max 36.7), 6-K 33.2 (max 44.3); every 15-minute bucket's median 30-38 s, the 08:00 wave included.
- The measurement adds 0-1.7 s (poll cadence) + 0-1 s (acceptance stamp truncated to the second): the true lag is ≈ 31 s.
- The fill simulations' +30 s (+3 s classify) = the MEDIAN case; p95 (≈ 42 s) sits between the +33 and +60 s runs above.
- ⚠ A quiet pre-market sample (~45 filings/h). The after-close peak (16:00-17:30 ET, the bulk of the ~4.6k/day) is
  untested — rerun the poller then before relying on the tail.

**§28j follow-up 4 — IBKR's REAL FEES cut the book in half; the reverse split barely survives** (user 2026-12-11: "those
results might not be including the 0.35c commission we'd be paying at IBKR … Unless they are making >50% moves with
regularity, we're unlikely to cover costs"). `scripts/news/edgar_fill_ibkr_fees.py` → `data/news/pr_fill_edgar/ibkr_fees.md`.
⚠ Every fill sim so far priced fees as Lightspeed venue fees PER SHARE (maker +0.20c rebate, taker −0.30c): on a 5c stock
that is a +8 % of value CREDIT for a maker round trip — the sub-dime results were partly the rebate. IBKR Pro Tiered (US,
fetched 2026-12-11): commission \$0.0035/sh, min \$0.35, **max 1 % of trade value**; clearing \$0.0002/sh, max 0.5 % of value;
exchange: sub-\$1 take 0.30 % of value, make ≈ 0; SEC on the short sale. The 1 % cap means 0.35c/share never applies under
35c: a \$5k round trip costs 3.4 % at 5c (2.8 % all-maker), 3.0 % at 10c, 2.7 % at 35c, 2.1 % at 50c, 1.3 % at \$1.

| \$50k margin cap, 5c floor | fills | mean gross move | IBKR fee (% value) | \$/yr old fees → IBKR | PF old → IBKR | IBKR PF w/o top 3 |
|---|---|---|---|---|---|---|
| delisting | 75 | +9.5 % | 1.61 % | 5,264 → **3,903** | 2.32 → **1.88** | 1.22 |
| reverse split | 205 | +2.8 % | 1.91 % | 6,473 → **2,248** | 2.15 → **1.30** | 1.04 |
| both | 280 | +4.6 % | 1.83 % | 11,736 → **6,152** | 2.22 → **1.51** | 1.26 |

By band at \$5k, IBKR PF: <5c **0.90**, 5-10c **2.85** (1.49 w/o top 3), 10-20c **0.96**, 20-50c 1.12, 50c-\$1 1.78, \$1-2.50
1.24, >\$2.50 2.84 — the 5-10c band survives (+7.6 % mean gross vs 2.7 % fees), the rest of the sub-50c book is ~break-even.
The delisting short remains a candidate; the reverse-split short is fee-bound (+2.8 % gross mean against 1.9 % fees).

**§28j follow-up 5 — EVERY news book re-priced at IBKR fees** (user 2026-12-11: "Rerun the news books with IBKR fees.
How many of those trades are under \$1?"). `scripts/news/pr_book_ibkr_fees.py` → `data/news/pr_study/book_ibkr_fees.md`:
the same fills and rules as pr_book_pf.py / pr_dl_fill_report.py / edgar_fill_report.py, \$5k a signal, fees re-priced
(IBKR Pro Tiered, follow-up 4). The wire books span ~1 year (2025-11/12 → 2026-11); the EDGAR books 2.87 years.

| book | fills | sub-\$1 (entry price) | \$ old → IBKR | PF old → IBKR | IBKR w/o top 3 | IBKR sub-\$1 / ≥ \$1: \$ · PF |
|---|---|---|---|---|---|---|
| reverse split short (wire, SSR-aware) | 212 | 197 (93 %) | 42,507 → **27,027** | 3.85 → **2.37** | 2.15 | +29,572 · 2.77 / −2,545 · 0.16 |
| reverse split, maker only | 74 | 69 (93 %) | 18,431 → 11,758 | 10.64 → 4.96 | 3.59 | +11,570 · 5.25 / +189 · 1.76 |
| guidance-lowered short | 137 | 1 (1 %) | 20,539 → 20,129 | 5.61 → 5.41 | 4.53 | — / +20,125 · 5.40 |
| deep-discount offering short (≤ −30 %) | 38 | 7 (18 %) | 20,811 → 19,932 | 4.59 → 4.34 | 3.00 | +6,703 · 3.94 / +13,229 · 4.58 |
| RTH offering short | 39 | 6 (15 %) | 13,334 → 12,437 | 4.99 → 4.55 | 2.38 | +5,013 · 20.7 / +7,424 · 3.28 |
| contract long (premarket) | 117 | 13 (11 %) | 17,738 → 16,179 | 5.83 → 4.68 | 2.83 | +2,881 · 3.05 / +13,299 · 5.44 |
| sales breakout long (\$20-100M) | 67 | 1 (1 %) | 8,001 → 7,772 | 2.97 → 2.85 | 2.10 | — / +8,015 · 3.02 |
| delisting short (wire §25) | 26 | 18 (69 %) | 6,172 → 4,700 | 1.75 → 1.54 | 0.66 | +5,778 · 1.97 / −1,078 · 0.61 |
| EDGAR delisting short (§28j) | 84 | 63 (75 %) | 25,996 → **15,443** | 2.63 → **1.83** | 1.31 | +12,403 · 1.84 / +3,040 · 1.81 |
| EDGAR reverse-split short (§28j) | 223 | 199 (89 %) | 31,675 → **7,765** | 2.47 → **1.26** | 1.07 | +6,582 · 1.23 / +1,182 · 1.74 |

- The books that trade ≥ \$1 names barely move (guidance, offerings, contract, sales: −1 to −9 %). The sub-dollar books
  lose 30-75 % of their dollars: wire reverse split −36 %, EDGAR delisting −41 %, EDGAR reverse split −75 %.
- The WIRE reverse-split short stays strong (PF 2.37, 2.15 w/o top 3) — its sub-dollar names move enough. The EDGAR
  reverse-split short (the filing-only half of the same trade) does not (1.26 / 1.07).
- ⚠ None of these is margin-sized: 93 % of the wire reverse-split fills are sub-\$1, so IBKR's \$2.50/share short margin
  (follow-up 2) binds there exactly as it does for the EDGAR shorts.

**§28j follow-up 6 — the WIRE reverse-split short sized by IBKR margin** (user 2026-12-11: "Size the wire reverse-split
book by margin too."). `scripts/news/pr_rs_margin.py` → `data/news/pr_study/rs_margin.md`: 212 fills 2025-12-02 → 2026-11-27
(≈ 1 year), IBKR fees, size = min(1, budget / the Reg T requirement of a \$5k short at the signal price). Median signal
price \$0.31 (p25 \$0.14); a \$5k short needs median \$40k of margin (p75 \$91k, p90 \$150k, max \$667k). Overlap (60-min hold):
184 signals alone, 19 with one other open, 9 with 2-3 others.

| margin budget per trade | 5c floor: fills · at full \$5k · \$/yr · PF (w/o top 3) | no floor: \$/yr · PF |
|---|---|---|
| \$25k | 205 · 33 % · 8,397 · 1.58 (1.31) | 8,683 · 1.60 |
| \$40k | 205 · 52 % · 10,536 · 1.60 (1.38) | 10,993 · 1.63 |
| \$50k | 205 · 58 % · **12,590 · 1.69 (1.48)** | 13,161 · 1.72 |
| \$75k | 205 · 72 % · 16,949 · 1.89 (1.68) | 17,806 · 1.94 |
| none (\$5k notional) | 205 · 100 % · 22,994 · 2.15 (1.93) | 27,421 · 2.37 |

Margin halves the dollars again (\$27k at IBKR fees → \$12.6k at a \$50k budget, 5c floor) because the best names are the
cheapest. By band at \$5k: 5-10c PF 23 (21 fills), 10-20c 4.38 (51), 20-50c **0.78** (65), 50c-\$1 2.98 (53), ≥ \$1 0.22 /
0.00 (15) — a non-monotone pattern on ~1 year; not a filter to fit. With the EDGAR delisting short (≈ \$3.9k/yr) the
sub-dollar shorts ≈ \$16-17k/yr on a \$50k-per-trade budget, both drawing on one IBKR margin pool.

## §29 ACTIVIST / CONTROL STAKES — the initial 13D carries no tradeable edge (2026-12-11)

User: "Let's leave this aside for now and go over the activist stakes." Every initial Schedule 13D 2024-01 → 2026-11
(2,681 filings, edgar_filing_docs.py --forms 'SC 13D,SCHEDULE 13D' --xml --keep-index → data/news/edgar13d/docs; the
11,231 amendments → data/news/edgar13da/docs, not yet used). Parsed for FREE (no LLM): the subject CIK from the index page
(100 %); since Dec 2024 the 13D is structured XML (schedule13D X0202: per reporting person percentOfClass,
aggregateAmountOwned, typeOfReportingPerson, fundType, dateOfEvent, item 4 transactionPurpose) — 1,788 of the 2025-26
initial filings; 2024 is HTML (percent by regex, 70 %). `scripts/news/edgar_13d.py` → `data/news/edgar13d/events.md`:
one event per issuer per 20 days on a listed common stock, LONG, signal = acceptance + 30 s, tape / drift / §28g control
as edgar_events.py.

| | events | tradeable (+5 s fill ≤ 60 s) | fast (+30 min) mean / median / win | fast PF (w/o top 3) | close median | 5-day median | beats its no-event cell |
|---|---|---|---|---|---|---|---|
| all | 1,810 | 381 | +2.7 % / +0.1 % / 52 % | 2.99 (2.36) | +0.1 % | −0.4 % | 49.6 % |
| 2024 / 2025 / 2026 | 599 / 617 / 594 | 142 / 128 / 111 | +4.7 / +2.2 / +0.9 % | 5.0 / 2.4 / 1.6 | | | 52 / 51 / 47 % |
| funds (IA/PN filers) | 514 | 110 | +3.8 % / +0.2 % / 57 % | 5.9 | +0.3 % | +0.1 % | 53.8 % |
| activist keywords in item 4 (XML) | 364 | 80 | +1.9 % / 0.0 % | 2.76 (1.28) | +0.4 % | −0.3 % | 51 % |
| … ≥ \$1 | 322 | 64 | +0.6 % / −0.1 % | 1.55 (**0.88**) | | | 51 % |

- The median 13D does nothing (fast +0.1 %, 5-day −0.4 %, half beat their cell). The mean is a few sub-dollar squeezes
  (BNED 18c +183 %, WW 15c in bankruptcy +73 %, GTI 10c +74 %) — the sub-\$1 band carries the fast PF 5.8, with the IBKR
  fee / margin problem of §28j.
- 57 % of the filings land after the close and only 21 % of events fill within 60 s.
- Activist language (nominate, proxy, strategic alternatives, sale of the company, …; keyword split, 2025-26 XML) adds
  nothing; the fund filers' edge is 2024 + 2026 and dies without the top 3 in 2025 (0.91).
→ No initial-13D system; the labelling batch for item 4 purpose is not worth running. Untested: AMENDMENTS that carry a
new take-private / acquisition PROPOSAL (a holder offering to buy the rest at a price — often public first in the 13D/A).

### §29b TAKE-PRIVATE PROPOSALS in 13Ds — a real long: fresh offers ≥ 10 % above the last print run +6 % in 30 min (2026-12-11)

User: "Test the amendments for take-private proposals." `scripts/news/edgar_13d_proposals.py` → `data/news/edgar13d/proposals.md`
(+ `proposals_2024_26.parquet`): item 4 of every 13D and 13D/A 2024-01 → 2026-11 (13,912 filings; XML transactionPurpose,
or the HTML text between Item 4 and Item 5) matched for a buy-the-company phrase (non-binding proposal / offer / letter,
proposal or offer to acquire, acquire all of the outstanding shares, going / take private): 671 filings → 435 events with
a tape (first per issuer per 90 days). The raw set is noisy (the generic Item 4 list "… a take-private transaction that
could result in …", prices picked up far from the phrase, signed mergers already announced). CLEAN = not a signed merger,
the "\$X per share" within 600 characters after the phrase, not the boilerplate, offer 0-200 % above p_0 (65 events);
FRESH = no date within ±300 characters of the phrase older than 10 days (57). LONG, signal = acceptance + 30 s.

| fresh proposals | events | tradeable | +30 min mean / median / win | PF (w/o top 3) | next open median | close median / mean / win | 5-day median |
|---|---|---|---|---|---|---|---|
| premium 0-10 % | 17 | 10 | +0.7 / +0.3 % / 70 % | 3.21 (0.42) | 0.0 % | −0.3 / −0.2 % / 35 % | +0.2 % |
| 10-25 % | 14 | 7 | +6.4 / +5.7 % / 71 % | 21 (3.7) | +4.3 % | +6.0 / +8.6 % / 86 % | +4.5 % |
| 25-50 % | 15 | 13 | +5.0 / +6.7 % / 69 % | 3.5 (1.4) | +11.2 % | +12.9 / +11.5 % / 87 % | +11.0 % |
| 50-200 % | 11 | 8 | +22.1 / +14.5 % / 88 % | 68 (13) | +21.5 % | +8.9 / +21.5 % / 73 % | +6.5 % |
| **≥ 10 %** | **40** | **28** | **+10.3 / +6.2 % / 75 %** | **10.3 (5.6)** | **+7.6 %** | **+9.0 / +13.2 % / 82 %** | **+6.6 %** |
| … 2024 / 2025 / 2026 | 11 / 18 / 11 | 8 / 13 / 7 | +15.1 / +5.6 / +13.4 % | w/o top 3: 85 / 1.14 / 1.22 | | close win 91 / 89 / 64 % | |
| … ≥ \$1 | 38 | 27 | +9.9 / +5.7 % | 9.65 (4.93) | | +9.0 / +13.5 % / 84 % | |
| … adv20 ≥ \$1M | 23 | 19 | +7.1 / +5.7 % | 6.90 (3.33) | | +9.1 / +12.3 % / 91 % | +8.2 % |

- The market prices a public offer only partly: from the last print before the filing, the stock closes a median +9 %
  higher when the offer stands ≥ 10 % above it; offers within 10 % do nothing (already priced — or not credible).
- 38 of the 40 trade above \$1 (median p_0 ≈ \$4.4): the sub-dollar fee and margin problems of §28j do not apply; a long,
  so no borrow and no SSR. ~14 events a year (55 % premarket, 33 % after the close).
- ⚠ Small n with hand-set filters (the clean/fresh rules and the 10 % premium line were set after a first look); the fast
  leg is the \$5k VWAP model, not the real-fill sim; and the bidder often issues a press release at the same time — the
  wire may carry some of these first. Next: the real-fill long sim, and the overlap with the wire book.

### §29c 13D proposals — REAL FILLS: only a marketable entry catches it (+5.2 % a fill, PF 4.5); ~3/4 are EDGAR-first (2026-12-11)

User: "Run the real-fill sim and check the wire overlap". `pr_fill_sim.py --side long --events
data/news/edgar13d/fill_long_events.parquet --types all --cache data/news/pr_fill_13d --post 4400 --delays 3` (the 65 clean
proposals; 57 simulated, overnight skipped) → `scripts/news/edgar_13d_fill_report.py` → `data/news/pr_fill_13d/report.md`.
IBKR fees, \$5k, exit at +30 min.

| fresh offers ≥ 10 % (38) | fills | \$ (2.87 yr) | mean / fill | PF | PF w/o top 3 | win |
|---|---|---|---|---|---|---|
| **take ≤ +5 % / exit step10 fb300** | **30** | **+7,830** | **+5.2 %** | **4.50** | **2.03** | 60 % |
| take1 3 s ≤ +2 % | 22 | +1,458 | +1.3 % | 1.86 | 0.76 | 68 % |
| step 3 s ≤ +5 % | 24 | +1,525 | +1.3 % | 1.73 | 0.74 | 54 % |
| join touch 60 s | 4 | +559 | | | | |
| (premium < 10 %, take) | 10 | −1,089 | −2.2 % | 0.03 | | 20 % |

- The patient entries fill only the names that do NOT run (adverse selection): the edge needs a MARKETABLE limit capped at
  +5 % — the same take|500bp the news shorts use with SSR off. Real fills halve the \$5k-VWAP model's +10.3 %.
- Take, by year: 2024 +\$985 PF 2.4 (6 fills), 2025 +\$3,085 PF 3.6 (14), 2026 +\$3,761 PF 11.4 (10). By session: premarket
  19 fills +\$4,619 PF 3.5; after the close 8 fills +\$210; RTH 3 fills +\$3,001. ≈ \$2.7k a year at \$5k a trade — liquid
  names (median ≈ \$4), so the size could go up, untested.
- WIRE OVERLAP (the labelled wire exists from 2025-11-24; 26 clean events since): 18 filing-only, 1 filing-first (BARK: the
  wire 21 min later), 5 wire-first (SEER, GDC, INMD, PETS 06-29, RPAY — the release 9 min to 9 h before the 13D), 2 false
  matches (YI earnings, DIN a promotion). ≈ 3/4 are first or only on EDGAR. The wire-first ones still made money (PETS
  +\$1,144, RPAY +\$345): the offer is not fully priced even after the release.

### §29d Does the 13D proposal rule need an LLM? The keyword rule finds 60 % of the priced offers at 66 % precision (2026-12-11)

User: "Would we need an LLM to parse the 13D data or could we extract this info some other way?" → "Do it."
`scripts/news/edgar_13d_llm.py` (Haiku 5.5 batch, \$0.18): item 4 of the 671 keyword hits + a random 1,500 of the 9,059
filings with an item 4 the keywords miss, labelled new_proposal / revised_proposal / recount / signed / withdrawn /
generic_possibility_only / none, + whole-company, the price and its unit, the proposal date → `data/news/edgar13d/llm_eval.parquet`.
"Priced proposal" = the LLM says new or revised, for the whole company, with a price.

| rule | flagged | priced proposals found | precision | recall (est.) |
|---|---|---|---|---|
| keyword phrase alone (pre-filter) | 671 | 134 | 23 % (LLM: 214 generic lists, 138 signed, 91 none, 41 recounts) | **85 %** (134 of ~158; ~24 missed, ≈ 8 a year) |
| CLEAN rule (§29b: price near the phrase, not boilerplate, not signed) | 148 | 95 | **66 %** (17 recounts, 16 signed, 10 withdrawn / rejected) | **60 %** |

- The clean rule's misses are real offers whose price sits far from the phrase (Nordstrom \$23, Vacasa \$5.75, ReNew \$7.07,
  Singular Genomics \$24, 23andMe \$0.40); its false positives are recounts, rejections and withdrawals that keywords
  cannot tell from a new offer. The keyword pre-filter misses differently-worded offers ("possible cash offer", a scheme of
  arrangement, "proposes to acquire": OneConnect, Inspirato, ReNew, Dada).
- The regex price matched the LLM's within 1 % on 86 %; the misses are per-ADS vs per-share, a par value (\$0.01), ranges.
→ Live: send EVERY 13D / 13D/A to Haiku (~15 a day, ≈ \$0.0001 each, +1-2 s on top of the ~31 s posting lag) — keywords
  would lose ~40 % of the events and pass a third of noise. The §29b-c book (the clean rule) is a subset; an LLM-built book
  would be larger.

### §29e The LLM-built proposal book — bigger and a little better than the keyword book (2026-12-11)

User: "Yes" (label every 13D / 13D/A, rebuild). The 7,559 remaining filings labelled (\$0.51; all 9,730 with an item 4 now
labelled, \$0.69 in all). `scripts/news/edgar_13d_llm_book.py` → `data/news/edgar13d/llm_events.parquet`: new or revised
proposal, whole company, priced (per share / per ADS USD, a range's low end), listed common, first filing per issuer
within 3 days → 118 events, 111 with a tape (84 new, 27 revised; 48 also in the keyword book). Real fills
(`pr_fill_sim.py --side long --delays 3 --post 4400` → `data/news/pr_fill_13d_llm/sim.parquet`) →
`scripts/news/edgar_13d_llm_report.py` → `data/news/pr_fill_13d_llm/report.md`. IBKR fees, \$5k, exit +30 min.

| real fills, take ≤ +5 % / exit step10 fb300 | events | fills | \$ (2.87 yr) | mean / fill | PF | PF w/o top 3 | win |
|---|---|---|---|---|---|---|---|
| premium ≤ 0 | 17 | 11 | −1,410 | −2.6 % | 0.12 | | 18 % |
| 0-10 % | 26 | 20 | −1,865 | −1.9 % | 0.06 | | 25 % |
| 10-25 % | 25 | 19 | +1,649 | +1.7 % | 2.55 | 1.00 | 53 % |
| 25-50 % | 18 | 16 | +3,751 | +4.7 % | 4.66 | 1.58 | 69 % |
| > 50 % | 11 | 8 | +5,174 | +12.9 % | 9.41 | 0.44 | 63 % |
| **premium ≥ 10 %** | **54** | **43** | **+10,574** | **+4.9 %** | **4.92** | **2.84** | 60 % |
| … keyword book (§29c, for comparison) | 38 | 30 | +7,830 | +5.2 % | 4.50 | 2.03 | 60 % |
| … ≥ 10 %, take ≤ +2 % | 54 | 32 | +6,156 | +3.9 % | 4.02 | 2.11 | 59 % |
| … ≥ 10 %, patient (take1 3 s / step 3 s) | 54 | 29-31 | +1,550-1,835 | ≈ +1.1 % | 1.9 | 0.8-0.9 | |

- ≥ 10 % by year: 2024 +\$2,411 PF 3.74 (w/o top 3 0.70), 2025 +\$4,449 4.42 (1.37), 2026 +\$3,714 8.17 (0.97) — every year
  positive, each carried by a few big offers. New proposals +\$8,421 PF 4.47; revised +\$2,153 PF 8.86.
- Session: premarket 27 fills +\$7,188 (+5.3 %/fill, PF 4.63, 2.29 w/o top 3); after the close 11 fills +\$374 (+0.7 %);
  RTH 5 fills +\$3,012.
- The 21 events ONLY the LLM finds: 17 fills +\$2,023 PF 2.42 (0.68 w/o top 3) — weaker than the keyword-found ones (PF 7.7).
- Wire (from 2025-11-24, matching on offer-titled releases): 11 filing-only +\$2,855, 5 wire-first +\$991.
→ ≈ \$3.7k a year at \$5k a trade, premarket the core. A small system; the take-private book would sit beside the wire's
  takeover rule rather than replace it.

## §30 The SECOND WAVE after a thin-name news spike — buying it loses; a tightening spread does not rescue it (2026-12-11)

User (QXL 12-03: the 07:48 spike, a fade, 07:56 out-traded 07:49, 08:00 out-traded 07:56, then +150 %): "look for similar
such patterns where we aren't trading the immediate news, but the unexpected reaction to it after the first 5m … if after
7:49 the bid/ask spread started to tighten up after the volume started to pick up" (the SMB spread-tightening idea).
QXL itself (`scripts/news/spread_tape_probe.py`, Massive REST): the spread went 12.3c / 391 bp in the spike minute → 4.7c
(07:49) → 3.1-3.9c in the fade → ≈ 3.0c through the second wave (07:57-08:03) → 2.1-2.7c in the 08:04-08:14 base → 2.5-3.8c in
the 08:16 thrust; in bp 198 → 50-60 (mostly the price doubling).
Study (`scripts/news/second_wave.py scan | quotes | spread` → `data/news/second_wave/`): the labelled wire 2025-11-24 → 11-27
(QXL's 12-03 release is after the labels end), thin names (prior-20-day ADV < \$20M), pre / RTH, the first release of the
day. SPIKE = the 1 s VWAP ≥ +10 % over p_0 within minutes 0-1 and ≥ \$300k traded; SECOND WAVE = the first minute 4-20 whose
share volume beats max(minute 0, minute 1) and closes up; LONG at the \$5k VWAP from the end of that minute + 5 s; CONTROL =
the spikes without a wave, entered at minute 8. \$5k-VWAP model, no fees.

| | events | +30 min mean / median / win | PF | +60 min median / PF |
|---|---|---|---|---|
| all spikes | 709 | −2.8 / −3.3 % / 36 % | 0.64 | −4.1 % / 0.60 |
| **second wave** | **311** | **−2.2 / −6.2 % / 38 %** | **0.80** | −8.6 % / 0.72 |
| no wave (minute 8) | 398 | −3.3 / −2.4 % / 35 % | 0.40 | −2.8 % / 0.41 |
| wave at minute 8-12 | 37 | +5.5 / −0.5 % / 49 % | 1.62 | −0.5 % / 1.54 |

SPREAD (Massive NBBO quotes for the 311 waves + 192 no-wave controls, time-weighted per minute): at the wave minute the
spread is 0.88× the fade minutes' in cents, 0.85× in bp (controls at minute 8: 0.97 / 0.99) — it does tighten as the volume
returns. Pooled, log spread_bp = 6.52 − 0.174 log \$vol + 0.156 log price, so "tighter than the volume predicts" is the
residual change. By tercile of each measure, the tightest third: cents ratio ≤ 0.79 → +30 min median −5.2 %, PF 1.02;
bp ≤ 0.75 → −5.9 %, 1.00; residual → −5.6 %, 1.06 (the middle and widest thirds 0.56-0.80). Every tercile's median loses
5-10 %; the tightest third is only break-even on the mean (a few big winners).
→ On thin names the second wave is not a long, and spread tightening does not find the QXL-type winners — the pattern
mostly marks a bigger crowd to fade (short side: the wave's +60 min median −8.6 %, but sub-\$20M names = borrow / SSR).
Untested: liquid names (ADV ≥ \$20M), and spread tightening as a filter at OTHER moments (a later breakout, the base).

### §30b PYRAMIDING into the post-spike moves — the shape is right (small losers, big winners) but it does not pay (2026-12-11)

User: "What if we were constantly averaging up into the winners every 30-60s? … a new buy every 30s if that buy is higher
than the previous buy … our losers would be quite small." `scripts/news/second_wave_pyramid.py` → `data/news/second_wave/pyramid.md`
(+ `.parquet`): §30's events; \$1k clips at the \$1k VWAP, the first at the wave signal (minute 8 without a wave); every 30 /
60 s one more clip if the last 1 s VWAP is above the last buy (≤ 10 clips); STOP every second below the last buy or below
the average cost by 5 / 10 %; else exit at +30 min, the exit at the VWAP of the whole position's dollars. Controls: no adds
(one clip, same stop) and RANDOM adds (a coin flip each step). No fees.

| second waves (311), 30 s steps | stop | \$ total | PF | PF w/o top 3 | win | avg win / loss | clips | stopped |
|---|---|---|---|---|---|---|---|---|
| add when above the last buy | avg cost −5 % | +1,536 | 1.04 | 0.67 | 9 % | +\$1,490 / −\$136 | 3.1 | 91 % |
| … random adds | avg cost −5 % | −5,642 | 0.91 | 0.63 | 9 % | | 4.4 | 90 % |
| … one clip | avg cost −5 % | −3,293 | 0.78 | 0.61 | 15 % | +\$248 / −\$55 | 1 | 85 % |
| add when above the last buy | avg cost −10 % | +3,026 | 1.04 | 0.74 | 16 % | +\$1,692 / −\$320 | 4.3 | 76 % |
| … random adds | avg cost −10 % | +14,490 | 1.11 | 0.88 | 25 % | | 7.4 | 64 % |
| add when above the last buy | last buy −5 % / −10 % | −9,529 / −12,584 | 0.56 / 0.78 | 0.32 / 0.53 | 12-14 % | | 2.6-4.0 | 90-98 % |

- It does make the losers small and the winners large (avg win ≈ 11× the avg loss) — but 85-91 % of the trades stop out:
  the 1 s VWAP of these thin names swings 5-10 % inside a minute, so a tight stop fires on noise and the rare runners
  (9-16 % win) do not pay for the stream of small losses. Without the top 3, every variant is below 1 (0.32-0.74).
- Adding on strength is no better than adding at RANDOM (60 s, avg −10 %: up −\$4,488 PF 0.93, random +\$19,508 PF 1.22): the
  "add when it is working" rule carries no information here — the result is the tail of a few runners.
- All 709 spikes: every variant loses (PF 0.40-0.91). With fees (IBKR \$0.35 a clip minimum, sub-dollar names 1 %) worse.
→ Not a system on thin-name news spikes. The idea needs a base with an edge to pyramid on; here the base move fades.

### §30c … and WITHOUT price stops — still a loss; the losers are no longer small (2026-12-11)

User: "What if we did it without price stops?" `second_wave_pyramid.py --nostop` → `data/news/second_wave/pyramid_nostop.md`:
the same adds, no stop, exit at +30 or +60 min.

| second waves (311) | exit | \$ total | return on cost | PF | PF w/o top 3 | win | avg win / loss | worst | clips |
|---|---|---|---|---|---|---|---|---|---|
| add when above the last buy, 30 s | +30 min | −3,826 | −0.23 % | 0.97 | 0.78 | 29 % | +\$1,389 / −\$592 | −\$3,083 | 5.3 |
| … random adds | +30 min | −53,036 | −1.71 % | 0.80 | 0.68 | 38 % | +\$1,768 / −\$1,372 | −\$4,252 | 10 |
| … one clip | +30 min | −6,755 | −2.17 % | 0.80 | 0.70 | 38 % | +\$228 / −\$173 | −\$561 | 1 |
| add when above the last buy, 30 s | +60 min | −25,844 | −1.43 % | 0.86 | 0.67 | 23 % | +\$2,165 / −\$760 | −\$4,780 | 5.8 |

- Adding on strength does tilt the money toward the names still rising: return on cost −0.23 % vs −2.17 % for one clip and
  −1.71 % for random adds — the add rule carries some information without a stop. But the base move loses, so the book is
  still below break-even, and a name that runs and then collapses now leaves a full 5-10-clip position at the top (worst
  −\$3,083 at 30 min; the average loss 3.4× the one-clip loss). Holding to +60 min is worse (the fade continues).
- All 709 spikes: every variant loses (return on cost −1.2 to −3.8 %).

## §32 GOING DARK (Form 15 deregistration / Form 25 self-delisting) — nothing on the metadata alone (2026-12-11)

`scripts/news/edgar_going_dark.py` → `data/news/edgar_dark/events.md`: the first 15-12G / 15-12B / 15-15D / 25 (issuer-filed)
per listed issuer 2024-01 → 2026-11, kept only if the stock still traded at the 5th close (most of these forms follow a
closed merger): 214 events, SHORT, signal = acceptance + 30 s. Short return median: next open −0.02 %, close 0.0 %
(47 % win), 5-day −0.3 % (47 % win, 47 % beat their no-event cell); only 12 fill in the first minute. Form 25 is mostly a
listing MOVE (NYSE ↔ Nasdaq) or another share class, Form 15 mostly a non-equity class or a post-merger entity — the
metadata cannot tell a real small-cap going dark from these. The \$1-5 band (38 events, ADV median \$0.6M): 5-day short
median +4.6 %, 61 % win — too few and too thin. → Not pursued (an LLM pass could isolate true going-dark notices, but the
names are untradeably thin).

## §31 Take-private proposals the COMPANY reports (8-K / 6-K) — a few big winners, no reliable edge (2026-12-11)

`scripts/news/edgar_proposal_8k.py` (Haiku 5.5, \$0.76: §29d's prompt adapted, on the 3,611 v3 filings labelled
the_company_is_being_acquired: 2,312 signed, 743 none, 221 recounts, 116 generic, 116 new, 58 revised, 45 withdrawn) →
`edgar_proposal_8k_book.py events | report` → `data/news/pr_fill_prop8k/report.md`. Priced new / revised whole-company
offers on the company's own filing, first per issuer within 3 days: 108 events, 101 with a tape (31 also a 13D event within
±3 days). Real fills (take ≤ +5 % / exit step10 fb300, IBKR fees, \$5k, +30 min):

| | fills | \$ (2.87 yr) | mean / fill | PF | PF w/o top 3 | win |
|---|---|---|---|---|---|---|
| premium ≤ 10 % | 34 | −320 | | 0.7-1.0 | | 21-40 % |
| **premium ≥ 10 %** | **21** | **+5,670** | **+5.4 %** | **3.54** | **0.43** | **38 %** |
| … 2024 / 2025 / 2026 | 8 / 4 / 9 | +2,607 / +3,705 / −642 | | 6.4 / 12.2 / 0.55 | 0 / 0 / 0.02 | |
| … premarket / after close | 11 / 8 | +6,510 / −741 | | 7.46 / 0.34 | | |
| … 6-K / 8-K | 6 / 15 | +4,198 / +1,472 | | 16 / 1.75 | | |

The whole result is three or four big offers (all-time PF w/o top 3 0.43, 38 % winners); 2026 loses. Unlike the 13D (the
bidder's own filing, a fresh and committed offer), the company's report often follows the bidder's press release and comes
with a special committee, a rejection or a low-credibility bidder. → Keep the 13D book (§29e) only; the 8-K / 6-K adds
nothing reliable (the 6-K premarket subset, 6 fills, is too few).

## §33 DEATH-SPIRAL CONVERTIBLES — the Hillion-Vermaelen drift is there, and large: floating-price issuers fall −28 % vs matched names in 60 days (2026-12-11)

User: from a video on Hillion & Vermaelen (Death spiral convertibles, JFE 2004; WP 2001): "A company with little cash
left. Sells convertible debt at discount. The stock sells off after the lockup expires and the bond holders start cashing
in." Step 1, the TERMS (`scripts/news/edgar_convertible_llm.py`, Haiku 5.5, \$1.21): every v3 8-K / 6-K / 424B 2024-01 →
2026-11 about debt / convertible financing that mentions conversion, on a listed small cap (prior-20-day ADV < \$20M): 4,766
filings → 2,345 new issuances or tranches; conversion price fixed 723, floating 646 (variable_discount_to_market 277 +
fixed-or-lower-market 369; median discount 12 %, mostly convertible immediately; 286 issuers; holders led by YA II /
Yorkville, Streeterville, J.J. Astor, Mast Hill, White Lion). Step 2, the DRIFT (`scripts/news/edgar_convertible_drift.py` →
`data/news/edgar_llm/convertible_drift.md`, `convertible_events.parquet`): first issuance per issuer and kind per 90 days;
entry = the first close after the filing; split-adjusted closes h trading days on; CONTROL = the median of 30 no-event
names on the entry day in the same price band × prior-ADV band (no convertible of their own within ±85 days).

| median return (excess vs control) | events | +5 d | +20 d | +60 d | +120 d | down at +60 / +120 d |
|---|---|---|---|---|---|---|
| **floating** | **398** | −5.6 % (−3.7) | **−15.9 % (−12.0)** | **−38.7 % (−27.5)** | **−59.5 % (−39.8)** | 80 / 83 % |
| fixed | 514 | −1.6 % (−1.2) | −4.2 % (−2.8) | −14.5 % (−7.0) | −20.2 % (−6.2) | 65 / 65 % |
| floating 2024 / 2025 / 2026 | 126 / 145 / 127 | | −11.5 / −17.3 / −19.3 % | −36.6 / −41.3 / −43.0 % (excess −21 / −35 / −26) | | |
| floating, convertible immediately | 247 | −5.6 % | −18.8 % (−14.7) | −44.3 % (−33.0) | −64.7 % (−44.1) | 83 / 88 % |
| floating, after a period (median 180 d) | 76 | −4.9 % | −8.7 % (−4.9) | −18.2 % (−13.2) | −46.3 % (−20.7) | 68 / 68 % |

- The floating-price issuers fall hard and steadily — every year, every price band (< \$1, \$1-5, ≥ \$5 all −25 to −29 %
  excess at 60 d), every discount band; the fixed-price convertibles barely beat their controls. The immediate-conversion
  notes are the worst (the holders sell from day one); the delayed ones fall later (−46 % by 120 d), consistent with the
  lock-up story.
- ⚠ A SLOW short (weeks): borrow availability and fees decide it (§28h's registered-offering short died on the fee);
  names delisted before the horizon drop out (the measured drift is if anything understated). Next: IBKR borrow for these
  events (IBorrowDesk), the short net of fees; the conversion-start window for the delayed notes.

### §33b The death-spiral SHORT survives IBKR borrow — at fees ≤ 50 % a year: +8 % / 20 days, PF 2.1 (2026-12-11)

User: "Yes, run the borrow check." `borrow_check.py --system file --signals data/news/edgar_llm/convertible_signals.parquet`
(account 2, 186 units → 1,564 left) → `scripts/news/edgar_convertible_borrow.py` → `data/news/edgar_llm/convertible_borrow.md`
(+ `convertible_short.parquet`). Short \$5k at the entry close, cover at the close +20 / +60 trading days (split-adjusted),
borrow = the ENTRY fee × calendar days / 360 (fees usually rise in a spiral — understated), IBKR commissions as taker both
sides; daily closes, no fill model.

- 343 of the 398 floating-price issuers were BORROWABLE at IBKR (≥ \$5k available before the entry) — unlike §28h's
  offerings; median fee 31 %/yr (p75 88 %). Borrow takes about half the gross: 20 days gross +\$208.9k, borrow −\$100.6k.

| short, borrowable | n | net \$ | mean / trade | PF | PF w/o top 3 | win | worst |
|---|---|---|---|---|---|---|---|
| all, +20 d | 323 | +95,289 | +5.9 % | 1.60 | 1.51 | 63 % | −282 % |
| all, +60 d | 291 | +97,036 | +6.7 % | 1.34 | 1.30 | 66 % | −454 % |
| fee > 100 %, +20 / +60 d | 72 / 62 | −7,757 / −76,245 | | 0.87 / 0.30 | | | |
| **fee ≤ 50 %, +20 d** | **204** | **+86,016** | **+8.4 %** | **2.06** | **1.91** | **68 %** | −282 % |
| **fee ≤ 50 %, +60 d** | **185** | **+156,429** | **+16.9 %** | **2.10** | **2.01** | **76 %** | −454 % |
| … and convertible immediately, +60 d | 118 | +139,789 | +23.7 % | 3.05 | 2.86 | 82 % | −318 % |

- By year (fee ≤ 50 %, +20 d): 2024 PF 0.90 (−\$3.9k), 2025 3.18, 2026 3.16; +60 d: 1.16 / 2.80 / 3.91. 2024 is flat.
- Notes convertible only after a period lose at +60 d (PF 0.49) — the drift comes later for them (the lock-up).
- ⚠ The tail is a squeeze: single trades lose 2-4.5× the stake. Sizing must be small and spread; ≈ 1-2 events a week.
- ⚠ IBKR short margin: median price \$1.25 → \$2.50 a share = 2× notional (§28j follow-up 2). The fee ≤ 50 % book is ≈ 71 shorts a year: ≈ 6
  open at once with 20-day holds, ≈ 17 with 60-day holds (≈ \$170k of margin at \$5k each) — the margin budget, not the signal,
  limits it.
- Not yet: the fee PATH (the fee at the cover, not the entry), recall risk, a realistic entry (the next open / VWAP after
  the filing), and the conversion-opening window for the delayed notes.

## §34 WARRANTS as death-spiral paper — offerings with RESET or ZERO-PRICE warrants fall like floating convertibles (2026-12-11)

User: "look more into warrants and whether they have the same effect … issuing a lot of warrants at a deep discount instead
of convertible bonds should have the same effect … revisit it with the longer-term view … on companies that are cash starved."
`scripts/news/drift_lib.py` (§33's drift + matched-control machinery, shared) + `scripts/news/edgar_offering_drift.py` →
`data/news/edgar_llm/offering_drift.md` (+ `offering_drift_events.parquet`): §28g's offering deals 2024-01 → 2026-11, small
caps (prior-20-day ADV < \$20M), one per issuer per 90 days → 2,668 deals. Median return r and excess x vs matched names (%):

| deals | n | x +20 d | r / x +60 d | r / x +120 d | down +60 / +120 d |
|---|---|---|---|---|---|
| all offerings | 2,668 | −3.4 | −14.6 / −9.4 | −23.2 / −14.8 | 65 / 68 % |
| no warrants | 1,727 | −1.5 | −9.8 / −6.0 | −17.4 / −11.4 | 61 / 66 % |
| warrants ≥ 100 % of the shares | 720 | −7.7 | −25.4 / −16.8 | −38.6 / −25.2 | 73 / 75 % |
| **TOXIC warrants (a price reset or a zero-price / alternative cashless exercise)** | **244** | **−14.1** | **−38.9 / −32.0** | **−62.6 / −41.9** | **81 / 86 %** |
| … toxic, first deal in a year | 127 | −14.0 | −47.3 / −34.6 | −69.2 / −44.8 | 86 / 90 % |
| dilution ≥ 100 % of shares outstanding | 242 | −10.3 | −31.7 / −27.4 | −55.3 / −42.0 | 74 / 82 % |
| all-in discount ≤ −30 % | 393 | −5.4 | −25.2 / −19.0 | −45.5 / −37.4 | 72 / 78 % |
| repeat issuer (a deal in the prior year) | 876 | −4.5 | −16.8 / −10.5 | −30.2 / −18.5 | 68 / 72 % |
| (§33 floating convertibles) | 398 | −12.0 | −38.7 / −27.5 | −59.5 / −39.8 | 80 / 83 % |

- Yes — the warrants that let holders get shares cheaper as the price falls (a reset / ratchet) or for nothing (zero-price,
  JEM's 12-03 kind) carry the same drift as the floating convertibles: −32 % vs matched names in 60 days, 81 % down. Plain
  warrants matter in proportion to their size (≥ 100 % coverage −17 %); no-warrant offerings drift only −6 %.
- "Cash-starved" proxies: dilution ≥ 100 % of the shares outstanding (−27 %) and a deep discount (−19 %) are strong; being a
  repeat issuer adds little on its own.
- The toxic deals and the floating convertibles are one family ("death-spiral financing") — ≈ 640 events in 2.9 years.
  Next: IBKR borrow + fees for the toxic-warrant deals (as §33b), then one combined short book.

### §34b ONE death-spiral short book — the convertibles carry it; toxic warrants help only on the 60-day hold (2026-12-11)

User: "Yes" (borrow for the toxic warrants, one combined book). `borrow_check.py --system file --signals
data/news/edgar_llm/toxicwarrant_signals.parquet` (account 2, 31 units → 1,533 left; 229 of 244 resolved) →
`scripts/news/edgar_deathspiral_book.py` → `data/news/edgar_llm/deathspiral_book.md` (+ `.parquet`): 642 events (398 floating
convertibles + 244 toxic-warrant offerings), 508 borrowable; short \$5k at the entry close, cover +20 / +60 trading days,
entry-fee borrow + IBKR commissions; one short per name at a time.

| borrowable, one per name | hold | trades / yr | open at once | \$ / yr | mean | PF | PF w/o top 3 | win | worst |
|---|---|---|---|---|---|---|---|---|---|
| all fees | 20 d | 168 | 13 | +5,857 | +0.7 % | 1.05 | 1.01 | 62 % | −866 % |
| **fee ≤ 50 %** | **20 d** | **100** | **8** | **+28,642** | **+5.7 %** | **1.57** | **1.48** | **68 %** | −297 % |
| fee > 100 % | 20 d | 42 | 3 | −11,146 | −5.3 % | 0.70 | | | |
| all fees | 60 d | 152 | 36 | +12,556 | +1.7 % | 1.07 | 1.05 | 64 % | −558 % |
| **fee ≤ 50 %** | **60 d** | **93** | **22** | **+65,324** | **+14.1 %** | **1.89** | **1.83** | **73 %** | −454 % |
| fee ≤ 20 % | 60 d | 63 | 15 | +34,103 | +10.8 % | 1.61 | 1.53 | 70 % | |
| fee > 100 % | 60 d | 36 | 8 | −57,061 | −32.1 % | 0.24 | | | |

- Fee ≤ 50 %, by family: floating convertibles 20 d PF 2.04 / 60 d 2.09; toxic warrants 20 d 0.96 / 60 d 1.47 — the warrant
  deals' drift is real (§34) but slower and thinner after the fee. By year, fee ≤ 50 %: 20 d 0.86 / 1.60 / 3.19, 60 d 1.12 /
  2.61 / 3.03 (2024 / 2025 / 2026) — 2024 flat, the edge growing.
- The fee band is the whole filter: > 100 % loses everything, and 20-50 % beats ≤ 20 % (scarce stock = the stronger spiral,
  while the fee is still payable).
- Capacity: the 60-day book holds ≈ 22 shorts at once = \$110k notional ≈ \$220k of IBKR margin at \$2.50 a share (median
  price ≈ \$1.25) — beyond a \$70-80k account at \$5k a short; the 20-day book (8 open, ≈ \$80k margin) fits. Squeezes: single
  shorts lose up to 3-4.5× the stake → small, many positions.
- Still optimistic: the ENTRY fee (fees rise in a spiral), no recall risk, daily closes (no fill model).

### §34c The fee PATH, FEE STOPS and the NEXT-OPEN entry — the floating convertibles hold up; toxic warrants drop out (2026-12-11)

User: "test … with the fee tracked over the whole hold. We might also want to close out the trade if it rises above a certain
threshold" (+ "a realistic entry (the next open after the filing)"). `scripts/news/edgar_deathspiral_path.py` →
`data/news/edgar_llm/deathspiral_path.md` (+ `.parquet`): the 301 borrowable §34b events with the entry fee ≤ 50 %; the daily
IBKR fee from the cached IBorrowDesk windows (92-97 % of the hold days covered, the last fee carried forward otherwise),
borrow charged daily on the short's market value; stops = cover at the close the fee first exceeds 100 / 150 / 200 %, or the
available shares hit 0 (a recall proxy — it never fired); entry 'open' = the next regular open after the acceptance.

| fee ≤ 50 % at entry, one per name | 20 d: \$/yr · PF (w/o 3) | 60 d: \$/yr · PF (w/o 3) |
|---|---|---|
| close entry, ENTRY fee (§34b) | 28,414 · 1.56 (1.47) | 65,324 · 1.89 (1.83) |
| close entry, fee PATH | 26,131 · 1.50 (1.41) | 51,069 · 1.61 (1.55) |
| open entry, fee path | 33,769 · 1.66 (1.57) | 54,917 · 1.65 (1.59) |
| open entry, fee path, stop at fee > 150 % | 27,545 · 1.52 (1.44) — 6 % stopped | 50,703 · 1.63 (1.57) — 17 % stopped |
| **floating convertibles only, open entry, fee path** | **33,802 · 2.25 (2.09)**, +9.6 %/trade, 66 % win, n 203 | **50,284 · 1.90 (1.82)**, +15.7 %, 76 % win, n 184 |
| … by year 2024 / 2025 / 2026 | PF 1.09 / 3.50 / 3.01 | PF 1.00 / 2.88 / 3.37 |
| toxic warrants only, open, fee path, stop 150 % | −4,770 · 0.81 | +5,886 · 1.24 |

- The fee path costs ≈ 8 % of the 20-day dollars and ≈ 22 % of the 60-day dollars (fees rise as the spiral runs).
- The FEE STOP does not help (−\$0.5-6k a year): a fee spike marks the squeeze AND the strongest spiral; covering there gives
  back both. No stop.
- The NEXT-OPEN entry is better than the close (+\$7.6k a year at 20 d): most filings land after the close / premarket and
  the first session already trades lower.
- The toxic-warrant deals lose after the path fee at 20 d → the book = FLOATING CONVERTIBLES ONLY: next open, 20-day hold,
  path fee ≈ +\$34k a year at \$5k a short, PF 2.25 (2.09 w/o top 3), ≈ 6 open at once (≈ \$60-70k of IBKR margin). 2024 flat.

### §34d The conversion-opening window of the DELAYED notes — the selloff comes when conversion opens (2026-12-11)

`scripts/news/edgar_convertible_window.py` → `data/news/edgar_llm/convertible_window.md`: the floating notes convertible only
after a period (median 180 days; 35 with the date inside the data); T = the conversion date; drift_lib's matched names.
[T−20, T]: median −6.0 % (matched −2.6 %, excess −2.2 %, 65 % down); **[T, T+20]: −20.5 % (matched −6.3 %, excess −13.1 %,
81 % down)**; [T, T+60]: −31.8 % (excess −28.7 %, 71 % down). The lock-up story holds: the delayed notes' issuers drop when
the holders can first convert — a second, dated entry (n ≈ 28, small; borrow not yet checked).

## §35 TENDER OFFERS / GOING-PRIVATE schedules — nothing new: the agreed ones are priced, the unsolicited ones are the 13D's (2026-12-11)

`scripts/news/edgar_tender.py` (Haiku 5.5, \$0.21, 885 SC TO-T / TO-C / TO-I / 13E-3 / 14D-9 / 14D9-C filings 2024-01 →
2026-11: 537 third-party tenders, 177 self-tenders, 91 going-private; 529 under a signed merger agreement, 210 issuer offers,
57 unsolicited) → `scripts/news/edgar_tender_book.py` → `data/news/edgar_tender/events.md`: the first priced filing per
subject per 60 days, 208 events with a tape, LONG.
- Agreed deals (third-party tender 90, going-private 52): premium left at the filing median 1.0-1.5 %, +30 min PF 0.87,
  close median +0.2 % — the merger was announced (and priced) before; the Schedule TO is paperwork.
- Self-tenders (35): close median +1.0 %, +30 min PF 1.59 on 13 fills, 0.33 w/o top 3 — nothing.
- Unsolicited / hostile (16-18): close median +2.3 %, 5-day +5.2 %, but only 5 fill in the first minute, and the ones with a
  real premium (BOOM, AGRO, DXLG, NYC) are the same offers the 13D book already catches (§29e).
→ The tender-offer forms add no event the 13D take-private book (§29e) does not already have.

### §34e Correction — the toxic-warrant short fails on its SQUEEZE TAIL, not on the borrow fee (2026-12-11)

User: "You're saying the borrow fee takes most of the profit? … the actual % losses seem quite large for the warrants …
Does 1.8 % make that much of a difference here?" The −12.0 % / −14.1 % of §33-34 are MEDIAN excess returns; a short's P&L is
the MEAN, and the toxic-warrant names squeeze more often. 20-day close-to-close return of the stock (a short gains when < 0):

| | n | median | MEAN | down | up > 30 % (their mean) |
|---|---|---|---|---|---|
| floating convertibles, all | 374 | −15.9 % | −13.3 % | 74 % | 7.8 % (+83 %) |
| toxic warrants, all | 240 | −17.7 % | −10.8 % | 77 % | 11.2 % (+105 %) |
| floating, borrowable, fee ≤ 50 % | 204 | −14.4 % | −10.9 % | 70 % | 8.3 % (+63 %) |
| **toxic, borrowable, fee ≤ 50 %** | **86** | **−10.3 %** | **−1.8 %** | 71 % | **14.0 % (+88 %)** |

- The typical toxic-warrant short wins (median net +\$491 on \$5k), but one in seven squeezes +30 % or more, and the 5 worst
  of 85 lose \$35.4k — the whole book's gains. The borrow fee is a minor part (≈ 1-2 % over 20 days at ≤ 50 %/yr); §34b-c's
  "the fee takes most of it" was wrong.
- The borrowable, cheap-fee subset is also the weaker one (median −10.3 % vs −17.7 % for all toxic deals): the names that fall
  hardest are the ones IBKR cannot lend cheaply.
→ The toxic-warrant drift is real; what kills the short is the squeeze tail. A squeeze guard (a VOLATILITY stop, as the
  GapFader HV variants use against blow-ups) is the test that could rescue it.

### §34f STOPS do not fix the squeeze tail; SHORTING THE SQUEEZE works for the convertibles only (small n) (2026-12-11)

User: "Let's try stops. But … we might be better off waiting for them to happen and then short into the squeeze itself."
`scripts/news/edgar_deathspiral_squeeze.py` → `data/news/edgar_llm/deathspiral_squeeze.md` (+ `.parquet`): next-open entry,
20-day hold, the daily fee path, IBKR commissions, \$5k; daily closes (a stop fills at the close, gaps included).
A = §34c with a close-stop at +30 / +50 / +100 % or 3σ / 5σ above the entry (σ = the prior 20 days' daily vol);
B = wait for the first close ≥ +30 / +50 / +100 % over the post-filing open within 20 days, short at the next open if
borrowable that day (≥ \$5k, fee ≤ 50 %), hold 20 days.

| floating convertibles | n | \$/yr | mean | PF | PF w/o 3 | win | 5 worst \$ |
|---|---|---|---|---|---|---|---|
| A no stop | 205 | 30,190 | +8.5 % | 2.03 | 1.88 | 66 % | −38,163 |
| A stop +100 % | 205 | 32,086 | +9.0 % | 2.16 | 2.01 | 66 % | −32,722 |
| A stop +50 % / +30 % | 205 | 22,856 / 13,985 | | 1.64 / 1.34 | | | −30.6k / −30.4k |
| A stop 5σ / 3σ | 205 | 18,258 / 17,034 | | 1.46 / 1.45 | | | |
| **B short the squeeze +30 %** | **29** | **11,548** | **+22.9 %** | **10.4** | **7.7** | **90 %** | −3,186 |
| B squeeze +50 % | 13 | 6,216 | +27.5 % | 11.5 | 6.2 | 85 % | |
| toxic warrants: A no stop / A stop 3σ | 88 | 378 / −649 | | 1.02 / 0.97 | | | −35.4k / −27.6k |
| toxic warrants: B squeeze +30 % / +50 % | 22 / 14 | −3,088 / −2,640 | −8 / −11 % | 0.69 / 0.64 | | | −26.9k |

- Every stop but the loosest (+100 %) costs money, for both families: the squeezes mostly come back, and a close-stop gaps
  past its level anyway (worst trade still −224 %). +100 % helps the convertibles slightly (PF 2.03 → 2.16).
- SHORTING THE SQUEEZE: the convertibles' squeezes fade (29 trades, 90 % winners, +23 % a trade) — but 37 of the 66 +30 %
  squeezes were NOT borrowable (≥ \$5k, fee ≤ 50 %) that day; the toxic-warrant squeezes keep going (PF 0.69).
  By year (both families, +50 %): 2024 PF 11.4 (15), 2025 0.33 (9), 2026 7.8 (3) — too few to rely on.
- A guess at the difference (untested): a floating-note holder converts and sells INTO strength (a fixed discount to the
  market, more profit the higher it goes), supplying the squeeze; a zero-price warrant holder has already exercised and
  sold, so once that supply is gone a squeeze meets none.

### §34g Short CROWDING does not explain the squeezes — scarce IBKR borrow marks the STRONGER fall (2026-12-11)

User: "test the short interest idea" + "I thought you'd use IBKR borrow data as a negative. Maybe add that as a separate
feature?" `scripts/news/short_interest_pull.py` (Massive FINRA short interest, all tickers, 72 settlement dates 2023-12 →
2026-11 → `data/short_interest/si_2023-11-01_2026-11-30.parquet`) + `scripts/news/edgar_deathspiral_crowding.py` →
`data/news/edgar_llm/deathspiral_crowding.md` (+ `.parquet`): all 605 §34c events with a next-open entry (borrowable or not);
SQUEEZE = a close ≥ +30 % over the entry open within 20 trading days; r20 = the stock's 20-day return. Features at the entry:
FINRA days to cover, SI / ADV, the SI change (the snapshot published ≥ 10 days before); IBKR fee, shares available / ADV,
the 10-day availability change.

- The squeeze rate is ≈ 18 % (floating) / 22 % (toxic) and FLAT across every crowding tercile: days to cover 21 / 17 / 14 %
  (floating), 20 / 26 % (toxic); SI / ADV 20 / 20 / 14 % and 24 / 16 / 26 %; IBKR fee 16 / 18 / 21 % and 25 / 29 / 25 %. The
  only tilt: availability FALLING over the prior 10 days → 24 % / 28 % squeezes (vs 14-16 % / 24 % when it rose). Short
  crowding does not explain the squeezes; float or promotion news (untested) would have to.
- Scarce IBKR borrow marks the STRONGER drift: available / ADV in the low third → floating 20-day median −22.9 % (mean −19.1 %,
  83 % fall), toxic −30.2 % (mean −25.5 %, 84 %); the plentiful third → −12.2 % / −9.4 % (toxic MEAN +13.2 %: the squeezes win).
  The holders and the informed shorts are already in — the limits-to-arbitrage pattern of §28h again.
- Inside the tradeable book (borrowable ≥ \$5k, fee ≤ 50 %, §34f 'A no stop'), by available / ADV: floating PF 1.64 / 2.05 / 2.61
  (no help); toxic 1.95 (22 trades) / 0.73 / 0.69 — the toxic-warrant short works only where borrow is scarce (small n).

### §34h Shorting the squeeze at +60-150 % — +80 % looks best, on 18 trades; most such squeezes cannot be borrowed (2026-12-11)

User: "What if we shorted these squeezes at 80% or higher instead of 30%?" `edgar_deathspiral_squeeze.py --q 0.6,0.8,1.0,1.5
--window 40 --tag _q` → `data/news/edgar_llm/deathspiral_squeeze_q.md` (+ `.parquet`): the first close ≥ +q over the
post-filing open within 40 trading days; short at the next open if borrowable (≥ \$5k, fee ≤ 50 %); hold 20 days, path fee.

| squeeze ≥ | floating convertibles: n · mean · PF (w/o 3) · win | toxic warrants: n · mean · PF (w/o 3) · win | not borrowable (floating / toxic) |
|---|---|---|---|
| +60 % | 16 · +22.7 % · 5.52 (3.03) · 75 % | 18 · +3.1 % · 1.14 (0.61) · 83 % | 26 / 23 |
| **+80 %** | **9 · +30.1 % · 10.9 (4.10) · 89 %** | **9 · +14.0 % · 2.46 (1.20) · 78 %** | **20 / 22** |
| +100 % | 6 · +12.3 % · 2.13 (0.23) | 4 · −2.1 % · 0.90 | 17 / 15 |
| +150 % | 4 · −3.9 % · 0.62 | 1 · −80 % | 13 / 11 |

- +80 % is the sweet spot on these numbers (18 trades, +22 % a trade, both families positive, every year 2024-26 present for
  the convertibles); beyond +100 % the squeeze is a true runner and keeps going. ⚠ 18 trades over 2.9 years, and the
  threshold picked after looking — a hypothesis, not a result.
- 42 of the 60 +80 % squeezes were NOT borrowable at ≥ \$5k / fee ≤ 50 % on the entry day — the binding constraint again.

### §34i Relaxing the fee limit for the squeeze short — the expensive squeezes keep running (2026-12-11)

User: "try relaxing the fee limit." `edgar_deathspiral_squeeze.py --q 0.3,0.6,0.8 --window 40 --feemax 100000 --tag _fee` →
`data/news/edgar_llm/deathspiral_squeeze_fee.parquet` (the entry-day fee and the reason a squeeze was not borrowable kept).

| short the squeeze, mean / trade (n) by the fee that day | ≤ 50 % | 50-100 % | 100-200 % | 200-500 % |
|---|---|---|---|---|
| floating, +80 % | +30.1 % (9) | −24.9 % (2) | −97.2 % (2) | −86.6 % (2) |
| floating, +60 % | +22.7 % (16) | −38.0 % (2) | −27.5 % (5) | −32.8 % (2) |
| toxic, +80 % | +14.0 % (9) | −17.4 % (7) | +30.2 % (2) | −33.7 % (2) |

- Every relaxation lowers the book: floating +80 % goes PF 10.9 → 3.85 (≤ 100 %) → 1.10 (≤ 200 %) → 0.67 (any fee); +60 % 5.52 →
  1.18. A HIGH fee at the squeeze marks the crowded, still-running squeeze — the one not to short (consistent with §34g's
  falling-availability tilt). Keep fee ≤ 50 %.
- Most of the "not borrowable" squeezes are not a fee problem: at +80 %, 17 of 24 have NO IBKR series that day (not lendable
  at IBKR / no data) and 7 had under \$5k available.

### §30d-e FADING thin-name news spikes with MAKER RATCHETS — the second wave is not the fade; minute 8 without a wave is (≥ \$1) (2026-12-12)

User: "while the second wave was a disappointment from a momentum perspective, it never occurred to me that the increased
liquidity and narrower spreads might make the fade trades that we originally discounted profitable. We should test that." +
"we want to use ratchet [maker] orders for entries and exits. Market order would make anything unprofitable."
`pr_fill_sim.py --side short --delays 3` on §30's 709 spikes (data/news/second_wave/fade_events.parquet: the 311 second waves
shorted at the end of the wave minute, the 398 without a wave at minute 8) → `data/news/pr_fill_wavefade/sim.parquet`;
`scripts/news/second_wave_fade_report.py` → `report.md`. MAKER entries only (step ratchet ≤ s − 5 %, peg inside, join touch),
MAKER covers stepping with the 300 s fallback, +30 min, IBKR fees, \$5k; borrow IBorrowDesk acct 2 (107 + 12 units → 1,384 left).
- FADING THE SECOND WAVE: PF 1.07-1.11 (w/o top 3 ≈ 1.0) on 273-311 fills under every maker rule; worst −\$9.7k. The better
  liquidity does not make it a trade — the second waves that keep running pay for the rest. Not a system.
- ⚠ The first cut showed the spikes WITHOUT a second wave fading at PF 1.7-2.5 — a LOOKAHEAD (the group was defined by no wave
  in minutes 4-20 while shorting at minute 8). §30e (`second_wave_fade_causal.py` → `causal.md`): the causal group = no wave BY
  minute 8, i.e. + the 61 spikes whose wave came later, shorted at minute 8 too (their own sim → `sim_latewave.parquet`;
  ⚠ a first run shared the prints cache with the main run — pr_fill_sim's per-day prints file is keyed to the events of the
  run that made it, so new events found no prints: ALWAYS a fresh --cache for a new event set).

| causal: no wave by minute 8, short at minute 8 | fills | \$ (≈ 1 yr) | mean | PF | PF w/o 3 | win | worst | PF H1 / H2 |
|---|---|---|---|---|---|---|---|---|
| step 5 s ratchet, all | 435 | −20,750 | −0.95 % | 0.82 | 0.77 | 55 % | −13,562 | 0.89 / 0.79 |
| … price ≥ \$1 | 304 | +24,845 | +1.63 % | 1.51 | 1.39 | 59 % | −4,021 | 1.36 / 1.62 |
| **… ≥ \$1, borrowable** | **219** | **+21,380** | **+1.95 %** | **1.91** | **1.68** | 58 % | −3,972 | **1.46 / 2.31** |
| … < \$1 | 131 | −45,595 | −6.96 % | 0.34 | | 47 % | | |
| … the late waves alone (wave after minute 8) | 60 | −60,571 | −20.2 % | 0.14 | | 33 % | | |
| join touch 60 s, ≥ \$1, borrowable | 114 | +15,989 | +2.81 % | 2.16 | 1.78 | 63 % | −3,956 | 1.35 / 3.27 |

- The fade that works is the spike that has NOT re-ignited by minute 8, on names ≥ \$1, borrowable (73 % are): ≈ 220 shorts a
  year, PF 1.9, +\$21k at \$5k (an intraday short pays no borrow fee). Sub-dollar names lose (the squeezes and the 1 %-of-value
  fees); a late second wave is the risk (−20 % a trade on 60).
- ⚠ One year of labelled wire (2025-11 → 2026-11); the ≥ \$1 line was set after a look (consistent with the §28j fee work).

### §30f The second wave as a LONG (no) and as the STOP of the minute-8 fade (yes: it cuts the tail) (2026-12-12)

User: "[the late waves' PF] seems quite extreme. Could we take advantage of this on the long side?" + "We could also consider
using the start of the second wave as a stop for the short trade." `pr_fill_sim.py --side long --delays 3` on the 311 second
waves at their signal (`data/news/second_wave/long_events.parquet` → `data/news/pr_fill_wavelong/sim.parquet`, a fresh cache) →
`scripts/news/second_wave_long_stop.py` → `data/news/pr_fill_wavefade/long_stop.md`. IBKR fees, \$5k.
- The −20 % of the late waves under the minute-8 short is knowledge of the FUTURE wave; once the wave is visible the move is
  mostly done. LONG at the wave signal (exit maker step30 fb300 at +30 min): early waves (minutes 4-8) PF 0.61-0.65 on 234-250
  fills; late waves (9-20) PF 1.08-1.23 on 52-61, w/o top 3 0.57-0.63. Not a long.
- STOP: cover the minute-8 short at the wave signal (marketable, take ≤ +5 % — a stop is a taker) when a wave starts after the
  entry; the rest exit at +30 min. On the late waves the loss is mostly in already (all stopped trades lose, mean −16.5 % vs
  −20.2 %), but the worst trade falls from −\$13.6k to −\$4.0k.

| the fade book, ≥ \$1, borrowable | fills | \$ (≈ 1 yr) | PF | PF w/o 3 | worst | PF H1 / H2 |
|---|---|---|---|---|---|---|
| step 5 s ratchet, no stop (§30e) | 219 | +21,380 | 1.91 | 1.68 | −3,972 | 1.46 / 2.31 |
| **step 5 s ratchet, WAVE STOP** | 219 | +21,007 | **1.98** | 1.74 | **−1,388** | 1.82 / 2.10 |
| join touch 60 s, no stop | 114 | +15,989 | 2.16 | 1.78 | −3,956 | 1.35 / 3.27 |
| **join touch 60 s, WAVE STOP** | 114 | +17,825 | **2.52** | 2.08 | **−1,371** | 2.12 / 2.84 |

→ An EVENT stop (re-ignition: a minute out-trading the spike's first two minutes and closing up), not a price stop: same or
better P&L with the worst trade cut by ≈ 2/3 and both halves steadier. Keep it in the fade spec.

### §30g The wave stop over the WHOLE hold, and a +5 % close condition — keep the plain "close up"; the longer watch is neutral (2026-12-12)

User: "let's extend this to the entire time the trade is in force" + "rather [than] just closing above the previous minute's
close, maybe we could make it 5%. High volume just by itself isn't dangerous." `scripts/news/second_wave_stop_full.py` →
`data/news/pr_fill_wavefade/stop_full.md` (stop minutes → `data/news/second_wave/wave_stops.parquet`; covers = a marketable
buy at each stop signal, `pr_fill_sim.py --side long` → `data/news/pr_fill_wavestop/sim.parquet`, a fresh cache). Stops among
the 459 causal events: 'up' 79 (61 in minutes 9-20, 18 in 21-38), 'up5' 55 (40 / 15).

| ≥ \$1, borrowable | rule | stopped | \$ (≈ 1 yr) | PF | PF w/o 3 | worst | stopped trades' mean | PF H1 / H2 |
|---|---|---|---|---|---|---|---|---|
| step 5 s | no stop | 0 | 21,380 | 1.91 | 1.68 | −3,972 | | 1.46 / 2.31 |
| step 5 s | up, minutes 9-20 (§30f) | 16 | 21,007 | 1.98 | 1.74 | −1,388 | −9.6 % | 1.82 / 2.10 |
| step 5 s | up, minutes 9-38 | 26 | 19,901 | 1.90 | 1.66 | −1,388 | −9.0 % | 1.95 / 1.87 |
| step 5 s | up5, minutes 9-38 | 19 | 19,287 | 1.84 | 1.61 | −1,666 | −12.2 % | 1.96 / 1.77 |
| join touch 60 s | no stop | 0 | 15,989 | 2.16 | 1.78 | −3,956 | | 1.35 / 3.27 |
| join touch 60 s | up, minutes 9-20 (§30f) | 11 | 17,825 | 2.52 | 2.08 | −1,371 | −10.0 % | 2.12 / 2.84 |
| join touch 60 s | up, minutes 9-38 | 21 | 17,599 | 2.52 | 2.07 | −1,371 | −7.5 % | 2.73 / 2.42 |
| join touch 60 s | up5, minutes 9-38 | 15 | 16,243 | 2.26 | 1.86 | −1,371 | −12.2 % | 2.10 / 2.36 |

- The +5 % condition is WORSE: it stops later or not at all, so the stopped trades lose more (−12 % vs −8-9 %). The volume
  condition already says "the crowd is back"; waiting for +5 % on top lets the move run first. Keep "closes up".
- Watching the whole hold costs ≈ \$0.2-1.1k a year (some late stops cover what would have come back) and keeps the worst trade
  at −\$1.4k; it evens the two halves. Neutral — keep it for the protection (a late re-ignition is otherwise unbounded).
- SPEC (the fade): no wave by minute 8 → maker short at minute 8 (≥ \$1, borrowable); STOP = the first minute 9-38 with more
  shares than max(minute 0, minute 1) closing above the previous minute's close → marketable cover 3 s after it; else the
  maker cover at +30 min.

### §30h The stop on "above our ENTRY" — no better than "closes up"; without the volume condition it destroys the book (2026-12-12)

User: "What if we instead closed out the trade if it's above our entry price instead of requiring it to be up 5% from the last
minute?" `scripts/news/second_wave_stop_entry.py events | report` → `data/news/pr_fill_wavefade/stop_entry.md` (the stop minute
from each trade's own fill price; covers: `pr_fill_sim.py --side long` at all 483 needed stop signals → `data/news/pr_fill_wavestop2/`).

| ≥ \$1, borrowable, minutes 9-38 | step 5 s: stopped · \$ · PF (w/o 3) · worst | join touch 60 s: stopped · \$ · PF (w/o 3) · worst |
|---|---|---|
| no stop | 0 · 21,380 · 1.91 (1.68) · −3,972 | 0 · 15,989 · 2.16 (1.78) · −3,956 |
| **volume + closes up (§30g)** | 26 · 19,901 · **1.90** (1.66) · −1,388 | 21 · 17,599 · **2.52** (2.07) · −1,371 |
| volume + close above the entry | 27 · 18,725 · 1.81 (1.58) · −1,388 | 22 · 16,894 · 2.39 (1.96) · −1,371 |
| close above the entry, any volume (breakeven) | 172 · −315 · 0.98 (0.75) · −559 | 89 · 1,842 · 1.18 (0.76) · −555 |

- The VOLUME condition is the stop; which price test rides along hardly matters ("closes up" a little better). A plain breakeven
  price stop fires on 80 % of the trades and takes the whole edge — the price-stop result of every system so far.

### §30i The wave stop on 2-MINUTE windows — worse than 1 minute: it fires later and the stopped trades lose more (2026-12-12)

User: "keep the initial spike detector the same, but … use 2m windows to find the max volume inside the initial 4m window.
Then … test the stops using the same rule, but 2m windows instead of the 1m" (toward GapFader HV). `scripts/news/second_wave_stop_2m.py`
→ `data/news/pr_fill_wavefade/stop_2m.md` (covers: 148 stop signals → `data/news/pr_fill_wavestop3/`). REF2 = the most shares
in any 2-minute window inside minutes 0-3; the stop = a 2-minute window after the entry with more shares than REF2 closing above
the previous window's close — checked every minute (rolling) or on non-overlapping blocks; all watched to minute 38.

| ≥ \$1, borrowable | step 5 s: stopped · \$ · PF (w/o 3) · worst · stopped mean | join touch 60 s: stopped · \$ · PF (w/o 3) · worst · stopped mean |
|---|---|---|
| no stop | 0 · 21,380 · 1.91 (1.68) · −3,972 | 0 · 15,989 · 2.16 (1.78) · −3,956 |
| **1-minute (§30g)** | 26 · 19,901 · **1.90** (1.66) · −1,388 · −9.0 % | 21 · 17,599 · **2.52** (2.07) · −1,371 · −7.5 % |
| 2-minute rolling | 25 · 15,871 · 1.60 (1.40) · −1,826 · −12.5 % | 20 · 14,367 · 1.95 (1.61) · −1,810 · −11.3 % |
| 2-minute blocks | 20 · 16,345 · 1.61 (1.41) · −2,365 · −15.3 % | 16 · 12,568 · 1.74 (1.43) · −2,349 · −16.4 % |

- The 2-minute windows react a minute later and the re-ignition has run further by then (the stopped trades −11 to −16 % vs
  −8 to −9 %); both are WORSE than no stop. The 1-minute window is the one — speed is the stop's value. For GapFader HV: port
  the 1-minute rule.

### §30j The wave stop on 30 / 40 / 50-second windows — none beats 60 s (2026-12-12)

User: "Since 2m windows are so much worse, maybe 30,40,50s windows could do even better than 1m windows?" (and: the 1-minute rule
is the BLOCK version — fixed minutes aligned to the release). `scripts/news/second_wave_stop_sec.py events | report` →
`data/news/pr_fill_wavefade/stop_sec.md` (stop times → `data/news/second_wave/wave_stops_sec.parquet`; 263 covers →
`data/news/pr_fill_wavestop4/`). Windows of W s on a block grid from the release; REF_W = the largest window inside the first
120 s; the stop = the first window from the minute-8 signal to the exit with more shares than REF_W closing above the previous
window's close. Stops: 30 s 86, 40 s 84, 50 s 88, 60 s 79.

| ≥ \$1, borrowable | step 5 s: stopped · \$ · PF (w/o 3) · worst | join touch 60 s: stopped · \$ · PF (w/o 3) · worst |
|---|---|---|
| no stop | 0 · 21,380 · 1.91 (1.68) · −3,972 | 0 · 15,989 · 2.16 (1.78) · −3,956 |
| 30 s | 29 · 16,936 · 1.72 (1.50) · −1,388 | 23 · 15,778 · 2.32 (1.88) · −1,371 |
| 40 s | 27 · 18,782 · 1.80 (1.58) · −1,229 | 22 · 16,986 · 2.36 (1.94) · −1,212 |
| 50 s | 35 · 14,885 · 1.59 (1.38) · −1,901 | 27 · 14,501 · 2.07 (1.68) · −1,884 |
| **60 s** | 26 · 19,901 · **1.90** (1.66) · −1,388 | 21 · 17,599 · **2.52** (2.07) · −1,371 |

- Shorter windows stop more often on bursts that come back; the stopped trades lose about the same (−7.5 to −9.5 %), so the extra
  stops are pure cost. No trend across 30-50 s (50 s the worst) — noise around a 60 s optimum. Keep the 1-minute block rule.

### §30k ROLLING 60 s is worse than the block minute; a RATCHET MAKER cover is a little better than taking (2026-12-12)

User: "What about a rolling version of the 60s stop? Would covering using ratchet maker orders be better?"
`scripts/news/second_wave_stop_roll.py events | report` → `data/news/pr_fill_wavefade/stop_roll.md` (rolling stops →
`data/news/second_wave/wave_stops_roll.parquet`, 100 stops; covers → `data/news/pr_fill_wavestop5/`; block-minute covers from
`pr_fill_wavestop4/`). Rolling = every second, the trailing 60 s with more shares than max(minute 0, minute 1) and the price
above its level 60 s before. Maker covers at the stop signal + 3 s: step 1 s / 3 s ratchet ≤ +5 %, or join the bid for 60 s;
the part a maker cover leaves unfilled rides to the normal +30 min exit (inside the numbers).

| ≥ \$1, borrowable | step 5 s entry: stopped · \$ · PF (w/o 3) · worst | join touch 60 s entry: stopped · \$ · PF (w/o 3) · worst |
|---|---|---|
| no stop | 0 · 21,380 · 1.91 (1.68) · −3,972 | 0 · 15,989 · 2.16 (1.78) · −3,956 |
| block minute, take ≤ +5 % (§30g) | 26 · 19,901 · 1.90 (1.66) · −1,388 | 21 · 17,599 · 2.52 (2.07) · −1,371 |
| **block minute, ratchet step 1 s** | 26 · 20,406 · **1.94** (1.70) · −1,329 | 21 · 17,801 · **2.57** (2.11) · −1,313 |
| block minute, ratchet step 3 s | 26 · 20,303 · 1.93 (1.69) · −1,329 | 21 · 17,736 · 2.55 (2.10) · −1,313 |
| block minute, join the bid 60 s | 22 · 21,083 · 2.00 (1.75) · −1,308 | 17 · 17,890 · 2.58 (2.12) · −1,292 |
| rolling 60 s, take | 34 · 16,371 · 1.70 (1.48) · −1,475 | 26 · 15,058 · 2.22 (1.80) · −1,459 |
| rolling 60 s, ratchet step 3 s | 34 · 17,132 · 1.76 (1.53) · −1,515 | 26 · 15,595 · 2.32 (1.88) · −1,499 |

- ROLLING fires on more bursts (34 vs 26 stops) — each stop loses less (−6 % vs −8.6 %) but the extra stops cost more than that;
  the minute grid aligned to the release works better (as §30j: 60 s is the optimum, in time AND in alignment).
- MAKER covers beat the marketable one by \$0.2-1.2k a year at the same worst trade: the stop minute's own burst usually gives a
  pullback to buy into. The ratchet (step 1 s, ≤ +5 %) fills the whole position; joining the bid fills only part (17-22 of the
  stops) and leaves the rest to ride — slightly more \$ but an open remainder in a squeeze.
→ SPEC: the block-minute wave stop, covered with the step-1 s RATCHET (≤ +5 % above the signal mid), a take only if it is
  still unfilled at the cap.

### §30l The wave stop's VOLUME BAR — 1.0× is the best; 1.2× / 1.5× lose the protection (and show how few trades carry it) (2026-12-12)

User: "What if we required the volume to be 1.2x or 1.5x the reference volume?" `scripts/news/second_wave_stop_mult.py events |
report` → `data/news/pr_fill_wavefade/stop_mult.md` (42 new cover signals → `data/news/pr_fill_wavestop6/`; the rest from 2/3/4).
Block minutes 9-38, close up, volume > m × max(minute 0, minute 1).

| ≥ \$1, borrowable | step 5 s entry, ratchet cover: stopped · \$ · PF (w/o 3) · worst · stopped mean | join touch 60 s entry, ratchet cover |
|---|---|---|
| no stop | 0 · 21,380 · 1.91 (1.68) · −3,972 | 0 · 15,989 · 2.16 (1.78) · −3,956 |
| 0.8× | 36 · 15,429 · 1.64 (1.42) · −1,522 · −7.2 % | 28 · 15,027 · 2.22 (1.79) · −1,313 · −6.0 % |
| **1.0×** | 26 · 20,406 · **1.94** (1.70) · −1,329 · −8.6 % | 21 · 17,801 · **2.57** (2.11) · −1,313 · −7.4 % |
| 1.2× | 22 · 17,391 · 1.69 (1.48) · −3,972 · −9.3 % | 17 · 15,765 · 2.14 (1.76) · −3,956 · −7.1 % |
| 1.5× | 18 · 16,201 · 1.62 (1.42) · −3,972 · −10.6 % | 14 · 14,410 · 1.95 (1.60) · −3,956 · −11.0 % |

- 0.8× stops on bursts that come back; 1.2× and 1.5× stop later or not at all — the stopped trades lose more and the WORST trade
  (−\$3,972) is back: its re-ignition minute traded between 1.0× and 1.2× the spike's busiest minute. Both are below no stop.
- ⚠ A sharp optimum at exactly 1.0× on ≈ 20-26 stopped trades of one year, and the gain vs no stop rests on a few of them (the
  worst trade alone is \$2.6k of the protection). The stop is a tail-risk guard, not a P&L feature: keep 1.0× (the natural "out-
  trades the spike" definition) and do not tune it further on this sample.

### §30m The second-wave LONG with a 1.5-3× volume bar — every version loses (2026-12-12)

User: "What if for momentum entries on the long side we required the volume to be 1.5x the reference volume?"
`scripts/news/second_wave_long_mult.py events | report` → `data/news/pr_fill_wavefade/long_mult.md` (540 entry signals →
`data/news/pr_fill_wavelong2/`, a fresh cache): the first block minute 4-38 with ≥ m × max(minute 0, minute 1) shares, closing up;
long at its end + 3 s; maker step30 fb300 exit at +30 min; IBKR fees; \$5k.

| marketable entry (take ≤ +5 %) | m = 1.0 | 1.5 | 2 | 3 |
|---|---|---|---|---|
| fills · \$ · PF (w/o 3) | 329 · −60,970 · 0.68 (0.59) | 243 · −36,794 · 0.73 (0.61) | 188 · −18,717 · 0.82 (0.66) | 118 · −18,963 · 0.71 (0.50) |
| ≥ \$1: PF | 0.69 | 0.71 | 0.80 | 0.73 |
| entry minute 9-38: PF | 1.00 (79) | 0.87 (77) | 0.80 (73) | 0.86 (58) |

The ratchet maker entry (step 1 s) is 0.02-0.04 better everywhere and still below 1. A bigger re-ignition does not make it a
long: the strongest bursts still fade within 30 minutes — the volume bar matters for the STOP of the short (§30l: the re-ignition
is a risk to a short) but carries no long momentum. Not a system.

## §36 NewsWare's history labelled — the press-release books out of sample, 2023-09 → 2025-11 (2026-12-13)

User: "we have the data from Newsware so let's take this chance to label it as well. That will give us a more accurate
picture of how much these systems are worth." `scripts/news/newsware_as_benzinga.py`: NewsWare 2023-09-05 → 2025-11-23
(1,322,055 items, the day before the Benzinga archive starts — no overlap) in Benzinga's record shape → data/news/nwbz/pr;
t0 = NewsWare RECEIPT rounded up to the second (no §23 early-stamp lookahead); ids 'nw' + 40 hex (Batch API cap 64; ~1 %
of the older items carry a numeric id saved as '1.2e+06' → sha1 of receipt|headline|source). Then the unchanged pipeline
with new paths: pr_tape_study.py --src data/news/nwbz/pr --out data/news/pr_study_nw (558 days, 6 min) →
pr_llm_sample.py --study/--src (141,946 small names, 115,043 liquid) → Haiku 5.5 batches nw_full_haiku55 (\$24.43) +
nw_full_haiku55_liquid (\$19.80) + pr_llm_earnings_batch.py --nw (14,745) → pr_llm_tape.py --study/--facts (3 tiers).

**Reverse-split and HARD-delisting shorts** (`scripts/news/nw_short_books.py` → `data/news/pr_fill_nw/report.md`; rules as
the Benzinga-year books: SSR off → take ≤ −5 %, on → peg inside 300 s; exit step30 fb1800; IBKR fees; borrowable before
the release from IBorrowDesk daily via borrow_check.py file mode, 202 units; 440 events simulated, 377 filled):

| reverse split | NewsWare 2.2 yr: fills · \$/yr · PF (w/o top 3) | Benzinga year |
|---|---|---|
| borrowable, \$5k | 262 · 15,635 · 2.10 (1.90) | 212 · 27,027 · 2.37 (2.15) |
| borrowable, \$50k margin budget | 262 · 8,100 · 1.67 (1.48) | 13,161 · 1.72 |
| … ≥ 5c | 249 · 7,676 · 1.64 (1.44) | 205 · 12,590 · 1.69 (1.48) |

By year (\$5k): 2023 (Sep-Dec) 0.83 · 2024 1.84 · 2025 3.34 · Benzinga year 2.37. By band: < 5c 30.7, 5-10c 10.1, 10-20c
2.38, **20-50c 1.70** (Benzinga 0.78 — the hole does not repeat), 50c-\$1 1.08 (Benzinga 2.98), ≥ \$1 0.10 (Benzinga 0.15 —
loses in both). → **The wire reverse-split short holds out of sample** (user: "we'll trade reverse splits on the wire").
HARD delisting (§25 title rule, written after reading the Benzinga titles): 41 borrowable fills, PF 1.55, **0.74 w/o top 3**,
2024 PF 0.65 → fails out of sample; with the EDGAR delisting book (§28j, 1.31 w/o top 3) the delisting short is dropped.

### §36b NewsWare's older stamps vs the tape — my rounding was 1 s late; PR Newswire is genuinely late; books rerun (2026-12-13)

User: "We need to make sure that the older Newsware data has accurate timestamps." `scripts/news/newsware_stamp_check.py` →
`data/news/newsware/stamp_check.md`: releases with |ln p_300 / p_m60| ≥ 10 %, single ticker, no law-firm ads; a LATE stamp
shows as a move in the 10 s BEFORE it (reference: the Benzinga year, ≈ 1 %).
- **First pass: 21-32 % of BW / Globe reactions "jumped before the stamp"** — an artifact of §36's conversion: receipt was
  rounded UP to the next second, so the 1 s bar of the receipt second (where the reaction starts: first 3 % move at
  exactly −1 s in 4 of 8 sampled releases) counted as before, and every entry was 1 s late. Fixed: FLOOR to the second
  (Benzinga's convention); the rounded-up outputs are kept as data/news/pr_study_nw_ceil, pr_fill_nw_ceil.
- **After the fix**, jump in the 10 s before the stamp: Business Wire 2 / 1 / 12 % (2023 / 2024 / 2025), GlobeNewswire
  2 / 2 / 8 %, Accesswire 18 % (11) / 12 %, **PR Newswire 39 / 39 / 22 %**, Newsfile (2025) 18 %. NewsWare's archive
  stamps PR Newswire with a whole-minute publicationTime and a receipt 15-80 s later (median 15-20 s 2023-24, 40-80 s
  2025); BW / Globe receipts are 0.1-0.2 s after publication until 2025-H2 (BW p90 4.6 s). → BW / Globe / Accesswire
  2023-24 are as clean as the Benzinga year; 2025 is slightly late everywhere; PR Newswire / Newsfile are LATE
  (entries after the move — they understate).

**The books rerun on the floored stamps** (`nw_short_books.py`, fresh fill cache; borrow 235 → 949 units left), plus the
§17 deep-discount offering short (all tiers, effective discount as pr_dilution.py) and its mild control:

| book (borrowable, \$5k unless noted) | fills (2.2 yr) | PF (w/o top 3) | \$/yr | by year | clean wires 2023-24 / 2025 |
|---|---|---|---|---|---|
| reverse split | 268 | 2.39 (2.16) | 17,286 | 2023 0.76 · 2024 2.21 · 2025 4.22 | 1.46 (1.13) / 5.08 |
| … \$50k margin, ≥ 5c | 255 | 1.92 (1.68) | 9,413 | | |
| hard delisting | 43 | 1.73 (**0.91**) | 3,040 | 2024 0.62 | 1.02 / 2.80 |
| **deep-discount offering, eff ≤ −30 %** | **55** | **2.98 (2.06)** | **9,468** | 2023 inf (5) · 2024 8.64 · 2025 1.75 (0.94 w/o 3) | 10.73 / 1.71 |
| … all filled, ignoring borrow | 124 | 3.05 (2.66) | 22,858 | | |
| CONTROL mild offering, eff > −10 % | 331 | **0.15** | −53,775 | every year ≤ 0.25 | 0.08 / 0.22 |

- Reverse split: the 1 s fix lifts it (PF 2.10 → 2.39; \$50k margin \$7.7k → \$9.4k/yr). It strengthens over time — the
  clean-wire 2023-24 part is only PF 1.46 (1.13 w/o top 3); the recent years carry it.
- Hard delisting: still fails (0.91 w/o top 3, 2024 loses) — stays dropped.
- **Deep-discount offering short holds out of sample** (PF 2.98 on 55 borrowable fills; Benzinga year 4.34 on 38), but
  2025 is weak (1.75, 0.94 w/o top 3); borrow halves the book (124 → 55). Mostly ≥ \$1 names, so margin does not bind.
- The MILD offering is the opposite trade: shorting it loses 7.4 % of value in 30 min on 331 fills (PF 0.15, every year,
  every price band) — the §17 squeeze. ⚠ A short-side fill model says nothing direct about a LONG's fills (the short
  sells into strength); untested as a long.

## §37 The MILD-DISCOUNT OFFERING as a LONG — no: both sides lose to the spread (2026-12-13)

User: "It's very surprising that mild offering longs could have an edge … It could be just the system paying the spread in
thin stocks though." `scripts/news/mild_offering_long.py` → `data/news/pr_fill_mildlong/report.md`: 1,144 mild offerings
(effective discount > −10 %, all tiers; NewsWare 787 floored + Benzinga 357; 83 % premarket), pr_fill_sim.py --side long,
\$5k, exit step30 fb300, IBKR fees.

| entry | fills | gross move | PF (w/o top 3) | win |
|---|---|---|---|---|
| take ≤ +5 % | 772 | −4.2 % | 0.35 (0.29) | 30 % |
| step 3 s ≤ +5 % | 652 | −5.0 % | 0.31 | 38 % |
| join touch 300 s | 480 | −6.3 % | 0.23 | 40 % |
| peg inside 300 s | 953 | −5.5 % | 0.27 | 27 % |

Every year (0.22-0.41), both eras and every clock lose; only the liquid end is flat (> \$100M ADV PF 2.5 on 32 fills;
≥ \$5 near break-even). The stock itself barely moves (last print +5 s → +30 min: median 0.00 %, mean −1.0 %); the median
spread at the signal is **440 bp**. So §36b's "short the mild offering loses 7.4 %" was NOT a squeeze — the short and the
long both pay a ~4-7 % round trip in thin premarket names (spread + adverse selection: a resting order fills when the
price goes against it). The user's hypothesis holds; no system.

### §36c A STOP for the deep-discount offering short — the pre-release high is too tight; a wide +20-30 % stop caps the tail for free (2026-12-13)

User (after the SBET chart): "Maybe we could put in a stop at the other side of the range just so to avoid this happening
again. I want to see the chart of this." `scripts/news/news_trade_chart.py` → `data/news/charts/SBET_2025-05-27.html`:
prev day \$3.63-7.24; the stock had ALREADY run \$6.71 → \$12.34 premarket before the 08:00 release; short at \$11.62
(+3 s); day high \$53.11. `scripts/news/offering_short_stop.py` → `data/news/pr_fill_nw/offering_stop.md`: the 93
borrowable eff ≤ −30 % shorts of both eras (NewsWare 55 + Benzinga 38); a bar's vwap above the stop → cover at the NEXT
bar's vwap × 1.01.

| stop | \$ | PF (w/o top 3) | worst | stopped |
|---|---|---|---|---|
| none | 40,799 | 3.47 (2.88) | −5,084 | 0 |
| above the pre-release high | 36,064 | 3.24 (2.66) | −2,067 | 16 |
| … never closer than +5 % | 37,249 | 3.37 (2.77) | −2,067 | 13 |
| entry +10 % | 33,567 | 3.10 (2.52) | −1,306 | 25 |
| **entry +20 %** | **41,800** | **3.84 (3.18)** | **−1,662** | 10 |
| entry +30 % | 41,467 | 3.68 (3.05) | −2,067 | 5 |

The pre-high stop saves SBET (−5,084 → −555) but stops winners that poke above the premarket high and then fade (BNED
+3,505 → −570, AMBR, MMA, XAIR): −\$4.7k, worse in 2024 / 2026. A wide fixed stop (+20-30 %) caps the squeeze tail at no
cost (+\$1.0k, worst −1,662). ⚠ Chosen from three widths on 93 trades — "a wide ~20-30 % stop", not a tuned number; a
stop cover must TAKE (the agreed stop / halt exception to the no-taker rule).

**§36c follow-up — stops anchored to the MARKET, not to our entry** (user: "the entry +20% price will be different live …
once vendor news lag and LLM service lags start to hit. It'd be better to have a more objective measure … a certain % above
the high, or it closes above the high on record volume, or it spends a certain amount of time above the high"). H = the
day's high before the release; H2 = the high KNOWN at the entry (max of H and the release → fill high; BNED was entered
above H). Record volume = a 1-minute block bar that out-trades every earlier minute since the release (the wave-stop rule).

| stop | \$ | PF (w/o top 3) | worst | stopped |
|---|---|---|---|---|
| none | 40,799 | 3.47 (2.88) | −5,084 | 0 |
| H +5 % / +10 % / +20 % | 38,041 / 38,884 / 38,078 | 3.48 / 3.68 / 3.48 | −2,282 | 9 / 6 / 4 |
| above H for 30 / 60 / 120 s | 39,141 / 36,342 / 39,119 | 3.75 / 3.14 / 3.20 | −2,282 / −2,666 / −6,058 | 9 / 9 / 7 |
| minute closes above H | 38,722 | 3.64 (3.01) | −2,282 | 10 |
| minute closes above H on record volume | 39,615 | 3.87 (3.20) | −2,282 | 6 |
| **H2 +10 %** | **41,998** | **3.82 (3.16)** | −2,282 | 5 |
| H2 +5 % | 36,731 | 3.21 | −2,282 | 8 |
| minute closes above H2 (on record volume) | 37,660 (38,553) | 3.40 (3.60) | −2,282 | 10 (6) |
| (entry +20 %, for reference) | 41,800 | 3.84 (3.18) | −1,662 | 10 |

Every market-anchored stop cuts SBET (−5,084 → −0.8-0.9k); between them the differences are ±\$2-3k = one or two trades
(BNED +3,505 kept only by H2 +10 %; MMA, XAIR, CLDI) — not separable on 93 trades. H2 +10 % (10 % above the high known
when we enter) is the simplest objective rule and the best number; "a minute closes above H on record volume" is the
consistent alternative with the wave stop. Holding above H for 120 s is too slow (worst −6,058).

**§36c follow-up 2 — the worst trade, and a lag-free CAP.** Under H2 +10 % the worst is ELOG 2026-11-19 (−\$2,282; chart
`data/news/charts/ELOG_2026-11-19.html`): offering at \$0.36 vs \$0.99 (−64 %), the stock fell to \$0.67 in 10 s, SSR on →
peg short 7,194 at \$0.671, back to \$0.99 by the 30-min cover (day high \$1.31). H2 was the pre-gap \$0.99, so the stop
sat at \$1.09 = +63 % from the entry and never fired (ADV \$208k, 720 bp spread, one print before the release). User: "Do
we have the wire timestamp … We could try anchoring the stop to that." NewsWare's publicationTime is the wire's stamp but
mostly whole-minute (BW always, PRN in the archive, Globe ~75 %), and BW / Globe receipt is 0.1-0.2 s after it — the
backtest's t0 already is the wire time. What the wire time gives is a LAG-FREE reference price: ref10 = the last print 10 s
after the release (the same live and in the backtest, whatever our feed / LLM lag).

| stop = min(H2 × 1.10, cap) | \$ | PF (w/o top 3) | worst | stopped |
|---|---|---|---|---|
| no cap (H2 +10 %) | 41,998 | 3.82 (3.16) | −2,282 (ELOG) | 5 |
| cap ref10 +20 % | 35,354 | 3.27 (2.67) | −1,682 | 13 |
| **cap ref10 +25 %** | **42,482** | **3.92 (3.24)** | **−1,682** (MMA, MOVE) | 9 |
| cap ref10 +30 % | 42,359 | 3.88 (3.21) | −2,067 | 8 |
| cap entry +25 % (lag-dependent) | 42,414 | 3.93 (3.26) | −1,662 | 8 |

→ The candidate spec: **cover when a print exceeds min(1.10 × the high known at entry, 1.25 × the last print 10 s after the
wire release)**, armed at once, marketable. ELOG −2,282 → −609; SBET −5,084 → −948. ⚠ 93 trades, three cap widths tried.

### §36d The REST of the press-release book on NewsWare 2023-09 → 2025-11 (2026-12-13)

`scripts/news/nw_book_rest.py` → `data/news/pr_fill_nw/book_rest.md`; rules as the Benzinga-year books (pr_book_ibkr_fees.py),
\$5k, signal + 3 s, IBKR fees; events from pr_study_nw (floored stamps) + the NewsWare earnings pass; sales history from
Massive income statements (`pr_sales_breakout.py --nw`, statements filed before the release). Guidance-short borrow NOT
fetched (98-99 % borrowable in the Benzinga year, fee ≈ 0.3 %; saves ~474 IBorrowDesk units).

| book | NewsWare 2.2 yr: fills · \$/yr · PF (w/o top 3) | by year | clean wires | Benzinga year |
|---|---|---|---|---|
| guidance-lowered short (all tiers) | 309 · 10,586 · 1.91 (1.77) | 2023 1.34 · 2024 3.04 · 2025 1.41 | 2.32 (2.11) | 137 · 20,129 · 5.41 (4.53) |
| … \$20-100M tier | 93 · — · 3.46 (2.82) | | | |
| contract long (premarket, \$20-100M) | 171 · 4,831 · 2.78 (2.05) | 2023 0.16 · 2024 1.64 (0.83) · 2025 5.19 | 2.99 (2.10) | 117 · 16,179 · 4.68 (2.83) |
| sales breakout long (≥ 20 %, \$20-100M) | 195 · 1,452 · 1.13 (**0.93**) | 2024 0.98 | 1.08 | 67 · 7,772 · 2.85 (2.10) |

- Guidance-lowered short holds out of sample, at about a third of the Benzinga year's strength; the \$20-100M tier is the
  best (3.46). Contract long holds overall but is a 2025-26 phenomenon (2024 PF 0.83 w/o top 3). Sales breakout fails
  (0.93 w/o top 3; every tier together PF 0.90) → dropped.

**The book after §36 (out of sample 2023-09 → 2025-11, IBKR fees):** reverse-split short (wire) ✅ · deep-discount offering
short ✅ (with the §36c stop) · guidance-lowered short ✅ (weaker) · contract long ✅ (recent years) · 13D take-private
long ✅ (EDGAR, §29) — dropped: hard delisting, sales breakout, mild-offering long, EDGAR reverse split / delisting.

**§36d follow-up — the sales breakout at the USER's original 50 % line survives** (user: "Did you look at the 20-100m volume
ones specifically?"). The 195 fills above were the \$20-100M tier at the ≥ 20 % line the Benzinga-year book used (set after a
first look). Within \$20-100M by breakout: 20-35 % PF 0.76 (91) · 35-50 % 0.68 (41) · **50-100 % 3.96 (31) · ≥ 100 % 2.28
(32)**. The user's PRE-SPECIFIED threshold (2026-11-29: "if sales exceed the last 4 quarters by 50% or more"):

| \$20-100M, breakout ≥ 50 % | fills | \$ | PF (w/o top 3) | win |
|---|---|---|---|---|
| NewsWare 2023-09 → 2025-11 | 63 | 8,423 | 2.97 (1.86) | 59 % |
| Benzinga 2025-11 → 2026-11 | 29 | 3,051 | 2.39 (1.28) | 52 % |

→ Keep the sales breakout at ≥ 50 % (≈ 29 fills / yr, ≈ \$3.7k / yr at \$5k); the ≥ 20 % version is dropped. Small and
thin without its top trades — a satellite. By session the premarket ones are better (1.88 vs post 1.02 on the ≥ 20 % set).

### §36f Do the OTHER books need a stop? Only the reverse split has a tail, and every stop that catches it costs (2026-12-13)

User: "Do any of the other setups require stops besides the deep discount offerings?" `scripts/news/stops_all_books.py` →
`data/news/pr_fill_nw/stops_all_books.md`: each kept book, both eras, its own rules, with §36c's lag-free capped stop
(shorts: above min(1.10 × H2, 1.25 × ref10); longs mirrored: below max(0.90 × L2, 0.75 × ref10)), exit at the next bar ∓ 1 %.

| book (both eras, \$5k) | fills | no stop: \$ · PF (w/o 3) · worst | capped stop: \$ · PF · worst · stopped |
|---|---|---|---|
| reverse-split short | 480 | 65,124 · 2.38 (2.25) · **−6,489** (PIXY 2023-09-26) | 57,202 · 2.08 · −2,460 · 25 |
| guidance-lowered short | 446 | 43,431 · 2.44 (2.30) · −2,136 | 44,196 · 2.51 · −1,864 · 13 |
| contract long | 288 | 26,787 · 3.59 (2.80) · −633 | identical — never fires |
| sales breakout long (≥ 50 %) | 92 | 11,475 · 2.77 (2.04) · −528 | 10,495 · 2.41 · −741 · 5 |
| 13D take-private long | 43 | 10,574 · 4.92 (2.84) · −659 | identical — never fires |

Reverse split, wider stops: ref10 × 1.4 → 62,266 (worst −3,152, 8 stopped); × 1.6 → 63,519 (−4,065); × 2.0 → 66,598 (−5,015, 1
stopped); min(1.25 H2, 1.5 ref10) → 58,124 (−2,967). → The longs have no tail (worst ≈ −\$650 on \$5k) — no stop. Guidance
short: the stop is neutral-positive (+\$0.8k) — optional. Reverse split: a real tail (PIXY −\$6.5k, ISUN −\$3.4k) but its
squeezes come back often enough that every catching stop costs \$1.6-8k (insurance, the user's call); live it is
margin-sized (sub-\$1 names get a fraction of \$5k), which shrinks the dollar tail.

**§36f decision (user 2026-12-13): the reverse-split short gets the +40 % stop.** Live spec for both stops (user: "By 10s
after release, do you mean the wire timestamp (truncated to the minute) + 10 seconds?" — no): release second = the second
our FEED received the release (RTPR / NewsWare receipt, floored; the backtest's NewsWare clock — for Business Wire usually
the wire's minute, for Globe / mid-minute releases the actual second), never the LLM's or our fill's time; ref10 = the last
print before release + 10 s, from the tape. ref10 is unknown until + 10 s, so its part is armed then (re-checked: same
results — every stop fired after + 10 s):
- reverse-split short: cover (marketable) at the first print > 1.40 × ref10, armed at release + 10 s; nothing before.
  65,124 → 62,266 (both eras), worst −6,489 → −3,152, 8 of 480 stopped.
- deep-discount offering short: from the entry, > 1.10 × H2; from release + 10 s, > min(1.10 × H2, 1.25 × ref10).

**§36d follow-up 2 — GUIDANCE RAISED on the NewsWare years** (user: "the sales breakouts >= 20% that worked also had raised
guidance … We need to test this on the Newsware book as well" — §10's "\$20-100M, ≥ 20 % and guidance raised": 22 fills,
\$6,048, PF 16.2, win 86 %). \$20-100M, fills · PF (w/o top 3):

| | NewsWare 2023-09 → 2025-11 | Benzinga year |
|---|---|---|
| ≥ 20 %, any guidance | 195 · 1.13 (0.93) | 67 · 2.85 (2.10) |
| **≥ 20 %, guidance raised** | **72 · 1.57 (1.20)** | 22 · 15.84 (8.42) |
| ≥ 20 %, not raised | 123 · 0.93 (0.65) | 45 · 1.46 (0.88) |
| 20-50 %, raised | 53 · 1.29 (0.86) | 15 · 597 (140) |
| **≥ 50 %, any guidance** | **63 · 2.97 (1.86)** | 29 · 2.39 (1.28) |
| ≥ 50 %, raised | 19 · 2.39 (1.07) | 7 · 8.04 (1.96) |

Raised guidance does separate the ≥ 20 % book in both eras (not-raised ≈ break-even), but out of sample it is PF 1.57, not
16 — the Benzinga year's 22 were an exceptional run, and the 20-50 % raised trades are weak (0.86 w/o top 3). At ≥ 50 %
"raised" adds nothing out of sample (2.39 vs 2.97). → The rule stays breakout ≥ 50 %, any guidance.

## §38 The sales breakout as a SWING long — Bonde's "earnings acceleration" holds when the day-0 reaction confirms it (2026-12-13)

User: "How these trades perform not just 30m after the breakout, but up to several days after … potential swing longs. I
know that Pradeep Bonde teaches that earnings acceleration leads to explosive moves, so we should test that."
`scripts/news/sales_breakout_swing.py` → `data/news/pr_study/sales_breakout_swing.md`: 12,489 quarterly USD earnings releases
with 4 prior filed quarters, both eras (NewsWare 8,674 + Benzinga 3,815, 2023-09 → 2026-10); day 0 = the first regular
close after the release; long from day 0's close to the close of day +h; daily_adjusted (causal) close × n; no costs.
EP = Bonde's episodic pivot: day 0 up ≥ 10 % on ≥ 3× the prior 20-day volume. Cells: mean / median (share up).

| | n | +5 d | +10 d | +20 d |
|---|---|---|---|---|
| every release (the base drift) | 12,489 | +0.6 / +0.2 (52 %) | +1.3 / +0.6 (53 %) | +2.4 / +1.2 (55 %) |
| \$20-100M, breakout ≥ 50 % (any reaction) | 247 | | +2.0 | +3.7 |
| EP, NO breakout (revenue below the 4-quarter max) | 614 | +0.1 / −0.6 (47 %) | +0.4 / −0.7 (48 %) | +3.2 / +0.4 (51 %) |
| EP & breakout 20-50 % | 248 | +1.4 / +1.8 (59 %) | +2.5 / +2.6 (60 %) | +5.4 / +3.8 (61 %) |
| **EP & breakout ≥ 50 %** | **143** | **+2.4 / +2.6 (58 %)** | **+5.2 / +5.0 (62 %)** | **+7.9 / +3.4 (62 %)** |
| breakout ≥ 50 % & guidance raised | 184 | +1.9 / +1.3 (57 %) | +4.3 / +2.6 (59 %) | +7.8 / +4.2 (62 %) |

By year, EP & breakout ≥ 50 % vs the base drift at +20 d (mean): 2023 +23.3 vs +9.5 (9 trades) · 2024 +7.8 vs +2.6 · 2025 +8.1
vs +2.2 · 2026 +1.8 vs +0.1 (median −2.5 %, the Benzinga year). By tier: \$20-100M +3.7 / +4.7 · < \$20M +10.0 / +2.8 · > \$100M
+9.9 / +6.3.
- A strong reaction WITHOUT a sales breakout drifts like any release; a breakout without a reaction drifts a little; both
  together run +5 % in 10 days and ~+8 % in 20 (≈ +3-6 % over the base drift in 2024-25). Bonde's thesis holds in that form.
- ⚠ 2026 is weak (+1.8 % at 20 d, median −2.5 %); means run above medians (a few big runners); no costs, no stops, no sizing
  or overlap model yet — a candidate for the multi-day book (with SpringFlyer / HighFlyer / the death-spiral short), not a
  system yet. The EP thresholds (10 %, 3×) were set once, not tuned.

### §36g SSR fixed to REGULAR-HOURS triggers; the RTH offering short at ≥ 10 % (2026-12-14)

User 2026-12-14: "does the SSR apply outside of RTH?" — per the SEC Rule 201 FAQ the circuit breaker can only be
TRIGGERED by regular-hours prices (10 % under the prior close); once triggered it applies for the rest of the day and the
whole next day, pre-market and after-hours included. `pr_ssr_state.py` counted every print from 04:00 (and the previous
day's after-hours) as a trigger, so premarket shorts down 10 %+ were wrongly marked SSR and forced onto the maker peg.
Fixed (09:30-16:00 prints only, today and the carried day); the old files kept as `*_ssr_v1.parquet`. SSR at the signal:
reverse splits (Benzinga year) 46 % → 29 %, offerings 21.5 %, NewsWare shorts 21.6 %.
`scripts/news/ssr_rth_fix_books.py` → `data/news/pr_fill_nw/ssr_rth_fix.md` (same sims and rules, IBKR fees, \$5k):

| book | old SSR: fills · SSR on · \$ · PF (w/o top 3) | fixed SSR |
|---|---|---|
| reverse split, Benzinga year | 212 · 44 % · 27,027 · 2.37 (2.15) | 207 · 25 % · **30,775 · 3.11 (2.81)** |
| reverse split, NewsWare | 268 · 34 % · 38,097 · 2.39 (2.16) | 265 · 22 % · **41,990 · 2.60 (2.35)** |
| offering ≤ −30 %, Benzinga year | 38 · 61 % · 19,932 · 4.34 (3.00) | 37 · 27 % · 19,662 · 4.93 (3.32) |
| offering ≤ −30 %, NewsWare | 55 · 51 % · 20,867 · 2.98 (2.06) | 52 · 27 % · 20,253 · 3.18 (2.14) |
| offering −10..−30 % RTH, Benzinga year | 8 · 3,365 · 7.80 (1.36) | 8 · 3,349 · 7.77 (1.36) |
| offering −10..−30 % RTH, NewsWare | 15 · 5,009 · 3.59 (1.20) | 15 · 5,243 · 4.08 (1.40) |

- The fix helps the reverse-split short most (+10-14 % \$, PF up in both eras): its premarket signals can hit the bid.
  The offering short barely moves (its gains come from the regular-hours deals, where SSR was right before).
- The guidance-lowered short is unaffected: its rule is a maker ratchet in every state (legal under SSR).
- By session (NewsWare, fixed): the reverse split is a PREMARKET trade — pre \$38.3k (PF 6.86, 141), RTH \$2.2k (1.24, 58),
  post \$1.5k (1.14, 66). The deep-discount offering is the reverse — RTH \$8.0k (PF 61, 11), pre \$3.0k (1.34, 25).

**The middle discount bucket (−10 % … −30 %) by session** (user: "How does this bucket do outside of RTH? Also, should
we trade it during RTH?"): premarket NewsWare 81 fills +\$2.4k (PF 1.16) / Benzinga 64 fills −\$1.3k (0.90); after hours
−\$8.6k / −\$0.4k; **regular hours 15 fills +\$5.2k (PF 4.08) / 8 fills +\$3.3k (7.77)**. Unknown-discount rows are mostly
non-offerings (a strategic investment, a debut) and lost in RTH on NewsWare (−\$2.2k) — excluded.
**Rule: in regular hours short at eff. discount ≤ −10 %; outside regular hours keep ≤ −30 %.** ~7 extra trades a year,
~\$2.6k; the 10 % line was set after looking, but it holds in both eras.

### §36h The stops covered by the 3 s MAKER ratchet (NewsStop) — as good as a taker, often better (2026-12-15)

User (the OMS build, chunk 1): "Not sure whether I want the NewsTake to be the stop cover. I only want the NewsTake for entries in
the fast-breaking news trades, for stop exits we could just use the ratchet maker orders with a 3s step." §36c / §36f modelled every
stop cover as a TAKER (the next 1 s bar × 1.01). `scripts/news/news_stop_maker.py` → `data/news/stop_maker/report.md`: the
reverse-split (472) and deep-discount offering (89) books of both eras, the LIVE stop rule (Engine/NewsSystem.fs: 1.40 × ref10
from release + 10 s / 1.10 × H2 from the entry, min(1.10 × H2, 1.25 × ref10) from release + 10 s), and the cover re-priced by
pr_fill_sim at the stop second (new `--ceils`: no ceiling): the live NBBO step every 3 s from the bid (a tick above max(ours, the
bid), never past the ask − 1 tick), queue model, alive 30 min (the rest then at the 1 s vwap × 1.01).

| book | stopped | no stop | taker (next bar × 1.01) | taker (sim: the ask) | **3 s maker** |
|---|---|---|---|---|---|
| deep-discount offering (89) | 9 | \$39,915 · PF 3.79 · worst −5,084 | \$39,344 · 3.90 · −1,682 | \$38,532 · 3.68 · −1,886 | **\$38,988 · 3.80 · −1,605** |
| reverse split (472) | 8 | \$72,765 · 2.78 · −6,489 | \$71,804 · 2.74 · −3,152 | \$71,836 · 2.74 · −3,125 | **\$72,655 · 2.80 · −3,093** |

- Every maker cover FILLED (17 of 17), median 12 s after the stop; the stopped trades sum to −\$19.6k with the maker vs −\$20.1k
  (taker model) / −\$20.9k (simulated taker): a squeeze that triggers the stop chops, and sellers hit a bid a tick up within seconds.
- The one slow fill: ELOG 2026-11-19 (1,494 s; −\$1,294, the simulated taker the same). ANEB (+\$720 vs the taker sim) and MMA
  (+\$190) gain most from not paying the spread.
- → The OMS covers the news stops with NewsStop (the 3 s maker ratchet, extended hours, no take fallback); NewsTake stays for entries.

### §36i Do the news shorts need a LIQUIDITY filter? The SPREAD at the signal, not the dollar volume (2026-12-15)

User (after ELOG 2026-11-19, the 30 %-wide stop cover): "I am more concerned with whether we should be trading such illiquid stocks.
Should we maybe add minimum dollar volume filter to the deep discount offerings?" `scripts/news/news_offering_liquidity.py`,
`news_rs_liquidity.py`: each book's trades (both eras, \$5k, IBKR fees, 30-min hold, the live stop with the §36h maker cover) by the
20-day mean / 60-day median \$ volume before the release and by the NBBO spread at the signal (release + 3 s: the quote the executor
works the entry against — known then, no lookahead).

**Deep-discount offering (89).** Dollar volume does not separate (60-day median < \$250k: 48 trades, PF 2.30 (1.50); by the 20-day
mean the \$5-20M band is the loser, PF 0.97). The spread does:

| spread at the signal | trades | \$ | PF (w/o 3) | stopped | B / N |
|---|---|---|---|---|---|
| < 0.5 % | 28 | 24,297 | 28.3 (19.3) | 1 | inf / 13.0 |
| 0.5-1 % | 14 | 5,120 | 3.46 (1.02) | 1 | 2.49 / inf |
| 1-2 % | 9 | 2,300 | 2.39 (0.65) | 1 | 4.93 / 2.09 |
| 2-5 % | 19 | 6,759 | 3.00 (0.61) | 2 | 0.83 / 3.83 |
| 5-10 % | 12 | 439 | 1.13 | 3 | 0.40 / 8.4 |
| ≥ 10 % | 7 | 73 | 1.03 | 1 | 1.59 / 0.18 |

≥ 5 % = 19 trades, \$512 in 3.2 years, 4 of the 9 stops (ELOG: 7.2 %, med60 \$23k).

**Reverse split (472).** The edge falls steadily with the spread but stays positive to 10 %; ≥ 10 % LOSES in both eras:

| spread at the signal | trades | \$ | PF (w/o 3) | stopped | B / N |
|---|---|---|---|---|---|
| < 0.5 % | 72 | 18,498 | 4.54 (3.55) | 1 | 7.35 / 3.76 |
| 0.5-1 % | 44 | 13,406 | 5.34 (3.67) | 0 | 8.30 / 3.71 |
| 1-2 % | 87 | 18,638 | 3.89 (3.12) | 1 | 3.60 / 4.11 |
| 2-5 % | 168 | 17,350 | 2.00 (1.71) | 4 | 1.79 / 2.10 |
| 5-10 % | 82 | 6,988 | 2.25 (1.75) | 0 | 2.72 / 1.75 |
| **≥ 10 %** | **19** | **−2,225** | **0.21 (0.00)** | 2 | **0.02 / 0.44** |

A 5 % cap would cost the RS book \$4.8k (101 trades, PF 1.57); a 10 % cap drops only losers. The 60-day median < \$250k is its
weakest tier (239 trades, PF 1.55 (1.35), all 8 stops) but still positive.
⭐ **Side finding: the reverse split ABOVE \$1 loses in both eras** — 28 trades, −\$3,780, PF 0.15, Benzinga 0.22 / NewsWare 0.08 (\$1-5: 23, PF 0.19, B 0.29 / N
0.10; ≥ \$5: 5, PF 0). The short is a SUB-\$1 (listing-compliance) trade: \$0-0.10 PF 6.81, 0.10-0.25 3.23, 0.25-0.50 1.71, 0.50-1 2.87.
⚠ Every line here was chosen after looking (89 / 472 trades).

### §36j A VOLATILITY stop, or a VWAP reference, instead of the + 10 s print (2026-12-15)

User: "I am not sure how I feel about using a 1s print to set the stop. We should have tried letting the trade run for 30-120s and
place a z score based stop 4 stddevs away from the reference price. In these thin stocks during premarket trading a single second
could have significant noise to it." Both books of both eras, \$5k, IBKR fees, 30-min hold, every stop on the taker model (the next
1 s bar × 1.01, as §36c / §36f).

**1. The volatility stop** (`scripts/news/news_stop_vol.py` → `data/news/stop_maker/vol_stop.md`): mu, sd = the volume-weighted mean
and SD of ln(vwap) over the 1 s bars from the release to + W (30 / 60 / 120 s); armed at + W (nothing before), at exp(mu + n·sd)
("z + n") or entry × exp(n·sd), n = 3 / 4 / 5, optionally never closer than +5 %. **It fails.** The early SD is small (median: reverse
split 1.5 / 2.3 / 3.0 %, offering 3.5 / 3.8 / 4.6 % for W 30 / 60 / 120), so 4 SD sits 6-18 % away and stops trades that go on to fade:
reverse split, best cell z + 5, ≥ +5 %, W 120: \$64.6k, PF 2.35, 33 stopped (vs no stop \$72.8k, live \$71.8k); z + 4, W 30: \$45.8k,
114 stopped. Offering: z + 4 / 5 with the +5 % floor at W 30-60 ≈ the live rule (\$39.8-40.2k vs \$39.3k) — not better beyond noise;
W 120 arms too late for the SBET-type squeeze (worst −\$5,084). A news spike's first minute understates how far it can still run.

**2. The live multiples on a VWAP reference** (`scripts/news/news_stop_vwapref.py` → `data/news/stop_maker/vwapref_stop.md`): ref =
the VWAP from the release to + W instead of the last single print at + 10 s; armed at + W; reverse split 1.40 × ref, offering
min(1.10 × H2, 1.25 × ref) (1.10 × H2 from the entry as before).

| book | stop | \$ | PF (w/o 3) | worst | changed | B / N |
|---|---|---|---|---|---|---|
| offering | none | 39,915 | 3.79 (3.11) | −5,084 | 0 | 4.93 / 3.18 |
| offering | live: the + 10 s print | 39,344 | 3.90 (3.18) | −1,682 | 9 | 3.34 / 4.54 |
| offering | **VWAP release → + 10 s** | **41,182** | **4.26 (3.49)** | −1,682 | 6 | 3.49 / 5.21 |
| offering | VWAP → + 30 s | 41,195 | 4.27 (3.49) | −1,682 | 8 | 3.54 / 5.14 |
| offering | VWAP → + 60 s | 42,218 | 4.64 (3.80) | −1,682 | 8 | 4.22 / 5.06 |
| reverse split | none | 72,765 | 2.78 (2.62) | −6,489 | 0 | 3.11 / 2.60 |
| reverse split | live: the + 10 s print | 71,804 | 2.74 (2.58) | −3,152 | 8 | 2.96 / 2.61 |
| reverse split | **VWAP release → + 10 s** | **73,549** | **2.84 (2.67)** | −3,152 | 6 | 3.11 / 2.68 |
| reverse split | VWAP → + 30 s | 72,578 | 2.77 (2.61) | −3,751 | 5 | 3.11 / 2.58 |
| reverse split | VWAP → + 60 s | 67,965 | 2.51 (2.36) | −4,065 | 6 | 3.11 / 2.22 |

The user's noise point holds: the VWAP over the first 10 s beats the single print in both books and both eras, keeps the same worst
trade, and is the first reverse-split stop that costs nothing against no stop (+\$0.8k). Longer windows help the offering but hurt the
reverse split (it arms later). → ref = the VWAP of the release → + 10 s prints, armed at + 10 s as now.

**§36j follow-up — the windows with NO print, and a window reaching back BEFORE the release** (user: "How often does this happen?" —
the + 10 s window empty — then "I suppose we could try extending the window's start so it goes back 5-30m before the release").
The release → + 10 s window is empty for 65 of 472 reverse splits (13.8 %) and 5 of 89 offerings; another 70 / 4 have a single 1 s bar.
The table above gave those no ref stop. Filling the gap with P0 (the last print before the release) or with the 10 s from the first
print after it stops one reverse split that then fades: \$73.5k → \$70.4k / \$70.3k, below no stop. The window from X min BEFORE
the release to + 10 s (armed at + 10 s):

| book | ref = VWAP of … | \$ | PF (w/o 3) | worst | changed | B / N |
|---|---|---|---|---|---|---|
| offering | release → + 10 s (empty: no ref stop) | 41,182 | 4.26 (3.49) | −1,682 | 6 | 3.49 / 5.21 |
| offering | release − 5 / 10 min → + 10 s | 41,165 | 4.26 (3.48) | −1,682 | 6 | 3.49 / 5.20 |
| offering | **release − 30 min → + 10 s** | **41,223** | **4.28 (3.50)** | −1,682 | 6 | 3.49 / 5.25 |
| reverse split | release → + 10 s (empty: no ref stop) | 73,549 | 2.84 (2.67) | −3,152 | 6 | 3.11 / 2.68 |
| reverse split | release − 5 / 10 min → + 10 s | 73,526 / 73,459 | 2.83 (2.67) | −3,152 / −3,129 | 6 | 3.11 / 2.67 |
| reverse split | **release − 30 min → + 10 s** | **74,385** | **2.90 (2.73)** | **−2,967** | 6 | 3.11 / 2.77 |

The 30-minute window gives a reference to every trade but 8 of 561 (no print in it at all: 7 reverse splits, 1 offering), stops none of
the quiet-start trades, and is the best row in both books (reverse split +\$1.6k over no stop, +\$2.6k over the live + 10 s print;
offering +\$1.9k over the live). The differences between 5, 10 and 30 min are one or two trades. → ref = the VWAP of the prints from
release − 30 min to release + 10 s, armed at + 10 s; no print in it: no ref part (the offering keeps 1.10 × H2).

**§36j follow-up 2 — a TIME-DECAYED VWAP instead of the window** (user: "use exponentially weighted MAs … keep track of both dollar volume
and volume and discount them based on time … a half-life of 30m"): ref = Σ 0.5^(age/H) · p · v / Σ 0.5^(age/H) · v over the day's 1 s
bars from 04:00 to + 10 s (RollingMa.DecaySumMa's ratio of two same-half-life sums).

| ref | offering \$ · PF | reverse split \$ · PF (w/o 3) · worst |
|---|---|---|
| VWAP release − 30 min → + 10 s | 41,223 · 4.28 | 74,385 · 2.90 (2.73) · −2,967 |
| decayed, H 5 / 10 / 30 min | 41,165 / 41,223 / 41,223 | 70,127 / 70,874 / 70,931 · 2.63-2.68 |
| **decayed, H 30 min; no print in the 30 min before + 10 s: no ref stop** | **41,223 · 4.28** | **73,893 · 2.86 (2.69) · −2,967** |
| (H 10 min, the same staleness rule) | 41,223 · 4.28 | 74,047 · 2.87 (2.71) |

The plain decayed VWAP loses \$3.5k to the window on ONE trade: DTSS 2024-01-18, an after-hours release (16:39:40) 39 min after the
stock's last print — the window was empty (no ref stop, +\$509), the decayed VWAP remembered the session's \$0.14 and stopped it at
\$0.198 (−\$2,453) before the fade. That is a STALE reference, not a better measure, so the rule is explicit: no print in the 30 min
before + 10 s → no ref part. With it the decayed VWAP matches the window within one trade (PIXY, \$0.5k). → ref = the 30-min half-life
decayed VWAP of the day's prints up to + 10 s, no ref part when the stock has not printed in the 30 min before + 10 s.

### §36k The reverse split's THINNEST names — a 60-day-median floor of \$100k (2026-12-15)

User (DTSS 2024-01-18, the stale-reference trade): "Should we really be trading very illiquid stocks like this? How many prints were there
after the release?" DTSS: \$52k all regular session, two prints (\$993) from 16:00 to the 16:39:40 release, the first print after it at
+58 s — then \$52k in minutes 1-10 (0.135 → 0.208) and \$13k in 10-30 (the fade); spread at our signal 3.7 %; our 37,721 shares ≈ 10 % of
the first 10 minutes. The news brought the liquidity; the stock was dead before it. The reverse-split book after the §36i rules (bid < \$1,
spread < 10 %: 428 trades, \$78.1k, PF 3.32; the §36h maker cover), `data/news/stop_maker/rs_liquidity_live.parquet`:

| \$ traded in the 30 min before the release | trades | \$ | PF (w/o 3) | B / N |
|---|---|---|---|---|
| none | 38 | −1,279 | 0.72 (0.18) | 2.58 / 0.55 |
| \$1-1k | 104 | 10,541 | 2.74 (2.24) | 2.14 / 3.81 |
| \$1-10k | 113 | 17,036 | 2.93 (2.50) | 2.47 / 3.36 |
| \$10-50k | 95 | 19,162 | 2.80 (2.35) | 4.74 / 2.27 |
| ≥ \$50k | 78 | 32,664 | 9.97 (8.28) | 26.2 / 7.16 |

| 60-day median \$ volume | trades | \$ | PF (w/o 3) | worst | stopped | B / N |
|---|---|---|---|---|---|---|
| **< \$100k** | **102** | **−397** | **0.98 (0.74)** | −3,093 | 4 | 2.41 / 0.58 |
| \$100-250k | 109 | 19,391 | 3.54 (2.81) | −794 | 2 | 3.58 / 3.51 |
| \$250-500k | 89 | 26,745 | 8.83 (7.30) | −374 | 0 | 8.06 / 9.55 |
| ≥ \$500k | 128 | 32,386 | 6.17 (5.32) | −1,074 | 0 | 3.89 / 7.95 |

**A floor of 60-day median ≥ \$100k: keeps 326 trades, \$78.5k, PF 5.54 (5.16), worst −\$1,074 (from −\$3,093), both eras up (B 4.63,
N 6.29); drops 102 trades that net −\$397 and 4 of the 6 stops** (DTSS: median \$28k). "A print in the 30 min before" on top adds nothing
(306 kept, \$78.5k, PF 5.91). By session the after-hours reverse splits are the weak ones (106, PF 1.79 (1.33)) vs premarket 5.99.
⚠ The < \$100k cell's eras disagree (Benzinga 2.41, NewsWare 0.58); the line was set after looking. The OFFERING book is different: its
thinnest names still pay (§36i), no floor there.

### §36l Are the shorts' release times EARLY? No — the tape reacts at t0, even in names that never trade (2026-12-15)

User (DTSS: one print in the first minute): "I wonder if this is a sign that our entries might be too early in backtesting because the
timestamps are inaccurate?" An early t0 shows as a reaction that comes systematically LATE after it, even where the stock was trading
before (§23 found exactly that for Benzinga's dated-minute stamps: the reaction pinned to NewsWare's receipt). `scripts/news/
news_onset_check.py` → `data/news/stop_maker/onset_check.md`, the reverse-split and offering books (561 trades), 1 s bars:

| era | pre-release activity | trades | first print after t0: median / p75 / p90 s | busiest second of t0 → +120 s: median / p75 s |
|---|---|---|---|---|
| Benzinga year | < 1 print / 2 min | 127 | 0 / 2 / 6 | 5 / 26 |
| Benzinga year | ≥ 30 / min | 19 | 0 / 0 / 0 | 16 / 44 |
| NewsWare 2023-25 | < 1 print / 2 min | 137 | 4 / 10 / 23 | 20 / 54 |
| NewsWare 2023-25 | 0.5-5 / min | 115 | 3 / 9 / 16 | 35 / 66 |
| NewsWare 2023-25 | ≥ 30 / min | 17 | 0 / 0 / 1 | 12 / 57 |

A stock that prints less than once in 2 minutes prints within 0-4 s of t0 (median), p90 6-23 s: the release times are right — the
market reacts AT them. The NewsWare years are a few seconds slower in quiet names (their thin-name traders were slower, or the receipt
leads the public a little), never by the minutes an early stamp would show. By delay to the first print (both books): 0-2 s 351 trades
\$74.5k, 3-10 s 140 / \$28.4k, 11-20 s 44 / \$4.8k, > 20 s 26 / \$5.0k — DTSS (58 s) is the tail, and the tail carries ~4 % of the
money. No haircut for stamps; the open question is OUR latency (the sim signals at + 3 s and takes resting bids — live must be as fast,
or the 0-2 s reactions take those bids first: the --delays grid and the shadow run's measured latency).

### §36m SEC / DOJ investigations on the wire — not a short; and the law-firm-ad filter has gone stale (2026-12-15)

User: "we never tested SEC investigations into a firm as a reason to short. Would news like that even be on the wire?" The
classifier's `legal_or_investigation` type, both eras, single ticker: 1,790 releases. By headline: government matters OPENED / ongoing
37 (SEC / DOJ / subpoena / attorney general / probe), CLOSED / settled 17, other legal (patents, suits, internal reviews) 879 — 30-min
move median 0 in every group, none of the 37 down ≥ 10 %. Companies rarely put an investigation on the wire; it reaches the market in
filings (an 8-K / 10-Q subpoena disclosure, a Wells notice), from the press (not on our wires), or from sec.gov's litigation releases —
and the "opened" releases here are mostly law firms piling onto an earlier drop. Not a wire setup; a filing route is untested.

⚠ **The law-firm-ad filter misses most ads now.** 854 of the 1,790 are law-firm ads the AD regex (research `pr_tape_report.py` = the
OMS's `News.Fact.LawFirmAd`) lets through — "Securities Law", "Kirby McInerney LLP", "Wolf Haldenstein … Herz LLP", "Gibbs Law",
"Shareholders who lost money …" — 4 in 2023, 95 in 2024, 311 in 2025, 444 in 2026: the firms changed their wording. The live rule
trades only a ticker's FIRST release of the day and counts an ad that slips through: in the raw archives a missed ad came first on 293
ticker-days that had a real release later, 12 of them a tradeable kind by headline (REPL's \$150M underwritten offering 2026-08-10;
premarket contracts ASTS, KD, KBR, MOH, DVLT; guidance BRBR, ENSG) — never labelled, never in the books. Small so far, growing ~3× a
year. Fix (live and research alike): a `legal_or_investigation` release never counts as the day's first (no system trades it), plus the
named firms in the regex; a bare "Law" would catch "law enforcement" contracts.

### §39 The CASH TAKEOVER long out of sample — holds: buy when ≥ 10 % of the gap to the deal price is left (2026-12-14)

User 2026-12-13: "Let's not forget the cash offer longs from the Benzinga book, we need to verify those in the Newsware
book as well." §20 built its set inline from the multi-ticker pass only and never fill-simmed it.
`pr_takeover_events.py --era bz|nw` writes the set down from BOTH label sets: single-ticker releases (the main pass:
being acquired, a per-share price, definitive) and multi-ticker ones (role target, consideration cash, definitive);
law-firm spam and follow-up titles out (results, litigation, go-shop, tender commencement, closing, votes); premium ≥ 10 %
over the last trade; the first release per target in 60 days. NewsWare's multi-ticker releases got their own Haiku pass
(`pr_llm_multi_batch.py --nw`, prefiltered to 7,382 M&A-looking releases of 104,769 — title M&A word or "per share in
cash" in the body; recall 90 % on the Benzinga year's definitive cash targets, the misses all follow-ups; \$1.03).
Sets: Benzinga year 77 announcements (56 single, 21 multi), NewsWare 169 (78 a year); median premium +37 / +42 %;
~84 % of the premium is priced by +5 s. Model (+5 s → +30 min), gap left ≥ 10 %: Benzinga +16.4 % (12 tradeable, win
92 %), NewsWare **+24.6 %** (28, win 93 %).

**Real fills** (`pr_fill_sim.py --side long`, signal +3 s, exit step-10 s maker from +30 min, IBKR fees, \$5k; the gap is
measured at the SIGNAL price, deal / s − 1 — known at the decision; `pr_takeover_fills.py` →
`data/news/pr_fill_takeover_bz/report.md`). About half the events have no quote at the signal (thin premarket names).

| buy ≤ s + 500 bp (take) | Benzinga year: fills · \$ · per fill · PF (w/o top 3) · win | NewsWare 2.2 yrs |
|---|---|---|
| gap ≤ 2 % | 4 · −1,737 · −8.7 % · 0.00 | 6 · −1,058 · −3.5 % · 0.01 |
| 2-5 % | 2 · −15 | 6 · −520 · −1.7 % · 0.07 |
| 5-10 % | 3 · +742 · +4.9 % | 10 · +315 · +0.6 % · 1.30 (0.23) |
| **≥ 10 %** | **15 · +10,151 · +13.5 % · 33.8 (14.2) · 87 %** | **19 · +18,492 · +19.5 % · 63.0 (34.8) · 84 %** |

- **The ≥ 10 % line (§20's) holds out of sample; 5-10 % does not** (PF 0.23 without its top 3 on NewsWare). Rule: buy a
  fresh cash-takeover target when the deal price is ≥ 10 % above the signal price.
- Only TAKING works (take1 3 s / the step maker fill about half and miss the runners), as in the 13D take-private long; the
  +5 % cap stays under the deal price. Below 2 % left the stock sits at the deal and drifts down (arb spread).
- ~11 trades a year, ~\$9k a year at \$5k (both eras: \$28.6k over 3.2 years); worst trade −\$298. Mostly premarket.
- Residual noise the title filter misses (GAN "extension", "CFIUS clearance", SGRP "affirms intent", MOR "recommend") —
  small trades; add "extension|clearance|affirm|recommend" to the follow-up filter in production. The single-ticker
  schema has no consideration field, so a few stock deals with an implied per-share price may be in (SDIG / Bitfarms).

### §30m The minute-8 fade OUT OF SAMPLE (NewsWare 2023-09 → 2025-11) — holds; the wave stop is a tail guard (2026-12-14)

User 2026-12-14: "Was the testing we did before only on the Benzinga book?" — yes (§30-30l: the labelled Benzinga year).
`second_wave.py scan data/news/pr_study_nw/llm_tape_events.parquet data/news/second_wave_nw` (same spike / wave rules):
87,198 thin pre / RTH releases → 1,084 spikes, 476 with a second wave in minutes 4-20; the causal fade (no wave BY minute 8,
late waves in) = 692 events (83 late waves), short signal at the release + 540 s. Borrow IBorrowDesk acct 2 (121 units, 828
left; `signals_file_wavefade_nw_signals.parquet` — ⚠ borrow_check names its output after the INPUT file's basename: a first
run named `borrow_signals.parquet` overwrote the NewsWare short books' file; rebuilt from the shared cache at 0 units and
the books re-verified identical). `second_wave_nw_fade.py` (stops / report) → `data/news/pr_fill_wavefade_nw/report.md`;
stop covers `pr_fill_sim.py --side long` → `data/news/pr_fill_wavestop_nw/`. Price ≥ \$1 at the signal, borrowable (65 %),
maker entries, exit step30 fb300 at +30 min, IBKR fees, \$5k:

| entry | stop / cover | fills | stopped | \$ (2.2 yrs) | \$ / yr | PF (w/o top 3) | win | worst | PF 2023 / 24 / 25 |
|---|---|---|---|---|---|---|---|---|---|
| step 5 s ratchet | none | 322 | 0 | 32,192 | 14,753 | 1.72 (1.59) | 63 % | −3,012 | 4.63 / 2.65 / 1.51 |
| step 5 s ratchet | wave stop, take ≤ +5 % | 322 | 51 | 33,318 | 15,269 | 1.88 (1.73) | 59 % | −1,608 | 2.45 / 2.23 / 1.79 |
| step 5 s ratchet | **wave stop, 1 s ratchet** | 322 | 50 | **34,371** | **15,751** | **1.94 (1.78)** | 59 % | **−1,577** | 2.70 / 2.26 / 1.84 |
| join touch 60 s | none | 200 | 0 | 34,027 | 15,594 | 2.74 (2.44) | 70 % | −1,944 | 3.62 / 6.27 / 2.34 |
| join touch 60 s | wave stop, take | 200 | 42 | 29,523 | 13,530 | 2.54 (2.24) | 64 % | −1,004 | 1.51 / 3.12 / 2.48 |
| join touch 60 s | wave stop, 1 s ratchet | 200 | 41 | 30,057 | 13,775 | 2.61 (2.30) | 64 % | −1,045 | 1.70 / 3.14 / 2.55 |

- **The fade holds out of sample**: ~\$15k a year at \$5k (Benzinga year: \$21k, PF 1.91 / 2.16 for the same entries),
  every year positive, PF without the top 3 1.6-2.4.
- **The wave stop halves the worst trade in every variant**; its P&L effect is mixed (+\$2.2k with the step ratchet,
  −\$4.0k with join touch) — a tail guard, as §30l concluded, not a source of profit. Keep it.
- Late waves still lose (−\$16-19k over 2.2 years with the step entry): the jump comes inside the wave minute, before the stop.

### §30n The minute-8 fade on PRICE ACTION ONLY — worse: the news anchor carries the edge (2026-12-14)

User 2026-12-14: "we should try out a price action only version to see if it does better." `price_spike_scan.py` (prep / scan,
Pool 4, ~5 min) finds the spikes on the 1 s tape alone: every STOCK (data/v2/ticker_types, dated) with prior-20-day dollar
volume < \$20M (daily_adjusted, as-of), 04:00-16:00, 2023-09 → 2026-11; a spike = a minute that with the next reaches ≥ +10 %
over the previous traded minute's close with ≥ \$300k traded (previous close ≥ \$0.80, not the 09:30 minute), the first per
ticker-day; then §30's rules from that minute (no wave by minute 8 → short at +540 s; the wave stop in minutes 9-38). Tagged
afterwards: a tape-study release (Benzinga / NewsWare, any ticker count) in [T − 180 s, T + 60 s]. `price_spike_report.py` →
`data/news/price_spike/report.md`. **\$5k-VWAP model, gross (no fees, no fill model, no borrow)**, entry price ≥ \$1:

| spikes (12,763 = 3,967 a year) → fades ≥ \$1 | n / yr | mean | median | win | PF (w/o top 3) | worst |
|---|---|---|---|---|---|---|
| all, wave stop | 2,518 | +1.17 % | +1.31 % | 57 % | 1.32 (1.31) | −99 % |
| **news (release ≤ 3 min before), wave stop** | **404** | **+2.96 %** | +2.64 % | 63 % | **2.15 (2.10)** | −58 % |
| no news now, a release earlier that day | 390 | +0.58 % | +0.74 % | 54 % | 1.15 | −78 % |
| no news that day, wave stop | 1,724 | +0.88 % | +1.08 % | 56 % | 1.23 (1.22) | −99 % |
| no news that day, no stop | 1,724 | +1.38 % | +2.21 % | 62 % | 1.33 | −273 % |

- **Price action alone is a much weaker fade**: +0.9 % gross a trade against +3.0 % for the news spikes found by the same
  scan. The real-fill news fade (§30m) nets ≈ +2 % a trade, i.e. fills and fees cost ≈ 1 % — which would take the no-news
  fade to about zero. Every year agrees (no-news PF 1.15-1.26; news 1.66-2.50).
- Bigger no-news spikes fade more (≥ +50 %: +2.7 %, PF 1.44, 99 a year) and the thinnest names (< \$1M ADV) a little more,
  but nothing reaches the news fade before costs.
- The wave stop helps the news spikes in the model (PF 1.89 → 2.15) and costs the no-news ones (1.33 → 1.23): without a
  catalyst a re-ignition is more often noise that comes back.
- Verdict: keep the NEWS-anchored fade; no real-fill sim for the price-only version (it would need ~1 % net of costs).

### §30o Features for the news minute-8 fade, first pass — CONTINUITY (gap count) and the RETRACE carry it (2026-12-14)

User 2026-12-14: "FlushFader has a lot of feature ideas we could use for it. In particular, let's start with the gap count
feature (the inverse of bar count). We should also break the trades down by liquidity since the spike". `news_fade_features.py`
(build / report) → `data/news/fade_features.{parquet,md}`. Both eras pooled (Benzinga year + NewsWare 2023-09 → 2025-11), the
causal fade, ≥ \$1, borrowable, IBKR fees, \$5k, no wave stop; every feature known at the signal (release + 540 s).
Step-5 s ratchet entry (it fills almost everything; 558 fills, \$55.3k, PF 1.75):

| feature | bucket | fills | per fill | PF (w/o top 3) | PF Benzinga / NewsWare |
|---|---|---|---|---|---|
| gap_since (missing seconds since the release, of 540) | **< 60** | 247 | **+4.19 %** | **2.28 (2.13)** | 2.16 / 2.37 |
| | 60-150 | 126 | +1.05 % | 1.42 | 1.32 / 1.50 |
| | ≥ 150 | 185 | −0.39 % | 0.80 | |
| gap_120 (missing of the last 120 s) | < 10 | 186 | +4.96 % | 2.41 (2.22) | 2.17 / 2.63 |
| | ≥ 60 | 192 | −0.29 % | 0.87 | |
| dv_since (\$ traded since the release) | < \$1M | 120 | −0.07 % | 0.96 | |
| | \$2-5M / ≥ \$5M | 152 / 149 | +2.33 / +4.10 % | 2.03 / 1.90 | |
| retrace (last price / spike high − 1) | **> −5 %** | 64 | **−2.86 %** | **0.55** | 0.80 / 0.48 |
| | ≤ −5 % | 494 | +2.64 % | 2.12 | |
| spike_mag (spike high / p_0 − 1) | 50-100 % | 91 | +5.81 % | 3.24 (2.75) | 3.87 / 2.93 |
| | ≥ 100 % | 19 | −4.38 % | 0.66 | |

**The two together** (step ratchet): CONTINUOUS (gap_since < 60) AND RETRACED (≤ −5 % off the spike high) — **220 fills,
\$59.2k, PF 3.11 (2.89 w/o top 3), +5.38 % a fill, Benzinga 3.48 (95) / NewsWare 2.89 (125)** — more money than the whole
book (\$55.3k) on 39 % of its trades; ≈ 69 a year, ≈ \$18.5k a year at \$5k. The other cells: continuous but NOT retraced 27
fills −\$7.4k (PF 0.40 — still pinned at the high: a squeeze in progress); retraced but gappy 274 fills +\$5.3k (1.19).
- Liquidity since the spike is mostly the same thing as continuity (a gap_since < 60 name has traded ≥ \$2M in 140 of its
  ~247 cases); the gap count is the cleaner read.
- The join-touch entry already selects the continuous names (it fills where there is flow): PF 2.32 overall, gap_since < 60
  2.55 (203 of its 330 fills).
- ⚠ The bucket edges were read off this table; both eras agree on the direction of every cell used. Next: price features
  (z-score, coil, legs), volume slope, an earlier entry, and the DROP side (news that collapses).

### §30p PRICE features for the news minute-8 fade — the fade's TREND (slope, coil, lows) adds on top of the core (2026-12-14)

User 2026-12-14: "let's try out the [other] features" (z-score, coil, leg counters). `news_fade_features2.py` (build / report)
→ `data/news/fade_features2.{parquet,md}`; same book as §30o (step-5 s ratchet, 558 fills, PF 1.75; the CORE = gap_since < 60
and retrace ≤ −5 %: 220 fills, PF 3.11). Features over (T, T + 540]: above_pre (last / p_0 − 1), z_since (volume-weighted z of
ln last vs the spike's own window), highs (new running highs since the release), since_high, lows (new running lows since the
top), coil3 / coil5 (FlushFader's slot-variance consolidation ratio on 6 / 10 slots of 30 present bars), slope300 (OLS of ln
vwap over the last 300 wall seconds, bp / min).

| feature (all fills) | best bucket: fills · PF · Benzinga / NewsWare | worst bucket |
|---|---|---|
| slope300 | ≤ −238 bp/min: 112 · **3.71** · 2.59 / 5.08 | −35 … +30 (flat): 111 · **0.82** |
| coil5 | ≤ .08 (trending): 94 · **5.18** · 4.32 / 5.91 | .17-.27: 93 · 1.18 |
| lows (since the top) | ≥ 40: 106 · **4.14** · 3.69 / 4.43 | 17-23: 122 · 1.18 |
| z_since | ≤ −1.25: 223 · 2.5-3.6 | > −0.36 (still at the spike's mean): 112 · **0.92** |
| highs, since_high, above_pre, coil3 | weak / non-monotone | |

All three trend measures say the same thing (Spearman 0.5-0.6 among them): **short a fade that is still MOVING down, not one
that has stalled flat.** Inside the core they add:

| core × | fills | \$ | PF (w/o top 3) | per fill | Benzinga / NewsWare |
|---|---|---|---|---|---|
| core alone | 220 | 59,187 | 3.11 (2.89) | +5.38 % | 3.48 / 2.89 |
| slope300 ≤ −35 | 167 | 48,278 | 3.76 (3.40) | +5.78 % | 4.77 / 3.27 |
| slope300 > −35 | 53 | 10,909 | 2.03 (1.61) | +4.12 % | 1.93 / 2.12 |
| coil5 ≤ .13 | 107 | 34,969 | **5.21 (4.52)** | +6.54 % | 3.55 / 7.30 |
| coil5 > .13 | 113 | 24,218 | 2.22 (1.93) | +4.29 % | 3.42 / 1.72 |
| slope300 ≤ −35 and coil5 ≤ .2 | 141 | 42,786 | 4.45 (3.96) | +6.07 % | 4.49 / 4.42 |

- Every core sub-cell stays profitable (PF ≥ 2), so these are SIZING features, not gates: a gate on them gives up \$11-24k
  of the core's \$59k for a higher PF. Park them for the sizing pass (with the unit cap raised, like the Snoozer move size).
- Outside the core the trend does not rescue the trade (not core and slope ≤ −35: PF 1.55, +0.98 % a fill).

### §30q The BJZZ RETAIL SHARE for the news fade — weak here, and its level drifts 6× over three years (2026-12-14)

User 2026-12-14: "the retail participation rule that was so effective in FlushFader". `news_fade_retail.py` (build / report)
→ `data/news/fade_features3.{parquet,md}`: Σ retail_volume / Σ total_volume of the 1 s corpus (BJZZ: TRF prints with Z =
(100·price) mod 1 in (0, 0.4) ∪ (0.6, 1)) over the last 1,200 present bars at the signal (FlushFader's rshare_1200), since the
release, before it, the last 120 s; the midpoint-cross share since the release. Same book as §30o-p.
- **The level is not stable.** The median rshare_1200 of these premarket news spikes rose 0.023 (2023) → 0.050 (2024) → 0.103
  (2025) → 0.143 (2026): extended-hours retail flow through the wholesalers grew about 6× (RTH names: 0.06-0.20, noisy). So
  FlushFader's fixed line (≥ 0.153) splits the eras, not the trades: it helps in the Benzinga year (PF 2.99 vs 1.11) and
  hurts on NewsWare (1.25 vs 1.95).
- **Ranked WITHIN the year**, the bottom quintile is the weak one in both eras (all fills PF 0.95: Benzinga 0.77 / NewsWare
  1.09; inside the core still 1.72: 1.84 / 1.67); the rest is non-monotone (the middle quintile best, 3.42 / 6.48 in the core).
  The raw quintiles of rshare_since / _120 / _pre and the midpoint share are humps with era disagreement.
- Verdict: not a gate. At most a size-down of the bottom within-period quintile in the sizing pass — and a live version would
  need a rolling reference (a trailing distribution of the share), never a fixed threshold.

### §30r The core features on the PRICE-ONLY fade — they help, but no-news spikes stay far below the news ones (2026-12-14)

User 2026-12-14: "Would the gap count and distance from high features rescue those trades?" `price_spike_core.py` →
`data/news/price_spike/{core.md, fades_core.parquet}`: gap_since and retrace (vs the max 1 s vwap of minutes 0-1) for the
8,101 price-only fades of §30n; gross \$5k-VWAP model, ≥ \$1.

| set | core? | per year | mean, wave stop | PF, wave stop | PF by year 2023 / 24 / 25 / 26 |
|---|---|---|---|---|---|
| news (release ≤ 3 min before) | core | 158 | **+4.94 %** | **2.50** | 1.23 / 2.48 / 3.30 / 2.02 |
| news | not core | 246 | +1.69 % | 1.80 | |
| no news that day | **core** | 427 | **+1.73 %** | **1.40** | 1.33 / 1.48 / 1.32 / 1.41 |
| no news that day | not core | 1,297 | +0.60 % | 1.16 | |
| no news now, a release earlier that day | core | 108 | +1.69 % | 1.40 | |

- The core lifts the no-news fade from +0.6 % to +1.7 % a trade (PF 1.16 → 1.40, steady in every year), but it stays at a
  third of the news core (+4.9 %, PF 2.5). The news anchor is still most of the edge.
- The retrace rule does NOT transfer cleanly: no-news spikes still ABOVE their minute 0-1 high at the signal fade well
  (+4.0 % / PF 2.02 when continuous) — without a release the scan's anchor minute is often not the top.
- Whether +1.7 % gross survives fills and fees is open: in the news core the step-ratchet maker entry did not cost the
  model anything (real +5.4 % a fill vs model +4.9 %). A real-fill test of the no-news core = 1,374 events (807 tickers),
  Massive quotes plus IBorrowDesk (~250-350 of 828 units).

### §30s ⭐ REAL FILLS for the no-news core fade — a second system, PREMARKET only; no wave stop (2026-12-14)

User 2026-12-14: "Yes" (the real-fill test of §30r). `pso_core_report.py` → `data/news/pr_fill_pso_core/report.md`: the 1,374
price-only spikes with NO tagged release that day, in the core (gap_since < 60, retrace ≤ −5 %), short at T + 540;
borrow IBorrowDesk acct 2 (349 units, 479 left; 46 % borrowable at ≥ \$5k); entries `pr_fill_sim.py --side short` →
`data/news/pr_fill_pso_core/`; wave-stop covers → `data/news/pr_fill_pso_stop/`. ≥ \$1, borrowable, maker entry, exit step30
fb300 at +30 min, IBKR fees, \$5k:

| entry | stop | fills | \$ / yr | per fill | PF (w/o top 3) | worst | PF 2023 / 24 / 25 / 26 | PF pre / RTH |
|---|---|---|---|---|---|---|---|---|
| step 5 s ratchet | none | 617 | 22,206 | +2.32 % | 1.56 (1.52) | −6,098 | 2.83 / 1.66 / 1.42 / 1.60 | **1.98 / 1.02** |
| step 5 s ratchet | wave stop | 617 | 13,014 | +1.36 % | 1.31 | −2,964 | | 1.41 / 1.12 |
| join touch 60 s | none | 446 | 12,420 | +1.79 % | 1.44 | −6,098 | | 1.89 / 0.89 |

**Premarket only (step ratchet, no stop): 421 fills, \$70.4k over 3.2 years = \$21.9k a year, PF 1.98 (1.90 w/o top 3), +3.35 %
a fill, worst −\$4,955; every year 1.61-2.31** (2023 13 fills · 2024 2.31 / 75 · 2025 1.67 / 137 · 2026 2.15 / 196).
Regular hours: 196 fills, +\$1.0k, PF 1.02 — nothing.
- The maker entry beat the model again (+2.3 % a fill real vs +1.4 % model, no stop): continuous names give the ratchet fills.
- **The wave stop costs this book \$9k a year** (it halves the worst trade): without a catalyst a re-ignition is mostly noise
  that comes back (§30n). For the no-news fade the stop is off; a size cap is the tail guard instead.
- "No news" = no release in OUR tagged wires (Benzinga / NewsWare); some of these spikes have catalysts we do not carry
  (filings, social media). Live that does not matter — the system needs only the tape.
- ⚠ The core lines (60 s / −5 %) were set on the news book (§30o) and carried over unchanged — this test is out of sample
  for them; the premarket split was read off this table.

**§30s follow-ups (2026-12-14).**
1. *Maker covers for the wave stop* (user: "I am guessing you're exiting these positions with market order"): the §30s stop row
   already covered with the 1 s maker ratchet. Premarket, step entry: no stop \$21.9k / yr PF 1.98; take \$10.8k 1.39; ratchet
   1 / 3 / 5 s \$11.3-11.5k 1.41-1.42; rest at the bid 60 / 300 s \$13.2-13.3k 1.50-1.51. The cover type moves ≈ \$2k; the stop
   itself is the cost: the 100 stopped trades lose −6.9 % each UNSTOPPED (PF 0.35) but −13.7 % stopped — the stop fires at the end
   of the re-ignition minute, near its top, and the price gives back about half of it. Off for the no-news fade.
2. *Adding the spikes NOT yet 5 % off the high* (user: "What if we added those trades to the system as well"): no news,
   continuous (gap_since < 60), retrace > −5 %, premarket — 309 events (50 IBorrowDesk units, 431 left) → 82 fills, \$4.5k / yr,
   PF 1.87 (1.50), +3.55 % a fill; −5 … 0 %: 50 fills PF 1.17; above the minute 0-1 high: 32 fills PF 4.24 (2.61) but 2025 0.58.
   **Combined — no-news, premarket, continuous, any retrace: 503 fills, \$26.4k / yr, PF 1.96 (1.88), +3.38 % a fill**
   (2024 2.40 · 2025 1.52 · 2026 2.40). Same PF as the core alone on 19 % more trades: for the no-news fade the retrace rule is
   unnecessary (continuity is the feature); the extra slice is thin (82 fills) and its years are mixed.

### §30t 🛑 BORROW LOOKAHEAD in the fade books — §30s is VOID; the news fade survives at about half (2026-12-14)

Found while answering the user's "Why is the average trade % so high for the no-news category now?" (model +1.73 % → real
+2.32 % → +3.38 %). Most of that gap was the BORROW filter: in the model the borrowable no-news core made +3.68 % a trade and
the rest ≈ −0.5 %. `borrow_check.py`'s `avail_known` = the day's FIRST IBorrowDesk snapshot (~08:50 ET) when there is one,
else the previous close — "the best snapshot known before an RTH signal". The fade books (§30d-s: second_wave_*,
news_fade_features, pso_core_report) filtered on it for signals at 04:00-08:50 (71-95 % of them), so a name that SQUEEZED
premarket and was borrowed out by 08:50 left the book: outcome selection. The news books never had it (pr_borrow_join /
nw_short_books: before 08:50 → the previous day's close; 08:50-16:39 → the day's open; after → the close).
Causal rerun (the same rule as the news books):

| book (step-5 s ratchet unless noted) | old borrow: fills · \$ · PF (w/o top 3) | **causal borrow** | causal-borrowable but old-excluded |
|---|---|---|---|
| no-news core, premarket (§30s) | 421 · \$21.9k / yr · 1.98 (1.90) | **699 · \$1.1k / yr · 1.02 (0.99)** | 314 · −3.51 % a fill · PF 0.57 |
| no-news near-high, premarket | 82 · \$4.5k / yr · 1.87 | 199 · \$6.1k / yr · 1.40 (1.24) | 120 · PF 1.15 |
| news fade, all (§30m-o, both eras) | 558 · \$55.3k · 1.75 (1.67) | **570 · \$31.3k · 1.30 (1.24)** | |
| **news fade CORE (§30o)** | 220 · \$59.2k · 3.11 (2.89) | **246 · \$38.0k · 1.68 (1.57)**; Benzinga 1.56 / NewsWare 1.80 | 50 · −5.19 % a fill · PF 0.58 |
| news fade CORE, join touch 60 s | 184 · \$50.7k · 3.22 | **209 · \$35.4k · 1.80 (1.66)**; 1.90 / 1.72 | 45 · PF 0.63 |

- **The no-news premarket fade (§30s) is dead** (PF 1.02): its edge was the excluded squeezes. §30r-s and their follow-ups are void.
- **The news fade CORE survives**, about half as strong: PF 1.68-1.80, ≈ \$11-12k a year at \$5k, both eras positive. The
  core still beats the whole fade (1.30). §30d-q's dollar figures and PFs are all overstated by the same bug (§30e's
  "PF 1.91 / ≈ \$21k a year", §30m's "\$15k a year", §30o's "\$18.5k a year"); their feature DIRECTIONS should be re-checked
  on the causal book before any is used.
- Also exposed: `edgar_fill_report.py` (§28j EDGAR filing shorts) used `avail_known` for filings accepted 06:00-08:50 — those
  books were already dropped from the kept list. The death-spiral books (next-open entries) and the system reports (signals
  after 09:30) are causal.
- Rule for every future borrow join: the snapshot must PRECEDE the signal second — before 08:50 ET use avail_prev.

### §30u The fade's features rebuilt on the CAUSAL book — the core holds; the Z-SCORE becomes the second feature (2026-12-14)

User 2026-12-14: "Yes" (rebuild §30o-q on the causal-borrow book). `news_fade_features.py` now picks the borrow snapshot by
the signal second (§30t); news_fade_features2 / news_fade_retail reuse it. Reports overwritten: `data/news/fade_features{,2,3}.md`.
Both eras, ≥ \$1, causally borrowable, step-5 s ratchet, IBKR fees, \$5k, no wave stop: **570 fills, \$31.3k, PF 1.30**.

- **The core holds as the clean split**: continuous and retraced 246 fills, \$38.0k, PF 1.68 (1.57), Benzinga 1.56 / NewsWare
  1.80; continuous but at the high 33 fills PF 0.59; gappy and retraced 255 fills PF 1.05; neither 36 fills PF 0.60.
  gap_since < 60 alone 1.47 (1.31 / 1.62) vs ≥ 150 ≈ 0.3-1.1; dv_since < \$1M 0.71 in both eras.
- **What changed: the z-score is now the strongest second feature** (it was flat inside the contaminated core). Inside the
  core: z_since ≤ −1.15 — 117 fills, \$29.1k, **PF 4.03 (3.43)**, Benzinga 5.12 / NewsWare 3.58, every year 3.5-4.8;
  z > −1.15 — 129 fills, \$8.9k, PF 1.19. Robust to the line: z ≤ −1.0 / −1.3 / −1.5 → PF 2.67 / 3.79 / 3.06.
- slope300 ≤ −35 still helps inside the core (1.88 vs 1.36, both eras agree); coil5 and lows now DISAGREE between the eras
  (coil5 ≤ .13: 1.03 Benzinga / 7.10 NewsWare) — dropped. spike_mag and spike_dv are non-monotone.
- **Retail share, ranked within the year: the bottom quintile loses in both eras** (all fills PF 0.59: 0.45 / 0.72; core 0.76);
  core without it: 189 fills, \$43.6k, PF 2.36 (Benzinga 1.96 / NewsWare 2.83). ⚠ A within-year rank uses the whole year's
  values (a lookahead) — a live rule needs a TRAILING reference (e.g. the prior 90 days of signals) and must be re-tested so.
- Candidate spec: the core + z_since ≤ −1.15 → ≈ 37 trades and \$9.1k a year at \$5k, PF 4.0 (core alone: ≈ 77 and \$11.9k,
  PF 1.68). Core + z + retail not bottom: 94 fills, PF 4.73.

**§30u decision (user 2026-12-14): the news fade = continuous + z-score** ("We'll use Core + z-score ≤ −1.15. With the z-score
feature does `at least 5 % off the high?` do anything at all?"). No — with z_since ≤ −1.15 the retrace rule removes ONE trade
(continuous & z ≤ −1.15: 118 fills, PF 3.96; plus retraced: 117, PF 4.03): a price that far below the spike's own volume-weighted
mean is already well off the high. **Spec: gap_since < 60 (missing seconds since the release, of 540) AND z_since ≤ −1.15,
short at release + 540 s.** Continuity still matters: z ≤ −1.15 alone 250 fills PF 2.60; its non-continuous part 132 fills
PF 1.35 (Benzinga 0.49 / NewsWare 2.43).

### §30v VOLUME SLOPE for the news fade — nothing beyond continuity (2026-12-14)

`news_fade_volume.py` → `data/news/fade_volume.md` (per-minute shares from the spike scans' minutes tables; causal book).
vslope (OLS of ln shares over minutes 2-8), v8_ref (minute 8 / max(minute 0, 1)), v78_26 (minutes 7-8 vs 2-6 per minute),
v8_avg (minute 8 / the mean minute). On all fills more volume left at minute 8 is better (v8_ref top quintile PF 2.00 vs
bottom 0.75, both eras) — the continuity feature again. **Inside the spec (continuous + z ≤ −1.15, 118 fills) every tercile
of every volume feature is PF ≥ 1.8 with no direction the eras share** (e.g. v78_26: 9.12 / 1.81 / 8.54). Nothing to add.

### §30w ENTRY TIMING for the news fade — earlier entries trade more for a lower PF; the spec minute stays the best (2026-12-14)

User 2026-12-14 (the list): "tune our timings to see if we could enter the trade earlier in its lifecycle". `news_fade_timing.py`
(events / report) → `data/news/fade_timing/`: the spec (continuous = missing seconds < 11 % of the elapsed window; z_since ≤
−1.15; no wave in minutes 4 … k − 1) evaluated at k minutes ELAPSED (the signal at T + 60k; the §30u spec = k = 9, T + 540) for
every spike of both eras; 1,780 spec-passing candidates ≥ \$0.80 → `pr_fill_sim.py --side short` (fresh caches `fill`, `fill_k9`);
causal borrow (85 uncovered ticker-days looked up, 14 units, 417 left). Step-5 s ratchet, exit step30 fb300 +30 min, IBKR fees, \$5k:

| k (entry at T + 60k) | 3 | 4 | 5 | 6 | 7 | 8 | **9 (spec)** | 10 | 12 |
|---|---|---|---|---|---|---|---|---|---|
| fills | 102 | 106 | 122 | 140 | 129 | 128 | **119** | 113 | 95 |
| \$ / yr | 9,766 | 2,031 | 3,492 | 9,593 | 6,286 | 9,759 | **9,196** | 6,506 | 5,280 |
| PF (w/o top 3) | 3.20 (2.80) | 1.21 | 1.40 | 2.33 (2.03) | 1.83 | 2.84 (2.47) | **4.01 (3.43)** | 2.60 | 2.34 |
| Benzinga / NewsWare | 2.39 / 4.33 | 3.08 / 1.00 | 0.97 / 1.72 | 1.93 / 2.66 | 1.49 / 2.14 | 2.00 / 4.20 | **4.84 / 3.65** | 2.08 / 3.09 | 2.81 / 2.09 |

Enter ONCE at the first qualifying minute from k0 on: from 3 — 365 trades, \$19.9k / yr, PF 1.72; from 5 — 290, \$16.6k, 1.88; from
6 — 256, \$17.4k, PF 2.18 (Benzinga 1.94 / NewsWare 2.37); from 8 — 186, \$13.7k, 2.56; **from 9 — 163, \$11.5k, PF 3.05**
(2.73 w/o top 3; the spec plus re-checks at minutes 10 and 12: +44 trades, +\$2.3k / yr).
- k = 9 reproduces the spec (119 fills, PF 4.01 vs 118 / 3.96) and is the best single minute — partly by construction: the
  z line was read off the k = 9 book. Minutes 4-5 are the weak spot (a second wave still comes then); k = 3 is strong in both
  eras (2.39 / 4.33) — a spike that has ALREADY collapsed continuously in 3 minutes — but sits next to the two worst minutes.
- Earlier entry = more trades and more dollars at a lower PF: "from minute 6" nearly doubles the dollars (\$17.4k vs \$9.2k a
  year) at PF 2.18. Keep k = 9 as the spec; "from 9 with re-checks at 10 and 12" is the cheap extension.

**§30w follow-up — minute 11 added** (user: "What about checking at minute 11? Why is that one not in the table?" — it was
skipped only to save a run). k = 11 alone: 91 fills, \$3.7k / yr, PF 1.76 (1.45), Benzinga 2.38 / NewsWare 1.49 — the weakest
minute after 4-5 and 7. Entering once from minute 9 with re-checks at 10, 11 and 12: 163 trades (119 / 25 / 9 / 10), \$11.5k /
yr, PF 2.96 (2.65) — the same as with 10 and 12 only (3.05): minute 11 mostly takes spikes 12 would have caught.

### §30x Where to anchor the z-score, and whether to volume-weight it — the release-anchored VW z stays (2026-12-14)

User 2026-12-14: "Where are you anchoring the z score? 20m ago or at the start of the spike?" … "Let's test it. My bet is that
it would work worse." … "Let's also try a volume weighted version, I bet that one would work better." (All the z's used so far
were already volume-weighted; the comparison is against UNWEIGHTED.) `news_fade_zanchor.py` → `data/news/fade_zanchor.md`. At the
minute-9 signal, inside the continuous trades of the causal book (279 fills, PF 1.47), each z cut at its own line selecting the
same 118 most-stretched fills as the spec:

| z of ln(last) vs | weighting | PF (w/o top 3) | \$ | Benzinga / NewsWare |
|---|---|---|---|---|
| since the release (the spec) | volume | **3.96 (3.38)** | 28,935 | 4.84 / 3.58 |
| since the release | none | 3.54 (3.00) | 28,980 | 5.46 / 2.86 |
| the last 1,200 wall seconds (11 min before the release + the spike) | volume | **4.15 (3.49)** | 29,204 | 6.73 / 3.21 |
| the last 1,200 wall seconds | none | 2.55 (2.13) | 22,929 | 1.59 / 4.91 |
| the last 1,200 PRESENT bars (FlushFader's z20; hours back on a thin name) | volume | 2.26 (1.89) | 21,089 | 1.78 / 2.80 |
| from the spike top | volume | 3.33 (2.83) | 26,821 | 4.04 / 3.03 |

- **Volume weighting is better** (the user's bet): 3.96 vs 3.54 since the release, 4.15 vs 2.55 over 20 wall minutes.
- **A 20-minute window works only BECAUSE of the weighting**: the quiet pre-release bars carry almost no volume, so the VW
  20-minute z ≈ the release-anchored one (Spearman 0.99, PF 4.15 vs 3.96 — a tie). Unweighted, the pre-release bars count in
  full and it falls to 2.55; FlushFader's 1,200-present-bar window reaches hours back and is the worst (2.26).
- Keep the spec's z: since the release, volume-weighted (it does not depend on how much pre-release tape a name has).

**Decision (user 2026-12-14) — the production news fade WILL carry the BJZZ retail gate, an ABSOLUTE threshold at the FlushFader
level (rshare_1200 ≥ 0.153), not a trailing one**: "we know that the threshold isn't going to go the other way for structural
reasons. Retail loves zero cost commissions so it's more likely that we'll have to raise the threshold than lower it … having
it at the FlushFader level won't hurt us. For now, we won't use the rule while we're still backtesting." Its effect on the spec
(continuous + z ≤ −1.15, causal book), for the record: 2024 0 of 16 pass · 2025 18 of 55 (PF 3.22 pass / 3.65 rejected) ·
2026 33 of 45 = 73 % (PF 4.37 pass / 4.83 rejected); all years 51 pass PF 3.90 vs 67 rejected PF 4.00 — inside the spec the
gate does not separate winners from losers, so at today's levels it costs ≈ a quarter of the trades at an unchanged PF.

### §30y The SPIKE's size and volume — the bigger the spike, the better the fade; its volume says nothing (2026-12-14)

`news_fade_spike.py` → `data/news/fade_spike.md` (causal book; inside the spec = continuous + z ≤ −1.15, 118 fills, PF 3.96):

| inside the spec, tercile | low | mid | high | Benzinga / NewsWare (high) |
|---|---|---|---|---|
| spike_mag (spike high / p_0 − 1): 10-30 % / 30-50 % / ≥ 50 % | 2.43 | 2.75 | **9.80 (6.72), +8.4 % a fill** | 3.92 / 23.08 |
| spike_dv (\$ in minutes 0-1) | 4.13 | 8.67 | 2.60 | 5.16 / 2.05 |
| spike_rvol (spike \$ / prior ADV) | 4.51 | 2.68 | 4.68 | 119 / 2.73 |
| since_rvol (\$ since the release / ADV) | 3.28 | 3.49 | 4.69 | 142 / 2.72 |
| adv (prior-20-day ADV) | **5.23** | 3.03 | 3.73 | (low) 7.99 / 4.13 |

- **Spike magnitude is a clean sizing feature**: monotone inside the spec and the same direction in both eras; even the
  smallest spikes (+10-30 %) fade at PF 2.4. On all fills it is noisier (the ≥ +54 % quintile 0.72 Benzinga / 2.19 NewsWare).
- The spike's VOLUME — absolute, relative to ADV, or since the release — has no shape both eras share. The thinnest names
  (ADV < \$0.28M) are the best tercile in both eras, but every tercile is PF ≥ 3.
- For the sizing pass (parked until the unit cap is raised): spike_mag, with slope300 (§30u) and the within-spec z depth.

**Decision revised (user 2026-12-14, after the split above): no BJZZ retail gate on the news fade** — "I guess we won't be using
the BJZZ rule then." Inside the spec a fixed 0.153 line does not separate winners from losers (PF 3.90 pass / 4.00 rejected).

### §30z The no-news fade with the news spec and the spike's size — no revival (2026-12-14)

User 2026-12-14: "I wonder if the no-news trades could be revived by looking at just the larger spikes?" `pso_spike_size.py` →
`data/news/pr_fill_pso_core/spike_size.md`: §30s's real-fill sims of the no-news core (continuous + retraced, all sessions),
CAUSAL borrow, step-5 s ratchet, IBKR fees, \$5k; z_since at T + 540 and spike_mag (the minute 0-1 high / the previous traded
minute's close − 1) per event.
- The z gate does nothing without news: z ≤ −1.15 424 fills PF 1.04 (0.99) vs z > −1.15 424 fills PF 1.00.
- **Big no-news spikes are the WORST, not the best**: ≥ +50 % 90 fills PF 0.86 (with z: 33 fills PF 0.69); ≥ +100 % 16 fills
  PF 0.57 — the reverse of the news book, where ≥ +50 % was the best tercile (§30y). Without a catalyst a +50 % burst is a
  squeeze or a promotion that keeps going.
- Only +30-50 % with z ≤ −1.15 shows anything (49 fills PF 2.17, 1.67 w/o top 3) — a cell picked out of eight, not a system.
- Most no-news spikes are small (inside z ≤ −1.15 the terciles cut at +13.6 % / +21.9 %; PF 1.10 / 1.55 / 0.85).
The no-news fade stays dead; the news anchor is what makes the spike fade.

## §40 NEWS DROPS — they continue, not bounce: the long is dead, the 30-minute short is a small real setup, the multi-day drift is limits-to-arbitrage again (2026-12-15)

User: "It's time that we look into the drops. Maybe it will turn out to be like with GapFader HV variants where high volume
drops lead to further selling down the line." `scripts/news/news_drop_scan.py` → `data/news/drops/{events,minutes}.parquet`:
both eras (Benzinga 2025-11 →, NewsWare 2023-09 → 2025-11), thin names (< \$20M ADV), pre / RTH, one ticker, first release of
the day; DROP = min 1 s VWAP in minutes 0-1 ≤ −10 % under p_0, ≥ \$300k traded, not a spike (max < +10 %). Signal at release +
540 s (the fade's minute), \$5k-VWAP model from + 545 s. 126,201 releases → **227 drops** (vs ~1,800 spikes; 133 at ≥ \$1). Half
are offerings (115) and warrant deals (22); the rest trials (20), reverse splits (20), FDA (9), acquisitions, earnings.

**§40a Model, gross, ≥ \$1 (133).** The LONG loses at every horizon: +30 min −4.0 % (long PF 0.32), +60 min −4.0 %, 15:59
−2.4 %, next open −6.0 %, +5 days −17.0 % (median −21.9 %). No mirror of the fade: a news drop keeps falling. Short-side PF
(Benzinga / NewsWare): +30 min 3.12 (2.80 / 3.28), next open 1.99, +5 days 4.13 (3.48 / 4.48). Continuous (gap_since < 60,
42): +30 min +6.9 % PF 5.14 (4.96 / 5.21), next open +14.8 % PF 4.66, +5 d +25.4 % PF 6.46. Non-offering drops behave the
same (+30 min PF 2.76). Only clinical-trial drops bounce by the close (17, long PF 1.76 at 15:59).

**§40b Real fills for the 30-minute short** (`news_drop_report.py` → `data/news/pr_fill_drop/report.md`; pr_fill_sim --side
short --types all, cache `data/news/pr_fill_drop`; borrow 24 units, 393 left; causal borrow 58 % of ≥ \$1; SSR at the signal
24 %; exit step30 fb300, IBKR fees, \$5k):

| SSR-aware entry (step 5 s; join touch 60 s under SSR) | fills | \$/yr | per fill | PF (w/o 3) | Benzinga / NewsWare |
|---|---|---|---|---|---|
| all | 68 | 2,857 | +2.68 % | 2.34 (1.78) | 2.95/18 · 2.22/50 |
| continuous (gap < 60) | 26 | 2,174 | +5.33 % | 4.73 (2.75) | 69.4/4 · 4.06/22 |
| offerings + warrant deals | 27 | 834 | +1.97 % | 3.70 (1.47) | |
| everything else | 41 | 2,023 | +3.15 % | 2.11 (1.48) | |
| drop \$ volume ≥ \$1.5M in minutes 0-1 | 16 | ~1,430 | +5.73 % | 5.33 (1.76) | inf/2 · 4.83/14 |
| drop \$ volume ≥ 0.3 × ADV | 31 | ~2,080 | +4.29 % | 3.50 (2.07) | 1.42/4 · 3.95/27 |

(\$ volume < \$600k: PF 1.72, 0.94 without the top 3 — the user's high-volume intuition holds, on small cells.)

**§40c The multi-day drift = §28h again.** Net of ~0.6 % costs and the fee (fee median 11.7 %, p75 73 %), ≥ \$1:

| short from release + 545 s | n | next open: mean · PF | 5th close: mean · PF (B / N) |
|---|---|---|---|
| borrowable | 79 | +3.5 % · 1.43 | +11.6 % · 2.53 (0.95 / 3.53) |
| NOT borrowable | 54 | +8.0 % · 3.17 | +20.9 % · 8.11 |
| borrowable, continuous | 28 | +11.1 % · 2.97 | +17.1 % · 3.35 (0.88 / 4.70) |
| borrowable 2024 / 2025 / 2026 | 17 / 35 / 21 | | 5.77 / 2.65 / **0.91** |

The names nobody can lend fall hardest, and the borrowable part loses in the Benzinga year / 2026. No multi-day drop short
(as §28h: a recent-only failure on the borrowable side is a stop sign, not a sub-book).

**Verdict.** The GapFader HV intuition is right about the direction (high-volume news drops keep selling) but the tradeable
piece is small: the 30-minute short at minute 9, ~21 fills a year, ~\$2.9k a year at \$5k (PF 2.3, both eras ≥ 2.2); the
continuous slice is the cleaner rule (PF 4.7, ~8 a year). It is the fade's mirror in one respect: both short a news name
trading continuously below its since-release VWAP at minute 9.

**§40d LIQUID names (≥ \$20M ADV) and the z long on drops** (user: "What above that level for both systems? … what about the z
score feature? Would maybe buying up when it is over 1.15 turn them into a long?"). `news_drop_scan.py scan spike|drop liquid`
on the labelled \$20-100M and \$100M+ tiers, both eras (106,537 releases) → `data/news/liquid_{spikes,drops}/` — 357 spikes,
218 drops. \$5k-VWAP model, gross, ≥ \$1, entry release + 545 s:

| set | n | +30 min: mean · PF (w/o 3) · B / N | 15:59: mean · PF · B / N |
|---|---|---|---|
| thin spike fade, all (no wave by min 8) | 843 | +4.00 % · 2.69 (2.63) · 3.00 / 2.55 | — |
| thin spike fade, the spec (continuous & z ≤ −1.15) | 175 | +5.78 % · 3.81 (3.47) · 4.93 / 3.38 | — |
| **liquid spike fade, all** | 223 | +1.68 % · 1.85 (1.65) · 1.56 / 2.13 | **+5.23 % · 2.75 (2.47) · 2.38 / 3.11** |
| liquid spike fade, continuous | 78 | +2.88 % · 2.13 (1.69) | +8.30 % · 3.34 (2.67) · 2.76 / 4.03 |
| liquid spike fade, the spec | 19 (all \$20-100M) | +4.43 % · 2.71 (0.98) | +11.3 % · 6.23 (2.92) |
| liquid \$100M+ spike fade, all | 58 | +1.05 % · 1.81 (1.13) | +3.54 % · 2.55 (2.00) |
| thin drop short, all / continuous | 133 / 42 | +4.00 % · 3.12 / +6.90 % · 5.14 | +2.43 % · 1.34 / +8.05 % · 2.16 |
| liquid drop short, all | 195 | +0.80 % · 1.28 (1.14) · 1.16 / 1.39 | +2.61 % · 1.47 |
| liquid drop short, continuous | 32 | −0.85 % · 0.86 | +4.39 % · 1.44 (0.88) |
| thin drop LONG, z ≥ +1.15 | 13 | −3.17 % · 0.19 | +0.61 % · 1.08 |
| liquid drop LONG, z ≥ +1.15 | 17 | +4.13 % · 2.73 (**1.04**) · 1.97 / 3.03 | +1.78 % · 1.20 (0.18) |

- The **z long** does not exist: thin z ≥ +1.15 drops keep falling (PF 0.19); the liquid 17 are three trades (1.04 without them).
- **Liquid drops** barely continue (+0.8 % in 30 min): the drop short is a thin-name effect.
- **Liquid spikes fade slowly**: little in 30 min (+1.7 %), but +5.2 % by the close, PF 2.75, both eras (2.38 / 3.11), ~70 a
  year, in names with cheap borrow and size. ⏭ Real fills with a close exit (needs a cover sim at ~15:5x: pr_fill_sim exits are
  fixed at signal + 30 min).

**§40e The spike fade HELD TO THE CLOSE, real fills, thin and liquid** (user: "These results are amazing. Be sure to test the
thin spike fade short to 15:59 while you're doing this"). `news_fade_close_report.py` → `data/news/fade_close_report.md`.
Entries as before (thin: the §30o-u book, step-5 s maker at release + 540 s; liquid: pr_fill_sim on
`data/news/liquid_spikes/short_events.parquet`, cache `pr_fill_liqfade`, borrow 24 units → 332 left, SSR-aware); close covers
simulated from 15:55:00 (`pr_fill_sim --side long` on `data/news/thin_spikes/close_cover_events.parquet`, cache
`pr_fill_closecover`, life 240 s), the unfilled part at the closing print; MOC = the 1 s VWAP of 16:00:00. Same trades in every
row (entry before 15:55). IBKR fees, \$5k, ~3.2 yrs.

| book | fills | +30 min: \$/yr · PF (w/o 3) | close, MOC: \$/yr · per fill · PF (w/o 3) · worst | MOC B / N | close by year |
|---|---|---|---|---|---|
| thin, the spec (continuous & z ≤ −1.15) | 118 | 9,042 · 3.96 (3.38) | **16,510 · +8.95 % · 3.97 (3.58)** · −5,477 | 5.84 / 3.32 | 2023 1.06 (few) · 2024 45.8 · 2025 2.86 · 2026 5.72 |
| thin, all fades | 550 | 9,612 · 1.32 | 19,936 · +2.32 % · 1.37 · **−36,594** | 1.86 / 1.19 | |
| liquid (≥ \$20M), all fades | 120 | 2,472 · 1.80 (1.46) | **7,349 · +3.92 % · 2.38 (2.09)** · −1,803 | 2.34 / 2.41 | 2024 5.04 · 2025 1.81 · 2026 2.33 |
| liquid, continuous | 43 | 2,121 · 2.85 | 4,798 · +7.14 % · 3.63 (2.84) | 2.07 / 6.14 | |
| liquid \$100M+ | 41 | 144 · 1.16 | 1,845 · +2.88 % · 2.57 (1.74) | 3.63 / 2.09 | |
| liquid \$20-100M | 79 | 2,328 · 2.05 | 5,504 · +4.46 % · 2.33 (1.96) | 2.07 / 2.51 | |

- Holding to the close **nearly doubles the thin spec** at the same PF (per fill +4.9 → +9.0 %), and turns the liquid fade from a
  marginal 30-minute trade into a real one (PF 1.80 → 2.38, both eras ≈ 2.4, every year ≥ 1.8). The liquid fills are all
  premarket spikes (119 of 120).
- The exit order barely matters: MOC ≥ the 15:55 maker ratchet ≥ taking at 15:55 (spread within ~\$1k a year).
- ⚠ The tail: holding all thin fades to the close includes TPST 2023-10-11 (−\$36.6k on \$5k, a ~8× squeeze; z +1.14, not in
  the spec). The spec's worst is PTIX 2025-05-19, −\$5.5k (−110 %). A close-hold needs a stop (⏭ e.g. the offering short's capped
  stop above the spike high).
- **Fix found on the way:** the Benzinga-year 'sw:' sims (§30e) held each LATE-wave event a second time, entered at its wave
  minute (19 duplicated ticker-days); `news_fade_features.py` now drops them. The spec (§30u) is unchanged (none were in it);
  the all-fades 30-minute book goes 570 → 550 fills, PF 1.30 → 1.32.

**§40f The WAVE STOP on the close hold** (user: "If you recall from the previous session, we were testing out record volume stops
with the price up in the last minute" + "whether we should be stopping out at the open … Opens have a lot of volume").
`news_fade_close_stop.py` → `data/news/fade_close_stop.md`: §30h-l's stop (block minutes aligned to the release; shares > ref =
max(minute 0, minute 1) and the minute closes up), watched from the first minute after the entry fill to 15:55; cover from the
stop minute's end + 3 s (pr_fill_sim --side long, cache `pr_fill_closestop`), the unfilled part at the closing print; else MOC.
⚠ First pass was wrong: pr_fill_sim's `t_<rule>` is seconds AFTER THE SIGNAL, not seconds of the day — the watch started at
minute 2 (stopping trades on the spike itself, before the entry). Fixed in both scripts (§40e's numbers did not move).

The OPEN (premarket fades): the 09:30 minute out-trades the spike's busiest minute in 14 % of thin fades (median 0.17×) but in 62 %
of liquid ones (median 1.68×). Variants: skip the block minutes ending in the first ~5 RTH minutes; and skip + require beating
those opening minutes' shares after them.

| close hold (MOC) | none: \$/yr · PF · worst | wave 1.0×: stopped · \$/yr · PF · worst | 1.5× | skip the open | skip + beat the open |
|---|---|---|---|---|---|
| thin spec (118) | 16,510 · 3.97 · −5,477 | 20 · 13,761 · 3.18 · −2,831 | 15,545 · 3.67 · −3,213 | 13,284 · 2.92 | **14,766 · 3.42 · −2,831** (16 stopped) |
| thin, all fades (550) | 19,936 · 1.37 · **−36,594** | 165 · 18,633 · 1.47 · −3,172 | 19,797 · 1.45 | 18,236 · 1.45 | 20,486 · 1.52 · −3,172 |
| liquid, all (120) | **7,349 · 2.38 · −1,803** | 85 · 3,677 · 1.81 · −883 | 5,101 · 2.11 | 4,369 · 1.91 | 4,270 · 1.76 (41 stopped) |
| liquid, continuous (43) | 4,798 · 3.63 · −1,803 | 27 · 1,712 · 1.65 | 2,528 · 1.98 | 2,272 · 1.89 | 2,785 · 2.19 |

- Thin: as in §30l, the stop is a guard, not a profit source — it halves the spec's worst trade (−5.5k → −2.8k) for ~\$1.7k a year
  (skip + beat the open), and on the all-fades book it removes the TPST-type disaster (−36.6k → −3.2k) at no cost.
- Liquid: the stop fires on routine regular-hours volume (71 % of trades at 1.0×) and gives back half the profit; the liquid
  fade's unstopped tail is mild (worst −36 %). No wave stop for liquid names (a price-based guard, if any).

**§40g A simple PRICE stop beats the volume stops** (user: "TPST is such a huge outlier … Maybe if we used a simple price stop 100%
away, it would beat all of these volume based ones for the `Thin, all fades` bucket?"). Same script: the first 1 s VWAP ≥ entry
fill × (1 + X) after the fill, covered from that second (+3 s) by a take ≤ +5 % (honest for a stop; the ratchet's unfilled part
would be marked at the close, which flatters a stop).

| close hold (MOC) | stopped | \$/yr | PF (w/o 3) | worst | B / N |
|---|---|---|---|---|---|
| thin all fades: none | 0 | 19,936 | 1.37 (1.32) | −36,594 | 1.86 / 1.19 |
| … best wave stop (skip + beat the open) | 145 | 20,486 | 1.52 (1.45) | −3,172 | 1.35 / 1.64 |
| … price +30 % | 85 | 16,186 | 1.32 (1.27) | −2,346 | 1.18 / 1.41 |
| … price +50 % | 44 | 21,612 | 1.43 (1.38) | −3,047 | 1.55 / 1.37 |
| … **price +100 %** | **16** | **24,822** | **1.51 (1.46)** | −6,581 | 1.55 / 1.49 |
| thin spec: price +100 % | 1 | 16,637 | 4.06 (3.67) | −5,072 | 5.84 / 3.43 |
| liquid all: price +100 % | 0 | 7,349 | 2.38 | −1,803 | (never fires) |

The +100 % stop acts only on TPST-type squeezes (16 of 550; slippage through the line puts the worst stopped trade at ≈ −130 %)
and keeps everything that comes back; the volume stops cut ~150 trades that mostly recover. **Spec for every fade book: a +100 %
price stop (disaster guard), no wave stop on the close hold.**

**§40h A VOLATILITY stop: z at entry + n** (user: "What if we put the price stop at z score on entry + 2's level?"). The VW sd of
ln 1 s VWAP over the release's first 540 s, frozen at the signal; z(stop) = z(entry fill) + n ⇔ stop = entry × exp(n·sd).
2 sd is +5 / 8 / 12 / 21 / 30 % at the p10 / 25 / 50 / 75 / 90 (so z + 4 ≈ +26 % at the median, ≈ +69 % at p90). Take cover.

| close hold (MOC): \$/yr · PF (w/o 3) · worst · stopped | thin spec (118) | thin all fades (550) | liquid all (120) |
|---|---|---|---|
| none | 16,510 · 3.97 (3.58) · −5,477 | 19,936 · 1.37 · −36,594 | 7,349 · 2.38 (2.09) · −1,803 |
| price +100 % | 16,637 · 4.06 · −5,072 · 1 | **24,822 · 1.51** · −6,581 · 16 | 7,349 · 2.38 · 0 |
| z + 2 | 12,522 · 2.80 · −1,929 · 22 | 14,488 · 1.32 · −4,071 · 162 | 5,681 · 2.18 · −1,006 · 44 |
| z + 3 | 15,492 · 3.60 · −2,670 · 10 | 22,514 · 1.51 · −3,071 · 107 | **7,395 · 2.65 (2.31)** · −1,156 · 27 |
| z + 4 | **16,698 · 4.19 (3.78) · −2,246** · 6 | 21,536 · 1.45 · −4,833 · 81 | 6,925 · 2.40 · −1,135 · 24 |

(per era, z + 4: spec 4.68 / 3.94; thin all 1.31 / 1.56; liquid 2.84 / 2.17. z + 3: liquid 3.02 / 2.45.)
- z + 2 is too tight everywhere (a median 12 % from the entry: normal noise in these names).
- z + 3 / z + 4 keep the money and cut the worst trade far below the +100 % stop's (spec −2.2k vs −5.1k; liquid −1.1k vs
  −1.8k, where +100 % never fires). One rule for every book: **z + 4** (spec PF 3.97 → 4.19, thin all 1.37 → 1.45 with the
  tail at −4.8k, liquid unchanged at 2.40 with −1.1k); z + 3 is a little better for liquid and a little worse for the spec.

**§40i Decisions + the liquid slices with the z + 4 stop** (user 2026-12-15: "we'll use z + 4 as the stop … I don't like the `thin,
all fades` book … Sacrificing so much of the profit factor for a 30% increase in profit isn't worth it. For the liquid book,
should we restrict the trades to the continuous ones?"). Decided: **z + 4 stop on every fade book; the thin book = the spec only.**
Liquid fade, close hold (MOC), take cover at the stop:

| liquid slice | fills | none: \$/yr · PF (w/o 3) | z + 4: stopped · \$/yr · PF (w/o 3) · worst | z + 4 B / N |
|---|---|---|---|---|
| all | 120 | 7,349 · 2.38 (2.09) | 24 · 6,925 · 2.40 (2.09) · −1,135 | 2.84 / 2.17 |
| continuous | 43 | 4,798 · 3.63 (2.84) | 9 · 4,039 · 2.85 (2.19) · −1,135 | 2.48 / 3.11 |
| not continuous | 77 | 2,551 · 1.73 (1.36) | 15 · 2,886 · 2.04 (1.58) · −661 | 3.23 / 1.54 |
| \$20-100M / \$100M+ | 79 / 41 | 5,504 · 2.33 / 1.845 · 2.57 | 4,848 · 2.21 / 2,078 · 3.22 | |
| continuous & z ≤ −1.15 | 9 | 1,747 · 48 | 1,438 · 8.06 | (too few) |

Unlike the thin book (non-spec PF ≈ 1.1), the liquid non-continuous fades hold up with the stop (PF 2.04, both eras > 1.5): a
continuous-only liquid book would give up ~42 % of the money for PF 2.40 → 2.85. Recommendation: keep the liquid book whole.

**§40j The liquid fade's filter: continuity at 120 s, not dollar volume** (user: "Maybe we could relax the continuity filter to
120 … would it be a good idea to replace it with a dollar volume filter?"). Liquid fade, close hold (MOC), z + 4 stop:

| kept | fills | \$/yr | PF (w/o 3) | B / N | dropped: n · \$/yr · PF |
|---|---|---|---|---|---|
| all | 120 | 6,925 | 2.40 (2.09) | 2.84 / 2.17 | — |
| gap_since < 60 | 43 | 4,039 | 2.85 (2.19) | 2.48 / 3.11 | 77 · 2,886 · 2.04 |
| **gap_since < 120** | **62** | **6,558** | **3.77 (3.16)** | **3.83 / 3.73** | 58 · 367 · 1.14 |
| gap_since < 180 | 76 | 7,024 | 3.34 (2.86) | 3.28 / 3.38 | 44 · −99 · 0.95 |
| gap_since < 240 / 300 | 84 / 96 | 6,988 / 6,582 | 3.00 / 2.64 | | |
| \$ volume since release ≥ \$1M / \$2M / \$5M / \$10M | 106 / 96 / 69 / 37 | 7,297 / 6,267 / 5,219 / 3,250 | 2.66 / 2.44 / 2.76 / 3.40 | | dropped PF 0.34 / 2.10 / 1.86 / 2.02 |
| \$ volume since release ≥ 0.05 / 0.1 / 0.2 × ADV | 79 / 40 / 14 | 5,541 / 4,713 / 3,292 | 2.36 / 3.56 / 10.3 | | dropped PF 2.58 / 1.71 / 1.79 |

gap_since < 120 keeps 95 % of the money, lifts PF 2.40 → 3.77, both eras agree, and what it drops is break-even (PF 1.14). Dollar
volume (absolute or × ADV) never separates as cleanly — the trades it drops stay at PF ~2. **Liquid fade spec: gap_since < 120,
held to the close, z + 4 stop.** (120 was the user's a-priori proposal; 180 is nearly as good, so it is not a knife-edge.)

**§40k The thin spec's continuity line — keep 60 s** (user: "Should we relax the continuity filter for the thin spec as well?").
Thin, z ≤ −1.15, close hold (MOC), z + 4:

| kept | fills | \$/yr | PF (w/o 3) | B / N | dropped: n · \$/yr · PF |
|---|---|---|---|---|---|
| no continuity filter | 249 | 17,997 | 2.36 (2.20) | 1.91 / 2.69 | — |
| gap_since < 30 | 72 | 11,801 | 4.34 (3.73) | 6.74 / 3.47 | 177 · 6,196 · 1.64 |
| **gap_since < 60 (the spec)** | 118 | 16,698 | **4.19 (3.78)** | 4.68 / 3.94 | 131 · 1,299 · 1.16 |
| gap_since < 90 | 137 | 18,408 | 3.85 (3.52) | 3.41 / 4.15 | 112 · −412 · 0.94 |
| gap_since < 120 | 159 | 19,212 | 3.53 (3.25) | 3.33 / 3.65 | 90 · −1,216 · 0.78 |
| gap_since < 180 | 191 | 20,240 | 3.31 (3.06) | 2.80 / 3.65 | 58 · −2,244 · 0.49 |
| band [60, 120) alone | 41 | 2,514 | 2.07 | **0.88** / 2.93 | |
| band [120, 180) alone | 32 | 1,028 | 1.86 | **0.87** / 3.60 | |

The 60-120 s band adds \$2.5k a year at PF 2.07, but it LOSES in the Benzinga year (0.88; NewsWare 2.93) — the eras disagree, and
it costs the book PF 4.19 → 3.53. Keep 60 s for thin names. (Thin names trade more sparsely, so the same 120 s line means a
looser filter there than for liquid names.)

**§40l The tiers are a 20-day MEAN — and most of the "liquid" fade is recently-hot thin names** (user: "Is the liquid tier using
a 60d median dollar volume ceiling?"). No: every news tier uses `adv20_prior` = the 20-day MEAN of total daily \$ volume (pre +
RTH + post) over the 20 days before D (pr_tape_report.liquidity()); thin < \$20M, liquid ≥ \$20M with NO ceiling. A mean is
dragged up by one spike day. The 120 liquid fills by their 60-day MEDIAN \$ volume (z + 4, close hold):

| 60-day median | all: n · \$/yr · PF · B / N | gap < 120: n · \$/yr · PF · B / N |
|---|---|---|
| < \$5M | 43 · 5,557 · **4.62** · 2.22 / 7.51 | 29 · 4,596 · 4.49 · 2.70 / 6.36 |
| \$5-20M | 5 · −87 · 0.66 | 2 · −6 · 0.97 |
| \$20-100M | 39 · 261 · 1.11 · 3.50 / 0.37 | 13 · 1,034 · 3.35 · 16.5 / 1.18 |
| ≥ \$100M | 33 · 1,194 · 2.49 · 2.88 / 2.28 | 18 · 935 · 3.12 · 2.88 / 3.33 |

80 % of the liquid book's money comes from names whose MEDIAN day trades < \$5M — thin names whose 20-day mean was inflated by a
recent run. The genuinely liquid fades (median ≥ \$20M) make ~\$1.5-2k a year. ⏭ Re-tier by the 60-day median.

**§40m The fade books RE-TIERED by the 60-day median** (user: "Yes"). `news_fade_retier.py` → `data/news/fade_retier.md`: med60 =
median total daily \$ volume over the 60 days before D (found for 100 %; < 20 days of history for 2 %). Of the old liquid book's
120 fills, 48 are thin by the median (none of the old thin book moves up). Close hold, MOC, z + 4:

| set | fills | \$/yr | PF (w/o 3) | worst | B / N |
|---|---|---|---|---|---|
| **THIN spec** (med60 < \$20M; gap < 60 & z ≤ −1.15) | 126 | 18,093 | **4.33 (3.93)** | −2,246 | 4.55 / 4.20 |
| old thin spec (adv20 mean < \$20M), reference | 118 | 16,698 | 4.19 (3.78) | −2,246 | 4.68 / 3.94 |
| THIN, gap < 120 & z ≤ −1.15 | 170 | 21,018 | 3.69 (3.41) | | 3.29 / 3.94 |
| "HOT thin" (adv20 MEAN ≥ \$20M but med60 < \$20M; heat median 83×), gap < 120, no z | 31 | 4,590 | 4.09 (3.11) | −1,135 | 2.94 / 5.02 |
| THIN spec ∪ hot thin & gap < 120 | 149 | 21,288 | 4.17 (3.85) | −2,246 | 4.20 / 4.14 |
| (control) thin with heat ≥ 3 & gap < 120, not in the spec | 112 | 5,522 | 1.41 | −4,833 | 1.43 / 1.40 |
| LIQUID (med60 ≥ \$20M), all | 72 | 1,455 | 1.46 (1.16) | −782 | 3.29 / 0.79 |
| LIQUID, gap < 120 | 31 | 1,968 | 3.24 (2.15) | −782 | 6.09 / 2.01 (2024 0.64) |

- The thin spec gains 8 trades and a little PF (4.19 → 4.33). Only 8 of the 48 hot names pass the spec's gap < 60 & z ≤ −1.15.
- The hot names fade without the z gate (31 fills, PF 4.09, both eras). It is the ABSOLUTE recent activity (a 20-day mean ≥ \$20M)
  that marks them, not the ratio: other thin names with a mean ≥ 3× their median do only PF 1.41 outside the spec.
- The genuinely liquid fade is small: ~\$2k a year (gap < 120, PF 3.24, 2.15 without the top 3, 2024 loses). The "liquid fade" of
  §40d-j was mostly the hot thin names.

**§40m follow-up — would a 120 s spec let the hot names in?** (user). No, the z gate blocks them: of the 31 hot thin fades (gap <
120), 8 are already in the spec (PF 7.85), 3 more pass at gap 60-120 (PF 16.9), and **20 are blocked by z > −1.15** (z −0.68 …
+1.84; \$2.8k a year, PF 3.21 (2.06), Benzinga 3.03 / NewsWare 3.33). On a hot name a price still at / above the spike's VWAP at
minute 9 does not mark a squeeze — they need their own cell, not a looser spec.

**§40n ONE ruleset, re-checked each minute, ROLLING continuity** (user: "Let's see whether rechecking 6m after the spike lets more
of them in … a single ruleset that handles all of the cases … a 60s or a 120s continuity feature instead"). `news_fade_unified.py`
→ `data/news/fade_unified/report.md`: every spike of both eras and tiers (thin_spikes + liquid_spikes, 1,630 spikes); at k = 6 … 15
minutes after the release: no wave so far, rolling gap60 / gap120 (missing seconds in the last 60 / 120 s), z since the release
≤ −1.15; 3,015 candidates simulated (pr_fill_sim, cache `fade_unified/fill`; borrow +1 unit → 331); entry once per spike at the
first qualifying k ≥ k0; close hold (MOC) + z + 4 (sd frozen at the signal; covers in `fade_unified/cover`). Tiers by the 60-day
median. Selected rows (all: `report.md`):

| rule (all with z ≤ −1.15) | trades | \$/yr | PF (w/o 3) | B / N | thin · hot thin · liquid (PF/n) |
|---|---|---|---|---|---|
| reference: the spec (k = 9, gap_since < 60), thin + hot thin | 129 | 17,236 | 3.92 (3.56) | 3.71 / 4.07 | 4.02/119 · 2.88/10 · — |
| **gap120 < 20, k = 9 only** | 115 | 16,755 | **3.94 (3.57)** | 3.89 / 3.98 | 3.99/105 · 3.23/9 · inf/1 |
| gap60 < 15, k = 9 only | 129 | 17,465 | 3.84 (3.49) | 3.32 / 4.23 | 3.87/119 · 3.23/9 · |
| gap120 < 30, k = 9 only | 137 | 17,940 | 3.66 (3.34) | 2.77 / 4.47 | |
| gap120 < 20, first k in [9, 12] | 169 | 18,090 | 2.53 (2.35) | 2.50 / 2.55 | 2.51/153 · 3.42/11 · 1.65/5 |
| gap120 < 20, first k in [9, 15] | 189 | 18,631 | 2.30 | 2.50 / 2.18 | |
| gap120 < 20, first k in [6, 12] | 299 | 29,206 | 2.11 (2.02) | 1.60 / 2.67 | 2.05/276 · 4.43/17 · 1.85/6 |
| gap60 < 10, first k in [6, 12] | 292 | 30,008 | 2.23 (2.13) | 1.76 / 2.72 | |

- **Rolling continuity replaces the anchored one at no cost**: gap120 < 20 at minute 9 = the spec (PF 3.94 vs 3.92) and its rate
  means the same at any check time.
- **Re-checking dilutes it on the close hold**: the entries after minute 9 add ~\$1.3k a year at PF ~1.3 ([9, 12]: 3.94 → 2.53);
  starting at minute 6 adds ~\$12k a year but at PF ~1.6 for the added trades (2.11 overall, Benzinga year 1.60). (On §30w's
  30-minute exit the re-checks cost far less — a later fade has less of the day left to give.)
- **It does not let the hot names in**: re-checking adds a handful (9 → 11-19), the rest never reach z ≤ −1.15. One ruleset for
  every case would need the z gate waived for hot names (= the §40m hot cell).

**§40o The re-check WINDOW: 5-9 / 6-9 vs 6-12** (user: "I am leaning towards [6-12] because 12k extra is a lot of profit despite the
lower PF. What if we restricted it to 6-9 or 5-9?"). k = 5 added (359 candidates, caches `fade_unified/fill_k5`, `cover_k5`; borrow
+4 units → 327). Close hold + z + 4, first qualifying minute in the window:

| window (gap120 < 20 & z ≤ −1.15) | trades | \$/yr | PF (w/o 3) | worst | B / N | entry minutes |
|---|---|---|---|---|---|---|
| 9 only | 115 | 16,755 | 3.94 (3.57) | −1,980 | 3.89 / 3.98 | |
| 7-9 | 216 | 24,034 | 2.55 (2.40) | −3,316 | 2.43 / 2.65 | 144 / 45 / 27 |
| 6-9 | 272 | 28,418 | 2.28 (2.17) | −3,961 | 1.64 / 3.01 | 165 / 50 / 35 / 22 |
| **5-9** | **332** | **32,416** | **2.15 (2.06)** | −3,748 | **2.03 / 2.24** | 166 / 78 / 41 / 30 / 17 |
| 6-12 | 299 | 29,206 | 2.11 (2.02) | −3,961 | 1.60 / 2.67 | |
| 5-12 | 357 | 32,772 | 2.02 (1.94) | −3,748 | 1.90 / 2.11 | |
| (gap60 < 10) 6-9 / 5-9 | 261 / 320 | 29,503 / 32,509 | 2.48 / 2.20 | | 1.86 / 3.14 · 2.09 / 2.29 | |

- Minutes 10-12 add nothing (6-9 ≈ 6-12 in money, PF 2.28 vs 2.11): ending at 9 is free.
- 5-9 adds ~\$4k a year over 6-9 at the same ~PF 2, and is the most era-balanced window (2.03 / 2.24; 6-9's Benzinga year 1.64).
- The hot thin names enter more often from minute 5 (18 trades, PF 5.28).

**§40p Earlier windows (2-9 / 3-9 / 4-9) and an SSR fix** (user: "How would x-9 do where x is in {2,3,4}?"; "Is this lookahead?").
k = 2-4 added (915 candidates; caches `fade_unified/fill_k234`, `cover_k234`; borrow +6 units → 321).
- **No lookahead in the wave rule** (both books only look at minutes 4 … k − 1). But tracing the 4 hot trades the 5-9 book had
  and the minute-9 liquid book did not (QUCY, IMCC) showed the unified book used the step ratchet on EVERY entry, ignoring Rule
  201: 22 % of the candidates are under SSR at the signal (almost all carried from the previous day), where a short may not sell
  at the bid. Fixed: `pr_ssr_state.py` on the candidates (`fade_unified/ssr.parquet`), `join touch 60 s` under SSR, the z + 4 stop
  recomputed from that entry. (The §30-§40 thin books were step-everywhere too — the §40n-o numbers are superseded by these.)

| window (gap120 < 20 & z ≤ −1.15), SSR-aware | trades | \$/yr | PF (w/o 3) | worst | B / N |
|---|---|---|---|---|---|
| 9 only | 111 | 16,692 | 4.23 (3.81) | −1,980 | 4.89 / 3.91 |
| 7-9 | 212 | 24,280 | 2.64 (2.49) | −3,316 | 2.52 / 2.74 |
| 6-9 | 268 | 28,526 | 2.37 (2.25) | −3,518 | 1.76 / 3.06 |
| **5-9** | **330** | **33,197** | **2.20 (2.11)** | −4,091 | **2.03 / 2.34** |
| 4-9 | 393 | 32,766 | 1.89 (1.82) | −4,251 | 1.62 / 2.10 |
| 3-9 | 476 | 38,777 | 1.85 (1.79) | −3,786 | 1.55 / 2.10 |
| 2-9 | 513 | 38,890 | 1.75 (1.70) | −3,627 | 1.47 / 2.00 |
| (old, step ignoring SSR) 9 only / 5-9 | 115 / 332 | 16,755 / 32,416 | 3.94 / 2.15 | | |

Minute 4 adds 63 trades and no money; minute 3 adds ~\$6k a year at PF ~1.6 with the Benzinga year sliding to 1.55; minute 2 adds
nothing. The SSR-legal entry helps a little (9 only 3.94 → 4.23). 5-9 stays the widest window that holds in both eras.

**§40q Enter EVERY continuous spike at minute 3, no z** (user: "What if we entered all the trades on minute 3 (as long as they are
continuous) without waiting for the z score to go below -1.15?"). 1,352 more minute-3 candidates simulated (cache
`fade_unified/fill_k3all`, covers `cover_k3all`; borrow 61 units → 260 left; SSR-aware). Close hold + z + 4:

| minute 3 only | trades | \$/yr | per fill | PF (w/o 3) | worst | B / N |
|---|---|---|---|---|---|---|
| **gap120 < 20, any z** | **936** | **70,544** | +4.82 % | **1.56 (1.53)** | −6,084 | 1.56 / 1.56 |
| gap120 < 10, any z | 860 | 70,553 | +5.25 % | 1.60 (1.57) | −6,084 | 1.61 / 1.59 |
| gap60 < 5, any z | 850 | 72,070 | +5.43 % | 1.61 (1.58) | −6,084 | 1.65 / 1.59 |
| gap120 < 20, z ≤ 0 / z > 0 | 516 / 420 | 34,654 / 35,890 | | 1.58 / 1.55 | | |
| gap120 < 20, z ≤ −1.15 | 185 | 8,570 | +2.96 % | 1.45 | | 1.10 / 1.85 |
| ref: 5-9 with z ≤ −1.15 | 330 | 33,197 | +6.44 % | 2.20 (2.11) | −4,091 | 2.03 / 2.34 |
| ref: minute 9 only with z ≤ −1.15 | 111 | 16,692 | +9.62 % | 4.23 (3.81) | −1,980 | 4.89 / 3.91 |

- At minute 3 the z score carries no information (z ≤ 0 vs > 0: 1.58 vs 1.55); continuity alone is the rule.
- Minute 3 / any z by year: 2023 (15) 2.71 · 2024 (168) **1.30** · 2025 (397) 1.66 · 2026 (356) 1.55; 99 % premarket; 27 % stopped;
  ~290 trades a year on 477 days, peak concurrent positions median 1 / p90 3 / max 7 (≤ \$35k at \$5k).
- It already contains the 5-9 book's spikes: "minute 3, else 5-9 with z" adds 6 trades (−\$271 a year).
- The trade-off: twice the money of 5-9 (\$70.5k vs \$33.2k a year) at PF 1.56 vs 2.20, ~3× the trades; equally consistent in both eras.

**§40r DECISION + the ADD-ON** (user 2026-12-15: "We'll go with [minute 3, gap60 < 5, any z]. I like optimizing for profit because
the higher sample size also makes it a lot less likely that this is overfit … Would it be worth adding to the trade once z goes
below -1.15?"). **The fade = short at release + 180 s if gap60 < 5 (no z), close hold, z + 4 stop, SSR-aware entry** — 850 trades,
\$72.1k a year, PF 1.61 (1.58), +5.43 % a trade. A second \$5k leg on the same spike at the first later check with z ≤ −1.15 (each leg
its own z + 4 stop, covered at the close):

| add-on leg | adds | add \$/yr | add per trade | add PF (w/o 3) | add B / N | book \$/yr | book PF | per \$5k unit |
|---|---|---|---|---|---|---|---|---|
| first k in 4-9, z ≤ −1.15 | 400 | 32,163 | +5.15 % | 1.87 (1.80) | 1.63 / 2.06 | 104,233 | 1.67 | +5.34 % |
| first k in 4-9, z ≤ −1.15 & gap60 < 5 | 328 | 31,565 | +6.16 % | 2.01 (1.93) | 1.74 / 2.23 | 103,635 | 1.69 | +5.63 % |
| **first k in 5-9, z ≤ −1.15 & gap60 < 5** | **270** | **33,080** | **+7.84 %** | **2.56 (2.44)** | **2.43 / 2.66** | **105,150** | **1.75** | **+6.01 %** |
| first k in 4-12, same | 357 | 31,470 | +5.64 % | 1.88 | 1.61 / 2.11 | 103,540 | 1.67 | |
| first k in 4-9, z ≤ −2 | 112 | 6,848 | +3.91 % | 1.68 | 1.30 / 2.29 | 78,919 | 1.62 | |

- The add-on raises both the money (+\$33k a year) and the per-unit expectancy (+5.43 → +6.01 %); start it at minute 5 (minute 4
  adds are weak, as in §40p) and require continuity at the add.
- Inside the trade: the minute-3 legs of spikes that later qualify for the add have PF 5.25 (+15.5 %); the 522 that never do,
  PF 0.93 (−0.87 %) — NOT a usable entry filter (it is the future of the trade), but it points at a time exit: ⏭ cover the
  minute-3 leg at minute 9-10 if no add has triggered.

**§40s Time exit and adds ABOVE the entry — neither** (user: "Yes [test the time exit]. Also I wonder if entries 1-3 standard
deviations above the 3m mark work better?"). `news_fade_adds.py` → `data/news/fade_unified/adds_report.md` (adds simulated in
`fade_unified/fill_adds`, covers `cover_adds`; SSR-aware; each add its own stop at its entry × exp(4 · sd3), close hold).
- **Time exit: no.** The 580 minute-3 legs that never get the z add total −\$3.4k a year, but that mixes the 74 stopped before
  minute 9 (−\$29.6k) with the 506 still open at minute 9, which make **+\$26.3k a year held to the close**. Covering those at
  release + 540 / 600 s turns them into −\$6.8k / +\$1.3k (maker) — the book falls from \$72.1k to \$39-41k a year.
- **Adds above the entry: worse than the z add.**

| add (a second \$5k leg) | adds | add \$/yr | add per trade | add PF (w/o 3) | add worst | B / N | book \$/yr | book PF | per unit |
|---|---|---|---|---|---|---|---|---|---|
| **§40r z add (k 5-9, z ≤ −1.15, gap60 < 5)** | 270 | 33,080 | **+7.84 %** | **2.56 (2.44)** | −3,316 | 2.43 / 2.66 | 105,150 | **1.75** | **+6.01 %** |
| entry + 1 sd | 550 | 36,244 | +4.22 % | 1.43 (1.39) | −6,171 | 1.44 / 1.43 | 108,314 | 1.54 | +4.95 % |
| entry + 2 sd | 393 | 18,077 | +2.94 % | 1.27 | −7,808 | 1.26 / 1.28 | 90,148 | 1.49 | +4.64 % |
| entry + 3 sd | 280 | 2,894 | +0.66 % | 1.05 | −7,498 | 1.11 / 1.02 | 74,964 | 1.44 | +4.25 % |

Selling higher into a spike that is still rising gets worse the further it has run (a rise of 3 sd after the minute-3 entry is
usually a squeeze in progress); adding as the fade confirms (z falls) is the better add. **Spec: minute-3 entry + the z add, no
time exit.**

**§40s follow-ups** (user: "How many of these adds are below the first entry?" / "How often does the add get stopped out without the
original entry?"). Of the 270 z adds, **260 (96 %) fill below the minute-3 fill** (median −9.6 %, IQR −14.5 … −5.4 %): the add is a
pyramid onto a short already ~10 % in profit (those spikes' minute-3 legs: PF 7.81). Stops: neither leg stopped 229; both 27 (add
−\$10.5k / base −\$9.4k a year); **add stopped while the first leg held: 12 (4 %)** — add −\$5.5k a year (−29 % each), their first legs
+\$3.1k (+16 %). The add's own z + 4 level sits below the first leg's in 84 % (median −7 %: lower entry, and a smaller sd later).
Sharing the first leg's stop instead: adds \$35.8k a year, PF 2.79 (2.66), worst −\$5.4k (vs \$33.1k, 2.56, −\$3.3k); Benzinga 3.41 /
NewsWare 2.47 (vs 2.43 / 2.66) — a 12-trade difference, within noise; one stop for the whole position is the simpler order.

**§40t THE NEWS FADE SPEC (user 2026-12-15: "We'll let it keep its own stop").** Every labelled single-ticker news release, pre / RTH,
any liquidity tier (§40m: tiers by the 60-day median no longer split the book):
1. SPIKE: the max 1 s VWAP over minutes 0-1 after the release ≥ +10 % over p_0, ≥ \$300k traded in minutes 0-1.
2. ENTRY: at release + 180 s, if gap60 < 5 (fewer than 5 of the last 60 s without a trade) — no z, no wave check; \$5k short,
   SSR-aware (step 5 s maker ratchet; `join touch 60 s` under Rule 201), price ≥ \$1, borrowable at the snapshot before the signal.
3. ADD: a second \$5k short at the first k = 5 … 9 (release + 60k s) with no wave so far (no block minute 4 … k − 1 out-trading
   max(minute 0, 1) and closing up), gap60 < 5 and VW z (ln last vs ln 1 s VWAP since the release) ≤ −1.15.
4. STOP: each leg its own — cover (take ≤ +5 %) when a 1 s VWAP ≥ that leg's entry × exp(4 · sd), sd = the VW sd of ln 1 s VWAP
   since the release, frozen at that leg's signal.
5. EXIT: the close (MOC); no time exit.
Real fills, IBKR fees, \$5k a leg, 2023-09 → 2026-11: 850 first legs + 270 adds, ~\$105k a year, PF 1.75, +6.0 % per \$5k unit, both
eras (first leg 1.65 / 1.59; add 2.43 / 2.66); peak concurrent first legs p90 3, max 7.

**§40u SSR and the step ratchet — the swap was unnecessary** (user: "The way the OMS ratchet maker orders work is that they always place
the trade above the bid for shorts … How have you been executing them in these backtests?"). pr_fill_sim's short `step` rule IS the
OMS rule on the mirrored book (flushfader_entry_sim.run(), mode NBBO_STEP): it joins the ask and steps one tick below min(our price,
the ask), never below bid + 1 tick — priced above the national best bid at every (re)placement, so Rule 201-compliant; a resting
order that the market later trades into may still execute (an order properly priced above the NBB when displayed). The sim counts
such fills as TAKEN (12-28 % of the step-ratchet short shares) and charges taker fees on them — conservative. The only non-compliant
case is a re-price that lands (0.216 s latency) after the bid has risen to it — rare. The §40e / §40p-t swap to `join touch 60 s`
under SSR was therefore not needed. The §40t spec with the OMS step ratchet on EVERY entry: first legs 871, \$71.3k a year, PF 1.58
(B 1.59 / N 1.57); adds 274, \$31.7k, PF 2.40 (2.43 / 2.38); **book \$102.9k a year, PF 1.70, +5.75 % per unit** (vs the swap's
\$105.2k, 1.75: the swap's slightly better number is selection — the join order skips some fills). Spec: the step ratchet always.

**§40v The DROP short on the fade's final machinery — no juice** (user: "we changed … to 60d median … entering at the end of minute 3
instead of minute 9 … We might be able to squeeze more juice out of the drops. We should also test shorting 1.15 stds above the 3m
mark"). `news_drop_unified.py` → `data/news/drop_unified/report.md`: thin + liquid drops (445), all tiers; borrow 49 units → 211
left; OMS step ratchet; each leg its own z + 4 stop; close hold (MOC).

| drop short | trades | \$/yr | per fill | PF (w/o 3) | B / N |
|---|---|---|---|---|---|
| M3: minute 3 if gap60 < 5, close hold | 43 | 2,112 | +3.14 % | 1.39 (**0.91**) | **0.28** / 2.05 |
| M3, exit +30 min instead | 43 | −307 | −0.46 % | 0.94 | 0.66 / 0.99 |
| ZADD on M3 (k 5-9, z ≤ −1.15) | 13 | 878 | +4.32 % | 1.51 (0.41) | |
| BOUNCE entry (first 1 s VWAP ≥ p3 × exp(1.15 sd3) after minute 3) | 125 | −914 | −0.47 % | 0.92 (0.74) | 0.88 / 0.94 |
| BOUNCE as an add on M3 | 26 | −175 | −0.43 % | 0.95 | |
| BOUNCE entry, exit +30 min | 125 | −2,102 | −1.08 % | 0.73 | 0.83 / 0.68 |
| (§40b reference: thin drops, minute 9, exit +30 min) | 68 | 2,857 | +2.68 % | 2.34 (1.78) | 2.95 / 2.22 |

Only 93 of 445 drops trade continuously at minute 3 (spikes: ~half), and those lose in the Benzinga year; shorting the bounce 1.15 sd
above the minute-3 price loses at both exits (a bounce in a news drop is buyers arriving, not a sell signal). The minute-3 / close-hold
machinery that made the spike fade does not transfer to drops; the best drop short stays §40b's (minute 9, 30-minute exit, ~\$2.9k a
year) — a small satellite at most.

**§40w The drop short at MINUTE 9 under the current rules** (user: "Would entering on minute 9 still be profitable with the current
rules?"). `news_drop_unified.py events9` (348 drops at release + 540 s; caches `drop_unified/fill9`, `cover9`; borrow 18 units → 193):

| drop short at minute 9 (all tiers, step ratchet) | trades | \$/yr | per fill | PF (w/o 3) | B / N | thin (60-day median) · liquid |
|---|---|---|---|---|---|---|
| all, close hold + z + 4 | 204 | 2,844 | +0.89 % | 1.16 (1.03) | 0.72 / 1.51 | 1.24/98 · 1.06/106 |
| gap60 < 5, close hold | 37 | 934 | +1.62 % | 1.15 (0.77) | 0.18 / 1.63 | |
| **all, exit +30 min** | 204 | **4,628** | +1.45 % | **1.76 (1.53)** | 1.18 / 2.18 | **2.27/98 (\$4.0k)** · 1.21/106 (\$0.6k) |
| gap60 < 5, exit +30 min | 37 | 2,470 | +4.27 % | 2.66 (1.81) | 8.76 / 2.29 | 2.85/27 · 2.19/10 |

The close hold that made the spike fade ruins the drop short (PF 1.16, the Benzinga year 0.72): a drop's continuation is spent in the
first ~40 minutes. With the 30-minute exit the minute-9 drop short still works, carried by the THIN names (by the 60-day median: 98
trades, \$4.0k a year, PF 2.27); liquid drops are flat. ≈ §40b, a little larger with the median tiers. A small satellite.

**§40x Why minute 3 and minute 9 differ for drops, and the minute 3 → 9 long** (user: "Why is there such a difference between the 3m
and 9m entries? Would buying at the 3m mark and exiting at the 9m one be profitable?"). Gross \$5k-VWAP model, 330 drops ≥ \$1 (thin +
liquid). Like for like the two entries are close — the real-fill tables differed in their FILTER (M3 = continuous only) and EXIT:

| short, exit +30 min after the entry | n | from minute 3: mean · PF | from minute 9: mean · PF |
|---|---|---|---|
| all drops | 330 | +1.69 % · 1.39 | +1.73 % · 1.53 |
| continuous at minute 3 | 85 | +2.13 % · 1.33 | **+4.87 % · 2.90** |
| not continuous at minute 3 | 245 | +1.54 % · 1.42 | +0.46 % · 1.13 |

The drops still trading continuously at minute 3 chop for the next six minutes (they are the ones still being fought over) and
resume falling after minute 9. LONG minute 3 → 9 (gross): all 324, mean −0.16 %, PF 0.95; continuous 85, mean +1.85 % but median
−1.28 %, PF 1.42 (a few big bounces; B 1.10 / N 1.61); not continuous 239, PF 0.73. After ~1 % of costs, not a trade.

**§40y The 10-minute RANGE at the minute-9 drop entry — the best shorts have NOT bounced** (user: "Let's calculate the 10m range for
the 9m mark entries. I am curious if the best trades are those which bounced by the time the entry happens"). pos = (entry price −
low) / (high − low) over (release − 60 s, release + 540 s]; bounce = price / that low − 1 (median range 24 %, median bounce 7.2 %).
Minute-9 drop short, real fills, exit +30 min (close hold in brackets):

| pos at the entry | n | \$/yr | per fill | PF | thin (60-day median): n · PF |
|---|---|---|---|---|---|
| 0-0.10 (at the low) | 40 | 1,335 | +2.14 % | 2.09 (close 1.36) | 17 · 4.23 |
| 0.10-0.25 | 45 | 2,518 | +3.58 % | 3.54 (1.25) | 20 · 5.62 |
| 0.25-0.50 | 62 | −132 | −0.14 % | 0.93 (1.14) | 30 · 1.23 |
| 0.50-1 (recovered) | 57 | 907 | +1.02 % | 1.49 (1.02) | 31 · 1.40 |

- pos ≤ 0.25: 85 fills, \$3.9k a year, PF 2.74 (2.11), B 2.18 / N 3.08, every year > 1.5; pos > 0.25: 119 fills, \$0.8k, PF 1.20
  (Benzinga 0.68, 2026 0.58).
- **thin & pos ≤ 0.25: 37 fills, \$3.3k a year, +5.64 %, PF 4.89 (3.22)**, B 9.14 / N 4.48; liquid & pos ≤ 0.25: PF 1.43 (0.83).
- The bounce in % says little (PF 1.6-2.1 in every band); it is the position in the range that separates. The opposite of the
  hypothesis: a drop still pinned near its low at minute 9 keeps falling; one that has bounced is being bought. (Bucket edges
  chosen on this table; small cells.)

**§40z The EFFICIENCY RATIO at the minute-9 drop entry — the same story, about as strong as the range position** (user: "Let's
calculate the efficiency ratio as well"). Signed Kaufman ER = (last − first close) / Σ |Δ close| (< 0 = an efficient move down) on
10 s or 1 min closes, over the whole drop (release → minute 9) or after it (minutes 2 → 9). Minute-9 drop short, exit +30 min:

| ER after the drop, 1-min closes | n | \$/yr | per fill | PF | thin: n · PF | median pos |
|---|---|---|---|---|---|---|
| ≤ −0.3 (grinding lower) | 71 | 3,248 | +2.93 % | 2.71 | 34 · 3.48 | 0.10 |
| −0.3 … −0.1 | 14 | −78 | −0.36 % | 0.82 | | 0.30 |
| −0.1 … 0.1 | 35 | 309 | +0.57 % | 1.27 | | 0.34 |
| 0.1 … 0.3 | 24 | 1,715 | +4.57 % | 7.33 (noise: a few winners) | | 0.36 |
| > 0.3 (an efficient bounce) | 59 | −584 | −0.63 % | 0.75 | 26 · 0.76 | 0.60 |

Spearman with the trade's P&L: ER after the drop (1 min) −0.19, range position −0.12, ER after the drop (10 s) −0.13, ER over the
whole drop −0.09. ER and the range position are largely the same information (Spearman 0.77 between them). An efficient grind lower
after the drop marks the good shorts (as pos ≤ 0.25 did: PF 2.71 vs 2.74); an efficient bounce marks the bad ones. The 10 s ER and
the whole-drop ER (dominated by the drop itself) separate less.

**§40z follow-up — the ER on 30 s VWAP slots and 30-bar slots** (user: "In FlushFader we use the 30 bar VWAPs rather than 10s closes
… let's try repeating this with 30s vwaps instead … we could try [30-bar slots] as well"). Spearman with the P&L: 30 s slots after
the drop −0.14, whole drop −0.10; 30 present-bar slots after the drop −0.05 (only 158 of 204 have ≥ 3 slots), whole drop −0.14
(vs 1-min closes after the drop −0.19). Buckets (exit +30 min): 30 s after the drop ≤ −0.3 PF 1.76 (B 1.22 / N 2.29), −0.3 … 0.3 all
1.9-2.4, > 0.3 PF 1.15 (B 3.30 / N 0.90); 30-bar whole drop ≤ −0.3 PF 2.73 but B 1.03 / N 4.94. The smoothing does not sharpen it —
only the 1-minute ER after the drop keeps both eras on the same side (≤ −0.3: B 2.46 / N 2.86; > 0.3: 0.61 / 0.85), as does the range
position (pos ≤ 0.25: 2.18 / 3.08). With ~200 trades these trend measures are weak; the range position is the simplest to use.

**§40aa Earlier bottom-of-range entries for the drop short — minute 9 stays best** (user: "Would entering earlier than 9 minutes be
better, as long as the price is at the bottom of the range?"). `news_drop_unified.py eventspk`: at k = 3 … 9, pos ≤ 0.25 over (release
− 60 s, release + 60k] (1,256 events from 248 drops; cache `drop_unified/fillpk`; no new borrow); enter once at the first qualifying k;
exit +30 min; real fills.

| first k with pos ≤ 0.25 | trades | \$/yr | per | PF (w/o 3) | B / N | thin (60-day median): n · \$/yr · PF | liquid PF |
|---|---|---|---|---|---|---|---|
| **9 only** | 85 | 3,853 | +2.90 % | **2.74 (2.11)** | 2.18 / 3.08 | 37 · 3,262 · **4.89** | 1.43 |
| 8-9 | 101 | 3,406 | +2.16 % | 2.34 | 1.14 / 4.88 | 43 · 2,812 · 3.67 | 1.40 |
| 7-9 | 114 | 3,333 | +1.87 % | 2.00 | 1.22 / 3.21 | 50 · 2,799 · 3.20 | 1.26 |
| 6-9 | 119 | 2,096 | +1.13 % | 1.50 | 0.92 / 2.24 | 51 · 1,888 · 1.96 | 1.09 |
| 5-9 | 125 | 4,032 | +2.06 % | 1.87 | 1.58 / 2.13 | 55 · 3,677 · 2.88 | 1.13 |
| 4-9 | 136 | 4,440 | +2.09 % | 1.87 | 1.55 / 2.21 | 60 · 4,368 · 3.34 | 1.02 |
| 3-9 | 148 | 2,192 | +0.95 % | 1.30 | 1.13 / 1.47 | 64 · 3,359 · 2.36 | 0.76 |
| single minute 3 / 5 / 6 / 7 | 111 / 101 / 98 / 93 | 1,408 / 3,941 / 1,188 / 1,853 | | 1.23 / 2.07 / 1.31 / 1.60 | | | |

Earlier entries add trades but not money, and the single minutes jump around (5 good, 6 bad) — noise on ~100 trades. Liquid drops are
flat at every minute. **Drop satellite: thin names (60-day median < \$20M), minute 9, pos ≤ 0.25, exit +30 min** — 37 trades in 3.2
years, ~\$3.3k a year, PF 4.89 (3.22).

**§40ab Later bottom-of-range entries, minutes 10-15** (user: "Let's try some of the later minutes as well, from 10 to 15").
`news_drop_unified.py eventspk2` (991 events from 200 drops; cache `drop_unified/fillpk2`); pos ≤ 0.25, exit +30 min, real fills:

| entry | trades | \$/yr | PF (w/o 3) | B / N | thin: n · \$/yr · PF (w/o 3) · B / N | liquid PF |
|---|---|---|---|---|---|---|
| minute 9 | 85 | 3,853 | 2.74 (2.11) | 2.18 / 3.08 | 37 · 3,262 · 4.89 (3.22) · 9.14 / 4.48 | 1.43 |
| minute 10 / 11 / 12 | 86 / 90 / 83 | 1,703 / 1,990 / 1,687 | 1.58 / 1.61 / 1.60 | 1.41 / 1.14 / 0.94 (B) | PF 2.10 / 1.68 / 2.50 | 1.17 / 1.53 / 0.95 |
| minute 13 / 14 / 15 | 92 / 92 / 83 | 1,552 / 1,443 / 2,099 | 1.43 / 1.48 / 1.85 | 0.77 / 0.96 / 0.98 (B) | PF 2.06 / 2.02 / 2.75; Benzinga 0.49 / 0.43 / 0.40 | ~1 |
| first k in 9-12 | 109 | 4,121 | 2.51 (2.00) | 1.58 / 3.27 | 47 · 3,702 · 4.78 (3.35) · 3.50 / 5.14 | 1.24 |
| first k in 9-15 | 120 | 3,797 | 2.12 (1.71) | 1.07 / 3.33 | 53 · 3,762 · 4.23 (3.03) · 2.20 / 5.06 | 1.02 |
| first k in 10-15 | 117 | 1,859 | 1.45 | 0.75 / 2.15 | 51 · 2,158 · 2.25 · 0.97 / 2.59 | 0.87 |

Minute 9 is the peak; from minute 12 on the Benzinga year loses (thin names worst). Re-checking through minute 12 adds ~\$0.4k a year for
thin names at the same PF (4.78, both eras > 3.5) — the only extension worth considering. Drop satellite: thin, pos ≤ 0.25, minute 9
(or first k in 9-12), exit +30 min.

**§40ab follow-up — continuity of the minute-9 drop shorts** (user: "how many of these trades are continuous?"). Of the 85 minute-9
pos ≤ 0.25 fills only **15 (18 %) are continuous** (gap60 < 5); median gap60 = 31 of 60 s (p25 12, p75 47) — the drops go quiet
by minute 9. Exit +30 min: continuous 15 fills, +7.05 %, PF 4.69 (thin 9: +10.25 %, PF 11.8); gap60 5-20: 17, +2.35 %, PF 2.20;
gap60 ≥ 20: 53, +1.90 %, PF 2.26 (B 3.23 / N 1.88). The continuous ones are the best per trade but too few to require; the quiet
ones still pay.

**§40ac The drop windows with a CONTINUITY GATE** (user: "How many trades in [4-9] are continuous? … repeat this test with a
continuity gate"). gap60 at each entry's own minute (the bottom-of-range book saved as `data/news/drop_unified/pk_book.parquet`).
Without the gate only 15-26 of each window's 85-160 trades are continuous (4-9: 23 of 136). With the gate (pos ≤ 0.25 AND gap60 < 5
at the same minute), exit +30 min:

| window, gated | trades | \$/yr | per | PF (w/o 3) | B / N | thin: n · PF (w/o 3) |
|---|---|---|---|---|---|---|
| 9 only | 15 | 1,652 | +7.05 % | 4.69 (1.88) | inf / 3.74 | 9 · 11.8 (2.77) |
| 9-12 | 20 | 2,080 | +6.66 % | 3.84 (2.12) | inf / 3.26 | 14 · 5.47 (2.59) |
| 3 only | 17 | 1,636 | +6.16 % | 3.90 (1.38) | 5.14 / 3.75 | 11 · 2.57 (0.58) |
| 4-9 | 33 | 1,328 | +2.58 % | 1.71 (**0.89**) | 0.89 / 2.68 | 20 · 2.73 (1.10) |
| 5-9 / 3-9 / 3-15 | 27 / 35 / 41 | 554 / 1,528 / 1,557 | | 1.27 / 1.74 / 1.64 (all < 1 w/o 3) | | |

The gate leaves 15-41 trades in 3.2 years and every gated window rests on its top three trades (PF without them 0.6-2.1). For drops
continuity is not a usable gate; the ungated thin pos ≤ 0.25 rule (minute 9, or first k in 9-12) stays the drop satellite.

**§40ad DECISION — no drop short (user 2026-12-15: "No, we won't trade this. It's simply too thin to bother with. We cannot know if
these setups really are good or noise due to the low sample size. Furthermore, continuity is something that we need to scale these
trades with real money. We'll pass on the drops.").** The news book keeps the spike fade (§40t-u) and drops every drop variant
(§40-40c, §40v-ac).

## §41 Three checks before the live build (user 2026-12-15: "Let's do the 3 research checks first")

**§41a The HOLD RULE for the other news shorts.** `news_hold_rule.py` → `data/news/hold_rule.md`: each book's own entries and fees,
both eras; entries before 15:30 only (after-hours releases cannot be held to the same day's close) and the same trades in every row;
the close = the closing print; stops walked on the 1 s tape to 15:59 (cover at the next bar × 1.01). \$/yr at \$5k.

| book (pre / RTH entries) | +30 min: per · PF · B / N \$/yr | close, no stop | close + own stop | close + 100 % stop |
|---|---|---|---|---|
| reverse split (345) | +3.96 % · 4.12 · 26.1k / 19.2k | **+6.29 % · 4.92 · 42.9k / 29.8k** | +5.99 % · 4.14 | +6.02 % · 4.21 |
| deep-discount offering (77) | **+7.14 % · 2.98 · 12.5k / 6.8k** | +4.57 % · 1.61 (worst −10.3k) | +6.73 % · 2.33 · 9.1k / 7.7k | +5.96 % · 1.98 |
| guidance lowered (205 of 446; the rest are after hours) | +1.21 % · 2.00 · 5.5k / 3.1k | +1.58 % · 1.71 · 7.5k / 4.0k | (no own stop) | same |

(+60 / +120 min, model exits: RS PF 3.81 / 3.84; offering 2.42 / 2.24; guidance 1.69 / 1.79.)
- **Reverse split: hold to the close** — +60 % money, PF 4.12 → 4.92, both eras; its own +40 % stop now costs a little (4.92 → 4.14).
  ⚠ RS is margin-bound (sub-\$1 names): a position held all day ties its margin all day — fewer concurrent RS trades.
- **Deep-discount offering: 30 minutes, not the close** (the OMS holds it to the close on the user's 12-09 call): the close loses
  a third of the money and needs the capped stop to stay sane (worst −10.3k without it).
- **Guidance lowered: a wash** — the close makes more (+\$2.9k a year) at a lower PF (2.00 → 1.71); the after-hours half keeps 30 min.

**§41b The other books by the 60-DAY MEDIAN.** `news_retier_books.py` → `data/news/retier_books.md`: every fill (30-min exits, both
eras) split by its 20-day-mean tier (as the books were built) × its 60-day-median tier:

| book | mean tier → median tier | fills | \$ total | PF (w/o 3) | B / N |
|---|---|---|---|---|---|
| **contract long** (premarket) | \$20-100M → **< \$20M ("hot thin")** | 120 | **24,424** | **5.34 (3.89)** | 10.15 / 3.14 |
| | \$20-100M → \$20-100M | 159 | 2,595 | 1.59 (0.90) | 1.10 / 2.15 |
| | \$20-100M → ≥ \$100M | 9 | −232 | 0.20 | |
| guidance-lowered short | < 20M → < 20M | 132 | 7,703 | 1.61 (1.35) | 3.44 / 1.28 |
| | **\$20-100M → \$20-100M** | 124 | 19,177 | **4.58 (3.89)** | 9.26 / 3.33 |
| | ≥ 100M → ≥ 100M | 162 | 14,257 | 2.25 (1.97) | 5.02 / 1.84 |
| sales breakout ≥ 50 % | \$20-100M → \$20-100M | 79 | 8,243 | 2.52 (1.96) | 2.12 / 2.72 |
| | → < \$20M / ≥ \$100M | 9 / 4 | 2,380 / 852 | | |
| deep-discount offering | < 20M → < 20M | 66 | 27,805 | 3.00 (2.30) | 3.84 / 2.56 |
| | \$20-100M → < \$20M | 15 | 10,891 | 56 (27.5) | 31.8 / 438 |
| reverse split / 13D take-private | all thin by both | 472 / 41 | | 2.78 / 4.12 | |

- **The contract long is a hot-thin-name setup**: 91 % of its money comes from names whose 20-day mean is \$20-100M but whose 60-day
  median is under \$20M (in play for weeks); genuinely \$20-100M names are break-even without their top 3. Spec change: the
  premarket contract long on adv20 MEAN ≥ \$20M and med60 < \$20M. (The 188 events the median would ADD are genuinely mid-cap — the
  weak cell — so they need no fills.)
- Guidance: its strength is the genuinely \$20-100M names (PF 4.58, both eras) — the mean tier already caught them; thin names are
  weak (1.61). Sales breakout, offering, RS, 13D: unchanged by the median.

**§41c OUT-OF-SAMPLE check of the fade spec.** `news_fade_oos.py` → `data/news/fade_unified/oos.md`: 140 configurations (5 continuity
lines × 7 entry rules × 4 add rules; OMS step ratchet, own z + 4 stops, MOC, flat \$5k a leg), chosen on the NewsWare years only,
looked at in the Benzinga year. Across all 140 the eras agree: Spearman \$/yr 0.77, PF 0.66.
- The NewsWare top 10 by money (PF ≥ 1.5) are all "minute-3 entry, any z + a z add" with different continuity lines / add windows;
  in the Benzinga year they rank 3rd-15th of 140 (PF 1.52-1.62). NewsWare's #1 (gap120 < 30, add k 4-9: \$96.6k/yr, PF 1.63) is
  the Benzinga year's #9 (\$119k, PF 1.54).
- The chosen spec (gap60 < 5, minute 3, add k 5-9): NewsWare #12 (\$88.8k a year, PF 1.69), Benzinga #1 (\$134k, PF 1.73). Without
  the add: #26 / #17 (PF 1.57 / 1.59).
- The NewsWare top by PF are the minute-9 / z ≤ −1.15 books (PF 3.7-4.7, all > 2.7 in the Benzinga year) — the high-PF, low-money
  family holds too.
**The structure (minute-3 entry + the z add) transfers out of sample; the exact continuity line and add window are second-order
(any of the top-10 variants would have done as well).**

**§41d DECISIONS (user 2026-12-15).**
- **Reverse-split short: 30 minutes**, not the close: "Those trades simply take up too much margin, so we'll hold them for 30m only."
- **Deep-discount offering short: back to 30 minutes** (the OMS holds it to the close on the 12-09 call): "I only wanted to hold them to
  the close because I thought that the JEM offering lasted the whole day, but … the warrants were locked and had nothing to do with it
  … Avoiding the immediate danger within the 30m of the offering should be enough to let us dodge some of the past FlushFader losses."
- Contract long: the hot-thin universe (adv20 mean ≥ \$20M, med60 < \$20M), premarket, 30 min (§41b).
- ⏭ **Before deploying: a whole-PORTFOLIO sim** of the news book on the margin budget — to make sure the reverse splits (sub-\$1, heavy
  margin) do not block the other news trades (the fade above all) for lack of margin.

**§41e The contract long's "HOTNESS" — a ratio alone fails; it needs a month of real money** (user: "Do these trades not work if the
median is above 20m as well? I wonder if we could make a more robust measurement of hotness rather than using absolute dollar volume
thresholds"). Inside the \$20-100M-mean book the ratio and the median are one thing (a high adv20 / med60 forces a low median), so
the premarket contract long was simulated on the OTHER tiers too: every thin (< \$20M mean) and \$100M+ release with h5 = (5-day mean
\$ volume) / med60 ≥ 1.5, plus 300 cold controls (`data/news/contract_heat/`, pr_fill_sim long, step 3 s, exit step10 fb300; book
with features: `book_all.parquet`). 30-min exit, real fills:

| 20-day-mean tier × h5 | < 1.5 | 1.5-3 | 3-10 | ≥ 10 |
|---|---|---|---|---|
| thin (< \$20M) | 48 · PF 0.16 | 171 · 0.45 | 100 · 0.29 | 77 · 0.68 |
| **\$20-100M** | 154 · 1.13 | **55 · 5.32** | **27 · 5.97** | **52 · 5.81** |
| \$100M+ | 29 · 0.53 | 84 · 2.90 | 26 · 1.28 | 11 · 0.54 |

- A hot THIN name (small in absolute terms, hot relative to itself) LOSES as a contract long at every ratio — its news spike fades
  (the §40 fade's territory). Pooled over all tiers no ratio rule works (h5 ≥ 3: PF 1.08; "5-day mean ≥ \$20-40M & h5 ≥ 1.5":
  PF 2.5-3.1).
- What works is a name with a MONTH of heavy trading (20-day mean \$20-100M) that is hot against its own normal:
  **20-day mean \$20-100M & h5 ≥ 1.5: 134 fills, \$26.2k, +3.91 %, PF 5.70 (4.24), Benzinga 11.2 / NewsWare 3.56** — a touch better than
  "med60 < \$20M" (120 · 5.34 (3.89)) and the same idea in a relative form; with h5 ≥ 1.5 but med60 ≥ \$20M only 35 fills, 0.24 w/o 3.
**Contract long spec: premarket contract news, 20-day mean \$ volume \$20-100M, 5-day mean ≥ 1.5 × the 60-day median, 30 min.**

**§41e follow-up — the band's floor and ceiling** (user: "Would maybe moving the floor to 10m be better? What about moving the ceiling
to 50 or 200m?"). Every h5 ≥ 1.5 candidate of every tier is simulated, so the band is a free grid (20-day mean computed from the tape
studies' stats). h5 ≥ 1.5, 30-min exit:

| band | fills | \$ total | PF (w/o 3) | B / N |
|---|---|---|---|---|
| \$10M-\$100M | 197 | 24,040 | 3.33 (2.54) | 6.45 / 2.10 |
| \$15M-\$100M | 156 | 26,774 | 5.15 (3.88) | 9.45 / 3.28 |
| **\$20M-\$100M** | **134** | **26,175** | **5.70 (4.24)** | **11.22 / 3.56** |
| \$20M-\$50M | 96 | 17,331 | 4.91 (3.08) | 21.9 / 2.26 |
| \$20M-\$75M | 122 | 22,648 | 5.24 (3.71) | 11.2 / 2.99 |
| \$20M-\$150M | 156 | 25,698 | 4.44 (3.35) | 8.77 / 2.75 |
| \$20M-\$200M | 164 | 25,843 | 4.36 (3.30) | 8.69 / 2.67 |
| \$30M-\$100M | 78 | 12,841 | 5.79 (4.00) | 5.09 / 6.56 |

Slices: \$5-10M PF 0.97 · \$10-15M **0.30** · \$15-20M 1.67 (22) · \$20-30M 5.62 · \$30-50M 3.59 · \$50-75M 6.81 · \$75-100M 17.1 (12) ·
\$100-150M **0.75** · \$150-200M 1.66 (8) · \$200M+ 1.46. The edge lives in \$20-100M; \$10-15M loses, \$100-150M loses — a lower floor
or a higher ceiling only adds losers, a \$50M ceiling cuts a third of the money. **Keep \$20-100M.**

**§41f The contract long held to the close, and the DEAL SIZE vs the company** (user: "Would holding these contract longs for longer,
maybe until the close do better? … look into how large these deals are relative to the company's size. Maybe … some edge there even in
the large caps or thin stocks"). `news_contract_deal.py` → `data/news/contract_heat/deal.md` (834 fills: the \$20-100M book + §41e's
thin / \$100M+ sims; market cap = Massive shares outstanding the day before × p_0, found 100 %; deal value labelled for 51 %).
- **The close hold: no.** Core (20-day mean \$20-100M & h5 ≥ 1.5): +30 min 134 fills, \$26.2k, PF 5.70 (4.24) → close \$7.0k, PF 1.39
  (0.97; NewsWare 0.94). The pop is spent within the half hour. Thin hot names lose either way (0.45 / 0.41); \$100M+ ~flat.
- **Deal value / market cap** (+30 min, labelled deals): only inside the \$20-100M tier does size matter — < 1 % PF 0.50 · 1-5 % 1.96 ·
  5-20 % 4.42 · 20-100 % 6.50 · ≥ 100 % 5.42 (16-44 fills a cell). Thin names lose at EVERY size (PF 0.19-0.55, both eras); \$100M+
  shows nothing (few labelled, < 1 % PF 0.61). In the core: < 5 % deals 24 fills PF ~2 (≈ 0.1 w/o 3), ≥ 20 % deals 21 fills PF 6.7-11
  — a sizing feature for the core at most (thin cells), not a door to other tiers.
- Large well-known counterparty: PF 1.01 vs 0.91 (all tiers) — nothing; agreement status: nothing (definitive 1.17, unspecified 0.67).
- (On the band, §41e: the floor matters more than the ceiling — \$10-15M PF 0.30 vs \$100-150M 0.75.)

**§41g DECISION — the contract long drops deals under 1 % of market cap** (user: "We already have over 3 years' worth of it … it makes
sense to filter out trades with deals under 1%, we can see here that they fade hard"). Releases without a stated value stay in. Core:
134 fills, \$26.2k, PF 5.70 → **124 fills, \$26.0k (\$8.1k a year), +4.19 %, PF 5.87 (4.34), Benzinga 12.7 / NewsWare 3.52**; the 10
removed made \$205 (PF 1.87, 0.03 without the top 3). **Contract long spec: premarket contract news, 20-day mean \$ volume \$20-100M,
5-day mean ≥ 1.5 × the 60-day median, not a stated deal under 1 % of market cap, 30 min.**

**§41g revised (user: "We'll drop those under 3%").** Cut-offs on the core: < 1 % → 124 kept, PF 5.87 (4.34); < 2 % → 118, 5.97; **< 3 % →
112 kept, \$25.9k (\$8.1k a year), PF 6.23 (4.58), Benzinga 16.6 / NewsWare 3.54**; < 5 % → 110, 6.14 (the 3-5 % slice has winners).
Every core slice under 3 % earns ~0 (0-1 % \$205, 1-2 % −\$10, 2-3 % \$78; 6-10 fills each); deals without a stated value stay
(74 fills, PF 6.03). **Contract long spec: premarket contract news, 20-day mean \$20-100M, h5 ≥ 1.5, no stated deal under 3 % of
market cap, 30 min.**

## §42 The NEWS PORTFOLIO on one margin account — the reverse split blocks the others unless it is fenced (2026-12-15)

User: "Let's do the margin sim today." `news_portfolio_sim.py` → `data/news/portfolio_sim.md` (trades: `data/news/portfolio_trades.parquet`).
Every book's real-fill trades (2023-09 → 2026-11) on one timeline under the OMS L2 rules (Sizer.fs): units = min(pf1, 2) at 15 % of
equity (pf1 = the book's PF − 1: RS 1.78, offering 2, guidance 1.44, contract 2, sales 1.77, 13D 2, cash takeover 2; the fade 0.58 →
1.40 at the add); capacity Σ units ≤ 13 and Σ notional × houseMargin ≤ equity (shorts < \$5: max(\$2.50/sh, 100 %)); a signal that does
not fit is scaled, below \$2,500 refused; P&L = the \$5k research P&L × notional / \$5k. Holds: the fade to its stop or 16:00; the shorts
signal + 60 min; the longs + 35 min.

| scenario (\$/yr) | \$50k equity: total · RS · fade (refused) | \$75k equity: total · RS · fade (refused) |
|---|---|---|
| all books, no limit | 233,787 · 13,508 · 94,359 (86) | 345,081 · 21,919 · 134,552 (100) |
| without the reverse split | 231,480 · — · 100,746 (14) | 347,753 · — · 151,633 (12) |
| RS capped at 25 % of equity in margin | 232,058 · 718 · 100,608 | 349,176 · 1,645 · 151,413 |
| RS only while margin in use < 50 % | 234,777 · 3,403 · 100,641 | 354,000 · 6,357 · 151,523 |
| **RS only while margin in use < 70 %** | **238,802 · 6,949 · 101,388 (20)** | **361,041 · 13,336 · 151,997 (16)** |

- Unfenced, the reverse split's sub-\$1 margin (\$2.50 a share) crowds out the rest: at \$50k it makes \$13.5k but costs the others
  ~\$11k (the fade alone \$6.4k, 72 more fade refusals) — net +\$2.3k; at \$75k it is net NEGATIVE (−\$2.7k). Only 22-24 % of its own
  research P&L survives the margin.
- A per-trade cap kills it (most RS trades fall under the \$2,500 minimum). A **reserve line** works: RS is admitted only while the
  account's margin in use stays under 70 % of equity — the other books keep ~100 %, and RS adds \$7k / \$13k net.
- The deep-discount offering keeps only 80-84 % even without RS (its own sub-\$5 margin); everything else keeps 93-100 %.
- ⚠ The dollars assume the \$5k research P&L scales linearly to the OMS sizes (up to \$15k at \$50k equity, \$22.5k at \$75k): the fills
  of thin names at 3-4× the simulated size will be worse — read the scenario DIFFERENCES, not the levels.
⏭ The OMS needs the reserve rule (L2: a reverse-split signal admitted only while margin in use < 70 % of the budget).

**§42 follow-up — the reserve for the deep-discount offering too? No** (user: "Should we also have deep discount offerings hold to the
same rule?"). Total \$/yr at \$50k / \$75k: RS < 70 % alone **238.8k / 361.0k**; + offering < 70 % 233.5k / 353.1k (the offering −\$4.9k /
−\$7.4k, the fade and the other books ±\$0.5k); + offering < 85 % 236.9k / 358.1k; offering < 70 % alone (RS unfenced) 229.4k / 338.5k.
The offering short is rare and short-lived — it does not crowd the others out, so fencing it only costs its own trades. The reserve
stays on the reverse split only. (Its margin in use: "the whole account's margin, the new RS position included, ≤ 70 % of equity";
every other book sizes against 100 %.)

### §43 Productionizing the spike fade

**§43a The fade against the other news books, and on takeovers** (user 2026-12-16: "for takeovers in particular I don't think we
should short them at all even if the gap isn't 10%. Let's do a test what the fade system does when there is a takeover announcement
with a price gap < 10%"). `scripts/news/news_fade_overlap.py` → `data/news/fade_overlap.md`; the §40t book (step ratchet, z + 4, MOC).

*Overlap.* 21 of 871 first legs share a ticker-day with another news trade, and there the fade loses \$5,276: cash-takeover long 10
(fade −\$2,143, PF 0.02; the long +\$15,463), contract long 6 (−\$80; the long +\$5,369), deep-discount offering 2 (−\$2,148),
13D 2 (−\$142), reverse split 1 (−\$762). → the fade stands aside when another news system trades the release.

*Takeovers* (`takeover_with_price` in the Benzinga-year labels, `the_company_is_being_acquired` in the 31-type schema):

| fade on | first legs | \$ (PF) | adds | \$ (PF) | both \$ (PF) |
|---|---|---|---|---|---|
| deal ≥ +10 % over P0 | 12 | −2,239 (0.02) | 0 | | −2,239 (0.02) |
| deal 0 to +10 % | **0** | | 0 | | |
| deal below P0 | 0 | | 0 | | |
| no deal price (proposals, one mislabelled asset sale) | 5 | 2,984 (4.13) | 4 | 881 (1.41) | 3,865 (2.24) |
| every other release | 854 | 227,298 (1.58) | 270 | 100,432 (2.43) | 327,730 (1.71) |

No takeover with a premium under 10 % ever fades: the price pins to the deal, so it cannot spike +10 % over P0. Every definitive
deal the fade shorted lost (11 of 12 losers). The no-price five are unsolicited / revised proposals (QIPT, PETS, DBGI won; RPAY
lost) and RPTX (an asset sale labelled a takeover) — too few to keep. → the fade never shorts a takeover release: −\$3.9k of
proposal wins over 3.2 years, +\$2.2k of definitive-deal losses avoided.

**§43a revised (user): no takeover rule** — "We don't need the no-takeover rule since non-definitive deals make money … we'll go with
what the data says." Takeover releases stay in the fade's universe; only the overlap rule (stand aside when another news system
trades the release) is kept.

**§43b The fade's two losing release types — noise** (user: "conference or presentation … merger / SPAC combination … How do these
types of trades do overall? Are there any features in particular that we could use to turn them into profitable systems or are they
just noise?"). `scripts/news/news_fade_event_types.py` → `data/news/fade_event_types.md`.

*All releases* (first of the day, one ticker, pre / RTH, both eras): conference / presentation releases almost never move — thin names
spike ≥ +10 % within 5 min on 1.1 % of them (every other type 7.6 %), \$20M+ names ~0 %; 30-min mean +0.23 % (thin). Merger / SPAC
releases move MORE than the rest (thin: 13.7 % spike, 30-min mean +2.8 %; \$20-100M 18.6 %), but are few (772 thin over 3.2 years).

*Every spike, the raw fade* (short at T + 545 s to the close, no stops, no fills): conference 22 spikes, mean −3.4 %, median +5.5 %,
PF 0.72 (one trade, BMR −191 %, an NVIDIA partnership labelled a conference); merger / SPAC 56, mean +4.7 %, median **+11.8 %**,
PF 1.40; every other type 2,081, +4.7 % / +7.9 %, PF 1.59. Both fade on the median like the rest; the losses are tails.

*The fade book* (§40t): conference 18 trades −\$3,104 (PF 0.76), merger / SPAC 27 −\$1,304 (0.93), every other type 1,100 +\$333,763
(1.77). Features tried, none holding outside the 18 / 27:
- spike size: both lose only on spikes ≥ +60 % (conference 7 trades PF 0.18, merger 11 PF 0.55) while the rest of the book does BEST
  there (223, PF 2.01) — but on the raw spikes merger ≥ +60 % fades well (17, PF 2.44): not a merger property;
- merger sub-kind by title: definitive 19 trades −\$6,927 (0.63) vs LOI / term sheet 6 +\$5,528; by the classifier's own
  `agreement_status` on the raw spikes, definitive_or_signed fades (37, PF 1.15) and non_binding_loi 13 fades hard (PF 7.75);
- leg / era: conference first legs lose and adds win, merger the reverse; both eras ~flat.
The conference spikes are mostly MISLABELLED real news (a license deal, an NVIDIA partnership, clinical data at a meeting) — the label
is not the catalyst. → noise: no rule for either type. (LOI mergers are the hardest fades, 13 spikes — a sizing tilt to revisit
with more data, not a rule.)

**§43c The z add every second vs at the minute marks — keep the marks** (user 2026-12-16: "Did the research check adding only at 1m
marks, or at 1s marks?" — only at the marks, k = 5 … 9). `scripts/news/news_fade_sec_adds.py` → `data/news/fade_secadd/report.md`:
the §40t first legs (871), the add = a second \$5k short at the FIRST second s = 300 … 540 after the release with no complete wave
minute before s, gap60 < 5 and z ≤ −1.15 (step ratchet, its own z + 4 stop, MOC; the book's borrow rule at the ADD's time).

| add | adds | median second | \$ / yr | per trade | PF (w/o 3) | B / N | book \$ / yr, PF |
|---|---|---|---|---|---|---|---|
| the book's minute-mark add (AD) | 274 | 360 | 31,660 | +7.40 % | 2.40 (2.29) | 2.43 / 2.38 | 102,924, 1.70 |
| minute marks, recomputed (control) | 273 | 360 | 31,493 | +7.38 % | 2.40 (2.29) | 2.43 / 2.39 | 102,756, 1.70 |
| every second, z on the last 1 s VWAP | 369 | 307 | 34,403 | +5.97 % | 1.94 (1.87) | 2.03 / 1.88 | 105,666, 1.66 |
| every second, z on the 30 s VWAP | 307 | 320 | 33,232 | +6.93 % | 2.23 (2.13) | 2.24 / 2.22 | 104,495, 1.69 |

The 1 s check adds to 97 spikes the marks never add to — they LOSE (PF 0.75, −\$4.0k a year); on the 272 both add to it is EARLIER
(5 s at the median; 31-90 s earlier on 69, 91 s + on 40) and better there (PF 2.91 vs the marks' 2.42): the timing gain outweighs the
losers at \$5k a leg. But production SIZES the add by its PF − 1 (the position 0.576 → PF − 1 units): the add's units fall from 0.82
(marks) to 0.36 (1 s) / 0.65 (30 s), so at the production sizing the marks earn the most. → keep the minute marks (user: "while
they have 5% less profit than the 30s VWAP variant, they do have 14% higher pf1, so it's a worthwhile tradeoff").

*Control vs the book (user: "Why is the book different from control though?").* First run without a borrow check: 283 vs 274 — the
10 extra adds were all releases at ~08:45 whose add fell just after 08:50, where the book's borrow rule switches from the previous
close's snapshot to the open's, which showed 0-2,000 shares (PMEC, AMIX, CRKN …): IBKR would not lend more. With the rule at the
add's time: 273 vs 274, the one left PPCB 2025-11-10 — its k = 5 add did not fill and the book took k = 6 instead (it picks the
first FILLED mark: a mild lookahead; live, an unfilled add is not retried at the next mark, as the control and the OMS do).

### §44 Productionizing the sales breakout and the cash takeover (2026-12-17)

**§44a 🛑 The sales breakout's "last 4 quarters" were RESTAMPED — research measured a different feature; the causal one is
better.** `sales_breakout_causal.py` → `data/news/sales_breakout_causal.md` (+ `.parquet`). Found building the live feed
(backfill-daily [6/6], `QuarterlyRevenue.fs`: every quarterly statement filed in 2 years, one request, 68k rows / 6.9k tickers,
4 s): **Massive's income statements restamp a quarter's `filing_date` with the LATEST filing that reports it** (next year's
10-Q repeats it as the year-ago column): ASYS's 2025-09-30 quarter read "filed 2025-12-10" in research's cache (fetched
2026-11/12), "2026-12-09" today; BLBD's 2024-09-28 now "2026-12-02". `pr_sales_breakout.py`'s "filed before the release"
therefore DROPPED the true last 4 quarters of every release more than ~a year before the fetch (each restamped after it) and
compared the release with quarters 5-8 back (plus foreign filers' years-old quarters). The two maxes agree on 2,282 of 13,298
releases. Live, on the release day, the true last 4 all carry dates before it — a different feature from the book's.

The CAUSAL last 4, from period ends: the release's quarter Q = the latest quarter ending ≥ 10 days before the release
(releases come 14 / 36 / 90 days after the quarter end at the 1 / 50 / 95 % points: revenue-matched on 12,237 releases); the
last 4 = the 4 quarters before Q, the newest ending ≤ 200 days before the release. Live: the 4 newest quarters filed before
the day (ending ≥ 10 days before it), skipping the newest when its revenue equals the release's within 0.5 % (it IS Q: filed
before the release on 54 of 2,514 releases 2026-06 → 11, nearly all the day before).

| \$20-100M, model R30 (+5 s → +30 min) | releases | with R30 | mean | median | w/o top 3 | win |
|---|---|---|---|---|---|---|
| research ≥ 50 % (restamped) | 256 | 129 | +2.68 % | +1.51 % | +2.00 % | 64 % |
| last 4 (Q−1..Q−4) ≥ 50 % | 52 | 39 | +4.70 % | +1.10 % | +2.56 % | 64 % |
| **last 4 ≥ 20 %** | 162 | 99 | **+4.20 %** | **+2.92 %** | **+3.29 %** | 69 % |
| quarters 5-8 back ≥ 50 % | 266 | 156 | +2.03 % | +1.49 % | +1.40 % | 62 % |
| year over year (Q−4) ≥ 50 % | 302 | 171 | +1.89 % | +1.38 % | +1.33 % | 61 % |

Real fills (step 3 s ≤ s + 500 bp, exit step10 fb300, IBKR fees, \$5k, both eras = 3.2 years; the 36 causal releases the
old ≥ 20 % set never simulated: `data/news/pr_fill_sales_causal/`):

| \$20-100M | fills | \$ | \$ / yr | per fill | PF (w/o top 3) | win | worst | Benzinga / NewsWare PF |
|---|---|---|---|---|---|---|---|---|
| research ≥ 50 % (the old book, reproduced) | 92 | 11,475 | 3,586 | +2.49 % | 2.77 (2.04) | 57 % | −528 | 2.39 / 2.97 |
| **last 4 ≥ 20 %** | **83** | **14,137** | **4,418** | **+3.41 %** | **3.85 (2.85)** | 61 % | −484 | 3.34 / 4.23 |
| last 4 20-50 % | 52 | 7,731 | 2,416 | +2.97 % | 3.78 (2.68) | 63 % | −484 | 7.01 / 2.80 |
| last 4 ≥ 50 % | 31 | 6,406 | 2,002 | +4.13 % | 3.94 (1.86) | 58 % | −337 | 1.72 / 8.57 |
| last 4 ≥ 20 %, premarket | 27 | 5,190 | 1,622 | +3.84 % | 4.79 (2.62) | 59 % | −328 | 5.27 / 4.57 |
| last 4 ≥ 20 %, after hours | 55 | 8,815 | 2,755 | +3.21 % | 3.46 (2.25) | 62 % | −484 | 2.79 / 4.06 |
| last 4 ≥ 20 %, guidance raised | 20 | 5,705 | 1,783 | +5.71 % | 7.56 (3.72) | 70 % | −309 | 11.48 / 5.17 |

- The user's idea works better measured as intended: the true last 4 at ≥ 20 % beats the old book on every line, in both eras.
  L2: ≥ 20 % PF w/o top 5 2.48 → Pf1 1.48, mean +3.41 %; ≥ 50 % w/o top 5 only 1.19 (Pf1 0.19 — the money is its top 5).
- The ≥ 20 % line was research's FIRST line (§10), dropped in §36d because the restamped feature lost at 20-50 %; it is
  chosen here after looking at 4 variants × 3 lines — the user's call.
- Two thirds of the fills are after hours: the live OMS (07:30-16:20, last entry 15:30) takes the premarket third until the
  04:00-20:00 session (the Docker plan).
- **What else read the restamped dates:** only `pr_sales_breakout.py` reads Massive's financials — but §38 (the sales
  breakout as a SWING long) and the note for Malcolm (private `docs/malcolm_swing_setups.md`) are built on its events, so
  they measured the restamped feature too: ⏭ redo §38 on the causal last 4 before Malcolm trades it.

**§44b The live rules for the two longs (2026-12-17; private Engine/NewsSystem.fs).**
- **Cash takeover:** as §39 — `the_company_is_being_acquired`, a per-share price, `definitive_or_signed`, the headline not spam
  or a follow-up (§39's FOLLOW + SPAM + "extension|clearance|affirm|recommend"), premium 10-300 % over P0, gap ≥ 10 % over the
  NBBO mid at the decision (research's s), NewsTake (buy ≤ s + 5 %), 30 min, NewsExit (step 10 s, take after 300 s = step10 fb300).
  **Single-ticker releases only:** they carry 25 of the 34 fills and \$23.1k of the \$28.6k (Benzinga 11 / \$8.2k, NewsWare 14 /
  \$14.9k); the multi-ticker deals need the role pass (`pr_llm_multi_batch.py`) — later. Fills by session: premarket 25, after
  hours 9, regular hours none. **No 60-day "first announcement" memory:** it removed 13 releases in both eras, mostly the same
  deal on a second wire the same day (live's first-of-day rule); the 2 with a ≥ 10 % gap left both rose (+2.5 %, EVBG's
  amended deal +22 %).
- **Sales breakout:** §44a's causal last 4, ≥ 20 %, \$20-100M by the 20-day mean, a quarter's results (final or preliminary)
  in USD, NewsStep, 30 min. **Lowered guidance stays the guidance short's:** 10 of the 256 old-feature breakouts came with
  lowered guidance; the 3 with a 30-min move fell (−13 %, −0.8 %, −1.1 %).

**§44c The LINE on the true breakout — lower loses; the two-year growth rescues the 0-20 % band** (user 2026-12-17: the old
book's trades the true ≥ 20 % drops — 48 fills, \$3.4k, PF 1.89 (1.18) — split into a true breakout 0-20 % (25, +\$4.8k, PF 5.39
(2.93)) and below 0 (16, −\$1.8k, PF 0.21: a quarter under the recent peak, all NewsWare); "Yes" to testing lower lines).
`sales_breakout_causal.py` §44c: every release with a true breakout ≥ 0 % simulated (`data/news/pr_fill_sales_causal2/`: 862
more; 3 without a quote). \$20-100M, real fills, both eras:

| true breakout | fills | \$ | PF (w/o top 3) | Benzinga / NewsWare PF |
|---|---|---|---|---|
| 0-5 % | 197 | −12,473 | 0.60 (0.50) | 0.50 / 0.68 |
| 5-10 % | 126 | 631 | 1.04 (0.85) | 0.84 / 1.23 |
| 10-20 % | 88 | 1,840 | 1.24 (0.96) | 1.16 / 1.32 |
| **≥ 20 %** | **83** | **14,137** | **3.85 (2.85)** | 3.34 / 4.23 |
| ≥ 10 % / ≥ 0 % | 171 / 494 | 15,977 / 4,135 | 2.26 (1.87) / 1.07 (0.99) | |
| 0-20 % and two-year growth ≥ 50 % | 25 | 4,776 | 5.39 (2.93) | 6.39 / 5.16 |
| 0-20 % and two-year growth < 50 % | 372 | −14,072 | 0.72 (0.66) | 0.67 / 0.77 |
| ≥ 20 % OR (≥ 0 % and two-year ≥ 50 %) | 108 | 18,913 | 4.13 (3.31) | 3.60 / 4.46 |

- A new high alone is not the edge: under 20 % it loses (0-5 %) or breaks even (5-20 %), in both eras and both sessions.
  ≥ 20 % stays the line (L2: ≥ 10 % Pf1 0.72, ≥ 20 % 1.48).
- The 0-20 % band pays only with the two-year growth ≥ 50 % on top — a rule found after looking, on 25 trades; only 2 of
  them are premarket (the live hours), so the union adds ~nothing until the after-hours session.

**§44d The 13D take-private long, live (2026-12-17; private News/Sources.fs, Pipeline.fs, Engine/NewsSystem.fs).** The 13D pass
exported as `models/news/pr_13d.json` (`pr_llm_export.py`, from `edgar_13d_llm.py`'s own SYSTEM / SCHEMA / params; the user
message's {form} / {subject} / {text}; text cut to 15,000 code points; the other two passes re-exported byte-identical). The
EDGAR poll keeps a 13D's SUBJECT entry only (the feed lists "(Subject)" and "(Filed by)" under one accession, either order);
the worker fetches `primary_doc.xml` beside the index page (every XML 13D of the 2024-26 set has it), Item 4 = the first
`transactionPurpose` (comments removed, `html.unescape`d: research's XML branch), < 40 characters = no Item 4. P0 = the last
trade before the filing's RECEIPT (research's tape starts at acceptance + 30 s); the rule as §29e: new or revised, whole
company, per share / per ADS USD / a range's low end, ≥ 10 % over P0; NewsTake, 30 min. Not built: research's "first filing per
issuer within 3 days" (a second filer's copy of the same offer — live, the one-trade-a-day rule covers the same day).
Live check on 6 research filings (3 priced proposals, a generic list, a recount, none), fetched from SEC today: Item 4
byte-identical to research's input on all 6; the label equal on 5, Smart Share Global "revised" where research had "new"
(both trade); the classifier 1.0-2.3 s.

**§44e Does a 13D proposal move BEFORE EDGAR posts it? No — the move starts 10-15 s after posting** (user 2026-12-17: "whether
some market participants can get access to the 13d fillings before they get posted to the EDGAR site? If so, the move should
start on the timestamp instead of 30s later"). `edgar_13d_preposting.py` → `data/news/edgar13d/preposting.md`: the 97 §29e
proposals with a tape, the 1 s tape from the last print at or before ACCEPTANCE:

| proposals | n | + 10 s | + 20 s | + 30 s | + 40 s | + 45 s | + 60 s | + 5 min (median / mean, %) |
|---|---|---|---|---|---|---|---|---|
| premium ≥ 10 % | 54 | +0.0 / +0.3 | +0.0 / −0.1 | +0.0 / +1.3 | +0.5 / +3.7 | +2.8 / +6.5 | +4.9 / +8.7 | +6.8 / +10.3 |
| premium < 10 % (control) | 43 | +0.0 / +0.1 | +0.0 / +0.0 | +0.0 / +0.5 | | | +0.0 / +1.2 | +0.0 / +0.8 |

- No pre-posting trade: of the ≥ 10 % proposals up > 1 % by + 5 min (35), 74 % had made < 10 % of that move by + 30 s, none
  half of it; the median \$ traded acceptance → + 30 s was \$8. The few early movers (PLYM, ME, SONM, PETS) move AT + 30 s —
  EDGAR posts 22-30 s after acceptance, so that is already after posting. The SEC's paid PDS feed would not buy a head start.
- The race is AFTER posting: median +0.0 % at + 36 s, +0.5 % at + 40 s, +2.8 % at + 45 s. The live path (1 s poll, the
  document, the classifier 1-2.3 s) signals ~2-4 s after posting — inside the window; research's signal is + 33 s.
- **The gap LEFT at the signal** (the takeover's rule, §39: the offer / the signal mid − 1), on the 43 fills: < 5 % 2 fills
  −\$657, 5-10 % 3 fills −\$230, **≥ 10 % 38 fills \$11,461, +6.0 % a fill, PF 7.67 (4.40)** vs all 43: \$10,574, PF 4.92 (2.84).
  Five fills — found after looking, but the same rule the takeover already uses.
- **Decision (user 2026-12-17): "Add the gap check".** The live 13D rule now also needs the offer ≥ 10 % over the quote's mid at the
  signal (NewsSystem `TakePrivateGapMin`); the premium over P0 stays (it and the gap differ when P0 is a stale print or the quote
  has already moved: DXLG 2024-12-23, P0 2.28, quote 2.64 / 3.48, offer 3.00 — +32 % over P0, −2 % over the mid).

**§44f The gap left at the MID or the ASK — no real difference; the mid stays** (user 2026-12-17: "Are you using the ask or the mid
price when calculating the gap?" → "Yes" to testing the ask). `gap_left_ask.py` → `data/news/gap_left_ask.md` (real fills, take ≤
s + 500 bp, step10 fb300, IBKR fees, \$5k):

| book | gap ≥ 10 % at the MID (live) | at the ASK | what the ask drops |
|---|---|---|---|
| cash takeover (both eras, 65 fills; spread median 523 bp) | 34 · \$28,642 · PF 48.1 (32.5) | 30 · \$28,263 · PF 87.9 (58.6) | 4 · +\$380 (WKME, SEM, LSTA +; EVRI −\$282) |
| 13D take-private (43 fills; spread median 241 bp) | 38 · \$11,461 · PF 7.67 (4.40) | 37 · \$11,205 · PF 7.53 (4.25) | 1 · +\$257 (LUCK) |

The ask drops 5 trades that made \$637 together: the wide-quote cases where the mid overstates the room are already caught by
the mid rule (DXLG, −2 % at the mid). The 10 % line was measured at the mid (research's s) — it stays there.

## §45 TAKEOVERS THAT FAIL — the target of a terminated deal drifts down over days; too few for a system (2026-12-17)

User 2026-12-17: "We should look into takeover proposals failing and being withdrawn. I bet those trades could have an edge."
A headline search (termination / withdrawal / rejection word + a deal word, no ATM / credit line / offering / licence) mixed
the target (its premium deflates) with the acquirer (relief), so every match was labelled per ticker → "Yes".
`deal_breaks.py build | label | report` → `data/news/deal_breaks/` (477 release-ticker pairs, single + multi-ticker, both eras;
Haiku role / outcome / ended-by / price / SPAC, \$0.03; mini-tender rejections dropped, 5 warrant-scale rows dropped; the
multi-ticker rows' session from t0). SHORT, model returns (no fees / spread / borrow), mean / median % (n, win):

| role, outcome | + 30 min | to the close | day + 1 | day + 5 |
|---|---|---|---|---|
| **target, deal terminated** | +1.4 / +0.9 (13, 62 %) | +4.3 / +0.2 (29, 59 %) | +5.2 / +0.1 (29, 52 %) | **+8.7 / +6.3 (28, 68 %)** |
| target, offer rejected by its board | +1.9 / +0.6 (19) | +0.5 / +1.0 (48) | +1.3 / +1.0 (48) | +0.6 / +0.9 (48, 58 %) |
| target, offer withdrawn | +2.3 / +1.7 (4) | +1.6 / −1.4 (16) | −0.2 / −1.8 (16) | +2.3 / −3.4 (16, 38 %) |
| acquirer, deal terminated | −2.2 / −0.4 (18) | +2.9 / +0.1 (66) | +3.1 / +0.2 (64) | +5.5 / +1.8 (54, 59 %) |

- The target of a TERMINATED deal (no SPAC), once per ticker-day: 26 events, day + 5 +7.2 % mean / +5.8 % median, 65 % win,
  +2.6 % without the top 3; every year positive (2023 2 events, 2024 13, 2025 7, 2026 4). Ended mutually: +11.3 / +8.0 % (17,
  76 %); by the acquirer +7.0 / +5.5 % (18); by the target itself: no fall (7, 14 % win — it expects better).
- A board rejecting an offer: nothing (the bidder often comes back). A withdrawn offer: mixed (small / non-binding offers the
  stock never priced). Intraday: 12 of the 26 traded in the first minute; +1.9 % at 30 min.
→ A multi-day swing short, ~8 a year, not an OMS news trade; parked with the death-spiral short for the multi-day book.

## §46 SIZING the spike fade by the spike's size — not a sizing feature on the final spec (2026-12-17)

User 2026-12-17: "Before we deploy let's do the sizing feature for the news spike short." §30y's finding (spike magnitude
monotone, PF 2.43 / 2.75 / 9.80 by tercile) was on the OLD minute-9 spec. `news_fade_sizing.py` → `data/news/fade_sizing.md`
re-measures it on the FINAL book (§40t-u / §43: news_portfolio_sim.py's 871 first legs + 274 adds); spike_mag = the max 1 s
VWAP in minutes 0-1 / P0 − 1 (the live spike check's own number, known before the minute-3 entry).

| first legs, spike | trades | per trade | PF (w/o top 3) | Benzinga / NewsWare |
|---|---|---|---|---|
| 10-15 % | 87 | +1.89 % | 1.29 (1.08) | 1.32 / 1.26 |
| 15-20 % | 81 | +3.39 % | 1.56 (1.27) | 1.23 / 1.88 |
| 20-30 % | 163 | +7.05 % | 2.28 (2.08) | 2.36 / 2.23 |
| 30-50 % | 272 | +3.98 % | 1.42 (1.36) | 1.16 / 1.69 |
| 50-100 % | 215 | +6.11 % | 1.51 (1.43) | 2.04 / 1.35 |
| ≥ 100 % | 52 | +10.73 % | 1.68 (1.44) | 2.01 / 1.48 |

- The move per trade grows with the spike (bigger spikes swing more both ways), the PF does NOT: 20-30 % is the best cell,
  ≥ 30 % back at the book's 1.4-1.7. The adds: flat (< 20 % PF 2.27, ≥ 20 % 2.42).
- Only spikes < 20 % are weaker (first legs PF 1.43, w/o top 5 − 1 = 0.22 vs 0.55 for ≥ 20 %), and not consistently: Benzinga
  1.27 vs 1.65, NewsWare 1.57 vs 1.57; by year 2024 0.96 vs 1.68 but 2025 2.21 vs 1.52.
→ No spike-size sizing: the units stay fixed (0.576 / 1.401). (The OMS sizes by PF − 1, which the spike does not move.)

**§46b The other sizing candidates — none on the first legs; the ADD's z depth is clean** (user 2026-12-17: "Let's check them";
"Also how the sizing feature work for the adds rather than just the 3m entries?"). `news_fade_sizing.py` §46b, at each leg's own
entry second: z (the book's VW z at the leg's minute), slope120 / slope300 (OLS of ln 1 s VWAP over the last 120 / 300 s, bp a
minute — §30p's trend; the first leg's 300 s window still holds the spike), vlast_ref (the last minute's shares / the spike's
peak minute). By quintile, first legs and adds separately (`data/news/fade_sizing.md`):
- **First legs (minute 3): nothing.** Every feature zigzags across its quintiles (PF 1.2-2.1, no order); the eras disagree.
- **Adds: only z orders them — the SHALLOW adds are the good ones.** At the first minute mark with z ≤ −1.15:

| add's z | adds | \$ | per add | PF (w/o top 3) | PF − 1 w/o top 5 | Benzinga / NewsWare | 2024 / 2025 / 2026 |
|---|---|---|---|---|---|---|---|
| −1.6 < z ≤ −1.15 | 163 | 83,730 | +10.27 % | **3.52 (3.28)** | 2.13 | 5.08 / 2.93 | 6.16 / 2.86 / 4.51 |
| z ≤ −1.6 | 111 | 17,584 | +3.17 % | **1.45 (1.26)** | 0.16 | 1.29 / 1.64 | 1.51 / 1.72 / 1.25 |

  The same at −1.5 (3.05 vs 1.89) and −1.7 (2.93 vs 1.49): both eras, every year. A deep z at the first mark = the fade has already
  run far before the add (the bounce risk), a shallow one = it is just starting. The slopes and the volume ratio on the adds:
  inverted-U / zigzag, no order. (The −1.6 edge is a quintile edge, read after looking; robust ±0.1.)

**§46c SHALLOWER adds — they dilute it; the −1.15 line with the −1.6 cutoff stays** (user 2026-12-17: "Yes [the −1.6 rule], but
this makes me wonder whether we should try even more shallow adds like z < -0.5?"). The book had simulated minutes 5-9 only at
z ≤ −1.15; `news_fade_shallow_adds.py` (events / ssr / report) added the 1,163 shallower candidates (−1.15 < z ≤ 0, continuous,
≥ \$0.80, a minute-3 first leg; fills `fill_kshallow`, covers `cover_kshallow`; registered in news_fade_unified.py; the control —
871 first legs, 274 −1.15 adds — unchanged) → `data/news/fade_unified/shallow_adds.md`:

| the add: first mark 5-9 at or below | adds | \$ | PF (w/o top 3) | PF − 1 w/o top 5 | B / N |
|---|---|---|---|---|---|
| z ≤ 0 | 472 | 129,979 | 1.68 (1.63) | 0.60 | 1.90 / 1.56 |
| z ≤ −0.5 | 395 | 120,757 | 1.86 (1.80) | 0.77 | 1.73 / 1.96 |
| z ≤ −1.0 | 306 | 107,127 | 2.21 (2.11) | 1.06 | 2.19 / 2.22 |
| z ≤ −1.15 | 274 | 101,313 | 2.40 (2.29) | 1.22 | 2.43 / 2.38 |
| **z ≤ −1.15, only if z > −1.6 (live)** | **163** | **83,730** | **3.52 (3.28)** | **2.13** | 5.08 / 2.93 |
| z ≤ −0.5, only if z > −1.6 | 327 | 111,726 | 1.97 (1.90) | 0.85 | 1.97 / 1.97 |

By the z band at the first mark ≤ 0: −0.5 … −0.25 loses (76, PF 0.91), −0.75 … −0.5 ≈ 0 (1.28), −1.15 … −0.75 1.8-2.2, −1.6 … −1.15
3.73, ≤ −1.6 1.29; −0.25 … 0 PF 2.19 is one era and one year (Benzinga 15.2 / NewsWare 1.16; 2026 14.7). A shallower line adds money at
a much lower PF (each band above −1.15 is weaker than the one below it) — the units would fall with it. → The add stays at the
first mark with z ≤ −1.15, taken only above −1.6 (`NewsFade.fs` AddZMax / AddZMin), growing the position to 2.13 units.

## §47 The news spike fade AFTER HOURS — about a quarter of the pre / RTH edge, gross; the 19:55 cap is the worst exit (2026-12-22)

User: *"Let's look into after-hours news spike fade trades … we should consider holding them until the next open and close …
in addition to 30-120m."* The fade research (§30-§46) scanned pre / RTH releases only; the OMS has taken after-hours fades since
12-22 (entries 16:00-18:00, the stop, taken at the 19:55 cap). `scripts/news/news_fade_post.py` → `data/news/fade_post/`
(post.parquet, prerth.parquet, report.md): the production spec (§40t-u: spike ≥ +10 % with ≥ \$300k in minutes 0-1; leg 1 at
T + 180 s if gap60 < 5; the z add at the first k = 5-9, z in (−1.6, −1.15], no wave; each leg's own z + 4 stop) on the labelled
wire's single-ticker releases, the ticker's first of the day, both eras, every tier, last ≥ \$1. A **\$5k-VWAP MODEL, gross** (no
fill sim, fees or borrow); exits each with the stop watched up to it; the next-day exits watch the stop through the evening and
the next day's premarket. The same code on the pre / RTH releases calibrates it against the real-fill book.

| exit (mean % · PF · legs) | pre / RTH (calibration) | after hours, 16:00-18:00 signals |
|---|---|---|
| entry + 30 min | +4.80 · 1.82 · 1,543 | +1.42 · 1.33 · 455 |
| entry + 60 min | +5.84 · 1.92 | **+1.88 · 1.37** |
| entry + 120 min | +7.05 · 2.02 | +1.60 · 1.28 |
| the 19:55 cap (live rule) | — | +0.97 · 1.15 |
| the next open | — | +1.97 · 1.26 |
| **the next close** | — | **+2.97 · 1.36** |
| MOC | +7.23 · 1.88 (real fills: +5.75 · 1.70) | — |

- **The model is ~1.5 points a leg optimistic** (pre / RTH MOC +7.23 % model vs +5.75 % real fills). After hours the
  spreads are wider (§14: ~10 % at the signal on < \$1M names), so the cost there is at least that: **the after-hours first
  legs (+0.5 … +2.3 % gross at every exit, PF 1.07-1.30) are ≈ zero or negative net.** 782 after-hours spikes vs 2,149 pre /
  RTH; 455 legs (399 first, 56 adds) = ~140 a year; 432 of them signal 16:00-17:00.
- **The adds hold up**: +3.6 … +7.7 % gross, PF 2.0-2.5 at every exit (56 legs, ~17 a year) — the same shape as by day (adds
  3.1-3.8). **Tier \$20-100M** (20-day mean) is the best: 58 legs, +3.5 % at 60 min, +6.2 % at the next close (PF 2.25);
  \$100M+ is nothing (121 legs, ≈ 0); the thin tier is the bulk (276 legs, +1.0 … +3.1 %).
- **The exits**: the 19:55 cap is the WORST (+0.97 %, PF 1.15: the post-market drifts back up into 20:00, and the 19:55-20:00
  flow is thin — median \$157k, < \$5k on 7 %); 60 min is the best same-session exit; holding to the next close is the best
  overall (+2.97 %) but carries the night (36 % of the legs are stopped by then vs 25 % by day's MOC).
- ⏭ Before a decision: real fills (pr_fill_sim on the after-hours quotes) for the 60-min and next-close variants, adds and the
  \$20-100M tier separately. Until then the live after-hours fade is at best ≈ break-even.
- **§47b REAL FILLS (user: "Yes") — the model holds: the after-hours fade nets +1.4 % a leg at 60 min, +2.8 % at the next
  close.** `scripts/news/news_fade_post_fills.py` (events / stops / report) + `pr_fill_sim.py` → `data/news/fade_post/fills_report.md`.
  The 455 legs signalled 16:00-18:00; entry = the production step ratchet ('step 5s|500bp', +3 s): filled 100 % (median spread at
  the signal 75 bp, p75 122 — narrower than feared); the z + 4 stop recomputed on the real entry price over the evening and the next
  day ('take' cover); m60 = a maker cover ('step 1s', 60 s, the rest at the \$5k model); next close = MOC. IBKR fees, \$5k a leg,
  **NO borrow check** (by day the borrow rule dropped about half the legs: an upper bound).

  | book | legs | +60 min: \$/yr · mean · PF (w/o top 3) | next close |
  |---|---|---|---|
  | all legs | 454 | \$9.9k · +1.39 % · 1.27 (1.21) | **\$19.7k · +2.80 % · 1.35 (1.29)** |
  | first legs | 398 | \$6.6k · +1.06 % · 1.20 | \$13.3k · +2.15 % · 1.25 |
  | adds | 56 | \$3.3k · +3.78 % · 2.00 | \$6.5k · +7.39 % · 2.44 |
  | tier \$20-100M | 58 | \$2.7k · +2.96 % · 2.01 | \$5.3k · +5.88 % · 2.20 |
  | tier \$100M+ | 121 | \$0.5k · +0.27 % · 1.12 | \$2.0k · +1.08 % · 1.30 |

  Real fills ≈ the model (next close +2.97 % model gross vs +2.80 % net): the maker step entry fills and the spreads are moderate.
  Both eras agree (Benzinga 1.42, NewsWare 1.30 at the next close). Against the day book (+5.75 % a unit, PF 1.70) it is a thin
  edge carried by the adds and the \$20-100M tier; the live 19:55 cap (model +0.97 %, PF 1.15) is the weakest exit. Stopped by the
  next close: 36 % (16 % by +60 min). ⏭ The user's call: the after-hours exit — the next close (an overnight hold), +60 min, or off.
- **§47c THE z + 4 STOP CAPPED (user: "test the capped stop on both books") — it hurts by day, helps after hours.**
  `scripts/news/news_fade_stopcap.py` → `data/news/fade_post/stopcap.md`; the §47 legs, line = entry × min(exp(4 sd), 1 + cap),
  \$5k-VWAP model, gross. Why the four after-hours losers lost: NOT a gap through the stop — each re-rallied on real news after
  the first spike faded (VTYX Phase 2 obesity data, 3.12 → 8.00; MSW an acquisition closing + convertible notes, → 5.14, +290 %;
  BACK a product launch, ran the next premarket; PEPG DM1 splicing data, → 6.39) and lost the stop's full width, 4 sd measured
  right after a +30-160 % spike = 25-77 % above the entry. (Clinical results are not the problem: by day first legs PF 2.28, adds
  2.08; after hours first legs 1.91.) Mean % · PF (w/o top 3) · worst %:

  | book | z + 4 | cap 25 % | cap 30 % | cap 40 % | cap 50 % |
  |---|---|---|---|---|---|
  | by day (MOC), all 1,545 legs | +7.18 · 1.87 · −144 | +6.22 · 1.80 · −65 | +6.54 · 1.82 · −65 | +6.63 · 1.80 · −87 | +7.04 · 1.86 · −87 |
  | by day, adds (299) | **+10.51 · 3.24** · −86 | +8.70 · 2.65 · −35 | +8.89 · 2.64 · −40 | +9.65 · 2.89 · −49 | +10.06 · 3.05 · −56 |
  | after hours, next close, all 455 | +2.97 · 1.36 · −119 | **+3.70 · 1.54** · −28 | +3.65 · 1.51 · −38 | +3.61 · 1.49 · −51 | +3.58 · 1.48 · −64 |
  | … adds (56) | +7.72 · 2.51 (2.09) · −78 | +9.24 · 3.82 · −27 | **+9.69 · 4.07 (3.39)** · −33 | +9.13 · 3.46 · −46 | +8.53 · 2.98 · −60 |
  | … \$20-100M (58) | **+6.16 · 2.25** · −31 | +3.62 · 1.59 · −28 | +3.19 · 1.49 · −32 | +5.34 · 1.95 · −40 | +6.16 · 2.25 · −31 |
  | … the proposed book (adds + \$20-100M first legs, 107) | +6.27 · 2.19 (1.96) · −78 | +5.70 · 2.15 · −28 | +5.70 · 2.11 · −33 | +6.57 · 2.34 (2.09) · −46 | **+6.70 · 2.38 (2.13)** · −60 |

  - **By day every cap costs** (the adds most: PF 3.24 → 2.65-3.05): the day legs need the room — keep z + 4 uncapped.
  - **After hours a cap helps the thin names and the adds** (thin adds PF 1.92 → 3.42 at 30 %) but costs the \$20-100M names at
    25-40 %; the proposed book is best at a 40-50 % cap (2.34-2.38 vs 2.19), the worst leg −78 → −46/−60 %. The width is smaller
    after hours (median 17 %, p90 43 %; by day 27 % / 64 %), so a cap binds on fewer legs (40 %: 12 % vs 28 %).
  - The after-hours gain rests on a handful of tail legs (56 adds): read it as tail insurance, not as an edge.
- **§47d SPIKE SIZE BY SESSION (user: "the premarket being more volatile and hence having better fades?") — premarket spikes ARE
  bigger, but size does not explain the gap: after hours the BIG spikes do not fade at all.** Every spike: median +30 % premarket,
  +19 % after hours (p90 76 % vs 51 %); the legs' sd 0.057 vs 0.039 (the stop's width 26-31 % vs 17-19 %). Same horizon (+60 min,
  z + 4, model) by spike size, premarket vs after hours (mean · PF · legs): +10-20 % +4.04 · 1.98 · 293 vs +2.00 · 1.83 · 177 ·
  +20-30 % +5.11 · 2.00 vs +2.57 · 1.77 · +30-50 % +6.26 · 2.05 vs +4.68 · 1.93 · **+50-100 % +5.74 · 1.62 vs −6.50 · 0.59 (55)** ·
  > +100 % +12.05 · 2.40 vs +3.95 · 1.49 (10). Reweighted to the premarket's size mix the after-hours mean FALLS (+1.88 → +1.00 %).
  Below +50 % the after-hours fade has the premarket's PF at about half the move; above it the spike is a re-rating that holds
  (VTYX, MSW: the evening's thin book, then the next session agrees) — premarket, the open's liquidity fades the big ones best.
  **Real fills, next close, after hours** (`news_fade_post_fills.py` legs):

  | book | spike < +50 % | spike ≥ +50 % |
  |---|---|---|
  | all legs | **\$25.7k/yr · +4.26 % · PF 1.75 (1.67) · 386** (Benzinga 1.78, NewsWare 1.72) | −\$6.0k/yr · −5.88 % · 0.74 · 65 |
  | first legs | \$18.2k · +3.46 % · 1.55 (1.47) · 337 | −\$4.9k · 0.75 · 58 |
  | adds | \$7.5k · +9.79 % · 6.37 (5.14) · 49 | −\$1.0k · 0.67 · 7 |
  | adds + \$20-100M first legs | \$11.1k · +7.11 % · 2.94 (2.59) · 100 | −\$1.0k · 0.67 · 7 |

  The capped stop's after-hours gain (§47c) came from this band (model, next close, > +50 %: z + 4 PF 0.74, cap 40 % 0.96; below
  +50 % the cap changes little). → candidate after-hours rule: **every leg, spike < +50 % over p_0, held to the next close, z + 4
  uncapped** — twice the money of "adds + \$20-100M" at PF 1.75, both eras alike. The +50 % line was chosen after looking (55 + 10
  legs above it); NO borrow check yet.
- **§47e THE BIG AFTER-HOURS SPIKES THE NEXT DAY (user: "How do the after hours spikers above 50% do from the next open to next
  close? Would shorting them at the next open do well?") — yes: they fade from the open, best entered AT the open, without a stop.**
  `scripts/news/news_post_bigspike_nextday.py` → `data/news/fade_post/bigspike_nextday.{md,parquet}`: every after-hours spike of §47
  (no leg rules), a split before the open dropped; short at the \$5k VWAP from 09:30 / 09:35 / 09:45, cover at the close (last 1 s
  VWAP ≤ 16:00), with or without a +20 / +30 % stop. Model, gross, no fees or borrow. 78 spikes ≥ +50 % (24 a year): the evening
  ends median +49 % over p_0, the open is −8.6 % under the evening's last, the close −6.4 % under the open (medians).

  | spikes (mean · median · PF (w/o top 3) · win · n) | short 09:30 → close | 09:35 | 09:45 | 09:30, stop +30 % |
  |---|---|---|---|---|
  | +10-30 % | +1.83 · +1.30 · 1.64 (1.55) · 57 % · 535 | 1.46 | 1.28 | 1.58 |
  | +30-50 % | +1.40 · +3.70 · 1.29 (1.14) · 63 % · 166 | 1.19 | 1.01 | 1.16 |
  | **+50-100 %** | **+6.86 · +6.90 · 3.17 (2.58) · 74 % · 68** | 2.53 | 2.21 | 1.85 |
  | > +100 % | +7.40 · +5.75 · 3.75 (0.86) · 70 % · 10 | 6.41 | 2.32 | 1.63 |
  | ≥ +50 %, Benzinga / NewsWare | 1.99 (21) / 4.35 (57) | | | |
  | ≥ +50 %, ≥ \$1 at the open | +8.88 · +7.33 · 5.63 (4.34) · 78 % · 54 | 5.21 | 3.50 | 2.17 |

  - The fade is in the first minutes: every later entry earns less; fixed stops cost a lot (the morning squeeze stops them out and
    the fade comes after). The open is liquid (median \$2.0M in the first 5 min).
  - Every after-hours spike fades the next session (+10-30 %: PF 1.64 on 535), the ≥ +50 % ones most — the re-rating the evening
    holds is given back once the regular session's sellers arrive.
  - ⏭ Not tradeable as is: a short AT the open on a name that just ran +50 % needs a borrow (likely HTB, IBKR's list before 09:30)
    and a fill model at the opening cross (a LOO / MOO short, SSR not triggered by a gap UP); and no stop means a tail risk the
    78 spikes may not show. Next: borrow on these names, the opening-cross fill, a wider stop (e.g. z-based) study.
- **§47f BORROW (user: "Let's research the borrows for these trades before we make any changes to the OMS") — the after-hours
  fade is 85 % borrowable and keeps PF ~1.7 net of the night's fee; the next-morning big-spike short is half borrowable, and that
  half is as good.** `scripts/news/news_fade_post_borrow.py` → `data/news/fade_post/borrow.md`; IBKR via iBorrowDesk (59 units
  left until the 12-29/30 renewals: the big-spike list complete, 21 units; the fade 331 of 454 legs, 37 units + the cache — 108
  'no data' mostly 2025-26). Known at the signal as by day (§30t: before 16:39 D's first snapshot, then D's last; the open short:
  D's ~08:50 snapshot, else the previous day's last); borrowable = known shares × price ≥ \$5k.
  - **After-hours fade** (real fills, next close; \$/yr scaled to the legs with data): 282 of 331 legs borrowable (85 %; by day
    about half). Fee at D's close median 7 %, p90 211 % → one night costs median \$1.02 a \$5k leg (p90 \$30). Spike < +50 %:
    all \$27.4k/yr · +4.79 % · PF 1.77 (1.66) · 267 → **borrowable, net of the fee \$21.3k/yr · +4.41 % · PF 1.72 (1.59) · 226**
    (first legs 1.52, adds 5.60); not borrowable 41 legs PF 1.75. Spike ≥ +50 % loses either way (PF 0.66-0.67).
  - **Next-morning short of after-hours spikes ≥ +50 %** (model, gross, 09:30 → close): 37 of 78 borrowable (47 %) — +6.25 % ·
    PF 4.40 (3.21) · 37 (≈ 12 a year) vs not borrowable +7.54 % · PF 2.78 · 41. Fees median 10 %, p75 72 %, p90 119 % — paid
    only on a held short (a same-day cover pays none at IBKR). Worth ~\$3.6k a year at \$5k a trade: small, borrow-bound.
  - **§47f completed** (a third iBorrowDesk account, 2026-12-22: 90 units, 4,910 left until 2027-01-23): 449 of 454 legs with
    data. **89 % borrowable**; fee at D's close median 1.3 %, p90 164 % → one night median \$0.19 a \$5k leg (p90 \$23). Spike
    < +50 %: all \$25.7k/yr · +4.22 % · PF 1.74 (1.66) · 385 → **borrowable, net of the fee \$21.2k/yr · +3.90 % · PF 1.70 (1.61)
    · 344** (first legs 1.50 · 299, adds 5.77 · 45); not borrowable 41 legs, PF 1.75. By year (borrowable, net): 2023 7 legs
    −\$1.6k · 2024 77 +\$25.1k · PF 3.20 · 2025 104 +\$11.8k · 1.32 · 2026 158 +\$31.7k · 1.73 — positive every full year, 2025
    the weak one.
- **§47g SHORTING THE BIG SPIKES IN THE EVENING to keep the borrow (user: "I wonder if reserving them in the after-hours at IBKR
  could improve our availability") — it does (47 % → 82 %), but the names it adds are the squeezes.**
  `scripts/news/news_post_bigspike_evening.py` → `data/news/fade_post/bigspike_evening.{md,parquet}`. iBorrowDesk is daily (first
  snapshot ~08:50, last ~16:39): of the 78 spikes ≥ +50 %, \$5k was known at D's last snapshot on 64 (82 %) vs D+1's first on 37
  (47 %) — the median goes 100,000 shares → 0 overnight (lower next morning on 53 %, higher on 5 %); 68 of the 78 released before
  16:39, so that snapshot already saw the spike. A short at the \$5k VWAP from 19:30 / 19:45 / 19:50 (\$254k median traded 19:45-
  20:00), covered at D+1's close (model, gross; mean · median · PF (w/o top 3) · worst):

  | spikes | 09:30 → close (§47e) | 19:45 → next close | 19:45, stop +30 % |
  |---|---|---|---|
  | all 78 | +6.93 · +6.43 · 3.24 (2.68) · −50 | +10.04 · +14.84 · 2.68 (2.24) · −79 | +2.27 · 1.20 |
  | borrowable at D+1 08:50 (37) | +6.25 · 4.40 (3.21) · −18 | +11.26 · 4.21 (3.08) · −48 | +7.41 · 2.11 |
  | **borrowable ONLY in the evening (27)** | (+6.66 · 2.23, if it could be borrowed) | **+5.09 · 1.50 (0.85) · −79** | −8.72 · 0.53 |
  | Benzinga / NewsWare (21 / 57) | 1.99 / 4.35 | **1.02** / 4.60 | 0.56 / 1.54 |

  - The 27 names IBKR stops lending overnight are the crowded ones: borrow vanishing overnight IS the squeeze signal (BENF −79 %,
    UPC −76 %, XWEL, CPIX, MOVE, BDRX among them). Shorted in the evening they make +5 % on the mean, 0.85 without the top 3.
  - The evening entry earns more on the names that stay borrowable (+11.3 vs +6.3 %) but carries the night unprotected: fixed
    stops are gapped through by the next premarket (+30 %: PF 4.21 → 2.11 there, 2.68 → 1.20 overall); worst −48 vs −18 %.
  - The Benzinga era does not support the evening short (PF 1.02 vs 1.99 at the open).
  → No evening reservation: the next-open short of what IBKR still lends at ~08:50 stays the candidate (37 of 78, ≈ 12 a year,
  PF 4.40). Caveat: the 16:39 snapshot is not 19:45's availability (likely lower by then), so even the 82 % is an upper bound.
- **§47h THE NEXT PREMARKET (user: "would it be possible to enter these trades at 4 ET, or at least pre-borrow during that
  time in order to short the open?") — 04:00 is the best entry on the mean, and IBKR may still lend the evening's shares then.**
  (Pre-borrowing needs a Portfolio Margin account, \$10k minimum, \$20 a ticket — the account is Reg T: not available.)
  `scripts/news/news_post_bigspike_premarket.py` → `data/news/fade_post/bigspike_premarket.{md,parquet}`; a short at the \$5k VWAP
  from the time on D+1 (the flow there is to 09:30), covered at D+1's close; model, gross. At 04:00 the stock still sits at the
  evening's last (median −0.6 %) and trades heavily (\$2.2M in 04:00-04:30, median; < \$5k on 5 %); by 06:00 it is −9 %.

  | spikes (mean · PF (w/o top 3) · worst · n) | 04:00 | 07:00 | 09:00 | 09:30 (§47e) |
  |---|---|---|---|---|
  | all | +10.65 · 2.94 (2.49) · −79 · 78 | +8.17 · 2.81 · −88 | +6.37 · 2.97 · −61 | +6.93 · 3.24 (2.68) · −50 |
  | borrowable in the evening (D 16:39) | **+9.80 · 2.77 (2.23) · −79 · 64** | +7.47 · 2.62 | +6.11 · 2.90 | +6.42 · 2.92 |
  | … but NOT at D+1 08:50 | +6.97 · 1.72 (1.03) · −79 · 27 | +7.02 · 1.90 | +6.48 · 2.24 | +6.66 · 2.23 (1.33) |
  | borrowable at D+1 08:50 | +11.87 · 5.77 (4.22) · −21 · 37 | +7.79 · 4.44 | +5.84 · 4.33 | **+6.25 · 4.40 (3.21) · −18 · 37** |
  | Benzinga / NewsWare (21 / 57) | 1.19 / 4.33 | 1.10 / 4.80 | 1.35 / 4.51 | 1.99 / 4.35 |

  - What is KNOWN at each entry decides the book: at 04:00 only the evening's availability (D 16:39, or IBKR's file as it stands
    at 04:00) — the 08:50 row at 04:00 is a lookahead. The achievable books: **04:00 on the evening-borrowable, 64 trades,
    +9.80 %, PF 2.77 (2.23), worst −79 %** vs **09:30 on the 08:50-borrowable, 37 trades, +6.25 %, PF 4.40 (3.21), worst −18 %**
    — ~2.7× the total return at a lower PF and a fatter tail.
  - The Benzinga era supports no premarket entry (PF 1.10-1.35; 1.99 at the open); NewsWare supports all of them (4.3-4.8).
  - IBKR's shortable file (`usa.txt`, the OMS's Borrow.fs sampler) refreshes every ~15.6 min and kept updating into the evening on
    12-22 (stamps to 19:51); what it holds between 20:00 and 08:50 is unseen (12-22's session started at 09:00, the newest stamp
    08:53). ⏭ A 04:00 session's ibkr_borrow.ndjson answers it: does IBKR's 04:00 file still carry the evening's shares?
  - **§47h-2 (user: "Why don't we know the availability in the premarket? Does the IBorrowDesk data not have that information?")
    — no: iBorrowDesk snapshots IBKR only 08:51 → ~16:40 ET (its /intraday endpoint, every ~15 min; its daily open / close are
    those), though IBKR's file (`usa.txt`, anonymous FTP) changes around the clock.** Fetched 2026-12-23 at 04:44 ET: stamped
    **04:42:12** — IBKR updates it in the premarket. Against the OMS's 12-22 log: 16:43 → the evening's last (19:51) only 4 % of
    the 20.3k names changed (569 up, 272 down); **the evening → 04:42: 26 % changed (3,155 up, 2,028 down)** — the night's
    inventory reset is already in the 04:42 file, so a 04:00 short trades the NEW day's availability, not the evening's.
    ⏭ Whether 04:42 ≈ 08:50 (then the 08:50-borrowable 04:00 row, PF 5.77, is causal): every version to 09:35 ET logged in
    `logs/ibkr_borrow_2026-12-23/` (poll.sh); and the live OMS logs the file from 04:00 every day (ibkr_borrow.ndjson).

## §48 The guidance-lowered short by 20-day dollar volume (2026-12-24, user: "Check the guidance lowered book's PF by dollar volume")

Prompted by GOW 2026-12-23 (live): 20-day ADV \$24k, 7 prints in the release's half hour, our cover the only print after
17:00. `scripts/news/guidance_adv_bands.py` → `data/news/guidance_adv_bands.md`: the portfolio sim's book (news_hold_rule.py's R,
446 fills both eras, \$5k, IBKR fees) by adv20 = avg(volume × close) over the 20 sessions before D (the OMS's Adv20).

| adv20 | n | total \$ | PF (w/o top 3) | Benzinga PF | NewsWare PF |
|---|---|---|---|---|---|
| < \$1M | 17 | −2,037 | ≈ 0.4 (RRGB −2,136 alone; the rest ≈ 0, spread-sized) | 4 trades | 13 trades |
| \$1M–5M | 41 | +1,999 | 1.39 (0.83) | 2.35 (0.67) | 1.18 (0.50) |
| \$5M–20M | 72 | +7,174 | 2.56 (1.99) | 5.16 | 2.02 |
| \$20M–100M | 135 | +19,388 | 4.71 (4.00) | 7.26 | 3.83 |
| ≥ \$100M | 181 | +16,907 | 2.36 (2.09) | 5.51 | 1.92 |

Floors (Benzinga / NewsWare PF): none 5.41 / 1.91 · ≥ \$1M 5.32 / 2.12 (+\$2.0k, 17 fills dropped) · ≥ \$5M 6.07 / 2.34 (58
dropped; gives up the \$1–5M band's +\$2.0k, which is PF < 1 without its top 3 in both eras). Names like GOW are rare in the
book (3 fills under \$100k in 3.2 years); the \$5k fill model is optimistic there anyway.

**§48b (user: "compare the 20d mean vs the 60d median") — the 60-session median is slightly better.** med60 = median(volume ×
close) over the 60 sessions before D (med60 / adv20: median 0.97, p10 0.67, p90 1.21). Bands (n · \$ · PF w/o top 3), mean vs
median: < \$1M 17 · −2,037 · 0.05 vs 21 · −3,352 · 0.03 · \$1–5M 41 · +1,999 · 0.83 vs 43 · +2,502 · 0.93 · \$5–20M 72 · +7,174 ·
1.99 vs 68 · +8,346 · 2.91 · \$20–100M 4.00 vs 3.75 · ≥ \$100M 2.09 vs 2.16. Floor ≥ \$5M (Benzinga / NewsWare PF, fills, \$): mean
6.07 / 2.34, 388, +43,469 · median 5.59 / 2.60, 382, +44,281. The 10 fills they disagree on: mean ≥ \$5M but median below
8 (−\$805), the reverse 2 (+\$7). The OMS's `Med60` (Reference.newsDailies) is the same measure: the median of exactly the
last 60 sessions (`WHERE a.rk <= 60`; the 100-calendar-day window only bounds the rows read). → **Decision (user): the
guidance-lowered short needs a 60-day median ≥ \$5M** (`NewsRules.GuidanceMed60Min`).

**§48c (user: "a liquidity floor … for the other news trading systems. What would the suitable candidates be?") — only the
guidance short wants liquidity; the other books earn most in thin names.** `scripts/news/news_books_med60.py` →
`data/news/books_med60.md` (the portfolio sim's books, both eras, \$5k, IBKR fees, by the 60-session median \$ volume).
n · \$ · PF (w/o top 3): spike fade < \$250k 609 · +152,072 · 1.51 (1.47) of 1,145 · +329,355 · 1.70 (≥ \$250k floor: PF 2.05 but
−\$152k); reverse split < \$250k 235 · +13,229 · 1.46 (1.27), \$250k–1M 163 · +43,266 · 7.42; contract long < \$250k 26 · +10,463 ·
10.21 (its best band); deep discount < \$250k 48 · +15,296 · 2.32; 13D and cash takeover: every band positive; sales breakout ≥ \$20M
already (its \$20-100M adv20 tier). Guidance alone loses below \$1M (21 · −3,352). The reverse split, finer (the live floor is \$100k
since §36k; the book predates it): < \$100k 112 · +3,054 · 1.23 (0.94) · \$100–150k 44 · **−3,631** · 0.63 (0.21; Benzinga 4.24, NewsWare
0.33) · \$150–250k 79 · +13,806 · 3.63 · \$250–500k 95 · +27,542 · 8.51. → a candidate: the reverse split's floor \$100k → \$150k
(+\$3.6k, 44 fills, one era carries it). ⚠ The \$5k fill model flatters the thinnest names (GOW, ELOG live).

## §49 ALL the after-hours spikers, news or not (2026-12-24, user: "we found a large edge in shorting those who have gone up more than 50% during the after-hours in the early premarket trading. Those trades were news based, but maybe we could broaden the universe to all large spikers")

`scripts/news/ah_spikers.py` (build: pass 1 over every day's 1 s bars, 149 s; pass 2 the next day for the spikers → `data/news/ah_spikers/events.parquet`;
report → `data/news/ah_spikers/report.md`). A spike = the max 1 s VWAP in [16:00, 20:00) ≥ +30 % over D's official close; kept: CS / ADRC, no
split overnight, ≥ \$50k and ≥ 60 traded seconds after hours. A short at the \$5k VWAP from 04:00 / 07:00 / 09:00 / 09:30 on D+1, covered at D+1's
last 1 s VWAP ≤ 16:00; gross, no fees / borrow / stop. n · mean % · PF (w/o top 3):

| spike | 04:00 | 07:00 | 09:00 | 09:30 |
|---|---|---|---|---|
| +30–50 % | 6,530 · +1.62 · 1.25 | +1.15 · 1.19 | +0.52 · 1.09 | +0.74 · 1.14 |
| **+50–100 %** | 4,001 · **+4.27 · 1.55 (1.54)** | +2.86 · 1.39 | +1.90 · 1.28 | +1.78 · 1.27 |
| **≥ +100 %** | 1,116 · **+9.15 · 1.96 (1.93)** | +6.87 · 1.74 | +6.65 · 1.90 | +5.80 · 1.79 |

≥ +50 % (5,121), 04:00 / 09:30:
- **by era** 2016–20 1.59 / 2.09 · 2021–23 1.67 / 1.60 · 2024–26 1.66 / **1.23** — the 04:00 entry holds in every era, the open's decays (and 2024–26 holds
  2/3 of the spikes: the after-hours boom).
- **after-hours \$**: \$50–250k **0.67** / 0.74 · \$250k–1M 1.21 / 1.35 · **≥ \$1M 1.84 / 1.47** (4,091 of 5,121).
- price: < \$1 1.63 · \$1–3 1.56 · \$3–10 1.77 · ≥ \$10 1.99 (04:00); 20-day \$: \$5–20M best (2.07); the evening's hold: kept ≥ 80 % of the spike 1.78 vs
  < 50 % 1.54.
- **news era (2023-09 … 2026-11): a release 16:00–20:00 664 · +7.88 · 2.14 vs NO release 2,756 · +5.20 · 1.61** — the non-news spikes fade too.
- ⚠ **The tail**: the worst 04:00 shorts TPST 2023-10-10 −952 %, TDIC 2026-05-12 −663 %, BDMD −450 %, ICCT −439 %, MSGM −423 %, NUZE −407 % — an
  unstopped short of a +50 % name can lose many times the stake; the median D+1 squeeze over the 04:00 entry +15 % (+50–100 %) / +24 % (≥ +100 %).
  D+1 04:00–04:30 \$ median \$504k (< \$5k on 15 %).
⏭ the tail (a stop: GH-13's volatility stop / a squeeze cap), the borrow (§47f: half borrowable the next morning; te-borrow's 04:00 files from
12-23), fees on the sub-\$1 names.

### §49b — STOPS for the 04:00 short of the ≥ +50 % after-hours spikers (2026-12-24, user: "Let's do the stop study next"; "When do these squeezes happen? I can't imagine that being the case in 4-5am")

`scripts/news/ah_spikers_stops.py` (build 13 s → `data/news/ah_spikers/stops.parquet`; report → `data/news/ah_spikers/stops.md`). §49's book
(5,027 of 5,117 with bars), the \$5k-VWAP entry from 04:00 (matches §49 exactly), every stop watched from the second after the entry, its exit at
the \$5k VWAP from the next second, no time cap (a gap through the stop costs what it costs). Gross; Σ % · PF · worst · CVaR 1 %:

| stop | all ≥ +50 % | AH \$ ≥ \$1M |
|---|---|---|
| none (§49) | 27,392 · 1.66 · −952 · −228 | 27,364 · 1.84 · −952 · −225 |
| cap +50 % / +100 % / +150 % over the entry | 3,436 · 1.06 · −429 · −76 / 8,050 · 1.14 · −1,181 · −147 / 12,981 · 1.23 | 7,052 · 1.15 / 11,500 · 1.24 / 16,247 · 1.38 |
| cap +50 % / +100 %, from 09:30 only | 13,807 · 1.26 · −454 · −165 / 16,848 · 1.33 · −454 · −167 | 16,146 · 1.38 / 18,893 · 1.47 |
| the evening's AH high taken out (+0 / +25 / +50 %) | −2,523 · 0.95 / 4,004 · 1.07 / 7,482 · 1.13 | 103 · 1.00 / 7,790 · 1.17 / 11,145 · 1.24 |
| GH-13 ew · any 700 / 1000 bp (ew · up the same) | 15,024 · 1.31 · −952 / 20,348 · 1.43 · −952 | 17,859 · 1.47 / 21,837 · 1.60 |
| **time stop: cover at 13:00** | **26,716 · 1.66 · −448 · −200** | **26,972 · 1.87 · −352 · −180** |
| time stop 10:30 / 12:00 / 14:00 / 15:00 | 22,714 · 1.58 / 25,782 · 1.65 / 27,076 · 1.66 / 27,738 · 1.68 | 1.77 / 1.84 / 1.88 / 1.87 |

- **WHEN** (the user's question): the big losses are NOT 04:00–05:00 squeezes. Of the 75 trades losing > 100 % unstopped, the next day's high came
  **10:00–16:00 for 84 % (13:00–16:00 alone 47 %)**, 04:00–05:00 for 1 %. (For the book as a whole the high is at 04–05 for 42 %: the entry itself,
  the stock fading from there.) The 04:00 tape is real (D+1 04:00–04:30 median \$549k; \$937k on the > 100 % losers): the evening's runners trade on.
- **The volatility stop is the wrong tool here**: 66 % of its 700 bp firings are in 04:00–05:00, on the thin early tape's noise; the trades it stops
  would have been −1 % held and are −26 % stopped; and it misses the tail (TPST, TDIC, ICCT, NUZE … untouched — they grind up through the session,
  no 30-slot volatility jump).
- **Price caps cut the tail but take the edge**: a squeezed name usually fades back, so every cap buys back near the top of trades that would have
  recovered (cap +50 %: stopped trades −28 % as held → −52 % stopped). The evening's-high stop fires on 40 % of the book (the high is retaken at 04:00).
- **The time stop is free**: covering at 13:00 keeps 97.5 % of the profit, the same PF (1.66; 2024–26 1.79 vs 1.67), and halves the worst trade
  (−952 → −448 %) — the afternoon adds almost nothing but the afternoon squeezes. The CVaR barely moves (−228 → −200 %): the morning losers remain.
- ⚠ **The tail is intrinsic**: with a CVaR 1 % of ~ −200 %, one trade in a hundred loses twice its stake whatever the stop. Only SIZE bounds it.
⏭ (the user's call) a 13:00 time stop + a 09:30-on cap (+100 %) together; the per-trade size that the tail allows; borrow at 04:00 (te-borrow from 12-23);
fees on the sub-\$1 names.

### §49c — how many spikes are real (2026-12-24, user: "How is it possible that there are this many +50% spikes? The news-based spikes … were numbered in the dozens")

`scripts/news/ah_spikers_persist.py` → `data/news/ah_spikers/persist.parquet`. §49's book is 5,027 trades in 10 years (2016 23 … 2025 1,164, 2026 1,206:
~5 a day lately; 2,192 tickers, median close \$1.18, a quarter under \$0.45). §47e's 78 were a different universe: a CLASSIFIED release (news era only),
the spike measured from the price at the release. In the news era §49 has 3,344 spikes, 662 with any release 16:00–20:00.
⚠ The spike is the MAX 1 s VWAP after hours, so a single print counts: ORCL 2026-12-03 / 12-21 "+67 %" with the evening ending at the close. Seconds
traded at ≥ +50 % over the close: p5 2, p10 4, p25 37, median 374; \$ at ≥ +50 %: p10 \$9k, median \$1.0M.
- < 10 s at +50 %: 779 trades (185 over \$10), PF 1.45 · < \$10k at +50 %: 522, PF 0.92.
- **≥ 60 s and ≥ \$50k at +50 % (a real spike): 3,565 trades, PF 1.74, mean +6.69 %** (2024 631, 2025 838, 2026 872 — still ~3.5 a day: the sub-\$3 after-hours runners).
→ §49 / §49b should be re-cut on the real spikes (⏭).

### §49d — §49 / §49b on the REAL spikes, and the GapFader HV stops (2026-12-24, user: "re-run them on the real spikes … What if we only armed the volatility stop after the open the same as in the HV systems? Also, we had separate price stops that would only be armed past 11 ET")

The real spikes (§49c: ≥ 60 s and ≥ \$50k traded at the band's floor; `scripts/news/ah_spikers_persist.py` now covers every §49 event, `real` in
`persist.parquet`). §49 on them: `AH_REAL=1 python3 scripts/news/ah_spikers.py` → `data/news/ah_spikers/report_real.md`. The stop study now runs on the
real spikes by default (`AH_ALL=1` for every spike) → `data/news/ah_spikers/stops.md`.

**§49 on the real spikes** (n · mean % · PF, the 04:00 short to the close): +30–50 % 3,239 · +2.39 · 1.33 (was 1.25) · **+50–100 % 2,558 · +5.40 · 1.63**
(1.55) · **≥ +100 % 1,013 · +9.88 · 1.96** (1.96). ≥ +50 % by era 1.64 / 1.76 / 1.74 (2016–20 / 2021–23 / 2024–26); the 09:30 entry still decays (2.37 → 1.28).
\$50k–250k after hours still loses (40 · 0.82); a release 2.13 vs none 1.69. The bad-print spikes were the weak ones: dropping them lifts every band.

**The stops on the real ≥ +50 % spikes** (3,565 trades; Σ % · PF · worst · CVaR 1 % · fired):

| stop | result | the profit kept |
|---|---|---|
| none | 23,832 · 1.74 · −952 · −243 | 100 % |
| **M2 · BRK from 13:00** (GH-24's D0930 stop) | **23,079 · 1.73 · −448 · −202 · 48 %** | **97 %** |
| **time: cover at 13:00 / 14:00 / 15:00** | 23,668 · 1.76 · −448 · −201 / 24,206 · 1.78 · −526 / 24,484 · 1.78 · −666 | 99–103 % |
| H30 · BRK from 11:00 | 21,443 · 1.67 · −483 · −210 · 37 % | 90 % |
| V30 · BAR from 11:00 (U1000's default) / from 10:30 | 21,123 · 1.65 · −472 · −210 · 53 % / 20,421 · 1.64 | 89 % / 86 % |
| V30 · BAR 11:00 + out 13:00 | 21,390 · 1.67 · −472 · −213 | 90 % |
| HV vol from 09:30 (off · 700 · 500 · 350) | 18,911 · 1.53 · −564 · −220 · 14 % | 79 % |
| HV vol from 09:30, flat 700 / 1000 | 21,423 · 1.63 · −663 / 22,667 · 1.68 · −952 | 90 % / 95 % |
| ⭐ U0930 prod (HV vol + V30 · BAR 11:00 + out 15:30) | 17,806 · 1.52 · −564 · −221 | 75 % |
| the GH-13 EWMA from the 04:00 entry (§49b) 700 / 1000 | 13,079 · 1.34 / 18,194 · 1.50 | 55 % / 76 % |
| cap +100 % from 09:30 | 14,184 · 1.34 · −454 · −177 | 60 % |

(AH \$ ≥ \$1M, 3,235 trades: none 1.80 · M2 · BRK 13:00 1.80 (worst −351) · out 13:00 1.84 · V30 · BAR 11:00 1.72 · HV vol 1.64 · U0930 prod 1.61.)
- **Arming at the open fixes the volatility stop's 04:00 noise** (from 09:30: 14 % fired, the stopped −8 % held → −18 % stopped; from 04:00 the 700 bp stop
  kept 55 % of the profit) **but it still costs a fifth of the profit**. 63 % of its firings are 09:30–10:00, the open's volatility, and it makes some
  morning losers worse (MEDS 2026-09-15 −244 → −564: stopped into the spike). The open's volatility is the trade's normal state here, not a warning.
- **The late-armed level stops are nearly free and cut the afternoon tail**: M2 · BRK from 13:00 keeps 97 % (PF 1.73, worst −952 → −448); H30 · BRK and
  V30 · BAR from 11:00 keep ~90 %. They fire on 40–55 % of the trades but mostly near flat (V30 · BAR: −2.7 % held → −4.1 % stopped). The worst-ten
  afternoon squeezers: TDIC −663 → −36, HUDI −288 → −47 / −33, INV −283 → −87, NUZE −407 → −219, TPST −952 → −176 (V30 · BAR 11:00).
- **The tail they cannot reach is the 09:30–11:00 squeeze** (MSGM high 10:59 −423, MGOL 10:44 −336, MEDS 10:59 −244 → no stop armed by 11:00 helps;
  of the trades losing > 100 %, 28 % make their high 09:30–11:00). CVaR 1 % stays ~ −200 % in every variant except the price caps, which cost the edge.
- The time stops 13:00–15:00 are as good as the level stops (1.76–1.78), a simpler rule.
⏭ (the user's call) M2 · BRK from 13:00 (or out 13:00–15:00) as the default; the morning tail → size; borrow at 04:00; fees on the sub-\$1 names.

### §49e — the 04:00 short split at the open (2026-12-24, user: "split these trades into the up to the open and after the open sections. If we covered the trades at the open, how would the losers look like?")

`scripts/news/ah_spikers_split.py` → `data/news/ah_spikers/split.md`. The real ≥ +50 % spikes (3,565); premarket leg = 04:00 → the \$5k VWAP from 09:30,
session leg = the \$5k VWAP from 09:30 → the close, each % of its own entry; gross, no stop.

| leg | Σ % · mean · median · PF | win | worst · CVaR 1 % | lose > 25 / 50 / 100 % | PF 2016–20 / 2021–23 / 2024–26 |
|---|---|---|---|---|---|
| 04:00 → 09:30 | 8,323 · +2.33 · +7.34 · 1.28 | 67 % | −449 · −172 | 361 / 168 / 47 | 0.66 / 1.20 / 1.47 |
| 09:30 → close | 12,330 · +3.46 · +5.92 · 1.48 | 65 % | −671 · −177 | 288 / 116 / 33 | 2.37 / 1.71 / 1.28 |
| 04:00 → close (§49) | 23,832 · +6.69 · +12.77 · 1.74 | 72 % | −952 · −243 | 354 / 179 / 60 | 1.64 / 1.76 / 1.74 |

- **Covering at the open does NOT remove the tail**: 47 premarket legs lose > 100 %, the 1 % quantile −116 %, CVaR −172 % (the whole trade −243 %). The
  premarket squeezes are real and large: CCTG 2026-06-08 \$0.86 → \$4.75 by the open (−449 %), EDHL 2026-06-10 \$3.18 → \$16.22 (−410 %), DSY, BATL, CREV,
  NCTY all −200 % or worse — and most then FADE in the session (CCTG +62 %, EDHL +63 %, DSY +62 % from the open).
- **The legs are anti-correlated (−0.11) and the squeezed ones fade hardest**: when the premarket leg loses > 25 % (361 trades), the session leg makes
  +13.6 %, PF 2.93; when it wins ≥ 15 %, the session leg makes +2.3 %, PF 1.34.
- **The eras trade places**: the premarket leg 0.66 → 1.47 (2016–20 → 2024–26), the session leg 2.37 → 1.28 — the fade has moved earlier into the premarket.
⏭ (proposed) a premarket squeeze rule: cover the 04:00 short on a premarket cap and RE-SHORT the squeezed name at the open (the PF 2.93 cell).

### §49f — a VOLUME-CONFIRMED cap (2026-12-24, user: "put a volume requirement on the stop so that it doesn't cover the entries on noise prints. We should only cover if 100k-1m has traded above our stop price")

`scripts/news/ah_spikers_stops.py build` (the `vcap` columns) → `scripts/news/ah_spikers_vstop.py` → `data/news/ah_spikers/vstop.md`. The stop = entry × (1 + c);
it fires once \$V has traded at or above it since the entry (1 s VWAPs ≥ the stop, their \$ summed), the cover at the \$5k VWAP from the next second.
PRE = armed 04:00–09:30 (an unstopped trade held to the close); PRE + RE = the stopped names re-short at the open (two equal-\$ legs); ALL DAY.

| stop (real ≥ +50 % spikes, 3,565) | Σ % · PF · worst · CVaR 1 % · fired |
|---|---|
| none | 23,832 · 1.74 · −952 · −243 |
| +25 % · \$100k … \$1M · PRE / + RE / ALL DAY | ~0 · 1.00–1.03 / 8,575–9,723 · 1.22–1.25 / ~0 · 0.98–1.01 · 24–30 % fired |
| +50 % · \$100k · PRE / + RE / ALL DAY | 6,064 · 1.13 / 12,123 · 1.30 / 3,226 · 1.07 · 14 % |
| +50 % · \$250k · PRE / + RE | 6,142 · 1.13 · −663 · −182 / 11,999 · 1.30 · −663 · −216 |
| +100 % · \$1M · PRE / + RE / ALL DAY | 12,248 · 1.28 / 14,654 · 1.36 / 7,991 · 1.17 · 4 % |

- **The volume requirement changes little**: \$100k to \$1M move each cap's result by a few % (+50 % PRE: 6,064 / 6,142 / 5,427 / 5,621). The premarket
  stops were not losing on noise prints — they lose on REAL squeezes that REVERT.
- **Why every premarket cover loses**: the +50 % · PRE stopped trades (440–508) would have made −23 to −26 % held to the close and make **−58 to −67 % stopped**
  (the confirmation and the \$5k fill buy near the squeeze's top; the name then fades). The re-short at the open fades hard (PF 2.6–3.0) but recovers only
  12 points of the 35–41 lost: −46 to −54 % on the two legs.
- **Nothing here beats no stop**: the best (+100 % · \$1M · PRE + RE, PF 1.36) keeps 61 % of the profit and leaves the worst and the CVaR as they were.
→ No premarket price stop. With §49d: the session's tail is cut by a late level stop (M2 · BRK 13:00) or a time stop; the premarket's by SIZE.

### §49g — an OPENING-RANGE BREAKDOWN, and the volume at the squeezes (2026-12-24, user: "Maybe we should play this like an ORB system … go short at the bottom end and put a stop at the higher end … When these squeezes happen, what is the volume like? … cutting the trade on an influx of volume and getting back in if it goes below the bottom of the range again")

`scripts/news/ah_spikers_orb.py` (build 15 s → `data/news/ah_spikers/orb.parquet`; report → `data/news/ah_spikers/orb.md`). Real ≥ +50 % spikes with a 04:00–04:30
range: 3,425. The range: median width 23 %, the 04:00 entry median +9.5 % over its low L; 87 % break L by 15:30 (84 % of those before 09:30). From 04:30:
short on a 1 s VWAP < L, stops below, re-entry on a new break (≤ 3), the \$5k fills; trades · Σ % · PF · worst · CVaR 1 % (the ORB rows: the 2,970 that broke L):

| variant | result |
|---|---|
| the 04:00 short to the close (§49, all 3,425) | 23,067 · 1.74 · −952 · −246 |
| ORB, no stop, to the close / out 13:00 | 6,341 · 1.23 · −1,050 / 7,981 · 1.33 · −406 |
| ORB, stop above H, no re-entry / ≤ 3 re-entries / ≤ 3 + out 13:00 | 1,739 · 1.07 · −307 · −85 / 1,394 · 1.05 / 4,103 · 1.17 |
| ORB, stop H · \$250k confirmed | 294 · 1.01 … 2,932 · 1.11 |
| ORB, volume influx 3× / 5× / 10× (5-min \$ ≥ k × the range's, underwater) | −2,576 · 0.86 / −1,950 · 0.91 / −609 · 0.97 (to the close, no re-entry) |
| ORB, H or influx 5× | −1,634 · 0.92 … 278 · 1.01 |

- **The ORB gives up the trade's best part**: the 04:00 entry is ~10 % above L, and the fade from 04:00 to L is most of the edge — the same trades shorted at
  04:00 make PF 3.18 (36,794 %; a selection, not tradeable: the break is not known at 04:00), shorted at the break 1.23.
- **The range high is a stop like the others**: it caps the tail (worst −307 %, CVaR −85 %) and takes the edge (PF 1.05–1.17); re-entries do not recover it.
- **The volume does spike at the squezes**: the trailing 5-minute \$ at D+1's high is a median 28.6 × the range's for the trades losing > 50 % held from
  04:00, 13.1 × for the small losers, 1.9 × for the winners. ⚠ But the range (04:00–04:30) is thin and the session is not: 10 × is reached by 89 % of the big
  losers AND 50 % of the winners (20 ×: 78 % vs 35 %) — an influx against the range fires on the open's ordinary volume, so every influx stop loses (PF < 1).
→ The plain 04:00 short stays the best entry. A volume-influx exit needs a baseline that knows the session (e.g. the trailing hour, or the time-of-day profile) — not tested.

### §49h — the BIG LOSERS charted (2026-12-24, user: "Generate some charts of the big losers. I need to get a sense whether these are liquid moves with a lot of volume coming in or illiquid drifts up")

`scripts/news/ah_spikers_losers.py` → `data/news/ah_spikers/losers.md` (the worst 30) and `data/news/ah_spikers/charts/NN_<ticker>_<D+1>.html` (the worst 12: D 16:00–20:00 +
D+1 04:00–16:00, 1-minute candles of the 1 s VWAPs, \$ a minute, traded seconds a minute; D's close, the 04:00 entry, the 04:00–04:30 range marked).

- **They are LIQUID momentum days, not thin drifts**: the run-up from the 04:00 entry to D+1's high traded a median **\$362M** (the worst 30; \$19M–\$2.1B),
  the 30 minutes to the high \$49M, 21 × the 04:00–04:30 range's \$. TPST, TDIC, ICCT, MSGM, NUZE, MEDS, PHUN, VERO, KODK, BULL: the day's top runners.
- **They run all day**: the high is in the last half hour for 13 of 30 (TPST 15:48, ICCT 15:56, INV 15:55 …), 10:00–11:00 for 8; only 2 before 09:30
  (AEMD 05:16, INTZ 05:13). The 04:00–04:30 range is no guide: the run-up lasts a median 604 minutes.
- **A low print rate means HALTS, not thin trading**: TPST printed in only 4 % of the seconds of its last 30 minutes with \$9.5M traded — 45 pauses of ~5 min
  (290 minutes halted: LULD halts); SCPS 18 (146 min), AHI 24, NUKK 20, KODK 18. VERO: none (printed every second).
→ ⏭ (proposed) a HALT stop: cover after the first (or second) UP halt — the LULD halt chains mark exactly these days; the OMS has the LULD feed.

### §49i — the premarket TAPE ACTIVITY of the worst trades (2026-12-24, user: "what is the average number of traded seconds between 4-9:30 ET for the worst 1% and the rest")

`scripts/news/ah_spikers_pmsecs.py` → `data/news/ah_spikers/pmsecs.{md,parquet}`. D+1's traded seconds (1 s bars with volume) 04:00–09:30 (of 19,800) and 08:30–09:30
(of 3,600), by the 04:00 short's result held to the close. ⚠ The window overlaps the trade: a description of the losers, not a gate.

| trades (3,565) | n | mean result | traded secs 04:00–09:30: mean · median · share | \$ 04:00–09:30 (median) | 08:30–09:30: mean secs · \$ |
|---|---|---|---|---|---|
| **worst 1 %** | 35 | −246 % | **11,741 · 12,704 · 59 %** | \$42.1M | 2,561 · \$11.3M |
| worst 1–5 % | 143 | −78 % | 11,014 · 11,780 · 56 % | \$45.2M | 2,398 · \$9.2M |
| worst 5–25 % | 713 | −18 % | 8,252 · 8,078 · 42 % | \$18.5M | 1,752 · \$3.4M |
| the best 75 % | 2,674 | +21 % | 6,681 · 5,456 · 34 % | \$7.0M | 1,236 · \$1.0M |
| all but the worst 1 % | 3,530 | +9 % | 7,174 · 6,202 · 36 % | \$9.1M | 1,387 · \$1.3M |

By quintile of the 04:00–09:30 traded seconds (the 04:00 short to the close · its legs split at 09:30, §49e):

| traded secs | whole: mean · PF | of the worst 1 % | premarket leg: mean · PF | session leg: mean · PF · worst · CVaR 1 % | cover at 09:30 in this quintile: book PF |
|---|---|---|---|---|---|
| Q1 20–1,248 | +8.1 % · 3.18 | 1 | +6.3 · 5.22 | +2.0 · 1.43 · −171 · −83 | 1.73 |
| Q2 1,249–4,248 | +12.6 % · 3.44 | 2 | +9.9 · 4.06 | +2.4 · 1.36 · −280 · −136 | 1.71 |
| Q3 4,252–8,541 | +9.2 % · 2.16 | 6 | +6.2 · 1.94 | +2.0 · 1.26 · −378 · −190 | 1.69 |
| Q4 8,547–13,158 | +4.9 % · 1.38 | 12 | +2.0 · 1.20 | +2.3 · 1.23 · **−671 · −272** | 1.72 |
| Q5 13,161–19,734 | −1.3 % · 0.92 | 14 | **−12.7 · 0.37** | **+8.5 · 2.27** · −210 · −115 | 1.44 |
(no cover rule: 1.74)

- **The worst trades had a busy premarket**: 59 % of the seconds traded (vs 34 % for the best 75 %), 6 × the \$; 26 of the worst 35 are in the two busiest quintiles.
- ⚠ **But the busy premarket is mostly the loss already taken**: in Q5 the premarket leg loses (−12.7 %, PF 0.37) — the squeeze happened before the open — and the
  session from 09:30 then FADES best (PF 2.27). Covering the busy names at the open costs (book 1.74 → 1.44). The session's tail sits in Q4 (worst −671 %,
  CVaR −272 %): a busy-but-not-yet-squeezed premarket.

### §49j — a LONG on breakouts to new session highs after a busy tape (2026-12-24, user: "test a long system on all of the premarket fader candidates … breakouts to new session highs when the past tape activity was very high over the past 1-2 hours")

`scripts/news/ah_spikers_brk.py` (build 11 s → `data/news/ah_spikers/brk.parquet`; report → `data/news/ah_spikers/brk.md`). The real ≥ +50 % book's D+1: a breakout = a new 1 s
VWAP session high (since 04:00) after the previous high stood ≥ 10 min, 04:30–15:30; features from (…, t] only (act60 / act120 = the share of the past 60 / 120
minutes' seconds with a print; pick = the past hour's \$ / the hour before's). The long at the \$5k VWAP from t + 1. **4,564 signals on 1,903 of 3,571 days**
(most of these names never retake the 04:00 area). Mean % · PF:

| act60 | n | 5 min | 15 min | 30 min | 60 min | close |
|---|---|---|---|---|---|---|
| < 20 % | 1,519 | +0.73 · 1.38 | +0.34 · 1.11 | −0.51 · 0.88 | −0.88 · 0.83 | −3.79 · 0.67 |
| 20–40 % | 548 | +1.31 · 1.49 | +0.62 · 1.13 | +0.61 · 1.10 | −0.36 · 0.95 | −7.30 · 0.56 |
| 40–60 % | 569 | +0.86 · 1.32 | +0.59 · 1.13 | +0.34 · 1.06 | −1.33 · 0.82 | −3.71 · 0.77 |
| 60–80 % | 708 | +0.08 · 1.03 | −0.14 · 0.97 | −0.38 · 0.93 | −1.52 · 0.80 | −8.78 · 0.48 |
| **≥ 80 %** | 1,220 | +0.04 · 1.01 | +0.51 · 1.12 | −0.19 · 0.97 | −1.79 · 0.78 | **−8.55 · 0.51** |

- **No long edge after a busy tape**: the breakouts after the busiest hours are flat to 30 minutes (PF 0.93–1.12) and lose held (PF 0.48–0.51). The
  two-hour window, the tape picking up (pick ≥ 2 / ≥ 5: 60-minute PF 0.68 / 0.71), a high stood ≥ 30 min, before or after the open, a run ≥ 50 % over the
  04:00 entry (the close −14.6 %, PF 0.38): the same. The one positive cell — the QUIET breakouts' first 5 minutes (act60 < 40 %, PF 1.4–1.5) — is 2016–20's
  (2.57) and fades by 2024–26 (1.13).
- **As an exit it costs**: covering the 04:00 short at the first busy breakout makes every covered trade WORSE (act60 ≥ 60 %: 885 covered, −20.9 % held →
  −34.1 % covered; the book 1.73 → 1.32). Armed from 11:00 it costs least (1.63) and no longer caps the worst (−952 %). A breakout on these names usually
  fails and fades back; the few that run (§49h) are not told apart by the tape before them.
→ Neither a long nor an exit. With §49b–j: every price, volume, activity and breakout exit tested costs more than it saves; the tail is bounded by size and
the session's late level / time stop (§49d). Untested: an UP-halt stop (§49h).

### §49k — an UP-HALT stop (2026-12-24, user: "Test the up-halt stop next")

`scripts/news/ah_spikers_halt.py` (build 10 s → `data/news/ah_spikers/halt.parquet`; report → `data/news/ah_spikers/halt.md`). An up-halt (a PROXY — the research tape
has no halt messages): a pause with no print ≥ 240 s inside 09:30–16:00, the last 1 s VWAP before it ≥ 5 % over the one 5 minutes earlier. The cover: the \$5k
VWAP from the REOPEN (the first print after the pause). The real ≥ +50 % book (3,565):

| trades | ≥ 1 up-halt | ≥ 2 | ≥ 3 | mean up-halts |
|---|---|---|---|---|
| worst 1 % | 80 % | 74 % | 63 % | 5.37 |
| worst 1–5 % | 50 % | 34 % | 22 % | 1.62 |
| worst 5–25 % | 24 % | 11 % | 5 % | 0.46 |
| best 75 % | 10 % | 4 % | 2 % | 0.22 |

| stop | Σ % · PF · worst · CVaR 1 % | fired · held → stopped | PF 2016–20 / 2021–23 / 2024–26 |
|---|---|---|---|
| none | 23,832 · 1.74 · −952 · −243 | — | 1.64 / 1.76 / 1.74 |
| 1st / 2nd / 3rd up-halt (any time) | 18,106 · 1.51 · −461 / 20,017 · 1.57 / 21,262 · 1.62 | 15 % · −19.4 → −30.1 % (1st) | |
| 1st up-halt, only underwater | 17,576 · 1.49 · −461 | 11 % · −33.3 → −48.8 % | |
| **1st up-halt from 11:00** | **23,929 · 1.75 · −423 · −193** | 7 % · −25.2 → −24.8 % | 1.66 / 1.87 / 1.73 |
| M2 · BRK 13:00 (§49d) | 23,079 · 1.73 · −448 · −202 | 48 % · −3.5 → −3.9 % | 1.38 / 1.85 / 1.77 |
| 1st up-halt from 11:00 + M2 · BRK 13:00 | 22,901 · 1.72 · −448 · −191 | 50 % | 1.43 / 1.83 / 1.75 |
| 1st up-halt from 11:00 + out 13:00 | 23,633 · 1.76 · −448 · −189 | 100 % | 1.34 / 1.83 / 1.84 |
| **1st up-halt from 11:00 + out 15:00** | **24,442 · 1.79 · −385 · −190** | 100 % | 1.51 / 2.02 / 1.78 |

- **The up-halt is the best marker of the blow-ups found**: 80 % of the worst 1 % have one (5.4 on average), 10 % of the best 75 %.
- **Armed at any time it costs a quarter of the profit**: the morning's halts (the open's LULD bands) mostly fade back (the 1st up-halt's stopped trades
  −19 % held → −30 % stopped). **Armed from 11:00 it is free**: Σ unchanged (23,929 vs 23,832), the stopped trades the same held or stopped (−25 %), and the
  worst / CVaR cut (−952 → −423 %, −243 → −193 %): TPST −952 → −176, TDIC −663 → −77, NUZE −407 → −247, AHI −223 → −53, NUKK −218 → −109.
- With a 15:00 time stop: 24,442 · PF 1.79 · worst −385 — the best variant (⚠ ~20 variants tried today on one book: 1.73–1.79 are all within noise; the robust
  readings are "late-armed stops are free, early ones cost").
- Still uncovered: the 09:30–11:00 squeezers (MSGM −423, MGOL −336, MEDS −244, PHUN −208) and the haltless afternoon grinds (HUDI, INV, VERO: 0 up-halts; M2 · BRK
  13:00 catches HUDI / INV).
- Live: the OMS has the LULD / halt messages, so the real halt replaces the proxy (and the reopen auction the \$5k fill).

### §49l — other ENTRIES: short the squeeze at +T %, and the news fade's z entry (2026-12-24, user: "maybe … we should actually be entering up 50% from 4am and putting a stop 50-100% above that … I'd like to keep my losses under 100% if possible, 400% is still way too much. Also, should we be looking for a lot of trading activity in the premarket spikers and only entering when it starts to fade like we do with news spikers?")

`scripts/news/ah_spikers_add.py` (build 24 s → `data/news/ah_spikers/add.parquet`; report → `data/news/ah_spikers/add.md`). The real ≥ +50 % book (3,565). A: the trigger = a 1 s VWAP
≥ the 04:00 entry × (1 + T) (or \$250k traded at or above it), short at the \$5k VWAP from the next second (to 15:30); a hard stop at the NEW entry × (1 + s).
B: every minute from 04:09, z = (ln the last 1 s VWAP − the VW mean of ln price) / the VW s.d. (since 04:00 / the past 9 / 30 min); continuous = < 60 s without a
print in the past 9 min; the first z ≤ −1.15 → short. Exits: the close, or "h" = the 1st up-halt from 11:00 (§49k) or out 15:00. trades · Σ % · PF · worst · CVaR 1 % ·
trades < −100 % (gross):

| entry | stop | exit h | PF 2016–20 / 2021–23 / 2024–26 |
|---|---|---|---|
| the 04:00 short (reference) | none | 3,565 · 24,442 · 1.79 · −385 · −190 · 62 | 1.51 / 2.02 / 1.78 |
| **A +50 % (\$250k)** | none | 740 · 11,835 · **3.20** · −196 · −143 · 9 | 3.67 / 2.96 / 3.20 |
| A +50 % (\$250k) | +50 % | 740 · 5,257 · 1.53 · −143 · −90 · 3 | 1.63 / 1.85 / 1.43 |
| A +50 % (\$250k) | +100 % | 740 · 7,605 · 1.85 · −150 · −122 · 54 | 2.04 / 2.71 / 1.64 |
| **A +100 % (\$250k)** | none | 321 · 7,063 · **5.09** · −141 · −99 · 1 | 8.16 / 3.57 / 5.35 |
| **A +100 % (\$250k)** | **+50 %** | 321 · 3,729 · 1.96 · **−67** · −61 · **0** | 2.02 / 2.45 / 1.83 |
| A +100 % | +100 % | 333 · 5,238 · 2.48 · −182 · −132 · 23 | 3.85 / 2.30 / 2.37 |
| A +25 % | none | 1,489 · 18,857 · 2.53 · −282 · −168 · 25 | 2.33 / 2.93 / 2.45 |
| 04:00 + A +100 % (stop +100 %), both | | 3,565 · 29,680 · 1.97 · −500 · −257 · 68 | 1.78 / 2.17 / 1.96 |
| B z past 9 min · continuous · to 09:30 | none | 1,670 · 16,607 · 2.16 · −353 · −190 · 28 | 2.24 / 3.28 / 2.02 |
| B z past 9 min (not continuous) | none | 3,559 · 24,672 · 1.84 · −353 · −187 · 58 | 1.91 / 2.35 / 1.69 |
| B z since 04:00 / past 30 min (continuous, to 11:00) | none | 1,717 · 1.85 · −393 / 2,005 · 2.02 · −393 | |

- **Shorting the squeeze is the better trade**: once a name is +50 % over the 04:00 price (with \$250k traded there) the short makes PF 3.20, at +100 % PF 5.09,
  worst −196 / −141 % with the halt + 15:00 exit and NO stop; every era agrees. It trades less (740 / 321 days of 3,565) but its tail is a third of the 04:00
  short's. The causal rule only waits; it does not know the future.
- **The user's < 100 % loss line is met by A +100 % with a +50 % hard stop**: worst −67 %, no trade below −100 %, PF 1.96 (321 trades) — and the stop again costs
  half the profit (7,063 → 3,729: a squeezed name squeezes further, then fades). A +50 % with a +50 % stop: worst −143 %, 3 below −100 %, PF 1.53.
- Adding the squeeze short TO the 04:00 short lifts the book (1.79 → 1.97, Σ 24,442 → 29,680) but keeps the 04:00 short's tail (worst −500 %).
- **B, the news fade's entry**: the continuous tape + z ≤ −1.15 over the past 9 min (to 09:30) — PF 2.16 on 1,670 days vs 1.79, entering a median +3 % over the
  04:00 price; its tail is the 04:00 short's (−353 %). The continuous condition is what helps (non-continuous: 1.84).
- ⚠ POM 2026-11-27 ($2.91 → $33.65 in two seconds at 07:02, the close $2.90): a burst of erroneous prints — the "−1,052 %" stop rows are it; a real stop would not fill there.
- ⚠ ~70 variants on one book today: read the families (squeeze short ≫ 04:00 short; the stops halve the profit), not the decimals.

### §49m — the SESSION HIGH as the anchor (2026-12-24, user: "Let's use the session high as the anchor. What if we entered 3-9m after the session high with a stop some % above the session high. We could also require the continuity over the last few minutes to have some threshold")

`scripts/news/ah_spikers_hi.py` (build 34 s → `data/news/ah_spikers/hi.parquet`; report → `data/news/ah_spikers/hi.md`). A setup = a session high (the max 1 s VWAP since 04:00) that STANDS
k minutes; short at the \$5k VWAP from the high + k min, if the past k minutes printed in ≥ c of their seconds; stop = a 1 s VWAP ≥ the high × (1 + s); after a stop the
next setup may re-enter (≤ 3); entries 04:03–14:30; exit = the 1st up-halt from 11:00 or 15:00 (§49k). A day = the sum of its legs. Days · Σ % · PF · worst DAY · CVaR 1 % ·
days < −100 % (gross):

| variant | result | PF 2016–20 / 2021–23 / 2024–26 |
|---|---|---|
| the 04:00 short (reference) | 3,565 · 24,442 · 1.79 · −385 · −190 · 62 | 1.51 / 2.02 / 1.78 |
| **k 3 · stop +10 % · c 90 % · ≤ 3 re-entries** | 2,103 · 16,805 · **1.90** · −389 · **−118** · 11 | 2.59 / 3.20 / 1.71 |
| k 3 · stop +25 % / +50 % · c 90 % · ≤ 3 re-entries | 2,103 · 17,908 · 1.93 · −446 · −134 · 17 / 19,018 · 1.96 · −446 · −152 · 30 | |
| k 6 / k 9 · stop +10 % · c 90 % | 1,860 · 13,153 · 1.77 / 1,685 · 12,130 · 1.80 | |
| **k 3 · stop +10 % · c 90 % · NO re-entry** | 2,103 · 10,132 · 1.48 · **−74 · −60 · 0** | 1.69 / 1.79 / 1.42 |
| k 6 / k 9 · stop +10 % · no re-entry | 1,860 · 7,350 · 1.37 · −108 · 1 / 1,685 · 7,551 · 1.43 · −99 · 0 | |
| k 3 · stop +25 % · no re-entry | 2,103 · 13,298 · 1.58 · −481 · −98 · 2 | |
| k 3 · stop +10 % · c 90 % · anchored (the high ≥ +25 % over 04:00) | 1,221 · 11,923 · **2.10** · −344 · −122 · 5 | 2.75 / 3.10 / 1.88 |
| k 3 · stop +25 % · continuity 0 / 60 / 90 % | 3,565 · 1.59 / 2,592 · 1.78 / 2,103 · 1.93 | |
| (§49l) A +100 % · stop +50 % | 321 · 3,729 · 1.96 · −67 · −61 · 0 | 2.02 / 2.45 / 1.83 |

- **The continuity threshold is a real feature**: c 0 → 60 → 90 % lifts PF 1.59 → 1.78 → 1.93 (k 3, stop +25 %) — the news fade's "continuous" again.
- **k = 3 is best** (k 6 / 9 lose a fifth of the trades and some PF).
- **A tight stop works here, unlike over the 04:00 entry**: the high is the reference, so +10 % over it is a small distance; stopped and re-entered on the next
  standing high, k 3 · +10 % · c 90 % makes PF 1.90 with the lowest CVaR of any book today (−118 %). Its worst DAY is still −389 % (up to four legs, and gaps through
  the stop on halts).
- **The < 100 % loss line: k 3 · stop +10 % · c 90 % · no re-entry** — worst −74 %, CVaR −60 %, no day below −100 %, PF 1.48 on 2,103 days, Σ 10,132 (2.7 × §49l's
  +100 % squeeze short, which meets the same line with 321 days).
- ⚠ 2024–26, the bulk of the book, is the weakest era in every variant (1.42–1.88 vs 2.5–3.3 before); ~110 variants today on one book.

**§49m note — the POM 2026-11-27 spike was BUSTED** (user: "Were all the trades in this spike busted? Would our stops out have been reverted?"). The flat file's
`correction` field (8 = an original trade later cancelled, 10 = the cancel record, 1 / 12 = corrected; conditions look normal: 12, 14, 37, 41): 7,546 POM trades
**07:02:42 → 07:04:00.8**, \$3.84–\$55.71, on 13 venues, are 8; the cancel records came 09:31–12:45 (~2.5 hours later). In that window only 26 trades at ≤ \$3.84
(07:02:43) and 11 at \$5.22–\$6.00 (07:03) stood; from 07:04 the tape is clean (\$4.00–\$5.00, then a REAL run to \$7.43 at 07:11). The NBBO moved with the trades
(bid / ask \$3.64 → \$32–35 by 07:02:45 → \$6.92 by 07:03:19): a real sweep through an empty book, ruled clearly erroneous. So a stop would have fired and its fill
(\$10–34) would have been busted, the position restored ~2.5 hours later; the leg's real stop was hit by the clean tape from 07:04 (\$4–5: about −50 to −70 %, not
−379 %). The 1 s bars keep code-8 prints (`TradingEdge.Orb/Bars.fs` has no `correction` filter; the code-10 cancels fall to the 50 ms cap). Market-wide that day:
8,708 busted trades on 829 tickers. ⏭ (later, the user's call) drop `correction` ≠ 0 from the research bars; how the OMS / brokers report a busted fill.

### §49n — the session-high short with a TIGHTER STOP and a DISTANCE FILTER, by re-entries (2026-12-24, user: "Run the tighter stop and the distance filter with re-entries")

`scripts/news/ah_spikers_hi2.py` (build 20 s → `data/news/ah_spikers/hi2.parquet`; report → `data/news/ah_spikers/hi2.md`). §49m's k 3 · continuity 90 % · halt 11 + 15:00; the stop
= min(the high × 1.10, the entry × (1 + q)); the distance filter skips a setup whose high is > D over the last 1 s VWAP at the signal; 0–3 re-entries. Days · Σ % · PF · worst
day (excl. POM 11-27, busted) · worst leg · CVaR 1 % · days < −100 % · PF 2016–20 / 2021–23 / 2024–26 (gross):

| stop · distance · re-entries | result |
|---|---|
| high +10 % · any · 3 (§49m) | 2,103 · 16,805 · 1.90 · −389 (−164) · −379 · −118 · 11 · 2.59 / 3.20 / 1.71 |
| high +10 % · any · 0 (§49m) | 2,103 · 10,132 · 1.48 · −74 · −74 · −60 · 0 |
| high +10 % · ≤ 20 % · 1 | 1,905 · 13,426 · 1.77 · −65 · −45 · −59 · 0 · 2.44 / 2.46 / 1.62 |
| high +10 % · ≤ 20 % · 3 | 1,905 · 15,951 · 2.03 · −114 · −77 · −89 · 3 · 2.56 / 3.01 / 1.85 |
| high +10 % · ≤ 10 % · 3 | 1,406 · 10,473 · 1.92 · −91 · −77 · −76 · 0 |
| **high +10 % ∧ entry +15 % · any · 1** | 2,103 · 13,180 · 1.67 · **−62** · −47 · −43 · 0 · 2.04 / 2.45 / 1.53 |
| **high +10 % ∧ entry +15 % · any · 2** | **2,103 · 15,416 · 1.83 · −80 · −47 · −60 · 0** · 2.63 / 2.86 / 1.65 |
| high +10 % ∧ entry +15 % · any · 3 | 2,103 · 16,332 · 1.92 · −124 · −77 · −76 · 2 · 2.62 / 2.98 / 1.74 |
| high +10 % ∧ entry +15 % · ≤ 20 % · 1 / 2 / 3 | 1,905 · 12,609 · 1.74 · −55 / 15,027 · 1.95 · −107 · 1 / 15,553 · 2.02 · −107 · 2 |
| high +10 % ∧ entry +25 % · any · 2 / 3 | 2,103 · 15,564 · 1.80 · −120 · 1 / 16,427 · 1.89 · −143 · 5 |
| (reference) the 04:00 short · halt 11 + 15:00 | 3,565 · 24,442 · 1.79 · −385 · — · −190 · 62 |

- **Both fixes work and cost little**: capping the stop at the entry + 15 % makes the worst leg −47 % (−77 % only on a gap through it) and keeps 97 % of the
  uncapped profit at the same re-entries (16,332 vs 16,805 at 3); the distance filter ≤ 20 % does the same by skipping the stretched setups (15,951, PF 2.03).
- **The < 100 % line WITH re-entries: high +10 % ∧ entry +15 % · 2 re-entries** — worst day −80 %, worst leg −47 %, CVaR −60 %, no day below −100 %, PF 1.83,
  Σ 15,416 (92 % of §49m's 3-re-entry book, whose worst day was −389 %). With 1 re-entry: worst −62 %, PF 1.67. A 3rd re-entry adds ~6 % for days to −124 %.
- The POM bust no longer matters once the stop is capped by the entry (the worst day equals the worst excluding POM).
- vs the 04:00 short: 63 % of its Σ at a similar PF on 59 % of its days, with the worst day −80 % instead of −385 % and a CVaR a third as deep.
- ⚠ 2024–26 is the weakest era (1.53–1.85); ~160 variants on one book today.

### §49o — the CONTINUITY threshold (2026-12-24, user: "Could we increase the profit by not requiring trading continuity? I assume that for this we're using a strict continuity filter, right?")

`scripts/news/ah_spikers_hi2.py` (the c / quiet columns) → `data/news/ah_spikers/hi2.md`. §49n's stop (high +10 % ∧ entry +15 %), any distance, halt 11 + 15:00. The filter: the past
3 minutes printed in ≥ c of their 180 seconds (90 % = ≥ 162). Days · Σ % · PF · worst day · CVaR 1 % · PF 2016–20 / 2021–23 / 2024–26:

| continuity · re-entries | 1 | 2 | 3 |
|---|---|---|---|
| ≥ 0 % | 3,571 · 14,476 · 1.45 · −62 | 3,571 · 16,958 · 1.54 · −80 · 1.53 / 1.97 / 1.42 | 3,571 · 18,251 · 1.59 · −124 |
| ≥ 60 % | 2,592 · 14,656 · 1.61 | 2,592 · 16,644 · 1.71 · −80 | 2,592 · 18,026 · 1.81 |
| ≥ 75 % | 2,399 · 14,037 · 1.63 | 2,399 · 15,896 · 1.73 · −80 | 2,399 · 17,353 · 1.85 |
| **≥ 90 %** | 2,103 · 13,180 · 1.67 · −62 | **2,103 · 15,416 · 1.83 · −80 · 2.63 / 2.86 / 1.65** | 2,103 · 16,332 · 1.92 · −124 |

- Loosening adds days (+70 % at 0 %) and only ~10 % profit at a much lower PF (1.83 → 1.54).
- ⚠ A trap seen on the way: the 1,468 days traded ONLY without the filter make PF 4–5 — but "this day never prints a ≥ 90 % setup" is the FUTURE. On the days that do
  turn busy, the unfiltered version's early quiet entries are stopped as the name wakes up (Σ 15,416 → 296, 2 re-entries). As a causal system — only setups whose
  past 3 minutes printed in < 30 / 60 / 90 % of their seconds, every day — the QUIET setups make PF 1.01–1.16 and LOSE in 2024–26 (0.87–0.93). Run beside the 90 %
  system they add Σ (15,416 → 18,590 at < 90 %, 2 re-entries) at a lower PF (1.58) and a deeper tail (worst −120 %, 4 days < −100 %).
→ The strict filter stays: ≥ 90 % (≥ 75 % gives up little: 1.73 vs 1.83).

### §49p–q — SpikeFader's ENTRY RULES on the spikers' D+1 (2026-12-24, user: "The thing we should try next is using rules from the SpikeFader system for entries. That system looks for persistent trends to the upside before fading them"; "Yes, make the engine change and run it")

**The engine change** (`TradingEdge.SpikeFader/Program.fs`): `--session-start-sec` (the features' fold start and the bar query's lower bound; default 34200) and
`--allow-premarket-entry` (lifts the 09:45 guard only with every 09:45 gate off; warns that the recorded 09:45 columns are then lookaheads). **Control:** the defaults on
June 2026 (the s44 whitelist) are identical to the unchanged engine — 19,764 trips, 0 rows differing in 494 columns. (vs the September s47 corpus 19,788: older drift
from the 10-25 slim rebuild, not this change.) ⚠ The engine's default `--db` / `--sec-dir` still point at the pre-split superproject paths: pass `-d data/trading.db
-s data/intraday_1s_slim`.

**The run:** our 3,570 D+1 sessions as the candidates (`data/news/ah_spikers/sf_candidates.parquet` from the v2 candidate builder with no 09:45 floors:
`build_mr_candidate_1s.fsx -- --v2 data/v2 --out data/news/ah_spikers/cand_nofloor --min-dv 0 --min-bars 0 --full`), `--session-start-sec 14400 --entry-start-sec 14400
--allow-premarket-entry --min-barnum 0` → 220,706 sampler trips (104 s); `spikefader_reference.py --tag ah` → **8,458 SPEC trips on 278 days (8 %), the mc = 1 book
336 · PF 1.57 · worst −115 %** (its 9-minute-low exit). By the signal's hour: 04–07 PF 0.82, 07–09:30 1.24, **09:30–13 2.2–5.6**, 13–15 1.10 — SpikeFader works here in
the session, as designed.

`scripts/news/ah_spikers_sf.py` (§49p) / `ah_spikers_sfmix.py` (§49q) → `data/news/ah_spikers/{sf,sfmix}.md`:

| book | days | Σ % | PF | worst day |
|---|---|---|---|---|
| SpikeFader spec + its 9-min exit (mc = 1) | 278 | 824 | 1.57 | −115 |
| SpikeFader spec + OUR exits (capped stop, ≤ 2 re-entries, halt 11 + 15:00) | 278 | 1,087 | 1.42 | −47 |
| §49n session-high short on the SAME 260 days | 260 | **−2,815** | **0.46** | −64 |
| §49n alone, all days | 2,103 | 15,416 | 1.83 | −80 |
| §49n switched to SpikeFader's entries at the day's first SPEC signal | 2,121 | 14,498 | 1.76 | −80 |

- **SpikeFader's spec marks exactly the days the session-high short loses** (PF 0.46 there; 0.33 in 2024–26): the persistent uptrends.
- **But it marks them too late**: on those days the session-high legs BEFORE the first SPEC signal lose −4,166 %; after it, the session-high short's own entries make
  +1,351 % and SpikeFader's +433 %. Switching costs (15,416 → 14,498).
→ SpikeFader's entries add nothing over the session-high setups here. ⏭ (proposed) its PERSISTENCE counters (highs_300 / 600 / 180, slope_20m) on their own, earlier than
the full spec, as a FLAT signal for the session-high short.

### §49r — the session-high short leg by leg: a PERSISTENCE stand-aside, and the DISTANCE from 04:00 as a sizing feature (2026-12-24, user: "test the persistence counters as a stand-aside signal. Besides that I am wondering if the distance from the 4am price could serve as a sizing feature")

`scripts/news/ah_spikers_aside.py` → `data/news/ah_spikers/aside.md`, legs in `aside_legs.parquet`. §49n replayed leg by leg (3,589 legs on 2,103 days; Σ 15,416 reproduced).
The stand-aside time = the first SpikeFader engine trip (§49p's run: a new 1200-bar high passing its volat / speed / eff gates, features from 04:00) meeting the rule;
no session-high entry from then (FLAT: also cover the open leg then). Days · Σ % · PF · worst day · CVaR 1 % · PF 2016–20 / 2021–23 / 2024–26:

| stand aside on | stand aside | FLAT |
|---|---|---|
| none (§49n) | 2,103 · 15,416 · 1.83 · −80 · −60 · 2.63 / 2.86 / 1.65 | |
| any new 20-min high (the engine's gates; 2,399 days) | 1,651 · 9,567 · 1.68 · −47 | 4,243 · 1.53 |
| k300 ≥ 20 · k600 ≥ 45 (1,489 days) | 1,842 · 11,021 · 1.68 | 8,677 · 1.65 |
| k300 ≥ 40 (1,486 days) | 1,829 · 11,312 · 1.72 | 9,066 · 1.69 |
| k600 ≥ 90 / the spec's three counters (≈ 430–500 days) | ~2,040 · 13,300 · 1.73 | ~13,000 · 1.73 |
| the full SpikeFader SPEC (278 days) | 2,064 · 14,065 · 1.77 | 14,131 · 1.79 |
| slope 20 min ≥ 30 bp/min · slope 5 min ≥ 0 | 1,705 · 9,806 · 1.67 | 5,472 · 1.53 |

- **No persistence rule helps**: every one costs Σ AND PF (the least harmful, the full spec, 15,416 → 14,065–14,131); the looser the rule, the earlier it fires and the more
  it costs — the persistent days still carry profitable legs, and the bad legs come before the counters build. → The session-high short keeps trading through them.

**Sizing by the distance of each leg's entry above the 04:00 price** (all legs; mean % · PF · worst leg · PF by era (legs)):

| entry vs 04:00 | legs | mean · PF | worst leg | 2016–20 / 2021–23 / 2024–26 | 1st legs · re-entries |
|---|---|---|---|---|---|
| −25–0 % | 816 | +2.48 · 1.30 | −29 | 1.43 (3) / 1.90 (47) / 1.27 (766) | 1.34 · 0.76 |
| 0–25 % | 1,533 | +4.00 · 1.50 | −47 | 1.41 / 2.20 / 1.39 | 1.55 · 1.41 |
| 25–50 % | 664 | +4.93 · 1.58 | −36 | 2.08 / 1.62 / 1.52 | 1.67 · 1.53 |
| 50–100 % | 429 | +6.46 · 1.71 | −37 | 1.48 / 1.81 / 1.73 | 1.78 · 1.68 |
| ≥ 100 % | 146 | +8.45 · 1.94 | −23 | 5.46 (19) / 3.33 (28) / 1.40 (99) | 3.01 · 1.69 |

- **The distance is a monotone sizing feature on the whole book** (PF 1.30 → 1.94), and 2024–26 agrees up to +100 % (1.27 → 1.39 → 1.52 → 1.73; ≥ 100 % 1.40 on 99 legs);
  2021–23 is not monotone. The far legs are mostly re-entries (the stock squeezed first).
- Sized by the bins' PF − 1 (in-sample; mean weight 1): Σ 15,416 → 17,004, PF 1.83 → 1.91, but the worst day −80 → −107 % and CVaR −60 → −86 % (the heavy legs come
  in clusters on squeeze days). ⏭ A capped weight (e.g. 0.5× below 04:00 … 1.5× above +50 %) to stay under −100 %.

### §49s — SpikeFader's persistence ANCHORED at each session high (2026-12-24, user: "anchor their end to the last session high and see if shorting after persistent uptrends for example works better than any random high like we're doing now")

`scripts/news/ah_spikers_persist3.py` → `data/news/ah_spikers/persist3.md`, legs in `persist3_legs.parquet`. For each §49n setup, at the high's bar, on present 1 s bars from 04:00:
kN = new N-bar highs since the last new N-bar low (an approximation of the engine's leg counters), sl1200 / sl300 = the OLS slope of ln vwap per bar (30 bp/min = 5e-5).
The features at the high: k300 median 27 (p90 86), k600 22 (p90 98), sl1200 1.4e-4 (≈ 85 bp/min).

§49n's legs by the feature (PF; 2024–26): k300 < 10 1.60 (1.57) vs ≥ 40 1.45 (1.29); **k600 < 20 1.64 (1.59) · 20–45 1.35 (1.07) · 45–90 1.28 (1.12) · ≥ 90 1.70 (1.69)**;
sl1200 and sl300 flat (1.40–1.48) except a falling 5-minute slope (22 legs, 0.46).

The system taking only the setups meeting a condition (days · Σ % · PF · worst day · CVaR 1 % · PF 2016–20 / 2021–23 / 2024–26):

| entry condition at the high | result |
|---|---|
| all (§49n) | 2,103 · 15,416 · 1.83 · −80 · −60 · 2.63 / 2.86 / 1.65 |
| k300 ≥ 40 / k180 ≥ 15 / k300 ≥ 20 (a persistent run) | 1,155 · 6,724 · 1.65 · −108 / 1,488 · 9,181 · 1.68 / 1,383 · 8,116 · 1.65 |
| sl1200 ≥ 30 bp/min | 1,186 · 7,296 · 1.69 · −191 |
| **k600 ≥ 90** | 489 · 3,438 · **1.87** · −58 · −52 · 2.26 / 1.79 / **1.85** |
| the spec's counters (k300 ≥ 40 · k600 ≥ 90 · k180 ≥ 15) | 419 · 3,003 · 1.90 · −58 · −51 · 2.15 / 1.84 / 1.89 |
| **k600 < 20 or ≥ 90 (skip the middle)** | 1,818 · 13,176 · **1.89** · −80 · −54 · 2.41 / 2.21 / **1.83** |
| k600 20–90 (the middle only) | 1,173 · 4,912 · 1.45 · −108 · −62 · 1.83 / 2.60 / 1.24 |

- **"After a persistent uptrend" is not better than any standing high in general**: a long run of 300-bar highs (k300 ≥ 40) or a steep 20-minute slope makes PF 1.65–1.69
  vs 1.83 for every high.
- **But k600 is U-shaped**: a FRESH high (k600 < 20: no prior 10-minute trend) and a very PERSISTENT one (k600 ≥ 90, SpikeFader's own floor) fade well; the middle
  (20–90: a trend under way, not exhausted) is the weak part — 2024–26 PF 1.07–1.24. Skipping it: PF 1.83 → 1.89 and 2024–26 1.65 → 1.83 for 85 % of the profit.
- ⚠ The U-shape was found by inspecting this table (~40 cells, ~200 variants today): an out-of-sample check (the 2026 days after 09-04, or the live book) before it counts.

### §49t — the session-high short's ENTRY TIMING (2026-12-24, user: "wait 2m after the session high and only short when stock makes a new 3m low? We should also test straight entries 1m, 1.5m, 2m and 2.5m after the last session high")

`scripts/news/ah_spikers_k.py` → `data/news/ah_spikers/k.md`. §49n's stop / re-entries / exits; days · Σ % · PF · worst day · CVaR 1 % · PF 2016–20 / 2021–23 / 2024–26:

| entry | result |
|---|---|
| straight 1 min (continuity 90 % over 1 min) | 2,320 · 15,601 · 1.71 · −79 · −59 · 1.52 / 2.23 / 1.62 |
| straight 1.5 min | 2,255 · 14,780 · 1.69 · −66 · −57 · 1.66 / 2.26 / 1.59 |
| straight 2 min | 2,205 · 14,626 · 1.71 · −70 · −57 · 1.84 / 2.58 / 1.57 |
| straight 2.5 min | 2,150 · 14,609 · 1.75 · −70 · −58 · 1.96 / 2.52 / 1.62 |
| **straight 3 min (§49n)** | **2,103 · 15,416 · 1.83 · −80 · −60 · 2.63 / 2.86 / 1.65** |
| 2 min, then a new 3-minute low (no continuity) | 3,571 · 15,159 · 1.46 · −107 · −59 · 1.54 / 1.94 / 1.33 |
| 2 min, then a new 3-minute low (continuity 90 % over 3 min) | 1,921 · 12,009 · 1.68 · −109 · −61 · 2.30 / 2.50 / 1.53 |

- **3 minutes stays the best wait**: PF rises with the wait (1.69–1.71 at 1–2 min → 1.75 → 1.83); 1 minute makes the same Σ on more days at a lower PF. The early eras
  gain most from waiting (2016–20 1.52 → 2.63); 2024–26 is flat (1.57–1.65).
- **The new-3-minute-low trigger is worse**: it enters lower (after the break) and gives back the edge (PF 1.46 / 1.68), with days to −109 %.

### §49u — TIGHTER STOPS with MORE RE-ENTRIES on the session-high short (2026-12-24, user: "keep the 3m wait, but let's try testing even tighter stops with more retries"; "What about `high ∧ entry + 5 % · 8`. What if we increased the retries even further to something like 10 or 12?")

`scripts/news/ah_spikers_tight.py` / `ah_spikers_tight2.py` → `data/news/ah_spikers/{tight,tight2}.md`. The stop = min(the high × (1 + a), the entry × (1 + q)); k 3 · continuity 90 % ·
halt 11 + 15:00. ⚠ BIYA 2026-10-07 (28,297 busted trades \$2.52–\$37.10, a fake spike \$5 → \$28 at 08:20:48) and POM 2026-11-27 are BUSTED days (§49m note): a leg open in
the busted spike "covers" at \$10–30 — the −211 … −235 % days of the 5+-re-entry rows are BIYA alone. Without the two (legs · Σ % · PF · worst day · net PF at 0.3 / 1 % a leg
· PF 2016–20 / 2021–23 / 2024–26):

| stop · re-entries | result |
|---|---|
| ⭐ §49n: high +10 % ∧ entry +15 % · 2 | 3,586 · 15,463 · 1.84 · −80 · 1.76 / 1.59 · 2.63 / 2.86 / 1.66 |
| high +10 % ∧ entry +15 % · 3 / 5 / 8 | 1.94 · −103 / 2.08 · −111 / 2.11 · −136 |
| high +10 % ∧ entry +10 % · 5 | 4,506 · 15,997 · 2.00 · −79 · 1.85 / — |
| high +10 % ∧ entry +7.5 % · 5 | 4,831 · ~14,900 · 1.99 · −69 · 1.83 / — |
| **high +5 % ∧ entry +5 % · 8** | **5,331 · 14,103 · 2.05 · −72 · 1.87 / 1.53 · 2.80 / 2.87 / 1.89** |
| high +5 % ∧ entry +5 % · 10 / 12 / 15 | 14,225 · 2.07 · −81 / 14,334 · 2.09 · −77 / 14,355 · 2.09 · −75 |
| high ∧ entry +5 % · 8 / 10 / 12 / 15 (the stop AT the high) | 13,664 · 2.01 · −65 / 13,750 · 2.03 / 13,989 · 2.06 / 14,042 · 2.07 · −70 |
| ≥ \$1 at 04:00: §49n / +5 % ∧ +5 % · 8 / · 15 | 10,523 · 1.91 · −72 / 9,424 · 2.10 · −65 / 9,573 · 2.14 · −75 |

- **More re-entries help when every leg is small**: with the +5 % stop, 2 → 8 lifts Σ 10,695 → 14,103 and PF 1.75 → 2.05 at the same worst day; past 8 almost nothing
  (14,355 at 15 — few days have that many setups: 41 days use 9 legs).
- **Tighter = more legs, lower win rate (52 % vs 66 %), higher PF, smaller tail**; the high's own cap (a = 0 / 5 / 10 %) matters little — the entry cap binds. The stop AT
  the high stops more often for slightly less (13,664 vs 14,103 at 8).
- Costs decide between them: at 0.3 % a leg +5 % ∧ +5 % · 8 wins (net 1.87 vs 1.76); at 1 % a leg §49n wins (1.59 vs 1.53). Sub-\$1 names are 32–35 % of the profit
  (< \$0.50 PF 1.96–2.27, \$0.50–1 the weakest, 1.48–1.78) and pay ~1 %+ a leg in per-share commissions; with a \$1 floor the tight version: PF 2.10, net 1.92, worst −65 %.

⚠ **§49u correction (2026-12-24):** the "without POM / BIYA" columns there removed BIYA only — POM's spike day is 11-25 (11-26 was Thanksgiving), not 11-26. Recomputed
with both out (keyed on D+1): §49n 15,511 · 1.84 · −80; high +10 % ∧ entry +15 % · 3 / 5: 16,524 · 1.95 · −103 / 17,754 · 2.09 · −111; high +10 % ∧ entry +10 % · 5 16,039 · 2.00
· −79; high +5 % ∧ entry +5 % · 8 / 12: 14,131 · 2.06 · −72 / 14,362 · 2.09 · −77 — the conclusions stand.

### §49v — a Z-SCORE STOP on the session-high short (2026-12-24, user: "let's use a z score based stop next. 3m since the high is enough data to calculate the standard deviations and place a stop 1-4 units above the entry"; "do a breakdown on the standard deviation value. If the entry price falls a lot since the high that might lead to the stops being very high")

`scripts/news/ah_spikers_zstop.py` → `zstop.md`; legs `ah_spikers_zlegs.py` → `zlegs.md`. sd = the VW s.d. of ln(1 s VWAP) over the 3 minutes since the high (the news fade's
statistic); the stop = the entry × exp(k · sd). Busted days (POM 11-27, BIYA 10-07) out. The stop's distance: k 1 median 2.9 %, k 2 5.8 %, k 3 8.8 % (p90 19.6 %), k 4 12.3 %.
Legs · Σ % · PF · worst day · worst leg · net PF at 0.3 / 1 % a leg · ≥ \$1 Σ · PF:

| stop · re-entries | result |
|---|---|
| §49n: high +10 % ∧ entry +15 % · 2 | 3,583 · 15,511 · 1.84 · −80 · −47 · 1.76 / 1.59 · 10,571 · 1.92 |
| high +5 % ∧ entry +5 % · 8 (§49u) | 5,326 · 14,131 · 2.06 · −72 · −32 · 1.88 / 1.53 · 9,452 · 2.11 |
| z 1 sd · 8 | 5,694 · 10,758 · 1.91 · −55 · −32 · 1.70 / 1.32 |
| z 2 sd · 8 | 5,596 · 15,337 · 2.03 · −83 · −47 · 1.86 / 1.54 · 10,331 · 2.11 |
| z 3 sd · 2 / 5 / 8 | 13,655 · 1.75 · −100 / 17,153 · 2.05 · −116 / **5,304 · 17,934 · 2.15 · −108 · −65 · 1.99 / 1.68 · 12,852 · 2.37** |
| z 4 sd · 8 | 4,775 · 18,371 · 2.15 · −118 · −89 · 2.01 / 1.73 |
| **z 3 sd ∧ entry +10 % · 8** | **5,377 · 16,270 · 2.08 · −94 · −32 · 1.92 / 1.60 · 10,965 · 2.17** |
| z 3 sd ∧ entry +15 / +20 % · 8 | 17,309 · 2.12 · −108 · −47 / 17,694 · 2.14 · −108 · −47 |
| z 3 sd, skip if the stop > 20 / 30 % · 8 | 16,319 · 2.19 · −108 · −32 / 17,533 · 2.18 · −108 · −47 |

- **A volatility-scaled stop beats a fixed one at 3 sd**: PF 2.15 and the most profit of the variants (17,934; net 1.68 at 1 % a leg vs 1.53–1.59), every era (3.17 / 3.38 / 1.94).
- **The user's worry holds**: sd follows the drop from the high (corr −0.89), so a deep pullback widens the stop. By the stop's distance (z 3 legs): 0–5 % PF 1.62 · 5–10 % 1.49 ·
  10–15 % 1.58 · 15–20 % 1.96 · 20–30 % 1.46 · **≥ 30 % 1.28, worst leg −65 %** (103 legs). Capping at the entry + 10 % cuts the worst leg to −32 % and the worst day to −94 %
  for 9 % of the profit; skipping the > 30 % setups keeps the profit (17,533, PF 2.18) and caps the leg at −47 %.
- The −108 % worst day of the uncapped / wider-capped versions is a multi-leg day, not one wide leg.

**§49v note — the BUSTED days in the book** (`scripts/news/ah_spikers_busts.py` → `data/news/ah_spikers/busts.parquet`: correction-8 trades per (ticker, D+1) from the bulk tape).
401 of the 3,571 days have a busted trade, almost all a handful; **≥ 100 on 8 days, three large: BIYA 2026-10-07 (28,297, \$2.52–\$37.10), AMC 2021-01-27 (17,629, \$12.31–\$19.22),
POM 2026-11-27 (7,547, \$3.00–\$55.71)**; JANX 2024-02-27, MRIN / BLMZ 2025-05-06, MEDS 2026-11-20, GME 2021-02-25 (111–148). Without the 8 (legs · Σ % · PF · worst day · worst leg
· net PF 0.3 / 1 % · ≥ \$1 Σ · PF · PF by era):

| stop · re-entries | result |
|---|---|
| §49n: high +10 % ∧ entry +15 % · 2 | 3,569 · 15,553 · 1.85 · −80 · −47 · 1.77 / 1.60 · 10,640 · 1.93 · 2.63 / 2.88 / 1.67 |
| high +5 % ∧ entry +5 % · 8 | 5,303 · 14,203 · 2.07 · −72 · −32 · 1.89 / 1.54 · 9,513 · 2.13 · 2.80 / 2.91 / 1.90 |
| z 3 sd · 8 | 5,280 · 17,977 · 2.16 · −108 · −65 · 2.00 / 1.68 · 12,922 · 2.39 · 3.17 / 3.42 / 1.95 |
| z 3 sd ∧ entry +10 % · 8 | 5,353 · 16,297 · 2.09 · −94 · −32 · 1.93 / 1.61 · 11,023 · 2.18 · 2.89 / 3.33 / 1.88 |
| **⭐ z 3 sd ∧ entry +20 % · 8 (the user's choice, 2026-12-24)** | **5,294 · 17,737 · 2.15 · −108 · −47 · 1.99 / 1.67 · 12,609 · 2.36 · 3.05 / 3.46 / 1.93** |
| z 3 sd, skip if the stop > 30 % · 8 | 5,188 · 17,576 · 2.19 · −108 · −47 · 2.03 / 1.70 · 12,264 · 2.39 · 3.20 / 3.39 / 1.98 |

The conclusions stand. Live, busted prints are invisible when they print (no correction flag on the feed): a stop can trigger on them and its fill be busted hours later. The OMS
has `ExecCorrected` (IBKR only); Alpaca's docs say nothing about busts — asked Alpaca support 2026-12-24. ⏭ the research 1 s bars without correction ≠ 0 (left for later);
the \$1 floor (left for later).

### §49w — PAUSE the stop on a blast-through (2026-12-24, user: "test whether just pausing the stop for a few minutes if the trade blasts through our entry by some threshold would also be a viable approach")

`scripts/news/ah_spikers_pause.py` → `data/news/ah_spikers/pause.md`. §49v's system (z 3 sd ∧ entry +20 % · 8). When the stop first triggers on a 1 s VWAP ≥ the entry × (1 + J), the cover
waits P minutes; then it covers if the last 1 s VWAP is still ≥ the stop, else the leg goes on (one pause a leg). Busted days IN / OUT (the 8 with ≥ 100 busted trades):

| pause | busted days IN: Σ · PF · worst day · BIYA / POM / AMC | OUT: Σ · PF · worst day · worst leg |
|---|---|---|
| none (§49v) | 17,373 · 2.09 · −235 · −235 / −86 / −17 | 17,737 · 2.15 · −108 · −47 |
| +30 % → 1 / 2 min | 17,382 · 2.10 · −207 · −207 / −86 / −17 | 17,718 · 2.14 · −108 · −73 |
| **+30 % → 3 min** | 17,504 · 2.11 · **−108** · −90 / −86 / −17 | 17,723 · 2.14 · −108 · −73 |
| +30 % → 5 min | 17,112 · 2.06 · −511 · −511 / … | 17,751 · 2.15 · −108 · −73 |
| **+50 % → 3 min** | **17,518 · 2.11 · −108 · −90 / −86 / −17** | **17,737 · 2.15 · −108 · −47 (identical to none)** |
| +50 % → 1 / 2 / 5 min | −207 / −207 / −511 (BIYA) | identical to none |
| +75 % → any | identical to none (BIYA's trigger was under +75 %) | identical to none |

- **A 3-minute pause on a +50 % blast-through is free on the real days** (no real leg triggered its stop 50 % over the entry: the OUT book is identical) **and takes BIYA's busted
  spike from −235 to −90 %** — the worst day with the busts in becomes the real one (−108 %). POM stays −86 % (its fake spike lasted 78 s; at the pause's end the REAL price
  was over the stop: that is POM's real loss). AMC is unaffected.
- **The length matters and is fragile**: 1–2 minutes end inside BIYA's busted window (−207 %); 5 minutes lands on a later busted print (−511 %). J = +30 % also catches real
  blast-throughs and makes one worse (worst leg −47 → −73 %).
- ⚠ Fitted on two busted days. The general rule it points to: never cover INTO a print far above the stop — wait for the tape to confirm it (a time-based check, or a
  price that holds over the stop for N seconds).

### §49x — the stop must HOLD before it covers (2026-12-24, user: "require the price to hold above the stop for some number of seconds, instead of using a fixed wait … let's try that")

`scripts/news/ah_spikers_hold.py` → `data/news/ah_spikers/hold.md`. §49v's system. When the stop triggers at t, cover (the \$5k VWAP from t + H + 1) only if every 1 s VWAP in (t, t + H]
stays ≥ the stop; one under it voids the trigger and the stop watches again. Applied to every trigger, or only to blast-throughs (≥ the entry × (1 + J)). Busted days IN / OUT:

| hold | IN: Σ · PF · worst day · BIYA / POM / AMC | OUT: Σ · PF · worst day · worst leg · CVaR 1 % |
|---|---|---|
| none (§49v) | 17,373 · 2.09 · −235 · −235 / −86 / −17 | 17,737 · 2.15 · −108 · −47 · −82 |
| every trigger holds 10 / 30 / 60 / 120 s | worst −962 / −578 / −159 / −184 | 2.13 · −123 / 2.10 · −225 / 2.06 · −159 / 2.03 · −184 |
| triggers ≥ +30 % hold 10–120 s | worst −224 … −363 (BIYA) | 2.14–2.15 · −108 · worst leg −57 … −73 |
| **triggers ≥ +50 % hold 10 / 30 / 60 / 120 s** | **17,518 · 2.11 · −108 · −90 / −86 / −17 (all four the same)** | **identical to none** |

- **A hold on blast-throughs (≥ +50 % over the entry) is the robust form of §49w's pause**: every hold length 10–120 s gives the same book — BIYA's busted spike −235 → −90 %, the real
  days untouched (no real stop triggers that far over the entry). The fixed 3-minute pause got the same only at 3 min (1–2 / 5 min failed).
- **Holding EVERY trigger is harmful**: the real stops then cover later and higher (worst day −159 … −225 %, CVaR −100 … −117 %), and short holds can land the cover inside a
  busted window (BIYA −962 % at 10 s).
- J = +30 % reaches real blast-throughs (worst leg −47 → −57 … −73 %) and does not fix BIYA.
→ The candidate live rule: a stop trigger more than 50 % over the entry must hold over the stop for ≥ 10 s before the cover is sent (fitted on two busted days; free on the rest).

### §49y — a MEDIAN stop (2026-12-24, user: "to avoid getting stopped out on these future busts in a principled way … use the median price over some window like 30-60s"; "Yes, run the median stop test")

`scripts/news/ah_spikers_median.py` → `data/news/ah_spikers/median.md`. §49v's system; the stop compares the rolling median of the 1 s VWAPs over the past W seconds (clock time) with its level.
(Online, a window of ≤ 60 one-second values needs only a sorted array with binary insert / delete; two heaps with lazy deletion or a tick-indexed Fenwick tree for print-level windows.)

| stop on | busted days IN: Σ · PF · worst day · BIYA / POM / AMC | OUT: Σ · PF · worst day · worst leg · CVaR 1 % · net PF 0.3 / 1 % · ≥ \$1 Σ · PF |
|---|---|---|
| the 1 s VWAP (§49v) | 17,373 · 2.09 · −235 · −235 / −86 / −17 | 17,737 · 2.15 · −108 · −47 · −82 · 1.99 / 1.67 · 12,609 · 2.36 |
| §49x: + blast-throughs ≥ +50 % hold 10 s | 17,518 · 2.11 · −108 · −90 / −86 / −17 | identical to §49v |
| 10 s median | 17,596 · 2.10 · −500 · −500 / −83 / −21 | **18,222 · 2.19 · −114 · −52 · −86 · 2.03 / 1.72 · 13,273 · 2.47** |
| 15 s median | 17,458 · 2.08 · −467 · −467 / −81 / −23 | 18,054 · 2.16 · −112 · −47 · −87 · 2.01 / 1.70 |
| 30 s median | 16,858 · 2.00 · −745 · −745 / −92 / −22 | 17,756 · 2.12 · −124 · −61 · −93 |
| 60 s median | 16,664 · 1.96 · −576 · −447 / −576 / −16 | 17,729 · 2.10 · −226 · −168 · −101 |

- **A median does NOT protect against the busts — it makes them worse**: BIYA −235 → −447 … −745 %, POM −86 → −576 % at 60 s. The busted prints last longer than half of every window
  (POM ~50 s, BIYA's elevated prints longer), so the median crosses the stop LATER, deeper into the fake spike, and the cover fills higher.
- **On the real days a short (10 s) median helps a little**: Σ 17,737 → 18,222, PF 2.15 → 2.19, net 1.72 at 1 % a leg, ≥ \$1 PF 2.47 — it skips single-print stop triggers — for a
  worst day −108 → −114 %. Longer medians lag the real stops (60 s: worst day −226 %).
→ For the busts the §49x hold stays the rule. ⏭ (proposed) the 10 s median for the real stops + the §49x hold on blast-throughs, together.

⚠ **§49x / §49y clarification (2026-12-24, user: "Didn't we do a test where we held for 10s … I am not sure if that is consistent"):** under §49v's system POM 2026-11-27's 4th leg was
stopped on REAL prints at 07:02:26 (16 s before the busted window, 07:02:42–07:04:00), so no leg was open in the fake spike — POM's −86 % is five real stopped legs
(−20 / −7 / −7 / −22 / −29 %), and the hold was never tested on it. Its 5th leg was SET UP by the fake \$33.79 high (07:02:46) and entered at 07:05:47 on real prices. Had a leg been
open, POM's busted prints stayed over any such stop for ~50 s: the 10 s hold would have passed and covered at busted prices — the hold handles a SHORT fake spike (BIYA's fell
back under the stop within seconds), not a long one. The real defences are on the OMS side: undo a busted fill (trade_bust / position reconciliation).

### §49z — a LONG median with a TIGHTER stop (2026-12-24, user: "What if in that case we used a 120s median with a tighter stop level for our exit?")

`scripts/news/ah_spikers_median2.py` → `data/news/ah_spikers/median2.md`. The stop compares the rolling median of the 1 s VWAPs over W s with entry × (1 + min(exp(k · sd) − 1, cap)).

| stop on · level | busted IN: worst day · BIYA / POM / AMC | OUT: Σ · PF · worst day · worst leg · CVaR 1 % · net PF at 1 % |
|---|---|---|
| the 1 s VWAP · z 3 ∧ +20 % (§49v) | −235 · −235 / −86 / −17 | 17,737 · 2.15 · −108 · −47 · −82 · 1.67 |
| 120 s median · z 1 ∧ +10 / +20 % | −152 · −50 / −78 / −6 · −47 / −67 / −6 | 12,510 · 1.96 · −152 · −78 / 12,892 · 1.99 · −152 · −78 · 1.46 |
| 120 s median · z 1.5 ∧ +10 / +20 % | −233 / −230 (BIYA) | 14,413 · 1.98 · −145 · −85 / 15,097 · 2.02 · −155 · −85 |
| 120 s median · z 2 ∧ +10 / +20 % | −221 / −225 (BIYA) | 15,540 · 2.00 · −141 · −78 / 16,008 · 2.00 · −161 · −77 |
| 120 s median · z 3 ∧ +10 / +20 % | −224 / −245 (BIYA) | 16,658 · 2.05 · −140 · −87 / 17,389 · 2.05 · −158 · −78 |
| 90 s median · z 1.5 ∧ +10 % | −156 · −47 / −79 / −6 | 14,841 · 2.01 · −156 · −97 |
| 90 / 180 s median · z 2 ∧ +10 % | −256 / −160 (BIYA) | 16,033 · 2.05 · −144 · −96 / 14,955 · 1.96 · −133 · −74 |

- **The lag costs more than the busts do**: every long-median stop makes the real days WORSE — the worst day −108 → −133 … −161 %, the worst leg −47 → −74 … −97 %, PF 2.15 → 1.96–2.05 —
  because a real squeeze runs for the median's half-window before the stop sees it. A tighter level does not buy it back: at z 1 the stop fires on the noise (Σ −30 %).
- **Only the tightest levels skip BIYA** (z 1, or z 1.5 on 90 s: −235 → −47 … −50 %), at a cost of 15–30 % of the profit. POM's day (real stops) moves −67 … −92 %.
→ No: a median exit is a worse trade than the busts it guards against. The defence stays on the OMS side (undo a busted fill); in research, drop correction ≠ 0 from the bars.

### §49aa — the FIRST session-high setup held WITHOUT a stop, vs the 04:00 short (2026-12-24, user: "what would entering on the first 3m since high setup and holding for the rest of the day without a stop look like. Would it be better than entering at 4am?")

`scripts/news/ah_spikers_first.py` → `data/news/ah_spikers/first.md`. Busted days out (3,563 days). The first high that stands 3 min (continuity 90 %: 2,095 days, median entry 04:05, +5.1 % over the
04:00 price; no filter: every day, median 04:03, −0.8 %). Days · Σ % · PF · worst · CVaR 1 % · days < −100 % · PF 2016–20 / 2021–23 / 2024–26:

| entry · exit | the close | the 1st up-halt from 11:00 or 15:00 |
|---|---|---|
| the 04:00 short (all days) | 3,563 · 23,976 · 1.74 · −952 · −243 · 60 · 1.64 / 1.79 / 1.75 | 24,589 · 1.80 · −385 · −190 · 62 · 1.51 / 2.05 / 1.79 |
| **first setup, no filter** | **3,563 · 27,072 · 1.90 · −841 · −234 · 57 · 1.95 / 2.21 / 1.80** | **27,652 · 1.96 · −398 · −185 · 54 · 1.81 / 2.52 / 1.84** |
| **first setup, continuity 90 %** | 2,095 · 22,781 · **2.26** · −769 · −239 · 33 · 3.04 / 2.45 / 2.18 | 22,945 · **2.38** · −398 · −174 · 31 · 2.84 / 3.48 / 2.19 |
| … the 04:00 short on those 2,095 days | 2,614 · 1.09 · −952 · −305 · 58 | 2,685 · 1.10 · −385 · −219 · 60 |
| (§49v) the session-high short with the z-stop, ≤ 8 re-entries | 17,737 · 2.15 · −108 · −82 · (h) | |

- **Waiting for the first standing high beats 04:00, unstopped**: without a filter (median 3 minutes later, about the same price) Σ +13 %, PF 1.74 → 1.90 (1.80 → 1.96 with the halt / 15:00
  exit), every era. With the 90 % continuity filter PF 2.26 / 2.38 on 59 % of the days.
- **The continuity split is stark**: on the days a busy first setup forms, the 04:00 short makes almost nothing (PF 1.09–1.10, CVaR −305 %) — the stock ran up from 04:00 on a busy tape first —
  while shorting that setup makes PF 2.26–2.38. The 04:00 short's profit is the quiet days (Σ ~21,400 of 23,976).
- **The tail stays unstopped**: worst −398 … −841 %, CVaR −174 … −239 %, 31–57 days under −100 %. vs the stopped §49v: 77–78 % of that Σ at PF 2.15 with the worst day −108 %.
- Sizing (user 2026-12-24): a limit of 5 % of the account per short position — at 5 %, a −400 % day is −20 % of the account.

### §49ab — an UNDERWATER-TIME stop (2026-12-24, user: "What if we only exited if the price is above our entry for 3600 seconds?")

`scripts/news/ah_spikers_under.py` → `data/news/ah_spikers/under.md`. The session-high short (k 3 · continuity 90 % · ≤ 8 re-entries) with no price stop: a leg covers once every 1 s VWAP of the
past H seconds was ≥ its entry. Busted days out (legs · Σ % · PF · worst day · worst leg · CVaR 1 % · days < −100 % · net PF at 1 % · PF by era):

| stop · exit | result |
|---|---|
| z 3 sd ∧ entry +20 % (§49v) · halt 11 + 15:00 | 5,294 · 17,737 · 2.15 · −108 · −47 · −82 · 2 · 1.67 · 3.05 / 3.46 / 1.93 |
| no stop · halt 11 + 15:00 (= §49aa) | 2,095 · 22,945 · 2.38 · −398 · −398 · −174 · 31 · 2.21 · 2.84 / 3.48 / 2.19 |
| 600 s underwater · halt / close | 13,343 · 1.79 · −148 · −117 · −106 · 14 / 12,842 · 1.72 |
| 1800 s underwater · halt / close | 15,381 · 1.84 · −233 · −260 · −125 · 18 / 15,451 · 1.82 |
| 3600 s underwater · halt / close | 15,994 · 1.83 · −335 · −362 · −141 · 23 / 16,162 · 1.82 |

- **Worse than both a price stop and no stop**: PF 1.82–1.84 (3600 s) vs 2.15 / 2.38, and a deep tail (worst leg −362 %, 23 days under −100 %). It lets a real squeeze run for the whole
  hour and then covers near its top, and it also cuts the winners that spend an hour underwater before fading. Shorter windows cut the tail (600 s: worst −148 %) but take the edge (1.79).
- **It is immune to the busts** (BIYA / POM −15 / −1 % with busted days in): no fake spike lasts an hour. That is all it buys.

## §49ac — A capped cover on the stop (2026-12-25)

User: *"stop_level * (1 + cap * 2 ** ((current_sec - start_sec) / (20 * 60)))"*, the cap starting at about 40 % and doubling every 20 minutes, divided for longs, for all stops.
The system is §49v's choice (z 3 sd ∧ entry + 20 % · 8). Once the stop triggers (second t0, taken as start_sec), the cover never pays more than stop × (1 + c × 2^((t − t0)/1200)).
It's modelled as the \$5k VWAP of the 1 s seconds at or below the cap. Script: `scripts/news/ah_spikers_capcover.py`; output: `data/news/ah_spikers/capcover.md`.

| cover | busted days in: Σ % · PF · worst day | out: Σ % · PF · worst day | BIYA / POM / AMC |
|---|---|---|---|
| uncapped (§49v) | 17,373 · 2.09 · −235 | 17,737 · 2.15 · −108 | −235 / −86 / −17 |
| c = 20 % | 17,538 · 2.12 · −108 | 17,745 · 2.15 · −108 | −78 / −86 / −17 |
| c = 40 % | 17,504 · 2.11 · −108 | 17,737 · 2.15 · −108 | −104 / −86 / −17 |
| c = 80 % | = uncapped | = uncapped | −235 / −86 / −17 |

- **On real days it costs nothing.** With the busted days out, c = 20 % and c = 40 % match the uncapped book (c = 20 % is +8 %). No real stop needed more than about +20–40 % over its level.
- **BIYA 10-07:** two of its legs were hit, both by fake prints.
  - Leg 5's stop (3.085, triggered 08:20:47) was set off by BUSTED prints (code 8). The real prints that minute topped at 3.049. Uncapped, it covered at 5.107 inside the bust. Capped at 20 %, it waited out the bust and covered at 3.659 at 08:23:58. Capped at 40 %, it covered at 4.425 at 08:23:37. Both of those are real prints: after the bust BIYA really traded 3.45–5.69 until 08:24.
  - Leg 6's stop (4.140, triggered 11:00:50) was set off by CANCEL records (code 10, 3.05–29.69) while the real tape traded at 2.02–2.05. Uncapped, that's −99 %. Capped, it covers at 3.179 (+8 %).
  - ⚠ So the research 1 s bars carry code-10 cancel records as well as code-8 busted prints. Neither `Bars.fs` nor the OMS feed filters on `correction`. Whether the live websocket sends cancels as trades is unchecked.
- **POM 11-27:** the cap has no effect. No leg was open during its bust (leg 4 was stopped on real prints at 07:02:26, 11 s before it started). Its −86 % is real moves. Leg 5 was set up by the bust's fake high.
- **AMC 01-27:** no effect.

### §49ad The capped cover on the deep-discount offering short (2026-12-25)

User: *"How would the 20 and 40% caps work on the deep discount news shorts which did have some squeezes in the past?"*
The book is §36c's 89 borrowable fills (NewsWare 52 + Benzinga 37), with the production stop of §36f (a 1 s VWAP above min(1.10 × H2, 1.25 × ref10)).
Uncapped, the stop covers at the next bar's VWAP × 1.01. Capped, it covers at the first second at or below the cap, paying min(VWAP × 1.01, cap).
Script: `scripts/news/offering_short_capcover.py`; output: `data/news/pr_fill_nw/offering_capcover.md`.

| cover | \$ · PF (w/o top 3) · worst | stopped |
|---|---|---|
| no stop | 39,915 · 3.79 (3.11) · −5,084 | 0 |
| stop, uncapped | 40,852 · 4.19 (3.42) · −1,682 | 8 |
| stop, cap 20 % / 40 % | identical | 8 |

**The cap never binds here.** All 8 stops covered in the trade at or after the trigger second, 1–2 s later (ELOG 15 s: no trade in between), within 1–15 % of the stop level.
SBET's squeeze ran to 34.13 against a 13.57 stop, but it climbed second by second, so the cover filled at 13.83 at 08:00:44, long before the top.
A real squeeze moves through the stop continuously, and the cap only bites when the tape jumps more than 20 % within one second.
On these 1 s VWAPs that happened only in busted prints, so it costs nothing on the real books.

**§49ad (2) — the same with the real fill sim (the NewsStop 3 s maker ratchet on the NBBO, queue model; §36h's `pr_fill_sim`).**
I reran §36h's 17 stop covers (deep-discount 9 + reverse split 8) and BIYA's two stopped legs, with the ratchet's ceiling at +20 %, +40 % and none.
- Simplification: the ceiling is held CONSTANT, not doubling, and is measured from the NBBO mid at the stop second, not from the stop level.
- Events: `data/news/stop_maker/cover_events_cap.parquet`; output: `sim_cap.parquet`; log: `logs/news_stop_maker_cap_sim.log`.
- **The 17 news stops: identical under every ceiling.** The ratchet never climbed 20 % above the mid. The widest was ELOG: 0.940 against a 0.825 mid (+14 %), filled 1,494 s after the stop.
- **BIYA leg 5** (entry 2.884, stop triggered 08:20:47 by busted prints, mid then 3.235):
  - uncapped: 11.630 after 3 s, inside the bust. The quotes went up with the busted prints. That's −303 % before any bust reversal.
  - +40 %: 4.500 after 161 s (08:23:28), −56 %.
  - +20 %: 3.865 after 184 s (08:23:51), −34 %.
  - Both capped fills come after the bust window (08:20:02–08:23:00); between 08:23 and 08:24 the busted prints were only at 5.33–5.69.
- **BIYA leg 6** (entry 3.45, set off by cancel records at 11:00:50): the quotes were normal (mid 2.04), so every variant covers at 2.040 after 21 s (+41 %). Live, it only triggers if the feed passes cancels through as trades.

### §49af — the distance from yesterday's CLOSE beats the distance from 04:00 as a sizing feature (2026-12-25)

User: *"suppose we used the closing price of yesterday's trading instead, so the after-hours spike is included as well. Would that work better than merely using the distance from the 4 ET price?"*
The setup is the chosen system (§49v, with §49ac's 20 % cover cap), leg by leg: 5,294 legs on 2,095 days, busted days out.
Script: `scripts/news/ah_spikers_dist.py` (legs in `dist_legs.parquet`); output: `data/news/ah_spikers/dist.md`.

| entry vs yesterday's close | legs | PF | 2024–26 PF (legs) |
|---|---|---|---|
| < +50 % | 902 | 1.15 | 1.14 (815) |
| +50–100 % | 2,066 | 1.45 | 1.34 (1,660) |
| +100–150 % | 1,155 | 1.64 | 1.52 (879) |
| +150–200 % | 536 | 1.67 | 1.63 (388) |
| +200–300 % | 414 | 2.06 | 2.01 (303) |
| ≥ +300 % | 221 | 2.88 | 2.81 (165) |

- **Monotone in every era, and cleaner than d04.** d04 (the entry vs the 04:00 price) runs 1.26 → 2.29; the distance from the close runs 1.15 → 2.88. In 2024–26 alone it is 1.14 → 2.81.
- **The spike size alone is not the feature.** ah_ret (the after-hours high over the close) is not monotone: 1.45 / 1.62 / 1.62 / 1.48 / 1.85. The signal is how far the ENTRY sits above the close.
- **Sized by the bins' PF − 1**, fitted on 2016–23 and applied to 2024–26 out of sample (mean weight 1):

  | weights | 2024–26 Σ · PF · worst day | equal weights for comparison |
  |---|---|---|
  | distance from the close | 14,942 · 2.25 · −170 | 12,274 · 1.93 · −108 |
  | d04 | 13,834 · 2.15 · −162 | |

  The heavy legs cluster on squeeze days, so the worst day grows with either feature.
- **Together:** a 3 × 3 tercile table with edges at +68 / +120 % from the close and +9 / +33 % from 04:00, PF by cell.
  - The distance from the close separates at every level of d04.
  - d04 adds only in the close's top tercile: 1.50 → 1.77 → 1.98.
  - In the close's bottom tercile, a high d04 is the worst cell: 1.04 on 57 legs.

### §49ah — premarket spikers WITHOUT yesterday's after-hours spike: twice the days, the same edge, a flatter distance curve (2026-12-25)

User: *"if a stock only spikes in the premarket and reaches past our gate, but not yesterday's after hours would that perform worse or better given the same distance from yesterday's close?"*
- The universe: every D+1 premarket high ≥ +50 % over D's official close (premarket ≥ \$50k and ≥ 60 traded seconds, CS / ADRC, no split): 14,830 ticker-days. Grouped by D's after-hours high:
  - < +20 % (premarket only): 9,837
  - +20–50 %: 2,058
  - ≥ +50 %: 2,935, the §49 universe before its real-spike filter
- The system: §49ag's (+50 % gate, 20 % cover cap). Script: `scripts/news/pm_spikers.py`; output: `data/news/ah_spikers/pm_spikers.md`.
- ⚠ `ticker_reference` lists some tickers under two types (ADRC + CS): deduplicated by ticker-day.

| group | days | Σ % | PF (days) | net PF 0.3 % / 1 % a leg | worst day | 2016–20 / 2021–23 / 2024–26 PF | 2024–26 Σ % |
|---|---|---|---|---|---|---|---|
| AH ≥ +50 % | 1,830 | 19,296 | 2.52 | 2.32 / 1.95 | −108 | 3.25 / 3.67 / 2.27 | 13,097 |
| AH +20–50 % | 1,083 | 11,275 | 2.58 | 2.38 / 2.00 | −111 | 3.01 / 3.41 / 2.32 | 6,949 |
| AH < +20 % (premarket only) | 4,570 | 40,556 | 2.10 | 1.96 / 1.67 | −134 | 2.10 / 2.15 / 2.08 | 27,027 |

**At the same distance from yesterday's close (PF per leg, 2024–26):**

| entry vs the close | AH ≥ +50 % | AH +20–50 % | premarket only |
|---|---|---|---|
| +50–100 % | 1.38 | 1.37 | 1.55 |
| +100–150 % | 1.53 | 1.81 | 1.41 |
| +150–200 % | 1.76 | 2.24 | 1.76 |
| +200–300 % | 2.02 | 2.16 | 1.51 |
| ≥ +300 % | 2.84 | 2.79 | 1.87 |

- **Above +100 %, a stock that spiked in yesterday's after hours fades better than one that ran only in the premarket.** Below +100 %, premarket-only is the better one (1.55 vs 1.38).
- **The distance is a sizing feature only after an after-hours spike.** On premarket-only stocks it is nearly flat (1.41–1.76) until ≥ +300 %. An after-hours spike of +20 % is enough: the +20–50 % group behaves like ≥ +50 %.
- **The premarket-only book is real and steady:** PF 2.10 / 2.15 / 2.08 by era, while the after-hours group fell from 3.3–3.7 to 2.3. In 2024–26 it has twice the days and twice the Σ.
- ⚠ Not yet cleaned for the new days: busted trades (busts.parquet covers only the §49 book) and a real-spike check on the premarket spike (§49c's was for the after-hours one). Do both before the premarket-only stocks are traded.
- **The bust scan of the new days** (`scripts/news/pm_spikers_busts.py` → `busts_pm.parquet`; correction 8 / 10 from the bulk trades): 5,844 new traded ticker-days, 1,069 with a busted trade, 15 with ≥ 100.
  - Among them ENSC 2026-05-11 (busted prints 0.59–24.71) and 2024-02-27 (IFBD, AULT, VKTX, plus the book's JANX: a market-wide bust).
  - Through the system the 23 days with ≥ 100 busted trades, old and new, net slightly POSITIVE: the 20 % cover cap holds BIYA to −64 % and POM to −66 %.
  - Without them, premarket-only is still PF 2.10 (4,561 days) and the distance table is unchanged.
- ⚠ **ZCMD 2026-07-22 (premarket only, no bust) is the cap's cost case.** A short at 06:08 at 2.631, stop 3.024. Squeezed from the open through LULD halts; the stop fired at 09:46:31 at 3.542.
  - Uncapped, the \$5k cover is 3.986 (−52 %).
  - Capped at 20 %, it skipped the 17 s of prints (3.54–4.18) before the 09:46:48 halt. It also skipped the 10:16:49 reopen at 5.77 (the cap 4.74), and filled after the 10:27 reopen at about 5.0 (−91 %).
  - Live, the halt rule (a market order) would have covered at the 10:16:49 reopen, about 5.77 (−119 %), unless the capped ratchet filled in those 17 s.
  - A real squeeze that halts right after the stop is where neither the cap nor the halt order can help. The 5 %-of-account position cap is what bounds it.

### §49aj — the entries by time of day: a third are in RTH, and the edge fades through the day (2026-12-25)

User: *"how many entries for all of these systems are during RTH? How do they do?"*
§49ah's legs (18,730, busted days out; PF per leg). **34 % are in RTH**: 2,173 of the after-hours group's (AH ≥ +20 %), 4,213 of premarket-only's.

| entry | AH ≥ +20 %: legs · mean · PF (2024–26) | premarket only: legs · mean · PF (2024–26) |
|---|---|---|
| 04:00–07:00 | 3,386 · +5.81 % · 1.91 (1.79) | 2,000 · +8.58 % · 2.22 (2.04) |
| 07:00–08:30 | 1,274 · +3.54 % · 1.66 (1.50) | 2,701 · +3.80 % · 1.56 (1.47) |
| 08:30–09:30 | 590 · +0.52 % · 1.10 (1.14) | 2,393 · +2.58 % · 1.42 (1.38) |
| 09:30–10:00 | 720 · +4.45 % · 1.82 (1.30) | 1,399 · +2.76 % · 1.45 (1.35) |
| 10:00–11:00 | 668 · +3.32 % · 1.65 (1.39) | 1,289 · +1.59 % · 1.28 (1.31) |
| 11:00–15:00 | 785 · +0.72 % · 1.16 (1.08) | 1,525 · +0.61 % · 1.14 (1.28) |

- **The early premarket is the system.** The legs from 04:00 to 07:00 have the highest PF in both groups; premarket-only's average +8.6 % a leg.
- **The edge decays from there.** Entries after 11:00 average +0.6–0.7 % a leg: near zero after a 0.3 % cost a leg, negative at 1 %. The after-hours group's 08:30–09:30 legs are as weak (+0.5 %).
- RTH as a whole: PF 1.55 (after-hours group) and 1.30 (premarket only), against 1.77 and 1.71 in the premarket.
- ⏭ Candidates (not yet tested inside the system: a skipped leg moves the later ones, §49ag's method): a last entry at 11:00, and the after-hours group's 08:30–09:30 window.

### §49ak — a last-entry cutoff inside the system: 12:00 beats 11:00 and none (2026-12-25)

User: *"Test the 11:00 entry cutoff inside the system."* §49ah's universe and system (+50 % gate, 20 % cover cap, busted days out): no new leg at or after the cutoff; an open leg runs to its own exit.
Script: `scripts/news/pm_spikers_cutoff.py`; output: `data/news/ah_spikers/pm_cutoff.md`.

| last entry (all groups) | days | legs | Σ % | PF (days) | net Σ at 1 % a leg | CVaR 1 % | 2024–26 PF · Σ % |
|---|---|---|---|---|---|---|---|
| none (15:00) | 7,468 | 18,730 | 70,911 | 2.25 | 52,181 | −88.4 | 2.16 · 46,917 |
| 10:00 | 6,880 | 14,463 | 65,143 | 2.21 | 50,680 | −76.6 | 2.10 · 43,588 |
| 11:00 | 7,219 | 16,420 | 69,410 | 2.26 | 52,990 | −83.9 | 2.14 · 45,739 |
| **12:00** | 7,333 | 17,367 | **71,200** | **2.29** | **53,833** | −85.9 | **2.18 · 47,012** |

- **The legs after 12:00 lose money before costs** (−289 Σ % on 1,363 legs), so cutting them is free: 12:00 beats no cutoff on every line.
- **The 11:00–12:00 legs still pay** (+1,790 gross, +843 net at 1 %), so 11:00 gives up a little.
- Both groups agree: after-hours PF 2.54 → 2.57, premarket-only 2.10 → 2.14.
- 10:00 cuts the tail most (CVaR −76.6) but costs 8 % of the Σ.
- ⚠ Three cutoffs tried, and the differences are 1–3 %: "stop entering at noon", not a tuned minute.
- **Controlled for the distance from the close (user: "we need to control for distance from previous close instead of just taking these figures at face value"): the time effect is real, and larger than the raw table.**
  - Later entries sit FURTHER above the close: the median distance is +82 % at 04:00–07:00, +112 % at 10:00–11:00 and +125 % after 11:00. That flatters the late windows; it is not what makes them weak.
  - Re-weighted to the 04:00–07:00 distance mix, the mean % a leg runs +6.84 / +3.69 / +2.22 / +3.10 / +1.73 / +1.53 / −0.16 through the seven windows, 04:00–07:00 to 12:00–15:00. 2024–26: +6.02 / +3.23 / +2.27 / +1.91 / +1.38 / +2.22 / −0.41.
  - Within each distance band PF falls with the hour. At ≥ +200 %: 3.43 at 04:00–07:00 → 1.92 → 1.38 → 1.84 → 1.45 → 1.53 → 1.10 after 12:00. After 12:00 every band is ≤ 1.10, so the noon cutoff holds.
  - The after-hours group's 08:30–09:30 dip shows in every band (1.05 / 1.07 / 0.83 / 1.46).
  - Part of the decay may be the shorter time to the 15:00 exit; that is not separated here.

### §49al — the legs from 12:00 held overnight to D+2's close: only without a stop, and then with the old tail (2026-12-25)

User: *"For the past-12 ET entries, what if we held them to tomorrow's close?"* §49ah's legs entered at or after 12:00. Busted days out, and 2 legs with a split between D+1 and D+2 out (NRBO 2022-09-12).
The same stop (z 3 sd capped at +20 %, the 20 % cover cap) runs on the 1 s bars through D+1's after hours and D+2's 04:00–16:00. Script: `scripts/news/pm_spikers_overnight.py`.

| exit (1,358 legs) | mean % | PF | Σ % | worst leg | 2024–26 PF · mean % | net of borrow 0.5 / 1 / 2 % a night |
|---|---|---|---|---|---|---|
| now (the 1st up-halt from 11:00, or 15:00) | −0.19 | 0.95 | −262 | −26 | 0.97 · −0.11 | — |
| D+1 16:00 | −0.05 | 0.99 | −68 | −26 | 0.95 · −0.25 | — |
| D+2 close, the stop through the night (83 % stopped) | +0.49 | 1.10 | 665 | −26 | 1.02 · +0.11 | −0.01 / −0.51 / −1.51 |
| D+2 close, no stop | +3.22 | 1.20 | 4,368 | **−488** (AIXI 2026-04-06) | 1.19 · +3.11 | +2.72 / +2.22 / +1.22 |

- **With the stop, the hold is worth nothing:** +0.49 % a leg before borrow, about zero after 0.5 % a night.
- **Without a stop, the next-day fade shows** (§49's D+1 fade again): +3.2 % a leg. In the after-hours group it is +7.97 % (PF 1.56, 454 legs); premarket only, +0.83 % (1.05).
- But the tail is back: AIXI −488 % on one leg. Even at the 5 % position cap, AIXI's leg would cost about 24 % of the account (488 % of a 5 % position).
- → Keep the noon cutoff (§49ak). ⏭ If the overnight fade is wanted: a separate system for the after-hours group with a wide overnight stop (+50 / +100 % over the entry), sized against the 5 % cap.
- **By distance above the close (user: "we should be more selective in our setups and entering higher"):** entering higher does NOT cut the stop-outs. 79–89 % of the past-12:00 legs are stopped before D+2's close in every distance band and both groups.
  - The intraday stop (z 3 sd, ≤ +20 %) is too tight for a 1½-day hold: any 20 % bounce takes the leg out.
  - What entering higher does change is the no-stop fade. At ≥ +200 % above the close: +18.94 % (PF 2.67, 55 legs) and +9.33 % (1.48, 38) in the after-hours group; +11.51 % (2.07, 112) and +19.68 % (2.63, 101) premarket only. Worst legs −164 … −223 %.
  - Below +200 % it is mixed: premarket-only +100–200 % loses (−9.9 / −11.6 %).
  - → An overnight version wants a high entry (≥ +200 %) and a WIDE stop, not the intraday one. Small samples (38–112 legs a cell).

### §49am — the distance as a sizing feature WITHOUT a stop: it holds for the after-hours group, and for premarket-only only on the day's first setup (2026-12-25)

User: *"does sizing the trades based on distance from previous close works for PM only trades when the stops are omitted (before the 12 ET cutoff)?"* and *"We could also trade the legs independently as if the MC setting was 0."*
No stop; out at the system's exit (the 1st up-halt from 11:00, or 15:00); the +50 % gate; entries before 12:00; busted days out. Script: `scripts/news/pm_spikers_nostop.py` (`MC0=1` for mc = 0); outputs `pm_nostop.md` and `pm_nostop_mc0.md`.

| PF by entry vs the close (2024–26) | +50–100 % | +100–150 % | +150–200 % | +200–300 % | ≥ +300 % | ρ |
|---|---|---|---|---|---|---|
| after-hours group, mc = 1 (the day's first setup; 2,856 days) | 2.24 (2.02) | 2.67 (2.71) | 3.82 (4.02) | 4.24 (7.69) | 6.00 (9.40) | +0.22 |
| after-hours group, mc = 0 (every setup; 7,579 trades) | 1.94 (1.78) | 2.31 (2.13) | 2.73 (2.71) | 3.68 (4.01) | 5.29 (5.89) | +0.17 |
| premarket only, mc = 1 (4,477 days) | 1.79 (1.87) | 1.95 (1.61) | 1.91 (1.77) | 2.88 (2.53) | 9.66 (20.44, 21 days) | +0.15 |
| premarket only, mc = 0 (11,263 trades) | 1.78 (1.90) | 1.60 (1.55) | 1.35 (1.23) | 1.45 (1.43) | 1.59 (1.32) | +0.08 |

- **The after-hours group: the distance sizes every way**, stopped (§49af), unstopped, the first setup or all of them.
- **Premarket only: the distance sizes only the day's FIRST setup.** Across every setup (mc = 0) it is flat or falling, 2024–26 1.90 → 1.32. The later high-distance setups on premarket-only names are squeezes that keep going.
  - Their tails: worst −1,780 % (at +100–150 %), −1,477 %, −1,086 %; CVaR 5 % −148 … −213 %.
  - The after-hours group's worst is −398 %.
- → The stopped system's rule (§49ah) stands: size on the distance only after an after-hours spike; premarket-only flat. The unstopped tails rule out a no-stop version for premarket-only names.

### §49an — by group (AH / PM only): re-entry caps, leg × window sizing, wider stops, the BJZZ retail share (2026-12-25)

User: *"run all three tests. Also I'd like to test the BJZZ feature that the FlushFader has on these systems"* — §49ak's system (the +50 % gate, entries before 12:00, the 20 % cover cap), busted days out.
AH = yesterday's after-hours spike ≥ +20 % (2,856 days); PM = premarket only (4,477 days). Script: `scripts/news/pm_spikers_study.py` (legs in `pm_study_legs.parquet`); output: `data/news/ah_spikers/pm_study.md`.

1. **No re-entry cap.** Every cap costs Σ and PF in both groups: AH ≤ 1 / 2 / 3 / 5 / 9 legs → PF 1.72 / 1.93 / 2.12 / 2.38 / 2.57; PM 1.69 / 1.81 / 1.90 / 2.07 / 2.14.
   - With the stop, the re-entries pay, even on PM names. The unstopped mc = 0 problem (§49am) was the unstopped squeeze, not the re-entry.
2. **Leg × window.** The early-premarket legs are the best cells in both groups.
   - PM's 04:00–07:00 legs: leg 1 2.04, leg 2 2.56, leg 3 3.04. After 07:00 they are 1.28–1.54.
   - Fitted on 2016–23 (cells by leg 1 / 2 / 3+ × 04:00–07:00 / later, PF − 1, mean weight 1), PM's days go Σ 40,761 → 63,031, PF 2.14 → 2.48, and 2024–26 out of sample 2.11 → 2.35. The cost: the worst day −134 → −232, CVaR −88 → −148.
   - AH sized that way (with its distance bands as well) is WORSE out of sample (2024–26 2.29 → 2.11): too many cells. For AH: the distance (§49af) and an early-window factor, not a grid.
3. **Wider stops change nothing.** The stop's own cap S = 20 / 30 / 50 % leaves both groups within ±1 % (PM PF 2.14 / 2.13 / 2.13). exp(3 sd) − 1 is rarely above 20 %, so the cap seldom binds.
4. **The BJZZ retail share is mostly a CLOCK in the premarket.** In extended hours the wholesalers rarely print sub-penny. The share is 0 on 100 % (2020–23) and 70 % (2024–26) of the 04:00–07:00 legs, about 30 % at 07:00–09:30, and never in RTH (median 0.29).
   - So the raw quintiles (q1 = 0 best: AH 2.27 → q5 1.46; PM 1.99 → 1.44) re-measure the time of day.
   - Within the windows (2020–26, PF per leg):
     - **07:00–09:30: a LOW share is better** in both groups: AH 1.86 / 1.82 at 0 / < 0.05 vs 0.94–1.21 above; PM 1.65 / 1.72 → 1.41 → 1.36 → 1.25.
     - **04:00–07:00 and RTH: no consistent pattern** (PM 04:00–07:00's > 0.30 is 3.08, on 97 legs).
   - The opposite sign to FlushFader's long gate: on a fade short, retail buying into the 07:00–09:30 spike marks the squeezes that continue.
   - ⏭ As a feature only for the 07:00–09:30 entries (a size-down above ~0.05–0.15). In the 2016–19 data the window has no zero shares at all, so check the trades files' TRF coding there before trusting the early years.

### §49ao — the two-day change does not beat the one-day distance; D's own move and a release in D's after hours do carry information (2026-12-25)

User: *"look into the 2 day change rather than just from the previous close. Maybe that will give better performance for the PM trades"* and *"Maybe those after-hours spikes happen due to shorts getting blown out rather than regular buying."*
§49an's legs, 17,163 after dropping splits between D−1 and D. d2 = the entry vs D−1's close; dD = D's own move (its close vs D−1's).
Script: `scripts/news/pm_spikers_2day.py`; output: `data/news/ah_spikers/pm_2day.md`.

- **d2 adds nothing for either group.**
  - PM by d2: PF 1.55 / 1.58 / 1.59 / 1.62 / 1.36 / 2.14 (bands < +50 … ≥ +300 %). As flat as d1.
  - AH by d2: 1.58 → 2.02 over +50 … ≥ +300 %. Flatter than d1's 1.48 → 2.84 on the same gated legs.
  - d1 stays the AH sizing feature.
- **D's own move matters, in opposite ways for the two groups:**
  - **PM: a stock that FELL on D and spikes in D+1's premarket fades best.** D ≤ −10 %: PF 1.85 (2024–26 1.82) vs 1.46–1.58 for D −10 … +25 %.
  - **AH: the distance works only when D was UP.** By d1 tercile: D ≥ +25 %: 1.17 → 1.74 → 2.27; D 0–25 %: 1.42 → 1.66 → 2.14; D down: 1.67 / 1.64 / 1.84, nearly flat.
- **The user's squeeze idea, as far as the data can check it.** There is no short interest here; the proxy is a press release in D's after hours, in the NewsWare / Benzinga eras, 2023-09 … 2026-11.
  - The AH spikes WITHOUT a release fade much better: PF 1.69, +4.36 % a leg (3,587 legs), against 1.33, +1.77 % (1,110) with one.
  - At d1 ≥ +100 % it is 2.02 vs 1.50.
  - A spike with no news behind it is positioning (a squeeze, or chasers), and it gives back. A spike on news holds better.
  - → A release flag is a candidate AH size-down; the OMS's news feed already knows it at 04:00.

### §49ap — the gate's level as a sanity check: PM rises only slightly, AH strongly (2026-12-25)

User: *"For PM, if we gate at 75,100,125 and 150% does the PF go up correspondingly or is it roughly the same as when we gate on 50%?"*
§49ak's system, the gate inside the entry rule, busted days out. Script: `scripts/news/pm_spikers_gates.py`; output: `data/news/ah_spikers/pm_gates.md`.

| gate | PM: days · Σ % · PF (days) · PF (legs) · 2024–26 PF | AH: days · Σ % · PF (days) · PF (legs) · 2024–26 PF |
|---|---|---|
| +50 % | 4,477 · 40,761 · 2.14 · 1.62 · 2.11 | 2,856 · 30,440 · 2.57 · 1.75 · 2.29 |
| +75 % | 2,853 · 28,551 · 2.22 · 1.66 · 2.21 | 1,977 · 24,730 · 2.86 · 1.88 · 2.59 |
| +100 % | 1,884 · 19,520 · 2.20 · 1.66 · 2.15 | 1,399 · 19,272 · 3.05 · 1.99 · 2.88 |
| +125 % | 1,378 · 15,950 · 2.35 · 1.75 · 2.30 | 985 · 14,597 · 3.23 · 2.06 · 3.25 |
| +150 % | 1,012 · 12,281 · 2.41 · 1.79 · 2.35 | 715 · 11,857 · 3.65 · 2.22 · 3.60 |

- **PM is nearly flat:** +50 → +100 % changes nothing (2.14 / 2.22 / 2.20), and +150 % adds only +0.27 PF while giving up 70 % of the Σ.
- **AH climbs at every step, in every era:** 2.57 → 3.65; 2024–26 2.29 → 3.60.
- This confirms §49ah / §49am: the distance is the AH variant's sizing feature, not PM's. PM keeps the +50 % gate and is sized by its own features (the 04:00–07:00 legs, a down D).

### §49aq — lowering the PM gate below +50 %: more profit at about the same day PF, a thinner leg (2026-12-25)

User: *"Should we then maybe reduce the 50% gate for the PM system to 40, 30% or even lower?"*
- The universe is rebuilt at a premarket high ≥ +20 % over D's close: 48,892 ticker-days (`PM_MIN=0.2 scripts/news/pm_spikers.py` → `pm_spikers_20.parquet`).
- The §49ap gates run inside the system: `UNI=… GATES=0.2,0.3,0.4,0.5 scripts/news/pm_spikers_gates.py` → `pm_gates20.pkl`, `pm_gates20.md`.
- The new traded days were scanned for busts (`busts_pm20.parquet`: 8,648 ticker-days, 15 with ≥ 100), all busted days out.
- ⚠ At +50 % this universe has more days than §49ap's (PM 5,378 vs 4,477): it includes stocks whose spike past +50 % came only in RTH, before 12:00.

| PM gate | days | legs | Σ % | PF (days) | mean % a leg | net PF at 1 % a leg | 2024–26 PF · Σ % | PM days a session, 2024–26 |
|---|---|---|---|---|---|---|---|---|
| +20 % | 11,460 | 24,921 | 73,046 | 1.97 | +2.93 | 1.54 | 1.89 · 46,881 | 9.7 |
| +30 % | 8,824 | 19,754 | 59,703 | 1.96 | +3.02 | 1.54 | 1.91 · 38,321 | 7.3 |
| +40 % | 6,860 | 15,507 | 49,965 | 1.98 | +3.22 | 1.58 | 1.93 · 31,900 | |
| +50 % | 5,378 | 12,261 | 43,386 | 2.05 | +3.54 | 1.65 | 2.03 · 28,066 | 4.4 |

- **The marginal legs are positive but thinner.** +40–50 %: +2.04 % a leg (3,231 legs); +30–40 %: +2.26 % (4,229); +20–30 %: +2.58 % (5,155). The ≥ +50 % book is +3.54 %. After a 1 % cost a leg: about +1.0–1.6 %.
- **The day PF barely moves** (2.05 → 1.96–1.98), so a lower gate is mostly a CAPACITY decision. +30 % gives 1.7× the PM trades a session; +20 %, 2.2×. All are hard-to-borrow shorts on IBKR (locates, the 13-unit cap, the 5 % position cap).
- **AH's PF falls with a lower gate:** 2.46 at +50 % → 2.32 / 2.20 / 2.10 at +40 / +30 / +20 %. Keep AH at +50 % (or higher, §49ap).

### §49at — the WHOLE MARKET, no gate, no stop: below +5 % there is nothing; in the early premarket the edge starts at +5–10 % and is full from +10 % (2026-12-25)

User: *"Instead of building the 10% universe, let's build the no-gate universe … filter it down posthoc"*, *"We can look into it without using stops first"*, *"I actually am curious whether shorting stocks below 10% or even 0% in the 4-7 ET timeframe would be profitable."*
- The build (`NOSTOP=1 scripts/news/pm_all.py build`, report `scripts/news/pm_all_report.py` → `pm_all_ns.md`): every common stock / ADR on every D+1, no split D → D+1.
- Every setup is its own trade (mc = 0): a session high that stands 3 min, ≥ 162 traded seconds in the 180 before the entry, entries before 12:00, NO stop, out at the 1st up-halt from 11:00 or 15:00. A post-hoc gate on the distance is therefore exact.
- Causal: no universe filter at all. 241,426 trades.
- **The market is far less continuous than assumed:** about 200 tickers a day trade 162 of 180 seconds anywhere before 12:00 (2025-06-16: 224, 41 of them ETFs).
- ⚠ The aggregate tables are not bust-filtered; the 04:00–07:00 table below is, where scanned.

**04:00–07:00, PF · mean % a trade (trades):**

| entry vs D's close | AH (D's after hours ≥ +20 %) | PM only |
|---|---|---|
| < −10 % | 0.78 · −4.6 (23) | 1.28 · +2.8 (185) |
| −10…−5 % | 0.16 · −28.2 (22) | 0.94 · −0.3 (159) |
| −5…0 % | 2.07 · +3.6 (41) | 1.43 · +0.9 (438) |
| 0…+5 % | 1.61 · +1.8 (60) | 1.06 · +0.2 (671) |
| +5…+10 % | 1.57 · +4.5 (47) | 1.73 · +3.3 (513) |
| +10…+20 % | 1.19 · +1.6 (276) | **2.50 · +7.0 (1,238)** |
| +20…+30 % | 1.12 · +1.3 (597) | 2.36 · +8.3 (1,326) |
| +30…+50 % | 2.08 · +8.0 (1,434) | 2.50 · +10.8 (1,768) |
| +50…+100 % | 2.20 · +10.6 (2,238) | 3.06 · +16.2 (1,435) |
| ≥ +100 % | 4.31 · +23.3 (1,357) | 3.02 · +23.2 (679) |

- **Below +5 % above the close there is no edge.** PM averages +0.2…+0.9 % a trade (≈ 0 or negative after a 1 % cost); the same bands in RTH are PF 0.94–1.07 on 10,000s of trades.
  - The ≥ \$100M names at 0…+5 % (all windows): PF 1.00 on 112,092 trades. The no-gate morning-high short of liquid stocks is a coin flip, as expected.
- **PM's early-premarket edge starts at +5–10 %** (1.73, +3.3 %) and is at full strength from +10 % (2.50, +7.0 %). It is flat from there to +50 % (2.36–2.50) and higher above.
  - So in the early premarket PM could gate at +10 % (2024–26: +10–20 % PF 2.31). Its 07:00–09:30 legs need about +20 % (+10–20 %: 1.65; +20–30 %: 1.96).
- **AH stays weak below +30 % even early** (1.12–1.61): the after-hours group wants the high gate (§49ap).
- The unstopped tails are still the problem (PM ≥ +100 %: worst −1,780 %, CVaR 5 % −203 %). → ⏭ the stopped version of the same build (`scripts/news/pm_all.py build`) for the gates the trading system would use.

### §49au — the LONG mirror has no edge: premarket spikes revert, premarket drops do not (2026-12-25)

User: *"We should try the inverse of this system which would be a long side system. I wonder if that could also have an edge?"*
§49at's whole-market build mirrored (`LONG=1 NOSTOP=1 scripts/news/pm_all.py build`; report `LONG=1 scripts/news/pm_all_report.py` → `pm_all_ns_long.md`).
- The rule: BUY a session low that stands 3 min (continuity as before), no stop, every setup its own trade, entries before 12:00. Out at the 1st down-halt from 11:00 (a ≥ 240 s pause after a ≤ −5 % 5-minute move) or 15:00.
- AH group = D's after-hours LOW ≤ −20 % under D's close. 218,021 trades.

| PF · mean % (trades) | 04:00–07:00 PM | 09:30–10:00 PM | all windows, ≥ \$100M names |
|---|---|---|---|
| < −10 % under D's close | 0.91 · −0.8 (170) | 0.86 · −0.5 (5,153) | 1.04 · +0.1 (11,395) |
| −10…−5 % | 1.21 · +0.8 (206) | 0.94 · −0.1 (12,131) | 1.02 · +0.0 (31,149) |
| −5…0 % | 0.92 · −0.2 (444) | 0.93 · −0.1 (65,865) | 0.96 · −0.0 (128,883) |

- **No band, window or liquidity tier makes money net of costs.** The best cell is +0.8 % a trade (PM −10…−5 % at 04:00–07:00): −0.2 % after a 1 % cost. The large caps are PF 0.96–1.04.
- **Buying the lows of stocks that are UP is the short's edge seen from the other side.** PM ≥ +10 % over the close loses −5 … −19 % a trade, PF 0.29–0.63 (the spike keeps fading through its lows).
- **The after-hours CRASHERS keep falling:** buying the AH group's lows (D's after hours ≤ −20 %) is PF 0.34, −13.5 % a trade at < −10 % before 07:00 (93 trades, 57 days); 0.35, −7.8 % at 07:00–09:30 (143); 0.60, −2.2 % at 09:30–10:00 (684).
  - → ⏭ A lead, not a result: a CONTINUATION short on after-hours crashers at their premarket lows. Mind the short-sale restriction: SSR is triggered once the stock is −10 % on the day, so the entry would have to be a maker or uptick sell. The borrow, and a small sample.

### §49av — FlushFaderV2's rules on the PREMARKET: thin overall (PF 1.22), but RTH-grade on stocks up +5–30 % (2026-12-25)

User: *"taking the FlushFader system rules and applying them the stocks that are active in the premarket to see if there is any edge there."*
- **The engine:** TradingEdge.FlushFaderV2 gains `--session-start-sec` / `--allow-premarket-entry`, the same as SpikeFader's §49p change. The defaults are unchanged; it is allowed only with every 09:45 gate off.
- **The run:** BASE mode (every gate off), entries 04:00–09:30, features from 04:00, mc = 0. 767,045 trips, 90 min (`data/equity/flushfader/base_pm/`).
- **The candidates:** `scripts/equity/flushfader_pm_candidates.py` → `pm_candidates.parquet`, the no-09:45-floor candidate build cut to a premarket (04:00–09:30) dollar volume ≥ \$100k: 1.71M ticker-days.
  - This is not a lookahead: the engine's own entry gate needs ≥ \$100k over the trailing 60 tradeable seconds, so the cut only drops days that could never enter.
- **The book** (`scripts/equity/flushfader_pm_book.py` → `pm_book.md`): the production mask of flushfaderv2_reference.py post hoc, the raw \$1 floor and mc = 1 greedy. Equal units. NO retail-share gate (BJZZ reads 0 in the extended hours) and no 09:45 column.

| book | trades | mean % | PF | win |
|---|---|---|---|---|
| premarket, all | 13,382 | +0.37 | 1.22 | 65 % |
| (2016–20 / 2021–23 / 2024–26) | 960 / 3,711 / 8,711 | | 1.24 / 1.19 / 1.23 | |
| the production RTH book, for reference | 28,953 | +0.73 | 1.75 | 69 % |

**By the entry vs the prior close:**

| entry vs the close | trades | mean % | PF | 2024–26 PF | 04:00–07:00 PF (n) |
|---|---|---|---|---|---|
| < −30 % | 397 | −1.03 | 0.71 | 0.68 | 0.36 (63) |
| −30…−5 % | 1,379 | | 0.95 / 1.22 | 0.85 / 1.29 | |
| −5…+5 % | 895 | | 0.80 / 1.17 | | |
| **+5…+15 %** | 1,398 | **+0.88** | **1.75** | 1.69 | 1.76 (301) |
| **+15…+30 %** | 2,306 | **+0.66** | **1.53** | 1.61 | 1.46 (603) |
| ≥ +30 % | 7,007 | +0.36 | 1.19 | 1.20 | 1.22 (2,256) |

- **The premarket edge is in stocks gapping UP +5–30 %:** 3,704 trades at about +0.74 %, PF about 1.6, the same in 2024–26 and before 07:00. That is the production RTH book's grade.
- **Dips in the big premarket spikers (≥ +30 %, half the trades) are weak (1.19)**, consistent with the spike fade's short edge there. Buying the dips of premarket losers loses (< −30 %: 0.71).
- ⚠ Before any decision:
  - premarket fills (FlushFader's live entry is a maker; premarket spreads are wider) — a fill sim on these trades;
  - the overlap with the PM spike short (§49aq: shorts on +20…+50 % names) — the same tickers on opposite sides;
  - volatility adds little (PF 1.14–1.28 across bands).
- **The 20-minute gap count does not help** (user: *"What if in particular we gated on the gap count feature to trade only the most liquid of the stocks? … the 20m gap count feature"*). `gap_1200` = the seconds without a print in the trailing 1,200 wall-clock seconds at the signal (median 297; quintile edges 46 / 192 / 421 / 695).
  - The whole book is flat across the bands: PF 1.20 / 1.14 / 1.38 / 1.20 / 1.22 / 1.22 for gaps 0–60 / 61–200 / 201–400 / 401–600 / 601–800 / > 800.
  - In the +5…+30 % band **the most continuous names are the WORST**: gaps 0–60 → PF 1.29 (504 trades); 401–800 → 1.86 (1,408; 2024–26 1.87–1.99).
  - In the ≥ +30 % band it is noisy, with no ordering (1.28 / 1.03 / 1.50 / 0.99 / 1.17 / 0.80).
  - → A liquidity gate is not the lever. The near-gapless premarket names are the big spikers and large caps, where the dip-buy has no edge. If anything, the +5–30 % edge sits in the moderately traded names.
- **The pullback depth and the leg counts, on the mask's mc = 0 trips** (user: *"For the >= 30% and up trades, I wonder if the deeper the pullback the higher the PF goes? … the various leg count features … whether latter entries do better than the early ones"*). The book above is mc = 1; the engine run is mc = 0, so every trip that passed the mask is independent. Per-trip PF is attribution (averaging down overlaps); 48,377 trips at ≥ +30 %.
  - **≥ +30 %, the pullback from the session high:** −10…0 % 1.34 · −20…−10 % 1.44 · −30…−20 % 1.46 · −40…−30 % 1.55 · **−50…−40 % 0.84 (2024–26 0.77)** · < −50 % 1.11.
    - DEEPER is better down to about −40 %, then it breaks. A spike that has given back over 40 % is no longer a dip.
    - The +5…+30 % band reads the other way: the SHALLOW pullbacks are best (−20…−10 % 2.05; −30…−20 % 1.76; −40…−30 % 1.16).
  - **The leg counts:** l600 (new 600-bar lows since the first) at 20–80 → 1.40–1.44 vs < 20 → 1.13–1.18 and ≥ 80 → 1.11. K (new lows since the first) has no ordering (1.25 / 1.38 / 1.29 / 1.54 / 1.01). In the +5…+30 % band K is monotone: 60–200 → 1.91–2.06 vs < 60 → 1.43–1.56.
  - **The entry's order among the day's trips** (≥ +30 %): the 1st 1.26, 2nd 1.29, 3rd–5th 1.34, 6th–10th 1.43, 11th+ 1.25. Later is better up to about the 10th, but mildly; +5…+30 % is flat (1.57–1.69).
  - → For ≥ +30 % names, a pullback window (−10…−40 % from the session high) with l600 ≥ 20 is the candidate cut. Test it on the mc = 1 book before believing it.
- ⚠ **A correction (user):** `lows_since_first_low_600` (l600) does NOT count 10-minute lows. It counts the same leg events as K (new 20-minute lows), with the leg reset on a new 10-minute (600-bar) high instead of a 20-minute one. l300 / l180 likewise reset on the 5m / 3m high.
- **The cut on the mc = 1 book** (≥ +30 % names only, applied before the greedy, so a cut trip frees the slot for the next):

| cut on the ≥ +30 % names | ≥ +30 %: trades · mean % · PF · 2016–23 / 2024–26 | the whole premarket book: trades · Σ % · PF |
|---|---|---|
| none | 7,007 · +0.36 · 1.19 · 1.17 / 1.20 | 13,382 · 5,015 · 1.22 |
| pullback −40…−10 % | 5,964 · +0.48 · 1.29 · 1.19 / 1.33 | 12,432 · 5,365 · 1.27 |
| l600 ≥ 20 | 4,684 · +0.56 · 1.32 · 1.29 / 1.32 | 11,253 · 5,218 · 1.28 |
| **both** | 3,959 · **+0.71 · 1.47 · 1.30 / 1.54** | 10,595 · **5,360 · 1.33** |
| both, l600 < 80 too | 3,856 · +0.72 · 1.48 · 1.29 / 1.56 | 10,497 · 5,359 · 1.33 |
| pullback −40…−20 % and l600 ≥ 20 | 2,799 · +0.72 · 1.43 · 1.27 / 1.48 | 9,530 · 4,675 · 1.31 |

  - **The two cuts stack:** the ≥ +30 % names go from PF 1.19 to 1.47 and their mean doubles (+0.36 → +0.71 %). It holds in both eras (1.17 → 1.30; 2024–26 1.20 → 1.54).
  - The whole book keeps its Σ (5,015 → 5,360) on 2,800 fewer trades: PF 1.22 → 1.33. The upper l600 bound adds nothing.
  - ⚠ The cuts were chosen from the same data's mc = 0 breakdown (in sample).
  - Where this leaves the premarket dip-buy: ≥ +30 % cut 1.47 and +5…+30 % 1.61, against the production RTH book's 1.75. ⏭ The fill sim on the premarket entries before anything else.
- **The z-score, coil and efficiency features** (user: *"a breakdown on the z score and coil features as well as the efficiency ratio"*). Quintiles on the mask's mc = 0 trips, PF (2024–26), q1 = the lowest value:
  - **z_since_high** (the vw-σ z of the price since the last high) is the one monotone feature. A deeper z is better, and the top quintile (z > about −1.9: the shallowest dips) is the worst in every group:
    - ≥ +30 %: 1.48 / 1.45 / 1.46 / 1.28 / **0.91**
    - ≥ +30 % with the cut: 1.88 / 1.83 / 1.70 / 1.48 / 1.34
    - +5…+30 %: 1.56 / 2.25 / 2.05 / 1.32 / 1.22
  - **z20** (already gated < −1.5): its top quintile (> −2.04) is weak too (1.13 / 1.55 / 1.31).
  - **The coil ratios** (consol_10m / consol_20m): the top quintile is the worst (≥ +30 %: 1.01 / 1.12; +5…+30 %: 1.20 / 1.19), with the middle quintiles best. consol_3m: low is better at ≥ +30 % (1.54 → 1.17).
  - **The efficiency ratios** (eff_20m, eff_10m, eff_since_high, eff_since_flow, eff_9ema_10m) peak in MIDDLE quintiles, with no monotone shape. eff_since_high's q1 (the steepest decline since the high) is the worst at ≥ +30 % (1.07).
- **On the mc = 1 book** (both up groups; the ≥ +30 % names with the pullback / l600 cut):

| extra gate | ≥ +30 %: trades · mean % · PF · 2016–23 / 2024–26 | +5…+30 %: same | both: trades · Σ % · PF |
|---|---|---|---|
| none (the cut) | 3,959 · +0.71 · 1.47 · 1.30 / 1.54 | 3,965 · +0.71 · 1.55 · 1.56 / 1.54 | 7,924 · 5,623 · 1.51 |
| z_since_high < −1.9 | 3,492 · +0.80 · 1.54 · 1.35 / 1.61 | 3,404 · +0.80 · 1.62 · 1.66 / 1.61 | 6,896 · 5,500 · 1.58 |
| **z_since_high < −2.1** | 2,914 · +0.89 · 1.60 · 1.40 / 1.67 | 2,784 · +0.98 · **1.79** · 1.71 / 1.83 | 5,698 · 5,296 · **1.68** |
| consol_20m < 0.06 | 3,583 · +0.76 · 1.53 · 1.30 / 1.63 | 3,252 · +0.84 · 1.69 · 1.66 / 1.71 | 6,835 · 5,447 · 1.60 |
| both | 3,144 · +0.84 · 1.59 · 1.33 / 1.70 | 2,784 · +0.92 · 1.77 · 1.80 / 1.76 | 5,928 · 5,219 · 1.67 |

  - **z_since_high < −2.1 lifts both groups in both eras** for −6 % of the Σ: the up-names' premarket dip-buy goes to PF 1.68, the RTH book's grade (1.75). The +5…+30 % names reach 1.79 (2024–26 1.83).
  - The coil ceiling adds little on top. ⚠ Every cut here is chosen in sample.
  - (This book is the two up groups only: +5…+30 % here is 3,965 trades at 1.55, not §49av's 3,704 at 1.61, because the < +5 % trips no longer hold the slot.)

### §49aw — the distance from D's AFTER-HOURS price unifies the two gates (2026-12-25)

User: *"one of the gates we should be using is the distance from after hour price being 10% … For AH trades we gate for 20% after-hours spikes and 10% more in the premarket brings the distance to exactly 30%. Whereas the average PM stock would not have any action in the premarket and requires only a 10% gain … Maybe we could use the VWAP of the last 30m or even the entire AH session as an anchor."*
- The data: §49at's whole-market trades before 07:00 (no gate, no stop, every setup its own trade, so the post-hoc gate is exact; busted days out): 14,507 trades.
- The anchors on D's 1 s bars: the AH session VWAP [16:00, 20:00) and the AH last-30-minute VWAP [19:30, 20:00). Every trade here had after-hours prints. Script: `scripts/news/pm_ah_anchor.py` → `pm_ah_anchor.md`.

**AH group (D's after hours ≥ +20 %), PF · mean % (trades):**

| distance | from D's close | from the AH session VWAP | from the AH last 30 min |
|---|---|---|---|
| −10…0 % | 0.46 · −7.5 (63) | 1.48 · +4.3 (809) | 1.50 · +4.5 (937) |
| +0…+5 % | 1.61 · +1.8 (60) | 1.61 · +4.8 (595) | 1.64 · +5.1 (669) |
| +5…+10 % | 1.57 · +4.5 (47) | 2.25 · +8.4 (596) | 1.58 · +5.5 (656) |
| +10…+15 % | 0.85 · −1.6 (91) | 2.18 · +8.9 (523) | 2.36 · +10.4 (567) |
| +15…+20 % | 1.46 · +3.1 (185) | 2.05 · +9.5 (492) | 2.55 · +11.5 (460) |
| +20…+30 % | 1.12 · +1.3 (597) | 2.30 · +10.9 (787) | 2.68 · +13.0 (701) |
| +30…+50 % | 2.08 · +8.0 (1,434) | 2.34 · +13.0 (925) | 2.45 · +13.1 (803) |
| +50…+100 % | 2.20 · +10.6 (2,238) | 4.21 · +21.5 (690) | 3.97 · +21.4 (650) |
| ≥ +100 % | 4.31 · +23.3 (1,357) | 17.39 · +39.1 (315) | 26.08 · +40.1 (330) |

**The gates, trades before 07:00 at or above the gate:**

| group | gate | trades | PF | mean % | 2016–23 / 2024–26 PF |
|---|---|---|---|---|---|
| AH | D's close +30 % (≈ the current) | 5,029 | 2.67 | +13.29 | 5.33 / 2.50 |
| AH | AH session VWAP +10 % | 3,732 | 2.95 | +15.29 | 4.94 / 2.78 |
| AH | **AH last 30 min +10 %** | 3,511 | **3.26** | **+16.49** | 7.09 / 3.03 |
| PM | D's close +10 % | 6,446 | 2.70 | +12.07 | 4.43 / 2.55 |
| PM | AH last 30 min +10 % | 6,254 | 2.74 | +12.46 | 4.47 / 2.58 |

- **The user's idea holds.** Measured from the after-hours price, the AH group's distance is monotone and much steeper than from D's close (+10…+30 %: 2.36–2.68 vs 0.85–1.46).
- **The gate "entry ≥ the AH last-30-minute VWAP × 1.10"** gives AH PF 3.26 (2024–26 3.03, against 2.50 with the close +30 % gate) and the bigger mean, on fewer trades.
- **For PM names the AH anchor is the close** (little after-hours action), so the same gate gives the same book (2.74 vs 2.70).
- → **ONE gate for both variants: the entry ≥ +10 % over D's last-30-minute after-hours VWAP.** The anchor carries what the AH / PM split was approximating. AH names even fade from AT the AH price (−10…+5 %: PF 1.48–1.64).
- ⏭ Re-run the stopped system with this gate (and the sizing) tomorrow. ⚠ Unstopped, mc = 0, before 07:00 only.
- **The thin-anchor problem (user: "Using the last 30m as anchor might run into an issue when there isn't any volume in the after hours").** The last-30-minute anchor of the 04:00–07:00 trades, by its dollar volume:

| group | the last 30 min of D's after hours | share of trades | PF of the trades ≥ +10 % over the anchor (n) |
|---|---|---|---|
| AH | ≥ \$50k | 87 % | 2.94 (2,857) |
| AH | \$5–50k / < \$5k | 9 % / 3 % | 4.49 (470) / 8.29 (147) |
| AH | no print 19:30–20:00 (→ the session VWAP) | 1 % | (37, no losses) |
| PM | ≥ \$50k | 37 % | 3.38 (1,481) |
| PM | \$5–50k | 20 % | 3.20 (1,498) |
| PM | < \$5k | 30 % | 2.51 (2,234) |
| PM | no print 19:30–20:00 (→ the session VWAP) | 13 % | 2.14 (1,001) |
| PM | no after-hours print at all (→ the close) | 0.5 % | 5.55 (40) |

  - The AH names nearly always have a solid anchor. **For the PM names it is thin or missing on 43 % of the trades**: a handful of prints, or the fallback. There the gate is weaker (2.14–2.51 vs 3.20–3.38).
  - ⏭ A volume-anchored version that is never empty or noisy: the VWAP of the LAST \$X traded up to D's 20:00 (\$25k / \$50k), reaching back into RTH when the after hours is thinner than \$X. A thin after hours then anchors near D's close, which is the right price for a PM name.
  - The OMS has D's tape to 20:00 (the session runs to 20:05), so the anchor is known at 04:00.
- **The volume-weighted EWMA anchor** (user: *"What if we used a volume weighted EWMA with a halflife of 30m?"*): on D's 1 s bars 09:30–20:00, anchor = Σ w·v·p / Σ w·v with w = 2^(−(20:00 − t) / 30 min). It is never empty: a thin after hours leaves it near D's late-RTH price. Script: `scripts/news/pm_ah_ewma.py` → `pm_ah_ewma.md`.

| gate (trades before 07:00) | AH: trades · PF · 2016–23 / 2024–26 | PM: trades · PF · 2016–23 / 2024–26 |
|---|---|---|
| D's close +10 % | 5,902 · 2.40 · 4.71 / 2.26 | 6,446 · 2.70 · 4.43 / 2.55 |
| D's close +30 % | 5,029 · 2.67 · 5.33 / 2.50 | 3,882 · 2.82 · 4.49 / 2.66 |
| the AH last 30 min +10 % | 3,511 · 3.26 · 7.09 / 3.03 | 6,254 · 2.74 · 4.47 / 2.58 |
| **the EWMA +10 %** | 3,451 · **3.24** · 5.63 / **3.05** | 6,290 · **2.73** · 4.49 / 2.58 |
| the EWMA +20 % | 2,447 · 3.56 · 6.60 / 3.33 | 4,943 · 2.83 · 4.42 / 2.68 |

  - **The EWMA matches the last-30-minute anchor in both groups** (AH 3.24 vs 3.26, PM 2.73 vs 2.74) with no fallback rule. Its distance table is as monotone (AH +15…+30 %: 2.96–3.21; ≥ +50 %: 4.85–29.6).
  - **The PM trades whose last 30 min was under \$5k score 2.41 under EVERY anchor**, the close included. So their weakness is the trades themselves (no after-hours interest), not a noisy anchor.
  - → The gate: **entry ≥ the 30-min volume-weighted EWMA of D's tape (to 20:00) × 1.10, both variants.** The OMS computes it as D's tape streams (or from the backfill) and has it at 04:00.

## §49ay — the STOPPED system with the EWMA +10 % gate, whole market, mc = 0 (2026-12-26)

The full tables (§49ay and §49az): [pm_ewma.md](pm_ewma.md), generated by `scripts/news/pm_ewma_report.py`.

User 12-25: rerun the stopped system with §49ax's gate and the sizing features; 12-26: "we can run it with mc = 0. We should just write down the exit marks for
the stop and otherwise simulate it as unstopped". `scripts/news/pm_ewma_book.py` (every setup of every common stock / ADR before 12:00 with its DECISION price
— the last 1 s VWAP before the entry second — ≥ the EWMA; each setup its own trade, so gates and sizing post hoc are EXACT; both the stopped result y and the
unstopped y_ns per setup) → `data/news/ah_spikers/pm_ewma_legs.parquet` (225,684 setups, 32 min); `scripts/news/pm_ewma_report.py` → `pm_ewma.md`. Busted days
out: every busts*.parquet with n_bust ≥ 100 (the new scan `busts_ewma.parquet`: 15,450 ticker-days, 8 more ≥ 100, all narrow-range). The release flag now from
the pr_llm archive for EVERY name (16:00–20:00 of D), not only events.parquet's ≥ +30 % spikes.

At the +10 % gate (67,747 setups on 30,402 ticker-days), PF per setup, stopped · no stop:

| group | 04:00–07:00 | 07:00–09:30 | 09:30–12:00 |
|---|---|---|---|
| AH | 1.96 · 3.22 (3,449) | 1.47 · 1.92 (2,304) | 1.48 · 1.64 (3,714) |
| PM | 1.78 · 2.74 (6,296) | 1.53 · 1.62 (14,013) | 1.25 · 1.24 (37,971; net 0.94 at 1 %) |

- ⭐ **The distance grades PM legs before 07:00 in the STOPPED book**: +10–15 % 1.22 → +15–20 % 1.33 → +20–30 % 1.49 → +30–50 % 1.67 → +50–100 % 2.13 →
  ≥ +100 % 2.60 (monotone). AH before 07:00 grades from +50 % (2.30, 3.54). 07:00–09:30 is flat in the distance for both groups; PM 09:30–12:00 grades only from
  +50 % and is the bulk of the setups, at a PF that 1 % costs take below 1.
- **The stop costs PF before 07:00** (AH 3.22 → 1.96, PM 2.74 → 1.78; 58–64 % of setups stopped) and **buys the tail**: worst ticker-day Σ −102 / −137 % vs
  −1,245 / −3,256 % unstopped; ticker-days ≤ −100 %: 1 / 2 vs 63 / 88; CVaR 1 % −27 / −29 % vs −173 / −289 %.
- **Setup number** (PM, before 07:00): 1.62 / 1.89 / 2.23 / 2.49 for setups 1 / 2 / 3 / 4–5 — the later setups better, as §49an.
- **D's own move** (PM, before 07:00): D ≤ −10 % 1.95 vs 1.58–1.80 otherwise — §49ao's size-up holds. AH: no clean pattern.
- **A release in D's after hours** (news era): AH before 07:00 1.78 vs 1.92 without; AH 09:30–12:00 0.96 vs 1.30. PM with a release 3.04 (97 setups) before 07:00.

## §49az — the 07:00–09:30 setups by what the stock did BEFORE 07:00 (2026-12-26)

User: "Is the distance not grading these properly because a lot of the setups in this group include runaways that start before 7 ET and just keep going? What if
looked at moves that were quiet before 7 ET and only had their first setups past 7 ET?" `scripts/news/pm_ewma_pre7.py` (each ticker-day's 04:00–07:00 tape:
$ volume, traded seconds, the 07:00 price, the high) → `pm_ewma_pre7.parquet`; the tables at the end of [pm_ewma.md](pm_ewma.md). Four classes at the +10 % gate:

| before 07:00 | PM: PF stopped · no stop (setups) | PM, the day's first 07:00+ setup only |
|---|---|---|
| a setup before 07:00 (the runaways) | 1.47 · 1.48 (1,297) | 1.36 · 1.54 (607) |
| no setup, but already over the gate | 1.43 · 1.49 (2,455) | 1.34 · 1.62 (1,369) |
| traded ≥ $10k, under the gate | 1.46 · 1.79 (3,289) | 1.43 · 1.85 (1,896) |
| quiet (< $10k), under the gate | 1.59 · 1.64 (6,972) | 1.75 · 1.80 (3,948) |

- **The runaway explanation does not hold.** The runaways are only a little worse (1.47 vs 1.59), and the QUIET names — the largest class — do not grade by the
  distance either: 1.70 / 1.85 / 1.88 / 1.51 / 1.48 / 1.51 from +10 % to ≥ +100 % over the EWMA. Over the 07:00 price instead it runs the other way (2.33 under
  +10 %, 1.40–1.63 above).
- **The quiet names' first 07:00+ setup is the best cell: PF 1.75 stopped (3,948).**
- Untested explanation: 07:00–09:30 is when releases drop (07:00, 08:00), so a move that starts then is a news repricing rather than an over-extension; the next
  test is a release on D+1 04:00–09:30 before the setup.

## §49ba — the setups split by a release on D+1 before the setup (2026-12-26)

User: "run the release split" (§49az's open question). `scripts/news/pm_ewma_release.py` → [pm_ewma_release.md](pm_ewma_release.md). Every release of every ticker
(pr_llm, NewsWare 2023-09-08 … Benzinga 2026-11-27; overnight ones stamped 04:00 of D+1) with its Haiku labels; a setup has "a release before it" when one is
stamped on D+1 at or before its decision second. The +10 % gate, the news era only (41,420 setups). ⚠ Benzinga's PRN stamps can be early (§23).

- **07:00–09:30 IS the news window**: a release precedes 55 % of the PM setups there (14 % before 07:00, 24 % after the open; AH 1 / 12 / 9 %).
- **With a release, the distance grades BACKWARDS** (PM 07:00–09:30: 1.72 / 2.07 / 1.73 / 1.42 / 1.54 / 1.30 from +10 % to ≥ +100 %): the bigger the move on news,
  the worse the fade — a repricing, not an over-extension. Fading right after a release is fine (≤ 30 min: PF 1.68, 3,454 setups) — ⚠ the territory of the
  news spike fade, so these setups overlap that system.
- **Without a release the 07:00–09:30 distance is still flat** stopped (1.43 / 1.04 / 1.46 / 1.31 / 1.44 / 1.52; PF 1.38 overall); unstopped it rises to +50 %
  (1.77 → 2.50) then drops (1.15 at ≥ +100 %). So the news explains the backwards half, not the whole flatness: **07:00–09:30 stays flat-sized**.
- **Before 07:00 without a release** the distance grades cleanly: 1.14 → 1.36 → 1.47 → 1.66 → 1.98 → 2.37 (PM, 4,743 setups).
- **PM 09:30–12:00 without a release** is flat at 1.0–1.1 up to +50 %, then 1.44 / 1.71 — supports requiring +50 % after the open.
- An offering before the setup: PM 07:00–09:30 1.26 stopped, 0.87 unstopped (668) — no reason to prefer these.

## §49bb — the session-high short vs the news spike fade (2026-12-26)

User: "run the overlap check". `scripts/news/pm_ewma_overlap.py` → [pm_ewma_overlap.md](pm_ewma_overlap.md). The fade = news_portfolio_sim.py's book (871 first
legs + 274 adds, 2023-09-08 … 2026-11-27); a setup OVERLAPS when a fade position is open on its ticker at its entry second.

- **From our side the overlap is small**: a fade position is open at 8.0 % of the PM 07:00–09:30 setups (806), ≤ 0.7 % everywhere else. Those overlapping
  setups do well (PM 07:00–09:30 PF 1.79 stopped vs 1.46 without a fade that day).
- **From the fade's side it is large**: 620 of its 871 first legs (71 %) have one of our setups while they are held (the fade's PF 1.79 there; 3.20 on the 165
  with no setup of ours that day). ⚠ "our setup that day, not while held" (86 first legs, PF 0.27) is outcome-correlated — setups after the fade's stop mean the
  stock kept making highs — not a filter.
- **No double exposure in the OMS by construction**: the Fader sends ONE want per ticker, the highest-priority live subsystem's, and News is on top
  (Fader.fs). While the fade holds, our setup is not traded; we lose the 8 % overlap of PM 07:00–09:30, the fade keeps its trades.

## §49bc — 20-MINUTE-HIGH setups (below the session high) and the price slopes / acceleration (2026-12-26)

User: "do the spike-short slopes … 15,20,25,30m … acceleration using a 5m OLS slope and a 3m slope of OLS slope … test the system using 3m since the last 20m high
entries. In particular in SpikeFader entries below the session high that match the setup do a lot better than those at the session high".
`scripts/news/pm_ewma_h20.py` (§49ay's build with the setup = a 20-min high that no higher bar beats for 3 min; `sess_hi` marks the ones that were also session
highs — on 2025-06-16 exactly §49ay's 97 setups, identical results; the +10 % gate; 105,515 setups, 19 min) → `pm_ewma_h20_legs.parquet`; the new ticker-days
bust-scanned (`busts_h20.parquet`, 5 more ≥ 100); `scripts/news/pm_ewma_h20_report.py` → [pm_ewma_h20.md](pm_ewma_h20.md).

**Below the session high** (PF stopped, setups):

| | AH 04:00–07:00 | AH 07:00–09:30 | AH 09:30–12:00 | PM 04:00–07:00 | PM 07:00–09:30 | PM 09:30–12:00 |
|---|---|---|---|---|---|---|
| at the session high | 1.96 (3,449) | 1.47 (2,304) | 1.48 (3,714) | 1.78 (6,296) | 1.53 (14,013) | 1.25 (37,971) |
| below 0–10 % | 1.60 (783) | 1.40 (1,126) | 1.57 (1,780) | 1.99 (818) | 1.34 (2,736) | 1.12 (12,614) |
| below ≥ 10 % | 2.23 (814) | 1.64 (1,480) | 1.63 (2,688) | 2.08 (941) | 1.47 (2,734) | 1.45 (8,956) |

- **Depth matters, as in SpikeFader**: a stall ≥ 10 % below the session high (a failed second push) shorts better than the session high in 5 of 6 cells, and
  ≥ 40 % below is the best row in most windows (PM 07:00–09:30 2.20, PM 09:30–12:00 1.78, AH 09:30–12:00 2.36). A stall just under the high (0–5 %) is WORSE.
- ⭐ **PM 09:30–12:00 below the high by ≥ 10 %: PF 1.45 on 8,956 setups** — vs 1.25 at the session high, the weak slot of §49ay. With the deep-below rows the
  after-open PM slot becomes tradable without the +50 % gate.
- **It holds in 2024–26** (below ≥ 10 % vs at the high, stopped): AH 2.23 / 1.85, 1.61 / 1.44, 1.57 / 1.23; PM 2.03 / 1.67, 1.43 / 1.45, 1.40 / 1.16 — better in
  5 of 6 cells, equal in PM 07:00–09:30.
- The distance over the EWMA still grades the below-the-high setups (AH ≥ +100 % 2.30–2.72; PM 1.22 → 2.55 before 07:00).

**The slopes** (s_W over 5–30 min, quintiles): no consistent PF shape in any window. The longer slopes (10–30 min) have a NEGATIVE Spearman with y (−0.06 to
−0.20: a steep 30-min rise means more stop-outs) while their top quintile's PF is often the highest (bigger wins) — they move the variance, not the PF.
**The acceleration a_300** (> 0 = the rise still accelerating; at a 3-min-standing high it is mostly negative): Spearman +0.12 … +0.22 everywhere; PM 04:00–07:00
stopped PF by quintile 1.56 / 1.76 / 1.78 / 2.06 / 2.33 (a slope that has NOT collapsed after the high — a sideways stall — shorts best), but the unstopped PF
runs the other way (2.41 … 1.77): the effect is on the stop-outs, not the fade. Elsewhere flat. a_600: weaker. Not a feature yet.

## §49bd — the STALL's volume: the last 3 minutes vs the 30 / 60-minute median (2026-12-26)

User: "I'd like to compare the volume in the past 3m from the 30-60m median and see if that makes a difference." `scripts/news/pm_ewma_vol3.py` (77 s) → per
setup of §49bc's book: v3 = the shares traded in the 3 min before the decision — which ARE the stall, the high standing 3 min — against the median 3-min block over
the previous 30 / 60 min (empty blocks = 0); r = ln((v3 + 1) / (median + 1)). `scripts/news/pm_ewma_vol3_report.py` → [pm_ewma_vol3.md](pm_ewma_vol3.md).

- ⭐ **Before 07:00 a QUIET stall shorts best** (r30 quintiles within each slot, stopped PF): PM 04:00–07:00 **2.46** / 2.14 / 1.60 / 1.58 / 1.65 — in both eras
  (2016–23 4.07 → 2.08; 2024–26 2.38 / 1.97 / 1.47 / 1.46 / 1.61); AH 04:00–07:00 2.40 / 2.08 / 1.57 / 1.80 / 2.08 (q1 best in both eras, a U). At the session
  high alone: PM 04:00–07:00 quiet tercile 2.50 vs 1.62 / 1.64. The q1 edge ≈ ≤ 1.7× the 30-min median: the volume has dried up at the high — exhaustion.
  ⚠ Before 07:00 the 30-min median is often 0, so the top quintiles (v3 / median up to 10⁵×) are trading resuming after silence, not a busy stall.
- **From 07:00 it is weak or inconsistent**: PM 07:00–09:30 the busiest quintile is best (1.70; 2024–26 1.62 vs 1.29–1.47); PM 09:30–12:00 rises in 2016–23
  (1.19 → 1.58) and falls in 2024–26 (1.21 → 1.12); AH after 07:00 no order. r60 tells the same story.
- Candidate feature: a quiet-stall size-up for entries before 07:00 (r30 in its bottom two quintiles), not a gate; to fit alongside the distance and the setup number.
- **Partly a proxy for the setup number** (user: "I wonder if this is just a proxy for the setup number?"). Before 07:00 Spearman r30 vs the setup number −0.74
  (PM) / −0.69 (AH): 84–90 % of the two busiest quintiles are the day's FIRST setup (no history in the 30 min before it, the median often 0), the quietest are
  mostly 3rd+ setups. **Within the setup number the quiet stall still wins for PM**: 1st setups q2 2.31 (192) vs q3–q5 1.55–1.66; 2nd 2.03 / 2.31 vs
  1.51–1.74; 3rd–4th 2.74 / 2.12 vs 1.50; and within each hour (04–05 / 05–06 / 06–07) q1–q2 ≥ 2.00 vs q3–q5 1.22–1.90. **For AH it is mostly the proxy**
  (within the setup number no consistent order). To be settled by fitting the two together.

## §49be — the distance, the setup number and the stall's volume FITTED TOGETHER, entries before 07:00 (2026-12-26)

User: "fit the three together". `scripts/news/pm_ewma_fit.py` → [pm_ewma_fit.md](pm_ewma_fit.md). FlushFader's harness (logistic P(win) + log-link mean win / loss →
predicted PF−1, size = clip(·, 0.125, 2)) on §49bc's book before 07:00 (PM 8,055 setups, AH 5,046), terms z-scored: dist = ln(price / EWMA), setup =
ln(min(n, 8)), stall = r30. Out of sample: (1) odd vs even years cross-fit; (2) fit 2016–23 → 2024–26 (⚠ 2016–23 has only 785 / 425 setups and its higher PF
pushes most sizes to the cap of 2, so this test compresses the differences). Sized PF, Δ vs flat [90 % day bootstrap]:

| sizing | PM (1) | PM (2) | AH (1) | AH (2) |
|---|---|---|---|---|
| flat | 1.816 | 1.722 | 1.901 | 1.855 |
| dist | 2.005 (+0.189 [+0.14, +0.24]) | 1.775 (+0.053) | 2.124 (+0.223 [+0.16, +0.29]) | 1.924 (+0.069) |
| setup | 1.880 (+0.064) | 1.743 (+0.021) | 1.931 (+0.030) | 1.870 (+0.015) |
| stall | 1.854 (+0.038) | 1.736 (+0.015) | 1.896 (−0.005) | 1.840 (−0.015) |
| dist + setup | 1.995 | 1.788 | 2.120 | 1.910 |
| dist + setup + stall | 1.995 (vs dist + setup −0.000, 49 %) | 1.788 (+0.000, 53 %) | 2.143 (+0.023, 97 %) | 1.898 (−0.012, 0 %) |

- **The distance carries the sizing** (+0.19 / +0.22 PF odd/even, +0.05 / +0.07 forward; every bootstrap > 0). Per sd it scales the WINS more than the losses
  (PM W × 1.28, L × 1.22).
- **The stall's volume adds nothing once the distance and the setup number are in** (PM ±0.000 both tests; AH +0.023 odd/even but −0.012 forward): §49bd's
  effect is the setup number and the distance (Spearman setup/stall −0.74, dist/stall −0.35). Dropped.
- **The setup number adds little on top of the distance** (dist + setup vs dist: PM −0.010 odd/even, +0.013 forward; AH −0.004 / −0.014): later setups lose
  less (L × 0.76 per sd) but win less often (p × 0.85) — it overlaps the distance (Spearman +0.43). §49an's setup-number size-up is mostly the distance.
- **Sizing before 07:00 = the distance alone** (optionally + the setup number, a wash).

## §49bf — DAWNFADER (the 04:00–07:00 system, named 2026-12-26), ONE POSITION PER TICKER

User: "I like DawnFader. Let's go for it then … Run the one-position-per-ticker sim first." The production Fader holds one want per ticker, so mc = 0 becomes a
sequence per ticker-day: the first eligible setup; a stop frees the ticker at the cover's fill, the next setup after it may enter; a time exit ends the day;
≤ 9 legs. Exact from §49bc's setups (each setup's result depends only on its own entry). `scripts/news/dawnfader_seq.py` → [dawnfader_seq.md](dawnfader_seq.md),
the book `data/news/ah_spikers/dawnfader_seq_book.parquet`. Entries 04:00–07:00, the +10 % EWMA gate, busted days out.

| group | setup rule | mc = 0 PF | seq legs · ticker-days | seq PF | net PF 1 % | 2016–23 / 2024–26 | worst ticker-day | distance-sized seq PF |
|---|---|---|---|---|---|---|---|---|
| AH | (A) session highs | 1.96 | 3,247 · 1,840 | 1.97 | 1.73 | 2.99 / 1.85 | −93 % | 2.12 |
| AH | (B) every 20-min high | 1.95 | 3,426 · 1,873 | 1.95 | 1.71 | 2.98 / 1.83 | −93 % | 2.12 |
| AH | (C) session highs + ≥ 10 % below | 2.00 | 3,301 · 1,848 | 1.97 | 1.73 | 3.00 / 1.85 | −93 % | 2.14 |
| PM | (A) | 1.78 | 5,929 · 3,773 | 1.77 | 1.56 | 2.94 / 1.65 | −137 % | 1.95 |
| PM | (B) | 1.82 | 6,240 · 3,833 | 1.77 | 1.56 | 2.99 / 1.65 | −170 % | 1.95 |
| PM | (C) | 1.81 | 6,066 · 3,790 | 1.76 | 1.55 | 2.94 / 1.64 | −165 % | 1.93 |

- **One position per ticker costs nothing**: the sequence's PF equals mc = 0's (most setups of a ticker-day come after its first leg's exit).
- **The setup rule does not matter before 07:00**: (A) / (B) / (C) within 0.02 — §49bc's below-the-high edge lives after 07:00. (B) adds 5 % more legs at the
  same PF; (A) is the simplest.
- **The distance still grades the sequence** (C): PM 1.22 → 1.35 → 1.52 → 1.61 → 2.09 → 2.51, AH 1.57 → 3.55; distance-sized PF 2.02 vs flat 1.83 (both groups).
- ⚠ **The history is 2021+**: the 1 s tape has almost no bars before 07:00 until 2020 (2018–19 ~1/10 of 2021's), so "2016–23" here is 2021–23
  (1,089 legs, PF 2.7–3.1); 2024–26 PF 1.66–1.76 on 8,278 legs.
- **Concurrency**: 8–13 legs a day in 2024–26 (2026: 13.3), up to 19 positions open at once — at the 5 % position cap that is up to 95 % of the account short, so
  L2's unit cap will bind on busy mornings. The worst day (both groups): −166 % of a leg (2026).

## §49bg — DAWNFADER's BORROW (2026-12-26)

User: "run the borrow check". `borrow_check.py --system file` on §49bf's 5,638 ticker-days (iBorrowDesk account 3: 622 units, 2,375 left) →
`data/borrow_ibkr/signals_file_dawnfader_signals.parquet`; `scripts/news/dawnfader_borrow.py` → [dawnfader_borrow.md](dawnfader_borrow.md). The causal state for a
04:00–07:00 entry = `avail_prev` (the previous day's last snapshot, ~16:39); the 08:50 snapshot is a lookahead (shown, not used).

| the evening before | legs | PF (all) | PF 2024–26 |
|---|---|---|---|
| ≥ $25k available (at the entry price) | 5,813 (62 %) | 1.74 | 1.63 |
| $5k–25k | 777 (8 %) | 1.80 | 1.65 |
| < $5k | 527 (6 %) | 1.94 | 1.88 |
| none | 1,042 (11 %) | 1.96 | 1.85 |
| no IBKR data (no line, not requestable) | 1,179 (13 %) | 2.11 | 1.89 |

- **76 % of the legs had IBKR shares the evening before; 62 % ≥ $25k.** The borrowable book is a little WORSE than the rest (PF 1.76 vs 2.08; the book 1.83):
  the hardest-to-borrow names fade best — the usual adverse selection. The tradable IBKR book ≈ PF 1.74–1.76.
- **The fee** (a same-day cover pays none at IBKR) does not sort the PF (1.66–1.96 across < 5 % … ≥ 100 % a year).
- **Does the evening's inventory survive to 04:00–07:00?** te-borrow's archive, IBKR's whole usa.txt (20,087 USD symbols), 12-23 16:28 vs 12-24:
  unchanged 78 % at 04:10, 76 % at 04:58, 67–69 % at 06:00–06:48; only ~200 symbols (1 %) go to 0 by 04:00–07:00. **IBKR's morning reshuffle is at ~07:30–07:50**
  (07:51: 58 % changed, 1,086 to 0). So for entries before 07:00 the evening snapshot is a fair proxy — ⚠ one night (the eve of a half day), all symbols, not the
  spikers; the 08:50 lookahead table shows the spikers DO get borrowed out by 08:50 (4,528 legs available → 0, PF 1.51 vs 2.35 still available) — whether that
  happens before or after our entry is unknown. The te-borrow archive answers it once it holds a few weeks of DawnFader's own names.
- Alpaca (easy-to-borrow names): no history; te-borrow archives its lists and locates since 12-23.

## §49bh — DawnFader's real premarket fills (2026-12-26)

User: *"Commit the research and run the premarket fill sim."* `scripts/news/dawnfader_fill.py` + `dawnfader_fill_report.py` → `docs/dawnfader_fill.md`.
§49bf's book (one position per ticker), 2024–26: 8,278 legs, the real NBBO and prints (the queue model of `flushfader_entry_sim.py`, the short on the mirrored
book), the \$5k notional, fees (maker +0.20c, taker −0.30c a share).

- **The premarket is tradeable with makers.** The spread at the signal is a median 55 bp (p90 168 bp); the OMS's ratchet (3 s steps, floor −500 bp) fills 100 %
  of the legs (99 % of the shares) in a median 7.9 s, 17 % of them as a taker at the end.
- **Real vs the model on the same legs:** the ratchet **1.66 vs 1.70** (mean +4.30 vs +4.54 % a leg — about 0.25 % a leg of slippage). The entry is a median
  3 bp worse than the model's \$5k VWAP; the stop covers a median 1 bp worse (p90 126 bp).
- **The entry rules:** peg inside 1.68 (fills in 2.8 s, never a taker), step 3s|100bp 1.70 (98 % filled), join the ask 1.73 but only 90 % filled (and the
  filled legs are the weaker ones: the model gives them 1.49) — none is clearly better than the ratchet. **Taking the bid costs the most: 1.48.**
- **Where the slippage is:** PM 1.55 / 1.63 (AH 1.88 / 1.85), \$1–5 names 1.37 / 1.49, 06:00–07:00 1.45 / 1.57. Sub-\$1 names fill BETTER than the model
  (1.87 / 1.79; 43 bp spreads). 2026: 1.58 / 1.65.
- Covering at the ask instead of the ratchet: 1.57 (−0.09 PF) — the ratchet cover earns its keep.
- **The cover that never crosses** (user: *"the actual ratchet orders we're using in the OMS don't cross the spread except by accident"*): the sim's cover took the
  ask after 60 s (stops) / 300 s (time exits). Rerun with the 3 s ratchet working 840 s before anything is taken (`sim2.parquet`, cover 'patient'): **PF 1.67
  both ways**, mean +4.40 vs +4.35 %; the stop covers fill inside the first 60 s on nearly every leg (the median, p10 and p90 price differences are 0 bp).
  The ~18 % 'taker' share that remains is the sim's conservative accounting — the quote moving ONTO our resting price (or a re-price landing after it moved),
  booked at the quote with the taker fee — not a deliberate cross.

## §49bi — Volume taper at the highs: short the fading high instead of waiting 3 min? (2026-12-26)

User: *"how often the market continues making new highs after the volume starts to taper off … how often is the preceding 1m a peak in volume compared to say
the last 20m? … entries when the stock is still making new highs, but the volume starts to decline off its peak would be better than waiting 3m"*; *"an EWMA of
volume with a half life of 1m at the anchor and compare it to the max of that EWMA over the last 20m"*.
`scripts/news/dawnfader_taper.py` (whole market, DawnFader's rules: 04:00–07:00, the +10 % EWMA gate, rule C) + `dawnfader_taper_report.py` → `docs/dawnfader_taper.md`.
r = the volume EWMA (half-life 60 s) at the high ÷ its max over the previous 20 min.

- **The anchor is usually the volume climax.** 55 % of DawnFader's anchors print with r ≥ 0.95 (the 20-min volume peak right at the high), 88 % with r ≥ 0.7;
  only 2 % below 0.5. A stock rarely makes its standing high on fading volume.
- **Fading volume does not predict the top.** Of every 20-min high, ~5 % stand 3 min, whatever r is (AH 5 % at r 0.3–0.5, 6 % at 0.95–1; PM 4 % / 6 %).
  The next 3 min go a median +3.0 % further at low r and +4.1 % at r ≥ 0.95 — slightly less, not a stop.
- **The books (one position per ticker, stopped):** waiting 3 min wins.

  | | 3m (DawnFader) | short AT every 20-min high | at a high with r ≤ 0.7 | r ≤ 0.5 |
  |---|---|---|---|---|
  | AH PF (legs) | **2.08** (2,548) | 1.61 (3,693) | 1.78 (1,362) | 1.64 (380) |
  | PM PF (legs) | **1.90** (3,831) | 1.68 (5,343) | 1.77 (1,559) | 1.75 (439) |
  | 2024–26 AH / PM | **1.96 / 1.76** | 1.55 / 1.59 | 1.75 / 1.68 | 1.68 / 1.71 |
  | stopped | 65 % / 60 % | 64 % / 61 % | 74 % / 72 % | 77 % / 74 % |

  The taper entries are stopped more often (72–77 %), and they don't even come earlier: the first r ≤ 0.7 entry is a median 2.4 (AH) / 5.0 (PM) min AFTER
  DawnFader's first entry on the same ticker-day, because fading-volume highs come late in the run.
- **As a feature of the 3-min entry, r may help.** DawnFader setups whose anchor printed at r 0.5–0.7: PF 2.83 AH / 2.67 PM (382 / 395) against 2.07 / 1.74 at
  r ≥ 0.95 (1,631 / 2,590); 2024–26: 2.53 vs 1.75. A high that stands on already-fading volume fades better. ⏭ Not yet tested against the distance (§49be's
  sizing model) — a candidate term, not a rule.
- Caveat: 2016–23 PFs rest on 2021–23 (the 1 s tape barely covers the premarket before 2020).

## §49bj — Deceleration at the highs: short a decelerating breakout? (2026-12-26)

User: *"What when the 5-minute price slope is decelerating based on the 3m OLS slope of it? Would shorting into a big breakout be viable if the price slope is
decelerating and the volume is starting to come off the peak even if the stock itself is making new highs?"* §49bi's build with s_300 (the OLS slope of ln VWAP
over 5 min) and a_300 (the OLS slope of s_300 over 3 min) at every bar (vectorized; identical to §49bc's feats()); dec = a_300 < 0. `docs/dawnfader_taper.md`.

- 35 % of the 20-min highs are decelerating. **Deceleration does not predict the top either:** 4–7 % of the highs stand 3 min in every slope × volume cell,
  and the next 3 min run as far (median +3.6 % decelerating vs +3.2 % accelerating at r 0.7–0.95, AH).
- **The books (one position per ticker, stopped):**

  | | 3m (DawnFader) | dec | dec · r ≤ 0.7 | dec · r ≤ 0.5 |
  |---|---|---|---|---|
  | AH PF (legs) · Σ % | **2.08** (2,548) · 16,227 | 1.70 (2,217) · 10,269 | 1.82 (855) · 3,494 | 1.72 (192) · 631 |
  | PM PF (legs) · Σ % | 1.90 (3,831) · **20,991** | 1.73 (3,069) · 14,318 | **1.94** (979) · 4,350 | 1.70 (234) · 712 |
  | 2024–26 AH / PM | 1.96 / 1.76 | 1.64 / 1.64 | 1.76 / 1.84 | 1.75 / 1.61 |
  | stopped AH / PM | 65 % / 60 % | 69 % / 65 % | 75 % / 71 % | 77 % / 74 % |

  Deceleration + fading volume is the best of the at-the-high entries and matches DawnFader's PF in PM, but on a quarter of the legs and a fifth of the
  profit, stopped more often — and its first entry comes a median 2.5 (AH) / 6.4 (PM) min AFTER DawnFader's, not before. Not a replacement.
- **As features of the 3-min entry, both point the same way:** setups whose anchor was decelerating: PF 2.15 AH / 2.09 PM vs 2.10 / 1.89 accelerating
  (2024–26 2.07 vs 1.82); and §49bi's fading-volume anchors (r 0.5–0.7) 2.83 / 2.67. ⏭ Test a_300 and r at the anchor in §49be's sizing model next to the
  distance.

## §49bk — THE DAWNFADER REFERENCE BOOK (2026-12-26)

User: *"make a new reference book for this type of research. Every 20m high from 4-7ET, and how the stock behaved 1,2 and 3m after that … The current
DawnFader system would be a subset of that"*; plus the stop armed 3 min after the high, earlier DawnFader entries on fading volume, the 20-min volume vs the
60-session median, the 20-min \$ volume and FlushFader's volat_20m. `scripts/news/dawnfader_ref.py` → `data/news/ah_spikers/dawnfader_ref.parquet` (395,033
anchors: every 20-min high 04:00–07:00 at the +10 % gate; per anchor its features and, at marks 0 / 60 / 120 / 180 s, the new-high count since the anchor, the
slopes, the volume ratio, continuity, the gate, and the short entered there: unstopped, stopped with the stop armed at the entry, and armed 3 min after the
anchor). `dawnfader_ref_report.py` → `docs/dawnfader_ref.md`. DawnFader = rule C, no new high in the 3 min, the gate and continuity at +3 min: **it reproduces
§49bc / §49bf exactly** (2025-06-16: 32 / 32 setups, Δy = 0; the books AH 1.97, PM 1.76).

⚠ **Correction to §49bi / §49bj:** their candidate highs also required ≥ 162 bars in the 180 s BEFORE the high, so their '3m' book was a subset of DawnFader
(6,379 of 9,398 legs; PF 2.08 / 1.90 instead of 1.97 / 1.76). Against the full DawnFader the at-the-high entries still trail in AH (dec · r ≤ 0.7 1.82 vs
1.97); in PM dec · r ≤ 0.7 is 1.94 vs 1.76, but on 979 legs vs 6,088 (Σ 4,350 % vs 29,329 %).

- **The stop armed 3 min after the high, for the at-the-high entries: no help.** Every high AH 1.62 → 1.63, PM 1.68 → 1.69; dec AH 1.70 → 1.70, PM 1.73 →
  1.72; dec · r ≤ 0.7 gets WORSE (AH 1.82 → 1.69, PM 1.94 → 1.83), and the PM worst ticker-day goes from −146 % to −279 %.
- **Entering DawnFader earlier on a fading anchor: no gain as timing.** The fading anchors (r ≤ 0.7) are better at every mark (mc = 0, AH 2.57 / 2.68 / 2.78 at
  +1 / +2 / +3 min, PM 2.37 / 2.32 / 2.50, vs ≈ 1.8 for r > 0.7) — but best at the full 3 min. The hybrid book (r ≤ 0.7 → enter at +1 or +2 min, else wait)
  = DawnFader: AH 1.95–1.98 vs 1.97, PM 1.75–1.76 vs 1.76. ⇒ r is a SIZING feature, not a timing one.
- **The new highs in between don't matter much (mc = 0):** entering 3 min after ANY gated 20-min high, PF by the new highs printed in those 3 min — 0: 2.00 /
  1.81, 1: 1.97 / 1.79, 2: 1.96 / 1.77, 3–5: 1.94 / 1.81, 6–20: 1.96 / 1.86, > 20: 1.90 / 1.96 (AH / PM). The standing high is not where the edge comes from;
  the gate (+10 % over D's EWMA, before 07:00) is. (Overlapping setups — a ranking, not a book.)
- **The new features on DawnFader's setups (mc = 0, stopped PF AH / PM):**
  - **dv20** (the \$ traded in the last ~20 min, EWMA): monotone UP — \$50–200k 1.59 / 1.42, \$0.2–1M 1.88 / 1.69, \$1–5M 1.99 / 1.89, ≥ \$5M **2.34 / 2.09**;
    2024–26 1.39 → 2.16. ρ with the distance +0.26.
  - **volat** (FlushFader's volat_20m): DOWN in PM — the lowest quintile 2.16, the highest 1.59 (AH flat, 2.00 → 1.95); ρ with y −0.16 / −0.13, with the
    distance +0.37 (opposite signs: not the distance in disguise).
  - **rv20** (the 20-min volume ÷ the 60-session median day): no shape (ρ +0.02 / −0.03; the top quintile 2.08 / 2.13).
  - **cont_hi** (continuity BEFORE the anchor): ≥ 162 bars 2.12 / 1.96, 60–161 1.36–1.67, < 60 2.07 / 1.81 — mostly dv20 (ρ +0.69).
  - ⏭ The sizing candidates for §49be's model next to the distance: dv20 (+), volat (−), r at the anchor (−), a_300 < 0 (+).
- **⚠ The new highs DO matter — the flat table above was mostly overlap** (user: *"Does the number of new highs between the anchor and the 3m mark really not
  matter? That is very weird."*; `scripts/news/dawnfader_ref_nn.py` → `docs/dawnfader_ref_nn.md`). Every second of a run is its own anchor, so the 6–20 / > 20
  rows are a median 14–15 rows per ticker-day (p90 ~50), dominated by the big runners. Four checks:
  - **Books, one position per ticker** (enter 3 min after any anchor with that many new highs): AH falls steadily — 0 (DawnFader) **1.97**, 1–2 1.90, 3–5 1.88,
    6–20 1.83, > 20 1.76, any 1.71 (2024–26: 1.85 → 1.72); PM is nearly flat — 1.76 / 1.73 / 1.73 / 1.76 / 1.83 (worst day −200 %) / any 1.70.
  - **At the same distance at entry** (equal weight per ticker-day): 0–20 new highs are flat in every band; **> 20 is clearly worse where the stock is most
    extended** — +50–100 %: 3.24 → 2.53, ≥ +100 %: 6.31 → 3.62 (PF of the ticker-day means). A stock still ripping (> 20 new highs in 3 min) fades less.
  - **The same ticker-days** (5,607 with both a DawnFader setup and 6+ new-high setups): 3.34 vs 3.49 — on a given day the exact entry minute matters little.
  - Why the effect is small: the entry 3 min after a later anchor is the same run a few minutes and a few % on, and the result is dominated by the day's fade
    to the time exit. The standing high mostly decides WHICH leg is entered first — worth ~0.25 PF in AH, ~0.05 in PM.

## §49bl — DawnFader's sizing features fitted together (2026-12-26)

User: *"fit the sizing features together"*. `scripts/news/dawnfader_fit.py` → `docs/dawnfader_fit.md`. The reference book's DawnFader setups (mc = 0, AH 4,279 /
PM 7,261), §49be's harness (logistic P(win), log-link mean win / loss → predicted PF−1, size = clip(·, 0.125, 2)), out of sample by odd / even years and
forward (2016–23 → 2024–26), paired day bootstrap. Terms: dist = ln(decision price / EWMA), dv = ln(1 + dv20), volat = ln volat_20m, r = the anchor's
volume ratio, acc = a_300.

| sized PF, Δ vs dist alone [90 %] | AH odd / even | AH forward | PM odd / even | PM forward |
|---|---|---|---|---|
| dist (the planned sizing) | 2.176 | 1.989 | 2.013 | 1.759 |
| + r | **+0.023** [+0.003, +0.042] | **+0.030** [+0.008, +0.053] | +0.038 [+0.018, +0.058] | +0.010 [+0.007, +0.013] |
| + volat | +0.005 [−0.007, +0.016] | −0.004 | +0.042 [+0.017, +0.066] | **+0.042** [+0.030, +0.054] |
| + dv | −0.008 | −0.002 | +0.011 | +0.003 |
| + acc | −0.039 | −0.000 | +0.001 | −0.003 |
| + dv + volat | −0.009 | +0.003 | **+0.101** [+0.057, +0.143] | **+0.058** [+0.040, +0.076] |
| + dv + volat + r | +0.004 [−0.024, +0.031] | +0.028 [−0.012, +0.069] | **+0.131** [+0.085, +0.177] | +0.055 [+0.037, +0.073] |
| + all four | −0.020 | +0.029 | +0.130 | +0.052 |
| the four without dist | −0.182 | −0.080 | −0.144 | −0.050 |

- **The distance stays the backbone** (without it every combination loses 0.05–0.18 PF).
- **PM: \$ volume and volatility work TOGETHER** (ρ −0.42 with each other): alone dv adds ~0, volat +0.04; jointly +0.10 / +0.06 — high volatility raises the
  mean loss (× 1.40 per sd), more \$ volume lowers the win odds (× 0.73) at the same loss. r adds a little more odd / even.
- **AH: only r adds** (+0.02 / +0.03, 97 % / 99 % of the bootstrap); dv / volat are noise there.
- **acc (deceleration) adds nothing** in either group — drop it.
- **The book (one position per ticker, out-of-sample sizes):** PM dist 1.941 → dist + dv + volat + r **2.078** (2024–26 forward 1.693 → 1.750); AH dist 2.141 →
  dist + r 2.160 (forward 1.927 → 1.946); the four-term model in AH 2.135 / 1.935 (≈ dist). Sizing raises the worst ticker-day (flat −123 / −150 % of a unit →
  sized −154 / −176 %).
- ⏭ The candidate for production: **one model, dist + dv + volat + r, fitted per group** (AH ≈ dist, PM +0.06–0.13). AH 2016–23 has only 406 setups, so its
  forward fit leans on little data.

## §49bm — Which volatility for DawnFader's sizing (2026-12-26)

User: *"Would 20m volatility the FlushFader way be better than using the 20m standard deviation calculated using the same EWMA? Let's also try calculating the
volume weighted standard deviation and compare it to the other 2."* The reference book now carries sd20 / vsd20 at every anchor (the EWMA, half-life 20 min,
standard deviation of ln price, per 1 s bar / volume-weighted; checked by brute force); `scripts/news/dawnfader_fit_vol.py` → `docs/dawnfader_fit_vol.md`.

- **They measure different things.** volat (FlushFader's: the EWMA of |30-bar slot returns|) is the tape's NOISE: ρ with the distance only +0.18. sd / vsd are the
  price's DISPERSION over ~20 min, i.e. largely how far it just ran: ρ with the distance +0.62 / +0.65. sd and vsd are nearly the same (ρ +0.92).
- **Alone (stopped PF by quintile):** volat falls in PM (2.16 → 1.59, monotone; AH flat); sd / vsd RISE at the top (the top quintile AH 2.30 / 2.16, PM 2.13 /
  2.13) because they ride the distance.
- **In the fit (dist + dv + X + r), Δ vs dist alone:**

  | X | AH odd/even | AH forward | PM odd/even | PM forward | book PF AH (fwd) | book PF PM (fwd) |
  |---|---|---|---|---|---|---|
  | volat | +0.004 | +0.028 | **+0.131** | **+0.055** | 2.135 (1.935) | **2.078 (1.750)** |
  | sd | +0.038 | +0.038 | +0.075 | +0.018 | 2.157 (1.941) | 2.010 (1.710) |
  | vsd | **+0.045** | **+0.056** | +0.079 | +0.021 | **2.156 (1.955)** | 2.016 (1.714) |
  | volat + vsd | +0.016 | +0.045 | +0.136 | +0.052 | 2.130 (1.947) | 2.082 (1.747) |

  ⇒ **PM wants FlushFader's volat** (+0.05 PF over vsd in both folds and the book). **AH prefers vsd**, by +0.02 in the book. Both together = the better one alone.
  vsd ≥ sd everywhere (volume weighting helps a little).
- ⏭ Production choice: either per group (AH dist + dv + vsd + r, PM dist + dv + volat + r), or **volat in both** for one feature set. AH would give up ~0.02 PF,
  inside AH's own noise (its Δ CIs overlap). volat already exists in the engines (Intraday.fs's volat_20m), and sd/vsd would be new code.

## §49bn — The efficiency ratio as a DawnFader sizing feature (2026-12-26)

User: *"test the efficiency ratio as a feature. I'd like to use the 20-60m low as the anchor for it since that worked much better for SpringFlyer, but let's also
test the regular 20-60m variants of it."* The reference book now carries, at every anchor, er_W = ln(P / the 30 s slot VWAP W min ago) / Σ |Δ ln slot VWAP|
(signed) and erl_W = the same from the window's LOWEST slot VWAP (SpringFlyer's erlow), W = 20 / 30 / 45 / 60 min, plus the low's age and the run from it
(checked by brute force; DawnFader still reproduces exactly). `scripts/news/dawnfader_fit_er.py` → `docs/dawnfader_fit_er.md`, on top of the decided base model
(dist + dv + volat + r).

- **Alone, a CHOPPY run fades better** (ρ with y −0.05 to −0.09): the lowest-efficiency fifth is the best (er20: AH 2.18, PM 2.05; 2024–26 2.05 vs 1.66 for the
  most efficient fifth) — SpringFlyer's T6 in the same direction. But ER is mostly volatility and liquidity in disguise (ρ with volat +0.42 to +0.68, with dv
  −0.41 to −0.49), and inside the model its sign flips (a higher ER raises the win odds, × 1.03–1.24 per sd).
- **The low anchor doesn't help here.** The anchor is already a 20-min high, so the window's low IS the start of the run (median age 16–32 min, run +26 to +32 %);
  erl ≈ er, and er is slightly stronger in every window.
- **On top of the base model (Δ sized PF):**

  | | AH odd/even | AH forward | PM odd/even | PM forward | book AH (fwd) | book PM (fwd) |
  |---|---|---|---|---|---|---|
  | base: dist + dv + volat + r | 2.180 | 2.017 | 2.144 | 1.814 | 2.135 (1.935) | 2.078 (1.750) |
  | + er60 (the best) | +0.025 [−0.003, +0.052] | +0.066 | +0.007 | +0.010 | 2.166 (2.005) | 2.083 (1.761) |
  | + er45 | +0.012 | +0.051 | +0.004 | +0.000 | 2.150 (1.989) | 2.081 (1.750) |
  | + erl45 / erl60 | +0.018 / +0.011 | +0.040 / +0.043 | −0.001 / +0.002 | +0.007 / −0.001 | 2.153 / 2.146 | 2.078 / 2.081 |
  | + er20 / erl20 | −0.007 / −0.002 | +0.013 / −0.007 | −0.000 / +0.005 | +0.004 / −0.002 | 2.136 / 2.129 | 2.077 / 2.081 |

  ⇒ **PM: nothing** (≤ +0.01 anywhere). **AH: a small gain from the 45–60 min windows**, but the odd / even interval crosses 0 and the forward gain is fitted
  on 2016–23's 406 AH setups. Not enough to add a feature: **left out.** (A candidate to re-check for AH once 2027 adds out-of-sample data.)

## §49bo — How scalable is DawnFader? (2026-12-26, branch `dawnfader`)

User: *"how scalable are the trades we're taking here based on the ~20m dollar volume feature? … Scalability should be important once our account starts getting
bigger."* §49bh's fill sim rerun at \$5k / \$25k / \$50k / \$100k a leg (2024–26, 8,278 legs; the OMS's rules: the 3 s ratchet entry, the never-cross cover), each leg
joined to dv20. `scripts/news/dawnfader_scale.py` → `docs/dawnfader_scale.md`.

⚠ **A sim fix first:** the cover had no 20 % cover cap, so on a runaway it chased: PLYX 2026-02-17 (a real \$2.39 → \$76.29 move, 502k trades, no corrections)
covered at \$25–39 on a \$3.48 short, −1,028 % at \$25k. New cover `capped` (`dawnfader_fill.py` exit_cover_cap): a stop's never-cross ratchet with its ceiling =
the OMS's cap, the rest after the quote window on the 1 s tape under the cap. PLYX → −33 % (the model −34 %). 4–8 legs were affected; the all-legs PF rises
0.03 at every size (\$5k 1.67 → 1.70).

| dv20 (the \$ in the ~20 min before the anchor) | legs | model PF | real PF \$5k | \$25k | \$50k | \$100k | mean % \$5k → \$100k |
|---|---|---|---|---|---|---|---|
| < \$200k | 1,280 | 1.55 | 1.47 | 1.29 | 1.23 | 1.19 | +3.30 → +1.57 |
| \$200k–1M | 2,360 | 1.54 | 1.51 | 1.32 | 1.25 | 1.20 | +3.64 → +1.65 |
| \$1–5M | 3,034 | 1.79 | 1.80 | 1.64 | 1.57 | 1.51 | +4.83 → +3.51 |
| \$5–20M | 1,444 | 1.93 | 1.93 | 1.83 | 1.78 | 1.73 | +5.48 → +4.69 |
| ≥ \$20M | 160 | 3.11 | 3.14 | 3.00 | 2.91 | 2.84 | +10.71 → +10.10 |
| all | 8,278 | 1.72 | 1.70 | 1.53 | 1.46 | 1.41 | +4.48 → +3.01 |

- **The high-PF trades are also the scalable ones.** Above \$5M of dv20 a \$100k leg keeps PF 1.73–2.84 and gives up < 1 pp a leg; below \$1M it falls to ~1.2 by
  \$100k (half the edge gone at \$25k already). The entries still fill (≥ 91 % even at \$100k); the cost is in the price and the covers (43 % of the cover
  shares taken at \$100k vs 18 % at \$5k).
- **The cost by participation (leg ÷ dv20, pooled):** < 0.25 % −0.03 pp median (−0.31 mean); 0.5–1 % −0.22 (−0.61); 1–2.5 % −0.40 (−0.86); 2.5–5 % −0.61 (−1.13);
  > 10 % −0.80 (−1.63). ⇒ **size a leg at ≤ ~1 % of its dv20** to keep the extra cost to ~0.5 pp: a median leg (\$1.3M) takes ~\$13k, the p75 (\$3.8M) ~\$38k,
  ≥ \$5M names \$50k+.
- **Money:** \$/day mean \$2.5k at \$5k a leg, \$9.6k at \$25k, \$16.8k at \$50k, \$29.3k at \$100k (2024–26; no account limits).
- **The worst days are correlated squeezes:** 2026-08-03 = 23 legs, 19 stopped, mostly sub-\$1 names (RITR \$0.10: a tick = 10 %); −\$104k at \$50k a leg,
  −\$233k at \$100k. That day is \$2.3M of shorts at \$100k a leg: the 5 % per-position cap and the OMS's total margin bind long before this.
- ⏭ For production: a per-leg ceiling ∝ dv20 (≈ 1 %) on top of the sizing model and the 5 % cap; and the sub-\$1 floor question (§49aj) gets sharper with size.
- **PLYX 2026-02-17, the anatomy** (user: *"Please tell me the exchange busted those trades"*): NOT busted — all 502,033 of its trades that day (and the next two days')
  carry correction 0. An air pocket in a thin premarket book: \$3.96 at 06:35:39 → \$76.29 at 06:35:49 (ten seconds of odd-lot sweeps, a few thousand shares a
  second), \$16 by 06:35:57, \$7–8 for minutes, ~\$4 by 06:53; the official daily bar shows a high of \$5.05 only because extended-hours (Form T) trades don't set
  the official high/low. The stock: 60-session median \$1.05M a day, the leg's dv20 \$578k, the day \$217M. DawnFader's legs: short 06:04:59 @ \$3.48, stop
  \$3.90 triggered 06:35:39, covered UNDER THE CAP at ~\$4.56–4.66 (−33 %); re-entered 06:38:50 @ \$7.96 → +42 % by 15:00. **The cover cap is what protects
  here, not the 5 % cap:** a 5 % position covered at \$25–76 (a stop-market or a chasing ratchet) = −30 % to −100 % of the WHOLE account; capped = −1.7 %.

## §49bp — DawnFader's maximum adverse excursion (2026-12-26)

User: *"look into what the maximum adverse excursion is for this system. Depending on the answer we might have to restrict the positions to 1 or 2% of the
account instead of the intended 5%."* `scripts/news/dawnfader_mae.py` → `docs/dawnfader_mae.md`. The reference book's DawnFader, one position per ticker,
**busted days KEPT** (a broker can liquidate on prints cancelled later): 9,439 legs, 2020-09 → 2026-12. MAE = the max price while the leg is open (entry → the
cover's fill, or 15:00 for the time exits — a little longer than the real exit) over the entry; on the 1 s tape, and on the raw trade prints for the 1,529 legs
whose 1 s MAE passed +15 %.

- **The body is small:** median +6.9 %, p90 +19.9 %, p99 +28.5 % (raw prints; the stop sits at ≤ +20 % and the capped cover fills soon after).
- **The tail is a handful of events:** p99.9 +94 %; 22 legs above +50 %, 9 above +100 %, **4 above +200 % in 6 years**: ENSC 2026-05-11 +2,656 % (busted
  prints; the capped cover waited and filled at \$0.34 after the collapse — the leg made +41 %), PLYX 2026-02-17 +2,094 % (REAL), BIYA 2026-10-07 +957 % (busted),
  GLE 2025-09-10 +323 % (real). The realized losses stay bounded by the cap: worst −90.7 % (ZCMD), p1 −23.7 %.
- **The tail does not live in the thin names:** p99 MAE 26–31 % in every dv20 band; the four > +200 % legs had dv20 \$0.6M–12M. The §49bo per-leg ceiling (∝ dv20)
  limits the cost of size, not this risk.
- **On paper, at a position fraction f of the WHOLE account (a last-trade mark):**

  | f | the worst leg | PLYX (real) | legs > 10 % of the account | > 25 % | > 50 % |
  |---|---|---|---|---|---|
  | 5 % | −133 % | −105 % | 4 (0.7 / yr) | 3 (0.5 / yr) | 2 (0.3 / yr) |
  | 2 % | −53 % | −42 % | 3 | 2 | 1 |
  | 1 % | −27 % | −21 % | 2 | 1 | 0 |

  ⇒ If the broker marks the short at the last print and liquidates in the premarket (the open IBKR question, ticket sent 12-26), a 5 % position meets an
  account-ending mark about once in six years (PLYX alone); at 2 % the worst real event is −42 % on paper, at 1 % −21 %. Not a realized loss — the cover cap
  keeps those at −33 % of the POSITION — but the broker's liquidation would override the cap.
