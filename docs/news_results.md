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
```
