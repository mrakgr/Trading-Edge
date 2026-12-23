# GapFader — fading open gaps (mean reversion)

**Started 2026-10-12** (user: "do large gaps on weak volume revert to the mean during the day, and how often?").
Mean reversion only — breakouts (ORB, overnight-range breaks) are out of scope by the user's ruling: "we always have
a lot of success researching mean reversion systems, so we should stick to what we're good at." Branch `gapfader`
of the research repo. Name provisional (the Fader family).

## Definitions (all knowable at the entry time; docs/lookahead_protocol.md)

| | definition | knowable |
|---|---|---|
| gap | open(D) / pc_total − 1; open = the official opening print; pc_total = close(D−1) × n(D−1)/n(D) − (cum_div(D) − cum_div(D−1)) / n(D) — the previous close in D's raw share terms (`daily_adjusted`, the causal scheme; the Oms LowFader's prevCloseTotal) | 09:30 |
| rvol_pm | premarket volume 04:00–09:29:59 (1s bars) / avgvol20_prior (the 20 PRIOR sessions, in D's share units) | 09:30 |
| rvol_5m / 15m / 30m | the first 5 / 15 / 30 RTH minutes' volume / avgvol20_prior (the 09:30:00 bar holds the open cross) | 09:35 / 09:45 / 10:00 |
| dv20_prior | the 20 PRIOR sessions' mean close × volume | before the open |
| outcomes | `filled` (an RTH 1s vwap reaches pc_total), `fill_sec`, `fade_oc` (open → official close, signed for the fade), `fade_on` (open → next open), `retraced` (share of the gap closed by the close), `adverse` (the worst excursion against the fade before the fill / close) | after the fact — never filters |

Universe: `ticker_reference` CS / ADRC (delisted names included) minus the Oms's mislabel exclusions (Universe.fs
mirrored: warrants, rights, SPAC units, preferred issues, the CEF list); the previous session ≤ 4 calendar days back;
20 prior sessions present.

## GF-1 — the gap census, open → close (2026-10-12)

`scripts/equity/gapfader_census.py` → `data/equity/gapfader/census.parquet` (1,277,988 gaps |gap| ≥ 2 %, raw open ≥ \$0.50,
dv20_prior ≥ \$250k, 2016-08-08 .. 2026-09-04; the official open and the 1s bars' first RTH vwap agree, median Δ 0).
Report `scripts/equity/gapfader_tables.py` → `data/equity/gapfader/tables.md`. Below: raw open ≥ \$1, dv20_prior ≥
\$1M, no early closes — **946,324 gaps; the FADE at the open to the official close, equal weight, NO costs.**

**Gap DOWN (fade = buy the open):**

| gap | n | filled by close | median fill (min) | fade mean % | fade median % | win % | PF | adverse p90 % |
|---|---|---|---|---|---|---|---|---|
| 2–4 % | 316,222 | 47 % | 22 | +0.19 | +0.14 | 51 | 1.13 | 6.5 |
| 4–6 % | 70,099 | 36 % | 36 | +0.25 | +0.22 | 51 | 1.11 | 9.4 |
| 6–10 % | 39,138 | 27 % | 44 | −0.10 | −0.07 | 49 | 0.97 | 13.2 |
| 10–15 % | 12,531 | 16 % | 62 | −0.32 | −0.47 | 47 | 0.92 | 16.4 |
| 15–20 % | 4,583 | 10 % | 92 | +0.10 | +0.00 | 49 | 1.02 | 18.6 |
| 20–30 % | 3,212 | 5 % | 116 | −0.97 | −0.49 | 48 | 0.83 | 23.1 |
| 30–50 % | 1,377 | 2 % | 121 | −1.25 | −1.39 | 45 | 0.83 | 29.3 |
| ≥ 50 % | 430 | 0 % | — | −0.98 | −3.51 | 40 | 0.90 | 35.1 |

**Gap UP (fade = short the open):**

| gap | n | filled by close | median fill (min) | fade mean % | fade median % | win % | PF | adverse p90 % |
|---|---|---|---|---|---|---|---|---|
| 2–4 % | 345,249 | 48 % | 22 | +0.19 | +0.32 | 54 | 1.13 | 6.4 |
| 4–6 % | 82,351 | 38 % | 33 | +0.23 | +0.53 | 54 | 1.11 | 9.4 |
| 6–10 % | 45,242 | 31 % | 44 | +0.29 | +0.79 | 55 | 1.11 | 12.5 |
| 10–15 % | 13,318 | 24 % | 58 | +0.62 | +1.53 | 58 | 1.18 | 18.1 |
| 15–20 % | 4,993 | 18 % | 79 | +1.24 | +1.90 | 59 | 1.31 | 22.8 |
| 20–30 % | 3,760 | 14 % | 97 | +1.16 | +2.67 | 60 | 1.22 | 29.9 |
| 30–50 % | 2,138 | 11 % | 152 | +2.00 | +4.71 | 64 | 1.30 | 42.2 |
| ≥ 50 % | 1,681 | 5 % | 181 | +4.89 | +10.34 | 68 | 1.55 | 58.1 |

Gap × rvol_pm fade PF (fill rate, n) and the year tables: `data/equity/gapfader/tables.md`. Highlights:
- **Weak premarket volume, large gaps** — rvol_pm < 0.02: gap-down 15–20 % 1.54 (1,138), 20–30 % 1.50 (441), 30–50 %
  2.60 (125); gap-up 15–20 % 1.87 (703), 20–30 % 2.19 (268), 30–50 % 5.24 (44). Thin cells, not yet year-checked.
- **Gap-ups fade with strong premarket volume too** (rvol_pm ≥ 1: 1.29–2.02 at gaps ≥ 6 %); gap-DOWN fades with
  strong premarket volume lose everywhere (0.55–0.89).
- Year table, gaps ≥ 6 %, weak (rvol_pm < 0.10): gap-down 1.54 / 1.04 / 1.07 / 0.97 / **0.60 (2020, n 14,739)** / 1.58 /
  1.47 / 1.04 / 1.54 / 1.04 / 1.24; gap-up 1.21 / 1.35 / 1.45 / 1.07 / 0.90 / 1.25 / 1.10 / 1.26 / 1.15 / 1.50 / 1.15.

Reading:
- **"How often do they revert?"** A full FILL (back to the previous close the same day) gets rarer with size: ~47 %
  at 2–4 %, a quarter at 10–15 %, 5 % at ≥ 50 % (gap-ups) and ~0 % (gap-downs). The median gap retraces only 4–22 %
  by the close. But big gap-UPS close BELOW their open most of the time: 58–68 % at gaps ≥ 10 % — the "gappers
  close down ~70 %" claim, measured: 68 % for gap-ups ≥ 50 %.
- **The two sides are not mirror images** (again): fading gap-ups works and strengthens with the gap size (PF 1.11
  → 1.55); fading gap-downs dies past 6 % (0.83–0.97) except, perhaps, on weak premarket volume.
- **"Weak volume" helps where the user expected**, for the largest gaps on both sides — on thin cells so far.
- ⚠ **The market confound:** 2020's 14,739 weak-volume gap-downs ≥ 6 % (3× any other year) are market-wide gap days,
  not idiosyncratic gaps — the next step has to separate the stock's own gap from the market's.
- ⚠ Entry AT the official open print, no costs, no borrow: the fade-short side needs locates on exactly the names
  that gap most, and the adverse excursion before the fill is large (p90 30–58 % at gaps ≥ 20 %).

## GF-2 — the market adjustment (2026-10-12)

`scripts/equity/gapfader_market.py` → `data/equity/gapfader/market.md`. User: "do we simply ignore weak fades on large
gaps down in the SPY?" Two views, side by side: the IDIOSYNCRATIC gap ((1 + gap) / (1 + SPY gap) − 1) with a
market-adjusted fade (the fade minus SPY's open → close in the same direction), and the CONTROL — QUIET days only
(|SPY gap| < 0.5 %, SPY's gap on the same causal prev-close).

**The market IS the census on big days:**

| SPY gap | days | gaps | gaps per day | same direction as SPY |
|---|---|---|---|---|
| < 0.5 % | 1,797 | 415,270 | 231 | 63 % |
| 0.5–1 % | 484 | 209,395 | 433 | 83 % |
| 1–2 % | 185 | 201,139 | 1,087 | 94 % |
| ≥ 2 % | 47 | 120,520 | 2,564 | 98 % |

56 % of all gaps fall on the 716 days SPY itself gaps ≥ 0.5 %. The idiosyncratic re-bucketing barely moves the
gap-up PFs (1.10–1.53 vs 1.11–1.55) and helps the gap-down side at 4–10 % (1.16–1.21 vs 0.97–1.11); the QUIET-day
control is the sharper tool: it removes the market days outright and leaves the stock's own gap.

**Quiet days ∧ weak premarket volume (rvol_pm < 0.02) — the user's setup — open → close, no costs:**

| side | gap | n | per year | mean % | median % | win % | PF |
|---|---|---|---|---|---|---|---|
| up (short) | 4–6 % | 22,546 | 2,239 | +0.78 | +1.12 | 59 | 1.43 |
| up (short) | 6–10 % | 9,744 | 968 | +1.10 | +1.63 | 61 | 1.49 |
| up (short) | 10–15 % | 1,900 | 189 | +1.03 | +1.88 | 60 | 1.34 |
| up (short) | ≥ 15 % | 493 | 49 | +3.93 | +3.90 | 66 | 2.40 |
| down (long) | 4–6 % | 17,731 | 1,761 | +0.59 | +0.61 | 54 | 1.28 |
| down (long) | 6–10 % | 7,990 | 793 | +0.78 | +0.87 | 55 | 1.28 |
| down (long) | 10–15 % | 1,698 | 169 | +1.33 | +1.10 | 55 | 1.38 |
| down (long) | ≥ 15 % | 597 | 59 | +1.69 | +1.48 | 56 | 1.37 |

The same gaps WITH premarket volume (rvol_pm ≥ 0.02) on quiet days: gap-up 6–15 % PF 1.18 / 1.10 (2016–20 / 2021–26),
gap-down 6–15 % 0.79 / 0.91. **Premarket volume is the axis that decides it**, on both sides.

**Year tables (fade PF raw, n):**

| cell | days | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| UP 6–15 %, weak pm | quiet | 1.33 | 1.34 | 1.79 | 1.03 | 1.25 | 2.09 | 1.62 | 1.56 | 1.43 | 1.51 | 1.24 |
| UP 6–15 %, weak pm | all | 1.22 | 1.33 | 1.67 | 1.03 | **0.84 (10,540)** | 1.60 | 1.16 | 1.44 | 1.24 | 1.83 | 1.21 |
| UP ≥ 15 %, weak pm | quiet | 3.18 (31) | 1.25 (50) | 2.84 (55) | 2.13 (42) | 1.27 (67) | 4.24 (31) | 6.25 (28) | 5.65 (47) | 2.11 (45) | 3.51 (62) | 1.92 (45) |
| DOWN 6–15 %, weak pm | quiet | 1.65 | 1.33 | 1.06 | 1.08 | 1.37 | 1.98 | 1.11 | 1.04 | 1.40 | 1.10 | 1.57 |
| DOWN 6–15 %, weak pm | all | 2.03 | 1.38 | 1.28 | 1.10 | **0.44 (11,357)** | 1.96 | 1.54 | 1.22 | 1.86 | 1.11 | 1.56 |
| DOWN ≥ 15 %, weak pm | quiet | 1.26 (32) | 0.90 (75) | 1.47 (67) | 1.17 (60) | 2.09 (34) | 2.93 (28) | 1.22 (42) | 1.08 (56) | 0.95 (70) | 1.97 (60) | 1.97 (73) |

Reading:
- **The user's hypothesis holds: gaps on weak premarket volume revert; gaps with premarket volume do not** (or far
  less: gap-up ≈ 1.1, gap-down < 1). Mechanism (reading): a gap nobody traded before the open is a gap without a
  catalyst — sentiment, not news — which is exactly the MR edge we look for; premarket volume is the news.
- **On quiet days the weak-volume cells are positive in EVERY year on both sides** (gap 6–15 %: up 1.03–2.09, down
  1.04–1.98). On ALL days 2020 breaks both (0.84 / 0.44, ~11k trades each — the COVID gap days): the market
  confound was real, and the quiet-day filter removes it.
- **Not just "ignore SPY gap-downs":** the 2020 damage is on BOTH sides and on market gap-UP days too (same-direction
  share 83–98 % on SPY gaps ≥ 0.5 %). Proposal: the quiet-day rule (|SPY gap| < 0.5 %) as the frame — 1,797 of
  2,513 days (72 %) — and a measured threshold later (0.3 / 0.5 / 0.75 / 1 %).
- Mean per trade +0.6 % … +3.9 %, enough to carry costs; ~5,000 weak-pm quiet-day trades a year at gaps ≥ 4 % (the
  4–10 % cells are most of them) — capacity is not the issue, buying power against the intraday systems is.
- Still open: the entry is the official OPEN PRINT (a MOO; for the short side a locate before 09:28); the exit the
  official CLOSE; no costs; the adverse excursion; the premarket-volume threshold itself (0.02 is GF-1's lowest band).

## GF-3 — the stock gaps AGAINST the market (user 2026-10-12: "SPY gaps up big, the stock gaps down on low volume?")

`scripts/equity/gapfader_opposite.py` → `data/equity/gapfader/opposite.md`. Weak-premarket gaps (rvol_pm < 0.02) by
SPY's gap measured in the stock's direction (against / quiet / with). Open → close fade, no costs.

| SPY's gap vs the stock | stock UP 4–15 %: n / days / mean % / PF (2016–20, 2021–26) | stock DOWN 4–15 %: n / days / mean % / PF (halves) |
|---|---|---|
| **against ≥ 1 %** | 1,230 / 118 / **+1.97 / 2.12** (2.32, 2.01) | 1,652 / 113 / **+1.19 / 1.53** (2.11, 1.26) |
| against 0.5–1 % | 2,744 / 197 / +1.21 / 1.59 (1.07, 2.01) | 3,749 / 286 / +0.66 / 1.25 (1.41, 1.20) |
| quiet < 0.5 % | 34,190 / 1,796 / +0.89 / 1.44 (1.37, 1.48) | 27,419 / 1,791 / +0.69 / 1.29 (1.29, 1.28) |
| with 0.5–1 % | 12,434 / 286 / +0.39 / 1.20 (1.10, 1.24) | 8,188 / 197 / +0.71 / 1.36 (1.66, 1.26) |
| **with ≥ 1 %** | 38,279 / 113 / **−0.28 / 0.87** (0.70, 1.26) | 39,561 / 119 / **−0.49 / 0.81** (0.47, 1.74) |

Gaps ≥ 15 % (thin): against ≥ 1 % 3.51 (29) / 1.10 (55); quiet 2.40 (493) / 1.37 (597); with ≥ 1 % 1.97 (315) /
2.11 (870) — a gap far larger than the market's is the stock's own even on a market day.

Reading:
- **A stock gapping AGAINST the market on weak volume is the BEST fade** — PF 2.12 short / 1.53 long, both halves
  > 1. SPY's own open → close is ~flat for these trades (−0.09 / +0.18 % in the fade's favour), so it is not the
  market reverting: it is the stock's own gap, and against the tide it is the most obviously unsupported.
- **The losses are the gaps that ARE the market's**: SPY with ≥ 1 % and a moderate gap (4–15 %) — 0.87 / 0.81, the
  2020 damage (0.70 / 0.47 in 2016–20). These stocks just moved with the index.
- ⇒ **Refines GF-2's proposal: do not drop market days — drop WITH-market moderate gaps.** The frame becomes: fade a
  weak-premarket gap unless SPY gapped ≥ ~1 % in the SAME direction and the stock's gap is < 15 %. Quiet and
  against-market days are kept (the against-market ones are the best). Threshold to measure (0.5 / 0.75 / 1 %).
- ⚠ Day clustering: the against-market cells come from 113–118 days; trades on one day are not independent.

## GF-4 — gaps on LARGE premarket volume: momentum? (user 2026-10-12)

`scripts/equity/gapfader_momentum.py` → `data/equity/gapfader/momentum.md`. The FOLLOW trade from the official open
(buy a gap-up / short a gap-down), to the close and to the next open; equal weight, no costs. User: "we've never
tested buying the gap directly and never considered the overall market action."

**Follow PF open→close / open→next open, by premarket relative volume (selected rows; full grid in the md):**

| rvol_pm | gap UP 6–15 % (buy) | gap UP 15–30 % | gap UP ≥ 30 % | gap DOWN 6–15 % (short) | gap DOWN 15–30 % | gap DOWN ≥ 30 % |
|---|---|---|---|---|---|---|
| < 0.02 | 0.87 / 0.90 | 0.51 / 0.57 | 0.33 / 0.37 | 1.09 / 0.86 | 0.66 / 0.52 | 0.32 / 0.22 |
| 0.1–0.25 | 0.95 / 1.12 | 0.91 / 0.91 | 0.59 / 0.61 | **1.31 / 1.32** | **1.33 / 1.11** | 1.20 / 1.08 |
| 0.25–0.5 | 0.82 / 0.91 | 0.87 / 0.92 | 1.21 / 0.80 | **1.44 / 1.40** | **1.32 / 1.30** | **1.70 / 1.33** |
| 0.5–1 | 0.75 / 0.83 | 0.78 / 0.78 | 0.69 / 0.72 | **1.42 / 1.45** | **1.43 / 1.33** | **1.75 / 1.83** |
| 1–2 | 0.63 / 0.49 | 0.86 / 0.79 | 0.70 / 0.63 | 1.15 / 1.02 | **1.44 / 1.67** | **1.80 / 1.92** |
| ≥ 2 | 0.49 / 0.44 | 0.70 / 0.52 | 0.67 / 0.57 | 0.93 / 0.97 | 1.28 / 1.14 | 0.91 / 0.99 |

**rvol_pm ≥ 0.5, by SPY's gap relative to the stock (follow open → close):**

| SPY vs the stock | gap UP 2–15 % / ≥ 15 % (buy): PF (n) | gap DOWN 2–15 % / ≥ 15 % (short): PF (n), halves 2016–20 / 2021–26 |
|---|---|---|
| against ≥ 0.5 % | 0.64 (344) / 0.76 (712) | 1.34 (231) / 1.44 (285) — 1.19 / 1.39 and 2.11 / 1.24 |
| quiet | 0.77 (2,386) / 0.72 (3,973) | 1.26 (1,313) / **1.57 (1,375)** — 1.11 / 1.32 and 1.74 / 1.52 |
| with ≥ 0.5 % | 0.89 (529) / 0.64 (1,011) | 1.37 (217) / **0.70 (211)** — 1.29 / 1.40 and 1.24 / 0.59 |

Reading:
- **Gap-UPS on heavy premarket volume have NO momentum** — buying them loses in every cell (0.49–0.95), worst on the
  largest gaps and the heaviest volume, whatever the market does. They FADE (GF-1: the fade PF 1.3–2.0 at rvol_pm ≥ 1).
  "Gap and go" on the long side is a loser here.
- **Gap-DOWNS on heavy premarket volume DO continue** — shorting the open: PF 1.15–1.80 for rvol_pm 0.1–2, both
  halves, every gap size; holding to the next open often adds (1.33–1.92). Bad news with volume keeps going.
- ⇒ With volume, the SHORT side wins both ways: fade the gap-up, follow the gap-down. Without volume, both gaps fade
  (GF-2). The long-side follow trade has nothing.
- **The market:** for the gap-down continuation it barely matters at 2–15 % (1.26–1.37 against / quiet / with); at
  ≥ 15 % it flips on with-market days (0.70; 2021–26 0.59): a stock that crashed WITH a crashing market bounces — the
  same with-market exception as GF-3's fades, mirrored.
- ⚠ Shorting a gap-down at the open: the SSR (Reg SHO 201: a stock −10 % from its prior close is short-restricted —
  shorts only above the national best bid, which a maker offer is) and locates on exactly these names. Not costed.

> **2026-10-12 evening — the universe refined** (mirrors the Oms's Universe.fs 8a77754: abbreviated partnership / trust /
> LLC common units are equity, not SPAC units; 134 excluded instead of 178). Census re-run: 1,278,260 gaps (+272), the
> headline universe 946,573 (+249). Every GF-1 … GF-4 table regenerated; the numbers quoted above are unchanged at their
> printed precision.

## GF-5 — the LONG fade by price × SPY's gap (2026-10-16; user: the focus moves to long systems)

`scripts/equity/gapfader_buckets.py` → `data/equity/gapfader/buckets.md` (also price × gap size). Weak-premarket
(rvol_pm < 0.02) gap-DOWNs ≥ 4 %, bought at the open, out at the official close; headline universe; no costs.
82,318 trades in 10.1 years. SPY's gap as GF-3 ("against" = SPY gapped UP while the stock gapped down).

Trades:

| | SPY up ≥ 1 % (against) | SPY up 0.5–1 % | quiet < 0.5 % | SPY down 0.5–1 % | SPY down ≥ 1 % (with) | all |
|---|---|---|---|---|---|---|
| \$1–2 | 201 | 509 | 3,613 | 932 | 1,989 | 7,244 |
| \$2–3 | 148 | 343 | 2,412 | 675 | 1,933 | 5,511 |
| \$3–5 | 187 | 435 | 3,140 | 926 | 3,235 | 7,923 |
| \$5–10 | 288 | 639 | 4,540 | 1,407 | 6,688 | 13,562 |
| \$10–20 | 308 | 629 | 4,766 | 1,481 | 8,303 | 15,487 |
| \$20–50 | 312 | 712 | 5,482 | 1,691 | 10,395 | 18,592 |
| ≥ \$50 | 263 | 567 | 4,071 | 1,198 | 7,900 | 13,999 |
| all | 1,707 | 3,834 | 28,024 | 8,310 | 40,443 | 82,318 |

PF (open → close):

| | SPY up ≥ 1 % (against) | SPY up 0.5–1 % | quiet < 0.5 % | SPY down 0.5–1 % | SPY down ≥ 1 % (with) | all |
|---|---|---|---|---|---|---|
| \$1–2 | 2.24 | 1.48 | 1.57 | 1.74 | 1.29 | 1.52 |
| \$2–3 | 1.45 | 1.38 | 1.52 | 1.49 | 1.09 | 1.34 |
| \$3–5 | 1.44 | 1.15 | 1.23 | 1.51 | 1.03 | 1.18 |
| \$5–10 | 1.45 | 1.28 | 1.32 | 1.29 | 0.82 | 1.06 |
| \$10–20 | 1.27 | 1.44 | 1.16 | 1.31 | 0.71 | 0.92 |
| \$20–50 | 1.24 | 1.00 | 1.24 | 1.20 | 0.76 | 0.94 |
| ≥ \$50 | 1.70 | 1.28 | 1.08 | 1.22 | 0.89 | 1.00 |
| all | 1.49 | 1.27 | 1.29 | 1.36 | 0.85 | 1.07 |

- **Price is the second axis: cheaper fades better.** \$1–2 PF 1.52 overall (1.57 on quiet days), \$2–3 1.34; from \$5 up
  the quiet-day PF is 1.08–1.32 and every ≥ \$5 row loses on with-market days.
- **The with-market column (SPY down ≥ 1 %) is half the trades (40,443) and loses from \$5 up (0.71–0.89)** — GF-3's
  "drop with-market moderate gaps", by price. Without it: 41,875 trades (~4,150 / yr).
- Against-market days are the best cells (1.24–2.24) but thin: 1,707 trades (~170 / yr) from ~110 days (clustered).
- ⚠ No costs: at \$1–2 the 0.2c/share commission alone is ~0.13 % a side, and the spread more; the cheap rows' edge must be
  re-measured with costs before it is trusted. The entry is the OPEN — a MOO, the order verified on live 10-15/16
  (NSDQ; NYSE / NYSE American via SMART).

**GF-5 costed (user: "how the gains relate to fees"):** mean % per trade, gross → NET of 0.7c/share round trip (0.2c
commission a side + ~0.15c each auction: the MOO entry and the official-close exit are auction prints, so no spread).
Cost = 0.50 % of the trade at \$1–2, 0.29 % at \$2–3, 0.18 % at \$3–5, 0.10 % at \$5–10, ≤ 0.05 % above.

| price | against ≥ 1 % | SPY up 0.5–1 % | quiet | SPY down 0.5–1 % | with ≥ 1 % |
|---|---|---|---|---|---|
| \$1–2 | +2.74 → +2.25 | +1.28 → +0.78 | +1.36 → +0.85 | +1.50 → +1.00 | +0.76 → +0.27 |
| \$2–3 | +1.19 → +0.90 | +1.06 → +0.76 | +1.35 → +1.06 | +1.09 → +0.80 | +0.25 → −0.04 |
| \$3–5 | +1.26 → +1.08 | +0.52 → +0.34 | +0.71 → +0.53 | +1.14 → +0.96 | +0.10 → −0.08 |
| \$5–10 | +1.30 → +1.20 | +0.80 → +0.70 | +0.88 → +0.78 | +0.68 → +0.58 | −0.53 → −0.63 |
| \$10–20 | +0.69 → +0.64 | +1.07 → +1.02 | +0.43 → +0.38 | +0.63 → +0.58 | −0.86 → −0.91 |
| \$20–50 | +0.55 → +0.53 | −0.00 → −0.03 | +0.53 → +0.50 | +0.39 → +0.37 | −0.60 → −0.62 |
| ≥ \$50 | +1.05 → +1.05 | +0.52 → +0.52 | +0.16 → +0.15 | +0.37 → +0.36 | −0.22 → −0.23 |

Net PF, quiet days: \$1–2 1.33, \$2–3 1.39, \$3–5 1.17, \$5–10 1.27, \$10–20 1.14, \$20–50 1.23, ≥ \$50 1.08. The fees take
~⅓ of the \$1–2 edge and ~¼ of the \$2–3 edge but leave every non-with-market cell positive; the with-market column is
≈ 0 or negative everywhere from \$2 up. (The auction fees are an assumption — Rob has not answered; the statement's fee
lines will settle it.)

## GF-6 — buy the DIP of a heavy-premarket gap-UP? (2026-10-16; user: GF-4's open → close long loses — can a limit below the open fix it?)

`scripts/equity/gapfader_dip_buy.py` → `data/equity/gapfader/dip_buy.md`. Gap-ups ≥ 4 % with rvol_pm > 1 (5,581, headline
universe); a buy limit working all day, filled only if an RTH 1s vwap trades BELOW it (not a touch); out at the official
close (and the next open). No costs.

**A limit k % below the open — all gaps ≥ 4 %:**

| k | fill % | mean % → close | median % | PF → close | PF 2016–20 / 2021–26 | PF → next open |
|---|---|---|---|---|---|---|
| 0 (the open) | 100 | −2.62 | −4.19 | 0.70 | 0.52 / 0.74 | 0.58 |
| 2 % | 85 | −2.81 | −5.34 | 0.69 | 0.51 / 0.73 | 0.56 |
| 6 % | 71 | −2.66 | −4.11 | 0.68 | 0.53 / 0.71 | 0.53 |
| 10 % | 57 | −3.00 | −2.74 | 0.62 | 0.54 / 0.63 | 0.46 |
| 15 % | 40 | −2.54 | −2.04 | 0.67 | 0.65 / 0.67 | 0.47 |
| 20 % | 26 | −2.94 | −2.15 | 0.62 | 0.63 / 0.62 | 0.42 |
| 30 % | 10 | −4.00 | −1.80 | 0.55 | 0.30 / 0.59 | 0.30 |

By gap size (4–10 / 10–20 / 20–40 / ≥ 40 %) and by the GAP retraced (a limit at 25 / 50 / 75 / 100 / 125 % of the gap
— 100 % = the previous close): the same, PF 0.37–0.81, except gap 4–10 % with a limit 25–75 % into the gap (PF 1.14–1.25,
~45 trades / yr) — and that cell fails 2016–20 (0.64–0.80), its median is negative (−1.3 … −2.0 %) and to the next open
it loses (0.79–0.82): a few big winners, not an edge.

**Reading: no.** A dip limit does not rescue the heavy-premarket gap-up long — it is ADVERSE SELECTION: the limit fills
on exactly the days the gap is failing, and the fade keeps going to the close (and overnight: the next-open PF is lower
at every k). The median improves as k grows (−4.2 → −1.8 %) but the losers grow with it. These gaps are distribution,
not demand: their edge is the FADE (GF-1: PF 1.3–2.0), a short. On the long side the opening-gap edge is the
weak-premarket gap-DOWN fade (GF-2 / GF-3 / GF-5).

## GF-7 — heavy-premarket gap-UPs: who fades in the first hour, and buying the ones that hold (2026-10-16)

`scripts/equity/gapfader_hold_after_open.py` → `data/equity/gapfader/hold_after_open.{md,parquet}`. The 5,581 gap-ups of
GF-6; at 09:30 + 15 / 30 / 45 / 60 min from the 1s vwaps: the price, the low and high since the open; bought at the FIRST
1s vwap after the checkpoint (nothing after it decides), out at the official close. No costs.

**The fade: 62–65 % are below their open at every checkpoint** (15 min 62 %, 30–60 min 65 %); only 2–3 % never trade
below it. Buying the faded ones loses (PF 0.73–0.76); buying the ones that HELD (price ≥ the open) is about break-even
overall (0.77 / 0.94 / 0.92 / 0.97).

The promising-looking cells (all gaps ≥ 4 %; "at the high" = price ≥ 99 % of the high since the open, and ≥ the open):

| rule | T | n | mean % | median % | PF raw | PF clip +50 % | PF top 5 % trimmed | top 5 % of trades = gains |
|---|---|---|---|---|---|---|---|---|
| gap 4–20 %, HELD | 30 | 667 | +1.77 | −0.01 | 1.47 | 1.12 | **0.60** | 58 % |
| gap 4–20 %, HELD | 60 | 673 | +0.94 | −0.08 | 1.25 | 1.01 | **0.56** | 55 % |
| AT THE HIGH | 30 | 485 | +1.01 | +0.04 | 1.26 | 0.87 | **0.30** | 75 % |
| AT THE HIGH | 60 | 401 | +1.62 | +0.11 | 1.76 | 1.10 | **0.33** | 80 % |

Year tables jump from 0.4 to 17.6 on 9–126 trades a year (in the md and the check below the table).

**Reading: no long edge — a LOTTERY.** The medians are ~0; the top 5 % of trades make 55–80 % of all the gains; without
them every rule loses (PF 0.30–0.60), and clipped at +50 % it is break-even. The raw PFs (1.25–1.76) are a handful of
runners per year — the same profile that closed the momentum program (2026-07-27: "all magnitude, the median loses").
A heavy-premarket gap-up that holds its open is a coin flip with a fat right tail, not a long system; the edge in these
names stays the FADE (short).

## GF-8 — a BUY STOP above the open on heavy-premarket gap-UPs (2026-10-16)

`scripts/equity/gapfader_stop_entry.py` → `data/equity/gapfader/stop_entry.{md,parquet}`. The GF-6 gaps; a buy stop k %
above the official open, working all day; filled at the FIRST 1s vwap ≥ the stop (the overshoot included); out at the
official close. No costs. All gaps ≥ 4 %:

| stop | triggered | n | mean % | median % | PF raw | PF clip +50 % | PF top 5 % trimmed | top 5 % = gains |
|---|---|---|---|---|---|---|---|---|
| +2 % | 74 % | 4,114 | −2.54 | −5.82 | 0.74 | 0.52 | 0.29 | 61 % |
| +6 % | 55 % | 3,055 | −2.61 | −6.41 | 0.76 | 0.51 | 0.29 | 62 % |
| +10 % | 42 % | 2,340 | −2.43 | −7.10 | 0.78 | 0.52 | 0.30 | 62 % |
| +20 % | 24 % | 1,322 | −2.01 | −8.07 | 0.84 | 0.53 | 0.32 | 61 % |
| +30 % | 15 % | 839 | −1.77 | −9.55 | 0.87 | 0.53 | 0.35 | 59 % |

Gap 4–20 % with a high stop (+10 … +30 %) reaches PF 1.11–1.29 raw — trimmed 0.41–0.42, clipped 0.59–0.75, 2016–20 below
1: the same lottery as GF-7. By the trigger time (stop +4 %, all gaps): before 10:00 mean −2.95 %, 10:00–11:00 −1.39 %,
after 11:00 −0.24 %.

**Reading — why the limit (GF-6) and the stop (GF-8) give the SAME ≈ −2.5 % from any entry level:** these stocks move from
the open like a random walk with a NEGATIVE DRIFT. The level at which you enter carries no information — no reversion
after a dip (limits), no continuation after a rise (stops) — so the expected return from any entry is about the drift ×
the time left to the close: the trigger-time split shows it (−2.95 → −1.39 → −0.24 % as the entry moves later). The
median gets WORSE with a higher stop (−5.8 → −9.6 %): the stop buys exactly the spikes the fade then takes back. The
heavy-premarket gap-up is a short (the drift); there is no long entry in it.

## GF-9 — a buy LIMIT below the open on heavy-premarket gap-DOWNs (2026-10-16; user: "the same results as for the longs?")

`scripts/equity/gapfader_gapdown_dip.py` → `data/equity/gapfader/gapdown_dip.{md,parquet}`. Gap-downs ≤ −4 % with
rvol_pm > 1 (1,488 — a quarter of the gap-ups); a buy limit k % below the open, all day, filled AT the limit on the first
1s vwap below it; out at the official close. No costs.

| gap | buy the open: mean % / PF | limits 2–10 %: PF | limits 15–30 %: PF raw → top 5 % trimmed |
|---|---|---|---|
| all ≤ −4 % | −0.99 / 0.82 | 0.70–0.87 | 1.12–1.39 → 0.38–0.56 |
| −4 … −10 % (404) | +0.05 / 1.02 | 0.79–1.05 (trimmed 0.44–0.68) | thin (8–40 fills) |
| −10 … −20 % (292) | −0.95 / 0.75 | 0.70–0.87 | thin (12–37 fills) |
| ≤ −20 % (792) | −1.54 / 0.79 | 0.68–0.88 | 1.18–1.51 → 0.34–0.48 |

**Reading: yes, the same.** The limit entry is no better than the open; the deep limits' raw PF > 1 is a few rebounds (the
top 5 % = 49–72 % of the gains; trimmed 0.34–0.56). The drift sets the result: none for −4 … −10 % gaps (break-even at
every k), down for the larger ones (−1.0 / −1.5 % open → close) — GF-4's continuation, seen from the long side. Heavy
premarket volume on EITHER side of a gap is a short or nothing; the long gap edge is the WEAK-premarket gap-down (GF-2,
GF-3, GF-5).

## GF-10 — gap-UP CONTINUATION by the 1s TAPE: activity and its persistence (2026-10-16)

`scripts/equity/gapfader_tape_persistence.py` → `data/equity/gapfader/tape_persistence.{md,parquet}`. Gap-ups ≥ 4 % on
moderate+ premarket volume (rvol_pm ≥ 0.2; 15,308, headline universe) that HELD THE OPEN at T (price ≥ the open), bought
at the first 1s vwap after T, out at the official close. Tape features from the raw 1s bars (a row = a second with a
trade), knowable at T: active seconds and trades in the window, and their PERSISTENCE (the later window ÷ the earlier).

- **38–39 % hold the open** at 30 / 60 min. Held: PF 0.97 / 1.00 (median −0.87 / −0.45 %); not held 0.82 / 0.91.
- **The tape matters — the WRONG way for momentum.** The busiest tape is the worst: held at T = 30, trades Q5 (≥ 51.7k in
  30 min) PF 0.75, median −4.19 %; active seconds Q5 (≥ 1,760 of 1,800) 0.76; rising persistence (Q5) 0.84 at T = 60.
  The QUIET tape is the best: trades Q1–Q2 (< 10.1k) PF 1.23 / 1.46; active seconds Q1–Q2 1.25 / 1.27.
- **…but the quiet cells are tail-driven, not an edge.** Held at T = 30, trades < 10.1k: n 2,359, mean +1.11 %, MEDIAN
  −0.14 %, win 48 %; PF raw 1.37 → clip +50 % 1.10 → clip +20 % 0.94; years 0.67–2.45 with 4 of 11 below 1.0. Active
  seconds < 1,200: raw 1.26 → clip +50 % 0.96.

**Reading:** a gap-up that holds its open is break-even to the close; a busy, persistent tape marks DISTRIBUTION (the
heavier it trades, the more it falls — the GF-4 / GF-8 drift), and a quiet tape only removes those losers, leaving a
coin flip with a fat right tail. Holding to the close, there is no gap-up continuation long. (Not tested: an exit that
keeps the right tail — a trailing stop or a time stop — which is where any value in the quiet cells would have to be.)

### GF-10b — by premarket volume (user: "would a higher premarket volume threshold improve performance?")

Held the open at 10:00, PF to the close (clip +50 %), median; and the QUIET-tape half (trades 09:30–10:00 < 10.1k):

| rvol_pm | gaps | held | PF (clip +50 %) | median % | quiet tape: n / median % / PF / clip +50 % |
|---|---|---|---|---|---|
| 0.2–0.5 | 6,914 | 41 % | 1.06 (0.92) | −0.52 | 1,428 / −0.41 / 1.25 / 0.95 |
| 0.5–1 | 2,812 | 39 % | 0.89 (0.76) | −1.20 | 436 / −0.32 / 1.32 / 1.17 |
| 1–2 | 1,948 | 37 % | 1.11 (0.75) | −0.86 | 252 / **+0.27** / 1.57 / **1.56** |
| 2–5 | 1,724 | 34 % | 1.06 (0.82) | −0.89 | 146 / **+0.12** / 2.01 / **1.69** |
| ≥ 5 | 1,908 | 35 % | **0.77 (0.50)** | −3.70 | 97 / +0.00 / 2.05 / 1.07 |

Alone, more premarket volume does NOT help (≥ 5×: the worst). Combined with a quiet tape it gives the first long cell
with a positive median. **rvol_pm 1–5 ∧ held at 10:00 ∧ trades 09:30–10:00 < 10.1k:** n 398 (356 days), mean +1.87 %,
median +0.16 %, win 56 %, PF 1.73, clip +50 % 1.61, clip +20 % 1.36, top 5 % trimmed 0.97, to the next open 1.54; EVERY
year > 1 (1.15–12.3 on 4–73 trades); every gap and price band > 1 (1.11–2.31); dv20_prior ≥ \$10M only 1.03. Control, the
same band with a BUSY tape: n 908, median −2.89 %, PF 1.00, clip 0.67. The TRADE COUNT decides, not the volume: by
rvol_30m (volume 09:30–10:00 / avgvol20_prior) the same band is flat (PF 0.80–1.36, medians negative).

⚠ Candidate, NOT a feature yet: the band (1–5) and the cut (10.1k, a population quintile edge) were read off this table
(selection); ~40 trades a year; few prints = thin names — the entry (a 1s vwap at 10:00) ignores the spread, and at \$1–3
the 0.29–0.50 % fee alone exceeds the +0.16 % median. Next: threshold robustness (rvol 0.8–6, the cut 5k / 15k / 20k, a
cut relative to the stock's own print rate), the spread at 10:00 from the quotes, and costs.

## GF-11 — gap-UP continuation by the FIRST-30-MIN VOLATILITY (2026-10-16; user: the FlushFader / Snoozer measure)

`scripts/equity/gapfader_volat30.py` → `data/equity/gapfader/volat30.{md,parquet}`. The GF-10 trade (gap-up ≥ 4 %,
rvol_pm ≥ 0.2, held the open at 10:00, bought then, out at the official close). Volatility = the locked measure, slot
vwaps → mean |ln r| in bp, over 09:30–10:00: `volat_clk` (30 s clock slots — the Snoozer study's fixed-window analogue)
and `volat_pres` (30 present 1s bars per slot — the engines'); the two correlate 0.96 and give the same picture.

| volat_clk (bp / 30 s) | n | mean % | median % | win % | PF | PF clip +50 % | years < 1 |
|---|---|---|---|---|---|---|---|
| 0–20 | 657 | +0.21 | +0.09 | 55 | 1.42 | 1.42 | 1 / 11 |
| 20–40 | 941 | +0.60 | +0.23 | 52 | 1.38 | 1.38 | 1 / 11 |
| 40–80 | 2,103 | +0.85 | −0.82 | 46 | 1.25 | 1.17 | 2 / 11 |
| 80–150 | 1,554 | −0.83 | −4.64 | 36 | 0.89 | 0.72 | 7 / 11 |
| ≥ 150 | 667 | −3.10 | −11.36 | 29 | 0.80 | 0.43 | 7 / 11 |

- **Monotone: the calmer the first 30 min, the better the continuation** — the INVERSE of FlushFader (a fade, where
  volat ≥ 40 bp is the edge): a gap-up that held its open on a calm tape keeps going; a wild one is distribution.
- **Not tail-driven:** below 40 bp the PF with gains clipped at +50 % EQUALS the raw PF (1.42 / 1.38), the medians are
  positive and 1 year in 11 is below 1 — unlike every GF-6 … GF-10 cell. Small, steady winners.
- **Costed (0.7c / share round trip; entry at the 1s vwap — the spread not modelled):** volat_clk < 40, all rvol_pm ≥ 0.2:
  n 1,598 (~160 / yr), median price \$23.86, net mean +0.37 %, **net PF 1.32 (2016–20 1.61 / 2021–26 1.20)**; net PF by price
  1.16 (\$1–3) / 1.30 / 1.42 / 1.30 (≥ \$30); by gap 1.35 / 1.31 / 1.22.
- With rvol_pm 1–5: n 258, net PF 2.47 (4.75 / 1.72) — the volatility and the GF-10b trade-count cut overlap (rvol 1–5,
  low volat × few trades: PF 1.93, median +0.13 %, n 266).

**Reading:** the first long gap cell with a steady (not lottery) profile. ⚠ Still in-sample: the bands were chosen on
this data; the per-trade edge is small (+0.4 % net) — sizing and the entry's spread decide whether it is worth trading.
Next: the spread at 10:00 from the quotes, the robustness of the 40 bp cut and the held-the-open rule (does a calm
gap-up that is slightly BELOW its open behave the same?), and an exit study.

## GF-12 — the weak-premarket gap-DOWN long: hold to the close or sell at 10:00? (2026-10-16)

`scripts/equity/gapfader_gapdown_30m.py` → `data/equity/gapfader/gapdown_30m.{md,parquet}`. The GF-5 long (rvol_pm < 0.02,
gap ≤ −4 %, bought at the open; 81,981 trades). At 10:00: the first-30-min volatility (30 s slots), trades and the price vs
the open; the value of HOLDING = the 10:00 → close leg (sold at the first 1s vwap after 10:00 otherwise).

**The edge is spent by 10:00.** Open → 10:00 earns +0.61 % (all days) / +0.75 % (ex with-market) of the whole open →
close +0.18 % / +0.74 %; the 10:00 → close leg is −0.42 % (PF 0.81) / −0.00 % (PF 1.00, 7 of 11 years < 1) / −0.86 % (PF
0.65, with-market days). The features barely move the ex-with-market hold leg (PF 0.93–1.08 in every volatility, trade
and price quintile; best cell low volat ∧ few trades 1.16, +0.16 %); on with-market days they separate the damage (high
volat / few trades −1.4 … −2.0 %) — but the answer there is to be out anyway.

**⇒ SELL AT 10:00.** Open → 10:00, NET of 0.7c / share round trip:

| set | n | → 10:00 net PF (2016–20 / 2021–26) | → close net PF | years < 1 (→ 10:00) |
|---|---|---|---|---|
| all days | 82,285 | **1.38** (1.31 / 1.43) | 1.03 | **0 / 11** |
| ex with-market | 41,842 | 1.40 (1.40 / 1.40) | 1.24 | 0 / 11 |
| with-market only | 40,443 | **1.35** (1.23 / 1.52) | 0.82 | 1 / 9 |
| quiet days | 27,992 | 1.45 (1.42 / 1.47) | 1.23 | 0 / 11 |
| against ≥ 1 % | 1,707 | 1.60 (1.97 / 1.41) | 1.42 | 0 / 11 |

By price (all days), → 10:00 / → close net PF: \$1–2 1.59 / 1.29, \$2–3 1.57 / 1.22, \$3–5 1.39 / 1.11, \$5–10 1.29 / 1.02,
\$10–20 1.28 / 0.91, \$20–50 1.34 / 0.93, ≥ \$50 1.46 / 0.99.

- The with-market days — GF-3/GF-5's losing column — are a WINNER with a 10:00 exit: those stocks bounce at the open
  with the rest of the market and then go down with it. No market filter is needed.
- ~8,000 trades a year, every year, every price band.
- ⚠ The exit at 10:00 is not an auction: the 1s vwap ignores the spread, and the fee assumed (0.7c) is the auction
  close's — a taker sale is ~0.85c + half the spread. Next: the exit-time curve (5 … 120 min — is 10:00 the right
  moment?), the spread at the exit from the quotes, and the overlap / capacity (8k a year = ~32 a day).

## GF-13 — the EXIT-TIME CURVE of the weak-premarket gap-DOWN long (2026-10-16)

`scripts/equity/gapfader_exit_curve.py` → `data/equity/gapfader/exit_curve.{md,parquet}`. Bought at the official open,
sold at the first 1s vwap at/after 09:30 + T. Net PF (0.7c / share round trip):

| exit | all days (82,317) | ex with-market (41,874) | with-market (40,443) |
|---|---|---|---|
| 1 min | 1.30 | **1.72** | 0.88 |
| 5 min | 1.28 | 1.49 | 1.01 |
| 15 min | 1.22 | 1.45 | 0.93 |
| 20 min | 1.21 | 1.39 | 0.96 |
| **30 min** | **1.38** | 1.40 | **1.35** |
| **45 min** | **1.38** | 1.37 | **1.40** |
| 60 min | 1.29 | 1.36 | 1.20 |
| 120 min | 1.31 | 1.33 | 1.27 |
| close | 1.02 | 1.24 | 0.82 |

0 losing years (net) from 30 to 120 min on all days. Ex with-market the edge is IMMEDIATE (1 min: +0.59 % gross) and decays;
with-market days lose until ~20 min, then the market's "10 o'clock reversal" (a smooth rise 09:50 → 10:02 — checked
second by second: no step at 10:00:00, not an artifact; ⚠ half the with-market trades are 2020). By price, 30–45 min:
1.27–1.61 in every band (\$1–3 best). Bigger gaps want later exits (15–30 %: 2.16 at 30 min → 2.56 at 60 min).
⚠ The 1-min result is an AUCTION effect (a thin name's opening print is low): real for a MOO fill, but the sale crosses
the spread — unmeasured. **⇒ One exit for every day: 10:00–10:15.** In and out before FlushFader's 09:45+ entries matter.

## GF-14 — TARGETS (2026-10-16; user: "we should also research targets")

`scripts/equity/gapfader_targets.py` → `data/equity/gapfader/targets.{md,parquet}`. A sell limit from the open, filled on a
TRADE-THROUGH (a 1s vwap above it) at the target; else sold at the time stop. Net PF (0.7c), all days, stop 10:00:

| exit | hit % | mean net % | median % | win % | PF net | years < 1 |
|---|---|---|---|---|---|---|
| time stop only | – | +0.49 | +0.45 | 56 | 1.38 | 0 / 11 |
| 25 % of the gap | 71 | +0.28 | +1.11 | 76 | 1.33 | 1 / 11 |
| **50 % of the gap** | 46 | +0.54 | +1.75 | 65 | **1.49** | 0 / 11 |
| **75 % of the gap** | 28 | +0.61 | +0.83 | 60 | **1.50** | 0 / 11 |
| 100 % (the fill) | 15 | +0.56 | +0.57 | 58 | 1.43 | 0 / 11 |
| +1 % | 80 | +0.06 | +0.91 | 82 | 1.10 | 5 / 11 |
| +3 % | 47 | +0.44 | +1.76 | 65 | 1.41 | 0 / 11 |

- **A target at 50–75 % of the gap + a 10:00 stop: PF 1.38 → 1.49–1.50**, both halves (1.41 / 1.56–1.58), every day type
  (ex with-market 1.45–1.52, with-market 1.47–1.55), every price band (50 % gap, 10:15 stop: 1.35–1.75).
- Gap-relative targets beat fixed ones; a small fixed target (+1 %) cuts the winners (1.10).
- Execution bonus: the target is a resting SELL LIMIT — a maker exit (a rebate, no spread) on 46–28 % of the trades.

## GF-15 — VOLUME around the open, and the premarket entry (2026-10-16; user: "enter in the premarket with limit orders, get rebates?")

`scripts/equity/gapfader_pm_volume.py` → `data/equity/gapfader/pm_volume.{md,parquet}`. \$ volume per gap (median; p25 / p75
in the md): 04:00–07:00 \$33, 07:00–09:00 \$9.4k, 09:00–09:30 \$8.8k, **the opening cross (the 09:30:00 1s bar) \$27k (p25 \$0)**,
09:30–09:35 \$269k, 09:30–10:00 \$1.34M (a whole day: dv20_prior \$14.9M). 90 % have a premarket trade, 82 % in 09:00–09:30
(median 6 active seconds of 1,800).

- **The premarket is ABOVE the open:** the 09:00–09:30 vwap is above the official open in 74 % of the gaps (median
  +0.76 %, p90 +3.9 %); the last premarket print in 67 % (median +0.34 %). These names slide INTO the open — the open is
  near the low (hence the 1-min bounce, GF-13). Premarket \$ traded BELOW the open in 09:00–09:30: median \$0 (≥ \$5k in
  28 %). ⇒ **No premarket entry**: a premarket buy pays more than the MOO, and a limit low enough to beat the open
  almost never fills.
- **Capacity at the cross is thin:** 10 % of the cross = median \$2.7k a name (p75 \$30k); a quarter of the gaps show NO
  volume in the 09:30:00 bar (⚠ to check on the trades tape: the official opening print's own time and size). The
  first 5 min trade 10× the cross (\$269k): a position larger than the cross allows is filled in the first minutes.

## GF-16 — BUY DOWN: a limit below the open instead of the MOO, by the market (2026-10-16; user: "on big MARKET gap-down days we have more time to buy, could even buy down")

`scripts/equity/gapfader_buy_down.py` → `data/equity/gapfader/buy_down.{md,parquet}`. A buy limit k % below the official
open, 09:30–09:50, filled at the limit on a trade-through (a maker: 0.55c / share round trip vs the MOO's 0.7c); exit 10:15 or
a target at 50 % of the gap from the entry. Net PF (fill %):

| market | MOO | MOO + target | limit −1 % | limit −2 % | limit −3 % | limit −3 % + target |
|---|---|---|---|---|---|---|
| SPY gap DOWN ≥ 1 % (40,443 on 119 days) | 1.40 | 1.50 | 1.45 (62 %) | **1.66 (39 %)** | **1.80 (23 %)** | 1.77 (23 %) |
| SPY down 0.5–1 % (8,309) | 1.25 | 1.35 | 0.92 (63 %) | 1.05 (46 %) | 1.20 (33 %) | 1.25 |
| quiet / up (33,533) | 1.39 | 1.46 | **0.88 (60 %)** | 0.94 (45 %) | 0.98 (33 %) | 1.00 |

- **On quiet days a dip below the open is BAD NEWS** (adverse selection — 9 of 11 years lose at −0.5 / −1 %): buy the open.
- **On market gap-down days the user is right:** the stock keeps sliding with the market until the 10 o'clock reversal,
  and a deeper limit buys better — −2 % PF 1.66, −3 % 1.80, both halves (1.42 / 2.00, 1.60 / 2.12) — on fewer fills, so
  the day's total is below the MOO's (sum per day 108 / 83 % vs 170 %). ⇒ BUY DOWN, i.e. ADD: the MOO plus a second
  tranche at −2 / −3 % on market gap-down days (only), not instead of the MOO. ⚠ 119 days, half of the trades in 2020.

## GF-17 — a buy LIMIT AT THE OPEN PRICE after the cross, for more volume? (2026-10-16; user: "the crosses are thin")

`scripts/equity/gapfader_limit_at_open.py` → `data/equity/gapfader/limit_at_open.{md,parquet}`. (A limit-ON-open is the same
auction — no extra volume.) A buy limit at the official open, 09:30:01 → 09:35 / 09:50, filled at the open on a
trade-through (or a touch); exit 10:15 or a target at 50 % of the gap after the fill; 0.55c / share.

- **The volume is there:** \$ traded at or below the open after the cross, median per gap — first 1 min \$7.4k, 5 min
  \$60k, 20 min \$228k (the cross: \$27k); 22 % of the gaps never trade back to the open within 5 min.
- **…but it is ADVERSE SELECTION:** the limit fills 77–86 % of the gaps at PF 1.00–1.03 (all days; quiet days 0.89–0.93,
  9 of 11 years lose; market gap-down days 1.15–1.17) against the MOO's 1.47. The 14 % it MISSES — the gaps that never
  come back to the open — are where the MOO's edge lives: on them the MOO makes +2.75 % a trade, win 92 %, PF 14.
- ⇒ **The edge is in the opening auction itself** (the low opening print, then the bounce). The cross is the capacity;
  volume bought after it is a different, break-even trade. Size each position as a share of the cross (median \$2.7k at
  10 %); the binding limit comes with account size, not now.

## GF-18 — the entry as a LIMIT-ON-OPEN, and which names get one (2026-10-16; user: "how will we know where they open?")

`scripts/equity/gapfader_loo_coverage.py` → `data/equity/gapfader/loo_coverage.{md,parquet}`. A LOO buy at prev close × 0.96
fills only if the stock OPENS ≥ 4 % down, at the open — the gap rule without knowing the open (a delayed open just waits).
Which names get one before the 09:25 cutoff? A premarket screen (a print before 09:25 at ≤ prev close × (1 − x)):

| screen | trades covered | covered: PF net | MISSED: n / PF net | LOOs per day | that fill |
|---|---|---|---|---|---|
| last print ≤ 0 % | 81 % | 1.32 | 15,654 / **2.33** | 107 | 25 % |
| last print ≤ −2 % | 70 % | 1.25 | 24,425 / **2.22** | 68 | 34 % |
| last print ≤ −4 % | 49 % | 1.23 | 42,010 / **1.80** | 23 | 69 % |
| premarket low ≤ 0 % | 83 % | 1.35 | 13,738 / **2.25** | 114 | 24 % |
| premarket low ≤ −2 % | 77 % | 1.31 | 18,961 / **2.19** | 90 | 28 % |

(LOOs per day count only the census's gaps ≥ 2 %; names opening within 2 % add more.) 15 % of the trades have NO premarket
print before 09:25 at all: PF net **2.19**, +1.12 % a trade, every price band ≥ 2.06.

**Reading — the best trades are the SURPRISES.** A gap the premarket already showed is a weaker trade (PF 1.23–1.35); the
gaps a premarket screen cannot see — no print, or a print still near the prev close — carry PF 1.8–2.3: the opening
auction prints a gap nobody traded into. A premarket screen therefore keeps the weaker 70–80 % and loses the best.
To see the surprises before the cutoff the auction's own data is needed: the exchanges' IMBALANCE feeds (Nasdaq NOII,
NYSE / NYSE American imbalance publications — the indicative opening price) — or a LOO on every name, which is not
feasible (pending orders tie up buying power; ~5,600 names).

### GF-18b — where to get the imbalance (2026-10-16/17; user: "don't data providers sell auction data?")

| source | what | history | real time, non-pro | note |
|---|---|---|---|---|
| Massive | NYSE order imbalances (NOI) only | none | \$49 / month | no Nasdaq, Arca or NYSE American |
| Databento | XNAS.ITCH (NOII), XNYS / XASE / ARCX.PILLAR imbalance; no BZX | from 2018-05 | live XNAS.ITCH is for businesses only; the \$199 plan has no imbalance | history: full Nasdaq ~\$17.5k, the day's candidates only ~\$0.23 / day |
| **IBKR** (2026-10-17, its public market-data pricing page) | NYSE Order Imbalances \$1, NYSE MKT (American) Order Imbalances \$1, NYSE Arca Order Imbalances \$1 a month each (pro the same); Nasdaq's NOII comes with **TotalView-OpenView \$16.50** (pro \$90) | none | ≈ **\$19.50 / month** for the four listings; no BZX line | TWS API generic tick **225**: Auction Volume (34), Auction Price (35, the indicative price), Auction Imbalance (36), Regulatory Imbalance (61) |

**⭐ The clock decides it, not the price.** Each listing's imbalance starts at a different time, and the Oms's MOO / LOO
cutoff is **09:25** (Lightspeed, Rob 2026-10-12; `L3Types.MooUntil`):

| listing | the opening imbalance from | before our 09:25 cutoff? |
|---|---|---|
| NYSE | 08:00 (read 2026-10-16) | yes, 85 minutes of it |
| Nasdaq | **09:25**, every second to 09:30 (nasdaqtrader.com; was 09:28 every 5 s); the exchange's own MOO cutoff is 09:28, LOO 09:29:30 | **no — it starts AT the cutoff** |

Most of the book is Nasdaq-listed small caps, so through Lightspeed the Nasdaq imbalance arrives exactly when we can no
longer send a LOO. It is only usable if a later order type reaches the cross: Lightspeed's real cutoff for a NSDQ LOO
(the exchange's is 09:29:30 — never tested by us; Rob's "09:25" has been wrong before), or a regular limit order joining
the cross. Both need a live test on the account (planned for Monday 10-19).

Open before subscribing:
- whether IBKR delivers Nasdaq's NOII through tick 225 at all (documented only per tick, not per exchange: "not all tick
  types are available for all instruments at all times") — one day on the existing IBKR gateway (localhost:4002) settles it;
- market-data LINES: one per streamed symbol, 100 by default (more with commissions / equity, or booster packs); the
  candidate list must fit;
- whether the exchanges' NON-PROFESSIONAL terms allow automated (non-display) use of the feed.

## GF-19 — the premarket QUOTE vs the official OPEN (2026-10-17; user: "can we estimate the open from the quotes?")

`scripts/equity/gapfader_preopen_quotes.py` (Massive REST v3/quotes: the NBBO standing at 09:25:00 + every update to 09:30,
every universe ticker, 10 days 2026-10-02 … 10-15, ~38 s a day) → `data/equity/gapfader/preopen_quotes/<date>.parquet`;
`scripts/equity/gapfader_preopen_vs_open.py` → `data/equity/gapfader/preopen_vs_open.{md,parquet}`. Population: prev close
≥ \$1, dv20_prior ≥ \$1M — 3,857 names a day, ALL of them (not only the weak-premarket ones: no premarket trades yet for
these days). Every name has a two-sided NBBO at 09:25 (never crossed or locked on the SIP).

| 09:25 spread | share | mid vs open: median abs err | p90 | open inside the 09:25 bid–ask |
|---|---|---|---|---|
| < 0.5 % | 10.9 % | 0.20 % | 0.70 % | 40.9 % |
| 0.5–1 % | 9.4 % | 0.34 % | 1.04 % | 62.7 % |
| 1–2 % | 13.7 % | 0.48 % | 1.23 % | 77.5 % |
| 2–5 % | 23.6 % | 0.78 % | 1.87 % | 90.1 % |
| 5–10 % | 15.3 % | 1.62 % | 3.55 % | 95.4 % |
| ≥ 10 % | 27.0 % | 5.54 % | 23.9 % | 98.4 % |

The mid at 09:25 is as good as the one at 09:28 (median abs err 0.90 / 0.89 %); only the last second sharpens it (0.68 %).

**The gap screen at 09:25** (a LOO for each name it flags) against the 697 names that OPENED ≥ 4 % down (69.7 a day):

| screen | caught | LOOs a day | that open ≥ 4 % down (fill) |
|---|---|---|---|
| mid ≤ −2 % | 92.0 % | 639 | 10.0 % |
| mid ≤ −4 % | 73.0 % | 357 | 14.3 % |
| **ask ≤ −2 %** | **80.9 %** | **130** | **43.5 %** |
| **ask ≤ −3 %** | **72.2 %** | **72** | **70.0 %** |
| ask ≤ −4 % | 57.0 % | 43 | 91.9 % |
| bid ≤ −4 % | 89.4 % | 1,072 | 5.8 % |

**Reading — the ASK is the signal, not the mid.** A wide pre-open book puts the mid anywhere; an offer already below the
prev close is a seller committed there. GF-18's best print screen (last print ≤ −2 %) covered 70 % at 68 LOOs a day and
34 % filling; the ask ≤ −3 % screen covers 72 % at the same count with **70 %** filling. ⚠ Not like for like: GF-18 is the
weak-premarket trades over 11 years, this is every name over 10 days (697 openers). The open question is whether the
SURPRISES (GF-18: no premarket print, PF 2.2) have an ask below the prev close at 09:25 — that needs these days'
premarket trades (rvol_pm and the last print), not yet downloaded.

## GF-20 — the edge by GAP SIZE, and a LOO LADDER to size by it (2026-10-17; user: "larger gaps are more profitable")

> ⚠ **SUPERSEDED by GF-23 (same day): the rise of PF−1 past 15 % is 2020** — March 2020 alone is 2,730 of the 6,545
> trades of 10 % or more. Without 2020, PF−1 is 0.53 / 0.71 / 0.79 / 0.57 / 0.65 / 0.60 from the 4–6 % band to ≥ 20 %:
> flat past 6 %. The avg % still rises with the gap (the moves are bigger), the edge per unit of risk does not.

`scripts/equity/gapfader_gap_size.py`. The weak-premarket gap-down long as GF-14 (open → target 50 % of the gap / 10:15,
net 0.7c), 82,285 trades 2016–2026:

| gap | trades / yr | avg % | median % | PF raw | PF clip ±50 % | PF−1 | losing years |
|---|---|---|---|---|---|---|---|
| 4–6 % | 4,777 | +0.40 % | +1.96 % | 1.40 | 1.40 | 0.40 | 0/11 |
| 6–8 % | 1,501 | +0.54 % | +2.31 % | 1.41 | 1.41 | 0.41 | 0/11 |
| 8–10 % | 607 | +0.81 % | +2.34 % | 1.50 | 1.50 | 0.50 | 1/11 |
| 10–15 % | 438 | +1.00 % | +1.96 % | 1.52 | 1.52 | 0.52 | 1/11 |
| 15–20 % | 103 | +2.65 % | +3.64 % | 2.32 | 2.33 | 1.32 | 1/11 |
| 20–30 % | 40 | +4.04 % | +4.95 % | 2.42 | 2.42 | 1.42 | 2/9 |
| ≥ 30 % | 13 | +8.87 % | +3.45 % | 3.26 | 3.05 | 2.26 | 0/1 |

PF−1 steps rather than climbs: ~0.4 to 8 %, ~0.5 to 15 %, ~1.3–1.4 beyond (thin: 156 trades a year past 15 %). Raw = clip
everywhere: no tail drives it.

**The ladder.** The size must follow a gap that is unknown until the cross. Buy LOOs at several limits — the auction fills
every rung whose limit is at or above the open price — so the position grows with the actual gap by construction:
a rung at prev close × 0.96 (PF−1 0.4), one at × 0.92 (+0.1), one at × 0.85 (+0.9, to 1.3). ⚠ Every rung reserves buying
power until the cross, at its own limit — a cost the screen (GF-19: ~72 names a day) multiplies.

## GF-21 — MAKER exits (2026-10-17; user: "limit orders for exits and the rebates; the target until 10:00, then the usual maker policy")

`scripts/equity/gapfader_maker_exit.py`. Entry = the LOO in the cross: commission 0.2c + Nasdaq's opening-cross fee 0.15c.
Exit = a resting sell limit at f of the gap until 10:00 (GF-14's trade-through fill), else the maker exit from 10:00,
modelled as the first 1s vwap at/after 10:00 (neutral: no half spread earned, no chase). Exit fee 0.2c − the NSDQ rebate
0.15c. **Round trip 0.40c** (GF-14 charged 0.70c). 82,285 trades:

| exit | avg % | PF raw | PF clip ±50 % | PF−1 | target hit | losing years |
|---|---|---|---|---|---|---|
| old: 50 % to 10:15, taker, 0.70c | +0.56 % | 1.47 | 1.47 | 0.47 | 50 % | 0/11 |
| 50 % to 10:00, maker, 0.40c | +0.59 % | 1.54 | 1.54 | 0.54 | 46 % | 0/11 |
| **75 % to 10:00, maker, 0.40c** | **+0.66 %** | **1.55** | 1.55 | **0.55** | 28 % | 0/11 |
| 100 % to 10:00, maker, 0.40c | +0.60 % | 1.48 | 1.48 | 0.48 | 15 % | 0/11 |

PF−1 by gap band (avg % in brackets):

| gap | trades / yr | old | 50 % maker | 75 % maker | 100 % maker |
|---|---|---|---|---|---|
| 4–6 % | 4,777 | 0.40 (+0.40 %) | 0.46 (+0.43 %) | 0.46 (+0.48 %) | 0.38 (+0.42 %) |
| 6–8 % | 1,501 | 0.41 (+0.54 %) | 0.54 (+0.64 %) | 0.54 (+0.71 %) | 0.49 (+0.66 %) |
| 8–10 % | 607 | 0.50 (+0.81 %) | 0.63 (+0.91 %) | 0.66 (+1.01 %) | 0.61 (+0.96 %) |
| 10–15 % | 438 | 0.52 (+1.00 %) | 0.58 (+1.00 %) | 0.61 (+1.09 %) | 0.59 (+1.08 %) |
| 15–20 % | 103 | 1.32 (+2.65 %) | 1.22 (+2.30 %) | 1.32 (+2.51 %) | 1.29 (+2.47 %) |
| 20–30 % | 40 | 1.42 (+4.04 %) | 1.03 (+2.93 %) | 1.09 (+3.16 %) | 1.09 (+3.16 %) |
| ≥ 30 % | 13 | 2.26 (+8.87 %) | 1.76 (+6.26 %) | 1.90 (+6.76 %) | 1.85 (+6.57 %) |

The fee saving (0.3c) lifts the small gaps; the deep gaps (≥ 15 %) LOSE from the 10:00 stop — their move is still going
at 10:00, and the old 10:15 stop caught more of it. ⚠ Not yet tested: a later stop for the deep gaps only; the Nasdaq
cross fee for a LOO (assumed = the MOO's 0.15c) and NYSE's via SMART; the maker exit's real fill (needs the quotes).

## GF-22 — does the 09:25 ASK see the DEEP gaps? (2026-10-17)

GF-19's 10 quote days, every name (not only the weak-premarket ones):

| opened | n (a day) | 09:25 ask ≤ −3 % | ≤ −6 % | ≤ −10 % | ≤ −15 % | median ask gap | median open gap |
|---|---|---|---|---|---|---|---|
| ≤ −4 % | 697 (69.7) | 72 % | 28 % | 14 % | 6 % | −4.3 % | −5.3 % |
| ≤ −8 % | 167 (16.7) | 94 % | 87 % | 57 % | 25 % | −11.2 % | −12.8 % |
| ≤ −15 % | 60 (6.0) | 98 % | 98 % | 93 % | 65 % | −18.7 % | −19.8 % |

| 09:25 ask | names a day | opened ≤ −4 % | ≤ −8 % | ≤ −15 % | median open gap | open above the ask |
|---|---|---|---|---|---|---|
| 3–6 % down | 51.7 | 59 % | 2 % | 0 % | −4.2 % | 30 % |
| 6–10 % down | 10.5 | 97 % | 48 % | 3 % | −8.0 % | 31 % |
| 10–15 % down | 5.5 | 98 % | 96 % | 31 % | −13.5 % | 24 % |
| ≥ 15 % down | 4.2 | 100 % | 100 % | 93 % | −23.8 % | 36 % |

Rank correlation of the ask's gap with the open's: 0.69 among the ≥ 4 % openers. **The deeper the gap, the better the
ask sees it** — 98 % of the ≥ 15 % openers were offered ≥ 6 % down at 09:25 — and the open lands near or BELOW the
09:25 ask (median open gap −1 pt beyond the ask's). So the ladder's deep rungs can go only where the ask is already deep:
rung 1 on every ask ≤ −3 %, rung 2 (× 0.92) from an ask ≤ −6 % (~20 names a day), rung 3 (× 0.85) from ≤ −10 % (~10).
⚠ All names, 10 days: the weak-premarket subset (the trade) needs the new 1s bars.

> ⚠ **The counts above are EVERY name, not the trade (user 2026-10-17).** Gap-downs a day, every name vs weak premarket
> (rvol_pm < 0.02): 2026 to 09-04 — ≥ 4 %: 77.2 vs 39.7; ≥ 8 %: 20.9 vs 5.2; ≥ 15 %: 6.61 vs 0.67 (2016–2026: 52.8 / 32.9,
> 14.2 / 5.3, 4.02 / 0.70; the 10 quote days, every name: 69.7 / 16.7 / 6.0 — in line with 2026). The weak-premarket
> filter keeps ~½ of the ≥ 4 % gaps, ~¼ of the ≥ 8 % and ~1/10 of the ≥ 15 %: deep gaps come with heavy premarket volume
> (news). The real screen is the ask AND rvol_pm to 09:25 (known before the cutoff) — far fewer names than 72 / 20 / 10.
> The ladder's deep rungs are moot anyway (GF-23).

## GF-23 — a LATER STOP for the deep gaps? No: the deep-gap edge is MARCH 2020 (2026-10-17; user: "test whether a longer stop would help")

`scripts/equity/gapfader_late_stops.py` → `data/equity/gapfader/late_stops.{md,parquet}`: GF-21's exit (target f of the gap,
trade-through; else the maker exit at the stop's first 1s vwap; 0.40c) with the stop at 10:00 … 15:55, by gap band, for
f = 50 / 75 / 100 %. Over all 11 years the deep gaps peak at an 11:00 stop (≥ 15 %, target 75 %: PF−1 1.29 at 10:00 →
2.05 at 11:00; 10–15 %: 0.60 → 0.74); the gaps under 10 % are best at 10:00 and decay after. A tiered stop (≥ 10 % → 11:00)
lifts the book 1.55 → 1.60 — **but the year table puts the whole gain in 2020** (the ≥ 10 % gaps' PF, 10:00 → 11:00:
2020 2.31 → 3.39; worse in 7 of the other 10 years). Without 2020 (target 75 %, PF−1):

| gap | 10:00 | 10:15 | 10:30 | 11:00 | 12:00 | trades ex-2020 | 2020's share |
|---|---|---|---|---|---|---|---|
| 4–10 % | **0.60** | 0.56 | 0.52 | 0.48 | 0.57 | 52,552 | 31 % |
| 10–15 % | **0.56** | 0.53 | 0.51 | 0.51 | 0.48 | 2,541 | 47 % |
| ≥ 15 % | **0.63** | 0.56 | 0.59 | 0.55 | 0.49 | 867 | 50 % |

GF-21's exit by gap band, all years vs WITHOUT 2020:

| gap | trades / yr ex-2020 | PF−1 all | PF−1 ex-2020 | avg % all | avg % ex-2020 | median % ex-2020 | PF clip ex-2020 | losing years ex-2020 |
|---|---|---|---|---|---|---|---|---|
| 4–6 % | 3,844 | 0.46 | 0.53 | +0.48 % | +0.56 % | +0.92 % | 1.53 | 0/10 |
| 6–8 % | 1,018 | 0.54 | 0.71 | +0.71 % | +0.95 % | +1.44 % | 1.71 | 0/10 |
| 8–10 % | 395 | 0.66 | 0.79 | +1.01 % | +1.32 % | +2.01 % | 1.79 | 0/10 |
| 10–15 % | 254 | 0.61 | 0.57 | +1.09 % | +1.24 % | +1.70 % | 1.57 | 0/10 |
| 15–20 % | 55 | 1.32 | 0.65 | +2.51 % | +1.83 % | +1.82 % | 1.65 | 1/10 |
| ≥ 20 % | 32 | 1.33 | 0.60 | +4.06 % | +2.35 % | +0.99 % | 1.58 | 3/10 |

The book itself does NOT depend on 2020: all years PF 1.55 (+0.66 %), without 2020 **1.60** (+0.74 %, 55,970 trades);
2020 alone 1.43 (26,315 trades — 32 % of the book), March 2020 alone 1.12 (13,664). 2020 dilutes the book and inflates
only its deep tail.

**Reading.** (1) Keep the 10:00 stop everywhere. (2) The gap size does not grade the edge past ~6 %: PF−1 ~0.53 for
4–6 %, ~0.6–0.8 beyond, with nothing rising after 10 %. Under L2's rule (one unit = one PF−1) the deep gaps get NO more
units — GF-20's ladder for sizing is unsupported. What does rise is the avg % a trade (0.56 → 2.35 %): the fixed per-share
fees matter less on a deep gap, which is a reason to TAKE every gap, not to size it up. ⚠ Lesson (again, cf. the
2026-07-27 momentum close): a band whose edge rises with magnitude must be checked by year — a single crash month can
be half its trades.

## GF-24 — the OPENING CROSS vs the daily dollar volume, and the trade by LIQUIDITY (2026-10-17; user: "do gaps in more liquid stocks make better trades?")

`scripts/equity/gapfader_cross_liquidity.py` → `data/equity/gapfader/cross_liquidity.{md,parquet}` (+ `_trades.parquet`).
The cross from the bulk trades tape (GF-15's proxy was the 09:30:00 1s bar, p25 \$0): the largest print with condition 17
(opening trade) 09:28–10:00 — the listing exchange's cross (checked on AAPL / SOFI / WFF = Nasdaq 12, F = NYSE 10, UEC =
NYSE American 1; other venues print tiny openers; the condition-16 copy of the same print is not counted). Found for
98.5 % of the 82,285 trades; ⚠ its price = the official open for only 76.1 % (to check: which print the daily open is);
14.6 % of the crosses print at or after 09:31, 6.7 % after 09:35 (late NYSE opens).

**The cross is ~1 % of the daily dollar volume, at every liquidity**: Spearman ρ(cross \$, dv20_prior) 0.78, log-log slope
**1.01**.

| dv20_prior | trades / yr | cross \$ p25 | median | p75 | cross / dv20 median (p25–p75) | no cross |
|---|---|---|---|---|---|---|
| \$1–2M | 790 | \$4.7k | \$14.9k | \$38k | 1.05 % (0.33–2.64) | 2.7 % |
| \$2–5M | 1,228 | \$12.4k | \$33.8k | \$78k | 1.06 % (0.40–2.35) | 1.7 % |
| \$5–10M | 1,061 | \$28.9k | \$70.9k | \$150k | 1.00 % (0.41–2.10) | 1.4 % |
| \$10–25M | 1,475 | \$63.6k | \$145k | \$289k | 0.93 % (0.42–1.80) | 1.3 % |
| \$25–100M | 1,793 | \$206k | \$432k | \$813k | 0.91 % (0.48–1.59) | 1.5 % |
| ≥ \$100M | 1,133 | \$1.17M | \$2.41M | \$4.96M | 1.05 % (0.64–1.66) | 0.7 % |

**The edge falls with liquidity** (GF-21's exit; ex-2020 in bold):

| dv20_prior | PF−1 all | **PF−1 ex-2020** | avg % ex-2020 | median % ex-2020 | PF clip ex-2020 | losing yrs ex-2020 |
|---|---|---|---|---|---|---|
| \$1–2M | 1.19 | **1.39** | +1.53 % | +3.07 % | 2.39 | 0/10 |
| \$2–5M | 0.72 | **0.74** | +0.98 % | +1.96 % | 1.74 | 0/10 |
| \$5–10M | 0.55 | **0.57** | +0.76 % | +1.24 % | 1.57 | 0/10 |
| \$10–25M | 0.41 | **0.48** | +0.62 % | +0.91 % | 1.48 | 0/10 |
| \$25–100M | 0.35 | **0.41** | +0.49 % | +0.61 % | 1.41 | 0/10 |
| ≥ \$100M | 0.40 | **0.29** | +0.31 % | +0.34 % | 1.29 | 1/10 |

By the cross's own dollars (known only at the open — capacity, not a gate; ex-2020): none 1.47 · < \$5k **3.45** · \$5–25k
1.34 · \$25–100k 0.44 · \$100–500k 0.29 · ≥ \$500k 0.28. The thinner the auction, the bigger the dislocation it prints.

**Reading.** (1) dv20_prior is a CAUSAL grade (known before the open) and a monotone one, 0/10 losing years in every band
but the top: under L2's rule the illiquid gaps earn the most units. (2) But the capacity runs the other way: the cross is
~1 % of dv20, so the \$1–2M names (PF−1 1.39) cross a median \$15k. (3) Capacity-limited estimate (ex-2020; position =
min(units × 15 % × equity, 10 % × 1 % × dv20_prior), units = the band's PF−1; the units cap, other systems, the screen's
coverage and the LOO fills IGNORED):

| equity | avg position | capacity binds | \$ / day | % of equity / day | Σ units / day |
|---|---|---|---|---|---|
| \$8k | \$691 | 8 % | \$151 | 1.89 % | 14.3 |
| \$30k | \$2,086 | 21 % | \$386 | 1.29 % | 11.5 |
| \$100k | \$5,211 | 40 % | \$835 | 0.83 % | 8.6 |
| \$300k | \$10,950 | 61 % | \$1,532 | 0.51 % | 6.0 |
| \$1M | \$21,430 | 80 % | \$2,608 | 0.26 % | 3.5 |

⚠ At 8k the day's positions sum to 14.3 units, all opened at 09:30: the 10-unit book cap binds (≈ 1.3 %/day). The system
is a small-account edge: it scales sub-linearly from ~\$30k and is worth ~0.3 %/day at \$1M.

## GF-25 — the screen on the WEAK-PREMARKET names: the ASK alone is not enough (2026-10-17)

`scripts/equity/gapfader_ask_screen.py` → `data/equity/gapfader/ask_screen.{md,parquet}`. GF-19's 10 quote days with the new
1s bars (09-05 … 10-15 built 10-17): premarket volume to 09:25 (what the screen knows) and to 09:30 (the census's rvol_pm —
they agree on the 0.02 line for 99.3 % of names). THE TRADE = opened ≥ 4 % down with rvol_pm < 0.02: 29.6 a day (296; of the
67.5 a day opening ≥ 4 % down). Every screen below also requires rvol to 09:25 < 0.02; a screened name gets a LOO at
prev close × 0.96 (it fills iff the stock opens ≥ 4 % down).

| screen at 09:25 | trades caught | LOOs a day | fill |
|---|---|---|---|
| ask ≤ −2 % | 64 % | 64.3 | 31 % |
| ask ≤ −3 % | 47 % | 26.2 | 58 % |
| ask ≤ −4 % | 28 % | 10.9 | 85 % |
| last print ≤ −2 % | 86 % | 213.8 | 13 % |
| last print ≤ −3 % | 79 % | 93.5 | 27 % |
| **ask ≤ −3 % OR last print ≤ −3 %** | **80 %** | **93.9** | **27 %** |
| ask ≤ −2 % OR last print ≤ −3 % | 82 % | 118.2 | 22 % |
| mid ≤ −3 % | 75 % | 396.1 | 6 % |

By liquidity (dv20_prior):

| screen | \$1–5M (57 trades): caught / LOOs a day / fill | \$5–25M (85) | ≥ \$25M (154) |
|---|---|---|---|
| ask ≤ −3 % | 26 % / 3.1 / 55 % | 31 % / 5.8 / 50 % | 64 % / 17.3 / 61 % |
| last print ≤ −3 % | 63 % / 22.6 / 17 % | 73 % / 27.0 / 24 % | 88 % / 43.9 / 33 % |
| ask ≤ −3 % OR print ≤ −3 % | 65 % / 22.7 / 17 % | 73 % / 27.1 / 24 % | 89 % / 44.1 / 33 % |

**Reading.** GF-19's "the ask catches 72 %" was every name — the heavy-premarket (news) gaps, whose books follow the news.
On the weak-premarket names the 09:25 ask catches 47 %, and only 26 % in the \$1–5M band, the best one (GF-24: PF−1 1.39):
their books are wide (the missed trades' spread median 4.7 %) with stale offers near the prev close (missed ask median
−0.7 % while the open is −4.5 %). The few PRINTS a thin name has are the better signal there: last print ≤ −3 % catches
63–88 %. The OR of both is the best screen — 80 % at ~94 LOOs a day, 27 % filling. The SURPRISES (no print before 09:25)
are only 3 of 296 here (GF-18: 15 % over 2016–2026 — the premarket is busier in 2026). ⚠ 10 days, 296 trades. ⚠ ~94 LOOs a
day with 27 % filling: whether a resting LOO holds BUYING POWER at Lightspeed (and how much) decides whether this fits —
a live check (one LOO, read `pendingOrdersMarginRequirements`).

## GF-26 — premarket ACTIVITY (1s bars) vs rvol_pm, and where they disagree (2026-10-17; user: "bar counts in the hour before the open instead of rvol? block trades with little activity")

`scripts/equity/gapfader_pm_activity.py` → `data/equity/gapfader/pm_activity.{md,parquet}`. EVERY gap-down ≥ 4 % (open ≥ \$1,
dv20_prior ≥ \$1M; all premarket volumes: 131,359 trades); active 1s bars and trade count 08:30–09:30; GF-21's exit.
Spearman ρ: bars vs rvol_pm 0.82, bars vs trades 0.99 (the same feature), bars vs dv20_prior 0.45, rvol_pm vs dv20 0.08.
⚠ Knowability: the window ends at the open — for a decision before a 09:25 cutoff, use 08:25–09:25.

Each alone (PF−1 ex-2020; losing years ex-2020):

| rvol_pm | trades / yr | PF−1 | avg % | | active bars 08:30–09:30 | trades / yr | PF−1 | avg % | losing yrs |
|---|---|---|---|---|---|---|---|---|---|
| < 0.005 | 4,626 | **0.89** | +0.98 % | | 0 | 1,059 | **1.44** | +1.44 % | 0/10 |
| 0.005–0.02 | 2,855 | 0.33 | +0.45 % | | 1–9 | 2,880 | 0.65 | +0.80 % | 0/10 |
| 0.02–0.05 | 1,974 | 0.10 | +0.17 % | | 10–29 | 2,095 | 0.35 | +0.49 % | 1/10 |
| 0.05–0.2 | 1,749 | −0.15 | −0.34 % | | 30–99 | 2,468 | 0.13 | +0.22 % | 2/10 |
| ≥ 0.2 | 738 | −0.29 | −0.88 % | | 100–299 | 1,803 | −0.05 | −0.10 % | 7/10 |

**The disagreement** — rvol_pm (rows) × active bars (columns), PF−1 ex-2020 (trades):

| rvol_pm \ bars | 0 | 1–9 | 10–29 | 30–99 | 100–299 | 300–999 | ≥ 1000 |
|---|---|---|---|---|---|---|---|
| < 0.005 | **1.45** (5,847) | 0.84 (15,532) | 0.72 (6,002) | 0.52 (2,567) | 0.49 (370) | · | · |
| 0.005–0.02 | 0.73 (112) | 0.31 (4,113) | 0.38 (7,451) | 0.34 (8,648) | 0.29 (3,914) | 0.10 (1,258) | 0.56 (129) |
| 0.02–0.05 | · | −0.01 (857) | 0.03 (3,170) | 0.08 (6,234) | 0.15 (4,973) | 0.17 (2,856) | 0.21 (816) |
| 0.05–0.2 | · | 0.15 (229) | 0.01 (1,220) | −0.14 (4,246) | −0.20 (5,601) | −0.20 (4,207) | 0.07 (1,770) |
| ≥ 0.2 | · | · | · | −0.11 (723) | −0.33 (2,106) | −0.32 (2,835) | −0.28 (1,676) |

- **The block-trade case (high rvol, few bars) is NOT a good trade**: rvol 0.02–0.05 with 1–9 bars −0.01; 0.05–0.2 with
  1–9 bars 0.15. Volume printed in a few blocks still marks the name as one the premarket has priced.
- **Low rvol with a busy tape stays decent** (rvol < 0.005 with 100–299 bars: 0.49). When the two disagree, rvol wins.
- **Inside the weak premarket, the bars refine**: rvol < 0.005 runs 1.45 → 0.84 → 0.72 → 0.52 as the bars rise.
- The 0-bar cell beats the 1–9-bar cell in all 11 years (rvol < 0.005: 2016 2.19 / 0.82 … 2025 1.04 / 0.75, 2026 3.97 / 1.79)
  and still exists in 2026 (10 % of the rvol < 0.005 trades; was 43 % in 2016).

**Control — liquidity** (bars ρ 0.45 with dv20): rvol_pm < 0.02, ex-2020, PF−1 by dv20_prior × bars:

| dv20 \ bars | 0 | 1–9 | 10–29 | 30–99 | ≥ 100 |
|---|---|---|---|---|---|
| \$1–2M | 2.86 (1,543) | 1.16 (3,556) | 1.01 (1,182) | 0.49 (133) | · |
| \$2–5M | 1.17 (1,681) | 0.72 (4,834) | 0.65 (2,478) | 0.48 (751) | · |
| \$5–10M | 0.84 (1,039) | 0.59 (3,508) | 0.48 (2,267) | 0.54 (1,366) | · |
| \$10–25M | 0.96 (1,012) | 0.50 (4,097) | 0.43 (3,066) | 0.43 (2,538) | 0.35 (449) |
| \$25–100M | 1.52 (630) | 0.54 (3,222) | 0.36 (3,379) | 0.33 (3,858) | 0.24 (1,579) |
| ≥ \$100M | · | 0.85 (428) | 0.32 (1,081) | 0.21 (2,569) | 0.28 (3,558) |

and rvol within a liquidity band (< 0.005 vs 0.005–0.02): \$1–2M 1.91 / 0.74 · \$2–5M 1.04 / 0.39 · \$5–10M 0.84 / 0.29 ·
\$10–25M 0.75 / 0.23 · \$25–100M 0.53 / 0.30 · ≥ \$100M 0.40 / 0.24. **Both survive the control in every row**: liquidity,
rvol_pm and the premarket bars are three grades, all known before the open, none a proxy for another. The trade is a
quiet name in a quiet premarket; the quieter on all three, the bigger the dislocation the cross prints.

### GF-18c — the OPENING AUCTION rules, all four listing markets (2026-10-17; user: "official auction timing")

From the exchanges (nyse.com/trade/auctions, the NYSE American / Arca trading-info pages, the XDP Imbalances spec v2.2c,
nasdaqtrader.com OpenClose, Nasdaq's SR-NASDAQ-2025-105 rule text). ET.

| | Nasdaq | NYSE | NYSE American | NYSE Arca |
|---|---|---|---|---|
| order entry from | 04:00 | 06:30 | 06:30 | 02:30 |
| early open auction | — | — | 07:00 (limit orders only; freeze 06:59) | 04:00 (limit orders only; freeze 03:59) |
| opening imbalance published | **09:25**–09:30, every second | **08:00** until the open, every second | 08:00 (core) | 08:00 (core) |
| MOO entry until | 09:28 | the open (DMM) | 09:29:55 | 09:29:55 |
| LOO entry until | 09:29:30 (later = imbalance-only) | the open (DMM) | 09:29:55 | 09:29:55 |
| MOO / LOO cancel until | 09:28 (2025 text: 09:25) | the open: "orders can be entered and cancelled until the security is opened by the DMM, which may occur after 9:30" | 09:29 | 09:29 |
| freeze | — | — | 09:29:55–09:30 | 09:29:55–09:30 |
| regular orders in the cross | yes ("Open Eligible Interest": SDAY / SGTC / SHEX / GTMC) | yes (all electronic interest, + the DMM) | yes (Limit, Market, MOO, LOO, Primary Peg) | yes (same) |
| the open | 09:30:00 | when the DMM opens it (14.6 % of our crosses ≥ 09:31, GF-24) | 09:30, within the auction collars | 09:30, within the collars; core open for Arca-LISTED names only |

During the Arca / American freeze, MOOs and LOOs are rejected; new limit orders (not early-session eligible) and market
orders are accepted but only offset the remaining imbalance. Arca's core open auction is for Arca-listed securities only
(a UTP name gets only the 04:00 early auction there) — an auction order belongs on the LISTING exchange.

**Reading against the live rejects (§L8 of lightspeed_connect_api.md):** every exchange accepts auction orders far later
than Lightspeed's "09:25". AMEX's LOO R110 ("already opened") from 07:00 = its EARLY open auction — consistent with
Lightspeed stamping the early session on the order (the R042 "Invalid TradingSessionID" theory). NYSE's codes switch at
its 06:30 order-entry start: R084 ("closed") at 05:30–06:00, then R138 ("not open") from 06:30 on — NYSE Tape A HAS no
early session, so an early-session order never finds an open one; NYSE American's LOO goes R138 at 06:30 and R110
("already opened") from 07:00, right after its early open auction. The same theory explains all three codes. NYSE's imbalance from 08:00 + entry/cancel until the DMM opens = 90 minutes
of usable imbalance; Nasdaq's 09:25 publication still leaves 3 min for MOOs and 4.5 for LOOs (5 for regular limits).

## GF-27 — the LISTING exchange: NYSE-listed gaps barely trade (2026-10-17; prompted by "does Massive's NYSE imbalance feed cover AMEX and Arca?")

Massive's NOI feed: "Coverage is NYSE-listed tickers only… NASDAQ-listed names will not appear" (its NOI tracker post; the
docs: "Focused on NYSE listed securities"); fields: imbalance qty `o`, paired qty `p`, book clearing price `b`, auction
type / time, exchange id — no history. NYSE American / Arca coverage is not documented. So, how much of the trade is
NYSE-listed? Listings = Massive's reference API, ACTIVE tickers today (`data/equity/gapfader/listing_2026-10-17.parquet`;
⚠ delisted names unmapped, and a name's listing may have moved over the years). GF-21's exit.

2025-01 … 2026-09 (17,420 trades): Nasdaq 58.2 % (PF−1 0.80), NYSE 27.5 % (**0.12**), NYSE American 3.6 % (0.66),
not active today 10.7 % (0.90).

By liquidity, 2016–2026 ex-2020, PF−1 (trades):

| dv20_prior | Nasdaq | NYSE | NYSE American |
|---|---|---|---|
| \$1–5M | 1.25 (7,659) | **0.13** (2,174) | 1.13 (545) |
| \$5–25M | 0.69 (8,930) | **0.05** (4,361) | 0.90 (449) |
| \$25–100M | 0.58 (5,566) | **0.18** (4,210) | −0.06 (225) |
| ≥ \$100M | 0.33 (3,424) | **0.15** (3,330) | 0.54 (85) |
| all | 0.78 (25,579) | **0.12** (14,075) | 0.72 (1,304) |

By year, PF−1 Nasdaq / NYSE: 2016 1.54 / 0.06 · 2017 0.53 / 0.55 · 2018 0.72 / 0.12 · 2019 0.70 / −0.17 · 2020 0.82 / 0.11 ·
2021 0.99 / 0.75 · 2022 0.48 / −0.02 · 2023 0.60 / −0.11 · 2024 1.19 / 0.32 · 2025 0.77 / 0.05 · 2026 0.83 / 0.26 —
Nasdaq ahead in 10 of 11 years (2017 a tie). NYSE American runs with Nasdaq (thin: 1,304 trades).

**Reading.** Not liquidity (it holds in every band). The likely mechanism is HOW the open is made: Nasdaq's and NYSE
American's opens are electronic auctions that print wherever the thin auction book clears; NYSE's is set by the DMM, who
offsets imbalances and is held to price continuity (and opens late — GF-24: 14.6 % of the crosses after 09:31). The DMM
removes exactly the dislocation the trade buys. ⇒ (1) The trade is a Nasdaq + NYSE American trade; dropping NYSE-listed
names removes ~28 % of the trades and nearly none of the profit. (2) **Massive's NYSE-only imbalance feed covers the one
listing where the trade barely works** — not worth buying for this. The data that matters is Nasdaq's NOII (TotalView).

GF-27b — the 10.7 % unmapped, looked up POINT-IN-TIME (`/v3/reference/tickers/{t}?date=<trade date>`, 1,840 trades,
513 tickers, all HTTP 200; `listing_pit_unmapped_2025-26.parquet`): Nasdaq 1,335, NYSE 326, NYSE American 115, Cboe BZX 62,
NYSE Arca 2. All trades 2025-01 … 2026-09 with them: Nasdaq 65.8 % (PF−1 0.83), NYSE 29.4 % (0.11), NYSE American 4.3 %
(0.71), Cboe BZX 0.4 % (62 trades, 1.96), Arca 2 trades. Listings today (active CS + ADRC): Nasdaq 3,534, NYSE 1,920, NYSE
American 240, Cboe BZX 1 (CBOE itself), **NYSE Arca 0** — Arca lists ETPs (2,503 ETFs, 45 ETNs, 90 ETVs), no common stocks.

## GF-28 — the gap-down long on plain ETFs (2026-10-17; user's curiosity — the account's owner cannot trade US ETFs)

`scripts/equity/gapfader_etf.py` → `data/equity/gapfader/etf.{md,parquet}`. Type ETF, gap ≤ −4 %, open ≥ \$1, dv20_prior ≥ \$1M,
2016-08 … 2026-09; **leveraged / inverse funds removed** (user): by name — 2X / 3X / −1X, Ultra, Leveraged, Inverse, Bear,
Bull, Short (not short-duration bond funds), Roundhill WeeklyPay (1.2×), YieldBOOST, Daily Target — 20,752 of 29,713 gaps
(556 funds); 8,961 gaps left in 1,586 plain funds. GF-21's exit.

| | trades / yr | PF−1 | PF−1 ex-2020 | avg % ex-2020 | median % ex-2020 |
|---|---|---|---|---|---|
| all | 815 | 1.01 | 0.70 | +0.42 % | +0.26 % |
| rvol_pm < 0.005 | 471 | 1.61 | 1.67 | +0.69 % | +0.35 % |
| weak premarket (< 0.02) | 621 | 1.33 | 1.09 | +0.53 % | +0.28 % |
| weak, SPY gap ≤ −1 % | 505 | 1.46 | 1.48 | +0.56 % | +0.42 % |
| weak, SPY gap > −1 % | 116 | 0.90 | 0.71 | +0.47 % | +0.03 % |
| weak, 0 bars 08:30–09:30 | 219 | 2.39 | 3.81 | +1.14 % | +0.73 % |
| weak, ≥ 10 bars | 126 | 0.75 | 0.42 | +0.25 % | +0.15 % |

By listing (weak, ex-2020): Arca 0.89, Nasdaq 0.95, Cboe BZX 1.74 (ETFs have no DMM open on Arca: an electronic auction).

**⚠ It is a crash-day basket, not a stream.** SPY itself gapped ≤ −1 % on 72 % of the gaps; the 6,827 weak-premarket trades
fall on 589 days with a median of ONE a day — the top 5 days (2020-03-16 / 18 / 12 / 09, 2024-08-05) hold 48 % of the
trades and 64 % of the P&L, the top 20 days 74 % / 81 %. A crash morning is one bet on the market's bounce (2020-03-12
PF 0.49, 2026-03-03 0.00, 2025-04-07 246). Without the 20 biggest days: 1,768 trades on 569 days, PF−1 0.81, avg +0.50 %,
median +0.15 %. On days with ≤ 3 such ETF gaps — the fund's OWN dislocation: 625 trades on 443 days (~60 a year),
**PF−1 1.75, avg +1.06 %**. ⇒ The auction effect exists on ETFs too (and grades the same way: rvol, the premarket bars), but
outside crash days it is ~60 trades a year — and the account cannot trade them.

### GF-18d — where to get NASDAQ's imbalance (NOII) (2026-10-17; user: "the cheapest Nasdaq imbalance data besides IBKR"; GF-27: NYSE's is useless to us)

NOII is part of Nasdaq TotalView (no standalone NOII product for individuals); TotalView's exchange fee is ~\$15 a month
non-professional, so any vendor's price is that plus its own margin and licensing.

| source | Nasdaq NOII | access | price | catch |
|---|---|---|---|---|
| **IBKR** (TWS API, generic tick 225) | via TotalView-OpenView | TWS / IB Gateway (runs headless on Linux with IBC) | **\$16.50 / month** | the gateway; tick 225 for Nasdaq names unverified |
| Webull OpenAPI | an NOII snapshot endpoint (Asian sites: 09:28–09:30 open, 5 s) | plain REST, no gateway | unknown | US OpenAPI needs a Webull US brokerage account; the EU OpenAPI lists TotalView "for Non-Display OpenAPI usage" but no NOII endpoint |
| QuoteMedia API | yes, with a TotalView entitlement | REST + streaming | unknown | aimed at businesses |
| dxFeed | native Order Imbalance event (added 06-2026) | API | contact sales | aimed at market makers / execution algos |
| Databento | XNAS.ITCH carries NOII | API | history cheap; live business-only | — |
| Nasdaq direct (Data Link / NCDS) | as part of TotalView | cloud API | distributor agreements + non-display fees | institutional |
| Massive | **none** (its KB: NYSE only) | — | — | — |

Cadence (Nasdaq's TotalView-ITCH spec): every 10 s 09:25–09:28, every second 09:28–09:30. ⇒ The cheapest settled route
is IBKR — one month (\$16.50) on the existing account answers whether tick 225 carries Nasdaq's NOII before 09:28.
⚠ Licensing: driving an automated system is NON-DISPLAY use, which exchanges license separately; IBKR's line is priced
for display — to ask IBKR (Webull's EU line is the only one that says non-display explicitly).

**Licensing (Nasdaq Equity 7, SR-NASDAQ-2024-076 Exhibit 5, "Enhanced Display Solution"):** an individual cannot license
TotalView directly (Databento's TotalView-live post: "Nasdaq doesn't permit non-professional or individual users to start a
license" — its live XNAS.ITCH is for business entities). A DISTRIBUTOR pays Nasdaq \$4,390 a month (2026) for the right to
offer TotalView "with access to an API or similar solution"; its Professional subscribers then pay \$88.00 / month, its
Non-Professional subscribers "the applicable Nasdaq Level 2 or Nasdaq TotalView rate" (~\$15). ⇒ The way in is a broker's or
vendor's API product with TotalView. Candidates:

| | API | login | TotalView via the API | NOII through it | an EU resident's account |
|---|---|---|---|---|---|
| IBKR | TWS API | IB Gateway (a GUI; IBC + a virtual display automates it, 2FA ~weekly) | yes (\$16.50) | tick 225, unverified for Nasdaq | yes (the user has one) |
| moomoo OpenAPI | OpenD | a command-line build for Linux, account + password in OpenD.xml | the API's US quotes: Nasdaq Basic + TotalView (60 levels) | unconfirmed | **❌ no EU residents** (moomoo's own list 2026: US, CA, SG, AU, JP, MY, NZ; the UK / EU "future expansion") |
| Webull OpenAPI | REST | API keys | yes (EU: "for Non-Display OpenAPI usage") | US / Asia only (snapshot endpoint) | EU API lacks the NOII endpoint |
| TradeStation WebAPI | REST / HTTP streaming | OAuth | yes (Level 2 / TotalView depth) | unconfirmed | unknown |

(Retracted 2026-10-17: a "Lightspeed gateway ITCH spec" row. The file at download.lightspeed.com/GatewaySpecs/ is a 2006
copy of Nasdaq's own TotalView-ITCH 3.0 document — no evidence of a Lightspeed data API; LS Connect offers no data.)

**IBKR, cycling the subscriptions** (user: "iterate through the whole list by resubscribing"): the TWS API's ~50 messages a
second = ~25 symbol swaps a second (cancel + subscribe). Watch lists at 09:25 on GF-19's 10 days (Nasdaq + NYSE American,
the trade there = 23.7 a day):

| watch list | names a day | trades in it | one pass at 25 / s |
|---|---|---|---|
| every name (prev close ≥ \$1, dv20 ≥ \$1M) | 2,094 | 100 % | ~84 s |
| + weak premarket to 09:25 | 1,914 | 100 % | ~77 s |
| + ask ≤ prev close | 264 | 80 % | ~11 s |
| + ask ≤ −1 % | 97 | 68 % | ~4 s |

At the 100-line allowance the hold per symbol decides it: if a new subscription delivers the CURRENT auction values at
once, the whole list cycles ~2× between 09:25 and 09:28 and every ~80 s after; if it must wait for the next NOII update
(10 s to 09:28, 1 s after), 2,000 names = 20 batches of 100 = ~200 s before 09:28, then 20–40 s a pass to the 09:29:30 LOO
cutoff. The "ask ≤ prev close" list (264, 80 % of the trades) fits 3 batches either way. To verify on a trial month: tick
225 for Nasdaq names; the values on subscription; the pacing.

**IBKR's Web API is not a route** (checked 2026-10-17): (1) its market-data field table (docs/web-api/v1/endpoints/
market-data/market-data-fields.md, 110 fields) has NO auction or imbalance field — last / bid / ask / sizes, volume, open,
prior close, shortable shares, fee rate, EMAs, events …, nothing from tick 225; (2) a retail account authenticates only
through the Client Portal Gateway (IBKR, Aug 2025: "retail clients are currently only approved to access the Web API using
the Client Portal Gateway"; OAuth 1.0a is institutional, OAuth 2.0 for individuals "being considered"). The auction ticks
exist only in the TWS API (IB Gateway / TWS). With the user's watch list (weak premarket, sorted by the 09:25 ask's distance
from the prev close) the top 100 fit the default 100 lines without cycling: ask ≤ −1 % = 97 names a day, 68 % of the trades.

## GF-29 — the gap-up continuation: can DOLLAR VOLUME replace the TRADE COUNT? And the calm tape by gap × premarket volume (2026-10-19; user: "using trade count doesn't sit well with me")

`scripts/equity/gapfader_tape_dv.py` → `data/equity/gapfader/tape_dv.md`. GF-10/GF-11's trade: gap-up ≥ 4 %, rvol_pm ≥ 0.2,
held the open at 10:00, bought then, out at the close (5,922 trades). Tape over 09:30–10:00: trades, active 1s bars, dollar
volume (share volume × the 10:00 price), rvol30 (volume / avgvol20_prior). In-sample curiosity; quintile bands.

Spearman ρ: trades vs dollar volume 0.83, trades vs active bars 0.90, trades vs rvol30 0.43, dollar volume vs volat_clk −0.01.

| quintile Q1 → Q5 (rvol_pm ≥ 0.2) | PF clip +50 % | median % |
|---|---|---|
| **trades30** | **1.13 / 1.06 / 0.91 / 0.73 / 0.51** (monotone) | −0.29 / −0.00 / −0.46 / −1.60 / −4.19 |
| dollar volume | 1.08 / 0.87 / 0.76 / 0.66 / 0.62 | −0.65 / −1.16 / −1.08 / −1.42 / −0.31 |
| active bars | 0.91 / 1.00 / 0.68 / 0.83 / 0.60 | −0.19 / −0.08 / −1.51 / −1.15 / −3.03 |
| rvol30 | 0.80 / 0.86 / 1.13 / 0.75 / 0.55 | −0.97 / −0.58 / +0.04 / −0.87 / −3.30 |

**The substitution test** (median splits: 15.2k trades, \$29.4M):

| | n | median % | PF clip +50 % | net PF | years < 1 |
|---|---|---|---|---|---|
| few trades, large \$ | 534 | **+0.08** | **1.18** | 1.27 | 5/11 |
| few trades, small \$ | 2,425 | −0.56 | 1.03 | 1.21 | 4/11 |
| many trades, small \$ | 534 | **−3.91** | 0.71 | 1.07 | 9/11 |
| many trades, large \$ | 2,426 | −1.80 | 0.63 | 0.76 | 6/11 |

- **No: the trade count carries the information, the dollar volume does not.** At the same dollar volume, more trades is
  worse; at the same trade count, more dollars is a little better.
- **The average trade size (\$ per trade) is not the clean version:** ρ 0.89 with the share price. Its medians rise with
  it (−3.2 % → +0.1 %), but its PF is not monotone, and inside rvol_pm 1–5 it inverts.
- Reading: the count is the number of separate decisions to trade. A held gap-up chased by thousands of small prints is
  being distributed into (GF-10's "busy tape = distribution"); volume measures size, the edge is about the crowd.

**The calm tape (volat_clk < 40 bp) by gap × rvol_pm**, net PF (0.7c) [n]:

| gap \ rvol_pm | 0.2–0.5 | 0.5–1 | 1–2 | 2–5 | ≥ 5 | all |
|---|---|---|---|---|---|---|
| 4–6 % | 1.44 [241] | 1.62 [40] | 2.08 [26] | · [11] | · [7] | 1.47 [325] |
| 6–10 % | 1.18 [333] | 0.99 [59] | 6.70 [33] | 1.80 [20] | · [10] | 1.26 [455] |
| 10–20 % | 1.13 [334] | 1.22 [83] | 2.11 [41] | 11.77 [27] | · [19] | 1.31 [504] |
| ≥ 20 % | 0.75 [76] | 1.83 [63] | 1.31 [45] | 0.81 [55] | 3.44 [75] | 1.22 [314] |

Control, the WILD tape (≥ 80 bp), by gap: 2.62 [71] / 0.84 [189] / 0.62 [597] / 0.84 [1,364].

- **The calm tape works at every gap size** (1.22–1.47 by gap). The wild tape loses everywhere except a 71-trade cell.
- Premarket volume adds no clean structure on top. The big cells (6.70, 11.77) sit on 27–33 trades: noise, not a
  finding. The calm × big gap × light premarket corner (≥ 20 %, rvol 0.2–0.5) is the one calm cell below 1 (0.75, 76 trades).
- ⏭ The user: the early-day volatility finding goes into the swing momentum system later.

## GF-30 — the gap-up INTRADAY SWING by tape COMBINATIONS: calm × few trades × volume persistence (2026-10-19; user: "low vol, low trade count, but high-volume persistence — a big player slowly accumulating?")

`scripts/equity/gapfader_swing_combo.py` → `data/equity/gapfader/swing_combo.md`. GF-10's sample (gap-up ≥ 4 %, rvol_pm
≥ 0.2), held the open at 10:00, bought then, out at the close: 5,922 trades. Cuts FIXED in advance: volat_clk < 40 bp
(GF-11), trades30 terciles 7.7k / 28.6k (median 15.2k), volume persistence = volume 09:45–10:00 / 09:30–09:45, terciles
0.49 / 0.79 (median 0.61: the volume normally decays). Net = 0.7c / share. ρ: volat–trades 0.41, volat–persistence 0.35.

| volatility × trades (net PF) | few (T1) | mid (T2) | many (T3) |
|---|---|---|---|
| calm < 40 bp | 1.33 [751] | 1.39 [548] | 1.20 [299] |
| not calm | 1.12 [1,222] | 1.01 [1,425] | **0.81** [1,674], 9/11 losing years |

| calm · few trades (< median), by volume persistence | n / yr | median % | net PF | 2016–20 / 2021–26 | years < 1 |
|---|---|---|---|---|---|
| all | 95 | +0.07 | 1.33 | 1.63 / 1.21 | 2/11 |
| **decaying (< median)** | 62 | +0.12 | **1.45** | **1.49 / 1.43** | 2/11 |
| PERSISTENT (≥ median) — the user's cell | 33 | +0.02 | 1.12 | 1.88 / **0.85** | 3/11 |
| did not decay at all (≥ 1) | 8 | +0.12 | 1.48 | 3.68 / 0.87 | 5/11 |

- **Calm dominates.** The trade count matters mostly OUTSIDE the calm tape (1.12 → 0.81); inside it, little (1.33 / 1.39 /
  1.20). The two overlap (ρ 0.41) rather than multiply.
- **Volume persistence works the OTHER way:** across all held gap-ups the persistent tercile is the worst (0.87); inside
  calm · few trades the persistent half fades after 2020 (0.85; the user's cell by year 0.51–3.24). Volume that keeps
  coming after the open is distribution more often than accumulation (GF-10's "rising persistence" again).
- **The stable combination: calm · few trades · decaying volume**, net PF 1.45 with both halves ≈ equal (1.49 / 1.43), 2/11
  losing years, ~62 trades a year: modestly above calm alone (1.32). ⚠ Read off the complement of the tested cell: it
  needs a holdout before it is a feature.
- Premarket volume: this sample holds only rvol_pm ≥ 0.2. The weak-premarket gap-ups (the GF-2 fade side) were never
  built for this trade (their tape features need a pass over the 1s bars).
**BAR COUNTS on the calm tape** (user: "try bar counts"; act30 = active 1s bars 09:30–10:00, calm terciles 750 / 1,391):

| calm tape | n / yr | net PF | 2016–20 / 2021–26 | years < 1 |
|---|---|---|---|---|
| few / mid / many bars | 48 each | 1.38 / 1.28 / 1.30 | 1.75 / 1.26 · 1.71 / 1.07 · 1.42 / 1.25 | 2 / 3 / 3 of 11 |
| bars × trades disagree (few bars · many trades / many bars · few trades) | 6 / 6 | 1.34 / 1.03 | | |
| **activity FADING** (active bars 09:45–10:00 / 09:30–09:45, lowest tercile < 0.82) | 48 | **1.53** | **1.58 / 1.51** | 2/11 |
| activity middle (0.82–0.97) / persisting (≥ 0.97) | 48 / 48 | 1.10 / 1.33 | 1.17 / 1.06 · 2.30 / 1.07 | 4 / 4 of 11 |

- On the calm tape the bar count IS the trade count (ρ 0.97); its level barely grades the trade.
- **Its PERSISTENCE repeats the volume result**: activity that FADES after the open is the best (1.53, both halves
  ≈ 1.5). Two measures now agree: a gap-up holding its open on a calm tape while the trading dies down is the best
  intraday swing. The gap was repricing, not a frenzy. Not monotone (the middle tercile is the weakest), in-sample cuts.
- ⏭ Better than more slicing: a FlushFader-style PF−1 model with volat, log(trades) and the volume / activity persistence
  as continuous terms, scored on the year-block holdouts.

## GF-31 — a CONTINUOUS PF−1 model for the gap-up swing: it LOSES to the simple cells (2026-10-19; user: "a continuous model, and throw in the slope")

`scripts/equity/gapfader_swing_model.py` → `data/equity/gapfader/swing_model.md`; the slope from
`scripts/equity/gapfader_slope30.py` (OLS of ln vwap over the 09:30–10:00 1s bars, bp/min; 22 s for 15,302 gap-ups).
FlushFaderV2's machinery (logit p, log W, log L), every term continuous and standardised on the fit set: ln volat, ln(1 +
trades), ln volume / activity persistence, the slope, the open → 10:00 return, ln gap, ln rvol_pm, ln dv20. Net 0.7c. Half
holdouts: fit 2016–20 (1,407 trades) → apply 2021–26 (4,515), and the mirror.

| model | sized PF−1, fwd / mirror (mean) | top third by prediction: net PF fwd / mirror |
|---|---|---|
| flat | −0.075 / 0.017 (−0.029) | 0.92 / 1.02 |
| volatility | −0.003 / 0.344 (**0.170**) | 1.04 / **0.78** |
| + trades | 0.007 / 0.085 (0.046) | 1.08 / 0.93 |
| + volume / activity persistence | 0.022 / 0.014 (0.018) | 1.11 / 1.17 |
| + slope, ret30 | 0.035 / −0.047 (−0.006) | 1.14 / 1.18 |
| + gap, rvol_pm, dv20 (all) | 0.050 / 0.011 (0.031) | 1.37 / 1.00 |
| slope alone | 0.031 / −0.005 (0.013) | 1.04 / **0.77** |
| all but the slope terms | 0.066 / 0.093 (0.080) | 1.21 / 0.89 |

- **No model is stable across both holdouts**; the simple rule (calm + activity fading, GF-30: 1.58 / 1.51) is better.
- **Why: the effects are THRESHOLDS, not log-linear.** The full fit per SD of ln volat: odds ×0.79, W ×2.89, L ×2.17, so
  λ = L/W ×0.75 and the model's PF−1 RISES slightly with volatility. The buckets say the reverse (calm 1.22–1.47, wild
  0.62–0.84): a few huge wins on wild tapes inflate W, and a line in ln volat cannot express "fine below 40 bp,
  collapsing above 80". (FlushFader's volatility was the opposite case: a smooth power law, V2-14.)
- **The slope adds nothing**: alone 0.77 on one holdout; it restates ret30 (ρ 0.69) and the volume persistence (0.61).
- ⏭ The next model: volatility as BANDS or a hinge at ~40 bp; winsorised returns for the W fit; then the persistence
  terms. The trade stays an APPETIZER candidate (user): calm tape + fading activity, net PF ~1.5.

## GF-32 — the swing rule on GAP-DOWNS that held their open: NO edge (2026-10-19; user: "would gap-downs that hold the open be positive as well?")

`scripts/equity/gapfader_gapdown_swing.py` → `data/equity/gapfader/gapdown_swing.md`; the gap-down tape cached in
`data/equity/gapfader/gapdown_tape.parquet` (131,358 gap-downs ≤ −4 %, all premarket volumes; GF-10/11's definitions; 63 s).
Held the open at 10:00 (the last vwap before 10:00 ≥ the open), 10:00 → close, net 0.7c; the gap-up rule's cuts
unchanged (calm < 40 bp, activity fading < 0.82). 70,814 held gap-downs.

| held gap-downs | n / yr | net PF | 2016–20 / 2021–26 | years < 1 |
|---|---|---|---|---|
| all | 6,438 | 0.85 | 0.61 / 1.01 | 7/11 |
| calm | 3,414 | 0.98 | 0.73 / 1.18 | 5/11 |
| **calm · activity fading** | 1,298 | **0.99** | 0.90 / 1.05 | 6/11 |
| wild (≥ 80 bp) | 1,036 | **0.70** | 0.45 / 0.83 | **11/11** |

By rvol_pm (calm · fading): < 0.02 0.97 · 0.02–0.2 1.05 (7/11 losing years) · 0.2–1 0.85 · ≥ 1 0.86. By gap: −4…−6 % 1.05
· −6…−10 % 0.94 · −10…−20 % 0.82 · ≤ −20 % 0.98.

**Like for like with the gap-up sample (rvol_pm ≥ 0.2; user: "were you testing on high premarket volume?")** — worse:
all 3,660 held: net PF 0.81 (9/11 losing years) · calm 0.89 · **calm · fading 0.85** (760; 1.07 / 0.74) · wild 0.72.
Consistent with GF-4: heavy-premarket gap-downs CONTINUE (their short had PF 1.15–1.80), and holding the open until
10:00 does not change that. (59 % of the held gap-downs are weak-premarket, rvol_pm < 0.02.)

- **The rule does not carry over.** Volatility still SORTS (wild tapes lose in all 11 years), but only as a loser filter:
  the calm cells reach break-even, not an edge.
- Reading: the gap-down's edge is spent by 10:00. GF-12/13's trade buys the cross and sells by 10:00 (to the close PF
  1.02), so a gap-down still above its open at 10:00 has already reverted. A gap-up holding quietly is the market
  ACCEPTING the new price, and it continues. **The calm-tape swing is a gap-UP trade only**: the appetizer beside the
  gap-down open trade, not its mirror.

### GF-33 — the gap-up when the open FAILS (2026-10-20; user: "maybe the hold doesn't matter")

The user's hypothesis was that a gap-up fades in the first 30 min and then trends up, so a long from 10:00 (or the open) to
the close might pay whether or not the open held. Tested on GF-10's sample: gap-up ≥ 4 %, rvol_pm ≥ 0.2, headline
universe, 15,298 trades. Net = 0.7c / share. Script: `scripts/equity/gapfader_gapup_failed.py` → `data/equity/gapfader/gapup_failed.md`.

10:00 → close (tradeable):

| cell | n / yr | median % | net PF | net 2016–20 / 2021–26 | years < 1 |
|---|---|---|---|---|---|
| held · calm (GF-11) | 145 | +0.11 | **1.32** | 1.61 / 1.20 | 2/11 |
| held · calm · fading (GF-30) | 47 | +0.09 | **1.56** | 1.54 / 1.57 | 3/11 |
| **failed · calm** | 215 | −0.01 | **1.07** | 1.27 / 0.98 | 5/11 |
| failed · calm · fading | 102 | −0.07 | 1.06 | 1.13 / 1.02 | 6/11 |
| failed · not calm | 637 | −1.99 | 0.76 | 0.52 / 0.84 | 11/11 |
| failed · wild (≥ 80 bp) | 275 | −4.33 | 0.68 | 0.42 / 0.76 | 11/11 |

Failed · calm by year (net PF): 2016 0.39 · 2017 1.23 · 2018 1.31 · 2019 0.98 · 2020 1.60 · 2021 1.05 · 2022 0.85 ·
2023 1.16 · 2024 1.51 · 2025 0.65 · 2026 0.95.

Pockets inside failed · calm, all thin and in-sample:

| pocket | n | net PF | years < 1 |
|---|---|---|---|
| rvol_pm ≥ 5 | 148 | 1.53 | 2/11 |
| gap 6–10 % | 743 | 1.23 | 4/11 |
| 0–2 % below the open at 10:00 | 1,237 | 1.11 | 4/11 |

The pockets that go the other way:

| pocket | net PF |
|---|---|
| gap 4–6 % | 0.77 |
| rvol_pm 1–5 | 0.84 |
| 5–10 % below the open | 0.95 |

From the open (⚠ the split by 10:00's tape is NOT tradeable; it only describes the path):

| cell | net PF |
|---|---|
| all gap-ups, open → close | 0.74 (11/11 losing years) |
| calm days | 0.80 |
| calm · held | 4.99 |
| calm · failed | 0.27 |

**Verdict: the hypothesis fails. The hold matters.**
- A calm tape alone doesn't make the long work: failed · calm is about breakeven, 1.07 with 5/11 losing years, against
  held · calm's 1.32.
- The calm + fading rule doesn't carry over to failed opens (1.06).
- Buying at the open loses even on the days that turn out calm (0.80). The first 30 min's fade is real, and it's not
  "played out".
- A calm day is only a good long once the open has held. The swing stays as GF-30: held · calm · fading.

### GF-34 — the 09:30–10:00 volume profile, and held at 10:00 → failed at 10:30 (2026-10-20, user)

Same sample as GF-33: gap-up ≥ 4 %, rvol_pm ≥ 0.2, out at the close, net 0.7c / share. Script:
`scripts/equity/gapfader_profile30.py` → `data/equity/gapfader/profile30.md`, with the cache `profile30.parquet`.

**(A) Where 10:00 sits in the first 30 min's volume profile.** `prof_pct` = the share of 09:30–10:00 volume traded below
the 10:00 price. The control is the plain range position (ρ 0.93 with it).

| prof_pct band at 10:00 | all | calm | not calm |
|---|---|---|---|
| 0.00–0.10 (a breakdown) | 0.74 | 1.24 | 0.71 |
| 0.10–0.25 | 0.84 | 1.09 | 0.82 |
| 0.25–0.50 | 0.77 | 1.10 | 0.75 |
| 0.50–0.75 | 0.97 | 1.17 | 0.95 |
| 0.75–0.90 | 0.91 | 1.21 | 0.89 |
| 0.90–1.00 (a breakout) | 1.01 | 1.15 | 1.00 |

- **Breakouts are only less bad.** On all and not-calm tapes the top of the profile is breakeven (1.00–1.05) and the
  bottom loses (0.71–0.74).
- On a calm tape the profile is flat (1.09–1.24): it adds nothing beyond "calm".
- The range position tells the same story.
- Inside calm · held, being at the TOP of the profile is the weakest band (1.21). The middle bands are the best: 1.61 at
  0.25–0.50 and 1.41 at 0.50–0.75. That is against the ORB reading.
- Inside calm · failed, only the deepest band holds up (0–0.25: 1.16). Every other band is about 0.95.

**(B) Held at 10:00, then the open checked again at 10:30; bought at 10:30.**

| calm (09:30–10:00) | n / yr | median % | net PF | net 2016–20 / 2021–26 | years < 1 |
|---|---|---|---|---|---|
| held 10:00 · held 10:30 | 119 | +0.18 | **1.38** | 1.51 / 1.32 | 2/11 |
| **held 10:00 · FAILED 10:30** | 27 | +0.03 | **1.67** (clip 1.78 = raw) | 1.82 / 1.62 | **0/11** |
| failed 10:00 · reclaimed 10:30 | 28 | +0.10 | 1.30 | 1.15 / 1.36 | 3/11 |
| failed 10:00 · failed 10:30 | 187 | +0.02 | 1.18 | 1.45 / 1.07 | 5/11 |

- The held-then-failed cell's yearly net PF is 1.04–2.43, every year above 1.
- It is a **dip below the open after a calm hold**: median 0.67 % below the open at 10:30, p90 2.6 %.
- Without the calm filter the same cell is tail-driven: 1.27 raw, 0.96 clipped.
- Bought at 10:00 instead, those days lose: calm · held 10:00 · failed 10:30 is 0.49, losing in 11/11 years. The 10:00 → 10:30
  drop is the loss, and the recovery after 10:30 is the gain.

⇒ **Delaying the calm swing's entry to 10:30 helps:**

| trade | buy at 10:00 | buy at 10:30 |
|---|---|---|
| calm · held | 1.32 (2/11 losing) | **1.44** (1/11 losing) |
| calm · held · fading | 1.56 (3/11 losing) | **1.70** (1/11 losing) |

The calm and fading tests are still measured at 10:00.

The cells were found by splitting the same sample. A holdout and a time control (10:15 / 10:45) are needed before the
10:30 entry is called a feature.

### GF-35 — the VWAP instead of the open, and the volume-weighted z-score (2026-10-20, user)

Same sample as GF-33/34. VWAP = the RTH VWAP from 09:30 (the 1s bars' volume at their vwaps). z = (price − VWAP) / sd, with
sd = sqrt(Σ vol·(v − VWAP)² / Σ vol), where the volume is the count. At 10:00 the window is 09:30–10:00; at 10:30 it is
09:30–10:30. Script: `scripts/equity/gapfader_vwap_z.py` → `data/equity/gapfader/vwap_z.md`, with the cache `vwap_z.parquet`.
At 10:00 the price is above the VWAP for 35 % of trades and above the open for 39 %; the two agree 82 % of the time.
Median z30 is −0.53 (p10 −1.66, p90 +1.24).

**The open is the better reference.** 10:00 → close, calm:

| | above | below |
|---|---|---|
| the open | **1.32** (2/11 losing) | 1.07 (5/11) |
| the VWAP | 1.22 (2/11) | 1.11 (5/11) |
| calm · fading, the open | **1.56** | 1.06 |
| calm · fading, the VWAP | 1.45 | 1.08 |

The two references crossed, calm, 10:00 → close:

| cell | n / yr | net PF | net 2016–20 / 2021–26 | losing years |
|---|---|---|---|---|
| above the open · above the VWAP | 116 | 1.28 | 1.57 / 1.15 | 3/11 |
| **above the open · BELOW the VWAP** | 29 | **1.48** | 1.82 / 1.38 | 2/11 |
| below the open · above the VWAP | 38 | 1.08 | 1.17 / 1.05 | 3/11 |
| below the open · below the VWAP | 178 | 1.06 | 1.29 / 0.97 | 6/11 |

**Held the open, but pulled back under the VWAP** is the best cell. It's the same mechanism as GF-34 (B): a dip inside a day that held.

At 10:30, bought at 10:30, calm: held at 10:00 → below at 10:30 is **1.67** with the open as reference (0/11 losing years),
against 1.45 with the VWAP (2/11). The open stays the better reference.

**The z-score has no clean gradient.** 10:00 → close, net PF by band:

| z band at 10:00 | < −2 | −2…−1 | −1…−0.5 | −0.5…0 | 0…0.5 | 0.5…1 | 1…2 | ≥ 2 |
|---|---|---|---|---|---|---|---|---|
| not calm | 0.73 | 0.70 | 0.80 | 0.86 | 0.86 | 0.95 | 1.02 | 0.80 |
| calm | 1.77 (n 157) | 1.08 | 1.16 | 0.94 | 1.21 | 1.41 | 1.09 | 1.40 (n 125) |

| z band at 10:30, calm, bought 10:30 | < −2 | −2…−1 | −1…−0.5 | −0.5…0 | 0…0.5 | 0.5…1 | 1…2 | ≥ 2 |
|---|---|---|---|---|---|---|---|---|
| net PF | 1.64 | 1.31 | 1.07 | 1.26 | 0.97 | 1.33 | 1.58 | 1.94 (n 119) |

- Not calm: the further below the VWAP, the worse, but no band is positive. Above z 2 it is overextended (0.80).
- Calm: a U-shape. Both extremes are good, but they are thin (n 120–160, 2–4/11 losing years) and the middle is noise. That
  is what split bands look like when the base cell (calm) is positive and the bands are small.
- Inside calm · held at 10:00 the 10:30 bands have n 42–378 and jump around (1.13–2.18): too thin to read.

**Verdict:** keep the open as the reference. The z-score adds no monotone grading on top of calm + held. The one consistent
mechanism across GF-34 and GF-35 is **buying the dip in a calm gap-up that held its open**: below the VWAP at 10:00, or below
the open at 10:30.

### GF-36 — held the open at 09:45 AND 10:00 vs at 10:00 alone (2026-10-20, user)

Same sample. px_15 = the last 1s vwap before 09:45 (cache `px15.parquet`). Script: `scripts/equity/gapfader_hold945.py` →
`data/equity/gapfader/hold945.md`. **80 % of the 10:00 holders also held at 09:45** (calm too), so the extra check can only
move a fifth of the trades.

| 10:00 → close, net PF (losing years) | held 10:00 | held both | failed 09:45 · held 10:00 | held 09:45 · failed 10:00 |
|---|---|---|---|---|
| all | 0.94 (7/11) | 0.86 (8/11) | 1.31 (4/11; clip 0.97, tail-driven) | 0.74 (9/11) |
| calm | 1.32 (2/11) | **1.33** (2/11) | 1.30 (4/11; 2.18 / 0.98 by half) | 1.13 (5/11) |
| calm · fading | 1.56 (3/11) | **1.58** (4/11) | 1.49 (n 89) | 1.03 |

Bought at 10:30 instead, calm: held 10:00 1.44 · held both 1.39 · reclaimed 1.61 · held 09:45 → failed 10:00 1.44.

**Verdict: no gain.** Holding at 09:45 as well changes nothing on a calm tape: 1.33 vs 1.32, and 1.58 vs 1.56 with fading.
The ones that failed at 09:45 and reclaimed the open by 10:00 are as good in 2016–20, but weaker since 2021 (0.98, with 2022–25
all below 1). The single 10:00 check stays.

### GF-37 — held at 10:00, bought at the next 30-minute low (2026-10-20, user)

Same sample, held at 10:00. The trigger is the first 1s bar after 10:00 (before 15:30) whose vwap is below either (a) the
previous 1,800 s' lowest vwap (a rolling 30-min low) or (b) the 09:30–10:00 low (the opening-range low). Entry = the next
1s bar's vwap; out at the close. Script: `scripts/equity/gapfader_dip30.py` → `data/equity/gapfader/dip30.md`, with the cache
`dip30.parquet`.

| calm · held, net PF (losing years) | trades / yr | net PF |
|---|---|---|
| bought at 10:00 | 145 | 1.32 (2/11) |
| bought at 10:30 | 145 | **1.44** (1/11) |
| (a) rolling 30-min low (fires on 100 %, median 10:37) | 145 | 1.37 (1/11) |
| (b) below the opening-range low (fires on 34 %, median 10:50) | 50 | **1.54** (2/11) |
| (b)'s days bought at 10:00 | 50 | 0.23 (11/11) |
| (b)'s non-trigger days bought at 10:00 | 95 | 4.95 (0/11) |

With calm · fading: 10:00 1.56 · 10:30 1.70 · (a) 1.55 · (b) 1.60 (19 / yr, 5/11 losing years).

- **(a) is just a delay.** A rolling 30-min low almost always prints within minutes after 10:00. It does no better than
  buying at 10:30.
- **(b) is a selection, not a better entry.** It buys only the third of the days that break the opening-range low (median
  2.2 % below the 10:00 price; p10 −5.2 %), and those days lose if bought at 10:00 (0.23). It skips the two thirds that never
  look back, which are the big winners (4.95).
- Per trade it's better (mean +0.51 % vs +0.37 %), but the total is smaller. With \$1 per trade, the sum of net % is:

  | entry | total |
  |---|---|
  | 10:00 | 597 |
  | 10:30 | 693 |
  | (b) alone | 279 |
  | **10:00 + a second unit at (b)** | **875** |

- Without the calm filter, (b) depends on a few big winners: 1.20 raw, 0.99 clipped.
- (b) by trigger time: 10:00–10:30 1.51 · 10:30–11:30 2.37 (n 157) · 11:30–13:30 0.98 · 13:30–15:30 0.86. Late breaks of the
  low don't recover by the close.

⇒ **The opening-range low works as an ADD, not as a replacement:** buy at 10:00 (or 10:30), and add on a break of the
09:30–10:00 low before ~11:30. That is a scale-in in a calm, held gap-up. It still needs a holdout.

### GF-38 — the calm gap-up swing at every premarket volume (2026-10-20, user)

All gap-ups ≥ 4 % (153,513), headline universe, held at 10:00. One pass for everything, cached in `swing_allpm.parquet`.
Script: `scripts/equity/gapfader_swing_allpm.py` → `data/equity/gapfader/swing_allpm.md`. **Control:** the rvol_pm ≥ 0.2 rows
reproduce GF-30 / 34 / 37 exactly (1.32 / 1.44 / 1.54 / 1.56 / 1.70).

| net PF (losing years) | rvol_pm < 0.02 | 0.02–0.05 | 0.05–0.2 | **≥ 0.2** |
|---|---|---|---|---|
| held gap-ups / yr | 3,104 | 1,003 | 941 | 538 |
| calm share of held | 69 % | 65 % | 51 % | 27 % |
| calm · bought 10:00 | 0.98 (4/11) | 1.09 (3/11) | 1.13 (2/11) | **1.32** (2/11) |
| calm · bought 10:30 | 1.09 (4/11; 2021–26 0.88) | 1.11 (4/11) | 1.14 (5/11) | **1.44** (1/11) |
| calm · at the OR-low break | 1.06 (6/11) | 1.15 (2/11) | 1.06 (5/11) | **1.54** (2/11) |
| calm · fading · bought 10:00 | 0.98 (7/11) | 1.00 (4/11) | 1.05 (7/11) | **1.56** (3/11) |
| calm · fading · bought 10:30 | 1.04 (8/11) | 0.99 (8/11) | 1.07 (5/11) | **1.70** (1/11) |

- **The edge does NOT carry below rvol_pm 0.2.**
  - Below 0.02 it is gone: 0.98 at 10:00. The 1.09 at 10:30 comes from 2016 and 2020, with 2021–26 at 0.88 and 2025 at 0.47.
  - At 0.02–0.2 it is thin and positive: 1.09–1.14, 2021–26 1.04–1.06.
- **The grade is premarket volume:** calm · 10:00 rises with it: 0.98 → 1.09 → 1.13 → 1.32. GF-26 already found the same
  ordering for the open trade.
- The refinements found on rvol_pm ≥ 0.2 do not transfer: activity fading, the 10:30 delay and the OR-low entry each add
  0–0.04 below 0.2. They are features of the heavy-premarket gap-up only.
- ⚠ 2020 has 7,314 calm trades below rvol_pm 0.02 (other years 400–3,400). This is not a data gap: in March–June 2020 there
  were 4.5–8.3k gap-ups ≥ 4 % a month, during the COVID market-wide gaps, when a stock's own premarket volume is small
  relative to the move.

### GF-39 — the calm gap-up swing by 09:30–10:00 relative volume (2026-10-20, user)

rvol30 = volume 09:30–10:00 / avgvol20_prior (the census's `rvol_30m`, checked by recomputation). Sample: GF-38's held
gap-ups, every rvol_pm (65,449). Script: `scripts/equity/gapfader_rvol30.py` → `data/equity/gapfader/rvol30.md`.

Correlations: ρ(rvol30, rvol_pm) = 0.66; ρ(rvol30, activity persistence) = −0.07, so heavy volume and fading activity
coexist freely, as the user suspected; ρ(rvol30, volat_clk) = 0.17.

| calm, 10:00 → close, net PF | rvol30 < 0.1 | 0.1–0.2 | 0.2–0.5 | 0.5–1 | **≥ 1** |
|---|---|---|---|---|---|
| calm | 1.04 | 1.00 | 1.02 | 1.07 | **1.29** (1/11 losing) |
| calm · fading | 1.21 | 0.94 | 0.94 | 1.04 | **1.43** (1/11) |
| calm · not fading | 1.00 | 1.02 | 1.05 | 1.09 | 1.23 (1/11) |

**Only rvol30 ≥ 1 matters.** That's a first half hour that traded a whole average day's volume. Crossed with the premarket
(calm, rvol30 ≥ 1):

| rvol_pm | all: n / yr, 10:00 / 10:30, losing years | fading: n / yr, 10:00 / 10:30, losing years |
|---|---|---|
| < 0.02 | 33 / yr, 1.03 / 1.11, 6/11 | 13 / yr, 0.81 / 0.88 |
| 0.02–0.2 | **132 / yr, 1.24 / 1.22, 1/11** | 42 / yr, 1.38 / 1.32, 3/11 |
| ≥ 0.2 | **102 / yr, 1.53 / 1.55, 2/11** | **31 / yr, 1.91 / 1.97, 2/11** |

- **Inside the heavy-premarket cell, rvol30 is the grade.** Calm · held · rvol_pm ≥ 0.2 (1.32 overall) splits into rvol30 ≥ 1 at
  1.53 (1,120 trades) and rvol30 0.5–1 at 1.02 (328). Below 0.5 there are almost none.
- **rvol30 ≥ 1 opens the 0.02–0.2 premarket band:** 1.24 with 1/11 losing years, 132 / yr. Without it that band is 1.09–1.13.
- **Below rvol_pm 0.02 nothing works,** even at rvol30 ≥ 1.
- Fading adds on top: 1.43 vs 1.23 at rvol30 ≥ 1, and 1.91 inside rvol_pm ≥ 0.2.

⇒ The candidate swing book: **calm · held · rvol30 ≥ 1 · rvol_pm ≥ 0.02**, about 234 / yr. Its grades are rvol_pm, then
fading. Same-sample caveat: the rvol30 ≥ 1 cut and the bands were read off this table; a holdout is needed.

### GF-40 — rvol30 on the non-calm gap-up tape, and on gap-downs (2026-10-20, user)

LONG, 10:00 → close, net 0.7c, every rvol_pm. Script: `scripts/equity/gapfader_rvol30_more.py` → `data/equity/gapfader/rvol30_more.md`
(GF-38's and GF-32's caches). Net PF [losing years]:

| gap-ups, held at 10:00 | rvol30 < 0.2 | 0.2–0.5 | 0.5–1 | 1–2 | ≥ 2 |
|---|---|---|---|---|---|
| calm < 40 bp | 1.01 [3] | 1.02 [6] | 1.07 [5] | 1.21 [3] | **1.61 [0/11]** (867) |
| 40–80 bp | 1.09 [7] | 1.01 [5] | 1.11 [3] | **1.20 [2]** (2,325) | 1.16 [4] |
| wild ≥ 80 bp | 0.94 [8] | 1.10, clip 0.80 [4] | 0.88 [8] | 0.89 [5] | **0.72, clip 0.52 [11/11]** |
| failed · calm | 1.03 [7] | 0.97 [6] | 0.92 [10] | 1.09 [5] | 1.14 [6] |

| gap-downs, long | rvol30 < 0.2 | 0.2–0.5 | 0.5–1 | 1–2 | ≥ 2 |
|---|---|---|---|---|---|
| held · calm | 0.90 [4] | 1.19 [4] | 0.90 [8] | 0.90 [7] | 1.14 [4] |
| held · 40–80 bp | 0.74 [7] | 1.03 [4] | 0.95 [6] | 0.91 [8] | 0.82 [7] |
| held · wild | 0.72 [7] | 0.72 [9] | 0.63 [10] | 0.41 [10] | 0.81 [8] |
| failed · calm | 0.76 [7] | 1.00 [5] | 0.83 [10] | **0.74 [11/11]** | 0.66 [9] |
| failed · 40–80 bp | 0.73 [4] | 1.03 [7] | 0.90 [6] | **0.72 [11/11]** | 0.80 [9] |

**Heavy first-half-hour volume is a long signal only on a calm tape.**
- On a wild gap-up tape it is the worst cell there is: rvol30 ≥ 2 gives 0.72, losing in all 11 years, tail-driven (clip 0.52).
- The middle tape (40–80 bp) gets a small lift at rvol30 1–2: 1.20 with 2/11 losing years.
- The strongest single cell is **calm · held · rvol30 ≥ 2: 1.61, 0/11 losing years, about 79 / yr, at any premarket volume**.
- **Gap-downs: no long swing at any rvol30.** A gap-down that failed its open on heavy volume keeps falling to the close
  (long 0.66–0.74, failed · rvol30 1–2 losing in all 11 years). That would be the SHORT side, which is parked under the
  longs-only ruling (2026-10-16). GF-32 already found the gap-down long edge spent by 10:00.

GF-40 restricted to **rvol_pm ≥ 0.2** (computed inline from the same script's `load` / `grid`). Below rvol30 0.5 the cells
are tiny: a heavy premarket nearly always comes with a heavy first half hour.

| gap-ups, held at 10:00, net PF [n, losing years] | rvol30 0.5–1 | 1–2 | ≥ 2 |
|---|---|---|---|
| calm | 1.02 [328, 5/11] | 1.32 [509, 2/11] | **1.84** [611, 2/11] |
| 40–80 bp | 1.29, clip 1.01 [418] | **1.30** [655, 2/11] | 1.18 [783, 4/11] |
| wild | 0.95 | 0.88 | 0.74, clip 0.52 [1,391, 11/11] |

Gap-downs at rvol_pm ≥ 0.2 show no positive long cell with ≥ 400 trades (0.49–1.18).

### GF-41 — gap-downs that FAILED the open at 10:00 as SHORTS (2026-10-20, user)

SHORT at the first 1s vwap at/after 10:00, cover at the close. Net = 0.7c / share, **no borrow or locate fee**. Every rvol_pm,
58,561 failed gap-downs ≤ −4 %. Script: `scripts/equity/gapfader_gapdown_short.py` → `data/equity/gapfader/gapdown_short.md`.

| short net PF [losing years] | rvol30 < 0.2 | 0.2–0.5 | 0.5–1 | **1–2** | **≥ 2** |
|---|---|---|---|---|---|
| calm < 40 bp | 1.12 [7] | 0.89 [7] | 1.12 [1] | **1.28 [0/11]** (2,114) | **1.41 [2]** (854) |
| 40–80 bp | 1.10 [7] | 0.84 [6] | 1.00 [5] | **1.26 [0/11]** (1,660) | 1.17 [3] |
| wild ≥ 80 bp | 1.04 [6] | 0.93 [4] | 1.06 [3] | **1.35 [1]** (529) | 1.28 [3] |
| rvol_pm ≥ 0.2 · not calm | 0.65 | 0.72 | 0.93 | **1.46 [0/11]** (685) | 1.17 [4] |

**Heavy first-half-hour volume (rvol30 ≥ 1) turns a failed gap-down into a short on every tape.**
- None of these depend on a few big winners: the +50 % clip leaves them unchanged.
- Below rvol30 1 it is noise (0.84–1.12, 5–7 losing years).
- All failed gap-downs together: 1.08, which has decayed (1.48 in 2016–20, 0.91 in 2021–26).

**Failed · not calm · rvol30 ≥ 1:** 3,440 trades, 313 / yr, net **1.27**, 1/11 losing years (2023 0.86), 1.41 / 1.20 by half.
Median short +0.79 %, mean net +0.86 %.

| split | net PF [losing years] |
|---|---|
| rvol_pm < 0.02 | 1.04 |
| rvol_pm 0.02–0.2 | **1.33 [0]** |
| rvol_pm 0.2–1 | 1.23 [1] |
| rvol_pm ≥ 1 | 1.43 [3] |
| gap ≤ −20 % | **1.38 [1]** |
| gap −4 … −20 % | 1.13–1.30 |
| price \$1–3 | **1.68** |
| price \$3–10 | 1.33 |
| price \$10–30 | 0.98 |
| price ≥ \$30 | 1.04 |
| dv20 \$1–5M | **1.46 [0]** |
| dv20 \$5–25M | 1.26 |
| dv20 ≥ \$25M | 0.92 |
| ≥ 10 % below the prior close at 10:00 (95 % of the cell) | 1.28 |
| < 10 % below | 0.90 |

⚠ **The edge sits exactly where shorting is hardest.**
- It lives in cheap (under \$10), thin (dv20 under \$25M), deeply gapped names: the hard-to-borrow end. The locate fee per share
  there can be a large fraction of a +0.86 % mean.
- 95 % are under the **SSR uptick rule** (down ≥ 10 % from the prior close). The short must rest above the NBB, so it has to
  be a maker entry. That is our style anyway, but the fill rate is unknown.
- This sits under the longs-only ruling (2026-10-16, borrow failures). Before it can be revived we need: a locate-cost tally
  on these names (the Oms journals log locate quotes), a maker short-entry fill model under SSR, and a holdout.

### GF-42 — the gap-up long swing (calm · held at 10:00 · rvol30 ≥ 1) by segment (2026-10-20, user)

Base: 2,964 trades, 269 / yr, net **1.29** at 10:00 (1/11 losing years) and 1.31 at 10:30 (0/11). Every rvol_pm. Script:
`scripts/equity/gapfader_swing_segments.py` → `data/equity/gapfader/swing_segments.md`. Net PF at 10:00 [losing years]:

| grade | bands → |
|---|---|
| rvol_pm | < 0.02 1.03 [5] · 0.02–0.2 1.24 [1] · 0.2–1 1.41 [3] · **1–5 2.54** [2] (22 / yr) · ≥ 5 1.43 (4.19 → 0.82 by half) |
| rvol30 | 1–2 1.21 [3] · 2–5 **1.52** [1] · ≥ 5 **2.36** [1] (18 / yr): monotone |
| gap | 4–6 % 1.11 [5] · **6–10 % 1.49** [1] · 10–20 % 1.24 [2] · 20–40 % 1.42 [4] · ≥ 40 % 1.06 (5.54 → 0.49, decayed) |
| price | \$1–3 1.62 (n 74) · \$3–10 1.27 · \$10–30 1.38 · \$30–100 1.30 · **≥ \$100 1.07** [4] |
| dv20 | **\$1–5M 1.64** [1] · \$5–25M 1.21 · \$25–100M 1.03 [6] · ≥ \$100M 1.37: U-shaped |
| fading | 1.43 [1] vs 1.23 [1] |

Two-way with rvol_pm (< 0.2 / ≥ 0.2):

| | rvol_pm < 0.2 | rvol_pm ≥ 0.2 |
|---|---|---|
| dv20 \$1–5M | 1.45 | **2.20 [0/11]** (274) |
| dv20 \$25–100M | 0.99 | 1.14 |
| gap 6–10 % | 1.39 | **1.84** |
| gap 4–6 % | 0.95 | 1.76 |
| price \$3–10 | 1.07 | 1.71 |
| price ≥ \$100 | 0.98 | 1.37 |

**Reading:** the clean graders are **rvol30** (monotone), **rvol_pm** (monotone up to 5) and **fading**. dv20 is U-shaped:
thin names are best and \$25–100M is dead. Gap and price are noisy, except that ≥ 40 % gaps and ≥ \$100 stocks are weak.

Narrowing to the best cells reaches PF 2+ (dv20 \$1–5M · rvol_pm ≥ 0.2: 2.20, 0/11), but on 25–30 trades a year, and every cut
was read off this table. ⇒ The next step is a **PF−1 sizing model** (FlushFaderV2's method: logit p, log W, log L) on the base
cell, with ln rvol30, ln rvol_pm, fading, the dv20 shape and a gap term, scored on the two half holdouts. That turns these
graders into position size without hard cuts.

### GF-43 — below the \$1M dv20 floor (2026-10-20, user)

The census starts at dv20 \$250k, so this band is \$0.25–1M: 46,020 gap-ups, with the tape built as in GF-38 (cache
`swing_sub1m.parquet`). Script: `scripts/equity/gapfader_swing_sub1m.py` → `data/equity/gapfader/swing_sub1m.md`.

| held at 10:00, net PF 10:00 [n, losing years] | dv20 \$0.25–0.5M | \$0.5–1M | \$1–5M (GF-42) |
|---|---|---|---|
| calm | 0.97 [649, 6] | 1.19 [1,054, 3] | 1.09 [6,346, 4] |
| not calm | 0.83 [5,510, **11/11**] | 0.87 [5,338, **11/11**] | 1.03 [11,584, 7] |
| **calm · rvol30 ≥ 1** | **1.52** [160, 4] (raw 1.72) | **1.43** [206, 3] | **1.64** [693, 1] |
| calm · rvol30 ≥ 2 | 2.15 [83, 2] | 1.67 [95, 3] | 1.54 [254, 3] |
| calm · rvol30 ≥ 1 · rvol_pm ≥ 0.2 | 1.75 [92, 3] | 1.37 [111, 5] | **2.20** [274, 0] |
| not calm · rvol30 ≥ 1 | **0.70** [1,508, 10/11] | **0.74** [1,486, 10/11] | 0.98 [2,913, 6] |

- **The calm · rvol30 ≥ 1 rule holds below \$1M** (1.43–1.52), but there are only ~34 trades / yr, with 3–4 losing years.
  Fees take a visible share: \$0.25–0.5M is 1.72 raw vs 1.52 net, with median price \$7.69.
- The year table (net PF): 2016 5.43 (8 trades) · 2017 1.11 · 2018 0.72 · 2019 2.94 · 2020 1.13 · 2021 1.11 · 2022 2.94 ·
  2023 1.02 · 2024 2.15 · 2025 1.50 · 2026 1.42.
- Fading and rvol_pm, the graders that worked from \$1M up, are noise here (n 59–111).
- **Thin and not calm is the worst place to be long:** 0.70–0.74, losing in 10–11 of 11 years.
- ⚠ Our net PF charges only the 0.7c commission; the spread is not modelled, and it is widest exactly in these names.
  Median 09:30–10:00 dollar volume is \$1.3M, so capacity is fine for a small account, but a maker fill model is needed
  before this band is trusted.

⇒ Extend the swing's universe to dv20 ≥ \$500k at most, and only under calm · rvol30 ≥ 1. The \$1–5M band stays the core.

### GF-44 — dv20 \$1–5M · calm · held · rvol30 ≥ 1, by gap and price, with fading (2026-10-20, user)

693 trades, 63 / yr, net 1.64 (1/11 losing years). Fading 1.76 vs not fading 1.52. Script:
`scripts/equity/gapfader_dv15_breakdown.py` → `data/equity/gapfader/dv15_breakdown.md`. Net PF 10:00 [n, losing years]:

| | all | fading | not fading |
|---|---|---|---|
| gap 4–6 % | 1.23 [209, 4] (0.85 in 2016–20) | 1.47 | 1.00 |
| gap 6–10 % | **1.85** [232, 1] | 1.73 | 2.00 |
| gap 10–20 % | **1.70** [159, 2] | 2.34 | 1.23 |
| gap 20–40 % | 5.38 [63, 4] (7.98 → 2.71) | 2.24 [20] | 8.20 [43] |
| price \$1–3 | 1.50 [61, 5] | 0.66 | 3.76 |
| price \$3–10 | 1.38 [230, 2] (0.88 → 2.01) | **1.93** | **0.99** |
| **price \$10–30** | **2.03 [299, 0/11]** | 2.02 | 2.04 |
| price ≥ \$30 | 1.58 [103, 5] | 1.77 | 1.34 |

Gap × price, all: the **\$10–30 column is positive at every gap** (4–6 % 1.80 · 6–10 % 1.83 · 10–20 % 1.93 · 20–40 % 7.09,
n 31). 4–6 % gaps on stocks under \$10 are about breakeven (0.96–1.01).

**Reading:**
- The one segment that holds across the other splits is **price \$10–30**: 2.03 with 0/11 losing years, about 27 / yr. It is
  the same at every gap, and it doesn't care about fading (2.02 vs 2.04).
- Inside this band **fading is not a consistent grader**. It helps at \$3–10 (1.93 vs 0.99) and on 10–20 % gaps, but goes the
  other way at \$1–3 and on 6–10 % / 20–40 % gaps. The cells are 20–160 trades, i.e. noise. In the full base (GF-42) it was 1.43
  vs 1.23. Leave it to the sizing model, not a hard cut.
- 4–6 % gaps are the weak end (1.23, with 2016–20 at 0.85).
- ⚠ Every cell here is 2–27 trades a year, after about 30 splits of one sample. Read it as shape for the model, not as rules.

## GF-45 — THE SIZING MODEL for the weak-premarket gap-down long (2026-10-20, user)

`scripts/equity/gapfader_sizing_model.py` → `data/equity/gapfader/sizing_model.md` (cache `sizing_tape.parquet`).
FlushFaderV2's machinery: logit p, log W, log L by IRLS, PF−1 = p / ((1−p)·L/W) − 1.
- **The trade as designed:** a LOO in the cross; half sold at 50 % of the gap and half at 75 % (resting limits,
  trade-through) until 10:00; the rest at 10:00 (GF-21's maker exit); 0.40c.
- **Gates knowable at the decision:** gap ≤ −4 % · open ≥ \$1 · dv20 ≥ \$1M · no early close · not NYSE-listed (today's map)
  · **rvol28** < 0.02, where rvol28 = premarket volume 04:00–09:28 / avgvol20_prior. The census's rvol_pm ran to 09:30.
- **The open as the auction price plus noise:** |e| lognormal, median 0.10 %, p90 0.65 % (the 10-19 gap watch). A trade
  needs both the noisy and the true gap ≤ −4 %.
- **The noise is harmless:** the model with the true gap scores the same, 0.860 / 0.518 vs 0.856 / 0.519.
- **Size:** 50,564 trades, 4,597 / yr. Flat net PF 1.64: 2016–19 1.36 · 2020 1.53 · 2021–26 **1.76**, every year ≥ 1.24.

**⚠ dv20's grade FLIPPED between the regimes.** Flat net PF by period:

| | 2016–19 | 2020 | 2021–23 | 2024–26 |
|---|---|---|---|---|
| dv20 \$1–5M | 1.24 | 1.63 | 1.88 | **2.63** |
| dv20 ≥ \$100M | **2.76** | 1.85 | 1.54 | 1.19 |
| rvol28 < 0.001 | 1.79 | 1.77 | 2.58 | 2.83 |
| rvol28 0.01–0.02 | 1.01 | 1.38 | 1.33 | 1.37 |
| bars 0 | 2.17 | 2.30 | 2.63 | 3.13 |
| bars ≥ 30 | 1.46 | 1.54 | 1.49 | 1.30 |

- **rvol28 grades the same way in every period.** It is the one stable grade.
- **Bars:** 0 bars is best in every period.
- **dv20 went from liquid-is-best (2016–19) to thin-is-best (since 2021):** a smooth trend through the years, not noise.
  GF-24's monotone dv20 table was the recent regime plus NYSE.
- Gap and price grade weakly or not at all.

**Holdouts.** Sized PF−1 = weights clip(PF−1 / fit mean, 0.25, 4), mean 1. Fits exclude 2020.

| model | across regimes: fit 16–19 → 21–26 / the reverse | **inside the current regime: 21–23 → 24–26 / the reverse** | top / bottom third PF (current) |
|---|---|---|---|
| flat | 0.755 / 0.356 | 0.852 / 0.650 (mean 0.751) | — |
| dv20 | 0.585 / 0.305 (worse than flat: the flip) | 0.965 / 0.742 (0.853) | 2.57 / 1.37 |
| **dv20 + rvol (log + < 0.005 flag)** | 0.879 / 0.504 | **1.231 / 0.942 (1.086)** | **2.71–2.24 / 1.31–1.33** |
| + bars | 0.820 / 0.551 | 1.205 / 0.914 (1.059) | 2.42 / 1.45 |
| + bars + gap (log) | 0.856 / 0.519 | 1.206 / 0.855 (1.031) | |
| + bars + gap + price | 0.916 / 0.550 | 1.230 / 0.880 (1.055) | |
| no rvol (dv20 + bars + gap) | 0.737 / 0.395 | 1.059 / 0.748 (0.904) | |
| no dv20 (rvol + bars + gap) | 0.939 / 0.519 | 1.120 / 0.807 (0.964) | |
| gap alone | 0.745 / 0.342 | 0.829 / 0.620 (inverted: bottom third better) | 1.50 / 2.06 |

**Reading:**
- **The model is dv20 + rvol28.** In the current regime it lifts the sized PF−1 by **+45 %** over flat (1.086 vs 0.751), and
  the top third runs at PF 2.2–2.7 vs 1.3 for the bottom third.
- **rvol28 carries most of it.** It also works across regimes: the 2021–26 fit applied to 2016–19 gives 0.504 vs flat 0.356.
- **Bars add nothing once rvol is in.** The zero-bar cell is the rvol28 ≈ 0 cell.
- **The gap adds nothing.** Linear, log and sqrt all score the same; the gap alone is inverted.
- **Price adds nothing beyond dv20.**
- **The fit (2021–26, per SD):** dv20 odds × 0.83, λ × 0.96; rvol28 odds × 0.84, λ × 1.10. Thinner and quieter is better on
  both legs. Predicted PF−1 p10 / p50 / p90 0.22 / 0.74 / 1.71: 5 % fall under the 0.125 floor and 4 % go above 2.
- ⚠ **dv20 is a regime bet.** Watch it in the live journal. If thin names stop leading, refit or drop the term; rvol28
  alone still sizes correctly.

### GF-45b — the cutoff moved to 09:29 (rvol29, bars 08:29–09:29), and the bars as BUCKETS (2026-10-20, user)

Same script; `data/equity/gapfader/sizing_model.md` now holds the 09:29 run (cache `sizing_tape29.parquet`). 49,662 trades;
flat net PF 1.65 (2021–26 1.77). **Nothing changes:** within the current regime dv20 + rvol29 scores 1.105 sized PF−1 vs flat
0.765 (+44 %).

| current-regime holdouts (21–23 ↔ 24–26), sized PF−1 mean | 09:28 | **09:29** |
|---|---|---|
| dv20 + rvol (log + < 0.005 flag) | 1.086 | **1.105** |
| + bars: ln(1 + b) + a b = 0 flag (the GF-45 shape) | 1.059 | 1.079 |
| + bars as BUCKET dummies (1–9 / 10–29 / ≥ 30 vs 0) | — | 1.075 |
| dv20 + bars, no rvol: continuous / buckets | 0.904 | 0.943 / 0.931 |

- **Either shape, bars add nothing once rvol29 is in.** Without rvol they recover only part of its value (0.93–0.94 vs 1.105).
- The < 0.005 flag is worth +0.008. Keep it or drop it; it doesn't matter.
- The last premarket minute is busy. Moving the bars window from 08:28–09:28 to 08:29–09:29 shrinks the 0-bar cell by a
  third (2016–19: 1,013 → 383 trades): many weak-premarket names print for the first time in 09:28–09:29.

### GF-45c — each listing's own indicator cutoff: 09:29:25 Nasdaq, 09:29:50 NYSE American (2026-10-20, user)

**rvolc** = premarket volume 04:00 → the listing's cutoff / avgvol20_prior. The cutoffs sit 5 s inside the measured LOO
cutoffs (Nasdaq 09:29:30; NYSE American's freeze 09:29:55). Unmapped (delisted) names get 09:29:25. Same script; the md now
holds this run (cache `sizing_tape_cut.parquet`). 49,523 trades; flat net PF 1.659 (2021–26 1.776).

| current-regime holdouts, sized PF−1 mean | 09:28 | 09:29 | **listing cutoff** |
|---|---|---|---|
| flat | 0.751 | 0.765 | **0.772** |
| dv20 + rvol (log) | — | 1.097 | 1.097 |
| dv20 + rvol (log + < 0.005 flag) | 1.086 | 1.105 | **1.105** |

The extra 25–50 s help the GATE (flat 0.765 → 0.772: the rvol < 0.02 screen drops a few more names that print late), not the
model's grading. It's free, so it's the spec: **the indicators run to 09:29:25 (Nasdaq) / 09:29:50 (NYSE American)**. The
fitted model on 2021–26 (per SD): dv20 odds × 0.825, λ × 0.962; rvolc odds × 0.836, λ × 1.103; the flag ≈ 1. Predicted PF−1
p10 / p50 / p90 0.24 / 0.76 / 1.74.

### GF-45d — the production coefficients (2026-10-20, user: "roll with 2021–2026")

`models/gapfader/gf_coefficients.json` (tracked, force-added), written by `scripts/equity/gapfader_sizing_model.py`'s last
section. Contents:
- **The fit:** dv20 + rvolc (ln dv20 · ln(rvol + 0.001) · rvol < 0.005), 2021-01 … 2026-09, n = 31,220.
- **The gates** and **the indicator cutoffs** (XNAS 09:29:25, XASE 09:29:50, premarket from 04:00).
- **Standardisation:** per term, the winsor bounds (the fit's 1 / 99 %), mean and sd.
- β_p, β_w, β_l.
- **200 pins** (ticker, date, dv20, rvol → PF−1) for the Oms tests. The script recomputes them from the JSON alone, max |Δ| 1.8e-15.

**Fit vs 2024–26:** fitting on 2024–26 alone (16,697 trades) gives nearly the same coefficients (dv20 odds 0.773 vs 0.825,
rvol 0.866 vs 0.836) and predictions with ρ = 0.982 to the 2021–26 fit. Scored on 2024–26 the two give 1.390 (in-sample)
vs 1.345, so the doubled sample wins.

Fit-mean PF−1 is **0.88** a trade. At one unit = 15 % of equity and ~20 trades a day, that is far more than the book allows:
the 0.25 %-of-ADV cap and the book's unit cap will bind, and L2's sizing needs to handle a burst of entries all at 09:30.

## GF-46 — ⚠ the census's 20-session window reaches back to an EARLIER LISTING (found 2026-10-21, porting dv20 to the Oms)

`gapfader_census.py` computes `avgvol20_prior` / `dv20_prior` with `ROWS BETWEEN 20 PRECEDING AND 1 PRECEDING` over a
ticker's daily rows with NO date bound and no break between listings. When a ticker is recycled, the window mixes the two
companies. ARIA 2026-08-13: 3 rows of the new ARIA (the Aria Opportunities ETF, a few hundred shares a day) plus 17 rows of
ARIAD Pharmaceuticals from early 2017 → avgvol20_prior 6.97M, dv20 \$166M for a security that trades ~\$1k a day.

| census rows | 20-row window spans > 1,100 days | spans > 60 days | in the model's pool (open ≥ \$1, dv20 ≥ \$1M, gap ≤ −4 %, rvol_pm < 0.05, no early close) with a > 1,100-day window |
|---|---|---|---|
| 1,278,260 | 4,333 (0.34 %) | 6,221 | **495** (~1.5 % of the pool) |

The Oms's `Reference.volume20s` (1,100-day window) leaves those tickers OUT (no 20 rows): the live system cannot trade
them, so they are trades in the backtest that live would not take, each carrying an unrelated company's dv20. Not refitted;
the fix is an episode break (a > 45-day gap between rows, as `barnum`) in the census window, then a refit of GF-45.

**FIXED + REFITTED the same day (user):** the census's 20-session windows now run inside the episode (`(ticker, episode)`,
the rule of `scripts/equity/build_daily_episodes_causal_view.sql`), as does the Oms's `Reference.volume20s` (so the two agree
exactly: 11,974 census rows over 23 days, worst 8e-16). Census 1,278,260 → 1,272,551 rows (5,796 out, 87 in, 118 values
moved); the gap-down pool (open ≥ \$1, dv20 ≥ \$1M, gap ≤ −4 %, rvol_pm < 0.02) 73,693 → 73,176 (520 out, 3 in, spread over
every year). GF-45 refitted on it (`gf_coefficients.json`; the previous fit kept as `gf_coefficients_pre_gf46.json`, the
report as `sizing_model_pre_gf46.md`):

| | before | after |
|---|---|---|
| trades (NYSE removed) / fit set 2021–26 | 49,523 / 31,220 | 49,044 / 30,804 |
| flat net PF 2021–26 | 1.776 | 1.764 |
| current-regime holdout, flat sized PF−1 (mean of 21–23→24–26 and back) | 0.772 | 0.760 |
| … dv20 + rvol (log + < 0.005 flag), THE MODEL | **1.105** | **1.087** (+43 % over flat, unchanged) |
| beta_p | 0.7227 / −0.1921 / −0.1794 / −0.0330 | 0.7171 / −0.1805 / −0.1737 / −0.0206 |
| beta_w | 1.0657 / −0.0682 / 0.0266 / −0.0069 | 1.0619 / −0.0709 / 0.0308 / −0.0039 |
| beta_l | 1.2011 / −0.1075 / 0.1249 / 0.0200 | 1.1978 / −0.1088 / 0.1329 / 0.0280 |
| fit-mean PF−1 | 0.8805 | 0.8675 |

The rows that left were mildly profitable trades the live system could never take; the model's lift is unchanged.
Related: ARIA's type. `ticker_reference` lists ARIA as CS (Ariad) AND ETF (the new security), so a CS/ADRC universe keeps the
ETF; the live universe (`Reference.csAdrRows`) does the same.

## GF-47 — the opening print's CONDITION CODES at the listing venue (2026-10-23, user: "do Nasdaq and AMEX always use 17?")

The bulk trades tape, 2026-10-16 / 19 / 20, every Nasdaq (exchange 12) and NYSE American (exchange 1) listing, the listing
venue's own prints 09:29–09:35 carrying 16 (Market Center Official Open), 17 (Market Center Opening Trade), 18 (Reopening
Trade) or 25 (Opening Prints):

| | NYSE American | Nasdaq |
|---|---|---|
| tickers printing at the listing venue | 229 / 232 / 229 | 3,268 / 3,331 / 3,296 |
| with a 17 | 177 / 197 / 176 (77–85 %) | 99.1–99.8 % |
| **a 16 and no 17** | **52 / 35 / 53 (15–23 %)** | 18 / 6 / 28 |
| neither | 0 | 0–2 |
| 18 or 25 from the listing venue | never | never |
| both: the same price and size | 100 % | 100 % |
| both: the 16's timestamp | the same ms | the same ms (93–96 %) or later, never earlier |

16 and 17 never appear on one print; where both come they report the SAME cross. ⇒ **The cross is the first listing-venue
print carrying 16 OR 17.** GF-24's "the largest condition-17 print" missed the cross on ~1 in 5 NYSE American names (its
76.1 % agreement with the official open may partly be this). The live system takes 16 or 17.


**16 is a REPORT, not a trade** (Massive's conditions API, 2026-10-23): 16 Market Center Official Open and 15 Market Center
Official Close have `updates_volume / updates_open_close / updates_high_low` all FALSE (CTA / UTP 'Q' and 'M'); 17, 19, 25,
8, 18, 28 update all three. So the 16 duplicates the 17 print's volume, and is the ONLY record of the official open where
no 17 comes. ⚠ **The 1s bar convention keeps both** (`TradeFilters`: 15 and 16 are neither in the always-kept open/close
set nor in the excluded set): the 09:30:00 bar counts the cross volume TWICE wherever the 17 and the 16 both come (99 % of
Nasdaq names, ~80 % of NYSE American), and the 16:00 bar the close's (15). Research and the live bars share the filter, so
parity holds; the open/close bars' volumes are inflated. Fixing it = 15 + 16 into the excluded set, a rebuild of the 1s
bars and a re-seal of every engine (backlog).

**How much the bars keep** (`keepByMask` on the raw tape, 5 days): 95–100 % of the 16 reports and 97–100 % of the 15
reports pass the filter (they are ordinary prints to it), and the kept 15 + 16 volume is **9.5 % (2017-04-03), 14.7 %
(2021), 15.6 % (2024), 17.8 % / 16.7 % (2026-08-10 / 10-20) of the day's 1s-bar volume** — the close's 15 duplicating the
closing auction (whose own print is condition 8; 19 never appears). Ticker-days with a 17 and a 16 (the open doubled): 73–84 %
in every year sampled (2 days a year, 2016–26). ⚠ So every volume feature touching the 16:00 bar, and dollar-volume
totals over the whole day, carry this inflation — to be fixed and every system revalidated (user 2026-10-23: next).

## GF-48 — CONSISTENCY of the system as built in the Oms (2026-10-23, user: "max drawdown, worst daily / weekly / monthly loss, the worst losing streaks")

`scripts/equity/gapfader_consistency.py` (output `data/equity/gapfader/consistency.md`, not tracked). The GF-45c trades
(same gates, same auction-price noise), the Oms's exit (ONE target at 50 % to 10:00, then the 10:00 vwap; 0.40c) and the
Oms's sizing at a FIXED 8,000 (pf1 from gf_coefficients.json; clip [0.125, 2] × 15 % of equity; the 0.25 %-of-dv20 cap; the
day's signals ranked by pf1 into the book: 10 units, margin 100 % of equity at 50 % / 100 % under \$3; minimum notional 200).
15,523 of 49,044 trades taken (~6 a day; the book binds daily). P&L in % of the 8,000, not compounded.

| period | max drawdown | worst day | worst week | worst month | losing streak: days / weeks / months | losing days / weeks / months | net PF |
|---|---|---|---|---|---|---|---|
| all 2016-08 .. 2026-09 | **29.4 %** (2022-11-03 → 11-09) | −11.5 % (2022-11-04) | −17.2 % (2022-11-07 wk) | −7.3 % (2022-11) | 9 / 3 / 2 | 22 / 12 / 6 % | 2.16 |
| 2016–19 (out of sample: the fit is 2021–26) | 13.1 % | −8.2 % | −10.1 % | −2.8 % | 9 / 3 / 2 | 34 / 26 / 15 % | 1.37 |
| 2020 | 6.5 % | −6.5 % | −2.0 % | none | 3 / 1 / 0 | 17 / 4 / 0 % | 2.60 |
| 2021–23 | 29.4 % | −11.5 % | −17.2 % | −7.3 % | 4 / 2 / 1 | 19 / 7 / 3 % | 2.29 |
| 2024–26 | 8.0 % | −7.0 % | −4.7 % | none | 4 / 2 / 0 | 14 / 3 / 0 % | 2.96 |

- The worst stretch is ONE week, November 2022: LUNG −39.9 % on a 2-unit position (−10.1 % of equity), then BVS, RDNT.
- ⚠ Optimistic: the model is in-sample on 2021–26 and the rank puts the top-pf1 names first; every LOO fills at the open
  and the target fills on the trade-through (the Oms works the exit as a maker AFTER the trade-through bar); the P&L per
  year (+97 % in 2016–19, +300–470 % since 2021, at 8k) is not an expectation. The drawdown and streak columns are the
  ones to plan with; 2016–19 the honest guide.

## GF-49 — the DEATH-SPIRAL rule: refuse a stock down ≥ 95 % in a year (2026-10-26, user, after NIVF)

**Status 2026-10-28: REJECTED** (user): superseded by the dv60_med ≥ \$500k floor (GF-54), which keeps only 105 of
these 961 trades. See the end of GF-55.

`scripts/equity/gapfader_spiral.py` → `data/equity/gapfader/spiral.{md,parquet}`. User: "we need to avoid trading stocks
that are down more than 95 % in the past year", after NIVF on the first live day.

NIVF had been reverse-split again and again, and its share count `n` went from 1 to 0.000002 since its 2024 listing.
- **The book:** GF-45's (same gates, noise and seed) with the Oms's exit (ONE target at 50 % to 10:00) and production units
  (clip(PF−1, 0.125, 2) from gf_coefficients.json): 49,044 trades.
- **The feature:** chg_1y = close(D−1)·n(D−1) / (close(Y)·n(Y)) − 1, with Y the last session ≤ D−1 − 365 days inside the
  ticker's episode (docs/price_adjustment.md: causal through every reverse split).
- **History:** 14.4 % of trades have less than a year of history (reported apart: the change since the listing).

| chg_1y | n | PF flat | PF units | mean % | Σ units·r |
|---|---|---|---|---|---|
| ≤ −99 % | 340 | 1.22 | 1.71 | +0.35 | +2.1 |
| −99 … −95 % | 621 | 1.45 | 1.57 | +0.62 | +3.7 |
| −95 … −90 % | 712 | 2.33 | 3.08 | +1.30 | +10.3 |
| −90 … −75 % | 2,800 | 1.47 | 1.68 | +0.63 | +21.8 |
| −75 … 0 % | 19,836 | 1.44 | 1.56 | +0.53 | +127.5 |
| > 0 % | 17,659 | 1.69 | 1.86 | +0.73 | +126.9 |
| < 1 year of history | 7,076 | 2.11 | 2.61 | +1.11 | +92.3 |
| ALL | 49,044 | 1.62 | 1.80 | +0.70 | +384.6 |

**The rule at −95 %:**
- It refuses 961 trades (1.96 %; 4.66 % of 2024–26), which made PF 1.36 flat / 1.61 units and +5.7 of the book's +384.6.
- The kept book: PF units 1.80 → **1.81**, Σ −1.5 %.
- By regime, refused vs kept: 2016–19 0.66 [42] vs 1.32 · 2020 1.27 [36] vs 1.55 · 2021–23 **2.03** [115] vs 1.62 ·
  2024–26 1.36 [768] vs 1.86. In the current regime the spirals are the weaker trades, but they are still profitable.
- **Disproportion test:** 2 % of the book moves PF +0.2 %. That is consistent with a quality filter, not a hidden selector.
- The threshold sweep (−80 … −99 %) moves PF units by −0.012 … +0.004. Only −95 % and beyond are not negative.

**NIVF in the book:** 17 trades since 2024; the 9 with chg_1y ≤ −95 % (from 2025-05) sum to −5.8 %.

⚠ **What the backtest cannot see:** the exit. A spiral name sells off for hours, and the Oms's maker exit then rests on
the ask while the price falls through it (NIVF 2026-10-26: the 10:00 exit was still unfilled at 11:38). The book exits
at the 10:00 1s vwap.

**The rule is cheap insurance, not an edge.** Decision: the user's (2026-10-26).

## GF-50 — ACTIVITY floors: the 20-session median of active 1s bars, and the median dollar volume (2026-10-26, user, after NIVF)

`scripts/equity/build_daily_bars.py` → `data/equity/daily_bars/` (new): per ticker-day RTH / premarket active 1s bars, trades
and volume, from the marker-free 1s corpus (2,568 days, 2 min). `scripts/equity/gapfader_bars20.py` →
`data/equity/gapfader/bars20.{md,parquet}`. The book is GF-49's: 49,044 trades, the Oms's exit and units.

User's hypothesis: NIVF's one huge day (144M dollars on 2026-09-30) lifted its MEAN dv20 and made a thin name look safe.
The features, over the 20 prior sessions in the episode:
- `bars20_med`, the median count of active 1s bars;
- `dv20_med` (user: "let's also introduce median 20d volume"), the median dollar volume;
- `spike` = dv20 (mean) / dv20_med;
- `vol_top1`, the biggest session's share of the 20 sessions' volume.

**⚠ The thin and spiky names are GapFader's BEST trades.**

| slice | n | PF flat | PF units |
|---|---|---|---|
| bars20_med < 250 | 3,776 | **2.41** | **3.13** |
| bars20_med 2,000–4,000 | 11,440 | 1.51 | 1.61 |
| bars20_med 8,000–16,000 | 2,418 | 1.33 | 1.23 |
| dv20_med < \$0.5M | 5,677 | **2.55** | **3.46** |
| dv20_med ≥ \$25M | 13,334 | 1.49 | 1.55 |
| spike ≥ 5 | 8,322 | **2.20** | **3.01** |
| spike < 1.25 | 28,050 | 1.40 | 1.47 |
| ALL | 49,044 | 1.62 | 1.80 |

- **Every floor cuts the edge far beyond chance.** Against the iso-trip control (the same n refused at random, 200 draws):

  | rule | Δ PF units | random p5 … p95 |
  |---|---|---|
  | bars20_med < 250 | −0.091 | −0.014 … +0.014 |
  | dv20_med < \$1M | −0.229 | ±0.02 |
  | spike ≥ 5 | −0.170 | ±0.02 |

- **It holds in every regime.** bars20_med < 500, refused vs kept: 2016–19 1.64 vs 1.23 · 2020 1.75 vs 1.52 · 2021–23 2.63 vs
  1.49 · 2024–26 2.68 vs 1.65. This is GF-18 / GF-45 again: the surprises and the thin names carry the edge.
- **NIVF on 2026-10-26 would have passed both floors.** Its 20 prior sessions: dv20 mean \$14.9M, median **\$2.32M**, spike 6.4,
  bars20_med **3,545** (1,102 … 20,599 a day). By the median it was not thin.
- **Capping the size by the median** (MaxNotional = 0.25 % × dv20_med instead of the mean; 8k equity, \$200 floor): \$ PF 1.81 →
  1.69, total −20 %, 2024–26 −28 %. NIVF is untouched (its cap would have been \$5.8k against a \$421 position).
- **What did go wrong on NIVF is the EXIT.** The 10:00 time stop's maker exit rested on the ask while the stock fell, and it
  sold at 11:52–11:53 at 1.18 / 1.17. That is −11.7 % against about −6.5 % at the 10:00 price the backtest assumes (the sell
  went out at 1.25 = the ask), so roughly half the loss is the exit's.

⇒ No activity floor: it removes the edge. The open question is the time-stop exit on a falling name (the user's call).

## GF-51 — the PREVIOUS SESSION's activity: bar count and dollar volume on D−1 (2026-10-26, user)

`scripts/equity/gapfader_prevday.py` → `data/equity/gapfader/prevday.{md,parquet}`. The book is GF-50's.
- `bars_d1`: RTH active 1s bars on D−1.
- `dv_d1`: D−1's dollar volume.
- `rel_d1` = dv_d1 / dv20_med.

**The quieter the previous session, the better the trade: even more strongly than over 20 days.**

| slice | n | PF flat | PF units |
|---|---|---|---|
| bars_d1 < 250 | 1,683 | **4.76** | **5.57** |
| bars_d1 250–500 | 3,229 | 2.67 | 3.06 |
| bars_d1 4,000–8,000 | 8,636 | 1.38 | 1.39 |
| bars_d1 ≥ 16,000 | 581 | 1.19 | 1.11 |
| dv_d1 < \$0.25M | 1,618 | **5.90** | **7.58** |
| dv_d1 ≥ \$25M | 15,617 | 1.50 | 1.58 |
| rel_d1 < 0.25 (yesterday quiet vs the median) | 682 | 3.65 | 5.38 |
| rel_d1 ≥ 5 (yesterday busy) | 5,050 | 1.81 | 2.16 |

- **Every floor cuts the edge far beyond the iso control.** bars_d1 < 500: Δ PF units −0.178 against random ±0.014; dv_d1 <
  \$1M: −0.206 against ±0.016. The quiet-yesterday trades lead in every regime: bars_d1 < 500, 2021–23 4.56 vs 1.49 · 2024–26
  4.63 vs 1.65.
- **A busy yesterday** (rel_d1 ≥ 5) is neutral: Δ −0.032, inside the random band's edge.
- **NIVF on 2026-10-26** would have passed these too: D−1 (10-23) 3,348 bars, \$1.59M.

⚠ **This is where the backtest's execution model is weakest.** PF 4.8–5.9 on names that barely traded the day before is too
good to take at face value. In a thin name the target "fills" on any trade-through print, however small, and the 10:00 exit
fills at the first 1s vwap. Neither has to hold for our size. The next study (the user's concern, "whether we'll be able to
tap into those live"): an execution-realistic book. The target needs volume through the level ≥ our shares, the 10:00 exit
pays the spread, and the comparison is made by activity bucket.

## GF-52 — the 60-session MEDIAN dollar volume (2026-10-27, user, after NIVF and GIXI)

`scripts/equity/gapfader_dv60.py` → `data/equity/gapfader/dv60.{md,parquet}`. The book is GF-51's (49,044 trades).
- `dv60_med`: the median of volume × close over the 60 prior sessions in the episode (fewer for a younger listing; 96.5 % have 60).
- `surge` = dv20_med / dv60_med: the last 20 sessions against the last 60.

**Why:** NIVF passed GF-50's 20-session median (\$2.32M) because its 20 sessions were the death-spiral frenzy (09-30: \$144M,
859M shares at \$0.17). Over 60 sessions its median is **\$224k** (Aug and Sep ~\$150k a day): surge ≈ 10. GIXI (listed
2026-09-02, 37 sessions) is thin on both: \$99k over 20, \$166k over all 37; one day (10-12, \$184M) carried 83 % of its 20
sessions' dollars, so the MEAN gate (\$11.0M ≥ \$1M) passed it.

**The thinner over 60 sessions, the better the trade — a cleaner gradient than over 20.**

| dv60_med decile | n | PF flat | PF units |
|---|---|---|---|
| D1 < \$0.149M | 4,905 | **2.48** | **3.30** |
| D2 \$0.149–0.719M | 4,904 | 2.19 | 2.80 |
| D3 \$0.72–1.72M | 4,904 | 1.63 | 1.80 |
| D4 \$1.72–3.22M | 4,905 | 1.44 | 1.57 |
| D5–D9 \$3.2–85M | 24,521 | 1.33–1.48 | 1.43–1.62 |
| D10 > \$85M | 4,905 | 1.64 | 1.77 |
| ALL | 49,044 | 1.62 | 1.80 |

| surge | n | PF flat | PF units |
|---|---|---|---|
| < 0.5 | 932 | 2.32 | 2.74 |
| 0.8–1.25 | 24,324 | 1.53 | 1.66 |
| 2–4 | 3,741 | 1.88 | 2.50 |
| 4–8 | 1,616 | 2.11 | 2.76 |
| ≥ 8 | 2,178 | 1.90 | 2.52 |

- **D1 leads in every year** 2016–2026 (flat 1.72–3.21; the book 1.21–2.03). D2 leads in 10 of 11 (2021: 1.45 vs 1.81).
- **Every floor cuts the edge far beyond the iso control.** dv60_med < \$0.25M refuses 13.1 %: Δ PF units −0.159 against random
  ±0.019, −107.5 of Σ units·r (−28 %); < \$1M: −0.251, −44 %. The refused thin trades lead in every regime: < \$0.25M,
  2016–19 2.02 vs 1.27 · 2020 2.08 vs 1.52 · 2021–23 2.71 vs 1.52 · 2024–26 2.41 vs 1.66.
- **NIVF's shape** (dv60_med < \$0.25M and surge ≥ 4): 2,297 trades, PF 2.29 / 2.95 — better than the book. A surge is no
  warning sign either: surge ≥ 4 refused = 1.98 / 2.62, Δ −0.050.
- **The sizing already leans this way**: dv60_med ~ pf1 Spearman −0.335 (the model's `ldv` is the MEAN dv20); the units
  PF exceeds the flat one most in the thin deciles (D1 3.30 vs 2.48).

⇒ Ranked on dv60_med, GapFader's edge sits in the thin names — the ones that hurt us live on 10-26 (NIVF, GIXI). Whether
that edge is capturable is GF-51's open question: the execution-realistic book, by this decile. Not yet tested: whether
dv60_med adds to pf1 (dv60_med deciles within pf1 bands).

## GF-53 — an alternative sizing model on the 60-session MEDIAN dollar volume (2026-10-27, user)

`scripts/equity/gapfader_dv60_model.py` → `data/equity/gapfader/dv60_model.{md,parquet}`. GF-45's book verbatim (49,044
trades after GF-46, seed 20261020); the current model refits to `gf_coefficients.json` exactly (max |Δβ| 0) and gives the
live pf1 of 10-26 exactly (NIVF 0.371, GIXI 0.840). Only `ldv = ln dv20_prior` (the 20-session MEAN) is swapped; rvol's two
terms stay, and so do the gates (dv20_prior ≥ \$1M). Each model is fitted and scored on the same trade, on two trades: the
DESIGN trade GF-45 was fitted on (½ at 50 % / ½ at 75 %) and the one the OMS RUNS (one target at 50 %).

**The 60-session median beats the 20-session mean on every holdout, on both trades.**

| model | current regime (fit 21–23 ↔ 24–26), sized PF−1 design / Oms trade | units PF−1 design / Oms | across regimes (16–19 ↔ 21–26), sized design / Oms |
|---|---|---|---|
| flat | 0.760 / 0.723 | 0.760 / 0.723 | 0.563 / 0.521 |
| **current: ln dv20 mean + rvol** | **1.087** / 1.027 | 1.064 / 1.011 | 0.636 / 0.577 |
| **dv60_med + rvol** | **1.214** / **1.140** | **1.177** / **1.119** | **0.809** / **0.746** |
| dv20_med + rvol | 1.219 / 1.141 | 1.186 / 1.122 | 0.736 / 0.673 |
| both (dv20 mean + dv60_med) + rvol | 1.165 / 1.088 | 1.119 / 1.057 | 0.751 / 0.688 |
| dv60_med + surge + rvol | 1.209 / 1.131 | 1.174 / 1.111 | 0.749 / 0.686 |

- Over flat, the lift on the current regime grows from +43 % to **+60 %** (design trade); across regimes it doubles, +13 % → +44 %.
- **The statistic matters more than the window.** A 20-session MEDIAN does as well inside the current regime (1.219), but the
  60-session one carries across regimes (0.809 vs 0.736). Adding the mean back to dv60_med makes it WORSE (1.165): the mean
  is noise once the median is in.
- **Σ units·r (production's clip):** A→B +164.4 vs +136.3 (+21 %); B→A +126.8 vs +134.0 (−5 %). The units PF improves both
  ways; the total does not.
- Fitted as production (2021–26, design trade): ln dv60_med per SD odds × 0.780, W × 0.877, L × 0.840 (current's ln dv20:
  0.835 / 0.932 / 0.897) — the same direction, steeper. Mean predicted PF−1 0.853 vs 0.867; Spearman between the two
  models +0.858; at the 0.125 floor 7.7 % vs 4.8 %, at the 2-unit cap 4.8 % both.
- **Where they disagree most** (in-sample): 1,849 trades the new model sizes ≥ 2× the current (median dv20 mean \$41.7M,
  dv60_med \$0.11M — a quiet name with a spike in its 20 sessions) are only flat PF 1.35, units 1.49 current vs 1.45 new;
  the 1.25–2× band (4,119, dv60_med \$0.149M) is PF 2.24, units 2.71 vs 2.63. The model's gain is in the ranking of the bulk
  (0.8–1.25×: 10,982 trades, units 2.98 → 3.10), not in its upsizing of the spike names.

**NIVF and GIXI on 10-26 would have been sized LARGER, not smaller:**

| ticker | dv20 mean | dv60_med | rvol | pf1 current (= live) | pf1 dv60_med | units |
|---|---|---|---|---|---|---|
| NIVF | \$14.93M | \$0.224M | 0.0140 | 0.371 | 0.735 | 0.37 → 0.73 |
| GIXI | \$11.03M | \$0.166M | 0.0033 | 0.840 | 1.274 | 0.84 → 1.27 |

Both are the "quiet name, one spike" shape. The system's cap (MaxNotional = 0.25 % × dv20_prior, the mean) is untouched
here; on the median it would bind hard (GIXI: \$415). GF-50 measured a median-based cap at −20 % of P&L.

## GF-54 — THE PRODUCTION REFIT on the 60-session MEDIAN: the model, the gates, the cap; the \$500k floor; the Oms's trade (2026-10-27, user)

`scripts/equity/gapfader_model_v2.py` → `data/equity/gapfader/model_v2.{md,parquet}` and **`gf_coefficients_gf54.json`**
(production's `gf_coefficients.json` untouched until the Oms switches).

**User rulings:**
- **The volume estimates are 60-session MEDIANS** in the model, the gates and the cap: dv60_med = median(volume × close),
  vol60_med = median(volume / n) × n(D) (shares on D's scale), over the 60 prior sessions in the episode. A younger
  listing uses all its prior sessions, 20 at the least (the census and the Oms's Reference need 20) — "I like that
  approach". rvol = premarket volume / vol60_med, in the terms and in the rvol < 0.02 gate.
- **The floor is dv60_med ≥ \$500k**, replacing dv20_prior ≥ \$1M: "to trade we actually need counter parties". The
  backtest's PF below it (GF-52) is discounted as not a quantity we can trade.
- **The cap**: MaxNotional = 0.25 % × dv60_med.
- **Fitted on the trade the Oms runs**: one target at 50 % to 10:00, then the 10:00 1s vwap.

The book is GF-45's with the volume swapped; the census pool is pre-filtered on the new rvol (premarket to 09:30 /
vol60_med < 0.05). GF-45's rows keep their exact auction-price noise; a new row draws from a seed of its own (ticker,
date). Their tape is GF-45's cache plus `sizing_tape_cut_ext.parquet` (5,718 rows, the same query).

| book | n | flat PF | 2016–19 | 2020 | 2021–23 | 2024–26 |
|---|---|---|---|---|---|---|
| **dv60_med ≥ \$500k, rvol60 < 0.02** | **38,055** | **1.566** | 1.272 | 1.562 | 1.570 | 1.773 |
| … GF-45's gates pass too | 34,620 | 1.520 | 1.255 | 1.549 | 1.515 | 1.672 |
| … not in GF-45's | 3,435 | 2.092 | 1.439 | 1.783 | 2.049 | 2.997 |
| … fewer than 60 sessions behind the medians | 1,163 | 3.350 | 3.111 | 1.370 | 4.107 | 4.121 |

(GF-45's book on the same trade: 49,044 trades, flat PF 1.621.) Sessions behind the medians: 20–29: 380 · 30–39: 308 ·
40–49: 249 · 50–59: 226 · 60: 36,892.

**The models on this book:**

| model | current regime (21–23 ↔ 24–26): sized / units PF−1 · Σ units·r | across regimes (16–19 ↔ 21–26): sized / units |
|---|---|---|
| flat | 0.671 / 0.671 · +45.9 / +54.4 | 0.467 / 0.467 |
| current: ln dv20 mean + rvol20 | 0.829 / 0.827 · +55.1 / +75.8 | 0.502 / 0.499 |
| **ln dv60_med + rvol20** | **0.847 / 0.846** · +55.7 / +76.9 | **0.515 / 0.510** |
| ln dv60_med + rvol60 | 0.845 / 0.843 · +54.7 / +76.6 | 0.492 / 0.491 |

- **dv60_med beats the mean** in every column, by a little: +0.018 in the current regime, +0.013 across regimes; Σ
  units·r +0.6 / +1.1. Most of GF-53's lift came from ranking the thin names, which the floor removes.
- **⚠ rvol on the median does NOT help as a term**: −0.002 in the current regime, −0.023 across regimes against rvol on
  the mean (beside dv60_med). Within noise; the user's ruling decides which goes into production.
- **Young listings (< 60 sessions behind the medians) lead**: 1,163 trades at PF 3.35 (4.1 in 2021–26). Small n.
- **The fit (2021–26, n = 21,910; ln dv60_med + rvol60), per SD:** ln dv60_med odds × 0.771, W × 0.930, L × 0.826;
  ln rvol60 0.865 / 1.019 / 1.101; rvol60 < 0.005 0.933 / 1.002 / 1.036.
- **Predicted PF−1:** p10 / p50 / p90 0.25 / 0.65 / 1.21, mean 0.692 (GF-45's 0.867). 3.8 % sit at the 0.125 floor and
  none reach the 2-unit cap, so GapFader takes less capacity than before (the user: free it for FlushFader).
  In-sample units PF 1.879 vs flat 1.663.
- **Calibration** (in-sample deciles): predicted PF−1 0.14 → 1.42, realised 0.24 → 1.88; deciles 1–5 realise 0.24–0.42.
- **10-26's NIVF (dv60_med \$224k) and GIXI (\$166k) are below the floor**: neither would have traded.

## GF-55 — CONSISTENCY of the system as deployed since 2026-10-27 (2026-10-28, user: "its % of profitable days, weeks and months")

`scripts/equity/gapfader_consistency_v2.py` (output `data/equity/gapfader/consistency_v2.md`, not tracked). GF-48's method
on GF-54's book (`model_v2.parquet`):
- **The system:** the gates dv60_med ≥ \$500k · rvol60 < 0.02; GF-54's model; the cap 0.25 % × dv60_med; ONE target at
  50 % to 10:00.
- **The sizing:** the Oms's at a FIXED 8,000 (no compounding), the day's signals ranked by pf1 into the 10-unit / 100 %-
  margin book.
- **Taken:** 13,991 of 38,055 trades; the rest fell below the 200 minimum notional once the book was full.
- A period with no trade is not counted.

| period | profitable days | profitable weeks | profitable months | net PF | max drawdown | worst day / week / month | losing streak d / w / m |
|---|---|---|---|---|---|---|---|
| all 2016-08 .. 2026-09 | **72 %** | **81 %** | **89 %** (109/122) | 1.71 | 19.0 % | −9.8 / −12.2 / −8.0 % | 6 / 3 / 2 |
| 2016–19 (out of sample) | 64 % | 71 % | 80 % | 1.26 | 13.6 % | −6.7 / −11.1 / −5.8 % | 6 / 3 / 2 |
| 2020 | 80 % | 92 % | 100 % | 2.38 | 4.1 % | −3.3 / −0.7 / +8.5 % | 4 / 2 / 0 |
| 2021–23 | 71 % | 79 % | 86 % | 1.64 | 19.0 % | −8.4 / −12.2 / −8.0 % | 4 / 3 / 2 |
| 2024–26 | 81 % | 94 % | 100 % (33/33) | 2.30 | 17.0 % | −9.8 / −10.5 / +1.5 % | 4 / 2 / 0 |

- **By year:** profitable months were lowest in 2017 (58 %) and 2023 (75 %). Every year was net positive (2016's five
  months +13 % … 2025 +246 % of E).
- **Frequency:** trades on 2,400 of ~2,630 weekdays, a median of 5 a day.
- **Vs GF-48 (the 20-session mean, the \$1M floor):**
  - losing months 6 % → 11 % and PF 2.16 → 1.71;
  - the max drawdown 29.4 % → 19.0 %.
  - The \$500k floor drops the thinnest names: the best backtest PF (GF-52), but not tradeable at our size.
- ⚠ **The same optimism as GF-48:**
  - the model is in-sample on 2021–26 (2016–19 is the honest guide);
  - every LOO fills at the open and the target on the trade-through;
  - FlushFader does not compete for the book;
  - The P&L per year is not an expectation.

**GF-49's death-spiral rule: REJECTED (user 2026-10-28).** "The new 60d median volume feature supersedes it. The big issue
with these death-spiral stocks is the liquidity and not their overall trend." The check: of GF-49's 961 trades with
chg_1y ≤ −95 %, only 105 (11 %) pass dv60_med ≥ \$500k. They are 0.28 % of GF-54's book, with a flat PF of 1.44 there vs
the book's 1.57.

## GF-56 — the gap as the HOLDER'S RETURN; the −50 % split guard (2026-10-31, user)

**User:** "switch both systems [GapFader and LowFader] to the holder's return since that is the correct approach".
The gap was `open / pc_total − 1` — the back-adjusted convention LowFader's `chg_1d` had kept through the causal
migration (S43br) and GapFader reused. It is now the holder's return from D−1's close (docs/price_adjustment.md §2):

    gap = [(P·n(D) − P1·n(D−1)) + (C(D) − C(D−1))] / (P1·n(D−1)) = (P − div_m1) / close_m1 − 1

`gapfader_census.py` keeps `close_m1`, `div_m1` and `pc_total = close_m1 + div_m1` (the price whose holder's return is 0:
the target's other end, unchanged); `gapfader_model_v2.py`'s auction gap and `gapfader_consistency_v2.py`'s LOO limit
(`close_m1 × 0.96 + div_m1`) follow. **The production coefficients are kept** (user: the model has no gap term);
`model_v2.py --coefficients-out` wrote the refit beside them (`gf_coefficients_holder_refit.json`, not used).

**The effect, with the auction noise held fixed** (the previous book, its own noise recovered, under the new gates):
3 of 38,055 candidates drop out, all on an ex-dividend day; at 8k the traded book is 13,992 trades / +\$111,112 / PF 1.707
against 13,991 / +\$111,147 / 1.707 — every year identical but 2020 (−\$35). LowFader: identical on all 10,472 ex-dividend
ticker-days 2020-01 … 2026-06 (the one trade, AOS 2020-07-30, unchanged).

⚠ **The full rebuild reshuffled ~9 % of the book's membership (3,449 rows) for an unrelated reason:** GF-45's rows draw
their auction noise SEQUENTIALLY in the pool's order (seed 20261020), so the 137 fewer gap rows of the rebuilt census
(the daily data revised since 10-21) shifted every later draw across the `gap_est ≤ −4 %` gate. The rebuilt book's
stats are the same in substance (consistency_v2.md: days / weeks / months profitable 72 / 82 / 89 % vs 72 / 81 / 89 %,
PF 1.71 both, +137 % vs +138 %). The previous outputs: data/equity/gapfader/pre_holder_20261031/.

**FIXED 2026-11-01 (user): the noise is frozen by key.** `gapfader_freeze_noise.py` replays GF-45's sequential draw once on
the census production was fitted on (`pre_holder_20261031/census.parquet`) and writes `auction_noise_gf45.parquet`
(90,088 (ticker, date) rows; checked against the noise recovered from that census's book: 35,220 rows, max |Δe| 4e-16).
`model_v2.py` reads it; rows outside it keep their own (ticker, date) seed. The rebuild on today's census is now the
pre-holder book minus the 3 ex-dividend rows — 38,052 trades, r1 identical (vs 1,707 out / 1,753 in reshuffled); at 8k
13,995 trades, days / weeks / months 72 / 81 / 89 %, PF 1.71, +138 % (`consistency_v2.md`).

**The −50 % guard** (the Oms's GapVerdict.SplitSuspect): GF-54's book at 8k has 9 trades below a −50 % gap, together
−\$42 (such real gaps average −6.0 % a trade); refusing them is free, and it stops a vendor split dated D that the tape
never shows (OIO 2026-04-24: a −67 % "gap") from being bought at the model's deepest size.

## GF-57 — the gap-up long swing entered on a DIP: the efficiency ratio after 10:00 (2026-11-01, user)

**User:** "stocks gapping up on high rvol during the first 30m do well if they hold up the open ... would [they] be better
entries when the efficiency ratio is < 0? What about < −0.3 or < −0.6? ... Maybe improving the momentum strategy is
simply a matter of finding better entries in such stocks?" `scripts/equity/gapfader_er_entry.py` →
`data/equity/gapfader/er_entry.md` (cache `er_minutes.parquet`). GF-42's book (held at 10:00 · rvol30 ≥ 1 · calm), 2,705
names; the first minute from 10:00 with the signed ER of the 1-minute vwaps over 20 / 30 minutes below the threshold, in
at the next minute's first 1s vwap, out at the close, net 0.7c. Controls on the SAME names: bought at 10:00, and at a
random minute from the triggered entries' own times. (10:00 here is net PF 1.27; GF-42's 1.29 was on the census before
its 10-31 rebuild.)

| calm book | n (% of book) | median entry | price vs 10:00 | net PF | years < 1 | same names @10:00 | @ random time |
|---|---|---|---|---|---|---|---|
| bought at 10:00 | 2,705 (100) | 10:00 | — | **1.27** | 3/11 | — | — |
| ER20 < 0 | 2,705 (100) | 10:05 | 0 bp | 1.29 | 2/11 | 1.27 | 1.28 |
| ER20 < −0.3 | 2,697 (100) | 10:24 | −11 bp | 1.27 | 1/11 | 1.27 | 1.25 |
| ER20 < −0.6 | 2,112 (78) | 11:40 | −45 bp | 1.15 | 4/11 | 0.85 | 0.86 |
| ER30 < 0 | 2,705 (100) | 10:10 | −6 bp | 1.27 | 2/11 | 1.27 | 1.30 |
| ER30 < −0.3 | 2,649 (98) | 10:52 | −22 bp | 1.23 | 2/11 | 1.21 | 1.20 |
| ER30 < −0.6 | 949 (35) | 12:32 | −119 bp | 1.21 | 4/11 | **0.37** | **0.53** |

- **ER < 0 and < −0.3 are not a dip filter:** nearly every name dips that much within minutes, so they are "buy a few
  minutes later" and tie the 10:00 entry and the random time (1.23–1.29).
- **ER < −0.6 is a real signal, but about the NAME, not the entry.** The names that dip that hard are the day's weak
  ones: bought at 10:00 they make 0.85 (ER20) / 0.37 (ER30). The dip entry rescues them (1.15 / 1.21, and it beats a
  random time on the same names: 0.86 / 0.53), but the book it leaves is smaller and worse than buying everything at
  10:00. ⚠ The complement ("never dipped < −0.6", 2.73–7.16) is known only at the close: NOT tradeable.
- **Requiring the price still above the open at the entry** changes nothing material (1.15–1.26).
- **The non-calm tape stays dead** at every threshold (0.90–0.99; GF-40), though ER30 < −0.6 again beats its own
  names at 10:00 (0.31) and at random times (0.38).

**Verdict:** a better ENTRY does not improve the swing. The 10:00 entry stays; the deep dip (ER30 < −0.6, −1.2 % under
the 10:00 price at the median) is a candidate ADD, like GF-37's opening-range-low break: on the names that reach it,
it pays where the 10:00 position does not.

## GF-58 — the dip entry by ROC30 and the 30-minute OLS slope instead of ER30 (2026-11-01, user)

**User:** "Instead of ER30, I wonder if the 30m OLS slope would be a better feature to use? Or even the 30m ROC?"
`scripts/equity/gapfader_dip_signals.py` → `data/equity/gapfader/dip_signals.md`. GF-57's book, entry and controls; over
the same 31 minute points: ROC30 = P[m] / P[m−30] − 1; OLS30 = the least-squares slope of ln P × 30 (the fitted change
over the window). Each also at the threshold that triggers the same 35 % of the book as ER30 < −0.6.

| calm book (10:00: net PF 1.27) | n (% of book) | median entry | price vs 10:00 | mean % | net PF | 2016–20 / 2021–26 | years < 1 | same names @10:00 | @ random time |
|---|---|---|---|---|---|---|---|---|---|
| ER30 < −0.6 | 949 (35) | 12:32 | −119 bp | +0.17 | 1.21 | 1.13 / 1.30 | 4/11 | 0.37 | 0.53 |
| ROC30 < −2.82 % (35 %) | 950 (35) | 10:32 | −156 bp | +0.44 | 1.31 | 1.34 / 1.29 | 0/11 | 0.73 | 0.91 |
| **OLS30 < −2.77 % (35 %)** | 950 (35) | 10:35 | −153 bp | +0.50 | **1.36** | 1.40 / 1.33 | 1/11 | 0.77 | 0.91 |
| ROC30 < −2 % | 1,548 (57) | 10:30 | −89 bp | +0.35 | 1.28 | 1.25 / 1.31 | 1/11 | 0.94 | 0.98 |
| ROC30 < −3 % | 841 (31) | 10:32 | −176 bp | +0.49 | 1.34 | 1.33 / 1.35 | 0/11 | 0.69 | 0.92 |
| ROC30 < −5 % | 193 (7) | 10:35 | −381 bp | +0.22 | 1.11 | 0.90 / 1.34 | 3/11 | 0.35 | 0.70 |
| OLS30 < −2 % | 1,508 (56) | 10:34 | −85 bp | +0.38 | 1.30 | 1.32 / 1.28 | 1/11 | 0.96 | 1.04 |
| OLS30 < −3 % | 815 (30) | 10:36 | −179 bp | +0.52 | 1.37 | 1.37 / 1.37 | 1/11 | 0.72 | 0.91 |
| OLS30 < −5 % | 207 (8) | 10:36 | −350 bp | +0.37 | 1.21 | 1.06 / 1.37 | 4/11 | 0.46 | 0.71 |

(At 0 / −1 % both trigger on 83–100 % of the book within minutes and tie the 10:00 entry, as ER30 < 0 / −0.3.)
- **At equal selectivity the slope beats ER30:** 1.36 vs 1.21, ROC30 1.31. ER needs a STRAIGHT decline, which comes late
  (median 12:32); a 2–3 % drop in the 30 minutes after 10:00 (median 10:32–10:36) is the better buy, steady across
  2016–20 / 2021–26, at most 1 losing year.
- **The timing is real:** on the same names, 10:00 makes 0.72–0.77 and a random time 0.91; the dip entry 1.34–1.37.
- **Not deeper:** past −5 % (7–8 % of the book) it fades (1.11–1.21, 3–4 losing years): those are breaking down.
- **Stand-alone vs 10:00:** OLS30 < −3 % has the higher PF (1.37 vs 1.27) on 30 % of the trades; its total (815 ×
  +0.52 %) is half of buying everything at 10:00 (2,705 × +0.32 %). The open question is the ADD: 10:00 on every name
  plus a second unit at the dip.

## GF-59 — the gap-up swing at the POSITION level: 10:00 plus an add on the OLS30 dip (2026-11-01, user)

`scripts/equity/gapfader_dip_add.py` → `data/equity/gapfader/dip_add.md`. GF-58's calm book (2,705 names): one unit at
10:00 on every name, a second equal-notional unit at the first OLS30 < threshold (GF-58's entry), both out at the
close, net 0.7c / share each. Totals in % of one unit's notional.

| book | adds | units | total (unit-%) | per unit | position PF | 2016–20 / 2021–26 | years < 1 | worst position | p1 position | days < −10 unit-% |
|---|---|---|---|---|---|---|---|---|---|---|
| 10:00 alone | 0 | 2,705 | +879 | +0.325 | **1.274** | 1.26 / 1.29 | 3/11 | −58.8 | −9.6 | 44 |
| 2 units at 10:00 (plain doubling) | 2,705 | 5,410 | +1,757 | +0.325 | 1.274 | 1.26 / 1.29 | 3/11 | −117.6 | −19.2 | 148 |
| + add at OLS30 < −2 % | 1,508 | 4,213 | +1,452 | +0.345 | 1.299 | 1.30 / 1.30 | 1/11 | −111.3 | −16.7 | 101 |
| ↳ the add at a random time | 1,508 | 4,213 | +999 | +0.237 | 1.196 | 1.19 / 1.20 | 3/11 | −117.9 | −16.5 | 113 |
| **+ add at OLS30 < −3 %** | 815 | 3,520 | **+1,304** | +0.370 | **1.313** | 1.30 / 1.33 | **1/11** | −108.8 | −15.8 | 92 |
| ↳ the add at a random time | 815 | 3,520 | +721 | +0.205 | 1.161 | 1.19 / 1.14 | 4/11 | −117.6 | −16.5 | 97 |
| + add at OLS30 < −4 % | 424 | 3,129 | +1,213 | +0.388 | 1.325 | 1.28 / 1.38 | 2/11 | −108.8 | −15.1 | 74 |
| ↳ the add at a random time | 424 | 3,129 | +769 | +0.246 | 1.193 | 1.14 / 1.25 | 4/11 | −117.6 | −16.2 | 86 |
| + add at OLS30 < −5 % | 207 | 2,912 | +956 | +0.328 | 1.273 | 1.24 / 1.31 | 3/11 | −108.8 | −13.1 | 61 |

- **The add pays:** at −3 % it lifts the total by +48 % (+425 unit-%) for 30 % more units; the added unit earns +0.52 %
  against the 10:00 unit's +0.325 %, and the position PF rises 1.274 → 1.313 with one losing year instead of three.
- **The timing is the edge:** the same adds at a random time make LESS than not adding (+0.205 % a unit; 1.161).
- **The cost is the tail:** the add doubles up on the names that are falling. The p1 position goes −9.6 → −15.8 unit-%,
  the worst −58.8 → −108.8 (a calm gap-up that collapsed: the add at −3 % went down with it), the days losing more
  than 10 unit-% 44 → 92. Still lighter than plain doubling (148), which earns the same PF with twice the capital.
- −3 % and −4 % are the candidates (1.313 / 1.325; −4 % has 2 losing years). Not a live system: this book is research
  (GF-30..44) and would compete with FlushFader for buying power from 10:00.

## GF-60 — STOPS on the gap-up swing: every one loses (2026-11-01, user)

**User:** "The net and the PF is too low to really consider trading it seriously. I wonder if we could improve it by
using stops and targets? Let's start with stops." `scripts/equity/gapfader_swing_stops.py` →
`data/equity/gapfader/swing_stops.md` (cache `swing_1s_calm.parquet`, the book's 1s bars 10:00–16:00, 19.6M). The calm
book's 10:00 unit (2,705 names, net PF 1.274); a stop triggers on the first 1s vwap at or below it after the entry and
fills at the NEXT second's vwap (slippage −3…−6 bp at the median).

| stop | stopped % | net PF | years < 1 | p1 % | the stopped, held to the close | the stopped, realized |
|---|---|---|---|---|---|---|
| none | 0 | **1.274** | 3/11 | −9.6 | — | — |
| entry − 1 % | 66 | 1.102 | 3/11 | −1.8 | −0.72 % (PF 0.59) | −1.10 % |
| entry − 2 % | 47 | 1.081 | 6/11 | −2.8 | −1.59 % (0.33) | −2.09 % |
| entry − 3 % | 32 | 1.129 | 5/11 | −3.7 | −2.56 % (0.18) | −3.10 % |
| entry − 5 % | 14 | 1.235 | 3/11 | −5.6 | −4.81 % (0.04) | −5.12 % |
| entry − 8 % | 4 | 1.257 | 3/11 | −8.3 | −7.74 % (0.02) | −8.15 % |
| the open | 46 | 1.142 | 3/11 | −6.5 | −1.29 % (0.37) | −1.69 % |
| the open − 1 % | 26 | 1.194 | 4/11 | −7.0 | −2.56 % (0.17) | −2.96 % |
| the open − 2 % | 16 | 1.209 | 4/11 | −7.4 | −3.54 % (0.12) | −4.02 % |
| the 09:30–10:00 low | 28 | 1.203 | 3/11 | −7.1 | −2.38 % (0.15) | −2.69 % |
| the 09:30–10:00 low − 1 % | 16 | 1.225 | 4/11 | −7.5 | −3.72 % (0.09) | −4.09 % |

- **The stops do pick losers** (held to the close the stopped trades make PF 0.02–0.59), **but they sell the low:**
  every stopped group realizes LESS than it would have held (−0.3 … −0.5 % a trade), i.e. after the stop those names
  RECOVER. That is GF-58/59's dip from the other side — the −3 % drop is where buying pays (+0.52 % a unit), so a stop
  there sells into the reversion.
- Only the tail is cut (p1 −9.6 % → −1.8 … −8.3 %), at a PF cost everywhere; the wide stops (−5 / −8 %) converge on no
  stop. Structural stops (the open, the 09:30–10:00 low; median 2.3 / 3.5 % under the entry) are no better.
- **Verdict: no stop.** The trade's intraday dynamics are mean-reverting; the tail is a sizing question, not a stop.

## GF-61 — TARGETS on the gap-up swing: every one loses too (2026-11-01, user)

**User:** "Targets are next ... We could also make use of the slope, ROC and EF features and try using them as targets."
`scripts/equity/gapfader_swing_targets.py` → `data/equity/gapfader/swing_targets.md`. GF-60's book and caches (+ the
09:30–10:00 high, `swing_hi30_calm.parquet`). Limits fill AT the target on a trade-through; signal exits at the next
minute's first 1s vwap; the rest at the close.

| exit | exited % | median exit | net PF | years < 1 | the exited, held to the close | the exited, realized |
|---|---|---|---|---|---|---|
| none: the close | 0 | 16:00 | **1.274** | 3/11 | — | — |
| entry + 1 / 2 / 3 % | 68 / 49 / 35 | 10:14 / 10:37 / 10:58 | 0.998 / 1.104 / 1.140 | 4 / 4 / 3 | +1.43 / +2.42 / +3.44 % | +0.96 / +1.95 / +2.95 % |
| entry + 5 / 8 / 10 % | 19 / 7 / 5 | 11:43 / 12:42 / 13:15 | 1.234 / 1.262 / 1.275 | 3 / 3 / 2 | +5.21 / +8.12 / +9.89 % | +4.94 / +7.92 / +9.91 % |
| the 09:30–10:00 high | 65 | 10:12 | 1.004 | 5/11 | +1.52 % | +1.03 % |
| entry + 0.5 / 1 / 2 × the morning range | 46 / 22 / 6 | 10:53 / 11:52 / 12:47 | 1.151 / 1.261 / 1.277 | 3 / 3 / 3 | +2.65 / +4.20 / +6.08 % | +2.29 / +4.10 / +6.14 % |
| OLS30 > 2 / 3 / 5 % (window after the entry) | 51 / 26 / 6 | 10:57 / 11:01 / 11:00 | 1.098 / 1.151 / 1.252 | 3 / 3 / 3 | +1.31 / +2.51 / +4.87 % | +0.86 / +1.90 / +4.38 % |
| ROC30 > 2 / 3 / 5 % (window after the entry) | 53 / 27 / 6 | 10:54 / 10:58 / 11:01 | 1.118 / 1.176 / 1.235 | 3 / 3 / 3 | +1.24 / +2.41 / +5.26 % | +0.85 / +1.90 / +4.52 % |
| ER30 > 0.3 / 0.6 (window after the entry) | 98 / 43 | 11:05 / 12:46 | 1.110 / 1.218 | 3 / 3 | +0.35 / +1.54 % | +0.11 / +1.35 % |

(From 10:00 the signals' window still holds the 09:30–10:00 run and they fire at 10:01 — undoing the entry: 0.93–1.21.)
- **Every target sells too early:** the exited trades would have made MORE held to the close (+0.1 … +0.7 % a trade).
  Only targets so far out that they rarely fill (+10 %, 2 × the morning range: 5–6 %) tie no target.
- **With GF-60 the trade's shape is ASYMMETRIC:** dips after 10:00 revert (a stop sells the low, an add at −3 % pays),
  rallies CONTINUE (a target sells the run). The PF lives in the right tail: no stop, no target, the add on the dip.
- **Verdict:** exits do not lift the swing past GF-59's 1.31. The levers left are the SELECTION (GF-44: dv20 \$1–5M ·
  price \$10–30 was 2.03) and the HOLD (the winners still running at 16:00 suggest testing past the close).

## GF-62 — the gap-up swing HELD PAST THE CLOSE, winners and losers apart (2026-11-01, user)

**User:** "test whether holding these trades for a few days would be better than exiting at the close. We should take
into account winners and losers as separate categories." `scripts/equity/gapfader_swing_hold.py` →
`data/equity/gapfader/swing_hold.md`. The calm book's 10:00 unit; the holder's return on daily_adjusted (raw P, causal n
and cum_div; no split fell inside any hold); a winner / loser = the trade's net at D's close (52 % / 48 %).

**What the hold adds after D's close:**

| exit | all | WINNERS at the close: mean · PF | LOSERS at the close: mean · PF |
|---|---|---|---|
| D+1 open | +0.19 % (1.36) | +0.03 % · 1.05 | **+0.37 % · 1.90** |
| D+1 close | +0.30 % (1.23) | +0.22 % · 1.16 | +0.38 % · 1.33 |
| D+3 close | +0.44 % (1.23) | +0.38 % · 1.19 | +0.50 % · 1.28 |
| D+5 close | +0.36 % (1.15) | +0.22 % · 1.09 | +0.52 % · 1.22 |

**The whole trade (10:00 → the exit):**

| policy | mean | net PF | 2016–20 / 2021–26 | years < 1 | p1 | worst |
|---|---|---|---|---|---|---|
| out at D's close | +0.325 % | 1.274 | 1.26 / 1.29 | 3/11 | −9.6 % | −58.8 % |
| **hold all to D+1's open** | +0.518 % | **1.426** | 1.34 / 1.53 | **0/11** | −9.8 % | −66.2 % |
| hold all to D+1's close | +0.622 % | 1.374 | 1.34 / 1.41 | 0/11 | −13.4 % | −67.0 % |
| hold all to D+3's close | +0.768 % | 1.354 | 1.33 / 1.38 | 1/11 | −17.7 % | −73.4 % |
| hold all to D+5's close | +0.687 % | 1.263 | 1.22 / 1.31 | 1/11 | −19.8 % | −75.5 % |
| hold the LOSERS to D+1's open, winners out at the close | +0.499 % | 1.436 | 1.33 / 1.56 | 1/11 | −9.8 % | −66.2 % |
| hold the WINNERS to D+3's close, losers out at the close | +0.528 % | 1.301 | 1.33 / 1.27 | 2/11 | −12.2 % | −58.8 % |

- **The overnight is where the hold pays, and it pays on the LOSERS:** a name down at the close gains +0.37 % to the next
  open (PF 1.90; −2 … 0 % at the close: PF 2.01) — the OVERNIGHT REVERSAL (S43bq, the LongSnoozer's mechanism), not
  the winners running. Small winners (0 … +5 %) add nothing overnight (PF 0.93–0.99).
- **Only the BIG winners keep running:** > +5 % at the close adds +1.1 % by D+3 (PF 1.35–1.41); 240 trades in 10 years.
- **Best:** hold everything to D+1's open (MOO): PF 1.274 → 1.426, mean +0.33 → +0.52 %, no losing year, the tail
  unchanged at p1 (the worst trade −58.8 → −66.2 %). Longer holds add mean but widen the tail (p1 −13 … −20 %) at a
  lower PF.
- ⚠ Overnight it is a carry: it needs overnight buying power (Reg T, not the intraday 4×) beside FlushFader's carries.

## GF-63 — the overnight loser reversal: partly the Snoozers' last hour, and ONLY on the calm tape (2026-11-01, user)

**User:** "Maybe it is a different pattern. Snoozers only look at declines in the last hour. Besides looking into that,
I am curious if the loser reversal effect is also present on stocks whose tape isn't calm during the first 30m."
`scripts/equity/gapfader_overnight_reversal.py` → `data/equity/gapfader/overnight_reversal.md`. GF-57's held gap-ups
with rvol30 ≥ 1 bought at 10:00; a loser = net ≤ 0 at D's close; the overnight = the holder's return close(D) →
open(D+1); the last hour = the close / the 15:00 minute vwap − 1.

| overnight PF (n) · 2016–20 / 2021–26 | CALM | NOT calm |
|---|---|---|
| winners at the close | 1.05 (1,408) · 1.08 / 1.02 | **1.23** (2,371) · 1.61 / 1.09 |
| **losers at the close** | **1.90** (1,293) · 1.41 / 2.46 | 0.90 (3,254) · 1.15 / 0.82 |
| losers · last hour fell ≥ 2 % | 4.01 (83) · 2.77 / 4.77 | 1.06 (937) |
| losers · last hour fell 0.5–2 % | 1.86 (392) | 1.24 (636) |
| losers · last hour flat ±0.5 % | 1.74 (607) | 1.04 (570) |
| losers · last hour rose > 0.5 % | 1.38 (211) · 0.59 / 2.36 | **0.63** (1,111): −1.39 % a night |
| losers · down by 15:00, NOT falling in the last hour | **1.62** (775) · 1.12 / 2.21 | 0.70 (1,660) |
| losers · last hour < −0.5 % (the Snoozers' shape) | **2.33** (475) · 1.81 / 2.87 | 1.10 (1,573) |
| losers · net ≤ −5 % | 2.00 (173) · 0.97 / 3.57 | **0.76** (1,975): −0.93 % a night |
| losers · net −5 … 0 % | 1.72–2.01 (1,120) | 1.32–1.42 (1,279) |

- **Calm: TWO effects stacked.** The Snoozers' last-hour decline grades it (PF 4.01 → 1.86 → 1.74 → 1.38 as the last
  hour goes from −2 % to rising), but losers that were down by 15:00 and did NOT fall in the last hour still revert
  (1.62, mean +0.23 %): a DAY-loser reversal beside the Snoozers' pattern. Both are stronger in 2021–26.
- **Not calm: no reversal — MOMENTUM.** The winners keep rising overnight (1.23, +0.65 % a night; rising into the close
  1.32), and the deep losers keep falling (≤ −5 %: 0.76; rising in the last hour but still a loser: 0.63). Only the
  moderate losers (−5 … 0 %) revert (1.32–1.42), and weakly in 2021–26 (1.07–1.15).
- So the first 30 minutes' volatility separates two overnight regimes: a calm open → the day's losers revert; a wild
  open → the day's move continues. ⚠ The non-calm book's intraday leg loses (GF-40: 0.89 at 10:00), so its overnight
  momentum is a separate trade (bought at the close), not an extension of the swing.

**GF-63 b — held for a few days (from D's close; mean % · PF):**

| group | n | D+1 open | D+1 close | D+3 close | D+5 close | D+3: 2016–20 / 2021–26 |
|---|---|---|---|---|---|---|
| CALM · losers | 1,293 | +0.37 · 1.90 | +0.38 · 1.33 | +0.50 · 1.28 | +0.52 · 1.22 | 1.14 / 1.42 |
| CALM · losers, the Snoozers' shape | 475 | +0.61 · 2.33 | +0.48 · 1.32 | +0.85 · 1.40 | **+1.17 · 1.45** | 1.08 / 1.72 |
| CALM · the day-loser | 775 | +0.23 · 1.62 | +0.32 · 1.32 | +0.27 · 1.16 | +0.12 · 1.06 | 1.15 / 1.17 |
| CALM · winners | 1,408 | +0.03 · 1.05 | +0.22 · 1.16 | +0.38 · 1.19 | +0.22 · 1.09 | 1.26 / 1.12 |
| NOT calm · winners | 2,371 | **+0.65 · 1.23** | −0.69 · 0.87 | −1.83 · 0.77 | **−2.38 · 0.75** | 0.72 / 0.79 |
| NOT calm · losers | 3,254 | −0.32 · 0.90 | −1.37 · 0.75 | −1.98 · 0.76 | **−2.48 · 0.75** | 0.65 / 0.79 |
| NOT calm · losers net ≤ −5 % | 1,975 | −0.93 · 0.76 | −2.36 · 0.64 | −3.72 · 0.62 | **−4.64 · 0.61** | 0.45 / 0.69 |

- **Calm:** the day-loser reversal is an OVERNIGHT effect (PF 1.62 → 1.06 by D+5); the Snoozers' shape keeps
  paying for days (+1.17 % by D+5, PF 1.45, 1.72 in 2021–26). The winners stay mildly positive.
- **Not calm: the multi-day drift is DOWN for everyone.** The winners' overnight pop (+0.65 %) is the high: by D+5
  they are −2.4 %, the losers −2.5 %, the deep losers −4.6 % (a long PF 0.61–0.77 in both halves). A wild-open,
  heavy-volume gap-up is a multi-day SHORT from its close (GF-4's heavy-volume gap-ups fade; GF-41's failed gap-down
  short) — parked with the shorts (borrow; the user's longs-only ruling).

## GF-64 — the gap short collector's thresholds: premarket rvol at 09:25, first-30-minute rvol at 10:00 (2026-11-05, user)

**User:** "What should the minimum 60d median volume be and what should the premarket rvol and first 30m rvol be?" The
collector (private Oms, uncommitted) asks the borrow desk about heavy-volume names at 09:25 (premarket volume only, either
direction; the weak-premarket gap-ups are left out: their imbalance lines belong to the live GapFader) and at 10:00 (the
09:30–10:00 volume). `scripts/equity/gapshort_thresholds.py` → `data/equity/gapfader/gapshort_thresholds.md` (every
cell: PF, mean, trades a year, PF 2016–20 / 2021–26). rvol on the 60-session MEDIAN (GapFader's vol60_med / dv60_med; not
episode-partitioned here). Gross, no borrow fee: the collector is what will price the borrow.

**How many a day** (the live Oms's premarket.csv, every ticker's premarket volume to the 09:29 cutoff, 6 days 10-23 ..
11-04, every listing, price ≥ \$1; median (min–max)):

| dv60_med floor | rvol_pm ≥ 0.1 | ≥ 0.25 | ≥ 0.5 | ≥ 1 | ≥ 2 |
|---|---|---|---|---|---|
| none | 166 (112–217) | 81 (65–92) | 50 (40–64) | 32 (29–37) | 22 (20–27) |
| \$500k | 60 (31–102) | 22 (12–28) | 10 (8–13) | 6 (4–6) | 3 (1–5) |
| \$1M | 50 (24–88) | 15 (6–21) | 4 (2–8) | 3 (1–4) | 2 (0–3) |

Most heavy-premarket names are illiquid (none vs \$500k: 32 vs 6 a day at rvol ≥ 1). 70–75 % of them gap ≥ 2 % (3 live days
with opens) — the census holds only those; the other quarter is unscored.

**09:25 → short the open, cover at the close** (dv60_med ≥ \$500k; the census, gaps ≥ 2 %, 2016-08 .. 2026-09):

| rvol_pm (median) | gap-UP: PF · mean · /yr (halves) | gap-DOWN |
|---|---|---|
| 0.1–0.25 | 0.99 · −0.04 % · 1,850 (1.04 / 0.97) | 1.07 · +0.20 % · 1,438 (1.14 / 1.05) |
| 0.25–0.5 | 0.98 · −0.06 % · 721 (1.12 / 0.94) | 1.19 · +0.55 % · 586 (1.32 / 1.15) |
| 0.5–1 | 1.22 · +0.77 % · 404 (1.32 / 1.18) | 1.27 · +0.84 % · 341 (1.30 / 1.26) |
| 1–2 | 1.35 · +1.33 % · 266 (1.79 / 1.21) | 1.34 · +1.16 % · 196 (1.37 / 1.33) |
| ≥ 2 | 1.57 · +2.76 % · 503 (1.78 / 1.52) | 1.39 · +1.64 % · 187 (1.63 / 1.33) |
| **≥ 0.5** | **1.42 · +1.75 % · 1,173 (1.61 / 1.37)** | **1.32 · +1.14 % · 723 (1.41 / 1.30)** |

- The gap-up fade starts at rvol_pm 0.5 (below it: flat, every floor); the gap-down follow already at 0.25 (1.19) and
  rises with the volume. The edge is MONOTONE in the premarket volume on both sides.
- Without a floor the low bands look better (gap-up 0.1–0.5: 1.06–1.08) — the illiquid names, where a borrow is least
  likely. Above \$500k the floors change little (\$1M ≥ 0.5: 1.38 / 1.26). ⚠ Gap-downs at rvol ≥ 2 fade with the floor
  (\$1M 1.15, \$5M 0.97): a liquid name crashing on huge volume bounces.

**10:00 → short the first 1s vwap at/after 10:00, cover at the close** (dv60_med ≥ \$500k; rvol30 = 09:30–10:00 volume /
vol60_med):

| rvol30 | gap-DOWN ≤ −4 % failed / held / all | gap-UP ≥ 4 % failed / held (rvol_pm ≥ 0.2 only: GF-10's sample) |
|---|---|---|
| < 0.25 | 1.53 / 1.22 / 1.33 — but 2016–20 only (2.30 / 0.97) | 0.88 / 1.03 (≈ 15 / yr) |
| 0.25–1 | 1.03–1.04 / 0.94–1.10 | 0.70–1.00 / 0.22–1.00 |
| **≥ 1** | **1.14 · +0.38 % / 1.18 · +0.42 % / 1.16 · +0.40 %, 1,544 / yr (1.21 / 1.13)** | **1.26 · +0.81 %, 524 / yr (1.40 / 1.21)** / 1.02 |

- At 10:00 the line is rvol30 ≥ 1: below it nothing holds since 2021 (the low-volume gap-down "edge" is 2016–20 only).
- Gap-downs: held or failed barely matters (1.18 / 1.14). Gap-ups: only the FAILED ones (1.26); a heavy-volume gap-up that
  held its open is flat (1.02).
- The 10:00 means are small (+0.4–0.8 % gross): a \$0.12 / share locate (11-04's typical quote) is 1.2 % of a \$10 stock —
  the borrow decides these, which is what the collector measures.

## GF-65 — exit at the SHORT-TERM HIGH instead of the 10:00 time stop: worse in the model, no better than the live maker (2026-11-05, user)

**User:** "if the executions really lag the live model badly, we should consider exiting at the 1m–5m highs ... resting
orders at the short term highs instead of chasing down ... after 10 ET ... also after 9:45 ET". `scripts/equity/
gapfader_exit_highs.py` → `data/equity/gapfader/exit_highs.{md,parquet}`. The production book (GF-54 gates, PF−1 > 0),
37,818 trades 2016-08 .. 2026-09, entry at the official open, net of 0.4c / share; the target (50 % of the gap) rests all
day in every variant; hiN@S = from S also a resting sell at the N-minute high (the max of the prior N × 60 s of 1s vwaps),
following it, filled AT it when a 1s vwap trades above it; neither by 15:59:59: the last vwap.

| exit | PF | 2016–20 / 2021–26 | mean % | median % | sized Σ (vs base) |
|---|---|---|---|---|---|
| **base (target, else the 10:00 vwap)** | **1.565** | 1.45 / 1.66 | +0.63 | +2.02 | 20,598 |
| hi1@10:00 | 1.471 | 1.33 / 1.60 | +0.55 | +2.01 | 18,056 (−12 %) |
| hi5@10:00 | 1.439 | 1.29 / 1.58 | +0.53 | +2.03 | 17,565 (−15 %) |
| hi1 … hi5 @09:45 | 1.23–1.24 | **0.97–0.99** / 1.49–1.50 | +0.28 | +1.0–1.2 | 10.7–11.1k (−47 %) |
| target, else the close | 1.247 | 1.02 / 1.53 | +0.43 | +2.28 | 13,164 (−36 %) |

- **From 09:45: no.** It gives back the 09:45–10:00 recovery, where the target fills (47 % → 41 % of trades); 2016–20 < 1.
- **From 10:00: mildly worse (−12 % / −15 %), the same ADVERSE SELECTION as every dip / stop study here.** Most of the
  19,937 non-target trades tick through the high within a minute or two at about the 10:00 price (hi1: median wait 55 s;
  waits < 30 s +0.04 % vs the 10:00 vwap); the ones that do not are still sliding and fill far lower (hi5, waits of
  5–30 min: −0.67 %; over 30 min: −3.97 %). Net vs the 10:00 vwap: hi1 −0.15 %, hi5 −0.19 % per non-target trade.
- **Against the LIVE maker** (the Oms's 10:00 exit, 38 exits 10-26 .. 11-04, exec_day.py): −23 bp mean vs the model's
  10:00 vwap, median +3 bp, −\$32 — the mean is three falling names (NIVF −463 bp, LIME −314, LSTR −271), the ones a resting
  high would fill badly too. Live maker ≈ resting high, within the noise of 38 exits; the model prefers neither.
- **GapFader's live execution vs the model, all 62 live trades:** entries exact (the cross), targets exact, the 10:00
  exits −\$34 in all (model +\$109, live +\$75). It does not lag the model badly. ⚠ Found here: exec_day.py counted a
  target filled on the 1s bar's HIGH above it, where r1 needs a VWAP above it (AIBZ 10-30: one print AT 3.19, the target
  rounded up to the tick; our resting limit did not fill, and r1 does not count it) — fixed 2026-11-05, so the live gap
  on targets (−\$57) was the script's, not the execution's.
- ⇒ **Keep the 10:00 time stop and the maker.** A resting order at the short-term high would match the model by
  construction, but the model it would match is worse.

## GF-66 — crowded gap-down days: keep the −4 % floor (2026-11-05, user)

**User (a sell-off morning):** "I bet today we'll have a lot of stocks gapping down over 4%. We'll have to look into whether
tightening up the requirement so that we're buying stocks down 10% on days like this would be better."
- Script: `scripts/equity/gapfader_crowded_days.py` → `data/equity/gapfader/crowded_days.md`.
- Book: production's (GF-54), 37,818 trades from 2016-08 to 2026-09; r1 net of costs; sized = Σ units × r1.
- Both day measures are known at the open: the CROWD (the number of names the book takes that day) and SPY's opening gap.
- Cells: PF · mean r1 · trades.

| day | days | all depths | −4..−6 % | −6..−10 % | ≤ −10 % | sized Σ: ≤ −10 % only vs all |
|---|---|---|---|---|---|---|
| crowd 1–3 | 797 | 1.63 · +0.73 % | 1.94 · +0.78 % | 1.45 · +0.69 % | 1.20 · +0.46 % | 82 vs 1,249 |
| crowd 4–9 | 934 | 1.50 · +0.63 % | 1.49 | 1.48 | 1.58 | 499 vs 3,534 |
| crowd 10–19 | 399 | 1.36 · +0.51 % | 1.42 | 1.42 | 1.16 | 186 vs 2,599 |
| crowd 20–39 | 155 | 1.24 · +0.36 % | 1.30 | 1.33 | 1.03 | 105 vs 1,447 |
| **crowd 40+** | 119 | **1.76 · +0.70 %** | 1.61 | 1.79 | **2.38 · +1.98 %** | 2,537 vs **11,793** |
| **SPY gap ≤ −1 %** | 119 | **1.82 · +0.74 %** | 1.69 | 1.83 | **2.38 · +1.95 %** | 2,382 vs **11,602** |
| SPY −1 .. −0.3 % | 383 | 1.55 · +0.63 % | 1.52 | 1.63 | 1.55 | 438 vs 3,326 |
| SPY flat (±0.3 %) | 1,232 | 1.32 · +0.45 % | 1.35 | 1.34 | 1.22 | 449 vs 3,829 |
| SPY ≥ +0.3 % | 670 | 1.29 · +0.46 % | 1.34 | 1.38 | 1.08 | 140 vs 1,865 |

- **A market-wide gap-down is GapFader's BEST kind of day, not its worst.** SPY gapping down 1 % or more makes PF 1.82, against
  1.32 on a flat open. A 40+-name crowd makes 1.76. The same holds in every era: the 20+-name days make 1.59 / 1.67 / 1.59 in
  2016–19 / 2020–22 / 2023–26.
- The deep (≤ −10 %) names are the best cell on those days (2.38), **but alone they would keep only about a fifth of the
  profit** (2,537 of 11,793 sized). The −4..−10 % names carry the rest at PF 1.6–1.8.
- The weak days are the MIDDLE crowds (10–39 names, 1.24–1.36), and there the deep names are no better (1.03–1.16).
- 23 % of the 274 days with 20+ names lose. The worst was 2020-03-12 (1,252 names, SPY −6.7 %, −1,104 sized); the
  ≤ −10 % subset made +40 that day.
- **Depth matters ONLY on market gap-down days** (user: "Didn't you find out that deeper gaps don't really improve the PF ...
  Is it the case that deeper gaps are only better on deep selloffs like today's?" — yes). PF by depth, −4..−6 % / −6..−10 % /
  ≤ −10 %:

  | SPY's opening gap | days | −4..−6 % | −6..−10 % | ≤ −10 % |
  |---|---|---|---|---|
  | all days | 2,404 | 1.53 | 1.59 | 1.62 (the earlier finding: depth is flat) |
  | **≤ −1 %** | 119 | 1.69 | 1.83 | **2.38** |
  | ≤ −1 %, without March 2020 | 111 | 1.96 | 3.11 | **3.05** |
  | ≤ −1 %, 2023–26 | 39 | 1.57 | 2.56 | 2.65 |
  | −1 .. −0.3 % | 383 | 1.52 | 1.63 | 1.55 |
  | **> −0.3 % (a normal open)** | 1,902 | 1.35 | 1.35 | **1.16** |

  - Day-clustered, the ≤ −10 % names beat the −4..−6 % names on 69 % of the 77 such days that have both, by a median
    +1.76 pp. The effect is not one day: it is weaker in 2016–19 (25 deep trades).
  - Mechanism, plausibly: on a market sell-off part of every stock's gap is the market (premarket liquidation, beta), and that
    part reverts. On a quiet day a −10 % gap is the stock's own news, and that reverts less.
  - The flat average hid two opposite effects. This is a SIZING interaction (depth × SPY's gap, both known by the 09:28 LOO
    deadline from SPY's premarket), not a floor. It is a month-end candidate for the model: up-size the deep names on market
    gap-down days, down-size them on normal opens.
- **QQQ's gap is the better market measure** (user: "It wasn't SPY so much that opened down, but Nasdaq". On 2026-11-05 SPY
  opened −0.17 %, QQQ −1.28 %, IWM −0.10 %; by 10:45 QQQ was −5.4 % on the day).

  | QQQ's opening gap | days | all depths | −4..−6 % | −6..−10 % | ≤ −10 % |
  |---|---|---|---|---|---|
  | ≤ −1 % | 178 | 1.77 | 1.62 | 1.79 | **2.45** |
  | ≤ −1 %, without March 2020 | 170 | 2.12 | 1.84 | 2.80 | **3.29** |
  | ≤ −1 % with SPY > −1 % | 69 | 1.52 | 1.35 | 1.64 | 3.16 (76 trades) |
  | ≤ −1 % with SPY > −0.3 % (2026-11-05's kind) | 3 | 1.41 | 1.25 | 1.90 | — (2) |
  | −1 .. −0.3 % | 456 | 1.50 | 1.58 | 1.53 | 1.18 |
  | > −0.3 % | 1,770 | 1.34 | 1.38 | 1.39 | 1.19 |

  QQQ identifies more market gap-down days than SPY (178 against 119), with the same depth interaction. A sizing model should
  use QQQ's gap, or the deeper of the two. A Nasdaq-only gap-down with a flat SPY is rare: 3 days in ten years.
- **Verdict: no deeper floor on crowded days.** The losses on days like 2026-11-05 come from the market falling AFTER the open,
  between the cross and the 10:00 exit. That is not knowable at the cross.

## GF-67 — sizing with QQQ's premarket gap × the stock's depth (2026-11-05, user)

**User:** "Let's make a sizing model based on the QQQ when the gaps are large. We don't have to freeze the model completely, we
can make minor adjustments to improve our PF. What we must not do is abandon our approach completely."
- Script: `scripts/equity/gapfader_qqq_sizing.py` → `data/equity/gapfader/qqq_sizing.md`.
- **Approach unchanged.** These are new TERMS in GF-54's model: the same logit p, log W and log L by IRLS, the same
  standardisation and winsorisation, units = clip(PF−1, 0.125, 2), and the same scoring code.
- Both new inputs are known at the LOO deadline:
  - depth = ln(−gap_est), the noisy auction estimate;
  - **QQQ's PREMARKET gap at 09:29:25**: its last 1s vwap before the cutoff vs the previous close, as the holder's return,
    capped at 0 above. It matches the official-open gap to ρ 0.999 (median difference 0.016 pp); 183 of the book's 2,404 days
    are ≤ −1 %.
- On 2026-11-05: QQQ 683.34 at 09:29:25 against a previous close of 691.95, **−1.24 %**.

| model (fit 2021–26 unless split) | within 2021–26 (A↔B, units PF−1) | 2016–19 ↔ 2021–26 | OOS 2016–20: units PF · Σ | day PF · Σ (all days) | worst day · 5 worst | units/trade on QQQ ≤ −1 % days / others |
|---|---|---|---|---|---|---|
| **production (GF-54)** | 0.843 | 0.491 | 1.489 · +75.0 | 3.93 · +206 | −11.0 · −15.6 | 0.74 / 0.73 |
| + QQQ | 0.899 | 0.622 | 1.428 · +89.1 | 4.46 · +237 | −24.3 · −30.1 | 1.19 / 0.49 |
| + depth + QQQ + depth × QQQ | 0.870 | 0.636 | 1.564 · +87.5 | **5.25** · +243 | −12.6 · −17.8 | 0.91 / 0.57 |
| + deep10 + QQQ ≤ −1 % + both | 0.870 | **0.667** | 1.566 · +100.3 | 5.22 · **+255** | −15.5 · −22.3 | 1.12 / 0.48 |
| **+ deep10 + deep10 × (QQQ ≤ −1 %)** | 0.843 | 0.537 | **1.591 · +100.3** | 4.60 · +242 | **−11.6 · −16.2** | 0.84 / 0.71 |

(Σ = Σ units × r1 / 100, in units. The worst day is 2020-03-12 for every model.)

**Calibration (fit 2021–26; realised PF−1 without March 2020, which holds 1,287 of the 1,739 deep trades on QQQ-down days).**
Deep gaps (≤ −10 %) on QQQ ≤ −1 % opens realised 2.09: the narrow flags model predicts 2.06, production 0.66, the continuous
interaction 3.22 (overconfident). On normal opens deep gaps realised 0.20: production predicts 0.72, the narrow flags 0.31.
Production gets the deep names wrong in both directions, as GF-66 said.

**What the models add is market exposure on Nasdaq gap-down days.** On 2026-11-05 every variant lost more than production on
the 12 fills (Σ units × return: production −43, continuous interaction −48, the QQQ-main-effect flags −68), because QQQ fell
another 4 % after the open. Any QQQ main effect raises EVERY name on such days, which doubles the worst day (−24 against
−11).

**Recommendation: the narrow flags model** (+ deep10 + deep10 × QQQ ≤ −1 %). It is the minimal adjustment: it only re-sizes
the ≤ −10 % names, up on Nasdaq gap-down opens and down on the rest. The other 92 % keep production's sizing.
- Out of sample on 2016–20 it is the best: units PF 1.489 → **1.591**, Σ +75 → +100.
- All days: Σ +206 → +242.
- The tail is production's: worst day −11.6 against −11.0.
- Its cross-regime score is the weakest of the new ones (0.537), though still above production's 0.491.
- The continuous interaction gains more on day PF (5.25) at a slightly fatter tail, and is overconfident where it upsizes.

### GF-67 → production (2026-11-05, user: "let's go for the narrow flags model. We'll deploy it tomorrow")

- **The coefficients:** `scripts/equity/gapfader_model_v3.py` writes `models/gapfader/gf_coefficients.json`, GF-54's
  model + deep10 + d10xq1, fitted on 2021-01 .. 2026-09 (n = 21,909).
  - 200 pins, stratified 50 per (deep, QQQ down) cell; recomputed from the JSON to 5e-15.
  - Fit-set calibration, predicted against realised PF−1: deep on a QQQ-down open 2.045 / 1.894; deep on a normal open
    0.280 / 0.247; shallow 0.73 / 0.47 and 0.70 / 0.98.
  - GF-54's file is kept as `gf_coefficients_pre_gf67.json`. `gapfader_model_v2.py` now writes `gf_coefficients_gf54.json`,
    so a rerun cannot overwrite production.
  - **Control:** GF-54's three-term model refitted on this book reproduces `gf_coefficients_holder_refit.json` (the 10-31
    holder's-return refit) to 3e-15. Its β differ from the deployed GF-54's by at most 1.6e-4: v3's base terms carry that
    refit.
- **The Oms:**
  - `Engine/GapFader.fs` `Model.size dv60 rvol gap marketGap`: deep10 = gap ≤ −10 % on the decision's own gap (the auction
    price's holder's return); d10xq1 also needs the market gap ≤ −1 %, and nan counts as not down.
  - `MarketGap`: QQQ's last 1s vwap before 09:29:25 over the eligible trades, against its previous close (`priorCloses`,
    which holds ETFs).
  - L1's cutter feeds it QQQ's trades and fixes it at the first frame that reaches 09:29:25. Every frame carries the value
    to the watched workers' `OnClock`. QQQ's trades are subscribed until 09:30 and never enter the universe.
  - `GapDecision.MarketGap` is journaled as `market_gap=`; `--market-ticker` (default QQQ, "" off).
  - Tests: 220 pass, with the pins, the flags' directions and edges, the tracker, the decision, and L1 end to end with
    QQQ's trades and its subscription dropped after 09:30.
  - Controls each fail on purpose: the market term off (3 tests), the cutoff second counted (2), QQQ never unsubscribed (1).
- ⚠ **Replays of the captures before 2026-11-06 hold no QQQ trades.** Their market gap is nan and every open is sized as a
  normal one.

## GF-68 — the 10:00 EXIT: today's maker vs the NBBO step (2026-11-14, user)

**Why.** The user adopted the NBBO step for FlushFader's entries (flushfader_results.md §S49ap-2: every 5 s without a
fill, one tick past max(our price, the visible bid); entries + 5 s, ceiling the signal + 50 bp) and asked for it as the
DEFAULT maker, exits included — "With exits, I am more concerned with GapFader and other systems". Every maker exit is
`MakeSpreadRthOrMoo` (a sell at the ask, following it both ways, uncapped); GapFader's 10:00 time stop uses it, and
live those fills came late (10:01–10:20, week 11-09..13). The exit step has NO floor (user: "The exit shouldn't have a
floor").

**Data** (`scripts/equity/gapfader_exit_cache.py`): GF-54's book, the trades whose target did not fill before 10:00
(tf_50 >= 36000): **20,081** (2016-08 … 2026-09). Massive REST quotes 09:59:50–10:30 per trade (831 MB, 35 min) plus
the standing quote at 10:00 for the 5,438 whose window had none (`--phase pre`); the bulk tape's prints over the same
window (`--phase prints`, 363 MB, 22 min). **Sim** (`scripts/equity/gapfader_exit_sim.py`, 14 s): the sell is run as a
buy in negated prices through flushfader_entry_sim.py's `run`, unchanged — today's maker = its live rule with no cap,
the step = `nbbo-step` with no ceiling. \$1,000 / the cross shares from 10:00:00 + 0.216 s to 10:30; unsold shares
valued at the last print before 10:30. vs the model = vs the book's x_36000, net of venue fees. 20,064 simulated.

| rule | fill model | sold by 10:30 (full / part / none) | median s to fill | vs model bp | p1 / p5 bp | Δ vs today \$ (t, years > 0 of 11) |
|---|---|---|---|---|---|---|
| maker (today) | queue | 15,639 / 348 / 4,077 | 70 | −13.9 | −595 / −287 | — |
| step 3 s | queue | 18,598 / 279 / 1,187 | 36 | −17.0 | −457 / −169 | −\$6,142 (−0.89, 4) |
| step 5 s | queue | 18,456 / 290 / 1,318 | 42 | −14.9 | −457 / −173 | −\$2,081 (−0.35, 5) |
| step 10 s | queue | 18,182 / 322 / 1,560 | 54 | −12.6 | −475 / −187 | +\$2,526 (0.51, 7) |
| **step 30 s** | queue | 17,591 / 379 / 2,094 | 71 | **−11.0** | −521 / −222 | **+\$5,621 (1.79, 9)** |
| maker (today) | lit | 15,819 / 482 / 3,763 | 57 | −11.4 | −581 / −278 | — |
| step 5 s | lit | 18,340 / 423 / 1,301 | 47 | −18.9 | −470 / −187 | −\$14,587 (−2.41, 1) |
| step 30 s | lit | 17,458 / 482 / 2,124 | 65 | −13.5 | −519 / −232 | −\$4,135 (−1.66, 1) |

(hidden = queue for a sell that joins and then steps inside the spread.) The price after 10:00 drifts slightly DOWN
(the last print at 10:30 vs x_36000: mean −2.8 bp, median −6.9 bp), so a slow exit is not paid for by drift.

- **For exits the step is a RISK tool, not a profit one.** It sells far more of the position by 10:30 (unsold 4,077 →
  1,187–2,094 trades) and cuts the tail (p5 −287 → −169…−222 bp; p1 −595 → −457…−521). On the mean it costs at fast
  steps: an exit has no "missed winner" to recover, so each step gives away a tick that today's maker, waiting at the
  ask, might have got.
- **Slow steps are the better trade-off.** 30 s: +\$5.6k behind a queue (+2.9 bp of the notional, 9 of 11 years), −\$4.1k
  in the lit model; 5 s: −\$2.1k / −\$14.6k. The fill model decides the sign, as for the entries; live's late 10:00 fills
  (median about a minute or more) sit closer to the queue model.
- Candidate for GapFader's 10:00 exit: the step at 30 s (or 10 s), NOT the entries' 5 s. No taken shares appear in any
  rule (the visible bid never rose onto a stepped ask before a print filled it).

## GF-69 — the 10:00 time-stop exit at the \$5k VWAP (2026-11-21, user)

**Why.** The live review (the private repo's `exec_day.py`) moved its model fill to the **\$5k VWAP**: the 1s bars after
the signal accumulated until their dollar volume reaches \$5k. ZSQR 2026-11-20's 10:00 exit had been modelled at 1.71,
one 100-share print at 10:02:09, while ZSQR traded 1.63–1.68 (live sold 1.66). The user asked how the book's PF, net and
pf1 change under the same exit.

**Method** (`scripts/equity/gapfader_exit_dv5k.py` → `data/equity/gapfader/exit_dv5k.{md,parquet}`):
- **The book:** GF-67's, which is GF-54's 38,052 trades. The 17,971 target trades are unchanged.
- **The time-stop exits:** for the 20,081 time-stop trades, the exit is the VWAP of GF-68's cached prints. It uses
  the 1s-bar rule `bar_ok`, from 10:00:00 until price × size ≥ \$5k, capped at 10:30.
- **Coverage:** 20,030 reached \$5k by 10:30, 40 fell short (the VWAP of what traded), and 11 had no print (x_36000 kept).
- **Time to \$5k from 10:00:** p50 11 s · p90 154 s · p99 765 s.
- **pf1:** production's v3 model. The refit machinery reproduces the deployed coefficients exactly (max |Δβ| 0).

**The exit's change** (new − old, bp of the entry): mean −0.3 · median +0.0 · p5 −44 · p95 +43; 2.7 % move more than 100 bp.

| period | n | flat PF old → new | Σ r % old → new | units PF (deployed pf1) old → new | units PF, pf1 refit on the new exits | Σ units·r old → refit |
|---|---|---|---|---|---|---|
| all | 38,052 | 1.566 → 1.564 | +23,950 → +23,896 | 1.760 → 1.758 | 1.758 | +24,245 → +24,216 |
| 2016–19 | 4,960 | 1.272 → 1.271 | +1,993 → +1,983 | 1.336 → 1.334 | 1.335 | +1,770 → +1,757 |
| 2020 | 11,183 | 1.562 → 1.557 | +6,867 → +6,818 | 1.705 → 1.701 | 1.703 | +8,259 → +8,274 |
| 2021–23 | 11,027 | 1.570 → 1.562 | +7,034 → +6,968 | 1.788 → 1.774 | 1.775 | +6,600 → +6,515 |
| 2024–26 | 10,882 | 1.773 → 1.782 | +8,056 → +8,127 | 2.163 → 2.182 | 2.179 | +7,617 → +7,670 |

**pf1 refit on the new exits (2021+):**
- **Distribution:** p10 / p50 / p90 / mean go from 0.218 / 0.670 / 1.264 / 0.716 to 0.222 / 0.668 / 1.261 / 0.715.
- **Agreement:** ρ with the deployed pf1 is 0.9997.
- **Coefficients:** every multiplier moves by ≤ 0.005.

**Reading.**
- **No change.** The \$5k exit moves the flat PF by −0.002, the net by −0.2 %, and pf1 not at all.
- **ZSQR's stray-print exit is rare in the book.** The \$500k dv60_med floor keeps the names liquid enough that \$5k
  trades in 11 s at the median. The few large moves (2.7 % > 100 bp) are symmetric: p5 −44 / p95 +43 bp.
- **Production's coefficients stand.** The 1s-vwap exit is not biasing the backtest. Thin live names like ZSQR sit in
  the book's far tail, and the live review's \$5k model handles them.

### GF-69 → production (2026-11-21, user: "put in the refit while we're at it and then deploy")

`gapfader_model_v3.py` (now `--exit dv5k` by default; `--exit first-bar` gives GF-67's outcome) refits production's v3
model on the \$5k-VWAP exits. GF-67's file is kept as `gf_coefficients_pre_gf69.json`.
- **What moved:** the design (winsor bounds, means, SDs) is unchanged; only the betas moved, by at most 0.007.
- **pf1:** the fit-mean PF−1 goes from 0.7158 to 0.7151. The 200 pins recompute from the JSON to 4.4e-15.
- **The engine:** the Oms's `Engine/GapFader.fs` betas were updated, and the pins pass.
- **AMAT 2026-10-30's NoEdge pin:** PF−1 moves from −0.0292 to −0.0203, still below 0, so still skipped (pf1 ≤ 0 → NoEdge since 2026-11-04).
- **The standing rule from now on (user):** every modelled entry and exit fill, in every system, is the \$5k VWAP after
  the signal. The Fader systems' existing models stay as they are.

## GF-71 — the research model FORWARD over the live period (2026-12-05, user)

**User:** "how would the research model have done during this period?" (the Oms's own record is distorted: no rotation
until 11-10, no cushion until 11-21). `scripts/equity/gapfader_forward.py` → `data/equity/gapfader/forward.md`: the book's
definition rebuilt from a forward census (`gapfader_census.py --from 2026-08-03 --to 2026-12-04 --out-dir
data/equity/gapfader/forward`): GF-54's gates, the production model as `models/gapfader/gf_coefficients.json` specifies it,
GF-69's exit. The book's auction-noise draw is NOT reproduced (the exact open gap is used; see below).

**Control:** on 08-03 … 09-04 (in the book) the rebuild has 305 trades against the book's 309, 284 in common, identical
returns on the common ones (|Δr| median 0) and the same exit type on all; mean +0.89 % vs +0.94 %.

| period | trades | days | mean | PF | units PF | target share | target / 10:00 mean |
|---|---|---|---|---|---|---|---|
| 08-03 … 09-04 (in the book) | 305 | 24 | +0.89 % | 2.02 | 2.19 | 56 % | +2.87 / −1.64 |
| 09-08 … 10-23 (after the book, before live) | 364 | 32 | +0.23 % | 1.25 | 2.17 | 33 % | +2.72 / −1.01 |
| **10-26 … 12-04 (live)** | **1,080** | 28 | **+0.36 %** | 1.33 | 1.77 | 40 % | +2.97 / −1.40 |

The live period by pf1: < 0.5 +0.02 % (552) · 0.5–1 +0.22 % (344) · 1–1.5 +1.44 % (127) · ≥ 1.5 +1.98 % (57); by depth:
dv60_med < \$2M +1.24 % (target 64 %) … ≥ \$50M −0.05 % (target 26 %). The daily mean was positive on 21 of 28 days.

**Where the live system's trades sat in it** (the forward book's 1,080 live-period trades, by what the Oms did with them):

| the Oms | trades | research mean | PF | target | median pf1 | median dv60_med |
|---|---|---|---|---|---|---|
| traded | 121 | **−0.03 %** | 0.98 | 45 % | 0.68 | \$6.3M |
| refused: the cap (Cap) | 374 | +0.25 % | 1.22 | 35 % | 0.43 | \$25M |
| refused: TooSmall | 121 | −0.29 % | 0.80 | 23 % | 0.13 | \$206M |
| sent, the LOO unfilled | 6 | +2.93 % | inf | 100 % | 1.19 | \$0.7M |
| never a candidate: not watched (no GapDecisionRow) | 231 | +0.71 % | 1.71 | | | \$13M |
| never a candidate: InCushion (−5 % limit, from 11-21) | 90 | −0.20 % | 0.80 | | | \$24M |
| never a candidate: **GapTooSmall** (indicator gap > −4 % at 09:29:25) | 78 | **+1.78 %** | 5.86 | | | \$7.5M |
| never a candidate: NoAuctionPrice (XASE: IBKR gives none) | 55 | +0.79 % | 2.37 | | | \$3.9M |

- **GapTooSmall is the rebuild's lookahead:** the indicator showed −3.2 % (median) and the stock OPENED at −4.5 %.
  Without those 78 the forward mean is ≈ +0.25 %. ⚠ **The book's auction noise is too small:** over 1,155 watched
  gap-downs, |open / indicator − 1| has median 0.48 pp and p90 1.96 pp live, against the book's draw (median 0.10, p90
  0.65). The open gap minus the indicator gap: median +0.21 pp, p90 +1.49 pp. So the book selects on a gap closer to the
  realised open than live can — a mild lookahead in its favour, to be quantified.
- **The research exit is more optimistic than the live review's model ON THE SAME TRADES:** on the 121 traded ticker-days,
  research −0.03 % vs exec_day's model −0.38 % vs live −0.45 % (live ≈ its model: execution is not the gap). 8 trades
  "hit the target" in research's 1s corpus but not in Massive's 1s aggregates nor live — BUUU 12-04 research +2.0 % vs
  live −13.7 %; INVZ 12-04 +2.0 % vs −17.5 % — and BBNX 10-28 / GIBO 12-02 have a research "open" that is not the cross
  (a print before it). GF-70 (lit-only targets on the whole book) is the test of the first.
- **Reading so far:** in the live period the research model was positive (+0.25 … +0.36 % a trade) but at half the
  book's 2024–26 rate (+0.75 %); its edge sits in the thin, high-pf1 names whose target fills are exactly what GF-70
  questions; the live system took a weak slice of it (−0.03 % in research's own terms), refusing the deep names and never
  seeing 231 + 55 of its trades (the watch list, XASE).

## GF-70 — the execution-realistic target: LIT prints, and lit volume ≥ our size (2026-12-05, user)

The study GF-51/52 named and never ran. `scripts/equity/gapfader_lit_target.py` → `data/equity/gapfader/lit_target.md`
(`lit_target/scored.parquet`): every book trade's 09:30–10:30 tape (bulk trades; lit = exchange ≠ 4, the fill sims'
condition rule), the target re-scored four ways; a missed target exits at the \$5k VWAP from 10:00. The reconstruction of
the book's own rule (r1) agrees with its exits on 99.62 % of the 38,052 trades.

| target rule | target share | mean | PF |
|---|---|---|---|
| the book (a 1s VWAP above the target) | 47.2 % | +0.63 % | 1.56 |
| any fillable print above (TRF included) | 51.2 % | +0.81 % | — |
| **a LIT print above** | 45.3 % | **+0.60 %** | 1.53 |
| **lit shares above ≥ our size** (\$1,500 / open) | 39.3 % | **+0.41 %** | 1.35 |

By depth (book → lit → litvol, mean %): dv60_med < \$2M 1.02 → 0.91 → 0.56 · \$2–10M 0.58 → 0.55 → 0.31 · \$10–50M
0.49 → 0.49 → 0.37 · ≥ \$50M 0.50 → 0.50 → 0.49. By year, litvol stays positive in every year but 2023 (−0.25 %);
2025 +0.31 %, 2026 (to 09-04) +0.50 %.

- **Off-exchange prints are NOT the book's problem** (lit-only costs 0.03 pp). **Odd lots and thin volume are:** requiring
  lit volume for our size costs 0.21 pp overall and 0.46 pp in the thinnest band — the thin names stay the best band, at
  about half their book rate. The liquid names are untouched.
- **The live-period mismatches (GF-71) are exactly this class:** BUUU 12-04's research "target" was ONE 1-share lit print
  at 4.29 (our size 348); INVZ 12-04's 57 lit shares, mostly in the opening second before our sell existed (size 232);
  GANX 11-12 TRF only (117 sh, no lit print); BBNX 10-28 research's "open" was a print before the cross. TANH / USDE were
  real (lit volume ≥ our size; live sold at the target).
- Litvol is conservative (a fill AT the target from the queue is not counted; our sell rests from 09:30:01), so the
  realistic book is between +0.41 and +0.60 % a trade.

**The live period against it** (GF-71's forward book; live = the private repo's gf_live.py):

| | research, all | research, gap ≤ −5 % | live |
|---|---|---|---|
| 10-26 … 11-20 | 746 · +0.42 % · PF 1.35 | 431 · +0.51 % | 103 · −0.44 % · PF 0.77 |
| 11-23 … 12-04 (the −5 % cushion live) | 334 · +0.21 % | 145 · +0.58 % · PF 1.77 | 30 · −0.76 % · PF 0.60 |

The live trades trail research's same-period book by ≈ 1 pp a trade; the fill realism explains ≈ 0.2–0.5 pp of it, the
open-vs-indicator lookahead (GF-71) some more, and the rest is the live SELECTION (research scores the 121 trades live
took at −0.03 %).

## GF-72 — the book WITHOUT the open-gap lookahead (2026-12-05, user)

**Why.** The book selects and sizes on the gap at the OPEN; the Oms decides at 09:29:25 on the auction indicator, and its
LOO at the −4 % price fills only if the stock opens there. GF-71: the book's noise for that (median 0.10 pp) is a fifth
of the live indicator's error (0.48 pp), and on the live period's eligible names research's outcome was +0.06 %.

**The proxy** for the indicator (which has no history): the VWAP of the 1s bars 09:28:25 … 09:29:25 (else the last
premarket 1s vwap). On the live days (1,555 watched Nasdaq gap-downs with a real auction price), the error against the
OPEN: the proxy median 0.43 pp / p90 1.66, the live indicator 0.44 / 1.75, the last print 0.66 / 2.92. The indicator is
biased deep (−0.21 pp vs the open; the proxy +0.06); the two agree on "≤ −5 %" on 82 % of names.

`scripts/equity/gapfader_preopen.py` → `data/equity/gapfader/preopen.md` (`preopen/pool.parquet`): the census to 12-04
(+ the forward census), the GF-54 gates and the production model on the same pipeline for all three selections; the
book's exit (1s-vwap target; GF-70: lit-volume fills cost ≈ 0.2 pp).

| selection | trades | mean | PF | 2024 … 2026-09 | 09-08 … 12-04 (after the book) |
|---|---|---|---|---|---|
| A — the open gap ≤ −4 %, pf1 on it (the book's lookahead) | 29,331 | +0.76 % | 1.76 | +0.76 % · 1.82 | +0.32 % · 1.31 |
| **B — pre-open ≤ −5 %, LOO −4 % (the Oms since 11-21)** | 10,335 | **+0.57 %** | 1.43 | **+0.78 % · 1.70** | +0.35 % · 1.31 |
| C — pre-open ≤ −4 %, LOO −4 % (the Oms before) | 16,147 | +0.50 % | 1.42 | +0.58 % · 1.54 | +0.09 % · 1.08 |

(A on this pipeline has 27,887 trades to 09-04 against the book's 38,052, 22,779 in common, mean +0.78 % vs +0.63 %: a
different pool construction, the same trade; the A/B/C comparison is on one pipeline.) By year B is positive in all but
2023 (−0.82 %, as the book's weakest year). pf1 still ranks without the lookahead: B's top quartile 2024–26 +1.29 %,
after the book +1.05 %. The cushion is confirmed: B beats C in every era.

**The edge survives realistic information** — B ≈ the book in 2024–26 — and the per-day pick the Oms makes, top N by pf1
from B: 2024–26 top 5 +0.65 % · top 8 +0.71 % · top 12 +0.71 %; after the book +0.75 / +0.49 / +0.63 %; **the live period
(10-26 … 12-04) top N = live's daily count: +0.61 %, PF 1.41 (112 trades)** — against live −0.45 %. Only 61 of the 133 live
trades are in B (B's outcome for them +0.06 %, live −0.31 %): deciding on the INDICATOR picks other names than deciding on
the premarket VWAP — on the live days the indicator-eligible pool made +0.06 % (GF-71's Trade verdicts), the
proxy-eligible pool +0.40 %. ⏭ The decision input (indicator, the 1-minute premarket VWAP, or both) is the next test.

## GF-73 — today's rule (GF-72 B) with REALISTIC target fills: the pf1 pick is the problem (2026-12-05, user)

`scripts/equity/gapfader_preopen_lit.py` → `data/equity/gapfader/preopen_lit.md` (`preopen_lit/scored.parquet`): GF-72's
B trades (10,335) with the target re-scored on the bulk tape (GF-70's rules; `litvol1s` = lit shares above the target ≥
our \$1,500 size, counting only prints from 09:30:01, after our sell can exist).

| B | n | book (1s vwap) | lit | litvol | **litvol1s** | PF book → litvol1s |
|---|---|---|---|---|---|---|
| all | 10,335 | +0.56 % | +0.54 % | +0.42 % | **+0.41 %** | 1.43 → 1.30 |
| 2016–20 | 3,628 | +0.64 % | +0.69 % | +0.60 % | +0.59 % | 1.51 → 1.46 |
| 2021–23 | 2,465 | +0.18 % | +0.16 % | +0.01 % | **+0.00 %** | 1.11 → 1.00 |
| 2024 … 2026-09 | 3,641 | +0.78 % | +0.70 % | +0.58 % | +0.56 % | 1.70 → 1.48 |
| 09-08 … 10-23 | 130 | +0.19 % | | | +0.10 % | |
| 10-26 … 12-04 (live) | 471 | +0.40 % | +0.28 % | +0.11 % | +0.08 % | 1.34 → 1.06 |

**By depth (litvol1s): the gradient REVERSES** — dv60_med < \$2M +0.08 % (book +0.48 %, target 50 % → 32 %) · \$2–10M
+0.37 % · \$10–50M +0.47 % · ≥ \$50M **+0.55 %, PF 1.57** (book +0.57 %: untouched).

**The Oms's pick, top N a day by pf1 (litvol1s):**

| era | top 5: book → realistic | top 8: book → realistic |
|---|---|---|
| 2016–20 | +0.38 → +0.32 % | +0.45 → +0.39 % |
| 2021–23 | −0.39 → **−0.60 %** | −0.27 → **−0.48 %** |
| 2024 … 2026-09 | +0.65 → +0.40 % | +0.71 → +0.45 % |
| **10-26 … 12-04 (live)** | +0.69 → **−0.44 %** (PF 0.78) | +0.41 → **−0.47 %** (PF 0.77) |

- **The realistic model reproduces live:** the pick on the live period −0.44 / −0.47 % vs live −0.45 % (133 trades).
- **The pick is worse than the pool** under realistic fills (2021–23: −0.5 % vs 0.0 %; live −0.45 % vs +0.08 %): pf1
  ranks thin names first (its depth term), and the thin names' edge was mostly fills a resting sell cannot get. The model
  was FITTED on those fills (GF-54 … GF-69), so its ranking inherits the artefact.
- **What survives:** the deep names (≥ \$10M dv60_med: +0.47 … +0.55 %, untouched by the fill rule) and the whole
  pool at +0.41 % (2024–26 +0.56 %). ⏭ Refit pf1 on the realistic outcome, out of sample (fit ≤ 2023, test 2024 → live).

## GF-74 — model v4 refit on realistic fills: pf1 does not hold out; the gap and the CROWD do (2026-12-05, user)

`scripts/equity/gapfader_refit_v4.py` → `data/equity/gapfader/refit_v4.md` (`v4/trades_dv{2,10}M.parquet`, `v4/models.json`):
today's rule without a pf1 gate (pre-open ≤ −5 %, LOO −4 %), dv60_med ≥ \$2M / ≥ \$10M, outcome = GF-73's litvol1s; v3's
machinery with the gap continuous (M1: lm60, lrv60, rv5_60, g = −gap_pre; M2: + QQQ's pre-open gap); fit 2016–23, test
2024 … 2026-09 and the live period. (231 rows v3 had at pf1 ≤ 0, all ≥ \$10M, fill-scored here.)

- **The refit pf1 does not hold out:** within-day top half − bottom half of M2: fit +0.32 … +0.39 pp, 2024–26 −0.05 pp,
  live −0.52 pp; its test quintiles are not monotone (≥ \$10M: Q1 +0.24 · Q2 +0.83 · Q3 +0.57 · Q4 +0.17 · Q5 +0.18 %).
  v3 picks no better than random either.
- **The gap does:** within a day the deeper half beats the shallower by +0.60 pp (fit, ≥ \$2M) / +0.22 pp (2024–26),
  positive on ≈ 58 % of days; top N by depth beats a random N in every era (top 5, ≥ \$2M, 2024–26: +0.51 vs +0.38 %).
- **The edge is on CROWDED days** (the day's eligible count; ≥ \$10M, per trade): 1–2 +0.07 / +0.24 % · 3–5 −0.07 /
  −0.17 % · 6–10 +0.44 / +0.47 % · > 10 +0.89 / +0.58 % (2016–23 / 2024–26). A market-wide gap reverts; a lone gap
  (news) does not.
- ⚠ Pick vs pool: the pool's mean is trade-weighted (crowded days dominate); a daily top-N is day-weighted — compare a
  pick with a RANDOM N a day, never with the pool.

## GF-75 — the market-gap system: trade crowded days, the deepest gaps first (2026-12-05, user)

`scripts/equity/gapfader_crowd.py` → `data/equity/gapfader/crowd.md`. Candidates at 09:29:25: dv60_med ≥ the floor, pre-open
≤ −5 %; n = the day's count (filled or not); the deepest M get a LOO at −4 %; GF-74's realistic outcome; a fixed daily
budget split over the filled picks.

**dv60_med ≥ \$10M, n ≥ 6, the deepest 12, by year** (trades · mean · PF): 2018 58 · +2.04 % · 5.11 · 2019 19 · +1.41 · 10.7 ·
2020 263 · +1.53 · 2.79 · 2021 151 · +1.44 · 2.86 · **2022 265 · −0.00 · 1.00 · 2023 60 · −0.27 · 0.86** · 2024 84 · +0.75 ·
1.59 · 2025 254 · +0.65 · 1.57 · 2026 476 · +0.41 · 1.32. 2026 by month: Feb +1.90 · Mar +0.61 · Apr +1.21 · May −0.84 ·
Jun +0.11 · Jul +0.01 · Aug +1.69 · Sep +0.93 · Oct +0.27 · Nov +0.01 · Dec (to 12-04, 12 trades) −1.77.
Ungated (n ≥ 1) the same pick: 2020 +1.02 · 2021 +0.78 · 2022 −0.27 · 2023 −0.56 · 2024 +0.49 · 2025 +0.42 · 2026 +0.24.

- **The gate chosen on 2016–23 holds in 2024–26:** n ≥ 6 lifts the per-trade mean and PF in both (≥ \$10M, M = 12: 2016–23
  +0.39 % / 1.27 → +0.93 % / 1.82; 2024–26 +0.40 / 1.30 → +0.65 / 1.58), at fewer days (2024–26: 335 → 74 days) — on a
  fixed daily budget the ungated book makes more in total (its quiet days are ≈ +0.2 %), the gated one far more per trade
  and per unit of risk. QQQ's pre-open gap ≤ −0.5 % is a similar gate (2016–23 +0.87 %, 2024–26 +0.62 %).
- **Regimes:** flat in 2022–23 even gated; the live period (10-26 … 12-04) ≈ flat for every setting (gated, ≥ \$10M, M = 12:
  +0.19 %, PF 1.12, 140 trades) — the system's current stretch is a weak one, like 2022–23, not a broken model.
- **Against today's Oms (v3 pf1 top N, realistic fills):** 2021–23 −0.5 … −0.6 %, live −0.45 %.

## GF-76 — the market-gap system on a POINT-IN-TIME universe: + NYSE, + delisted names, rvol and depth variants (2026-12-05, user)

⚠ **Survivorship in GF-72 … GF-75:** their pools joined `listing_2026-10-17.parquet` with an INNER join, dropping every
ticker no longer listed in 2026-10 (54,911 of the census's gap-downs ≤ −4 %; the GF-54 book had kept unknown listings).
`scripts/equity/gapfader_ext.py` → `data/equity/gapfader/ext.md` (`ext/candidates.parquet`) takes the listing from the
TAPE of each candidate's own prints that day (bulk trades 09:30–09:40, the mode: A = NYSE, B = NYSE American, C = Nasdaq),
so delisted names stay in and NYSE is testable. NYSE decides at 09:28:00 (its LOO cutoff: volume to 09:28, the proxy VWAP
09:27–09:28). Otherwise GF-75: n ≥ 6 candidates that day in the variant's universe, the deepest 12, realistic fills.
53,908 candidates (pre-open ≤ −5 %, dv60_med ≥ \$2M): XNAS 30,666 · XNYS 23,210 · XASE 32.

| variant (Nasdaq + NYSE American unless said) | 2016–23 mean · PF · n | 2024 … 2026-09 | live 10-26 … 12-04 |
|---|---|---|---|
| **≥ \$10M, rvol < 0.02 (GF-75's design)** | **+0.68 % · 1.51 · 1,051** | **+0.65 % · 1.55 · 673** | +0.19 % · 1.12 · 140 |
| ≥ \$10M, rvol < 0.05 | +0.30 · 1.18 | +0.30 · 1.20 | +0.30 · 1.19 |
| ≥ \$10M, no rvol gate | +0.01 · 1.00 | +0.20 · 1.11 | +0.25 · 1.13 |
| \$5–10M alone, rvol < 0.02 | +1.16 · 2.30 · 240 | +1.32 · 2.91 · 115 | +1.51 · 2.49 · 15 |
| \$2–5M alone, rvol < 0.02 | +0.77 · 1.53 · 295 | +0.96 · 2.09 · 111 | −0.44 · 0.35 · 9 |
| ≥ \$5M merged, rvol < 0.02 | +0.42 · 1.26 | +0.54 · 1.39 | +0.08 · 1.05 |
| ≥ \$2M merged, rvol < 0.02 | +0.10 · 1.05 | +0.55 · 1.37 | −0.10 · 0.95 |
| + NYSE, ≥ \$10M, rvol < 0.02 | +0.08 · 1.05 | +0.04 · 1.03 | −0.15 · 0.92 |
| NYSE only, ≥ \$10M, rvol < 0.02 | +0.16 · 1.11 · 950 | −0.02 · 0.99 · 523 | +0.46 · 1.39 · 96 |

- **The design survives the survivorship fix:** 2024–26 unchanged (+0.65 %), 2016–23 +0.93 → +0.68 % (the bias sits in the
  older years, when more names delisted).
- **The premarket rvol gate is load-bearing:** < 0.05 halves the edge, no gate erases it — the weak premarket is the premise.
- **NYSE does not revert like Nasdaq:** adding it pulls both eras to ≈ 0; NYSE alone is flat across 2016–26.
- **\$5–10M is strong ALONE** (both eras PF 2.3–2.9) but merging it into the ≥ \$10M pool HURTS (2016–23 +0.68 → +0.42 %):
  merged, the bands compete for the 12 slots and change the crowd count. ⏭ A separate \$5–10M sleeve (its own gate and
  slots) is the next test. \$2–5M is weaker and negative live (9 trades): left out.

## GF-77 — the FLUSH-DAY TIER: the \$5–10M names only when the whole market flushes (2026-12-05, user)

**Why GF-76's merge hurt** (user: "Why wouldn't merging them improve the edge?"): the \$5–10M band's +1.16 / +1.32 % ALONE
came from its own gate (≥ 6 in the band) opening only on extreme days — the median such day had 51–54 eligible gap-downs
over all depths (a normal gated day 9–10); 34 days in 2016–23, 17 in 2024–26. On ordinary gated days its names were worse
and, being thinner, deeper — so they won the depth ranking and DISPLACED better ≥ \$10M picks: 2016–23 the merge's \$5–10M
trades −0.17 % (193) for displaced ≥ \$10M picks worth +1.28 % (160); 2024–26 +0.33 % for +0.82 %. The merge also added
moderately crowded days (2016–23 +0.25 … +0.30 %).

`scripts/equity/gapfader_flush_tier.py` → `data/equity/gapfader/flush_tier.md`. Base sleeve every gated day (Nasdaq/AMEX
≥ \$10M, rvol < 0.02, n_hi ≥ 6, the deepest 12); on FLUSH days (n_all ≥ T, every depth ≥ \$2M) either + the deepest K
\$5–10M names, or the base widened to 20.

| variant | 2016–23 | 2024 … 2026-09 | live 10-26 … 12-04 |
|---|---|---|---|
| base only | +0.68 % · 1.51 · 1,051 | +0.65 % · 1.55 · 673 | +0.19 % · 1.12 · 140 |
| **T 30: + deepest 12 \$5–10M** | **+0.74 % · 1.58 · 1,306** | **+0.76 % · 1.69 · 775** | **+0.33 % · 1.22 · 164** |
| … the added 12 alone | +0.99 % · 1.98 · 255 | +1.45 % · 3.68 · 102 | +1.13 % · 2.20 · 24 |
| T 30: + deepest 6 \$5–10M | +0.73 · 1.56 | +0.73 · 1.65 | +0.37 · 1.25 |
| … the added 6 alone | +1.10 · 2.02 · 156 | +1.65 · 4.09 · 61 | +1.64 · 3.63 · 20 |
| T 40: + deepest 12 | +0.75 · 1.60 | +0.73 · 1.65 | +0.32 · 1.21 |
| T 15: + deepest 12 (too loose) | +0.70 · 1.54 | +0.71 · 1.62 | +0.25 · 1.16 |
| T 30: base widened to 20 | +0.75 · 1.61 | +0.65 · 1.56 | +0.09 · 1.06 |
| … the added ≥ \$10M slots alone | +1.09 · 2.25 | +0.65 · 1.63 | −0.22 · 0.83 |

- **The flush tier is additive and holds out of sample:** chosen on 2016–23 (T 30–40, K 6–12), its added trades make
  +1.45 … +1.88 % in 2024–26 and +1.1 … +1.7 % live (small n). Widening the ≥ \$10M sleeve instead does not hold (2024–26
  +0.65, live −0.22 %): on a flush day it is the THINNER names that rebound hardest.
- **Spec candidate (GF-77):** Nasdaq/AMEX, rvol < 0.02, the pre-open VWAP gap ≤ −5 %, LOO at −4 %; base = ≥ \$10M on days
  with ≥ 6 eligible, the deepest 12; flush tier = + the deepest 12 \$5–10M when the day has ≥ 30 eligible (every depth
  ≥ \$2M); equal weight; the target at 50 % of the gap from 09:30:01, else the 10:00 exit. Realistic-fill expectancy:
  +0.74 % / PF 1.58 (2016–23), +0.76 % / 1.69 (2024 … 2026-09), +0.33 % / 1.22 (the live period).

## GF-78 — the production model on the new design: ln(gap) is the only term that holds out (2026-12-05, user)

`scripts/equity/gapfader_model_v5.py` → `data/equity/gapfader/model_v5.md`. Rows: every FILLED candidate of GF-77's base days
(≥ \$10M) and flush days (≥ \$5M), pre-open ≤ −5 %, realistic outcome — 6,351 (fit 2016–23 3,944 · 2024 … 2026-09 2,012 ·
live 395). v3's GLM machinery (logit p, log W, log L; the prediction = p·W − (1 − p)·L, the expected %) and a plain OLS,
on T1 ln g · T2 + lm60, lrv60, rv5_60 · T3 + ln n_all (the crowd) · T4 gap bands (−7/−10/−15) + depth, rvol, crowd.

| model (fit 2016–23) | 2024–26 Q1 → Q5 realised | live Q1 → Q5 | within-day top − bottom (2024–26 · live) | Sharpe/day 2024–26 (equal · sized) |
|---|---|---|---|---|
| **T1 ln gap (GLM = OLS = depth ranking)** | **+0.23 → +1.71 %** | **+0.15 → +0.91 %** | **+0.38 · +0.19 pp** | **0.263 · 0.267** |
| T2 + depth, rvol (GLM) | +0.69 → +0.82 | +0.77 → −0.19 | +0.35 · −0.07 | 0.240 · 0.251 |
| T3 + crowd (GLM) | +0.58 → +0.92 | +0.67 → −0.11 | +0.42 · +0.24 | 0.254 · 0.255 |
| T4 bands + depth, rvol, crowd (GLM) | +0.51 → +0.94 | +1.04 → +0.39 | +0.38 · −0.41 | 0.223 · 0.252 |

- **Only the gap generalises;** depth, rvol and the crowd help in the fit years and flatten or invert the ranking after
  (they stay as GATES — GF-76/77 — not as rankers). A linear model in ln(gap) ranks exactly like sorting by the gap.
- **Its calibration drifts:** fitted on 2016–23 it predicts +0.64 … +0.85 % across the quintiles; 2024+ realised +0.23 …
  +1.71 % — the gap's payoff steepened (as GF-77's threshold table: −7 % ≫ −5 % in 2024–26, ≈ in 2016–23).
- **Model sizing adds nothing** (Sharpe/day 0.263 equal vs 0.267 sized).
- **Production:** rank by the gap; equal weight; threshold −7 % (GF-77 follow-up: per trade +0.97 / +1.24 / +0.63 % in
  2016–23 / 2024–26 / live vs −5 %'s +0.76 / +0.70 / +0.30; on a fixed daily budget +11 / +21 %/yr vs +10 / +16 %, Sharpe/day
  0.23–0.25 vs 0.27). If L2 needs an expected value per signal: a per-gap-band table of the realistic mean, refit on a
  rolling recent window, not a feature model.
- **AMEX** (GF-73's scored pool, realistic, no crowd gate; 310 trades in 10 years): ≥ \$5M +0.26 % (Nasdaq +0.52), \$2–5M
  +0.54 % (Nasdaq +0.19); 2016–23 −0.08 %, 2024+ +0.74 % — no distinct edge either way; with the pre-open VWAP as the
  estimator they cost nothing, so they trade under the same rules.

## GF-79 / GF-80 — capacity, ranking and sizing by gap band; one crowd gauge (2026-12-05, user)

`scripts/equity/gapfader_capacity.py` → `capacity.md` (GF-79) · `scripts/equity/gapfader_pf1_bands.py` → `pf1_bands.md` (GF-80).
GF-77's universe, the pre-open gap ≤ −7 % to trade (the counts at −5 %), capacity K names a day, a fixed daily budget split
by the weights (per year = Σ day returns / years; Sharpe/day over the days traded). Bands −7…−10, −10…−15, < −15 %.

**The base gate — one gauge?** (user: "Does the base sleeve also use every depth ≥ \$2M?" — no: n_hi counts ≥ \$10M names,
the flush gauge n_all every depth ≥ \$2M). K = 12, depth, equal: n_hi ≥ 6 9.95 %/yr · 0.21 (2016–23), 21.0 · 0.25 (2024–26);
n_all ≥ 6 14.0 · 0.13 → 13.0 · 0.10 (best in-sample by %/yr, fails out of sample: it admits thin-only crowds); n_all ≥ 20
8.3 · 0.53 → 8.4 · 0.35 (best Sharpe, rare). **n_hi ≥ 6 stays.**

**Kelly (μ/σ²) by band** (GF-79; user: "Forget the Kelly criterion. It's too affected by big losses"): it ranks −7…−10 %
first and stakes < −15 % least; dropped.

**pf1 = PF − 1 by band** (GF-80; units = pf1 UNCLIPPED — L2 has no floor since 11-19, no ceiling here; pf1 ≤ 0 = no
position, no slot). Fixed (2016–23): −7…−10 % 0.98 · −10…−15 % 0.55 · < −15 % 0.19. Rolling (the 730 days before each day):
−10…−15 % 0.25 (2024-01) → 3.48 (2025-01) → 3.00 (2026-01); < −15 % 0.18 … 0.30 since 2021.

| K = 4 (%/yr · Sharpe/day) | 2016–23 | 2024 … 2026-09 | live (0.11 yr) |
|---|---|---|---|
| depth rank, equal | 8.3 · 0.16 | 22.3 · 0.26 | 103 · 0.23 |
| depth rank, pf1 fixed | 8.8 · 0.17 | 22.0 · 0.27 | 119 · 0.28 |
| **pf1 rank + pf1 size, fixed** | **12.6 · 0.26** | 22.1 · 0.27 | 81 · 0.23 |
| pf1 rank + pf1 size, rolling (unclipped) | 11.1 · 0.24 | 25.8 · 0.28 | 103 · 0.25 |
| **pf1 rank (rolling), equal size** | 11.1 · 0.23 | **27.7 · 0.33** | 107 · 0.26 |

K = 6 … 12 the same shape, the gaps narrower (K ≥ 8: the ranking barely matters).

- **Ranking by band pf1 is what pays when capacity is tight:** it keeps the slots from the < −15 % names (pf1 0.18–0.30 in
  every window since 2021).
- **pf1 sizing needs a STABLE band pf1:** fixed values help a little (+0.01 … 0.03 Sharpe); the raw rolling ones are noisy
  (a 2-year band pf1 of 3.48 puts 3–4× the capital there) and cost 2 %/yr and 0.04 Sharpe vs equal sizing in 2024–26 (with the
  clip at 2 the rolling version was 27.2 · 0.32). ⏭ The rolling pf1 shrunk toward the long-run (50/50, or by band n).
- On the user's "larger gaps have much higher edge": in pf1, −10…−15 % beats −7…−10 % in the recent regime (rolling 3.0–3.5
  in 2025–26) but not in 2016–23 (0.55 vs 0.98); < −15 % is weak in every era.

## GF-85 — Nasdaq's indicative opening price (NOII) is near-exact at 09:29:55 in every volume band (2026-12-06, user)

> ⏭ GF-81 … GF-84 (depth-sized metrics, QQQ-relative + share gauge, the universe gauges and `share (0%) >= 50%`, the LOO at
> the pre-open price) are still to be written up here; their outputs are in `data/equity/gapfader/`.

User: *"I'd like to know if higher volume stocks have more reliable indicative auction price compared to the 2-10m ones we
were focusing on in the old GapFader?"* — and the worry: are the good setups in stocks that open BELOW the indicated price?
Data: 22 Nasdaq TotalView-ITCH sample days 2019-01 … 2026-06 (`data/noii/`, the NOII 'I' and cross 'Q' messages; 2022-05-09
is NOII-only and left out), 61,604 Nasdaq stock-days with an opening cross. `scripts/equity/gapfader_noii.py` →
`data/equity/gapfader/noii.md`. err = NOII near price / the cross − 1 (> 0 = opened below the indication); bands by dv60_med;
pre = the 1s VWAP 09:28:30 … 09:29:30 (the v4 window).

**The indication at 09:29:55 vs the cross** (|err| median / p90, %; share opened below / above the indication):

| band | every stock | gap-downs ≤ −5 % | v4 depth ≤ −7 % |
|---|---|---|---|
| < \$2M | 0.00 / 0.36 · 13 % / 15 % | 0.00 / 0.85 · 12 % / 21 % | 0.00 / 1.02 · 14 % / 20 % |
| \$2–10M | 0.00 / 0.23 · 19 % / 22 % | 0.00 / 0.51 · 14 % / 33 % | 0.00 / 0.70 · 16 % / 29 % |
| \$10–50M | 0.06 / 0.22 · 24 % / 28 % | 0.13 / 0.62 · 15 % / 46 % | 0.08 / 0.59 · 17 % / 37 % |
| ≥ \$50M | 0.06 / 0.22 · 27 % / 28 % | 0.13 / 0.48 · 31 % / 31 % | 0.10 / 0.49 · 32 % / 29 % |

- **Every band is reliable at :55; volume buys nothing above \$2M.** \$2–10M and ≥ \$10M have the same tails (p90 ≈ 0.5–0.7 %
  on the v4 gap-downs, |err| > 1 % in 2–6 %). Only < \$2M has a fat tail (p90 1.0 %, > 1 % in 11 %). 09:29:30 is about 1.5×
  worse than :55 (p90 0.36 vs 0.22 on every stock); :55 → :59 adds nothing.
- **The surprise is upward, not downward:** on gap-downs ≥ \$10M the cross opens ABOVE the :55 indication about 2–3× as often
  as below (late buy interest), but by tiny amounts (median 0.00).
- **Where volume DOES matter — the pre-open VWAP → the cross (median):** < \$2M **+2.13 %**, \$2–10M +0.23 %, \$10–50M +0.03 %,
  ≥ \$50M −0.03 %. The thin names open well above their pre-open price, so a limit there misses (the old GapFader's
  missed-fill problem); the ≥ \$10M names open at it.
- **A limit at L = pre × (1 − k) sent at 09:29:55, predicted = near ≤ L:**

| sample | k | fills (cross ≤ L) | predicted | precision | recall | cross vs L when filled (median) |
|---|---|---|---|---|---|---|
| v4 ≤ −7 %, ≥ \$10M (n 91) | 0 | 51 % | 45 | 93 % | 91 % | −0.48 % |
| | −0.5 % | 24 % | 24 | 79 % | 86 % | −0.31 % |
| v4 ≤ −7 %, \$2–10M (n 63) | 0 | 37 % | 24 | 92 % | 96 % | −0.68 % |
| v4 ≤ −7 %, < \$2M (n 391) | 0 | 29 % | 128 | 89 % | 99 % | −1.31 % |
| GapFader pool (rvol < 0.02), ≥ \$10M (n 57) | 0 | 35 % | 22 | 91 % | 100 % | −0.62 % |

  ~90 % precision and recall at k = 0, against the IBKR tick 35 we recorded live at 09:29:35 (precision 72 %, recall 85 %):
  the gain is the LATENESS (and a fresh, held subscription), not the volume band. Deeper limits (k ≥ 1 %) fill rarely in
  ≥ \$10M (7 %) and the indication is weaker there (precision 50–70 %, n < 20).
- **Paired dollar volume at :55 (gap-downs):** \$2–10M median \$139k (p10 \$17k); \$10–50M \$450k (p10 \$24k); ≥ \$50M \$3.2M
  (p10 \$13k). A few-\$k order is small against the median but not against the p10 — our own order's impact on the cross is
  untested.
- Caveat: 22 days; the v4 ≥ \$10M cells are 57–91 names.

## GF-86 — the research `open` was Massive's daily bar, not the cross; re-scored on the cross print (2026-12-06, user)

Found checking IBKR's indicative price against the Nasdaq cross: the live setups QLYS 11-10 / EQPT 11-10 / HUT 11-25 had
research opens +1.96 / +2.74 / +1.13 % above IBKR's 09:29:55 indication, but the actual cross was only +0.19 / +0.69 /
+0.14 % above it (all 14 live setups crossed 0.00 … +0.69 % above the indication; IBKR's tick 14 `open` = the cross print
every time). The candidates' `open` is Massive's daily-bar open (data/v2/daily_prices), which the book used for the FILL
(filled iff open ≤ the limit) and the ENTRY. User: *"We need to use the actual cross from here on out."* And (same day): v4
is **Nasdaq only** — AMEX dropped (a tiny share of the setups, unreliable data).

THE CROSS: the listing market's official-open print, condition 16 on the listing exchange (Massive ids: Nasdaq 12, NYSE 10,
NYSE American 1), from the trades tape. `scripts/equity/gapfader_cross_px.py` → `ext/cross.parquet` (48,314 of 53,908 pool
rows; every one of the 3,069 v4 rows) and `data/equity/gapfader/cross_px.md`.

| sample | n | daily open = cross | mean diff | \|diff\| p90 |
|---|---|---|---|---|
| pool, Nasdaq | 30,666 | 67 % | +0.04 % | 0.69 % |
| pool, NYSE | 17,616 | 44 % | +0.13 % | 1.79 % |
| v4 (Nasdaq, ≥ \$10M, rvol < 0.02, ≤ −7 %) | 3,069 | 79 % | +0.06 % | 0.53 % |

By year (v4): 89–92 % equal in 2016–19, 70–72 % in 2021–23, 63 % in 2026 (p90 0.96 %).

**The v4 book re-scored** (fill and entry at the cross; ⚠ the target and the exit are still those scored from the daily open —
an approximation; units = depth / 5 %):

| limit | gate | era | fills open → cross | net open → cross | PF open → cross | trade % open → cross |
|---|---|---|---|---|---|---|
| LOO at −4 % | none | all | 2,942 → 2,944 | 4,311 → 4,741 | 1.50 → 1.56 | 0.72 → 0.77 |
| LOO at −4 % | share (0%) ≥ 50% | all | 2,240 → 2,242 | 4,631 → 4,891 | 1.92 → 1.98 | 1.01 → 1.05 |
| | | 2024–26 | 532 → 533 | 1,315 → 1,332 | 2.52 → 2.58 | 1.23 → 1.24 |
| pre-open price | none | all | 1,344 → 1,372 | 3,034 → 3,187 | 1.75 → 1.75 | 1.03 → 1.05 |
| pre-open price | share (0%) ≥ 50% | all | 972 → 979 | 2,947 → 3,039 | 2.34 → 2.32 | 1.37 → 1.40 |
| | | 2016–23 | 742 | 2,146 → 2,280 | 2.18 → 2.23 | 1.29 → 1.35 |
| | | 2024–26 | 211 | 684 → 707 | 2.80 → 2.87 | 1.52 → 1.59 |
| | | live | 17 → 22 | 106 → 44 | 24.4 → 1.55 | 2.92 → 1.26 |

- **The wrong open was NOISE, not a bias in our favour:** on the cross the book is the same or slightly BETTER (the daily
  open sits +0.06 % above the cross on average, so the cross is a cheaper entry). The LOO at −4 % barely changes its fills
  (the limit is far from the open); the pre-open-price limit churns ~13 % of its fills (63 only by the daily open, 70 only
  by the cross, gated) at the same net.
- The live era's 24.4 → 1.55 is 17 → 22 fills: the 5 fills only the cross gives lost. Too few to read.
- ⏭ Re-score properly: the target and the exit from the cross (GF-73's lit pass with tgt = cross + ½ (pc − cross)).

## GF-87 — v4's entry and sizing: gate on the indication vs the pre-open price; size by it (2026-12-06, user)

User: *"Would we be better of sizing based on the 9:29:55 indicative price as a pure gap, or should we use the difference
between the pre-open price and the indicative price as our sizing feature ... Maybe we'd be better of raising the threshold
to -5 or even -4% and combine that with the larger differential."* A new pool built for it (`gapfader_v4data.py` →
`data/equity/gapfader/v4/pool.parquet`): Nasdaq, dv60_med ≥ \$10M, rvol < 0.02, the pre-open gap (1s VWAP 09:28:30..09:29:30)
≤ −3 %, 60,417 names; every name ENTERED AT THE ACTUAL CROSS (the official-open print, GF-86) and its target / exit scored
from the cross (GF-73's rule). The cross stands in for the 09:29:55 indication (GF-85: median error 0.00 %, p90 0.52 %);
⭐ perturbing the stand-in by the measured NOII error changes nothing (PF and per-unit within ±0.06 in every system).
g_ind = the gap at the indication, diff = the indication / the pre-open price − 1. `scripts/equity/gapfader_v4_sizing.py` →
`data/equity/gapfader/v4_sizing.md`.

**The grid (mean trade %, share (0%) ≥ 50 % days):** within every pre-open band the trade improves as diff falls, and
**diff > +1 % (the auction prices it above the pre-open) loses in every band and both eras**. 2024–26: −10…−7 % runs
+0.15 (diff > +1) → +0.61 / +1.07 / +2.36 / +2.86 (−0.5…0 / −1…−0.5 / −2…−1 / −4…−2); the −4…−3 % band is ≈ 0 whatever
diff; −5…−4 % pays only at diff ≤ −1 %; < −15 % is weak unless diff < −4 %.

**Least squares (fit 2016–23, gated):** both carry information — g_ind + diff: −0.062 / pp (t −11.4) and −0.064 / pp
(t −8.3). Out of sample (corr with the 2024–26 trades) g_ind ALONE is best (0.12) and diff alone worst (0.02): diff is a
GATE more than a slope.

**The systems** (share (0%) ≥ 50 %; units: a −5 % gap or a −1 % diff = 1; no daily cap):

| system | 2016–23 per unit / PF | 2024–26 trades · per unit / PF · months + | live per unit / PF |
|---|---|---|---|
| A pure gap g_ind ≤ −5 %, units −g_ind/5 % | 0.65 / 1.52 | 2,177 · 0.71 / 1.69 · 72 % | 0.46 / 1.55 |
| A pure gap g_ind ≤ −7 % | 0.83 / 1.58 | 599 · 1.33 / 2.13 · 77 % | 0.55 / 1.45 |
| B pre-open g_pre ≤ −7 %, units −g_pre/5 % (the 12-05 plan) | 0.61 / 1.44 | 798 · 0.89 / 1.99 · 69 % | 0.42 / 1.41 |
| C g_pre ≤ −4 % & diff ≤ −1 %, units 1 − diff/1 % | 1.49 / 2.22 | 342 · 1.09 / 1.90 · 72 % | 0.71 / 1.50 |
| C g_pre ≤ −5 % & diff ≤ 0, units 1 − diff/1 % | 1.37 / 2.14 | 863 · 0.94 / 1.85 · 72 % | 0.85 / 2.04 |
| C g_pre ≤ −7 % & diff ≤ 0 | 2.06 / 2.65 | 261 · 1.93 / 2.72 · 70 % | 1.53 / 2.01 |
| D g_pre ≤ −5 % & diff ≤ 0, units −g_ind/5 % | 0.99 / 1.80 | 863 · 1.03 / 2.01 · 75 % | 0.56 / 1.61 |
| D g_pre ≤ −7 % & diff ≤ 0 | 1.37 / 2.03 | 261 · 1.87 / 2.75 · 77 % | 0.63 / 1.36 |

- **The diff ≤ 0 gate is the big lever:** at −7 % it takes the pre-open system from 0.89 to 1.87–1.93 per unit in 2024–26
  (PF 1.99 → 2.72–2.75). ⭐ A plain limit AT THE PRE-OPEN PRICE is this gate by construction (it fills iff the cross ≤ the
  pre-open): the "missed fills" were the losers.
- **Sizing within the gate:** by diff (C) clearly better in 2016–23 (1.37 vs 0.99 per unit at −5 %), a tie in 2024–26
  (0.94 vs 1.03; 1.93 vs 1.87 at −7 %). Both features matter (the least squares) → ⏭ size on both.
- **The threshold:** deeper beats a bigger differential — −7 % & diff ≤ 0 (1.93 / 2.72) over −4 % & diff ≤ −1 % (1.09 /
  1.90) in 2024–26. −3 % does not work (C −3 % & diff ≤ 0: 0.24 / 1.25).

## GF-88 — the v4 model (win rate, mean win, mean loss): the INDICATIVE depth carries it; a cross above the pre-open is penalised (2026-12-06, user)

User: a p / W / L model *"using both of those features ... We should be gating on the mean return. There is no need to have
a -7% gap with a shallow indicative price differential as the threshold when -4 or -3% with a deep indicative price
differential would do just as well"*; *"does a pre-open gap of let's say -6% with an indicative price of -9% do better than a
pre-open gap of -9% and the indicative price of -9%"*; *"use 3 features ... and see ... how much each feature is worth"*.
`scripts/equity/gapfader_v4_model.py` → `data/equity/gapfader/v4_model.md`. GF-87's pool, share (0%) ≥ 50 % days (43,056
rows), GF-78's machinery (logit p, log-link W and L by IRLS, standardised terms, fit 2016–23).

**The three features are two:** ln(1 + ind) = ln(1 + pre) + ln(1 + diff) exactly — the third adds nothing a model can use.
Fitted: li = ln(depth at the indication), the differential split at 0 (dn below the pre-open, dp above it).

**What each is worth (M2, standardised β):** the indicative depth drives W (+0.66) and L (+0.50) — a deeper indication =
a farther target, bigger wins AND bigger losses, the mean rising with depth; the win rate is flat (~0.61–0.62).
**dn (indication below the pre-open) adds ~nothing** once the indicative depth is in (p +0.007, W −0.012, L 0.000).
**dp (indication ABOVE the pre-open) is penalised** (p −0.043, L +0.124). The model's mean (%): pre/ind −4/−4 0.21 ·
−4/−8 0.58 · −6/−6 0.37 · **−6/−9 0.65 vs −9/−9 0.61** · −12/−12 0.84 · −9/−8 (diff +1.1) 0.36 · −6/−5 0.18.

**The user's −6 / −9 vs −9 / −9, realised** (mean % · PF · n, share (0%) ≥ 50 %):

| indication | era | pre < −8 | pre −8…−6.5 | pre −6.5…−5 | pre −5…−3 |
|---|---|---|---|---|---|
| −11…−8 % | 2016–23 | +0.20 · 1.13 · 967 | +0.53 · 1.47 · 294 | −0.01 · 0.99 · 129 | −0.08 · 0.94 · 104 |
| −11…−8 % | 2024–26 | +1.10 · 1.99 · 180 | +2.10 · 5.31 · 55 | +0.34 · 1.18 · 15 | |
| −8…−6 % | 2016–23 | +0.02 · 1.01 · 282 | +0.38 · 1.38 · 950 | +0.14 · 1.12 · 924 | +0.19 · 1.18 · 371 |
| −8…−6 % | 2024–26 | +0.95 · 2.24 · 61 | +0.63 · 1.68 · 301 | +0.69 · 1.77 · 291 | +0.52 · 1.45 · 80 |

→ At the same indication a much shallower pre-open (a big differential) is NOT better — the moderate differential is
best and the big one no better (worse in 2016–23). The indication's depth is what pays; the pre-open matters through
one thing: the indication must not sit above it.

**Gating on the predicted mean** (units = PF−1, mean 1 on 2016–23's gated-in trades; 2024–26):

| model | mean ≥ 0.5 %: trades · per unit / PF | mean ≥ 0.75 % | mean ≥ 1.0 % |
|---|---|---|---|
| M0 indicative depth only | 425 · 1.49 / 2.26 | 140 · 1.98 / 2.28 | 58 · 2.04 / 2.07 |
| M2 indicative depth + diff | 364 · 1.55 / 2.34 | 92 · 2.48 / 2.78 | 34 · 3.09 / 3.36 |
| M3 pre-open depth + diff | 391 · 1.45 / 2.33 | 108 · 2.26 / 2.58 | 45 · 3.22 / 3.82 |

Calibration (2024–26 quintiles): all three alike; M0's Q5 − Q1 is the widest (0.59 pp). M2 at mean ≥ 0.75 % takes shallow
pre-opens only with a deep differential (−4…−3 % pre: 23 trades, all diff < −4 %) — the user's point, but through the
indicative depth. ⚠ The pool's floor is the PRE-OPEN gap ≤ −3 %: names shallower pre-open with a deep indication are
missing; if the indication is what counts, the pool should be cut on it. Live (12 days): all models positive, small.

## GF-89 — the differential as step flags: no step below 0 holds; the "0 % gate" is really a penalty on diff > +1 % at deep indications, and only in 2016–23 (2026-12-06, user)

User: *"try putting some binary variables for differentials at 0.5,1,2,3% and see if the conclusions still hold that only the
0% differential matters. It's hard to represent the differentials in log space"*. `scripts/equity/gapfader_v4_flags.py` →
`data/equity/gapfader/v4_flags.md`. GF-88's data and GLM, the indicative depth (li) + nested steps: up (diff > 0), s05
(≤ −0.5 %), s1 (≤ −1 %), s2 (≤ −2 %), s3 (≤ −3 %); standard errors from the Fisher information (quasi-scale for W / L).

**The steps (fit 2016–23):** li dominates (W t +111, L t +34). Every step is small and mostly insignificant, with mixed
signs: s1 lowers the win rate (t −2.5), s2 / s3 nudge W up (t +2.3 / +1.9); `up` raises both W and L. The implied mean at
the median depth by band: up +0.07 · 0…−0.5 +0.07 · −0.5…−1 +0.10 · −1…−2 −0.08 · −2…−3 −0.01 · < −3 +0.13 — no
ordering. 2024–26 alone and 2016–26 together: the same picture (within ±0.11 pp, no ordering).

**Model-free: the depth-only model's residual (realised − predicted, %) by differential band:**

| era | < −3 | −3…−2 | −2…−1 | −1…−0.5 | −0.5…0 | 0…+0.5 | +0.5…+1 | > +1 |
|---|---|---|---|---|---|---|---|---|
| 2016–23 | +0.29 (766) | −0.05 (587) | −0.20 (1493) | +0.06 (2020) | +0.04 (5267) | +0.08 (6060) | +0.05 (3127) | −0.09 (10494) |
| 2024–26 | +0.15 (51) | +0.27 (121) | +0.04 (501) | −0.02 (899) | −0.17 (2403) | −0.07 (2943) | −0.02 (1370) | +0.01 (3794) |
| 2016–23, ind ≤ −7 % | +0.28 (727) | −0.01 (384) | −0.17 (554) | −0.13 (418) | −0.05 (566) | −0.10 (476) | +0.06 (247) | **−1.50 (421)** |
| 2024–26, ind ≤ −7 % | +0.11 (44) | +1.49 (48) | +0.62 (85) | +0.19 (72) | +0.59 (136) | +0.37 (106) | +0.58 (48) | +0.66 (60) |

- **Given the indicative depth, a negative differential adds nothing consistent** at any threshold (flat or non-monotone
  residuals; the < −3 % band's +0.29 in 2016–23 is not repeated by −3…−2 next to it).
- **Neither is 0 % itself a step** at the median depth. The penalty GF-88's continuous dp found lives in ONE place: deep
  indications (≤ −7 %) with diff > +1 % in 2016–23 (−1.50 pp on 421 trades — a pre-open far below the indication: the stock
  already bounced into the cross). In 2024–26 the same cell is +0.66 on 60 trades.
- So GF-87's "diff ≤ 0 doubles the per-unit" was mostly the gate selecting DEEPER INDICATIONS at a fixed pre-open threshold.
  The feature is the indicative depth; the differential is at most a penalty for diff > +1 % at deep indications, era-dependent.

## GF-90 — breadth is BOTH a confound and a real effect: at the same indicative depth, gap-downs work better when the market is weak (2026-12-06, user)

User: *"does the breadth measure `shared(0%) >= 50%` matter if we added it as a feature or does the indicative price explain
the performance? ... whether the setups work better because there are more deep gappers during selloffs or whether the
gappers really do work better when the market is weak."* `scripts/equity/gapfader_v4_breadth.py` →
`data/equity/gapfader/v4_breadth.md`. GF-87's pool on ALL days (59,508 rows), GF-88's GLM, breadth = GF-83's universe median
pre-open gap; weak = median ≤ 0.

**The confound is real:** names per day 250 on the broadest selloffs (median ≤ −1 %; 43 with an indication ≤ −7 %) vs ~10
on up days (~1 at ≤ −7 %); and the deeper the indication, the more of it falls on weak days (72 % at −3…−5 % → 83 % at
≤ −10 %, 2016–23).

**But breadth adds beyond depth** (β (t), fit 2016–23 / 2024–26 alone):

| term (M1: li + weak) | p | W | L |
|---|---|---|---|
| weak, 2016–23 | +0.546 (+23.3) | −0.073 (−8.2) | −0.107 (−5.8) |
| weak, 2024–26 | +0.355 (+10.1) | −0.081 (−7.6) | −0.219 (−8.8) |

— on a weak day a gap-down of the same indicative depth wins more often and loses less. Implied mean (M1, 2016–23): −5 %
+0.31 weak vs −0.31 other; −7 % +0.59 vs −0.18; −10 % +1.02 vs +0.07; −15 % +1.78 vs +0.55.
**Model-free** (the depth-only model's residual by breadth WITHIN depth bands): 2016–23 every depth band is better on the
weak side (e.g. ind −7…−10 %: −0.47 … −0.69 weak vs −0.73 … −1.12 other; ≤ −10 %: −0.17 on median ≤ −1 % vs −1.81 on
0…+0.25); 2024–26 the broadest selloffs carry it (median ≤ −1 %: +0.69 at −7…−10 %, +1.72 at ≤ −10 %) and 0…+0.25 is bad
(−0.87 / −2.14); **live: +0.06 on the 12 weak days vs −0.95 on the 17 others (599 rows)**.
- M3's interaction (li × weak < 0: depth pays less on weak days) extrapolates to "deep names do better on up days" at
  −15 %, which the model-free table contradicts (few deep rows on up days) — a functional-form artefact; not used.
- The continuous median gauge (M2) mixes signs (p −, W +, L +): the FLAG is the cleaner term.
→ Keep breadth IN THE MODEL (the weak flag next to the indicative depth) and gate on the predicted mean: on other days only
the deepest indications clear a mean gate.

## GF-91 — the breadth flag: one flag at 50 % is enough; the indicative-side share beats the pre-open one out of sample (2026-12-06, user)

User: *"should we use the pre-open 1m vwap (at 9:29:30) or the indicative price (at 9:29:55) as the input feature for the
flag ... a continuous term or maybe even a few binary flag features at 50,55,60 and up to 80"*; *"We should use the cross
price as the stand in"*. `scripts/equity/gapfader_v4_breadth2.py` → `data/equity/gapfader/v4_breadth2.md`; the universe's
per-stock prices cached in `universe60/open/`, the day gauges in `universe60/gauges_v4.parquet`.

**The indicative-side gauge's stand-in.** The actual cross for the whole universe (~2,500 stocks a day) means reading every
tape file whole: 6–8 h from the D: drive (`official_open_build.py`, stopped at 31 days → `cross/official_open_fullscan/`); a
09:30–09:31 time filter is SLOWER (16–21 s vs 6–12 s a day: the row groups are by ticker, a light ticker's spans the day).
For a breadth COUNT Massive's daily-bar open is as good as the cross — on the 22 NOII days (Nasdaq universe stocks) its
share differs from the cross's by a mean 0.67 pp (max 1.9; the per-stock sign agrees 97.1 %) and from Nasdaq's 09:29:55
indicative by 2.7 pp vs the cross's 2.2. (The first 1s bar after 09:30 is biased: 4.6 pp, max 12.4. The pre-open VWAP:
8.3 pp, max 19.9.) Never for a fill (GF-86).

**The forms** (GF-90's GLM: the indicative depth + the breadth term(s), all days, fit 2016–23):

| breadth form | p log-lik gain: fit / 2024–26 | corr(pred mean, y): 2024–26 / live |
|---|---|---|
| depth only | 0 / 0 | 0.095 / 0.088 |
| pre-open: weak flag | 277 / 39 | 0.108 / 0.199 |
| pre-open: continuous | 244 / 42 | 0.112 / 0.184 |
| pre-open: steps 50 … 80 (7) | 292 / 43 | 0.109 / 0.167 |
| indicative: weak flag | 283 / **95** | **0.121** / 0.206 |
| indicative: continuous | 294 / 82 | 0.117 / 0.165 |
| indicative: steps 50 … 80 (7) | 309 / 96 | 0.122 / 0.214 |

- **One flag at 50 % does it:** the steps add ~nothing out of sample for 6 more terms; above 50 their signs are mixed (the
  ≥ 80 step shrinks both W and L — the broadest selloffs give smaller wins and smaller losses, not a better mean), and the
  realised mean by share band (indications ≤ −5 %) is flat-noisy above 50 % with the break at 40–50 %.
- **The indicative-side input is the better flag** (out-of-sample log-likelihood 95 vs 39; the flags disagree on 11 % of
  days; weak by the indicative side 45 % of days vs 36 % by the pre-open). ⚠ It cannot be measured live as is: IBKR gives
  100 auction lines, the universe is ~2,500 stocks. ⏭ Live-feasible candidates to test: the pre-open share measured LATER
  (the last trade before 09:29:55 from the SIP feed), and the indicative share of a LIQUID SUBSET (the top ~50–100 names,
  within IBKR's lines).

## GF-92 — the live-feasible breadth flag: the LAST premarket trade before 09:29:55; a liquid subset's indication fails (2026-12-06, user)

User: *"Let's test these two first"* (GF-91's ⏭). `scripts/equity/gapfader_v4_breadth3.py` → `data/equity/gapfader/v4_breadth3.md`;
day gauges `universe60/gauges_v4_live.parquet`. Each = a weak flag (share at or below the previous close ≥ 50 %) in GF-90's
model (the indicative depth + the flag, all days, fit 2016–23):

| flag input | agrees with `ind` | log-lik gain: fit / 2024–26 / live | corr(pred, y): 2024–26 / live |
|---|---|---|---|
| pre (VWAP 09:28:30..09:29:30) | 89.2 % | 277 / 39 / 30 | 0.108 / 0.199 |
| **pre_late (the last 1s bar before 09:29:55)** | 90.1 % | 281 / **49** / 30 | 0.110 / 0.199 |
| pre_late_1m (VWAP 09:28:55..09:29:55) | 90.2 % | 280 / 46 / 30 | 0.108 / 0.200 |
| ind — the whole universe's indicative side (reference, not live) | 100 % | 283 / 95 / 33 | 0.121 / 0.206 |
| ind_top25 / top50 / top100 (the most liquid names) | 87–91 % | 258–275 / 8–19 / −4…0 | 0.088–0.098 / 0.04–0.07 |

- **The liquid subset fails:** the top 25–100 names' indicative breadth is WORSE than the pre-open over the whole universe (and
  inverts live: weak −0.18 vs other +0.71) — the signal is the broad universe's, not the index heavyweights'.
- **The later pre-open helps a little:** the last trade before 09:29:55 (live: the SIP feed's latest price per stock, which
  L1 already holds) gains 49 vs 39 out of sample; the rest of the gap to the reference (95) is not reachable live.
- Model-free (indications ≤ −5 %): weak vs other, pre_late: 2016–23 +0.47 vs −0.05, 2024–26 +0.57 vs −0.04, live +0.43 vs
  −1.04 — the pre-open flags and the reference agree on the sign of the effect everywhere.
→ v4's breadth flag: **pre_late ≥ 50 %** (the universe's share at or below the previous close by the last premarket trade
before 09:29:55).

## GF-93 — the pool rebuilt on the CROSS gap: GF-88..92's conclusions hold; the breadth effect moves from the win rate to the loss size (2026-12-06, user)

User: *"then we will do the rebuild cut on the indicative gap. We'll also rerun the experiment after the rebuild to see if it
changes the conclusions any."* `scripts/equity/gapfader_v4data2.py` → `data/equity/gapfader/v4b/pool.parquet` (3 h 15 m):
the universe enters if its pre-open gap ≤ −3 % OR its daily-bar open ≤ −2 % (the cheap net), rvol < 0.05; then the tape
gives the actual cross (cond 16, the listing exchange) and the pool keeps **the cross gap ≤ −3 %** — 119,902 setups, of
which 29,076 have a pre-open gap > −3 % (GF-87's pool could never hold them). Exits as GF-87 (scored from the cross).
GF-87..92 rerun unchanged on it (`GF_POOL=data/equity/gapfader/v4b/pool.parquet`; results in `v4b/results/`), with one
filter added to all six: **the setup must have a premarket print** (3,790 of the Nasdaq rvol < 0.02 rows have none — no
pre-open price means no place on a 09:29:30 subscription list; it also left the differential undefined).

**The gate on the predicted mean (GF-88; weak days, units = PF−1): old pool → new**

| model | mean ≥ | 2016–23 trades · PF | 2024–26 trades · PF | live trades · PF |
|---|---|---|---|---|
| M0 the indicative depth | 0.50 | 3150 · 1.60 → 2800 · 1.63 | 425 · 2.26 → 337 · 2.40 | 49 · 1.41 → 40 · 1.34 |
| M0 | 0.75 | 1679 · 1.85 → 1228 · 2.01 | 140 · 2.28 → 85 · 2.36 | 12 · 1.04 → 9 · 1.07 |
| M2 depth + differential (split at 0) | 0.50 | 2822 · 1.75 → 2882 · 1.76 | 364 · 2.34 → 346 · 2.39 | 42 · 1.35 → 38 · 1.40 |
| M2 | 0.75 | 1305 · 2.25 → 1303 · 2.25 | 92 · 2.78 → 97 · 2.61 | 8 · 1.48 → 7 · 1.63 |

- **The depth slopes flatten** (W: li β 0.67 → 0.31, L 0.43 → 0.26): the old pool's slopes were set partly by names whose cross
  was SHALLOWER than −3 % (clipped at 0.5 %). In the gate's range the books are the same.
- **The differential (GF-89): unchanged.** No step below 0 holds; the depth-only residual by band is flat within ±0.15 % in
  2016–23 and 2024–26; the diff > +1 % penalty at indications ≤ −7 % is again 2016–23 only (−1.40, n 421; 2024–26 +0.74).
- **Shallow pre-open, deep cross** (weak days, pre_late): at the same cross depth they trade like the deep pre-open names
  (e.g. cross −5…−4 %: pre −5…−3 % +0.25 · PF 1.32 · 3553 vs pre −2…−1 % +0.57 · 1.91 · 197 in 2016–23) — consistent with
  "the differential adds nothing". They are few where the gate trades: of the setups crossing ≤ −5 % (2016–26), the pre-open
  is ≤ −3 % for **92 %**, ≤ −2 % for 95 %, ≤ −1 % for 97 %; crossing ≤ −7 %: 95 / 97 / 98 %. A list cut at pre ≤ −2 % misses ~4 %.

**Breadth (GF-90/92): the effect is real and holds, but it now works through the size of wins and losses, not the win rate**

| | old pool | new pool |
|---|---|---|
| weak flag, fit 2016–23: p β (t) · W β · L β | +0.546 (+23.3) · −0.073 · −0.107 | +0.169 (+6.3) · −0.113 · −0.194 |
| weak flag, 2024–26 alone: p · W · L | +0.355 · −0.081 · −0.219 | −0.015 · −0.108 · −0.300 |
| implied mean at −7 % / −10 %: weak vs other | +0.59 vs −0.18 / +1.02 vs +0.07 | +0.39 vs +0.09 / +0.62 vs +0.24 |
| model-free, indication ≤ −5 %, pre_late flag: 2016–23 · 2024–26 · live | +0.47 vs −0.05 · +0.57 vs −0.04 · +0.43 vs −1.04 | +0.45 vs +0.09 · +0.59 vs +0.05 · +0.45 vs −1.12 |
| pre_late: win-rate log-lik gain fit / 2024–26 / live | 281 / 49 / 30 | 20 / −8 / 11 |
| pre_late: corr(pred mean, y) 2024–26 / live (depth only: 0.093 / 0.087) | 0.110 / 0.199 | 0.102 / 0.198 |

- The old pool's huge win-rate effect of breadth came from the shallow-cross names (a pre-open ≤ −3 % that crossed above −3 %
  wins more often on weak days). Inside the cross ≤ −3 % pool, weak days give **smaller losses** (L β −0.19, 2024–26 −0.30,
  t −11) and the win rate barely moves. The mean gain is ~+0.3 to +0.4 % at −7 to −10 % and holds in every era.
- **The live-feasible flag stays pre_late ≥ 50 %**; the liquid-subset indications (top 25/50/100) still fail live (corr
  0.04–0.07). The win-rate log-likelihood is no longer the right yardstick for the flag (it acts on W and L); the predicted
  mean's correlation is.

→ **No conclusion changes.** v4 = the indicative depth (≈ the cross) + the pre_late weak flag, gated on the predicted mean;
the 09:29:30 subscription list cut at the pre-open ≤ −2 to −3 % catches 95–97 % of the setups the gate takes.

## GF-94 — the v4 model: the indicative depth + the pre_late weak flag (+ the cross-above-pre-open penalty), gated on the predicted mean, daily cap (2026-12-07, user)

User: *"let's take care of the model at least."* `scripts/equity/gapfader_v4_final.py` → `data/equity/gapfader/v4b/results/v4_final.md`.
GF-93's pool on ALL days (48,721 rows, fit 2016–23). Logit p, log-link W and L (IRLS); terms standardised, winsorised 1/99 %
on 2016–23: **li** = ln(the indicative depth), clipped to 3.0 … 16.1 % (mean −3.0806, sd 0.3921); **weak** = the pre_late
share ≥ 50 % (GF-92); **dp** = max(ln(1 + diff), 0), clipped to 0 … 3.06 % (mean 0.00219, sd 0.00524).
Units = PF−1 (pf1, unclipped) on one scale for every book: 1 unit = PF−1 0.478 (model A's mean at the 0.5 % gate, 2016–23).
The DAILY CAP takes a day's trades by the predicted mean, **ties deepest first** (li's clip ties everything past −16 %; on
the big days the realised mean keeps rising with depth: −10…−15 % +0.92, −15…−20 % +2.09, −20…−30 % +2.53 — the first run,
which broke the ties at random, lost 2016–23 PF 1.43 → 1.33 at cap 10).

| model B (fit 2016–23), β (t) | intercept | li | weak | dp |
|---|---|---|---|---|
| p (logit) | +0.254 (+10.6) | +0.020 (+1.8) | +0.175 (+6.4) | −0.016 (−1.4) |
| W (log) | +0.662 (+78.3) | +0.313 (+97.3) | −0.113 (−11.9) | +0.013 (+3.5) |
| L (log) | +0.935 (+55.2) | +0.254 (+33.2) | −0.194 (−9.9) | +0.063 (+8.7) |

**What the gate means in depth (model B):** weak day, the cross at/below the pre-open: mean ≥ 0.5 % from an indication of
**−8 %**, ≥ 0.75 % from **−11 %**; the cross +1 % above the pre-open: −10 % / −13.3 %; +2 %: −13 % / never. Other days:
≥ 0.5 % only from −13 % (and only with the cross at/below the pre-open), ≥ 0.75 % never.

**The books, cap 10 units** (net = Σ units × y, in units·%; PF on the sized book):

| model · gate | 2016–23: trades · net · PF · days+ / months+ | 2024–26 | live (10-26 → 12-04) |
|---|---|---|---|
| A · 0.50 % | 663 · 568 · 1.43 · 58 % / 66 % | 273 · 341 · 1.83 · 62 % / 61 % | 38 · 37 · 1.74 · 73 % |
| A · 0.75 % | 204 · 356 · 1.58 · 61 % / 60 % | 73 · 187 · 2.39 · 70 % / 62 % | 8 · −0.5 · 0.98 · 67 % |
| **B · 0.50 %** | 739 · 860 · 1.60 · 62 % / 67 % | 298 · 398 · 1.80 · 59 % / 65 % | 45 · 53 · 1.91 · 83 % |
| **B · 0.75 %** | 232 · 534 · 1.82 · 65 % / 68 % | 91 · 278 · 2.76 · 75 % / 78 % | 8 · 9.7 · 1.41 · 100 % |

- **B beats A** in 9 of 11 years at 0.5 %, 8 of 11 at 0.75 %, and in every era except 2024–26 at 0.5 % (PF 1.80 vs 1.83,
  more net). The dp term mostly enlarges the LOSSES (L t +8.7): a cross above the pre-open is the market refusing the gap.
- **The cap matters only on crash days:** the median day has ONE gated trade; 12 days carry 79 % of the uncapped net
  (2020-03-16 alone: 1,319 trades). Cap 13 / 10 / 6 differ little; the uncapped 2016–23 books are not tradeable numbers.
- **By year (B, cap 10, 0.5 %):** 2016 +16 · 2017 −45 · 2018 +142 · 2019 −55 · 2020 +461 · 2021 +205 · 2022 +39 · 2023 +97 ·
  2024 +138 · 2025 +185 · 2026 +128. Two losing years (2017, 2019 — the calm years; 0.75 % loses in the same two).
- **Calibration (A):** the 0.5–0.75 % band realises +0.29 in 2016–23 (predicted +0.61) but +1.49 in 2024–26 and +2.12 live;
  the ≥ 0.75 % bands realise MORE than predicted in every era (the deep tail is under-predicted — the clip).
- Other-day trades at the 0.5 % gate are few and lose (< −15 %: −0.22, n 133); the 0.75 % gate never takes one.
- Scale: at 1 unit = \$1,200 the book's \$ = 12 × net — B · 0.5 % ≈ \$4.8k over 2024–26 (2.7 years), ≈ \$640 over the 6 live weeks.

**DECIDED (user 2026-12-07): v4 = model B at the 0.5 % gate, cap 10 units.** The entry (the Oms's `LimitIntoCross`): a
DAY limit on NSDQ at **the 09:29:55 indication + 0.5 %** (not GF-85's + 1 %), capped at the ask − 1 tick when placed;
the remainder cancelled at the first print after the open (or 09:30:03). User: a bid well above the indication may be
picked off in the premarket book before the cross (a market maker sells to it and buys back in the cross) — + 0.5 % is
the most such an arb can take, and enough to deter one (whoever hits us risks missing the cross). Fills on the 21 NOII
days (dv60_med ≥ \$10M, indication ≤ −3 % / ≤ −5 %): the indication 55 / 52 %, + 1 tick 63 / 60 %, + 0.25 % 80 / 76 %,
+ 0.5 % 90 / 90 %, + 1 % 98 / 97 % (the cross prints above the indication 45–48 % of the time, median 5–6 c when it does).
⏭ Watch live: entries filled BEFORE 09:30:00 (not in the cross) = being arbed → lower the width to + 0.25 %.

## GF-95 — the breadth flag on STOCKS only (the Oms's universe): nothing moves; the production model (2026-12-07, user)

User: *"Yes"* (re-measure the flag on the Oms's universe rather than subscribe ETF trades live). GF-92's pre_late share
counted every name with dv60_med ≥ \$10M and close(D−1) ≥ \$1 — ETFs included (SPY, QQQ, TQQQ, SOXL …: 21 % of the names);
L1 sees only common stock and ADRs. `scripts/equity/gapfader_v4_breadth_cs.py` → `v4b/results/v4_breadth_cs.md`,
`universe60/gauges_v4_live_cs.parquet` (the names that are a stock ON THE DAY: `data/v2/ticker_types` is_stock).

- The stocks-only share against GF-92's: corr 0.998, mean −0.24 pp; the weak flag agrees on **98.6 %** of 2,597 days (37 differ;
  live 28 of 29).
- GF-94 rerun on it (`GF_GAUGE=…_cs.parquet` → `v4_final_cs.md`): model B's coefficients move in the third decimal (weak:
  p +0.176, W −0.113, L −0.195). The 0.5 % book, cap 10: 2016–23 742 trades · PF 1.60 (was 739 · 1.60); 2024–26 292 · 1.76
  (298 · 1.80); live 46 · 1.79 (45 · 1.91). 2026 is the year that moves (+98 against +128: the days the flags disagree).
- **THE PRODUCTION MODEL:** `models/gapfader/gf_v4_coefficients.json` (`GF_MODEL_OUT=…` on gapfader_v4_final.py, fit on the
  stocks-only flag): the betas, li / dp clips and moments, the gate (mean ≥ 0.5 %), the unit (PF−1 0.4786), the cap (10),
  the limit width (+ 0.5 %) and 200 pins for the Oms's test.

## GF-96 — the breadth flag's FLAT names: float32 had counted them at random; refit (2026-12-07, found by the Oms's replay)

User: *"Before deploying, what we should have done is replayed the system on a day"*. The Oms's replays of 2026-12-04 and
2026-11-06 (the live captures, `--listing rest`, v4 on the fake broker) against research's own computation from the 1s bars:
- **The list matches:** 12-04 the same 100 names (pre-open prices within 2e-7, gaps 5e-7, dv60 3e-8, rvol within 3e-4);
  11-06 99 of 100 (the 100th: AGLT, absent from the Oms's volume table — a young listing, < 20 sessions — let KDP in).
- **The breadth did not:** the Oms 41.9 % (12-04) and 54.8 % (11-06) against research's 40.6 % and 53.2 %. Name by name
  (the Oms's `gap_v4_breadth.csv`): 38 stocks on 12-04 trade EXACTLY at their previous close (AEG 8.60 / 8.60, APG, BOOT …).
  The Oms counts them at or below (gap 0); research's 1s bars store the vwap as FLOAT32, so 8.60 came back 8.6000000x and
  the stock counted UP — at random, as the rounding falls. (8 more names only research counts: notes and CEFs the Oms
  excludes — GOOGM, GOOGN, VCX, DXYZ — and young listings.)
- **The fix (research):** a stock is at-or-below when its gap ≤ 1e-6 (`GF_FLAT_TOL`; float32's relative error is ~1e-7) —
  `gapfader_v4_breadth_cs.py`. The share rises a mean +3.55 pp (p90 +5.84, max +19.8); weak days 36.2 % → 43.9 %; the
  flag flips on 198 of 2,597 days. Now research 54.73 % / 42.22 % against the Oms's 54.8 % / 41.9 %.
- **Model B refit on it** (`v4_final_cs.md`, `models/gapfader/gf_v4_coefficients.json` rewritten; the Oms's constants follow):
  weak p +0.202 (t 7.0; was +0.176), W −0.108, L −0.187. The 0.5 % book, cap 10: 2016–23 790 trades · PF 1.59 (was 742 ·
  1.60); 2024–26 **307 · 1.89** (292 · 1.76); live 43 · 1.73 (46 · 1.79). Losing years still 2017, 2019.
- The replays also ran the order path: 11-06 decided 6 Trades; MNST capped at the ask − 1 tick (44.29), bought, its target
  sell filled; BL went out at the first sane quote (09:29:55.75), its 10:00 ratchet exit sold; four had no quote before
  09:29:59 and were never placed (the capture holds only the quotes the live run subscribed — live v4 subscribes the list's).
⚠ Open: the v4b pool (GF-93) holds non-stocks (TSLT / TSLG / TSLR, WGMI, SMCIP on the live-era Trade days) that the Oms's
universe never lists.

## GF-97 — the pool on STOCKS only: 20 % of it was ETFs and the like; refit — the production model (2026-12-07, user)

User: *"Yes, remove the non-stock instruments like ETFs and refit."* The v4b pool (GF-93) came from daily_adjusted's whole
universe; the Oms lists only stocks (CS / ADRC). `gapfader_v4_final.py` now keeps a row only when its ticker is a stock ON THE
DAY (`data/v2/ticker_types` is_stock, the dated join; `GF_STOCKS_ONLY=0` restores the old pool): **39,626 of 49,496 rows**
(leveraged / sector ETFs — TSLT, TSLG, TSLR, WGMI —, preferreds — SMCIP —, notes). Fit on GF-96's flag (`v4_final_cs.md`):

| model B, fit 2016–23, β (t) | intercept | li | weak | dp |
|---|---|---|---|---|
| p (logit) | +0.355 (+11.3) | −0.024 (−1.9) | +0.088 (+2.6) | −0.025 (−2.0) |
| W (log) | +0.728 (+73.5) | +0.315 (+94.2) | −0.103 (−9.6) | −0.001 (−0.3) |
| L (log) | +1.110 (+53.4) | +0.232 (+27.9) | −0.275 (−11.9) | +0.051 (+6.4) |

- Among stocks the weak day acts mostly through SMALLER LOSSES (L −0.275); the cross above the pre-open still enlarges them.
- The 0.5 % book, cap 10: 2016–23 **676 · PF 1.56**; 2024–26 **267 · PF 2.10** (with the non-stocks 307 · 1.89); live 30 · 1.72.
  By year: 2017 −49, 2019 −25 the losing years; 2024 +131, 2025 +168, 2026 +182.
- The gate in depth: weak day −8.0 % (the cross at or below the pre-open), −11.5 % (1 % above it), never (2 % above);
  other days −15.5 %, never with the cross above the pre-open.
- `models/gapfader/gf_v4_coefficients.json` rewritten from this fit (li clipped 3.0 … 16.6 %); the Oms's constants follow
  (pinned by its 200 pins). **This is the production model.**

## GF-98 — the 100-line cap: 14 % of the capped book ranks beyond the list's 100th name, all of it on crash days (2026-12-07, user)

User: *"is the new gapfader system not doing candidate rotation?"* — the Oms's list was cut to its first 100 names (IBKR's
market-data lines) by the pre-open gap. Each day's candidates rebuilt from `universe60/open` (the pre-open gap ≤ −2 %,
stocks, close(D−1) ≥ \$1, dv60_med ≥ \$10M — EVERY listing and no rvol cut, so a rank here is an UPPER bound on the live
Nasdaq list's): median 46 a day, p90 199, p99 878, max 1,635; more than 100 on 21.5 % of days.
- Model B's 0.5 % gate (GF-97): 2,693 trades; 62 % rank beyond 100 — on 35 days, March 2020 most of it (2020-03-16 alone 989).
- **The capped book** (L2's 13 units, one unit = one PF−1, the best first): 1,115 trades; **158 (14.2 %) rank beyond 100,
  72.6 of 500 units, on 35 days** — 2020-03-09…19 (5–21 a day), 2020-06-11 (17), 2024-08-05 (22), 2025-04-03 (21),
  2025-04-07 (8), 2022-02-24 (6) — and single names whose pre-open price was shallow and indication deep (ranks 104–962).
  Their mean trade on those days: 2020-03-16 +14.4 %, 2024-08-05 +4.1 %, 2025-04-07 +4.5 %, 2020-03-12 −1.2 %, 2025-04-03 −0.4 %.
→ The Oms now lists EVERY qualifying name (decided; NoAuctionPrice when no line reached it) and ROTATES the 100 lines
through the list from 09:29:30 to 09:29:52: a line with no auction price 2 s after its request is freed first, else the
shallowest indication above −7 % (model B's shallowest pass is −8.0 %, a weak day; one point for the drift into the cross).
⚠ **12-07 shadow:** the 2 s silence was counted from the REQUEST while the gateway's US data farm was still connecting (the
first ticks 1.95–3.0 s after the requests): 29 of the first 100 names, the list's first among them, were freed before
their first tick and never asked again. Fixed in the Oms: a line is silent 1 s after its FIRST TICK without an auction
price (the price follows a line's first tick within 0.4 s, 112 names), or 5 s after its request with no tick at all; one
name is subscribed from 09:29:00 so the farm is up before the list.

## GF-99 — v4's DAY limit as a FILL SIM on the recorded live indications (2026-12-07, user)

User: *"if we're going to be using limit order like this, we really have to do a fill sim and fill the order if there is
enough trading below it. The cross prints in particular are special as they can fill the order below our limit price,
while regular prints would always fill at exactly the limit price"* — and first on the recorded live indications (synthetic
noise on the cross later). The research book enters at the cross: its indication IS the cross, so the limit always fills.

**Why it matters — Nasdaq's cross is not at 09:30:00.** The trades tape, Nasdaq-listed names with ≥ 200 prints in the first
minute, the cross print's exchange time (the SIP lag 0–6 ms): 2024-08-05 p50 0.71 / p90 1.14 / max 1.46 s; 2025-04-04 0.81 /
1.30 / 1.69; 2025-04-07 1.05 / 1.54 / 1.81; 2026-12-03 0.87 / 1.42 / 1.75; 2026-12-04 0.74 / 1.44 / 1.75 (all names: ~1 %
after 3 s, the illiquid up to minutes). **Another venue printed before the cross in 31–64 % of them, by a median 0.4–0.7 s**
— the Oms's LimitIntoCross cancelled at the first print on ANY venue ≥ 09:30:00 (or 09:30:03): often BEFORE its own cross.

`scripts/equity/gapfader_v4_fillsim.py` (out `data/equity/gapfader/v4fill/sim.parquet`). The indication = the last IBKR
auction price (tick 35) at or before 09:29:55 in the Oms's recordings (`data/equity/gapfader/ibkr_live/`, 27 days 10-26 …
12-04, half-day 11-27 out). ⚠ IBKR sends tick 35 only when it CHANGES, so an old tick is a steady indication, not a stale
one; stale = the line CANCELLED before 09:29:55 (v1's rotation, 11-10 … 12-04: logged from then on; before, 100 fixed lines).
The limit = indication × 1.005 to the tick. **The cross ≤ the limit → filled AT THE CROSS**; else LATE: the first lit print
after the cross strictly BELOW the limit fills AT THE LIMIT (within a window W from 09:30:00); none = MISS. The outcome is
GF-87's from the entry (the target set at the cross). Names: indicated gap ≤ −3 %, pc ≥ \$1, dv60_med ≥ \$10M, Nasdaq.

**The cross vs the indication, lines live at 09:29:55 (616 names, 27 days):** p10 −0.16 %, p50 0.00, p75 +0.17, p90 +0.43,
p95 +0.68, p99 +1.44. The cross above the limit by its width: +0.25 % 18 %, **+0.50 % 8.4 %**, +0.75 % 4 %, +1.00 % 2 %,
+1.50 % 1 %. By the indicated depth (+0.5 %): −3…−5 % 8 % (290), −5…−7 % 7 % (239), −7…−10 % 14 % (59), < −10 % 18 % (28).
(Stale lines, cancelled before 09:29:55: p50 +0.42, p90 +1.36; 46 % above the limit — why the decision needs a live line.)

| live lines, 616 | filled | at the cross | late | missed | net % | late fills' mean | …at the cross | missed, at the cross |
|---|---|---|---|---|---|---|---|---|
| research (all at the cross) | 616 | 616 | – | – | −120.7 | – | – | – |
| W 3 s | 577 | 564 | 13 | 39 | −111.0 | −1.15 | −1.43 | −0.16 |
| W 10 s | 588 | 564 | 24 | 28 | −116.9 | −0.87 | −1.18 | +0.13 |
| W 1 m | 597 | 564 | 33 | 19 | −130.9 | −1.06 | −1.42 | +1.17 |
| W 5 m | 602 | 564 | 38 | 14 | −139.4 | −1.14 | −1.28 | +1.71 |
| W to 10:00 | 610 | 564 | 46 | 6 | −134.1 | −0.83 | −0.99 | +3.45 |

- **The names the cross misses are NOT the winners**: 52 of 616, mean −0.47 % at the cross (all −0.20 %).
- **The late fills are ADVERSE**: a name that comes back through the limit after crossing above it averages −0.8 … −1.2 %
  (−1.0 … −1.4 % had it been filled at the cross; the limit's lower price gives back ~0.3 pp). The longer the order works,
  the more of them it takes and the more winners it would have left; the net is best at **W = 3 s** (−111 vs research −121)
  and worsens from 1 minute on. → **Keep the leftover's life SHORT** — but counted from the listing venue's OWN cross, not
  from the first print anywhere.
- Model B's gate (≥ 0.5 %), the live lines: 31 names on 9 days — research +43.7 % (mean +1.41); the sim at W 3 s / 10 s
  +49.0 (24 at the cross, 1 late, 6 missed: their mean at the cross −0.84); at 1 m +38.3. 7 of 31 (23 %) crossed above
  the limit (the deep names drift more). Too few to rule on the width; the 616 say nothing pays for a wider one.

⏭ The research pool with SYNTHETIC NOISE: the indication = cross / (1 + a draw from the 616's cross-vs-indication, by
depth), the limit, the late fills from the tape — the 2016–26 book under the live fill model.

## GF-100 — the pool under the live fill model, synthetic noise on the indication (2026-12-07, user)

User: *"we could potentially try adding synthetic noise to the cross price to make the fill sims more realistic"*.
`scripts/equity/gapfader_v4_noise.py`: the production model's pool rows (Nasdaq, rvol < 0.02, stocks; 39,626), those at a
mean ≥ 0.25 % at the cross (11,406 on 1,133 days; the margin holds 0.25 % of the gated draws). Each row's indication DRAWN
50 times: ind = cross / (1 + over), over from GF-99's 616 live lines by depth (−3…−7 %: 529, p90 +0.39 %; deeper: 87, p90
+0.71 %). On the drawn indication: model B's gate (gap, weak, dp all from ind), the limit ind × 1.005; the cross ≤ the limit →
the pool's y at the cross; else the first lit print below the limit after the cross within W fills AT THE LIMIT (the tape
09:30:00–09:30:12, `v4fill/tape10/`); else missed. Equal-weighted, no daily cap; the mean of the 50 books (p5 / p95 of net).

| book | 2016–26 trades | net % | PF | 2024–26 trades | net % | PF |
|---|---|---|---|---|---|---|
| research: gate at the cross, filled at the cross | 2,700 | 2,685 | 1.70 | 386 | 628 | 2.16 |
| the gate on the noisy indication, all filled at the cross | 2,920 | 2,715 | 1.65 | 437 | 652 | 2.09 |
| …the live fill model, W 3 s | 2,443 | 2,310 (p5 2,137 / p95 2,447) | 1.65 | 362 | 566 | 2.13 |
| …the live fill model, W 10 s | 2,491 | 2,315 | 1.64 | 376 | 580 | 2.12 |

- **The gate's winner's curse:** it admits the draws whose indication came in DEEPER than the cross, and those are the ones
  the cross then prints above: **20 % of the gated draws** have the cross above the limit (8.4 % of all live lines; the live
  gated names 7 of 31 = 23 %, GF-99 — the same).
- **The cost is VOLUME, not quality:** −16 % trades, −15 % net, PF unchanged (1.65; 2024–26 2.13). The missed draws were
  about average (+1.08 % at the cross vs +0.93 %); the late fills (5 % of the gated, 10 s) +0.33 % (−0.08 % at the cross).
  W = 3 s and 10 s are alike. Every year keeps its sign (2017 −58, 2019 −21 as before).
- ⚠ The noise is drawn independent of the outcome. GF-99's live lines agree (the missed names −0.47 % vs −0.20 %), but 616.

**The limit's width** (the same draws, W 3 s):

| width | cross above the limit (gated) | trades | net % | PF | 2024–26 net % | PF |
|---|---|---|---|---|---|---|
| +0.25 % | 29.8 % | 2,203 | 2,097 | 1.655 | 525 | 2.15 |
| **+0.50 %** | **20.0 %** | **2,443** | **2,310** | **1.655** | **566** | **2.13** |
| +0.75 % | 13.0 % | 2,614 | 2,455 | 1.653 | 595 | 2.11 |
| +1.00 % | 8.7 % | 2,714 | 2,560 | 1.659 | 615 | 2.11 |
| +1.50 % | 5.3 % | 2,796 | 2,618 | 1.655 | 628 | 2.09 |

The width buys volume at a flat PF (a cross fill is at the cross whatever the limit): +1 % takes +11 % net over +0.5 %,
−0.25 % gives up 9 %. What the sim cannot price is the user's reason for 0.5 % — being picked off before the cross.

**The pre-open is ANEMIC** (the 2,700 rows gated at the cross; the tape, every venue): the last minute before 09:30 has a
median of 1 print / 2 shares (p75 5 prints, 384 shares; none at all in 48 %), the last 5 s none in 76 % (p90 3 prints, 3.3 %
of the cross's shares). The cross IS the liquidity: after it the first 3 s trade a median 0.3 % of its shares, 10 s 0.9 %
(p90 35 % / 54 %). A print at or below the cross + 1 % in the last 5 s: 17.5 % of the rows.
**The 09:29:25 indication** (an LOO's: Lightspeed takes Nasdaq LOOs to 09:29:30) on the same 616 live lines: the cross
minus it p50 **+0.33 %**, p90 +1.39 %, p99 +3.05 %; 39 % above +0.5 %, 20 % above +1 %, 3.7 % above +2 % (09:29:55: 8.4 % /
1.6 % / 0.3 %) — the indication drifts UP into the cross over the last 30 s; an LOO would need ~2 % and a noisier gate.

## GF-101 — v4 entered AFTER the cross with a ratcheted maker (2026-12-07, user)

User: *"how would buying after the cross do? We could try using ratchet maker orders that get raised every 3s for
comparison"*. `scripts/equity/gapfader_v4_after_cross.py` (quotes: Massive REST 09:29:30–09:40 per trade; prints: the bulk
tape): the same 2,700 trades (the gate on the cross itself — known after it), \$1,500 each; from the cross + 0.216 s the
§S49ap / GF-68 engine (`flushfader_entry_sim.run`, unchanged): the maker at the bid capped at the cross rounded up, then
the NBBO step (every STEP s without a fill, one tick past max(ours, the bid), never onto the ask, never above C1);
unfilled at 09:40 = not bought. The outcome from the entry (GF-87's rule), + maker rebate / − take fee.

| 2,683 trades (17 without quotes) | fill model | mean fill | entry vs the cross | net % | PF | 2024–26 net | PF |
|---|---|---|---|---|---|---|---|
| **at the cross** (research) | — | 1.00 | 0 | **2,632** | **1.68** | **622** | **2.15** |
| maker at the bid, no step | queue | 0.44 | −48 bp | 353 | 1.16 | 295 | 1.62 |
| step 3 s · cross + 100 bp | queue | 0.56 | −19 bp | 984 | 1.37 | 541 | 2.01 |
| step 3 s · cross + 100 bp | lit | 0.54 | −8 bp | 392 | 1.14 | 272 | 1.49 |
| step 3 s · cross + 200 bp | queue | 0.58 | −6 bp | 953 | 1.35 | 536 | 1.97 |
| step 5 s · cross + 100 bp | queue | 0.55 | −21 bp | 960 | 1.37 | 510 | 1.96 |
| step 10 s · cross + 100 bp | queue | 0.54 | −22 bp | 823 | 1.32 | 474 | 1.89 |

- **March 2020 (1,637 of the trades): the after-cross entry is nearly impossible** — 32 % filled, net −28 vs +1,382 at the
  cross (market-wide halts right after the open, prices running). The crash days carry the book; only the cross gets in.
- **Without 2020** (950): at the cross 1,012 (PF 1.60); step 3 s · +100 bp 812 (1.51; 94 % filled) behind a queue, 351 (1.21)
  in the lit model; 2024–26 541 vs 622. The 29 trades never filled averaged **+6.0 %** at the cross: the winners run away
  from a maker, and what it buys cheaper (−19 bp) does not pay for them.
- The fill model swings it by 2× (queue vs lit) — the after-cross entry is fill-model-bound, the cross is not.
→ **Buy IN the cross.** The step's best (3 s, +100 bp) keeps 37–80 % of the cross's net outside 2020 and ~0 on crash days;
GF-100's DAY limit keeps ~85 % at the same PF. The open question is the limit's exposure BEFORE the cross (below).

**⏭ Open: can the DAY limit trade BEFORE the cross?** LS Connect has no extended-hours flag (Lightspeed sets the session).
The 10-15 route check rested a DAY limit on `NSDQ` at 04:15 — at half the price, so it says nothing about whether such an
order is live in Nasdaq's pre-market session. If it is, a buy at the indication + 0.5–1 % is marketable against any resting
pre-market ask at or below it and fills at that ask before 09:30 (the tape is anemic, so a fill would come from the book,
not from trades). If it is held for the open (a market-hours order), it can only fill in the cross. One live probe answers
it (a 1-share marketable buy DAY on NSDQ before 09:00 ET).

## GF-102 — v4 as a Nasdaq IMBALANCE-ONLY (IO) buy (2026-12-07, user)

User: *"Let's also consider the Imbalance Only orders. Lightspeed doesn't have them, but IBKR should ... they are exactly
what we want and they cannot be picked off"* — and: a DAY limit placed too far can be SHORTED pre-market by someone who
covers with an IO buy in the cross. IBKR's API carries `Order.ImbalanceOnly` (the vendored client, `MIN_SERVER_VER_IMBALANCE_ONLY`).
**Nasdaq's rules** (nasdaqtrader.com/cross, openclose_faqs): an IO order executes ONLY in the Opening Cross ("not at risk
for execution prior to market open"); it may be submitted but not updated or cancelled; unexecuted, it is cancelled after
the cross; it only offsets an imbalance (never adds to one; counted in the paired shares) — and **"IO orders to buy priced
more aggressively than the 9:30 a.m. Nasdaq bid are adjusted to the Nasdaq bid prior to the execution of the Cross"**.
So an IO buy fills only when the cross prints AT OR BELOW Nasdaq's bid.

`scripts/equity/gapfader_v4_io.py`: the 2,700 trades gated at the cross; the bid = the NBBO bid standing before the cross
print (GF-101's REST quotes; p50 0.8 s old). ⚠ The NBB is ≥ Nasdaq's own bid, so every fill rate here is an UPPER bound.
The cross vs that bid: p10 −0.74 %, p25 0.00, **p50 +0.45 %**, p75 +1.83, p90 +3.87 — the cross normally prints INSIDE the
spread (Nasdaq's price minimizes the distance from the midpoint), above the bid.

| | n | share | mean y | net | PF |
|---|---|---|---|---|---|
| all, at the cross (research) | 2,700 | 1.00 | +0.99 | 2,685 | 1.70 |
| the cross BELOW the bid (an IO fills in full) | 432 | 0.16 | +2.60 | 1,121 | 3.34 |
| AT the bid (the queue decides) | 222 | 0.08 | +1.18 | 261 | 1.92 |
| ABOVE the bid (no IO fill) | 1,861 | 0.69 | +0.61 | 1,128 | 1.41 |
| no quote before the cross | 185 | 0.07 | +0.94 | 175 | 1.53 |
| **IO filled (below + at), at most** | **654** | **0.24** | **+2.11** | **1,382** | **2.81** |
| 2016–23 ex 2020: IO / all | 111 / 565 | 0.20 | +1.03 / +0.69 | 115 / 389 | 1.56 / 1.34 |
| 2020: IO / all | 444 / 1,749 | 0.25 | +2.51 / +0.95 | 1,116 / 1,669 | 3.98 / 1.77 |
| 2024–26: IO / all | 99 / 386 | 0.26 | +1.53 / +1.63 | 151 / 628 | 1.82 / 2.16 |

- An IO buy takes **at most a quarter of the book**: the trades with selling heavy enough to push the cross to the bid.
  Those are good (PF 2.81, all of it 2020's), but in 2024–26 they are no better than the rest (PF 1.82 vs 2.16) and the
  book keeps **24 % of the net** (151 of 628). The 69 % whose cross prints above the bid (PF 1.41 overall, 2.17 in 2024–26)
  are out of an IO's reach whatever its limit.
- So the IO is not a replacement for the DAY limit (GF-100: ~85 % of the net, PF flat); it only removes the pre-cross
  exposure. The exposure exists only if Lightspeed's DAY limit is live in the pre-market session (the open question above).

## GF-103 — the DAY limit's exposure BEFORE the cross, and fills from the ASK (2026-12-07, user)

User: *"LOOs cannot be filled before the auction and the day limit orders could. What we should be checking is both for tape
fills and whether the quotes go below our orders ... If the ask went below our order we should count that as a fill."*
(GF-99/100 counted prints only, after the cross only.) `scripts/equity/gapfader_v4_precross.py`: the WORST case — the
DAY limit LIVE in the pre-market book from its placement (09:29:55.5) to 09:30:00 (from 09:30:00 to its own cross it is in
Nasdaq's opening process; other venues' trades then cannot reach it). Placed at min(ind × 1.005, the ask − 1 tick) on the
standing NBBO (the Oms's cap). It fills AT THE LIMIT at the first sane NBBO ask at or below the limit, or the first lit
print (any venue) strictly below it; then the cross; then late fills (the same two tests) within 3 s. ⚠ A pre-market print
on ANOTHER venue below our Nasdaq bid counts as our fill — an upper bound (whether such a trade-through must reach us
pre-market is not settled here); the ask-based fills are the firm part.

**⚠ The Oms's cap needs a quote, and Massive's stream sends no snapshot:** the list's quotes are subscribed at 09:29:30, and a
name with no NBBO update from then to its placement is NOT PLACED — **33 % of the pool's gated draws (41–44 % outside
2020; their mean at the cross +1.24 %), 59 % of the 616 live names**. A production bug: the cap needs the standing quote
(IBKR's lines send it on subscription; or a REST NBBO at 09:29:55).

Every order placed (the cap where a quote exists, else ind × 1.005), the order live pre-market:

| | pre-cross fills | their cost vs the cross | at the cross | late | missed | net % | PF | all at the cross |
|---|---|---|---|---|---|---|---|---|
| pool, all (133,456 gated draws) | 12.2 % (ask 3.5 %) | 1.25 → 0.94 % (limit +0.31 % above) | 70.1 % | 4.8 % | 12.9 % | 2,207 | 1.65 | 2,659 · 1.70 |
| pool, ex 2020 | 14.9 % | 1.55 → 1.16 % | 67.6 % | 7.8 % | 9.6 % | 839 | 1.55 | 1,005 · 1.60 |
| pool, 2024–26 | 16.5 % | 1.98 → 1.57 % | 65.8 % | 8.8 % | 9.0 % | 530 | 2.06 | 619 · 2.16 |
| live lines (616, unselected) | 28.9 % (ask 3.4 %) | −0.08 → −0.52 % (limit +0.46 %) | 60.2 % | 4.4 % | 6.5 % | −179 | – | −121 |

- Even in the worst case the pre-cross fills cost ~0.3–0.4 pp on 12–17 % of the orders (~4 % of the net); most of the
  gap to "all at the cross" is the MISSED orders (9–13 %), as in GF-100.
- The live lines (every gap name, thin ones included) are hit far more often (29 %): the pre-market prints below the
  limit are in the thin names. v4's gate keeps the liquid deep names.

**GF-103b — ⚠ Nasdaq keeps trading a symbol in EXTENDED HOURS until that symbol's own cross** (user: "I assumed that the
order would be left in the continuous book until the auction"; check on `participant_timestamp`, user). Nasdaq-listed
names crossing > 0.3 s after 09:30, Nasdaq's own prints between 09:30:00 and their cross: 2026-12-04 7,458 (663 tickers),
2025-04-07 ~6,500 — **all but ~10 carry condition 12 (Form T, an extended-hours trade)**, a median 0.3–0.65 s before the
cross; the few without it print at the cross's instant. So an order eligible for extended hours stays executable in
Nasdaq's continuous book until the cross; a regular-hours-only order waits for it. (GF-103's first run, which closed the
window at 09:30:00, was wrong for an extended-hours order.)
The rerun (`GF_PRE=nasdaq GF_ALWAYS_PLACE=1`): from the placement to its OWN cross, a Nasdaq print (exchange 12) at or
below our limit fills us at the limit (our bid, ind + 0.5 %, is normally Nasdaq's best: a seller there meets us first):

| order live pre-market (extended hours), every order placed | pre-cross fills | their mean vs at the cross | net % | PF | all at the cross |
|---|---|---|---|---|---|
| pool, all | **28.0 %** (limit +0.34 % above the cross) | +0.14 vs +0.53 % | 1,963 | 1.56 | 2,659 · 1.70 |
| pool, ex 2020 | 33.5 % | +0.48 vs +0.87 % | 726 | 1.47 | 1,005 · 1.60 |
| pool, 2024–26 | **36.8 %** | +1.34 vs +1.72 % | 486 | 1.97 | 619 · 2.16 |
| live lines (616, unselected) | 56.7 % | −0.70 vs −0.29 % | −243 | – | −121 |

→ **If Lightspeed's DAY limit is extended-hours eligible, a third of v4's orders are filled before the cross at our limit,
~0.4 pp worse each: −22 % (2024–26) to −26 % of the net.** If it is regular-hours only, none are. The deciding fact is
untested (Lightspeed's API has no session flag).

**GF-103c — Nasdaq's rules for an order entered at 09:29:55** (SEC filings SR-NASDAQ-2021-004 = Rule 4752, SR-NASDAQ-2022-069
= Rule 4703, read 2026-12-07; ⚠ to be confirmed against the current rulebook). Rule 4752(a)(10): *"'Market Hours Orders'
shall mean any order ... designated with a time-in-force of MIOC, MDAY, MGTC. Market Hours Orders shall be designated as
'Early Market Hours Orders' if entered into the System prior to 9:28 a.m. and shall be treated as MOO and LOO ... for the
purposes of the Nasdaq Opening Cross. Orders entered into the System at 9:29:30 a.m. ET or after with a Time-in-Force other
than an IOC shall be designated as 'Late Market Hours Orders' and shall be treated as imbalance-only orders for the
purposes of the cross. Beginning at 9:25 a.m., requests to cancel or modify Market Hours Orders shall be suspended until
after completion of the Opening Cross."* System-hours orders (SDAY, SGTC, …) are "Open Eligible Interest" (they cross like
the continuous book, and trade in extended hours until the cross, GF-103b). An IOC deactivates "immediately after
determining whether the Order is marketable" (Rule 4703(a)); the cross-only IOC is an order FLAGGED for the Opening Cross
(an LOO), and those are rejected from 09:29:30 (Rule 4752: "All other Opening Cross/Market Hours Orders entered at or
after 9:28 a.m. will be rejected", the late LOOs to 09:29:30 excepted).
→ **v4's DAY limit at 09:29:55 is EITHER an imbalance-only order in the cross (a market-hours DAY: repriced to the Nasdaq
bid, GF-102's ≤ 24 % fill) OR a system-hours order exposed in extended hours until its cross (GF-103b: −22…−26 % of the
net)** — which one depends on the session Lightspeed stamps, untested. An order entered BEFORE 09:29:30 (an LOO, or an
early market-hours order) crosses in full with neither problem — v1's 09:29:25 LOOs (131 live buys, all at the cross print).

**GF-103d — the width at 0 / +0.25 / +0.5 %** (user), every order placed, the 09:29:55 indication; "extended" = GF-103b's
exposure (Nasdaq's prints at or below the limit until our own cross), "cross only" = no exposure (NOT available to an order
entered at 09:29:55 per GF-103c — the reference an earlier order could reach, with a noisier indication):

| width | exposure | pre-cross | at the cross | late | missed | net % (all) | PF | net 2024–26 | PF |
|---|---|---|---|---|---|---|---|---|---|
| 0 % | extended | 15.1 % | 26.2 % | 13.1 % | 45.6 % | 1,241 | 1.55 | 359 | 2.02 |
| +0.25 % | extended | 23.8 % | 51.2 % | 4.8 % | 20.3 % | 1,946 | 1.61 | 482 | 2.04 |
| +0.5 % | extended | 28.0 % | 55.3 % | 3.2 % | 13.5 % | 1,963 | 1.56 | 486 | 1.97 |
| 0 % | cross only | – | 35.4 % | 16.2 % | 48.4 % | 1,164 | 1.54 | 350 | 2.03 |
| +0.25 % | cross only | – | 72.3 % | 6.2 % | 21.6 % | 2,043 | 1.67 | 500 | 2.10 |
| +0.5 % | cross only | – | 81.1 % | 4.3 % | 14.6 % | 2,237 | 1.67 | 537 | 2.11 |
| (research: all at the cross) | | | 100 % | | | 2,659 | 1.70 | 619 | 2.16 |

- At the indication itself (0 %) half the orders miss: −53 % of the net.
- With the extended-hours exposure, **+0.25 % nets the same as +0.5 % (1,946 vs 1,963; 2024–26 482 vs 486) at a better PF
  (1.61 vs 1.56; 2.04 vs 1.97)** and fewer early fills (24 % vs 28 %): the exposure costs 5 % of the net at +0.25 % and 12 %
  at +0.5 %, which eats the wider limit's extra crosses.
- The 616 unselected live lines are hit before the cross 38 % / 53 % / 57 % of the time (0 / +0.25 / +0.5 %).

## GF-104 — v4 as an LOO decided at 09:29:25, synthetic noise with the live drift (2026-12-07, user)

User: *"I guess we have to go back to LOO orders. In lieu of having NOII data we could inject synthetic noise with negative
drift to the cross price and do several runs"*. `scripts/equity/gapfader_v4_loo.py`: the pool rows (model B ≥ 0.10 at the
cross; the margin holds ≤ 1 % of the gated); the 09:29:25 indication = cross / (1 + over), over drawn from the 616 live
lines' cross vs their 09:29:25 IBKR auction price (−3…−7 %: p50 +0.31 %, p90 +1.36 %; deeper: p50 +0.55 %, p90 +1.75 %),
rescaled over = drift × median + spread × (draw − median). The gate on the drawn indication; the LOO fills AT THE CROSS
when the cross ≤ ind × (1 + width), else nothing. 50 draws; ⚠ pre and the weak flag keep their 09:29:30 / 09:29:55 values.
Research (all at the cross): 2,700 · net 2,685 · PF 1.70; 2024–26 628 · 2.16.

| drift / spread | width | gated | filled | net % (p5–p95) | PF | 2024–26 net | PF |
|---|---|---|---|---|---|---|---|
| ×1 / ×1 (the live draws) | +0.5 % | 3,570 | 1,297 | 1,244 (1,011–1,448) | 1.68 | 298 | 2.18 |
| ×1 / ×1 | +1 % | 3,570 | 2,079 | 1,853 (1,609–2,072) | 1.62 | 450 | 2.04 |
| ×1 / ×1 | **+1.5 %** | 3,570 | 2,865 | **2,422** (2,280–2,629) | **1.60** | **615** | **2.01** |
| ×1 / ×1 | **+2 %** | 3,570 | 3,106 | **2,593** (2,404–2,774) | **1.59** | **674** | **2.03** |
| ×0 / ×1 (no drift) | +2 % | 2,923 | 2,649 | 2,488 | 1.66 | 568 | 2.06 |
| ×1 / ×1.5 | +2 % | 3,805 | 2,833 | 2,384 | 1.60 | 613 | 2.04 |
| ×1.5 / ×1 | +2 % | 3,873 | 3,283 | 2,590 | 1.56 | 682 | 1.95 |
| ×2 / ×1 | +2 % | 4,163 | 3,336 | 2,528 | 1.54 | 691 | 1.93 |
| ×2 / ×1.5 (the worst) | +2 % | 4,427 | 2,853 | 2,234 | 1.56 | 596 | 1.95 |

(the full 32-row grid in `logs/gapfader_v4_loo.log`)
- **An LOO at +1.5–2 % keeps 85–97 % of the research net at PF ~1.6 (2024–26 ~2.0)** on the live draws, and +2 % stays at
  2,234–2,593 across the whole grid — vs the 09:29:55 DAY limit's ~1,950 (+0.25 / +0.5 %, extended hours, GF-103d; ⚠ those
  runs gated only within the 2,700 rows) — with no pre-cross exposure, no leftover to cancel, no session question.
- The drift DEEPENS the 09:29:25 indication, so the gate admits more names (2,923 → 3,570 → 4,163) whose cross is
  shallower than their indication; the PF gives up ~0.1 for them. Narrow limits are hurt most (+0.5 %: 64 % missed).
- ⚠ A wide LOO raises the cross price when we are a big part of it (v1: the cross at our limit in 8 of 12 fills above 25 %
  of the cross; 2 of 79 at ≤ 2 %) — the paired cap (2 % of the paired shares) is what keeps a +2 % limit cheap.

## GF-104b — model B refit on the LOO TIMING, and GF-104 on it (2026-12-07, user)

The LOO is decided at 09:29:25, so everything v4 measures moves 30 s earlier: the list's pre-open VWAP 09:28:00..09:29:00
(premarket volume to 09:29:00; `gapfader_v4data2.py` with GF_PRE_FROM=34080 GF_PRE_TO=34140 → pool `v4c`, its tape cache
reused from `v4b`: 850 of 291,727 rows lack one, pool 119,875 vs 119,902) and the breadth on each stock's last 1s bar
before 09:29:25 (`gapfader_v4_breadth25.py` → `gauges_v4_loo_cs.parquet`: vs 09:29:55 corr 0.998, the weak flag agrees on
98.2 % of days). Fit (`gapfader_v4_final.py`, GF_TIMING=loo) → `models/gapfader/gf_v4_loo_coefficients.json` (NOT the
production file): p [+0.360, −0.024, +0.082, −0.032], W [+0.726, +0.316, −0.102, −0.002], L [+1.104, +0.232, −0.271,
+0.054] — the production model's to the second decimal. The 0.5 % book at the cross, cap 10: 2016–23 720 · 919 · PF 1.64
(production 676 · 788 · 1.56), 2024–26 274 · 397 · 1.92 (267 · 443 · 2.10), live 32 · 54 · 1.98 (30 · 38 · 1.72).

GF-104 on the refit (GF_MODEL / GF_POOL; uncapped, equal-weighted; research at the cross: 2,780 · 2,733 · PF 1.69;
2024–26 638 · 2.12):

| drift / spread | width | filled | net % (p5–p95) | PF | 2024–26 net | PF |
|---|---|---|---|---|---|---|
| ×1 / ×1 (live draws) | +1 % | 2,156 | 1,964 (1,750–2,205) | 1.65 | 476 | 2.04 |
| ×1 / ×1 | **+1.5 %** | 2,961 | **2,559** (2,352–2,708) | 1.62 | **646** | 2.01 |
| ×1 / ×1 | **+2 %** | 3,216 | **2,737** (2,515–2,903) | 1.61 | **701** | 2.00 |
| ×0 / ×1 | +2 % | 2,762 | 2,598 | 1.67 | 597 | 2.02 |
| ×1.5 / ×1 | +2 % | 3,404 | 2,763 | 1.59 | 721 | 1.95 |
| ×2 / ×1.5 (the worst) | +2 % | 2,962 | 2,390 | 1.59 | 636 | 1.97 |

→ On the refit model an LOO at +2 % keeps the research net (2,737 vs 2,733; 2024–26 701 vs 638 — the drift-deepened gate
takes more trades) at PF 1.61 vs 1.69, and 2,390 in the worst noise of the grid. +1.5 % ≈ 94 % of it.

## GF-105 — DE-BIASING the 09:29:25 indication for the gate, and GF-104c (conditional draws) (2026-12-08, user)

User: *"Yes, we should de-bias it"* (GF-104's drift lowers the gate's effective bar: the indication sits below the cross,
so model B sees a deeper gap than the cross prints). `scripts/equity/gapfader_v4_debias.py`; z = ln(cross / the 09:29:25
IBKR auction price) on the 616 live lines (median +0.33 %, mean +0.52 %), the pre-open price on the LOO window
(09:28:00..09:29:00). By where the indication sits vs the pre-open price: more than 1 % below it z = +0.80 % (median),
0.2–1 % below +0.40, within ±0.2 % +0.11, above ~0; by depth −3…−5 % +0.22, −5…−7 +0.35, −7…−10 +0.70, < −10 +0.57
(depth mostly through the shortfall); weak days +0.40 vs +0.20; IBKR's imbalance tick is 0 for 97 % of the names (useless).
Leave-one-day-out (27 days; the gate at the cross passes 30 of the 616):

| de-bias | z bias | z MAE | gate agrees | false pass | false fail | passes | mean error |
|---|---|---|---|---|---|---|---|
| M0 none | +0.518 % | 0.589 % | 96.1 % | 23 | 1 | 52 | +0.051 |
| M1 median by depth | +0.164 | 0.512 | 97.7 % | 8 | 6 | 32 | +0.012 |
| M2 1 + short + rise + weak | +0.020 | 0.479 | 98.1 % | 8 | 4 | 34 | +0.012 |
| **M3 M2 + li** | **+0.017** | **0.466** | **98.1 %** | 6 | 6 | **30** | **+0.009** |

short = max(ln(pre / ind), 0), rise = max(ln(ind / pre), 0), li = ln(max(−gap_ind, 0.005)) — short, rise and li CLIPPED to
the fit's 1 / 99 % (short ≤ 5.2 %, rise ≤ 2.5 %, li in [−3.51, −1.76]: unclipped, a −60 % indication against a −10 %
pre-open predicted +18 %). M3 on all days: z = 0.0123 + 0.2494 short − 0.0465 rise + 0.0006 weak + 0.0034 li
(`models/gapfader/gf_v4_debias.json`): **the cross recovers ~25 % of the indication's shortfall below the pre-open price**
(and gives back ~5 % of a rise above it); depth and the weak flag add ~nothing once the shortfall is in (M2 ≈ M3). The gate uses ind × exp(ẑ); the LOO's limit and the paired cap stay on the raw indication.

**GF-104c — the LOO with the drift drawn CONDITIONALLY** (a pool row's z from the live lines whose pre-open price sat alike
against their cross: quintiles of u = ln(pre / cross), medians +0.68 / +0.32 / +0.26 / +0.27 / +0.26 %), the v4c pool and
the LOO-timing model. Research at the cross: 2,780 · 2,733 · PF 1.69; 2024–26 638 · 2.12.

| drift | gate | width | gated | filled | net % (p5–p95) | PF | per fill | 2024–26 net | PF |
|---|---|---|---|---|---|---|---|---|---|
| ×1 | raw | +2 % | 3,676 | 3,315 | 2,830 (2,663–2,990) | 1.61 | 0.85 % | 729 | 2.02 |
| ×1 | M1 | +2 % | 2,765 | 2,465 | 2,496 (2,319–2,650) | 1.70 | 1.01 % | 546 | 2.09 |
| ×1 | **M3** | **+2 %** | **2,588** | **2,323** | **2,467 (2,307–2,625)** | **1.74** | **1.06 %** | **522** | **2.11** |
| ×1.5 | raw | +2 % | 4,240 | 3,112 | 2,596 | 1.60 | 0.83 % | 674 | 2.00 |
| ×1.5 | M3 | +2 % | 2,922 | 2,187 | 2,242 | 1.71 | 1.03 % | 483 | 2.08 |

- **De-biased, the gate means what research's does:** 2,588 gated (research 2,780), PF 1.74 (1.69), 1.06 % a fill; the
  raw gate takes ~1,100 more names at 0.85 % a fill and PF 1.61. The raw gate's extra net (+380) is the gate set lower by
  accident — in L2's capped book those trades would compete with better ones.
- The de-bias holds when the drift is 1.5× the live one (PF 1.71 vs raw 1.60).
- ⚠ 27 days, one fit; refit it as the shadow / live days add ~100 names a day (the rotation covers the whole list).

## GF-106 — v4's EXIT grid: the ½-gap target vs other targets, no target, later stops (2026-12-08, user)

User: *"The 1/2 gap target was based on the old system, and we should backtest whether we should keep it on the new one
or whether removing or loosening it might do better."* v4's trip is v1's: bought at the cross, a resting sell at cross +
f (pc_total − cross) with f = ½, the 10:00 stop exits the rest at the \$5k VWAP from 10:00. `gapfader_v4_exits_data.py`
scores GF-104b's LOO-timing pool (v4c; Nasdaq, rvol < 0.02) over f ∈ 0.25 … 1.25 (GF-87's fill rule: lit fillable shares
strictly above the target ≥ ceil(\$1,500 / cross), from 09:30:01; tape to 12:00) and stops 10:00 … 15:50 (the \$5k VWAP from
the stop on the 1s bars); f = none = the stop alone. Parity: (½, 10:00) reproduces the pool's hit and y on 100 % of the
49,648 rows. `gapfader_v4_exits.py` runs the production book on each variant (stocks only, the LOO gauge, model B, gate
0.5 %, PF−1 units, cap 10): (a) the CURRENT gate — model B fit on (½, 10:00) selects and sizes, the variant changes only
the outcome; (b) model B REFIT on the variant's own outcome. Full tables: `data/equity/gapfader/v4exits/gf106_exits.md`.

(a) the current gate, cap 10 — net (units·%) · PF:

| target · stop | 2016–23 (725) | 2024–26 (277) | live (33) | 2024–26 max DD |
|---|---|---|---|---|
| 0.25 · 10:00 | 355 · 1.31 | 243 · 1.72 | 34 · 1.77 | 44.8 |
| 0.375 · 10:00 | 654 · 1.52 | 332 · 1.90 | 52 · 2.19 | 31.2 |
| **0.5 · 10:00 (production)** | **816 · 1.64** | **369 · 1.98** | **54 · 2.16** | **36.0** |
| 0.75 · 10:00 | 887 · 1.68 | 368 · 1.93 | 64 · 2.36 | 34.0 |
| 1 · 10:00 (the previous close) | 872 · 1.66 | 397 · 2.00 | 69 · 2.47 | 32.9 |
| **none · 10:00** | **880 · 1.66** | **419 · 2.06** | **64 · 2.36** | **32.9** |
| none · 10:15 | 937 · 1.64 | 487 · 2.11 | 42 · 1.66 | 38.9 |
| none · 10:30 | 966 · 1.64 | 420 · 1.90 | 26 · 1.34 | 31.9 |
| none · 11:00 | 1,009 · 1.64 | 394 · 1.74 | 37 · 1.50 | 40.8 |
| 0.5 · 11:00 | 916 · 1.63 | 342 · 1.68 | 16 · 1.21 | 34.1 |
| none · 12:00 | 1,085 · 1.66 | 332 · 1.54 | 44 · 1.56 | 81.1 |
| none · 15:50 | 884 · 1.44 | 248 · 1.34 | 50 · 1.71 | 79.6 |

The target's fill on the gated trades (2016–26): f = ¼ 60 % by 10:00 (median 3 min after the open), ½ 32 % (10 min), ¾
12 %, 1 4 %, 1¼ 2 %.

- **The ½ target gives up money: no target (the 10:00 stop alone) is +8 % net on 2016–23, +14 % on 2024–26, +17 % live**,
  at an equal or better PF (1.66 / 2.06 / 2.36 vs 1.64 / 1.98 / 2.16) and a lower 2024–26 drawdown (32.9 vs 36.0). The
  curve is monotone up to ~0.6 and flat after it: a tight target sells the names that keep filling the gap (¼: −57 %
  of the net), anything ≥ ¾ is ≈ no target (it rarely fills before 10:00). f = 1 (sell at the previous close, the gap
  filled) ≈ none.
- **By year (cap 10)** none · 10:00 beats ½ · 10:00 in 7 of 11 years (2018-21, 2023, 2025, 2026), loses 2016 (−1.6 vs
  +10.9), 2017 (−39.5 vs −35.1), 2022 (+12.8 vs +18.0), 2024 (+106 vs +118) — a modest, not a structural, gain.
- **Keep the 10:00 stop.** Later stops add on 2016–23 (to +23 % over none · 10:00 by 12:00) but not on 2024–26 past
  10:15 and not live; the drawdown is 2.5× by 12:00, and the afternoon (13:00 … 15:50) nets the same on 2016–23 (845-904)
  and less on 2024–26 (248-347) and live (46-57), at a lower PF in every era (1.34-1.54). 10:15 is the one later stop ahead
  in both research eras (937 · 487) but live it trails (42 vs 64 on 33 trades): noise either way.
- **(b) Refit on the variant's own outcome is NOT better**: none · 10:00 refit takes 919 / 352 trades (gate 0.5 % on its
  higher means) for net 978 / 424 / 84 at PF 1.58 / 1.75 / 2.24 — more trades at a lower PF than keeping the current
  model and only dropping the target; the later-stop refits admit 2-3× the trades at PF ≤ 1.5.
- → **Proposal: drop the target (or set it at the previous close, f = 1), keep the 10:00 stop and the current model.**
  The Oms change is one config value (V4Config.TargetFraction; none = no resting sell before the stop).

## GF-107 — the gap-UP SHORT: v4 turned around (2026-12-20, user)

> *"see if shorting large gaps upwards works as a mean reversion strategy. Does it work better when the market is up
> based on the median open feature? … go over all the features that GapFaderV4 has on the long side and invert them."*

**Pool** (`scripts/equity/gapfader_short_data.py` → `data/equity/gapfader/v4s/pool.parquet`, 157,926 rows, 4 h 16 m):
v4's universe mirrored — universe60/open (stocks ≥ \$1, dv60_med ≥ \$10M, no half-days), the cross gap ≥ +3 %, the
pre-open VWAP 09:28-09:29 (LOO timing), rvol < 0.25 kept. A SHORT sold at the actual cross (cond 16, listing exch);
exits mirrored: cover at the previous close (v4 live, f = 1) if the lit shares strictly BELOW it from 09:30:01 reach
ceil(\$1,500 / cross), else the \$5k VWAP at 10:00; also ½-gap, and no target to 10:00 / 10:15 / 11:00 / 12:00 / 15:50.
Cost 0.40 c/sh, **no borrow fee and no locate check** (an upper bound). Breadth mirrored
(`gapfader_short_breadth.py` → `universe60/gauges_short_loo_cs.parquet`): share_up / share_down / med_gap of the
stocks-only universe at 09:29:25; share_down reproduces v4's gauge exactly. "Strong" = med_gap > 0.
Reports: `data/equity/gapfader/v4s/short_model.md` (`gapfader_short_model.py`), `short_rules.md`
(`gapfader_short_rules.py`). The v4 cut below = Nasdaq, rvol < 0.02. Live = 2026-10-26 … 12-04 (28 sessions).

**Findings**

- **It works, but only on BIG gaps.** v4's exit, by the cross gap (mean % · PF): +3…5 ≈ 0 (PF 0.94 / 1.00), +5…7
  ≈ 0 / 1.28, +7…10 1.03 / 1.16, **+10…15 1.24 / 1.63, +15…25 3.24 / 1.33** (2016–23 / 2024–26). The long fades
  from a 3 % gap down; the short needs ≥ +10 %. Plain rules (v4's exit, no cap, equal weight):

  | rule | 2016–23 | 2024–26 | live |
  |---|---|---|---|
  | gap ≥ +10 % | +0.96 · 1.57 · 88/yr | +1.15 · 1.65 · 108/yr | +2.07 · 5.58 · 76 |
  | gap ≥ +12 % | +1.62 · 2.04 · 43/yr | +1.57 · 1.89 · 57/yr | +2.45 · 7.93 · 45 |
  | gap ≥ +15 % | +3.18 · 4.08 · 17/yr | +1.54 · 1.73 · 21/yr | +4.11 · 24.0 · 16 |
  | gap ≥ +20 % | +5.02 · 5.26 · 4/yr | +5.05 · 8.63 · 7/yr | (2) |

- **The market: a moderately up market helps; a very strong one does not.** By the median premarket gap, cross gap
  ≥ +7 %: < −0.5 % PF 1.34 · −0.5…−0.2 1.00 · −0.2…0 0.93 · 0…+0.2 1.14 · **+0.2…+0.5 % 1.65 (1.67 / 1.99 by era)** ·
  > +0.5 % 1.03. At +3…7 % the sign flips (not-strong days better; strong +0.5 %+ days lose, PF 0.87). Within the
  tradeable gaps the band med_gap ∈ (0, +0.5 %] is the best cell at every threshold and in both eras: gap ≥ +10 %
  1.86 / 1.69 (all 1.57 / 1.65), ≥ +12 % 2.41 / 2.55 (2.04 / 1.89). Plain "strong" (med_gap > 0) adds a little at
  ≥ +10-12 % (1.62 / 1.78; 2.01 / 2.23); "not strong" is worse there (1.42 / 1.28). In the models, *strong* gets a
  NEGATIVE coefficient (p t −5.5) — fit on all gaps it is dominated by the +3…7 % rows, where the sign is the other way.
- **The models are the wrong tool here.** li clipped at the 99th pct (13 %) saturates W and L, so model A's mean on a
  strong day tops out at +0.40 % — under the 0.5 % gate it NEVER trades a strong day, the day the short works best.
  M0 (li only) at 0.5 % ≈ "gap ≥ ~12 %": PF 2.31 / 2.30 / 7.35 live, 268 + 123 trades. Rules beat models A/B
  (PF 1.3-1.4). A refit would need the gap unclipped (or bands) and the med-gap band, not a linear *strong*.
- **The exit:** at gap ≥ +7 % no target to **11:00** is the best both eras (PF 1.31 / 1.54 vs v4's 1.18 / 1.33);
  at ≥ +10 % strong 11:00 PF 1.79 / 2.02 (v4 exit 1.62 / 1.78); the ½-gap target is worst. 15:50 is flat on 2016–23.
- **Premarket volume:** like the long, quiet is better — rvol 0…0.02 PF 1.22 (Nasdaq), 0.02…0.05 1.14, ≥ 0.05 ≈ 1.0.
  NYSE ≈ Nasdaq at rvol < 0.02 (1.27), so the short need not be Nasdaq-only (the long is, for the auction data).
- **How often — NOT more often than the long.** Nasdaq, rvol < 0.02, 2016 … 2026-09: at 7 % the long has 479 trades
  on 99 days a year, the short 322 on 96; at 10 % 196 / 52 vs 93 / 45; at 15 % 48 / 17 vs 18 / 13. Gap-ups are rarer
  than gap-downs at depth, and the short needs a deeper gap. Trading days with a short ≥ +10 %: ~45 / yr (strong ~32).
- **By year** (model A/B, 0.5-0.75 gate) 2019 loses (PF 0.3-0.4) and 2024 is flat; the rest positive. Live 10-26 …
  12-04 was a strong gap-up fade period (PF 5-8): don't read it as the expectation.

- **GF-107c (2026-12-21, user: "how does the median market gap of 0.5 % and more do?") — at gaps ≥ +10 % a VERY
  strong market is fine too; the weak cell is med_gap ≤ 0.** Gap ≥ +10 %, 11:00 exit: med ≤ 0 PF 1.26 / 1.13 ·
  (0, +0.5 %] 1.87 / 1.88 · > +0.5 % 1.74 / 2.21 (v4's exit: 1.42 / 1.28 · 1.86 / 1.69 · 1.46 / 1.92). Gap ≥ +12 %,
  11:00: 1.51 / 1.06 · 2.58 / 2.81 · 2.16 / 1.54. The "> +0.5 % is flat" finding above holds only for the +7…10 %
  gaps. But the > +0.5 % days are few and crowded: 13 days/yr carry 38 trades/yr at ≥ +10 % (> +1 %: 6 days, 27
  trades, ~4.5 a day; live, 2 such days held 56 of the 76 trades) — one correlated bet per day, the cap binds.
  → the market gate for the short is simply **med_gap > 0**, not a band.
- **GF-107d (2026-12-21, user: "past 10 %, does the gap size increasing improve the PF?") — yes, broadly.** No target,
  11:00, all (PF 2016–23 / 2024–26, mean %): +10…12 % 1.30 / 1.67 (+0.60 / +1.14) · +12…15 % 1.33 / 2.06 (+0.70 /
  +1.88) · +15…20 % 4.15 / **0.83** (+3.26 / −0.53) · +20…30 % 2.90 / 4.31 (+2.77 / +4.45) · ≥ +30 % 7 trades, all
  winners (+8…15 %). The mean per trade climbs ~5× from the first band to +20 %; the one break is 2024–26's +15…20 %
  (37 trades, 11 days a year) — the same in v4's exit (0.94) and with med > 0 (0.77). ≥ +15 % is 17-20 trades a year,
  so above +15 % the bands are thin. → the gap is a SIZING feature (PF−1 by band), not only a gate.
- **GF-107e (2026-12-21, user: "Does shorting NYSE setups at the open work?") — not in recent years; Nasdaq only, as
  the long.** ⚠ The pool has NYSE crosses only from 2019-10 (0 rows 2016-18), and 2020 holds 546 of NYSE's 736
  2016–23 trades at gap ≥ +10 % (the crash and rebound: 11-09 125 names, 03-13 93, 03-24 68). Gap ≥ +10 %, rvol < 0.02,
  11:00, PF 2016–23 / 2024–26: Nasdaq 1.65 / 1.74, NYSE 2.03 / **1.17** (v4's exit 1.97 / **0.94**); day-weighted
  (the mean of day means) Nasdaq 1.82 / 1.58, NYSE 1.52 / 1.12. NYSE by year 2019 1.35 · 2020 2.25 · 2021 0.77 · 2022
  2.03 · 2023 1.52. The open: NYSE's cross is median 192 s late (p90 623 s; Nasdaq 0.9 s). NYSE names that opened on
  time (≤ 5 s, 261) do NOT fade (PF 1.08); the delayed ones did before 2024 (2.1-3.4) but 2024–26 only 1.06-1.25
  (120 + 98 trades). The specialist's delayed open (GF long finding) eats the short's edge too, if a little later.
  → **Nasdaq only.**
- **GF-107f (2026-12-21, user: "a big losing trade was the cause of this bucket going negative?") — 2024–26's
  +15…20 % (37 trades, PF 0.83, 11:00) is ONE DAY more than one trade.** Worst: VSAT 2024-08-08 −19.2 % (MAE +30 %),
  then MTSR −13.8, ADPT −11.8, IESC −10.3; without the worst PF 0.99, two 1.16, three 1.36; 20 losers of 37, median
  −0.57. 2024-08-07/08 (the rebound after the 08-05 yen-carry crash, med_gap +0.7 %) put 5 names in the bucket (VSAT,
  LESL, Z, ICUI, AZPN) for −32.5 of its −19.7 total: without those two days the bucket is +12.8 (PF ≈ 1.2).
  34 of the 37 are EARNINGS gaps (`gapfader_short_earnings.py` → `v4s/short_earnings.md`: an Item 2.02 8-K accepted in
  (D−1 16:00, D 09:30], `data/options/pead/earnings_md500k.parquet`). Earnings vs not, gap ≥ +10 %, 11:00:
  earnings PF 1.56 / 1.61 (55 % / 75 % of the trades), no earnings 1.75 / 2.26. Earnings gaps still fade, just less;
  their weak band is +10…12 % (1.20 / 1.27, at 15:50 0.94 in 2024–26), and their +12…15 % (2.10) and ≥ +20 % (4.68)
  are fine in 2024–26 — so the +15…20 % hole is not an earnings effect, it is the August 2024 cluster. Held to 15:50,
  earnings gaps fade further in 2016–23 (1.63) but not in 2024–26 (1.37) — post-earnings drift. No rule from this:
  the day cap (one correlated bet per day) is the defence.
- **GF-107g (2026-12-21, user: "If it was earnings, shouldn't there be volume in the premarket? Are we using that as a
  gate?") — yes, v4's gate (rvol = premarket shares 04:00-09:29 / the 60-day median daily shares < 0.02) is on every
  row above, and it is what makes the earnings gaps tradeable.** The quiet earnings gaps are real: VSAT 2024-08-08
  traded 2,973 shares before 09:29 (tape: ~2.5k by 09:00) vs a 1.67M median day; the median earnings gap ≥ +10 %
  under the gate has 4.2k premarket shares, vs 52k over all of them. Nasdaq stocks, gap ≥ +10 %, 11:00, PF 2016–23 /
  2024–26 by rvol — earnings: 0…0.005 2.16 / 1.25 · 0.005…0.01 1.59 / 1.51 · 0.01…0.02 0.91 / 2.06 · **0.02…0.05
  0.86 / 1.20 · 0.05…0.10 0.80 / 1.25 · 0.10…0.25 0.66 / 1.00**; no earnings: 2.46 / 1.30 · 1.44 / 2.32 · 1.41 / 2.64
  · 1.21 / 1.68 · 1.41 / 1.40 · 1.22 / 0.97. An earnings gap that trades in the premarket is a momentum gap and does
  not fade (PF < 1 in 2016–23 at every rvol ≥ 0.01); a non-earnings gap still fades up to rvol ~0.10. → keep rvol <
  0.02 for earnings gaps; a looser gate for non-earnings gaps is a candidate: < 0.05 adds ~34 / 50 trades a year (2016–23 / 2024–26), < 0.10 ~72 / 112.
- **GF-107h (2026-12-21, user: "Let's do the borrow check for these trades") — borrow is a non-issue: 98 % easy to
  borrow at general-collateral rates.** IBKR via iBorrowDesk (`scripts/equity/borrow_check.py --system file`, the
  signals `v4s/gapshort_borrow_signals.parquet` → `data/borrow_ibkr/signals_file_gs_r02_2024.parquet`): Nasdaq
  stocks, rvol < 0.02, gap ≥ +10 %, 2024-01 … 2026-10, 297 signals with data (216 units: both accounts' last ones;
  the 69 Nov-2026 signals need one more window, ~67 units, after the renewals 12-29/30). The 08:50 snapshot
  (`avail_known`, before the 09:30 cross) covers a \$5k short on 291 of 297 (98 %; 100 % at gaps ≥ +15 %); nothing
  at all on 2 %. Fee at D's close: median 0.34 %, p75 0.41 %, p90 0.55 % (mean 1.48 % from 4 names > 50 %) — these are
  liquid mid/large caps (dv60_med ≥ \$10M, 98 % ≥ \$5), i.e. the ETB list, so they should route to Alpaca. Covered
  the same day, IBKR charges no borrow. The borrowable book = the book: 11:00 PF 1.76 (+1.38 %, 291), v4 exit 1.66;
  med > 0 & borrowable 1.96 (+1.58 %, 233).
- **GF-107i (2026-12-21) — SSR at the open.** Rob (11-13, his reading): an SSR TRIGGERED by the opening print leaves the
  cross unrestricted (Rule 201 starts after the trigger); an SSR CARRIED from yesterday lets a short on-open fill only
  if the cross prints above the NBB (long sellers go first). A gap-up can only carry one. `scripts/news/pr_ssr_state.py`
  on the 1,074 signals (Nasdaq, rvol < 0.02, gap ≥ +10 %) → `v4s/gapshort_ssr.parquet`: carried on 13.6 % — 2016–23 13 %
  (92, PF 4.29, +4.57 %), 2024–26 4 % (12, PF 2.23), live 55 % (42 of 76: the 11-21 → 11-23 rebound). Without them:
  PF 1.37 / 1.72 / 2.97. They are the best trades (the bounce the day after a ≥ 10 % drop, 78 % no earnings) and the
  least certain fills; until a carried-SSR cross is checked against the NBB, book them as UNFILLED.
- **The auction data for the short's LOO does not exist yet.** GF-104/105 drew the cross vs the 09:29:25 indication
  from IBKR's tick 35 on the auction watch's names — gap-DOWN candidates only: 2026-11-19 … 12-07 it logged ~100
  gap-ups (90 of them on 11-23), most days 0-4. Neither the fill model nor a de-bias model for the short can be fit
  from it.
- **GF-107k (2026-12-21) — what it adds to the account, and sizing by the gap.** The book: Nasdaq stocks, rvol < 0.02,
  gap ≥ +10 %, med_gap > 0, no carried SSR; short at the cross, cover 11:00. 1 unit = 15 % of equity (L2: 13 units =
  195 %), ≤ 10 units a day; simple sums, no LOO fill loss yet (GF-104: ~−10 % of the net on the long). Equal units, account
  % by year: 2017 +6.7 · 2018 +7.6 · 2019 +10.9 · 2020 +18.3 · 2021 +22.5 · 2022 **−5.0** · 2023 +3.6 · 2024 +11.3 · 2025
  +32.4 · 2026 (to 12-04) +17.3 → **2024–26 +61 % ≈ +21 %/yr on ~33 days a year**; worst day −7.1 %, worst trade −4.5 %;
  64 % of days and 66 % of months positive. Concentrated: of 325 signal days 187 had one name, 30 had ≥ 5 (17 % of the
  P&L); 2024–26's top 5 days = 26 of the 61 points (without them +35 %); the top 3 days make 50-80 % of most years.
  Sizing: the trimmed PF by band (2016–23 / 2024–26) 10-12 % 1.64 / 3.23 · 12-15 1.75 / 4.91 · 15-20 7.32 / 1.08 ·
  20+ 5.35 / 4.72 — band weights fit on 2016–23 LOSE out of sample (2024–26 +52 vs equal +61: the 15-20 % flip). Smooth
  units = (gap / 10 %)^k, cap 3 (account %, 2016–23 / 2024–26 / per mean unit): equal 64 / 61 · k = 0.5 80 / 72 (1.14 u)
  · **k = 1: 102 / 87 (1.32 u → 77 / 66 per unit, +21 % / +8 % over equal)** · k = 1.5 122 / 95 (1.51 u) · k = 2 139 /
  101 (1.67 u → 2024–26 per unit 60 ≈ equal). → **units = gap / 10 %, capped at 3**: better per unit of exposure in
  both eras; steeper exponents only add exposure in 2024–26.
- **GF-107l (2026-12-21, user: "spend \$7 to get this data") — the short's LOO and de-bias on Nasdaq NOII.** Databento
  XNAS.ITCH `imbalance` for the v4s pool's Nasdaq rows with the cross gap ≥ +5 %, 2018-05 …, 09:25-09:30:30 ET
  (`gapfader_short_noii_download.py` → `data/equity/gapfader/noii_up/`, 2,105 days, 4.4M messages, 135 MB, quoted
  \$7.2); analysis `gapfader_short_noii.py` → `v4s/short_noii.md`. 96 % of the 20,374 rows have a near price by 09:29:25.
  - **The indication on a gap-up sits a little ABOVE the cross** (z = ln(cross / near) at 09:29:25: median 0, mean
    −0.16 %, p10 −0.70 %; deeper gaps more: +10…15 % mean −0.31, +15…25 % −0.42; the cross is below the indication on
    ~54 %). It depends on where the indication sits vs the pre-open price: > 1 % above it z −0.61 % (mean), within ±0.2 %
    −0.07, > 1 % below it +0.37 — the mirror of the long (GF-105). Drift is larger lately (2024–26 mean −0.20, live −0.44).
  - **IBKR's tick 35 = NOII's near price** on the 30 gap-up names both logged (11-19 … 12-07): median diff 0, 60 % within
    0.05 % — the model transfers to the live feed.
  - **De-bias, leave-one-year-out** (gate ≥ +10 % vs at the cross: 3,782 pass): none bias −0.157 %, 97.7 % agree, 347
    false passes / 111 false fails; **M3** (1 + up + down + li) bias −0.015, 97.8 %, 215 / 214, 3,783 passes (= the
    cross's count). All years: z = −0.0081 − 0.1359 up + 0.1948 down − 0.0027 li (up = max(ln(near / pre), 0) ≤ 6.7 %,
    down = max(ln(pre / near), 0) ≤ 3.1 %, li = ln(max(gap, 0.005)) in [−3.07, −1.41]) → `models/gapfader/gf_short_debias.json`.
    The cross gives back ~14 % of an indication's rise above the pre-open price and recovers ~19 % of a drop below it.
  - **The LOO** (SELL SHORT limit at near × (1 − w), decided 09:29:25, fills at the cross when the cross ≥ it; book:
    rvol < 0.02, med > 0, no carried SSR, units = gap / 10 % cap 3 on the de-biased indication, ≤ 10 a day, 11:00; acct %
    at 1 unit = 15 %, 2018-05 … 2023 / 2024 … 2026-12-04): research (at the cross) 598 · PF 1.63 · +81.7 / +87.3 % ·
    M3 gate always filled 641 · 1.81 · +87.5 / +107.0 · LOO w 0 % 222 · 1.49 · +9.4 / +51.8 · w 1 % 478 · 1.62 · +56 /
    +71 · **w 2 % 564 · 1.71 · +68.6 / +82.8 (+28 %/yr)** · w 3 % 598 · 1.75 · +82.1 / +88.5. The raw gate at 2 %: 635 ·
    1.60 · +73 / +80. → **LOO at the raw indication − 2 to 3 %, gate and units on the M3 de-biased indication**: keeps
    ~95-100 % of research's 2024–26 account return at a higher PF. Impact: a \$1,200 unit is 0.2 % of the median paired
    value at 09:29:25 (\$632k; p10 \$185k).

**Open before it could be a system:** borrow (✅ GF-107h: 98 % ETB),
SSR (a +10 % gap is not an SSR trigger itself, but yesterday's may carry), the short side's fill at the cross (an LOO
SELL at −2 % mirrors the long), the threshold vs a refit with unclipped gap × med-gap band, and the 11:00 exit vs
v4's 10:00 in the Oms. Candidate rule to test first: **Nasdaq only (GF-107e), rvol < 0.02, cross gap ≥ +10 %, med_gap > 0 (GF-107c),
short at the cross, no target, 11:00.**

## GF-107o — the gap-up short's SIZING: no rule is robustly better than gap / 10 % (2026-12-23, user)

> *"We have to think about the sizing for this system more. In the 2024-2026 era, I am surprised that scaling up the
> trades with gap size doesn't help the pf1 at all."*

The production book (GF-107l: M3 de-biased gate ≥ +10 %, LOO at the indication − 2 %, rvol < 0.02, med > 0, no carried
SSR, 11:00; 564 trades). `scripts/equity/gapfader_short_sizing.py` → `data/equity/gapfader/v4s/short_sizing.md`.

- **By band the eras disagree** (PF, 2018–23 / 2024–26): +10…12 % 1.08 / 2.29 · +12…15 % 1.12 / 3.61 · **+15…20 % 6.48 /
  1.08** · +20…30 % 4.59 / 2.30 (8 / 11 trades). Without 2024-08-07/08 the 2024–26 +15…20 % is still the weakest (1.31).
  2018–23's edge sat at +15…20 %, 2024–26's at +10…15 %: the scaling won in the first, tied in the second.
- **The 2024–26 hole is EARNINGS gaps — but they were the best cell before.** +15…20 % earnings: 2018–23 PF 4.60 (31),
  2024–26 **0.82** (27); no earnings 11.85 (19) / 2.54 (7). All ≥ +10 %: earnings 1.40 / 2.06, no earnings 1.38 / 3.20.
- **The rules** (PF by era · trimmed PF−1 · account % at 1 unit = 15 %, ≤ 10 units a day · per mean unit):

  | rule | units | PF | trimmed PF−1 | acct % 2018–23 / 2024–26 | per unit | worst day 24–26 |
  |---|---|---|---|---|---|---|
  | gap / 10 %, cap 3 (live) | 1.29 | 1.52 / 2.25 | 1.37 / 3.06 | +68.6 / +82.8 | +53.2 / +63.8 | −6.3 |
  | gap / 10 %, cap 2 (L2's clip) | 1.28 | 1.53 / 2.22 | 1.38 / 3.03 | +68.4 / +80.1 | +53.6 / +62.2 | −6.3 |
  | equal | 1.00 | 1.39 / 2.30 | 1.16 / 2.92 | +45.3 / +63.1 | +45.3 / +63.1 | −4.3 |
  | step 1, 2 from +20 % | 1.04 | 1.42 / 2.30 | 1.19 / 2.94 | +48.2 / +68.4 | +46.7 / +65.5 | −4.3 |
  | earnings +15…20 % skipped | 1.00 | 1.27 / 2.73 | 1.02 / 3.15 | +32.8 / +65.2 | +32.8 / +65.2 | −2.1 |
  | earnings +15…20 % at ½ | 0.95 | 1.33 / 2.49 | 1.09 / 3.03 | +39.0 / +64.1 | +41.0 / +67.9 | −2.6 |
  | earnings ½ | 0.71 | 1.39 / 2.46 | 1.10 / 3.11 | +36.0 / +41.7 | +47.6 / +63.5 | −2.2 |

  → Per unit of exposure gap / 10 % is +17 % better than equal in 2018–23 and equal in 2024–26 — never worse. The
  earnings cuts are fit on 2024–26's hole and cost 2018–23 a quarter to a half of its return: rejected. The step at
  +20 % is marginally better than equal in both eras (thin: 13 / 11 trades). Differences in 2024–26 are within noise;
  the size choice is mainly how much exposure to carry (gap / 10 % = 1.3 units, worse day −6.3 % vs −4.3 %).
- **Decision (user 2026-12-23): EQUAL UNITS** — "I cannot justify betting 3x at 30% given the size buckets seemingly having
  random pf1s … I'd rather play it safe". The Oms: `GapV4.defaultV4.ShortMaxUnits = 1.0` (1 unit per gap ≥ +10 %).

## GF-107p — the earnings trades by the reported quarter's SALES: no rule survives both eras (2026-12-23, user)

> *"Let's look at the earnings quality. Were the sales breaking out over the last 4 quarters or was there anything
> unusually bullish about them?"*

The production book's 324 earnings trades (GF-107o), 288 with 5 quarters of Massive revenue. breakout = rev(Q) /
max(Q−1..Q−4) − 1 (§44a's causal last 4), YoY = rev(Q) / rev(Q−4) − 1. `scripts/equity/gapfader_short_earnings_quality.py`
→ `data/equity/gapfader/v4s/short_earnings_quality.md`. PF 2018–23 / 2024–26 (n):

| band | breakout | | YoY |
|---|---|---|---|
| < 0 | 1.19 (55) / 2.23 (76) | < 0 | **0.57** (23) / 2.50 (31) |
| 0…5 % | 2.59 (26) / 1.93 (38) | 0…10 % | 1.98 (20) / 3.02 (47) |
| 5…10 % | 1.16 (19) / **0.72** (18) | 10…20 % | 1.92 (26) / 2.02 (36) |
| 10…20 % | 0.90 (14) / 1.69 (18) | 20…50 % | 1.84 (38) / **0.54** (35) |
| ≥ 20 % | 0.97 (12) / **4.53** (12) | ≥ 50 % | 1.16 (19) / 27.3 (13) |

The 2024–26 +15…20 % hole's seven worst (VSAT, ADPT, IESC, DIOD, BLBD, TWST, VCYT) all grew 15–45 % YoY; most winners
under 13 % — a deep gap on a solid growth quarter held. But YoY 20–50 % was PF 1.84 in 2018–23, and every cell that
looks like a rule in one era reverses in the other (12–38 trades a cell). → no sales filter or sizing. Next: the
release text (guidance, beats) with Haiku — GF-107q.

## GF-107q — earnings gaps: keep them (3/4 of 2024–26's return); the release's content adds no rule (2026-12-23, user)

> *"The point behind looking at low volume number was that there should be no news, and earnings are clearly news. Not
> sure if we want to short those within this particular system."*

**With vs without earnings** (production book to 2026-11-10, the earnings file's end; `gs_noearn` in the scratchpad,
logs/gs_noearn.log): gap / 10 % cap 3 — all: 2018–23 319 trades PF 1.52 +68.6 % (+12.3 %/yr), 2024–26 219 PF 2.12
+77.3 % (+26.4 %/yr), worst day −8.3 / −6.3 %; no earnings: 163 PF 1.50 +36.7 % (+6.5 %/yr), 53 PF 2.44 +18.6 % (+6.4 %/yr),
−5.6 / −3.2 %, 13 / 10 days a year. All ≥ +10 % by earnings (mean · PF · n): 2018–23 earnings +0.79 · 1.40 · 156, none
+0.76 · 1.38 · 163; 2024–26 earnings +1.70 · 2.06 · 168, none +2.09 · 3.20 · 77. Earnings gaps fade (rvol < 0.02 is what
makes them fade, GF-107g); dropping them keeps the higher PF and loses ~3/4 of 2024–26's return.

**The releases' content** — 150 of the 168 2024–26 earnings trades matched to their NewsWare release
(`gapfader_short_earn_releases.py`, streamed per day: the first version cached whole days and was OOM-killed) and
labelled by Haiku 5.5 (`gapfader_short_earn_label.py`, 1.46M tokens in; `gapfader_short_earn_label_report.py` →
`v4s/short_earn_labels.md`). Press releases never state consensus (149-150 of 150 not_stated): beats are not
recoverable from the text. Guidance raised PF 2.81 (46), initiated 1.48 (39), maintained 9.05 (12), none 1.76 (34),
lowered 0.14 (5). At gaps ≥ +15 % the bullish releases hold: tone very_bullish PF 0.18 (8; +10…15 %: 3.18), margins
expanding 0.67 (26), record revenue 0.83 (5) — the GF-107p growth-quarter pattern again, on 8-26 trades of one era.
"Bullish" composite (guidance raised / above consensus / very bullish) vs not: 2.06 vs 2.08. → no filter; a watch item:
a +15 %+ earnings gap on a very bullish release (needs a live label at 09:29 and the 2018–23 releases from EDGAR to check).
- **Decision (user 2026-12-23): the CONTENT FILTER** — "any of these 3 conditions being true as a reason to skip": an
  earnings gap ≥ +15 % (the de-biased gate gap) is skipped when its release has tone very_bullish OR margins expanding OR
  record revenue. 2024–26, equal units: skips 27 (mean −0.67 %, PF 0.73: the 26 expanding-margin ones + HWKN), book 218
  trades PF 2.69 (2.30 without), trimmed PF−1 3.61 (2.92), +65.8 % (+63.1 %), worst day −4.0 % (−4.3 %). In-sample on
  2024–26 only (the labels' era). The Oms: the GF-107q prompt and schema as a compiled request run on the earnings
  releases, the labels on the fact, GapV4's short skips (verdict BullishEarnings).

## GF-108 — v4's long book tagged by overnight news and filings (2026-12-21, user)

User: *"Let's check the news first for those losing trades. Still, I am skeptical … news should have volume in the
premarket and these trades don't."* Context: on UP-market days (med_gap > 0, GF-107) v4's gated long loses — 62 trades
PF 0.59 in 2016–23, 51 · 1.65 in 2024–26; the model only passes gaps ≤ ~−15 % there (its weak term shifts the mean, the
li clip at 16.7 % caps depth), and those deep up-day gaps lose in 2016–23 (−15…25 %: 57 · PF 0.46).
`scripts/equity/gapfader_v4_news_tag.py` → `data/equity/gapfader/v4news/` (report.md, tagged.parquet, the Polygon cache):
the gated book (model B ≥ 0.5 % at the cross, Nasdaq stocks, rvol < 0.02, 2016 … 2026-12-04, 2,780 trades, uncapped)
tagged with what came out between 16:00 the day before and 09:30 — an Item 2.02 8-K (earnings_md500k), any 8-K / 6-K
(data/sec/filings.parquet; CIK known for 88 %), any Polygon news on the ticker.

| tag | trades | PF · mean % | 2016–23 | 2024–26 |
|---|---|---|---|---|
| all | 2,780 | 1.69 · +0.98 | 1.62 | 2.12 |
| any news or filing | 609 (22 %) | 1.50 · +0.94 | 1.38 | 1.88 |
| **none** | 2,171 (78 %) | **1.77 · +0.99** | 1.70 | 2.37 |
| none, down-market day | 2,118 | 1.84 · +1.04 | 1.75 | 2.91 |
| none, UP-market day | 53 | **0.77** · −0.81 | 0.31 (27) | 1.25 (26) |

- **The long is a no-news system**: 78 % of its trades have no overnight news or filing and they fade BETTER than the
  news ones (PF 1.77 vs 1.50, both eras). The user's point stands: a quiet premarket gap is not news-driven.
- **The up-day losers are no-news names**, and many of the deep no-news gaps are CORPORATE ACTIONS — spin-off / merger
  ex-dates, where the previous close is not comparable (daily_adjusted adjusts splits and dividends, not spin-offs): e.g.
  DLPH 2017-12-05 (Aptiv / Delphi Technologies), TGNA 2017-06-01 (Cars.com), ETP 2017-05-01, PNR 2018-05-01 (nVent),
  SERV 2018-10-01 (Frontdoor), BGCP 2018-12-03 (Newmark), WES 2019-02-28, AM 2019-03-13, DWDP 2019-04-02 (Dow), EXC
  2022-02-02 (Constellation), INBX 2024-05-31, LBTYA/LBTYK 2024-11-13 (Sunrise), WDC 2025-02-24 (Sandisk) (from memory,
  not checked against a corporate-actions source). Their outcomes are large in BOTH directions (LBTYK +7.3, AM +4.6,
  QVCGB −20.4, BGCP −5.3): noise, not a systematic loss. The rest of the deepest no-news gaps are the 2020-03-09 / 03-16
  crash days (real selling).
- → **No news filter for the long** (it would remove its better trades). The up-day pocket is dropped anyway by choosing
  the side by the median market gap (GF-107: the lines go to the short when med_gap > 0). A spin-off / ex-distribution
  list is hygiene for later (fewer coin-flip trades, same PF).
- **GF-108b (2026-12-21, user: "If we remove these spinoffs and mergers in the < −10 % bucket does that improve the
  performance?") — barely.** The 21 named corporate actions (all in the book, all ≤ −13 %): 10 winners, 11 losers, sum
  −2.9 % (PF 0.90), mean |y| 2.67 % vs the bucket's 4.36 %. Without them: gap < −10 % PF 1.76 → 1.77 (1,660 trades,
  sum +1,997 %), < −15 % 2.00 → 2.04, the whole book 1.69 → 1.70; by era 2016–23 1.76 → 1.78, 2024–26 unchanged. 17 of the
  21 fell on UP-market days, so choosing the side by the median gap drops most of them anyway. A systematic flag is not
  available from our data: `data/sec/filings.parquet` is a partial index (CAG: 96 filings in 11 years, none around its
  spin-off), so an 8-K item 2.01 flag found 0 of the 21; a real one needs the full EDGAR submissions (items per 8-K) or a
  corporate-actions feed. → not worth building for the long.

## GF-107m — the carried SSR does not keep a short out of the opening cross (2026-12-21, user)

User: *"Does the short sale restriction really apply to opening auctions? We should try to figure this out before we start
rejecting gap short trades based on that."* Nasdaq's Reg SHO FAQ (3-5 / 3-6): under Rule 201 Nasdaq uses the NATIONAL BEST
BID at the time of the cross to decide which short sales take part (marketable short orders are re-priced one tick above the
NBB; the cross price itself is set by Nasdaq's book): a cross ABOVE the NBB takes them, at or below it none. (Rob, 11-13, the
same reading: "only if the cross price qualifies, above the NBB".) `scripts/equity/gapfader_short_ssr_nbb.py` →
`v4s/short_ssr_nbb.md`: the last NBBO before each cross print (Massive /v3/quotes; median 0.5 s before), the 1,074 gap-up
shorts (Nasdaq stocks, rvol < 0.02, cross gap ≥ +10 %):

| rows | n | cross > NBB | = NBB | < NBB | 11:00 PF all | PF cross > NBB | PF ≤ NBB |
|---|---|---|---|---|---|---|---|
| SSR carried | 146 | **136 (93 %)** | 5 | 5 | 4.17 | 4.18 | 4.12 |
| … 2016–23 | 92 | 83 (90 %) | 4 | 5 | 4.29 | 4.41 | 2.49 |
| … 2024–26 + live | 54 | 53 (98 %) | 1 | 0 | 3.82 | 3.49 | inf |
| no SSR (control) | 928 | 870 (94 %) | 34 | 24 | 1.50 | 1.59 | 0.59 |

On a gap UP the cross sits inside the spread (median 0.67 of the way from the bid to the ask; spread 2.3 %), so the price test
almost never excludes the shorts. → **the carried SSR is NOT a skip**: those trades are the best of the book (PF 4.17, the
bounce the day after a ≥ 10 % drop) and they would have filled 93 % of the time. The Oms keeps the flag on the decision row
and does not gate on it (V4Config.ShortSkipSsrCarried, off); whether IBKR accepts an on-open short on an SSR name is checked
live (a refusal is journaled). GF-107k's account returns, which left these trades out, are understated.

## GF-107n — the GH-13g volatility stop on the gap-up short: insurance, ~neutral (2026-12-21, user)

User: *"add the volatility stop from GapFader HV research as insurance to the system. I doubt it will ever have triggered
for this system, but we need to have it in regardless."* The stop as ruled 11-23 (gaphv_results.md GH-13g): FlushFader's
slot clock (30 present 1s bars a slot) from 09:30, the bias-corrected EWMA (half-life 10 slots) of |ln| slot-VWAP returns,
either direction, armed from 3 returns; OFF before 09:35 · 700 bp 09:35–09:40 · 500 bp 09:40–09:45 · 350 bp after; the cover
the \$5k VWAP from the next second. `scripts/equity/gapfader_short_volstop.py` → `v4s/short_volstop.{md,parquet}`, the
1,074 shorts held to 11:00: **it fired on 11 (1.0 %)** — 10 in 2016–23 (four on 2020-03-13 … 03-25), 1 in 2024–26, none
live; the armed EWMA's maximum before 11:00 is median 126 bp, p90 253, p99 450. PF 2016–23 1.65 → 1.62, 2024–26 1.74 →
1.75, live unchanged; 9 of the 11 were covered at a profit (the stop fires on the fall too). The one that cost: GIII
2020-03-19, −19.6 → −38.5 % (stopped into the squeeze, which then gave half back by 11:00). As expected, it is insurance
for the tail the book has not seen (ZJYL / PGHL-type halts, GH-13), not a P&L feature. → in the Oms on the short.

## GF-109 — no dead zone around a flat market: the near-zero days trade fine on both sides (2026-12-22, user)

User: *"for the gap fader systems we should restrict trading to outside of the [-0.1%,0.1%] range. Do we really want to
short on updays or go long on downdays if the market breadth is close to flat?"* `scripts/equity/gapfader_flat_market.py`
→ `data/equity/gapfader/flat_market.md`. The long = GF-108's gated book (model B ≥ 0.5 %, Nasdaq stocks, rvol < 0.02,
uncapped) on med_gap ≤ 0 days, v4's exit, units pf1; the short = GF-107's rules (gap ≥ +10 %) on med_gap > 0 days, 11:00,
units gap / 10 % cap 3. A third of all days sit in the zone (|med_gap| ≤ 0.1 %: 35 %; ≤ 0.05 %: 26 %; exactly 0: 1 %).

| in the zone (|med_gap| ≤ 0.1 %) | 2016–23 | 2024–26 |
|---|---|---|
| long, −0.1 … 0 | 261 trades · +0.91 % · PF 1.57 | 63 · +1.13 % · PF 1.66 |
| short, 0 … +0.1 | 67 · +0.45 % · PF 1.23 (0…0.05 2.01, 0.05…0.1 0.62) | 33 · +1.82 % · PF 1.99 |

Dropping the zone (book PF, Σ units × y): long 2016–23 1.69 → 1.71, +1,146 → +1,025; 2024–26 2.44 → 2.77, +243 → +203;
short 1.79 → 1.88, +1,271 → +1,218; 2024–26 2.02 → 2.02, +565 → +465. Wider zones (0.15-0.2 %) are the same: PF ± a few
hundredths, the sum down 10-20 %. The bands near zero are noisy (the short's +0.05…+0.1 % 0.62 in 2016–23 but 2.04 in
2024–26; +0.1…+0.2 % 2.16 then 0.69) with no consistent hole. The fade does not need the market behind it — a quiet
gap fades on a flat day as well; the median gap only matters in the tails (the long on clearly up days, GF-108).
→ **no dead zone**; the side stays med_gap > 0 → short, else long.
- **GF-109b (2026-12-22, user: "Go long if the median is 0 to 0.5 % and go short if the median is −0.5 % to 0? … is there
  a threshold where longs and shorts become significantly worse?") — no: the cliff is at 0 itself, on both sides.**
  `scripts/equity/gapfader_cross_side.py` → `data/equity/gapfader/cross_side.md`.
  - **The long on up days** (GF-108's gated book): its model's *weak* term is off on an up day, so it only passes deep
    gaps (≤ −10 %, mostly ≤ −15 %), and those lose from the first band: 0 … +0.05 % 9 trades PF 0.06 (2016–23), +0.05 …
    +0.1 % 5 · 0.32 / 5 · 0.20; all of 0 … +0.5 %: ≤ −15 % gaps 39 · PF 0.44 / 29 · 1.07. Extending the long to +0.1 %:
    PF 1.69 → 1.66 / 2.44 → 2.21, Σu·y +1,146 → +1,132 / +243 → +240 — more trades, less money.
  - **The short on down days** (the gap ≥ +10 % rules, no market term): about break-even right below 0 — −0.05 … 0 %
    (most of them) 83 · PF 1.04 / 23 · 0.99; −0.1 … −0.05 2.96 / 0.55; −0.2 … −0.1 1.39 / 0.74; −0.5 … −0.3 1.03 / 0.59;
    only the crash days < −0.5 % fade (1.2-1.9, few). Extending the short to −0.1 %: PF 1.79 → 1.69 / 2.02 → 1.80,
    Σu·y +1,271 → +1,379 / +565 → +563 — 2024–26 adds 27 trades for nothing.
  - No threshold to tune: neither side degrades gradually past 0 — the other side's days are simply ~PF 1 (the short)
    or a loss (the long), from the first 0.05 %. Small n (5-25 a band), so read the sign, not the PFs.
  → the side split stays exactly at 0 (and GF-109: no dead zone).
