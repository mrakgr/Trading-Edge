# §49bi Volume taper at the highs (DawnFader: 04:00–07:00, the +10 % EWMA gate, rule C: session highs or ≥ 10 % below)

r = the volume EWMA (half-life 60 s) at the high ÷ its max over the last 20 min. r = 1: volume is at its 20-min peak right at the high; small r: the high prints on fading volume.

## 1. The anchors — highs that stand 3 min (9,060; 7,626 became DawnFader setups: the gate and continuity at the entry second)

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

## 2. Every 20-min high (rule C, 159,022 high bars): does the price keep going after the volume fades?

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

## 3. The books — one position per ticker, stopped (z 3 sd ≤ +20 %, the 20 % cover cap, ≤ 9 legs)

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

# §49bj Deceleration at the highs

s_300 = the OLS slope of ln VWAP over the last 5 min (% per min); a_300 = the OLS slope of s_300 over the last 3 min ((% per min) per min); dec = a_300 < 0: the stock makes a new 20-min high while its 5-min rise slows.

Of 159,022 20-min high bars, 35% are decelerating.

## Every 20-min high: slope × volume — conf (stands 3 min) · up3 median % · short now (no stop): PF · mean %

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

## The breakout's strength: s_300 quintile × slope (both groups) — conf · up3 median · short now PF

| s_300 (% per min) | accelerating | decelerating |
|---|---|---|
| -5.03…0.94 | 4.7% · 2.2 · 2.46 (10,833) | 5.3% · 2.9 · 2.34 (20,972) |
| 0.94…1.69 | 5.4% · 2.5 · 3.49 (20,017) | 5.8% · 3.2 · 3.93 (11,787) |
| 1.69…2.63 | 5.9% · 3.0 · 3.38 (23,233) | 6.3% · 4.1 · 2.98 (8,571) |
| 2.63…4.42 | 6.0% · 4.3 · 3.28 (24,254) | 5.7% · 5.5 · 3.47 (7,550) |
| 4.42…54.11 | 5.9% · 7.4 · 5.11 (25,556) | 5.9% · 7.7 · 6.17 (6,249) |

## The DawnFader setups by the slope at their ANCHOR — the 3-min entry, stopped PF (setups, mc = 0)

| at the anchor | AH | PM | 2016–23 / 2024–26 |
|---|---|---|---|
| acc | 2.10 (2,063) | 1.89 (2,920) | 4.21 / 1.82 |
| dec | 2.15 (1,098) | 2.09 (1,545) | 2.62 / 2.07 |
