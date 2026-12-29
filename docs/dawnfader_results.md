# DawnFader — the premarket spike-fade short

The research thread that became **DawnFader** (named 2026-12-26): shorting stocks that spike in the premarket — first the after-hours spikers at 04:00,
then the session-high (later the 20-minute-high) short 3 minutes after a high stands, with the 3-sd stop capped at +20 %, the 20 % capped cover, and the
+10 % gate over D's 30-minute-half-life EWMA; DawnFader = its 04:00–07:00 entries. Moved out of `news_results.md` on 2026-12-26 (user: "move the DawnFader
related sections into its own research document"); the sections keep their §49 numbers, so the references elsewhere still resolve. Each section's full
tables are folded in a `<details>` block at its end. Two results here are used beyond DawnFader: **§49ac–ad** (the 20 % capped stop cover, decided for every
stop policy, and its test on the deep-discount offering short) and **§49av** (FlushFaderV2's rules on the premarket, parked).

The commands run from `research/`. The data: `data/news/ah_spikers/` (the reference book `dawnfader_ref.parquet`, §49bk). The run reports the sections cite
(`data/news/ah_spikers/*.md`, untracked) are folded into their sections as well, so every table lives in this document.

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

<details>
<summary>The run reports — `data/news/ah_spikers/` report.md — click to expand</summary>

**`data/news/ah_spikers/report.md`**

**§49 All the after-hours spikers (CS / ADRC, no split, ≥ $50k and ≥ 60 traded seconds after hours)**

n · mean % · PF (w/o top 3); a short at the $5k VWAP from the time on D+1, covered at D+1's last 1 s VWAP ≤ 16:00; gross

**by spike size × entry**

| spike | 04:00 | 07:00 | 09:00 | 09:30 | median evening last | median D+1 squeeze over 04:00 |
|---|---|---|---|---|---|---|
| +30%…50% | 6530 · +1.62 · 1.25 (1.25) | 6525 · +1.15 · 1.19 (1.19) | 6433 · +0.52 · 1.09 (1.09) | 6531 · +0.74 · 1.14 (1.13) | +14 % | +11 % |
| +50%…100% | 4001 · +4.27 · 1.55 (1.54) | 3999 · +2.86 · 1.39 (1.38) | 3985 · +1.90 · 1.28 (1.27) | 4004 · +1.78 · 1.27 (1.26) | +33 % | +15 % |
| +100%… | 1116 · +9.15 · 1.96 (1.93) | 1116 · +6.87 · 1.74 (1.71) | 1115 · +6.65 · 1.90 (1.87) | 1117 · +5.80 · 1.79 (1.75) | +78 % | +24 % |

**the ≥ +50 % spikes (5,121): splits at the 04:00 entry**

| era | 04:00 | 09:30 |
|---|---|---|
| 2016–2020 | 638 · +5.07 · 1.59 (1.56) | 641 · +6.25 · 2.09 (2.04) |
| 2021–2023 | 1198 · +5.21 · 1.67 (1.64) | 1198 · +3.59 · 1.60 (1.56) |
| 2024–2026 | 3281 · +5.43 · 1.66 (1.65) | 3282 · +1.61 · 1.23 (1.22) |

| D close | 04:00 | 09:30 |
|---|---|---|
| < $1 | 2347 · +5.36 · 1.63 (1.62) | 2348 · +2.25 · 1.32 (1.31) |
| $1–3 | 1493 · +4.94 · 1.56 (1.54) | 1494 · +2.41 · 1.35 (1.33) |
| $3–10 | 852 · +5.68 · 1.77 (1.73) | 854 · +3.15 · 1.51 (1.46) |
| ≥ $10 | 425 · +5.91 · 1.99 (1.88) | 425 · +4.74 · 1.92 (1.79) |

| 20-day $ volume | 04:00 | 09:30 |
|---|---|---|
| < $1M | 3300 · +5.16 · 1.60 (1.59) | 3302 · +1.91 · 1.27 (1.26) |
| $1–5M | 881 · +5.56 · 1.66 (1.62) | 883 · +4.11 · 1.68 (1.63) |
| $5–20M | 479 · +7.55 · 2.07 (1.99) | 479 · +4.90 · 1.83 (1.74) |
| ≥ $20M | 394 · +2.83 · 1.54 (1.42) | 394 · +1.59 · 1.36 (1.23) |

| the evening last vs the high | 04:00 | 09:30 |
|---|---|---|
| kept ≥ 80 % of the spike | 925 · +7.36 · 1.78 (1.75) | 925 · +4.10 · 1.54 (1.51) |
| kept 50–80 % | 1717 · +6.63 · 1.70 (1.68) | 1718 · +3.15 · 1.42 (1.40) |
| kept < 50 % | 2475 · +3.68 · 1.54 (1.52) | 2478 · +1.77 · 1.31 (1.29) |

| after-hours $ | 04:00 | 09:30 |
|---|---|---|
| $50k–250k | 389 · -3.14 · 0.67 (0.62) | 390 · -1.93 · 0.74 (0.69) |
| $250k–1M | 637 · +1.85 · 1.21 (1.17) | 637 · +2.26 · 1.35 (1.30) |
| ≥ $1M | 4091 · +6.68 · 1.84 (1.83) | 4094 · +3.15 · 1.47 (1.46) |

**news era (2023-09-08 … 2026-11-27): 3421 spikes ≥ +50 %**

| | 04:00 | 09:30 |
|---|---|---|
| a release 16:00–20:00 | 664 · +7.88 · 2.14 (2.09) | 664 · +2.68 · 1.43 (1.39) |
| NO release | 2756 · +5.20 · 1.61 (1.60) | 2757 · +1.70 · 1.24 (1.23) |

04:00–04:30 $ traded on D+1 (median, ≥ +50 %): $504,023; < $5k: 15%
worst 04:00 trades: TPST 2023-10-10 -952 %, TDIC 2026-05-12 -663 %, BDMD 2024-12-30 -450 %, ICCT 2025-03-28 -439 %, MSGM 2023-01-30 -423 %, NUZE 2024-10-16 -407 %, MGOL 2024-05-20 -336 %, FOXO 2024-11-05 -289 %

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` stops.md — click to expand</summary>

**`data/news/ah_spikers/stops.md`**

**§49b/d The 04:00 short of the ≥ +50 % after-hours spikers: stops — REAL spikes (§49c)**

3,565 trades (3,571 in the book; entry = the $5k VWAP from 04:00, the control matches §49: median |entry / px_0400 − 1| = 0.0e+00). Gross %, no fees / borrow. Σ % · mean · PF · PF w/o top 3 · worst · CVaR 1 % (the mean of the worst 1 %) · fired %; the stopped trades' mean had they been held.

**all ≥ +50 %: 3,565 trades**

| stop | Σ % | mean | PF | PF w/o top 3 | worst | CVaR 1 % | fired | stopped: as held → stopped | PF 2016–20 / 2021–23 / 2024–26 |
|---|---|---|---|---|---|---|---|---|---|
| no stop | 23,832 | +6.69 | 1.74 | 1.73 | -952 | -242.9 | 0% | — | 1.64 / 1.76 / 1.74 |
| cap +25 % | -205 | -0.06 | 0.99 | 0.99 | -57 | -37.4 | 42% | -10.3 → -26.3 % | 0.87 / 0.96 / 1.03 |
| cap +50 % | 3,892 | +1.09 | 1.08 | 1.08 | -429 | -76.7 | 22% | -27.6 → -52.6 % | 0.95 / 1.16 / 1.09 |
| cap +75 % | 4,731 | +1.33 | 1.10 | 1.09 | -429 | -114.7 | 14% | -41.4 → -79.3 % | 0.97 / 1.29 / 1.07 |
| cap +100 % | 6,874 | +1.93 | 1.14 | 1.14 | -1181 | -158.8 | 10% | -57.6 → -107.7 % | 1.01 / 1.35 / 1.11 |
| cap +150 % | 11,644 | +3.27 | 1.26 | 1.26 | -1181 | -199.2 | 5% | -88.5 → -161.0 % | 1.26 / 1.60 / 1.18 |
| ew·any 350 | 1,087 | +0.31 | 1.03 | 1.03 | -332 | -149.6 | 49% | +4.0 → -9.0 % | 0.77 / 0.98 / 1.10 |
| ew·any 500 | 6,291 | +1.76 | 1.16 | 1.16 | -1363 | -246.5 | 25% | +1.2 → -18.5 % | 1.15 / 1.28 / 1.13 |
| ew·any 700 | 13,079 | +3.67 | 1.34 | 1.34 | -952 | -240.3 | 11% | +0.8 → -27.2 % | 1.24 / 1.36 / 1.36 |
| ew·any 1000 | 18,194 | +5.10 | 1.50 | 1.49 | -952 | -251.3 | 3% | -2.2 → -49.2 % | 1.53 / 1.57 / 1.47 |
| ew·any 1500 | 21,487 | +6.03 | 1.62 | 1.61 | -952 | -253.5 | 1% | -15.3 → -99.0 % | 1.50 / 1.71 / 1.62 |
| ew·up 350 | 2,071 | +0.58 | 1.06 | 1.05 | -332 | -162.9 | 36% | -1.2 → -18.2 % | 0.97 / 0.99 / 1.09 |
| ew·up 500 | 6,246 | +1.75 | 1.15 | 1.15 | -1363 | -261.6 | 19% | -4.6 → -30.7 % | 1.10 / 1.21 / 1.14 |
| ew·up 700 | 12,843 | +3.60 | 1.33 | 1.32 | -952 | -246.6 | 9% | -3.4 → -39.1 % | 1.22 / 1.36 / 1.34 |
| ew·up 1000 | 18,323 | +5.14 | 1.50 | 1.49 | -952 | -250.9 | 3% | -8.3 → -62.3 % | 1.47 / 1.60 / 1.48 |
| ew·up 1500 | 21,491 | +6.03 | 1.62 | 1.61 | -952 | -253.5 | 1% | -21.9 → -115.6 % | 1.50 / 1.71 / 1.62 |
| the AH high +0 % | -1,963 | -0.55 | 0.95 | 0.94 | -221 | -104.1 | 46% | -5.6 → -21.2 % | 0.71 / 1.04 / 0.97 |
| the AH high +25 % | 4,417 | +1.24 | 1.10 | 1.09 | -280 | -143.4 | 21% | -27.6 → -53.8 % | 0.93 / 1.29 / 1.07 |
| the AH high +50 % | 7,372 | +2.07 | 1.16 | 1.15 | -429 | -181.7 | 12% | -47.0 → -86.8 % | 1.07 / 1.34 / 1.13 |
| cap +50 % from 09:30 | 11,929 | +3.35 | 1.28 | 1.27 | -454 | -176.2 | 16% | -44.0 → -64.8 % | 1.00 / 1.40 / 1.31 |
| cap +100 % from 09:30 | 14,184 | +3.98 | 1.34 | 1.33 | -454 | -177.2 | 7% | -75.8 → -114.0 % | 1.11 / 1.56 / 1.33 |
| time: cover at 10:30 | 19,313 | +5.42 | 1.62 | 1.61 | -405 | -186.3 | 100% | +6.7 → +5.4 % | 0.95 / 1.76 / 1.76 |
| time: cover at 12:00 | 22,683 | +6.36 | 1.73 | 1.72 | -453 | -210.8 | 100% | +6.7 → +6.4 % | 1.27 / 1.80 / 1.82 |
| time: cover at 13:00 | 23,668 | +6.64 | 1.76 | 1.75 | -448 | -200.5 | 100% | +6.7 → +6.6 % | 1.32 / 1.78 / 1.86 |
| time: cover at 14:00 | 24,206 | +6.79 | 1.78 | 1.77 | -526 | -215.6 | 100% | +6.7 → +6.8 % | 1.35 / 1.99 / 1.82 |
| time: cover at 15:00 | 24,484 | +6.87 | 1.78 | 1.77 | -666 | -224.3 | 100% | +6.7 → +6.9 % | 1.47 / 1.94 / 1.80 |
| time: cover at 15:30 | 23,705 | +6.65 | 1.74 | 1.73 | -653 | -230.1 | 100% | +6.7 → +6.6 % | 1.58 / 1.89 / 1.73 |
| HV vol from 09:30 (off · 700 · 500 · 350) | 18,911 | +5.30 | 1.53 | 1.53 | -564 | -219.9 | 14% | -8.2 → -18.4 % | 1.28 / 1.47 / 1.61 |
| HV vol from 09:30, flat 700 | 21,423 | +6.01 | 1.63 | 1.62 | -663 | -230.3 | 4% | -8.8 → -27.9 % | 1.46 / 1.79 / 1.62 |
| HV vol from 09:30, flat 1000 | 22,667 | +6.36 | 1.68 | 1.67 | -952 | -248.9 | 1% | -9.9 → -37.6 % | 1.60 / 1.71 / 1.69 |
| V30 · BAR from 10:30 | 20,421 | +5.73 | 1.64 | 1.63 | -426 | -198.7 | 57% | -1.7 → -3.4 % | 1.17 / 1.91 / 1.67 |
| V30 · BAR from 11:00 | 21,123 | +5.93 | 1.65 | 1.64 | -472 | -210.3 | 53% | -2.7 → -4.1 % | 1.38 / 1.88 / 1.64 |
| V30 · LAST from 10:30 | 20,577 | +5.77 | 1.64 | 1.63 | -426 | -199.5 | 56% | -1.9 → -3.5 % | 1.20 / 1.91 / 1.67 |
| H30 · BRK from 11:00 | 21,443 | +6.01 | 1.67 | 1.66 | -483 | -210.1 | 37% | -8.5 → -10.3 % | 1.50 / 1.85 / 1.65 |
| M2 · BRK from 13:00 | 23,079 | +6.47 | 1.73 | 1.72 | -448 | -201.7 | 48% | -3.5 → -3.9 % | 1.38 / 1.85 / 1.77 |
| ⭐ U0930 prod: HV vol + V30 · BAR 11:00 + out 15:30 | 17,806 | +4.99 | 1.52 | 1.51 | -564 | -221.1 | 100% | +6.7 → +5.0 % | 1.16 / 1.57 / 1.58 |
| HV vol + V30 · BAR 11:00 (to the close) | 17,480 | +4.90 | 1.50 | 1.50 | -564 | -220.9 | 59% | -0.7 → -3.8 % | 1.12 / 1.54 / 1.58 |
| HV vol + V30 · BAR 11:00 + out 13:00 | 18,100 | +5.08 | 1.53 | 1.53 | -564 | -221.0 | 100% | +6.7 → +5.1 % | 1.08 / 1.58 / 1.63 |
| HV vol + out 13:00 | 19,502 | +5.47 | 1.58 | 1.57 | -564 | -218.6 | 100% | +6.7 → +5.5 % | 1.14 / 1.53 / 1.70 |
| V30 · BAR 11:00 + out 13:00 | 21,390 | +6.00 | 1.67 | 1.66 | -472 | -212.6 | 100% | +6.7 → +6.0 % | 1.28 / 1.81 / 1.71 |
| HV vol + H30 · BRK 11:00 + out 15:30 | 17,970 | +5.04 | 1.52 | 1.52 | -564 | -225.0 | 100% | +6.7 → +5.0 % | 1.23 / 1.60 / 1.57 |
| cap +100 % from 09:30 + out 13:00 | 16,869 | +4.73 | 1.45 | 1.44 | -454 | -178.0 | 100% | +6.7 → +4.7 % | 1.07 / 1.61 / 1.49 |

**after-hours $ ≥ $1M: 3,235 trades**

| stop | Σ % | mean | PF | PF w/o top 3 | worst | CVaR 1 % | fired | stopped: as held → stopped | PF 2016–20 / 2021–23 / 2024–26 |
|---|---|---|---|---|---|---|---|---|---|
| no stop | 23,099 | +7.14 | 1.80 | 1.79 | -952 | -237.9 | 0% | — | 1.65 / 1.93 / 1.79 |
| cap +25 % | 1,061 | +0.33 | 1.03 | 1.02 | -57 | -36.8 | 42% | -9.9 → -26.3 % | 0.84 / 1.02 / 1.06 |
| cap +50 % | 5,254 | +1.62 | 1.13 | 1.12 | -429 | -77.3 | 22% | -27.3 → -52.6 % | 0.93 / 1.26 / 1.12 |
| cap +75 % | 5,822 | +1.80 | 1.13 | 1.13 | -429 | -116.5 | 14% | -40.9 → -79.6 % | 0.97 / 1.37 / 1.11 |
| cap +100 % | 7,915 | +2.45 | 1.19 | 1.18 | -1181 | -162.0 | 9% | -57.4 → -108.3 % | 1.02 / 1.45 / 1.15 |
| cap +150 % | 12,417 | +3.84 | 1.32 | 1.31 | -1181 | -203.3 | 4% | -88.6 → -162.8 % | 1.38 / 1.77 / 1.22 |
| ew·any 350 | 2,742 | +0.85 | 1.09 | 1.08 | -332 | -153.1 | 47% | +4.5 → -9.0 % | 0.80 / 1.07 / 1.14 |
| ew·any 500 | 7,918 | +2.45 | 1.23 | 1.22 | -1363 | -249.0 | 23% | +1.2 → -19.5 % | 1.27 / 1.35 / 1.20 |
| ew·any 700 | 14,215 | +4.39 | 1.42 | 1.41 | -952 | -239.7 | 9% | +1.9 → -27.4 % | 1.31 / 1.45 / 1.43 |
| ew·any 1000 | 18,026 | +5.57 | 1.55 | 1.55 | -952 | -255.1 | 3% | +2.6 → -51.4 % | 1.49 / 1.63 / 1.54 |
| ew·any 1500 | 21,317 | +6.59 | 1.70 | 1.69 | -952 | -249.1 | 1% | -17.9 → -98.9 % | 1.52 / 1.88 / 1.68 |
| ew·up 350 | 3,904 | +1.21 | 1.12 | 1.11 | -332 | -167.4 | 34% | -0.6 → -18.3 % | 1.01 / 1.08 / 1.14 |
| ew·up 500 | 8,196 | +2.53 | 1.23 | 1.22 | -1363 | -256.0 | 17% | -4.5 → -31.3 % | 1.18 / 1.34 / 1.21 |
| ew·up 700 | 13,993 | +4.33 | 1.41 | 1.40 | -952 | -246.4 | 7% | -1.9 → -39.7 % | 1.29 / 1.46 / 1.41 |
| ew·up 1000 | 18,243 | +5.64 | 1.56 | 1.55 | -952 | -254.7 | 3% | -4.1 → -64.1 % | 1.47 / 1.68 / 1.55 |
| ew·up 1500 | 21,320 | +6.59 | 1.70 | 1.69 | -952 | -249.1 | 1% | -27.1 → -120.7 % | 1.52 / 1.88 / 1.68 |
| the AH high +0 % | -929 | -0.29 | 0.97 | 0.96 | -221 | -105.5 | 46% | -5.0 → -21.1 % | 0.67 / 1.10 / 0.99 |
| the AH high +25 % | 5,431 | +1.68 | 1.13 | 1.12 | -280 | -145.3 | 20% | -27.2 → -54.3 % | 0.91 / 1.41 / 1.10 |
| the AH high +50 % | 8,205 | +2.54 | 1.20 | 1.19 | -429 | -184.4 | 11% | -46.5 → -87.8 % | 1.09 / 1.45 / 1.16 |
| cap +50 % from 09:30 | 12,663 | +3.91 | 1.34 | 1.33 | -454 | -170.4 | 16% | -43.6 → -64.3 % | 1.02 / 1.54 / 1.34 |
| cap +100 % from 09:30 | 14,747 | +4.56 | 1.40 | 1.39 | -454 | -172.3 | 7% | -75.7 → -113.7 % | 1.14 / 1.68 / 1.38 |
| time: cover at 10:30 | 19,095 | +5.90 | 1.70 | 1.69 | -405 | -180.5 | 100% | +7.1 → +5.9 % | 0.93 / 1.91 / 1.81 |
| time: cover at 12:00 | 22,081 | +6.83 | 1.81 | 1.80 | -453 | -202.0 | 100% | +7.1 → +6.8 % | 1.28 / 1.95 / 1.87 |
| time: cover at 13:00 | 22,838 | +7.06 | 1.84 | 1.83 | -352 | -188.4 | 100% | +7.1 → +7.1 % | 1.32 / 1.95 / 1.91 |
| time: cover at 14:00 | 23,308 | +7.21 | 1.85 | 1.84 | -526 | -205.1 | 100% | +7.1 → +7.2 % | 1.32 / 2.22 / 1.87 |
| time: cover at 15:00 | 23,301 | +7.20 | 1.84 | 1.83 | -666 | -218.8 | 100% | +7.1 → +7.2 % | 1.42 / 2.13 / 1.84 |
| time: cover at 15:30 | 22,667 | +7.01 | 1.79 | 1.78 | -653 | -225.0 | 100% | +7.1 → +7.0 % | 1.54 / 2.07 / 1.76 |
| HV vol from 09:30 (off · 700 · 500 · 350) | 19,527 | +6.04 | 1.64 | 1.63 | -564 | -204.1 | 12% | -8.2 → -17.1 % | 1.39 / 1.70 / 1.66 |
| HV vol from 09:30, flat 700 | 21,199 | +6.55 | 1.71 | 1.70 | -663 | -223.5 | 3% | -10.0 → -26.8 % | 1.51 / 2.01 / 1.67 |
| HV vol from 09:30, flat 1000 | 22,114 | +6.84 | 1.75 | 1.74 | -952 | -244.3 | 1% | -11.2 → -36.5 % | 1.62 / 1.85 / 1.74 |
| V30 · BAR from 10:30 | 19,792 | +6.12 | 1.70 | 1.69 | -426 | -195.3 | 58% | -0.9 → -2.7 % | 1.14 / 2.02 / 1.73 |
| V30 · BAR from 11:00 | 20,636 | +6.38 | 1.72 | 1.71 | -472 | -198.9 | 53% | -1.8 → -3.2 % | 1.32 / 2.11 / 1.71 |
| V30 · LAST from 10:30 | 19,994 | +6.18 | 1.70 | 1.69 | -426 | -196.2 | 56% | -1.1 → -2.8 % | 1.19 / 2.00 / 1.72 |
| H30 · BRK from 11:00 | 20,744 | +6.41 | 1.73 | 1.72 | -483 | -199.5 | 38% | -7.5 → -9.5 % | 1.44 / 2.05 / 1.70 |
| M2 · BRK from 13:00 | 22,287 | +6.89 | 1.80 | 1.79 | -351 | -188.8 | 49% | -2.7 → -3.2 % | 1.40 / 2.06 / 1.80 |
| ⭐ U0930 prod: HV vol + V30 · BAR 11:00 + out 15:30 | 18,268 | +5.65 | 1.61 | 1.61 | -564 | -205.4 | 100% | +7.1 → +5.6 % | 1.19 / 1.78 / 1.65 |
| HV vol + V30 · BAR 11:00 (to the close) | 17,999 | +5.56 | 1.60 | 1.59 | -564 | -204.9 | 58% | -0.0 → -2.7 % | 1.15 / 1.73 / 1.65 |
| HV vol + V30 · BAR 11:00 + out 13:00 | 18,407 | +5.69 | 1.63 | 1.62 | -564 | -205.3 | 100% | +7.1 → +5.7 % | 1.10 / 1.77 / 1.69 |
| HV vol + out 13:00 | 19,663 | +6.08 | 1.68 | 1.67 | -564 | -201.1 | 100% | +7.1 → +6.1 % | 1.22 / 1.68 / 1.76 |
| V30 · BAR 11:00 + out 13:00 | 20,722 | +6.41 | 1.74 | 1.73 | -472 | -201.2 | 100% | +7.1 → +6.4 % | 1.22 / 2.00 / 1.77 |
| HV vol + H30 · BRK 11:00 + out 15:30 | 18,143 | +5.61 | 1.61 | 1.60 | -564 | -210.3 | 100% | +7.1 → +5.6 % | 1.28 / 1.76 / 1.62 |
| cap +100 % from 09:30 + out 13:00 | 16,585 | +5.13 | 1.50 | 1.49 | -454 | -173.1 | 100% | +7.1 → +5.1 % | 1.08 / 1.66 / 1.53 |

**WHEN: the time of D+1's high after the entry, and when the stops fire**

Share of trades by the hour of the high (all, and the trades losing > 50 % unstopped), and of the stop triggers:

| hour (ET) | high: all (n 3,565) | high: loss > 50 % (n 179) | high: loss > 100 % (n 60) | cap100 fires (n 339) | ewany700 fires (n 384) | hvvol fires (n 483) | barV30_1100 fires (n 1,877) | brkH30_1100 fires (n 1,311) |
|---|---|---|---|---|---|---|---|---|
| 04–05 | 47% | 3% | 2% | 26% | 74% | 0% | 0% | 0% |
| 05–06 | 5% | 3% | 3% | 6% | 6% | 0% | 0% | 0% |
| 06–07 | 4% | 2% | 2% | 4% | 3% | 0% | 0% | 0% |
| 07–08 | 11% | 4% | 2% | 11% | 7% | 0% | 0% | 0% |
| 08–09:30 | 6% | 4% | 3% | 9% | 5% | 0% | 0% | 0% |
| 09:30–10 | 8% | 11% | 3% | 12% | 1% | 63% | 0% | 0% |
| 10–11 | 6% | 17% | 25% | 11% | 2% | 21% | 0% | 0% |
| 11–13 | 5% | 19% | 15% | 10% | 2% | 11% | 86% | 78% |
| 13–16 | 8% | 36% | 45% | 11% | 1% | 6% | 14% | 22% |

D+1 04:00–04:30 $ volume: median $1,025,703; trades losing > 100 %: median $2,580,943.

**The worst ten unstopped, and what each stop made of them**

| day | ticker | AH spike | high at | no stop | cap100 | hvvol | barV30_1100 | brkH30_1100 | time1300 |
|---|---|---|---|---|---|---|---|---|---|
| 2023-10-10 | TPST | +378 % | 15:48 | -952 | -102 | -145 | -176 | -178 | -352 |
| 2026-05-12 | TDIC | +61 % | 15:35 | -663 | -112 | -92 | -36 | -36 | -39 |
| 2025-03-28 | ICCT | +67 % | 15:56 | -439 | -100 | -238 | -188 | -187 | -143 |
| 2023-01-30 | MSGM | +71 % | 10:59 | -423 | -101 | -450 | -457 | -474 | -448 |
| 2024-10-16 | NUZE | +94 % | 14:11 | -407 | -101 | -87 | -219 | -213 | -289 |
| 2024-05-20 | MGOL | +61 % | 10:44 | -336 | -101 | -326 | -325 | -325 | -240 |
| 2023-04-27 | HUDI | +58 % | 15:41 | -288 | -104 | -288 | -47 | -33 | -80 |
| 2026-12-02 | INV | +135 % | 15:55 | -283 | -99 | -39 | -87 | -161 | -98 |
| 2026-09-15 | MEDS | +66 % | 10:59 | -244 | -104 | -564 | -472 | -483 | -314 |
| 2023-02-08 | HPCO | +89 % | 15:52 | -227 | -103 | -63 | -127 | -156 | -99 |

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` report_real.md — click to expand</summary>

**`data/news/ah_spikers/report_real.md`**

**§49 All the after-hours spikers (CS / ADRC, no split, ≥ $50k and ≥ 60 traded seconds after hours) — REAL spikes only (§49c)**

n · mean % · PF (w/o top 3); a short at the $5k VWAP from the time on D+1, covered at D+1's last 1 s VWAP ≤ 16:00; gross

**by spike size × entry**

| spike | 04:00 | 07:00 | 09:00 | 09:30 | median evening last | median D+1 squeeze over 04:00 |
|---|---|---|---|---|---|---|
| +30%…50% | 3239 · +2.39 · 1.33 (1.32) | 3239 · +1.61 · 1.24 (1.22) | 3237 · +0.73 · 1.11 (1.10) | 3239 · +1.12 · 1.18 (1.17) | +22 % | +13 % |
| +50%…100% | 2558 · +5.40 · 1.63 (1.61) | 2558 · +3.57 · 1.44 (1.43) | 2557 · +2.30 · 1.31 (1.30) | 2558 · +2.28 · 1.32 (1.31) | +42 % | +17 % |
| +100%… | 1013 · +9.88 · 1.96 (1.94) | 1013 · +7.49 · 1.76 (1.73) | 1013 · +7.35 · 1.95 (1.91) | 1014 · +6.44 · 1.83 (1.79) | +84 % | +27 % |

**the ≥ +50 % spikes (3,572): splits at the 04:00 entry**

| era | 04:00 | 09:30 |
|---|---|---|
| 2016–2020 | 451 · +5.85 · 1.64 (1.60) | 452 · +7.74 · 2.37 (2.30) |
| 2021–2023 | 775 · +6.80 · 1.76 (1.73) | 775 · +4.83 · 1.72 (1.67) |
| 2024–2026 | 2345 · +6.79 · 1.74 (1.73) | 2345 · +2.18 · 1.28 (1.27) |

| D close | 04:00 | 09:30 |
|---|---|---|
| < $1 | 1636 · +7.10 · 1.76 (1.75) | 1636 · +3.18 · 1.42 (1.41) |
| $1–3 | 1112 · +6.16 · 1.68 (1.65) | 1113 · +3.24 · 1.47 (1.44) |
| $3–10 | 630 · +5.64 · 1.66 (1.61) | 630 · +2.93 · 1.40 (1.35) |
| ≥ $10 | 193 · +9.36 · 2.05 (1.90) | 193 · +8.78 · 2.26 (2.08) |

| 20-day $ volume | 04:00 | 09:30 |
|---|---|---|
| < $1M | 2353 · +6.65 · 1.73 (1.71) | 2353 · +2.50 · 1.33 (1.31) |
| $1–5M | 634 · +5.78 · 1.60 (1.56) | 635 · +5.06 · 1.79 (1.74) |
| $5–20M | 347 · +7.79 · 1.95 (1.86) | 347 · +5.40 · 1.85 (1.74) |
| ≥ $20M | 189 · +5.64 · 1.77 (1.60) | 189 · +3.15 · 1.51 (1.32) |

| the evening last vs the high | 04:00 | 09:30 |
|---|---|---|
| kept ≥ 80 % of the spike | 808 · +8.07 · 1.86 (1.82) | 808 · +4.37 · 1.57 (1.53) |
| kept 50–80 % | 1420 · +7.38 · 1.79 (1.77) | 1421 · +3.67 · 1.49 (1.47) |
| kept < 50 % | 1343 · +5.07 · 1.59 (1.57) | 1343 · +2.69 · 1.40 (1.37) |

| after-hours $ | 04:00 | 09:30 |
|---|---|---|
| $50k–250k | 40 · -2.71 · 0.82 (0.59) | 40 · -3.21 · 0.75 (0.52) |
| $250k–1M | 295 · +2.82 · 1.27 (1.21) | 295 · +4.23 · 1.65 (1.54) |
| ≥ $1M | 3236 · +7.14 · 1.80 (1.79) | 3237 · +3.47 · 1.48 (1.47) |

**news era (2023-09-08 … 2026-11-27): 2448 spikes ≥ +50 %**

| | 04:00 | 09:30 |
|---|---|---|
| a release 16:00–20:00 | 554 · +8.32 · 2.13 (2.07) | 554 · +2.98 · 1.45 (1.41) |
| NO release | 1894 · +6.64 · 1.69 (1.68) | 1894 · +2.36 · 1.30 (1.28) |

04:00–04:30 $ traded on D+1 (median, ≥ +50 %): $1,019,145; < $5k: 7%
worst 04:00 trades: TPST 2023-10-10 -952 %, TDIC 2026-05-12 -663 %, ICCT 2025-03-28 -439 %, MSGM 2023-01-30 -423 %, NUZE 2024-10-16 -407 %, MGOL 2024-05-20 -336 %, HUDI 2023-04-27 -288 %, INV 2026-12-02 -283 %

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` split.md — click to expand</summary>

**`data/news/ah_spikers/split.md`**

**§49e The real ≥ +50 % after-hours spikers (3,565 trades), split at the open**

| leg | Σ % | mean | median | PF | win | worst | CVaR 1 % | losers: n · mean | lose > 25 % | > 50 % | > 100 % | PF 2016–20 / 2021–23 / 2024–26 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 04:00 → 09:30 (cover at the open) | 8,323 | +2.33 | +7.34 | 1.28 | 67% | -449 | -172.4 | 1,160 · -25.4 | 361 | 168 | 47 | 0.66 / 1.20 / 1.47 |
| 09:30 → close (short at the open) | 12,330 | +3.46 | +5.92 | 1.48 | 65% | -671 | -176.5 | 1,241 · -20.8 | 288 | 116 | 33 | 2.37 / 1.71 / 1.28 |
| 04:00 → close (§49) | 23,832 | +6.69 | +12.77 | 1.74 | 72% | -952 | -242.9 | 1,012 · -32.0 | 354 | 179 | 60 | 1.64 / 1.76 / 1.74 |

**The premarket leg's loss distribution (% of the 04:00 entry)**

| quantile | 0.1% | 0.5% | 1.0% | 2.0% | 5.0% | 10.0% | 25.0% |
|---|---|---|---|---|---|---|---|
| 04:00 → 09:30 | -233 | -146 | -116 | -84 | -48 | -25 | -4 |
| 04:00 → close | -414 | -178 | -134 | -88 | -50 | -25 | -2 |

**The worst 15 premarket legs (and the same trades held / shorted from the open)**

| day | ticker | AH spike | 04:00 entry | 09:30 | close | 04:00 → 09:30 | 09:30 → close | 04:00 → close |
|---|---|---|---|---|---|---|---|---|
| 2026-06-08 | CCTG | +405 % | 0.864 | 4.745 | 1.780 | -449 | 62 | -106 |
| 2026-06-10 | EDHL | +59 % | 3.181 | 16.219 | 5.982 | -410 | 63 | -88 |
| 2025-09-08 | DSY | +100 % | 1.879 | 7.241 | 2.750 | -285 | 62 | -46 |
| 2026-01-23 | BATL | +61 % | 1.886 | 6.529 | 3.991 | -246 | 39 | -112 |
| 2023-11-03 | CREV | +173 % | 61.270 | 197.987 | 87.370 | -223 | 56 | -43 |
| 2018-10-18 | NCTY | +83 % | 2.370 | 7.526 | 2.600 | -218 | 65 | -10 |
| 2025-09-09 | WLDS | +272 % | 2.267 | 6.853 | 5.181 | -202 | 24 | -129 |
| 2021-10-21 | PHUN | +92 % | 2.698 | 7.519 | 8.740 | -179 | -16 | -224 |
| 2025-09-10 | MOGU | +96 % | 2.605 | 7.104 | 4.727 | -173 | 33 | -81 |
| 2026-06-29 | JEM | +104 % | 1.744 | 4.708 | 3.969 | -170 | 16 | -128 |
| 2026-08-24 | AIXI | +77 % | 0.548 | 1.456 | 1.310 | -166 | 10 | -139 |
| 2020-06-10 | WAFU | +143 % | 4.144 | 11.004 | 7.150 | -166 | 35 | -73 |
| 2026-09-17 | GIPR | +78 % | 0.565 | 1.494 | 0.718 | -164 | 52 | -27 |
| 2021-06-08 | AEMD | +111 % | 4.006 | 10.588 | 10.785 | -164 | -2 | -169 |
| 2025-02-21 | STEC | +57 % | 0.945 | 2.480 | 1.630 | -163 | 34 | -73 |

**Do the two legs move together? The session leg by the premarket leg's result**

| premarket leg | n | session leg: mean · PF | whole trade: mean · PF |
|---|---|---|---|
| lost > 25 % | 361 | +13.57 · 2.93 | -38.98 · 0.07 |
| lost 0–25 % | 799 | +3.29 · 1.40 | -4.69 · 0.62 |
| won 0–15 % | 1,295 | +1.71 · 1.24 | +9.23 · 2.97 |
| won ≥ 15 % | 1,110 | +2.34 · 1.34 | +26.76 · 22.41 |

correlation of the two legs: -0.11

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` vstop.md — click to expand</summary>

**`data/news/ah_spikers/vstop.md`**

**§49f A volume-confirmed cap on the 04:00 short (3,565 real ≥ +50 % spikes)**

Σ % · PF · PF w/o top 3 · worst · CVaR 1 % · trades losing > 100 % · fired · PF by era. "+RE": the stopped names re-shorted at the open (their premarket loss + the session leg, two positions).

| stop | Σ % | PF | w/o top 3 | worst | CVaR 1 % | < −100 % | fired | 2016–20 / 2021–23 / 2024–26 |
|---|---|---|---|---|---|---|---|---|
| none (§49) | 23,832 | 1.74 | 1.73 | -952 | -242.9 | 60 | 0.0% | 1.64 / 1.76 / 1.74 |
| plain cap +25 % (§49b, all day) | -205 | 0.99 | 0.99 | -57 | -37.4 | 0 | 42.0% | 0.87 / 0.96 / 1.03 |
| +25 % · $100k · PRE | 501 | 1.01 | 1.01 | -663 | -135.0 | 18 | 30.3% | 0.91 / 0.99 / 1.04 |
| +25 % · $100k · PRE + RE | 9,034 | 1.24 | 1.23 | -663 | -194.4 | 50 | 30.3% | 1.29 / 1.31 / 1.21 |
| +25 % · $100k · ALL DAY | -516 | 0.99 | 0.98 | -222 | -70.0 | 4 | 38.8% | 0.86 / 0.98 / 1.02 |
| +25 % · $250k · PRE | -98 | 1.00 | 0.99 | -663 | -152.8 | 21 | 28.4% | 0.88 / 1.01 / 1.02 |
| +25 % · $250k · PRE + RE | 8,575 | 1.22 | 1.21 | -663 | -197.4 | 49 | 28.4% | 1.25 / 1.30 / 1.19 |
| +25 % · $250k · ALL DAY | -903 | 0.98 | 0.97 | -258 | -91.2 | 6 | 37.2% | 0.84 / 1.01 / 1.00 |
| +25 % · $500k · PRE | -87 | 1.00 | 0.99 | -663 | -155.1 | 27 | 26.9% | 0.91 / 1.00 / 1.01 |
| +25 % · $500k · PRE + RE | 8,785 | 1.22 | 1.22 | -663 | -195.3 | 55 | 26.9% | 1.29 / 1.29 / 1.19 |
| +25 % · $500k · ALL DAY | -752 | 0.98 | 0.98 | -187 | -100.3 | 13 | 35.7% | 0.86 / 1.01 / 1.00 |
| +25 % · $1000k · PRE | 1,331 | 1.03 | 1.02 | -663 | -165.3 | 30 | 24.3% | 0.90 / 1.13 / 1.03 |
| +25 % · $1000k · PRE + RE | 9,723 | 1.25 | 1.24 | -663 | -199.6 | 53 | 24.3% | 1.24 / 1.42 / 1.20 |
| +25 % · $1000k · ALL DAY | 468 | 1.01 | 1.00 | -324 | -113.6 | 15 | 33.3% | 0.85 / 1.12 / 1.01 |
| | | | | | | | | |
| plain cap +50 % (§49b, all day) | 3,892 | 1.08 | 1.08 | -429 | -76.7 | 2 | 22.4% | 0.95 / 1.16 / 1.09 |
| +50 % · $100k · PRE | 6,064 | 1.13 | 1.13 | -663 | -170.9 | 32 | 14.2% | 1.03 / 1.21 / 1.13 |
| +50 % · $100k · PRE + RE | 12,123 | 1.30 | 1.30 | -663 | -208.6 | 46 | 14.2% | 1.29 / 1.40 / 1.28 |
| +50 % · $100k · ALL DAY | 3,226 | 1.07 | 1.06 | -429 | -100.4 | 10 | 21.5% | 0.92 / 1.15 / 1.07 |
| +50 % · $250k · PRE | 6,142 | 1.13 | 1.13 | -663 | -182.0 | 36 | 13.7% | 1.02 / 1.27 / 1.12 |
| +50 % · $250k · PRE + RE | 11,999 | 1.30 | 1.29 | -663 | -215.6 | 52 | 13.7% | 1.26 / 1.45 / 1.26 |
| +50 % · $250k · ALL DAY | 3,037 | 1.06 | 1.06 | -429 | -119.5 | 16 | 21.0% | 0.89 / 1.19 / 1.06 |
| +50 % · $500k · PRE | 5,427 | 1.12 | 1.11 | -663 | -189.3 | 43 | 13.1% | 1.01 / 1.26 / 1.10 |
| +50 % · $500k · PRE + RE | 11,580 | 1.28 | 1.28 | -663 | -210.3 | 52 | 13.1% | 1.24 / 1.42 / 1.25 |
| +50 % · $500k · ALL DAY | 2,576 | 1.05 | 1.05 | -429 | -127.0 | 21 | 20.6% | 0.89 / 1.18 / 1.05 |
| +50 % · $1000k · PRE | 5,621 | 1.12 | 1.11 | -1186 | -216.0 | 51 | 12.3% | 1.04 / 1.30 / 1.08 |
| +50 % · $1000k · PRE + RE | 11,484 | 1.28 | 1.27 | -1185 | -233.2 | 62 | 12.3% | 1.27 / 1.49 / 1.22 |
| +50 % · $1000k · ALL DAY | 2,299 | 1.05 | 1.04 | -1186 | -155.1 | 28 | 19.9% | 0.90 / 1.22 / 1.03 |
| | | | | | | | | |
| plain cap +100 % (§49b, all day) | 6,874 | 1.14 | 1.14 | -1181 | -158.8 | 263 | 9.5% | 1.01 / 1.35 / 1.11 |
| +100 % · $100k · PRE | 11,204 | 1.25 | 1.25 | -1181 | -228.9 | 196 | 5.2% | 1.19 / 1.51 / 1.20 |
| +100 % · $100k · PRE + RE | 13,750 | 1.33 | 1.32 | -1179 | -252.4 | 90 | 5.2% | 1.31 / 1.54 / 1.28 |
| +100 % · $100k · ALL DAY | 6,439 | 1.13 | 1.13 | -1181 | -172.3 | 289 | 9.3% | 1.00 / 1.33 / 1.11 |
| +100 % · $250k · PRE | 10,908 | 1.25 | 1.24 | -1186 | -235.5 | 201 | 5.0% | 1.20 / 1.52 / 1.19 |
| +100 % · $250k · PRE + RE | 13,577 | 1.33 | 1.32 | -1185 | -254.4 | 94 | 5.0% | 1.32 / 1.54 / 1.27 |
| +100 % · $250k · ALL DAY | 6,710 | 1.14 | 1.13 | -1186 | -173.6 | 294 | 9.1% | 1.00 / 1.34 / 1.11 |
| +100 % · $500k · PRE | 11,663 | 1.27 | 1.26 | -1186 | -238.0 | 191 | 4.7% | 1.25 / 1.53 / 1.20 |
| +100 % · $500k · PRE + RE | 14,226 | 1.35 | 1.34 | -1185 | -255.9 | 95 | 4.7% | 1.37 / 1.55 / 1.29 |
| +100 % · $500k · ALL DAY | 7,532 | 1.16 | 1.15 | -1186 | -178.1 | 281 | 8.8% | 1.03 / 1.36 / 1.13 |
| +100 % · $1000k · PRE | 12,248 | 1.28 | 1.28 | -1171 | -243.2 | 184 | 4.3% | 1.27 / 1.64 / 1.20 |
| +100 % · $1000k · PRE + RE | 14,654 | 1.36 | 1.35 | -1170 | -256.7 | 97 | 4.3% | 1.40 / 1.64 / 1.28 |
| +100 % · $1000k · ALL DAY | 7,991 | 1.17 | 1.16 | -1171 | -186.8 | 280 | 8.4% | 1.04 / 1.43 / 1.13 |
| | | | | | | | | |

**The stopped trades (PRE, +50 %): held vs stopped vs stopped + re-short**

| $V | n | held 04:00 → close: mean · Σ | stopped: mean · Σ | + the re-short: mean · Σ | re-short alone: PF |
|---|---|---|---|---|---|
| $100k | 508 | -22.6 · -11,473 | -57.6 · -29,241 | -45.6 · -23,183 | 2.61 |
| $250k | 489 | -24.0 · -11,745 | -60.2 · -29,436 | -48.2 · -23,578 | 2.58 |
| $500k | 468 | -23.8 · -11,153 | -63.2 · -29,558 | -50.0 · -23,405 | 2.95 |
| $1000k | 440 | -25.6 · -11,246 | -66.9 · -29,457 | -53.6 · -23,594 | 3.01 |

**When the confirmed stop fires (+50 % · $250k), by hour**

{'04–05': 0.33, '05–06': 0.05, '06–07': 0.04, '07–08': 0.12, '08–09:30': 0.11, '09:30–10': 0.12, '10–11': 0.09, '11–13': 0.09, '13–16': 0.06}

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` orb.md — click to expand</summary>

**`data/news/ah_spikers/orb.md`**

**§49g The real ≥ +50 % after-hours spikers as an opening-range breakdown (3,425 trades with a 04:00–04:30 range)**

The range: median width (H / L − 1) 23.2 %, the 04:00 entry vs L +9.5 % (median); a break below L by 15:30 on 87% (84 % of them before 09:30).

trades · Σ % · mean · PF · worst · CVaR 1 % · < −100 % · legs a trade · PF by era. The ORB rows count only the trades that broke L.

| variant | trades | Σ % | mean | PF | worst | CVaR 1 % | < −100 % | legs | 2016–20 / 2021–23 / 2024–26 |
|---|---|---|---|---|---|---|---|---|---|
| §49: short at 04:00, to the close (all) | 3,425 | 23,067 | +6.74 | 1.74 | -952 | -246.0 | 59 | 1 | 1.63 / 1.76 / 1.74 |
| §49: short at 04:00, to the close — the trades that broke L | 2,970 | 36,794 | +12.39 | 3.18 | -952 | -190.6 | 28 | 1 | 2.40 / 2.64 / 3.57 |
| ORB · no stop · to the close, ≤ 3 re-entries | 2,970 | 6,341 | +2.13 | 1.23 | -1050 | -223.0 | 41 | 1.00 | 1.31 / 1.27 / 1.21 |
| ORB · no stop · out 13:00, ≤ 3 re-entries | 2,970 | 7,981 | +2.69 | 1.33 | -406 | -184.0 | 39 | 0.98 | 1.26 / 1.38 / 1.33 |
| ORB · stop H · to the close, no re-entry | 2,970 | 1,739 | +0.59 | 1.07 | -307 | -84.5 | 4 | 1.00 | 1.13 / 1.17 / 1.03 |
| ORB · stop H · to the close, ≤ 3 re-entries | 2,970 | 1,394 | +0.47 | 1.05 | -307 | -95.9 | 8 | 1.26 | 1.26 / 1.20 / 0.98 |
| ORB · stop H · out 13:00, ≤ 3 re-entries | 2,970 | 4,103 | +1.38 | 1.17 | -307 | -92.9 | 7 | 1.21 | 1.22 / 1.36 / 1.11 |
| ORB · stop H · $250k · to the close, no re-entry | 2,970 | 294 | +0.10 | 1.01 | -897 | -111.2 | 6 | 1.00 | 1.11 / 1.19 / 0.95 |
| ORB · stop H · $250k · to the close, ≤ 3 re-entries | 2,970 | 100 | +0.03 | 1.00 | -897 | -123.2 | 12 | 1.18 | 1.20 / 1.22 / 0.92 |
| ORB · stop H · $250k · out 13:00, ≤ 3 re-entries | 2,970 | 2,932 | +0.99 | 1.11 | -897 | -119.8 | 10 | 1.13 | 1.18 / 1.36 / 1.04 |
| ORB · influx 3× · to the close, no re-entry | 2,970 | -2,576 | -0.87 | 0.86 | -88 | -59.6 | 0 | 1.00 | 0.41 / 0.92 / 0.87 |
| ORB · influx 3× · to the close, ≤ 3 re-entries | 2,970 | -2,785 | -0.94 | 0.87 | -88 | -67.4 | 0 | 2.62 | 0.48 / 0.90 / 0.88 |
| ORB · influx 3× · out 13:00, ≤ 3 re-entries | 2,970 | -474 | -0.16 | 0.97 | -85 | -60.1 | 0 | 2.53 | 0.46 / 1.03 / 1.00 |
| ORB · influx 5× · to the close, no re-entry | 2,970 | -1,950 | -0.66 | 0.91 | -98 | -73.5 | 0 | 1.00 | 0.49 / 0.91 / 0.94 |
| ORB · influx 5× · to the close, ≤ 3 re-entries | 2,970 | -2,128 | -0.72 | 0.91 | -98 | -75.3 | 0 | 2.30 | 0.50 / 0.89 / 0.95 |
| ORB · influx 5× · out 13:00, ≤ 3 re-entries | 2,970 | 314 | +0.11 | 1.01 | -98 | -68.4 | 0 | 2.21 | 0.49 / 1.01 / 1.06 |
| ORB · influx 10× · to the close, no re-entry | 2,970 | -609 | -0.21 | 0.97 | -180 | -105.9 | 15 | 1.00 | 0.55 / 1.06 / 0.98 |
| ORB · influx 10× · to the close, ≤ 3 re-entries | 2,970 | -917 | -0.31 | 0.96 | -180 | -108.9 | 15 | 1.87 | 0.71 / 1.05 / 0.96 |
| ORB · influx 10× · out 13:00, ≤ 3 re-entries | 2,970 | 2,205 | +0.74 | 1.10 | -180 | -99.3 | 11 | 1.81 | 0.69 / 1.21 / 1.10 |
| ORB · H or influx 5× · to the close, no re-entry | 2,970 | -1,634 | -0.55 | 0.92 | -307 | -70.0 | 1 | 1.00 | 0.51 / 0.94 / 0.94 |
| ORB · H or influx 5× · to the close, ≤ 3 re-entries | 2,970 | -2,010 | -0.68 | 0.91 | -307 | -77.8 | 1 | 2.32 | 0.52 / 0.92 / 0.94 |
| ORB · H or influx 5× · out 13:00, ≤ 3 re-entries | 2,970 | 278 | +0.09 | 1.01 | -307 | -72.6 | 1 | 2.23 | 0.51 / 1.04 / 1.05 |

**The volume at the squeezes (the trailing 5-minute $ over the range's 5-minute $, B5)**

| trades | n | at D+1's high (after 04:30): median · p75 · p90 | the day's max ratio: median | the high before 09:30 |
|---|---|---|---|---|
| lose > 50 % held from 04:00 | 173 | 28.6 · 100.0 · 690.8 | 60.6 | 17% |
| lose 0–50 % | 798 | 13.1 · 49.0 · 196.8 | 39.3 | 36% |
| win | 2,454 | 1.9 · 7.0 · 28.6 | 9.9 | 81% |

Share of trades whose trailing 5-minute $ ever reaches k × B5 after 04:30: 3×: losers > 50 % 99% vs winners 80%, 5×: losers > 50 % 97% vs winners 67%, 10×: losers > 50 % 89% vs winners 50%, 20×: losers > 50 % 78% vs winners 35%

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` losers.md — click to expand</summary>

**`data/news/ah_spikers/losers.md`**

**§49h The worst 30 trades of the 04:00 short (real ≥ +50 % after-hours spikes), held to the close**

The run-up = from the 04:00 entry fill to D+1's high. secs = the share of seconds with a print (1.0 = every second). The 30 min to the high vs the 04:00–04:30 range: $ ratio. Charts 1–12: `data/news/ah_spikers/charts/`.

| # | D+1 | ticker | AH spike | entry | high (at) | close | loss | run-up: min · $ · secs | 30 min to the high: $ · secs | × the range's $ |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 2023-10-11 | TPST | +378 % | 0.929 | 9.270 (15:48) | 9.772 | -952 % | 709 · $382.7M · 0.42 | $9.50M · 0.04 | 6.9 |
| 2 | 2026-05-13 | TDIC | +61 % | 3.020 | 29.774 (15:35) | 23.051 | -663 % | 695 · $577.2M · 0.73 | $162.05M · 0.67 | 68.0 |
| 3 | 2025-03-31 | ICCT | +67 % | 0.415 | 2.354 (15:56) | 2.239 | -439 % | 716 · $380.5M · 0.70 | $48.49M · 0.82 | 114.4 |
| 4 | 2023-01-31 | MSGM | +71 % | 4.089 | 27.600 (10:59) | 21.395 | -423 % | 419 · $271.7M · 0.56 | $107.37M · 0.50 | 71.5 |
| 5 | 2024-10-17 | NUZE | +94 % | 0.453 | 3.461 (14:11) | 2.300 | -407 % | 610 · $339.3M · 0.40 | $36.42M · 0.32 | 145.1 |
| 6 | 2024-05-21 | MGOL | +61 % | 0.287 | 1.477 (10:44) | 1.250 | -336 % | 401 · $127.4M · 0.69 | $49.32M · 0.50 | 667.3 |
| 7 | 2023-04-28 | HUDI | +58 % | 3.401 | 14.774 (15:41) | 13.180 | -288 % | 696 · $344.0M · 0.38 | $115.89M · 1.00 | 2610.2 |
| 8 | 2026-12-03 | INV | +135 % | 0.072 | 0.299 (15:55) | 0.275 | -283 % | 716 · $210.1M · 0.74 | $24.97M · 1.00 | 8.9 |
| 9 | 2026-09-16 | MEDS | +66 % | 1.765 | 12.164 (10:59) | 6.070 | -244 % | 419 · $593.2M · 0.92 | $118.64M · 0.67 | 8.4 |
| 10 | 2023-02-09 | HPCO | +89 % | 1.345 | 4.479 (15:52) | 4.400 | -227 % | 712 · $410.7M · 0.60 | $55.49M · 0.98 | 94.3 |
| 11 | 2021-10-22 | PHUN | +92 % | 2.698 | 24.000 (09:53) | 8.740 | -224 % | 354 · $1432.9M · 0.92 | $644.73M · 0.34 | 20.9 |
| 12 | 2023-06-09 | AHI | +238 % | 0.674 | 3.260 (14:36) | 2.178 | -223 % | 636 · $132.5M · 0.48 | $6.86M · 0.06 | 15.6 |
| 13 | 2026-01-16 | VERO | +123 % | 2.498 | 12.764 (11:18) | 7.991 | -220 % | 438 · $1247.2M · 0.92 | $397.65M · 1.00 | 34.7 |
| 14 | 2020-12-17 | SCPS | +116 % | 10.643 | 47.801 (10:18) | 33.960 | -219 % | 376 · $67.5M · 0.22 | $26.84M · 0.07 | 249.2 |
| 15 | 2024-12-18 | NUKK | +60 % | 15.968 | 67.464 (13:58) | 50.789 | -218 % | 599 · $1164.9M · 0.63 | $118.19M · 0.17 | 5.1 |
| 16 | 2026-08-18 | PFSA | +123 % | 8.898 | 28.264 (15:33) | 27.474 | -209 % | 694 · $649.8M · 0.86 | $79.54M · 0.67 | 3.0 |
| 17 | 2026-06-09 | YOUL | +197 % | 0.337 | 1.284 (15:55) | 1.032 | -206 % | 712 · $22.7M · 0.09 | $21.84M · 0.63 | 1310.7 |
| 18 | 2025-06-10 | CARM | +155 % | 0.393 | 1.270 (15:47) | 1.109 | -182 % | 707 · $500.9M · 0.86 | $36.29M · 0.95 | 4.4 |
| 19 | 2026-05-12 | WOK | +67 % | 2.406 | 7.330 (15:47) | 6.662 | -177 % | 707 · $227.2M · 0.52 | $18.10M · 0.13 | 6.9 |
| 20 | 2020-07-29 | KODK | +69 % | 12.042 | 59.163 (10:39) | 33.205 | -176 % | 399 · $2126.4M · 0.50 | $386.20M · 0.09 | 102.3 |
| 21 | 2023-08-04 | MF | +71 % | 0.719 | 2.427 (10:51) | 1.980 | -175 % | 411 · $83.8M · 0.42 | $19.81M · 0.17 | 32.7 |
| 22 | 2021-06-09 | AEMD | +111 % | 4.006 | 18.139 (05:16) | 10.785 | -169 % | 76 · $18.9M · 0.59 | $17.25M · 0.91 | 13.9 |
| 23 | 2026-01-14 | IVP | +83 % | 0.031 | 0.102 (10:59) | 0.082 | -167 % | 419 · $60.0M · 0.74 | $33.78M · 1.00 | 107.2 |
| 24 | 2025-06-09 | OMH | +82 % | 0.929 | 3.185 (15:36) | 2.411 | -159 % | 697 · $147.5M · 0.45 | $27.60M · 0.25 | 6.3 |
| 25 | 2026-04-08 | UCAR | +81 % | 0.918 | 2.390 (15:49) | 2.381 | -159 % | 709 · $322.6M · 0.78 | $22.22M · 0.79 | 7.2 |
| 26 | 2024-12-27 | INTZ | +131 % | 0.848 | 2.904 (05:13) | 2.160 | -155 % | 74 · $44.4M · 0.99 | $28.39M · 0.99 | 3.7 |
| 27 | 2026-07-06 | LHSW | +169 % | 2.731 | 7.596 (10:23) | 6.800 | -149 % | 384 · $385.8M · 0.98 | $71.34M · 1.00 | 2.7 |
| 28 | 2019-10-14 | SES | +75 % | 7.834 | 25.941 (14:30) | 19.488 | -149 % | 616 · $381.8M · 0.41 | $71.88M · 0.89 | 1106.6 |
| 29 | 2025-04-14 | BULL | +119 % | 25.478 | 79.369 (13:02) | 62.819 | -147 % | 542 · $1221.8M · 0.79 | $224.47M · 1.00 | 17.8 |
| 30 | 2025-09-02 | HWH | +64 % | 1.916 | 7.635 (12:24) | 4.720 | -146 % | 504 · $1079.0M · 0.91 | $155.85M · 1.00 | 21.5 |

Medians (30 trades): run-up 604 min, $362.2M, a print in 66% of its seconds; the 30 minutes to the high $48.90M, a print in 67% of its seconds, 21.2 × the range's $.

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` pmsecs.md — click to expand</summary>

**`data/news/ah_spikers/pmsecs.md`**

**§49i Premarket tape activity (D+1 04:00–09:30) by the 04:00 short's result (3,565 real ≥ +50 % spikes)**

traded seconds = 1 s bars with volume, of 19,800 (04:00–09:30) and of 3,600 (08:30–09:30)

| trades | n | result: mean | traded secs 04:00–09:30: mean · median · share | $ 04:00–09:30: median | traded secs 08:30–09:30: mean · median | $ 08:30–09:30: median |
|---|---|---|---|---|---|---|
| worst 1 % | 35 | -246.0 % | 11,741 · 12,704 · 59% | $42.13M | 2,561 · 2,715 | $11.27M |
| worst 1–5 % | 143 | -78.1 % | 11,014 · 11,780 · 56% | $45.16M | 2,398 · 2,700 | $9.15M |
| worst 5–25 % | 713 | -17.5 % | 8,252 · 8,078 · 42% | $18.52M | 1,752 · 1,790 | $3.43M |
| the rest (best 75 %) | 2,674 | +21.0 % | 6,681 · 5,456 · 34% | $6.97M | 1,236 · 976 | $0.97M |
| ALL but the worst 1 % | 3,530 | +9.2 % | 7,174 · 6,202 · 36% | $9.09M | 1,387 · 1,146 | $1.30M |

**The 04:00 short by the premarket's traded seconds (quintiles) — the share of the worst 1 % in each**

| traded secs 04:00–09:30 | range | n | mean | PF | of the worst 1 % |
|---|---|---|---|---|---|
| Q1 (least) | 20–1,248 | 713 | +8.07 % | 3.18 | 1 of 35 |
| Q2 | 1,249–4,248 | 713 | +12.58 % | 3.44 | 2 of 35 |
| Q3 | 4,252–8,541 | 713 | +9.22 % | 2.16 | 6 of 35 |
| Q4 | 8,547–13,158 | 713 | +4.85 % | 1.38 | 12 of 35 |
| Q5 (most) | 13,161–19,734 | 713 | -1.30 % | 0.92 | 14 of 35 |

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` brk.md — click to expand</summary>

**`data/news/ah_spikers/brk.md`**

**§49j Long on breakouts to new session highs after a busy tape (4,564 signals on 1,903 of 3,571 days)**

A breakout = a new 1 s VWAP session high (since 04:00), the previous high standing ≥ 10 min; 04:30–15:30. The long: mean % · PF at each horizon ($5k fills). act60 = the share of the past hour's seconds with a print. Signals overlap within a day.

**All breakouts, by the past hour's activity**

| act60 | n | 5 min | 15 min | 30 min | 60 min | close |
|---|---|---|---|---|---|---|
| < 20 % | 1,519 | +0.73 · 1.38 | +0.34 · 1.11 | -0.51 · 0.88 | -0.88 · 0.83 | -3.79 · 0.67 |
| 20–40 % | 548 | +1.31 · 1.49 | +0.62 · 1.13 | +0.61 · 1.10 | -0.36 · 0.95 | -7.30 · 0.56 |
| 40–60 % | 569 | +0.86 · 1.32 | +0.59 · 1.13 | +0.34 · 1.06 | -1.33 · 0.82 | -3.71 · 0.77 |
| 60–80 % | 708 | +0.08 · 1.03 | -0.14 · 0.97 | -0.38 · 0.93 | -1.52 · 0.80 | -8.78 · 0.48 |
| ≥ 80 % | 1,220 | +0.04 · 1.01 | +0.51 · 1.12 | -0.19 · 0.97 | -1.79 · 0.78 | -8.55 · 0.51 |

**The high stood ≥ 30 minutes**

| act60 | n | 5 min | 15 min | 30 min | 60 min | close |
|---|---|---|---|---|---|---|
| < 20 % | 1,162 | +0.74 · 1.35 | +0.30 · 1.09 | -0.48 · 0.89 | -1.17 · 0.78 | -2.90 · 0.74 |
| 20–40 % | 413 | +1.41 · 1.54 | +0.98 · 1.22 | +0.90 · 1.16 | -0.08 · 0.99 | -5.17 · 0.67 |
| 40–60 % | 409 | +0.71 · 1.28 | +0.79 · 1.19 | +0.82 · 1.16 | -0.13 · 0.98 | -1.04 · 0.93 |
| 60–80 % | 475 | +0.36 · 1.13 | -0.11 · 0.97 | -0.19 · 0.97 | -0.50 · 0.93 | -8.54 · 0.48 |
| ≥ 80 % | 734 | +0.19 · 1.07 | +0.88 · 1.21 | +0.86 · 1.15 | -0.39 · 0.95 | -6.65 · 0.61 |

**The past 2 hours' activity (act120)**

| act120 | n | 5 min | 15 min | 30 min | 60 min | close |
|---|---|---|---|---|---|---|
| < 20 % | 1,619 | +0.83 · 1.43 | +0.45 · 1.14 | -0.33 · 0.92 | -0.81 · 0.85 | -4.19 · 0.65 |
| 20–40 % | 589 | +1.11 · 1.43 | +0.11 · 1.02 | +0.11 · 1.02 | -1.06 · 0.86 | -6.07 · 0.63 |
| 40–60 % | 619 | +0.86 · 1.31 | +1.22 · 1.28 | +0.74 · 1.13 | -1.35 · 0.83 | -5.49 · 0.67 |
| 60–80 % | 744 | -0.20 · 0.93 | -0.22 · 0.95 | -0.95 · 0.84 | -1.79 · 0.77 | -6.87 · 0.58 |
| ≥ 80 % | 993 | +0.05 · 1.02 | +0.33 · 1.07 | -0.02 · 1.00 | -1.46 · 0.82 | -9.71 · 0.46 |

**The tape picking up: the past hour's $ vs the hour before (act60 ≥ 60 %)**

| pick | n | 5 min | 15 min | 30 min | 60 min | close |
|---|---|---|---|---|---|---|
| < 1 × | 285 | -0.21 · 0.92 | +0.65 · 1.18 | +2.42 · 1.60 | +1.81 · 1.35 | -5.64 · 0.58 |
| 1–2 × | 450 | +0.24 · 1.09 | +0.79 · 1.19 | -0.06 · 0.99 | -1.37 · 0.83 | -8.73 · 0.50 |
| 2–5 × | 515 | -0.37 · 0.87 | -0.04 · 0.99 | -1.11 · 0.82 | -2.72 · 0.68 | -7.32 · 0.57 |
| ≥ 5 × | 678 | +0.36 · 1.13 | +0.00 · 1.00 | -0.87 · 0.87 | -2.59 · 0.71 | -10.82 · 0.43 |

**Before / after the open, and by how far the price has run over the 04:00 short's entry (act60 ≥ 60 %)**

| when · run | n | 5 min | 15 min | 30 min | 60 min | close |
|---|---|---|---|---|---|---|
| before 09:30 | 1,000 | +0.22 · 1.08 | +0.64 · 1.16 | -0.05 · 0.99 | -2.07 · 0.73 | -11.96 · 0.40 |
| 09:30–11:00 | 487 | -0.22 · 0.94 | -0.31 · 0.94 | -1.03 · 0.86 | -1.96 · 0.79 | -6.30 · 0.62 |
| 11:00–15:30 | 441 | -0.02 · 0.99 | +0.08 · 1.02 | +0.10 · 1.02 | -0.54 · 0.93 | -3.67 · 0.69 |
| run < 0 (below the entry) | 0 | (0) | (0) | (0) | (0) | (0) |
| run 0–50 % | 1,297 | +0.02 · 1.01 | +0.18 · 1.05 | -0.39 · 0.93 | -1.45 · 0.78 | -5.75 · 0.60 |
| run ≥ 50 % | 631 | +0.12 · 1.03 | +0.45 · 1.08 | +0.00 · 1.00 | -2.18 · 0.79 | -14.56 · 0.38 |

**By era (act60 ≥ 60 % vs < 40 %)**

| era | n | 5 min | 15 min | 30 min | 60 min | close |
|---|---|---|---|---|---|---|
| 2016–2020 · ≥ 60 % | 126 | +0.43 · 1.19 | +0.98 · 1.27 | +1.27 · 1.24 | -0.66 · 0.91 | -10.19 · 0.45 |
| 2021–2023 · ≥ 60 % | 321 | -0.13 · 0.95 | +0.10 · 1.02 | +0.24 · 1.04 | -1.35 · 0.83 | -1.45 · 0.91 |
| 2024–2026 · ≥ 60 % | 1,481 | +0.06 · 1.02 | +0.25 · 1.05 | -0.50 · 0.92 | -1.85 · 0.77 | -10.06 · 0.43 |
| 2016–2020 · < 40 % | 650 | +1.98 · 2.57 | +1.67 · 1.65 | +1.23 · 1.33 | +0.61 · 1.13 | -7.39 · 0.52 |
| 2021–2023 · < 40 % | 455 | +0.51 · 1.20 | -0.22 · 0.95 | -0.92 · 0.82 | -2.55 · 0.63 | -6.75 · 0.56 |
| 2024–2026 · < 40 % | 962 | +0.32 · 1.13 | -0.14 · 0.97 | -0.85 · 0.83 | -0.81 · 0.86 | -1.95 · 0.81 |

**AS AN EXIT: cover the 04:00 short at the first breakout meeting the rule**

| rule | covered | book Σ % · PF · worst · CVaR 1 % | covered trades: held → covered (mean) |
|---|---|---|---|
| none (§49) | 0 | 23,817 · 1.73 · -952 · -243 | — |
| any breakout | 1,903 | 7,541 · 1.24 · -241 · -131 | -6.8 → -15.3 % |
| act60 ≥ 50 % | 987 | 11,371 · 1.30 · -331 · -166 | -18.5 → -31.1 % |
| act60 ≥ 60 % | 885 | 12,058 · 1.32 · -331 · -171 | -20.9 → -34.1 % |
| act60 ≥ 70 % | 756 | 13,398 · 1.35 · -331 · -173 | -24.5 → -38.3 % |
| act60 ≥ 80 % | 598 | 15,589 · 1.42 · -407 · -180 | -28.2 → -42.0 % |
| act60 ≥ 60 % · pick ≥ 2 | 745 | 13,017 · 1.34 · -407 · -175 | -21.4 → -35.9 % |
| act60 ≥ 60 % · from 09:30 | 499 | 18,016 · 1.49 · -453 · -194 | -37.5 → -49.1 % |
| act60 ≥ 60 % · from 11:00 | 233 | 21,479 · 1.63 · -952 · -228 | -47.3 → -57.3 % |
| act60 ≥ 80 % · from 11:00 | 169 | 21,744 · 1.64 · -952 · -236 | -48.1 → -60.4 % |
| act60 ≥ 60 % · stale ≥ 30 min | 768 | 14,754 · 1.41 · -346 · -177 | -22.8 → -34.6 % |
| act60 ≥ 60 % · run ≥ 50 % | 334 | 14,310 · 1.35 · -371 · -192 | -57.7 → -86.1 % |

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` halt.md — click to expand</summary>

**`data/news/ah_spikers/halt.md`**

**§49k An up-halt stop on the 04:00 short (3,565 real ≥ +50 % spikes)**

**How often the up-halts (proxy) come, by the trade's result held to the close**

| trades | n | ≥ 1 up-halt | ≥ 2 | ≥ 3 | mean up-halts | ≥ 1 down-halt |
|---|---|---|---|---|---|---|
| worst 1 % | 35 | 80% | 74% | 63% | 5.37 | 63% |
| worst 1–5 % | 143 | 50% | 34% | 22% | 1.62 | 38% |
| worst 5–25 % | 713 | 24% | 11% | 5% | 0.46 | 20% |
| best 75 % | 2,674 | 10% | 4% | 2% | 0.22 | 12% |
| all | 3,565 | 15% | 8% | 4% | 0.37 | 15% |

**The stops (Σ % · PF · PF w/o top 3 · worst · CVaR 1 % · < −100 % · fired · held → stopped (the fired trades' mean) · PF by era)**

| stop | Σ % | PF | w/o top 3 | worst | CVaR 1 % | < −100 % | fired | held → stopped | 2016–20 / 2021–23 / 2024–26 |
|---|---|---|---|---|---|---|---|---|---|
| none | 23,832 | 1.74 | 1.73 | -952 | -242.9 | 60 | 0.0% | — | 1.64 / 1.76 / 1.74 |
| 1st up-halt | 18,106 | 1.51 | 1.50 | -461 | -201.7 | 72 | 15.0% | -19.4 → -30.1 % | 1.26 / 1.59 / 1.54 |
| 2nd up-halt | 20,017 | 1.57 | 1.56 | -456 | -208.6 | 75 | 7.7% | -34.5 → -48.3 % | 1.41 / 1.69 / 1.57 |
| 3rd up-halt | 21,262 | 1.62 | 1.61 | -641 | -220.9 | 72 | 4.5% | -47.9 → -64.1 % | 1.53 / 1.67 / 1.62 |
| 1st up-halt, underwater | 17,576 | 1.49 | 1.48 | -461 | -201.7 | 72 | 11.3% | -33.3 → -48.8 % | 1.25 / 1.57 / 1.51 |
| 2nd up-halt, underwater | 19,887 | 1.56 | 1.56 | -456 | -208.6 | 75 | 5.8% | -54.8 → -74.0 % | 1.42 / 1.70 / 1.55 |
| 1st up-halt from 11:00 | 23,929 | 1.75 | 1.74 | -423 | -192.5 | 63 | 7.0% | -25.2 → -24.8 % | 1.66 / 1.87 / 1.73 |
| 2nd up-halt from 11:00 | 23,685 | 1.73 | 1.73 | -423 | -203.0 | 70 | 3.2% | -46.6 → -47.9 % | 1.59 / 1.85 / 1.73 |
| M2 · BRK 13:00 (§49d) | 23,079 | 1.73 | 1.72 | -448 | -201.7 | 64 | 48.4% | -3.5 → -3.9 % | 1.38 / 1.85 / 1.77 |
| 1st up-halt, underwater + M2 · BRK 13:00 | 17,924 | 1.52 | 1.51 | -461 | -195.7 | 68 | 53.4% | -3.7 → -6.8 % | 1.19 / 1.54 / 1.59 |
| 2nd up-halt + M2 · BRK 13:00 | 19,538 | 1.57 | 1.56 | -456 | -204.4 | 73 | 51.8% | -3.2 → -5.5 % | 1.25 / 1.65 / 1.62 |
| 1st up-halt, underwater + out 13:00 | 19,035 | 1.56 | 1.55 | -461 | -197.1 | 65 | 100.0% | +6.7 → +5.3 % | 1.15 / 1.55 / 1.66 |
| ⭐ 1st up-halt from 11:00 + M2 · BRK 13:00 | 22,901 | 1.72 | 1.71 | -448 | -190.6 | 63 | 50.3% | -2.9 → -3.4 % | 1.43 / 1.83 / 1.75 |
| 1st up-halt from 11:00 + out 13:00 | 23,633 | 1.76 | 1.75 | -448 | -189.2 | 61 | 100.0% | +6.7 → +6.6 % | 1.34 / 1.83 / 1.84 |
| 1st up-halt from 11:00 + out 15:00 | 24,442 | 1.79 | 1.78 | -385 | -189.5 | 62 | 100.0% | +6.7 → +6.9 % | 1.51 / 2.02 / 1.78 |

**The worst 15 held, under the up-halt stops**

| D+1 | ticker | up-halts | held | 1st up-halt from 11:00 | + M2 · BRK 13:00 | + out 13:00 |
|---|---|---|---|---|---|---|
| 2023-10-11 | TPST | 19 | -952 | -176 | -176 | -176 |
| 2026-05-13 | TDIC | 8 | -663 | -77 | -39 | -39 |
| 2025-03-31 | ICCT | 5 | -439 | -191 | -143 | -143 |
| 2023-01-31 | MSGM | 3 | -423 | -423 | -448 | -448 |
| 2024-10-17 | NUZE | 14 | -407 | -247 | -247 | -247 |
| 2024-05-21 | MGOL | 3 | -336 | -336 | -239 | -240 |
| 2023-04-28 | HUDI | 0 | -288 | -288 | -80 | -80 |
| 2026-12-03 | INV | 0 | -283 | -283 | -98 | -98 |
| 2026-09-16 | MEDS | 2 | -244 | -244 | -317 | -314 |
| 2023-02-09 | HPCO | 2 | -227 | -227 | -138 | -99 |
| 2021-10-22 | PHUN | 4 | -224 | -208 | -208 | -208 |
| 2023-06-09 | AHI | 14 | -223 | -53 | -53 | -53 |
| 2026-01-16 | VERO | 0 | -220 | -220 | -295 | -293 |
| 2020-12-17 | SCPS | 9 | -219 | -158 | -158 | -158 |
| 2024-12-18 | NUKK | 12 | -218 | -109 | -109 | -109 |

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` add.md — click to expand</summary>

**`data/news/ah_spikers/add.md`**

**§49l Other entries for the real ≥ +50 % after-hours spikers (3,565 days)**

Exit c = the close; h = the 1st up-halt from 11:00 (§49k) or out 15:00. Stop = the hard stop over the variant's own entry. Gross.

**The 04:00 short (the reference)**

| variant | trades | Σ % | mean | PF | w/o top 3 | worst | CVaR 1 % | < −100 % | 2016–20 / 2021–23 / 2024–26 |
|---|---|---|---|---|---|---|---|---|---|
| 04:00 short · no stop · close | 3,565 | 23,832 | +6.69 | 1.74 | 1.73 | -952 | -242.9 | 60 | 1.64 / 1.76 / 1.74 |
| 04:00 short · no stop · halt 11 + 15:00 | 3,565 | 24,442 | +6.86 | 1.79 | 1.78 | -385 | -189.5 | 62 | 1.51 / 2.02 / 1.78 |

**A — short the squeeze at +T % over the 04:00 entry (alone)**

| variant | trades | Σ % | mean | PF | w/o top 3 | worst | CVaR 1 % | < −100 % | 2016–20 / 2021–23 / 2024–26 |
|---|---|---|---|---|---|---|---|---|---|
| +25 % · stop none · close | 1,489 | 18,929 | +12.71 | 2.43 | 2.41 | -737 | -261.1 | 24 | 2.60 / 2.37 / 2.41 |
| +25 % · stop none · halt 11 + 15:00 | 1,489 | 18,857 | +12.66 | 2.53 | 2.51 | -282 | -168.0 | 25 | 2.33 / 2.93 / 2.45 |
| +25 % · stop +50 % · close | 1,489 | 4,957 | +3.33 | 1.21 | 1.20 | -916 | -148.1 | 4 | 1.25 / 1.56 / 1.12 |
| +25 % · stop +50 % · halt 11 + 15:00 | 1,489 | 5,930 | +3.98 | 1.27 | 1.26 | -916 | -149.1 | 4 | 1.23 / 1.66 / 1.17 |
| +25 % · stop +100 % · close | 1,489 | 9,464 | +6.36 | 1.44 | 1.43 | -916 | -186.9 | 132 | 1.66 / 2.00 / 1.27 |
| +25 % · stop +100 % · halt 11 + 15:00 | 1,489 | 10,130 | +6.80 | 1.50 | 1.49 | -916 | -186.3 | 111 | 1.58 / 2.04 / 1.35 |
| +25 % · $250k · stop none · close | 1,314 | 17,914 | +13.63 | 2.56 | 2.53 | -722 | -256.9 | 21 | 2.94 / 2.21 / 2.63 |
| +25 % · $250k · stop none · halt 11 + 15:00 | 1,314 | 17,935 | +13.65 | 2.74 | 2.71 | -203 | -156.4 | 19 | 2.65 / 2.89 / 2.71 |
| +25 % · $250k · stop +50 % · close | 1,314 | 6,552 | +4.99 | 1.33 | 1.32 | -920 | -149.7 | 3 | 1.37 / 1.73 / 1.23 |
| +25 % · $250k · stop +50 % · halt 11 + 15:00 | 1,314 | 7,321 | +5.57 | 1.40 | 1.38 | -920 | -149.3 | 3 | 1.38 / 1.85 / 1.29 |
| +25 % · $250k · stop +100 % · close | 1,314 | 9,754 | +7.42 | 1.52 | 1.51 | -920 | -191.3 | 116 | 1.76 / 2.15 / 1.35 |
| +25 % · $250k · stop +100 % · halt 11 + 15:00 | 1,314 | 10,313 | +7.85 | 1.60 | 1.58 | -920 | -190.0 | 93 | 1.69 / 2.20 / 1.45 |
| | | | | | | | | | |
| +50 % · stop none · close | 789 | 12,922 | +16.38 | 2.88 | 2.84 | -601 | -276.4 | 16 | 3.55 / 2.27 / 3.05 |
| +50 % · stop none · halt 11 + 15:00 | 789 | 12,260 | +15.54 | 3.07 | 3.02 | -213 | -143.5 | 10 | 3.21 / 3.12 / 3.02 |
| +50 % · stop +50 % · close | 789 | 4,285 | +5.43 | 1.35 | 1.32 | -143 | -91.2 | 3 | 1.28 / 1.86 / 1.23 |
| +50 % · stop +50 % · halt 11 + 15:00 | 789 | 4,542 | +5.76 | 1.40 | 1.38 | -143 | -93.4 | 3 | 1.28 / 1.83 / 1.32 |
| +50 % · stop +100 % · close | 789 | 7,861 | +9.96 | 1.71 | 1.68 | -150 | -133.0 | 74 | 1.76 / 2.36 / 1.55 |
| +50 % · stop +100 % · halt 11 + 15:00 | 789 | 7,238 | +9.17 | 1.70 | 1.67 | -150 | -128.9 | 62 | 1.73 / 2.43 / 1.53 |
| +50 % · $250k · stop none · close | 740 | 12,507 | +16.90 | 2.96 | 2.92 | -587 | -275.6 | 16 | 4.05 / 2.15 / 3.16 |
| +50 % · $250k · stop none · halt 11 + 15:00 | 740 | 11,835 | +15.99 | 3.20 | 3.15 | -196 | -142.8 | 9 | 3.67 / 2.96 / 3.20 |
| +50 % · $250k · stop +50 % · close | 740 | 5,323 | +7.19 | 1.49 | 1.47 | -143 | -90.4 | 3 | 1.79 / 1.90 / 1.34 |
| +50 % · $250k · stop +50 % · halt 11 + 15:00 | 740 | 5,257 | +7.10 | 1.53 | 1.50 | -143 | -90.4 | 3 | 1.63 / 1.85 / 1.43 |
| +50 % · $250k · stop +100 % · close | 740 | 8,293 | +11.21 | 1.85 | 1.83 | -150 | -126.7 | 66 | 2.07 / 2.65 / 1.65 |
| +50 % · $250k · stop +100 % · halt 11 + 15:00 | 740 | 7,605 | +10.28 | 1.85 | 1.82 | -150 | -122.2 | 54 | 2.04 / 2.71 / 1.64 |
| | | | | | | | | | |
| +100 % · stop none · close | 333 | 7,712 | +23.16 | 3.98 | 3.89 | -420 | -252.3 | 6 | 7.82 / 2.11 / 4.75 |
| +100 % · stop none · halt 11 + 15:00 | 333 | 7,121 | +21.38 | 4.85 | 4.72 | -141 | -99.7 | 1 | 6.73 / 3.50 / 5.14 |
| +100 % · stop +50 % · close | 333 | 4,074 | +12.24 | 1.88 | 1.82 | -74 | -69.3 | 0 | 2.11 / 2.64 / 1.67 |
| +100 % · stop +50 % · halt 11 + 15:00 | 333 | 3,647 | +10.95 | 1.88 | 1.82 | -73 | -65.7 | 0 | 1.93 / 2.58 / 1.72 |
| +100 % · stop +100 % · close | 333 | 6,004 | +18.03 | 2.48 | 2.42 | -182 | -131.9 | 30 | 4.83 / 2.05 / 2.38 |
| +100 % · stop +100 % · halt 11 + 15:00 | 333 | 5,238 | +15.73 | 2.48 | 2.41 | -182 | -131.9 | 23 | 3.85 / 2.30 / 2.37 |
| +100 % · $250k · stop none · close | 321 | 7,542 | +23.50 | 3.99 | 3.89 | -414 | -247.1 | 6 | 8.02 / 2.09 / 4.78 |
| +100 % · $250k · stop none · halt 11 + 15:00 | 321 | 7,063 | +22.00 | 5.09 | 4.94 | -141 | -98.7 | 1 | 8.16 / 3.57 / 5.35 |
| +100 % · $250k · stop +50 % · close | 321 | 4,245 | +13.23 | 1.98 | 1.92 | -74 | -65.3 | 0 | 2.21 / 2.60 / 1.79 |
| +100 % · $250k · stop +50 % · halt 11 + 15:00 | 321 | 3,729 | +11.62 | 1.96 | 1.89 | -67 | -61.4 | 0 | 2.02 / 2.45 / 1.83 |
| +100 % · $250k · stop +100 % · close | 321 | 5,636 | +17.56 | 2.37 | 2.30 | -182 | -132.6 | 30 | 4.85 / 2.00 / 2.24 |
| +100 % · $250k · stop +100 % · halt 11 + 15:00 | 321 | 5,145 | +16.03 | 2.51 | 2.43 | -182 | -132.0 | 22 | 4.23 / 2.27 / 2.39 |
| | | | | | | | | | |

**A + the 04:00 short together (every day: the 04:00 short; the squeeze short added when it triggers; equal $; halt 11 + 15:00 on both)**

| variant | trades | Σ % | mean | PF | w/o top 3 | worst | CVaR 1 % | < −100 % | 2016–20 / 2021–23 / 2024–26 |
|---|---|---|---|---|---|---|---|---|---|
| 04:00 short alone | 3,565 | 24,442 | +6.86 | 1.79 | 1.78 | -385 | -189.5 | 62 | 1.51 / 2.02 / 1.78 |
| 04:00 + the +50 % short (stop +50 %) | 3,565 | 28,984 | +8.13 | 1.75 | 1.74 | -438 | -243.3 | 137 | 1.49 / 2.08 / 1.72 |
| 04:00 + the +50 % short (stop +100 %) | 3,565 | 31,681 | +8.89 | 1.85 | 1.83 | -487 | -288.7 | 121 | 1.62 / 2.25 / 1.79 |
| 04:00 + the +100 % short (stop +50 %) | 3,565 | 28,089 | +7.88 | 1.90 | 1.89 | -436 | -236.4 | 75 | 1.64 / 2.20 / 1.87 |
| 04:00 + the +100 % short (stop +100 %) | 3,565 | 29,680 | +8.33 | 1.97 | 1.96 | -500 | -257.1 | 68 | 1.78 / 2.17 / 1.96 |

**B — the news-fade entry: the first minute with z ≤ −1.15**

| variant | trades | Σ % | mean | PF | w/o top 3 | worst | CVaR 1 % | < −100 % | 2016–20 / 2021–23 / 2024–26 |
|---|---|---|---|---|---|---|---|---|---|
| z since 04:00 · to 09:30 · stop none · close | 3,458 | 19,262 | +5.57 | 1.62 | 1.61 | -959 | -243.4 | 53 | 1.79 / 1.82 / 1.53 |
| z since 04:00 · to 09:30 · stop none · halt 11 + 15:00 | 3,458 | 19,937 | +5.77 | 1.67 | 1.67 | -393 | -191.6 | 57 | 1.66 / 2.06 / 1.57 |
| z since 04:00 · to 09:30 · stop +100 % · close | 3,458 | 11,762 | +3.40 | 1.31 | 1.30 | -248 | -118.3 | 183 | 1.24 / 1.73 / 1.22 |
| z since 04:00 · to 09:30 · stop +100 % · halt 11 + 15:00 | 3,458 | 13,382 | +3.87 | 1.38 | 1.37 | -248 | -118.3 | 161 | 1.24 / 1.83 / 1.28 |
| z since 04:00 · to 11:00 · stop none · close | 3,526 | 19,157 | +5.43 | 1.60 | 1.60 | -959 | -240.3 | 54 | 1.80 / 1.81 / 1.51 |
| z since 04:00 · to 11:00 · stop none · halt 11 + 15:00 | 3,526 | 19,810 | +5.62 | 1.66 | 1.65 | -393 | -189.8 | 58 | 1.67 / 2.07 / 1.54 |
| z since 04:00 · to 11:00 · stop +100 % · close | 3,526 | 11,656 | +3.31 | 1.30 | 1.30 | -248 | -118.0 | 184 | 1.25 / 1.73 / 1.21 |
| z since 04:00 · to 11:00 · stop +100 % · halt 11 + 15:00 | 3,526 | 13,279 | +3.77 | 1.37 | 1.36 | -248 | -118.0 | 162 | 1.25 / 1.84 / 1.27 |
| z since 04:00 · continuous · to 09:30 · stop none · close | 1,097 | 9,203 | +8.39 | 1.89 | 1.86 | -681 | -233.0 | 19 | 11.39 / 2.85 / 1.84 |
| z since 04:00 · continuous · to 09:30 · stop none · halt 11 + 15:00 | 1,097 | 8,792 | +8.01 | 1.88 | 1.85 | -393 | -208.2 | 18 | 6.05 / 2.44 / 1.84 |
| z since 04:00 · continuous · to 09:30 · stop +100 % · close | 1,097 | 6,720 | +6.13 | 1.53 | 1.51 | -248 | -128.5 | 66 | 2.07 / 2.09 / 1.51 |
| z since 04:00 · continuous · to 09:30 · stop +100 % · halt 11 + 15:00 | 1,097 | 6,978 | +6.36 | 1.60 | 1.57 | -248 | -127.4 | 55 | 1.94 / 1.69 / 1.59 |
| z since 04:00 · continuous · to 11:00 · stop none · close | 1,717 | 11,749 | +6.84 | 1.81 | 1.79 | -681 | -203.8 | 25 | 2.91 / 2.11 / 1.71 |
| z since 04:00 · continuous · to 11:00 · stop none · halt 11 + 15:00 | 1,717 | 11,579 | +6.74 | 1.85 | 1.83 | -393 | -180.3 | 20 | 2.67 / 2.41 / 1.73 |
| z since 04:00 · continuous · to 11:00 · stop +100 % · close | 1,717 | 9,062 | +5.28 | 1.54 | 1.52 | -248 | -120.1 | 79 | 2.50 / 2.06 / 1.42 |
| z since 04:00 · continuous · to 11:00 · stop +100 % · halt 11 + 15:00 | 1,717 | 9,623 | +5.60 | 1.62 | 1.61 | -248 | -119.0 | 64 | 2.31 / 2.26 / 1.51 |
| z past 9 min · to 09:30 · stop none · close | 3,559 | 24,014 | +6.75 | 1.78 | 1.77 | -959 | -235.7 | 55 | 2.05 / 2.04 / 1.65 |
| z past 9 min · to 09:30 · stop none · halt 11 + 15:00 | 3,559 | 24,672 | +6.93 | 1.84 | 1.83 | -353 | -187.0 | 58 | 1.91 / 2.35 / 1.69 |
| z past 9 min · to 09:30 · stop +100 % · close | 3,559 | 15,366 | +4.32 | 1.40 | 1.39 | -1052 | -147.0 | 181 | 1.58 / 1.97 / 1.23 |
| z past 9 min · to 09:30 · stop +100 % · halt 11 + 15:00 | 3,559 | 16,998 | +4.78 | 1.47 | 1.46 | -1052 | -147.3 | 155 | 1.59 / 2.07 / 1.30 |
| z past 9 min · to 11:00 · stop none · close | 3,565 | 24,004 | +6.73 | 1.77 | 1.77 | -959 | -235.7 | 55 | 2.05 / 2.04 / 1.65 |
| z past 9 min · to 11:00 · stop none · halt 11 + 15:00 | 3,565 | 24,665 | +6.92 | 1.84 | 1.83 | -353 | -187.0 | 58 | 1.91 / 2.34 / 1.69 |
| z past 9 min · to 11:00 · stop +100 % · close | 3,565 | 15,356 | +4.31 | 1.40 | 1.39 | -1052 | -147.0 | 181 | 1.58 / 1.97 / 1.23 |
| z past 9 min · to 11:00 · stop +100 % · halt 11 + 15:00 | 3,565 | 16,991 | +4.77 | 1.47 | 1.46 | -1052 | -147.3 | 155 | 1.59 / 2.07 / 1.30 |
| z past 9 min · continuous · to 09:30 · stop none · close | 1,670 | 16,338 | +9.78 | 2.04 | 2.02 | -779 | -244.6 | 30 | 2.80 / 2.04 / 2.02 |
| z past 9 min · continuous · to 09:30 · stop none · halt 11 + 15:00 | 1,670 | 16,607 | +9.94 | 2.16 | 2.14 | -353 | -190.3 | 28 | 2.24 / 3.28 / 2.02 |
| z past 9 min · continuous · to 09:30 · stop +100 % · close | 1,670 | 11,201 | +6.71 | 1.55 | 1.54 | -1052 | -189.9 | 107 | 1.48 / 2.69 / 1.43 |
| z past 9 min · continuous · to 09:30 · stop +100 % · halt 11 + 15:00 | 1,670 | 11,898 | +7.12 | 1.64 | 1.62 | -1052 | -189.5 | 87 | 1.31 / 2.96 / 1.52 |
| z past 9 min · continuous · to 11:00 · stop none · close | 2,174 | 19,015 | +8.75 | 2.02 | 2.01 | -779 | -221.2 | 32 | 2.31 / 2.00 / 2.00 |
| z past 9 min · continuous · to 11:00 · stop none · halt 11 + 15:00 | 2,174 | 18,809 | +8.65 | 2.09 | 2.07 | -353 | -176.7 | 30 | 2.33 / 2.46 / 1.99 |
| z past 9 min · continuous · to 11:00 · stop +100 % · close | 2,174 | 13,630 | +6.27 | 1.58 | 1.57 | -1052 | -171.1 | 115 | 1.77 / 2.35 / 1.43 |
| z past 9 min · continuous · to 11:00 · stop +100 % · halt 11 + 15:00 | 2,174 | 14,086 | +6.48 | 1.65 | 1.64 | -1052 | -170.6 | 91 | 1.88 / 2.36 / 1.51 |
| z past 30 min · to 09:30 · stop none · close | 3,561 | 22,569 | +6.34 | 1.72 | 1.71 | -959 | -237.8 | 54 | 2.05 / 1.97 / 1.59 |
| z past 30 min · to 09:30 · stop none · halt 11 + 15:00 | 3,561 | 23,197 | +6.51 | 1.78 | 1.77 | -393 | -187.6 | 59 | 1.90 / 2.25 / 1.63 |
| z past 30 min · to 09:30 · stop +100 % · close | 3,561 | 13,418 | +3.77 | 1.34 | 1.33 | -1028 | -146.3 | 185 | 1.38 / 1.90 / 1.20 |
| z past 30 min · to 09:30 · stop +100 % · halt 11 + 15:00 | 3,561 | 15,237 | +4.28 | 1.41 | 1.40 | -1028 | -146.7 | 159 | 1.41 / 2.02 / 1.27 |
| z past 30 min · to 11:00 · stop none · close | 3,565 | 22,534 | +6.32 | 1.72 | 1.71 | -959 | -237.8 | 54 | 2.02 / 1.97 / 1.59 |
| z past 30 min · to 11:00 · stop none · halt 11 + 15:00 | 3,565 | 23,158 | +6.50 | 1.78 | 1.77 | -393 | -187.6 | 59 | 1.88 / 2.25 / 1.63 |
| z past 30 min · to 11:00 · stop +100 % · close | 3,565 | 13,383 | +3.75 | 1.34 | 1.33 | -1028 | -146.3 | 185 | 1.37 / 1.90 / 1.20 |
| z past 30 min · to 11:00 · stop +100 % · halt 11 + 15:00 | 3,565 | 15,198 | +4.26 | 1.41 | 1.40 | -1028 | -146.7 | 159 | 1.39 / 2.02 / 1.27 |
| z past 30 min · continuous · to 09:30 · stop none · close | 1,430 | 12,518 | +8.75 | 1.89 | 1.87 | -889 | -262.4 | 25 | 10.62 / 1.37 / 1.93 |
| z past 30 min · continuous · to 09:30 · stop none · halt 11 + 15:00 | 1,430 | 12,692 | +8.88 | 1.99 | 1.97 | -393 | -193.4 | 23 | 4.98 / 2.62 / 1.91 |
| z past 30 min · continuous · to 09:30 · stop +100 % · close | 1,430 | 8,094 | +5.66 | 1.45 | 1.43 | -1065 | -200.1 | 88 | 2.44 / 2.08 / 1.39 |
| z past 30 min · continuous · to 09:30 · stop +100 % · halt 11 + 15:00 | 1,430 | 8,469 | +5.92 | 1.50 | 1.49 | -1065 | -199.7 | 71 | 1.94 / 2.24 / 1.45 |
| z past 30 min · continuous · to 11:00 · stop none · close | 2,005 | 15,786 | +7.87 | 1.91 | 1.89 | -889 | -228.8 | 29 | 2.80 / 1.75 / 1.88 |
| z past 30 min · continuous · to 11:00 · stop none · halt 11 + 15:00 | 2,005 | 16,002 | +7.98 | 2.02 | 2.00 | -393 | -173.1 | 24 | 2.72 / 2.58 / 1.88 |
| z past 30 min · continuous · to 11:00 · stop +100 % · close | 2,005 | 10,948 | +5.46 | 1.50 | 1.49 | -1065 | -173.6 | 99 | 1.99 / 2.27 / 1.36 |
| z past 30 min · continuous · to 11:00 · stop +100 % · halt 11 + 15:00 | 2,005 | 11,436 | +5.70 | 1.57 | 1.56 | -1065 | -173.1 | 78 | 2.01 / 2.37 / 1.43 |

B: where it enters vs the 04:00 entry (median): all -1.6 % (31% trade), 9 +3.1 % (47% trade), 30 +1.1 % (40% trade)

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` hi.md — click to expand</summary>

**`data/news/ah_spikers/hi.md`**

**§49m The session high as the anchor (3,565 real ≥ +50 % spike days)**

Short k min after a session high that stood k min; stop = the high × (1 + s); continuity c = the share of the past k minutes' seconds with a print; anchored = the high ≥ +25 % over the 04:00 price; ≤ 3 re-entries after a stop; exit = the 1st up-halt from 11:00 or 15:00 (unless "close"). Gross.

**The reference**

| variant | days traded | legs | Σ % | mean | PF | w/o top 3 | worst | CVaR 1 % | < −100 % | 2016–20 / 2021–23 / 2024–26 |
|---|---|---|---|---|---|---|---|---|---|---|
| the 04:00 short · halt 11 + 15:00 (§49k) | 3,565 | 1.00 | 24,442 | +6.86 | 1.79 | 1.78 | -385 | -189.5 | 62 | 1.51 / 2.02 / 1.78 |

**k × the stop (continuity 90 %, not anchored, ≤ 3 re-entries)**

| variant | days traded | legs | Σ % | mean | PF | w/o top 3 | worst | CVaR 1 % | < −100 % | 2016–20 / 2021–23 / 2024–26 |
|---|---|---|---|---|---|---|---|---|---|---|
| k 3 · stop +10 % | 2,103 | 1.64 | 16,805 | +7.99 | 1.90 | 1.89 | -389 | -118.0 | 11 | 2.59 / 3.20 / 1.71 |
| k 3 · stop +25 % | 2,103 | 1.30 | 17,908 | +8.52 | 1.93 | 1.91 | -446 | -134.1 | 17 | 2.66 / 3.34 / 1.71 |
| k 3 · stop +50 % | 2,103 | 1.12 | 19,018 | +9.04 | 1.96 | 1.95 | -446 | -151.9 | 30 | 3.10 / 3.16 / 1.75 |
| k 6 · stop +10 % | 1,860 | 1.55 | 13,153 | +7.07 | 1.77 | 1.75 | -372 | -129.0 | 13 | 2.26 / 3.08 / 1.62 |
| k 6 · stop +25 % | 1,860 | 1.26 | 13,729 | +7.38 | 1.76 | 1.74 | -439 | -151.4 | 19 | 2.36 / 2.95 / 1.60 |
| k 6 · stop +50 % | 1,860 | 1.11 | 14,677 | +7.89 | 1.80 | 1.79 | -439 | -157.5 | 30 | 2.86 / 2.93 / 1.63 |
| k 9 · stop +10 % | 1,685 | 1.48 | 12,130 | +7.20 | 1.80 | 1.78 | -342 | -132.2 | 11 | 2.67 / 2.94 / 1.66 |
| k 9 · stop +25 % | 1,685 | 1.23 | 12,163 | +7.22 | 1.73 | 1.72 | -393 | -153.7 | 19 | 2.86 / 2.87 / 1.59 |
| k 9 · stop +50 % | 1,685 | 1.10 | 13,069 | +7.76 | 1.78 | 1.77 | -393 | -161.3 | 28 | 2.81 / 3.03 / 1.64 |

**The continuity threshold (stop +25 %)**

| variant | days traded | legs | Σ % | mean | PF | w/o top 3 | worst | CVaR 1 % | < −100 % | 2016–20 / 2021–23 / 2024–26 |
|---|---|---|---|---|---|---|---|---|---|---|
| k 3 · continuity ≥ 0 % | 3,565 | 1.36 | 19,471 | +5.46 | 1.59 | 1.58 | -446 | -142.0 | 42 | 1.52 / 2.29 / 1.44 |
| k 3 · continuity ≥ 60 % | 2,592 | 1.32 | 19,178 | +7.40 | 1.78 | 1.77 | -446 | -136.3 | 23 | 2.15 / 2.71 / 1.56 |
| k 3 · continuity ≥ 90 % | 2,103 | 1.30 | 17,908 | +8.52 | 1.93 | 1.91 | -446 | -134.1 | 17 | 2.66 / 3.34 / 1.71 |
| k 6 · continuity ≥ 0 % | 3,565 | 1.31 | 18,016 | +5.05 | 1.53 | 1.53 | -439 | -141.7 | 40 | 1.57 / 2.23 / 1.37 |
| k 6 · continuity ≥ 60 % | 2,489 | 1.27 | 17,100 | +6.87 | 1.70 | 1.69 | -439 | -147.4 | 25 | 2.25 / 2.68 / 1.48 |
| k 6 · continuity ≥ 90 % | 1,860 | 1.26 | 13,729 | +7.38 | 1.76 | 1.74 | -439 | -151.4 | 19 | 2.36 / 2.95 / 1.60 |
| k 9 · continuity ≥ 0 % | 3,565 | 1.28 | 18,063 | +5.07 | 1.53 | 1.53 | -393 | -134.7 | 35 | 1.58 / 2.23 / 1.36 |
| k 9 · continuity ≥ 60 % | 2,388 | 1.23 | 15,809 | +6.62 | 1.67 | 1.65 | -393 | -140.6 | 24 | 2.39 / 2.60 / 1.46 |
| k 9 · continuity ≥ 90 % | 1,685 | 1.23 | 12,163 | +7.22 | 1.73 | 1.72 | -393 | -153.7 | 19 | 2.86 / 2.87 / 1.59 |

**Anchored (the high ≥ +25 % over the 04:00 price), re-entries, the close (continuity 90 %)**

| variant | days traded | legs | Σ % | mean | PF | w/o top 3 | worst | CVaR 1 % | < −100 % | 2016–20 / 2021–23 / 2024–26 |
|---|---|---|---|---|---|---|---|---|---|---|
| k 3 · stop +10 % · anchored | 1,221 | 1.65 | 11,923 | +9.76 | 2.10 | 2.07 | -344 | -121.5 | 5 | 2.75 / 3.10 / 1.88 |
| k 3 · stop +10 % · no re-entry | 2,103 | 1.00 | 10,132 | +4.82 | 1.48 | 1.47 | -74 | -59.8 | 0 | 1.69 / 1.79 / 1.42 |
| k 3 · stop +10 % · to the close | 2,103 | 1.66 | 16,261 | +7.73 | 1.82 | 1.81 | -389 | -127.1 | 13 | 2.75 / 3.11 / 1.61 |
| k 3 · stop +25 % · anchored | 1,221 | 1.31 | 12,184 | +9.98 | 2.05 | 2.03 | -344 | -134.4 | 9 | 2.81 / 3.15 / 1.82 |
| k 3 · stop +25 % · no re-entry | 2,103 | 1.00 | 13,298 | +6.32 | 1.58 | 1.56 | -481 | -98.2 | 2 | 2.04 / 2.47 / 1.42 |
| k 3 · stop +25 % · to the close | 2,103 | 1.31 | 17,485 | +8.31 | 1.86 | 1.84 | -446 | -145.6 | 28 | 2.66 / 3.17 / 1.64 |
| k 3 · stop +50 % · anchored | 1,221 | 1.13 | 11,956 | +9.79 | 1.92 | 1.90 | -1025 | -218.5 | 20 | 3.35 / 2.90 / 1.68 |
| k 3 · stop +50 % · no re-entry | 2,103 | 1.00 | 15,709 | +7.47 | 1.68 | 1.67 | -481 | -139.8 | 16 | 2.65 / 3.09 / 1.48 |
| k 3 · stop +50 % · to the close | 2,103 | 1.13 | 18,864 | +8.97 | 1.90 | 1.89 | -446 | -165.2 | 35 | 3.33 / 2.93 / 1.70 |
| k 6 · stop +10 % · anchored | 1,132 | 1.52 | 10,176 | +8.99 | 2.01 | 1.98 | -329 | -129.6 | 6 | 2.33 / 3.02 / 1.85 |
| k 6 · stop +10 % · no re-entry | 1,860 | 1.00 | 7,350 | +3.95 | 1.37 | 1.36 | -108 | -68.7 | 1 | 1.55 / 1.72 / 1.31 |
| k 6 · stop +10 % · to the close | 1,860 | 1.56 | 12,835 | +6.90 | 1.70 | 1.69 | -371 | -140.2 | 16 | 2.48 / 2.95 / 1.54 |
| k 6 · stop +25 % · anchored | 1,132 | 1.26 | 10,246 | +9.05 | 1.92 | 1.89 | -329 | -157.0 | 12 | 2.44 / 2.74 / 1.76 |
| k 6 · stop +25 % · no re-entry | 1,860 | 1.00 | 10,017 | +5.39 | 1.47 | 1.46 | -471 | -105.1 | 4 | 2.10 / 2.32 / 1.35 |
| k 6 · stop +25 % · to the close | 1,860 | 1.27 | 13,443 | +7.23 | 1.70 | 1.68 | -438 | -166.2 | 25 | 2.53 / 2.96 / 1.52 |
| k 6 · stop +50 % · anchored | 1,132 | 1.11 | 10,121 | +8.94 | 1.84 | 1.81 | -985 | -230.6 | 21 | 2.95 / 2.64 / 1.66 |
| k 6 · stop +50 % · no re-entry | 1,860 | 1.00 | 11,779 | +6.33 | 1.56 | 1.54 | -471 | -144.9 | 15 | 2.62 / 2.88 / 1.39 |
| k 6 · stop +50 % · to the close | 1,860 | 1.11 | 14,547 | +7.82 | 1.74 | 1.73 | -438 | -170.1 | 36 | 3.07 / 2.83 / 1.57 |
| k 9 · stop +10 % · anchored | 1,062 | 1.45 | 9,590 | +9.03 | 2.03 | 2.00 | -304 | -128.2 | 5 | 2.91 / 3.21 / 1.87 |
| k 9 · stop +10 % · no re-entry | 1,685 | 1.00 | 7,551 | +4.48 | 1.43 | 1.41 | -99 | -69.0 | 0 | 1.82 / 1.70 / 1.37 |
| k 9 · stop +10 % · to the close | 1,685 | 1.48 | 12,103 | +7.18 | 1.75 | 1.73 | -341 | -147.3 | 14 | 3.10 / 2.89 / 1.59 |
| k 9 · stop +25 % · anchored | 1,062 | 1.23 | 9,189 | +8.65 | 1.87 | 1.84 | -304 | -157.1 | 12 | 2.98 / 2.87 / 1.71 |
| k 9 · stop +25 % · no re-entry | 1,685 | 1.00 | 9,286 | +5.51 | 1.49 | 1.47 | -452 | -109.6 | 3 | 2.04 / 2.20 / 1.39 |
| k 9 · stop +25 % · to the close | 1,685 | 1.24 | 11,986 | +7.11 | 1.67 | 1.66 | -392 | -172.3 | 23 | 3.09 / 2.83 / 1.52 |
| k 9 · stop +50 % · anchored | 1,062 | 1.09 | 9,038 | +8.51 | 1.79 | 1.77 | -961 | -240.6 | 20 | 2.97 / 2.88 / 1.62 |
| k 9 · stop +50 % · no re-entry | 1,685 | 1.00 | 10,766 | +6.39 | 1.57 | 1.55 | -452 | -150.7 | 19 | 2.57 / 2.99 / 1.42 |
| k 9 · stop +50 % · to the close | 1,685 | 1.10 | 13,027 | +7.73 | 1.73 | 1.71 | -392 | -168.8 | 33 | 3.09 / 2.73 / 1.58 |

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` hi2.md — click to expand</summary>

**`data/news/ah_spikers/hi2.md`**

**§49n The session-high short: a tighter stop, a distance filter, re-entries (3,571 days; k 3 · continuity 90 % · halt 11 + 15:00)**

days · Σ % · PF · worst day (without POM 11-27, busted) · worst leg · CVaR 1 % · days < −100 % · legs a day · PF by era. Gross.

| stop · distance · re-entries | days | Σ % | PF | worst day (excl. POM) | worst leg | CVaR 1 % | < −100 % | legs | 2016–20 / 2021–23 / 2024–26 |
|---|---|---|---|---|---|---|---|---|---|
| high +10 % · any · 0 | 2,103 | 10,132 | 1.48 | -74 (-74) | -74 | -59.8 | 0 | 1.00 | 1.69 / 1.79 / 1.42 |
| high +10 % · any · 1 | 2,103 | 13,639 | 1.64 | -424 (-136) | -379 | -102.5 | 7 | 1.40 | 2.47 / 2.50 / 1.48 |
| high +10 % · any · 2 | 2,103 | 15,788 | 1.81 | -389 (-148) | -379 | -113.9 | 9 | 1.57 | 2.50 / 2.86 / 1.63 |
| high +10 % · any · 3 | 2,103 | 16,805 | 1.90 | -389 (-164) | -379 | -118.0 | 11 | 1.64 | 2.59 / 3.20 / 1.71 |
| | | | | | | | | | |
| high +10 % · ≤ 10 % · 0 | 1,406 | 6,483 | 1.55 | -31 (-31) | -31 | -25.7 | 0 | 1.00 | 2.03 / 1.66 / 1.49 |
| high +10 % · ≤ 10 % · 1 | 1,406 | 8,767 | 1.69 | -91 (-91) | -77 | -47.2 | 0 | 1.39 | 2.28 / 2.16 / 1.56 |
| high +10 % · ≤ 10 % · 2 | 1,406 | 10,085 | 1.86 | -91 (-91) | -77 | -63.0 | 0 | 1.55 | 2.51 / 2.32 / 1.72 |
| high +10 % · ≤ 10 % · 3 | 1,406 | 10,473 | 1.92 | -91 (-91) | -77 | -75.7 | 0 | 1.61 | 2.70 / 2.54 / 1.75 |
| | | | | | | | | | |
| high +10 % · ≤ 20 % · 0 | 1,905 | 9,391 | 1.53 | -45 (-45) | -45 | -34.9 | 0 | 1.00 | 1.92 / 1.77 / 1.46 |
| high +10 % · ≤ 20 % · 1 | 1,905 | 13,426 | 1.77 | -65 (-65) | -45 | -58.8 | 0 | 1.40 | 2.44 / 2.46 / 1.62 |
| high +10 % · ≤ 20 % · 2 | 1,905 | 14,877 | 1.90 | -114 (-114) | -77 | -79.2 | 1 | 1.58 | 2.48 / 2.74 / 1.73 |
| high +10 % · ≤ 20 % · 3 | 1,905 | 15,951 | 2.03 | -114 (-114) | -77 | -89.0 | 3 | 1.65 | 2.56 / 3.01 / 1.85 |
| | | | | | | | | | |
| high +10 % · ≤ 30 % · 0 | 2,037 | 10,158 | 1.52 | -48 (-48) | -48 | -42.7 | 0 | 1.00 | 1.77 / 1.83 / 1.45 |
| high +10 % · ≤ 30 % · 1 | 2,037 | 13,894 | 1.70 | -424 (-101) | -379 | -88.7 | 2 | 1.40 | 2.49 / 2.58 / 1.53 |
| high +10 % · ≤ 30 % · 2 | 2,037 | 15,749 | 1.85 | -424 (-135) | -379 | -106.1 | 5 | 1.58 | 2.53 / 2.92 / 1.67 |
| high +10 % · ≤ 30 % · 3 | 2,037 | 16,811 | 1.97 | -424 (-164) | -379 | -115.4 | 8 | 1.65 | 2.62 / 3.27 / 1.76 |
| | | | | | | | | | |
| high +10 % ∧ entry +15 % · any · 0 | 2,103 | 9,167 | 1.53 | -31 (-31) | -31 | -24.6 | 0 | 1.00 | 1.71 / 1.71 / 1.48 |
| high +10 % ∧ entry +15 % · any · 1 | 2,103 | 13,180 | 1.67 | -62 (-62) | -47 | -42.7 | 0 | 1.47 | 2.04 / 2.45 / 1.53 |
| high +10 % ∧ entry +15 % · any · 2 | 2,103 | 15,416 | 1.83 | -80 (-80) | -47 | -60.2 | 0 | 1.71 | 2.63 / 2.86 / 1.65 |
| high +10 % ∧ entry +15 % · any · 3 | 2,103 | 16,332 | 1.92 | -124 (-124) | -77 | -75.8 | 2 | 1.82 | 2.62 / 2.98 / 1.74 |
| | | | | | | | | | |
| high +10 % ∧ entry +15 % · ≤ 10 % · 0 | 1,406 | 5,826 | 1.52 | -31 (-31) | -31 | -23.0 | 0 | 1.00 | 1.97 / 1.70 / 1.44 |
| high +10 % ∧ entry +15 % · ≤ 10 % · 1 | 1,406 | 8,445 | 1.68 | -91 (-91) | -77 | -42.1 | 0 | 1.43 | 2.26 / 2.16 / 1.55 |
| high +10 % ∧ entry +15 % · ≤ 10 % · 2 | 1,406 | 9,841 | 1.85 | -91 (-91) | -77 | -57.1 | 0 | 1.61 | 2.46 / 2.38 / 1.71 |
| high +10 % ∧ entry +15 % · ≤ 10 % · 3 | 1,406 | 10,271 | 1.92 | -91 (-91) | -77 | -70.4 | 0 | 1.68 | 2.59 / 2.53 / 1.75 |
| | | | | | | | | | |
| high +10 % ∧ entry +15 % · ≤ 20 % · 0 | 1,905 | 8,605 | 1.55 | -31 (-31) | -31 | -24.7 | 0 | 1.00 | 1.86 / 1.75 / 1.49 |
| high +10 % ∧ entry +15 % · ≤ 20 % · 1 | 1,905 | 12,609 | 1.74 | -55 (-55) | -37 | -41.6 | 0 | 1.47 | 2.07 / 2.50 / 1.59 |
| high +10 % ∧ entry +15 % · ≤ 20 % · 2 | 1,905 | 15,027 | 1.95 | -107 (-107) | -77 | -61.3 | 1 | 1.70 | 2.61 / 2.95 / 1.77 |
| high +10 % ∧ entry +15 % · ≤ 20 % · 3 | 1,905 | 15,553 | 2.02 | -107 (-107) | -77 | -74.4 | 2 | 1.81 | 2.60 / 3.03 / 1.83 |
| | | | | | | | | | |
| high +10 % ∧ entry +15 % · ≤ 30 % · 0 | 2,037 | 9,155 | 1.55 | -31 (-31) | -31 | -24.6 | 0 | 1.00 | 1.80 / 1.76 / 1.49 |
| high +10 % ∧ entry +15 % · ≤ 30 % · 1 | 2,037 | 13,175 | 1.70 | -62 (-62) | -47 | -43.0 | 0 | 1.47 | 2.07 / 2.54 / 1.55 |
| high +10 % ∧ entry +15 % · ≤ 30 % · 2 | 2,037 | 15,474 | 1.88 | -107 (-107) | -77 | -62.9 | 1 | 1.71 | 2.69 / 2.93 / 1.69 |
| high +10 % ∧ entry +15 % · ≤ 30 % · 3 | 2,037 | 16,382 | 1.98 | -107 (-107) | -77 | -75.2 | 2 | 1.82 | 2.67 / 3.06 / 1.78 |
| | | | | | | | | | |
| high +10 % ∧ entry +25 % · any · 0 | 2,103 | 9,875 | 1.49 | -45 (-45) | -45 | -33.0 | 0 | 1.00 | 1.79 / 1.70 / 1.43 |
| high +10 % ∧ entry +25 % · any · 1 | 2,103 | 13,774 | 1.67 | -101 (-101) | -74 | -60.3 | 1 | 1.42 | 2.44 / 2.45 / 1.51 |
| high +10 % ∧ entry +25 % · any · 2 | 2,103 | 15,564 | 1.80 | -120 (-120) | -74 | -80.6 | 1 | 1.60 | 2.55 / 2.71 / 1.64 |
| high +10 % ∧ entry +25 % · any · 3 | 2,103 | 16,427 | 1.89 | -143 (-143) | -77 | -98.4 | 5 | 1.68 | 2.64 / 3.01 / 1.70 |
| | | | | | | | | | |
| high +10 % ∧ entry +25 % · ≤ 10 % · 0 | 1,406 | 6,483 | 1.55 | -31 (-31) | -31 | -25.7 | 0 | 1.00 | 2.03 / 1.66 / 1.49 |
| high +10 % ∧ entry +25 % · ≤ 10 % · 1 | 1,406 | 8,767 | 1.69 | -91 (-91) | -77 | -47.2 | 0 | 1.39 | 2.28 / 2.16 / 1.56 |
| high +10 % ∧ entry +25 % · ≤ 10 % · 2 | 1,406 | 10,085 | 1.86 | -91 (-91) | -77 | -63.0 | 0 | 1.55 | 2.51 / 2.32 / 1.72 |
| high +10 % ∧ entry +25 % · ≤ 10 % · 3 | 1,406 | 10,473 | 1.92 | -91 (-91) | -77 | -75.7 | 0 | 1.61 | 2.70 / 2.54 / 1.75 |
| | | | | | | | | | |
| high +10 % ∧ entry +25 % · ≤ 20 % · 0 | 1,905 | 9,054 | 1.51 | -45 (-45) | -45 | -32.3 | 0 | 1.00 | 1.93 / 1.72 / 1.44 |
| high +10 % ∧ entry +25 % · ≤ 20 % · 1 | 1,905 | 13,356 | 1.77 | -63 (-63) | -45 | -54.3 | 0 | 1.41 | 2.46 / 2.47 / 1.61 |
| high +10 % ∧ entry +25 % · ≤ 20 % · 2 | 1,905 | 14,781 | 1.90 | -114 (-114) | -77 | -76.5 | 1 | 1.59 | 2.50 / 2.75 / 1.73 |
| high +10 % ∧ entry +25 % · ≤ 20 % · 3 | 1,905 | 15,816 | 2.02 | -114 (-114) | -77 | -87.5 | 1 | 1.66 | 2.58 / 3.02 / 1.84 |
| | | | | | | | | | |
| high +10 % ∧ entry +25 % · ≤ 30 % · 0 | 2,037 | 9,761 | 1.50 | -45 (-45) | -45 | -32.8 | 0 | 1.00 | 1.84 / 1.74 / 1.44 |
| high +10 % ∧ entry +25 % · ≤ 30 % · 1 | 2,037 | 13,883 | 1.71 | -101 (-101) | -74 | -60.0 | 1 | 1.42 | 2.43 / 2.54 / 1.55 |
| high +10 % ∧ entry +25 % · ≤ 30 % · 2 | 2,037 | 15,650 | 1.86 | -120 (-120) | -77 | -81.9 | 2 | 1.60 | 2.53 / 2.77 / 1.68 |
| high +10 % ∧ entry +25 % · ≤ 30 % · 3 | 2,037 | 16,598 | 1.96 | -143 (-143) | -77 | -96.4 | 4 | 1.68 | 2.62 / 3.09 / 1.76 |
| | | | | | | | | | |

**§49o The continuity threshold (the past 3 minutes' seconds with a print), stop high +10 % ∧ entry +15 %**

| continuity · distance · re-entries | days | Σ % | PF | worst day (excl. POM) | worst leg | CVaR 1 % | < −100 % | legs | 2016–20 / 2021–23 / 2024–26 |
|---|---|---|---|---|---|---|---|---|---|
| ≥ 0 % · any · 1 | 3,571 | 14,476 | 1.45 | -62 (-62) | -47 | -41.8 | 0 | 1.52 | 1.41 / 1.77 / 1.37 |
| ≥ 60 % · any · 1 | 2,592 | 14,656 | 1.61 | -62 (-62) | -47 | -43.0 | 0 | 1.49 | 1.60 / 2.22 / 1.47 |
| ≥ 75 % · any · 1 | 2,399 | 14,037 | 1.63 | -62 (-62) | -47 | -43.3 | 0 | 1.48 | 1.57 / 2.29 / 1.50 |
| ≥ 90 % · any · 1 | 2,103 | 13,180 | 1.67 | -62 (-62) | -47 | -42.7 | 0 | 1.47 | 2.04 / 2.45 / 1.53 |
| | | | | | | | | | |
| ≥ 0 % · any · 2 | 3,571 | 16,958 | 1.54 | -80 (-80) | -47 | -58.4 | 0 | 1.77 | 1.53 / 1.97 / 1.42 |
| ≥ 60 % · any · 2 | 2,592 | 16,644 | 1.71 | -80 (-80) | -47 | -59.1 | 0 | 1.73 | 1.90 / 2.53 / 1.52 |
| ≥ 75 % · any · 2 | 2,399 | 15,896 | 1.73 | -80 (-80) | -47 | -59.8 | 0 | 1.72 | 1.97 / 2.51 / 1.57 |
| ≥ 90 % · any · 2 | 2,103 | 15,416 | 1.83 | -80 (-80) | -47 | -60.2 | 0 | 1.71 | 2.63 / 2.86 / 1.65 |
| | | | | | | | | | |
| ≥ 0 % · any · 3 | 3,571 | 18,251 | 1.59 | -124 (-124) | -77 | -76.3 | 3 | 1.90 | 1.67 / 2.07 / 1.46 |
| ≥ 60 % · any · 3 | 2,592 | 18,026 | 1.81 | -124 (-124) | -77 | -76.1 | 2 | 1.85 | 2.10 / 2.74 / 1.60 |
| ≥ 75 % · any · 3 | 2,399 | 17,353 | 1.85 | -124 (-124) | -77 | -75.4 | 2 | 1.84 | 2.19 / 2.84 / 1.65 |
| ≥ 90 % · any · 3 | 2,103 | 16,332 | 1.92 | -124 (-124) | -77 | -75.8 | 2 | 1.82 | 2.62 / 2.98 / 1.74 |
| | | | | | | | | | |
| ≥ 0 % · ≤ 20 % · 1 | 3,390 | 13,732 | 1.46 | -55 (-55) | -47 | -40.2 | 0 | 1.49 | 1.47 / 1.82 / 1.35 |
| ≥ 60 % · ≤ 20 % · 1 | 2,369 | 14,013 | 1.65 | -55 (-55) | -37 | -42.3 | 0 | 1.48 | 1.74 / 2.30 / 1.49 |
| ≥ 75 % · ≤ 20 % · 1 | 2,174 | 13,555 | 1.69 | -55 (-55) | -37 | -42.5 | 0 | 1.48 | 1.78 / 2.33 / 1.54 |
| ≥ 90 % · ≤ 20 % · 1 | 1,905 | 12,609 | 1.74 | -55 (-55) | -37 | -41.6 | 0 | 1.47 | 2.07 / 2.50 / 1.59 |
| | | | | | | | | | |
| ≥ 0 % · ≤ 20 % · 2 | 3,390 | 16,600 | 1.57 | -107 (-107) | -77 | -58.8 | 1 | 1.74 | 1.57 / 2.03 / 1.45 |
| ≥ 60 % · ≤ 20 % · 2 | 2,369 | 16,253 | 1.80 | -107 (-107) | -77 | -60.0 | 1 | 1.71 | 1.96 / 2.62 / 1.59 |
| ≥ 75 % · ≤ 20 % · 2 | 2,174 | 15,624 | 1.84 | -107 (-107) | -77 | -60.7 | 1 | 1.71 | 2.12 / 2.61 / 1.65 |
| ≥ 90 % · ≤ 20 % · 2 | 1,905 | 15,027 | 1.95 | -107 (-107) | -77 | -61.3 | 1 | 1.70 | 2.61 / 2.95 / 1.77 |
| | | | | | | | | | |
| ≥ 0 % · ≤ 20 % · 3 | 3,390 | 17,950 | 1.64 | -107 (-107) | -77 | -72.6 | 2 | 1.86 | 1.70 / 2.18 / 1.49 |
| ≥ 60 % · ≤ 20 % · 3 | 2,369 | 17,271 | 1.89 | -107 (-107) | -77 | -74.3 | 2 | 1.83 | 2.10 / 2.85 / 1.66 |
| ≥ 75 % · ≤ 20 % · 3 | 2,174 | 16,533 | 1.93 | -107 (-107) | -77 | -73.7 | 2 | 1.83 | 2.27 / 2.86 / 1.72 |
| ≥ 90 % · ≤ 20 % · 3 | 1,905 | 15,553 | 2.02 | -107 (-107) | -77 | -74.4 | 2 | 1.81 | 2.60 / 3.03 / 1.83 |
| | | | | | | | | | |

**§49o The QUIET system: only setups whose past 3 minutes printed in < X of their seconds (stop high +10 % ∧ entry +15 %), alone and beside the 90 % system**

| system · re-entries | days | Σ % | PF | worst day | worst leg | CVaR 1 % | < −100 % | 2016–20 / 2021–23 / 2024–26 |
|---|---|---|---|---|---|---|---|---|
| busy ≥ 90 % · 1 | 2,103 | 13,180 | 1.67 | -62 | -47 | -42.7 | 0 | 2.04 / 2.45 / 1.53 |
| quiet < 30 % · 1 | 1,375 | 371 | 1.04 | -55 | -47 | -38.1 | 0 | 1.33 / 0.98 / 0.87 |
| quiet < 60 % · 1 | 1,789 | 1,282 | 1.09 | -55 | -47 | -40.3 | 0 | 1.35 / 1.16 / 0.92 |
| quiet < 90 % · 1 | 2,384 | 2,864 | 1.14 | -55 | -47 | -39.5 | 0 | 1.37 / 1.44 / 0.90 |
| busy ≥ 90 % + quiet < 30 % (both, a day = their sum) · 1 | 3,058 | 13,551 | 1.50 | -104 | -47 | -60.6 | 1 | 1.61 / 1.87 / 1.40 |
| busy ≥ 90 % + quiet < 60 % (both, a day = their sum) · 1 | 3,304 | 14,463 | 1.49 | -104 | -47 | -64.4 | 1 | 1.63 / 1.82 / 1.38 |
| busy ≥ 90 % + quiet < 90 % (both, a day = their sum) · 1 | 3,571 | 16,044 | 1.48 | -79 | -47 | -67.4 | 0 | 1.66 / 1.99 / 1.32 |
| | | | | | | | | |
| busy ≥ 90 % · 2 | 2,103 | 15,416 | 1.83 | -80 | -47 | -60.2 | 0 | 2.63 / 2.86 / 1.65 |
| quiet < 30 % · 2 | 1,375 | 138 | 1.01 | -66 | -47 | -44.0 | 0 | 1.25 / 0.94 / 0.88 |
| quiet < 60 % · 2 | 1,789 | 1,294 | 1.09 | -66 | -47 | -49.8 | 0 | 1.33 / 1.13 / 0.93 |
| quiet < 90 % · 2 | 2,384 | 3,174 | 1.15 | -66 | -47 | -53.3 | 0 | 1.41 / 1.47 / 0.89 |
| busy ≥ 90 % + quiet < 30 % (both, a day = their sum) · 2 | 3,058 | 15,553 | 1.59 | -110 | -47 | -76.7 | 1 | 1.62 / 2.02 / 1.50 |
| busy ≥ 90 % + quiet < 60 % (both, a day = their sum) · 2 | 3,304 | 16,710 | 1.58 | -112 | -47 | -80.9 | 2 | 1.71 / 1.94 / 1.47 |
| busy ≥ 90 % + quiet < 90 % (both, a day = their sum) · 2 | 3,571 | 18,590 | 1.58 | -120 | -47 | -88.6 | 4 | 1.79 / 2.17 / 1.39 |
| | | | | | | | | |
| busy ≥ 90 % · 3 | 2,103 | 16,332 | 1.92 | -124 | -77 | -75.8 | 2 | 2.62 / 2.98 / 1.74 |
| quiet < 30 % · 3 | 1,375 | 425 | 1.04 | -91 | -68 | -53.5 | 0 | 1.27 / 1.01 / 0.89 |
| quiet < 60 % · 3 | 1,789 | 1,635 | 1.11 | -91 | -68 | -60.0 | 0 | 1.37 / 1.18 / 0.93 |
| quiet < 90 % · 3 | 2,384 | 3,384 | 1.16 | -82 | -47 | -63.3 | 0 | 1.45 / 1.47 / 0.90 |
| busy ≥ 90 % + quiet < 30 % (both, a day = their sum) · 3 | 3,058 | 16,757 | 1.66 | -133 | -77 | -88.8 | 5 | 1.65 / 2.13 / 1.57 |
| busy ≥ 90 % + quiet < 60 % (both, a day = their sum) · 3 | 3,304 | 17,967 | 1.65 | -133 | -77 | -92.1 | 8 | 1.75 / 2.04 / 1.54 |
| busy ≥ 90 % + quiet < 90 % (both, a day = their sum) · 3 | 3,571 | 19,716 | 1.63 | -128 | -77 | -98.3 | 14 | 1.84 / 2.20 / 1.45 |
| | | | | | | | | |

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` sf.md, sfmix.md, spikefader_reference_ah.md — click to expand</summary>

**`data/news/ah_spikers/sf.md`**

**§49p SpikeFader's entries on the real ≥ +50 % after-hours spikers' D+1 (3,571 days; the engine from 04:00)**

| book | days | trades | Σ % | PF | worst | CVaR 1 % |
|---|---|---|---|---|---|---|
| SpikeFader spec + its 9-min-low exit, mc = 1 (the reference book) | 278 | 336 | 824 | 1.57 | -115 | -84.0 |
| SpikeFader spec + OUR exits (capped stop, ≤ 2 re-entries, halt 11 + 15:00) | 278 | 464 | 1,087 | 1.42 | -47 | -41.8 |
| §49n session-high short on the SAME days | 260 | | -2,815 | 0.46 | -64 | -61.6 |
| §49n session-high short, all days | 2,103 | | 15,416 | 1.83 | -80 | -60.2 |

**SpikeFader spec + our exits, by the first entry's time**

| first entry | days | mean | PF | §49n on the same days: PF |
|---|---|---|---|---|
| 04–07 | 58 | +9.20 % | 1.87 | 0.53 |
| 07–09:30 | 91 | +0.38 % | 1.03 | 0.56 |
| 09:30–11 | 65 | +5.38 % | 1.67 | 0.29 |
| 11–13 | 41 | +4.55 % | 1.80 | 0.36 |
| 13–15:30 | 23 | -0.76 % | 0.89 | 0.68 |

---

**`data/news/ah_spikers/sfmix.md`**

**§49q The session-high short switched to SpikeFader's entries at the first SPEC signal (3,571 days)**

| book | days traded | Σ % | PF | worst day | CVaR 1 % | < −100 % | 2016–20 / 2021–23 / 2024–26 |
|---|---|---|---|---|---|---|---|
| §49n alone (k 3 · c 90 · capped · 2) | 2,103 | 15,416 | 1.83 | -80 | -60.2 | 0 | 2.63 / 2.86 / 1.65 |
| §49n → SpikeFader at its first signal | 2,121 | 14,498 | 1.76 | -80 | -58.8 | 0 | 2.15 / 2.58 / 1.61 |
|   … the SpikeFader days only: §49n alone | 260 | -2,815 | 0.46 | -64 | -61.6 | 0 | 1.08 / 0.69 / 0.33 |
|   … the SpikeFader days only: switched | 278 | -3,732 | 0.36 | -59 | -57.8 | 0 | 0.74 / 0.54 / 0.26 |

On the 278 SpikeFader days: the session-high legs BEFORE the first signal Σ -4,166 %, SpikeFader's legs after Σ 433 % (§49n alone there: -2,815 %). Worst leg overall -47 %.

---

**`data/news/ah_spikers/spikefader_reference_ah.md`**

**SpikeFader S47 reference from `data/news/ah_spikers/sf_trips/*.parquet` (SPEC with the s47 rewrites; returns SHORT-signed)**

| set | n | ticker-days | PF | net % | worst % |
|---|---|---|---|---|---|
| SPEC trips (no replay) | 8,458 | 278 | 1.794 | 28,264 | -114.6 |
| book (mc=1 per ticker-day) | 336 | 278 | 1.574 | 824 | -114.6 |
| book sized (roster v3.4) | 336 | | 1.673 | 604 | -57.4 |

| grade | weight | n | PF |
|---|---|---|---|
| A | 1.0 | 104 | 1.385 |
| B | 0.99 | 34 | 3.846 |
| X | 0.74 | 1 | inf |
| C | 0.75 | 13 | 2.456 |
| D | 0.48 | 150 | 1.543 |
| E | 0.19 | 34 | 0.729 |

| year | n | PF | net % |
|---|---|---|---|
| 2017 | 6 | 0.75 | -8 |
| 2018 | 1 | inf | +7 |
| 2019 | 5 | 1.51 | +5 |
| 2020 | 38 | 4.20 | +205 |
| 2021 | 55 | 1.22 | +56 |
| 2022 | 13 | 2.05 | +35 |
| 2023 | 39 | 1.08 | +17 |
| 2024 | 55 | 1.50 | +130 |
| 2025 | 65 | 1.59 | +141 |
| 2026 | 59 | 1.74 | +235 |

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` aside.md — click to expand</summary>

**`data/news/ah_spikers/aside.md`**

**§49r The session-high short (§49n) leg by leg: stand aside on SpikeFader's persistence, and the distance from the 04:00 price**

3,589 legs on 2,103 days (the §49n book: 2,103 days, Σ 15,416, PF 1.83 — reproduced: Σ 15,416).

**Stand aside: no new entry from the first moment the rule holds (FLAT: also cover the open leg then)**

| rule | days with the rule | days traded | Σ % | PF | worst day | CVaR 1 % | PF 2016–20 / 2021–23 / 2024–26 |
|---|---|---|---|---|---|---|---|
| none (§49n) | 2,103 | 15,416 | 1.83 | -80 | -60.2 | 2.63 / 2.86 / 1.65 |
| any new 20-min high (the engine gates) · 2,399 days · stand aside | 1,651 | 9,567 | 1.68 | -80 | -47.0 | 1.87 / 2.62 / 1.58 |
| any new 20-min high (the engine gates) · FLAT | 1,651 | 4,243 | 1.53 | -80 | -43.4 | 2.20 / 2.44 / 1.44 |
| k300 ≥ 20 · k600 ≥ 45 · 1,489 days · stand aside | 1,842 | 11,021 | 1.68 | -80 | -55.7 | 2.78 / 2.79 / 1.55 |
| k300 ≥ 20 · k600 ≥ 45 · FLAT | 1,842 | 8,677 | 1.65 | -80 | -54.5 | 2.88 / 2.92 / 1.51 |
| k300 ≥ 40 · 1,486 days · stand aside | 1,829 | 11,312 | 1.72 | -80 | -56.1 | 1.90 / 2.83 / 1.60 |
| k300 ≥ 40 · FLAT | 1,829 | 9,066 | 1.69 | -80 | -54.6 | 2.23 / 2.87 / 1.57 |
| k600 ≥ 90 · 496 days · stand aside | 2,040 | 13,287 | 1.73 | -80 | -59.4 | 2.27 / 2.63 / 1.59 |
| k600 ≥ 90 · FLAT | 2,040 | 13,002 | 1.74 | -80 | -59.3 | 2.40 / 2.73 / 1.58 |
| k300 ≥ 40 · k600 ≥ 90 · k180 ≥ 15 (the spec's counters) · 427 days · stand aside | 2,046 | 13,370 | 1.73 | -80 | -59.4 | 2.25 / 2.63 / 1.59 |
| k300 ≥ 40 · k600 ≥ 90 · k180 ≥ 15 (the spec's counters) · FLAT | 2,046 | 13,037 | 1.73 | -80 | -59.4 | 2.31 / 2.74 / 1.57 |
| the counters · slope 20 min ≥ 30 bp/min · 423 days · stand aside | 2,046 | 13,370 | 1.73 | -80 | -59.4 | 2.25 / 2.63 / 1.59 |
| the counters · slope 20 min ≥ 30 bp/min · FLAT | 2,046 | 13,088 | 1.73 | -80 | -59.4 | 2.31 / 2.74 / 1.58 |
| slope 20 min ≥ 30 bp/min · slope 5 min ≥ 0 · 2,153 days · stand aside | 1,705 | 9,806 | 1.67 | -80 | -49.0 | 2.38 / 2.62 / 1.57 |
| slope 20 min ≥ 30 bp/min · slope 5 min ≥ 0 · FLAT | 1,705 | 5,472 | 1.53 | -80 | -44.7 | 2.64 / 2.36 / 1.44 |
| the full SpikeFader SPEC (§49p) · 278 days · stand aside | 2,064 | 14,065 | 1.77 | -80 | -59.5 | 2.39 / 2.75 / 1.61 |
| the full SpikeFader SPEC (§49p) · FLAT | 2,064 | 14,131 | 1.79 | -80 | -59.5 | 2.47 / 2.82 / 1.63 |

**Sizing: each leg by its entry's distance above the 04:00 price**

| entry vs 04:00 | legs | mean | PF | worst leg | 2016–20 / 2021–23 / 2024–26 | 1st legs: n · PF | re-entries: n · PF |
|---|---|---|---|---|---|---|---|
| < −25 % | 1 | -15.37 % | 0.00 | -15 | inf (0) / 0.00 (1) / inf (0) | 1 · 0.00 | 0 · inf |
| −25–0 % | 816 | +2.48 % | 1.30 | -29 | 1.43 (3) / 1.90 (47) / 1.27 (766) | 760 · 1.34 | 56 · 0.76 |
| 0–25 % | 1,533 | +4.00 % | 1.50 | -47 | 1.41 (60) / 2.20 (248) / 1.39 (1225) | 936 · 1.55 | 597 · 1.41 |
| 25–50 % | 664 | +4.93 % | 1.58 | -36 | 2.08 (61) / 1.62 (135) / 1.52 (468) | 246 · 1.67 | 418 · 1.53 |
| 50–100 % | 429 | +6.46 % | 1.71 | -37 | 1.48 (61) / 1.81 (94) / 1.73 (274) | 128 · 1.78 | 301 · 1.68 |
| ≥ 100 % | 146 | +8.45 % | 1.94 | -23 | 5.46 (19) / 3.33 (28) / 1.40 (99) | 32 · 3.01 | 114 · 1.69 |

**A sizing rule: weight = PF − 1 of the leg's distance bin (in-sample; ⚠ fitted on this book) vs equal**

- equal: Σ 15,416, PF 1.83, worst day -80, CVaR -60.2
- by the distance bin: Σ 17,004, PF 1.91, worst day -107, CVaR -86.3

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` persist3.md — click to expand</summary>

**`data/news/ah_spikers/persist3.md`**

**§49s SpikeFader's persistence features anchored at each session high**

§49n reproduced: 3,589 legs, Σ 15,416. The features at the high (median · p75 · p90): k300 27 · 57 · 86; k600 22 · 63 · 98.2; k180 26 · 51 · 78; sl1200 0.000143 · 0.000222 · 0.000336; sl300 0.000448 · 0.00071 · 0.00109

**§49n's legs split by the feature at their high (mean % · PF · legs; PF by era)**

| feature | bin | legs | mean | PF | 2016–20 / 2021–23 / 2024–26 |
|---|---|---|---|---|---|
| k300 | [0.0, 10.0) | 1,444 | +4.94 % | 1.60 | 3.88 / 1.69 / 1.57 |
| k300 | [10.0, 20.0) | 179 | +4.00 % | 1.46 | 6.13 / 1.92 / 1.28 |
| k300 | [20.0, 40.0) | 532 | +3.80 % | 1.49 | 2.06 / 2.64 / 1.29 |
| k300 | [40.0, 1000000000.0) | 1,434 | +3.86 % | 1.45 | 1.63 / 2.01 / 1.29 |
| k600 | [0.0, 20.0) | 1,759 | +5.27 % | 1.64 | 4.24 / 1.94 / 1.59 |
| k600 | [20.0, 45.0) | 532 | +2.91 % | 1.35 | 2.17 / 3.39 / 1.07 |
| k600 | [45.0, 90.0) | 841 | +2.43 % | 1.28 | 1.48 / 1.84 / 1.12 |
| k600 | [90.0, 1000000000.0) | 457 | +5.57 % | 1.70 | 2.02 / 1.61 / 1.69 |
| k180 | [0.0, 5.0) | 1,222 | +4.76 % | 1.58 | 1.81 / 1.69 / 1.56 |
| k180 | [5.0, 15.0) | 202 | +7.43 % | 1.98 | 9.04 / 1.23 / 2.01 |
| k180 | [15.0, 1000000000.0) | 2,165 | +3.74 % | 1.44 | 1.72 / 2.17 / 1.27 |
| sl1200 | [-1.0, 0.0) | 49 | +2.74 % | 1.38 | 8.45 / 2.28 / 0.80 |
| sl1200 | [0.0, 2e-05) | 54 | +0.25 % | 1.03 | 2.99 / 0.87 / 0.97 |
| sl1200 | [2e-05, 5e-05) | 123 | +2.76 % | 1.40 | 1.42 / 2.93 / 1.17 |
| sl1200 | [5e-05, 0.0001) | 350 | +3.75 % | 1.48 | 1.71 / 2.30 / 1.28 |
| sl1200 | [0.0001, 1.0) | 1,183 | +3.77 % | 1.44 | 1.80 / 1.76 / 1.31 |
| sl300 | [-1.0, 0.0) | 22 | -5.95 % | 0.46 | 1.64 / 0.00 / 0.54 |
| sl300 | [0.0, 0.0001) | 96 | +2.83 % | 1.37 | 2.28 / 1.36 / 1.21 |
| sl300 | [0.0001, 0.0003) | 517 | +3.84 % | 1.54 | 1.33 / 2.43 / 1.34 |
| sl300 | [0.0003, 1.0) | 1,611 | +4.05 % | 1.46 | 2.01 / 2.14 / 1.29 |

**The system taking ONLY the setups that meet the condition (a day = the sum of its legs)**

| entry condition at the high | days | legs | Σ % | PF | worst day | CVaR 1 % | 2016–20 / 2021–23 / 2024–26 |
|---|---|---|---|---|---|---|---|
| all (§49n) | 2,103 | 3,589 | 15,416 | 1.83 | -80 | -60.2 | 2.63 / 2.86 / 1.65 |
| k180 ≥ 15 | 1,488 | 2,531 | 9,181 | 1.68 | -108 | -64.4 | 2.23 / 3.00 / 1.43 |
| k300 < 20 | 1,609 | 1,888 | 9,702 | 1.74 | -69 | -50.2 | 3.51 / 2.03 / 1.68 |
| sl1200 < 5e-5 | 1,812 | 2,314 | 10,766 | 1.70 | -80 | -51.9 | 2.13 / 2.44 / 1.60 |
| k600 < 20 or ≥ 90 (skip the middle) | 1,818 | 2,465 | 13,176 | 1.89 | -80 | -53.5 | 2.41 / 2.21 / 1.83 |
| k300 ≥ 40 | 1,155 | 1,809 | 6,724 | 1.65 | -108 | -59.7 | 1.87 / 2.50 / 1.45 |
| k300 ≥ 20 | 1,383 | 2,350 | 8,116 | 1.65 | -108 | -62.1 | 2.21 / 2.79 / 1.41 |
| sl1200 ≥ 5e-5 (30 bp/min) | 1,186 | 1,989 | 7,296 | 1.69 | -191 | -70.1 | 2.37 / 2.35 / 1.50 |
| sl300 ≥ 0 · sl1200 ≥ 5e-5 | 1,177 | 1,968 | 7,234 | 1.69 | -191 | -70.1 | 2.34 / 2.39 / 1.49 |
| k600 20–90 (the middle only) | 1,173 | 1,819 | 4,912 | 1.45 | -108 | -61.9 | 1.83 / 2.60 / 1.24 |
| k600 ≥ 90 | 489 | 669 | 3,438 | 1.87 | -58 | -51.6 | 2.26 / 1.79 / 1.85 |
| k300 ≥ 40 · k600 ≥ 90 · k180 ≥ 15 | 419 | 534 | 3,003 | 1.90 | -58 | -50.6 | 2.15 / 1.84 / 1.89 |

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` k.md — click to expand</summary>

**`data/news/ah_spikers/k.md`**

**§49t Entry timing for the session-high short (3,571 days)**

| entry | days | legs | Σ % | PF | w/o top 3 | worst day | CVaR 1 % | < −100 % | 2016–20 / 2021–23 / 2024–26 |
|---|---|---|---|---|---|---|---|---|---|
| straight 1 min after the high (continuity 90 % over the 1 min) | 2,320 | 4,158 | 15,601 | 1.71 | 1.70 | -79 | -59.3 | 0 | 1.52 / 2.23 / 1.62 |
| straight 1.5 min after the high (continuity 90 % over the 1.5 min) | 2,255 | 4,004 | 14,780 | 1.69 | 1.68 | -66 | -56.8 | 0 | 1.66 / 2.26 / 1.59 |
| straight 2 min after the high (continuity 90 % over the 2 min) | 2,205 | 3,828 | 14,626 | 1.71 | 1.70 | -70 | -56.7 | 0 | 1.84 / 2.58 / 1.57 |
| straight 2.5 min after the high (continuity 90 % over the 2.5 min) | 2,150 | 3,710 | 14,609 | 1.75 | 1.74 | -70 | -58.1 | 0 | 1.96 / 2.52 / 1.62 |
| straight 3 min after the high (continuity 90 % over the 3 min) | 2,103 | 3,589 | 15,416 | 1.83 | 1.82 | -80 | -60.2 | 0 | 2.63 / 2.86 / 1.65 |
| 2 min, then a new 3-minute low (no continuity) | 3,571 | 6,148 | 15,159 | 1.46 | 1.46 | -107 | -58.6 | 1 | 1.54 / 1.94 / 1.33 |
| 2 min, then a new 3-minute low (continuity 90 % over 3 min) | 1,921 | 3,238 | 12,009 | 1.68 | 1.67 | -109 | -60.5 | 1 | 2.30 / 2.50 / 1.53 |

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` tight.md, tight2.md — click to expand</summary>

**`data/news/ah_spikers/tight.md`**

**§49u Tighter stops with more re-entries (3,571 days; k 3 · continuity 90 % · halt 11 + 15:00)**

days · legs · Σ % gross · PF · worst day · worst leg · CVaR 1 % · net at −0.3 % a leg: Σ · PF · PF by era (gross)

| stop (high + a ∧ entry + q) · re-entries | days | legs | Σ % | PF | worst day | worst leg | CVaR 1 % | net Σ · PF | 2016–20 / 2021–23 / 2024–26 |
|---|---|---|---|---|---|---|---|---|---|
| ⭐ §49n: high +10 % ∧ entry +15 % · 2 | 2,103 | 3,589 | 15,416 | 1.83 | -80 | -47 | -60.2 | 14,339 · 1.76 | 2.63 / 2.86 / 1.65 |
| high +5 % ∧ entry +5 % · 2 | 2,103 | 4,057 | 10,695 | 1.75 | -42 | -32 | -26.2 | 9,477 · 1.63 | 2.90 / 2.03 / 1.64 |
| high +5 % ∧ entry +5 % · 3 | 2,103 | 4,563 | 11,851 | 1.82 | -48 | -32 | -33.0 | 10,482 · 1.68 | 2.88 / 2.42 / 1.66 |
| high +5 % ∧ entry +5 % · 5 | 2,103 | 5,100 | 13,051 | 1.92 | -59 | -32 | -44.1 | 11,521 · 1.76 | 2.72 / 2.57 / 1.77 |
| high +5 % ∧ entry +5 % · 8 | 2,103 | 5,337 | 14,058 | 2.04 | -72 | -32 | -55.6 | 12,457 · 1.87 | 2.80 / 2.87 / 1.88 |
| | | | | | | | | | |
| high +5 % ∧ entry +7.5 % · 2 | 2,103 | 3,984 | 12,234 | 1.73 | -49 | -32 | -34.9 | 11,039 · 1.64 | 2.71 / 2.32 / 1.59 |
| high +5 % ∧ entry +7.5 % · 3 | 2,103 | 4,423 | 13,287 | 1.80 | -57 | -32 | -42.9 | 11,960 · 1.69 | 2.46 / 2.83 / 1.62 |
| high +5 % ∧ entry +7.5 % · 5 | 2,103 | 4,855 | 14,807 | 1.95 | -211 | -99 | -65.1 | 13,351 · 1.81 | 2.48 / 3.11 / 1.76 |
| high +5 % ∧ entry +7.5 % · 8 | 2,103 | 5,002 | 15,544 | 2.04 | -211 | -99 | -80.9 | 14,044 · 1.89 | 2.69 / 3.38 / 1.83 |
| | | | | | | | | | |
| high +5 % ∧ entry +10 % · 2 | 2,103 | 3,888 | 13,235 | 1.74 | -54 | -32 | -42.7 | 12,069 · 1.65 | 2.60 / 2.58 / 1.57 |
| high +5 % ∧ entry +10 % · 3 | 2,103 | 4,275 | 14,547 | 1.84 | -60 | -32 | -52.6 | 13,264 · 1.74 | 2.36 / 2.80 / 1.67 |
| high +5 % ∧ entry +10 % · 5 | 2,103 | 4,612 | 15,793 | 1.97 | -217 | -99 | -79.2 | 14,410 · 1.85 | 2.58 / 3.14 / 1.78 |
| high +5 % ∧ entry +10 % · 8 | 2,103 | 4,710 | 16,597 | 2.07 | -217 | -99 | -86.5 | 15,184 · 1.93 | 2.67 / 3.27 / 1.87 |
| | | | | | | | | | |
| high +5 % ∧ entry +15 % · 2 | 2,103 | 3,762 | 14,248 | 1.75 | -80 | -47 | -56.9 | 13,119 · 1.67 | 2.58 / 2.53 / 1.59 |
| high +5 % ∧ entry +15 % · 3 | 2,103 | 4,095 | 15,765 | 1.88 | -103 | -47 | -68.7 | 14,536 · 1.78 | 2.48 / 3.04 / 1.69 |
| high +5 % ∧ entry +15 % · 5 | 2,103 | 4,353 | 17,072 | 2.02 | -235 | -99 | -91.0 | 15,766 · 1.90 | 2.64 / 3.15 / 1.83 |
| high +5 % ∧ entry +15 % · 8 | 2,103 | 4,418 | 17,540 | 2.08 | -235 | -99 | -92.4 | 16,215 · 1.95 | 2.74 / 3.30 / 1.88 |
| | | | | | | | | | |
| high +10 % ∧ entry +5 % · 2 | 2,103 | 4,057 | 10,693 | 1.75 | -42 | -32 | -26.2 | 9,476 · 1.63 | 2.90 / 2.03 / 1.64 |
| high +10 % ∧ entry +5 % · 3 | 2,103 | 4,563 | 11,850 | 1.81 | -48 | -32 | -33.0 | 10,481 · 1.68 | 2.88 / 2.42 / 1.66 |
| high +10 % ∧ entry +5 % · 5 | 2,103 | 5,100 | 13,048 | 1.92 | -59 | -32 | -44.1 | 11,518 · 1.76 | 2.72 / 2.56 / 1.77 |
| high +10 % ∧ entry +5 % · 8 | 2,103 | 5,337 | 14,055 | 2.04 | -72 | -32 | -55.6 | 12,454 · 1.87 | 2.80 / 2.87 / 1.88 |
| | | | | | | | | | |
| high +10 % ∧ entry +7.5 % · 2 | 2,103 | 3,977 | 12,236 | 1.73 | -49 | -32 | -35.0 | 11,042 · 1.64 | 2.69 / 2.37 / 1.58 |
| high +10 % ∧ entry +7.5 % · 3 | 2,103 | 4,411 | 13,384 | 1.81 | -57 | -32 | -43.1 | 12,061 · 1.70 | 2.43 / 2.90 / 1.63 |
| high +10 % ∧ entry +7.5 % · 5 | 2,103 | 4,831 | 14,920 | 1.96 | -211 | -99 | -65.1 | 13,470 · 1.83 | 2.58 / 3.14 / 1.77 |
| high +10 % ∧ entry +7.5 % · 8 | 2,103 | 4,970 | 15,560 | 2.04 | -211 | -99 | -81.9 | 14,069 · 1.89 | 2.69 / 3.33 / 1.84 |
| | | | | | | | | | |
| high +10 % ∧ entry +10 % · 2 | 2,103 | 3,846 | 13,275 | 1.74 | -54 | -32 | -43.1 | 12,121 · 1.65 | 2.42 / 2.76 / 1.56 |
| high +10 % ∧ entry +10 % · 3 | 2,103 | 4,207 | 14,521 | 1.84 | -60 | -32 | -53.4 | 13,259 · 1.74 | 2.36 / 2.96 / 1.65 |
| high +10 % ∧ entry +10 % · 5 | 2,103 | 4,506 | 15,780 | 1.97 | -217 | -99 | -80.0 | 14,428 · 1.85 | 2.47 / 3.22 / 1.77 |
| high +10 % ∧ entry +10 % · 8 | 2,103 | 4,592 | 16,540 | 2.06 | -217 | -99 | -88.7 | 15,162 · 1.93 | 2.56 / 3.35 / 1.86 |
| | | | | | | | | | |
| high +10 % ∧ entry +15 % · 2 | 2,103 | 3,589 | 15,416 | 1.83 | -80 | -47 | -60.2 | 14,339 · 1.76 | 2.63 / 2.86 / 1.65 |
| high +10 % ∧ entry +15 % · 3 | 2,103 | 3,830 | 16,332 | 1.92 | -124 | -77 | -75.8 | 15,183 · 1.83 | 2.62 / 2.98 / 1.74 |
| high +10 % ∧ entry +15 % · 5 | 2,103 | 3,984 | 17,463 | 2.05 | -223 | -99 | -101.1 | 16,268 · 1.95 | 2.82 / 3.16 / 1.86 |
| high +10 % ∧ entry +15 % · 8 | 2,103 | 4,014 | 17,679 | 2.08 | -223 | -99 | -98.6 | 16,474 · 1.97 | 2.82 / 3.23 / 1.88 |
| | | | | | | | | | |

---

**`data/news/ah_spikers/tight2.md`**

**§49u (2) The stop at the high, more re-entries (without POM / BIYA, the busted days)**

| stop · re-entries | set | legs (per day) | Σ % | PF | worst day | worst leg | CVaR 1 % | win days | net PF 0.3 / 1 % a leg | 2016–20 / 2021–23 / 2024–26 |
|---|---|---|---|---|---|---|---|---|---|---|
| high ∧ entry +5 % · 8 | all ≥ +50 % spikes | 5,704 (2.71) | 13,664 | 2.01 | -65 | -32 | -52.2 | 51% | 1.82 / 1.47 | 2.88 / 2.64 / 1.87 |
| high ∧ entry +5 % · 8 | ≥ $1 at 04:00 | 3,663 (2.65) | 9,215 | 2.07 | -65 | -24 | -52.3 | 51% | 1.88 / 1.51 | 2.42 / 2.78 / 1.92 |
| high ∧ entry +5 % · 10 | all ≥ +50 % spikes | 5,775 (2.75) | 13,750 | 2.03 | -77 | -32 | -57.4 | 51% | 1.83 / 1.47 | 2.83 / 2.62 / 1.89 |
| high ∧ entry +5 % · 10 | ≥ $1 at 04:00 | 3,710 (2.68) | 9,295 | 2.09 | -77 | -24 | -57.4 | 51% | 1.89 / 1.52 | 2.37 / 2.76 / 1.95 |
| high ∧ entry +5 % · 12 | all ≥ +50 % spikes | 5,802 (2.76) | 13,989 | 2.06 | -72 | -32 | -54.3 | 51% | 1.86 / 1.49 | 2.83 / 2.65 / 1.93 |
| high ∧ entry +5 % · 12 | ≥ $1 at 04:00 | 3,730 (2.70) | 9,401 | 2.12 | -72 | -24 | -55.8 | 51% | 1.91 / 1.53 | 2.37 / 2.80 / 1.97 |
| high ∧ entry +5 % · 15 | all ≥ +50 % spikes | 5,813 (2.77) | 14,042 | 2.07 | -70 | -32 | -53.7 | 51% | 1.87 / 1.49 | 2.83 / 2.65 / 1.94 |
| high ∧ entry +5 % · 15 | ≥ $1 at 04:00 | 3,741 (2.70) | 9,454 | 2.13 | -70 | -24 | -54.8 | 51% | 1.92 / 1.54 | 2.37 / 2.80 / 1.99 |
| high +5 % ∧ entry +5 % · 8 | all ≥ +50 % spikes | 5,331 (2.54) | 14,103 | 2.05 | -72 | -32 | -55.6 | 52% | 1.87 / 1.53 | 2.80 / 2.87 / 1.89 |
| high +5 % ∧ entry +5 % · 8 | ≥ $1 at 04:00 | 3,393 (2.45) | 9,424 | 2.10 | -65 | -24 | -55.4 | 52% | 1.92 / 1.57 | 2.36 / 2.86 / 1.95 |
| high +5 % ∧ entry +5 % · 10 | all ≥ +50 % spikes | 5,373 (2.56) | 14,225 | 2.07 | -81 | -32 | -58.9 | 52% | 1.89 / 1.54 | 2.80 / 2.90 / 1.90 |
| high +5 % ∧ entry +5 % · 10 | ≥ $1 at 04:00 | 3,419 (2.47) | 9,490 | 2.12 | -81 | -24 | -60.0 | 52% | 1.93 / 1.58 | 2.36 / 2.90 / 1.96 |
| high +5 % ∧ entry +5 % · 12 | all ≥ +50 % spikes | 5,386 (2.56) | 14,334 | 2.09 | -77 | -32 | -55.8 | 52% | 1.90 / 1.55 | 2.80 / 2.90 / 1.92 |
| high +5 % ∧ entry +5 % · 12 | ≥ $1 at 04:00 | 3,431 (2.48) | 9,552 | 2.13 | -77 | -24 | -56.5 | 52% | 1.95 / 1.59 | 2.36 / 2.90 / 1.98 |
| high +5 % ∧ entry +5 % · 15 | all ≥ +50 % spikes | 5,388 (2.56) | 14,355 | 2.09 | -75 | -32 | -54.9 | 52% | 1.90 / 1.55 | 2.80 / 2.90 / 1.93 |
| high +5 % ∧ entry +5 % · 15 | ≥ $1 at 04:00 | 3,433 (2.48) | 9,573 | 2.14 | -75 | -24 | -55.0 | 52% | 1.95 / 1.59 | 2.36 / 2.90 / 1.99 |

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` zlegs.md, zstop.md — click to expand</summary>

**`data/news/ah_spikers/zlegs.md`**

**§49v (2) The z 3 sd · 8 stop leg by leg (5,304 legs; 2 busted days out)**

sd (VW, ln price, 3 min): median 0.0236 (p90 0.0522, p99 0.1084); the stop over the entry: median 7.3 %, p90 16.9 %, p99 38.4 %; corr(sd, the drop from the high) -0.89

**Legs by the stop over the entry (3 sd)**

| bin | legs | mean | PF | stopped | worst leg | the stopped legs' mean |
|---|---|---|---|---|---|---|
| 0–5 % | 1,458 | +2.02 % | 1.62 | 79% | -17 | -4.1 % |
| 5–10 % | 2,149 | +2.76 % | 1.49 | 69% | -32 | -8.1 % |
| 10–15 % | 966 | +4.43 % | 1.58 | 57% | -27 | -13.2 % |
| 15–20 % | 382 | +8.01 % | 1.96 | 45% | -31 | -18.4 % |
| 20–30 % | 246 | +5.33 % | 1.46 | 45% | -47 | -25.2 % |
| ≥ 30 % | 103 | +3.93 % | 1.28 | 35% | -65 | -39.3 % |

**Legs by the entry vs the high**

| bin | legs | mean | PF | stopped | worst leg | the stopped legs' mean |
|---|---|---|---|---|---|---|
| < -30 % | 37 | +8.52 % | 1.63 | 30% | -65 | -44.6 % |
| -30 … -20 % | 191 | +2.72 % | 1.22 | 45% | -45 | -27.0 % |
| -20 … -10 % | 1,290 | +4.94 % | 1.62 | 54% | -47 | -14.6 % |
| -10 … -5 % | 1,964 | +3.44 % | 1.59 | 67% | -23 | -8.6 % |
| -5 … 0 % | 1,804 | +2.13 % | 1.54 | 77% | -25 | -5.1 % |
| ≥ 0 % | 18 | +6.53 % | 3.27 | 61% | -8 | -4.7 % |

**The stop capped / the wide setups skipped (a day = the sum of its legs; ≤ 8 re-entries)**

| variant | legs | Σ % | PF | worst day | worst leg | CVaR 1 % | net PF 0.3 / 1 % | ≥ $1: Σ · PF |
|---|---|---|---|---|---|---|---|---|
| z 3 sd | 5,304 | 17,934 | 2.15 | -108 | -65 | -85.4 | 1.99 / 1.68 | 12,852 · 2.37 |
| z 3 sd ∧ entry +10 % | 5,377 | 16,270 | 2.08 | -94 | -32 | -70.8 | 1.92 / 1.60 | 10,965 · 2.17 |
| z 3 sd ∧ entry +15 % | 5,337 | 17,309 | 2.12 | -108 | -47 | -78.4 | 1.96 / 1.65 | 12,204 · 2.30 |
| z 3 sd ∧ entry +20 % | 5,318 | 17,694 | 2.14 | -108 | -47 | -81.4 | 1.98 / 1.67 | 12,538 · 2.34 |
| z 3 sd ∧ entry +25 % | 5,311 | 17,669 | 2.13 | -108 | -47 | -83.1 | 1.97 / 1.66 | 12,609 · 2.34 |
| z 3 sd, skip if the stop > 20 % | 4,981 | 16,319 | 2.19 | -108 | -32 | -78.3 | 2.02 / 1.68 | 11,253 · 2.35 |
| z 3 sd, skip if the stop > 30 % | 5,212 | 17,533 | 2.18 | -108 | -47 | -82.5 | 2.02 / 1.69 | 12,194 · 2.37 |
| z 4 sd ∧ entry +15 % | 4,941 | 17,512 | 2.10 | -121 | -47 | -87.3 | 1.96 / 1.67 | 12,071 · 2.24 |
| z 4 sd ∧ entry +20 % | 4,869 | 17,779 | 2.10 | -116 | -47 | -91.2 | 1.97 / 1.69 | 12,228 · 2.24 |

---

**`data/news/ah_spikers/zstop.md`**

**§49v A z-score stop on the session-high short (POM 11-27 and BIYA 10-07 excluded (the bust scan not done))**

The stop = the entry × exp(k · sd), sd = the VW s.d. of ln price over the 3 minutes since the high. Median stop distance (2 re-entries): k 1: 2.9 % (p10 1.4, p90 6.1), k 2: 5.8 % (p10 2.8, p90 12.5), k 3: 8.8 % (p10 4.3, p90 19.6), k 4: 12.3 % (p10 5.9, p90 27.3)

| stop · re-entries | legs (per day) | Σ % | PF | worst day | worst leg | CVaR 1 % | win days | net PF 0.3 / 1 % a leg | ≥ $1: Σ · PF | 2016–20 / 2021–23 / 2024–26 |
|---|---|---|---|---|---|---|---|---|---|---|
| §49n: high +10 % ∧ entry +15 % · 2 | 3,586 (1.71) | 15,463 | 1.84 | -80 | -47 | -60.2 | 66% | 1.76 / 1.59 | 10,523 · 1.91 | 2.63 / 2.86 / 1.66 |
| high +5 % ∧ entry +5 % · 8 (§49u) | 5,331 (2.54) | 14,103 | 2.05 | -72 | -32 | -55.6 | 52% | 1.87 / 1.53 | 9,424 · 2.10 | 2.80 / 2.87 / 1.89 |
| | | | | | | | | | | |
| z 1 sd · 2 | 4,134 (1.97) | 8,252 | 1.75 | -42 | -32 | -27.9 | 31% | 1.59 / 1.29 | 5,510 · 1.77 | 2.43 / 2.18 / 1.64 |
| z 1 sd · 5 | 5,348 (2.54) | 10,151 | 1.85 | -57 | -39 | -35.0 | 38% | 1.65 / 1.31 | 6,797 · 1.89 | 2.50 / 2.36 / 1.73 |
| z 1 sd · 8 | 5,699 (2.71) | 10,700 | 1.90 | -57 | -39 | -38.5 | 40% | 1.69 / 1.32 | 6,995 · 1.92 | 2.48 / 2.48 / 1.78 |
| | | | | | | | | | | |
| z 2 sd · 2 | 4,107 (1.95) | 11,730 | 1.74 | -71 | -47 | -51.6 | 49% | 1.63 / 1.41 | 8,195 · 1.82 | 2.36 / 2.33 / 1.61 |
| z 2 sd · 5 | 5,274 (2.51) | 14,001 | 1.88 | -493 | -453 | -80.6 | 56% | 1.73 / 1.46 | 9,359 · 1.92 | 2.50 / 2.85 / 1.71 |
| z 2 sd · 8 | 5,601 (2.66) | 14,845 | 1.97 | -493 | -453 | -84.2 | 57% | 1.81 / 1.49 | 9,839 · 2.00 | 2.64 / 3.20 / 1.78 |
| | | | | | | | | | | |
| z 2 sd ∧ high +5 % · 2 | 4,109 (1.95) | 11,691 | 1.73 | -71 | -47 | -51.6 | 49% | 1.63 / 1.41 | 8,144 · 1.81 | 2.36 / 2.30 / 1.62 |
| z 2 sd ∧ high +5 % · 5 | 5,277 (2.51) | 14,018 | 1.88 | -493 | -453 | -80.5 | 56% | 1.74 / 1.46 | 9,363 · 1.92 | 2.50 / 2.86 / 1.72 |
| z 2 sd ∧ high +5 % · 8 | 5,604 (2.67) | 14,861 | 1.97 | -493 | -453 | -84.2 | 57% | 1.81 / 1.50 | 9,842 · 2.00 | 2.64 / 3.22 / 1.78 |
| | | | | | | | | | | |
| z 3 sd · 2 | 4,023 (1.91) | 13,607 | 1.74 | -100 | -65 | -67.6 | 59% | 1.65 / 1.47 | 10,086 · 1.90 | 2.97 / 2.32 / 1.60 |
| z 3 sd · 5 | 5,050 (2.40) | 16,903 | 2.02 | -250 | -180 | -89.3 | 64% | 1.88 / 1.61 | 12,047 · 2.19 | 3.08 / 3.10 / 1.83 |
| z 3 sd · 8 | 5,309 (2.53) | 17,684 | 2.12 | -250 | -180 | -93.6 | 64% | 1.96 / 1.65 | 12,602 · 2.31 | 3.17 / 3.38 / 1.90 |
| | | | | | | | | | | |
| z 3 sd ∧ high +5 % · 2 | 4,036 (1.92) | 13,487 | 1.74 | -100 | -65 | -67.4 | 59% | 1.65 / 1.46 | 9,975 · 1.89 | 2.98 / 2.25 / 1.60 |
| z 3 sd ∧ high +5 % · 5 | 5,073 (2.41) | 16,851 | 2.02 | -250 | -180 | -88.8 | 64% | 1.88 / 1.61 | 11,981 · 2.18 | 3.09 / 3.05 / 1.83 |
| z 3 sd ∧ high +5 % · 8 | 5,333 (2.54) | 17,655 | 2.12 | -250 | -180 | -93.2 | 64% | 1.96 / 1.65 | 12,554 · 2.30 | 3.19 / 3.33 / 1.91 |
| | | | | | | | | | | |
| z 4 sd · 2 | 3,855 (1.83) | 14,943 | 1.80 | -117 | -89 | -84.7 | 64% | 1.72 / 1.54 | 10,609 · 1.92 | 2.74 / 2.48 / 1.65 |
| z 4 sd · 5 | 4,621 (2.20) | 17,746 | 2.07 | -167 | -89 | -88.9 | 66% | 1.94 / 1.69 | 12,088 · 2.16 | 2.92 / 3.27 / 1.87 |
| z 4 sd · 8 | 4,779 (2.27) | 18,335 | 2.14 | -118 | -89 | -95.1 | 66% | 2.00 / 1.72 | 12,628 · 2.28 | 3.03 / 3.39 / 1.94 |
| | | | | | | | | | | |

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` pause.md — click to expand</summary>

**`data/news/ah_spikers/pause.md`**

**§49w Pausing the stop on a blast-through (z 3 sd ∧ entry +20 % · 8; 3,571 days)**

| pause | busted days | days | Σ % | PF | worst day | worst leg | CVaR 1 % | BIYA / POM / AMC | 2016–20 / 2021–23 / 2024–26 |
|---|---|---|---|---|---|---|---|---|---|
| none (§49v) | in | 2,103 | 17,373 | 2.09 | -235 | -99 | -89.8 | -235 / -86 / -17 | 3.05 / 3.42 / 1.88 |
| none (§49v) | out | 2,095 | 17,737 | 2.15 | -108 | -47 | -82.0 |  | 3.05 / 3.46 / 1.93 |
| stop through +30 % → wait 1 min | in | 2,103 | 17,382 | 2.10 | -207 | -77 | -89.7 | -207 / -86 / -17 | 3.05 / 3.42 / 1.88 |
| stop through +30 % → wait 1 min | out | 2,095 | 17,718 | 2.14 | -108 | -73 | -83.3 |  | 3.05 / 3.46 / 1.93 |
| stop through +30 % → wait 2 min | in | 2,103 | 17,384 | 2.10 | -207 | -77 | -89.7 | -207 / -86 / -17 | 3.05 / 3.42 / 1.88 |
| stop through +30 % → wait 2 min | out | 2,095 | 17,720 | 2.14 | -108 | -73 | -83.3 |  | 3.05 / 3.46 / 1.93 |
| stop through +30 % → wait 3 min | in | 2,103 | 17,504 | 2.11 | -108 | -77 | -84.4 | -90 / -86 / -17 | 3.05 / 3.42 / 1.90 |
| stop through +30 % → wait 3 min | out | 2,095 | 17,723 | 2.14 | -108 | -73 | -83.3 |  | 3.05 / 3.46 / 1.93 |
| stop through +30 % → wait 5 min | in | 2,103 | 17,112 | 2.06 | -511 | -375 | -103.5 | -511 / -86 / -17 | 3.05 / 3.42 / 1.85 |
| stop through +30 % → wait 5 min | out | 2,095 | 17,751 | 2.15 | -108 | -73 | -83.3 |  | 3.05 / 3.46 / 1.94 |
| stop through +50 % → wait 1 min | in | 2,103 | 17,401 | 2.10 | -207 | -77 | -88.5 | -207 / -86 / -17 | 3.05 / 3.42 / 1.89 |
| stop through +50 % → wait 1 min | out | 2,095 | 17,737 | 2.15 | -108 | -47 | -82.0 |  | 3.05 / 3.46 / 1.93 |
| stop through +50 % → wait 2 min | in | 2,103 | 17,401 | 2.10 | -207 | -77 | -88.5 | -207 / -86 / -17 | 3.05 / 3.42 / 1.89 |
| stop through +50 % → wait 2 min | out | 2,095 | 17,737 | 2.15 | -108 | -47 | -82.0 |  | 3.05 / 3.46 / 1.93 |
| stop through +50 % → wait 3 min | in | 2,103 | 17,518 | 2.11 | -108 | -77 | -83.2 | -90 / -86 / -17 | 3.05 / 3.42 / 1.90 |
| stop through +50 % → wait 3 min | out | 2,095 | 17,737 | 2.15 | -108 | -47 | -82.0 |  | 3.05 / 3.46 / 1.93 |
| stop through +50 % → wait 5 min | in | 2,103 | 17,097 | 2.06 | -511 | -375 | -102.3 | -511 / -86 / -17 | 3.05 / 3.42 / 1.84 |
| stop through +50 % → wait 5 min | out | 2,095 | 17,737 | 2.15 | -108 | -47 | -82.0 |  | 3.05 / 3.46 / 1.93 |
| stop through +75 % → wait 1 min | in | 2,103 | 17,373 | 2.09 | -235 | -99 | -89.8 | -235 / -86 / -17 | 3.05 / 3.42 / 1.88 |
| stop through +75 % → wait 1 min | out | 2,095 | 17,737 | 2.15 | -108 | -47 | -82.0 |  | 3.05 / 3.46 / 1.93 |
| stop through +75 % → wait 2 min | in | 2,103 | 17,373 | 2.09 | -235 | -99 | -89.8 | -235 / -86 / -17 | 3.05 / 3.42 / 1.88 |
| stop through +75 % → wait 2 min | out | 2,095 | 17,737 | 2.15 | -108 | -47 | -82.0 |  | 3.05 / 3.46 / 1.93 |
| stop through +75 % → wait 3 min | in | 2,103 | 17,373 | 2.09 | -235 | -99 | -89.8 | -235 / -86 / -17 | 3.05 / 3.42 / 1.88 |
| stop through +75 % → wait 3 min | out | 2,095 | 17,737 | 2.15 | -108 | -47 | -82.0 |  | 3.05 / 3.46 / 1.93 |
| stop through +75 % → wait 5 min | in | 2,103 | 17,373 | 2.09 | -235 | -99 | -89.8 | -235 / -86 / -17 | 3.05 / 3.42 / 1.88 |
| stop through +75 % → wait 5 min | out | 2,095 | 17,737 | 2.15 | -108 | -47 | -82.0 |  | 3.05 / 3.46 / 1.93 |

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` hold.md — click to expand</summary>

**`data/news/ah_spikers/hold.md`**

**§49x The stop must HOLD H seconds over its level before it covers (z 3 sd ∧ entry +20 % · 8; 3,571 days)**

| hold | busted days IN: Σ · PF · worst day | BIYA / POM / AMC | OUT: Σ · PF · worst day · worst leg · CVaR 1 % | net PF 0.3 / 1 % (OUT) | ≥ $1 (OUT): Σ · PF | 2016–20 / 2021–23 / 2024–26 (OUT) |
|---|---|---|---|---|---|---|
| none (§49v) | 17,373 · 2.09 · -235 | -235 / -86 / -17 | 17,737 · 2.15 · -108 · -47 · -82.0 | 1.99 / 1.67 | 12,609 · 2.36 | 3.05 / 3.46 / 1.93 |
| every trigger holds 10 s | 16,733 · 1.99 · -962 | -962 / -84 / -22 | 17,841 · 2.13 · -123 · -57 · -90.5 | 1.98 / 1.69 | 12,659 · 2.33 | 3.80 / 3.37 / 1.90 |
| every trigger holds 30 s | 16,842 · 1.98 · -578 | -348 / -578 / -20 | 17,826 · 2.10 · -225 · -168 · -100.1 | 1.97 / 1.70 | 12,408 · 2.25 | 3.63 / 3.42 / 1.87 |
| every trigger holds 60 s | 17,573 · 2.04 · -159 | -20 / -75 / -26 | 17,718 · 2.06 · -159 · -78 · -106.1 | 1.94 / 1.69 | 12,364 · 2.21 | 3.12 / 3.42 / 1.84 |
| every trigger holds 120 s | 17,594 · 2.00 · -184 | -108 / -86 / -33 | 17,844 · 2.03 · -184 · -77 · -116.9 | 1.93 / 1.70 | 12,592 · 2.20 | 2.94 / 3.60 / 1.80 |
| triggers ≥ +30 % hold 10 s | 17,243 · 2.08 · -363 | -363 / -86 / -17 | 17,735 · 2.15 · -108 · -57 · -82.5 | 1.99 / 1.67 | 12,609 · 2.36 | 3.05 / 3.46 / 1.93 |
| triggers ≥ +30 % hold 30 s | 17,369 · 2.09 · -224 | -224 / -86 / -17 | 17,722 · 2.14 · -108 · -73 · -83.3 | 1.98 / 1.67 | 12,609 · 2.36 | 3.05 / 3.46 / 1.93 |
| triggers ≥ +30 % hold 60 s | 17,365 · 2.09 · -224 | -224 / -86 / -17 | 17,718 · 2.14 · -108 · -73 · -83.3 | 1.98 / 1.67 | 12,609 · 2.36 | 3.05 / 3.46 / 1.93 |
| triggers ≥ +30 % hold 120 s | 17,367 · 2.09 · -224 | -224 / -86 / -17 | 17,720 · 2.14 · -108 · -73 · -83.3 | 1.98 / 1.67 | 12,609 · 2.36 | 3.05 / 3.46 / 1.93 |
| triggers ≥ +50 % hold 10 s | 17,518 · 2.11 · -108 | -90 / -86 / -17 | 17,737 · 2.15 · -108 · -47 · -82.0 | 1.99 / 1.67 | 12,609 · 2.36 | 3.05 / 3.46 / 1.93 |
| triggers ≥ +50 % hold 30 s | 17,518 · 2.11 · -108 | -90 / -86 / -17 | 17,737 · 2.15 · -108 · -47 · -82.0 | 1.99 / 1.67 | 12,609 · 2.36 | 3.05 / 3.46 / 1.93 |
| triggers ≥ +50 % hold 60 s | 17,518 · 2.11 · -108 | -90 / -86 / -17 | 17,737 · 2.15 · -108 · -47 · -82.0 | 1.99 / 1.67 | 12,609 · 2.36 | 3.05 / 3.46 / 1.93 |
| triggers ≥ +50 % hold 120 s | 17,518 · 2.11 · -108 | -90 / -86 / -17 | 17,737 · 2.15 · -108 · -47 · -82.0 | 1.99 / 1.67 | 12,609 · 2.36 | 3.05 / 3.46 / 1.93 |

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` median.md — click to expand</summary>

**`data/news/ah_spikers/median.md`**

**§49y A median stop (z 3 sd ∧ entry +20 % · 8; 3,571 days)**

| stop on | IN: Σ · PF · worst day | BIYA / POM / AMC | OUT: Σ · PF · worst day · worst leg · CVaR 1 % | net PF 0.3 / 1 % (OUT) | ≥ $1 (OUT): Σ · PF | 2016–20 / 2021–23 / 2024–26 (OUT) |
|---|---|---|---|---|---|---|
| the 1 s VWAP (§49v) | 17,373 · 2.09 · -235 | -235 / -86 / -17 | 17,737 · 2.15 · -108 · -47 · -82.0 | 1.99 / 1.67 | 12,609 · 2.36 | 3.05 / 3.46 / 1.93 |
| §49x: + blast-throughs ≥ +50 % hold 10 s | 17,518 · 2.11 · -108 | -90 / -86 / -17 | 17,737 · 2.15 · -108 · -47 · -82.0 | 1.99 / 1.67 | 12,609 · 2.36 | 3.05 / 3.46 / 1.93 |
| the 10 s rolling median | 17,596 · 2.10 · -500 | -500 / -83 / -21 | 18,222 · 2.19 · -114 · -52 · -85.6 | 2.03 / 1.72 | 13,273 · 2.47 | 3.41 / 3.39 / 1.97 |
| the 15 s rolling median | 17,458 · 2.08 · -467 | -467 / -81 / -23 | 18,054 · 2.16 · -112 · -47 · -86.5 | 2.01 / 1.70 | 12,996 · 2.41 | 3.41 / 3.32 / 1.95 |
| the 30 s rolling median | 16,858 · 2.00 · -745 | -745 / -92 / -22 | 17,756 · 2.12 · -124 · -61 · -93.0 | 1.97 / 1.68 | 12,816 · 2.36 | 3.62 / 3.15 / 1.91 |
| the 60 s rolling median | 16,664 · 1.96 · -576 | -447 / -576 / -16 | 17,729 · 2.10 · -226 · -168 · -100.6 | 1.96 / 1.68 | 12,377 · 2.26 | 3.54 / 3.28 / 1.88 |

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` median2.md — click to expand</summary>

**`data/news/ah_spikers/median2.md`**

**§49z A long median with a tighter stop (3,571 days; ≤ 8 re-entries)**

| stop on · level | IN: Σ · PF · worst day | BIYA / POM / AMC | OUT: legs · Σ · PF · worst day · worst leg · CVaR 1 % | net PF 0.3 / 1 % (OUT) | ≥ $1 (OUT): Σ · PF | 2016–20 / 2021–23 / 2024–26 (OUT) |
|---|---|---|---|---|---|---|
| the 1 s VWAP · z 3 sd ∧ entry +20 % (§49v) | 17,373 · 2.09 · -235 | -235 / -86 / -17 | 5,294 · 17,737 · 2.15 · -108 · -47 · -82.0 | 1.99 / 1.67 | 12,609 · 2.36 | 3.05 / 3.46 / 1.93 |
| 120 s median · z 1 sd ∧ entry +10 % | 12,337 · 1.93 · -152 | -50 / -78 / -6 | 5,413 · 12,510 · 1.96 · -152 · -78 · -70.4 | 1.77 / 1.43 | 8,425 · 2.06 | 2.90 / 3.26 / 1.74 |
| 120 s median · z 1 sd ∧ entry +20 % | 12,733 · 1.97 · -152 | -47 / -67 / -6 | 5,412 · 12,892 · 1.99 · -152 · -78 · -70.3 | 1.81 / 1.46 | 8,821 · 2.11 | 2.90 / 3.30 / 1.78 |
| 120 s median · z 1.5 sd ∧ entry +10 % | 14,099 · 1.93 · -233 | -233 / -91 / -8 | 5,268 · 14,413 · 1.98 · -145 · -85 · -79.8 | 1.82 / 1.51 | 9,714 · 2.08 | 2.80 / 3.26 / 1.77 |
| 120 s median · z 1.5 sd ∧ entry +20 % | 14,788 · 1.98 · -230 | -230 / -89 / -8 | 5,262 · 15,097 · 2.02 · -155 · -85 · -82.2 | 1.86 / 1.55 | 10,424 · 2.16 | 2.83 / 3.27 / 1.82 |
| 120 s median · z 2 sd ∧ entry +10 % | 15,210 · 1.95 · -221 | -221 / -91 / -14 | 5,113 · 15,540 · 2.00 · -141 · -78 · -88.0 | 1.85 / 1.56 | 10,972 · 2.17 | 3.15 / 3.11 / 1.80 |
| 120 s median · z 2 sd ∧ entry +20 % | 15,677 · 1.96 · -225 | -225 / -92 / -11 | 5,101 · 16,008 · 2.00 · -161 · -77 · -92.7 | 1.86 / 1.58 | 11,544 · 2.22 | 3.34 / 3.10 / 1.80 |
| 120 s median · z 3 sd ∧ entry +10 % | 16,320 · 2.00 · -224 | -224 / -82 / -15 | 4,745 · 16,658 · 2.05 · -140 · -87 · -94.4 | 1.91 / 1.64 | 11,389 · 2.18 | 2.98 / 3.13 / 1.86 |
| 120 s median · z 3 sd ∧ entry +20 % | 17,024 · 2.01 · -245 | -245 / -80 / -19 | 4,641 · 17,389 · 2.05 · -158 · -78 · -100.9 | 1.92 / 1.67 | 12,156 · 2.22 | 3.21 / 3.23 / 1.84 |
| 90 s median · z 2 sd ∧ entry +10 % | 15,687 · 2.00 · -256 | -256 / -75 / -13 | 5,186 · 16,033 · 2.05 · -144 · -96 · -85.7 | 1.90 / 1.59 | 11,409 · 2.24 | 3.37 / 3.17 / 1.85 |
| 180 s median · z 2 sd ∧ entry +10 % | 14,713 · 1.93 · -160 | -160 / -69 / -10 | 4,996 · 14,955 · 1.96 · -133 · -74 · -91.5 | 1.82 / 1.54 | 10,666 · 2.14 | 2.82 / 2.83 / 1.80 |
| 90 s median · z 1.5 sd ∧ entry +10 % | 14,722 · 1.99 · -156 | -47 / -79 / -6 | 5,335 · 14,841 · 2.01 · -156 · -97 · -75.5 | 1.85 / 1.53 | 10,268 · 2.14 | 2.96 / 3.34 / 1.80 |
| 180 s median · z 1.5 sd ∧ entry +10 % | 13,403 · 1.92 · -155 | -155 / -67 / -6 | 5,185 · 13,645 · 1.96 · -106 · -74 · -80.5 | 1.80 / 1.49 | 8,964 · 2.02 | 2.70 / 3.16 / 1.76 |

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` first.md — click to expand</summary>

**`data/news/ah_spikers/first.md`**

**§49aa The first session-high setup, held without a stop, vs the 04:00 short (3,563 days, busted out)**

continuity ≥ 90 %: a setup on 2,095 days; the entry median 04:05 ET (04:00–05:00 75%), its price vs the 04:00 entry: median +5.1 %

no continuity filter: a setup on 3,563 days; the entry median 04:03 ET (04:00–05:00 98%), its price vs the 04:00 entry: median -0.8 %

| entry · exit | days | Σ % | mean | PF | w/o top 3 | worst | CVaR 1 % | < −100 % | win | 2016–20 / 2021–23 / 2024–26 |
|---|---|---|---|---|---|---|---|---|---|---|
| 04:00 short · the close (all days) | 3,563 | 23,976 | +6.73 | 1.74 | 1.74 | -952 | -242.9 | 60 | 72% | 1.64 / 1.79 / 1.75 |
| first setup, continuity 90 % · the close | 2,095 | 22,781 | +10.87 | 2.26 | 2.25 | -769 | -239.1 | 33 | 75% | 3.04 / 2.45 / 2.18 |
|   04:00 short on the same days · the close | 2,095 | 2,614 | +1.25 | 1.09 | 1.08 | -952 | -304.9 | 58 | 64% | 0.27 / 0.71 / 1.33 |
| first setup, no filter · the close | 3,563 | 27,072 | +7.60 | 1.90 | 1.89 | -841 | -233.9 | 57 | 73% | 1.95 / 2.21 / 1.80 |
|   04:00 short on the same days · the close | 3,563 | 23,976 | +6.73 | 1.74 | 1.74 | -952 | -242.9 | 60 | 72% | 1.64 / 1.79 / 1.75 |
| | | | | | | | | | | |
| 04:00 short · halt 11 + 15:00 (all days) | 3,563 | 24,589 | +6.90 | 1.80 | 1.79 | -385 | -189.5 | 62 | 72% | 1.51 / 2.05 / 1.79 |
| first setup, continuity 90 % · halt 11 + 15:00 | 2,095 | 22,945 | +10.95 | 2.38 | 2.36 | -398 | -174.1 | 31 | 75% | 2.84 / 3.48 / 2.19 |
|   04:00 short on the same days · halt 11 + 15:00 | 2,095 | 2,685 | +1.28 | 1.10 | 1.09 | -385 | -218.7 | 60 | 64% | 0.24 / 0.76 / 1.34 |
| first setup, no filter · halt 11 + 15:00 | 3,563 | 27,652 | +7.76 | 1.96 | 1.95 | -398 | -185.2 | 54 | 72% | 1.81 / 2.52 / 1.84 |
|   04:00 short on the same days · halt 11 + 15:00 | 3,563 | 24,589 | +6.90 | 1.80 | 1.79 | -385 | -189.5 | 62 | 72% | 1.51 / 2.05 / 1.79 |
| | | | | | | | | | | |

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` under.md — click to expand</summary>

**`data/news/ah_spikers/under.md`**

**§49ab An underwater-time stop on the session-high short (3,571 days; ≤ 8 re-entries)**

| stop · exit | IN: Σ · PF · worst day | BIYA / POM / AMC | OUT: legs · Σ · PF · worst day · worst leg · CVaR 1 % · < −100 % | net PF 0.3 / 1 % (OUT) | ≥ $1 (OUT): Σ · PF | 2016–20 / 2021–23 / 2024–26 (OUT) |
|---|---|---|---|---|---|---|
| z 3 sd ∧ entry +20 % (§49v) · halt 11 + 15:00 | 17,373 · 2.09 · -235 | -235 / -86 / -17 | 5,294 · 17,737 · 2.15 · -108 · -47 · -82.0 · 2 | 1.99 / 1.67 | 12,609 · 2.36 | 3.05 / 3.46 / 1.93 |
| no stop · halt 11 + 15:00 | 22,831 · 2.36 · -398 | -13 / -22 / -42 | 2,095 · 22,945 · 2.38 · -398 · -398 · -174.1 · 31 | 2.33 / 2.21 | 15,210 · 2.43 | 2.84 / 3.48 / 2.19 |
| no stop · the close | 22,666 · 2.24 · -769 | -21 / -21 / -55 | 2,095 · 22,781 · 2.26 · -769 · -769 · -239.1 · 33 | 2.22 / 2.11 | 16,186 · 2.50 | 3.04 / 2.45 / 2.18 |
| 600 s underwater · halt 11 + 15:00 | 13,296 · 1.78 · -148 | 6 / -33 / -10 | 3,661 · 13,343 · 1.79 · -148 · -117 · -106.4 · 14 | 1.70 / 1.51 | 9,335 · 1.90 | 2.12 / 2.23 / 1.69 |
| 600 s underwater · the close | 12,787 · 1.71 · -148 | 1 / -33 / -18 | 3,697 · 12,842 · 1.72 · -148 · -117 · -109.4 · 17 | 1.63 / 1.46 | 9,472 · 1.88 | 2.18 / 2.11 / 1.62 |
| 1800 s underwater · halt 11 + 15:00 | 15,340 · 1.84 · -233 | 2 / 6 / -45 | 2,839 · 15,381 · 1.84 · -233 · -260 · -125.4 · 18 | 1.78 / 1.64 | 9,511 · 1.80 | 2.45 / 2.06 / 1.77 |
| 1800 s underwater · the close | 15,405 · 1.82 · -214 | -4 / 7 / -45 | 2,853 · 15,451 · 1.82 · -214 · -260 · -125.0 · 18 | 1.76 / 1.63 | 9,996 · 1.83 | 2.48 / 2.03 / 1.75 |
| 3600 s underwater · halt 11 + 15:00 | 15,837 · 1.82 · -335 | -15 / -1 / -34 | 2,531 · 15,994 · 1.83 · -335 · -362 · -141.2 · 23 | 1.78 / 1.66 | 9,645 · 1.75 | 2.34 / 2.35 / 1.72 |
| 3600 s underwater · the close | 16,023 · 1.81 · -316 | -20 / -1 / -40 | 2,541 · 16,162 · 1.82 · -316 · -362 · -143.1 · 24 | 1.77 / 1.66 | 10,121 · 1.77 | 2.44 / 2.26 / 1.70 |

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` capcover.md — click to expand</summary>

**`data/news/ah_spikers/capcover.md`**

**§49ac The capped cover (z 3 sd ∧ entry +20 % · 8; cap = stop × (1 + c × 2^(min since the trigger / 20)); 3,571 days)**

| cover | busted days | days | Σ % | PF | worst day | worst leg | CVaR 1 % | BIYA / POM / AMC | 2016–20 / 2021–23 / 2024–26 |
|---|---|---|---|---|---|---|---|---|---|
| uncapped (§49v) | in | 2,103 | 17,373 | 2.09 | -235 | -99 | -89.8 | -235 / -86 / -17 | 3.05 / 3.42 / 1.88 |
| uncapped (§49v) | out | 2,095 | 17,737 | 2.15 | -108 | -47 | -82.0 |  | 3.05 / 3.46 / 1.93 |
| cap c = 20 % | in | 2,103 | 17,538 | 2.12 | -108 | -44 | -82.6 | -78 / -86 / -17 | 3.05 / 3.42 / 1.90 |
| cap c = 20 % | out | 2,095 | 17,745 | 2.15 | -108 | -44 | -81.9 |  | 3.05 / 3.46 / 1.93 |
| cap c = 40 % | in | 2,103 | 17,504 | 2.11 | -108 | -53 | -83.8 | -104 / -86 / -17 | 3.05 / 3.42 / 1.90 |
| cap c = 40 % | out | 2,095 | 17,737 | 2.15 | -108 | -47 | -82.0 |  | 3.05 / 3.46 / 1.93 |
| cap c = 80 % | in | 2,103 | 17,373 | 2.09 | -235 | -99 | -89.8 | -235 / -86 / -17 | 3.05 / 3.42 / 1.88 |
| cap c = 80 % | out | 2,095 | 17,737 | 2.15 | -108 | -47 | -82.0 |  | 3.05 / 3.46 / 1.93 |

**The bust days leg by leg**

**BIYA 2026-10-07, uncapped: -235 % over 6 legs**
```
  in 04:03:04 @ 1.899, stop 2.154 → stop, out 04:12:27 @ 2.159 = -14 %
  in 04:17:00 @ 2.085, stop 2.502 → stop, out 04:20:46 @ 2.482 = -19 %
  in 04:50:57 @ 2.705, stop 2.969 → stop, out 04:54:39 @ 2.975 = -10 %
  in 04:57:54 @ 2.665, stop 3.058 → stop, out 05:38:51 @ 3.089 = -16 %
  in 05:41:52 @ 2.884, stop 3.085 → stop, out 08:20:48 @ 5.107 = -77 %
  in 08:24:01 @ 3.450, stop 4.140 → stop, out 11:00:51 @ 6.876 = -99 %
```
**BIYA 2026-10-07, c = 20 %: -78 % over 6 legs**
```
  in 04:03:04 @ 1.899, stop 2.154 → stop @04:12:26, capped, out 04:12:27 @ 2.159 = -14 %
  in 04:17:00 @ 2.085, stop 2.502 → stop @04:20:45, capped, out 04:20:46 @ 2.482 = -19 %
  in 04:50:57 @ 2.705, stop 2.969 → stop @04:54:38, capped, out 04:54:39 @ 2.975 = -10 %
  in 04:57:54 @ 2.665, stop 3.058 → stop @05:38:50, capped, out 05:38:51 @ 3.089 = -16 %
  in 05:41:52 @ 2.884, stop 3.085 → stop @08:20:47, capped, out 08:23:58 @ 3.659 = -27 %
  in 08:24:01 @ 3.450, stop 4.140 → stop @11:00:50, capped, out 11:01:02 @ 3.179 = +8 %
```
**BIYA 2026-10-07, c = 40 %: -104 % over 6 legs**
```
  in 04:03:04 @ 1.899, stop 2.154 → stop @04:12:26, capped, out 04:12:27 @ 2.159 = -14 %
  in 04:17:00 @ 2.085, stop 2.502 → stop @04:20:45, capped, out 04:20:46 @ 2.482 = -19 %
  in 04:50:57 @ 2.705, stop 2.969 → stop @04:54:38, capped, out 04:54:39 @ 2.975 = -10 %
  in 04:57:54 @ 2.665, stop 3.058 → stop @05:38:50, capped, out 05:38:51 @ 3.089 = -16 %
  in 05:41:52 @ 2.884, stop 3.085 → stop @08:20:47, capped, out 08:23:37 @ 4.425 = -53 %
  in 08:24:01 @ 3.450, stop 4.140 → stop @11:00:50, capped, out 11:01:02 @ 3.179 = +8 %
```
**BIYA 2026-10-07, c = 80 %: -235 % over 6 legs**
```
  in 04:03:04 @ 1.899, stop 2.154 → stop @04:12:26, capped, out 04:12:27 @ 2.159 = -14 %
  in 04:17:00 @ 2.085, stop 2.502 → stop @04:20:45, capped, out 04:20:46 @ 2.482 = -19 %
  in 04:50:57 @ 2.705, stop 2.969 → stop @04:54:38, capped, out 04:54:39 @ 2.975 = -10 %
  in 04:57:54 @ 2.665, stop 3.058 → stop @05:38:50, capped, out 05:38:51 @ 3.089 = -16 %
  in 05:41:52 @ 2.884, stop 3.085 → stop @08:20:47, capped, out 08:20:48 @ 5.107 = -77 %
  in 08:24:01 @ 3.450, stop 4.140 → stop @11:00:50, capped, out 11:00:51 @ 6.876 = -99 %
```
**POM 2026-11-27, uncapped: -86 % over 5 legs**
```
  in 04:04:08 @ 2.392, stop 2.870 → stop, out 04:17:51 @ 2.875 = -20 %
  in 04:35:07 @ 3.045, stop 3.183 → stop, out 04:57:27 @ 3.273 = -7 %
  in 05:00:57 @ 3.136, stop 3.320 → stop, out 05:49:07 @ 3.352 = -7 %
  in 05:52:26 @ 2.903, stop 3.412 → stop, out 07:02:27 @ 3.554 = -22 %
  in 07:05:47 @ 4.478, stop 5.374 → stop, out 07:10:00 @ 5.784 = -29 %
```
**POM 2026-11-27, c = 20 %: -86 % over 5 legs**
```
  in 04:04:08 @ 2.392, stop 2.870 → stop @04:17:50, capped, out 04:17:51 @ 2.875 = -20 %
  in 04:35:07 @ 3.045, stop 3.183 → stop @04:57:26, capped, out 04:57:27 @ 3.273 = -7 %
  in 05:00:57 @ 3.136, stop 3.320 → stop @05:49:06, capped, out 05:49:07 @ 3.352 = -7 %
  in 05:52:26 @ 2.903, stop 3.412 → stop @07:02:26, capped, out 07:02:27 @ 3.554 = -22 %
  in 07:05:47 @ 4.478, stop 5.374 → stop @07:09:59, capped, out 07:10:00 @ 5.784 = -29 %
```
**POM 2026-11-27, c = 40 %: -86 % over 5 legs**
```
  in 04:04:08 @ 2.392, stop 2.870 → stop @04:17:50, capped, out 04:17:51 @ 2.875 = -20 %
  in 04:35:07 @ 3.045, stop 3.183 → stop @04:57:26, capped, out 04:57:27 @ 3.273 = -7 %
  in 05:00:57 @ 3.136, stop 3.320 → stop @05:49:06, capped, out 05:49:07 @ 3.352 = -7 %
  in 05:52:26 @ 2.903, stop 3.412 → stop @07:02:26, capped, out 07:02:27 @ 3.554 = -22 %
  in 07:05:47 @ 4.478, stop 5.374 → stop @07:09:59, capped, out 07:10:00 @ 5.784 = -29 %
```
**POM 2026-11-27, c = 80 %: -86 % over 5 legs**
```
  in 04:04:08 @ 2.392, stop 2.870 → stop @04:17:50, capped, out 04:17:51 @ 2.875 = -20 %
  in 04:35:07 @ 3.045, stop 3.183 → stop @04:57:26, capped, out 04:57:27 @ 3.273 = -7 %
  in 05:00:57 @ 3.136, stop 3.320 → stop @05:49:06, capped, out 05:49:07 @ 3.352 = -7 %
  in 05:52:26 @ 2.903, stop 3.412 → stop @07:02:26, capped, out 07:02:27 @ 3.554 = -22 %
  in 07:05:47 @ 4.478, stop 5.374 → stop @07:09:59, capped, out 07:10:00 @ 5.784 = -29 %
```
**AMC 2021-01-27, uncapped: -17 % over 5 legs**
```
  in 04:04:21 @ 12.781, stop 15.017 → stop, out 07:58:33 @ 15.123 = -18 %
  in 08:06:53 @ 16.089, stop 17.161 → stop, out 08:07:41 @ 17.188 = -7 %
  in 08:10:53 @ 17.007, stop 17.595 → stop, out 08:52:09 @ 17.691 = -4 %
  in 08:55:33 @ 17.052, stop 17.632 → stop, out 08:58:23 @ 17.641 = -3 %
  in 09:15:01 @ 21.493, stop 25.453 → time exit @ 18.174 = +15 %
```
**AMC 2021-01-27, c = 20 %: -17 % over 5 legs**
```
  in 04:04:21 @ 12.781, stop 15.017 → stop @07:58:32, capped, out 07:58:33 @ 15.123 = -18 %
  in 08:06:53 @ 16.089, stop 17.161 → stop @08:07:40, capped, out 08:07:41 @ 17.188 = -7 %
  in 08:10:53 @ 17.007, stop 17.595 → stop @08:52:08, capped, out 08:52:09 @ 17.691 = -4 %
  in 08:55:33 @ 17.052, stop 17.632 → stop @08:58:22, capped, out 08:58:23 @ 17.641 = -3 %
  in 09:15:01 @ 21.493, stop 25.453 → time exit @ 18.174 = +15 %
```
**AMC 2021-01-27, c = 40 %: -17 % over 5 legs**
```
  in 04:04:21 @ 12.781, stop 15.017 → stop @07:58:32, capped, out 07:58:33 @ 15.123 = -18 %
  in 08:06:53 @ 16.089, stop 17.161 → stop @08:07:40, capped, out 08:07:41 @ 17.188 = -7 %
  in 08:10:53 @ 17.007, stop 17.595 → stop @08:52:08, capped, out 08:52:09 @ 17.691 = -4 %
  in 08:55:33 @ 17.052, stop 17.632 → stop @08:58:22, capped, out 08:58:23 @ 17.641 = -3 %
  in 09:15:01 @ 21.493, stop 25.453 → time exit @ 18.174 = +15 %
```
**AMC 2021-01-27, c = 80 %: -17 % over 5 legs**
```
  in 04:04:21 @ 12.781, stop 15.017 → stop @07:58:32, capped, out 07:58:33 @ 15.123 = -18 %
  in 08:06:53 @ 16.089, stop 17.161 → stop @08:07:40, capped, out 08:07:41 @ 17.188 = -7 %
  in 08:10:53 @ 17.007, stop 17.595 → stop @08:52:08, capped, out 08:52:09 @ 17.691 = -4 %
  in 08:55:33 @ 17.052, stop 17.632 → stop @08:58:22, capped, out 08:58:23 @ 17.641 = -3 %
  in 09:15:01 @ 21.493, stop 25.453 → time exit @ 18.174 = +15 %
```

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` dist.md, gate.md — click to expand</summary>

**`data/news/ah_spikers/dist.md`**

**§49af The distance from yesterday's close vs from 04:00, as a sizing feature (5,294 legs on 2,095 days, busted days out)**

Spearman ρ with the leg's return: d04 +0.048 · dcl +0.041 · ah_ret -0.037; d04 vs dcl +0.695

**entry vs 04:00 (d04)**

| bin % | legs | mean % | PF | worst leg | 2016–20 / 2021–23 / 2024–26 PF (legs) |
|---|---|---|---|---|---|
| -100…0 | 884 | +1.83 | 1.26 | -27 | 0.96 (3) / 1.40 (52) / 1.26 (829) |
| 0…25 | 2,210 | +2.68 | 1.49 | -41 | 1.37 (81) / 2.37 (342) / 1.38 (1787) |
| 25…50 | 1,060 | +3.02 | 1.52 | -31 | 2.02 (89) / 1.69 (194) / 1.44 (777) |
| 50…100 | 791 | +5.21 | 1.87 | -44 | 1.73 (94) / 2.05 (147) / 1.85 (550) |
| 100… | 349 | +8.27 | 2.29 | -30 | 3.56 (32) / 3.17 (50) / 2.06 (267) |

**entry vs yesterday's close (dcl)**

| bin % | legs | mean % | PF | worst leg | 2016–20 / 2021–23 / 2024–26 PF (legs) |
|---|---|---|---|---|---|
| -100…50 | 902 | +0.95 | 1.15 | -28 | 0.91 (14) / 1.41 (73) / 1.14 (815) |
| 50…100 | 2,066 | +2.53 | 1.45 | -44 | 2.19 (83) / 2.03 (323) / 1.34 (1660) |
| 100…150 | 1,155 | +3.75 | 1.64 | -35 | 1.50 (78) / 2.35 (198) / 1.52 (879) |
| 150…200 | 536 | +3.94 | 1.67 | -25 | 1.92 (64) / 1.66 (84) / 1.63 (388) |
| 200…300 | 414 | +6.61 | 2.06 | -30 | 1.95 (47) / 2.43 (64) / 2.01 (303) |
| 300… | 221 | +11.18 | 2.88 | -23 | 4.31 (13) / 2.80 (43) / 2.81 (165) |

**the after-hours spike (ah_ret)**

| bin % | legs | mean % | PF | worst leg | 2016–20 / 2021–23 / 2024–26 PF (legs) |
|---|---|---|---|---|---|
| 50…75 | 2,073 | +2.45 | 1.45 | -41 | 2.38 (106) / 1.82 (350) / 1.35 (1617) |
| 75…100 | 1,486 | +3.54 | 1.62 | -30 | 1.21 (88) / 2.09 (188) / 1.58 (1210) |
| 100…150 | 1,002 | +3.92 | 1.62 | -44 | 2.69 (74) / 2.78 (121) / 1.43 (807) |
| 150…200 | 379 | +3.41 | 1.48 | -35 | 1.84 (12) / 2.37 (57) / 1.37 (310) |
| 200… | 354 | +6.14 | 1.85 | -25 | 0.88 (19) / 2.02 (69) / 1.87 (266) |

**Sized by the bin's PF − 1, fitted on 2016–23 (out of sample: 2024–26), normalised to a mean weight of 1**

| weights by | Σ % all | PF all | worst day | CVaR 1 % (days) | 2024–26 Σ % · PF · worst day |
|---|---|---|---|---|---|
| equal (none) | 17,745 | 2.15 | -108 | -81.9 | 12,274 · 1.93 · -108 |
| d04 | 20,500 | 2.42 | -162 | -104.4 | 13,834 · 2.15 · -162 |
| dcl | 21,516 | 2.49 | -170 | -100.1 | 14,942 · 2.25 · -170 |
| ah | 17,970 | 2.15 | -152 | -102.4 | 12,052 · 1.90 · -152 |

**PF (legs) by tercile: yesterday's close (rows) × 04:00 (columns)**

| t_cl    | d04 lo      | d04 mid    | d04 hi      |
|:--------|:------------|:-----------|:------------|
| dcl lo  | 1.22 (1146) | 1.29 (562) | 1.04 (57)   |
| dcl mid | 1.47 (452)  | 1.75 (860) | 1.40 (452)  |
| dcl hi  | 1.50 (167)  | 1.77 (342) | 1.98 (1256) |

(tercile edges: dcl [68.0, 120.0] %, d04 [9.0, 33.0] %)

---

**`data/news/ah_spikers/gate.md`**

**§49ag A gate on the entry vs yesterday's close (3,563 days, busted days out)**

| gate | days traded | legs | Σ % | PF | net PF 0.3 % / 1 % a leg | worst day | CVaR 1 % | 2016–20 / 2021–23 / 2024–26 PF | 2024–26 Σ % · days |
|---|---|---|---|---|---|---|---|---|---|
| none | 2,095 | 5,294 | 17,745 | 2.15 | 1.99 / 1.67 | -108 | -81.9 | 3.05 / 3.46 / 1.93 | 12,274 · 1,622 |
| entry ≥ close +50 % | 1,700 | 4,410 | 16,926 | 2.41 | 2.22 / 1.86 | -108 | -81.5 | 3.17 / 3.60 / 2.17 | 11,577 · 1,268 |
| entry ≥ close +75 % | 1,264 | 3,293 | 14,733 | 2.66 | 2.46 / 2.07 | -94 | -78.8 | 3.12 / 3.84 / 2.41 | 10,062 · 916 |
| entry ≥ close +100 % | 943 | 2,382 | 11,619 | 2.76 | 2.56 / 2.18 | -94 | -78.2 | 2.90 / 3.64 / 2.57 | 8,115 · 678 |

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` pm_cap.md, pm_spikers.md — click to expand</summary>

**`data/news/ah_spikers/pm_cap.md`**

**§49ai The cover cap's width (premarket spikers, +50 % gate; 7,491 days traded)**

| cover | busted days | group | days | Σ % | PF | worst day | worst leg | CVaR 1 % | 2024–26 PF · Σ % |
|---|---|---|---|---|---|---|---|---|---|
| 20 % | in | all | 7,491 | 70,961 | 2.24 | -134 | -91 | -88.4 | 2.15 · 46,923 |
| 20 % | in | AH ≥ +20 % | 2,921 | 30,405 | 2.51 | -111 | -44 | -84.1 | 2.26 · 19,897 |
| 20 % | in | premarket only | 4,570 | 40,556 | 2.10 | -134 | -91 | -90.3 | 2.08 · 27,027 |
| 20 % | out | all | 7,468 | 70,911 | 2.25 | -134 | -91 | -88.4 | 2.16 · 46,917 |
| 20 % | out | AH ≥ +20 % | 2,907 | 30,478 | 2.54 | -111 | -44 | -84.1 | 2.28 · 19,990 |
| 20 % | out | premarket only | 4,561 | 40,434 | 2.10 | -134 | -91 | -90.3 | 2.08 · 26,928 |
| 30 % | in | all | 7,491 | 70,909 | 2.24 | -134 | -91 | -88.5 | 2.15 · 46,884 |
| 30 % | in | AH ≥ +20 % | 2,921 | 30,372 | 2.51 | -111 | -55 | -84.6 | 2.26 · 19,864 |
| 30 % | in | premarket only | 4,570 | 40,537 | 2.10 | -134 | -91 | -90.4 | 2.08 · 27,021 |
| 30 % | out | all | 7,468 | 70,870 | 2.25 | -134 | -91 | -88.5 | 2.16 · 46,890 |
| 30 % | out | AH ≥ +20 % | 2,907 | 30,456 | 2.53 | -111 | -55 | -84.4 | 2.28 · 19,968 |
| 30 % | out | premarket only | 4,561 | 40,414 | 2.10 | -134 | -91 | -90.4 | 2.08 · 26,921 |
| 40 % | in | all | 7,491 | 70,923 | 2.24 | -134 | -65 | -88.3 | 2.15 · 46,899 |
| 40 % | in | AH ≥ +20 % | 2,921 | 30,347 | 2.51 | -111 | -65 | -85.4 | 2.25 · 19,839 |
| 40 % | in | premarket only | 4,570 | 40,576 | 2.10 | -134 | -54 | -89.6 | 2.09 · 27,060 |
| 40 % | out | all | 7,468 | 70,900 | 2.25 | -134 | -65 | -88.1 | 2.16 · 46,919 |
| 40 % | out | AH ≥ +20 % | 2,907 | 30,447 | 2.53 | -111 | -65 | -84.7 | 2.28 · 19,958 |
| 40 % | out | premarket only | 4,561 | 40,453 | 2.10 | -134 | -54 | -89.6 | 2.08 · 26,961 |
| uncapped | in | all | 7,491 | 69,773 | 2.20 | -816 | -816 | -102.2 | 2.09 · 45,749 |
| uncapped | in | AH ≥ +20 % | 2,921 | 30,054 | 2.47 | -250 | -228 | -95.2 | 2.21 · 19,545 |
| uncapped | in | premarket only | 4,570 | 39,720 | 2.05 | -816 | -816 | -105.7 | 2.02 · 26,203 |
| uncapped | out | all | 7,468 | 70,737 | 2.24 | -250 | -228 | -90.3 | 2.15 · 46,756 |
| uncapped | out | AH ≥ +20 % | 2,907 | 30,284 | 2.51 | -250 | -228 | -90.1 | 2.26 · 19,796 |
| uncapped | out | premarket only | 4,561 | 40,453 | 2.10 | -134 | -54 | -89.6 | 2.08 · 26,961 |

**The days the width changes by more than 5 points (7)**

| day1       | ticker   | grp            | bust   |    c20 |    c30 |    c40 |    unc |
|:-----------|:---------|:---------------|:-------|-------:|-------:|-------:|-------:|
| 2026-05-11 | ENSC     | premarket only | True   |   40.7 |   40.7 |   40.7 | -815.7 |
| 2025-09-10 | GLE      | AH ≥ +20 %     | False  |  -64.1 |  -77.9 |  -87.4 | -250.2 |
| 2026-10-07 | BIYA     | AH ≥ +20 %     | True   |  -63.9 |  -75.1 |  -90.5 | -221.3 |
| 2026-07-22 | ZCMD     | premarket only | False  | -129.1 | -129.1 |  -89.9 |  -89.9 |
| 2023-12-29 | SNTG     | premarket only | False  |  -41.3 |  -54.8 |  -54.8 |  -54.8 |
| 2025-06-30 | BMNR     | premarket only | False  | -119.6 | -125.6 | -125.6 | -125.6 |
| 2026-09-17 | DTSS     | AH ≥ +20 %     | False  |  -40.9 |  -46.7 |  -46.7 |  -46.7 |

---

**`data/news/ah_spikers/pm_spikers.md`**

**§49ah Premarket spikers ≥ +50 % over yesterday's close, by yesterday's after-hours spike**

14,830 ticker-days (premarket ≥ \$50k, ≥ 60 s, CS / ADRC, no split): AH < +20 % (premarket only) 9,837, AH ≥ +50 % 2,935, AH +20–50 % 2,058

**The system (+50 % gate), by group**

| group | days traded | legs | Σ % | PF | mean % a leg | worst leg | 2016–20 / 2021–23 / 2024–26 PF (legs) |
|---|---|---|---|---|---|---|---|
| AH +20–50 % | 1,083 | 2,711 | 11,275 | 1.74 | +4.16 | -42 | 2.06 (236) / 2.17 (554) / 1.61 (1921) |
| AH < +20 % (premarket only) | 4,570 | 11,333 | 40,556 | 1.58 | +3.58 | -91 | 1.65 (1247) / 1.63 (2915) / 1.56 (7171) |
| AH ≥ +50 % | 1,830 | 4,726 | 19,296 | 1.70 | +4.08 | -44 | 1.99 (335) / 2.16 (799) / 1.60 (3592) |

**PF (legs) at the same distance from yesterday's close**

| bin                   | AH +20–50 %   | AH < +20 % (premarket only)   | AH ≥ +50 %   |
|:----------------------|:--------------|:------------------------------|:-------------|
| [50.0, 100.0)         | 1.54 (1754)   | 1.57 (6438)                   | 1.48 (2225)  |
| [100.0, 150.0)        | 1.89 (501)    | 1.46 (2394)                   | 1.67 (1236)  |
| [150.0, 200.0)        | 2.29 (227)    | 1.71 (1156)                   | 1.74 (576)   |
| [200.0, 300.0)        | 2.05 (144)    | 1.48 (844)                    | 2.10 (441)   |
| [300.0, 1000000000.0) | 2.63 (85)     | 2.06 (501)                    | 2.84 (248)   |

**2024–26 only**

| bin                   | AH +20–50 %   | AH < +20 % (premarket only)   | AH ≥ +50 %   |
|:----------------------|:--------------|:------------------------------|:-------------|
| [50.0, 100.0)         | 1.37 (1254)   | 1.55 (4161)                   | 1.38 (1769)  |
| [100.0, 150.0)        | 1.81 (361)    | 1.41 (1457)                   | 1.53 (913)   |
| [150.0, 200.0)        | 2.24 (161)    | 1.76 (680)                    | 1.76 (412)   |
| [200.0, 300.0)        | 2.16 (94)     | 1.51 (522)                    | 2.02 (319)   |
| [300.0, 1000000000.0) | 2.79 (51)     | 1.87 (351)                    | 2.84 (179)   |

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` pm_cutoff.md — click to expand</summary>

**`data/news/ah_spikers/pm_cutoff.md`**

**§49ak A last-entry cutoff inside the system (premarket spikers, +50 % gate, 20 % cover cap; busted days out)**

| last entry | group | days | legs | Σ % | PF (days) | net PF 0.3 % / 1 % a leg | net Σ at 1 % | worst day | CVaR 1 % | 2016–20 / 2021–23 / 2024–26 PF | 2024–26 Σ % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| none (15:00) | all | 7,468 | 18,730 | 70,911 | 2.25 | 2.09 / 1.78 | 52,181 | -134 | -88.4 | 2.35 / 2.53 / 2.16 | 46,917 |
| none (15:00) | AH ≥ +20 % | 2,907 | 7,423 | 30,478 | 2.54 | 2.34 / 1.97 | 23,055 | -111 | -84.1 | 3.14 / 3.57 / 2.28 | 19,990 |
| none (15:00) | premarket only | 4,561 | 11,307 | 40,434 | 2.10 | 1.96 / 1.67 | 29,127 | -134 | -90.3 | 2.10 / 2.14 / 2.08 | 26,928 |
| 10:00 | all | 6,880 | 14,463 | 65,143 | 2.21 | 2.08 / 1.83 | 50,680 | -134 | -76.6 | 2.36 / 2.59 / 2.10 | 43,588 |
| 10:00 | AH ≥ +20 % | 2,714 | 5,970 | 27,693 | 2.42 | 2.27 / 1.96 | 21,723 | -111 | -72.4 | 2.76 / 3.21 / 2.24 | 18,918 |
| 10:00 | premarket only | 4,166 | 8,493 | 37,450 | 2.09 | 1.98 / 1.75 | 28,957 | -134 | -78.6 | 2.21 / 2.31 / 2.01 | 24,670 |
| 11:00 | all | 7,219 | 16,420 | 69,410 | 2.26 | 2.12 / 1.83 | 52,990 | -134 | -83.9 | 2.39 / 2.64 / 2.14 | 45,739 |
| 11:00 | AH ≥ +20 % | 2,828 | 6,638 | 29,911 | 2.54 | 2.36 / 2.02 | 23,273 | -111 | -76.9 | 2.95 / 3.70 / 2.29 | 19,791 |
| 11:00 | premarket only | 4,391 | 9,782 | 39,499 | 2.11 | 1.98 / 1.73 | 29,717 | -134 | -86.9 | 2.19 / 2.24 / 2.05 | 25,948 |
| 12:00 | all | 7,333 | 17,367 | 71,200 | 2.29 | 2.14 / 1.83 | 53,833 | -134 | -85.9 | 2.40 / 2.65 / 2.18 | 47,012 |
| 12:00 | AH ≥ +20 % | 2,856 | 6,969 | 30,440 | 2.57 | 2.38 / 2.02 | 23,471 | -111 | -82.5 | 3.11 / 3.84 / 2.29 | 19,943 |
| 12:00 | premarket only | 4,477 | 10,398 | 40,761 | 2.14 | 2.01 / 1.73 | 30,363 | -134 | -87.9 | 2.16 / 2.22 / 2.11 | 27,069 |

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` pm_overnight.md — click to expand</summary>

**`data/news/ah_spikers/pm_overnight.md`**

**§49al The legs entered from 12:00 held overnight (1,360 of 1,363 legs with a next day; busted days out)**

| exit | legs | mean % | PF | Σ % | worst leg | stopped | 2024–26 PF · mean % | mean % net of borrow 0.5 / 1 / 2 % a night |
|---|---|---|---|---|---|---|---|---|
| now (the 1st up-halt from 11:00 or 15:00) | 1,360 | -0.20 | 0.95 | -275 | -26 |  | 0.97 · -0.11 | — |
| D+1 16:00 | 1,360 | -0.06 | 0.99 | -81 | -26 | 75% | 0.95 · -0.25 | — |
| D+2 close, the stop through the night | 1,360 | +0.48 | 1.09 | 652 | -26 | 83% | 1.02 · +0.11 | -0.02 / -0.52 / -1.52 |
| D+2 close, no stop | 1,360 | -3.08 | 0.86 | -4,187 | -4282 |  | 1.19 · +3.11 | -3.58 / -4.08 / -5.08 |

by group (mean % · PF): AH ≥ +20 %: now +0.08 · 1.02, D+2 +1.34 · 1.25; premarket only: now -0.35 · 0.92, D+2 +0.05 · 1.01

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` pm_nostop.md, pm_nostop_mc0.md — click to expand</summary>

**`data/news/ah_spikers/pm_nostop.md`**

**§49am The distance from the close, NO stop (one leg a day, entered before 12:00; 7,333 days, busted days out)**

**AH ≥ +20 %: 2,856 days · mean +12.41 % · PF 2.51 · worst -398 %**

| distance | days | mean % | PF | worst | CVaR 5 % | 2016–23 PF | 2024–26 PF · mean % (days) | held to 16:00: mean · PF |
|---|---|---|---|---|---|---|---|---|
| +50–100 % | 2,104 | +10.08 | 2.24 | -398 | -99.3 | 3.24 | 2.02 · +9.19 (1570) | +10.08 · 2.16 |
| +100–150 % | 453 | +15.35 | 2.67 | -292 | -104.9 | 2.58 | 2.71 · +16.45 (285) | +16.28 · 2.76 |
| +150–200 % | 144 | +20.56 | 3.82 | -154 | -81.4 | 3.56 | 4.02 · +22.36 (80) | +24.76 · 5.74 |
| +200–300 % | 105 | +26.71 | 4.24 | -243 | -116.3 | 2.52 | 7.69 · +32.63 (59) | +30.18 · 6.14 |
| ≥ +300 % | 50 | +30.58 | 6.00 | -128 | -75.0 | 2.69 | 9.40 · +38.38 (33) | +23.26 · 2.25 |

Spearman ρ(distance, return): +0.222 (2024–26 +0.230)

**premarket only: 4,477 days · mean +9.63 % · PF 1.88 · worst -1780 %**

| distance | days | mean % | PF | worst | CVaR 5 % | 2016–23 PF | 2024–26 PF · mean % (days) | held to 16:00: mean · PF |
|---|---|---|---|---|---|---|---|---|
| +50–100 % | 3,545 | +8.31 | 1.79 | -762 | -134.1 | 1.61 | 1.87 · +9.50 (2329) | +8.00 · 1.71 |
| +100–150 % | 572 | +11.98 | 1.95 | -1780 | -175.2 | 3.10 | 1.61 · +10.21 (333) | +13.79 · 2.15 |
| +150–200 % | 198 | +12.99 | 1.91 | -393 | -174.4 | 2.15 | 1.77 · +13.21 (104) | +18.40 · 2.59 |
| +200–300 % | 111 | +18.12 | 2.88 | -153 | -108.7 | 3.50 | 2.53 · +17.55 (59) | +21.15 · 3.27 |
| ≥ +300 % | 51 | +43.27 | 9.66 | -114 | -69.9 | 6.21 | 20.44 · +57.17 (21) | +45.58 · 7.62 |

Spearman ρ(distance, return): +0.152 (2024–26 +0.163)

---

**`data/news/ah_spikers/pm_nostop_mc0.md`**

**§49am The distance from the close, NO stop (mc = 0: every setup its own trade, entered before 12:00; 18,842 trades on 7,333 days, busted days out)**

**AH ≥ +20 %: 7,579 trades · mean +11.23 % · PF 2.33 · worst -398 %**

| distance | trades | mean % | PF | worst | CVaR 5 % | 2016–23 PF | 2024–26 PF · mean % (trades) | held to 16:00: mean · PF |
|---|---|---|---|---|---|---|---|---|
| +50–100 % | 4,100 | +8.12 | 1.94 | -398 | -103.3 | 2.71 | 1.78 · +7.35 (3135) | +8.31 · 1.91 |
| +100–150 % | 1,766 | +11.58 | 2.31 | -292 | -98.9 | 2.98 | 2.13 · +10.80 (1301) | +12.40 · 2.37 |
| +150–200 % | 780 | +14.67 | 2.73 | -257 | -97.7 | 2.81 | 2.71 · +15.17 (566) | +17.39 · 3.24 |
| +200–300 % | 601 | +19.14 | 3.68 | -243 | -82.8 | 2.92 | 4.01 · +20.23 (443) | +22.16 · 4.46 |
| ≥ +300 % | 332 | +25.34 | 5.29 | -128 | -70.4 | 4.05 | 5.89 · +27.25 (238) | +24.11 · 3.09 |

Spearman ρ(distance, return): +0.168 (2024–26 +0.173)

**premarket only: 11,263 trades · mean +7.45 % · PF 1.64 · worst -1780 %**

| distance | trades | mean % | PF | worst | CVaR 5 % | 2016–23 PF | 2024–26 PF · mean % (trades) | held to 16:00: mean · PF |
|---|---|---|---|---|---|---|---|---|
| +50–100 % | 6,555 | +7.66 | 1.78 | -762 | -120.0 | 1.55 | 1.90 · +8.96 (4279) | +7.24 · 1.68 |
| +100–150 % | 2,321 | +7.45 | 1.60 | -1780 | -148.1 | 1.72 | 1.55 · +7.61 (1430) | +7.47 · 1.55 |
| +150–200 % | 1,115 | +5.68 | 1.35 | -1477 | -198.8 | 1.76 | 1.23 · +4.47 (686) | +9.31 · 1.63 |
| +200–300 % | 820 | +6.65 | 1.45 | -1086 | -149.6 | 1.50 | 1.43 · +6.76 (543) | +8.95 · 1.57 |
| ≥ +300 % | 452 | +10.20 | 1.59 | -785 | -213.0 | 3.61 | 1.32 · +6.41 (342) | +19.27 · 2.37 |

Spearman ρ(distance, return): +0.076 (2024–26 +0.076)

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` pm_study.md — click to expand</summary>

**`data/news/ah_spikers/pm_study.md`**

**§49an The premarket spike fade by group: re-entry caps, leg × window sizing, wider stops, retail share (7,333 days)**

**(1) Re-entry caps (at most N legs a day)**

| variant | days | legs | Σ % | PF (days) | net PF at 1 % a leg | worst day | CVaR 1 % | 2016–20 / 2021–23 / 2024–26 PF | 2024–26 Σ % |
|---|---|---|---|---|---|---|---|---|---|
| AH, ≤ 1 legs | 2,856 | 2,856 | 13,634 | 1.72 | 1.52 | -42 | -26.9 | 2.07 / 2.03 / 1.62 | 8,739 |
| AH, ≤ 2 legs | 2,856 | 4,460 | 20,879 | 1.93 | 1.66 | -64 | -44.3 | 2.30 / 2.62 / 1.75 | 13,099 |
| AH, ≤ 3 legs | 2,856 | 5,467 | 25,125 | 2.12 | 1.78 | -87 | -55.1 | 2.93 / 2.75 / 1.92 | 16,221 |
| AH, ≤ 5 legs | 2,856 | 6,479 | 28,778 | 2.38 | 1.93 | -95 | -68.9 | 2.94 / 3.63 / 2.12 | 18,525 |
| AH, ≤ 9 legs | 2,856 | 6,969 | 30,440 | 2.57 | 2.02 | -111 | -82.5 | 3.11 / 3.84 / 2.29 | 19,943 |
| PM, ≤ 1 legs | 4,477 | 4,477 | 21,731 | 1.69 | 1.50 | -91 | -29.4 | 1.97 / 1.85 / 1.60 | 13,396 |
| PM, ≤ 2 legs | 4,477 | 6,887 | 30,909 | 1.81 | 1.57 | -109 | -48.2 | 1.97 / 1.98 / 1.74 | 19,722 |
| PM, ≤ 3 legs | 4,477 | 8,349 | 34,948 | 1.90 | 1.61 | -129 | -62.0 | 2.18 / 2.00 / 1.83 | 22,561 |
| PM, ≤ 5 legs | 4,477 | 9,744 | 39,448 | 2.07 | 1.71 | -129 | -75.6 | 2.13 / 2.18 / 2.03 | 26,016 |
| PM, ≤ 9 legs | 4,477 | 10,398 | 40,761 | 2.14 | 1.73 | -134 | -87.9 | 2.16 / 2.22 / 2.11 | 27,069 |

**(2) PF (legs) by leg number × entry window**

**AH**

|        | 04:00–07:00   | 07:00–12:00   |
|:-------|:--------------|:--------------|
| leg 1  | 1.82 (1904)   | 1.50 (952)    |
| leg 2  | 2.05 (773)    | 1.54 (831)    |
| leg 3  | 2.18 (372)    | 1.60 (635)    |
| leg 4  | 1.58 (175)    | 1.61 (444)    |
| leg 5+ | 2.33 (162)    | 1.64 (721)    | 

**PM**

|        | 04:00–07:00   | 07:00–12:00   |
|:-------|:--------------|:--------------|
| leg 1  | 2.04 (1223)   | 1.54 (3254)   |
| leg 2  | 2.56 (461)    | 1.39 (1949)   |
| leg 3  | 3.04 (186)    | 1.28 (1276)   |
| leg 4  | 2.47 (76)     | 1.53 (804)    |
| leg 5+ | 1.63 (54)     | 1.42 (1115)   | 

**Sized by (leg 1 / 2 / 3+) × (04:00–07:00 / later) [× the distance band for AH], each cell PF − 1 fitted on 2016–23, mean weight 1** — the day lines

| variant | days | legs | Σ % | PF (days) | net PF at 1 % a leg | worst day | CVaR 1 % | 2016–20 / 2021–23 / 2024–26 PF | 2024–26 Σ % |
|---|---|---|---|---|---|---|---|---|---|
| AH, equal | 2,856 | 6,969 | 30,440 | 2.57 | 2.02 | -111 | -82.5 | 3.11 / 3.84 / 2.29 | 19,943 |
| AH, sized | 2,856 | 6,969 | 30,800 | 2.43 | 1.94 | -159 | -99.5 | 3.92 / 4.52 / 2.11 | 20,450 |
| PM, equal | 4,477 | 10,398 | 40,761 | 2.14 | 1.73 | -134 | -87.9 | 2.16 / 2.22 / 2.11 | 27,069 |
| PM, sized | 4,477 | 10,398 | 63,031 | 2.48 | 2.07 | -232 | -147.9 | 2.18 / 3.20 / 2.35 | 44,677 |

**(3) Wider stops (the stop's own cap S)**

| variant | days | legs | Σ % | PF (days) | net PF at 1 % a leg | worst day | CVaR 1 % | 2016–20 / 2021–23 / 2024–26 PF | 2024–26 Σ % |
|---|---|---|---|---|---|---|---|---|---|
| AH, S = 20 % | 2,856 | 6,969 | 30,440 | 2.57 | 2.02 | -111 | -82.5 | 3.11 / 3.84 / 2.29 | 19,943 |
| AH, S = 30 % | 2,856 | 6,953 | 30,519 | 2.56 | 2.02 | -114 | -84.8 | 3.20 / 3.89 / 2.27 | 19,937 |
| AH, S = 50 % | 2,856 | 6,949 | 30,829 | 2.58 | 2.04 | -114 | -86.8 | 3.23 / 3.97 / 2.29 | 20,129 |
| PM, S = 20 % | 4,477 | 10,398 | 40,761 | 2.14 | 1.73 | -134 | -87.9 | 2.16 / 2.22 / 2.11 | 27,069 |
| PM, S = 30 % | 4,477 | 10,367 | 40,863 | 2.13 | 1.73 | -138 | -88.4 | 2.21 / 2.17 / 2.10 | 27,278 |
| PM, S = 50 % | 4,477 | 10,348 | 41,309 | 2.13 | 1.74 | -138 | -89.9 | 2.20 / 2.16 / 2.12 | 27,753 |

**(4) The BJZZ retail share at the entry (last 1,200 present 1 s bars), quintiles by group (PF per leg; 2024–26)**

AH: share = 0 on 47% of legs; by year: 2016 0%, 2017 0%, 2018 0%, 2019 0%, 2020 14%, 2021 56%, 2022 26%, 2023 49%, 2024 67%, 2025 73%, 2026 14%
**AH** (6,969 legs with trades; median 0.022; edges [0.0, 0.0, 0.121, 0.285]; FlushFader's gate 0.153)

| quintile (range) | legs | mean % | PF | 2016–23 / 2024–26 PF | PF at entry ≥ +100 % above the close | PF leg 1 / re-entries |
|---|---|---|---|---|---|---|
| q1 (0.000–0.000) | 1,394 | +7.56 | 2.27 | 2.69 / 1.98 | 2.56 | 2.12 / 2.57 |
| q2 (0.000–0.000) | 1,394 | +4.76 | 1.78 | inf / 1.78 | 2.40 | 1.62 / 1.97 |
| q3 (0.000–0.121) | 1,393 | +3.27 | 1.57 | 1.44 / 1.60 | 1.78 | 1.53 / 1.60 |
| q4 (0.121–0.285) | 1,394 | +3.62 | 1.65 | 2.12 / 1.47 | 1.78 | 1.73 / 1.61 |
| q5 (0.286–0.683) | 1,394 | +2.63 | 1.46 | 2.09 / 1.31 | 1.60 | 1.27 / 1.52 |

below FlushFader's 0.153: 4,443 legs, PF 1.86 (the rest 1.55)

PM: share = 0 on 27% of legs; by year: 2016 0%, 2017 0%, 2018 0%, 2019 0%, 2020 11%, 2021 26%, 2022 18%, 2023 32%, 2024 41%, 2025 42%, 2026 6%
**PM** (10,398 legs with trades; median 0.123; edges [0.0, 0.063, 0.184, 0.296]; FlushFader's gate 0.153)

| quintile (range) | legs | mean % | PF | 2016–23 / 2024–26 PF | PF at entry ≥ +100 % above the close | PF leg 1 / re-entries |
|---|---|---|---|---|---|---|
| q1 (0.000–0.000) | 2,080 | +6.44 | 1.99 | 2.51 / 1.74 | 2.08 | 1.85 / 2.26 |
| q2 (0.000–0.063) | 2,079 | +4.25 | 1.71 | 1.65 / 1.75 | 1.71 | 1.80 / 1.59 |
| q3 (0.063–0.184) | 2,080 | +3.45 | 1.50 | 1.49 / 1.50 | 1.42 | 1.76 / 1.23 |
| q4 (0.184–0.296) | 2,079 | +2.75 | 1.45 | 1.26 / 1.55 | 1.63 | 1.37 / 1.49 |
| q5 (0.296–0.668) | 2,080 | +2.71 | 1.44 | 1.43 / 1.45 | 1.54 | 1.35 / 1.48 |

below FlushFader's 0.153: 5,716 legs, PF 1.75 (the rest 1.45)

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` pm_2day.md — click to expand</summary>

**`data/news/ah_spikers/pm_2day.md`**

**§49ao The two-day change vs the one-day distance (17,163 legs; PF per leg)**

**AH (6,863 legs)**

Spearman ρ with the leg's return: d1 +0.005 · d2 +0.003 · dD +0.006; 2024–26: d1 +0.015 · d2 +0.000

**d2 = entry vs D−1's close**

|           | all         | 2024–26     |
|:----------|:------------|:------------|
| -100…50 % | 1.49 (741)  | 1.45 (634)  |
| 50…100 %  | 1.58 (2347) | 1.45 (1849) |
| 100…150 % | 1.70 (1464) | 1.52 (1092) |
| 150…200 % | 1.97 (822)  | 1.95 (601)  |
| 200…300 % | 1.89 (746)  | 1.82 (499)  |
| 300… %    | 2.02 (743)  | 1.88 (476)  | 

**dD = D's own move (close vs D−1)**

|            | all         | 2024–26     |
|:-----------|:------------|:------------|
| -100…-10 % | 1.68 (1091) | 1.65 (914)  |
| -10…0 %    | 1.75 (1794) | 1.61 (1409) |
| 0…10 %     | 1.70 (1895) | 1.56 (1431) |
| 10…25 %    | 1.91 (800)  | 1.85 (559)  |
| 25…50 %    | 1.82 (455)  | 1.40 (324)  |
| 50… %      | 1.56 (828)  | 1.42 (514)  | 

**d1 terciles × D's own move**

| dD        | d1 lo      | d1 mid     | d1 hi       |
|:----------|:-----------|:-----------|:------------|
| D down    | 1.67 (919) | 1.64 (937) | 1.84 (1029) |
| D 0–25 %  | 1.42 (872) | 1.66 (877) | 2.14 (946)  |
| D ≥ +25 % | 1.17 (497) | 1.74 (473) | 2.27 (313)  | 

**PM (10,300 legs)**

Spearman ρ with the leg's return: d1 -0.024 · d2 -0.025 · dD -0.001; 2024–26: d1 -0.016 · d2 -0.023

**d2 = entry vs D−1's close**

|           | all         | 2024–26     |
|:----------|:------------|:------------|
| -100…50 % | 1.55 (1099) | 1.49 (863)  |
| 50…100 %  | 1.58 (4645) | 1.59 (2936) |
| 100…150 % | 1.59 (2231) | 1.57 (1365) |
| 150…200 % | 1.62 (997)  | 1.62 (600)  |
| 200…300 % | 1.36 (812)  | 1.25 (516)  |
| 300… %    | 2.14 (516)  | 1.80 (352)  | 

**dD = D's own move (close vs D−1)**

|            | all         | 2024–26     |
|:-----------|:------------|:------------|
| -100…-10 % | 1.85 (1491) | 1.82 (1148) |
| -10…0 %    | 1.57 (4005) | 1.58 (2551) |
| 0…10 %     | 1.52 (3379) | 1.46 (2062) |
| 10…25 %    | 1.51 (866)  | 1.29 (553)  |
| 25…50 %    | 1.63 (292)  | 1.56 (188)  |
| 50… %      | 1.62 (267)  | 1.65 (130)  | 

**d1 terciles × D's own move**

| dD        | d1 lo       | d1 mid      | d1 hi       |
|:----------|:------------|:------------|:------------|
| D down    | 1.57 (1812) | 1.63 (1808) | 1.75 (1876) |
| D 0–25 %  | 1.34 (1383) | 1.65 (1423) | 1.56 (1439) |
| D ≥ +25 % | 1.45 (238)  | 1.95 (202)  | 1.48 (119)  | 

**AH in the news eras (2023-09 → 2026-11): a release in D's after hours or not (4,697 legs)**

- no release: 3,587 legs on 1,443 days, PF 1.69, mean +4.36 %, d1 ≥ +100 %: 2.02 (1584)
- a release: 1,110 legs on 369 days, PF 1.33, mean +1.77 %, d1 ≥ +100 %: 1.50 (516)

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` pm_gates.md — click to expand</summary>

**`data/news/ah_spikers/pm_gates.md`**

**§49ap The gate's level inside the system, by group (entries before 12:00, the 20 % cover cap; busted days out)**

| group | gate | days | legs | Σ % | PF (days) | PF (legs) | mean % a leg | net PF at 1 % a leg | worst day | 2016–20 / 2021–23 / 2024–26 PF (days) | 2024–26 Σ % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| PM | +50 % | 4,477 | 10,398 | 40,761 | 2.14 | 1.62 | +3.92 | 1.73 | -134 | 2.16 / 2.22 / 2.11 | 27,069 |
| PM | +75 % | 2,853 | 6,680 | 28,551 | 2.22 | 1.66 | +4.27 | 1.81 | -129 | 2.27 / 2.20 / 2.21 | 18,977 |
| PM | +100 % | 1,884 | 4,381 | 19,520 | 2.20 | 1.66 | +4.46 | 1.81 | -112 | 2.36 / 2.28 / 2.15 | 12,467 |
| PM | +125 % | 1,378 | 3,085 | 15,950 | 2.35 | 1.75 | +5.17 | 1.96 | -112 | 2.49 / 2.42 / 2.30 | 10,382 |
| PM | +150 % | 1,012 | 2,232 | 12,281 | 2.41 | 1.79 | +5.50 | 2.02 | -109 | 2.36 / 2.68 / 2.35 | 8,087 |
| AH | +50 % | 2,856 | 6,969 | 30,440 | 2.57 | 1.75 | +4.37 | 2.02 | -111 | 3.11 / 3.84 / 2.29 | 19,943 |
| AH | +75 % | 1,977 | 4,745 | 24,730 | 2.86 | 1.88 | +5.21 | 2.28 | -101 | 3.06 / 4.15 / 2.59 | 16,414 |
| AH | +100 % | 1,399 | 3,192 | 19,272 | 3.05 | 1.99 | +6.04 | 2.48 | -101 | 2.87 / 3.94 / 2.88 | 13,228 |
| AH | +125 % | 985 | 2,220 | 14,597 | 3.23 | 2.06 | +6.58 | 2.63 | -77 | 2.91 / 3.31 / 3.25 | 10,752 |
| AH | +150 % | 715 | 1,578 | 11,857 | 3.65 | 2.22 | +7.51 | 2.98 | -77 | 3.71 / 3.79 / 3.60 | 8,545 |

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` pm_gates20.md — click to expand</summary>

**`data/news/ah_spikers/pm_gates20.md`**

**§49ap The gate's level inside the system, by group (entries before 12:00, the 20 % cover cap; busted days out)**

| group | gate | days | legs | Σ % | PF (days) | PF (legs) | mean % a leg | net PF at 1 % a leg | worst day | 2016–20 / 2021–23 / 2024–26 PF (days) | 2024–26 Σ % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| PM | +20 % | 11,460 | 24,921 | 73,046 | 1.97 | 1.54 | +2.93 | 1.54 | -176 | 2.04 / 2.20 / 1.89 | 46,881 |
| PM | +30 % | 8,824 | 19,754 | 59,703 | 1.96 | 1.53 | +3.02 | 1.54 | -134 | 2.03 / 2.09 / 1.91 | 38,321 |
| PM | +40 % | 6,860 | 15,507 | 49,965 | 1.98 | 1.54 | +3.22 | 1.58 | -134 | 2.03 / 2.10 / 1.93 | 31,900 |
| PM | +50 % | 5,378 | 12,261 | 43,386 | 2.05 | 1.58 | +3.54 | 1.65 | -134 | 2.04 / 2.12 / 2.03 | 28,066 |
| AH | +20 % | 4,955 | 11,563 | 35,857 | 2.10 | 1.57 | +3.10 | 1.62 | -108 | 2.77 / 2.86 / 1.91 | 23,409 |
| AH | +30 % | 4,425 | 10,423 | 34,909 | 2.20 | 1.61 | +3.35 | 1.70 | -108 | 2.71 / 3.02 / 2.00 | 22,875 |
| AH | +40 % | 3,736 | 8,877 | 32,856 | 2.32 | 1.66 | +3.70 | 1.81 | -108 | 2.69 / 3.20 / 2.11 | 21,656 |
| AH | +50 % | 3,164 | 7,558 | 31,043 | 2.46 | 1.72 | +4.11 | 1.93 | -111 | 2.86 / 3.52 / 2.21 | 20,101 |

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` pm_all_ns.md — click to expand</summary>

**`data/news/ah_spikers/pm_all_ns.md`**

**§49at The whole market, no gate, no stop, every setup its own trade (241,426 trades, 2016-08 → 2026-12; entries before 12:00)**

Cells: PF · mean % a trade (trades). ⚠ The aggregate is NOT bust-filtered (the raw ≥ +5 % / pre-07:00 trades below are, where scanned).

**AH: distance band × entry window**

| band       | 04:00–07:00          | 07:00–09:30          | 09:30–10:00        | 10:00–11:00       | 11:00–12:00         |
|:-----------|:---------------------|:---------------------|:-------------------|:------------------|:--------------------|
| < −10 %    | 0.78 · -4.6 (23)     | 1.66 · +6.8 (16)     | 0.82 · -0.3 (2)    | nan               | 2.71 · +7.5 (4)     |
| −10…−5 %   | 0.16 · -28.2 (22)    | 0.91 · -0.8 (8)      | 0.11 · -30.8 (3)   | 1.00 · +0.0 (6)   | 1.02 · +0.0 (2)     |
| −5…0 %     | 2.07 · +3.6 (41)     | 19.26 · +8.4 (17)    | 0.89 · -0.2 (28)   | 0.80 · -0.3 (23)  | 6302.90 · +4.3 (11) |
| 0…+5 %     | 1.61 · +1.8 (60)     | 2.27 · +2.0 (101)    | 0.96 · -0.0 (234)  | 0.93 · -0.1 (150) | 0.97 · -0.0 (93)    |
| +5…+10 %   | 1.57 · +4.5 (47)     | 0.60 · -3.9 (45)     | 3.28 · +3.1 (42)   | 1.13 · +0.2 (50)  | 0.74 · -0.2 (24)    |
| +10…+20 %  | 1.13 · +1.1 (278)    | 1.41 · +3.1 (144)    | 0.96 · -0.2 (117)  | 0.55 · -2.7 (92)  | 1.33 · +1.5 (22)    |
| +20…+30 %  | 1.10 · +1.1 (599)    | 2.18 · +6.5 (204)    | 1.70 · +2.5 (349)  | 1.16 · +0.8 (177) | 2.70 · +4.7 (76)    |
| +30…+50 %  | 2.07 · +8.0 (1,447)  | 1.76 · +5.4 (533)    | 1.29 · +1.7 (576)  | 1.40 · +2.1 (468) | 1.21 · +1.1 (248)   |
| +50…+100 % | 2.20 · +10.5 (2,253) | 1.47 · +4.8 (1,048)  | 1.83 · +5.6 (562)  | 1.60 · +4.2 (591) | 1.91 · +4.5 (307)   |
| ≥ +100 %   | 4.30 · +23.3 (1,365) | 2.38 · +12.1 (1,010) | 2.94 · +12.8 (412) | 1.33 · +3.8 (515) | 1.42 · +4.0 (338)   | 

**PM: distance band × entry window**

| band       | 04:00–07:00          | 07:00–09:30         | 09:30–10:00          | 10:00–11:00          | 11:00–12:00          |
|:-----------|:---------------------|:--------------------|:---------------------|:---------------------|:---------------------|
| < −10 %    | 1.28 · +2.7 (185)    | 1.03 · +0.2 (118)   | 1.46 · +1.2 (438)    | 2.79 · +2.9 (166)    | 4.07 · +3.7 (55)     |
| −10…−5 %   | 1.00 · +0.0 (160)    | 1.10 · +0.6 (160)   | 0.98 · -0.0 (582)    | 1.28 · +0.5 (221)    | 2.00 · +1.4 (85)     |
| −5…0 %     | 1.43 · +0.9 (438)    | 1.18 · +0.6 (381)   | 1.07 · +0.1 (9,936)  | 1.16 · +0.1 (3,139)  | 1.43 · +0.3 (1,051)  |
| 0…+5 %     | 1.09 · +0.3 (672)    | 1.48 · +1.0 (1,668) | 0.98 · -0.0 (59,399) | 1.02 · +0.0 (38,303) | 1.06 · +0.0 (14,730) |
| +5…+10 %   | 1.67 · +3.1 (519)    | 1.32 · +1.4 (1,284) | 0.94 · -0.1 (12,846) | 0.91 · -0.1 (13,109) | 0.98 · -0.0 (6,117)  |
| +10…+20 %  | 2.49 · +6.9 (1,242)  | 1.65 · +3.8 (3,003) | 1.02 · +0.1 (6,435)  | 0.95 · -0.1 (7,152)  | 0.96 · -0.1 (3,984)  |
| +20…+30 %  | 2.38 · +8.4 (1,331)  | 1.96 · +6.2 (2,583) | 1.30 · +1.4 (2,408)  | 1.09 · +0.4 (3,062)  | 1.31 · +1.1 (1,689)  |
| +30…+50 %  | 2.51 · +10.9 (1,771) | 1.69 · +5.7 (3,179) | 1.42 · +2.6 (2,021)  | 1.16 · +1.0 (3,063)  | 1.50 · +2.4 (1,976)  |
| +50…+100 % | 3.08 · +16.3 (1,438) | 1.72 · +7.5 (3,408) | 1.37 · +3.3 (1,424)  | 1.07 · +0.8 (2,369)  | 1.67 · +4.4 (1,620)  |
| ≥ +100 %   | 3.03 · +23.3 (680)   | 1.26 · +4.6 (2,070) | 1.97 · +9.4 (746)    | 1.34 · +4.1 (1,239)  | 1.24 · +2.7 (988)    | 

**PM: distance band × D's $ volume tier (all windows)**

| band       | < $1M               | $1–10M               | $10–100M            | ≥ $100M               |
|:-----------|:--------------------|:---------------------|:--------------------|:----------------------|
| < −10 %    | 0.29 · -11.9 (106)  | 1.78 · +4.5 (47)     | 1.76 · +3.0 (118)   | 2.35 · +3.5 (691)     |
| −10…−5 %   | 0.57 · -3.0 (122)   | 0.51 · -5.5 (27)     | 1.31 · +1.3 (36)    | 1.34 · +0.8 (1,023)   |
| −5…0 %     | 0.73 · -1.4 (206)   | 1.76 · +2.4 (65)     | 2.48 · +2.1 (218)   | 1.12 · +0.1 (14,456)  |
| 0…+5 %     | 1.11 · +0.6 (342)   | 1.47 · +1.3 (290)    | 1.10 · +0.2 (2,048) | 1.00 · +0.0 (112,092) |
| +5…+10 %   | 1.18 · +1.3 (571)   | 1.84 · +2.8 (416)    | 1.15 · +0.4 (2,536) | 0.93 · -0.1 (30,352)  |
| +10…+20 %  | 1.84 · +5.2 (1,914) | 1.63 · +3.1 (1,732)  | 1.01 · +0.0 (4,381) | 1.11 · +0.3 (13,789)  |
| +20…+30 %  | 1.88 · +6.3 (2,514) | 1.93 · +4.5 (2,287)  | 1.21 · +1.1 (2,986) | 1.39 · +1.4 (3,286)   |
| +30…+50 %  | 1.56 · +4.9 (4,321) | 1.91 · +5.4 (3,384)  | 1.33 · +2.0 (2,619) | 1.80 · +3.6 (1,686)   |
| +50…+100 % | 1.57 · +6.1 (5,672) | 1.75 · +6.3 (2,665)  | 1.72 · +5.0 (1,363) | 2.60 · +7.8 (559)     |
| ≥ +100 %   | 1.34 · +5.3 (4,160) | 2.50 · +12.7 (1,183) | 1.73 · +7.0 (283)   | 3.40 · +13.2 (97)     | 

**PM: distance band × era (all windows)**

| band       | 2016–23              | 2024–26              |
|:-----------|:---------------------|:---------------------|
| < −10 %    | 1.95 · +2.5 (435)    | 1.20 · +1.2 (527)    |
| −10…−5 %   | 1.10 · +0.3 (478)    | 1.08 · +0.2 (730)    |
| −5…0 %     | 1.11 · +0.1 (6,314)  | 1.14 · +0.2 (8,631)  |
| 0…+5 %     | 1.01 · +0.0 (56,763) | 1.02 · +0.0 (58,009) |
| +5…+10 %   | 0.96 · -0.1 (16,361) | 1.02 · +0.0 (17,514) |
| +10…+20 %  | 1.17 · +0.5 (10,401) | 1.32 · +1.2 (11,415) |
| +20…+30 %  | 1.55 · +2.2 (4,702)  | 1.63 · +3.6 (6,371)  |
| +30…+50 %  | 1.56 · +3.3 (4,595)  | 1.65 · +4.8 (7,415)  |
| +50…+100 % | 1.49 · +4.3 (3,971)  | 1.76 · +7.3 (6,288)  |
| ≥ +100 %   | 1.86 · +8.4 (2,129)  | 1.40 · +6.2 (3,594)  | 

**04:00–07:00 only, the raw trades (busted days out where scanned)**

| group | distance | trades | ticker-days | mean % | PF | 2016–23 / 2024–26 PF | mean net of 1 % | worst | CVaR 5 % |
|---|---|---|---|---|---|---|---|---|---|
| AH | < −10 % | 23 | 19 | -4.58 | 0.78 | inf / 0.78 | -5.58 | -246 | -171.4 |
| AH | −10…−5 % | 22 | 16 | -28.17 | 0.16 | inf / 0.16 | -29.17 | -411 | -291.3 |
| AH | −5…0 % | 41 | 35 | +3.62 | 2.07 | 0.94 / 2.22 | +2.62 | -31 | -20.9 |
| AH | 0…+5 % | 60 | 51 | +1.79 | 1.61 | 0.34 / 1.64 | +0.79 | -44 | -25.3 |
| AH | +5…+10 % | 47 | 43 | +4.53 | 1.57 | inf / 1.57 | +3.53 | -87 | -57.1 |
| AH | +10…+20 % | 276 | 259 | +1.57 | 1.19 | 1.74 / 1.16 | +0.57 | -152 | -75.7 |
| AH | +20…+30 % | 597 | 523 | +1.27 | 1.12 | 1.06 / 1.12 | +0.27 | -414 | -121.3 |
| AH | +30…+50 % | 1,434 | 1,137 | +7.97 | 2.08 | 3.05 / 2.02 | +6.97 | -210 | -83.0 |
| AH | +50…+100 % | 2,238 | 1,405 | +10.60 | 2.20 | 4.52 / 2.06 | +9.60 | -398 | -111.1 |
| AH | ≥ +100 % | 1,357 | 768 | +23.34 | 4.31 | 8.73 / 3.97 | +22.34 | -292 | -99.9 |
| PM | < −10 % | 185 | 171 | +2.75 | 1.28 | 2.59 / 1.15 | +1.75 | -131 | -70.4 |
| PM | −10…−5 % | 159 | 147 | -0.30 | 0.94 | 2.13 / 0.86 | -1.30 | -43 | -32.5 |
| PM | −5…0 % | 438 | 397 | +0.93 | 1.43 | 1.78 / 1.41 | -0.07 | -55 | -18.9 |
| PM | 0…+5 % | 671 | 517 | +0.20 | 1.06 | 6.36 / 0.89 | -0.80 | -145 | -38.8 |
| PM | +5…+10 % | 513 | 426 | +3.25 | 1.73 | 3.24 / 1.61 | +2.25 | -224 | -54.2 |
| PM | +10…+20 % | 1,238 | 1,112 | +6.95 | 2.50 | 8.64 / 2.31 | +5.95 | -345 | -57.3 |
| PM | +20…+30 % | 1,326 | 1,139 | +8.31 | 2.36 | 2.99 / 2.31 | +7.31 | -476 | -82.0 |
| PM | +30…+50 % | 1,768 | 1,372 | +10.82 | 2.50 | 2.93 / 2.46 | +9.82 | -370 | -107.4 |
| PM | +50…+100 % | 1,435 | 1,006 | +16.21 | 3.06 | 4.38 / 2.88 | +15.21 | -468 | -121.6 |
| PM | ≥ +100 % | 679 | 392 | +23.23 | 3.02 | 8.47 / 2.68 | +22.23 | -1780 | -202.7 |

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` pm_all_ns_long.md — click to expand</summary>

**`data/news/ah_spikers/pm_all_ns_long.md`**

**§49au The LONG mirror (a session low that stands 3 min), no gate, no stop, every setup its own trade (218,021 trades, 2016-08 → 2026-12; entries before 12:00)**

Cells: PF · mean % a trade (trades). ⚠ The aggregate is NOT bust-filtered (the raw ≥ +5 % / pre-07:00 trades below are, where scanned).

**AH: distance band × entry window**

| band       | 04:00–07:00       | 07:00–09:30       | 09:30–10:00       | 10:00–11:00       | 11:00–12:00       |
|:-----------|:------------------|:------------------|:------------------|:------------------|:------------------|
| < −10 %    | 0.34 · -13.5 (93) | 0.35 · -7.8 (143) | 0.60 · -2.2 (684) | 0.54 · -3.0 (395) | 0.72 · -1.4 (169) |
| −10…−5 %   | 0.54 · -4.9 (14)  | 1.73 · +4.9 (11)  | 2.60 · +2.3 (22)  | 1.49 · +0.5 (29)  | 1.05 · +0.0 (21)  |
| −5…0 %     | 0.55 · -1.4 (56)  | 0.27 · -2.6 (55)  | 1.07 · +0.0 (319) | 1.14 · +0.1 (261) | 1.04 · +0.0 (149) |
| 0…+5 %     | 0.54 · -2.2 (74)  | 4.60 · +3.0 (26)  | 1.74 · +0.8 (92)  | 0.58 · -0.3 (32)  | 4.14 · +1.2 (23)  |
| +5…+10 %   | 0.39 · -21.7 (10) | nan               | 20.59 · +8.0 (2)  | inf · +2.2 (2)    | nan               |
| +10…+20 %  | 1.10 · +1.8 (10)  | nan               | 0.60 · -2.6 (4)   | 6.40 · +6.9 (3)   | nan               |
| +20…+30 %  | 0.38 · -17.4 (7)  | nan               | 0.00 · -5.1 (1)   | nan               | nan               |
| +30…+50 %  | 0.00 · -29.4 (8)  | 0.00 · -0.7 (1)   | inf · +29.3 (1)   | inf · +39.5 (2)   | nan               |
| +50…+100 % | 0.72 · -5.9 (17)  | 40.02 · +6.7 (2)  | inf · +18.2 (2)   | nan               | nan               |
| ≥ +100 %   | 0.00 · -24.2 (4)  | nan               | 0.00 · -12.7 (1)  | nan               | nan               | 

**PM: distance band × entry window**

| band       | 04:00–07:00          | 07:00–09:30         | 09:30–10:00          | 10:00–11:00          | 11:00–12:00          |
|:-----------|:---------------------|:--------------------|:---------------------|:---------------------|:---------------------|
| < −10 %    | 0.91 · -0.8 (170)    | 0.77 · -1.7 (826)   | 0.86 · -0.5 (5,153)  | 1.01 · +0.0 (5,329)  | 0.86 · -0.4 (2,919)  |
| −10…−5 %   | 1.21 · +0.8 (206)    | 1.01 · +0.0 (631)   | 0.94 · -0.1 (12,131) | 1.06 · +0.1 (13,894) | 1.15 · +0.1 (6,590)  |
| −5…0 %     | 0.92 · -0.2 (444)    | 0.72 · -0.7 (1,313) | 0.93 · -0.1 (65,865) | 0.98 · -0.0 (46,166) | 1.04 · +0.0 (18,436) |
| 0…+5 %     | 0.69 · -1.4 (526)    | 0.57 · -2.1 (488)   | 0.88 · -0.2 (17,527) | 0.79 · -0.3 (5,380)  | 0.91 · -0.1 (1,730)  |
| +5…+10 %   | 0.53 · -4.5 (271)    | 0.73 · -2.2 (169)   | 0.75 · -0.8 (1,306)  | 0.73 · -0.7 (482)    | 0.66 · -0.8 (193)    |
| +10…+20 %  | 0.49 · -6.5 (474)    | 0.54 · -5.0 (229)   | 0.70 · -1.4 (785)    | 0.50 · -2.7 (323)    | 0.97 · -0.1 (93)     |
| +20…+30 %  | 0.62 · -5.3 (486)    | 0.82 · -2.2 (165)   | 0.66 · -2.1 (302)    | 0.83 · -1.0 (152)    | 0.57 · -2.5 (37)     |
| +30…+50 %  | 0.38 · -10.0 (932)   | 0.49 · -6.4 (173)   | 0.89 · -0.7 (337)    | 0.79 · -1.3 (139)    | 1.55 · +1.5 (40)     |
| +50…+100 % | 0.40 · -11.6 (1,218) | 0.71 · -4.5 (175)   | 1.00 · +0.0 (231)    | 0.89 · -0.7 (113)    | 0.55 · -3.8 (27)     |
| ≥ +100 %   | 0.30 · -19.0 (523)   | 0.53 · -9.0 (60)    | 0.46 · -7.5 (67)     | 0.49 · -3.9 (36)     | 0.67 · -2.5 (14)     | 

**PM: distance band × D's $ volume tier (all windows)**

| band       | < $1M              | $1–10M             | $10–100M            | ≥ $100M               |
|:-----------|:-------------------|:-------------------|:--------------------|:----------------------|
| < −10 %    | 0.60 · -3.7 (422)  | 0.41 · -6.2 (549)  | 0.86 · -0.6 (2,031) | 1.04 · +0.1 (11,395)  |
| −10…−5 %   | 0.97 · -0.1 (180)  | 0.95 · -0.2 (167)  | 1.04 · +0.1 (1,956) | 1.02 · +0.0 (31,149)  |
| −5…0 %     | 0.76 · -1.3 (256)  | 0.88 · -0.4 (214)  | 0.78 · -0.4 (2,871) | 0.96 · -0.0 (128,883) |
| 0…+5 %     | 0.56 · -4.2 (171)  | 0.77 · -1.7 (98)   | 0.51 · -1.9 (575)   | 0.87 · -0.2 (24,807)  |
| +5…+10 %   | 0.44 · -5.8 (116)  | 0.44 · -6.4 (102)  | 0.64 · -1.9 (296)   | 0.79 · -0.6 (1,907)   |
| +10…+20 %  | 0.37 · -8.3 (175)  | 0.31 · -8.3 (199)  | 0.58 · -3.1 (439)   | 0.73 · -1.5 (1,091)   |
| +20…+30 %  | 0.97 · -0.5 (121)  | 0.49 · -5.3 (243)  | 0.52 · -4.3 (374)   | 0.80 · -2.1 (404)     |
| +30…+50 %  | 0.38 · -11.6 (147) | 0.34 · -9.2 (559)  | 0.63 · -3.8 (615)   | 0.56 · -5.2 (300)     |
| +50…+100 % | 0.30 · -14.9 (164) | 0.31 · -12.6 (678) | 0.76 · -3.4 (756)   | 0.48 · -8.8 (166)     |
| ≥ +100 %   | 0.39 · -18.1 (59)  | 0.17 · -25.0 (249) | 0.45 · -11.1 (347)  | 0.90 · -1.1 (45)      | 

**PM: distance band × era (all windows)**

| band       | 2016–23              | 2024–26              |
|:-----------|:---------------------|:---------------------|
| < −10 %    | 1.18 · +0.5 (7,598)  | 0.68 · -1.3 (6,799)  |
| −10…−5 %   | 1.13 · +0.2 (16,060) | 0.93 · -0.1 (17,392) |
| −5…0 %     | 0.98 · -0.0 (66,870) | 0.92 · -0.1 (65,354) |
| 0…+5 %     | 0.86 · -0.2 (11,828) | 0.81 · -0.3 (13,823) |
| +5…+10 %   | 0.85 · -0.5 (1,145)  | 0.59 · -2.0 (1,276)  |
| +10…+20 %  | 0.64 · -2.0 (762)    | 0.54 · -4.1 (1,142)  |
| +20…+30 %  | 0.67 · -2.5 (315)    | 0.68 · -3.6 (827)    |
| +30…+50 %  | 0.50 · -5.3 (307)    | 0.47 · -7.0 (1,314)  |
| +50…+100 % | 0.38 · -9.1 (247)    | 0.51 · -8.4 (1,517)  |
| ≥ +100 %   | 0.31 · -12.8 (99)    | 0.33 · -16.5 (601)   | 

**04:00–07:00 only, the raw trades (busted days out where scanned)**

| group | distance | trades | ticker-days | mean % | PF | 2016–23 / 2024–26 PF | mean net of 1 % | worst | CVaR 5 % |
|---|---|---|---|---|---|---|---|---|---|
| AH | < −10 % | 93 | 57 | -13.46 | 0.34 | 0.02 / 0.41 | -14.46 | -80 | -65.7 |
| AH | −10…−5 % | 14 | 14 | -4.93 | 0.54 | 0.97 / 0.51 | -5.93 | -46 | -45.6 |
| AH | −5…0 % | 56 | 42 | -1.43 | 0.55 | inf / 0.52 | -2.43 | -43 | -32.2 |
| AH | 0…+5 % | 73 | 67 | -1.91 | 0.58 | 0.00 / 0.65 | -2.91 | -82 | -49.3 |
| AH | +5…+10 % | 10 | 8 | -21.75 | 0.39 | inf / 0.39 | -22.75 | -77 | -76.7 |
| AH | +10…+20 % | 10 | 9 | +1.77 | 1.10 | 0.00 / 1.18 | +0.77 | -85 | -85.3 |
| AH | +20…+30 % | 7 | 7 | -17.39 | 0.38 | 0.00 / 0.51 | -18.39 | -86 | -86.1 |
| AH | +30…+50 % | 8 | 6 | -29.37 | 0.00 | inf / 0.00 | -30.37 | -79 | -79.3 |
| AH | +50…+100 % | 17 | 15 | -5.89 | 0.72 | 0.00 / 0.82 | -6.89 | -80 | -80.4 |
| AH | ≥ +100 % | 4 | 3 | -24.24 | 0.00 | 0.00 / 0.00 | -25.24 | -40 | -40.1 |
| PM | < −10 % | 170 | 126 | -0.78 | 0.91 | 2.43 / 0.81 | -1.78 | -72 | -54.4 |
| PM | −10…−5 % | 205 | 162 | +0.83 | 1.21 | 1.17 / 1.22 | -0.17 | -39 | -25.0 |
| PM | −5…0 % | 444 | 331 | -0.24 | 0.92 | 0.71 / 0.93 | -1.24 | -56 | -23.6 |
| PM | 0…+5 % | 526 | 472 | -1.37 | 0.69 | 0.67 / 0.69 | -2.37 | -62 | -34.8 |
| PM | +5…+10 % | 268 | 255 | -4.65 | 0.52 | 0.20 / 0.58 | -5.65 | -81 | -51.3 |
| PM | +10…+20 % | 473 | 421 | -6.56 | 0.48 | 0.64 / 0.46 | -7.56 | -79 | -47.4 |
| PM | +20…+30 % | 483 | 438 | -5.20 | 0.63 | 0.79 / 0.61 | -6.20 | -88 | -57.1 |
| PM | +30…+50 % | 926 | 755 | -10.10 | 0.38 | 0.35 / 0.38 | -11.10 | -85 | -56.8 |
| PM | +50…+100 % | 1,208 | 903 | -11.76 | 0.40 | 0.30 / 0.41 | -12.76 | -99 | -59.6 |
| PM | ≥ +100 % | 521 | 349 | -19.05 | 0.29 | 0.31 / 0.29 | -20.05 | -90 | -72.9 |

</details>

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

<details>
<summary>The run reports — `data/news/ah_spikers/` pm_ah_anchor.md, pm_ah_ewma.md — click to expand</summary>

**`data/news/ah_spikers/pm_ah_anchor.md`**

**§49aw The distance from D's after-hours price (14,507 trades before 07:00, the whole market, no gate, no stop; 0% with no after-hours print: anchored at the close)**

**AH (6,095 trades) — PF · mean % (trades)**

| distance | from the close | from the AH session VWAP | from the last 30 min of AH |
|---|---|---|---|
| < -10 % | 0.78 · -4.6 (23) | 0.89 · -1.7 (363) | 0.73 · -4.1 (322) |
| -10…+0 % | 0.46 · -7.5 (63) | 1.48 · +4.3 (809) | 1.50 · +4.5 (937) |
| +0…+5 % | 1.61 · +1.8 (60) | 1.61 · +4.8 (595) | 1.64 · +5.1 (669) |
| +5…+10 % | 1.57 · +4.5 (47) | 2.25 · +8.4 (596) | 1.58 · +5.5 (656) |
| +10…+15 % | 0.85 · -1.6 (91) | 2.18 · +8.9 (523) | 2.36 · +10.4 (567) |
| +15…+20 % | 1.46 · +3.1 (185) | 2.05 · +9.5 (492) | 2.55 · +11.5 (460) |
| +20…+30 % | 1.12 · +1.3 (597) | 2.30 · +10.9 (787) | 2.68 · +13.0 (701) |
| +30…+50 % | 2.08 · +8.0 (1,434) | 2.34 · +13.0 (925) | 2.45 · +13.1 (803) |
| +50…+100 % | 2.20 · +10.6 (2,238) | 4.21 · +21.5 (690) | 3.97 · +21.4 (650) |
| ≥ +100 % | 4.31 · +23.3 (1,357) | 17.39 · +39.1 (315) | 26.08 · +40.1 (330) |

**PM (8,412 trades) — PF · mean % (trades)**

| distance | from the close | from the AH session VWAP | from the last 30 min of AH |
|---|---|---|---|
| < -10 % | 1.28 · +2.7 (185) | 0.71 · -3.5 (133) | 0.41 · -8.8 (97) |
| -10…+0 % | 1.21 · +0.6 (597) | 1.05 · +0.2 (594) | 1.01 · +0.0 (619) |
| +0…+5 % | 1.06 · +0.2 (671) | 1.48 · +1.3 (790) | 1.51 · +1.4 (877) |
| +5…+10 % | 1.73 · +3.2 (513) | 1.66 · +3.3 (545) | 1.76 · +3.8 (565) |
| +10…+15 % | 2.01 · +5.3 (543) | 1.98 · +5.8 (610) | 2.17 · +6.2 (622) |
| +15…+20 % | 2.99 · +8.2 (695) | 2.37 · +7.0 (726) | 2.32 · +7.6 (692) |
| +20…+30 % | 2.36 · +8.3 (1,326) | 2.71 · +9.6 (1,272) | 2.83 · +9.6 (1,262) |
| +30…+50 % | 2.50 · +10.8 (1,768) | 2.51 · +11.1 (1,694) | 2.21 · +10.3 (1,644) |
| +50…+100 % | 3.06 · +16.2 (1,435) | 3.09 · +16.4 (1,397) | 3.47 · +17.4 (1,398) |
| ≥ +100 % | 3.02 · +23.2 (679) | 3.07 · +23.8 (651) | 3.18 · +24.3 (636) |

**The gates, before 07:00 (every trade at or above the gate)**

| group | gate | trades | PF | mean % | 2016–23 / 2024–26 PF |
|---|---|---|---|---|---|
| AH | close +10 % | 5,902 | 2.40 | +11.53 | 4.71 / 2.26 |
| AH | close +30 % | 5,029 | 2.67 | +13.29 | 5.33 / 2.50 |
| AH | AH VWAP +10 % | 3,732 | 2.95 | +15.29 | 4.94 / 2.78 |
| AH | AH last 30 min +10 % | 3,511 | 3.26 | +16.49 | 7.09 / 3.03 |
| AH | AH VWAP +10 % and close +10 % | 3,728 | 2.94 | +15.26 | 4.94 / 2.77 |
| AH | AH last 30 min +10 % and close +10 % | 3,494 | 3.28 | +16.52 | 7.08 / 3.04 |
| PM | close +10 % | 6,446 | 2.70 | +12.07 | 4.43 / 2.55 |
| PM | close +30 % | 3,882 | 2.82 | +14.98 | 4.49 / 2.66 |
| PM | AH VWAP +10 % | 6,350 | 2.72 | +12.29 | 4.47 / 2.57 |
| PM | AH last 30 min +10 % | 6,254 | 2.74 | +12.46 | 4.47 / 2.58 |
| PM | AH VWAP +10 % and close +10 % | 6,230 | 2.71 | +12.29 | 4.37 / 2.57 |
| PM | AH last 30 min +10 % and close +10 % | 6,109 | 2.72 | +12.43 | 4.35 / 2.57 |

---

**`data/news/ah_spikers/pm_ah_ewma.md`**

**§49ax The volume-weighted EWMA anchor (half-life 30 min, D 09:30–20:00), 14,507 trades before 07:00**

**AH — PF · mean % (trades)**

| distance | from D's close | from the AH last 30 min | from the EWMA |
|---|---|---|---|
| < -10 % | 0.78 · -4.6 (23) | 0.73 · -4.1 (322) | 0.77 · -3.5 (359) |
| -10…+0 % | 0.46 · -7.5 (63) | 1.50 · +4.5 (937) | 1.68 · +5.4 (924) |
| +0…+5 % | 1.61 · +1.8 (60) | 1.64 · +5.1 (669) | 1.51 · +4.5 (714) |
| +5…+10 % | 1.57 · +4.5 (47) | 1.58 · +5.5 (656) | 1.64 · +6.0 (647) |
| +10…+15 % | 0.85 · -1.6 (91) | 2.36 · +10.4 (567) | 2.08 · +9.3 (560) |
| +15…+20 % | 1.46 · +3.1 (185) | 2.55 · +11.5 (460) | 3.21 · +13.9 (444) |
| +20…+30 % | 1.12 · +1.3 (597) | 2.68 · +13.0 (701) | 2.96 · +13.7 (712) |
| +30…+50 % | 2.08 · +8.0 (1,434) | 2.45 · +13.1 (803) | 2.03 · +11.0 (809) |
| +50…+100 % | 2.20 · +10.6 (2,238) | 3.97 · +21.4 (650) | 4.85 · +23.4 (620) |
| ≥ +100 % | 4.31 · +23.3 (1,357) | 26.08 · +40.1 (330) | 29.63 · +40.6 (306) |

**PM — PF · mean % (trades)**

| distance | from D's close | from the AH last 30 min | from the EWMA |
|---|---|---|---|
| < -10 % | 1.28 · +2.7 (185) | 0.41 · -8.8 (97) | 0.38 · -9.3 (104) |
| -10…+0 % | 1.21 · +0.6 (597) | 1.01 · +0.0 (619) | 1.15 · +0.5 (607) |
| +0…+5 % | 1.06 · +0.2 (671) | 1.51 · +1.4 (877) | 1.47 · +1.3 (870) |
| +5…+10 % | 1.73 · +3.2 (513) | 1.76 · +3.8 (565) | 1.72 · +3.6 (541) |
| +10…+15 % | 2.01 · +5.3 (543) | 2.17 · +6.2 (622) | 2.11 · +6.3 (644) |
| +15…+20 % | 2.99 · +8.2 (695) | 2.32 · +7.6 (692) | 2.32 · +7.2 (703) |
| +20…+30 % | 2.36 · +8.3 (1,326) | 2.83 · +9.6 (1,262) | 2.75 · +9.5 (1,249) |
| +30…+50 % | 2.50 · +10.8 (1,768) | 2.21 · +10.3 (1,644) | 2.45 · +11.1 (1,673) |
| +50…+100 % | 3.06 · +16.2 (1,435) | 3.47 · +17.4 (1,398) | 3.13 · +16.7 (1,386) |
| ≥ +100 % | 3.02 · +23.2 (679) | 3.18 · +24.3 (636) | 3.15 · +24.1 (635) |

**The gates (trades before 07:00 at or above the gate)**

| group | gate | trades | PF | mean % | 2016–23 / 2024–26 PF | PF where the last 30 min was < $5k (n) |
|---|---|---|---|---|---|---|
| AH | close +10 % | 5,902 | 2.40 | +11.53 | 4.71 / 2.26 | 7.20 (211) |
| AH | close +30 % | 5,029 | 2.67 | +13.29 | 5.33 / 2.50 | 10.22 (175) |
| AH | AH last 30 min +10 % | 3,511 | 3.26 | +16.49 | 7.09 / 3.03 | 10.48 (184) |
| AH | EWMA +10 % | 3,451 | 3.24 | +16.50 | 5.63 / 3.05 | 10.64 (179) |
| AH | EWMA +20 % | 2,447 | 3.56 | +18.63 | 6.60 / 3.33 | 11.40 (158) |
| PM | close +10 % | 6,446 | 2.70 | +12.07 | 4.43 / 2.55 | 2.41 (3,317) |
| PM | close +30 % | 3,882 | 2.82 | +14.98 | 4.49 / 2.66 | 2.43 (2,198) |
| PM | AH last 30 min +10 % | 6,254 | 2.74 | +12.46 | 4.47 / 2.58 | 2.41 (3,275) |
| PM | EWMA +10 % | 6,290 | 2.73 | +12.41 | 4.49 / 2.58 | 2.41 (3,293) |
| PM | EWMA +20 % | 4,943 | 2.83 | +13.95 | 4.42 / 2.68 | 2.42 (2,766) |

</details>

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

<details>
<summary>The full tables — `scripts/news/pm_ewma_report.py` — click to expand</summary>

**§49ay The stopped system with the EWMA +10 % gate, mc = 0**

225,684 setups ≥ EWMA + 0 %, 170 on busted days out; 67,747 at the +10 % gate on 30,402 ticker-days. PF per setup (n).

**The book at the +10 % gate**

| group | window | setups | ticker-days | PF stopped | PF no stop | mean % stopped | stopped out | net PF 0.3 % / 1 % | 2016–20 / 2021–23 / 2024–26 PF |
|---|---|---|---|---|---|---|---|---|---|
| AH | 04:00–07:00 | 3,449 | 1,840 | 1.96 | 3.22 | +5.98 | 64% | 1.89 / 1.73 | 1.46 / 3.02 / 1.85 |
| AH | 07:00–09:30 | 2,304 | 1,129 | 1.47 | 1.92 | +2.47 | 73% | 1.39 / 1.24 | 1.84 / 1.46 / 1.44 |
| AH | 09:30–12:00 | 3,714 | 1,760 | 1.48 | 1.64 | +2.29 | 64% | 1.40 / 1.24 | 2.07 / 1.82 / 1.23 |
| AH | all | 9,467 | 3,789 | 1.68 | 2.27 | +3.68 | 67% | 1.60 / 1.44 | 2.01 / 2.00 / 1.58 |
| PM | 04:00–07:00 | 6,296 | 3,773 | 1.78 | 2.74 | +4.90 | 58% | 1.71 / 1.57 | 1.66 / 2.96 / 1.67 |
| PM | 07:00–09:30 | 14,013 | 7,820 | 1.53 | 1.62 | +2.91 | 63% | 1.46 / 1.31 | 2.36 / 1.72 / 1.45 |
| PM | 09:30–12:00 | 37,971 | 17,970 | 1.25 | 1.24 | +0.79 | 69% | 1.15 / 0.94 | 1.42 / 1.33 / 1.16 |
| PM | all | 58,280 | 26,613 | 1.43 | 1.55 | +1.74 | 66% | 1.34 / 1.16 | 1.54 / 1.55 / 1.38 |

**The gate level (all windows before 12:00) — PF stopped · no stop (setups)**

| gate over the EWMA | AH | PM |
|---|---|---|
| +0 % | 1.59 · 2.12 (12,962) | 1.35 · 1.38 (212,552) |
| +5 % | 1.65 · 2.21 (11,069) | 1.40 · 1.47 (92,206) |
| +10 % | 1.68 · 2.27 (9,467) | 1.43 · 1.55 (58,280) |
| +15 % | 1.71 · 2.30 (8,088) | 1.46 · 1.59 (45,137) |
| +20 % | 1.74 · 2.31 (6,950) | 1.48 · 1.61 (37,365) |
| +30 % | 1.84 · 2.42 (5,118) | 1.51 · 1.61 (26,942) |
| +50 % | 2.08 · 3.03 (2,990) | 1.59 · 1.59 (15,538) |

**AH: the distance over the EWMA × the entry window — PF stopped (setups)**

|           | 04:00–07:00   | 07:00–09:30   | 09:30–12:00   |
|:----------|:--------------|:--------------|:--------------|
| +10…15 %  | 1.57 (555)    | 1.76 (282)    | 1.10 (542)    |
| +15…20 %  | 1.71 (445)    | 1.16 (240)    | 1.35 (453)    |
| +20…30 %  | 1.59 (704)    | 1.53 (439)    | 1.16 (689)    |
| +30…50 %  | 1.78 (815)    | 1.13 (553)    | 1.32 (760)    |
| +50…100 % | 2.30 (619)    | 1.54 (552)    | 1.75 (803)    |
| +100… %   | 3.54 (311)    | 1.89 (238)    | 1.96 (467)    |

Spearman ρ (distance, y): 04:00–07:00 +0.047 · 07:00–09:30 -0.098 · 09:30–12:00 -0.065 · 2024–26 before 07:00 +0.037

The same, NO stop:

|           | 04:00–07:00   | 07:00–09:30   | 09:30–12:00   |
|:----------|:--------------|:--------------|:--------------|
| +10…15 %  | 2.07 (555)    | 2.30 (282)    | 1.84 (542)    |
| +15…20 %  | 3.00 (445)    | 1.97 (240)    | 1.40 (453)    |
| +20…30 %  | 3.00 (704)    | 1.56 (439)    | 1.36 (689)    |
| +30…50 %  | 2.03 (815)    | 1.36 (553)    | 1.68 (760)    |
| +50…100 % | 4.89 (619)    | 2.13 (552)    | 1.58 (803)    |
| +100… %   | 27.67 (311)   | 3.79 (238)    | 2.04 (467)    |

**AH: the setup number × window (stopped)**

| setup   | 04:00–07:00   | 07:00–09:30   | 09:30–12:00   |
|:--------|:--------------|:--------------|:--------------|
| 1       | 1.86 (1,527)  | 1.53 (580)    | 1.37 (849)    |
| 2       | 2.06 (905)    | 1.33 (501)    | 1.44 (797)    |
| 3       | 2.08 (485)    | 1.42 (414)    | 1.42 (668)    |
| 4–5     | 1.87 (410)    | 1.47 (476)    | 1.66 (815)    |
| 6+      | 3.03 (122)    | 1.61 (333)    | 1.56 (585)    |

**AH: D's own move (D's close vs D−1's) × window (stopped)**

| dD        | 04:00–07:00   | 07:00–09:30   | 09:30–12:00   |
|:----------|:--------------|:--------------|:--------------|
| D ≤ −10 % | 1.84 (670)    | 1.57 (319)    | 1.17 (629)    |
| −10…0 %   | 2.15 (801)    | 1.51 (505)    | 1.42 (891)    |
| 0…+25 %   | 2.03 (1,241)  | 1.51 (883)    | 1.65 (1,318)  |
| ≥ +25 %   | 1.56 (672)    | 1.29 (573)    | 1.58 (836)    |

**AH, news era: a release in D's 16:00–20:00 × window (stopped)**

| release   | 04:00–07:00   | 07:00–09:30   | 09:30–12:00   |
|:----------|:--------------|:--------------|:--------------|
| False     | 1.92 (2,694)  | 1.37 (1,340)  | 1.30 (1,641)  |
| True      | 1.78 (423)    | 1.56 (325)    | 0.96 (582)    |

**PM: the distance over the EWMA × the entry window — PF stopped (setups)**

|           | 04:00–07:00   | 07:00–09:30   | 09:30–12:00   |
|:----------|:--------------|:--------------|:--------------|
| +10…15 %  | 1.22 (641)    | 1.52 (1,478)  | 1.04 (11,024) |
| +15…20 %  | 1.33 (696)    | 1.50 (1,494)  | 1.18 (5,582)  |
| +20…30 %  | 1.49 (1,270)  | 1.70 (2,507)  | 1.15 (6,646)  |
| +30…50 %  | 1.67 (1,656)  | 1.46 (3,112)  | 1.21 (6,636)  |
| +50…100 % | 2.13 (1,391)  | 1.52 (3,397)  | 1.35 (5,167)  |
| +100… %   | 2.60 (642)    | 1.49 (2,025)  | 1.54 (2,916)  |

Spearman ρ (distance, y): 04:00–07:00 +0.046 · 07:00–09:30 -0.097 · 09:30–12:00 -0.206 · 2024–26 before 07:00 +0.037

The same, NO stop:

|           | 04:00–07:00   | 07:00–09:30   | 09:30–12:00   |
|:----------|:--------------|:--------------|:--------------|
| +10…15 %  | 2.03 (641)    | 1.87 (1,478)  | 0.95 (11,024) |
| +15…20 %  | 2.57 (696)    | 1.57 (1,494)  | 1.08 (5,582)  |
| +20…30 %  | 2.93 (1,270)  | 2.01 (2,507)  | 1.19 (6,646)  |
| +30…50 %  | 2.37 (1,656)  | 1.72 (3,112)  | 1.36 (6,636)  |
| +50…100 % | 3.07 (1,391)  | 1.63 (3,397)  | 1.28 (5,167)  |
| +100… %   | 3.18 (642)    | 1.30 (2,025)  | 1.43 (2,916)  |

**PM: the setup number × window (stopped)**

| setup   | 04:00–07:00   | 07:00–09:30   | 09:30–12:00   |
|:--------|:--------------|:--------------|:--------------|
| 1       | 1.62 (3,642)  | 1.61 (7,007)  | 1.31 (11,972) |
| 2       | 1.89 (1,473)  | 1.54 (3,235)  | 1.21 (7,917)  |
| 3       | 2.23 (656)    | 1.33 (1,695)  | 1.16 (5,801)  |
| 4–5     | 2.49 (437)    | 1.28 (1,452)  | 1.28 (7,147)  |
| 6+      | 1.83 (88)     | 1.45 (624)    | 1.25 (5,134)  |

**PM: D's own move (D's close vs D−1's) × window (stopped)**

| dD        | 04:00–07:00   | 07:00–09:30   | 09:30–12:00   |
|:----------|:--------------|:--------------|:--------------|
| D ≤ −10 % | 1.95 (1,357)  | 1.53 (1,787)  | 1.29 (4,997)  |
| −10…0 %   | 1.80 (1,834)  | 1.50 (5,492)  | 1.24 (12,285) |
| 0…+25 %   | 1.58 (2,230)  | 1.55 (5,621)  | 1.19 (17,002) |
| ≥ +25 %   | 1.77 (794)    | 1.33 (1,024)  | 1.47 (3,495)  |

**PM, news era: a release in D's 16:00–20:00 × window (stopped)**

| release   | 04:00–07:00   | 07:00–09:30   | 09:30–12:00   |
|:----------|:--------------|:--------------|:--------------|
| False     | 1.66 (5,431)  | 1.47 (9,971)  | 1.19 (17,732) |
| True      | 3.04 (97)     | 1.90 (156)    | 1.03 (1,083)  |

**Concentration (the +10 % gate)**

- AH: setups per ticker-day median 2, p90 5, max 16; the worst ticker-day Σ -111 %; PF without the best 1 % of setups 1.55
- PM: setups per ticker-day median 1, p90 5, max 19; the worst ticker-day Σ -176 %; PF without the best 1 % of setups 1.29

**What the stop buys (the +10 % gate): the tail, stopped vs no stop**

| group | window | worst setup | worst ticker-day Σ | CVaR 1 % (mean of the worst 1 % of setups) | ticker-days Σ ≤ −100 % | PF without the best 1 % |
|---|---|---|---|---|---|---|
| AH | 04:00–07:00 | -44 · -295 | -102 · -1245 | -27 · -173 | 1 · 63 | 1.84 · 3.11 |
| AH | 07:00–09:30 | -30 · -260 | -113 · -1002 | -24 · -167 | 2 · 60 | 1.33 · 1.83 |
| AH | 09:30–12:00 | -27 · -243 | -94 · -614 | -22 · -127 | 0 · 75 | 1.36 · 1.55 |
| PM | 04:00–07:00 | -91 · -1780 | -137 · -3256 | -29 · -289 | 2 · 88 | 1.67 · 2.63 |
| PM | 07:00–09:30 | -40 · -1260 | -103 · -5428 | -25 · -254 | 1 · 276 | 1.41 · 1.54 |
| PM | 09:30–12:00 | -37 · -346 | -124 · -1213 | -21 · -109 | 1 · 407 | 1.10 · 1.14 |

(each cell: stopped · no stop)

**§49az The 07:00–09:30 setups by what the stock did BEFORE 07:00 (the +10 % gate) — PF stopped · no stop (setups)**

"over the gate before 07:00" = its 04:00–07:00 high ≥ 1.10 × the EWMA; "quiet" = < $10k traded 04:00–07:00 and under the gate.

| before 07:00 | AH | PM | PM, 2024–26 | PM, the day's first 07:00+ setup only |
|---|---|---|---|---|
| a setup before 07:00 | 1.57 · 1.83 (1,080) | 1.47 · 1.48 (1,297) | 1.47 · 1.42 (1,104) | 1.36 · 1.54 (607) |
| no setup, but over the gate before 07:00 | 1.60 · 1.83 (538) | 1.43 · 1.49 (2,455) | 1.27 · 1.28 (1,594) | 1.34 · 1.62 (1,369) |
| traded ≥ $10k before 07:00, under the gate | 1.16 · 2.13 (611) | 1.46 · 1.79 (3,289) | 1.38 · 1.77 (2,343) | 1.43 · 1.85 (1,896) |
| quiet before 07:00 (< $10k) | 1.59 · 2.57 (75) | 1.59 · 1.64 (6,972) | 1.52 · 1.62 (4,923) | 1.75 · 1.80 (3,948) |

**AH: the distance over the EWMA × before 07:00 (stopped · no stop)**

|           | a setup before 07:00   | no setup, but over the gate before 07:00   | traded ≥ $10k before 07:00, under the gate   | quiet before 07:00 (< $10k)   |
|:----------|:-----------------------|:-------------------------------------------|:---------------------------------------------|:------------------------------|
| +10…15 %  | 2.02 · 2.87 (68)       | 2.50 · 5.86 (54)                           | 1.43 · 1.71 (156)                            | 3.06 · 8.09 (4)               |
| +15…20 %  | 1.30 · 2.24 (87)       | 1.83 · 2.59 (48)                           | 0.82 · 1.58 (103)                            | 3.21 · 0.93 (2)               |
| +20…30 %  | 1.64 · 1.57 (192)      | 2.07 · 1.77 (87)                           | 1.14 · 1.40 (146)                            | 1.55 · 1.67 (14)              |
| +30…50 %  | 1.08 · 1.17 (303)      | 1.35 · 1.31 (140)                          | 1.03 · 2.75 (102)                            | 0.70 · 0.42 (8)               |
| +50…100 % | 1.60 · 2.00 (312)      | 1.47 · 1.69 (134)                          | 1.37 · 4.82 (80)                             | 1.72 · 3.11 (26)              |
| +100… %   | 2.57 · 4.25 (118)      | 1.41 · 2.27 (75)                           | 1.26 · 70.59 (24)                            | 1.72 · 7.13 (21)              |

**PM: the distance over the EWMA × before 07:00 (stopped · no stop)**

|           | a setup before 07:00   | no setup, but over the gate before 07:00   | traded ≥ $10k before 07:00, under the gate   | quiet before 07:00 (< $10k)   |
|:----------|:-----------------------|:-------------------------------------------|:---------------------------------------------|:------------------------------|
| +10…15 %  | 2.07 · 2.87 (87)       | 0.98 · 1.26 (175)                          | 1.52 · 1.88 (729)                            | 1.70 · 2.06 (487)             |
| +15…20 %  | 0.87 · 1.97 (60)       | 1.20 · 1.71 (226)                          | 1.22 · 1.30 (580)                            | 1.85 · 1.73 (628)             |
| +20…30 %  | 1.26 · 2.19 (136)      | 1.60 · 1.66 (446)                          | 1.53 · 2.07 (817)                            | 1.88 · 2.11 (1,108)           |
| +30…50 %  | 1.14 · 2.01 (220)      | 1.35 · 1.97 (609)                          | 1.52 · 1.96 (668)                            | 1.51 · 1.55 (1,615)           |
| +50…100 % | 1.74 · 2.53 (428)      | 1.52 · 1.45 (632)                          | 1.50 · 1.89 (373)                            | 1.48 · 1.52 (1,964)           |
| +100… %   | 1.43 · 0.91 (366)      | 1.52 · 1.14 (367)                          | 1.39 · 1.43 (122)                            | 1.51 · 1.57 (1,170)           |

**PM, under the gate before 07:00 (the last two rows above): the distance over the 07:00 PRICE instead (stopped · no stop)**

| distance over the 07:00 price   | PF stopped · no stop (setups)   |
|:--------------------------------|:--------------------------------|
| < +10 %                         | 2.33 · 2.29 (356)               |
| +10…20 %                        | 1.62 · 1.97 (1,819)             |
| +20…30 %                        | 1.63 · 1.74 (1,573)             |
| +30…50 %                        | 1.50 · 1.61 (1,875)             |
| +50…100 %                       | 1.40 · 1.78 (1,727)             |
| +100… %                         | 1.52 · 1.73 (889)               |

</details>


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

<details>
<summary>The full tables — `scripts/news/pm_ewma_release.py` — click to expand</summary>

**§49ba The setups by a release on D+1 before the setup (the +10 % gate, news era 2023-09-08 … 2026-11-27, 41,420 setups)**

PF stopped · no stop (setups). The release kind: an offering wins over earnings / guidance over other news when several precede the setup.

**AH**

| rel                         | 04:00–07:00         | 07:00–09:30         | 09:30–12:00         |
|:----------------------------|:--------------------|:--------------------|:--------------------|
| no release before the setup | 1.91 · 3.15 (3,074) | 1.47 · 1.82 (1,458) | 1.22 · 1.39 (2,016) |
| offering                    | 1.81 · inf (8)      | 1.16 · 1.45 (33)    | 2.03 · 1.05 (17)    |
| earnings / guidance         | 4.99 · inf (6)      | 0.68 · inf (5)      | 2.26 · 0.61 (17)    |
| other news                  | 0.99 · 0.77 (24)    | 1.00 · 1.01 (167)   | 1.28 · 1.52 (170)   | 

**AH, a release before the setup: the minutes from the day's first release to the setup**

| mins       | 04:00–07:00      | 07:00–09:30      | 09:30–12:00       |
|:-----------|:-----------------|:-----------------|:------------------|
| ≤ 30 min   | 1.91 · 1.74 (18) | 0.83 · 1.23 (96) | 0.82 · 22.45 (8)  |
| 30–120 min | 1.19 · 1.15 (15) | 1.13 · 1.02 (85) | 1.56 · 1.13 (78)  |
| > 120 min  | 0.00 · inf (5)   | 1.66 · 1.12 (24) | 1.37 · 1.30 (118) | 

**AH, no release before the setup: the distance over the EWMA × the window**

|           | 04:00–07:00        | 07:00–09:30       | 09:30–12:00       |
|:----------|:-------------------|:------------------|:------------------|
| +10…15 %  | 1.46 · 2.02 (493)  | 1.73 · 2.45 (183) | 0.86 · 1.38 (247) |
| +15…20 %  | 1.73 · 2.91 (408)  | 1.09 · 1.97 (160) | 1.07 · 0.99 (251) |
| +20…30 %  | 1.51 · 2.89 (623)  | 1.78 · 1.65 (283) | 0.74 · 1.04 (392) |
| +30…50 %  | 1.73 · 1.96 (730)  | 1.00 · 1.14 (332) | 0.97 · 1.47 (410) |
| +50…100 % | 2.34 · 5.11 (552)  | 1.44 · 1.88 (350) | 1.57 · 1.26 (431) |
| +100… %   | 3.39 · 27.29 (268) | 2.19 · 3.78 (150) | 1.85 · 2.13 (285) | 

**AH, with a release: the distance over the EWMA × the window**

|           | 04:00–07:00      | 07:00–09:30      | 09:30–12:00      |
|:----------|:-----------------|:-----------------|:-----------------|
| +10…15 %  | 0.00 · 0.76 (4)  | 1.29 · 1.32 (17) | 1.11 · 2.47 (34) |
| +15…20 %  | 1.65 · 21.82 (5) | 1.25 · 1.88 (18) | 1.36 · 1.30 (24) |
| +20…30 %  | 1.70 · 1.35 (10) | 0.58 · 0.99 (43) | 2.12 · 1.08 (39) |
| +30…50 %  | 1.27 · 0.84 (8)  | 0.89 · 0.71 (48) | 2.08 · 1.07 (37) |
| +50…100 % | 1.19 · 2.75 (8)  | 1.27 · 1.29 (49) | 1.18 · 1.12 (40) |
| +100… %   | 3.14 · inf (3)   | 1.21 · 1.70 (30) | 0.92 · 1.92 (30) | 

**PM**

| rel                         | 04:00–07:00         | 07:00–09:30         | 09:30–12:00          |
|:----------------------------|:--------------------|:--------------------|:---------------------|
| no release before the setup | 1.70 · 2.63 (4,743) | 1.38 · 1.82 (4,569) | 1.22 · 1.33 (14,311) |
| offering                    | 2.52 · 4.63 (87)    | 1.26 · 0.87 (668)   | 1.07 · 0.91 (575)    |
| earnings / guidance         | 1.50 · 3.51 (73)    | 1.24 · 1.90 (370)   | 1.10 · 1.18 (634)    |
| other news                  | 1.41 · 2.45 (610)   | 1.62 · 1.53 (4,514) | 1.13 · 0.95 (3,271)  | 

**PM, a release before the setup: the minutes from the day's first release to the setup**

| mins       | 04:00–07:00       | 07:00–09:30         | 09:30–12:00         |
|:-----------|:------------------|:--------------------|:--------------------|
| ≤ 30 min   | 1.30 · 2.18 (497) | 1.68 · 1.60 (3,454) | 1.68 · 1.01 (187)   |
| 30–120 min | 1.99 · 3.60 (235) | 1.30 · 1.20 (1,779) | 1.01 · 0.98 (1,477) |
| > 120 min  | 2.65 · 12.29 (38) | 1.29 · 1.09 (319)   | 1.15 · 0.94 (2,816) | 

**PM, no release before the setup: the distance over the EWMA × the window**

|           | 04:00–07:00         | 07:00–09:30       | 09:30–12:00         |
|:----------|:--------------------|:------------------|:--------------------|
| +10…15 %  | 1.14 · 1.98 (526)   | 1.43 · 1.77 (568) | 0.98 · 0.88 (4,368) |
| +15…20 %  | 1.36 · 2.93 (525)   | 1.04 · 1.59 (548) | 1.06 · 0.93 (1,982) |
| +20…30 %  | 1.47 · 2.80 (971)   | 1.46 · 2.06 (893) | 1.00 · 1.03 (2,482) |
| +30…50 %  | 1.66 · 2.27 (1,230) | 1.31 · 2.50 (973) | 1.12 · 1.49 (2,725) |
| +50…100 % | 1.98 · 2.93 (1,001) | 1.44 · 2.29 (982) | 1.44 · 1.70 (1,873) |
| +100… %   | 2.37 · 2.88 (490)   | 1.52 · 1.15 (605) | 1.71 · 1.76 (881)   | 

**PM, with a release: the distance over the EWMA × the window**

|           | 04:00–07:00       | 07:00–09:30         | 09:30–12:00       |
|:----------|:------------------|:--------------------|:------------------|
| +10…15 %  | 1.37 · 2.64 (52)  | 1.72 · 2.07 (580)   | 1.11 · 0.93 (791) |
| +15…20 %  | 1.06 · 3.16 (89)  | 2.07 · 1.44 (590)   | 1.19 · 0.99 (517) |
| +20…30 %  | 1.56 · 5.59 (167) | 1.73 · 1.79 (970)   | 1.15 · 1.10 (669) |
| +30…50 %  | 1.35 · 2.23 (225) | 1.42 · 1.59 (1,195) | 0.97 · 1.00 (851) |
| +50…100 % | 1.96 · 2.23 (169) | 1.54 · 1.32 (1,348) | 0.99 · 0.88 (930) |
| +100… %   | 1.51 · 2.38 (68)  | 1.30 · 1.13 (869)   | 1.36 · 0.96 (722) | 

**The share of setups with a release before them, by window**

| group | 04:00–07:00 | 07:00–09:30 | 09:30–12:00 |
|---|---|---|---|
| AH | 1% | 12% | 9% |
| PM | 14% | 55% | 24% |

</details>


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

<details>
<summary>The full tables — `scripts/news/pm_ewma_overlap.py` — click to expand</summary>

**§49bb The session-high short vs the news spike fade (news era, the +10 % gate: 41,420 setups; the fade: 871 first legs + 274 adds)**

**Our setups by the fade — PF stopped · no stop (setups)**

**AH**

| ov                                    | 04:00–07:00         | 07:00–09:30         | 09:30–12:00         |
|:--------------------------------------|:--------------------|:--------------------|:--------------------|
| a fade position open                  | 9.69 · inf (4)      | 2.15 · 17.72 (11)   | nan                 |
| no fade trade that day                | 1.91 · 3.13 (3,101) | 1.41 · 1.73 (1,640) | 1.23 · 1.37 (2,210) |
| the fade traded it that day, not open | 0.61 · 1.23 (7)     | 0.00 · 0.14 (12)    | 2.52 · 7.50 (10)    | 

**PM**

| ov                                    | 04:00–07:00         | 07:00–09:30         | 09:30–12:00          |
|:--------------------------------------|:--------------------|:--------------------|:---------------------|
| a fade position open                  | 0.88 · 1.59 (32)    | 1.79 · 1.28 (806)   | 1.22 · 0.82 (65)     |
| no fade trade that day                | 1.70 · 2.68 (5,447) | 1.46 · 1.67 (8,907) | 1.19 · 1.22 (18,500) |
| the fade traded it that day, not open | 0.46 · 0.70 (34)    | 1.08 · 0.94 (408)   | 1.26 · 1.06 (226)    | 

| group | 04:00–07:00 | 07:00–09:30 | 09:30–12:00 |
|---|---|---|---|
| AH: share with a fade position open | 0.1% | 0.7% | 0.0% |
| PM: share with a fade position open | 0.6% | 8.0% | 0.3% |

**The fade's trades by our setups — the fade's PF (trades)**

| | first legs | adds |
|---|---|---|
| our setup while the fade holds | 1.79 (620) | 1.50 (36) |
| our setup that day, not while held | 0.27 (86) | 2.53 (184) |
| no setup of ours that day | 3.20 (165) | 3.54 (54) |

</details>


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

<details>
<summary>The full tables — `scripts/news/pm_ewma_h20_report.py` — click to expand</summary>

**§49bc 20-minute-high setups and the slopes (105,515 setups at the +10 % gate, 298 on busted days out). PF stopped · no stop (setups)**

**At the session high vs below it (a 20-min high that stands 3 min)**

**AH**

| where                      | 04:00–07:00         | 07:00–09:30         | 09:30–12:00         |
|:---------------------------|:--------------------|:--------------------|:--------------------|
| at the session high        | 1.96 · 3.22 (3,449) | 1.47 · 1.92 (2,304) | 1.48 · 1.64 (3,714) |
| below 0–5 %                | 1.42 · 1.90 (407)   | 1.14 · 1.68 (527)   | 1.64 · 1.30 (898)   |
| below 5–10 %               | 1.82 · 2.20 (375)   | 1.65 · 2.06 (598)   | 1.50 · 1.36 (881)   |
| below 10–20 %              | 2.25 · 3.91 (499)   | 1.59 · 1.98 (831)   | 1.43 · 1.27 (1,338) |
| below 20–40 %              | 2.27 · 3.77 (272)   | 1.77 · 2.51 (529)   | 1.70 · 1.94 (1,116) |
| below ≥ 40 %               | 1.90 · 2.37 (43)    | 1.43 · 3.25 (120)   | 2.36 · 2.96 (234)   |
| all below the session high | 1.93 · 2.70 (1,597) | 1.54 · 2.08 (2,606) | 1.60 · 1.50 (4,468) | 

**AH by era (stopped)**

|                       | 04:00–07:00   | 07:00–09:30   | 09:30–12:00   |
|:----------------------|:--------------|:--------------|:--------------|
| below · 2016–23       | 3.67 (45)     | 2.02 (507)    | 1.81 (1,661)  |
| below · 2024–26       | 1.88 (1,552)  | 1.44 (2,099)  | 1.50 (2,807)  |
| at the high · 2016–23 | 2.98 (380)    | 1.54 (727)    | 1.92 (1,562)  |
| at the high · 2024–26 | 1.85 (3,069)  | 1.44 (1,577)  | 1.23 (2,152)  | 

**PM**

| where                      | 04:00–07:00         | 07:00–09:30          | 09:30–12:00          |
|:---------------------------|:--------------------|:---------------------|:---------------------|
| at the session high        | 1.78 · 2.74 (6,296) | 1.53 · 1.62 (14,013) | 1.25 · 1.24 (37,971) |
| below 0–5 %                | 1.82 · 1.86 (456)   | 1.30 · 1.54 (1,448)  | 1.11 · 1.02 (8,141)  |
| below 5–10 %               | 2.25 · 0.91 (362)   | 1.36 · 1.61 (1,286)  | 1.12 · 1.12 (4,450)  |
| below 10–20 %              | 2.26 · 1.65 (504)   | 1.29 · 1.71 (1,517)  | 1.38 · 1.48 (5,031)  |
| below 20–40 %              | 1.83 · 3.00 (354)   | 1.50 · 1.98 (944)    | 1.49 · 1.75 (3,285)  |
| below ≥ 40 %               | 2.15 · 1.81 (83)    | 2.20 · 3.21 (273)    | 1.78 · 1.91 (640)    |
| all below the session high | 2.04 · 1.62 (1,759) | 1.41 · 1.76 (5,470)  | 1.28 · 1.31 (21,570) | 

**PM by era (stopped)**

|                       | 04:00–07:00   | 07:00–09:30   | 09:30–12:00   |
|:----------------------|:--------------|:--------------|:--------------|
| below · 2016–23       | 6.26 (42)     | 1.68 (1,387)  | 1.36 (10,341) |
| below · 2024–26       | 1.97 (1,717)  | 1.35 (4,083)  | 1.23 (11,229) |
| at the high · 2016–23 | 2.95 (743)    | 1.82 (4,049)  | 1.37 (19,485) |
| at the high · 2024–26 | 1.67 (5,553)  | 1.45 (9,964)  | 1.16 (18,486) | 

**Below the session high: the distance over the EWMA × the window (stopped · no stop)**

**AH**

|           | 04:00–07:00        | 07:00–09:30       | 09:30–12:00         |
|:----------|:-------------------|:------------------|:--------------------|
| +10…20 %  | 1.62 · 3.14 (437)  | 1.31 · 1.46 (702) | 1.36 · 1.38 (1,308) |
| +20…30 %  | 1.60 · 1.32 (305)  | 1.62 · 2.30 (461) | 1.59 · 1.59 (855)   |
| +30…50 %  | 1.66 · 2.28 (398)  | 1.50 · 1.91 (583) | 1.55 · 1.45 (997)   |
| +50…100 % | 2.61 · 4.42 (339)  | 1.35 · 2.08 (601) | 1.51 · 1.14 (927)   |
| +100… %   | 2.72 · 10.82 (118) | 2.30 · 5.35 (259) | 2.62 · 3.82 (381)   | 

**PM**

|           | 04:00–07:00       | 07:00–09:30         | 09:30–12:00         |
|:----------|:------------------|:--------------------|:--------------------|
| +10…20 %  | 1.22 · 2.52 (195) | 1.24 · 1.90 (671)   | 1.27 · 1.24 (6,320) |
| +20…30 %  | 1.86 · 3.10 (259) | 1.21 · 1.91 (797)   | 1.11 · 1.24 (3,525) |
| +30…50 %  | 1.90 · 1.85 (531) | 1.32 · 1.56 (1,306) | 1.18 · 1.26 (4,597) |
| +50…100 % | 2.26 · 2.81 (500) | 1.37 · 1.95 (1,654) | 1.27 · 1.27 (4,563) |
| +100… %   | 2.55 · 0.81 (274) | 1.69 · 1.63 (1,042) | 1.59 · 1.52 (2,565) | 

**The slopes and the acceleration — quintiles (stopped PF; all setups, at and below the session high)**

s_W = the OLS slope of ln price over the last W s, % per min; a_W = the 3-min slope of s_W, (% per min) per min (> 0 = the rise ACCELERATING).

**s_300** — Spearman with y: AH 04:00–07:00 +0.035 · AH 07:00–09:30 +0.072 · AH 09:30–12:00 +0.048 · PM 04:00–07:00 +0.030 · PM 07:00–09:30 +0.004 · PM 09:30–12:00 +0.006

|                | q1 (lowest)          | q2                   | q3                   | q4                   | q5 (highest)         | q edges                     |
|:---------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------------|
| AH 04:00–07:00 | 1.74 · 3.20 (1,010)  | 2.16 · 3.25 (1,009)  | 1.97 · 2.64 (1,009)  | 2.13 · 2.67 (1,009)  | 1.92 · 3.60 (1,009)  | -0.54 / -0.01 / 0.42 / 1.15 |
| AH 07:00–09:30 | 1.54 · 2.17 (982)    | 1.60 · 1.97 (982)    | 1.41 · 2.12 (982)    | 1.47 · 1.66 (982)    | 1.45 · 2.14 (982)    | -0.54 / -0.1 / 0.24 / 0.73  |
| AH 09:30–12:00 | 1.52 · 1.71 (1,637)  | 1.48 · 1.67 (1,636)  | 1.63 · 1.58 (1,636)  | 1.50 · 1.37 (1,636)  | 1.60 · 1.51 (1,637)  | -0.81 / -0.22 / 0.12 / 0.62 |
| PM 04:00–07:00 | 1.69 · 2.59 (1,611)  | 1.75 · 1.99 (1,611)  | 1.87 · 1.90 (1,611)  | 1.98 · 2.76 (1,611)  | 1.90 · 2.80 (1,611)  | -0.93 / -0.2 / 0.35 / 1.12  |
| PM 07:00–09:30 | 1.52 · 1.84 (3,897)  | 1.48 · 1.71 (3,896)  | 1.47 · 1.72 (3,897)  | 1.54 · 1.60 (3,896)  | 1.49 · 1.48 (3,897)  | -0.72 / -0.13 / 0.24 / 0.88 |
| PM 09:30–12:00 | 1.32 · 1.37 (11,909) | 1.17 · 1.16 (11,908) | 1.19 · 1.13 (11,908) | 1.22 · 1.20 (11,908) | 1.32 · 1.34 (11,908) | -0.51 / -0.11 / 0.05 / 0.36 | 

**s_600** — Spearman with y: AH 04:00–07:00 -0.108 · AH 07:00–09:30 -0.147 · AH 09:30–12:00 -0.090 · PM 04:00–07:00 -0.062 · PM 07:00–09:30 -0.131 · PM 09:30–12:00 -0.178

|                | q1 (lowest)          | q2                   | q3                   | q4                   | q5 (highest)         | q edges                   |
|:---------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:--------------------------|
| AH 04:00–07:00 | 1.93 · 2.44 (1,010)  | 2.01 · 2.64 (1,009)  | 1.98 · 2.77 (1,009)  | 1.85 · 3.20 (1,009)  | 2.00 · 4.53 (1,009)  | 0.48 / 0.86 / 1.34 / 2.29 |
| AH 07:00–09:30 | 1.52 · 1.77 (982)    | 1.47 · 1.72 (982)    | 1.71 · 1.91 (982)    | 1.48 · 2.18 (982)    | 1.39 · 2.48 (982)    | 0.34 / 0.64 / 0.97 / 1.6  |
| AH 09:30–12:00 | 1.61 · 1.43 (1,637)  | 1.62 · 1.71 (1,636)  | 1.53 · 1.69 (1,636)  | 1.41 · 1.38 (1,636)  | 1.56 · 1.66 (1,637)  | 0.22 / 0.53 / 0.86 / 1.38 |
| PM 04:00–07:00 | 1.78 · 1.73 (1,611)  | 2.01 · 2.18 (1,611)  | 1.67 · 2.38 (1,611)  | 1.76 · 2.60 (1,611)  | 1.91 · 3.01 (1,611)  | 0.39 / 0.84 / 1.39 / 2.33 |
| PM 07:00–09:30 | 1.59 · 1.73 (3,897)  | 1.50 · 1.68 (3,896)  | 1.50 · 1.73 (3,897)  | 1.46 · 1.56 (3,896)  | 1.48 · 1.61 (3,897)  | 0.3 / 0.66 / 1.11 / 1.94  |
| PM 09:30–12:00 | 1.25 · 1.17 (11,909) | 1.18 · 1.07 (11,908) | 1.22 · 1.21 (11,908) | 1.33 · 1.30 (11,908) | 1.28 · 1.40 (11,908) | 0.11 / 0.29 / 0.55 / 1.01 | 

**s_900** — Spearman with y: AH 04:00–07:00 -0.117 · AH 07:00–09:30 -0.193 · AH 09:30–12:00 -0.118 · PM 04:00–07:00 -0.074 · PM 07:00–09:30 -0.152 · PM 09:30–12:00 -0.205

|                | q1 (lowest)          | q2                   | q3                   | q4                   | q5 (highest)         | q edges                   |
|:---------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:--------------------------|
| AH 04:00–07:00 | 1.85 · 2.58 (1,010)  | 2.02 · 2.54 (1,009)  | 1.94 · 2.70 (1,009)  | 1.93 · 3.22 (1,009)  | 2.01 · 4.59 (1,009)  | 0.43 / 0.76 / 1.22 / 2.12 |
| AH 07:00–09:30 | 1.65 · 1.67 (982)    | 1.48 · 1.88 (982)    | 1.41 · 1.99 (982)    | 1.51 · 1.93 (982)    | 1.47 · 2.61 (982)    | 0.33 / 0.57 / 0.87 / 1.4  |
| AH 09:30–12:00 | 1.45 · 1.38 (1,637)  | 1.58 · 1.50 (1,636)  | 1.65 · 1.58 (1,636)  | 1.63 · 1.55 (1,636)  | 1.45 · 1.74 (1,637)  | 0.28 / 0.51 / 0.81 / 1.26 |
| PM 04:00–07:00 | 1.90 · 1.78 (1,611)  | 1.85 · 2.08 (1,611)  | 1.75 · 2.89 (1,611)  | 1.67 · 2.41 (1,611)  | 1.93 · 2.84 (1,611)  | 0.42 / 0.8 / 1.27 / 2.19  |
| PM 07:00–09:30 | 1.64 · 1.83 (3,897)  | 1.51 · 1.82 (3,896)  | 1.48 · 1.56 (3,897)  | 1.42 · 1.55 (3,896)  | 1.50 · 1.61 (3,897)  | 0.32 / 0.64 / 1.04 / 1.83 |
| PM 09:30–12:00 | 1.23 · 1.12 (11,909) | 1.19 · 1.14 (11,908) | 1.30 · 1.22 (11,908) | 1.21 · 1.25 (11,908) | 1.33 · 1.42 (11,908) | 0.14 / 0.31 / 0.55 / 0.96 | 

**s_1200** — Spearman with y: AH 04:00–07:00 -0.107 · AH 07:00–09:30 -0.201 · AH 09:30–12:00 -0.117 · PM 04:00–07:00 -0.067 · PM 07:00–09:30 -0.150 · PM 09:30–12:00 -0.198

|                | q1 (lowest)          | q2                   | q3                   | q4                   | q5 (highest)         | q edges                   |
|:---------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:--------------------------|
| AH 04:00–07:00 | 1.82 · 2.49 (1,010)  | 1.87 · 2.62 (1,009)  | 1.92 · 2.47 (1,009)  | 1.89 · 3.14 (1,009)  | 2.15 · 5.39 (1,009)  | 0.32 / 0.63 / 1.07 / 1.93 |
| AH 07:00–09:30 | 1.55 · 1.75 (982)    | 1.62 · 1.92 (982)    | 1.53 · 1.84 (982)    | 1.31 · 1.96 (982)    | 1.54 · 2.57 (982)    | 0.25 / 0.46 / 0.72 / 1.18 |
| AH 09:30–12:00 | 1.46 · 1.49 (1,637)  | 1.52 · 1.40 (1,636)  | 1.63 · 1.57 (1,636)  | 1.68 · 1.57 (1,636)  | 1.45 · 1.72 (1,637)  | 0.23 / 0.43 / 0.68 / 1.08 |
| PM 04:00–07:00 | 1.96 · 1.76 (1,611)  | 1.80 · 2.27 (1,611)  | 1.63 · 3.00 (1,611)  | 1.68 · 2.19 (1,611)  | 2.00 · 2.88 (1,611)  | 0.36 / 0.69 / 1.13 / 1.99 |
| PM 07:00–09:30 | 1.60 · 1.80 (3,897)  | 1.46 · 1.75 (3,896)  | 1.44 · 1.49 (3,897)  | 1.49 · 1.61 (3,896)  | 1.51 · 1.66 (3,897)  | 0.27 / 0.56 / 0.93 / 1.68 |
| PM 09:30–12:00 | 1.20 · 1.14 (11,909) | 1.22 · 1.16 (11,908) | 1.22 · 1.21 (11,908) | 1.24 · 1.22 (11,908) | 1.35 · 1.43 (11,908) | 0.13 / 0.27 / 0.48 / 0.84 | 

**s_1500** — Spearman with y: AH 04:00–07:00 -0.100 · AH 07:00–09:30 -0.198 · AH 09:30–12:00 -0.108 · PM 04:00–07:00 -0.062 · PM 07:00–09:30 -0.142 · PM 09:30–12:00 -0.182

|                | q1 (lowest)          | q2                   | q3                   | q4                   | q5 (highest)         | q edges                   |
|:---------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:--------------------------|
| AH 04:00–07:00 | 2.00 · 2.90 (1,010)  | 1.79 · 1.91 (1,009)  | 1.70 · 3.06 (1,009)  | 1.94 · 3.16 (1,009)  | 2.21 · 5.37 (1,009)  | 0.23 / 0.53 / 0.94 / 1.81 |
| AH 07:00–09:30 | 1.48 · 1.85 (982)    | 1.65 · 1.61 (982)    | 1.52 · 2.21 (982)    | 1.42 · 1.94 (982)    | 1.48 · 2.49 (982)    | 0.18 / 0.38 / 0.61 / 1.02 |
| AH 09:30–12:00 | 1.54 · 1.43 (1,637)  | 1.47 · 1.43 (1,636)  | 1.58 · 1.59 (1,636)  | 1.70 · 1.64 (1,636)  | 1.45 · 1.67 (1,637)  | 0.16 / 0.34 / 0.57 / 0.92 |
| PM 04:00–07:00 | 2.00 · 1.71 (1,611)  | 1.60 · 2.32 (1,611)  | 1.70 · 2.73 (1,611)  | 1.76 · 2.34 (1,611)  | 2.00 · 2.94 (1,611)  | 0.29 / 0.6 / 1.01 / 1.86  |
| PM 07:00–09:30 | 1.61 · 1.81 (3,897)  | 1.42 · 1.79 (3,896)  | 1.38 · 1.51 (3,897)  | 1.49 · 1.47 (3,896)  | 1.57 · 1.75 (3,897)  | 0.22 / 0.49 / 0.84 / 1.55 |
| PM 09:30–12:00 | 1.23 · 1.19 (11,909) | 1.21 · 1.15 (11,908) | 1.24 · 1.20 (11,908) | 1.21 · 1.21 (11,908) | 1.35 · 1.43 (11,908) | 0.1 / 0.23 / 0.41 / 0.74  | 

**s_1800** — Spearman with y: AH 04:00–07:00 -0.097 · AH 07:00–09:30 -0.188 · AH 09:30–12:00 -0.097 · PM 04:00–07:00 -0.058 · PM 07:00–09:30 -0.133 · PM 09:30–12:00 -0.161

|                | q1 (lowest)          | q2                   | q3                   | q4                   | q5 (highest)         | q edges                   |
|:---------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:--------------------------|
| AH 04:00–07:00 | 1.99 · 2.71 (1,010)  | 1.73 · 2.20 (1,009)  | 1.83 · 2.74 (1,009)  | 1.81 · 3.09 (1,009)  | 2.27 · 5.44 (1,009)  | 0.16 / 0.46 / 0.84 / 1.71 |
| AH 07:00–09:30 | 1.56 · 1.76 (982)    | 1.47 · 1.75 (982)    | 1.55 · 1.96 (982)    | 1.38 · 2.36 (982)    | 1.55 · 2.24 (982)    | 0.12 / 0.3 / 0.53 / 0.89  |
| AH 09:30–12:00 | 1.53 · 1.54 (1,637)  | 1.47 · 1.34 (1,636)  | 1.58 · 1.51 (1,636)  | 1.64 · 1.61 (1,636)  | 1.50 · 1.75 (1,637)  | 0.09 / 0.27 / 0.49 / 0.81 |
| PM 04:00–07:00 | 2.00 · 1.52 (1,611)  | 1.58 · 2.77 (1,611)  | 1.67 · 2.50 (1,611)  | 1.76 · 2.70 (1,611)  | 2.02 · 2.87 (1,611)  | 0.22 / 0.53 / 0.93 / 1.74 |
| PM 07:00–09:30 | 1.56 · 1.83 (3,897)  | 1.46 · 1.71 (3,896)  | 1.32 · 1.57 (3,897)  | 1.53 · 1.47 (3,896)  | 1.58 · 1.73 (3,897)  | 0.17 / 0.43 / 0.77 / 1.43 |
| PM 09:30–12:00 | 1.22 · 1.24 (11,909) | 1.22 · 1.10 (11,908) | 1.25 · 1.24 (11,908) | 1.22 · 1.18 (11,908) | 1.34 · 1.43 (11,908) | 0.08 / 0.19 / 0.35 / 0.66 | 

**a_300** — Spearman with y: AH 04:00–07:00 +0.140 · AH 07:00–09:30 +0.216 · AH 09:30–12:00 +0.123 · PM 04:00–07:00 +0.127 · PM 07:00–09:30 +0.116 · PM 09:30–12:00 +0.168

|                | q1 (lowest)          | q2                   | q3                   | q4                   | q5 (highest)         | q edges                       |
|:---------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:------------------------------|
| AH 04:00–07:00 | 2.05 · 4.07 (1,010)  | 1.82 · 3.77 (1,009)  | 1.85 · 2.86 (1,009)  | 2.21 · 2.46 (1,009)  | 1.85 · 2.50 (1,009)  | -1.94 / -1 / -0.57 / -0.23    |
| AH 07:00–09:30 | 1.54 · 2.27 (982)    | 1.55 · 2.55 (982)    | 1.32 · 2.02 (982)    | 1.38 · 1.49 (982)    | 1.70 · 1.85 (982)    | -1.09 / -0.67 / -0.4 / -0.16  |
| AH 09:30–12:00 | 1.57 · 1.91 (1,637)  | 1.56 · 1.67 (1,636)  | 1.53 · 1.39 (1,636)  | 1.40 · 1.48 (1,636)  | 1.64 · 1.32 (1,637)  | -1.16 / -0.71 / -0.4 / -0.15  |
| PM 04:00–07:00 | 1.56 · 2.41 (1,611)  | 1.76 · 2.45 (1,611)  | 1.78 · 3.07 (1,611)  | 2.06 · 2.63 (1,611)  | 2.33 · 1.77 (1,611)  | -2.36 / -1.29 / -0.75 / -0.34 |
| PM 07:00–09:30 | 1.64 · 1.79 (3,897)  | 1.39 · 1.57 (3,896)  | 1.48 · 1.73 (3,897)  | 1.43 · 1.46 (3,896)  | 1.50 · 1.71 (3,897)  | -1.82 / -0.94 / -0.52 / -0.21 |
| PM 09:30–12:00 | 1.34 · 1.47 (11,909) | 1.21 · 1.27 (11,908) | 1.20 · 1.18 (11,908) | 1.16 · 1.03 (11,908) | 1.32 · 1.17 (11,908) | -0.85 / -0.44 / -0.21 / -0.07 | 

**a_600** — Spearman with y: AH 04:00–07:00 +0.085 · AH 07:00–09:30 +0.092 · AH 09:30–12:00 +0.063 · PM 04:00–07:00 +0.082 · PM 07:00–09:30 +0.058 · PM 09:30–12:00 +0.062

|                | q1 (lowest)          | q2                   | q3                   | q4                   | q5 (highest)         | q edges                      |
|:---------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:-----------------------------|
| AH 04:00–07:00 | 1.99 · 3.97 (1,010)  | 1.84 · 3.12 (1,009)  | 2.01 · 2.45 (1,009)  | 2.16 · 2.62 (1,009)  | 1.83 · 3.39 (1,009)  | -0.58 / -0.17 / -0.02 / 0.11 |
| AH 07:00–09:30 | 1.56 · 2.20 (982)    | 1.52 · 2.05 (982)    | 1.31 · 1.87 (982)    | 1.65 · 1.90 (982)    | 1.45 · 2.00 (982)    | -0.22 / -0.09 / 0.01 / 0.11  |
| AH 09:30–12:00 | 1.53 · 1.66 (1,637)  | 1.55 · 1.59 (1,636)  | 1.52 · 1.40 (1,636)  | 1.42 · 1.40 (1,636)  | 1.69 · 1.71 (1,637)  | -0.25 / -0.11 / -0.01 / 0.09 |
| PM 04:00–07:00 | 1.66 · 2.75 (1,611)  | 1.65 · 2.42 (1,611)  | 1.90 · 2.11 (1,611)  | 2.08 · 2.38 (1,611)  | 2.02 · 2.29 (1,611)  | -0.87 / -0.28 / -0.09 / 0.07 |
| PM 07:00–09:30 | 1.65 · 1.75 (3,897)  | 1.40 · 1.57 (3,896)  | 1.43 · 1.72 (3,897)  | 1.47 · 1.60 (3,896)  | 1.48 · 1.62 (3,897)  | -0.57 / -0.19 / -0.05 / 0.06 |
| PM 09:30–12:00 | 1.30 · 1.37 (11,909) | 1.22 · 1.21 (11,908) | 1.22 · 1.11 (11,908) | 1.18 · 1.15 (11,908) | 1.33 · 1.33 (11,908) | -0.18 / -0.06 / -0.01 / 0.04 | 

**s_300 × a_300 terciles (stopped · no stop)**

**AH 04:00–07:00**

| s_300      | decelerating      | steady            | accelerating      |
|:-----------|:------------------|:------------------|:------------------|
| flat       | 1.76 · 3.28 (802) | 1.82 · 3.37 (679) | 2.26 · 2.65 (201) |
| mid        | 2.02 · 5.04 (301) | 2.10 · 2.53 (640) | 2.16 · 2.33 (741) |
| steep rise | 2.34 · 4.67 (579) | 1.60 · 2.50 (363) | 1.84 · 2.78 (740) | 

**PM 04:00–07:00**

| s_300      | decelerating        | steady              | accelerating        |
|:-----------|:--------------------|:--------------------|:--------------------|
| flat       | 1.64 · 2.24 (1,421) | 1.69 · 2.98 (1,005) | 2.66 · 3.70 (259)   |
| mid        | 1.51 · 2.32 (457)   | 1.73 · 2.63 (997)   | 2.30 · 1.53 (1,231) |
| steep rise | 1.77 · 2.73 (807)   | 1.85 · 3.99 (683)   | 2.16 · 2.22 (1,195) | 

**PM 07:00–09:30**

| s_300      | decelerating        | steady              | accelerating        |
|:-----------|:--------------------|:--------------------|:--------------------|
| flat       | 1.54 · 1.83 (3,447) | 1.45 · 1.82 (2,449) | 1.39 · 1.45 (598)   |
| mid        | 1.44 · 1.69 (1,063) | 1.44 · 1.72 (2,363) | 1.58 · 1.64 (3,068) |
| steep rise | 1.72 · 1.62 (1,984) | 1.25 · 1.30 (1,682) | 1.46 · 1.60 (2,829) | 

**PM 09:30–12:00**

| s_300      | decelerating         | steady              | accelerating         |
|:-----------|:---------------------|:--------------------|:---------------------|
| flat       | 1.31 · 1.36 (12,343) | 1.16 · 1.19 (6,293) | 1.32 · 1.19 (1,211)  |
| mid        | 1.26 · 1.33 (2,692)  | 1.16 · 1.12 (7,068) | 1.06 · 0.91 (10,087) |
| steep rise | 1.27 · 1.49 (4,812)  | 1.33 · 1.26 (6,486) | 1.32 · 1.20 (8,549)  | 

</details>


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

<details>
<summary>The full tables — `scripts/news/pm_ewma_vol3_report.py` — click to expand</summary>

**§49bd The stall's volume (the last 3 min) vs the 30 / 60-min median — PF stopped · no stop (setups)**

r = ln((v3 + 1) / (the median 3-min block + 1)); quintiles within each group × window (all setups), so each row splits its own setups into fifths.

**r30**

|                | q1 (quietest stall)   | q2                   | q3                   | q4                   | q5 (busiest stall)   | q edges (v3 / median)         |
|:---------------|:----------------------|:---------------------|:---------------------|:---------------------|:---------------------|:------------------------------|
| AH 04:00–07:00 | 2.40 · 3.53 (1,010)   | 2.08 · 2.88 (1,009)  | 1.57 · 2.39 (1,009)  | 1.80 · 2.93 (1,009)  | 2.08 · 3.85 (1,009)  | 1.4× / 2.4× / 6× / 237766×    |
| 2016–23        | 6.41 (39)             | 4.27 (71)            | 2.80 (79)            | 2.77 (127)           | 2.48 (109)           |                               |
| 2024–26        | 2.29 (971)            | 1.94 (938)           | 1.47 (930)           | 1.67 (882)           | 2.03 (900)           |                               |
| AH 07:00–09:30 | 1.39 · 1.61 (982)     | 1.55 · 2.17 (982)    | 1.58 · 2.05 (982)    | 1.59 · 2.26 (982)    | 1.41 · 2.05 (982)    | 1.3× / 1.9× / 3.1× / 6.9×     |
| 2016–23        | 1.46 (209)            | 1.68 (265)           | 1.81 (270)           | 1.51 (242)           | 1.95 (248)           |                               |
| 2024–26        | 1.37 (773)            | 1.51 (717)           | 1.51 (712)           | 1.62 (740)           | 1.27 (734)           |                               |
| AH 09:30–12:00 | 1.77 · 1.45 (1,637)   | 1.67 · 1.69 (1,636)  | 1.34 · 1.34 (1,636)  | 1.49 · 1.73 (1,636)  | 1.55 · 1.63 (1,637)  | 1.1× / 1.6× / 2.6× / 8×       |
| 2016–23        | 2.10 (658)            | 1.94 (658)           | 1.56 (659)           | 1.78 (561)           | 2.02 (687)           |                               |
| 2024–26        | 1.59 (979)            | 1.52 (978)           | 1.21 (977)           | 1.36 (1,075)         | 1.27 (950)           |                               |
| PM 04:00–07:00 | 2.46 · 2.65 (1,611)   | 2.14 · 2.18 (1,611)  | 1.60 · 1.97 (1,611)  | 1.58 · 2.82 (1,611)  | 1.65 · 2.40 (1,611)  | 1.7× / 4.2× / 51.7× / 125332× |
| 2016–23        | 4.07 (98)             | 3.94 (170)           | 3.15 (177)           | 2.97 (161)           | 2.08 (179)           |                               |
| 2024–26        | 2.38 (1,513)          | 1.97 (1,441)         | 1.47 (1,434)         | 1.46 (1,450)         | 1.61 (1,432)         |                               |
| PM 07:00–09:30 | 1.41 · 1.56 (3,897)   | 1.47 · 1.71 (3,896)  | 1.39 · 1.52 (3,897)  | 1.45 · 1.79 (3,896)  | 1.70 · 1.72 (3,897)  | 1.4× / 2.5× / 8.7× / 1994.5×  |
| 2016–23        | 1.63 (1,062)          | 1.47 (1,366)         | 1.69 (1,248)         | 2.13 (919)           | 2.03 (841)           |                               |
| 2024–26        | 1.36 (2,835)          | 1.47 (2,530)         | 1.29 (2,649)         | 1.30 (2,977)         | 1.62 (3,056)         |                               |
| PM 09:30–12:00 | 1.20 · 1.10 (11,909)  | 1.27 · 1.19 (11,908) | 1.26 · 1.23 (11,908) | 1.25 · 1.28 (11,908) | 1.31 · 1.45 (11,908) | 1× / 1.4× / 2.4× / 9.1×       |
| 2016–23        | 1.19 (5,633)          | 1.23 (6,212)         | 1.26 (6,356)         | 1.39 (5,587)         | 1.58 (6,038)         |                               |
| 2024–26        | 1.21 (6,276)          | 1.30 (5,696)         | 1.25 (5,552)         | 1.16 (6,321)         | 1.12 (5,870)         |                               | 

**r60**

|                | q1 (quietest stall)   | q2                   | q3                   | q4                   | q5 (busiest stall)   | q edges (v3 / median)            |
|:---------------|:----------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------------------|
| AH 04:00–07:00 | 2.46 · 3.67 (1,010)   | 1.84 · 2.83 (1,009)  | 1.55 · 2.09 (1,009)  | 2.00 · 3.71 (1,009)  | 2.06 · 3.49 (1,009)  | 1.6× / 3.5× / 64.9× / 620353×    |
| 2016–23        | 5.90 (33)             | 4.62 (55)            | 2.00 (84)            | 3.33 (192)           | 2.36 (61)            |                                  |
| 2024–26        | 2.38 (977)            | 1.71 (954)           | 1.50 (925)           | 1.76 (817)           | 2.04 (948)           |                                  |
| AH 07:00–09:30 | 1.37 · 1.66 (982)     | 1.46 · 1.86 (982)    | 1.76 · 2.54 (982)    | 1.56 · 2.23 (982)    | 1.38 · 1.89 (982)    | 1.5× / 2.5× / 4.7× / 13×         |
| 2016–23        | 1.72 (167)            | 1.70 (268)           | 1.59 (261)           | 1.40 (275)           | 2.06 (263)           |                                  |
| 2024–26        | 1.31 (815)            | 1.38 (714)           | 1.82 (721)           | 1.61 (707)           | 1.19 (719)           |                                  |
| AH 09:30–12:00 | 1.48 · 1.32 (1,637)   | 1.70 · 1.52 (1,636)  | 1.43 · 1.42 (1,636)  | 1.49 · 1.75 (1,636)  | 1.61 · 1.77 (1,637)  | 1.1× / 2× / 4.9× / 16.4×         |
| 2016–23        | 1.73 (605)            | 2.05 (697)           | 1.74 (585)           | 1.81 (592)           | 1.94 (744)           |                                  |
| 2024–26        | 1.36 (1,032)          | 1.50 (939)           | 1.29 (1,051)         | 1.33 (1,044)         | 1.38 (893)           |                                  |
| PM 04:00–07:00 | 2.36 · 2.03 (1,611)   | 1.99 · 2.31 (1,611)  | 1.66 · 2.31 (1,611)  | 1.74 · 2.72 (1,611)  | 1.62 · 2.71 (1,611)  | 2.4× / 19.2× / 6891.4× / 442716× |
| 2016–23        | 4.08 (75)             | 4.40 (163)           | 3.04 (143)           | 2.72 (290)           | 2.13 (114)           |                                  |
| 2024–26        | 2.30 (1,536)          | 1.79 (1,448)         | 1.56 (1,468)         | 1.58 (1,321)         | 1.59 (1,497)         |                                  |
| PM 07:00–09:30 | 1.29 · 1.57 (3,897)   | 1.47 · 1.59 (3,896)  | 1.41 · 1.60 (3,897)  | 1.61 · 1.92 (3,896)  | 1.62 · 1.62 (3,897)  | 1.8× / 4.7× / 105.8× / 275858×   |
| 2016–23        | 1.25 (986)            | 1.47 (1,418)         | 2.18 (1,234)         | 2.05 (894)           | 1.86 (904)           |                                  |
| 2024–26        | 1.29 (2,911)          | 1.46 (2,478)         | 1.17 (2,663)         | 1.51 (3,002)         | 1.57 (2,993)         |                                  |
| PM 09:30–12:00 | 1.15 · 1.12 (11,909)  | 1.31 · 1.20 (11,908) | 1.22 · 1.18 (11,908) | 1.30 · 1.35 (11,908) | 1.29 · 1.41 (11,908) | 1× / 1.8× / 5.1× / 23.4×         |
| 2016–23        | 1.05 (5,408)          | 1.27 (6,239)         | 1.25 (6,079)         | 1.47 (6,156)         | 1.54 (5,944)         |                                  |
| 2024–26        | 1.23 (6,501)          | 1.33 (5,669)         | 1.20 (5,829)         | 1.17 (5,752)         | 1.11 (5,964)         |                                  | 

**r30 terciles × where the high is (stopped · no stop)**

**AH 04:00–07:00**

| kind                | quiet stall       | mid               | busy stall          |
|:--------------------|:------------------|:------------------|:--------------------|
| at the session high | 2.36 · 4.56 (800) | 1.70 · 2.19 (994) | 1.97 · 3.64 (1,655) |
| 0–10 % below        | 1.90 · 1.92 (447) | 1.30 · 2.14 (321) | 1.25 · 36.97 (15)   |
| ≥ 10 % below        | 2.46 · 3.86 (435) | 2.11 · 3.92 (367) | 0.54 · 0.43 (12)    | 

**AH 07:00–09:30**

| kind                | quiet stall       | mid               | busy stall        |
|:--------------------|:------------------|:------------------|:------------------|
| at the session high | 1.46 · 1.78 (694) | 1.69 · 2.07 (687) | 1.35 · 1.91 (923) |
| 0–10 % below        | 1.24 · 1.61 (393) | 1.43 · 2.16 (432) | 1.51 · 1.87 (301) |
| ≥ 10 % below        | 1.75 · 2.08 (550) | 1.53 · 2.06 (517) | 1.64 · 2.83 (413) | 

**AH 09:30–12:00**

| kind                | quiet stall         | mid                 | busy stall          |
|:--------------------|:--------------------|:--------------------|:--------------------|
| at the session high | 1.89 · 1.94 (1,107) | 1.29 · 1.34 (1,235) | 1.43 · 1.77 (1,372) |
| 0–10 % below        | 1.58 · 1.28 (634)   | 1.43 · 1.17 (592)   | 1.68 · 1.55 (554)   |
| ≥ 10 % below        | 1.57 · 1.34 (986)   | 1.79 · 1.79 (900)   | 1.54 · 1.80 (802)   | 

**PM 04:00–07:00**

| kind                | quiet stall         | mid                 | busy stall          |
|:--------------------|:--------------------|:--------------------|:--------------------|
| at the session high | 2.50 · 3.40 (1,440) | 1.62 · 2.38 (2,172) | 1.64 · 2.70 (2,684) |
| 0–10 % below        | 2.33 · 1.39 (571)   | 1.46 · 1.01 (246)   | inf · inf (1)       |
| ≥ 10 % below        | 2.18 · 1.91 (674)   | 1.85 · 2.42 (267)   | nan                 | 

**PM 07:00–09:30**

| kind                | quiet stall         | mid                 | busy stall          |
|:--------------------|:--------------------|:--------------------|:--------------------|
| at the session high | 1.40 · 1.40 (3,550) | 1.42 · 1.58 (4,082) | 1.63 · 1.79 (6,381) |
| 0–10 % below        | 1.42 · 1.57 (1,554) | 1.32 · 1.57 (1,116) | 0.62 · 1.82 (66)    |
| ≥ 10 % below        | 1.47 · 2.13 (1,390) | 1.47 · 1.74 (1,296) | 1.35 · 3.64 (48)    | 

**PM 09:30–12:00**

| kind                | quiet stall          | mid                  | busy stall           |
|:--------------------|:---------------------|:---------------------|:---------------------|
| at the session high | 1.27 · 1.08 (11,400) | 1.21 · 1.19 (12,585) | 1.28 · 1.35 (13,986) |
| 0–10 % below        | 1.05 · 0.93 (5,610)  | 1.10 · 1.09 (3,875)  | 1.17 · 1.18 (3,129)  |
| ≥ 10 % below        | 1.53 · 1.63 (2,837)  | 1.43 · 1.49 (3,387)  | 1.43 · 1.75 (2,732)  | 

</details>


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

<details>
<summary>The full tables — `scripts/news/pm_ewma_fit.py` — click to expand</summary>

**§49be Distance, setup number and stall volume fitted together — sizing for entries 04:00–07:00**

Sized PF (Σ size·y); Δ PF vs flat [90 %] · share > 0 (paired day bootstrap). (1) odd vs even years cross-fit; (2) fit 2016–23 → apply 2024–26.

**PM 04:00–07:00 — 8,055 setups on 1,061 days (2016–23 785, 2024–26 7,270)**

Spearman between the terms: dist/setup +0.43 · dist/stall -0.35 · setup/stall -0.74

**(1) odd / even years**

| sizing | sized PF | Δ vs flat [90 %] · share > 0 | Δ vs dist + setup · share > 0 | 2016–23 / 2024–26 sized PF | mean size | the terms' p / W / L × per sd |
|---|---|---|---|---|---|---|
| flat | 1.816 | +0.000 [+0.000, +0.000] · 0 % | -0.179 · 0 % | 3.07 / 1.72 | 0.87 |  |
| dist | 2.005 | +0.189 [+0.142, +0.242] · 100 % | +0.010 · 80 % | 3.48 / 1.88 | 0.82 | dist 0.99/1.29/1.09 |
| setup | 1.880 | +0.064 [+0.029, +0.100] · 100 % | -0.116 · 0 % | 3.23 / 1.79 | 0.93 | setup 0.87/1.14/0.83 |
| stall | 1.854 | +0.038 [+0.012, +0.065] · 99 % | -0.141 · 0 % | 3.21 / 1.76 | 0.92 | stall 1.11/0.91/1.21 |
| dist + setup | 1.995 | +0.179 [+0.130, +0.236] · 100 % | +0.000 · 0 % | 3.50 / 1.87 | 0.87 | dist 1.06/1.28/1.22, setup 0.85/1.01/0.76 |
| dist + stall | 1.996 | +0.180 [+0.131, +0.236] · 100 % | +0.001 · 54 % | 3.53 / 1.87 | 0.86 | dist 1.02/1.29/1.16, stall 1.12/0.99/1.25 |
| setup + stall | 1.879 | +0.063 [+0.027, +0.100] · 100 % | -0.116 · 0 % | 3.27 / 1.79 | 0.94 | setup 0.89/1.13/0.90, stall 1.03/0.99/1.14 |
| dist + setup + stall | 1.995 | +0.179 [+0.128, +0.237] · 100 % | -0.000 · 49 % | 3.54 / 1.87 | 0.87 | dist 1.06/1.28/1.22, setup 0.87/1.00/0.82, stall 1.03/1.00/1.14 |

**(2) 2016–23 → 2024–26**

| sizing | sized PF | Δ vs flat [90 %] · share > 0 | Δ vs dist + setup · share > 0 | 2016–23 / 2024–26 sized PF | mean size | the terms' p / W / L × per sd |
|---|---|---|---|---|---|---|
| flat | 1.722 | +0.000 [+0.000, +0.000] · 0 % | -0.066 · 0 % | — / 1.72 | 2.00 |  |
| dist | 1.775 | +0.053 [+0.040, +0.069] · 100 % | -0.012 · 1 % | — / 1.78 | 1.68 | dist 1.24/1.26/1.28 |
| setup | 1.743 | +0.021 [+0.013, +0.030] · 100 % | -0.045 · 0 % | — / 1.74 | 1.85 | setup 0.92/1.13/0.81 |
| stall | 1.736 | +0.015 [-0.002, +0.032] · 92 % | -0.051 · 0 % | — / 1.74 | 1.79 | stall 1.02/0.89/1.13 |
| dist + setup | 1.788 | +0.066 [+0.050, +0.084] · 100 % | +0.000 · 0 % | — / 1.79 | 1.72 | dist 1.30/1.25/1.32, setup 0.86/1.03/0.77 |
| dist + stall | 1.781 | +0.060 [+0.040, +0.081] · 100 % | -0.006 · 22 % | — / 1.78 | 1.70 | dist 1.27/1.25/1.34, stall 1.09/0.96/1.22 |
| setup + stall | 1.743 | +0.022 [+0.007, +0.038] · 99 % | -0.044 · 0 % | — / 1.74 | 1.79 | setup 0.91/1.09/0.83, stall 0.98/0.93/1.05 |
| dist + setup + stall | 1.788 | +0.066 [+0.045, +0.089] · 100 % | +0.000 · 53 % | — / 1.79 | 1.69 | dist 1.30/1.25/1.35, setup 0.86/1.02/0.82, stall 1.02/0.96/1.13 |

**AH 04:00–07:00 — 5,046 setups on 868 days (2016–23 425, 2024–26 4,621)**

Spearman between the terms: dist/setup +0.40 · dist/stall -0.27 · setup/stall -0.69

**(1) odd / even years**

| sizing | sized PF | Δ vs flat [90 %] · share > 0 | Δ vs dist + setup · share > 0 | 2016–23 / 2024–26 sized PF | mean size | the terms' p / W / L × per sd |
|---|---|---|---|---|---|---|
| flat | 1.901 | +0.000 [+0.000, +0.000] · 0 % | -0.219 · 0 % | 2.99 / 1.82 | 1.04 |  |
| dist | 2.124 | +0.223 [+0.164, +0.287] · 100 % | +0.005 · 82 % | 3.63 / 2.01 | 0.97 | dist 1.14/1.20/1.08 |
| setup | 1.931 | +0.030 [+0.006, +0.054] · 98 % | -0.189 · 0 % | 3.11 / 1.86 | 1.09 | setup 0.83/1.03/0.77 |
| stall | 1.896 | -0.005 [-0.013, +0.003] · 15 % | -0.224 · 0 % | 2.94 / 1.82 | 1.05 | stall 1.23/0.99/1.25 |
| dist + setup | 2.120 | +0.219 [+0.160, +0.280] · 100 % | +0.000 · 0 % | 3.62 / 2.01 | 0.99 | dist 1.24/1.20/1.22, setup 0.77/0.98/0.72 |
| dist + stall | 2.129 | +0.229 [+0.169, +0.292] · 100 % | +0.010 · 82 % | 3.50 / 2.02 | 0.96 | dist 1.20/1.21/1.15, stall 1.28/1.04/1.29 |
| setup + stall | 1.944 | +0.043 [+0.015, +0.072] · 100 % | -0.176 · 0 % | 2.97 / 1.88 | 1.08 | setup 0.91/1.04/0.83, stall 1.16/1.01/1.12 |
| dist + setup + stall | 2.143 | +0.242 [+0.179, +0.307] · 100 % | +0.023 · 97 % | 3.57 / 2.04 | 0.98 | dist 1.25/1.21/1.22, setup 0.84/1.00/0.77, stall 1.16/1.04/1.12 |

**(2) 2016–23 → 2024–26**

| sizing | sized PF | Δ vs flat [90 %] · share > 0 | Δ vs dist + setup · share > 0 | 2016–23 / 2024–26 sized PF | mean size | the terms' p / W / L × per sd |
|---|---|---|---|---|---|---|
| flat | 1.855 | +0.000 [+0.000, +0.000] · 0 % | -0.055 · 0 % | — / 1.86 | 2.00 |  |
| dist | 1.924 | +0.069 [+0.043, +0.095] · 100 % | +0.014 · 93 % | — / 1.92 | 1.61 | dist 1.29/1.17/1.11 |
| setup | 1.870 | +0.015 [+0.005, +0.027] · 99 % | -0.040 · 0 % | — / 1.87 | 1.87 | setup 0.88/1.12/0.76 |
| stall | 1.840 | -0.015 [-0.036, +0.005] · 12 % | -0.071 · 0 % | — / 1.84 | 1.84 | stall 1.04/0.93/1.20 |
| dist + setup | 1.910 | +0.055 [+0.033, +0.078] · 100 % | +0.000 · 0 % | — / 1.91 | 1.74 | dist 1.40/1.15/1.23, setup 0.78/1.04/0.71 |
| dist + stall | 1.893 | +0.038 [+0.014, +0.062] · 100 % | -0.018 · 0 % | — / 1.89 | 1.71 | dist 1.37/1.17/1.24, stall 1.17/1.00/1.29 |
| setup + stall | 1.851 | -0.004 [-0.021, +0.014] · 35 % | -0.060 · 0 % | — / 1.85 | 1.85 | setup 0.87/1.10/0.78, stall 0.97/0.98/1.07 |
| dist + setup + stall | 1.898 | +0.043 [+0.021, +0.066] · 100 % | -0.012 · 0 % | — / 1.90 | 1.76 | dist 1.42/1.16/1.28, setup 0.81/1.06/0.76, stall 1.06/1.03/1.14 |

</details>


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

<details>
<summary>The full tables — `scripts/news/dawnfader_seq.py` — click to expand</summary>

**§49bf DawnFader — one position per ticker (entries 04:00–07:00, the +10 % EWMA gate)**

Per leg: PF, mean %. mc = 0 = every setup its own trade (the research so far); seq = one position per ticker. Busted days out.

| group | setups | mc = 0: setups · PF | seq: legs · ticker-days · legs / day | seq PF | seq mean % | net PF 0.3 % / 1 % | 2016–23 / 2024–26 PF | worst ticker-day Σ % | stopped | seq PF distance-sized | days with a leg · mean legs a day |
|---|---|---|---|---|---|---|---|---|---|---|---|
| AH | (A) session highs | 3,449 · 1.96 | 3,247 · 1,840 · 1.76 | 1.97 | +6.04 | 1.89 / 1.73 | 2.99 / 1.85 | -93 | 64% | 2.12 | 865 · 3.8 |
| AH | (B) every 20-min high | 5,046 · 1.95 | 3,426 · 1,873 · 1.83 | 1.95 | +5.89 | 1.87 / 1.71 | 2.98 / 1.83 | -93 | 65% | 2.12 | 868 · 3.9 |
| AH | (C) session highs + ≥ 10 % below | 4,263 · 2.00 | 3,301 · 1,848 · 1.79 | 1.97 | +6.05 | 1.89 / 1.73 | 3.00 / 1.85 | -93 | 64% | 2.14 | 866 · 3.8 |
| PM | (A) session highs | 6,296 · 1.78 | 5,929 · 3,773 · 1.57 | 1.77 | +4.88 | 1.70 / 1.56 | 2.94 / 1.65 | -137 | 57% | 1.95 | 1,054 · 5.6 |
| PM | (B) every 20-min high | 8,055 · 1.82 | 6,240 · 3,833 · 1.63 | 1.77 | +4.85 | 1.70 / 1.56 | 2.99 / 1.65 | -170 | 58% | 1.95 | 1,061 · 5.9 |
| PM | (C) session highs + ≥ 10 % below | 7,237 · 1.81 | 6,066 · 3,790 · 1.60 | 1.76 | +4.84 | 1.69 / 1.55 | 2.94 / 1.64 | -165 | 58% | 1.93 | 1,057 · 5.7 |

**The chosen book — (C) — by the distance over the EWMA (seq, stopped PF · legs)**

|           | AH         | PM           |
|:----------|:-----------|:-------------|
| +10…15 %  | 1.57 (551) | 1.22 (626)   |
| +15…20 %  | 1.67 (433) | 1.35 (664)   |
| +20…30 %  | 1.64 (668) | 1.52 (1,198) |
| +30…50 %  | 1.79 (761) | 1.61 (1,595) |
| +50…100 % | 2.29 (586) | 2.09 (1,345) |
| +100… %   | 3.55 (302) | 2.51 (638)   | 

**The chosen book (C), both groups together — by year (seq, flat)**

| year | legs | ticker-days | PF | Σ % | mean legs a day | the best day Σ % / the worst |
|---|---|---|---|---|---|---|
| 2020 | 11 | 10 | 1.53 | 44 | 1.2 | 53 / -22 |
| 2021 | 295 | 213 | 2.74 | 2,616 | 2.4 | 120 / -72 |
| 2022 | 192 | 154 | 2.99 | 1,763 | 1.8 | 114 / -43 |
| 2023 | 591 | 442 | 3.10 | 6,536 | 3.0 | 245 / -46 |
| 2024 | 2,018 | 1,190 | 1.75 | 10,123 | 8.1 | 223 / -97 |
| 2025 | 2,976 | 1,711 | 1.76 | 13,988 | 11.9 | 238 / -130 |
| 2026 | 3,284 | 1,918 | 1.66 | 14,234 | 13.3 | 333 / -166 |

All: 9,367 legs, PF 1.83, distance-sized 2.02; concurrent positions at a time (04:00–07:00 entries, held to the exit): max 19

</details>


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

<details>
<summary>The full tables — `scripts/news/dawnfader_borrow.py` — click to expand</summary>

**§49bg DawnFader's borrow — IBKR (iBorrowDesk), the state the evening before (causal for a 04:00–07:00 entry)**

9,367 legs on 5,638 ticker-days. PF · mean % (legs, ticker-days).

| the evening before | AH | PM | all | 2024–26 | share of legs |
|---|---|---|---|---|---|
| ≥ $25k | 1.92 · +5.7 % (1,889 legs, 1,048 days) | 1.65 · +4.1 % (3,924 legs, 2,431 days) | 1.74 · +4.6 % (5,813 legs, 3,479 days) | 1.63 · +4.1 % (5,150 legs, 2,983 days) | 62% |
| $5k–25k | 1.69 · +5.1 % (290 legs, 187 days) | 1.88 · +6.1 % (487 legs, 327 days) | 1.80 · +5.7 % (777 legs, 514 days) | 1.65 · +4.8 % (691 legs, 446 days) | 8% |
| < $5k the evening before | 1.90 · +5.9 % (229 legs, 132 days) | 1.98 · +6.4 % (298 legs, 192 days) | 1.94 · +6.2 % (527 legs, 324 days) | 1.88 · +5.8 % (476 legs, 284 days) | 6% |
| none the evening before | 2.00 · +5.8 % (394 legs, 221 days) | 1.94 · +5.6 % (648 legs, 424 days) | 1.96 · +5.7 % (1,042 legs, 645 days) | 1.85 · +5.1 % (901 legs, 546 days) | 11% |
| new line (no evening snapshot) | 2.24 · +7.6 % (11 legs, 8 days) | 15.75 · +28.4 % (18 legs, 15 days) | 6.82 · +20.5 % (29 legs, 23 days) | 9.20 · +23.0 % (27 legs, 22 days) | 0% |
| no IBKR data | 2.40 · +8.0 % (488 legs, 276 days) | 1.93 · +6.0 % (691 legs, 434 days) | 2.11 · +6.9 % (1,179 legs, 710 days) | 1.89 · +5.8 % (1,033 legs, 590 days) | 13% |

**Borrowable the evening before (any shares): 76% of legs, PF 1.76 vs the rest 2.08; the whole book 1.83.**

**The lookahead the 08:50 snapshot would add (shown, never used)**

| evening before → 08:50 | legs | PF |
|---|---|---|
| available → still available | 2,589 | 2.35 |
| available → 0 by 08:50 (borrowed out) | 4,528 | 1.51 |
| none → available by 08:50 | 127 | 4.32 |
| none → none | 944 | 1.84 |

**The fee (annual %, the hard-to-borrow marker; a same-day cover pays none) — borrowable the evening before**

| fee | legs | PF |
|---|---|---|
| < 5 % | 748 | 1.72 |
| 5–20 % | 1,428 | 1.80 |
| 20–50 % | 1,360 | 1.74 |
| 50–100 % | 1,223 | 1.96 |
| ≥ 100 % | 2,358 | 1.66 |

**By year — the borrowable share and PF**

| year | legs | borrowable the evening before | PF borrowable | PF not | ≥ $25k share |
|---|---|---|---|---|---|
| 2020 | 11 | 82% | 1.40 | 2.69 | 82% |
| 2021 | 295 | 73% | 2.61 | 3.16 | 66% |
| 2022 | 192 | 73% | 2.79 | 3.50 | 64% |
| 2023 | 591 | 73% | 2.91 | 3.77 | 57% |
| 2024 | 2,018 | 77% | 1.64 | 2.09 | 65% |
| 2025 | 2,976 | 73% | 1.75 | 1.79 | 62% |
| 2026 | 3,284 | 79% | 1.59 | 1.94 | 60% |

</details>


## §49bh — DawnFader's real premarket fills (2026-12-26)

User: *"Commit the research and run the premarket fill sim."* `scripts/news/dawnfader_fill.py` + `dawnfader_fill_report.py` → the full tables below.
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

<details>
<summary>The full tables — `scripts/news/dawnfader_fill_report.py` — click to expand</summary>

**§49bh DawnFader's real premarket fills — 8,278 legs (2024–26), entries 04:00–07:00**

At the signal: the spread median 55 bp (p25 29, p75 96, p90 168); the quote age median 0.2 s. The model's PF on these legs 1.72.

**The entry rules (the exit: the ratchet cover — 3 s steps, the ask after 60 s on a stop / 300 s on a time exit)**

| entry | filled (any) | filled shares | seconds to fill (median) | taker share | entry vs the model (median bp, + = higher = better) | real PF | the model on the same legs | real mean % | model mean % |
|---|---|---|---|---|---|---|---|---|---|
| step 3s|100bp | 98% | 96% | 7.9 | 16% | +1 | **1.70** | 1.64 | +4.31 | +4.13 |
| step 3s|500bp | 100% | 99% | 7.9 | 17% | -3 | **1.66** | 1.70 | +4.30 | +4.54 |
| step 1s|500bp | 100% | 99% | 5.1 | 24% | -6 | **1.66** | 1.71 | +4.29 | +4.56 |
| peg inside|500bp | 100% | 100% | 2.8 | 0% | -27 | **1.68** | 1.71 | +4.44 | +4.61 |
| join ask|100bp | 90% | 85% | 13.7 | 0% | +42 | **1.73** | 1.49 | +4.19 | +3.18 |
| take bid|500bp | 100% | 100% | 1.3 | 100% | -25 | **1.48** | 1.71 | +3.44 | +4.62 |

**The OMS's ratchet (step 3 s, floor −500 bp) by slice — real PF / model PF (legs)**

| slice | ratchet cover: PF real / model (legs) | mean % real / model | cover TAKEN at the ask: PF · mean % | spread at entry (median bp) |
|---|---|---|---|---|
| all | 1.66 / 1.70 (8,252) | +4.30 / +4.54 | 1.57 · +3.81 | 55 |
| stopped (the cover at the trigger) | 0.00 / 0.00 (5,017) | -10.62 / -10.58 | 0.00 · -10.93 | 52 |
| time exit (11:00+ up-halt / 15:00) | 287.59 / 402.25 (3,235) | +27.47 / +27.98 | 189.28 · +26.70 | 60 |
| AH | 1.88 / 1.85 (2,927) | +5.40 / +5.32 | 1.73 · +4.75 | 47 |
| PM | 1.55 / 1.63 (5,325) | +3.70 / +4.11 | 1.48 · +3.30 | 60 |
| < $1 | 1.87 / 1.79 (3,084) | +5.26 / +5.00 | 1.50 · +3.52 | 43 |
| $1–5 | 1.37 / 1.49 (3,413) | +2.65 / +3.30 | 1.45 · +3.05 | 59 |
| ≥ $5 | 1.97 / 2.03 (1,755) | +5.84 / +6.14 | 1.97 · +5.82 | 70 |
| 04:00–05:00 | 1.77 / 1.77 (4,147) | +5.06 / +5.14 | 1.60 · +4.24 | 55 |
| 05:00–06:00 | 1.65 / 1.68 (2,009) | +4.14 / +4.34 | 1.55 · +3.61 | 55 |
| 06:00–07:00 | 1.45 / 1.57 (2,096) | +2.96 / +3.55 | 1.51 · +3.16 | 54 |
| 2024 | 1.69 / 1.72 (2,013) | +4.62 / +4.85 | 1.60 · +4.19 | 65 |
| 2025 | 1.73 / 1.75 (2,971) | +4.50 / +4.64 | 1.63 · +4.02 | 49 |
| 2026 | 1.58 / 1.65 (3,268) | +3.92 / +4.26 | 1.49 · +3.39 | 54 |

The stop covers: the real cover vs the model's ($5k VWAP after the trigger, capped): median +1 bp (+ = paid more); p90 +126 bp.

</details>


## §49bi — Volume taper at the highs: short the fading high instead of waiting 3 min? (2026-12-26)

User: *"how often the market continues making new highs after the volume starts to taper off … how often is the preceding 1m a peak in volume compared to say
the last 20m? … entries when the stock is still making new highs, but the volume starts to decline off its peak would be better than waiting 3m"*; *"an EWMA of
volume with a half life of 1m at the anchor and compare it to the max of that EWMA over the last 20m"*.
`scripts/news/dawnfader_taper.py` (whole market, DawnFader's rules: 04:00–07:00, the +10 % EWMA gate, rule C) + `dawnfader_taper_report.py` → the full tables below.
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
over 5 min) and a_300 (the OLS slope of s_300 over 3 min) at every bar (vectorized; identical to §49bc's feats()); dec = a_300 < 0. the full tables below.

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

<details>
<summary>The full tables — `scripts/news/dawnfader_taper_report.py` — click to expand</summary>

**§49bi Volume taper at the highs (DawnFader: 04:00–07:00, the +10 % EWMA gate, rule C: session highs or ≥ 10 % below)**

r = the volume EWMA (half-life 60 s) at the high ÷ its max over the last 20 min. r = 1: volume is at its 20-min peak right at the high; small r: the high prints on fading volume.

**1. The anchors — highs that stand 3 min (9,060; 7,626 became DawnFader setups: the gate and continuity at the entry second)**

| group | anchors | r ≥ 0.95 (the volume peak AT the high) | r ≥ 0.7 | r < 0.5 | r < 0.3 | median r |
|---|---|---|---|---|---|---|
| AH | 3,938 | 53% | 86% | 2% | 0% | 0.96 |
| PM | 5,122 | 57% | 89% | 2% | 0% | 0.98 |
| all | 9,060 | 55% | 88% | 2% | 0% | 0.97 |

**The DawnFader setups by r at their anchor** — PF of the 3-min entry, stopped · unstopped (setups, mc = 0)

| r at the anchor | AH | PM | 2016–23 / 2024–26 (both groups, stopped) |
|---|---|---|---|
| 0–0.1 | nan · nan (0) | nan · nan (0) | nan / nan |
| 0.1–0.2 | nan · nan (0) | 0.00 · nan (1) | nan / 0.00 |
| 0.2–0.3 | 10.77 · nan (2) | 0.00 · 0.04 (5) | nan / 0.98 |
| 0.3–0.5 | 1.68 · 7.66 (71) | 2.79 · 11.49 (71) | 3.48 / 2.11 |
| 0.5–0.7 | 2.83 · 3.62 (382) | 2.67 · 2.98 (395) | 7.86 / 2.53 |
| 0.7–0.9 | 2.05 · 3.05 (796) | 2.06 · 3.17 (984) | 3.51 / 1.92 |
| 0.9–0.95 | 1.94 · 5.09 (279) | 2.79 · 4.12 (419) | 2.83 / 2.34 |
| 0.95–1 | 2.07 · 3.45 (1,631) | 1.74 · 2.46 (2,590) | 3.49 / 1.75 |

**2. Every 20-min high (rule C, 159,022 high bars): does the price keep going after the volume fades?**

conf = no higher bar in the next 3 min (the high becomes an anchor). up3 / up30 = how far the next 3 / 30 min go above it (median, p90). short now = a short at the next second, no stop, to the time exit (PF over high bars — overlapping, so read it as a ranking, not a book).

| group | r at the high | high bars | conf | up3 median · p90 | up30 median · p90 | short now: PF · mean % |
|---|---|---|---|---|---|---|
| AH | 0.1–0.2 | 6 | 17% | 5.5 · 6.5 | 31.4 · 32.6 | 0.00 · -7.09 |
| AH | 0.2–0.3 | 58 | 5% | 2.1 · 5.2 | 6.4 · 27.3 | 0.35 · -24.33 |
| AH | 0.3–0.5 | 1,789 | 5% | 3.0 · 13.4 | 6.0 · 35.4 | 3.11 · +16.50 |
| AH | 0.5–0.7 | 8,601 | 5% | 3.0 · 14.0 | 5.9 · 34.8 | 3.39 · +18.03 |
| AH | 0.7–0.9 | 17,896 | 5% | 3.2 · 16.2 | 7.1 · 35.8 | 3.70 · +19.09 |
| AH | 0.9–0.95 | 6,359 | 5% | 3.7 · 19.7 | 7.7 · 42.4 | 4.17 · +20.52 |
| AH | 0.95–1 | 35,004 | 6% | 4.1 · 19.0 | 8.4 · 37.4 | 4.14 · +20.06 |
| PM | 0.1–0.2 | 11 | 9% | 1.6 · 6.4 | 10.7 · 29.7 | nan · +47.86 |
| PM | 0.2–0.3 | 120 | 5% | 3.6 · 14.3 | 5.2 · 18.5 | 1.16 · +2.61 |
| PM | 0.3–0.5 | 2,014 | 4% | 3.1 · 10.8 | 7.0 · 29.3 | 4.15 · +17.08 |
| PM | 0.5–0.7 | 9,900 | 5% | 3.2 · 14.2 | 7.3 · 36.6 | 3.34 · +16.58 |
| PM | 0.7–0.9 | 21,776 | 5% | 3.4 · 14.9 | 7.1 · 35.9 | 3.00 · +16.42 |
| PM | 0.9–0.95 | 8,442 | 6% | 3.6 · 16.1 | 7.3 · 34.7 | 3.09 · +17.03 |
| PM | 0.95–1 | 47,046 | 6% | 4.1 · 19.1 | 8.3 · 40.2 | 3.27 · +17.06 |

**3. The books — one position per ticker, stopped (z 3 sd ≤ +20 %, the 20 % cover cap, ≤ 9 legs)**

3m = DawnFader (wait 3 min for the high to stand); now = short AT every 20-min high; r ≤ x = short at a 20-min high only when r ≤ x; dec = only when the 5-min slope is decelerating (a_300 < 0, §49bj).

| group | entry | legs | ticker-days | PF | mean % | net PF 0.3 % / 1 % | 2016–23 / 2024–26 | stopped | worst ticker-day Σ % | Σ % |
|---|---|---|---|---|---|---|---|---|---|---|
| AH | 3m | 2,548 | 1,424 | 2.08 | +6.37 | 2.00 / 1.82 | 3.49 / 1.96 | 65% | -93 | 16,227 |
| AH | now | 3,693 | 1,894 | 1.61 | +4.81 | 1.56 / 1.45 | 2.03 / 1.55 | 64% | -182 | 17,762 |
| AH | r≤0.7 | 1,362 | 843 | 1.78 | +4.10 | 1.69 / 1.51 | 2.04 / 1.75 | 74% | -88 | 5,579 |
| AH | r≤0.5 | 380 | 309 | 1.64 | +3.04 | 1.55 / 1.37 | 0.97 / 1.68 | 77% | -43 | 1,156 |
| AH | r≤0.3 | 17 | 17 | 1.52 | +1.92 | 1.41 / 1.21 | nan / 1.52 | 76% | -17 | 33 |
| AH | dec | 2,217 | 1,276 | 1.70 | +4.63 | 1.63 / 1.50 | 2.14 / 1.64 | 69% | -142 | 10,269 |
| AH | dec·r≤0.7 | 855 | 604 | 1.82 | +4.09 | 1.73 / 1.54 | 2.50 / 1.76 | 75% | -59 | 3,494 |
| AH | dec·r≤0.5 | 192 | 167 | 1.72 | +3.28 | 1.62 / 1.43 | 1.26 / 1.75 | 77% | -43 | 631 |
| PM | 3m | 3,831 | 2,360 | 1.90 | +5.48 | 1.82 / 1.67 | 3.53 / 1.76 | 60% | -165 | 20,991 |
| PM | now | 5,343 | 2,849 | 1.68 | +4.93 | 1.62 / 1.50 | 2.26 / 1.59 | 61% | -146 | 26,318 |
| PM | r≤0.7 | 1,559 | 1,033 | 1.77 | +3.98 | 1.69 / 1.51 | 2.58 / 1.68 | 72% | -142 | 6,199 |
| PM | r≤0.5 | 439 | 360 | 1.75 | +3.47 | 1.65 / 1.46 | 2.39 / 1.71 | 74% | -48 | 1,525 |
| PM | r≤0.3 | 30 | 29 | 1.90 | +3.94 | 1.79 / 1.57 | nan / 1.90 | 80% | -14 | 118 |
| PM | dec | 3,069 | 1,907 | 1.73 | +4.67 | 1.67 / 1.52 | 2.45 / 1.64 | 65% | -112 | 14,318 |
| PM | dec·r≤0.7 | 979 | 746 | 1.94 | +4.44 | 1.84 / 1.63 | 2.74 / 1.84 | 71% | -58 | 4,350 |
| PM | dec·r≤0.5 | 234 | 211 | 1.70 | +3.04 | 1.60 / 1.40 | 2.82 / 1.61 | 74% | -34 | 712 |

**The first leg of a ticker-day only** (the entry decision itself, before any re-entry)

| group | entry | first legs | PF | mean % | stopped | entry minutes before / after 3m's first entry (median, same ticker-days) |
|---|---|---|---|---|---|---|
| AH | 3m | 1,424 | 1.98 | +6.21 | 63% | +0.0 (1,424) |
| AH | now | 1,894 | 1.55 | +4.17 | 63% | -4.4 (1,424) |
| AH | r≤0.7 | 843 | 1.80 | +4.21 | 72% | +2.4 (758) |
| AH | r≤0.5 | 309 | 1.50 | +2.40 | 79% | +15.2 (295) |
| AH | r≤0.3 | 17 | 1.52 | +1.92 | 76% | +33.4 (16) |
| AH | dec | 1,276 | 1.66 | +4.31 | 68% | -3.5 (1,072) |
| AH | dec·r≤0.7 | 604 | 1.71 | +3.67 | 75% | +2.5 (555) |
| AH | dec·r≤0.5 | 167 | 1.47 | +2.19 | 80% | +14.5 (162) |
| PM | 3m | 2,360 | 1.68 | +4.52 | 59% | +0.0 (2,360) |
| PM | now | 2,849 | 1.63 | +4.31 | 60% | -4.0 (2,360) |
| PM | r≤0.7 | 1,033 | 1.82 | +4.12 | 70% | +5.0 (961) |
| PM | r≤0.5 | 360 | 1.73 | +3.42 | 74% | +19.6 (350) |
| PM | r≤0.3 | 29 | 1.70 | +3.20 | 83% | +23.9 (28) |
| PM | dec | 1,907 | 1.66 | +4.14 | 64% | -3.4 (1,672) |
| PM | dec·r≤0.7 | 746 | 2.01 | +4.74 | 69% | +6.4 (701) |
| PM | dec·r≤0.5 | 211 | 1.69 | +3.03 | 74% | +23.5 (205) |

**§49bj Deceleration at the highs**

s_300 = the OLS slope of ln VWAP over the last 5 min (% per min); a_300 = the OLS slope of s_300 over the last 3 min ((% per min) per min); dec = a_300 < 0: the stock makes a new 20-min high while its 5-min rise slows.

Of 159,022 20-min high bars, 35% are decelerating.

**Every 20-min high: slope × volume — conf (stands 3 min) · up3 median % · short now (no stop): PF · mean %**

| group | volume r | accelerating | decelerating |
|---|---|---|---|
| AH | < 0.5 | 5.4% · 2.7 · 2.03 · +11.8 (991) | 4.1% · 3.4 · 4.43 · +19.0 (862) |
| AH | 0.5–0.7 | 5.4% · 2.8 · 4.07 · +18.6 (4,422) | 5.4% · 3.1 · 2.91 · +17.4 (4,179) |
| AH | 0.7–0.95 | 5.3% · 3.2 · 3.83 · +19.5 (14,359) | 5.5% · 3.6 · 3.79 · +19.4 (9,896) |
| AH | ≥ 0.95 | 6.0% · 3.9 · 4.13 · +20.1 (25,615) | 5.8% · 4.5 · 4.15 · +20.0 (9,389) |
| PM | < 0.5 | 4.4% · 3.5 · 4.44 · +18.6 (1,113) | 4.6% · 2.7 · 3.13 · +14.1 (1,032) |
| PM | 0.5–0.7 | 4.5% · 3.4 · 2.70 · +14.9 (5,147) | 4.7% · 3.1 · 4.50 · +18.4 (4,753) |
| PM | 0.7–0.95 | 5.3% · 3.3 · 3.42 · +17.4 (18,478) | 5.5% · 3.6 · 2.58 · +15.4 (11,740) |
| PM | ≥ 0.95 | 6.1% · 4.1 · 3.57 · +17.8 (33,768) | 6.6% · 4.2 · 2.68 · +15.1 (13,278) |

**The breakout's strength: s_300 quintile × slope (both groups) — conf · up3 median · short now PF**

| s_300 (% per min) | accelerating | decelerating |
|---|---|---|
| -5.03…0.94 | 4.7% · 2.2 · 2.46 (10,833) | 5.3% · 2.9 · 2.34 (20,972) |
| 0.94…1.69 | 5.4% · 2.5 · 3.49 (20,017) | 5.8% · 3.2 · 3.93 (11,787) |
| 1.69…2.63 | 5.9% · 3.0 · 3.38 (23,233) | 6.3% · 4.1 · 2.98 (8,571) |
| 2.63…4.42 | 6.0% · 4.3 · 3.28 (24,254) | 5.7% · 5.5 · 3.47 (7,550) |
| 4.42…54.11 | 5.9% · 7.4 · 5.11 (25,556) | 5.9% · 7.7 · 6.17 (6,249) |

**The DawnFader setups by the slope at their ANCHOR — the 3-min entry, stopped PF (setups, mc = 0)**

| at the anchor | AH | PM | 2016–23 / 2024–26 |
|---|---|---|---|
| acc | 2.10 (2,063) | 1.89 (2,920) | 4.21 / 1.82 |
| dec | 2.15 (1,098) | 2.09 (1,545) | 2.62 / 2.07 |

</details>


## §49bk — THE DAWNFADER REFERENCE BOOK (2026-12-26)

User: *"make a new reference book for this type of research. Every 20m high from 4-7ET, and how the stock behaved 1,2 and 3m after that … The current
DawnFader system would be a subset of that"*; plus the stop armed 3 min after the high, earlier DawnFader entries on fading volume, the 20-min volume vs the
60-session median, the 20-min \$ volume and FlushFader's volat_20m. `scripts/news/dawnfader_ref.py` → `data/news/ah_spikers/dawnfader_ref.parquet` (395,033
anchors: every 20-min high 04:00–07:00 at the +10 % gate; per anchor its features and, at marks 0 / 60 / 120 / 180 s, the new-high count since the anchor, the
slopes, the volume ratio, continuity, the gate, and the short entered there: unstopped, stopped with the stop armed at the entry, and armed 3 min after the
anchor). `dawnfader_ref_report.py` → the full tables below. DawnFader = rule C, no new high in the 3 min, the gate and continuity at +3 min: **it reproduces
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
  matter? That is very weird."*; `scripts/news/dawnfader_ref_nn.py` → the full tables below). Every second of a run is its own anchor, so the 6–20 / > 20
  rows are a median 14–15 rows per ticker-day (p90 ~50), dominated by the big runners. Four checks:
  - **Books, one position per ticker** (enter 3 min after any anchor with that many new highs): AH falls steadily — 0 (DawnFader) **1.97**, 1–2 1.90, 3–5 1.88,
    6–20 1.83, > 20 1.76, any 1.71 (2024–26: 1.85 → 1.72); PM is nearly flat — 1.76 / 1.73 / 1.73 / 1.76 / 1.83 (worst day −200 %) / any 1.70.
  - **At the same distance at entry** (equal weight per ticker-day): 0–20 new highs are flat in every band; **> 20 is clearly worse where the stock is most
    extended** — +50–100 %: 3.24 → 2.53, ≥ +100 %: 6.31 → 3.62 (PF of the ticker-day means). A stock still ripping (> 20 new highs in 3 min) fades less.
  - **The same ticker-days** (5,607 with both a DawnFader setup and 6+ new-high setups): 3.34 vs 3.49 — on a given day the exact entry minute matters little.
  - Why the effect is small: the entry 3 min after a later anchor is the same run a few minutes and a few % on, and the result is dominated by the day's fade
    to the time exit. The standing high mostly decides WHICH leg is entered first — worth ~0.25 PF in AH, ~0.05 in PM.

<details>
<summary>The full tables — `scripts/news/dawnfader_ref_report.py · dawnfader_ref_nn.py` — click to expand</summary>

**§49bk The DawnFader reference book**

395,033 anchors (every 20-min high 04:00–07:00 at the +10 % EWMA gate), 2,101 on busted days out. Rule C everywhere (a session high or ≥ 10 % below it). y = the stop armed at the entry; ya = the stop armed 3 min after the anchor.

**0. DawnFader = the anchors with no new high in the 3 min after (mark 180 s)**

mc = 0: 11,540 setups, PF AH 2.00 / PM 1.81.

| book | legs | ticker-days | PF | mean % | net PF 0.3 % | 2016–23 / 2024–26 | stopped | worst ticker-day Σ % | Σ % |
|---|---|---|---|---|---|---|---|---|---|
| DawnFader AH | 3,310 | 1,853 | 1.97 | +6.04 | 1.89 | 3.01 / 1.85 | 64% | -93 | 20,003 |
| DawnFader PM | 6,088 | 3,805 | 1.76 | +4.82 | 1.69 | 2.95 / 1.64 | 58% | -165 | 29,329 |

**1. Short AT the 20-min high (mark 0) — the stop armed at the entry (y) vs 3 min after the anchor (ya)**

dec = a_300 < 0 at the high; r = the volume ratio at the high.

| book | legs | ticker-days | PF | mean % | net PF 0.3 % | 2016–23 / 2024–26 | stopped | worst ticker-day Σ % | Σ % |
|---|---|---|---|---|---|---|---|---|---|
| AH every high · stop at entry | 3,694 | 1,895 | 1.62 | +4.82 | 1.56 | 2.03 / 1.55 | 64% | -182 | 17,794 |
| AH every high · **stop armed at +3 min** | 3,676 | 1,895 | 1.63 | +4.42 | 1.57 | 2.00 / 1.58 | 67% | -122 | 16,230 |
| AH dec · stop at entry | 2,218 | 1,277 | 1.70 | +4.64 | 1.64 | 2.14 / 1.64 | 69% | -142 | 10,300 |
| AH dec · **stop armed at +3 min** | 2,028 | 1,277 | 1.70 | +4.70 | 1.63 | 2.17 / 1.64 | 68% | -105 | 9,533 |
| AH dec · r ≤ 0.7 · stop at entry | 855 | 604 | 1.82 | +4.09 | 1.73 | 2.50 / 1.76 | 75% | -59 | 3,494 |
| AH dec · r ≤ 0.7 · **stop armed at +3 min** | 848 | 604 | 1.69 | +4.13 | 1.62 | 2.51 / 1.62 | 72% | -63 | 3,502 |
| PM every high · stop at entry | 5,342 | 2,848 | 1.68 | +4.92 | 1.62 | 2.26 / 1.59 | 61% | -146 | 26,286 |
| PM every high · **stop armed at +3 min** | 5,032 | 2,848 | 1.69 | +4.71 | 1.62 | 2.29 / 1.60 | 62% | -279 | 23,687 |
| PM dec · stop at entry | 3,067 | 1,905 | 1.73 | +4.66 | 1.66 | 2.45 / 1.64 | 65% | -112 | 14,294 |
| PM dec · **stop armed at +3 min** | 2,764 | 1,905 | 1.72 | +4.85 | 1.66 | 2.57 / 1.62 | 62% | -279 | 13,407 |
| PM dec · r ≤ 0.7 · stop at entry | 979 | 746 | 1.94 | +4.44 | 1.84 | 2.74 / 1.84 | 71% | -58 | 4,350 |
| PM dec · r ≤ 0.7 · **stop armed at +3 min** | 959 | 746 | 1.83 | +4.84 | 1.76 | 2.68 / 1.74 | 67% | -70 | 4,645 |

**2. Enter DawnFader EARLIER: at 1 / 2 min after the anchor when no new high has printed yet**

mc = 0, stopped PF (setups) — by the anchor's volume ratio r. Mark m: no new high in (anchor, anchor + m], the gate and continuity at the decision bar.

| group | entry at | r ≤ 0.7: stop at entry · armed at +3 min | r > 0.7: stop at entry · armed at +3 min |
|---|---|---|---|
| AH | +1 min | 2.57 · 2.65 (844) | 1.83 · 1.87 (5,390) |
| AH | +2 min | 2.68 · 2.70 (696) | 1.78 · 1.81 (4,556) |
| AH | +3 min | 2.78 · 2.78 (541) | 1.92 · 1.92 (3,738) |
| PM | +1 min | 2.37 · 2.37 (911) | 1.82 · 1.83 (8,264) |
| PM | +2 min | 2.32 · 2.21 (755) | 1.79 · 1.77 (7,625) |
| PM | +3 min | 2.50 · 2.50 (601) | 1.76 · 1.76 (6,660) |

**Books: the hybrid** — r ≤ 0.7 at the anchor → enter at +1 or +2 min (no new high yet), else wait the 3 min (DawnFader)

| book | legs | ticker-days | PF | mean % | net PF 0.3 % | 2016–23 / 2024–26 | stopped | worst ticker-day Σ % | Σ % |
|---|---|---|---|---|---|---|---|---|---|
| AH hybrid +1 min · stop at entry | 3,385 | 1,874 | 1.95 | +6.00 | 1.88 | 2.89 / 1.84 | 64% | -97 | 20,306 |
| AH hybrid +1 min · stop armed at +3 min | 3,412 | 1,874 | 1.96 | +5.96 | 1.88 | 2.93 / 1.84 | 65% | -103 | 20,341 |
| AH hybrid +2 min · stop at entry | 3,368 | 1,868 | 1.98 | +6.07 | 1.90 | 3.02 / 1.86 | 64% | -89 | 20,446 |
| AH hybrid +2 min · stop armed at +3 min | 3,373 | 1,868 | 1.97 | +6.00 | 1.89 | 3.03 / 1.84 | 64% | -94 | 20,246 |
| PM hybrid +1 min · stop at entry | 6,157 | 3,815 | 1.76 | +4.82 | 1.69 | 2.92 / 1.64 | 58% | -165 | 29,686 |
| PM hybrid +1 min · stop armed at +3 min | 6,170 | 3,815 | 1.75 | +4.79 | 1.69 | 2.87 / 1.64 | 58% | -165 | 29,545 |
| PM hybrid +2 min · stop at entry | 6,131 | 3,811 | 1.75 | +4.78 | 1.69 | 2.95 / 1.63 | 58% | -165 | 29,324 |
| PM hybrid +2 min · stop armed at +3 min | 6,138 | 3,811 | 1.75 | +4.75 | 1.68 | 2.93 / 1.63 | 58% | -165 | 29,172 |

**2b. The new highs after the anchor — entry at +3 min after the ORIGINAL anchor, by the count of new highs in between (mc = 0, stopped PF · legs)**

| new highs in the 3 min | AH | PM | up180 median % |
|---|---|---|---|
| 0 (DawnFader) | 2.00 (4,279) | 1.81 (7,261) | 0.0 |
| 1 | 1.97 (4,327) | 1.79 (7,298) | 0.3 |
| 2 | 1.96 (4,352) | 1.77 (7,308) | 0.8 |
| 3–5 | 1.94 (13,046) | 1.81 (21,968) | 1.8 |
| 6–20 | 1.96 (54,061) | 1.86 (89,574) | 5.5 |
| > 20 | 1.90 (33,616) | 1.96 (55,716) | 13.8 |

**3. New features on DawnFader's setups (mc = 0, stopped PF · setups)**

**rv20 = the last ~20 min's shares (EWMA, half-life 20 min) ÷ the 60-session median daily volume**

| band | AH | PM | 2016–23 / 2024–26 (both) | Spearman ρ with y (AH · PM) |
|---|---|---|---|---|
| -0.000638…0.672 | 1.87 (512) | 1.93 (1,796) | 2.98 / 1.71 | +0.015 · -0.025 |
| 0.672…3.72 | 2.24 (688) | 1.75 (1,620) | 2.86 / 1.74 |  |
| 3.72…12.3 | 1.95 (889) | 1.60 (1,419) | 3.30 / 1.57 |  |
| 12.3…39.8 | 1.89 (1,065) | 1.69 (1,243) | 2.44 / 1.74 |  |
| 39.8…1.57e+04 | 2.08 (1,125) | 2.13 (1,183) | 5.16 / 2.08 |  |

Spearman ρ with the distance over the EWMA: +0.30

**dv20 = the \$ traded in the last ~20 min (the same EWMA)**

| band | AH | PM | 2016–23 / 2024–26 (both) | Spearman ρ with y (AH · PM) |
|---|---|---|---|---|
| \$0k…\$50k | 1.25 (70) | 2.00 (428) | 3.14 / 1.82 | +0.090 · +0.051 |
| \$50k…\$200k | 1.59 (208) | 1.42 (756) | 1.89 / 1.39 |  |
| \$200k…\$1,000k | 1.88 (910) | 1.69 (2,157) | 3.09 / 1.56 |  |
| \$1,000k…\$5,000k | 1.99 (1,972) | 1.89 (2,711) | 3.35 / 1.83 |  |
| \$5,000k… | 2.34 (1,119) | 2.09 (1,209) | 3.28 / 2.16 |  |

Spearman ρ with the distance over the EWMA: +0.26

**volat = FlushFader's volat_20m (bp per 30-bar slot)**

| band | AH | PM | 2016–23 / 2024–26 (both) | Spearman ρ with y (AH · PM) |
|---|---|---|---|---|
| 8.03…118 | 2.00 (1,025) | 2.16 (1,141) | 2.99 / 2.01 | -0.159 · -0.134 |
| 118…179 | 2.04 (910) | 1.88 (1,255) | 3.73 / 1.84 |  |
| 179…262 | 1.94 (754) | 1.78 (1,411) | 3.32 / 1.71 |  |
| 262…421 | 2.04 (717) | 1.91 (1,448) | 2.58 / 1.89 |  |
| 421…6.85e+03 | 1.95 (657) | 1.59 (1,508) | 2.91 / 1.55 |  |

Spearman ρ with the distance over the EWMA: +0.37

**cont_hi = the bars in the 180 s up to the anchor** (§49bi / §49bj required ≥ 162 here, which kept 6,379 of DawnFader's legs)

| cont_hi | AH | PM | 2016–23 / 2024–26 (both) |
|---|---|---|---|
| < 60 | 2.07 (232) | 1.81 (636) | 2.63 / 1.84 |
| 60–119 | 1.57 (287) | 1.36 (813) | 2.08 / 1.35 |
| 120–161 | 1.67 (596) | 1.63 (1,341) | 2.37 / 1.53 |
| ≥ 162 | 2.12 (3,164) | 1.96 (4,471) | 3.55 / 1.90 |

Spearman ρ with the distance over the EWMA: +0.27; with dv20: +0.69

---

**A. Rows per ticker-day, and PF with every ticker-day weighted equally (the mean y of its rows in the bucket)**

| new highs | rows | ticker-days | rows per ticker-day (median · p90) | PF over rows AH / PM | PF over ticker-days AH / PM | stopped | median distance at entry % |
|---|---|---|---|---|---|---|---|
| 0 (DawnFader) | 11,540 | 5,658 | 1 · 4 | 2.00 / 1.81 | 3.74 / 3.18 | 61% | 35 |
| 1–2 | 23,285 | 5,815 | 2 · 8 | 1.97 / 1.78 | 3.66 / 3.21 | 61% | 35 |
| 3–5 | 35,014 | 5,984 | 3 · 12 | 1.94 / 1.81 | 3.55 / 3.20 | 62% | 36 |
| 6–20 | 143,635 | 6,461 | 15 · 47 | 1.96 / 1.86 | 3.54 / 3.35 | 62% | 38 |
| > 20 | 89,332 | 4,019 | 14 · 53 | 1.90 / 1.96 | 2.76 / 2.90 | 58% | 49 |

**B. Within the distance at entry (both groups) — PF over ticker-days (equal weight) · ticker-days**

| db      | 0 (DawnFader)   | 1–2          | 3–5          | 6–20         | > 20         |
|:--------|:----------------|:-------------|:-------------|:-------------|:-------------|
| +10–20  | 1.54 (2,138)    | 1.51 (2,254) | 1.52 (2,350) | 1.59 (2,809) | 1.66 (966)   |
| +20–30  | 1.73 (1,808)    | 1.73 (1,965) | 1.75 (2,116) | 1.70 (2,835) | 1.50 (1,379) |
| +30–50  | 2.05 (2,063)    | 2.03 (2,189) | 2.07 (2,329) | 2.16 (2,983) | 1.92 (1,884) |
| +50–100 | 3.24 (1,471)    | 3.24 (1,547) | 3.17 (1,651) | 3.08 (1,971) | 2.53 (1,537) |
| ≥ +100  | 6.31 (560)      | 6.09 (588)   | 5.50 (605)   | 5.42 (697)   | 3.62 (591)   |

**C. The same ticker-days: ticker-days with BOTH a DawnFader setup and setups with 6+ new highs — PF over ticker-days, each kind's mean**

5,607 ticker-days: DawnFader 3.34 vs the rows with new highs 3.49; AH 3.72 vs 3.62, PM 3.17 vs 3.42

**D. Books, one position per ticker — enter 3 min after any anchor whose 3 min printed this many new highs**

| book | legs | ticker-days | PF | mean % | net PF 0.3 % | 2016–23 / 2024–26 | stopped | worst ticker-day Σ % | Σ % |
|---|---|---|---|---|---|---|---|---|---|
| AH 0 (DawnFader) | 3,310 | 1,853 | 1.97 | +6.04 | 1.89 | 3.01 / 1.85 | 64% | -93 | 20,003 |
| AH 1–2 | 3,436 | 1,913 | 1.90 | +5.80 | 1.83 | 2.86 / 1.78 | 64% | -115 | 19,922 |
| AH 3–5 | 3,533 | 1,961 | 1.88 | +5.64 | 1.81 | 2.61 / 1.78 | 65% | -125 | 19,929 |
| AH 6–20 | 3,844 | 2,132 | 1.83 | +5.59 | 1.76 | 2.32 / 1.73 | 64% | -112 | 21,489 |
| AH > 20 | 2,059 | 1,396 | 1.76 | +6.23 | 1.70 | 1.88 / 1.72 | 60% | -86 | 12,833 |
| AH any | 4,260 | 2,270 | 1.71 | +5.20 | 1.66 | 2.09 / 1.64 | 64% | -138 | 22,158 |
| PM 0 (DawnFader) | 6,088 | 3,805 | 1.76 | +4.82 | 1.69 | 2.95 / 1.64 | 58% | -165 | 29,329 |
| PM 1–2 | 6,272 | 3,902 | 1.73 | +4.71 | 1.66 | 2.97 / 1.60 | 57% | -162 | 29,517 |
| PM 3–5 | 6,460 | 4,023 | 1.73 | +4.69 | 1.67 | 2.90 / 1.60 | 58% | -140 | 30,305 |
| PM 6–20 | 7,111 | 4,329 | 1.76 | +4.89 | 1.69 | 2.55 / 1.63 | 58% | -132 | 34,781 |
| PM > 20 | 3,691 | 2,623 | 1.83 | +6.11 | 1.77 | 2.40 / 1.69 | 55% | -200 | 22,550 |
| PM any | 7,947 | 4,714 | 1.70 | +4.84 | 1.64 | 2.41 / 1.59 | 57% | -200 | 38,492 |

</details>


## §49bl — DawnFader's sizing features fitted together (2026-12-26)

User: *"fit the sizing features together"*. `scripts/news/dawnfader_fit.py` → the full tables below. The reference book's DawnFader setups (mc = 0, AH 4,279 /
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

<details>
<summary>The full tables — `scripts/news/dawnfader_fit.py` — click to expand</summary>

**§49bl DawnFader's sizing features fitted together (entries 04:00–07:00, mc = 0)**

Sized PF (Σ size·y); Δ vs flat and vs dist alone [90 %] · share > 0 (paired day bootstrap). (1) odd vs even years cross-fit; (2) fit 2016–23 → apply 2024–26. Terms: dist = ln(decision price / EWMA), dv = ln(1 + \$ traded in the last ~20 min), volat = ln volat_20m, r = the anchor's volume ratio, acc = a_300 (< 0 decelerating). The coefficient column: × per sd of P(win) odds / mean win / mean loss (the first fold).

**AH — 4,279 setups on 868 days (2016–23 406, 2024–26 3,873); NaN volat 5.0% / acc 1.1% (set to the mean)**

Spearman between the terms: dist/dv +0.38 · dist/volat +0.16 · dist/r -0.19 · dist/acc +0.02 · dv/volat -0.41 · dv/r -0.37 · dv/acc -0.15 · volat/r +0.24 · volat/acc +0.17 · r/acc +0.23

**(1) odd / even years**

| sizing | sized PF | Δ vs flat [90 %] · > 0 | Δ vs dist [90 %] · > 0 | 2016–23 / 2024–26 | mean size | p / W / L × per sd |
|---|---|---|---|---|---|---|
| flat | 1.944 | -0.058 [-0.084, -0.029] · 0 % | -0.232 [-0.298, -0.169] · 0 % | 2.93 / 1.87 | 1.09 |  |
| dist | 2.176 | +0.174 [+0.107, +0.248] · 100 % | +0.000 [+0.000, +0.000] · 0 % | 3.53 / 2.07 | 1.01 | dist 1.18/1.19/1.08 |
| dist + dv | 2.168 | +0.166 [+0.099, +0.239] · 100 % | -0.008 [-0.016, +0.001] · 6 % | 3.54 / 2.06 | 1.02 | dist 1.31/1.19/1.20, dv 0.75/1.01/0.78 |
| dist + volat | 2.181 | +0.179 [+0.110, +0.253] · 100 % | +0.005 [-0.007, +0.016] · 75 % | 3.55 / 2.07 | 1.04 | dist 1.13/1.19/1.03, volat 1.30/1.03/1.42 |
| dist + r | 2.199 | +0.197 [+0.129, +0.272] · 100 % | +0.023 [+0.003, +0.042] · 97 % | 3.63 / 2.09 | 1.03 | dist 1.19/1.19/1.11, r 1.11/0.99/1.20 |
| dist + acc | 2.137 | +0.135 [+0.067, +0.205] · 100 % | -0.039 [-0.063, -0.016] · 0 % | 3.54 / 2.02 | 1.03 | dist 1.17/1.19/1.08, acc 1.12/0.98/0.97 |
| dist + dv + volat | 2.167 | +0.165 [+0.097, +0.239] · 100 % | -0.009 [-0.028, +0.011] · 24 % | 3.54 / 2.06 | 1.04 | dist 1.24/1.17/1.06, dv 0.81/1.03/0.94, volat 1.17/1.04/1.38 |
| dist + dv + volat + r | 2.180 | +0.178 [+0.109, +0.252] · 100 % | +0.004 [-0.024, +0.031] · 60 % | 3.63 / 2.07 | 1.05 | dist 1.24/1.17/1.07, dv 0.81/1.02/0.96, volat 1.17/1.05/1.37, r 0.99/0.98/1.07 |
| dist + dv + volat + r + acc | 2.156 | +0.154 [+0.086, +0.229] · 100 % | -0.020 [-0.052, +0.011] · 15 % | 3.64 / 2.04 | 1.06 | dist 1.23/1.17/1.07, dv 0.81/1.02/0.96, volat 1.17/1.05/1.37, r 0.99/0.98/1.07, acc 1.10/0.99/0.98 |
| dv + volat + r + acc | 1.993 | -0.008 [-0.054, +0.041] · 37 % | -0.182 [-0.251, -0.124] · 0 % | 3.11 / 1.91 | 1.13 | dv 0.91/1.13/0.99, volat 1.28/1.14/1.41, r 0.98/0.96/1.06, acc 1.11/0.99/0.98 |

**(2) 2016–23 → 2024–26**

| sizing | sized PF | Δ vs flat [90 %] · > 0 | Δ vs dist [90 %] · > 0 | 2016–23 / 2024–26 | mean size | p / W / L × per sd |
|---|---|---|---|---|---|---|
| flat | 1.904 | +0.000 [-0.000, +0.000] · 44 % | -0.084 [-0.115, -0.056] · 0 % | — / 1.90 | 1.97 |  |
| dist | 1.989 | +0.084 [+0.056, +0.115] · 100 % | +0.000 [+0.000, +0.000] · 0 % | — / 1.99 | 1.58 | dist 1.31/1.17/1.13 |
| dist + dv | 1.986 | +0.082 [+0.048, +0.120] · 100 % | -0.002 [-0.021, +0.016] · 42 % | — / 1.99 | 1.45 | dist 1.49/1.16/1.25, dv 0.66/1.03/0.77 |
| dist + volat | 1.985 | +0.081 [+0.055, +0.110] · 100 % | -0.004 [-0.014, +0.007] · 29 % | — / 1.99 | 1.66 | dist 1.25/1.16/1.08, volat 1.33/1.03/1.47 |
| dist + r | 2.019 | +0.115 [+0.079, +0.153] · 100 % | +0.030 [+0.008, +0.053] · 99 % | — / 2.02 | 1.54 | dist 1.31/1.16/1.16, r 1.03/0.96/1.24 |
| dist + acc | 1.988 | +0.084 [+0.055, +0.115] · 100 % | -0.000 [-0.003, +0.002] · 38 % | — / 1.99 | 1.57 | dist 1.31/1.17/1.13, acc 0.98/1.01/1.01 |
| dist + dv + volat | 1.991 | +0.087 [+0.051, +0.128] · 100 % | +0.003 [-0.021, +0.027] · 58 % | — / 1.99 | 1.53 | dist 1.44/1.13/1.11, dv 0.70/1.08/0.93, volat 1.11/1.07/1.41 |
| dist + dv + volat + r | 2.017 | +0.113 [+0.067, +0.164] · 100 % | +0.028 [-0.012, +0.069] · 88 % | — / 2.02 | 1.42 | dist 1.43/1.13/1.13, dv 0.68/1.07/0.95, volat 1.13/1.08/1.40, r 0.88/0.95/1.09 |
| dist + dv + volat + r + acc | 2.017 | +0.113 [+0.067, +0.164] · 100 % | +0.029 [-0.012, +0.069] · 89 % | — / 2.02 | 1.42 | dist 1.43/1.13/1.13, dv 0.68/1.07/0.95, volat 1.13/1.08/1.40, r 0.88/0.96/1.09, acc 0.99/1.02/1.00 |
| dv + volat + r + acc | 1.908 | +0.004 [-0.017, +0.026] · 62 % | -0.080 [-0.119, -0.045] · 0 % | — / 1.91 | 1.65 | dv 0.81/1.17/0.99, volat 1.31/1.16/1.45, r 0.86/0.94/1.07, acc 1.02/1.03/1.01 |

**PM — 7,261 setups on 1,060 days (2016–23 764, 2024–26 6,497); NaN volat 6.9% / acc 1.5% (set to the mean)**

Spearman between the terms: dist/dv +0.48 · dist/volat +0.17 · dist/r -0.24 · dist/acc -0.01 · dv/volat -0.42 · dv/r -0.43 · dv/acc -0.16 · volat/r +0.30 · volat/acc +0.20 · r/acc +0.21

**(1) odd / even years**

| sizing | sized PF | Δ vs flat [90 %] · > 0 | Δ vs dist [90 %] · > 0 | 2016–23 / 2024–26 | mean size | p / W / L × per sd |
|---|---|---|---|---|---|---|
| flat | 1.799 | -0.008 [-0.016, +0.001] · 8 % | -0.213 [-0.274, -0.157] · 0 % | 3.02 / 1.70 | 0.85 |  |
| dist | 2.013 | +0.206 [+0.150, +0.266] · 100 % | +0.000 [+0.000, +0.000] · 0 % | 3.46 / 1.88 | 0.79 | dist 1.00/1.29/1.09 |
| dist + dv | 2.024 | +0.217 [+0.161, +0.278] · 100 % | +0.011 [+0.002, +0.022] · 97 % | 3.44 / 1.89 | 0.78 | dist 1.15/1.28/1.21, dv 0.73/1.02/0.79 |
| dist + volat | 2.054 | +0.247 [+0.188, +0.314] · 100 % | +0.042 [+0.017, +0.066] · 99 % | 3.57 / 1.92 | 0.86 | dist 0.98/1.29/1.03, volat 1.17/1.04/1.41 |
| dist + r | 2.051 | +0.244 [+0.184, +0.309] · 100 % | +0.038 [+0.018, +0.058] · 100 % | 3.48 / 1.92 | 0.82 | dist 1.03/1.29/1.13, r 1.12/0.97/1.20 |
| dist + acc | 2.014 | +0.207 [+0.151, +0.267] · 100 % | +0.001 [-0.008, +0.010] · 60 % | 3.44 / 1.88 | 0.80 | dist 1.00/1.29/1.09, acc 1.03/1.02/1.05 |
| dist + dv + volat | 2.113 | +0.307 [+0.242, +0.379] · 100 % | +0.101 [+0.057, +0.143] · 100 % | 3.56 / 1.97 | 0.87 | dist 1.15/1.26/1.04, dv 0.73/1.06/0.98, volat 1.00/1.06/1.40 |
| dist + dv + volat + r | 2.144 | +0.337 [+0.270, +0.412] · 100 % | +0.131 [+0.085, +0.177] · 100 % | 3.55 / 2.00 | 0.87 | dist 1.16/1.25/1.05, dv 0.74/1.05/1.00, volat 1.00/1.07/1.38, r 1.02/0.96/1.08 |
| dist + dv + volat + r + acc | 2.142 | +0.335 [+0.266, +0.414] · 100 % | +0.130 [+0.083, +0.177] · 100 % | 3.53 / 2.00 | 0.88 | dist 1.16/1.25/1.05, dv 0.73/1.05/1.00, volat 1.00/1.07/1.38, r 1.02/0.96/1.08, acc 0.99/1.03/1.03 |
| dv + volat + r + acc | 1.868 | +0.061 [+0.032, +0.092] · 100 % | -0.144 [-0.207, -0.088] · 0 % | 3.15 / 1.76 | 0.92 | dv 0.80/1.24/1.04, volat 1.06/1.22/1.41, r 1.00/0.94/1.07, acc 1.00/1.04/1.04 |

**(2) 2016–23 → 2024–26**

| sizing | sized PF | Δ vs flat [90 %] · > 0 | Δ vs dist [90 %] · > 0 | 2016–23 / 2024–26 | mean size | p / W / L × per sd |
|---|---|---|---|---|---|---|
| flat | 1.699 | +0.000 [+0.000, +0.000] · 0 % | -0.060 [-0.077, -0.044] · 0 % | — / 1.70 | 2.00 |  |
| dist | 1.759 | +0.060 [+0.044, +0.077] · 100 % | +0.000 [+0.000, +0.000] · 0 % | — / 1.76 | 1.64 | dist 1.25/1.26/1.29 |
| dist + dv | 1.762 | +0.063 [+0.045, +0.082] · 100 % | +0.003 [-0.002, +0.008] · 84 % | — / 1.76 | 1.64 | dist 1.28/1.26/1.30, dv 0.81/1.02/0.79 |
| dist + volat | 1.801 | +0.101 [+0.080, +0.126] · 100 % | +0.042 [+0.030, +0.054] · 100 % | — / 1.80 | 1.64 | dist 1.18/1.25/1.12, volat 1.19/1.04/1.43 |
| dist + r | 1.769 | +0.070 [+0.053, +0.089] · 100 % | +0.010 [+0.007, +0.013] · 100 % | — / 1.77 | 1.62 | dist 1.28/1.26/1.30, r 1.16/0.99/1.18 |
| dist + acc | 1.756 | +0.057 [+0.040, +0.075] · 100 % | -0.003 [-0.007, +0.001] · 11 % | — / 1.76 | 1.63 | dist 1.25/1.26/1.28, acc 0.99/1.01/1.03 |
| dist + dv + volat | 1.817 | +0.118 [+0.094, +0.143] · 100 % | +0.058 [+0.040, +0.076] · 100 % | — / 1.82 | 1.62 | dist 1.25/1.22/1.12, dv 0.84/1.07/1.01, volat 1.05/1.08/1.44 |
| dist + dv + volat + r | 1.814 | +0.115 [+0.092, +0.140] · 100 % | +0.055 [+0.037, +0.073] · 100 % | — / 1.81 | 1.62 | dist 1.27/1.22/1.12, dv 0.85/1.07/1.02, volat 1.03/1.09/1.43, r 1.07/0.99/1.04 |
| dist + dv + volat + r + acc | 1.811 | +0.112 [+0.088, +0.138] · 100 % | +0.052 [+0.034, +0.070] · 100 % | — / 1.81 | 1.61 | dist 1.27/1.22/1.12, dv 0.85/1.07/1.02, volat 1.03/1.09/1.43, r 1.07/0.99/1.04, acc 0.99/1.01/1.04 |
| dv + volat + r + acc | 1.709 | +0.010 [+0.004, +0.015] · 100 % | -0.050 [-0.066, -0.035] · 0 % | — / 1.71 | 1.90 | dv 0.93/1.19/1.08, volat 1.20/1.27/1.55, r 1.02/0.92/1.02, acc 1.01/1.03/1.05 |

**The one-position-per-ticker book with the out-of-sample sizes (odd / even cross-fit; forward = 2024–26 only)**

| group | sizing | legs | flat PF | sized PF (odd/even) | sized PF 2024–26 (forward fit) | worst ticker-day Σ size·y |
|---|---|---|---|---|---|---|
| AH | flat | 3,310 | 1.97 | 1.911 | 1.849 | -123 |
| AH | dist | 3,310 | 1.97 | 2.141 | 1.927 | -173 |
| AH | dist + dv | 3,310 | 1.97 | 2.130 | 1.923 | -171 |
| AH | dist + volat | 3,310 | 1.97 | 2.144 | 1.924 | -169 |
| AH | dist + r | 3,310 | 1.97 | 2.160 | 1.946 | -169 |
| AH | dist + acc | 3,310 | 1.97 | 2.095 | 1.926 | -175 |
| AH | dist + dv + volat | 3,310 | 1.97 | 2.126 | 1.922 | -158 |
| AH | dist + dv + volat + r | 3,310 | 1.97 | 2.135 | 1.935 | -154 |
| AH | dist + dv + volat + r + acc | 3,310 | 1.97 | 2.108 | 1.936 | -154 |
| AH | dv + volat + r + acc | 3,310 | 1.97 | 1.952 | 1.846 | -155 |
| PM | flat | 6,088 | 1.76 | 1.749 | 1.638 | -150 |
| PM | dist | 6,088 | 1.76 | 1.941 | 1.693 | -198 |
| PM | dist + dv | 6,088 | 1.76 | 1.953 | 1.695 | -196 |
| PM | dist + volat | 6,088 | 1.76 | 1.991 | 1.734 | -189 |
| PM | dist + r | 6,088 | 1.76 | 1.972 | 1.702 | -196 |
| PM | dist + acc | 6,088 | 1.76 | 1.943 | 1.689 | -204 |
| PM | dist + dv + volat | 6,088 | 1.76 | 2.053 | 1.753 | -177 |
| PM | dist + dv + volat + r | 6,088 | 1.76 | 2.078 | 1.750 | -176 |
| PM | dist + dv + volat + r + acc | 6,088 | 1.76 | 2.076 | 1.746 | -178 |
| PM | dv + volat + r + acc | 6,088 | 1.76 | 1.805 | 1.645 | -122 |

</details>


## §49bm — Which volatility for DawnFader's sizing (2026-12-26)

User: *"Would 20m volatility the FlushFader way be better than using the 20m standard deviation calculated using the same EWMA? Let's also try calculating the
volume weighted standard deviation and compare it to the other 2."* The reference book now carries sd20 / vsd20 at every anchor (the EWMA, half-life 20 min,
standard deviation of ln price, per 1 s bar / volume-weighted; checked by brute force); `scripts/news/dawnfader_fit_vol.py` → the full tables below.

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

<details>
<summary>The full tables — `scripts/news/dawnfader_fit_vol.py` — click to expand</summary>

**§49bm Which volatility for DawnFader's sizing — FlushFader's volat_20m vs the 20-min EWMA standard deviation (per bar / volume-weighted)**

**The three measures on DawnFader's setups — stopped PF by quintile (setups), mc = 0**

**volat (bp per slot)** — Spearman ρ with y: AH -0.159 · PM -0.134; with the distance +0.18

| quintile | AH | PM | 2016–23 / 2024–26 (both) |
|---|---|---|---|
| 8.03…118 | 2.00 (1,025) | 2.16 (1,141) | 2.99 / 2.01 |
| 118…179 | 2.04 (910) | 1.88 (1,255) | 3.73 / 1.84 |
| 179…262 | 1.94 (754) | 1.78 (1,411) | 3.32 / 1.71 |
| 262…421 | 2.04 (717) | 1.91 (1,448) | 2.58 / 1.89 |
| 421…6.85e+03 | 1.95 (657) | 1.59 (1,508) | 2.91 / 1.55 |

**sd (%)** — Spearman ρ with y: AH -0.084 · PM -0.039; with the distance +0.62

| quintile | AH | PM | 2016–23 / 2024–26 (both) |
|---|---|---|---|
| 0.0414…4.81 | 1.90 (847) | 1.59 (1,455) | 2.43 / 1.65 |
| 4.81…6.62 | 1.97 (869) | 1.51 (1,432) | 2.76 / 1.61 |
| 6.62…8.83 | 1.83 (865) | 1.60 (1,436) | 2.21 / 1.64 |
| 8.83…12.6 | 1.87 (850) | 1.91 (1,451) | 3.29 / 1.76 |
| 12.6…125 | 2.30 (840) | 2.13 (1,461) | 3.52 / 2.03 |

**vsd (%)** — Spearman ρ with y: AH -0.087 · PM -0.042; with the distance +0.65

| quintile | AH | PM | 2016–23 / 2024–26 (both) |
|---|---|---|---|
| 0.0343…4.99 | 1.93 (727) | 1.71 (1,575) | 2.63 / 1.71 |
| 4.99…6.63 | 1.91 (895) | 1.44 (1,406) | 2.41 / 1.56 |
| 6.63…8.55 | 2.03 (899) | 1.79 (1,402) | 2.67 / 1.80 |
| 8.55…11.9 | 1.88 (869) | 1.74 (1,432) | 2.74 / 1.70 |
| 11.9…115 | 2.16 (881) | 2.13 (1,420) | 3.72 / 1.96 |

Spearman between the three: volat/sd20 +0.57 · volat/vsd20 +0.47 · sd20/vsd20 +0.92

Sized PF (Σ size·y); Δ vs flat and vs dist alone [90 %] · share > 0 (paired day bootstrap). (1) odd vs even years cross-fit; (2) fit 2016–23 → apply 2024–26. Terms: dist = ln(decision price / EWMA), dv = ln(1 + \$ traded in the last ~20 min), volat = ln volat_20m, sd / vsd = ln of the 20-min EWMA standard deviation (per bar / volume-weighted), r = the anchor's volume ratio. The coefficient column: × per sd of P(win) odds / mean win / mean loss (the first fold).

**AH — 4,279 setups on 868 days (2016–23 406, 2024–26 3,873); NaN volat 5.0% / sd 0.2% / vsd 0.2% (set to the mean)**

Spearman between the terms: dist/dv +0.38 · dist/volat +0.16 · dist/sd +0.60 · dist/vsd +0.64 · dist/r -0.19 · dv/volat -0.41 · dv/sd +0.14 · dv/vsd +0.19 · dv/r -0.37 · volat/sd +0.59 · volat/vsd +0.48 · volat/r +0.24 · sd/vsd +0.93 · sd/r -0.11 · vsd/r -0.06

**(1) odd / even years**

| sizing | sized PF | Δ vs flat [90 %] · > 0 | Δ vs dist [90 %] · > 0 | 2016–23 / 2024–26 | mean size | p / W / L × per sd |
|---|---|---|---|---|---|---|
| flat | 1.944 | -0.058 [-0.084, -0.029] · 0 % | -0.232 [-0.298, -0.169] · 0 % | 2.93 / 1.87 | 1.09 |  |
| dist | 2.176 | +0.174 [+0.107, +0.248] · 100 % | +0.000 [+0.000, +0.000] · 0 % | 3.53 / 2.07 | 1.01 | dist 1.18/1.19/1.08 |
| dist + volat | 2.181 | +0.179 [+0.110, +0.253] · 100 % | +0.005 [-0.007, +0.016] · 75 % | 3.55 / 2.07 | 1.04 | dist 1.13/1.19/1.03, volat 1.30/1.03/1.42 |
| dist + dv + volat | 2.167 | +0.165 [+0.097, +0.239] · 100 % | -0.009 [-0.028, +0.011] · 24 % | 3.54 / 2.06 | 1.04 | dist 1.24/1.17/1.06, dv 0.81/1.03/0.94, volat 1.17/1.04/1.38 |
| dist + dv + volat + r | 2.180 | +0.178 [+0.109, +0.252] · 100 % | +0.004 [-0.024, +0.031] · 60 % | 3.63 / 2.07 | 1.05 | dist 1.24/1.17/1.07, dv 0.81/1.02/0.96, volat 1.17/1.05/1.37, r 0.99/0.98/1.07 |
| dist + sd | 2.204 | +0.202 [+0.131, +0.277] · 100 % | +0.028 [+0.007, +0.050] · 99 % | 3.55 / 2.10 | 1.04 | dist 1.01/1.17/0.86, sd 1.29/1.03/1.49 |
| dist + dv + sd | 2.196 | +0.194 [+0.122, +0.270] · 100 % | +0.020 [-0.002, +0.043] · 93 % | 3.55 / 2.09 | 1.05 | dist 1.14/1.17/0.95, dv 0.76/1.01/0.81, sd 1.23/1.03/1.44 |
| dist + dv + sd + r | 2.214 | +0.212 [+0.140, +0.291] · 100 % | +0.038 [+0.005, +0.071] · 97 % | 3.64 / 2.10 | 1.06 | dist 1.14/1.17/0.95, dv 0.77/1.01/0.84, sd 1.23/1.03/1.44, r 1.01/0.99/1.12 |
| dist + vsd | 2.212 | +0.211 [+0.139, +0.288] · 100 % | +0.036 [+0.010, +0.064] · 99 % | 3.54 / 2.11 | 1.06 | dist 1.00/1.16/0.84, vsd 1.28/1.04/1.50 |
| dist + dv + vsd | 2.205 | +0.203 [+0.132, +0.280] · 100 % | +0.029 [+0.001, +0.057] · 96 % | 3.54 / 2.10 | 1.06 | dist 1.13/1.16/0.93, dv 0.76/1.01/0.80, vsd 1.24/1.04/1.46 |
| dist + dv + vsd + r | 2.220 | +0.219 [+0.146, +0.296] · 100 % | +0.045 [+0.008, +0.081] · 98 % | 3.63 / 2.11 | 1.07 | dist 1.13/1.15/0.94, dv 0.76/1.01/0.82, vsd 1.24/1.05/1.45, r 1.00/0.98/1.10 |
| dist + dv + volat + vsd + r | 2.191 | +0.190 [+0.120, +0.268] · 100 % | +0.016 [-0.023, +0.053] · 74 % | 3.52 / 2.09 | 1.09 | dist 1.13/1.16/0.93, dv 0.79/1.02/0.91, volat 1.09/1.04/1.22, vsd 1.18/1.03/1.30, r 0.99/0.98/1.07 |

**(2) 2016–23 → 2024–26**

| sizing | sized PF | Δ vs flat [90 %] · > 0 | Δ vs dist [90 %] · > 0 | 2016–23 / 2024–26 | mean size | p / W / L × per sd |
|---|---|---|---|---|---|---|
| flat | 1.904 | +0.000 [-0.000, +0.000] · 40 % | -0.084 [-0.115, -0.056] · 0 % | — / 1.90 | 1.97 |  |
| dist | 1.989 | +0.084 [+0.056, +0.115] · 100 % | +0.000 [+0.000, +0.000] · 0 % | — / 1.99 | 1.58 | dist 1.31/1.17/1.13 |
| dist + volat | 1.985 | +0.081 [+0.055, +0.110] · 100 % | -0.004 [-0.014, +0.007] · 29 % | — / 1.99 | 1.66 | dist 1.25/1.16/1.08, volat 1.33/1.03/1.47 |
| dist + dv + volat | 1.991 | +0.087 [+0.051, +0.128] · 100 % | +0.003 [-0.021, +0.027] · 58 % | — / 1.99 | 1.53 | dist 1.44/1.13/1.11, dv 0.70/1.08/0.93, volat 1.11/1.07/1.41 |
| dist + dv + volat + r | 2.017 | +0.113 [+0.067, +0.164] · 100 % | +0.028 [-0.012, +0.069] · 88 % | — / 2.02 | 1.42 | dist 1.43/1.13/1.13, dv 0.68/1.07/0.95, volat 1.13/1.08/1.40, r 0.88/0.95/1.09 |
| dist + sd | 1.994 | +0.090 [+0.061, +0.120] · 100 % | +0.005 [+0.002, +0.009] · 100 % | — / 1.99 | 1.59 | dist 1.00/1.12/0.81, sd 1.46/1.07/1.61 |
| dist + dv + sd | 2.000 | +0.096 [+0.057, +0.139] · 100 % | +0.011 [-0.012, +0.035] · 79 % | — / 2.00 | 1.44 | dist 1.23/1.10/0.90, dv 0.70/1.04/0.85, sd 1.29/1.08/1.51 |
| dist + dv + sd + r | 2.026 | +0.122 [+0.073, +0.175] · 100 % | +0.038 [-0.004, +0.080] · 93 % | — / 2.03 | 1.36 | dist 1.22/1.10/0.91, dv 0.67/1.03/0.88, sd 1.29/1.08/1.50, r 0.89/0.96/1.14 |
| dist + vsd | 2.015 | +0.111 [+0.080, +0.145] · 100 % | +0.027 [+0.014, +0.040] · 100 % | — / 2.02 | 1.62 | dist 1.05/1.11/0.78, vsd 1.35/1.08/1.66 |
| dist + dv + vsd | 2.025 | +0.121 [+0.079, +0.167] · 100 % | +0.036 [+0.009, +0.065] · 99 % | — / 2.02 | 1.45 | dist 1.27/1.09/0.87, dv 0.68/1.04/0.83, vsd 1.23/1.08/1.56 |
| dist + dv + vsd + r | 2.045 | +0.141 [+0.089, +0.197] · 100 % | +0.056 [+0.011, +0.102] · 98 % | — / 2.05 | 1.36 | dist 1.26/1.09/0.88, dv 0.65/1.03/0.86, vsd 1.24/1.09/1.54, r 0.89/0.96/1.13 |
| dist + dv + volat + vsd + r | 2.033 | +0.129 [+0.081, +0.185] · 100 % | +0.045 [+0.001, +0.090] · 96 % | — / 2.03 | 1.40 | dist 1.27/1.09/0.90, dv 0.67/1.06/0.94, volat 1.05/1.06/1.25, vsd 1.20/1.05/1.37, r 0.88/0.95/1.10 |

**PM — 7,261 setups on 1,060 days (2016–23 764, 2024–26 6,497); NaN volat 6.9% / sd 0.4% / vsd 0.4% (set to the mean)**

Spearman between the terms: dist/dv +0.48 · dist/volat +0.17 · dist/sd +0.64 · dist/vsd +0.67 · dist/r -0.24 · dv/volat -0.42 · dv/sd +0.15 · dv/vsd +0.20 · dv/r -0.43 · volat/sd +0.58 · volat/vsd +0.48 · volat/r +0.30 · sd/vsd +0.92 · sd/r -0.08 · vsd/r -0.05

**(1) odd / even years**

| sizing | sized PF | Δ vs flat [90 %] · > 0 | Δ vs dist [90 %] · > 0 | 2016–23 / 2024–26 | mean size | p / W / L × per sd |
|---|---|---|---|---|---|---|
| flat | 1.799 | -0.008 [-0.016, +0.001] · 8 % | -0.213 [-0.274, -0.157] · 0 % | 3.02 / 1.70 | 0.85 |  |
| dist | 2.013 | +0.206 [+0.150, +0.266] · 100 % | +0.000 [+0.000, +0.000] · 0 % | 3.46 / 1.88 | 0.79 | dist 1.00/1.29/1.09 |
| dist + volat | 2.054 | +0.247 [+0.188, +0.314] · 100 % | +0.042 [+0.017, +0.066] · 99 % | 3.57 / 1.92 | 0.86 | dist 0.98/1.29/1.03, volat 1.17/1.04/1.41 |
| dist + dv + volat | 2.113 | +0.307 [+0.242, +0.379] · 100 % | +0.101 [+0.057, +0.143] · 100 % | 3.56 / 1.97 | 0.87 | dist 1.15/1.26/1.04, dv 0.73/1.06/0.98, volat 1.00/1.06/1.40 |
| dist + dv + volat + r | 2.144 | +0.337 [+0.270, +0.412] · 100 % | +0.131 [+0.085, +0.177] · 100 % | 3.55 / 2.00 | 0.87 | dist 1.16/1.25/1.05, dv 0.74/1.05/1.00, volat 1.00/1.07/1.38, r 1.02/0.96/1.08 |
| dist + sd | 2.022 | +0.215 [+0.157, +0.277] · 100 % | +0.009 [+0.002, +0.016] · 98 % | 3.48 / 1.89 | 0.81 | dist 0.84/1.20/0.82, sd 1.30/1.14/1.54 |
| dist + dv + sd | 2.036 | +0.229 [+0.170, +0.293] · 100 % | +0.023 [+0.008, +0.038] · 100 % | 3.45 / 1.90 | 0.79 | dist 1.01/1.17/0.91, dv 0.76/1.05/0.86, sd 1.20/1.15/1.47 |
| dist + dv + sd + r | 2.088 | +0.281 [+0.217, +0.351] · 100 % | +0.075 [+0.047, +0.104] · 100 % | 3.45 / 1.95 | 0.82 | dist 1.01/1.17/0.91, dv 0.76/1.04/0.90, sd 1.20/1.15/1.47, r 1.02/0.97/1.14 |
| dist + vsd | 2.025 | +0.218 [+0.161, +0.279] · 100 % | +0.012 [-0.006, +0.029] · 86 % | 3.47 / 1.89 | 0.83 | dist 0.88/1.19/0.79, vsd 1.20/1.14/1.59 |
| dist + dv + vsd | 2.041 | +0.234 [+0.177, +0.298] · 100 % | +0.029 [+0.004, +0.053] · 98 % | 3.44 / 1.91 | 0.81 | dist 1.07/1.17/0.87, dv 0.74/1.04/0.86, vsd 1.11/1.15/1.52 |
| dist + dv + vsd + r | 2.091 | +0.284 [+0.221, +0.353] · 100 % | +0.079 [+0.045, +0.112] · 100 % | 3.44 / 1.96 | 0.83 | dist 1.07/1.16/0.88, dv 0.75/1.03/0.89, vsd 1.10/1.15/1.51, r 1.02/0.97/1.12 |
| dist + dv + volat + vsd + r | 2.148 | +0.341 [+0.273, +0.418] · 100 % | +0.136 [+0.091, +0.180] · 100 % | 3.55 / 2.01 | 0.87 | dist 1.07/1.16/0.88, dv 0.73/1.04/0.97, volat 0.95/1.02/1.21, vsd 1.13/1.14/1.35, r 1.02/0.96/1.09 |

**(2) 2016–23 → 2024–26**

| sizing | sized PF | Δ vs flat [90 %] · > 0 | Δ vs dist [90 %] · > 0 | 2016–23 / 2024–26 | mean size | p / W / L × per sd |
|---|---|---|---|---|---|---|
| flat | 1.699 | +0.000 [+0.000, +0.000] · 0 % | -0.060 [-0.077, -0.044] · 0 % | — / 1.70 | 2.00 |  |
| dist | 1.759 | +0.060 [+0.044, +0.077] · 100 % | +0.000 [+0.000, +0.000] · 0 % | — / 1.76 | 1.64 | dist 1.25/1.26/1.29 |
| dist + volat | 1.801 | +0.101 [+0.080, +0.126] · 100 % | +0.042 [+0.030, +0.054] · 100 % | — / 1.80 | 1.64 | dist 1.18/1.25/1.12, volat 1.19/1.04/1.43 |
| dist + dv + volat | 1.817 | +0.118 [+0.094, +0.143] · 100 % | +0.058 [+0.040, +0.076] · 100 % | — / 1.82 | 1.62 | dist 1.25/1.22/1.12, dv 0.84/1.07/1.01, volat 1.05/1.08/1.44 |
| dist + dv + volat + r | 1.814 | +0.115 [+0.092, +0.140] · 100 % | +0.055 [+0.037, +0.073] · 100 % | — / 1.81 | 1.62 | dist 1.27/1.22/1.12, dv 0.85/1.07/1.02, volat 1.03/1.09/1.43, r 1.07/0.99/1.04 |
| dist + sd | 1.770 | +0.071 [+0.053, +0.091] · 100 % | +0.011 [+0.003, +0.020] · 99 % | — / 1.77 | 1.65 | dist 0.95/1.21/0.86, sd 1.44/1.07/1.73 |
| dist + dv + sd | 1.772 | +0.072 [+0.053, +0.094] · 100 % | +0.012 [+0.004, +0.021] · 99 % | — / 1.77 | 1.65 | dist 1.02/1.19/0.91, dv 0.87/1.04/0.87, sd 1.35/1.09/1.62 |
| dist + dv + sd + r | 1.777 | +0.078 [+0.058, +0.100] · 100 % | +0.018 [+0.009, +0.027] · 100 % | — / 1.78 | 1.64 | dist 1.03/1.19/0.91, dv 0.90/1.04/0.91, sd 1.36/1.09/1.63, r 1.09/1.00/1.11 |
| dist + vsd | 1.776 | +0.077 [+0.059, +0.096] · 100 % | +0.017 [+0.009, +0.025] · 100 % | — / 1.78 | 1.65 | dist 0.95/1.21/0.85, vsd 1.43/1.07/1.72 |
| dist + dv + vsd | 1.776 | +0.077 [+0.057, +0.098] · 100 % | +0.017 [+0.009, +0.025] · 100 % | — / 1.78 | 1.65 | dist 1.01/1.19/0.90, dv 0.86/1.04/0.86, vsd 1.34/1.09/1.61 |
| dist + dv + vsd + r | 1.780 | +0.081 [+0.061, +0.102] · 100 % | +0.021 [+0.013, +0.030] · 100 % | — / 1.78 | 1.64 | dist 1.03/1.19/0.91, dv 0.88/1.04/0.88, vsd 1.34/1.09/1.61, r 1.08/0.99/1.09 |
| dist + dv + volat + vsd + r | 1.812 | +0.112 [+0.089, +0.137] · 100 % | +0.052 [+0.037, +0.068] · 100 % | — / 1.81 | 1.62 | dist 1.03/1.19/0.91, dv 0.83/1.07/0.97, volat 0.89/1.07/1.20, vsd 1.42/1.06/1.44, r 1.09/0.99/1.06 |

**The one-position-per-ticker book with the out-of-sample sizes (odd / even cross-fit; forward = 2024–26 only)**

| group | sizing | legs | flat PF | sized PF (odd/even) | sized PF 2024–26 (forward fit) | worst ticker-day Σ size·y |
|---|---|---|---|---|---|---|
| AH | flat | 3,310 | 1.97 | 1.911 | 1.849 | -123 |
| AH | dist | 3,310 | 1.97 | 2.141 | 1.927 | -173 |
| AH | dist + volat | 3,310 | 1.97 | 2.144 | 1.924 | -169 |
| AH | dist + dv + volat | 3,310 | 1.97 | 2.126 | 1.922 | -158 |
| AH | dist + dv + volat + r | 3,310 | 1.97 | 2.135 | 1.935 | -154 |
| AH | dist + sd | 3,310 | 1.97 | 2.155 | 1.932 | -167 |
| AH | dist + dv + sd | 3,310 | 1.97 | 2.144 | 1.930 | -165 |
| AH | dist + dv + sd + r | 3,310 | 1.97 | 2.157 | 1.941 | -153 |
| AH | dist + vsd | 3,310 | 1.97 | 2.154 | 1.950 | -163 |
| AH | dist + dv + vsd | 3,310 | 1.97 | 2.144 | 1.949 | -159 |
| AH | dist + dv + vsd + r | 3,310 | 1.97 | 2.156 | 1.955 | -152 |
| AH | dist + dv + volat + vsd + r | 3,310 | 1.97 | 2.130 | 1.947 | -154 |
| PM | flat | 6,088 | 1.76 | 1.749 | 1.638 | -150 |
| PM | dist | 6,088 | 1.76 | 1.941 | 1.693 | -198 |
| PM | dist + volat | 6,088 | 1.76 | 1.991 | 1.734 | -189 |
| PM | dist + dv + volat | 6,088 | 1.76 | 2.053 | 1.753 | -177 |
| PM | dist + dv + volat + r | 6,088 | 1.76 | 2.078 | 1.750 | -176 |
| PM | dist + sd | 6,088 | 1.76 | 1.951 | 1.705 | -195 |
| PM | dist + dv + sd | 6,088 | 1.76 | 1.967 | 1.705 | -192 |
| PM | dist + dv + sd + r | 6,088 | 1.76 | 2.010 | 1.710 | -188 |
| PM | dist + vsd | 6,088 | 1.76 | 1.958 | 1.711 | -191 |
| PM | dist + dv + vsd | 6,088 | 1.76 | 1.976 | 1.710 | -188 |
| PM | dist + dv + vsd + r | 6,088 | 1.76 | 2.016 | 1.714 | -186 |
| PM | dist + dv + volat + vsd + r | 6,088 | 1.76 | 2.082 | 1.747 | -176 |

</details>


## §49bn — The efficiency ratio as a DawnFader sizing feature (2026-12-26)

User: *"test the efficiency ratio as a feature. I'd like to use the 20-60m low as the anchor for it since that worked much better for SpringFlyer, but let's also
test the regular 20-60m variants of it."* The reference book now carries, at every anchor, er_W = ln(P / the 30 s slot VWAP W min ago) / Σ |Δ ln slot VWAP|
(signed) and erl_W = the same from the window's LOWEST slot VWAP (SpringFlyer's erlow), W = 20 / 30 / 45 / 60 min, plus the low's age and the run from it
(checked by brute force; DawnFader still reproduces exactly). `scripts/news/dawnfader_fit_er.py` → the full tables below, on top of the decided base model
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

<details>
<summary>The full tables — `scripts/news/dawnfader_fit_er.py` — click to expand</summary>

**§49bn The efficiency ratio as a DawnFader sizing feature — the window's start vs the window's low as the anchor**

**The variants on DawnFader's setups — stopped PF by quintile (setups), mc = 0**

**er20** — Spearman ρ with y: AH -0.079 · PM -0.058; with the distance -0.11, with volat +0.46

| quintile | AH | PM | 2016–23 / 2024–26 (both) |
|---|---|---|---|
| 0.00091…0.308 | 2.18 (978) | 2.05 (1,286) | 4.62 / 2.05 |
| 0.308…0.428 | 1.78 (911) | 1.76 (1,353) | 3.37 / 1.69 |
| 0.428…0.547 | 1.79 (878) | 1.84 (1,386) | 2.98 / 1.71 |
| 0.547…0.736 | 2.29 (710) | 1.74 (1,554) | 3.16 / 1.75 |
| 0.736…1 | 2.02 (707) | 1.70 (1,557) | 2.64 / 1.66 |

**er30** — Spearman ρ with y: AH -0.092 · PM -0.054; with the distance -0.10, with volat +0.53

| quintile | AH | PM | 2016–23 / 2024–26 (both) |
|---|---|---|---|
| -0.315…0.246 | 2.09 (1,007) | 2.05 (1,257) | 4.47 / 2.03 |
| 0.246…0.368 | 1.98 (950) | 1.71 (1,314) | 2.97 / 1.76 |
| 0.368…0.496 | 1.74 (840) | 1.83 (1,424) | 3.47 / 1.65 |
| 0.496…0.701 | 2.15 (669) | 1.84 (1,595) | 3.03 / 1.78 |
| 0.701…1 | 2.07 (718) | 1.65 (1,546) | 2.65 / 1.65 |

**er45** — Spearman ρ with y: AH -0.090 · PM -0.054; with the distance -0.10, with volat +0.60

| quintile | AH | PM | 2016–23 / 2024–26 (both) |
|---|---|---|---|
| -0.315…0.2 | 2.08 (1,030) | 1.94 (1,234) | 5.51 / 1.95 |
| 0.2…0.32 | 1.90 (978) | 1.60 (1,286) | 3.52 / 1.64 |
| 0.32…0.451 | 1.72 (782) | 2.01 (1,482) | 3.05 / 1.79 |
| 0.451…0.684 | 2.21 (656) | 1.88 (1,608) | 2.77 / 1.86 |
| 0.684…1 | 2.12 (738) | 1.62 (1,526) | 2.88 / 1.62 |

**er60** — Spearman ρ with y: AH -0.086 · PM -0.049; with the distance -0.08, with volat +0.63

| quintile | AH | PM | 2016–23 / 2024–26 (both) |
|---|---|---|---|
| -0.315…0.184 | 1.97 (1,067) | 1.83 (1,197) | 4.94 / 1.85 |
| 0.184…0.297 | 1.92 (987) | 1.67 (1,277) | 3.55 / 1.69 |
| 0.297…0.431 | 1.79 (727) | 1.95 (1,537) | 2.81 / 1.79 |
| 0.431…0.67 | 2.21 (648) | 1.88 (1,616) | 3.04 / 1.84 |
| 0.67…1 | 2.13 (755) | 1.65 (1,509) | 2.83 / 1.66 |

**erl20** — Spearman ρ with y: AH -0.070 · PM -0.057; with the distance -0.14, with volat +0.33

| quintile | AH | PM | 2016–23 / 2024–26 (both) |
|---|---|---|---|
| 0.142…0.454 | 2.03 (878) | 2.09 (1,386) | 3.63 / 2.01 |
| 0.454…0.564 | 1.95 (870) | 1.68 (1,394) | 3.03 / 1.69 |
| 0.564…0.691 | 2.10 (826) | 2.03 (1,438) | 3.48 / 1.89 |
| 0.691…0.882 | 2.09 (762) | 1.62 (1,502) | 3.40 / 1.61 |
| 0.882…1 | 1.87 (848) | 1.67 (1,416) | 2.25 / 1.67 |

**erl30** — Spearman ρ with y: AH -0.065 · PM -0.052; with the distance -0.15, with volat +0.40

| quintile | AH | PM | 2016–23 / 2024–26 (both) |
|---|---|---|---|
| 0.12…0.39 | 2.03 (886) | 1.96 (1,378) | 3.57 / 1.95 |
| 0.39…0.498 | 1.60 (910) | 1.92 (1,354) | 3.22 / 1.69 |
| 0.498…0.634 | 2.06 (785) | 1.81 (1,479) | 3.30 / 1.74 |
| 0.634…0.854 | 2.49 (751) | 1.66 (1,513) | 3.28 / 1.76 |
| 0.854…1 | 1.91 (852) | 1.70 (1,412) | 2.41 / 1.70 |

**erl45** — Spearman ρ with y: AH -0.072 · PM -0.049; with the distance -0.16, with volat +0.46

| quintile | AH | PM | 2016–23 / 2024–26 (both) |
|---|---|---|---|
| 0.0731…0.333 | 2.08 (934) | 1.79 (1,330) | 3.87 / 1.85 |
| 0.333…0.445 | 1.71 (883) | 1.89 (1,381) | 2.65 / 1.76 |
| 0.445…0.589 | 1.85 (775) | 2.04 (1,489) | 3.30 / 1.83 |
| 0.589…0.831 | 2.43 (745) | 1.62 (1,519) | 3.48 / 1.69 |
| 0.831…1 | 1.96 (847) | 1.71 (1,417) | 2.47 / 1.71 |

**erl60** — Spearman ρ with y: AH -0.081 · PM -0.047; with the distance -0.18, with volat +0.50

| quintile | AH | PM | 2016–23 / 2024–26 (both) |
|---|---|---|---|
| 0.0562…0.296 | 2.09 (958) | 1.80 (1,306) | 3.03 / 1.88 |
| 0.296…0.41 | 1.82 (843) | 1.76 (1,421) | 3.19 / 1.69 |
| 0.41…0.566 | 1.94 (791) | 2.06 (1,473) | 3.11 / 1.89 |
| 0.566…0.818 | 2.20 (740) | 1.70 (1,524) | 3.49 / 1.68 |
| 0.818…1 | 1.97 (852) | 1.69 (1,412) | 2.49 / 1.70 |

Median low age (min) / run from the low (%): 20m 16 / 26 · 30m 21 / 28 · 45m 27 / 30 · 60m 32 / 32

Sized PF (Σ size·y); Δ vs flat and vs THE BASE (dist + dv + volat + r) [90 %] · share > 0 (paired day bootstrap). (1) odd vs even years cross-fit; (2) fit 2016–23 → apply 2024–26. Terms: dist = ln(decision price / EWMA), dv = ln(1 + \$ traded in the last ~20 min), volat = ln volat_20m, r = the anchor's volume ratio, er / erl W = the efficiency ratio over W min / from the W-min low (30 s slot VWAPs). The coefficient column: × per sd of P(win) odds / mean win / mean loss (the first fold).

**AH — 4,279 setups on 868 days (2016–23 406, 2024–26 3,873); NaN volat 5.0% / er60 2.2% (set to the mean)**

Spearman of the ER variants with the base terms: er20: dist -0.06, dv -0.41, volat +0.49, r +0.36 · er30: dist -0.05, dv -0.42, volat +0.57, r +0.32 · er45: dist -0.05, dv -0.42, volat +0.64, r +0.30 · er60: dist -0.04, dv -0.41, volat +0.68, r +0.27 · erl20: dist -0.11, dv -0.39, volat +0.37, r +0.46 · erl30: dist -0.14, dv -0.42, volat +0.45, r +0.42 · erl45: dist -0.15, dv -0.43, volat +0.51, r +0.36 · erl60: dist -0.16, dv -0.44, volat +0.54, r +0.35

**(1) odd / even years**

| sizing | sized PF | Δ vs flat [90 %] · > 0 | Δ vs base [90 %] · > 0 | 2016–23 / 2024–26 | mean size | p / W / L × per sd |
|---|---|---|---|---|---|---|
| flat | 1.944 | -0.058 [-0.084, -0.029] · 0 % | -0.235 [-0.306, -0.172] · 0 % | 2.93 / 1.87 | 1.09 |  |
| dist | 2.176 | +0.174 [+0.107, +0.248] · 100 % | -0.004 [-0.031, +0.024] · 40 % | 3.53 / 2.07 | 1.01 | dist 1.18/1.19/1.08 |
| dist + dv + volat + r | 2.180 | +0.178 [+0.109, +0.252] · 100 % | +0.000 [+0.000, +0.000] · 0 % | 3.63 / 2.07 | 1.05 | dist 1.24/1.17/1.07, dv 0.81/1.02/0.96, volat 1.17/1.05/1.37, r 0.99/0.98/1.07 |
| dist + dv + volat + r + er20 | 2.172 | +0.170 [+0.103, +0.245] · 100 % | -0.007 [-0.026, +0.010] · 24 % | 3.48 / 2.06 | 1.07 | dist 1.24/1.17/1.07, dv 0.81/1.03/0.96, volat 1.17/1.04/1.35, r 0.99/0.98/1.06, er20 1.00/1.01/1.03 |
| dist + dv + volat + r + er30 | 2.188 | +0.186 [+0.118, +0.261] · 100 % | +0.008 [-0.009, +0.025] · 78 % | 3.48 / 2.08 | 1.06 | dist 1.24/1.17/1.07, dv 0.82/1.03/0.96, volat 1.15/1.04/1.36, r 0.99/0.98/1.06, er30 1.04/1.02/1.02 |
| dist + dv + volat + r + er45 | 2.192 | +0.190 [+0.122, +0.265] · 100 % | +0.012 [-0.011, +0.035] · 81 % | 3.51 / 2.08 | 1.07 | dist 1.24/1.17/1.07, dv 0.81/1.03/0.96, volat 1.16/1.03/1.37, r 0.99/0.98/1.07, er45 1.02/1.02/1.00 |
| dist + dv + volat + r + er60 | 2.205 | +0.203 [+0.133, +0.279] · 100 % | +0.025 [-0.003, +0.052] · 93 % | 3.51 / 2.09 | 1.07 | dist 1.24/1.17/1.07, dv 0.81/1.03/0.95, volat 1.15/1.03/1.38, r 0.99/0.98/1.07, er60 1.03/1.03/0.98 |
| dist + dv + volat + r + erl20 | 2.178 | +0.176 [+0.109, +0.251] · 100 % | -0.002 [-0.017, +0.013] · 42 % | 3.54 / 2.07 | 1.06 | dist 1.24/1.17/1.07, dv 0.81/1.03/0.96, volat 1.18/1.04/1.37, r 1.00/0.97/1.06, erl20 0.99/1.02/1.01 |
| dist + dv + volat + r + erl30 | 2.183 | +0.182 [+0.112, +0.257] · 100 % | +0.004 [-0.018, +0.026] · 62 % | 3.58 / 2.07 | 1.06 | dist 1.24/1.17/1.07, dv 0.81/1.03/0.96, volat 1.18/1.04/1.37, r 0.99/0.97/1.07, erl30 1.00/1.02/1.00 |
| dist + dv + volat + r + erl45 | 2.198 | +0.196 [+0.127, +0.274] · 100 % | +0.018 [-0.003, +0.040] · 92 % | 3.60 / 2.08 | 1.06 | dist 1.24/1.17/1.07, dv 0.81/1.03/0.95, volat 1.16/1.04/1.38, r 0.99/0.98/1.07, erl45 1.02/1.02/0.98 |
| dist + dv + volat + r + erl60 | 2.191 | +0.189 [+0.119, +0.266] · 100 % | +0.011 [-0.010, +0.032] · 81 % | 3.60 / 2.07 | 1.06 | dist 1.24/1.17/1.07, dv 0.81/1.03/0.95, volat 1.17/1.04/1.38, r 0.99/0.98/1.07, erl60 1.00/1.02/0.99 |

**(2) 2016–23 → 2024–26**

| sizing | sized PF | Δ vs flat [90 %] · > 0 | Δ vs base [90 %] · > 0 | 2016–23 / 2024–26 | mean size | p / W / L × per sd |
|---|---|---|---|---|---|---|
| flat | 1.904 | +0.000 [-0.000, +0.000] · 43 % | -0.113 [-0.164, -0.067] · 0 % | — / 1.90 | 1.97 |  |
| dist | 1.989 | +0.084 [+0.056, +0.115] · 100 % | -0.028 [-0.069, +0.012] · 12 % | — / 1.99 | 1.58 | dist 1.31/1.17/1.13 |
| dist + dv + volat + r | 2.017 | +0.113 [+0.067, +0.164] · 100 % | +0.000 [+0.000, +0.000] · 0 % | — / 2.02 | 1.42 | dist 1.43/1.13/1.13, dv 0.68/1.07/0.95, volat 1.13/1.08/1.40, r 0.88/0.95/1.09 |
| dist + dv + volat + r + er20 | 2.029 | +0.125 [+0.076, +0.180] · 100 % | +0.013 [+0.006, +0.021] · 100 % | — / 2.03 | 1.38 | dist 1.46/1.12/1.13, dv 0.69/1.06/0.95, volat 1.06/1.10/1.36, r 0.85/0.97/1.07, er20 1.15/0.96/1.05 |
| dist + dv + volat + r + er30 | 2.035 | +0.131 [+0.081, +0.186] · 100 % | +0.018 [+0.009, +0.028] · 100 % | — / 2.04 | 1.37 | dist 1.46/1.12/1.13, dv 0.69/1.06/0.94, volat 1.06/1.10/1.38, r 0.86/0.96/1.09, er30 1.14/0.97/1.03 |
| dist + dv + volat + r + er45 | 2.068 | +0.164 [+0.106, +0.226] · 100 % | +0.051 [+0.030, +0.074] · 100 % | — / 2.07 | 1.31 | dist 1.49/1.12/1.12, dv 0.69/1.06/0.95, volat 1.01/1.10/1.40, r 0.85/0.96/1.09, er45 1.22/0.96/0.99 |
| dist + dv + volat + r + er60 | 2.083 | +0.179 [+0.117, +0.243] · 100 % | +0.066 [+0.041, +0.092] · 100 % | — / 2.08 | 1.29 | dist 1.51/1.12/1.12, dv 0.69/1.06/0.95, volat 1.00/1.10/1.41, r 0.85/0.96/1.10, er60 1.24/0.97/0.98 |
| dist + dv + volat + r + erl20 | 2.010 | +0.106 [+0.061, +0.156] · 100 % | -0.007 [-0.012, -0.001] · 2 % | — / 2.01 | 1.43 | dist 1.44/1.12/1.13, dv 0.68/1.05/0.95, volat 1.11/1.10/1.38, r 0.87/0.97/1.08, erl20 1.05/0.94/1.03 |
| dist + dv + volat + r + erl30 | 2.041 | +0.137 [+0.086, +0.194] · 100 % | +0.025 [+0.013, +0.038] · 100 % | — / 2.04 | 1.37 | dist 1.48/1.12/1.13, dv 0.69/1.06/0.95, volat 1.06/1.10/1.39, r 0.84/0.97/1.09, erl30 1.17/0.95/1.02 |
| dist + dv + volat + r + erl45 | 2.057 | +0.152 [+0.094, +0.212] · 100 % | +0.040 [+0.017, +0.064] · 100 % | — / 2.06 | 1.32 | dist 1.51/1.12/1.12, dv 0.69/1.06/0.95, volat 1.02/1.10/1.40, r 0.84/0.96/1.10, erl45 1.25/0.95/0.99 |
| dist + dv + volat + r + erl60 | 2.059 | +0.155 [+0.094, +0.218] · 100 % | +0.043 [+0.015, +0.071] · 99 % | — / 2.06 | 1.31 | dist 1.54/1.12/1.12, dv 0.70/1.06/0.95, volat 0.99/1.11/1.41, r 0.84/0.96/1.10, erl60 1.29/0.95/0.99 |

**PM — 7,261 setups on 1,060 days (2016–23 764, 2024–26 6,497); NaN volat 6.9% / er60 1.7% (set to the mean)**

Spearman of the ER variants with the base terms: er20: dist -0.15, dv -0.47, volat +0.42, r +0.34 · er30: dist -0.15, dv -0.49, volat +0.50, r +0.32 · er45: dist -0.14, dv -0.48, volat +0.56, r +0.31 · er60: dist -0.12, dv -0.47, volat +0.58, r +0.30 · erl20: dist -0.16, dv -0.43, volat +0.31, r +0.37 · erl30: dist -0.16, dv -0.47, volat +0.38, r +0.36 · erl45: dist -0.18, dv -0.48, volat +0.43, r +0.34 · erl60: dist -0.19, dv -0.49, volat +0.47, r +0.33

**(1) odd / even years**

| sizing | sized PF | Δ vs flat [90 %] · > 0 | Δ vs base [90 %] · > 0 | 2016–23 / 2024–26 | mean size | p / W / L × per sd |
|---|---|---|---|---|---|---|
| flat | 1.799 | -0.008 [-0.016, +0.001] · 8 % | -0.344 [-0.422, -0.276] · 0 % | 3.02 / 1.70 | 0.85 |  |
| dist | 2.013 | +0.206 [+0.150, +0.266] · 100 % | -0.131 [-0.177, -0.085] · 0 % | 3.46 / 1.88 | 0.79 | dist 1.00/1.29/1.09 |
| dist + dv + volat + r | 2.144 | +0.337 [+0.270, +0.412] · 100 % | +0.000 [+0.000, +0.000] · 0 % | 3.55 / 2.00 | 0.87 | dist 1.16/1.25/1.05, dv 0.74/1.05/1.00, volat 1.00/1.07/1.38, r 1.02/0.96/1.08 |
| dist + dv + volat + r + er20 | 2.143 | +0.337 [+0.269, +0.413] · 100 % | -0.000 [-0.002, +0.002] · 47 % | 3.56 / 2.00 | 0.87 | dist 1.16/1.25/1.06, dv 0.74/1.04/1.00, volat 1.00/1.07/1.38, r 1.02/0.96/1.08, er20 1.01/1.00/1.00 |
| dist + dv + volat + r + er30 | 2.145 | +0.338 [+0.270, +0.414] · 100 % | +0.001 [-0.002, +0.004] · 74 % | 3.55 / 2.00 | 0.87 | dist 1.16/1.25/1.05, dv 0.74/1.04/0.99, volat 1.00/1.07/1.39, r 1.02/0.96/1.08, er30 1.01/0.99/0.98 |
| dist + dv + volat + r + er45 | 2.147 | +0.340 [+0.272, +0.417] · 100 % | +0.004 [-0.001, +0.009] · 88 % | 3.54 / 2.00 | 0.87 | dist 1.16/1.25/1.05, dv 0.74/1.04/0.99, volat 0.99/1.07/1.39, r 1.02/0.96/1.08, er45 1.02/0.99/0.97 |
| dist + dv + volat + r + er60 | 2.150 | +0.343 [+0.274, +0.421] · 100 % | +0.007 [-0.001, +0.015] · 91 % | 3.53 / 2.01 | 0.87 | dist 1.16/1.25/1.05, dv 0.74/1.04/0.99, volat 0.99/1.07/1.40, r 1.02/0.96/1.08, er60 1.03/1.00/0.96 |
| dist + dv + volat + r + erl20 | 2.148 | +0.341 [+0.275, +0.417] · 100 % | +0.005 [-0.002, +0.011] · 87 % | 3.58 / 2.01 | 0.88 | dist 1.16/1.25/1.06, dv 0.72/1.05/1.00, volat 1.01/1.07/1.38, r 1.03/0.96/1.08, erl20 0.95/1.01/0.99 |
| dist + dv + volat + r + erl30 | 2.143 | +0.336 [+0.269, +0.413] · 100 % | -0.000 [-0.002, +0.001] · 37 % | 3.56 / 2.00 | 0.87 | dist 1.16/1.25/1.06, dv 0.73/1.05/0.99, volat 1.00/1.07/1.38, r 1.02/0.96/1.08, erl30 0.98/1.00/0.98 |
| dist + dv + volat + r + erl45 | 2.143 | +0.336 [+0.267, +0.413] · 100 % | -0.001 [-0.006, +0.004] · 39 % | 3.54 / 2.00 | 0.87 | dist 1.16/1.25/1.05, dv 0.74/1.05/0.99, volat 1.00/1.07/1.39, r 1.02/0.96/1.08, erl45 1.01/1.00/0.97 |
| dist + dv + volat + r + erl60 | 2.145 | +0.339 [+0.270, +0.416] · 100 % | +0.002 [-0.004, +0.008] · 70 % | 3.53 / 2.00 | 0.87 | dist 1.16/1.25/1.05, dv 0.74/1.05/0.99, volat 1.00/1.07/1.39, r 1.02/0.96/1.08, erl60 1.01/1.00/0.97 |

**(2) 2016–23 → 2024–26**

| sizing | sized PF | Δ vs flat [90 %] · > 0 | Δ vs base [90 %] · > 0 | 2016–23 / 2024–26 | mean size | p / W / L × per sd |
|---|---|---|---|---|---|---|
| flat | 1.699 | +0.000 [+0.000, +0.000] · 0 % | -0.115 [-0.140, -0.092] · 0 % | — / 1.70 | 2.00 |  |
| dist | 1.759 | +0.060 [+0.044, +0.077] · 100 % | -0.055 [-0.073, -0.037] · 0 % | — / 1.76 | 1.64 | dist 1.25/1.26/1.29 |
| dist + dv + volat + r | 1.814 | +0.115 [+0.092, +0.140] · 100 % | +0.000 [+0.000, +0.000] · 0 % | — / 1.81 | 1.62 | dist 1.27/1.22/1.12, dv 0.85/1.07/1.02, volat 1.03/1.09/1.43, r 1.07/0.99/1.04 |
| dist + dv + volat + r + er20 | 1.818 | +0.119 [+0.094, +0.145] · 100 % | +0.004 [+0.002, +0.006] · 100 % | — / 1.82 | 1.60 | dist 1.30/1.21/1.13, dv 0.85/1.07/1.02, volat 1.00/1.10/1.41, r 1.06/0.99/1.03, er20 1.07/0.97/1.03 |
| dist + dv + volat + r + er30 | 1.814 | +0.115 [+0.092, +0.140] · 100 % | +0.000 [-0.000, +0.001] · 82 % | — / 1.81 | 1.62 | dist 1.29/1.21/1.12, dv 0.85/1.07/1.02, volat 1.01/1.11/1.43, r 1.07/0.99/1.04, er30 1.04/0.96/1.00 |
| dist + dv + volat + r + er45 | 1.814 | +0.115 [+0.092, +0.140] · 100 % | +0.000 [-0.001, +0.001] · 55 % | — / 1.81 | 1.62 | dist 1.28/1.20/1.11, dv 0.85/1.07/1.03, volat 1.02/1.12/1.46, r 1.07/0.99/1.04, er45 1.02/0.95/0.97 |
| dist + dv + volat + r + er60 | 1.825 | +0.125 [+0.100, +0.153] · 100 % | +0.010 [+0.006, +0.014] · 100 % | — / 1.82 | 1.58 | dist 1.29/1.20/1.11, dv 0.85/1.07/1.03, volat 1.00/1.13/1.48, r 1.07/0.99/1.04, er60 1.05/0.94/0.95 |
| dist + dv + volat + r + erl20 | 1.812 | +0.113 [+0.090, +0.138] · 100 % | -0.002 [-0.004, +0.000] · 7 % | — / 1.81 | 1.63 | dist 1.28/1.21/1.12, dv 0.85/1.06/1.02, volat 1.03/1.10/1.43, r 1.07/1.00/1.04, erl20 1.02/0.96/1.00 |
| dist + dv + volat + r + erl30 | 1.812 | +0.113 [+0.089, +0.138] · 100 % | -0.002 [-0.004, -0.001] · 2 % | — / 1.81 | 1.63 | dist 1.28/1.21/1.12, dv 0.85/1.06/1.02, volat 1.03/1.11/1.45, r 1.07/1.00/1.04, erl30 1.01/0.95/0.97 |
| dist + dv + volat + r + erl45 | 1.821 | +0.122 [+0.097, +0.149] · 100 % | +0.007 [+0.004, +0.010] · 100 % | — / 1.82 | 1.59 | dist 1.29/1.21/1.11, dv 0.85/1.06/1.03, volat 1.01/1.12/1.48, r 1.07/1.00/1.05, erl45 1.04/0.93/0.94 |
| dist + dv + volat + r + erl60 | 1.813 | +0.114 [+0.090, +0.139] · 100 % | -0.001 [-0.003, +0.001] · 18 % | — / 1.81 | 1.62 | dist 1.28/1.20/1.10, dv 0.85/1.06/1.03, volat 1.03/1.14/1.49, r 1.07/1.00/1.04, erl60 1.01/0.92/0.94 |

**The one-position-per-ticker book with the out-of-sample sizes (odd / even cross-fit; forward = 2024–26 only)**

| group | sizing | legs | flat PF | sized PF (odd/even) | sized PF 2024–26 (forward fit) | worst ticker-day Σ size·y |
|---|---|---|---|---|---|---|
| AH | flat | 3,310 | 1.97 | 1.911 | 1.849 | -123 |
| AH | dist | 3,310 | 1.97 | 2.141 | 1.927 | -173 |
| AH | dist + dv + volat + r | 3,310 | 1.97 | 2.135 | 1.935 | -154 |
| AH | dist + dv + volat + r + er20 | 3,310 | 1.97 | 2.136 | 1.951 | -154 |
| AH | dist + dv + volat + r + er30 | 3,310 | 1.97 | 2.148 | 1.956 | -154 |
| AH | dist + dv + volat + r + er45 | 3,310 | 1.97 | 2.150 | 1.989 | -154 |
| AH | dist + dv + volat + r + er60 | 3,310 | 1.97 | 2.166 | 2.005 | -154 |
| AH | dist + dv + volat + r + erl20 | 3,310 | 1.97 | 2.129 | 1.931 | -154 |
| AH | dist + dv + volat + r + erl30 | 3,310 | 1.97 | 2.132 | 1.956 | -154 |
| AH | dist + dv + volat + r + erl45 | 3,310 | 1.97 | 2.153 | 1.977 | -154 |
| AH | dist + dv + volat + r + erl60 | 3,310 | 1.97 | 2.146 | 1.986 | -154 |
| PM | flat | 6,088 | 1.76 | 1.749 | 1.638 | -150 |
| PM | dist | 6,088 | 1.76 | 1.941 | 1.693 | -198 |
| PM | dist + dv + volat + r | 6,088 | 1.76 | 2.078 | 1.750 | -176 |
| PM | dist + dv + volat + r + er20 | 6,088 | 1.76 | 2.077 | 1.754 | -175 |
| PM | dist + dv + volat + r + er30 | 6,088 | 1.76 | 2.079 | 1.751 | -176 |
| PM | dist + dv + volat + r + er45 | 6,088 | 1.76 | 2.081 | 1.750 | -176 |
| PM | dist + dv + volat + r + er60 | 6,088 | 1.76 | 2.083 | 1.761 | -176 |
| PM | dist + dv + volat + r + erl20 | 6,088 | 1.76 | 2.081 | 1.748 | -175 |
| PM | dist + dv + volat + r + erl30 | 6,088 | 1.76 | 2.077 | 1.748 | -175 |
| PM | dist + dv + volat + r + erl45 | 6,088 | 1.76 | 2.078 | 1.757 | -176 |
| PM | dist + dv + volat + r + erl60 | 6,088 | 1.76 | 2.081 | 1.749 | -176 |

</details>


## §49bo — How scalable is DawnFader? (2026-12-26, branch `dawnfader`)

User: *"how scalable are the trades we're taking here based on the ~20m dollar volume feature? … Scalability should be important once our account starts getting
bigger."* §49bh's fill sim rerun at \$5k / \$25k / \$50k / \$100k a leg (2024–26, 8,278 legs; the OMS's rules: the 3 s ratchet entry, the never-cross cover), each leg
joined to dv20. `scripts/news/dawnfader_scale.py` → the full tables below.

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

<details>
<summary>The full tables — `scripts/news/dawnfader_scale.py` — click to expand</summary>

**§49bo How scalable is DawnFader? (the fill sim at \$5k–100k a leg, 2024–26)**

8,278 legs; dv20 joined for 100.0%. The median leg's dv20 = \$1.30M (p25 \$0.38M, p75 \$3.81M).

Without the cover cap the sim chases runaways: PLYX 2026-02-17 (\$2.39 → \$76.29, a real move) covered at \$25–39 on a \$3.48 short. All PFs below use the CAPPED cover; the uncapped all-legs PF for comparison: \$5k 1.67 → 1.70 · \$25k 1.50 → 1.53 · \$50k 1.43 → 1.46 · \$100k 1.38 → 1.41.

**By the 20-min \$ volume — real PF on the filled shares (filled share of the order) · the \$ P&L PF**

| dv20 | legs | the model (\$5k VWAP) PF | \$5k | \$25k | \$50k | \$100k |
|---|---|---|---|---|---|---|
| < \$200k | 1,280 | 1.55 | 1.47 (98%) · 1.45 | 1.29 (96%) · 1.24 | 1.23 (94%) · 1.16 | 1.19 (91%) · 1.10 |
| \$200k–1M | 2,360 | 1.54 | 1.51 (99%) · 1.50 | 1.32 (98%) · 1.27 | 1.25 (97%) · 1.19 | 1.20 (95%) · 1.12 |
| \$1–5M | 3,034 | 1.79 | 1.80 (100%) · 1.80 | 1.64 (99%) · 1.63 | 1.57 (99%) · 1.56 | 1.51 (99%) · 1.49 |
| \$5–20M | 1,444 | 1.93 | 1.93 (100%) · 1.94 | 1.83 (100%) · 1.83 | 1.78 (100%) · 1.78 | 1.73 (100%) · 1.73 |
| ≥ \$20M | 160 | 3.11 | 3.14 (100%) · 3.14 | 3.00 (100%) · 3.02 | 2.91 (99%) · 2.94 | 2.84 (99%) · 2.88 |
| all | 8,278 | 1.72 | 1.70 (99%) · 1.69 | 1.53 (98%) · 1.50 | 1.46 (98%) · 1.43 | 1.41 (97%) · 1.37 |

**The \$ deployed and earned per leg (mean) — and the mean real %**

| dv20 | \$5k: \$ filled · \$ P&L · mean % | \$25k: \$ filled · \$ P&L · mean % | \$50k: \$ filled · \$ P&L · mean % | \$100k: \$ filled · \$ P&L · mean % |
|---|---|---|---|---|
| < \$200k | \$4,890 · \$+157 · +3.30 | \$23,894 · \$+447 · +2.22 | \$46,942 · \$+604 · +1.83 | \$91,150 · \$+785 · +1.57 |
| \$200k–1M | \$4,945 · \$+176 · +3.64 | \$24,405 · \$+524 · +2.52 | \$48,399 · \$+745 · +2.04 | \$95,481 · \$+954 · +1.65 |
| \$1–5M | \$4,981 · \$+241 · +4.83 | \$24,823 · \$+1,022 · +4.16 | \$49,527 · \$+1,856 · +3.82 | \$98,691 · \$+3,363 · +3.51 |
| \$5–20M | \$4,997 · \$+274 · +5.48 | \$24,962 · \$+1,274 · +5.09 | \$49,910 · \$+2,450 · +4.89 | \$99,743 · \$+4,679 · +4.69 |
| ≥ \$20M | \$5,000 · \$+532 · +10.71 | \$24,904 · \$+2,603 · +10.43 | \$49,747 · \$+5,122 · +10.25 | \$99,435 · \$+10,101 · +10.10 |
| all | \$4,960 · \$+221 · +4.48 | \$24,586 · \$+866 · +3.68 | \$48,877 · \$+1,512 · +3.32 | \$96,808 · \$+2,638 · +3.01 |

**The size's cost — the real mean % vs \$5k on the same legs, and the time to fill the entry (median s)**

| dv20 | \$25k: Δ mean % vs \$5k · entry s · cover taker share | \$50k: Δ mean % vs \$5k · entry s · cover taker share | \$100k: Δ mean % vs \$5k · entry s · cover taker share |
|---|---|---|---|
| < \$200k | -1.08 · 21 · 41% | -1.46 · 29 · 49% | -1.72 · 41 · 57% |
| \$200k–1M | -1.12 · 20 · 35% | -1.60 · 27 · 43% | -1.99 · 37 · 52% |
| \$1–5M | -0.67 · 14 · 26% | -1.01 · 19 · 32% | -1.32 · 26 · 41% |
| \$5–20M | -0.39 · 9 · 17% | -0.59 · 12 · 21% | -0.79 · 15 · 26% |
| ≥ \$20M | -0.27 · 6 · 9% | -0.46 · 8 · 10% | -0.61 · 11 · 13% |
| all | -0.81 · 15 · 29% | -1.16 · 20 · 36% | -1.47 · 27 · 43% |

**The day's \$ P&L at each size (the sum over the legs of a day; the 5 % short cap not applied)**

| size | days | mean \$/day | median | the worst day | the best day | days > 0 |
|---|---|---|---|---|---|---|
| \$5k | 745 | \$+2,454 | \$+2,195 | \$-7,216 | \$+16,196 | 79% |
| \$25k | 745 | \$+9,618 | \$+8,203 | \$-45,955 | \$+80,473 | 74% |
| \$50k | 745 | \$+16,806 | \$+14,796 | \$-104,260 | \$+161,718 | 71% |
| \$100k | 745 | \$+29,307 | \$+27,683 | \$-233,205 | \$+318,172 | 68% |

**The cost of size by PARTICIPATION — the leg ÷ dv20, pooled over the four sizes**

Δ = the real mean % at that size − the real mean % at \$5k on the same leg (pp; the \$5k fill itself is ~0.25 pp off the model, §49bh); PF = the real PF of those legs at that size.

| leg ÷ dv20 | legs × sizes | Δ mean % vs \$5k (median · mean) | real PF | cover taker share |
|---|---|---|---|---|
| < 0.25 % | 824 | -0.03 · -0.31 | 2.40 | 13% |
| 0.25–0.5 % | 1,567 | -0.14 · -0.46 | 1.91 | 18% |
| 0.5–1 % | 2,708 | -0.22 · -0.61 | 1.67 | 22% |
| 1–2.5 % | 4,782 | -0.40 · -0.86 | 1.60 | 29% |
| 2.5–5 % | 3,812 | -0.61 · -1.13 | 1.54 | 36% |
| 5–10 % | 3,479 | -0.78 · -1.43 | 1.38 | 41% |
| > 10 % | 7,662 | -0.80 · -1.63 | 1.21 | 49% |

**The worst days** are correlated squeezes, not sim artifacts: 2026-08-03 = 23 legs, 19 stopped, mostly sub-\$1 (RITR \$0.10: one tick = 10 %); at \$100k a leg that day is \$2.3M of shorts — far past the 5 % per-position cap, which this table does not apply.

</details>


## §49bp — DawnFader's maximum adverse excursion (2026-12-26)

User: *"look into what the maximum adverse excursion is for this system. Depending on the answer we might have to restrict the positions to 1 or 2% of the
account instead of the intended 5%."* `scripts/news/dawnfader_mae.py` → the full tables below. The reference book's DawnFader, one position per ticker,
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

<details>
<summary>The full tables — `scripts/news/dawnfader_mae.py` — click to expand</summary>

**§49bp DawnFader's maximum adverse excursion**

9,439 legs (one position per ticker; 41 on busted days, KEPT), 2020-09-24 → 2026-12-23. MAE = the max price while the leg is open (entry → the cover's fill, or the time exit) over the entry. "raw" = the max trade print (measured for the 1,529 legs with a 1 s MAE > 15 %); "1 s" = the max 1 s VWAP.

**The distribution**

| | p50 | p90 | p99 | p99.9 | max | legs > +50 % | > +100 % | > +200 % | > +500 % | > +1,000 % |
|---|---|---|---|---|---|---|---|---|---|---|
| MAE, 1 s VWAP | 6.9 % | 18.3 % | 24.6 % | 80 % | 2,656 % | 16 | 6 | 4 | 3 | 2 |
| MAE, raw print (where > 15 % on 1 s) | 6.9 % | 19.9 % | 28.5 % | 94 % | 2,656 % | 22 | 9 | 4 | 3 | 2 |

**The realized loss (the capped cover), for comparison:** worst -90.7 %, p0.1 -33.9 %, p1 -23.7 %.

**The worst 25 legs by MAE**

| ticker   | day1       | grp   | busted   |   entry |   max price |   mae_1s |    mae |   secs to max |   y180 |   dv20 $k |
|:---------|:-----------|:------|:---------|--------:|------------:|---------:|-------:|--------------:|-------:|----------:|
| ENSC     | 2026-05-11 | PM    | True     |     0.6 |        15.7 |   2656.1 | 2656.1 |         12725 |   40.7 |      2563 |
| PLYX     | 2026-02-17 | PM    | False    |     3.5 |        76.3 |   1733.2 | 2093.6 |          1850 |  -34.3 |       578 |
| BIYA     | 2026-10-07 | AH    | True     |     2.9 |        30.5 |    956.9 |  956.9 |          9548 |  -26.9 |     11903 |
| GLE      | 2025-09-10 | AH    | False    |     1.5 |         6.3 |    227.7 |  322.9 |          1242 |  -41.7 |      1987 |
| ZCMD     | 2026-07-22 | PM    | False    |     2.6 |         6.6 |    150.9 |  150.9 |         14900 |  -90.7 |      8929 |
| YMAT     | 2025-10-28 | AH    | False    |     2   |         4.9 |     15.5 |  146.2 |            94 |   40   |       377 |
| RILYL    | 2025-12-16 | AH    | False    |     9.2 |        19.7 |     17.7 |  113   |           207 |   36.8 |        34 |
| EDHL     | 2025-09-10 | AH    | False    |     1.1 |         2.4 |     40.4 |  111.5 |         27142 |   -1   |      1346 |
| OMH      | 2025-06-09 | AH    | False    |     1.2 |         2.4 |    103   |  103   |         34702 |    3.3 |       285 |
| TWG      | 2025-12-08 | AH    | False    |    13.5 |        26.4 |     94.7 |   94.7 |         37187 |    0.9 |      6536 |
| MCTR     | 2025-01-23 | AH    | False    |     6.2 |        12   |     92.4 |   92.8 |         32479 |    3.2 |       227 |
| JEM      | 2026-06-09 | PM    | False    |     1.9 |         3.6 |     84.1 |   87.4 |            80 |  -15.8 |        30 |
| SGMA     | 2025-05-21 | PM    | False    |     1.7 |         3   |     80.8 |   82   |          7100 |  -77.3 |      1633 |
| IMTE     | 2025-03-24 | AH    | False    |     1.2 |         2.2 |     79.3 |   80.9 |         35286 |   -4.9 |       248 |
| LRHC     | 2024-06-14 | PM    | False    |     1.1 |         1.8 |     70.2 |   70.5 |         35959 |   -2.6 |        16 |
| PRFX     | 2025-01-24 | PM    | False    |     4.1 |         6.6 |     60   |   61.3 |         25058 |  -10   |       291 |
| DFNS     | 2026-07-27 | AH    | False    |     7.9 |        12.7 |     60.2 |   61.1 |         38546 |   -7.1 |      2910 |
| KDLY     | 2025-05-12 | PM    | False    |     5   |         8.1 |     53.5 |   60.4 |            68 |  -41   |        98 |
| INBS     | 2026-01-12 | PM    | False    |    30.3 |        47.2 |     17.7 |   56   |            92 |   48.9 |       165 |
| BMNR     | 2025-06-30 | PM    | False    |     6.5 |        10   |     38.1 |   54.4 |         13693 |  -32.1 |      4380 |
| HCAI     | 2026-05-18 | PM    | False    |     8   |        12.4 |     52.9 |   54.1 |           394 |  -21.9 |       517 |
| CLIK     | 2025-07-14 | PM    | False    |     0.6 |         0.9 |     18.6 |   53.3 |           539 |   25.5 |      1769 |
| ASTC     | 2026-05-28 | PM    | False    |    23.2 |        34.5 |     48.5 |   48.9 |         28429 |    2.6 |     37693 |
| PWM      | 2023-07-07 | AH    | False    |    13.4 |        19.6 |     45.5 |   46.7 |         37476 |   20.7 |       100 |
| MOGU     | 2025-09-11 | AH    | False    |     3.7 |         5.4 |     23.7 |   46.6 |         14261 |  -23.7 |       504 |

**What a position fraction f of the WHOLE account loses on paper at the max (f × MAE) — a last-trade mark**

| f | the worst leg | p99.9 leg | legs with a paper loss > 10 % of the account | > 25 % | > 50 % |
|---|---|---|---|---|---|
| 5.0% | 133 % | 4.7 % | 4 (0.7/yr) | 3 (0.5/yr) | 2 (0.3/yr) |
| 3.0% | 80 % | 2.8 % | 3 (0.5/yr) | 3 (0.5/yr) | 2 (0.3/yr) |
| 2.0% | 53 % | 1.9 % | 3 (0.5/yr) | 2 (0.3/yr) | 1 (0.2/yr) |
| 1.0% | 27 % | 0.9 % | 2 (0.3/yr) | 1 (0.2/yr) | 0 (0.0/yr) |
| 0.5% | 13 % | 0.5 % | 2 (0.3/yr) | 0 (0.0/yr) | 0 (0.0/yr) |

(Per year over 6 years from 2021, the premarket tape's era.)

**By the 20-min \$ volume — the MAE tail**

| dv20 | legs | p99 MAE | max MAE | legs > +200 % |
|---|---|---|---|---|
| < \$200k | 1,460 | 31 % | 113 % | 0 |
| \$200k–1M | 2,833 | 30 % | 2,094 % | 1 |
| \$1–5M | 3,410 | 27 % | 2,656 % | 2 |
| ≥ \$5M | 1,736 | 26 % | 957 % | 1 |

</details>

## §49bq — three checks before the production build (2026-12-27)

User: *"Ah so you're looking at the after-hours high rather than the EWMA level. We should compare that with using the final EWMA level instead. Apart from that
let's run the two checks you've mentioned."* `scripts/news/dawnfader_checks.py` → the full tables below. The decided model (dist + dv + volat + r) and §49bl's
harness; the price check on the 2024–26 legs with REAL fills (`dawnfader_fill` sim3, the OMS's 3 s ratchet, the 20 % capped cover).

- **(1) The group split: the after-hours high and the final EWMA are interchangeable** (Spearman +0.90). The whole book's sized PF moves by ≤ 0.01 with any
  split: EWMA ≥ +20 % over D's close +0.005 odd / even (71 %), +0.008 forward (96 %); EWMA ≥ +10 % ±0.005; no split with ln(1 + the AH high's gain) as a feature
  = the split exactly. Either is fine; the EWMA is computed for the gate anyway, so **"AH = the final EWMA ≥ +20 % over D's close"** needs no extra number.
- **(2) The release flags and D's move:**
  - **AH: nothing** (rel_ah +0.000, rel_pre +0.005 at 72 %, dD −0.013 / −0.004). §49ao's AH release effect (on the close-anchored distance) is absorbed by the
    EWMA distance.
  - **PM: small but consistent** (news era, odd / even years only): rel_ah +0.023 [+0.007, +0.041] (99 %) — a release in D's after hours on a stock whose
    after hours stayed under +20 % fades BETTER (flat PF 2.91 vs 1.69, only 2 % of the setups); rel_pre +0.006 (92 %) — a release on D+1 before the setup
    fades worse (1.51 vs 1.74, 13 %); dD +0.014 (90 %; all years +0.004 / +0.006 at 79 / 82 %) — a stock that fell on D fades best (2.00 vs 1.61). All three
    together +0.042 [+0.017, +0.068] (100 %). ⚠ rel_ah rests on ~130 setups, rel_pre on Benzinga's PRN stamps (§23: can be early), and no forward fold exists
    in the news era.
- **(3) A \$1 floor is NOT justified by fees, but by MARGIN.** Net of IBKR's tiered costs at \$1k a leg (2.3 % round trip under \$0.25 — the 1 % of value
  commission cap, no rebate below \$1), the bands are: < \$0.25 1.66 · \$0.25–0.5 1.39 · \$0.5–1 1.36 · \$1–2 1.48 · \$2–5 1.34 · \$5–10 1.86 · ≥ \$10 2.12 —
  the sub-\$1 legs net as well as \$1–5; a \$1 floor moves net PF 1.53 → 1.56 and drops 37 % of the legs (35 % of the net Σ). **But IBKR's short margin is
  \$2.50 a share under \$2.50** (Margin.fs, Reg T): a \$1k short at \$0.20 holds \$12.5k of margin. Over 2024–26 at \$1k a leg the day's PEAK margin (the
  legs open at once): median \$25.9k · p90 \$78.7k · max \$645k, over \$50k on 22 % of the days; with a \$1 floor median \$4.4k · p90 \$8.6k · max \$20.7k.
  So with IBKR's ~\$50k account the sub-\$1 legs would crowd out the rest of the book (L2's margin budget refuses them in arrival order) — a \$1 floor, or a
  margin ceiling on DawnFader's signals (`Signal.MarginCeiling`, as the reverse split's), is needed before it trades at IBKR.
- ⭐ **DECIDED (user 2026-12-27):** (1) **AH = the final EWMA ≥ +20 % over D's close** ("Yes"); (2) the release flags and D's move **left out** for now;
  (3) **a \$1 floor** on the entry price — *"While we are using a 70% ceiling for the reverse split news shorts, those also last only 30m. We might as well save
  the buying power for the other systems. At some point we'll figure out how to defend against the bust spikes without requiring the 2% cap."*

<details>
<summary>The full tables — `scripts/news/dawnfader_checks.py` — click to expand</summary>

DawnFader's setups (mc = 0, the reference book, busted days out): 11,540; D−1's close found for 98.9% (a split D−1 → D: 82); news era 10,300 setups.

**(1) The AH / PM split: the after-hours HIGH vs the FINAL EWMA**

How the two measures relate: Spearman(ah_high, ewma gap) = +0.90; the final EWMA over D's close: p10 -2.2% · p50 +3.9% · p90 +47.4%.

| AH high ≥ +20 % → | EWMA < +5 % | +5–10 % | +10–20 % | ≥ +20 % |
|---|---|---|---|---|
| yes (AH) | 2.10 (153) | 1.51 (252) | 2.01 (890) | 2.04 (2,984) |
| no (PM) | 1.83 (6,057) | 1.75 (895) | 1.47 (309) | nan (0) |

(flat PF of the setups, mc = 0)

The whole book's sized PF (each split's two groups fitted on their own: dist + dv + volat + r). Δ vs the decided split [90 %] · share > 0 (paired day bootstrap).

| split | AH setups (flat PF) | PM setups (flat PF) | sized PF odd / even | Δ | sized PF 2024–26 (fit 2016–23) | Δ |
|---|---|---|---|---|---|---|
| AH high ≥ +20 % (decided) | 4,279 (2.00) | 7,261 (1.81) | 2.159 | +0.000 [+0.000, +0.000] · 0 % | 1.882 | +0.000 [+0.000, +0.000] · 0 % |
| EWMA ≥ +5 % | 5,330 (1.92) | 6,210 (1.84) | 2.148 | -0.011 [-0.027, +0.005] · 13 % | 1.876 | -0.006 [-0.016, +0.004] · 15 % |
| EWMA ≥ +10 % | 4,183 (1.99) | 7,357 (1.82) | 2.164 | +0.005 [-0.007, +0.017] · 74 % | 1.880 | -0.001 [-0.009, +0.006] · 39 % |
| EWMA ≥ +20 % | 2,984 (2.04) | 8,556 (1.82) | 2.164 | +0.005 [-0.011, +0.022] · 71 % | 1.889 | +0.008 [+0.001, +0.015] · 96 % |
| AH high ≥ +20 % OR EWMA ≥ +10 % | 4,588 (1.96) | 6,952 (1.82) | 2.155 | -0.003 [-0.010, +0.004] · 22 % | 1.874 | -0.007 [-0.014, -0.000] · 5 % |

No split at all (one model on every setup), the group as a FEATURE instead:

| model (all setups together) | sized PF odd / even | Δ vs the decided split | sized PF 2024–26 | Δ |
|---|---|---|---|---|
| dist + dv + volat + r | 2.142 | -0.016 [-0.039, +0.005] · 10 % | 1.885 | +0.003 [-0.006, +0.013] · 72 % |
| dist + dv + volat + r + ahr | 2.159 | +0.000 [-0.017, +0.017] · 50 % | 1.880 | -0.002 [-0.011, +0.008] · 37 % |
| dist + dv + volat + r + egap | 2.156 | -0.002 [-0.021, +0.017] · 41 % | 1.883 | +0.001 [-0.008, +0.011] · 62 % |
| dist + dv + volat + r + ahr + egap | 2.159 | -0.000 [-0.017, +0.017] · 49 % | 1.879 | -0.003 [-0.012, +0.006] · 30 % |

(ahr = ln(1 + the after-hours high's gain over the close), egap = ln(the final EWMA / the close).)

**(2) The release flags and D's move on top of the decided model (dist + dv + volat + r), per group (AH = the after-hours high ≥ +20 %)**

**AH, all years: 4,183 setups**

D's move: [-10.0, -0.1): 1.84 (849) · [-0.1, 0.0): 2.19 (1,019) · [0.0, 0.25): 2.03 (1,509) · [0.25, 1000000000.0): 1.69 (806)

| model | odd / even years: sized PF · Δ vs base [90 %] · > 0 | 2016–23 → 2024–26: sized PF · Δ vs base [90 %] · > 0 |
|---|---|---|
| dist + dv + volat + r | 2.136 · +0.000 [+0.000, +0.000] · 0 % | 1.973 · +0.000 [+0.000, +0.000] · 0 % |
| dist + dv + volat + r + dD | 2.123 · -0.013 [-0.037, +0.009] · 18 % | 1.969 · -0.004 [-0.020, +0.010] · 29 % |

**AH, news era: 3,896 setups** — a release in D's after hours 13% (flat PF 1.75 vs 1.98); a release on D+1 before the setup 1% (1.28 vs 1.97)

D's move: [-10.0, -0.1): 1.82 (779) · [-0.1, 0.0): 2.11 (952) · [0.0, 0.25): 1.94 (1,399) · [0.25, 1000000000.0): 1.74 (679)

| model | odd / even years: sized PF · Δ vs base [90 %] · > 0 |
|---|---|
| dist + dv + volat + r | 2.146 · +0.000 [+0.000, +0.000] · 0 % |
| dist + dv + volat + r + rel_ah | 2.147 · +0.000 [-0.003, +0.004] · 59 % |
| dist + dv + volat + r + rel_pre | 2.151 · +0.005 [-0.006, +0.017] · 72 % |
| dist + dv + volat + r + rel_ah + rel_pre | 2.151 · +0.005 [-0.007, +0.018] · 71 % |
| dist + dv + volat + r + dD | 2.138 · -0.008 [-0.027, +0.013] · 29 % |
| dist + dv + volat + r + rel_ah + rel_pre + dD | 2.143 · -0.003 [-0.025, +0.021] · 43 % |

**PM, all years: 7,143 setups**

D's move: [-10.0, -0.1): 2.00 (1,646) · [-0.1, 0.0): 1.81 (2,110) · [0.0, 0.25): 1.61 (2,538) · [0.25, 1000000000.0): 1.79 (849)

| model | odd / even years: sized PF · Δ vs base [90 %] · > 0 | 2016–23 → 2024–26: sized PF · Δ vs base [90 %] · > 0 |
|---|---|---|
| dist + dv + volat + r | 2.090 · +0.000 [+0.000, +0.000] · 0 % | 1.774 · +0.000 [+0.000, +0.000] · 0 % |
| dist + dv + volat + r + dD | 2.094 · +0.004 [-0.004, +0.011] · 79 % | 1.780 · +0.006 [-0.006, +0.019] · 82 % |

**PM, news era: 6,404 setups** — a release in D's after hours 2% (flat PF 2.91 vs 1.69); a release on D+1 before the setup 13% (1.51 vs 1.74)

D's move: [-10.0, -0.1): 1.88 (1,461) · [-0.1, 0.0): 1.73 (1,885) · [0.0, 0.25): 1.53 (2,270) · [0.25, 1000000000.0): 1.59 (678)

| model | odd / even years: sized PF · Δ vs base [90 %] · > 0 |
|---|---|
| dist + dv + volat + r | 2.026 · +0.000 [+0.000, +0.000] · 0 % |
| dist + dv + volat + r + rel_ah | 2.049 · +0.023 [+0.007, +0.041] · 99 % |
| dist + dv + volat + r + rel_pre | 2.032 · +0.006 [-0.001, +0.014] · 92 % |
| dist + dv + volat + r + rel_ah + rel_pre | 2.055 · +0.029 [+0.012, +0.048] · 100 % |
| dist + dv + volat + r + dD | 2.040 · +0.014 [-0.004, +0.033] · 90 % |
| dist + dv + volat + r + rel_ah + rel_pre + dD | 2.068 · +0.042 [+0.017, +0.068] · 100 % |

**(3) A price floor: the 2024–26 legs with REAL fills by entry price, net of IBKR's costs**

Real fills: the OMS's 3 s ratchet entry (floor −500 bp), the 20 % capped cover; \$5k a leg. Net = gross − the round-trip cost (% of the notional).

| entry price | legs | share of legs | tick / price (median) | gross PF | mean % | net PF at \$1k a leg (cost %) | net PF at \$5k (cost %) | Σ net % at \$1k | 2024 / 2025 / 2026 gross PF |
|---|---|---|---|---|---|---|---|---|---|
| 0…0.25 | 1,201 | 15% | 7 bp | 2.27 | +6.92 | 1.66 (2.27) | 1.66 (2.27) | 5,387 | 1.67 / 2.71 / 2.33 |
| 0.25…0.5 | 1,007 | 12% | 3 bp | 1.78 | +4.78 | 1.39 (2.05) | 1.39 (2.05) | 2,870 | 1.95 / 2.00 / 1.51 |
| 0.5…1 | 883 | 11% | 1 bp | 1.56 | +3.78 | 1.36 (1.06) | 1.36 (1.06) | 2,379 | 1.71 / 1.58 / 1.46 |
| 1…2 | 1,228 | 15% | 67 bp | 1.52 | +3.58 | 1.48 (0.23) | 1.48 (0.23) | 4,108 | 1.50 / 1.45 / 1.61 |
| 2…5 | 2,188 | 27% | 32 bp | 1.36 | +2.51 | 1.34 (0.11) | 1.34 (0.11) | 5,246 | 1.37 / 1.43 / 1.28 |
| 5…10 | 1,004 | 12% | 15 bp | 1.87 | +5.53 | 1.86 (0.05) | 1.86 (0.05) | 5,499 | 2.19 / 1.85 / 1.71 |
| 10… | 741 | 9% | 6 bp | 2.14 | +6.40 | 2.12 (0.05) | 2.13 (0.02) | 4,704 | 3.42 / 1.89 / 2.05 |
| **all** | 8,252 | 100% | | 1.69 | +4.44 | 1.53 | 1.53 | 30,193 | |
| **≥ \$1** | 5,161 | 63% | | 1.59 | +3.91 | 1.56 | 1.56 | 19,557 | |
| **≥ \$0.50** | 6,044 | 73% | | 1.58 | +3.89 | 1.53 | 1.53 | 21,936 | |

By group, net at \$1k a leg: AH < \$1 1.53 (1,112) / ≥ \$1 1.82 (1,815) · PM < \$1 1.45 (1,979) / ≥ \$1 1.43 (3,346)

The worst days (Σ net % of a leg, \$1k): all -181 (2026-08-03) · ≥ \$1 only -131 (2026-08-12).

</details>

## §49br — the GapFader HV regular-hours stops on top of DawnFader's own stop (2026-12-27)

User: *"Oh yeah, we need to think about our exits more. What happened to volatility based stops during the RTH? … Yes, run the stop comparison on the reference
book."* §49d tested them on the UNSTOPPED 04:00 short; this is DawnFader's one-position book (§49bf). `scripts/news/dawnfader_rth_stops.py` → the full tables
below. Every leg enters before 07:00 and a ticker holds one position, so a stop armed from 09:30 changes only how the legs OPEN AT THE OPEN end.

- **46 % of the legs are still open at 09:30, and they are the winners** (PF 16.5, Σ +101,915 %; the rest −52,613 %): DawnFader's own stop has already taken
  the losers out before the open. So a regular-hours stop mostly works on profitable positions.
- **The \$1-floor book (ΔPF vs as built, 90 % day bootstrap · share > 0):**
  - HV vol from 09:30: **−0.013** [−0.024, −0.002] · 3 % — it fires on 7 % of the open legs, 72 % of them in 09:30–10:00, and gives back 3 points of a +38 %
    gain (the §49d lesson again: the open's volatility is the trade's normal state).
  - V30 · BAR from 11:00 +0.020 [+0.003, +0.037] · 98 % · H30 · BRK from 11:00 +0.016 · 96 % · M2 · BRK from 13:00 +0.008 · 89 %.
  - out 13:00 +0.016 · 97 % · out 14:00 +0.018 [+0.009, +0.028] · 100 %.
  - **V30 · BAR 11:00 + out 13:00 +0.026 [+0.007, +0.044] · 99 %** (PF 1.786 → 1.812; the worst day −124 → −111 %); U0930's production set +0.012 (83 %).
- **None of them touches the tail**: the ten worst legs (ZCMD −91 %, SGMA −77 %, GLE −42 % …) are all DawnFader's OWN stop's covers — the gap through the stop and
  the capped cover — before any regular-hours stop fires. The worst leg stays −91 % and CVaR 1 % −29.4 % in every variant.
- ⇒ No volatility stop (it costs). The level stops and an earlier time exit add ~+0.02 PF by banking afternoon profit a little earlier — small, consistent;
  the user's call.
- ⭐ **DECIDED (user 2026-12-27):** *"Yes, build it with V30·BAR from 11:00 and out at 13:00"* — DawnFader's exits: its own stop (all day), V30 · BAR from 11:00, the
  first up-halt from 11:00, out at 13:00. No volatility stop.

<details>
<summary>The full tables — `scripts/news/dawnfader_rth_stops.py` — click to expand</summary>

DawnFader's one-position book (§49bf, 9,367 legs, 2020-09 … 2026-12, busted days out): 46% of the legs are still open at 09:30 (PF 16.52 · Σ 101,915 % on those, vs the rest 0.00 · Σ -52,613 %). Gross, per leg (% of the leg). The added stop covers at the \$5k VWAP from its trigger; DawnFader's own stop keeps its result when it fires first.

**all legs — 9,367 legs**

| exits | Σ % | PF | AH / PM (EWMA ≥ +20 %) | 2021–23 / 2024–26 | worst leg | worst day Σ | CVaR 1 % | fired (of the open legs) | the fired legs: held → stopped (mean %) |
|---|---|---|---|---|---|---|---|---|---|
| DawnFader as built (its own stop, the up-halt from 11:00 / 15:00) | 49,303 | 1.833 | 2.03 / 1.77 | 2.96 / 1.72 | -91 | -166 | -28.4 |  |  |
| + HV vol from 09:30 (off · 700 · 500 · 350) | 48,796 | 1.827 | 2.02 / 1.77 | 2.93 / 1.71 | -91 | -166 | -28.4 | 5% | +36.5 → +34.3 |
| + V30 · BAR from 11:00 | 50,553 | 1.876 | 2.03 / 1.83 | 2.97 / 1.76 | -91 | -129 | -28.4 | 49% | +20.8 → +21.4 |
| + H30 · BRK from 11:00 | 50,303 | 1.872 | 2.03 / 1.82 | 3.00 / 1.75 | -91 | -136 | -28.4 | 34% | +17.5 → +18.2 |
| + M2 · BRK from 13:00 | 49,802 | 1.848 | 2.04 / 1.79 | 2.96 / 1.73 | -91 | -165 | -28.4 | 42% | +21.1 → +21.4 |
| + out 13:00 | 49,941 | 1.851 | 2.05 / 1.79 | 2.89 / 1.74 | -91 | -164 | -28.4 | 86% | +28.2 → +28.4 |
| + out 14:00 | 49,837 | 1.845 | 2.05 / 1.78 | 2.94 / 1.73 | -91 | -164 | -28.4 | 85% | +28.6 → +28.8 |
| + HV vol + V30 · BAR 11:00 | 50,006 | 1.869 | 2.02 / 1.82 | 2.93 / 1.76 | -91 | -127 | -28.4 | 52% | +22.0 → +22.4 |
| + V30 · BAR 11:00 + out 13:00 | 50,667 | 1.879 | 2.04 / 1.83 | 2.93 / 1.77 | -91 | -132 | -28.4 | 89% | +27.3 → +27.7 |
| + HV vol + V30 · BAR 11:00 + out 13:00 (≈ U0930 prod) | 50,094 | 1.871 | 2.03 / 1.82 | 2.89 / 1.76 | -91 | -131 | -28.4 | 90% | +27.3 → +27.5 |

**the \$1 floor (the decided book) — 5,957 legs**

| exits | Σ % | PF | AH / PM (EWMA ≥ +20 %) | 2021–23 / 2024–26 | worst leg | worst day Σ | CVaR 1 % | fired (of the open legs) | the fired legs: held → stopped (mean %) |
|---|---|---|---|---|---|---|---|---|---|
| DawnFader as built (its own stop, the up-halt from 11:00 / 15:00) | 29,737 | 1.786 | 2.11 / 1.68 | 2.77 / 1.67 | -91 | -124 | -29.4 |  |  |
| + HV vol from 09:30 (off · 700 · 500 · 350) | 29,105 | 1.772 | 2.09 / 1.67 | 2.72 / 1.66 | -91 | -124 | -29.4 | 7% | +38.1 → +34.8 |
| + V30 · BAR from 11:00 | 29,901 | 1.806 | 2.12 / 1.71 | 2.78 / 1.69 | -91 | -121 | -29.4 | 46% | +21.0 → +21.1 |
| + H30 · BRK from 11:00 | 29,747 | 1.801 | 2.11 / 1.70 | 2.80 / 1.68 | -91 | -117 | -29.4 | 31% | +18.1 → +18.1 |
| + M2 · BRK from 13:00 | 29,875 | 1.794 | 2.12 / 1.69 | 2.77 / 1.68 | -91 | -109 | -29.4 | 39% | +21.3 → +21.4 |
| + out 13:00 | 30,151 | 1.801 | 2.14 / 1.70 | 2.71 / 1.69 | -91 | -107 | -29.4 | 85% | +28.7 → +28.9 |
| + out 14:00 | 30,313 | 1.804 | 2.14 / 1.70 | 2.75 / 1.69 | -91 | -107 | -29.4 | 84% | +29.0 → +29.2 |
| + HV vol + V30 · BAR 11:00 | 29,278 | 1.792 | 2.10 / 1.70 | 2.73 / 1.68 | -91 | -121 | -29.4 | 50% | +22.9 → +22.5 |
| + V30 · BAR 11:00 + out 13:00 | 30,095 | 1.812 | 2.13 / 1.71 | 2.74 / 1.70 | -91 | -111 | -29.4 | 88% | +27.8 → +28.0 |
| + HV vol + V30 · BAR 11:00 + out 13:00 (≈ U0930 prod) | 29,471 | 1.798 | 2.11 / 1.70 | 2.70 / 1.69 | -91 | -111 | -29.4 | 89% | +27.8 → +27.7 |

**HV vol from 09:30 (off · 700 · 500 · 350) — the firings by time (the \$1-floor book): n · held → stopped mean %**

| slot | n | held | stopped |
|---|---|---|---|
| 09:30–10:00 | 137.0 | +40.2 | +35.7 |
| 10:00–10:30 | 28.0 | +30.8 | +29.5 |
| 10:30–11:00 | 13.0 | +22.2 | +25.0 |
| 11:00–13:00 | 11.0 | +41.8 | +42.0 |
| 13:00–15:30 | 2.0 | +76.6 | +69.8 |

**V30 · BAR from 11:00 — the firings by time (the \$1-floor book): n · held → stopped mean %**

| slot | n | held | stopped |
|---|---|---|---|
| 09:30–10:00 | 0.0 | +nan | +nan |
| 10:00–10:30 | 0.0 | +nan | +nan |
| 10:30–11:00 | 0.0 | +nan | +nan |
| 11:00–13:00 | 1097.0 | +21.1 | +21.1 |
| 13:00–15:30 | 131.0 | +20.4 | +21.4 |

**The ten worst legs (the \$1-floor book), as built and with each added stop (%)**

| ticker | day | entry | as built | hvvol | barV30_1100 | brkH30_1100 | brkM2_1300 | time1300 | time1400 |
|---|---|---|---|---|---|---|---|---|---|
| ZCMD | 2026-07-22 | 2.63 | -91 | — | — | — | — | — | — |
| SGMA | 2025-05-21 | 1.65 | -77 | — | — | — | — | — | — |
| GLE | 2025-09-10 | 1.50 | -42 | — | — | — | — | — | — |
| KDLY | 2025-05-12 | 5.03 | -41 | — | — | — | — | — | — |
| SAFX | 2025-06-17 | 3.07 | -38 | — | — | — | — | — | — |
| DRMA | 2024-09-16 | 2.19 | -36 | — | — | — | — | — | — |
| CISS | 2026-01-30 | 1.78 | -34 | — | — | — | — | — | — |
| PLYX | 2026-02-17 | 3.48 | -34 | — | — | — | — | — | — |
| BTOG | 2025-03-03 | 1.24 | -33 | — | — | — | — | — | — |
| SCAG | 2025-07-09 | 6.59 | -33 | — | — | — | — | — | — |

</details>

## §49bs — DawnFader's production sizing model (2026-12-27)

`scripts/news/dawnfader_model.py` → `models/dawnfader/dawnfader_coefficients.json` (the terms' clip / standardisation, the three betas per group, 200 pins a group
for the Oms's tests) and the tables below. The decided rules: the decision price ≥ \$1, AH = the final EWMA ≥ +20 % over D's close, dist + dv20 + volat_20m + r
per group, fitted on all the reference book's DawnFader setups (mc = 0). Out of sample the sizing adds ~+0.10 PF in both groups (forward: AH 2.055 → 2.158,
PM 1.605 → 1.701). ⚠ y = the exits before §49br (out at the up-halt from 11:00 / 15:00); not refitted for the 13:00 exit and V30 · BAR.

<details>
<summary>The full tables — `scripts/news/dawnfader_model.py` — click to expand</summary>

7,345 setups (the \$1 floor; mc = 0, busted days out), AH = the final EWMA ≥ +20 % over the close: AH 2,032 · PM 5,313.

Out of sample (sized PF; flat in brackets):

| group | odd / even years | 2016–23 → 2024–26 |
|---|---|---|
| AH | 2.304 (2.134) | 2.158 (2.055) |
| PM | 2.075 (1.717) | 1.701 (1.605) |

**AH, the full fit** (2,032 setups, flat PF 2.134, mean +6.38 %): in-sample sized PF 2.350; the size p10 / p50 / p90 0.67 / 0.95 / 1.80; at the cap 2: 8%, at the floor 0.125: 0%

| term | lo | hi | mean | sd | β p | β W | β L |
|---|---|---|---|---|---|---|---|
| intercept | | | | | -0.7238 | +3.5541 | +2.0994 |
| dist | 0.0979 | 1.3253 | 0.3492 | 0.2570 | +0.1398 | +0.1333 | +0.0215 |
| dv | 11.1718 | 17.6134 | 14.9693 | 1.2374 | -0.0770 | +0.0036 | +0.0073 |
| volat | 3.9584 | 7.5114 | 5.2624 | 0.7615 | +0.2584 | +0.0580 | +0.3560 |
| r | 0.4422 | 1.0000 | 0.8970 | 0.1482 | +0.0713 | -0.0490 | +0.0810 |


**PM, the full fit** (5,313 setups, flat PF 1.717, mean +4.43 %): in-sample sized PF 2.106; the size p10 / p50 / p90 0.29 / 0.56 / 1.36; at the cap 2: 4%, at the floor 0.125: 1%

| term | lo | hi | mean | sd | β p | β W | β L |
|---|---|---|---|---|---|---|---|
| intercept | | | | | -0.4994 | +3.2655 | +2.2561 |
| dist | 0.1006 | 1.5058 | 0.4163 | 0.2887 | +0.0787 | +0.2396 | +0.0458 |
| dv | 9.5834 | 17.3563 | 14.2039 | 1.6543 | -0.1871 | +0.0332 | -0.0237 |
| volat | 3.7017 | 7.7247 | 5.4768 | 0.8138 | +0.1712 | +0.0885 | +0.3600 |
| r | 0.4723 | 1.0000 | 0.9274 | 0.1246 | -0.0241 | -0.0041 | +0.0835 |

wrote models/dawnfader/dawnfader_coefficients.json

</details>

## §49bt — DawnFader at the account level: does IBKR's maintenance margin liquidate us? (2026-12-27)

User: "Run the account-level simulation on the DawnFader book." The question: whether a spike's loss, plus IBKR's maintenance on the open shorts, can
exceed the whole account and trigger a liquidation. Script `scripts/news/dawnfader_account.py`.

**Method.**
- The book: §49bp's legs (one position per ticker, ≤ 9 legs, entries 04:00–07:00, busted days kept) with the \$1 floor. That's 6,016 legs on 1,071 days,
  2020-09 → 2026-12.
- Sizing: every leg at the same fraction f of the whole account. This is the worst case, since at f = 2 % every leg sits at the short cap.
- Each second, C = (realized loss + open loss + maintenance of the open legs) ÷ the day's starting account. The mark is the 1 s VWAP carried forward.
- Maintenance comes from IBKR's Reg T short table: 30 % above \$16.67, \$5 a share from \$5 to \$16.67, 100 % from \$2.50 to \$5, and \$2.50 a share
  at \$2.50 and below. House scenarios use max(table, h × price) for h = 100–500 %.
- Exits: the stopped cover, else the 13:00 time exit.
- **C > 100 % = a maintenance deficit, counting DawnFader's positions alone.**

**f = 2 % per leg:**

| house rate | p50 day's peak C | p99 | worst day | days > 100 % | of which peak premarket | > 100 % at 09:30 |
|---|---|---|---|---|---|---|
| table | 5.1 % | 23.1 % | 50 % | 0 | — | 0 |
| ≥ 100 % | 6.0 % | 24.3 % | 78 % | 0 | — | 0 |
| ≥ 200 % | 10.0 % | 40.7 % | 122 % | 1 (0.14/yr) | 1 | 0 |
| ≥ 300 % | 14.4 % | 59.5 % | 166 % | 2 (0.29/yr) | 2 | 0 |
| ≥ 500 % | 24.4 % | 99.3 % | 253 % | 11 (1.6/yr) | 11 | 2 |

**The largest f with no deficit on any day:**

| house rate | table | 100 % | 200 % | 300 % | 500 % |
|---|---|---|---|---|---|
| largest f | 3.97 % | 2.55 % | 1.64 % | 1.21 % | 0.79 % |

The busted days change nothing here: the binding days are real moves. The worst is PLYX's run on 2026-02-17: C 50 % at 06:35, of which 35 % is loss and
16 % maintenance.

**Reading.**
- At 2 % on IBKR's published table, DawnFader alone never comes near a deficit in 7 years.
- On a typical bad day, the busy mornings (10–15 legs open at once) are driven by maintenance, not loss. At \$2.50 a share on \$1–2.50 names, the
  maintenance is 2.5 × notional.
- The risk depends on the **house rate** IBKR actually charges on these names. Every deficit day peaks in the premarket, where IBKR's stated practice is
  to liquidate near the open. At 09:30, deficits appear only at house rates of 500 %.

**Caveats.**
- The 1 s VWAP mark misses single prints, though IBKR's mark clips prints into the quote.
- The other systems' margin is not included. Little of it is open at 04:00–07:00, but it is from 09:30.
- Real legs are sized by the model and are often below the cap.

**⏭ Next:** measure the house rates with TWS what-if orders on DawnFader-like names.

<details>
<summary>The full run report — click to expand</summary>

### §49bt DawnFader at the account level

1,071 trading days with a leg, 2020-09-24 → 2026-12-23 (7 years); 6,016 legs ≥ \$1; 15 busted days kept. Every leg at the same fraction f of the whole account. C = (realized loss + open loss + maintenance of the open legs) ÷ the account at the day's start: **C > 100 % = a maintenance deficit (DawnFader alone)**. Mark = the 1 s VWAP.

Concurrency: open legs at once, p50 3, p90 6, max 15.

## f = 2% a leg

| house rate | p50 peak C | p99 | worst day | days C > 50 % | > 75 % | > 100 % (liquidation) | of which the peak is premarket | C at 09:30 > 100 % |
|---|---|---|---|---|---|---|---|---|
| table | 5.1 % | 23.1 % | 50 % | 1 | 0 | **0** (0.00/yr) | 0 | 0 |
| ≥ 100% | 6.0 % | 24.3 % | 78 % | 2 | 1 | **0** (0.00/yr) | 0 | 0 |
| ≥ 200% | 10.0 % | 40.7 % | 122 % | 3 | 2 | **1** (0.14/yr) | 1 | 0 |
| ≥ 300% | 14.4 % | 59.5 % | 166 % | 26 | 2 | **2** (0.29/yr) | 2 | 0 |
| ≥ 500% | 24.4 % | 99.3 % | 253 % | 156 | 39 | **11** (1.57/yr) | 11 | 2 |

## f = 5% a leg

| house rate | p50 peak C | p99 | worst day | days C > 50 % | > 75 % | > 100 % (liquidation) | of which the peak is premarket | C at 09:30 > 100 % |
|---|---|---|---|---|---|---|---|---|
| table | 12.7 % | 57.7 % | 126 % | 23 | 6 | **1** (0.14/yr) | 1 | 0 |
| ≥ 100% | 15.1 % | 60.7 % | 196 % | 34 | 6 | **2** (0.29/yr) | 2 | 0 |
| ≥ 200% | 25.1 % | 101.7 % | 305 % | 162 | 42 | **12** (1.71/yr) | 12 | 2 |
| ≥ 300% | 36.0 % | 148.8 % | 414 % | 382 | 157 | **64** (9.14/yr) | 64 | 19 |
| ≥ 500% | 61.0 % | 248.2 % | 632 % | 642 | 420 | **263** (37.57/yr) | 261 | 114 |

## The 20 worst days (plain table, f = 2 %)

| day1       | busted   |   legs |   open | at    |   peak C % |   pre-09:30 % |   RTH % |   at 09:30 % |   max loss % |   max maint % |   day P&L % |
|:-----------|:---------|-------:|-------:|:------|-----------:|--------------:|--------:|-------------:|-------------:|--------------:|------------:|
| 2026-02-17 | False    |     11 |      5 | 06:35 |       50.4 |          50.4 |     5   |          4.7 |         34.9 |          15.5 |         0.7 |
| 2026-10-07 | True     |     14 |      5 | 08:21 |       36.1 |          36.1 |     6.5 |          6.4 |         19.7 |          16.4 |        -2.1 |
| 2026-06-11 | False    |     25 |     15 | 06:56 |       34.7 |          34.7 |    30.3 |         28.7 |          1.3 |          39.5 |         3.3 |
| 2026-06-10 | False    |     27 |     15 | 06:41 |       34.6 |          34.6 |    31.6 |         29.5 |          0.6 |          36.7 |         4   |
| 2024-12-27 | False    |     24 |     13 | 06:57 |       34.4 |          34.4 |    31.5 |         31.3 |          1.9 |          33.8 |         1.9 |
| 2025-09-10 | False    |     27 |     10 | 06:33 |       31.9 |          31.9 |    17.2 |         16.8 |          5   |          26.9 |        -0.4 |
| 2026-06-15 | False    |     21 |     13 | 06:45 |       28.4 |          28.4 |    27.6 |         26.9 |          0.8 |          29.5 |         1.5 |
| 2025-01-06 | False    |     30 |     10 | 05:33 |       25.2 |          25.2 |    18.8 |         18.5 |          2.2 |          23.7 |         0.1 |
| 2025-06-20 | False    |     14 |     10 | 06:44 |       23.9 |          23.9 |    22.8 |         22.4 |          0.4 |          25.3 |         2.7 |
| 2026-12-02 | False    |     20 |     12 | 06:52 |       23.9 |          23.9 |    18.3 |         17.5 |          0.4 |          25.4 |         2.2 |
| 2025-09-16 | False    |     22 |     13 | 06:59 |       23.2 |          23.2 |    19.7 |         19.6 |          0.2 |          24.5 |         2.5 |
| 2026-06-17 | False    |     19 |     11 | 06:55 |       23   |          23   |    18.1 |         17.8 |          0.4 |          25.1 |         3.2 |
| 2024-12-31 | False    |     13 |      8 | 05:56 |       22.8 |          22.8 |    18   |         17.7 |          0   |          23.6 |         2.3 |
| 2025-06-09 | False    |     13 |      9 | 06:35 |       22.6 |          22.6 |    19   |         18.6 |          1   |          23.6 |        -0.7 |
| 2025-01-02 | False    |     18 |     10 | 07:00 |       22.6 |          22.6 |    13.9 |         13.7 |          1.2 |          22.6 |         0.3 |
| 2026-08-17 | False    |     20 |     12 | 10:11 |       22.3 |          22.3 |    22.3 |         21   |          1.2 |          25.4 |         2.4 |
| 2024-12-30 | False    |     13 |     10 | 06:43 |       22   |          22   |    17   |         16.6 |          0.9 |          22.2 |        -0.5 |
| 2026-10-06 | False    |     11 |      8 | 06:57 |       21.9 |          21.9 |    16.2 |         15.9 |          0.3 |          23.6 |         3.8 |
| 2026-01-20 | False    |     18 |      8 | 06:55 |       21.8 |          21.8 |    20.1 |         18.8 |          1.9 |          21.7 |         0.6 |
| 2024-12-26 | False    |     19 |     11 | 06:35 |       21.8 |          21.8 |    20.2 |         19.5 |          0.9 |          25   |         4.9 |

## Headroom: the largest f with no deficit on any day (DawnFader alone), and without the busted days

| house rate | all days | busted days removed |
|---|---|---|
| table | 3.97 % | 3.97 % |
| ≥ 100% | 2.55 % | 2.55 % |
| ≥ 200% | 1.64 % | 1.64 % |
| ≥ 300% | 1.21 % | 1.21 % |
| ≥ 500% | 0.79 % | 0.79 % |

</details>

## §49bu — IBKR's real short margin on DawnFader names, by what-if orders (2026-12-27)

User: "Run the what-if probe on DawnFader-like names." The probe script is `deploy/vps/ibkr/margin_probe.py`, in the private repo.

**Method.**
- The names: the 146 tickers DawnFader traded from 2026-10-01 (entry ≥ \$1), plus 5 controls (AAPL, F, SOFI, PLUG, NIO).
- For each, a **what-if** short sale of about \$2,000 on the **paper** account (€1M). IBKR computes the margin and never sends the order.
- The margins (reported in EUR) are converted at EUR/USD 1.0729. Value = quantity × Massive's 12-24 close. Names whose price moved more than 50 %
  between our 12-23 tape and 12-24 are dropped.
- **Measured on 12-27, weeks after the spikes, not at the signal.**

**Controls: IBKR's real rule for liquid names is 30 %, not the published low-price table.**

| | AAPL | F | SOFI | NIO | PLUG |
|---|---|---|---|---|---|
| maintenance | 30 % | 30 % | 30 % | 50 % | 75 % |
| published table | 30 % | 39 % | 37 % | 100 % | 225 % |

**Eligibility (146 DawnFader names):**

| result | names |
|---|---|
| answered | 115 |
| refused, closing-only for risk management | 16 |
| refused, "No Opening Trades: Small Cap, Subject to Compliance" | 11 |
| refused, micro-cap | 1 |
| no contract | 3 |

That's **28 names (19 %) IBKR won't let us open a short in at all** (today). Another 16 answered with "insufficient shares available for short sale".

**Maintenance as a % of the short's value** (112 answered names with a consistent price):

| price | names | table | p25 | median | p75 | p90 |
|---|---|---|---|---|---|---|
| < \$1 | 47 | 409 % | 561 % | 985 % | 4,431 % | 58,961 % |
| \$1–2.50 | 45 | 161 % | 359 % | 920 % | 2,158 % | 6,352 % |
| \$2.50–5 | 7 | 100 % | 205 % | 209 % | 696 % | 1,241 % |
| \$5–16.67 | 7 | 62 % | 205 % | 210 % | 454 % | 568 % |
| > \$16.67 | 6 | 30 % | 85 % | 150 % | 201 % | 239 % |

Relative to the table: under 1.5× for 18 names, 1.5–3× for 33, 3–10× for 36, over 10× for 25. The initial margin runs about 10 % above the maintenance.

**Reading.**
- On these names IBKR's house margin is not the table. The median \$1–5 name needs about 2–9× its value in maintenance, beyond §49bt's 500 % scenario.
- The tail needs 10–1,000×, which makes a short effectively impossible in a small account. The order would be refused at entry for insufficient funds, not
  liquidated later.
- So in a Reg T account of our size, the binding constraint is the **initial margin at entry**. §49bt's table-rate account simulation is far too
  optimistic about how many legs fit.
- What happens to the house rate during a spike is unmeasured.

**Caveats.**
- Measured weeks after the spikes, when most names had collapsed (many are now under \$1).
- The paper account's margin model is presumably the live one's (the controls match Reg T's 30 %), but this is not confirmed.
- Concentration add-ons would be larger in our smaller live account.

**⏭ Next:**
- A pre-trade what-if check in the OMS: skip an entry whose maintenance is more than k × notional, and journal the margin of every DawnFader signal (the
  shadow day). That measures the rates at signal time.
- Re-run §49bt with the measured per-name rates once we have them.

## §49bv — D's EWMA from Massive's REST minute bars vs our 1 s bars (2026-12-27)

The question: can the backfill compute D's EWMA from Massive's REST minute bars when the OMS has no 1 s bars of D? Script
`scripts/news/dawnfader_ewma_minute.py`.

**Method.** 600 DawnFader (ticker, D) pairs from 2023. The production formula, applied to Massive's `vw` and `v` per minute (at the minute's middle),
against our 1 s corpus. Our 1 s EWMA reproduces the reference book's `ewma` exactly.

**Result.**
- Median |difference| 0.02 %, p90 0.38 %, p99 4.7 %. 96 % of pairs are within 1 %.
- **The +10 % gate flips on 2 of 600 legs (0.3 %).**
- The two outliers (SLGB 2025-10-20 +21 %, OCTO 2025-09-08 −16 %) look like price-scale events, not noise.
- REST speed: 12,613 tickers traded on 2026-12-23, at about 69 calls/s with 32 threads, so **about 3 minutes for the whole market**.

⇒ The minute bars are an adequate source for D's EWMA.

<details>
<summary>The run report — click to expand</summary>

### §49bv D's EWMA: Massive REST minute bars vs our 1 s bars

600 DawnFader (ticker, D) pairs, entries from 2023; both EWMAs for 600 (1 s missing 0, minute missing 0, REST errors 0).

| | p50 | p90 | p99 | max | share within 0.5 % | within 1 % | within 2 % |
|---|---|---|---|---|---|---|---|
| minute, t = the middle | 0.02 % | 0.38 % | 4.74 % | 21.1 % | 91% | 96% | 97% |
| minute, t = the start | 0.02 % | 0.38 % | 4.74 % | 21.1 % | 91% | 96% | 97% |

Signed bias (middle): median +0.002 %. Our 1 s EWMA vs the reference book's `ewma` column (a check of the formula): median |diff| 0.000 %, p99 0.000 %.

**The gate** (entry ≥ 1.10 × EWMA, on the sampled leg): it passes on the 1 s EWMA for 597 and on the minute EWMA for 595; 2 flip (0.3%).

**The 10 largest differences:**

| ticker   | D          |    ew_s |    ew_m |   err_pct |   nbars |
|:---------|:-----------|--------:|--------:|----------:|--------:|
| SLGB     | 2025-10-20 |  2.4974 |  3.0252 |   21.1327 |     516 |
| OCTO     | 2025-09-08 | 44.2622 | 37.0046 |  -16.3967 |     923 |
| CRE      | 2026-05-01 |  2.2297 |  2.4066 |    7.9347 |      10 |
| IOR      | 2026-02-18 | 19.4664 | 17.943  |   -7.8262 |       3 |
| MLEC     | 2024-01-10 |  2.3667 |  2.1816 |   -7.8218 |      26 |
| PSNYW    | 2026-11-13 |  2.9459 |  2.7628 |   -6.2144 |       6 |
| VOGX     | 2026-08-17 | 17.7726 | 16.9337 |   -4.7206 |      57 |
| ANPA     | 2026-09-03 |  3.9859 |  3.8177 |   -4.2206 |       1 |
| SLXN     | 2024-12-18 |  2.4435 |  2.3541 |   -3.6575 |     189 |
| TGE      | 2026-09-29 |  0.8565 |  0.8294 |   -3.1641 |      11 |

</details>

## §49bw — REST v3 trades rebuild the research 1 s bars (2026-12-27)

User: "The problem with using 1m bars is that our trading systems would diverge from research … I'd rather you just get the
trades data from REST and build the 1s bars from that." The 2026-08-21 note (REST truncates `size` to an integer, 19 %
size 0) is out of date: the endpoint now also returns **`decimal_size`** (a string; `size` is still truncated). Built
with `decimal_size`, ns `sip_timestamp` / `participant_timestamp` and the bar rule of `Bars.keepByMask`, 40 tickers'
09:30–20:00 bars on 2026-12-23 (20 with ≥ 2,000 bars, 20 with 20–2,000) against `data/intraday_1s_slim/2026-12-23`
(`scripts/news/dawnfader_rest_bars.py`):

| | corpus | REST |
|---|---|---|
| bars | 113,820 | 113,808 (12 only in the corpus, 0 only in REST) |
| in-bar trades | 364,345 | 364,295 (−0.014 %) |
| bars with a volume difference > 0.1 % | | 35 |
| max per-bar VWAP difference | | 8.6e-5 |
| max |D's EWMA difference| | | **1.4e-5** |

The 50 missing trades are presumably prints the flat file keeps that REST no longer serves (corrections). Better than
the live WebSocket (ms clock, 99.973 % filter agreement, §live sources).

Cost: the whole market on 12-23 is 12,926 tickers and 80.0M in-bar trades 09:30–20:00, about 13,400 pages of 50,000;
a page takes ~1.7 s (NVDA: 35 pages in 59 s, serial by `next_url`; TSLA 10 in 16 s). At 32 threads that is roughly
10–15 minutes and ~3 GB.

⇒ D's EWMA can be built from REST with the research bar rule, matching the corpus to 1e-5.

**The production build** (`TradingEdge.Oms --dawn-evening-build -d 2026-12-23`, DawnEvening.fs, the CS / ADRC tickers only —
the system's universe): 5,651 tickers, **6,157 pages in 45 s** at 32 requests in flight (the estimate above counted every
ticker type: ETFs such as SOXL are the heavy ones), peak RSS 2.2 GB. Against the corpus over all 5,635 common tickers: D's
EWMA |difference| median 5e-10, p99 1.3e-5, p99.9 8e-5, max 2.6e-3 (HCAT), one ticker above 1e-3; 16,689,970 bars against
16,691,611 (−0.01 %).

**The capture fallback** (DawnEvening.fromCapture on 12-23's last capture, `capture.2.ndjson.zst`, 2.4 GB: the restart at 09:52
ET, its REST backfill from 09:30 then the socket to 20:00:01): 76.1M trades, 5,597 tickers, **1 min 57 s, 266 MB**. Against the
corpus over the 5,591 tickers it shares with REST's list: **16,680,439 bars against 16,680,439, D's EWMA within 3.2e-9** — the
capture is MORE exact than REST (REST rounds prices to 4 decimals: its p99 1.3e-5). ⚠ Only since 2026-12-09 (8ece876, the
whole universe's trades all day): the 12-04 capture held 55 % of the bars (a rejected ticker's trades stopped after the gate).

⇒ **The capture first, REST as the fallback** (user 2026-12-27): `--dawn-evening-build` uses D's last capture when it
reaches 19:55 ET, otherwise REST (a day the OMS did not run, an early close, a crash).

## §49bt — the busts and the extreme spikes by the 60-session MEDIAN DOLLAR VOLUME: a floor removes them (2026-12-29, user: "I'd like to do an analysis of 60d median dollar volume for the bust days that happened. I think we only looked the 20m EWMA dollar volume. I wonder if we traded only the high dollar volume stocks whether we'd be safer.")

`scripts/news/dawnfader_med60_busts.py` → `data/news/ah_spikers/dawnfader_med60_busts.md`, `dawnfader_med60.parquet`. §49bp's one-position legs
(9,439 on 5,678 days); med60 = the median of close × volume (raw daily) over the 60 sessions BEFORE the day — known at 04:00.

| med60 | days | legs | PF − 1 | worst leg | busted days | legs MAE ≥ +50 % | ≥ +100 % |
|---|---|---|---|---|---|---|---|
| < \$250k | 3,090 | 5,304 | +0.72 | −91 % | 7 | 12 | 4 |
| \$250k–1M | 1,427 | 2,349 | +0.87 | −42 % | 4 | 8 | 2 |
| \$1–5M | 689 | 1,058 | +1.10 | −38 % | 1 | 1 | 1 |
| \$5–20M | 241 | 381 | +1.20 | −23 % | 2 | 0 | 0 |
| ≥ \$20M | 231 | 347 | +1.64 | −20 % | 6 | 0 | 0 |

- **Every dangerous bust was an ILLIQUID name the 20-minute EWMA called liquid**: ENSC 2026-05-11 (1 s MAE +2,656 %) med60 \$0.14M vs dv20 \$2.56M;
  BIYA 2026-10-07 (+957 %) \$0.29M vs \$11.9M; POM 2026-11-27 \$0.05M vs \$2.9M. The busted days in liquid names (AMC / GME / SNDL in 2021-01,
  SOUN, CCIV) had MAEs of +2 … +19 %.
- **Every real excursion ≥ +100 % had med60 ≤ \$1.05M** (PLYX 2026-02-17 +2,094 % at \$1.05M; GLE +323 % \$0.27M; ZCMD +151 % \$0.19M …).
- The edge RISES with med60 (PF − 1 +0.72 → +1.64), so the floor costs legs, not quality:

| med60 floor | legs kept | PF − 1 | worst leg | max MAE (raw) | legs MAE ≥ +100 % | by year 2021 … 2026 | legs a year (2025–26) |
|---|---|---|---|---|---|---|---|
| none | 9,439 | +0.83 | −91 % | +2,094 % | 7 | +1.63 / +2.01 / +2.10 / +0.74 / +0.75 / +0.65 | 3,144 |
| \$1M | 1,786 (19 %) | +1.20 | −38 % | +2,094 % (PLYX) | 1 | +1.59 / +1.75 / +1.86 / +1.66 / +0.98 / +0.85 | 536 |
| **\$2M** | 1,160 (12 %) | **+1.36** | −38 % | **+47 %** | 0 | +1.57 / +1.58 / +2.12 / +1.61 / +1.09 / +1.24 | 318 |
| \$5M | 728 (8 %) | +1.37 | −23 % | +47 % | 0 | +1.19 / +1.71 / +2.10 / +1.29 / +1.28 / +1.40 | 190 |

- Causal: the 60 sessions end the day BEFORE (no day-D volume; the lookahead protocol's rule 2). The disproportion test does not apply in its
  usual form — the floor removes 88 % of the legs — and the year table holds in every year.
- → **a med60 ≥ \$2M floor takes the worst excursion from +2,094 % to +47 %** in this book (since 2020-09), at ~320 legs a year instead of ~3,100.
  That is the scale at which the 10–25× spikes stop being the account's risk; it bears directly on the 3 % short cap (feedback: the cap was set
  for the 25× case).
