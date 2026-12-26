# §49bk The DawnFader reference book

395,033 anchors (every 20-min high 04:00–07:00 at the +10 % EWMA gate), 2,101 on busted days out. Rule C everywhere (a session high or ≥ 10 % below it). y = the stop armed at the entry; ya = the stop armed 3 min after the anchor.

## 0. DawnFader = the anchors with no new high in the 3 min after (mark 180 s)

mc = 0: 11,540 setups, PF AH 2.00 / PM 1.81.

| book | legs | ticker-days | PF | mean % | net PF 0.3 % | 2016–23 / 2024–26 | stopped | worst ticker-day Σ % | Σ % |
|---|---|---|---|---|---|---|---|---|---|
| DawnFader AH | 3,310 | 1,853 | 1.97 | +6.04 | 1.89 | 3.01 / 1.85 | 64% | -93 | 20,003 |
| DawnFader PM | 6,088 | 3,805 | 1.76 | +4.82 | 1.69 | 2.95 / 1.64 | 58% | -165 | 29,329 |

## 1. Short AT the 20-min high (mark 0) — the stop armed at the entry (y) vs 3 min after the anchor (ya)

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

## 2. Enter DawnFader EARLIER: at 1 / 2 min after the anchor when no new high has printed yet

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

## 2b. The new highs after the anchor — entry at +3 min after the ORIGINAL anchor, by the count of new highs in between (mc = 0, stopped PF · legs)

| new highs in the 3 min | AH | PM | up180 median % |
|---|---|---|---|
| 0 (DawnFader) | 2.00 (4,279) | 1.81 (7,261) | 0.0 |
| 1 | 1.97 (4,327) | 1.79 (7,298) | 0.3 |
| 2 | 1.96 (4,352) | 1.77 (7,308) | 0.8 |
| 3–5 | 1.94 (13,046) | 1.81 (21,968) | 1.8 |
| 6–20 | 1.96 (54,061) | 1.86 (89,574) | 5.5 |
| > 20 | 1.90 (33,616) | 1.96 (55,716) | 13.8 |

## 3. New features on DawnFader's setups (mc = 0, stopped PF · setups)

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
