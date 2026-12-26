# §49bf DawnFader — one position per ticker (entries 04:00–07:00, the +10 % EWMA gate)

Per leg: PF, mean %. mc = 0 = every setup its own trade (the research so far); seq = one position per ticker. Busted days out.

| group | setups | mc = 0: setups · PF | seq: legs · ticker-days · legs / day | seq PF | seq mean % | net PF 0.3 % / 1 % | 2016–23 / 2024–26 PF | worst ticker-day Σ % | stopped | seq PF distance-sized | days with a leg · mean legs a day |
|---|---|---|---|---|---|---|---|---|---|---|---|
| AH | (A) session highs | 3,449 · 1.96 | 3,247 · 1,840 · 1.76 | 1.97 | +6.04 | 1.89 / 1.73 | 2.99 / 1.85 | -93 | 64% | 2.12 | 865 · 3.8 |
| AH | (B) every 20-min high | 5,046 · 1.95 | 3,426 · 1,873 · 1.83 | 1.95 | +5.89 | 1.87 / 1.71 | 2.98 / 1.83 | -93 | 65% | 2.12 | 868 · 3.9 |
| AH | (C) session highs + ≥ 10 % below | 4,263 · 2.00 | 3,301 · 1,848 · 1.79 | 1.97 | +6.05 | 1.89 / 1.73 | 3.00 / 1.85 | -93 | 64% | 2.14 | 866 · 3.8 |
| PM | (A) session highs | 6,296 · 1.78 | 5,929 · 3,773 · 1.57 | 1.77 | +4.88 | 1.70 / 1.56 | 2.94 / 1.65 | -137 | 57% | 1.95 | 1,054 · 5.6 |
| PM | (B) every 20-min high | 8,055 · 1.82 | 6,240 · 3,833 · 1.63 | 1.77 | +4.85 | 1.70 / 1.56 | 2.99 / 1.65 | -170 | 58% | 1.95 | 1,061 · 5.9 |
| PM | (C) session highs + ≥ 10 % below | 7,237 · 1.81 | 6,066 · 3,790 · 1.60 | 1.76 | +4.84 | 1.69 / 1.55 | 2.94 / 1.64 | -165 | 58% | 1.93 | 1,057 · 5.7 |

## The chosen book — (C) — by the distance over the EWMA (seq, stopped PF · legs)

|           | AH         | PM           |
|:----------|:-----------|:-------------|
| +10…15 %  | 1.57 (551) | 1.22 (626)   |
| +15…20 %  | 1.67 (433) | 1.35 (664)   |
| +20…30 %  | 1.64 (668) | 1.52 (1,198) |
| +30…50 %  | 1.79 (761) | 1.61 (1,595) |
| +50…100 % | 2.29 (586) | 2.09 (1,345) |
| +100… %   | 3.55 (302) | 2.51 (638)   | 

## The chosen book (C), both groups together — by year (seq, flat)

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
