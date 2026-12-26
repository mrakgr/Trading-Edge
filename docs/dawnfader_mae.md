# §49bp DawnFader's maximum adverse excursion

9,439 legs (one position per ticker; 41 on busted days, KEPT), 2020-09-24 → 2026-12-23. MAE = the max price while the leg is open (entry → the cover's fill, or the time exit) over the entry. "raw" = the max trade print (measured for the 1,529 legs with a 1 s MAE > 15 %); "1 s" = the max 1 s VWAP.

## The distribution

| | p50 | p90 | p99 | p99.9 | max | legs > +50 % | > +100 % | > +200 % | > +500 % | > +1,000 % |
|---|---|---|---|---|---|---|---|---|---|---|
| MAE, 1 s VWAP | 6.9 % | 18.3 % | 24.6 % | 80 % | 2,656 % | 16 | 6 | 4 | 3 | 2 |
| MAE, raw print (where > 15 % on 1 s) | 6.9 % | 19.9 % | 28.5 % | 94 % | 2,656 % | 22 | 9 | 4 | 3 | 2 |

**The realized loss (the capped cover), for comparison:** worst -90.7 %, p0.1 -33.9 %, p1 -23.7 %.

## The worst 25 legs by MAE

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

## What a position fraction f of the WHOLE account loses on paper at the max (f × MAE) — a last-trade mark

| f | the worst leg | p99.9 leg | legs with a paper loss > 10 % of the account | > 25 % | > 50 % |
|---|---|---|---|---|---|
| 5.0% | 133 % | 4.7 % | 4 (0.7/yr) | 3 (0.5/yr) | 2 (0.3/yr) |
| 3.0% | 80 % | 2.8 % | 3 (0.5/yr) | 3 (0.5/yr) | 2 (0.3/yr) |
| 2.0% | 53 % | 1.9 % | 3 (0.5/yr) | 2 (0.3/yr) | 1 (0.2/yr) |
| 1.0% | 27 % | 0.9 % | 2 (0.3/yr) | 1 (0.2/yr) | 0 (0.0/yr) |
| 0.5% | 13 % | 0.5 % | 2 (0.3/yr) | 0 (0.0/yr) | 0 (0.0/yr) |

(Per year over 6 years from 2021, the premarket tape's era.)

## By the 20-min \$ volume — the MAE tail

| dv20 | legs | p99 MAE | max MAE | legs > +200 % |
|---|---|---|---|---|
| < \$200k | 1,460 | 31 % | 113 % | 0 |
| \$200k–1M | 2,833 | 30 % | 2,094 % | 1 |
| \$1–5M | 3,410 | 27 % | 2,656 % | 2 |
| ≥ \$5M | 1,736 | 26 % | 957 % | 1 |
