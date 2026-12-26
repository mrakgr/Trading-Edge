# §49bh DawnFader's real premarket fills — 8,278 legs (2024–26), entries 04:00–07:00

At the signal: the spread median 55 bp (p25 29, p75 96, p90 168); the quote age median 0.2 s. The model's PF on these legs 1.72.

## The entry rules (the exit: the ratchet cover — 3 s steps, the ask after 60 s on a stop / 300 s on a time exit)

| entry | filled (any) | filled shares | seconds to fill (median) | taker share | entry vs the model (median bp, + = higher = better) | real PF | the model on the same legs | real mean % | model mean % |
|---|---|---|---|---|---|---|---|---|---|
| step 3s|100bp | 98% | 96% | 7.9 | 16% | +1 | **1.70** | 1.64 | +4.31 | +4.13 |
| step 3s|500bp | 100% | 99% | 7.9 | 17% | -3 | **1.66** | 1.70 | +4.30 | +4.54 |
| step 1s|500bp | 100% | 99% | 5.1 | 24% | -6 | **1.66** | 1.71 | +4.29 | +4.56 |
| peg inside|500bp | 100% | 100% | 2.8 | 0% | -27 | **1.68** | 1.71 | +4.44 | +4.61 |
| join ask|100bp | 90% | 85% | 13.7 | 0% | +42 | **1.73** | 1.49 | +4.19 | +3.18 |
| take bid|500bp | 100% | 100% | 1.3 | 100% | -25 | **1.48** | 1.71 | +3.44 | +4.62 |

## The OMS's ratchet (step 3 s, floor −500 bp) by slice — real PF / model PF (legs)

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
