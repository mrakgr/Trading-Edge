# §49bo How scalable is DawnFader? (the fill sim at \$5k–100k a leg, 2024–26)

8,278 legs; dv20 joined for 100.0%. The median leg's dv20 = \$1.30M (p25 \$0.38M, p75 \$3.81M).

Without the cover cap the sim chases runaways: PLYX 2026-02-17 (\$2.39 → \$76.29, a real move) covered at \$25–39 on a \$3.48 short. All PFs below use the CAPPED cover; the uncapped all-legs PF for comparison: \$5k 1.67 → 1.70 · \$25k 1.50 → 1.53 · \$50k 1.43 → 1.46 · \$100k 1.38 → 1.41.

## By the 20-min \$ volume — real PF on the filled shares (filled share of the order) · the \$ P&L PF

| dv20 | legs | the model (\$5k VWAP) PF | \$5k | \$25k | \$50k | \$100k |
|---|---|---|---|---|---|---|
| < \$200k | 1,280 | 1.55 | 1.47 (98%) · 1.45 | 1.29 (96%) · 1.24 | 1.23 (94%) · 1.16 | 1.19 (91%) · 1.10 |
| \$200k–1M | 2,360 | 1.54 | 1.51 (99%) · 1.50 | 1.32 (98%) · 1.27 | 1.25 (97%) · 1.19 | 1.20 (95%) · 1.12 |
| \$1–5M | 3,034 | 1.79 | 1.80 (100%) · 1.80 | 1.64 (99%) · 1.63 | 1.57 (99%) · 1.56 | 1.51 (99%) · 1.49 |
| \$5–20M | 1,444 | 1.93 | 1.93 (100%) · 1.94 | 1.83 (100%) · 1.83 | 1.78 (100%) · 1.78 | 1.73 (100%) · 1.73 |
| ≥ \$20M | 160 | 3.11 | 3.14 (100%) · 3.14 | 3.00 (100%) · 3.02 | 2.91 (99%) · 2.94 | 2.84 (99%) · 2.88 |
| all | 8,278 | 1.72 | 1.70 (99%) · 1.69 | 1.53 (98%) · 1.50 | 1.46 (98%) · 1.43 | 1.41 (97%) · 1.37 |

## The \$ deployed and earned per leg (mean) — and the mean real %

| dv20 | \$5k: \$ filled · \$ P&L · mean % | \$25k: \$ filled · \$ P&L · mean % | \$50k: \$ filled · \$ P&L · mean % | \$100k: \$ filled · \$ P&L · mean % |
|---|---|---|---|---|
| < \$200k | \$4,890 · \$+157 · +3.30 | \$23,894 · \$+447 · +2.22 | \$46,942 · \$+604 · +1.83 | \$91,150 · \$+785 · +1.57 |
| \$200k–1M | \$4,945 · \$+176 · +3.64 | \$24,405 · \$+524 · +2.52 | \$48,399 · \$+745 · +2.04 | \$95,481 · \$+954 · +1.65 |
| \$1–5M | \$4,981 · \$+241 · +4.83 | \$24,823 · \$+1,022 · +4.16 | \$49,527 · \$+1,856 · +3.82 | \$98,691 · \$+3,363 · +3.51 |
| \$5–20M | \$4,997 · \$+274 · +5.48 | \$24,962 · \$+1,274 · +5.09 | \$49,910 · \$+2,450 · +4.89 | \$99,743 · \$+4,679 · +4.69 |
| ≥ \$20M | \$5,000 · \$+532 · +10.71 | \$24,904 · \$+2,603 · +10.43 | \$49,747 · \$+5,122 · +10.25 | \$99,435 · \$+10,101 · +10.10 |
| all | \$4,960 · \$+221 · +4.48 | \$24,586 · \$+866 · +3.68 | \$48,877 · \$+1,512 · +3.32 | \$96,808 · \$+2,638 · +3.01 |

## The size's cost — the real mean % vs \$5k on the same legs, and the time to fill the entry (median s)

| dv20 | \$25k: Δ mean % vs \$5k · entry s · cover taker share | \$50k: Δ mean % vs \$5k · entry s · cover taker share | \$100k: Δ mean % vs \$5k · entry s · cover taker share |
|---|---|---|---|
| < \$200k | -1.08 · 21 · 41% | -1.46 · 29 · 49% | -1.72 · 41 · 57% |
| \$200k–1M | -1.12 · 20 · 35% | -1.60 · 27 · 43% | -1.99 · 37 · 52% |
| \$1–5M | -0.67 · 14 · 26% | -1.01 · 19 · 32% | -1.32 · 26 · 41% |
| \$5–20M | -0.39 · 9 · 17% | -0.59 · 12 · 21% | -0.79 · 15 · 26% |
| ≥ \$20M | -0.27 · 6 · 9% | -0.46 · 8 · 10% | -0.61 · 11 · 13% |
| all | -0.81 · 15 · 29% | -1.16 · 20 · 36% | -1.47 · 27 · 43% |

## The day's \$ P&L at each size (the sum over the legs of a day; the 5 % short cap not applied)

| size | days | mean \$/day | median | the worst day | the best day | days > 0 |
|---|---|---|---|---|---|---|
| \$5k | 745 | \$+2,454 | \$+2,195 | \$-7,216 | \$+16,196 | 79% |
| \$25k | 745 | \$+9,618 | \$+8,203 | \$-45,955 | \$+80,473 | 74% |
| \$50k | 745 | \$+16,806 | \$+14,796 | \$-104,260 | \$+161,718 | 71% |
| \$100k | 745 | \$+29,307 | \$+27,683 | \$-233,205 | \$+318,172 | 68% |

## The cost of size by PARTICIPATION — the leg ÷ dv20, pooled over the four sizes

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
