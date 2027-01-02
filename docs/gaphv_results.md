# GapFader HIGH-VOLUME variants — results (from 2026-11-21)

The four gap shorts (GF-64's rules, `docs/gapfader_results.md`), each at dv60_med ≥ \$500k, open ≥ \$1, a full session,
rvol on the 60-session MEDIAN volume:

| variant | rule | entry |
|---|---|---|
| U0930 | gap-UP ≥ +2 %, rvol_pm ≥ 0.5 | short the official open |
| D0930 | gap-DOWN ≤ −2 %, rvol_pm ≥ 0.25 | short the official open (the follow) |
| U1000 | gap-UP ≥ +4 %, rvol30 ≥ 1 | short the 10:00 \$5k VWAP |
| D1000 | gap-DOWN ≤ −4 %, rvol30 ≥ 1 | short the 10:00 \$5k VWAP |

Every trade covers at the official close, gross, no borrow fee. **The research direction (user 2026-11-21): top-down** —
start from the biggest winners and losers of the existing setups and ask what would have caught them (and what would
have cut the losers without a stop: "Stops always seem to make things worse"); the variants hold all day, and the aim is
to trade them "with more skill and nuance" instead of sitting through a short that runs against us.

The event table: `scripts/equity/gaphv_events.py` → `data/equity/gaphv/events.parquet` (46,450 ticker-days, 2016-08 ..
2026-09; per event the first-30-minute tape — volat30, range30, ret30 — the 10:00 \$5k VWAP, marks at 10:30 .. 15:30, and
the 1s-vwap highs / lows with their times from 09:30 and from 10:00: the path, for the exit work).

## GH-1 — the biggest winners and losers by the first-30-minute volatility (2026-11-21, user: "whether big winners have the highest intraday volatility in the first 30m or whether they are moderate")

`scripts/equity/gaphv_winners.py` → `data/equity/gaphv/winners_volat30.md` (every decile table, plus the 15 biggest winners
and losers of each variant). volat30 = GapShort.fs's: the 30 s clock slots' vwaps 09:30–10:00, mean |ln(v_i / v_{i−1})|,
bp. Big winner / loser = the variant's own top / bottom 10 % of r. ⚠ For the 09:30 variants volat30 is NOT known at the
entry (it describes the trade's first 30 minutes); for the 10:00 variants it is known at the entry.

| variant | n | /yr | PF | mean | win % | p10 / p90 | PF 2016–20 / 2021–26 |
|---|---|---|---|---|---|---|---|
| U0930 | 11,812 | 1,173 | 1.42 | +1.75 % | 62 | −12.8 / +16.8 % | 1.61 / 1.37 |
| D0930 | 13,174 | 1,308 | 1.27 | +0.87 % | 54 | −10.1 / +12.5 % | 1.38 / 1.24 |
| U1000 | 22,814 | 2,265 | 1.05 | +0.17 % | 54 | −9.0 / +9.9 % | 1.00 / 1.08 |
| D1000 | 16,267 | 1,615 | 1.16 | +0.42 % | 54 | −7.7 / +8.8 % | 1.22 / 1.14 |

(U1000 here is every gap-up ≥ 4 % at rvol30 ≥ 1; GF-64's 1.14–1.26 was GF-10's rvol_pm ≥ 0.2 sample only.)

**By volat30 decile, the short's PF / big-winner % / big-loser % / the WINNER SHARE of the big moves:**

| decile | U0930 | D0930 | U1000 | D1000 |
|---|---|---|---|---|
| 1 (calmest) | 1.00 / 0 / 0 / 0 % | 0.88 / 0 / 0 / 25 % | 0.81 / 0 / 1 / 22 % | 1.39 / 0 / 1 / 27 % |
| 2 | 1.43 / 1 / 3 / 16 % | 1.21 / 1 / 2 / 22 % | 0.80 / 1 / 3 / 28 % | 0.92 / 1 / 3 / 31 % |
| 3 | 1.56 / 1 / 6 / 19 % | 1.21 / 3 / 4 / 37 % | 0.88 / 2 / 5 / 31 % | 1.23 / 3 / 4 / 44 % |
| 4 | **1.92** / 3 / 6 / 33 % | 1.25 / 4 / 7 / 37 % | 0.79 / 3 / 8 / 29 % | 1.15 / 4 / 7 / 40 % |
| 5 | 1.51 / 5 / 9 / 34 % | 1.03 / 7 / 10 / 41 % | 0.94 / 5 / 9 / 36 % | 1.03 / 7 / 9 / 44 % |
| 6 | 1.54 / 9 / 11 / 45 % | 1.26 / 10 / 10 / 48 % | 0.91 / 7 / 11 / 41 % | 1.03 / 10 / 11 / 48 % |
| 7 | **1.82** / 13 / 11 / 53 % | 1.25 / 12 / 13 / 48 % | 1.04 / 12 / 12 / 48 % | 1.15 / 12 / 14 / 48 % |
| 8 | 1.54 / 15 / 15 / 51 % | **1.44** / 16 / 14 / 52 % | 1.07 / 15 / 15 / 49 % | 1.08 / 14 / 15 / 49 % |
| 9 | 1.31 / 22 / 18 / 55 % | 1.34 / 22 / 19 / 54 % | 1.06 / 19 / 17 / 53 % | **1.31** / 20 / 17 / 54 % |
| 10 (wildest) | 1.09 / 31 / 22 / 59 % | 1.34 / 27 / 20 / 57 % | **1.46** / 35 / 19 / **65 %** | 1.28 / 27 / 20 / 58 % |

volat30 medians, big winners / big losers / all: U0930 94 / 81 / 58 bp · D0930 70 / 63 / 45 · U1000 83 / 67 / 51 · D1000
69 / 61 / 45.

Reading:
- **The biggest winners DO sit in the highest volatility — in every variant.** The big-winner rate climbs from 0 % in the
  calmest decile to 27–35 % in the wildest; the big winners' median volat30 is the highest of any group.
- **But the biggest LOSERS are there too** (0 % → 19–22 %): volatility mostly sets the SIZE of the move. What it adds on
  top is the DIRECTION: the winners' share of the big moves rises monotonically, from ~20 % in the calm deciles to 57–65 %
  in the wildest, on all four variants. Calm names (decile 1, a \$23–35 median price) barely move at all.
- **U0930 is the exception in PF: its best deciles are the MODERATE ones (4–8, PF 1.5–1.9); the wildest decile is 1.09.**
  The split at 10:00 says why: in decile 10 the open → 10:00 leg LOSES −2.82 % on average (the stock squeezes first),
  then 10:00 → close makes +3.50 % (PF 1.47). The wild gap-ups are winners, but only after they have run against the
  short. That is the same shape as U1000's top decile (PF 1.46, +2.78 %, 65 % winner share). ⚠ GH-2: this is NOT
  knowable at the open — a wild open predicted from the premarket is a BETTER open short (PF 1.68), not a worse one; the
  decile-10 loss is the realized squeeze itself (it is what makes volat30 high).
- For the 10:00 variants volat30 is KNOWN at the entry: U1000 is flat-to-losing in deciles 1–9 (0.79–1.07) and works only
  at volat30 ≥ ~100 bp (1.46 in both halves). D1000 is flatter (1.03–1.39, best in deciles 9–10).
- volat30 is tied to the price: the calm deciles are the \$20–35 names, deciles 3–10 of the 09:30 variants all sit at
  \$4–5. A price control comes before any gate.

## GH-2 — the REVERSE analysis: what the big winners looked like at the decision (2026-11-21, user: "what is their relative volume, intensity and so on? Let's borrow some features from the Snoozer systems")

`scripts/equity/gaphv_features.py` → `data/equity/gaphv/features.parquet`; `scripts/equity/gaphv_reverse.py` →
`data/equity/gaphv/reverse.md` (every feature × variant: medians of the big winners / all / big losers, the PF by
quintile, the winners' share of the big moves Q1 → Q5, ρ with r). Only features known at the decision: the premarket to
09:25 for the 09:30 variants; those plus 09:30–10:00 for the 10:00 variants. The borrowed features: the Snoozers'
volat_open30 (→ pm_volat over 08:55–09:25, and volat30), inten (→ pm_inten: \$ of the last premarket 30 m / the earlier \$;
inten30: \$ 09:45–10:00 / 09:30–09:45), pers / LowFader's rate (→ pm_rate: traded seconds 08:55–09:25 / 1800; nb30),
relative volume (rvol_pm, rvol30), FlushFader's retail share (BJZZ), plus the trade size, the trend / position in the
range, the efficiency ratio and the time to the 30 m high.

**The separating features (the short's PF Q1 → Q5, the winners' share of the big moves Q1 → Q5):**

| variant | feature | big winners / all / big losers (median) | PF Q1 → Q5 | winner share Q1 → Q5 |
|---|---|---|---|---|
| U0930 | pm volat bp | 50 / 34 / 39 | 1.15 → 1.68 | 24 → 62 % |
| U0930 | pm rate | 0.54 / 0.20 / 0.29 | 1.10 → 1.66 | 28 → 63 % |
| U0930 | rvol_pm | 5.48 / 1.56 / 1.81 | 1.16 → 1.64 | 29 → 65 % |
| U0930 | premarket traded seconds | 4,178 / 1,577 / 2,375 | 1.02 → 1.75 | 32 → 62 % |
| U0930 | pm trend (last / pm vwap − 1) | −0.7 / −0.5 / −0.3 % | **1.93** (Q1, fading into the open) → 1.32 | 60 → 53 % |
| D0930 | pm trend | −2.1 / −0.8 / −1.2 % | 1.60 (Q1, falling into the open) → 1.04 | 58 → 45 % |
| D0930 | pm retail share | 0.05 / 0.03 / 0.04 | 1.09 → 1.47 | 41 → 53 % |
| U1000 | rvol_pm | 1.49 / 0.33 / 0.55 | 0.85 → 1.30 | 36 → 62 % |
| U1000 | range30 / volat30 / rvol30 | 16.0 / 9.6 / 12.7 % · 83 / 51 / 67 bp | 0.79 → 1.34 · 0.80 → 1.29 · 0.98 → 1.30 | 28 → 61 % · 27 → 60 % |
| U1000 | ret30 | +0.6 / +0.2 / +1.4 % | **1.41** (Q1, failed the open) → 1.01 | 59 → 52 % |
| U1000 | retail share 30 m | 0.23 / 0.18 / 0.21 | 0.86 → 1.14 | 34 → 55 % |
| D1000 | (nothing separates) | | every feature 1.03–1.30 | |

Reading:
- **The big winners are the MOST ACTIVE names, not moderate ones** — on every activity measure (premarket volatility,
  premarket rate, rvol_pm, traded seconds), the big winners' median is far above the population's and above the big
  losers'. The big losers are also above the population (activity sizes the move), but less.
- **The Snoozers' intensity (recent \$ / earlier \$) is dead here** in every variant (ρ −0.02 .. +0.02), and so are the
  trade size and the efficiency ratio. Activity LEVELS matter; their ratios over time do not.
- **The trend into the decision is the second lever:** a name already fading into the open (U0930 pm trend Q1: 1.93;
  D0930 Q1: 1.60) or one that failed its open by 10:00 (U1000 ret30 Q1: 1.41) is the better short.
- **D1000 has no feature that separates its winners** — its PF is 1.03–1.30 in every quintile of every feature.
- ⚠ The activity features are one family (ρ among them high: pm volat / pm rate / rvol_pm / traded seconds), and every
  one leans to the low-priced names — a multivariate fit with a price control comes before any gate. ⚠ census `pm_vol`
  (rvol_pm) runs to 09:30, 5 minutes past the 09:25 decision; the 1s features stop at 09:25.

**How will we know ahead of time (the wild gap-up open, U0930 volat30 ≥ 115 bp, its top decile)?**

| known at | feature | wild % Q1 → Q5 | ρ with volat30 | the short's PF open→close Q1 / Q5 |
|---|---|---|---|---|
| 09:25 | pm volat 08:55–09:25 | 0 → 28 % | +0.62 | 1.15 / 1.68 |
| 09:25 | pm rate | 3 → 26 % | +0.44 | 1.10 / 1.67 |
| 09:25 | traded seconds | 4 → 22 % | +0.43 | 1.08 / 1.75 |
| 09:25 | \|gap\| | 2 → 28 % | +0.39 | 1.48 / 1.49 |
| 09:35 | volat 09:30–09:35 | 0 → 41 % | +0.87 | 1.13 / 1.59 |
| 09:35 | ret 09:30–09:35 | 16 / 5 / 3 / 4 / 22 % | −0.01 | 4.30 / **0.53** (10:00→close 1.30 / 1.26) |

- The premarket DOES forecast the wild open (pm volatility ρ 0.62; the first 5 minutes ρ 0.87). **But a forecast wild open
  is the BEST open short (PF 1.68), not one to skip** — GH-1's "enter the wild ones at 10:00" does not survive: its
  losing decile is selected on the realized squeeze. What predicts the squeeze-first trade is its DIRECTION in the first
  minutes (ret5 Q5: PF 0.53 from the open, 1.26 from 10:00) — known only after the entry; a manage question, not a gate.

## GH-3 — the counterfactual hold, the session extremes, the time below the moving averages (2026-11-21, user: "instead of thinking in terms of stops we should find the area that has the most profit"; SMB: "80 % of the time the stock puts in its high or low in the first hour")

`scripts/equity/gaphv_path.py` → `data/equity/gaphv/path.parquet` (the \$5k VWAP from every half hour 10:00 .. 15:30; per
period the share of the clock seconds below the session VWAP and the 5 / 15 / 30 / 60-minute simple averages, and their
crossings); `scripts/equity/gaphv_hold.py` → `data/equity/gaphv/hold.md`. The short, gross; every intraday exit = the \$5k
VWAP from the mark.

**1. Exit at each mark (PF · mean):**

| variant | 10:00 | 10:30 | 11:00 | 12:00 | 13:00 | 14:00 | 15:00 | 15:30 | close |
|---|---|---|---|---|---|---|---|---|---|
| U0930 | 1.52 · +1.24 % | 1.61 · +1.64 % | **1.62 · +1.78 %** | 1.54 · +1.77 % | 1.51 · +1.82 % | 1.53 · +1.95 % | 1.48 · +1.88 % | 1.51 · **+1.99 %** | 1.42 · +1.75 % |
| D0930 | 1.26 · +0.53 % | 1.28 · +0.64 % | 1.24 · +0.60 % | 1.25 · +0.69 % | 1.25 · +0.71 % | 1.26 · +0.78 % | 1.26 · +0.81 % | **1.29 · +0.90 %** | 1.27 · +0.87 % |
| U1000 | | **1.14** · +0.20 % | 1.14 · +0.25 % | 1.11 · +0.24 % | 1.09 · +0.23 % | 1.11 · +0.30 % | 1.09 · +0.26 % | 1.11 · **+0.31 %** | 1.05 · +0.17 % |
| D1000 | | 1.07 · +0.09 % | 1.06 · +0.10 % | 1.12 · +0.23 % | 1.14 · +0.29 % | 1.16 · +0.36 % | 1.16 · +0.38 % | **1.19 · +0.46 %** | 1.16 · +0.42 % |

- **The gap-UPS make their profit in the first 60–90 minutes**: U0930 is at PF 1.61–1.62 by 10:30–11:00; after that the
  half hours are near flat (PF 0.93–1.12 each). The gap-DOWNS spread theirs over the whole day (D1000 rises 1.07 → 1.19).
- **The last half hour LOSES on every variant** (15:30 → close: U0930 −0.19 %, U1000 −0.15 %, D0930 −0.02 %, D1000
  −0.03 %); a 15:30 exit beats the close in all four.

**2. Hold the winners, cut the losers — by TIME, not price** (the rest of the day from the mark, PF · mean, by the position
at the mark):

| variant | at 11:00: in profit / losing | at 12:00 | at 13:00 | at 14:00 |
|---|---|---|---|---|
| U0930 | 1.07 · +0.19 % / 0.96 · −0.15 % | 1.10 · +0.22 % / 0.93 · −0.21 % | 1.04 · +0.07 % / 0.94 · −0.16 % | 1.00 · +0.00 % / **0.83 · −0.39 %** |
| U1000 | 1.01 · +0.02 % / 0.94 · −0.17 % | 1.05 · +0.10 % / 0.89 · −0.26 % | 1.04 · +0.06 % / 0.91 · −0.19 % | 1.00 · −0.01 % / **0.84 · −0.27 %** |
| D0930 | 1.15 · +0.34 % / 1.09 · +0.18 % | 1.14 · +0.27 % / 1.07 · +0.14 % | 1.13 · +0.21 % / 1.11 · +0.17 % | 1.13 · +0.18 % / 1.01 · +0.02 % |
| D1000 | 1.14 · +0.30 % / 1.17 · +0.34 % | 1.15 · +0.27 % / 1.07 · +0.12 % | 1.16 · +0.24 % / 1.03 · +0.04 % | 1.13 · +0.16 % / 0.98 · −0.03 % |

- On the gap-UPS a short still LOSING at 11:00 or later keeps losing for the rest of the day (0.83–0.96); the winners keep
  a small edge. A loser exit at a half-hour CHECK, not a price stop. On the gap-DOWNS a loser still earns until ~13:00
  (1.03–1.17): there, do not cut early.

**3. When the session extremes are set (the 1s vwap from 09:30):**

| variant | high by 10:30 | low by 10:30 | either by 10:30 | both | the short's best exit (the session low after the entry) by 10:30 / 11:00 / 12:00 / 14:00 / later |
|---|---|---|---|---|---|
| U0930 | 65 % | 45 % | **92 %** | 17 % | 45 / 52 / 62 / 76 / 24 % |
| D0930 | 59 % | 54 % | **93 %** | 20 % | 54 / 59 / 67 / 78 / 22 % |
| U1000 | 62 % | 55 % | **95 %** | 23 % | 32 / 43 / 56 / 73 / 27 % |
| D1000 | 65 % | 56 % | **95 %** | 26 % | 32 / 43 / 55 / 70 / 30 % |

- SMB holds and then some: one of the two extremes is in by 10:30 on 92–95 % of these days. But it is mostly the HIGH (the
  short's adverse extreme, 59–65 %); the LOW, the short's best exit, comes after 10:30 on about half of them, after 14:00
  on 22–30 %. Past 10:30 the risk extreme is usually behind us; the profit extreme often still ahead.

**4. The share of the period below the session VWAP (big winners / all / big losers; descriptive — the groups are the
final outcome):** after 10:30 the big winners sit below the VWAP 82–99 % of the time, the big losers 6–32 %, the
population 52–66 %. The 5- and 30-minute averages separate far less (s5: 53–60 % vs 43–48 %): **the anchored VWAP is
the average that tells the groups apart.**

**5. Range-bound / below-VWAP as a filter (knowable): the rest of the day from 10:30 by the share of 10:00–10:30 below the
VWAP, and by the s15 crossings:**

| variant | share below VWAP Q1 (≈ 0) → Q5 (≈ 1), PF | s15 crossings Q1 (few) → Q5 (many), PF |
|---|---|---|
| U0930 | 0.99 · 0.98 · 1.01 · **1.21 · 1.15** | 1.05 · 1.04 · 1.09 · 1.00 · 1.12 |
| U1000 | **0.89 · 0.90** · 0.97 · 1.11 · 1.13 | 0.99 · 0.95 · 1.01 · 0.99 · 1.02 |
| D0930 | 1.04 · 1.12 · 1.08 · 1.07 · 1.13 | 1.04 · 1.03 · 1.11 · 1.11 · 1.17 |
| D1000 | 1.10 · 1.09 · 1.17 · 1.10 · 1.23 | 1.12 · 1.12 · 1.12 · 1.14 · 1.19 |

- **On the gap-ups the VWAP is the hold rule**: a name that spent 10:00–10:30 above its VWAP is a losing short for the rest
  of the day (U1000 0.89–0.90; at 11:00 Q1 0.81); one below it keeps paying (1.11–1.21). The gap-downs pay either way.
- **Range-bound is NOT a reason to exit**: more crossings is, if anything, slightly better (D0930 1.04 → 1.17). The
  ranging names are not the losers; the names trending UP through the VWAP are.

## GH-4 — the big LOSERS as LONG trades: what they have in common (2026-11-21, user: "profile the losers as they could be good long trades. We already have some long setups in gap up that hold the open")

`scripts/equity/gaphv_longs.py` → `data/equity/gaphv/longs.md` (every trait × variant: its share of the big long winners vs
of all, the long's PF with / without it); `scripts/equity/gaphv_longs_1030.py` → `data/equity/gaphv/longs_1030.md` (the
knowable long entries). The LONG on the variant's names, gross / net of 0.7c a share (GF's swing cost).

**1. The big losers share the big winners' profile.** U1000's big long winners (its short's big losers, the top 10 % of
the long, r ≥ +9 %) are WILD and heavy: 12 % calm vs 33 % of all (lift 0.35), rvol30 ≥ 2 60 % vs 48 %, heavy premarket
39 % vs 29 %, retail share ≥ 0.2 56 % vs 41 %, price ≥ \$10 32 % vs 47 %. That is the big short winners' profile too
(GH-2): volatility and activity set the SIZE of the move in both directions. Every one of those traits LOSES as a long on
average (PF 0.80–0.88): the wild names hold both tails. The same holds on all four variants.

**2. What separates them is the path after the entry**, not anything at it: the 09:30 variants' big long winners HELD the
open at 10:00 (76–80 % vs 37–46 %), sat near the 30-minute high (lift 2.0–2.4), made that high late (≥ 20 min: lift
2.1–2.4), stayed above the VWAP (lift 1.6–2.0). Read from the open those are outcomes (the long's own first 30 minutes —
"held" alone gives PF 3.7 from the open); the knowable versions are entries at 10:00 / 10:30:

| names | bought 10:00: all | 10:00 · held | **10:00 · calm · held** | 10:30 · above the VWAP 10–10:30 | 10:30 · above · calm | 10:30 · below |
|---|---|---|---|---|---|---|
| U0930 | 0.88 / 0.83 | 0.92 / 0.88 | **114/yr · 1.49 / 1.40** (1.76 / 1.24) | 1.00 / 0.96 | 124/yr · 1.44 / 1.34 | 0.91 / 0.86 |
| U1000 | 0.95 / 0.91 | 1.04 / 1.01 | **399/yr · 1.31 / 1.26** (1.24 / 1.28) | 1.11 / 1.07 | 366/yr · 1.30 / 1.24 | 0.93 / 0.88 |
| D0930 | 0.90 / 0.85 | 0.87 / 0.83 | 273/yr · 1.06 / 0.99 | 0.93 / 0.86 | 1.05 / 0.97 | 0.91 / 0.85 |
| D1000 | 0.86 / 0.82 | 0.85 / 0.81 | 288/yr · 0.99 / 0.94 | 0.91 / 0.86 | 0.99 / 0.94 | 0.85 / 0.81 |

(PF gross / net; (net 2016–20 / 2021–26).)

- **The only long is the existing one: the CALM gap-up that HELD its open** — the GF-42 swing, reproduced here inside U1000
  (399 / yr, net 1.26, both halves 1.24 / 1.28; GF-42: 1.29) and on U0930's heavier-premarket names (114 / yr, net 1.40;
  2021–26 1.24).
- **Calm is the lever, monotone** (U1000 held, net, by volat30): < 40 bp 1.26 · 40–60 1.15 · 60–80 1.05 · 80–120 0.97 ·
  ≥ 120 0.67. Held beats failed in every band (failed: 1.09 → 0.60). Inside the calm · held cell, rvol_pm ≥ 0.5 grades it up
  (80 / yr, net 1.54 — GF-39's ≥ 0.2: 1.53); the price, pos30 and the VWAP add nothing.
- **Above the VWAP 10:00–10:30 is NOT a long by itself** (U1000 1.07 net, U0930 0.96): it adds nothing beyond calm. The
  GH-3 VWAP rule is a reason to get OUT of a gap-up short, not to get long.
- **No long on the gap-downs** in any cut (net ≤ 0.99): the heavy-volume gap-down is a short or nothing.
- **The calm long makes its money all day, into the close** (U1000 calm · held, exit at 10:30 1.04 → 12:00 1.15 → 14:00 1.21
  → 15:30 1.26 → close 1.31) — the mirror of the shorts' losing last half hour.
- ⇒ **One population, two tapes:** the heavy-volume gap-up is a SHORT on the active / wild tape and a LONG on the calm tape
  that held its open. The big short losers are not predictable longs; they are the tail of the wild tape.

## GH-5 — the RETAIL SHARE on the high-volume variants (2026-11-21, user: "Does the new retail share of volume feature make any difference to any of the setups?")

`scripts/equity/gaphv_retail.py` → `data/equity/gaphv/retail.{parquet,md}`. The BJZZ share Σ retail_volume / Σ total_volume
(FlushFader's V2-54): pm_retail (04:00–09:25), retail30 (09:30–10:00), and FlushFader's own window rs1200 (the last 1,200
present 1s bars before 09:25 / 10:00).

⚠ **Coverage:** the PREMARKET share is ~0 in 2016–18 (median 0.000; 0.02–0.05 in 2019–24, 0.09–0.10 in 2025–26) — the
premarket off-exchange retail prints barely exist in the early tape. The regular-hours share is steady (0.12–0.19 by year).
Any premarket-share cut is partly a YEAR selector → the control below uses within-year quintiles.

| setup | the share | PF Q1 → Q5 (pooled) | within-year Q1 → Q5 | FlushFader gate ≥ 0.153 pass / fail |
|---|---|---|---|---|
| U0930 short | pm_retail | 1.50 · 1.48 · 1.38 · 1.33 · 1.45 | — | 1.49 / 1.41 |
| D0930 short | pm_retail | 1.09 · 1.19 · 1.22 · 1.31 · **1.47** | (2019+) **1.02** · 1.27 · 1.35 · 1.28 · 1.36 | 1.41 / 1.25 |
| U1000 short | retail30 | **0.86** · 0.92 · 1.04 · 1.15 · 1.14 | **0.82** · 0.94 · 1.02 · 1.20 · 1.12 | **1.13 / 0.88** |
| D1000 short | retail30 | 1.07 · 1.13 · 1.23 · 1.14 · 1.21 | 1.07 · 1.15 · 1.21 · 1.11 · 1.23 | 1.22 / 1.11 |
| U1000 calm · held LONG (net) | retail30 | 1.13 · 1.13 · 1.28 · 1.21 · 1.44 (ρ 0.00; 2016–20 flat) | — | 1.38 / 1.19 |
| U0930 names calm · held LONG (net) | pm_retail | 1.91 · 1.66 · 1.80 · 1.29 · 1.05 (n 1,148) | — | 1.21 / 1.54 |

**Controls** (within-year quintiles, inside volat30 and price terciles):
- **U1000 short — REAL, and it lives on the wild tape:** volat30 T3 0.75 → 1.07 → 1.15 → **1.36** → 1.23; calm / mid
  terciles flat at ≤ 1 (no short there anyway). It holds in every price tercile (\$2.5: 0.91 → 1.12; \$9: 0.70 → 1.39;
  \$38: 0.88 → 1.27) and in both halves (pooled Q1 0.80 / 0.89 → Q5 1.07 / 1.17). The bad cell is the LOW share: a
  gap-up the retail crowd is not trading keeps going — FlushFader's mechanism ("a flush the retail crowd is not trading
  has no fade"), on the short side.
- **D0930 short — the bottom quintile only** (the near-zero premarket share, 2019+): 1.02 vs 1.27–1.36 above it, in
  most volatility / price bands (Q1 0.81–1.19). A floor, not a grade.
- **D1000 short — mild** (1.07 → 1.23), concentrated on the wild tape (T3 0.98 → 1.42; calm Q5 0.93).
- **U0930 short and both longs — nothing** that holds (flat, or noisy on n ≈ 1–4k with mixed halves).

## GH-6 — the EXIT RULES as whole trades: the worst-case losses vs the profit (2026-11-21, user: "If they can do that without reducing net profit or the profit factor much, they would be well worth it")

`scripts/equity/gaphv_vwap30.py` → `data/equity/gaphv/vwap30.parquet` (per half hour the share below the session VWAP; the
last price before every mark); `scripts/equity/gaphv_exits.py` → `data/equity/gaphv/exits.md`. GH-3's rules, fixed before the
run: **T1530** out at 15:30 · **VWAP** at every check 10:30 .. 15:00 out when the previous half hour was mostly ABOVE the
session VWAP (< 50 % of its seconds below) · **VWAP10** plus a 10:00 check (09:30 variants) · **LOSER** at every check
11:00 .. 15:00 out when the short is losing (the last price before the mark > the entry) · **BOTH** = either; every rule
not fired is out at 15:30. Decisions on what is known before the mark; fills = the \$5k VWAP from the mark. The short,
gross, one unit a trade; sum = Σ % returns; CVaR = the mean of the worst 1 % / 5 %; max DD on the cumulative Σ % by date.

| variant | rule | PF | mean | sum | win % | CVaR 1 % | CVaR 5 % | max DD | PF 2016–20 / 2021–26 |
|---|---|---|---|---|---|---|---|---|---|
| U0930 | HOLD | 1.42 | +1.75 % | 20,706 | 62 % | −93.7 % | −44.7 % | 572 | 1.61 / 1.37 |
| | T1530 | 1.48 | +1.93 % | 22,813 | 64 % | −93.5 % | −43.4 % | 493 | 1.69 / 1.42 |
| | VWAP | 1.59 | +1.86 % | 22,015 | 59 % | −59.6 % | −30.1 % | 402 | 2.01 / 1.49 |
| | **LOSER** | **1.61** | **+1.97 %** | **23,272** | 50 % | −59.0 % | −30.2 % | 417 | **2.04 / 1.50** |
| | BOTH | 1.60 | +1.82 % | 21,548 | 57 % | −58.8 % | −29.3 % | 402 | 2.01 / 1.50 |
| | BOTH10 | 1.55 | +1.62 % | 19,111 | 55 % | −53.2 % | −26.8 % | 401 | 2.01 / 1.44 |
| U1000 | HOLD | 1.05 | +0.17 % | 3,864 | 54 % | −59.4 % | −28.8 % | 2,053 | 1.00 / 1.08 |
| | T1530 | 1.11 | +0.31 % | 7,093 | 55 % | −57.9 % | −27.3 % | 2,092 | 1.05 / 1.13 |
| | **VWAP** | **1.18** | **+0.36 %** | **8,162** | 47 % | −26.9 % | −14.6 % | 929 | 1.13 / 1.21 |
| | LOSER | 1.17 | +0.35 % | 8,073 | 35 % | −29.3 % | −15.5 % | 893 | 1.11 / 1.20 |
| | BOTH | 1.18 | +0.32 % | 7,188 | 42 % | −25.2 % | −13.5 % | 988 | 1.11 / 1.21 |
| D0930 | HOLD | 1.27 | +0.87 % | 11,502 | 54 % | −51.7 % | −27.4 % | 732 | 1.37 / 1.24 |
| | **T1530** | **1.29** | **+0.90 %** | **11,844** | 55 % | −50.6 % | −26.7 % | **455** | 1.38 / 1.26 |
| | LOSER | 1.27 | +0.75 % | 9,835 | 40 % | −37.1 % | −20.7 % | 628 | 1.33 / 1.25 |
| | BOTH | 1.27 | +0.69 % | 9,047 | 48 % | −34.2 % | −19.4 % | 555 | 1.28 / 1.27 |
| D1000 | HOLD | 1.16 | +0.42 % | 6,772 | 54 % | −41.5 % | −21.1 % | 1,161 | 1.22 / 1.14 |
| | **T1530** | **1.19** | **+0.46 %** | **7,479** | 54 % | −38.6 % | −20.0 % | **953** | 1.22 / 1.17 |
| | LOSER | 1.13 | +0.25 % | 4,036 | 33 % | −24.4 % | −13.3 % | 1,435 | 1.12 / 1.13 |
| | BOTH | 1.12 | +0.19 % | 3,105 | 41 % | −21.8 % | −11.7 % | 1,313 | 1.07 / 1.14 |

- **The gap-UPS: the rules cut the tail by a third to a half AND raise the profit.** U0930 LOSER: CVaR 1 % −94 → −59 %,
  CVaR 5 % −45 → −30 %, max DD 572 → 417, while PF 1.42 → 1.61 and the sum +12 % (both halves up: 1.61 → 2.04, 1.37 →
  1.50). U1000 VWAP: CVaR 1 % −59 → −27 %, max DD 2,053 → 929, PF 1.05 → 1.18, the sum ×2.1 (T1530 alone is ×1.8 of it).
  VWAP, LOSER and BOTH land within a few % of each other — the choice is loose; the 10:00 check (VWAP10 / BOTH10) cuts a
  little more tail but costs ~10 % of the sum.
- **The gap-DOWNS: only T1530.** The rules cut the tail there too (D0930 CVaR 1 % −52 → −34 %) but cost 15–55 % of the
  profit and leave the PF flat or lower; T1530 alone gives the best sum AND the smallest max DD (D0930 732 → 455). As GH-3
  said: a losing gap-down short still earns until ~13:00.
- **Where the gap-up exits happen** (U0930 BOTH10): 34 % at 10:00, 14 % at 10:30, 10 % at 11:00, then 1–5 % per check,
  26 % held to 15:30 (mean +13.3 %). The exited trades' average outcome is about what holding gave them (10:00: −6.0 % vs
  −5.5 % held) — the rule does not pick better exits on average; it removes the TAIL (the MLGO class: −248 % held, out at
  10:00 at −26 %).
- ⚠ **What no rule can cut:** the halted / untradeable tails — PGHL 2024-11-26 (−437 %; Primega Group Holdings, a Hong Kong
  construction-haulage small cap listed 2024-07-23: HALTED from 09:48:26 — 09:42 is only its session high — to the close,
  reopened at 16:00 at \$107.49 (the official close \$107.36 vs the \$20 open), \$204 after hours, then \$15.40 at the
  next open and \$1.65 at the next close on 43M shares) and ZJYL 2023-12-18 (stale thin prints) stay in every rule's worst trade. Those need SIZING and a
  position cap, not an exit.
- ⚠ The rules were read off GH-3 on the same sample (in-sample), though they were fixed before this run and both halves
  improve; gross of costs and borrow (an early exit adds no extra order: every trade has exactly one exit either way).

## GH-7 — a higher dv60_med floor against the untradeable tails (2026-11-21, user, after PGHL / ZJYL: "Could we filter out such trades using a 60d median volume filter?")

`scripts/equity/gaphv_floor.py` → `data/equity/gaphv/floor.md`. Each variant on its GH-6 exit (U0930 LOSER, U1000 VWAP,
D0930 / D1000 T1530), the short, gross.

| variant | floor \$0.5M (now) | \$1M | \$2M | \$5M | \$10M |
|---|---|---|---|---|---|
| U0930: n/yr · PF · sum · CVaR 1 % | 1,170 · 1.61 · 23,272 · −59 % | 816 · 1.55 · 14,070 · −57 % | 554 · 1.54 · 8,730 · −47 % | 333 · 1.60 · 5,202 · −43 % | 224 · 1.68 · 3,502 · −37 % |
| U1000 | 2,259 · 1.18 · 8,162 · −27 % | 1,785 · 1.14 · 4,644 · −23 % | 1,393 · 1.11 · 2,472 · −21 % | 961 · 1.10 · 1,495 · −18 % | 712 · 1.06 · 562 · −17 % |
| D0930 | 1,305 · 1.29 · 11,844 · −51 % | 988 · 1.27 · 8,145 · −51 % | 751 · 1.24 · 5,262 · −45 % | 530 · 1.24 · 3,426 · −38 % | 408 · 1.17 · 1,922 · −35 % |
| D1000 | 1,611 · 1.19 · 7,479 · −39 % | 1,340 · 1.18 · 5,619 · −39 % | 1,108 · 1.20 · 4,824 · −35 % | 828 · 1.23 · 3,758 · −31 % | 647 · 1.21 · 2,498 · −29 % |

- **A floor is the wrong tool: it removes the edge with the tail.** At \$2M (which drops PGHL, \$1.64M, and ZJYL, \$1.01M)
  U0930 keeps 47 % of its trades and 38 % of its profit for a CVaR 1 % of −47 % (vs −59 %); U1000's PF FALLS with every
  step (1.18 → 1.06): its edge is in the thin names (as GF-42's swing, U-shaped in dv20). Only D1000 is indifferent
  (1.19 → 1.23).
- **The tails are only mildly concentrated in thin names:** the worst 1 %'s median dv60 is \$1.2M (U0930, U1000) vs
  \$1.8M / \$3.4M for all; the 20 worst trades include MULN (\$4.9M), WAL (\$56.5M, the SVB week), DRYS (\$10M), XELA,
  SRXH (\$3.8–4.2M) — a floor high enough to catch them takes most of the book.
- ⇒ The tail is a SIZE problem: a per-name dollar cap tied to the name's liquidity (a % of dv60_med), so a thin name is
  traded smaller rather than not at all. (ZJYL 2023-12-18 — gap +4 %, \$29, dv60 \$1.01M, then +100 % after hours —
  and PGHL 2024-11-26 — +90 % gap, halted from 09:42 — are not separable at the entry by volume.)

## GH-8 — ZJYL 2023-12-18: what the REPORTED SHORT INTEREST said before the squeeze (2026-11-21, user: "We need to start looking into reported short interest")

Sources (raw JSON in `data/short_interest/`): Massive `/stocks/v1/short-interest` (FINRA's twice-monthly settlement
snapshots; history from 2017-12-29; one call per settlement date returns every ticker — 19,266 rows on 2023-12-15);
Massive `/v3/reference/tickers/ZJYL?date=` (point-in-time shares outstanding). Benzinga `/api/v1/shortinterest` answers
only with the LATEST record on the current (pre-trial) key, whatever date is asked (it adds the float and % of float:
2026-11-10 SI 7,541 = 0.49 % of a 1.55M float, 7.83M outstanding); Benzinga news has nothing on ZJYL. float.db has no
ZJYL (a 20-F filer: no XBRL float).

| FINRA settlement | short interest (shares) | FINRA avg daily volume | ≈ % of 7.75M outstanding | ≈ % of a ~1.5M float* | known on 12-18? |
|---|---|---|---|---|---|
| 2023-11-15 | 8,118 | 22,041 | 0.10 % | 0.5 % | ✅ |
| **2023-11-30** | **22,648** | 74,348 | **0.29 %** | **1.5 %** | ✅ the latest published |
| 2023-12-15 (the Friday before) | 54,906 | 86,194 | 0.71 % | 3.5 % | ❌ published ~12-26 |
| 2023-12-29 | 64,130 | 196,494 | 0.83 % | 4.1 % | after |
| 2024-01-12 | 43,621 | 36,705 | 0.56 % | 2.8 % | after |

\* the float is NOT point-in-time: Benzinga's current float / outstanding ratio (20 %) applied to Dec 2023's 7.75M
(the 2024-02-08 20:1 split and the 2026-03-16 1:20 reverse cancel). FINRA publishes ~7 business days after the
settlement date: the 12-15 snapshot was not knowable on 12-18.

**The day** (1s tape, RAW): premarket \$28–42 on thin prints (\$3.4M 09:00–09:30); open \$29 (+3.5 % gap); a crash to
**\$11.21 by 10:13 (−61 %)** through LULD pauses; a rebound to \$25.30 by 11:25; then **HALTED from 11:25 to the close** —
no print until 16:00:00, when it reopened at \$116 (the official close \$101.87; the daily high \$509.87) and traded to
\$339 after hours; 12-19 opened \$175. The day traded 783,865 shares, **14× the short interest of 12-15** and about half
the estimated float.

Reading:
- **The reported short interest was tiny**: 22.6k shares known on the day (0.3 % of outstanding, ~1.5 % of the float, about
  \$0.6M at \$28, under one day to cover). Nothing in it says "squeeze". Even the unpublished 12-15 figure (54.9k, ~3.5 %
  of the float) is small, and the shorts ADDED into the move (12-29: 64.1k).
- **This was a tiny-float halt, not a short-interest squeeze**: ~80 % insider-held, ~1.5M shares free, a 4.5-hour halt,
  and the reopen far above the halt price. The trade was +60 % at 10:13 and still +13 % at the halt — no GH-6 rule fires
  (not losing, not above the VWAP), and the halt then removed every exit. The float, not the reported SI, is the
  feature to measure; and since no exit survives a halt, the cap on a thin name has to be set at the entry.

## GH-9 — the PGHL / ZJYL profile, and the "thin shares at a high price" cell (2026-11-21, user: "What was the profile of that stock according to various features?")

PGHL 2024-11-26 (Primega; halted for volatility from 09:48 to the close — Seeking Alpha: "halted for volatility most of the
day ... up almost 1,000%"; a Nasdaq unpaid-fees delisting notice of 11-21, paid on 11-26; renamed ZDAI 2025-05-16) and ZJYL
2023-12-18, against U0930's population (percentile in brackets):

| feature (known at 09:25 unless noted) | PGHL | ZJYL | U0930 median |
|---|---|---|---|
| gap | +89.8 % (98) | +3.5 % (10) | +13.0 % |
| price (open) | \$20.00 (83) | \$29.00 (88) | \$5.35 |
| **vol60_med (shares / day)** | **124,480 (12)** | **53,712 (3)** | 489,962 |
| dv60_med | \$1.64M (47) | \$1.01M (31) | \$1.81M |
| shares outstanding (Massive, point-in-time) | 24.0M (IPO 2024-07-23) | 7.75M (IPO 2023-03-28) | |
| rvol_pm | 1.34 (45) | 3.89 (71) | 1.56 |
| premarket volume (shares) | 166,992 (11) | 209,181 (14) | 1,202,545 |
| premarket traded seconds · rate 08:55–09:25 | 382 (16) · 0.08 (26) | 732 (30) · 0.10 (31) | 1,577 · 0.20 |
| premarket shares / trade | 88 (12) | 123 (24) | 199 |
| pm volat · pm trend | 54 bp (78) · −7.6 % (9) | 25 bp (33) · −0.7 % (47) | 34 bp · −0.5 % |
| retail share, 1,200 bars to 09:25 | 0.067 (62) | 0.011 (23) | 0.044 |
| reported SI before (FINRA) | 98,357 (11-15) / 144,449 (10-31) ≈ 0.4–0.6 % of outstanding | 22,648 (11-30) ≈ 0.3 % | |
| *after the entry:* volat 09:30–09:35 · ret5 | 581 bp (100) · +8.9 % (96) | 427 bp (99) · −19.3 % (0) | 86 bp · −0.6 % |
| *after:* volat30 · retail share 30 m | 550 bp (100) · 0.164 (32) | 653 bp (100) · 0.028 (5) | 58 bp · 0.212 |

**What they share:** a HIGH share price (83–88th pct) on very little SHARE volume (vol60 3rd / 12th pct; the premarket
11–14th pct in shares, small trades): the price makes the dollar volume look ordinary (dv60 31st / 47th pct, above
every floor), but few shares trade — a small float, recently listed Asian small caps. Both then opened with
first-5-minute volatility at the 99–100th percentile. Reported SI was small in both (≤ 0.6 % of outstanding).

**The cell, on all of U0930 (LOSER exit, the short, gross):**

| U0930 cell | n / yr | PF | mean | sum | worst | CVaR 1 % | PF 2016–20 / 2021–26 |
|---|---|---|---|---|---|---|---|
| all | 1,170 | 1.61 | +1.97 % | 23,272 | −437 % | −59.0 % | 2.04 / 1.50 |
| vol60 < 100k shares | 102 | 1.45 | +1.68 % | 1,720 | −251 % | −98.2 % | 1.35 / 1.48 |
| vol60 100–200k | 160 | 1.48 | +1.64 % | 2,655 | −437 % | −88.2 % | 1.98 / 1.36 |
| vol60 200–500k | 331 | 1.49 | +1.70 % | 5,673 | −114 % | −50.3 % | 2.12 / 1.33 |
| vol60 ≥ 500k | 577 | 1.75 | +2.27 % | 13,224 | −89 % | −46.8 % | 2.16 / 1.65 |
| **vol60 < 200k shares AND price ≥ \$10** | 124 | **1.26** | +0.91 % | 1,141 | −437 % | **−115.8 %** | 1.36 / 1.23 |
| the rest | 1,046 | **1.65** | +2.09 % | 22,131 | **−130 %** | **−52.3 %** | 2.15 / 1.53 |
| volat5 ≥ 300 bp (known 09:35) | 21 | 1.17 | +2.15 % | 460 | −437 % | −344 % | 1.41 / 1.13 |
| volat5 ≥ 400 bp | 9 | 0.84 | −2.72 % | −248 | −437 % | −437 % | 1.95 / 0.76 |

- **Excluding "thin shares at a high price"** drops 11 % of the trades and 5 % of the profit; PF 1.61 → 1.65 (both
  halves up), the worst trade −437 → −130 %, CVaR 1 % −59 → −52 %. The share volume, not the dollar volume (GH-7), is the
  measure that finds these names. ⚠ The cell was drawn from two examples (in-sample): a holdout and the other variants
  come before a gate.
- The 09:35 volatility extreme (≥ 300–400 bp) is where both blew up, but it is 9–21 trades a year — an exit-at-09:35 idea,
  too thin to rule on.

## GH-10 — exit at 5 minutes on extreme after-entry volatility (2026-11-21, user: "It might not be a bad idea to exit 5m if the after-entry volatility is >= 400 bps")

`scripts/equity/gaphv_exit5.py` → `data/equity/gaphv/exit5.{parquet,md}`. v5 = the 30 s slot volat over the first 5 minutes
after the entry (09:30–09:35 / 10:00–10:05), the exit = the \$5k VWAP from 09:35 / 10:05; on top of each variant's GH-6
exit. The short, gross. (The halts, for the record: PGHL's last print 09:48:26 → the 16:00 reopen; ZJYL paused after
09:37 / 09:48 / 09:58 / 10:13 (5–15 min each), last print 11:25:09 → the 16:00 reopen.)

| variant | rule | fired / yr | PF | sum | worst | CVaR 1 % | PF halves | fired trades: 5-min exit / GH-6 result |
|---|---|---|---|---|---|---|---|---|
| U0930 | GH-6 (LOSER) | — | 1.61 | 23,272 | −437 % | −59.0 % | 2.04 / 1.50 | |
| | + v5 ≥ 200 bp | 87 | 1.53 | 19,154 | −114 % | −46.5 % | 1.88 / 1.44 | −1.0 / +3.7 % |
| | + v5 ≥ 300 bp | 21 | 1.61 | 22,626 | −130 % | −50.7 % | 2.00 / 1.51 | −0.9 / +2.2 % |
| | **+ v5 ≥ 400 bp** | 9 | **1.62** | **23,412** | **−130 %** | **−52.4 %** | 2.02 / 1.52 | −1.2 / −2.7 % |
| | + v5 ≥ 500 bp | 4 | 1.63 | 23,771 | −251 % | −54.5 % | 2.03 / 1.53 | +2.1 / −10.7 % |
| D0930 | GH-6 (T1530) | — | 1.29 | 11,844 | −328 % | −50.6 % | 1.38 / 1.26 | |
| | + v5 ≥ 400 bp | 8 | 1.29 | 11,960 | −328 % | −47.2 % | 1.37 / 1.27 | +1.1 / −0.4 % |
| U1000 | GH-6 (VWAP) + v5 ≥ 400 bp | 3 | 1.18 | 8,045 | −123 % | −26.5 % | 1.13 / 1.21 | (v5 median 32 bp: rarely fires) |
| D1000 | GH-6 (T1530) + v5 ≥ 200 bp | 7 | 1.20 | 7,799 | −107 % | −34.5 % | 1.22 / 1.20 | +0.5 / −4.1 % |

- **U0930 at ≥ 400 bp is a free tail cut**: 9 trades a year, the sum +0.6 %, PF 1.61 → 1.62, the worst trade −437 → −130 %
  (PGHL and ZJYL both out at 09:35), CVaR 1 % −59 → −52 %. At 200 bp it fires 87 / yr and costs 18 % of the profit (the
  wild opens are good shorts on average, GH-2); 300–500 bp all sit near the same spot.
- **D0930: neutral** (MULN, −328 %, is not a fast open). **The 10:00 variants:** the 10:00–10:05 tape is far calmer
  (median 26–32 bp vs 68–86 bp at the open), so 400 bp almost never fires; D1000 at 200 bp cuts its worst −362 → −107 %
  for +4 % profit, but on 7 trades a year.
- It overlaps GH-9's thin-shares cell (the same two trades); it needs no price / share threshold drawn from two examples,
  and costs nothing. ⚠ The threshold came after seeing PGHL / ZJYL (in-sample); 300–500 bp agreeing is the robustness check.

## GH-11 — the 40-session Yang-Zhang volatility (2026-11-21, user: "both stocks had in common the extreme volatility on the daily charts. What would the 40d Yang Zhang look like?")

`scripts/equity/gaphv_yz40.py` → `data/equity/gaphv/yz40.md`. σ_YZ over D−40 .. D−1 (share-consistent OHLC from
daily_adjusted, P × n; k = 0.34 / (1.34 + 41/39)), daily %. Each variant on its GH-6 exit (+ GH-10's 09:35 rule on U0930).

- **PGHL 13.2 % a day (77th pct of U0930), ZJYL 11.5 % (71st)**; U0930's median is 7.4 %, its top decile 19–97 %. Among
  the U0930 names priced ≥ \$10 they are at the 88th / 85th pct (median 4.5 %): high for an expensive stock, not
  extreme for this population.
- **Daily volatility is a GRADER of the short, the right way round:** U0930 PF by decile 1.09 · 1.25 · 1.50 · 1.47 · 1.53
  · 1.72 · **1.97** · 1.70 · 1.70 · 1.73; D0930 1.04–1.11 in deciles 1–3, 1.43–1.57 in 9–10; U1000 0.87–1.01 in 1–4,
  1.35–1.43 in 9–10. The quiet names (yz40 < ~3–4 %, \$13–47 stocks) do not work as shorts at all. D1000 is the
  exception (flat 1.09–1.35; decile 1 1.35).
- **The tail grows with it:** CVaR 1 % −20 % (decile 1) → −66 % (U0930 decile 10), −15 → −91 % (D0930) — the bigger move
  both ways (as volat30, GH-1).
- ⇒ yz40 does not single out PGHL / ZJYL — high daily volatility is where the short's profit is. What made those two
  different is the COMBINATION (GH-9: few shares at a high price) plus the halt. yz40 is a floor candidate on the low
  side (yz40 < ~3 % ≈ no edge); NOT a vol-scaled size (the standing rule: no vol-scaled sizing in MR books).

### GH-10 → the DISASTER STOP (2026-11-21, user: "We're going to add this as a disaster stop. The worst trades on the short side are just so bad that we need this")

**Ruling: out at 5 minutes after the entry when v5 ≥ 300 bp** (the 300 bp row, not 400: U0930 21 / yr fired, PF 1.61,
sum 22,626 vs 23,272, worst −437 → −130 %, CVaR 1 % −59.0 → −50.7 %). The fill is a ratcheted maker cover (no taker
orders, ever); the research fill = the \$5k VWAP from the 5-minute mark. It applies to every variant (on the 10:00 ones it
almost never fires at 300 bp). yz40 (GH-11): **a sizing feature to keep in mind** (user) — not ruled on.

**The 40-session range** (max high / min low − 1 over D−40 .. D−1, share-consistent): PGHL +165 % (\$8.49 on 10-09 →
\$22.50 on 10-28; 64th pct of U0930, median +104 %; 78th pct among names ≥ \$10, median +54 %), the previous close
\$10.54 at 0.15 of that range; ZJYL +343 % (\$8.03 on 10-24 → \$35.56 on 12-14; 80th pct; 88th among ≥ \$10), the
previous close \$28.01 at 0.73 of the range.

## GH-12 — the volatility disaster stop at ANY point of the trade (2026-11-21, user: "what if we exit at any point in the stock's lifecycle if the 5m volatility reaches this point?")

`scripts/equity/gaphv_volstop.py` → `data/equity/gaphv/volstop.{parquet,md}`. The trailing 5-minute volat (10 × 30 s slots,
GapShort.fs's measure) checked every 30 s from 5 minutes after the entry to 15:30; out at the \$5k VWAP from the
firing second, unless the variant's GH-6 exit came first. any = the volat alone; adverse = only when the window moved
AGAINST the short (its last traded slot vwap > its first). The short, gross.

| variant | stop | fired / yr | PF | sum | worst | CVaR 1 % | CVaR 5 % | PF halves |
|---|---|---|---|---|---|---|---|---|
| U0930 | none | — | 1.61 | 23,272 | −437 % | −59.0 % | −30.2 % | 2.04 / 1.50 |
| | **300 at 5 min (the GH-10 ruling)** | 21 | **1.61** | **22,626** | −130 % | −50.7 % | −28.0 % | 2.00 / 1.51 |
| | 300 any time · any | 80 | 1.53 | 20,035 | −111 % | −45.9 % | −27.4 % | 1.94 / 1.43 |
| | 300 any time · adverse | 60 | 1.55 | 20,984 | −111 % | −46.3 % | −27.6 % | 1.92 / 1.46 |
| | 300 at 5 min + 500 adverse any time | 33 | 1.58 | 21,762 | −111 % | −49.5 % | −28.3 % | 1.92 / 1.49 |
| D0930 | none | — | 1.29 | 11,844 | −328 % | −50.6 % | −26.7 % | 1.38 / 1.26 |
| | 300 at 5 min | 16 | 1.29 | 11,650 | −328 % | −46.8 % | −25.7 % | 1.37 / 1.27 |
| | **300 any time · adverse** | 53 | 1.28 | 11,312 | **−103 %** | **−42.6 %** | −25.1 % | 1.32 / 1.27 |
| U1000 | none | — | 1.18 | 8,162 | −123 % | −26.9 % | −14.6 % | 1.13 / 1.21 |
| | 300 at 5 min | 5 | 1.19 | 8,173 | −77 % | −25.7 % | −14.3 % | 1.14 / 1.21 |
| | **300 any time · adverse** | 24 | 1.18 | 8,007 | **−62 %** | −24.2 % | −14.1 % | 1.14 / 1.20 |
| D1000 | none | — | 1.19 | 7,479 | −362 % | −38.6 % | −20.0 % | 1.22 / 1.17 |
| | 300 at 5 min | 3 | 1.19 | 7,563 | −147 % | −36.2 % | −19.5 % | 1.22 / 1.18 |
| | **300 any time · adverse** | 24 | 1.18 | 7,139 | **−107 %** | −34.3 % | −19.2 % | 1.21 / 1.17 |

(every threshold 200–500 bp, any / adverse: `data/equity/gaphv/volstop.md`.)

- **Adverse beats any** at every threshold and on every variant: a volatility burst in the short's favour (a crash) is a
  winner to keep.
- **Any time, adverse, 300 bp caps the worst trade at −62 to −111 % on all four variants** (vs −77 to −328 % with the
  5-minute check alone: it catches MULN on D0930, −328 → −103 %, and COSM on D1000) and trims CVaR 1 % by 1.5–4 points.
  The price: vs the 5-minute ruling −7 % of the profit on U0930 (PF 1.61 → 1.55), −3 % D0930, −2 % U1000, −6 % D1000.
- **The later firings are insurance, not alpha:** on U0930 the adverse stop's trades exit at −8.6 % on average vs −4.8 %
  had they been held (the spike mean-reverts — why stops "make things worse"); what they buy is the cap on the tail.
- On U0930 the 5-minute check already takes most of the tail: a later stop adds little there unless set higher (500 bp
  adverse after the first 5 min: −4 % of the profit for worst −130 → −111 %).

**GH-12b — both sides vs adverse, at 5 min and any time** (user: "I wouldn't mind seeing the exit on both sides"). The
measure (GH-10 / GH-12 alike): the 1s bars aggregated into GRID-ALIGNED 30 s clock slots (from 09:30:00, boundaries at :00 /
:30), the slot vwap = Σ vwap·vol / Σ vol; the 5-minute window = the last 10 complete slots, evaluated at each slot
boundary; volat = the mean |ln(v_j / v_i)| over successive TRADED slots both inside the window (an empty slot is skipped,
the pair spans it), ≥ 2 traded slots; bp. Not a sliding 300-second window of 1s bars.

| variant | 300 bp at 5 min: both sides / adverse | 300 bp any time: both sides / adverse |
|---|---|---|
| U0930 sum · worst · CVaR 1 % | 22,626 · **−130** · −50.7 / 23,093 · **−251** · −52.7 | 20,035 · −111 · −45.9 / 20,984 · −111 · −46.3 |
| D0930 | 11,650 · −328 · −46.8 / 11,816 · −328 · −47.5 | 10,862 · −103 · −42.5 / 11,312 · −103 · −42.6 |
| U1000 | 8,173 · −77 · −25.7 / 8,158 · −79 · −26.1 | 7,810 · −62 · −24.0 / 8,007 · −62 · −24.2 |
| D1000 | 7,563 · −147 · −36.2 / 7,612 · −147 · −36.4 | 6,825 · −107 · −34.4 / 7,139 · −107 · −34.3 |

- **At 5 minutes, BOTH SIDES is the right one:** ZJYL crashed −19 % in its first 5 minutes (in the short's favour), so the
  adverse check misses it (worst −251 %); the both-sides check takes it out at 09:35. The ruling stands as both sides.
- **Any time, the two give the same tail** (identical worst, CVaR within 0.5 point) and adverse keeps 2–5 % more of the
  profit — the both-sides exits after the first 5 minutes are winners cut short (U0930: −4.4 % at the stop vs −0.5 %
  held; D0930 +0.4 vs +1.8 %).

## GH-13 — the disaster stop: three volatility clocks × three triggers, with the uncapped fill (2026-11-21, user: "I am curious how a FlushFader style window would do")

`scripts/equity/gaphv_volstop2.py` → `data/equity/gaphv/volstop2.{parquet,md}` (every measure × trigger × 200–600 bp). Measures
from the entry on: **clk** (GH-12: 10 grid-aligned 30 s clock slots, simple mean; blind across a pause) · **pb** (FlushFader's
slot clock: 30 PRESENT 1s bars per slot, the simple mean of the last 10 slots' |r|; a pause is one return) · **ew** (the
same slots, FlushFader's bias-corrected EWMA, hl 10 slots). Triggers: **any** (both sides) · **win** (the window moved
against the short) · **uw** (the position underwater vs the entry). **The fill: the \$5k VWAP with NO time cap** (a
shortfall at the close fills at the official close) — after GH-12's ZJYL case (200 shares at the limit-up band). It
changes almost nothing in aggregate (clk · win · 300 on U0930: 20,951 vs 20,984) but ZJYL's 10:14:30 stop now fills at
\$22.99 (the 11:24:54 reopening print) — the short still +21 %.

The rows that matter (sum = Σ % · worst · CVaR 1 %):

| variant | GH-6 only | r5 = the ruling (clk, both sides, 5-min window) | best any-time rows |
|---|---|---|---|
| U0930 | 23,272 · −437 · −59.0 | **22,626 · −130 · −50.7** | r5 + pb · win · 400: 21,532 · −104 · −50.9 · r5 + clk · win · 400: 21,158 · −111 · −48.9 |
| D0930 | 11,844 · −328 · −50.6 | 11,650 · −328 · −46.8 | **ew · win · 300: 11,789 · −109 · −42.9 (PF 1.30)** · pb · win · 300: 11,429 · −103 · −42.6 · clk · win · 300: 11,312 · −103 · −42.6 |
| U1000 | 8,162 · −123 · −26.9 | 8,173 · −77 · −25.7 | ew · win · 300: 8,184 · −77 · −25.0 · clk · win · 300: 8,007 · −62 · −24.2 |
| D1000 | 7,479 · −362 · −38.6 | 7,563 · −147 · −36.2 | **ew · win · 400: 7,933 · −107 · −34.6 (PF 1.21)** · pb · win · 400: 7,917 · −107 · −34.7 |

- **Underwater (uw) is the worst trigger**: it fires after the loss is in (U0930 clk · uw · 300: the stopped trades exit
  −16.8 % vs −12.3 % held) and misses ZJYL (never underwater before its final halt: worst −251 %). The window's own
  direction (win) is the better "adverse".
- **The present-bar clock's ADVERSE versions miss ZJYL** (the 11:24:54 reopen had 6 traded seconds before the final halt —
  the 30-bar slot never completes, the +72 % jump is never seen). ⚠ Corrected in GH-13b: its BOTH-SIDES version catches
  ZJYL at 10:13:37 (+56 %), and PGHL at 09:42:03.
- **On the gap-DOWNS and the 10:00 gap-up, the FlushFader-style EWMA with the window trigger is the best stop**: D0930
  ew · win · 300 keeps 99.5 % of the no-stop profit (PF 1.29 → 1.30) and caps MULN (−328 → −109 %); D1000 ew · win · 400
  ADDS 5 % (7,479 → 7,933, PF 1.21) and caps COSM / WAL (−362 → −107 %). The present-bar clock only counts active
  trading and the EWMA smooths the noise, so it fires less on ordinary chop.
- **On U0930** the ruling already takes most of the tail; a later pb / clk window stop at 400 bp caps the worst at
  −104 / −111 % for −5 / −6 % of the profit — insurance, the user's call.
- ⚠ ~30 cells per variant on one sample: differences of 1–3 % in the sum are noise. The robust readings: win > uw; r5 is
  needed for halts; a later window stop on the gap-downs is nearly free and caps their tails (any of clk / pb / ew).

**GH-13b — ew · any (both sides) on ZJYL and on the book** (user: "Could ew any exited from ZJYL?"). Yes — at every
threshold 200–600 bp, at **10:13:37 @ \$12.74 (the short +56 %)**: the slot completing at the reopen after the 14.5-minute
pause spans it (\$14.48 at 09:58:54 → \$12.28 at 10:13:28: one |r| ≈ 1,600 bp), so the EWMA jumps past any threshold —
on a move in the short's FAVOUR (why "win" never fires), with ~\$1.6M trading that minute (a real fill). PGHL: 09:42:03 @
\$22.04 (−10 %; the ruling 09:35 @ \$22.57, −13 %). On the book (sum · worst · CVaR 1 %):

| variant | r5 (the ruling) | ew · any · 400 alone | ew · any · 600 alone | r5 + ew · any · 400 |
|---|---|---|---|---|
| U0930 | **22,626 · −130 · −50.7** | 21,827 · −130 · −51.6 | 23,460 · −190 (KODK 2020-07-29) · −54.5 | 21,627 · −130 · −49.8 |
| D0930 | 11,650 · −328 · −46.8 | **11,914 · −140 · −44.7** | 12,104 · −328 · −47.9 | 11,532 · −140 · −44.6 |
| U1000 | 8,173 · −77 · −25.7 | 7,900 · −77 · −25.9 | 8,133 · −79 · −26.4 | 7,810 · −77 · −25.6 |
| D1000 | 7,563 · −147 · −36.2 | **7,767 · −107 · −34.6** | 7,435 · −362 · −37.9 | 7,678 · −107 · −34.5 |

- **U0930: r5 is still the best tail-per-profit** — ew · any matches its worst only at 400 bp, for −3.5 % of the profit;
  at 600 bp it keeps more profit but lets KODK through (−190 %). Adding ew to r5 buys ~1 point of CVaR for −4 %.
- **D0930 / D1000: ew (any at 400, or win — GH-13) beats the 5-minute clock check on all three counts** (more profit, a
  smaller worst trade, a smaller CVaR). U1000: no difference.

**GH-13c — the EWMA stop everywhere: 300 / 350 / 400 bp** (user: "I am personally leaning towards exponential for
everything ... these differences are minor and probably noise, and the exponential itself seems very stable"). 350 bp
added to the pass. ew · any (both sides), sum · worst · CVaR 1 %:

| variant | none | r5 (clock ruling) | ew · any · 300 | **ew · any · 350** | ew · any · 400 |
|---|---|---|---|---|---|
| U0930 | 23,272 · −437 · −59.0 | 22,626 · −130 · −50.7 | 19,844 · −95 · −46.3 | **20,776 · −106 · −49.4** | 21,827 · −130 · −51.6 |
| D0930 | 11,844 · −328 · −50.6 | 11,650 · −328 · −46.8 | 10,735 · −109 · −42.7 | **11,598 · −113 · −43.1** | 11,914 · −140 · −44.7 |
| U1000 | 8,162 · −123 · −26.9 | 8,173 · −77 · −25.7 | 7,825 · −77 · −24.8 | **7,968 · −77 · −25.4** | 7,900 · −77 · −25.9 |
| D1000 | 7,479 · −362 · −38.6 | 7,563 · −147 · −36.2 | 7,376 · −160 · −34.0 | **7,655 · −107 · −34.1** | 7,767 · −107 · −34.6 |
| **all four: sum · the worst** | 50,757 · −437 | 50,012 · −328 | 45,780 (−8.5 %) · −160 | **47,997 (−4.0 %) · −113** | 49,408 (−1.2 %) · −140 |

(% vs r5.) **350 bp is the one threshold that holds every variant's worst trade to ≈ −113 % or better** (U0930 −106,
D0930 −113, U1000 −77, D1000 −107) for 4 % of the total profit vs the clock ruling (5.4 % vs no stop); PF 1.56 / 1.29 /
1.18 / 1.20, both halves of every variant ≥ 1.14. 300 costs twice as much for a smaller U0930 tail (−95 %); 400 is
nearly free but lets the D0930 tail back to −140 %. The window trigger (ew · win) does better on the gap-downs (D0930 350:
12,204 · −113) but misses ZJYL on U0930 (−251 %) — both sides is the one rule for all four.

**GH-13d — the EWMA stop's WARM-UP** (2026-11-22, user, after PGHL: "Sure" to a shorter warm-up). `scripts/equity/gaphv_volstop3.py`
→ `data/equity/gaphv/volstop3.{parquet,md}`. The ew · any stop needs W returns before it may fire; GH-13c's is W = 3 (the
4th 30-present-bar slot = the 120th traded second after the entry). **PGHL 2024-11-26 halted at 09:32:44 after 119 traded
seconds** with the EWMA already at 742 / 784 bp (slots ending 09:31:00 / 09:31:30): W = 3 armed only at the 09:42:02
reopen. W = 3 reproduces GH-13c exactly (the control). At 350 bp (sum · worst · CVaR 1 % · PF; fired / yr, of which within
5 min of the entry):

| variant | W = 3 (GH-13c) | W = 2 (the 3rd slot) | W = 1 (the 2nd slot) |
|---|---|---|---|
| U0930 | 20,776 · −106 · −49.4 · 1.56; 57 (36) | 20,459 · −106 · −47.4 · 1.56; 83 (61) | 19,458 · −106 · −44.4 · 1.56; 149 (127) |
| D0930 | 11,598 · −113 · −43.1 · 1.29; 57 (23) | 10,859 · −113 · −42.8 · 1.28; 83 (47) | 9,889 · −113 · −40.7 · 1.26; 154 (117) |
| U1000 | 7,968 · −77 · −25.4 · 1.18; 12 (3) | 7,847 · −77 · −25.2 · 1.18; 16 (5) | 7,778 · −77 · −24.5 · 1.18; 27 (14) |
| D1000 | 7,655 · −107 · −34.1 · 1.20; 11 (1) | 7,545 · −107 · −33.9 · 1.20; 14 (3) | 7,573 · −107 · −33.6 · 1.20; 23 (9) |
| **all four** | **47,998 · −113** | **46,710 (−2.7 %) · −113** | **44,698 (−6.9 %) · −113** |

- **The shorter warm-up costs profit and buys nothing in the backtest's tails**: the worst trade is the same in every
  variant; CVaR 1 % improves 2–5 points on U0930 / D0930. The extra fires are the open's chop: U0930's early W = 2 fires
  exit at −0.6 % where holding gave +3.5 %.
- **PGHL** at 350 bp: W = 3 09:42:03 @ \$22.04 (−10 %) · W = 2 09:31:31 @ \$20.38 (−2 %, 73 s before the first halt) · W = 1
  09:31:01 @ \$19.24 (+4 %). **ZJYL** the other way: W = 3 10:13:37 @ \$12.74 (+56 %) · W = 2 09:48:19 @ \$17.29 (+40 %) ·
  W = 1 09:37:44 @ \$20.75 (+28 %).
- ⚠ The backtest cannot price what W = 2 insures against: its fill takes the \$5k VWAP at the next reopen, so a position
  trapped by a halt BEFORE the stop arms costs only the reopen's price here (PGHL −10 %, filled in an 18 s window). Live,
  a halt into the close or a reopen that gaps up is the risk (PGHL's 09:48 halt ran to the close at 5×).

**GH-13d, the other way — LONGER warm-ups** (user: "What if we ... required at least 5 slots to be filled? What if we went
even higher?"). Same run, W = 4 … 20 (5 … 21 slots). All four at 350 bp, sum · the worst; the worst trades on U0930:

| W (slots) | all four | U0930's three worst |
|---|---|---|
| 2 (3) | 46,710 · −113 % | KODK 2020-07-29 −106 · … |
| **3 (4), GH-13c** | **47,998 · −113 %** | KODK −106 · JLHL 2026-08-05 −95 · PCSA 2025-12-17 −93 |
| 4 (5) | 48,724 (+1.5 %) · −136 % | PCSA −136 · CNST 2019-11-06 −128 · KODK −106 |
| 5 (6) | 48,936 (+2.0 %) · −251 % | **ZJYL −251** · CNST −128 · PHUN 2021-10-22 −125 |
| 7 (8) | 49,217 (+2.5 %) · −437 % | **PGHL −437** · ZJYL −251 · PHUN −219 |
| 10 (11) | 50,359 (+4.9 %) · −437 % | PGHL −437 · ZJYL −251 · PCSA −133 |
| 20 (21) | 50,655 (+5.5 %) · −437 % | PGHL −437 · ZJYL −251 · PCSA −134 (D1000: COSM 2022-12-16 −362 back) |

- **Every slot of warm-up past 4 trades the disasters for chop**: the profit rises steadily (the open's chop no longer
  fires the stop — no early fires at all from W = 10), but the stocks the stop exists for move in the first minutes and
  halt: ZJYL is never caught from W = 5 (−251 %), PGHL from W = 7 (−437 %; W = 5 fired at 09:48:02, 24 s before the
  lock-up at 09:48:26). U0930 carries all of it; D0930 / U1000 / D1000 barely move until W = 10–20.
- **W = 3 (4 slots) is the knee**: the most profit with every variant's worst at ≈ −113 % or better. W = 4 is +1.5 % for
  PCSA / CNST through (−136 / −128 %); W = 2 is −2.7 % for the halt insurance the backtest cannot price (above).

**GH-13e — the stop ARMED FROM A CLOCK TIME** (2026-11-23, user: "whether only activating the stop after 9:40 ET makes
things better"). `scripts/equity/gaphv_volstop4.py` → `data/equity/gaphv/volstop4.{parquet,md}`. GH-13c's ew · any stop (W =
3, 4 slots), computed from the entry as ever, may fire only from the gate. The 10:00 variants cannot fire before 10:00: the
gate moves U0930 / D0930 only. 09:30 reproduces GH-13d W = 3 (the control). At 350 bp (sum · worst · CVaR 1 % · PF halves;
fired / yr):

| gate | U0930 | D0930 | the two | all four |
|---|---|---|---|---|
| 09:30 (now) | 20,776 · −106 · −49.4 · 1.87 / 1.47; 57 | 11,598 · −113 · −43.1 · 1.33 / 1.28; 57 | 32,374 | 47,998 · −113 |
| 09:35 | 22,507 · −128 · −51.7 · 1.93 / 1.51; 30 | 12,026 · −113 · −44.2 · 1.34 / 1.29; 42 | 34,533 (+6.7 %) | 50,157 (+4.5 %) · −128 |
| **09:40** | 22,870 · −128 · −53.4 · 1.96 / 1.50; 20 | 12,013 · −129 · −46.4 · 1.35 / 1.28; 28 | 34,883 (+7.8 %) | 50,506 (+5.2 %) · −129 |
| 09:45 | 23,105 · −128 · −53.9 · 1.95 / 1.52; 15 | 12,187 · −129 · −47.8 · 1.34 / 1.29; 22 | 35,292 (+9.0 %) | 50,915 (+6.1 %) · −129 |
| 10:00 | 23,288 · −437 · −59.6 · 1.99 / 1.51; 8 | 12,222 · −129 · −48.5 · 1.34 / 1.29; 12 | 35,510 (+9.7 %) | 51,133 (+6.5 %) · −437 |

- **The early fires are mostly the open's chop**: U0930's 45 / yr fires before 09:40 end at −1.0 % stopped but +3.6 % held
  to the GH-6 exit (D0930: 38 / yr, +3.0 → +4.1 %). Gating them adds +7.8 % to the two 09:30 variants at 09:40; both
  halves' PF rise.
- **The price is the early disasters**: CNST 2019-11-06 −2 → −128 %, PHUN 2021-10-22 −58 → −125 % (U0930); YELL
  2023-08-01 −30 → −129 %, ENTA 2025-09-29 −7 → −96 % (D0930). The worst trade goes −106 / −113 → −128 / −129 and CVaR 1 %
  4 points worse. PGHL and ZJYL do not change until 09:45 (they fire at 09:42:03 / 10:13:37); 10:00 lets PGHL through
  (−437 %).
- **A gate beats a longer warm-up** (GH-13d): W = 5 bought +2.0 % for ZJYL through (−251 %); the 09:40 gate buys +5.2 % for
  −129 %. ⚠ The trades it costs are the ones that move and halt in the first minutes — what the backtest's reopen fill
  cannot price (GH-13d) — and the gate lengthens exactly that window.

**GH-13f — a TWO-LEVEL threshold** (2026-11-23, user: "Good idea, let's give it a try"). `scripts/equity/gaphv_volstop5.py` →
`data/equity/gaphv/volstop5.{parquet,md}`. Before the gate the stop fires only at E bp; from the gate at 350 (W = 3). The
idea: the open's chop rarely reaches 600–1,000 bp, the disasters might. All four variants (the 10:00 ones at today's stop):

| gate | E | all four | worst | CNST | PHUN | YELL | ENTA | PGHL | ZJYL |
|---|---|---|---|---|---|---|---|---|---|
| 09:30 (now) | — | 47,998 | −113 % | −2 | −58 | −30 | −7 | −10 | +56 |
| 09:35 | 600 | 50,189 (+4.6 %) | −128 % | −128 | −58 | −30 | −96 | −10 | +56 |
| 09:35 | ∞ | 50,157 (+4.5 %) | −128 % | −128 | −58 | −30 | −96 | −10 | +56 |
| 09:40 | 500 | 49,838 (+3.8 %) | −129 % | −128 | −58 | −129 | −96 | −10 | +56 |
| **09:40** | **1000** | **50,581 (+5.4 %)** | −129 % | −128 | −58 | −129 | −96 | −10 | +56 |
| 09:40 | ∞ | 50,507 (+5.2 %) | −129 % | −128 | −125 | −129 | −96 | −10 | +56 |
| 09:45 | 700 | 51,037 (+6.3 %) | −129 % | −128 | −58 | −129 | −96 | −10 | +56 |

- **The early level rescues PHUN only** (any E ≤ 1,000: −125 → −58 %). CNST, YELL and ENTA are not caught even at 500 bp:
  today's stop caught them before the gate at an ORDINARY level (350–500 bp), indistinguishable from the open's chop. The
  early disasters were not extreme-volatility events in their first minutes.
- So the two-level threshold is worth ~+0.1–0.2 % over the plain gate; **the choice is the gate itself**: +4.5–6.3 % of
  the profit for 3 more trades at −96 to −129 % (CNST, YELL, ENTA) in ten years, and a longer window for a halt before the
  stop can act (the risk the backtest's reopen fill does not price, GH-13d).

**GH-13g — a STEPPED schedule** (2026-11-23, user: "Past 9:45 we use the 350 bp stop. Past 9:40 we'll use a higher threshold
and past 9:35 a higher threshold still. It's going to be overfitting to some degree, but all skill is fitting").
`scripts/equity/gaphv_volstop6.py` → `data/equity/gaphv/volstop6.{parquet,md}`. The threshold by the clock: P before 09:35
(∞ or 1,000) · T1 09:35–09:40 · T2 09:40–09:45 (T1 ≥ T2) · 350 from 09:45; 79 schedules; each with the halves 2016–2020 /
2021–2026 and their ranks. All four variants:

| P · T1 · T2 | all four | halves (rank of 79) | worst | CVaR 1 % U0930 / D0930 |
|---|---|---|---|---|
| 350 · 350 · 350 (today) | 47,998 | 14,379 (#79) / 33,619 (#79) | −113 % | −49.4 / −43.1 % |
| 1000 · 700 · 700 (the best sum) | 51,132 (+6.5 %) | 15,459 (#35) / 35,673 (#1) | −129 % | −53.3 / −46.8 % |
| ∞ · 700 · 500 | 51,041 (+6.3 %) | 15,494 (#15) / 35,547 (#16) | −129 % | −53.2 / −46.8 % |
| ∞ · 700 · 450 | 51,001 (+6.3 %) | 15,513 (#5) / 35,487 (#23) | −129 % | −53.0 / −46.9 % |
| ∞ · ∞ · ∞ (GH-13e's 09:45 gate) | 50,916 (+6.1 %) | 15,343 (#73) / 35,573 (#9) | −129 % | −53.9 / −47.8 % |

- **Gating the open is robust; the schedule's numbers are not**: today's stop is LAST (#79) in both halves, every gated
  schedule beats it in both — but the halves' ranks of the 79 correlate −0.07, and NO schedule is in the top 10 of both.
  Between schedules the differences (≤ 0.5 %) are noise; any T1 ≈ 600–700, T2 ≈ 450–700 is the same stop.
- The early disasters are unchanged by any schedule (CNST −128, YELL −129, ENTA −96; PHUN −58 with any finite T1): GH-13f.

**GH-13h — the 10:00 variants skip a stock whose stop fired before 10:00** (user: "the 10 ET variant should only make an
entry if the volatility stop didn't trigger earlier"). `scripts/equity/gaphv_volstop7.py` → `data/equity/gaphv/volstop7.md`.
"Fired" = the stop computed from 09:30 (by the schedule) fired before 10:00 — knowable at 10:00. The trades kept as ever:

| skip if fired by | U1000 sum · PF · CVaR 1 % | skipped / yr · mean | D1000 sum · PF · CVaR 1 % | skipped / yr · mean |
|---|---|---|---|---|
| no filter (today) | 7,968 · 1.18 · −25.4 % | | 7,655 · 1.20 · −34.1 % | |
| today's stop (350 from 09:30) | 6,401 · 1.16 · −23.7 % | 95 · +1.6 % | 5,883 · 1.17 · −31.9 % | 104 · +1.7 % |
| ∞ · 700 · 500 | 7,789 · 1.18 · −24.7 % | 22 · +0.8 % | 7,091 · 1.19 · −33.2 % | 38 · +1.5 % |
| ∞ · ∞ · ∞ | 7,747 · 1.18 · −24.7 % | 21 · +1.1 % | 7,168 · 1.19 · −33.3 % | 36 · +1.4 % |

- **The filter skips PROFITABLE trades**: a stock whose early volatility tripped the stop is, at 10:00, a slightly better
  short than average (+1.6 % / +1.7 % vs the variants' +0.35 % / +0.47 %). The worst trade does not move (−77 / −107 %, the
  skipped ones' worst −44 / −68 %); CVaR 1 % improves 1–2 points for −20 % (today's stop) or −2 / −7 % (a gated schedule) of
  the profit. Not a tail filter.

## GH-14 — the ratchet cover on ZJYL: would the live exit have got out? (2026-11-21, user: "We need to do a fill sim on ZJYL. Would the FlushFader ratchet maker exits have worked to exit the trade with 3s, 5s and 30s moves?")

The private Oms's `scripts/cover_ratchet_sim.py` (the live ratchet exit rule: a buy cover rests at the bid, every step →
max(our price, the bid) + 1 tick, at most the ask − 1 tick, never down, only on a two-sided quote, the clock restarting on a
fill; LAT 0.216 s) against ZJYL's Massive quotes and its bulk-tape prints; fill models opt (any print ≤ our price) and
queue (lit prints below us; at our price after the displayed bid ahead of us); a reopening cross (a print after ≥ 60 s of
silence) at or below our limit fills at the cross price. 100 / 500 / 2,000 shares; the short from \$29.00.

| stop | the cover's path | fill (every step 3 / 5 / 30 s, every size, both models unless noted) | the short |
|---|---|---|---|
| **ew · any · 350 — 10:13:37** | joins the bid in the reopening crash (\$1.07M traded that minute) | **\$12.61, in 0.9–2.1 s**, no step needed | **+56.5 %** |
| r5 (clock, 5 min) — 09:35:00 | the stock was in a LULD pause 09:32:06–09:37:40; the cover rests at the last bid | the 09:37:40 reopening cross, \$22.51 | +22.4 % |
| clk · win — 10:14:30 | pinned at the \$13.43 band, 11,400+ shares bid ahead of us; paused 10:14:33–11:24:54 | opt: 100 sh at \$13.43 (doubtful); queue: nothing before the pause — the SIP kept quoting through it (\$13.43 / 13.44, then locked \$23.49 / 23.50 before the reopen), the ratchet steps on those quotes (15–23 steps) to above the cross → **the 11:24:54 reopening cross at \$23.00** (23,937 shares) | +20.7 % |

- **The step size did not matter on any of the three**: the EWMA stop fills at once (a crash INTO our bid), the other two
  in a reopening cross. A faster step only climbs faster through a pause's quotes.
- **What the cross fills depend on, live** (to confirm, not assumed): the Oms keeps stepping during a LULD pause (it steps on
  any two-sided NBBO — there were quotes); Lightspeed accepts the replaces during a pause; and the resting cover takes part in
  the listing's reopening auction.
- One stock, a favourable one for the EWMA stop (it fired into a crash). ⚠ The 16:00:00.03 \$25.00 print is a stale
  market-centre official-close print (condition 15), not a cross.

## GH-15 — the QUOTES DURING THE HALTS (2026-11-21, user: "what were the quotes like during the halts? We should study that")

The private Oms's `scripts/halt_quotes.py` (Massive v3 quotes with every field, the bulk tape's prints; a halt = a silence
in the RTH prints ≥ 60 s) → `out/halt_quotes_{zjyl,pghl}.md`. ZJYL 2023-12-18: 6 halts (5 LULD-style pauses of 5–70 min,
then 11:25 → the close); PGHL 2024-11-26: 3 (two pauses, then 09:48 → the close).

**One structure in all nine:** the moment the prints stop, every other venue's quote is wiped (a 0.00 / 0 update) and the
NBBO becomes a single **LOCKED quote on Nasdaq (the listing market), 100 × 100, bid = ask**, re-stamped at regular
sub-second marks (…:xx.32 / .34). **It is the auction's indicative price: the reopening print equalled the last locked
quote exactly in every one of the eight reopens** — ZJYL \$22.51, \$18.87, \$16.09, \$12.34, \$23.00; PGHL \$22.50, \$20.23 —
and the 15:50:00 locked quote equalled the official close (ZJYL \$101.87, PGHL \$107.36).

| halt | length | last print | the locked indicative's path | reopen |
|---|---|---|---|---|
| ZJYL 4 (09:58:54 →) | 14.6 min | \$14.48 | \$1.26 → 5.00 → 7.00 → 9.00 → 8.00 → 10.00 → 12.34 | \$12.34 |
| ZJYL 5 (10:14:33 →) | 70.3 min | \$13.43 | 14.10 → 19.20 → 23.85 → **25.92** (10:32–10:43) → 23.15 → 20.91 → 22.00 → 23.00 | \$23.00 |
| ZJYL 6 (11:25:09 → close) | 4.6 h | \$25.30 | blank to 12:30, then \$742 → 487 → 476 → 133 → 120 → 105 → 98.50 → 105 → **101.87** at 15:50 | the close cross \$101.87 |
| PGHL 3 (09:48:26 → close) | 6.2 h | \$20.95 | \$199,999 / 70 / 30 / 50 → 20.96 → 28.00 by 09:52:47; then BLANK for 5¾ h; 15:36–15:41 \$199,999 / 1,999 / 999 / 350 / 200 / 174.75; 15:50:00 **\$107.36** | the close cross \$107.36 |

Reading:
- **During a halt the NBBO is not a market** — no other venue quotes, nothing trades; the "quote" is the listing market's
  indicative price, uncollared (\$199,999, \$1,999 from absurd orders), sometimes blank for hours (PGHL 09:52 → 15:36).
- **It is visible in real time and it IS the reopen price** — a live halt detector (prints stopped + a locked 100 × 100
  listing-venue quote) also sees where the stock will reopen, minutes ahead.
- 🛑 **The live ratchet would sit ONE TICK BELOW the cross.** On a locked quote its step is min(max(ours, bid) + 1 tick,
  ask − 1 tick) = the indicative − 1 tick; a buy limit below the cross price does not fill in the cross. GH-14's ZJYL
  10:14:30 cover filled at the \$23.00 reopen only because the indicative had been to \$25.92 earlier (the ratchet never
  steps down: its limit stayed \$25.91) — luck. On a cross that reopens at its highest indicative it misses, and the
  position rides into the next pause.
- ⇒ For the disaster stop, a halt needs its own rule: join the reopening cross with a limit AT (or a band above) the
  indicative — an auction order with a limit, like the LOO / MOC we already send, not a taker order in continuous trading
  (the user's call). To verify live: the Oms's NBBO in a halt, Lightspeed's replaces during a pause, and the reopening
  auction participation.

### GH-15 → the HALT EXIT (2026-11-21, user: "We need to build in halt exits into the OMS. If the volatility stop has triggered and the stock halts we absolutely have to exit on the next reopen")

**The time between a reopen and the next halt** (the bulk tape, RTH):

| ZJYL window | from → to | length | shares (lit) | \$ | price | the reopening cross |
|---|---|---|---|---|---|---|
| the open | 09:30:01 → 09:32:39 | 158 s | 33,632 (28,122) | \$0.87M | \$29.00 → 23.40 | |
| after halt 1 | 09:37:40.56 → 09:38:11.10 | **30.5 s** | 94,463 (72,232) | \$1.94M | \$22.51 → 20.26 | 4,014 sh @ \$22.51 |
| after halt 2 | 09:48:11.23 → 09:48:31.51 | **20.3 s** | 98,672 (79,679) | \$1.72M | \$18.87 → 16.98 | 15,520 sh @ \$18.87 |
| after halt 3 | 09:58:39.74 → 09:58:54.21 | **14.5 s** | 20,585 (19,692) | \$0.31M | \$16.09 → 14.48 | 6,386 sh @ \$16.09 |
| after halt 4 | 10:13:28.32 → 10:14:33.47 | **65.1 s** | 136,178 (108,966) | \$1.69M | \$12.34 → 13.43 (\$11.20–13.57) | 27,025 sh @ \$12.34 |
| after halt 5 | 11:24:54.32 → 11:25:09.80 | **15.5 s** | 29,738 (27,867) | \$0.69M | \$23.00 → 25.30 | 23,937 sh @ \$23.00 |

PGHL: the open 164 s; after halt 1 **18.3 s** (\$1.60M, \$22.50 → 20.25, the cross 22,313 sh); after halt 2 **65.6 s**
(\$2.99M; the cross 3,818 sh @ \$20.23), then halted to the close.

- **15–65 seconds between a reopen and the next halt** — one to two steps of a 30 s ratchet, a handful of a 3 s one. The
  liquidity is there (\$0.3–1.9M per window), but it moves 10 % in those seconds. **The reopening cross itself is the
  exit**: 4k–27k shares each, at the price the locked indicative quote announced minutes ahead.
- ⇒ The build: a stopped position whose stock halts joins the next reopening cross (a cross order, limited at a band above
  the indicative); if the cross misses, the window after it is worked at the shortest step; repeat at every reopen until flat.

**GH-15b — the ratchet in the windows between halts, the cross MISSED** (user: "If we were stuck and had only 15-60s to exit
... would the ratchet orders have triggered in time?"). The private `scripts/halt_window_sim.py` → `out/halt_window_sim_{zjyl,pghl}.md`:
the live ratchet cover from just after each reopening cross to the next halt's last print, steps 1 / 3 / 5 / 30 s, 100 /
500 / 2,000 shares, opt / queue fills; start = what the live ratchet holds out of the halt (the last indicative − 1 tick)
or a fresh bid; no cross fill.

| window | length | after the cross | the ratchet cover |
|---|---|---|---|
| ZJYL 1 / 3, PGHL 1 / 2 | 14.5–65.6 s | the price FELL into our bid | filled in full (2,000 sh) within 0.2–3.0 s, every step, both models |
| ZJYL 2 | 20.3 s | fell \$18.87 → 16.98 | full in 1.1 s from the held price; a FRESH cover at 30 s steps never fills (stuck at the \$16.10 bid below the market) |
| ZJYL 4 | 65.1 s | \$11.20 – 13.57, two-way | full within 2–14 s at every step |
| **ZJYL 5 — the squeeze into the final halt** | **15.5 s** | **\$23.00 → 21.00 → 25.30**, only 5,401 shares after the cross | **1–3 s steps: 100 sh (opt) / 17 sh (queue); 500 – 2,000 sh: 217 (opt) / 17 (queue); 5 s: 13 sh; 30 s: NOTHING** |

- **The ratchet worked in every window where the stock fell after the reopen — and failed in the one that mattered**: in
  the upward squeeze a passive buy fills only if someone sells into it, and almost nobody did (17 lit shares at our price in
  the queue model). The position would have been trapped into the \$101.87 close.
- ⇒ The maker ratchet cannot be the halt exit's fallback in a squeeze. The reopening cross is the exit (ZJYL's last one:
  23,937 shares at \$23.00, the price its locked indicative had shown for minutes). A cross missed means waiting for the
  next reopen — or a marketable order, which the no-taker rule forbids: the user's decision.

**GH-15c — a LIVE halt detector** (user: "How will we detect halts in the OMS? Crossed quote + no trades in the last
minute?"). The private `scripts/halt_detect_check.py` → `out/halt_detect_check.md`: rules evaluated second by second over
RTH on ZJYL / PGHL and 20 random thin U0930 / U1000 event days (vol60 < 500k shares, 2021+); truth = silences ≥ 60 s with the
NBBO locked / empty ≥ 80 % of them. **Crossed never happens in a halt (0 % of the halt quotes, GH-15) — the signature is
LOCKED (bid = ask, the listing venue's indicative) or EMPTY (0 / 0).**

| rule | the 11 halts found (ZJYL 6, PGHL 3, SBLX 2025-10-14 2): delay after the last print | false-alarm episodes on 22 days |
|---|---|---|
| no print ≥ 10 s | 10 s | 9,536 |
| no print ≥ 30 s | 30 s | 2,474 |
| no print ≥ 60 s | 60 s | 693 |
| **no print ≥ 5 s AND the NBBO locked or empty** | **3–8 s** | **1** |
| … ≥ 3 s / 10 s / 20 s | 3–8 / 10 / 20 s | 2 / 1 / 1 |

- **Prints alone are useless on thin names** (a 60 s silence is routine: 693 false episodes). The locked / empty NBBO is what
  makes it a halt: outside the halts it is locked / empty 0–0.6 % of the time.
- The one "false alarm" (PGHL 09:32:01 → 09:32:44, locked \$21.90 / 21.90) is almost certainly the real start of its first
  halt, split from the 558 s silence by one stray print at 09:32:44.52.
- FlushFader's S40x halt classifier (HaltsToday) cannot serve: it classifies a silence only at the REOPEN and needs an
  active pre-hole tape (5 m range ≥ 4 %, < 2 missing seconds in the prior minute; user: "isn't foolproof").
- ⇒ **The rule: HALTED ⇔ no print for ≥ 5 s AND the last NBBO locked (bid = ask > 0) or empty; cleared by the next print;
  the locked price = the indicative.** The user's design: any exit leg (L2 target 0) on a halted ticker → the reopening-
  auction order (its type to ask the broker on Monday 11-23: MOO / LOO-style during a halt?), no need to know a stop
  fired. To verify live: the Oms's quote feed delivers the locked / wiped NBBO in a halt (Massive WS Q).

## GH-16 — the 10:00 entry: halts and the plunge from 09:30 (2026-11-23, user: "we need to at least avoid entering stocks like ZJYL that are being halted. In ZJYL's case in particular we need to avoid entering stocks that have plunged down too much. Maybe we'll introduce a slope and a z score filter from 9:30 to 10 ET")

`scripts/equity/gaphv_entry10.py` → `data/equity/gaphv/entry10.{parquet,md}`. ZJYL 2023-12-18 missed U1000 only by its gap
(3.5 % < 4 %): −50 % from the open at 10:00, halted (09:58:54 → 10:13:28). Features from the 1s bars BEFORE 10:00 (knowable at
the entry): the longest silence; HALTED AT 10:00 (the silence running into 10:00 ≥ 60 s); the HALTS (silences ≥ 290 s); the
SLOPE (OLS of ln 30 s slot vwap, bp / min); Z (the last slot's ln vwap vs the window's mean, in sd); ret30, volat30. The
trades: GH-6 exit + today's stop from 10:00.

- **An ABSOLUTE plunge is the best short, not the worst**: U1000's steepest-falling 1 % (slope < −69 bp/min) +4.26 % · PF 1.98;
  ret30 < −19 % +2.54 % · PF 1.52 (D1000 alike: +3.15 % / +3.78 %). A slope or ret30 floor would cut the most profitable
  trades.
- **Z — the price STRETCHED to the bottom of its own 30 minutes — is the losing band in both variants and both halves**:

| skip | U1000: n · mean (halves) · Σ after | D1000: n · mean (halves) · Σ after |
|---|---|---|
| z < −2.5 | 154 · −1.24 % (−1.89 / −0.75) · 8,160 (+2.4 %) | 118 · −0.67 % (−0.73 / −0.63) · 7,734 (+1.0 %) |
| **z < −2.35** | 234 · −1.04 % (−1.78 / −0.53) · 8,211 (+3.0 %) | 161 · −0.75 % (−1.18 / −0.48) · 7,776 (+1.6 %) |
| z < −2.0 | 605 · −0.28 % (−1.02 / +0.18) · 8,135 (+2.1 %) | 425 · −0.29 % (−0.31 / −0.28) · 7,779 (+1.6 %) |
| halted at 10:00 | 226 · −0.64 % (−0.90 / −0.37) · 8,113 (+1.8 %) | 161 · +0.98 % (−0.29 / +1.66) · 7,497 (−2.1 %) |
| z < −2.35 or halted at 10:00 | 448 · −1.00 % (−1.55 / −0.55) · 8,416 (+5.6 %) | 318 · +0.13 % · 7,613 (−0.6 %) |

- **The cut-off** (user: "z < −2.0 — let's gate these trades out. What about z < −1.5?"): the band [−2.0, −1.5) is
  PROFITABLE in both variants (U1000 [−2.0, −1.75) +0.76 %, [−1.75, −1.5) +0.73 % with both halves positive; D1000 +0.17 % /
  +1.26 %). z < −1.5 skips 2,010 / 1,389 trades at +0.43 % / +0.51 % and costs −11.0 % / −9.3 % of the profit; z < −2.0
  adds +2.1 % / +1.6 %. ⭐ **Ruling: skip z < −2.0** on both 10:00 variants.
- **Halts are a GAP-UP problem**: U1000 halted at 10:00 after ≥ 2 halts — the ZJYL / PGHL profile (both: halted at 10:00, 3
  halts; z −1.79 / −0.20, so z alone misses them) — 36 trades, −2.98 %, PF 0.66, both halves negative. D1000's halting
  stocks are good shorts (2+ halts: +3.49 % / +2.85 %).
- None of these filters moves the worst trade (U1000 −77 % LIFW, D1000 −107 % XELA: neither plunged nor halted).
- ⚠ The backtest drops a 10:00 trade with no fill to the close (U1000 4, D1000 1 — PGHL 2024-11-26: halted 09:48 → close);
  live it would be an order waiting for the reopen (the Oms's halt freeze: HaltWait).
- ⚠ "Halted at 10:00" here is a 60 s silence (a thin name's quiet minute counts); live, the Oms's haltOf (quote rule + LULD) is
  the real thing.

## GH-17 — the 10:00-eligible stocks shorted at the FIRST NEW SESSION HIGH after 10:00 (2026-11-23, user: "how a system that shorts 10 ET eligible stocks at the session highs would do?")

`scripts/equity/gaphv_newhigh.py` → `data/equity/gaphv/newhigh.{parquet,md}`. The user's choices: one trade per stock-day at the
first 1s bar after 10:00 above the 09:30–10:00 high (the 1s-vwap high; the premarket ignored), to 15:00; the \$5k fill from the
next second; the variant's GH-6 rule at the marks after the entry + the 350 bp stop from the entry.

| book | U1000: n · PF · mean · Σ · worst · PF halves | D1000: same |
|---|---|---|
| the 10:00 entry (today) | 22,814 · 1.18 · +0.35 % · 7,968 · −77 % · 1.14 / 1.20 | 16,267 · 1.20 · +0.47 % · 7,655 · −107 % · 1.22 / 1.19 |
| **the first new high after 10:00** | 10,440 · 1.06 · +0.11 % · 1,134 · −86 % · 0.92 / 1.12 | 6,627 · 1.10 · +0.21 % · 1,392 · −215 % · 1.03 / 1.13 |
| new highs from 10:00–10:30 only | 6,137 · 1.23 · +0.44 % · 2,708 · −86 % | 3,605 · 1.16 · +0.37 % · 1,320 · −102 % |
| (hindsight split) the 10:00 entry on the stock-days that later make a new high | 10,440 · 0.22 · −2.44 % · −25,514 | 6,627 · 0.26 · −3.27 % · −21,683 |
| (hindsight split) … on those that never do | 12,374 · 3.94 · +2.71 % · 33,483 | 9,640 · 4.23 · +3.04 % · 29,339 |

- **Shorting the new high is a much weaker system**: 46 % / 41 % of the stock-days break their 09:30–10:00 high, and a short
  there makes +0.11 % / +0.21 % a trade — a seventh / a fifth of the 10:00 entry's Σ. Only the breakouts of the first half
  hour pay (PF 1.23 / 1.16); from 10:30 on U1000 loses in 9 of 10 half hours. A new high after the first half hour is
  momentum, not exhaustion. D1000 adds COSM 2022-12-16 at −215 %.
- The hindsight split (NOT tradeable — it conditions on the rest of the day) shows where the 10:00 entry's edge lives: the
  stock-days that never take out their first-half-hour high (PF ~4); those that do lose −2.4 % / −3.3 % from 10:00.

## GH-18 — the 10:00 shorts with a STOP AT THE RUNNING SESSION HIGH (2026-11-23, user: "If it has a low or a negative PF1 we could use that justification to put a stop at the session high past 10:30 ET")

The justification (GH-17): the first-new-high shorts entered 10:30–15:00 — the path a 10:00 short holds through such a break —
U1000 4,303 · PF 0.78 (0.69 / 0.83), D1000 3,022 · PF 1.01 (1.00 / 1.02; 0.92 from 11:00). `scripts/equity/gaphv_histop.py` →
`data/equity/gaphv/histop.{parquet,md}`: today's 10:00 book + a cover when a 1s bar from the arming time trades above the
session high so far (the bars before) by more than a buffer; the \$5k fill from the next second; the first exit wins.

| book | U1000: Σ · PF (halves) · worst · CVaR 1 % · fired | D1000: same |
|---|---|---|
| today | 7,968 · 1.18 (1.14 / 1.20) · −77 % · −25.4 % | 7,655 · 1.20 (1.22 / 1.19) · −107 % · −34.1 % |
| armed 10:00 | 7,087 (−11.1 %) · 1.18 · −38 % · −18.2 % · 31 % | 5,954 (−22.2 %) · 1.18 · −54 % · −20.9 % · 42 % |
| **armed 10:30** | 8,061 (+1.2 %) · 1.18 (1.15 / 1.20) · −77 % · −24.2 % · 5 % | 6,606 (−13.7 %) · 1.18 (1.21 / 1.16) · −54 % · −24.4 % · 33 % |
| armed 11:00 | 8,079 (+1.4 %) · 1.18 · −77 % · −24.8 % · 2 % | 7,056 (−7.8 %) · 1.19 · −64 % · −27.0 % · 28 % |
| armed 10:30, buffer 1 % | 7,764 (−2.6 %) · 1.18 · −77 % · −24.9 % · 1 % | 6,588 (−13.9 %) · 1.17 · −65 % · −30.5 % · 4 % |

- **U1000: nearly free and nearly idle** — it fires on 5 % (the VWAP rule has usually exited first): +1.2 %, the covered
  trades −6.57 % against −6.66 % held; the worst (LIFW −77 %) is not touched (no new high after 10:30).
- **D1000: a TAIL stop that costs profit** — a gap-down stock makes a new session high after 10:30 on a third of the days
  (the bounce from a low open), and covering there costs ~0.2 % a covered trade (−5.03 % against −4.84 % held): −13.7 % of the
  profit. It halves the tail: worst −107 → −54 %, CVaR 1 % −34.1 → −24.4 %; XELA −107 → −6 %, CLDX −91 → −2 %, ENTA −68 → −18 %.
- The 1 % buffer is worse in every cell (it fires late, after the break has run). Arming at 10:00 cuts the tail most but
  costs −11 % / −22 %.

## GH-19 — STOP METHODS on the new baseline (2026-11-23, user: "we should test out different stop methods ... Exiting past 10 ET or 10:30 ET if the stock is higher than the 30m high or the 60m high. The 10:30 ET variant that exits if the 30m high hasn't been breached between 10 and 10:30 ET ... is a genuine long momentum setup")

`scripts/equity/gaphv_stops.py` → `data/equity/gaphv/stops.{parquet,md}`. **The baseline** (the user's): each variant's GH-6 rule +
the volatility stop — 09:30 entries off · 700 · 500 · 350 by the clock (GH-13g), 10:00 entries 350 from the entry — + the
10:00 variants only when z > −2 (GH-16). It reconciles: U0930 + D0930 = 35,417 (GH-13g's ∞·700·500), U1000 / D1000 = GH-16's
z < −2.0 rows. Each method adds an exit (the first wins; the \$5k fill). H30 = the 09:30–10:00 high, H1000 = the 10:00–10:30
high (1s vwap): **A** above H30 from 10:00 · **B** above H30 from 10:30 · **C** above the 60m high max(H30, H1000) from 10:30
· **D** as B only when the 10:00 bar did NOT breach H30 (then the 60m high is H30: D = C on those days) · **E** at a mark the
bar just completed has a higher vwap than the bar before (the user's idea) · **F** out at 10:30 when the 10:00 bar breached
H30 · **D+F**. Σ (the worst trade):

| variant | baseline | + A | + B | + C | **+ D** | + E | + F | + D+F |
|---|---|---|---|---|---|---|---|---|
| U0930 | 23,173 (−128) | 20,761 (−104) | 22,718 (−128) | 23,524 (−128) | **23,636 (−128)** | 19,391 | 21,486 | 21,949 |
| D0930 | 12,244 (−129) | 10,746 (−77) | 11,280 (−106) | 11,662 (−106) | **12,289 (−129)** | 8,050 | 10,596 | 10,641 |
| U1000 | 8,135 (−77) | 7,255 (−38) | 8,210 (−77) | 8,241 (−77) | **8,248 (−77)** | 5,133 | 7,842 | 7,954 |
| D1000 | 7,779 (−107) | 6,036 (−54) | 6,251 (−54) | 6,674 (−54) | **7,427 (−107)** | 1,919 | 6,076 | 5,724 (−54) |
| all four | 51,332 | 44,798 (−12.7 %) | 48,459 (−5.6 %) | 50,101 (−2.4 %) | **51,599 (+0.5 %)** | 34,492 (−32.8 %) | 46,001 (−10.4 %) | 46,268 (−9.9 %) |

- **The 10:00 bar's breach of H30 splits every book** (known at 10:30): breached 23–28 % of the stock-days, baseline PF
  0.14 / 0.18 / 0.27 / 0.48 (U0930 / D0930 / U1000 / D1000); not breached 3.89 / 2.50 / 2.00 / 1.60. But the breached days'
  loss is mostly in BEFORE 10:30: covering them at 10:30 (F) is worse than holding (U0930's covered −7.55 % vs −6.92 % held).
- **D (the user's) is the only method that adds**: +2.0 % U0930, +0.4 % D0930, +1.4 % U1000, −4.5 % D1000; PF up in both
  halves on three; CVaR 1 % better (D0930 −46.8 → −41.6 %, D1000 −33.2 → −29.0 %); no worst trade moves. On the not-breached
  days a first break of H30 after 10:30 is the momentum GH-17 measured (the shorts at it: PF 0.78 on U1000).
- **A is the tail cutter** (worst −104 / −77 / −38 / −54 %) at −12.7 % of the profit; C sits between (U-variants +1.3–1.5 %,
  D-variants −4.8 / −14.2 %).
- **E (a bar's vwap above the previous bar's) fires on 46–99 % of the trades and costs a third of the profit** — a rising bar
  is ordinary noise in a fading stock. Rejected.
- The halt proxy on the new baseline: U1000 +2.1 %, D1000 −1.8 % (unvalidated, GH-16).

## GH-20 — the break of the 10 ET high after 10:30, from the LONG side (2026-11-23, user: "Let's consider this from the long side ... look for the first break above the 10 ET high past the 10:30 ET period and look back whether that level was also breached during 10-10:30 ET")

`scripts/equity/gaphv_break30.py` → `data/equity/gaphv/break30.{parquet,md}`. The universe: the 10:00-eligible stock-days, kept
when z > −2 and the 09:30 volatility stop (off · 700 · 500 · 350) has not fired before 10:00 (U1000 21,990, D1000 15,474).
H30 = the 10 ET high (the 09:30–10:00 1s-vwap high). Groups: **fresh** (not above H30 during 10:00–10:30, first crossing
after 10:30) · **re-break** (above it during 10:00–10:30, back below, crossing again after 10:30) · **still above** (above it
during 10:00–10:30 and still at 10:30: entry 10:30) · never. The trade: LONG from the \$5k VWAP after the entry, out at
15:30, ± the 350 bp stop from the entry. No VWAP rule.

| group | U1000: share · n · PF (+ stop) · mean · PF halves | D1000: same |
|---|---|---|
| fresh | 19 % · 4,176 · 1.12 (1.15) · +0.27 % · 1.21 / 1.08 | 19 % · 2,895 · 0.97 (0.97) · −0.05 % · 1.01 / 0.95 |
| re-break | 9 % · 2,047 · 1.09 (1.09) · +0.24 % · 1.20 / 1.05 | 8 % · 1,194 · 1.04 (1.05) · +0.07 % · 1.12 / 1.01 |
| still above | 14 % · 3,012 · 1.00 (0.99) · +0.00 % · 1.07 / 0.97 | 11 % · 1,751 · **0.73** (0.74) · −0.70 % · 0.76 / 0.72 |
| never | 58 % | 62 % |

- **On the gap-ups a fresh break after 10:30 is mild momentum**: the long makes +0.27 % (+0.33 % with the stop), PF 1.12–1.15,
  both halves > 1; a re-break about the same (1.09); a break still in force at 10:30 nothing (1.00).
- **On the gap-downs none is momentum**: fresh 0.97, re-break 1.04 — and a break still in force at 10:30 FADES (the long
  −0.70 %, PF 0.73, both halves): a short held there makes +0.70 %.
- For the shorts' stops this is the forward path a short holds through each break: on U1000 a fresh break costs a held
  short ~0.3 % (GH-19's D: +1.4 %), on D1000 nothing (D −4.5 %), and the still-above days should NOT be stopped (A / C cost
  D1000 14–22 %).

## GH-21 — when the "still above the 10 ET high" short plays out, and when being above H30 turns neutral (2026-11-23, user: "For gap downs, maybe the stop simply needs to be a bit further out in time ... how long does it take for it to play out. Maybe if the stock is still above the 30m high by 11 ET or 11:30 ET the expectancy becomes neutral and that is the point to stop out?")

`scripts/equity/gaphv_still_above.py` → `data/equity/gaphv/still_above.md` (no tape pass: the marks' prices and \$5k fills, H30
from GH-20). GH-20's eligible universe; forward SHORT returns, no stop, no exit rule.

**The still-above group's short from 10:30** (mean to each mark): D1000 (1,751) +0.12 % 11:00 · +0.29 % 11:30 · +0.37 % 12:00 ·
+0.51 % 13:30 · +0.70 % 15:30 (PF 1.37) — it plays out steadily all day (≈ half by 11:30–12:00). U1000 (3,012) +0.28 % 11:00 ·
+0.38 % 11:30 · then decays to −0.01 % by 15:00: an hour's fade, then nothing.

**Above H30 at a mark → the short from that mark to 15:30** (mean · PF · halves):

| mark | D1000 above H30 | D1000 not above | U1000 above H30 | U1000 not above |
|---|---|---|---|---|
| 10:30 | +0.70 % · 1.37 · +0.50 / +0.82 | +0.35 % · 1.17 | −0.01 % · 1.00 · −0.19 / +0.10 | +0.10 % · 1.04 |
| 11:00 | +0.59 % · 1.34 · +0.34 / +0.74 | +0.33 % · 1.18 | **−0.31 % · 0.90 · −0.32 / −0.31** | +0.11 % · 1.05 |
| 11:30 | +0.57 % · 1.35 · +0.27 / +0.75 | +0.25 % · 1.15 | −0.27 % · 0.90 · −0.29 / −0.26 | +0.08 % · 1.04 |
| 12:00 | +0.31 % · 1.20 | +0.24 % · 1.16 | −0.18 % · 0.92 | +0.10 % · 1.06 |
| 13:00 | +0.26 % · 1.21 | +0.18 % · 1.14 | −0.10 % · 0.95 | +0.10 % · 1.07 |
| 13:30 | +0.13 % · 1.12 · −0.01 / +0.22 | +0.15 % · 1.14 | −0.17 % · 0.91 | +0.08 % · 1.07 |
| 14:30 | +0.00 % · 1.00 · −0.11 / +0.07 | +0.11 % · 1.15 | −0.13 % · 0.90 | +0.05 % · 1.06 |

- **Gap-DOWNS: above the 10 ET high is the short's FRIEND until ~13:00** (a bounce into resistance that fades: better than
  the rest at every mark to 13:00), and only neutral after ~14:00 — never negative. There is no point at which a stop above
  H30 pays: the user's "neutral by 11 / 11:30" does not happen on D1000; the neutral point is ~14:00.
- **Gap-UPS: above the 10 ET high from 11:00 on is a losing short** (−0.31 % at 11:00, PF 0.90, both halves; negative at every
  mark to 14:30), neutral at 10:30. ⇒ a mark-based stop — at 11:00 or any later mark, cover when above H30 — fits U1000.

## GH-22 — the stop's REFERENCE (the 30m high vs the 30m VWAP) and TRIGGER (1s break vs the mark's last price vs the 30m bar's VWAP) (2026-11-23, user: "whether using the 30m VWAP price as the reference instead of the 30m high might work better? Also, instead of using 1s breaks as the triggers, what if we used the 30m bar VWAP prices as the triggers instead?")

`scripts/equity/gaphv_refs.py` → `data/equity/gaphv/refs.{parquet,md}`. H30 = the 09:30–10:00 high; V30 = the 09:30–10:00 bar's
VWAP. Triggers: BRK (a 1s break), LAST (the last price at a half-hour mark), BAR (the VWAP of the 30-minute bar ending at the
mark). Armed from 10:30 or 11:00. THE BOOK: GH-20's eligible universe (z > −2, the 09:30 stepped stop not fired before 10:00);
the 10:00 short held to 15:30 with the 350 bp stop — NO VWAP rule (user: "forget the VWAP rule") — plus one cover.

| U1000 book | Σ | PF (halves) | worst | CVaR 1 % | fired |
|---|---|---|---|---|---|
| baseline (to 15:30 + the stop) | 6,014 | 1.10 (1.06 / 1.11) | −249 % | −54.5 % | |
| (for reference: GH-19's baseline WITH the GH-6 VWAP rule, z > −2) | 8,135 | 1.19 (1.17 / 1.21) | −77 % | −25.3 % | |
| H30 · BRK · from 10:30 | 7,703 (+28 %) | 1.15 | −77 % | −24.4 % | 43 % |
| H30 · BRK · from 11:00 | 8,591 (+43 %) | 1.16 | −111 % | −28.6 % | 40 % |
| H30 · LAST / BAR · from 11:00 | 7,658 / 7,342 | 1.14 / 1.13 | −111 % | −31.5 / −32.5 % | 33 % |
| V30 · BRK · from 10:30 | 7,058 (+17 %) | 1.19 | −77 % | −21.9 % | 73 % |
| **V30 · LAST · from 10:30** | 8,378 (+39 %) | 1.20 (1.17 / 1.22) | −77 % | −23.9 % | 65 % |
| V30 · BAR · from 10:30 | 7,969 (+33 %) | 1.19 | −77 % | −24.3 % | 66 % |
| **V30 · BAR · from 11:00** | 9,108 (+51 %) | 1.20 (1.17 / 1.21) | −111 % | −28.5 % | 62 % |
| GH-19 D | 7,352 (+22 %) | 1.13 | −249 % | −44.5 % | 20 % |

- **Without the VWAP rule U1000 needs a replacement**: held to 15:30 it is PF 1.10, worst −249 %, CVaR −54.5 % (the GH-6 VWAP
  rule — out when the last half hour was mostly above the SESSION VWAP — had been doing that job). Every level stop helps.
- **The 30m VWAP is the better reference on the gap-ups**: above V30 at a mark the forward short loses in both halves from
  10:30 (−0.14 to −0.24 %, PF 0.90–0.95, 44 % of the trades); V30 · LAST from 10:30 matches the VWAP-rule book (8,378 · 1.20 ·
  −77 % vs 8,135 · 1.19 · −77 %), V30 · BAR from 11:00 makes the most (9,108) for a worse tail (−111 %).
- **The trigger depends on the level**: on V30 a mark (LAST / BAR) beats a 1s break (the price crosses its 30m VWAP all the
  time: BRK fires on 73 % and covers early); on H30 a 1s break beats a mark (a break of the high is a real event).
- **D1000: no stop of either kind helps** — every row costs 17–48 % (baseline 7,280 · 1.20 · −107 %; GH-19's D −2.6 %). Above
  the 30m VWAP or high, a gap-down short keeps its edge (Part 1: +0.30 to +0.70 % at 10:30–11:00) — GH-21's finding.
- ⚠ The eligibility filter "the 09:30 stop not fired before 10:00" removes 227 / 380 stock-days that GH-13h found PROFITABLE
  (D1000's baseline here 7,280 vs 7,779 with the z filter alone).
- **The stop's EWMA from 09:30 instead of restarted at 10:00** (user: "I'd like it if we used the same EWMA of volatility from
  9:30 throughout instead of restarting it at 10 ET"; `--ew0930` → `data/equity/gaphv/refs_ew0930.md`; the universe already
  excludes a 09:30 stop fired before 10:00, so the one EWMA's first firing is the cover). It hardly matters: U1000 baseline
  6,048 vs 6,014, V30 · LAST from 10:30 8,411 vs 8,378, V30 · BAR from 11:00 9,059 vs 9,108 (worst −84 / −119 % vs −77 / −111 %);
  D1000 baseline 7,419 vs 7,280 (+1.9 %), every row within ±2 %. ⭐ Ruling: ONE EWMA per ticker from 09:30 for every variant.

## GH-23 — D1000: a stop above the MAX of the first half-hour bars' VWAPs (2026-11-23, user: "Let's focus on D1000 for now. What if we used the max of 9:30 ET and 10 ET bars' VWAPs as the reference? Or even added 10:30 ET to that? Does absolutely no stop at least turn pf1 neutral")

⭐ User ruling first: **U1000's default stop = V30 · the 30m bar's VWAP from 11:00** (GH-22; to be retested as features are added).
`scripts/equity/gaphv_d1000.py` → `data/equity/gaphv/d1000.{parquet,md}`. M2 = max(the 09:30 and 10:00 bars' VWAPs; known 10:30),
M3 = with the 10:30 bar (known 11:00); triggers BRK / LAST / BAR (GH-22); armed 10:30 / 11:00 / 12:00 / 13:00. The book: GH-20's
eligible D1000 (15,474), the 10:00 short to 15:30 + the one volatility-stop EWMA from 09:30.

| D1000 book | Σ | PF (halves) | worst | CVaR 1 % | fired |
|---|---|---|---|---|---|
| baseline (no level stop) | 7,419 | 1.21 (1.21 / 1.21) | −107 % | −32.4 % | |
| M2 · BRK · from 10:30 | 4,309 (−41.9 %) | 1.18 | −48 % | −17.7 % | 74 % |
| M3 · BAR · from 11:00 | 6,119 (−17.5 %) | 1.19 | −60 % | −26.0 % | 48 % |
| M2 · BRK · from 12:00 | 6,713 (−9.5 %) | 1.22 (1.21 / 1.22) | −80 % | −24.9 % | 59 % |
| **M2 · BRK · from 13:00** | 7,266 (−2.1 %) | **1.22 (1.22 / 1.23)** | **−63 %** | −27.8 % | 54 % |
| M3 · BRK · from 13:00 | 7,235 (−2.5 %) | 1.22 (1.21 / 1.22) | −63 % | −28.1 % | 50 % |
| M2 · LAST / BAR · from 13:00 | 7,023 / 7,008 (−5 %) | 1.21 | −63 % | −28 % | 47 % |

- **No level stop adds profit on D1000** — but late ones are neutral: armed at 13:00, a 1s break of M2 (or M3) costs −2 % of Σ,
  keeps / lifts the PF in both halves (1.22 / 1.23 vs 1.21 / 1.21) and cuts the worst −107 → −63 %, CVaR 1 % −32.4 → −27.8 %.
  Armed earlier every variant costs 10–42 %.
- The forward view agrees: above M2 at a mark the gap-down short still earns +0.42 % (10:30) → +0.12 % (12:00) to 15:30, and
  is neutral from 12:30 (+0.04 / +0.08 / +0.00 %); above M3 alike. The bounce above the first bars' VWAP is the short's friend
  until about noon.
- The break (BRK) beats the mark triggers here (unlike V30 on U1000, GH-22): by 13:00 a crossing of the morning's VWAP max is
  a real event.
- **The mark triggers around noon** (user: "What about M2 last mark/bar from 12 to 13 ET?"): from 12:00 −11.7 / −12.1 %
  (LAST / BAR), from 13:00 −5.3 / −5.5 %; checked ONLY at the marks 12:00 / 12:30 / 13:00 −9.8 / −9.4 %, only 12:30 / 13:00
  −3.5 / −4.2 % (PF 1.21, worst −66 %). The 12:00 mark is the expensive one (above M2 the short still earns +0.12 % from
  there); none beats the 13:00 break (−2.1 %, PF 1.22, worst −63 %).

**GH-23b — the 13:00 triggers YEAR BY YEAR** (user: "Does it perform better than `bar VWAP, from 13:00` and `last price, from
13:00` for all the years?"; `data/equity/gaphv/d1000_years.md`): **no.** The 1s break beats the last price in 5 of 11 years and
the bar VWAP in 5 of 11; its whole lead (+242 / +258 Σ) is 2021 (+201 / +198) — without 2021 +41 / +60, noise. Against NO stop
it wins in 3 of 11 years (2019, 2021, 2023) and costs in 8; but it shrinks the year's worst trade in 10 of 11 (2017 −97 → −29,
2020 −91 → −58, 2023 −107 → −63; 2026 the exception −46 → −54). ⇒ The three 13:00 triggers are indistinguishable; the stop is
tail insurance that costs ~2 % — consistently a smaller worst trade, inconsistently the sum.

**GH-23c — why 2021** (user: "Why was its lead so big in 2021?"): SPEED in fast afternoon squeezes. The 1s break covers at the
crossing, the mark triggers at the next half hour: RFL 2021-10-28 crossed M2 at 13:25:51 (break −0.5 %), by the 14:00 mark it had
run (−30.2 %); IMTE 2021-03-22 spiked above it between marks and was back below at each (the mark trigger never fired: −29.1 %
vs −4.8 %); PRPO, TRKA, OLB, BTBT (the January crypto run), AMC / KOSS / EXPR on the 2021-06-03 meme day. The lead is positive
in 10 of 2021's 12 months (the top 10 trades +147 of +201): the retail-mania regime had far more fast afternoon squeezes in
gap-down small caps. In calm years the break's speed buys nothing and its sensitivity to brief pokes costs a little. ⭐ **User
ruling 2026-11-23: D1000's default stop = the 1s break of M2 (max of the 09:30 and 10:00 bars' VWAPs) from 13:00** — the trigger
that works in the bad regime, as tail insurance (~2 % of the profit).

## GH-24 — level stops for the 09:30 variants (2026-11-23, user: "Let's move on to researching the stops for these variants next. Maybe the same stops we have now will work well on them")

`scripts/equity/gaphv_stops0930.py` → `data/equity/gaphv/stops0930.{parquet,md}`; the years `stops0930_years.md`. Every U0930 /
D0930 trade (the open), the ONE volatility-stop EWMA from 09:30 (off · 700 · 500 · 350); held to 15:30 or with the GH-6 rule;
the GH-22 / GH-23 grid of level stops (H30 / V30 / M2 × BRK / LAST / BAR × the arming). The baselines reconcile with GH-19.

| U0930 book | Σ | PF (halves) | worst | CVaR 1 % |
|---|---|---|---|---|
| held to 15:30 | 22,130 | 1.47 (1.65 / 1.42) | −265 % | −84.4 % |
| the GH-6 rule (LOSER) | 23,173 | 1.61 (1.97 / 1.52) | −128 % | −53.2 % |
| **held + V30 · BAR from 11:00 (U1000's default)** | **23,637** | **1.62 (1.98 / 1.53)** | −128 % | −53.4 % |
| held + H30 · BRK from 11:00 | 23,643 | 1.57 (1.90 / 1.49) | −128 % | −54.7 % |
| held + M2 · BRK from 13:00 (D1000's default) | 22,412 | 1.52 | −207 % | −71.3 % |
| LOSER + any level stop | 22,248 … 23,326 (−4.0 … +0.7 %) | 1.58–1.64 | −128 % | |

| D0930 book (its GH-6 rule = 15:30) | Σ | PF (halves) | worst | CVaR 1 % |
|---|---|---|---|---|
| no level stop | 12,244 | 1.30 (1.35 / 1.29) | −129 % | −46.8 % |
| **M2 · BRK from 13:00 (D1000's default)** | 11,563 (−5.6 %) | 1.30 (1.35 / 1.29) | −113 % | −41.1 % |
| H30 · BRK from 10:30 | 11,280 (−7.9 %) | 1.30 (1.38 / 1.28) | −106 % | −33.5 % |
| V30 · BAR from 11:00 (U1000's default) | 9,426 (−23.0 %) | 1.26 | −113 % | −36.1 % |

- **U0930: U1000's default does the LOSER rule's job** — held + V30 · BAR from 11:00 = 23,637 · PF 1.62 · −128 % vs LOSER's 23,173
  · 1.61 · −128 % (the worst trade identical in every year: the volatility stop sets the tail). Year by year it is ahead in 5
  of 11 (its +463 is 2021 + 2023): equivalent, not better. On top of LOSER no level stop adds (−4.0 … +0.7 %).
- **D0930: like D1000, no level stop adds**; the D1000 default costs more here (−5.6 %: ahead in 4 of 11 years, 2024–2025
  −265 / −312) for the same insurance (the year's worst smaller in 8 of 11; 2023 −129 → −68 %, 2020 −103 → −66 %). The gap-ups'
  VWAP stop does not travel to the gap-downs (−23 %): above the 30m VWAP a gap-down short keeps its edge (GH-21 / GH-22).

⭐ **User rulings 2026-11-23 — ONE RULE PER SIDE:** U0930 switches from LOSER to the gap-up default (held to 15:30 + the 30m bar
VWAP above V30 at a mark from 11:00); D0930 takes the gap-down default (the 1s break of M2 from 13:00), paying the −5.6 % as
insurance. **The four variants' exits now:**

| | U0930 | U1000 | D0930 | D1000 |
|---|---|---|---|---|
| entry | the open | 10:00, z > −2 | the open | 10:00, z > −2 |
| volatility stop | one EWMA from 09:30: off · 700 · 500 · 350 from 09:45 | same | same | same |
| level stop | the 30m bar VWAP > V30 at a mark from 11:00 | same | the 1s break of M2 from 13:00 | same |
| otherwise | out at 15:30 | same | same | same |

(V30 = the 09:30–10:00 bar's VWAP; M2 = max of the 09:30 and 10:00 bars' VWAPs.) Open: the "09:30 stop not fired before 10:00"
eligibility of the 10:00 variants (GH-13h: it drops profitable trades) and the halt filter's validation (GH-16).

⭐ **User ruling 2026-11-23: KEEP the "09:30 volatility stop not fired before 10:00" eligibility on the 10:00 variants** ("Without it
we have no way of avoiding the worst of the losses ... ZJYL ... spiked to 400% after hours. An event like that could lead to a
complete account wipeout"), despite GH-13h's cost (the skipped trades were profitable on average). Which disaster catches which
day: PGHL 2024-11-26's 09:30 stop fired at 09:42:03 → no 10:00 entry; ZJYL 2023-12-18's fired only at 10:13:37 — ZJYL at 10:00 is
caught by the HALT filter (halted 09:58:54 → 10:13:28), not by this rule. Both filters stay.

## GH-25 — FlushFader's S40x halt detector on ZJYL and PGHL (2026-11-23, user: "I bet there would be all kinds of stock halts without sufficient activity to meet the last condition ... maybe it could be worth raising that to 20 or 30. We should test whether the halt detector as stated in FlushFader could detect the ZJYL halts")

The GH-16 halt proxy was cruder: a silence ≥ 60 s running into 10:00, nothing else. The S40x detector (user design 2026-08-01,
`TradingEdge.FlushFader/Intraday.fs`): a tradeless run ≥ 58 s whose pre-hole range ln(max/min) over the last 300 PRESENT 1s
bars ≥ 4 % and whose pre-hole ADJUSTED gap60 < G — gap60 = the missing seconds of the 60 s wall-clock window (60 − the present
bars), minus those inside earlier classified halts (back-to-back halts classify by recursion). FlushFader's G = 4.
`scripts/equity/gaphv_haltdet.py` → `data/equity/gaphv/haltdet.md`:

| day | G = 4 | G = 20 | G = 30 | other runs ≥ 58 s classified |
|---|---|---|---|---|
| ZJYL 2023-12-18 (6 halts; 172 present bars all day) | 0 of 6 | 2 of 6 | **6 of 6** | none |
| PGHL 2024-11-26 (3 halts) | 2 of 3 | **3 of 3** | **3 of 3** | none |

- **G = 4 is an active-stock detector**: ZJYL traded so thinly before its first halt (27 of the minute's 60 seconds empty) that no
  halt classifies — and without the first, the recursion never discounts the next ones (raw gap60 35 / 42 / 50). At G = 30 the
  first classifies, and the recursion then brings the chained halts' adjusted gap60 down to 3–7.
- PGHL's first halt starts at 09:32:01 in the bars (the quotes' last print 09:32:44 is a cond-32 late report, GH-15c) — it is
  the real first halt, not a false one.
- ⚠ Two days of truth, both halters: G = 30's false-alarm rate on thin stocks that are NOT halted (a 58 s silence after a 4 %
  move) is the open question — the quote validation over the 10:00 universe.

## GH-26 — the 10:00 halt filter: the S40x detector vs the bare proxy, checked against the QUOTES (2026-11-23, user: "Yes")

`scripts/equity/gaphv_halt10.py` → `data/equity/gaphv/halt10.{parquet,md}` + `halt10_quotes.parquet` (383 Massive REST calls: the
last NBBO before 10:00 for every stock-day any flag marks; 0 failed). "Really halted" = that quote locked / crossed / one-sided /
empty, with no print for ≥ 58 s — the Oms's rule. S40x at 10:00 = GH-25's detector on the run in progress. The book: the 10:00
defaults (U1000: to 15:30 + the 30m bar VWAP > V30 from 11:00; D1000: + the M2 1s break from 13:00; the one EWMA stop), the
universe z > −2 and the 09:30 stop not fired before 10:00.

| flag | U1000: flagged · really halted · flagged mean · skip → Σ | D1000: same |
|---|---|---|
| bare (GH-16) | 178 · 27 (15 %) · −1.11 % · +2.2 % | 107 · 25 (23 %) · +1.05 % · −1.6 % |
| S40x G = 4 | 35 · 25 (71 %) · −2.98 % · +1.2 % | 17 · 15 (88 %) · +3.04 % · −0.7 % |
| S40x G = 20 | 41 · 27 (66 %) · −3.59 % · +1.6 % | 28 · 22 (79 %) · +3.08 % · −1.2 % |
| **S40x G = 30** | 41 · 27 (66 %) · −3.59 % · +1.6 % | 30 · 24 (80 %) · +3.34 % · −1.4 % |

- **The bare proxy is mostly NOT halts**: 15 % / 23 % of its flags are halted in the quotes; S40x G = 30 is 66 % / 80 % and finds
  every real halt the bare proxy finds (27 / 24 of 27 / 25). G = 30 ≥ G = 20 ≥ G = 4 in halts found.
- **The real 10:00 halts are not bad trades in the backtest**: U1000 27 · +0.53 % · PF 1.10 (halves +4.13 / +0.24 %), D1000 25 ·
  +3.38 % · PF 1.64. GH-16's "halted at 10:00 loses on U1000" was the THIN stocks: the bare proxy's non-halted U1000 flags (151)
  −1.41 %, PF 0.54 — but halves −2.30 / +0.02 %: a 2016–2020 effect.
- The filter stays as the user's wipeout protection (ZJYL is the case the backtest's sample lacks); with S40x G = 30 it costs
  +1.6 % / −1.4 % — free. Live it is the Oms's quote rule (haltOf), which S40x G = 30 approximates in the backtest.

## GH-27 — the opening shorts WITHOUT their floors: gap × premarket rvol (2026-12-24, user: "the premarket rvol >= 0.5 is actually quite high as a qualifier. But the 2% gap floor is quite low … What we're looking at here is the quintessential stocks-in-play book. Its defining feature is the high relative volume.")

`scripts/equity/gaphv_open_grid.py` → `data/equity/gaphv/open_grid.md` (+ `open_pop.parquet`): every census gap (|gap| ≥ 2 %,
open ≥ \$1, full session, dv60_med ≥ \$500k; gaphv_events.py's rvol = premarket shares 04:00–09:29:59 / the 60-session median
volume), short the official open → the close, gross, 2016-08 … 2026-09-04 (the DEVELOPMENT window; 09-05 … 12-23 held out).

- **rvol is the lever, the gap floor is not.** Gap UP, PF by rvol band (rows 3–5 % / 5–10 % / 10–20 %): < 0.5 ≈ 1.0–1.2 ·
  0.5–1 1.21–1.32 · 1–2 1.37–1.39 · 2–5 1.26–1.73 · ≥ 5 1.83–2.05. Gap DOWN: < 0.25 ≈ 0.8–1.1 · 0.5–1 1.15–1.41 · 1–2
  1.21–1.55 · 2–5 1.34–1.78.
- **Rules** (trades/yr · mean · PF · 2016–20 / 2021–26):

  | rule | gap ≥ 2 % | gap ≥ 3 % | gap ≥ 5 % |
  |---|---|---|---|
  | UP, rvol ≥ 0.5 (now) | 1,173 · +1.75 · 1.42 · 1.61 / 1.37 | | |
  | UP, rvol ≥ 1 | 768 · +2.27 · 1.50 · 1.78 / 1.44 | 732 · 1.51 | 666 · 1.51 |
  | UP, rvol ≥ 2 | 503 · +2.76 · 1.57 · 1.78 / 1.52 | 486 · 1.58 | 454 · 1.57 |
  | UP, rvol ≥ 5 | 284 · +3.58 · 1.66 · 2.03 / 1.60 | 279 · 1.67 | 267 · 1.66 |
  | DOWN, rvol ≥ 0.25 (now) | 1,309 · +0.87 · 1.27 · 1.37 / 1.24 | | |
  | DOWN, rvol ≥ 0.5 | 723 · +1.13 · 1.32 · 1.41 / 1.30 | 657 · 1.33 | 543 · 1.34 |
  | DOWN, rvol ≥ 1 | 383 · +1.40 · 1.37 · 1.49 / 1.33 | 350 · 1.37 | 296 · 1.37 |

  The gap floor changes nothing (the high-rvol names gap big anyway). Gap UP rises with rvol all the way (PF 1.42 → 1.66);
  gap DOWN plateaus from rvol ≥ 1 (1.37).
- Corners: a 20 %+ gap-up at MID rvol (0.1–1) LOSES (PF 0.61–0.95: a momentum continuation); at rvol < 0.05 it fades
  (2.12 / 1.86 — the v4 gap-up short's corner, GF-107). Low-rvol gap-downs of 2–5 % lose as shorts (0.84–0.98: the v4 long's
  side). Every cell's PF is lower in 2021–26 than in 2016–20.

## GH-28 — the GH-2 premarket features INSIDE the rvol bands, and their correlations (2026-12-24, user: "test the GH-2 features within rvol bands. In particular we need to test for their correlations")

`scripts/equity/gaphv_open_features.py` → `data/equity/gaphv/open_features.md`: U0930 (11,690 trades, PF 1.43) and D0930 (13,029,
PF 1.27), short the open → close, gross, 2016-08 … 2026-09-04; the features over [04:00, 09:25). Three tests: the Spearman
matrix; each feature's low / high tercile PF inside every rvol band; its partial rank correlation with r controlling for rvol,
|gap| and price (2 s.e. ≈ 0.018).

**The families (U0930 Spearman):** pm rate ~ pm traded seconds +0.84 (one feature); both ~ rvol +0.45 / +0.50 and ~ |gap| +0.53
/ +0.46. pm trend ~ pm pos +0.79 (one feature). **pm volat is nearly independent of rvol (+0.15) and of pm rate (+0.16)** — it
leans on price (−0.43) and dv60 (−0.41) instead. D0930 the same shape (rate ~ traded s +0.88; volat ~ price −0.51).

| feature | U0930 partial ρ (2016–20 / 2021–26) | U0930 terciles in every rvol band | D0930 partial ρ (eras) | D0930 terciles |
|---|---|---|---|---|
| pm volat | **+0.129** (+0.159 / +0.113) | high better (1.12→1.35 … 1.60→1.86) | +0.042 (+0.078 / +0.028) | high better |
| pm rate | **+0.121** (+0.110 / +0.132) | high better (1–2: 0.90 → 1.66) | +0.048 (+0.064 / +0.042) | mixed |
| pm traded s | +0.092 | mixed | +0.040 | mixed |
| pm trade size | −0.080 (−0.136 / −0.090) | mixed | **−0.062** (−0.072 / −0.068) | low better |
| pm pos | −0.054 | low better | −0.021 | low better |
| pm trend | −0.038 | low better (fading into the open) | **−0.050** (−0.078 / −0.040) | low better (falling into it) |
| pm retail | +0.032 | low better ⚠ (contradicts ρ) | +0.053 (+0.037 / +0.059) | high better |
| pm inten | +0.003 | mixed | −0.004 | mixed |
| log dv60 | −0.019 | mixed | −0.019 | mixed |

- **U0930: two independent activity features survive rvol, |gap| and price, in both eras: the premarket volatility and the
  premarket rate** (≈ +0.12–0.13 each; they correlate +0.16 with each other). Next tier: a smaller trade size, and fading into
  the open (pm pos / trend). Intensity and dv60 add nothing.
- **D0930 is weaker throughout** (|ρ| ≤ 0.06): falling into the open, small trades, high retail share, then activity.
- ⏭ A combined score (rank features, fit on 2016–20, tested on 2021–26 and on the held-out 09-05 … 12-23).

## GH-29 — the four books re-run to 2026-12-23: the held-out window (2026-12-24, user: "re-run the four books on current data")

Data extended: the trade tapes 12-07 … 12-23 downloaded, their 1 s bars built, the daily v2 to 12-23, the census rebuilt to
12-23 (`data/equity/gapfader/census_1223/`; over 2016 … 09-04 it matches the old one to ≤ 0.02 % of rows), events / features
rebuilt (47,747 events; the pre-12-24 tables in `data/equity/gaphv/pre_1224/`; `gaphv_events.py` reads `GAPHV_CENSUS`). Held to
the official close, gross (n · mean · PF):

| book | 2016-08 … 2020 | 2021 … 2026-09-04 | HELD OUT 09-05 … 12-23 |
|---|---|---|---|
| U0930 (gap ≥ +2 %, rvol ≥ 0.5) | 3,090 · +2.11 % · 1.61 | 8,726 · +1.63 % · 1.37 | 405 · +3.14 % · **1.92** |
| … rvol ≥ 1 | 1,888 · +2.77 % · 1.78 | 5,855 · +2.11 % · 1.44 | 270 · +3.55 % · 1.97 |
| … rvol ≥ 2 | 1,098 · +3.01 % · 1.78 | 3,968 · +2.70 % · 1.52 | 202 · +4.45 % · **2.21** |
| D0930 (gap ≤ −2 %, rvol ≥ 0.25) | 3,577 · +0.94 % · 1.37 | 9,608 · +0.85 % · 1.24 | 564 · +1.56 % · 1.47 |
| … rvol ≥ 0.5 | 2,062 · +1.06 % · 1.41 | 5,225 · +1.17 % · 1.30 | 308 · +1.30 % · 1.34 |
| … rvol ≥ 1 | 1,106 · +1.31 % · 1.49 | 2,750 · +1.45 % · 1.34 | 172 · +2.25 % · **1.65** |
| U1000 (gap ≥ +4 %, rvol30 ≥ 1) | 8,512 · +0.00 % · 1.00 | 14,303 · +0.27 % · 1.08 | 493 · +1.31 % · 1.46 |
| D1000 (gap ≤ −4 %, rvol30 ≥ 1) | 6,316 · +0.45 % · 1.22 | 9,951 · +0.40 % · 1.14 | 375 · +0.29 % · 1.09 |

The held-out window is better than the development years for three of four; the GH-27 ordering (higher rvol, higher PF) holds
in it. By month (U0930 / D0930 PF): 09 1.95 / 1.84 · 10 2.67 / 1.28 · 11 **0.92** / 1.40 · 12 2.11 / 1.56.

## GH-30 — a COMBINED SCORE for the opening shorts, fit on 2016–20 (2026-12-24, user: "build the combined score")

`scripts/equity/gaphv_open_score.py` → `data/equity/gaphv/open_score.md` (+ `open_score_model.json`): OLS of the short's open → close
return (clipped 1/99 %) on six features clipped and standardized on 2016–20 — log rvol, log pm volat, pm rate, log pm trade
size, pm pos, log price (control); quintiles cut on 2016–20's scores; vs the rvol-only model.

**U0930** — coefficients (% per 1 s.d., t): rvol +1.10 (4.5) · pm volat **+1.14 (3.4)** · pm rate **+0.95 (3.8)** · pos −0.77 (−3.2) ·
trade size −0.10 (−0.3) · price −0.34 (−0.9).

| PF by quintile | fit 2016–20 | test 2021 … 09-04 | held out |
|---|---|---|---|
| rvol only Q1 / Q3 / Q5 | 1.35 / 1.76 / 1.94 | 1.13 / 1.17 / 1.58 | 1.84 / 0.98 / 2.40 |
| **combined Q1 / Q2 / Q3 / Q4 / Q5** | 0.87 / 1.04 / 1.56 / 1.89 / 2.10 | **0.93 / 1.04 / 1.05 / 1.35 / 1.64** | 2.92 (54) / 1.57 / 1.70 / 1.37 / 2.24 |
| Spearman(score, r): rvol only / combined | +0.085 / +0.299 | +0.146 / **+0.227** | +0.181 / +0.219 |

**D0930** — rvol +0.34 (2.3) · pm volat **+0.69 (3.8)** · rate +0.27 (1.8) · trade size **−0.46 (−2.6)** · pos −0.33 (−2.2) · price −0.35 (−1.7).

| PF by quintile | fit | test | held out |
|---|---|---|---|
| combined Q1 … Q5 | 1.00 / 1.03 / 1.11 / 1.54 / 1.73 | **0.80 / 1.07 / 1.16 / 1.12 / 1.36** | 0.82 / 0.95 / 1.90 / 1.00 / 1.78 |
| Spearman: rvol only / combined | +0.022 / +0.129 | +0.061 / **+0.095** | −0.019 / +0.091 |

- Out of sample the combined score beats rvol alone on both sides (U0930 ρ 0.146 → 0.227; D0930 0.061 → 0.095): the bottom
  two quintiles are break-even or losing in 2021–26 on both, the top one PF 1.64 / 1.36.
- The scores drift up: 2021–26 puts 35 % (U) / 46 % (D) of its trades in 2016–20's top quintile (more premarket activity).
- Held out (405 / 557 trades) the U0930 ordering is noisy (Q1 2.92 on 54 trades); D0930's keeps its shape (Q1–Q2 < 1, Q5 1.78).

## GH-31 — the 4-feature score on the PRODUCTION exits: gate vs sizing (2026-12-24, user: "Drop the premarket price and trade size and go with the proposed 3 steps")

The exit chain rebuilt on the extended events (path, vwap30, stops, volstop6, stops0930; the old tables in `pre_1224/`);
`scripts/equity/gaphv_open_prod.py` = GH-24's ruling per trade (the one vol-stop EWMA off · 700 · 500 · 350; out 15:30; U0930 +
V30 · BAR from 11:00, D0930 + M2 · BRK from 13:00) — reproduces GH-24 on the old window (U0930 Σ 23,648 % vs 23,637, PF 1.62,
worst −128 %; D0930 11,602 vs 11,563, PF 1.30, worst −113 %). `scripts/equity/gaphv_open_rule.py` → `data/equity/gaphv/open_rule.md`
(+ `open_rule_model.json`): OLS on the production return, 4 features (log rvol, log pm volat, pm rate, pm pos), fit 2016–20.
Account: 1 unit = 15 %, ≤ 10 units a day, simple sums, gross — a RELATIVE measure (no fees, borrow, other systems or short scale).

**U0930** — rvol +0.81 (t 4.1) · pm volat **+1.32 (6.7)** · rate +0.83 (4.1) · pos −0.72 (−3.8); Spearman fit / test / held out
+0.255 / +0.178 / +0.129. Predicted < 1 %: PF 0.94–0.98 in the test years.

| rule (trades/yr · PF · per-unit mean % · acct %/yr · worst day %) | fit 2016–20 | test 2021 … 09-04 | held out |
|---|---|---|---|
| every trade | 700 · 1.99 · +2.53 · +252 · −16.8 | 1,532 · 1.53 · +1.83 · +361 · −27.4 | 1,350 · 1.48 · +1.67 · +321 · −10.3 |
| gate pred ≥ 1 % | 544 · 2.13 · +3.25 · +257 · −16.8 | 1,343 · 1.57 · +2.09 · +375 · −26.6 | 1,123 · 1.48 · +1.85 · +305 · −10.8 |
| **gate pred ≥ 2 %** | 427 · 2.31 · +3.96 · +248 · −16.8 | 1,133 · **1.64 · +2.44** · +381 · −24.9 | 957 · 1.52 · +2.07 · +299 · −10.7 |
| size pred / mean, 0 … 2 | 632 · 2.22 · +3.85 · +358 · −24.4 | 1,445 · 1.66 · +2.59 · +567 · **−51.3** | 1,263 · 1.57 · +2.22 · +461 · −17.7 |

**D0930** — rvol +0.25 (1.8) · pm volat **+0.76 (5.7)** · rate +0.15 (1.1) · pos −0.34 (−2.5); Spearman +0.100 / +0.059 / +0.041 — weak.

| rule | fit | test | held out |
|---|---|---|---|
| every trade | 810 · 1.35 · +0.82 · +102 · −13.1 | 1,680 · 1.30 · +0.93 · +217 · −25.0 | 1,857 · 1.43 · +1.32 · +377 · −12.3 |
| gate pred ≥ 1 % | 364 · 1.47 · +1.49 · +82 · −12.0 | 952 · 1.34 · +1.28 · +185 · −24.5 | 1,143 · 1.52 · +1.78 · +306 · −10.2 |
| size pred / mean, 0 … 2 | 663 · 1.47 · +1.40 · +176 · −20.7 | 1,522 · 1.34 · +1.23 · +323 · −32.4 | 1,740 · 1.47 · +1.58 · +601 · −13.7 |

- **U0930: the gate at a predicted +2 % is the robust choice** — PF and per-unit mean up in all three windows, account return
  flat (fewer trades fill the day cap less), worst day no worse. Sizing adds account return but doubles the worst day
  (−27 → −51 %): the high scores cluster on the same wild days.
- **D0930: the score is weak** (ρ 0.04–0.06 out of sample); a 1 % gate lifts PF a little and costs account return.
- The production exits help U0930 in the fit and test years (held to the close PF 1.61 / 1.37 → 1.99 / 1.53) but not in the
  held-out window (1.92 → 1.48).

## GH-32 — does the gap size matter? (2026-12-24, user: "does the gap % not matter? It seems weird that a stock being up 100% vs 20% at the open shouldn't matter")

`scripts/equity/gaphv_open_gap.py` → `data/equity/gaphv/open_gap.md`, production exits (gaphv_open_prod.py).

- **On its own the gap looks like it matters, but it rides on activity.** U0930 PF by |gap|, 2021 … 09-04: 2–5 % 1.53 · 5–10 %
  1.59 · 10–20 % 1.52 · 20–35 % 1.51 · 35–60 % 1.24 · 60–100 % 1.61 · ≥ 100 % 3.03 — and the median rvol climbs 1.0 → 18.6, the
  median pm volat 29 → 68 bp along the same rows.
- **Added to the 4-feature score:** fit 2016–20 log|gap| +0.62 % per s.d. (t +2.8), but over the whole development window +0.08
  (t +0.6) — its information is already in rvol, pm volat and the rate. D0930: t −1.3 / +1.1.
- **Where it DOES matter is the interaction: a huge gap with LOW activity is a squeeze.** U0930 inside the score's terciles: ≥ 100 %
  gaps low / mid / high score PF **0.20** (40) / 0.93 (15) / **2.34** (179); 35–100 % 1.06 / 1.28 / 1.72. By rvol: ≥ 100 % at rvol 1–3
  PF 0.37 (15), at 3–10 2.79, ≥ 10 2.35; 35–100 % at rvol 0.5–1 0.95. (GH-27's corner: a 20 %+ gap-up at mid rvol loses.)
  The pred ≥ 2 % gate removes those (their score is low).
- D0930: big gap-downs on huge volume bounce (35–100 % at rvol 3–10 PF 0.98, ≥ 10 1.15; at rvol < 3 1.66–1.70).

## GH-33 — U0930's gate raised to +3 %; D0930 by rvol floor (2026-12-24, user: "Should we maybe raise the floor on the 2% gate?" … "Go with 3% and recheck D0930 at rvol ≥ 1")

**U0930's predicted-return gate** (GH-31's model; test 2021 … 09-04 trades/yr · PF · per trade · acct %/yr; held-out PF): none 1,532 ·
1.53 · +1.83 · +361; 1.48 · +2 % 1,133 · 1.64 · +2.44 · +381; 1.52 · +2.5 % 1,002 · 1.69 · +2.69 · +378; 1.64 · **+3 % 848 · 1.76 ·
+3.03 · +369; 1.59** · +3.5 % 709 · 1.79 · +3.28 · +339 · +4 % 582 · 1.83 · +3.57 · +308 · +5 % 391 · 1.83 · +3.97 · +233. The day cap
(10 units) binds up to ~+3 %, so the gate trades marginal trades for better ones at no cost in total; above +3.5 % the total
falls. Worst day −24.9 % at every gate. → **Decision (user): U0930 gate = predicted production return ≥ +3 %.**

⚠ **The features' windows:** pm volat and pm rate over [08:55, 09:25), pm pos on the [04:00, 09:25) range — but rvol_pm = the
premarket shares to **09:29:59** (census pm_vol), past an order placed before the 09:28 MOO cutoff. ⏭ Recompute rvol to 09:25
before the Oms build.

**D0930 by rvol floor** (production exits; trades/yr · PF (w/o top 3) · per trade · acct %/yr · worst day):

| rule | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| rvol ≥ 0.25 (now) | 810 · 1.35 (1.33) · +0.82 · +102 · −13.1 | 1,680 · 1.30 (1.29) · +0.93 · +217 · −25.0 | 1,857 · 1.43 (1.35) · +1.32 · +377 · −12.3 |
| rvol ≥ 0.5 | 468 · 1.36 · +0.88 | 916 · 1.35 · +1.19 · +161 | 1,020 · 1.32 (1.21) · +1.13 |
| **rvol ≥ 1** | 251 · 1.41 (1.35) · +1.04 · +39 | 482 · **1.37 (1.35) · +1.41** · +101 · −24.1 | 573 · 1.46 (1.25) · +1.57 · −4.5 |
| rvol ≥ 2 | 118 · 1.55 · +1.45 | 239 · 1.38 · +1.58 | 347 · 1.27 (0.97) · +1.03 |
| rvol ≥ 1 + pm volat ≥ median | 101 · 1.59 · +2.34 | 285 · 1.36 · +1.59 | 440 · 1.51 (1.25) · +1.84 |
| score pred ≥ 1 % | 364 · 1.47 · +1.49 · +82 | 952 · 1.34 (1.33) · +1.28 · +185 | 1,143 · 1.52 (1.41) · +1.78 · +305 |

D0930's edge is broad and thin: PF 1.30–1.45 whatever the filter; rvol ≥ 1 adds ~+0.5 % a trade over 0.25 at half the trades;
higher floors don't lift the test PF and thin the held-out window to its top trades. The score gate matches rvol ≥ 1's PF with
twice the trades.

## GH-34 — a WIDER premarket window for pm volat / pm rate? No (2026-12-24, user: "Would calculating the premarket volatility or rate in a wider window help?")

`scripts/equity/gaphv_pm_windows.py` (build → `data/equity/gaphv/pm_windows.parquet`; report → `data/equity/gaphv/pm_windows.md`):
both features over [start, 09:25) for start 04:00 … 08:55, on the production returns.

| U0930 window | volat partial ρ fit / test / held out | rate partial ρ | model Spearman fit / test / held out | +3 % gate PF test / held out |
|---|---|---|---|---|
| 04:00–09:25 | +0.225 / +0.057 / +0.055 | +0.133 / +0.076 / +0.024 | +0.268 / +0.162 / +0.130 | 1.68 / 1.45 |
| 07:00–09:25 | +0.222 / +0.067 / +0.061 | +0.133 / +0.084 / +0.047 | +0.264 / +0.164 / +0.131 | 1.74 / 1.49 |
| 08:00–09:25 | +0.217 / +0.077 / +0.061 | +0.135 / +0.092 / +0.044 | +0.261 / +0.170 / +0.125 | 1.72 / 1.51 |
| 08:25–09:25 | +0.215 / +0.083 / +0.076 | +0.134 / +0.099 / +0.048 | +0.256 / +0.176 / +0.132 | 1.77 / 1.52 |
| **08:55–09:25 (GH-2)** | +0.220 / +0.084 / +0.057 | +0.147 / **+0.108** / +0.054 | +0.255 / **+0.178** / +0.129 | 1.76 / **1.59** |

The wider windows fit 2016–20 a little better (model ρ 0.268 vs 0.255) and do WORSE out of sample (test 0.162 vs 0.178): the last
half hour before the decision carries the information; the early premarket is noise. D0930: no window differs (model test ρ
0.059–0.064). → keep [08:55, 09:25).

## GH-35 — D0930 by the gap (2026-12-24, user: "It feels weird that nothing we try seems to be moving the needle. What about the gap %?")

`scripts/equity/gaphv_d0930_gap.py` → `data/equity/gaphv/d0930_gap.md` (production exits; trades/yr · PF (w/o top 3) · per trade %;
windows 2016–20 / 2021–23 / 2024 … 09-04 / held out).

- By |gap| band the PF is a 1.1–1.7 jumble in every window (no band is good in all four; 2–3 % is the weakest: 1.25 / 1.06 / 1.23 /
  0.87); the per-trade mean does climb with the gap (2–5 %: +0.2–0.7 %; 10–15 %: +1.0–1.5 %; 50–100 %: +2.8–2.9 %).
- Floors: **gap ≤ −10 %** 1.35 (1.32) · +1.08 / 1.35 · +1.23 / 1.43 · +1.53 / **1.57 · +2.02** (368–763 a year) vs now 1.35 · +0.81 /
  1.26 · +0.79 / 1.32 · +1.02 / 1.42 · +1.28; **rvol ≥ 1** 1.41 · +1.04 / 1.38 · +1.32 / 1.36 · +1.46 / 1.46 · +1.57. Both together:
  1.48 / 1.42 / 1.37 / 1.39 (w/o top 3 held out 1.02) — NOT additive: the gap and rvol are substitutes (each ≈ +0.4 % a trade, PF
  ~1.3 → ~1.4).
- Gap × rvol: the 35–100 % gap-downs on rvol ≥ 2 bounce (PF 1.06 / 1.15), on rvol < 2 they fall (1.30–2.32).
- → D0930's ceiling from the premarket tape is ~PF 1.4. Its edge is a broad drift with no premarket marker of WHICH gap-down keeps
  falling — the next lever is the NEWS behind the gap (an offering, a guidance cut, an earnings miss vs a sector move), not the tape.

## GH-36 — the opening shorts by the NEWS behind the gap (2026-12-24, user: "we should look at the news … We also have to look into that for U0930")

`scripts/equity/gaphv_open_news.py` → `data/equity/gaphv/open_news.md` (+ `open_news.parquet`): every U0930 / D0930 trade 2023-09-08
… 2026-11-27 tagged by the ticker's releases from the previous session's 16:00 to 09:25 (NewsWare to 2025-11-21, then Benzinga;
small + liquid files; the Haiku 5.5 event types and the earnings pass's guidance); one category per trade by priority. Production
exits. n · PF (w/o top 3) · per trade %; ~42 % of the trades have a release.

| news | U0930 | U0930 +3 % gate | D0930 | D0930 rvol ≥ 1 |
|---|---|---|---|---|
| offering | 209 · 1.25 (1.12) · +1.20 (NW 1.67 / Bz 0.69) | 138 · 1.59 | 634 · 1.40 (1.34) · +0.88 (NW 1.14 / Bz 2.04) | 208 · 1.17 |
| guidance lowered | (2) | | 95 · 1.01 (0.83) · +0.05 | 13 · **0.24** |
| guidance raised | 24 · **0.61** (0.25) · −2.07 | 12 · 0.26 | 46 · 1.08 (0.70) | |
| earnings (other) | 323 · **1.04** (0.94) · +0.17 (Bz 0.84) | 147 · 1.33 | 778 · 1.15 (1.12) · +0.51 | 96 · **0.81** |
| M&A | 290 · 2.84 (2.51) · +2.51 | 103 · 3.76 | 83 · 3.13 (2.41) · +4.71 | 35 · 3.10 |
| FDA / clinical | 356 · 1.43 (1.36) · +1.81 | 229 · 1.55 | 304 · 1.24 (1.15) (NW 0.92 / Bz 2.19) | 169 · 0.98 |
| business (contract, partnership, product) | 492 · **2.30 (2.20) · +4.22** | 354 · **2.82** | 154 · 1.93 (1.69) · +2.44 | 77 · 2.08 |
| other release | 244 · 1.57 (1.44) · +2.44 | 145 · 2.12 | 248 · 1.11 (0.98) · +0.43 | 64 · 1.08 |
| NO release | 2,711 · 1.41 (1.39) · +1.47 | 1,403 · 1.62 | 3,168 · 1.33 (1.31) · +1.09 | 936 · 1.51 |

M&A by kind: U0930 the company is **being acquired** 166 · 1.11 (**0.55**) · +0.09 (median gap +25 %: pinned to the deal) · it acquires
102 · 2.96 (2.55) · +4.61 · merger / SPAC 22 · 11.39; D0930 acquires 41 · 2.90, being acquired 22 · 5.12 (1.21), merger 20 · 2.73.

**Without the earnings gaps** (earnings, guidance raised / lowered): U0930 1.49 → 1.54 (both eras up: 1.52 → 1.55, 1.44 → 1.51); +3 %
gate 1.79 → 1.84 (1.89 → 1.95 / 1.62 → 1.65). D0930 1.32 → 1.35 (1.25 → 1.26 / 1.45 → 1.54); **rvol ≥ 1 + no earnings 1.34 → 1.41**
(1.22 → 1.26 / 1.56 → 1.68).

- **Earnings gaps don't fade or follow** on either side (U0930 PF 1.04, guidance raised 0.61; D0930 1.15, and at rvol ≥ 1 0.81 /
  guidance lowered 0.24) — the stock is re-rated, not over-extended. Dropping them is the D0930 lever the tape never found.
- **The PR-hype gap-up is the best short** (business news 2.30, +4.2 % a trade, both eras; at the +3 % gate 2.82); an acquirer's
  gap-up fades too (2.96). A deal TARGET's gap-up does not (pinned to the deal price: w/o top 3 0.55).

## GH-37 — D0930 down to rvol 0.1, and without the earnings gaps (2026-12-24, user: "We'll filter out the earnings gaps … What would we get on rvol >= 0.1? … at around a 0.3 pf1 we'd need around 33 of these trades per day to saturate the system")

The events and the exit chain REBUILT with D0930's floor at rvol 0.1 (`GAPHV_D0930_RVOL=0.1`; events.parquet's `d0930` now = gap ≤ −2 %
& rvol ≥ 0.1 — filter rvpm ≥ 0.25 for the old book). `scripts/equity/gaphv_d0930_lowrvol.py` → `data/equity/gaphv/d0930_lowrvol.md`:
production exits; earnings = an Item 2.02 8-K in (D−1 16:00, D 09:25] (the whole history; 17 % of D0930). Units = the band's PF − 1 on
2016–20 (L2 sizes a signal by its PF − 1, so a thin edge takes a small unit — the day cap does not bind on these).

| rvol (no earnings) | 2016–20 trades/yr · PF · mean | 2021 … 09-04 | held out | units | units × Σr /yr (2021 …) |
|---|---|---|---|---|---|
| 0.1–0.15 | 328 · 1.15 · +0.31 | 841 · **1.01** · +0.02 | 1,017 · 1.62 · +1.18 | 0.15 | +3 |
| 0.15–0.25 | 313 · 1.14 · +0.32 | 717 · 1.10 · +0.25 | 890 · 1.26 · +0.67 | 0.14 | +26 |
| 0.25–0.5 | 274 · 1.26 · +0.62 | 627 · 1.22 · +0.61 | 733 · 1.53 · +1.31 | 0.26 | +100 |
| 0.5–1 | 176 · 1.33 · +0.75 | 371 · 1.33 · +0.99 | 420 · 1.15 · +0.57 | 0.33 | +124 |
| 1–2 | 114 · 1.18 · +0.47 | 217 · 1.37 · +1.23 | 210 · 2.08 · +2.65 | 0.18 | +49 |
| ≥ 2 | 109 · 1.53 · +1.43 | 226 · 1.41 · +1.67 | 343 · 1.27 (w/o top 3 0.97) · +1.05 | 0.53 | +200 |

Floors (no earnings; PF 2016–20 / 2021 … / held out): 0.1 1.24 / 1.19 / 1.41 · **0.25 1.31 / 1.31 / 1.40** · 0.5 1.35 / 1.37 / 1.34 · 1 1.36 / 1.39 / 1.50.
Earnings out, floor 0.25: 2021 … PF 1.29 → 1.31, per trade +0.91 → +0.97 %.

- **rvol 0.1–0.25 is break-even** in 2021–26 (PF 1.01–1.10, +0.02–0.25 % gross a trade): sized by its PF − 1 it adds ~+29 a year to
  ~+473 for the ≥ 0.25 bands (6 %) on twice the trades — before fees and the spread. → the floor stays at 0.25.
- From 0.25 up the bands are ~PF 1.2–1.4 with no clean slope (PF − 1 0.26 / 0.33 / 0.18 / 0.53): a flat PF − 1 ≈ 0.3 fits them.

## GH-38 — D0930's premarket features, quintile by quintile (2026-12-24, user: "What about the premarket rate and volatility features in this system?")

`scripts/equity/gaphv_d0930_feats.py` → `data/equity/gaphv/d0930_feats.md`: D0930 at rvol ≥ 0.25 without the earnings gaps (11,661 trades),
production exits, quintiles cut on 2016–20 (PF 2016–20 / 2021 … 09-04 / held out; mean %).

- **pm volat:** Q1 (< 11 bp) 0.88 / 1.19 / 0.99 (−0.12 / +0.25 / −0.01 %) … Q5 1.57 / 1.40 / 1.44 (+2.17 / +1.56 / +1.49 %) — the quietest fifth
  doesn't follow through; the rest is a gentle slope.
- **pm rate:** Q1 → Q5 1.07 → 1.44 and 1.12 → 1.44 in the development years but REVERSED held out (Q1 1.90, Q5 0.82) — not stable.
- **pm trend (the last premarket price vs the premarket VWAP): Q1 (≤ −2.6 %, still falling into the open) 2.04 / 1.48 / 1.67 (+2.99 /
  +1.84 / +2.37 %)** — the best fifth in all three windows (GH-2's D0930 finding, confirmed out of sample); Q2–Q5 ≈ 1.0–1.3.
- Volat × rate: both below the 2016–20 medians 0.90 / 1.14 / 0.78.

| rule (trades/yr · PF · per unit % · units × Σr /yr) | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| every trade | 673 · 1.31 · +0.76 · +512 | 1,442 · 1.31 · +0.97 · +1,396 | 1,707 · 1.40 · +1.24 · +2,116 |
| skip pm volat Q1 | 536 · 1.35 · +0.99 · +529 | 1,295 · 1.32 · +1.07 · +1,388 | 1,587 · 1.43 · +1.36 · +2,162 |
| skip volat low & rate low | 511 · 1.38 · +1.05 · +536 | 1,205 · 1.33 · +1.11 · +1,333 | 1,503 · 1.48 · +1.49 · +2,238 |
| **skip volat Q1 + 2 units when pm trend Q1** | 536 · 1.49 · +1.39 · +929 | 1,295 · **1.37 · +1.26** · +2,124 | 1,587 · **1.50 · +1.63** · +3,428 |

→ For D0930 the lever is the TREND into the open, not the activity level: skip the quietest fifth (costs nothing), tilt up the ones
still falling into the open.

## GH-39 — the premarket trend as an OLS SLOPE (2026-12-24, user: "What about if we used the OLS slope instead?")

`scripts/equity/gaphv_pm_slope.py` (build → `pm_slope.parquet`; report → `data/equity/gaphv/pm_slope.md`): ln(minute VWAP) on the minute over
[start, 09:25), start 04:00 / 08:00 / 08:55 — the slope (%/h) and its t-statistic; vs pm_trend (last / premarket VWAP − 1). Production exits;
partial rank ρ with r controlling for log rvol and log pm volat; PF of the low / high quintile (cut on 2016–20); 2016–20 / 2021 … 09-04 / held out.

| feature | D0930 (rvol ≥ 0.25, no earnings): ρ · Q1 PF | U0930: ρ · Q1 PF | ρ with pm_trend (D / U) |
|---|---|---|---|
| **pm_trend** | **−0.064 / −0.028 / −0.030 · 2.04 / 1.49 / 1.70** | −0.066 / −0.038 / −0.006 · 2.77 / 1.88 / 1.67 | 1 |
| slope 04:00 | −0.027 / −0.011 / −0.051 · 1.53 / 1.49 / 2.36 | **−0.060 / −0.031 / −0.046 · 3.07 / 1.95 / 2.13** | +0.45 / +0.38 |
| t-slope 04:00 | −0.020 / −0.011 / +0.004 · 1.36 / 1.38 / 1.46 | −0.077 / −0.030 / −0.051 · 2.79 / 1.65 / 1.60 | |
| slope 08:00 | −0.023 / −0.014 / −0.018 · 1.60 / **1.65 / 1.51** | −0.070 / −0.009 / +0.023 · 2.58 / 1.82 / 1.83 | +0.62 / +0.59 |
| slope 08:55 | −0.039 / −0.017 / +0.002 · 1.85 / 1.59 / 1.20 | −0.011 / +0.003 / +0.003 · 2.27 / 1.63 / 1.10 | |

- **D0930: pm_trend stays the best** (the strongest ρ in the fit and test years); the 08:00 slope's falling fifth is steadier across the three
  windows (1.51–1.65) but its ρ is about half. The t-statistic adds nothing over the plain slope.
- **U0930: the whole-premarket slope (04:00) is as good as pm_trend or better, and steadier held out** (ρ −0.046 vs −0.006) — and neither
  is in U0930's score (it has pm pos). ⏭ test the 04:00 slope in U0930's model.
- The slopes correlate only +0.4–0.6 with pm_trend: related, not the same.

## GH-40 — the 04:00 slope in U0930's score: no gain (2026-12-24, user: "Test the 04:00 slope in U0930's score")

`scripts/equity/gaphv_u0930_slope.py` → `data/equity/gaphv/u0930_slope.md` (12,176 trades with every feature; fit 2016–20).

| model | the trend term (t) | Spearman fit / test / held out | +3 % gate PF · per trade: test / held out |
|---|---|---|---|
| **GH-31: rvol, volat, rate, pos** | pos −0.74 (−3.9) | +0.256 / +0.178 / +0.128 | 1.75 · +3.02 / 1.59 · +2.35 |
| pos → slope | slope −0.62 (−3.2) | +0.248 / +0.173 / +0.133 | 1.72 · +2.97 / 1.54 · +2.20 |
| + slope | pos −0.58 (−2.6), slope −0.31 (−1.3) | +0.255 / +0.180 / +0.131 | 1.75 · +3.01 / 1.66 · +2.53 |
| pos → trend | trend −0.63 (−3.3) | +0.252 / +0.173 / +0.127 | 1.76 · +3.08 / 1.49 · +2.00 |
| + slope + trend | pos −0.45, slope −0.28, trend −0.21 (all \|t\| < 2) | +0.255 / +0.179 / +0.130 | 1.78 · +3.08 / 1.58 · +2.32 |

Next to pm pos the slope is insignificant (t −1.3) and the out-of-sample Spearman moves by ≤ 0.002: pos, the trend and the slope carry the
same information for U0930. → U0930 keeps GH-31's four features.

## GH-41 — the premarket VOLUME slope: nothing (2026-12-24, user: "Let's also test the OLS slope of log volume")

`scripts/equity/gaphv_pm_vslope.py` (build → `pm_vslope.parquet`; report → `data/equity/gaphv/pm_vslope.md`): OLS of ln(1 + the minute's
shares) on the minute over [start, 09:25), every minute (zeros included), start 04:00 / 08:00 / 08:55; slope and t. Partial rank ρ with r
(controls log rvol, log pm volat), 2016–20 / 2021 … 09-04 / held out:

- D0930: |ρ| ≤ 0.03 in the development years for every variant, and the sign flips between windows (04:00: +0.021 / −0.004 / +0.033;
  08:00: −0.028 / +0.009 / −0.089).
- U0930: the 08:00 slope −0.074 in 2016–20, then +0.001 / −0.003; the others ≤ 0.04 and sign-flipping.
- In U0930's score every volume slope leaves the out-of-sample Spearman at +0.174 … +0.178 (vs +0.178) and the +3 % gate's PF at
  1.73–1.77 / 1.53–1.61 (vs 1.76 / 1.59).

Whether premarket volume is building or fading into the open carries no information beyond its LEVEL (rvol, the rate). → not used.

**GH-41 addendum (user: "try filtering out the 0 volume minutes … by timestamps in the x axis")** — `vnz` / `tvnz`: the TRADED minutes only,
ln(shares) on the minute's timestamp. Same verdict: D0930 partial ρ −0.021 … +0.021 in 2016–20 and 2021 … 09-04 for every window (the held
out −0.04 … −0.10 is not in the development years); U0930 |ρ| ≤ 0.036, sign-flipping; added to U0930's score the test Spearman is
+0.173 … +0.178 (vs +0.177) and the +3 % gate 1.72–1.76 / 1.51–1.61 (vs 1.75 / 1.59). → not used either.

## GH-42 — the BUSINESS-news gaps as a sizing tilt inside the final rules (2026-12-24, user: "move on to the business-news feature")

`scripts/equity/gaphv_biznews.py` → `data/equity/gaphv/biznews.md`, 2023-09-08 … 2026-11-27 (the labelled news). Business = a contract /
purchase order, partnership or product launch / milestone overnight (GH-36). The final rules: U0930 pred ≥ +3 %, no earnings gaps, no
takeover target; D0930 rvol ≥ 0.25, no earnings gaps, pm volat ≥ its 2016–20 Q1 cut, 2 units when pm trend ≤ its Q1 cut.

| | U0930: n · PF (w/o top 3) · mean % (NewsWare / Benzinga PF) | D0930 |
|---|---|---|
| business | 354 · **2.82** (2.68) · +5.65 (2.67 / 3.15) | 151 · 1.94 (1.69) · +2.48 (1.65 / 2.42) |
| M&A: an acquirer | 70 · 3.46 (2.87) · +5.83 (2.52 / 6.37) | 40 · 2.88 (1.84) |
| the rest | 1,959 · 1.68 (1.65) · +2.85 (1.84 / 1.42) | 3,974 · 1.34 (1.33) · +1.17 |

- **U0930: independent of the score** — business beats the rest in every score third: low 1.89 vs 1.53, mid 2.94 vs 1.53, high 3.29 vs 2.01.
- **D0930: only with the trend** — falling into the open business 2.70 vs 1.61; otherwise 1.28 vs 1.22.

| tilt (PF · per unit % · acct %/yr · worst day %) | U0930 NewsWare era | U0930 Benzinga era | D0930 NewsWare | D0930 Benzinga |
|---|---|---|---|---|
| × 1 | 1.96 · +3.71 · +385 · −17.6 | 1.64 · +2.72 · +342 · −14.2 | 1.36 · +1.28 · +263 | 1.61 · +1.96 · +554 |
| × 2 on business | 2.04 · +3.96 · +468 · −21.0 | 1.77 · +3.09 · +447 · −13.0 | 1.38 · +1.32 · +276 | 1.64 · +2.05 · +586 |
| × 2 on business + acquirers | 2.05 · +3.98 · +481 · −21.0 | **1.82 · +3.21 · +477** · −13.0 | 1.39 · +1.36 · +282 | 1.66 · +2.11 · +606 |

→ U0930: double units on a business-news or acquirer gap-up (PF and per-unit up in both eras; the worst day −17.6 → −21.0 % in one era,
−14.2 → −13.0 in the other). D0930: the same tilt is a small gain in both eras (the effect is inside the falling-trend trades already
doubled).

## GH-43 — D0930's two books on consistency: FALLING into the open vs NOT (2026-12-24, user: "I generally like my pf1 to be above 0.5. How would the two books … compare on various consistency metrics like the sortino ratio and max drawdown?")

`scripts/equity/gaphv_d0930_books.py` → `data/equity/gaphv/d0930_books.md`: D0930 (rvol ≥ 0.25, no earnings 8-K, pm volat ≥ 10.9 bp), split at
pm trend ≤ −2.56 % (both cuts the 2016–20 20th pct); each book at its own PF − 1 on 2016–20 (falling **1.02**, not falling **0.12**); 1 unit =
15 % of equity, ≤ 10 a day; the DAILY P&L (0 on flat days), gross. 2016-08 … 2026-12-23 ("all"):

| | trades/yr | PF | %/yr | Sortino | Sharpe | max DD % | longest DD | Calmar | months up | weakest year PF |
|---|---|---|---|---|---|---|---|---|---|---|
| **falling** | 286 | 1.59 | +93.7 | **4.22** | **2.46** | −43.0 | **125 d** | **2.18** | **82 %** | **1.31** |
| not falling | 698 | 1.21 | +8.1 | 2.23 | 1.45 | −7.8 | 410 d | 1.04 | 58 % | 0.68 |
| both | 984 | 1.34 | +101.8 | 4.53 | 2.62 | −44.5 | 125 d | 2.28 | 83 % | 1.01 |

PF − 1 by year — falling: +0.31 (2021) … +1.57 (2019), never below 0.3; not falling: −0.32 (2016) … +0.34 (2019), never ≥ 0.5. Daily P&L
correlation between the books +0.13. (The dollar drawdowns are this sizing's — the falling book runs ~1 unit a trade — relative only.)

→ The not-falling book fails the PF − 1 ≥ 0.5 bar in every year, has half its months up and a 410-day drawdown; at its small PF − 1 units it
adds ~+8 %/yr and lifts the combined Sortino 4.22 → 4.53 only through its low correlation. D0930 = the falling book.

## GH-44 — inside D0930's FALLING book: volatility, rvol and the trend's depth (2026-12-24, user: "Let's use the post-2021 figure. Within the falling book, how do the rate and volatility features behave?" … "check volatility, rvol and trend depth together")

**Units from now on: the post-2021 PF − 1** (user). "Falling" = pm trend = the last 1 s VWAP before 09:25 / the premarket VWAP (04:00–09:25) − 1
≤ −2.56 % — SIGNED (the price below the volume-weighted premarket average), not an absolute distance.

`scripts/equity/gaphv_d0930_falling.py` → `data/equity/gaphv/d0930_falling.md`: the falling book (2,962 trades; PF − 1 2016–20 / 2021 … 09-04 /
held out +1.02 / **+0.49** / +0.70 — below the 0.5 bar since 2021), thirds cut on its own 2016–20 values. PF − 1 by third, 2021 … 09-04:
pm volat low / mid / high (> 57 bp) +0.33 / +0.30 / **+0.85**; rvol (> 1.35) +0.35 / +0.43 / **+0.64**; the trend's depth (≤ −5.8 %) **+0.79** /
+0.31 / +0.30; pm rate +0.38 / +0.65 / +0.49 (inconsistent, held out high −0.26 on 29).

**Together** — nearly independent (Spearman volat~rvol +0.06, volat~trend −0.35, rvol~trend −0.31); each condition = its top third on 2016–20:

| conditions met | PF − 1: 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| 0 | 211 · +0.37 | 771 · **+0.11** | 42 · −0.03 |
| 1 | 202 · +1.45 | 772 · +0.53 | 51 · +2.37 |
| 2 | 133 · +0.98 | 476 · +0.77 | 42 · +1.36 |
| 3 | 39 · +1.83 | 204 · +0.98 | 19 · −0.47 |

| rule | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| the whole falling book | 585 · +1.02 | 2,223 · +0.49 | 154 · +0.70 |
| **any one of the three** | 374 · +1.30 | 1,452 · **+0.68** | 112 · **+1.05** |
| two of three | 172 · +1.20 | 680 · +0.83 | 61 · +0.38 |
| high volat OR deep trend | 285 · +1.26 | 1,137 · +0.74 | 93 · +0.79 |

A linear score of the three inside the falling book is weak (t +2.3 / +1.5 / −0.3; out-of-sample Spearman +0.057 / +0.048): the effects are
thresholds, not slopes. → **D0930 = the falling book with at least one of: pm volat > 57 bp, rvol > 1.35, pm trend ≤ −5.8 %** — the
zero-condition third (PF − 1 +0.11 since 2021) out; 65 % of the falling book kept; PF − 1 ≈ 0.68 (post-2021) for its units.

## ⭐ GH-45 — THE OPENING SHORTS' RULES, decided 2026-12-24 (user)

Both: short at the official open (the 09:28 MOO), production exits (GH-24: one vol-stop EWMA from 09:30 off · 700 · 500 · 350 bp; out at 15:30;
U0930 + V30 · BAR from 11:00, D0930 + M2 · BRK from 13:00); **no EARNINGS gaps** (earnings results / guidance in the releases from the previous
16:00 to 09:25 — live: the news pipeline's event type + guidance; research: also the Item 2.02 8-K); units = PF − 1 (L2), **× 2 on a
BUSINESS-news gap** (a contract / purchase order, partnership, product launch / milestone) **or an acquirer's** (GH-42).

| | U0930 | D0930 |
|---|---|---|
| the gap | ≥ +2 %, rvol_pm ≥ 0.5 | ≤ −2 %, rvol_pm ≥ 0.25 |
| the rule | GH-31's score ≥ **+3 %** (log rvol, log pm volat, pm rate, pm pos; fit 2016–20, `open_rule_model.json`) | FALLING: pm trend ≤ −2.56 %, pm volat ≥ 10.9 bp, and at least ONE of pm volat > 57 bp · rvol > 1.35 · pm trend ≤ −5.8 % (GH-44) |
| also out | a takeover TARGET's gap-up (GH-36) | — |
| PF − 1 (2021 … 09-04) | ≈ 0.76 (the +3 % gate; GH-33) | ≈ 0.68 |
| features rejected | trade size, price, a wider window (GH-34), the price slope (GH-40), the volume slope (GH-41), the gap (GH-32) | the pm rate (GH-38/44), the not-falling book (GH-43) |

⏭ Before the Oms build: rvol_pm to the DECISION time (now to 09:29:59; GH-33's note); the daily P&L correlation with the other books.

## GH-46 — rvol measured to the DECISION (09:25) (2026-12-24, user: "do the rvol fix")

`gaphv_features.py` now writes `pm_vol25` (the premarket shares 04:00–09:25, the other features' window); rv25 = pm_vol25 / the 60-session
median volume. Against the census rvol (to 09:29:59): median ratio 0.961 (U0930) / 0.945 (D0930), p10 0.86 / 0.82; 581 of 12,221 U0930 and
1,038 of 13,749 D0930 trades fall below their floor at 09:25. `scripts/equity/gaphv_rvol25.py` → `data/equity/gaphv/rvol25.md` (GH-45's rules,
earnings out by the 8-K; trades/yr · PF − 1, 2016–20 / 2021 … 09-04 / held out):

| rule | rvol to 09:29:59 | **rvol to 09:25** |
|---|---|---|
| U0930, score ≥ +3 % (refit on the rvol used) | 280 · +1.41 / 813 · +0.78 / 697 · +0.61 | 265 · +1.37 / 792 · **+0.79** / 680 · +0.61 |
| D0930, falling + one of three | 85 · +1.31 / 256 · +0.68 / 373 · +1.05 | 82 · +1.28 / 246 · **+0.70** / 363 · +0.97 |

The rules don't change: 3–5 % fewer trades, the same PF − 1. D0930's rvol condition becomes rv25 > **1.28** (the falling book's 2016–20 top
third, was 1.35 on the census rvol). **The production constants: `research/models/gapfader/gaphv_open_rules.json`** — U0930's score (rv25,
pm volat, pm rate, pm pos: coefficients, clips, means, s.d., the +3 % gate) and D0930's thresholds.

## GH-47 — when to measure rvol (09:25 / 09:27:55 / 09:29:25), and the books by listing (2026-12-24, user: "We could in fact measure them up to 9:27:55. Alternatively, we could even enter using LOO orders at up to 9:29:25")

`scripts/equity/gaphv_open_timing.py` (build → `pm_vol_ends.parquet`; report → `data/equity/gaphv/open_timing.md`); each rule refit / re-cut on its
own rvol (GH-46's procedure). PF − 1, 2016–20 / 2021 … 09-04 / held out:

| rvol to | U0930 +3 % gate | D0930 falling + one of three (its rvol cut) |
|---|---|---|
| 09:25 | +1.37 / +0.79 / +0.61 | +1.28 / +0.70 / +0.97 (1.28) |
| 09:27:55 (a MOO before the 09:28 cutoff) | +1.36 / +0.79 / +0.55 | +1.27 / +0.66 / +1.18 (1.32) |
| 09:29:25 (an LOO before Nasdaq's 09:29:30) | +1.39 / +0.78 / +0.59 | +1.29 / +0.68 / +0.93 (1.34) |

The measurement time doesn't matter — the choice is the ORDER's. **By listing** (the 2026-10-17 snapshot; known for 62 % / 66 % of the trades,
the rest delisted since): 2021 … 09-04, U0930 Nasdaq 439 trades/yr · PF − 1 +0.71, NYSE 38 · +1.32, NYSE American 31 · +2.51; D0930 Nasdaq
141 · +0.62, NYSE 12, NYSE American 6 — both books are ~85 % Nasdaq. → an LOO at 09:29:25 (v4's machinery and cutoff) covers the bulk; NYSE
and NYSE American need their own cutoffs (NYSE's open is often late, GF-107e; IBKR's NYSE American auction price is 0, GapFader XASE note).

## GH-48 — the LOO at 09:29:25, priced off the last premarket price (2026-12-24, user: "LOO at 09:29:25 … on all the venues … we don't need to bother with auction prices … just use the current price and enter a LOO 3-5% below it to get filled")

`scripts/equity/gaphv_loo_fill.py` → `data/equity/gaphv/loo_fill.md`: the decided books (GH-46, rvol to 09:25), an LOO SELL SHORT at p × (1 − w), p = the
last 1 s VWAP at or before 09:29:25, filled when the official open ≥ the limit. The open vs p (median / p5 / p1): U0930 −0.00 / −2.00 / −3.53 %,
D0930 +0.00 / −2.60 / −5.45 % — the premarket price IS the open for these names.

| w | U0930 filled · missed: n · PF − 1 · mean | D0930 filled · missed |
|---|---|---|
| 2 % | 95.0 % · 295 · +0.73 · +3.50 | 91.6 % · 157 · +0.25 · +1.31 |
| 3 % | 98.4 % · 95 · −0.01 · −0.08 | 95.9 % · 77 · +0.18 · +1.10 |
| **4 %** | **99.3 %** · 44 · **−0.41 · −5.24** | **98.1 %** · 36 · **−0.33 · −2.62** |
| 5 % | 99.5 % · 27 · −0.62 · −9.07 | 98.9 % · 21 · −0.32 · −2.49 |
| 6 % | 99.7 % · 16 · −0.56 · −6.47 | 99.4 % · 11 · −0.36 · −4.10 |

From 4 % the trades the limit misses are LOSERS (an open far below the premarket price is the stock that bounces) — the limit filters as well as
protects; the filled book's PF − 1 is unchanged (U0930 2021 … +0.81, D0930 +0.73). → **w = 4 %**. ⚠ the official open (census) stands in for the
cross print; a big imbalance can fill an LOO partially — check live.

## GH-49 — IBKR borrow for the decided opening shorts (2026-12-24, user: "test the borrows on the GapFader HV systems")

`scripts/equity/gaphv_borrow_signals.py` (the GH-45/46 books, rvol to 09:25, as a signal list) → `borrow_check.py --system file`
(1,913 iBorrowDesk units, account 3) → `scripts/equity/gaphv_borrow_report.py` → `data/equity/gaphv/borrow.md`.
Same-day covers: no IBKR fee, so availability alone. `known` = D's ~08:50 snapshot (else the previous close): known before the 09:29:25 LOO.

- 7,734 trades: data for 6,837 (88 %); no line 678 (mostly delisted), not requestable 146, no data 73.
- **About 3/4 of the trades are borrowable** (≥ \$5k known at 08:50): U0930 76 %, D0930 77 % (2021 … 09-04). When shares are there they
  are deep: median \$390k (U0930) and \$285k (D0930) known.
- **No selection against the edge**: the borrowable trades' PF − 1 equals or beats the whole book's — U0930 +0.86 vs +0.78 (not
  borrowable +0.61), D0930 +0.72 vs +0.72 (2021 … 09-04). Held out U0930 +0.46 borrowable vs +1.65 not (114 / 55 trades: noise).
- **Size does not bind**: PF − 1 of the borrowable book is flat from ≥ \$1k to ≥ \$50k (U0930 +0.88 … +0.90, D0930 +0.72 … +0.70); the
  share drops only from 78 % to 69 % (U0930), 81 % to 67 % (D0930).
- Every year 2021–26 is 65–80 % borrowable with the edge intact.
- (The `low` column is 0 % before 2021: the old iBorrowDesk data has no intraday low; ignore it there.)

→ Borrow costs the books about a quarter of their trades and none of their edge. In production the ETB names go to Alpaca and the
rest to IBKR when it shows shares at 08:50; expect ~75 % of the signals traded.

## GH-50 — the capped cover on the volatility stop: no real cover changes (2026-12-25, user)

User: *"add the cap to VolatilityStop. We'll have to make sure that the cap doesn't break any of the existing triggers."* The cap of dawnfader_results.md §49ac: the cover never pays more than L × (1 + 20 % × 2^(min since the fire / 20)).
The stop fires on volatility, not on a price level, so L = the 1 s VWAP of the second that fired (the OMS's `VolatilityStop` signal price).
The model: capped = the \$5k VWAP of the seconds at or below the cap, to the close; uncapped = the studies' \$5k VWAP.
Script: `scripts/equity/volstop_capcover.py`; output: `data/equity/gaphv/volstop_capcover.md`.

| book (the ruled stop, GH-13g) | fires | covers changed | Σ % uncapped → capped |
|---|---|---|---|
| U0930 | 192 | 0 | −883.0 → −883.0 |
| D0930 | 437 | 1 (an artifact) | +1,637.5 → +1,691.5 |
| GF-107n gap-up short | 11 | 0 | +101.8 → +101.8 |

- **No real cover is changed.** Across the 640 fires, the uncapped cover over the trigger price is p50 1.000, p90 1.015, p99 1.063. The largest real one is 1.074.
- **The halts.** ZJYL 12-18/19/20 and PGHL 09-10/09-18/11-26 all covered within 1–129 s, under the cap. ZJYL 12-18 fired at 10:13:36, just after halt 4's reopen, and covered at 12.736 one second later, before halt 5.
- **The one change, TBLT 2020-04-15 (D0930), is an artifact.** Its fire at 09:41:33 came from 250 correction-10 CANCEL records priced 0.57–0.74, with the real tape at 1.27. A second batch followed at 09:42:56. The stop should not have fired, and the capped "cover" at 0.508 is cancel prints too.
- ⚠ This is the third case of cancel records in the 1 s bars (BIYA 11:00:50, POM). The cap has a failure mode here: a trigger price set by fake low prints puts the cap below the real market. TBLT's cap would not have reached 1.27 for about 45 min.
  - → Drop `correction` ≠ 0 from the bars, both in research and in the OMS feed.
  - ⭐ **User ruling 2026-12-29: KEEP the correction-coded prints** (*"keeping the correction coded prints shows us what would have actually
    happened while we were trading live"*): the bars stay as the live feed sees them; TBLT-type false fires are part of the modelled result.

## GH-51 — U1000's trade selection on the production exits (2026-12-29, user: "the gap up system hasn't been worked on recently … we were using loose gates at the time and could probably do better with stricter trade selection")

`scripts/equity/gaphv_u1000_feats.py` → `data/equity/gaphv/u1000_feats.md`, the book `u1000_book.parquet`. U1000 (gap ≥ +4 %, rvol30 ≥ 1),
eligible when z > −2 and the 09:30 volatility EWMA has not fired before 10:00; short the 10:00 \$5k VWAP; GH-24's exits (that EWMA after
10:00 · V30 · BAR from 11:00 · out at 15:30; V30 = `stops.bv1000`). `entry10.parquet` rebuilt to 12-23 (39,955 rows). PF − 1, 2016–20 /
2021 … 09-04 / held out 09-05 … 12-23:

- **The book is weak**: 8,213 / 13,776 / 473 trades, PF − 1 **+0.16 / +0.21 / +0.00**. Exits: the level stop 62 %, 15:30 38 %, the
  volatility stop < 1 % (the eligibility already removes the days it would catch).
- **What separates it** (the top quintile, cut on 2016–20): rvol30 ≥ 4.2 +0.53 / +0.46 / +0.31; pm rate +0.54 / +0.45 / +0.19; traded
  seconds 09:30–10:00 +0.39 / +0.44 / +0.24; pm rvol +0.68 / +0.38 / +0.08; falling from the open into 10:00 (≤ −4.3 %) +0.59 / +0.44 / +0.11;
  volat30 / range30 Q5 +0.37…0.46 in the first two eras, ~0 held out. Low quintiles of the volume measures are ≤ 0. The gap, z, er30,
  inten30, the high's minute: flat.
- rvol30 × the open → 10:00 move: high rvol and falling +0.67 / +0.46 / −0.08 (64 held out); low rvol ≈ 0 whatever the move.
- ⭐ **The edge lives on U0930's days**: U1000 on the stock-days GH-45's U0930 rule trades PF − 1 **+0.81 / +0.51 / −0.04** (983 / 3,567 / 147);
  on the other days **+0.01 / +0.04 / +0.04** (7,230 / 10,209 / 326). The volume features above are largely U0930's score (rvol, pm rate)
  again: U1000 as a separate book adds little beyond a second entry into the names U0930 already shorts.

## GH-52 — U1000 outside U0930's days: volume after the open is WORSE; only the fade from the open works (2026-12-29, user: "Is there a class of trades on U1000 that doesn't pass the U0930 gates, but does well regardless. Maybe those trade in which the volume comes in after 9:30?")

`scripts/equity/gaphv_u1000_late.py` → `data/equity/gaphv/u1000_late.md`; GH-51's book without U0930's days (7,230 / 10,209 / 326 trades, PF − 1
+0.01 / +0.04 / +0.04). `late` = ln(rvol30 / pm rvol). PF − 1, 2016–20 / 2021 … 09-04 / held out:

- **Volume arriving after the open hurts**: `late` Q1 (the volume came in the premarket) +0.23 / +0.07 / +0.49 … Q5 −0.11 / −0.04 / −0.57.
  rvol30 alone is flat (Q5 +0.16 / +0.04 / +0.28); a high pm rvol is mildly positive (T3 +0.05 … +0.15). A stock that wakes up only at
  09:30 is momentum, not a fade.
- **The one class that works: the fade from the open** — the open → 10:00 move ≤ −3.5 % (the bottom quintile): **+0.23 / +0.26 / +0.99**
  (1,446 / 1,940 / 61 trades, ~350 a year); every other quintile ≤ 0. With the volume in the premarket too (`late` T1 × run10 T1):
  +0.27 / +0.17 / +0.98 (1,112 / 2,048 / 68).
- Below the 0.5 PF − 1 bar either way.

## GH-53 — D1000 and D0930: a mostly SEPARATE book, PF − 1 ≈ 0.2, best on deep gaps that fell into the open (2026-12-29, user: "What about D1000. How does it relate to D0930?")

`scripts/equity/gaphv_d1000_feats.py` → `data/equity/gaphv/d1000_feats.md`, the book `d1000_book.parquet` (`d1000.parquet` rebuilt to 12-23).
D1000 (gap ≤ −4 %, rvol30 ≥ 1), eligible when z > −2 and the 09:30 volatility EWMA has not fired before 10:00; short the 10:00 \$5k VWAP;
GH-24's exits (that EWMA · the M2 1s break from 13:00 · out at 15:30). PF − 1 (n), 2016–20 / 2021 … 09-04 / held out:

| book | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| D1000, all | +0.22 (6,024) | +0.23 (9,449) | +0.09 (351) |
| on D0930's days (GH-45's rule) | +0.97 (285) | +0.30 (905) | +0.56 (61) |
| **the rest** | +0.17 (5,739) | +0.21 (8,544) | −0.02 (290) |
| … gap ≤ −11.2 % | +0.28 (2,291) | +0.35 (3,913) | −0.02 (150) |
| … pm trend ≤ −1.95 % (falling into the open) | +0.26 (1,105) | +0.34 (2,153) | +0.41 (64) |
| … dv60 ≥ \$14.7M | +0.16 (2,264) | +0.38 (3,026) | +0.52 (99) |
| … deep × falling | +0.29 (644) | +0.37 (1,377) | +1.01 (42) |
| … none of the three | +0.02 (1,794) | −0.02 (2,682) | −0.09 (87) |

- **Unlike U1000 (GH-51), D1000 is mostly its own book**: only 7.9 % of its trades fall on D0930's days, and the rest still earn ≈ +0.2.
- The rest's features: the deep gap and a falling premarket (D0930's own feature, GH-43/44) carry it; liquidity helps after 2021; the
  volume measures (rvol30, pm rvol, `late`, traded seconds) are flat. "None of the three" is zero.
- On D0930's days D1000 is the same name a second time (as GH-51 found for U1000).
- Still below the 0.5 PF − 1 bar except in small held-out cells.

## GH-54 — the distance from D's after-hours EWMA (DawnFader's anchor) and from D's open: no grading in the GapFader HV books (2026-12-29, user: "it's not really the distance from close to the current price that matters, but the distance from the afterhours price … I don't think we are checking whether the open is 50% or 100% up from either the afterhours price or the previous open")

`scripts/equity/gaphv_ewma.py` → `data/equity/gaphv/ewma.parquet` (D = the previous session: the 30-min-half-life volume-weighted EWMA of D's
09:30–20:00 1 s tape, §49ax; D's open / close / after-hours high; 59,433 of 59,465 events, 59 s; 259 split days dropped) →
`scripts/equity/gaphv_ewma_report.py` → `data/equity/gaphv/ewma.md`. The entry vs D's EWMA (`dew`) and vs D's open (`dop`), against the gap;
production exits; PF − 1, 2016–20 / 2021 … 09-04 / held out. Spearman ρ with the return:

| book | dew | dop | the gap |
|---|---|---|---|
| U0930 rule (GH-45) | +0.083 | +0.114 | +0.106 |
| U0930 universe | +0.050 | +0.078 | +0.076 |
| D0930 rule | −0.026 | −0.039 | −0.046 |
| D0930 universe | +0.003 | +0.011 | −0.010 |
| U1000 | +0.007 | +0.029 | +0.028 |
| D1000 | −0.013 | −0.003 | −0.041 |

- **No band structure.** U0930's rule book by dew: < 0 % +2.97 / +0.81 / +1.22 · 0–5 % +2.41 / +0.62 · 10–20 % +1.27 / +0.84 · 30–50 % +1.22 / +0.57 ·
  50–100 % +2.10 / +0.45 · ≥ 100 % +1.35 / +1.92 (36 / 85 trades) — against the book's +1.36 / +0.79 / +0.60. The universe the same (≥ 50 %:
  +1.62 / +0.42 and +1.34 / +1.91 on ~16 trades a year). D's open grades no better; D0930 / U1000 / D1000 are flat on all three.
- **Where the after hours left it** (EWMA / D's close, inside gap bands): no consistent cell; D0930 / D1000's deep gaps with a FALLING after hours
  (≤ −5 %) are the best (+0.68 / +0.45 pooled) but that is the falling-into-the-open feature GH-43/44 already uses.
- Why it differs from DawnFader: DawnFader's universe is every stock, and the +10 % gate over the EWMA is what SELECTS the spikers. These books are
  already selected by the gap and the rvol, and their premarket features (rvol, volat, rate, position, trend) carry the information.

## GH-55 — the open vs the premarket price an hour or two earlier: ⭐ U0930's FADED-FROM-07:30 trades are its best (2026-12-29, user: "What about the price an hour or two before the open relative to it?")

`scripts/equity/gaphv_pm_marks.py` → `data/equity/gaphv/pm_marks.parquet` (the last 1 s VWAP before 07:30 / 08:30 / 09:00 / 09:25 and the hour's
shares before each; 59,139 events, 29 s) → `scripts/equity/gaphv_pm_marks_report.py` → `data/equity/gaphv/pm_marks.md` (the bands). m0730 = the
entry / the 07:30 price − 1, counted only when the stock traded in the hour before 07:30. GH-54's books and exits. PF − 1 (n):

| book | the entry vs 07:30 | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|---|
| U0930 rule | **≤ −5 % (faded from 07:30)** | **+2.04 (252)** | **+1.20 (739)** | **+2.16 (35)** |
| U0930 rule | −5 … +10 % | +1.14 (470) | +0.74 (2,397) | +0.04 (107) |
| U0930 rule | ≥ +10 % (ran into the open) | +1.04 (271) | +0.79 (1,088) | +1.43 (53) |
| U0930 rule | stale at 07:30 | +1.97 (169) | +0.18 (245) | −0.70 (5) |
| U0930 NOT rule | ≤ −5 % | +0.24 (126) | +0.29 (214) | −0.29 (11) |
| U1000 | ≤ −5 % | +0.64 (1,015) | +0.39 (2,103) | +0.22 (80) |
| U1000 | −5 … +10 % | +0.07 (3,946) | +0.18 (7,524) | +0.14 (230) |
| D0930 rule | ≤ −5 % | +1.02 (255) | +0.79 (880) | +1.42 (64) |
| D0930 universe | ≤ −5 % / −5 … +10 % | +0.57 / +0.10 | +0.29 / +0.14 | +0.42 / +0.58 |
| D1000 | ≤ −5 % / −5 … +10 % | +0.36 / −0.01 | +0.25 / +0.19 | +0.17 / +0.04 |

- **U0930: the gap-up whose premarket spike is already fading by the open** (the open ≥ 5 % under the 07:30 price; 17 % of the rule book,
  ~130 trades a year) beats the rest of the rule book in every era (+2.04 / +1.20 / +2.16 vs +1.21 / +0.72 / +0.38). The relation is U-shaped
  (≥ +10 % is the book's average, the middle is the weakest), which is why the Spearman ρ is small (+0.036). It is an interaction: outside
  the rule the fade adds nothing (+0.24 / +0.29). 08:30 and 09:00 show the same shape, weaker.
- U1000's fade class (GH-52's open → 10:00 fall) reappears from 07:30 (+0.64 / +0.39 / +0.22); the gap-down books prefer a falling premarket,
  which GH-43/44's falling rule already uses (85 % of D0930's rule book is ≤ −5 % from 07:30).
- → a candidate SIZE TILT for U0930 (like GH-42's × 2 on business news): × 2 when the open is ≥ 5 % under the 07:30 price. Not yet checked
  against the business-news tilt's overlap or against the score's pm pos / pm trend.

## GH-56 — a premarket EWMA (half-life 1 … 3 h, 04:00 → 09:29:25) instead of the 07:30 price: blunter (2026-12-29, user: "Let's try using an EWMA with a 2h half-life instead starting from 4 ET. We can also try 2.5h, 3h, 1h and 1.5h.")

`scripts/equity/gaphv_pm_ewma.py` → `data/equity/gaphv/pm_ewma.parquet` (Σ w·v·p / Σ w·v of the 1 s bars 04:00 … 09:29:25, w = 2^(−(09:29:25 − t) / h);
58,736 events, 29 s) → `scripts/equity/gaphv_pm_ewma_report.py` → `data/equity/gaphv/pm_ewma.md`. PF − 1 (n), 2016–20 / 2021 … 09-04 / held out:

| U0930 rule | ≤ −5 % under the anchor | −5 … +10 % | ≥ +10 % |
|---|---|---|---|
| the 07:30 price (GH-55) | **+2.04 (252) / +1.20 (739) / +2.16 (35)** | +1.14 / +0.74 / +0.04 | +1.04 / +0.79 / +1.43 |
| EWMA 1 h | +1.96 (273) / +1.05 (1,158) / +0.46 (50) | +1.33 / +0.67 / +0.77 | +0.41 (44) / +1.41 (103) / +0.05 (9) |
| EWMA 2 h | +1.77 (300) / +1.05 (1,355) / +0.78 (61) | +1.38 / +0.64 / +0.53 | +0.31 / +1.56 / +0.39 |
| EWMA 3 h | +1.74 (308) / +1.00 (1,418) / +0.79 (63) | +1.39 / +0.65 / +0.52 | +0.34 / +1.59 / +0.39 |

- **The half-life hardly matters** (1 h … 3 h within ±0.1 in every cell, every book): the weights are VOLUME weights, and the premarket's
  volume piles up after 08:00, so every one of these EWMAs sits near the last hour's VWAP. The ≥ +10 % group shrinks to ~15 trades a year.
- **For U0930 the 07:30 price separates better**: its faded group is smaller (1,026 vs ~1,700 trades) and stronger in every era; the EWMA's
  faded group is diluted with ordinary late-premarket dips. U1000 / D0930 / D1000 are the same either way (U1000 ≤ −5 %: +0.63 / +0.48 / +0.03
  on the 2 h EWMA vs +0.64 / +0.39 / +0.22 on 07:30).
- → the feature is "where the stock was EARLY in the premarket", which a volume-weighted EWMA to 09:29 cannot see. Untried: an EWMA that ENDS
  at 07:30 / 08:00, or a time-weighted one.

## GH-57 — EWMAs that end EARLY, and time-weighted ones: none beats the plain 07:30 price (2026-12-29, user: "Let's try those")

`scripts/equity/gaphv_pm_ewma2.py` → `data/equity/gaphv/pm_ewma2.parquet` (volume-weighted EWMAs ending at 07:30 / 08:00, h = 1 / 2 h; time-weighted
EWMAs — the last price held over clock time — ending at 07:30 / 08:00 (h 2 h) and at 09:29:25 (h 1 / 2 / 3 h); 33 s) →
`scripts/equity/gaphv_pm_ewma2_report.py` → `data/equity/gaphv/pm_ewma2.md` (every book). U0930's rule book, the entry ≥ 5 % UNDER the anchor
(PF − 1 (n), 2016–20 / 2021 … 09-04 / held out; the rest of the rule book ≈ +1.2 / +0.7 / +0.4):

| anchor | the faded group |
|---|---|
| **the 07:30 price (GH-55)** | +2.04 (252) / **+1.20 (739)** / +2.16 (35) |
| volume EWMA to 07:30, 1 h / 2 h | +2.03 (295) / +0.99 (1,138) / +3.17 (53) · +2.09 / +1.01 / +2.35 |
| volume EWMA to 08:00, 1 h / 2 h | +2.40 (328) / +0.98 (1,206) / +1.58 (56) · +2.36 / +0.97 / +1.23 |
| time EWMA to 07:30, 2 h | +2.87 (226) / +0.82 (716) / +2.99 (30) |
| time EWMA to 08:00, 2 h | +2.97 (242) / +0.99 (680) / +2.73 (29) |
| time EWMA to 09:29:25, 1 / 2 / 3 h | +1.40 … +1.94 / +0.92 … +1.02 / +4.97 … +5.86 (13–16) |

- The early-ending EWMAs reproduce the 07:30 effect (they are its smoothed versions) but are not better: in 2021 … 09-04, the largest era,
  every one is +0.82 … +1.02 against the price's +1.20. The time-weighted ones are the strongest in 2016–20 and the weakest after.
- The time-weighted EWMA to the decision is as blunt as GH-56's volume-weighted one: the anchor must stop EARLY.
- U1000 / D0930 / D1000: the same as GH-55 for every anchor (U1000's faded group +0.45 … +0.77 / +0.33 … +0.43).
- → keep the 07:30 price (the last 1 s VWAP before 07:30, the stock trading in the hour before) as the anchor of GH-55's tilt.
- **Sanity check (user: "try the 7:30 EWMA with a 5m half life … Also try the 1m half life")**: the volume-weighted EWMA ending at 07:30 with
  h = 1 min / 5 min is the 07:30 price (median |difference| 0.10 % / 0.32 %, p90 0.8 % / 1.7 %; 1 h: 0.79 % / 3.6 %). U0930's rule book, faded
  ≥ 5 %: 1 m +2.03 (250) / +1.17 (753) / +2.17 (33), 5 m +2.19 (260) / +1.14 (805) / +3.13 (33) vs the price's +2.04 / +1.20 / +2.16; every other book
  the same. (The EWMAs also cover the stocks silent in the hour before 07:30 — 95 % vs 93 %.) Either is the production anchor.

## GH-58 — the anchors at a MATCHED trade count: the 1 h EWMA to 07:30 equals or beats the price (2026-12-29, user: "The reason the 1h EWMA might be doing worse is simply because it ends up being higher on average than the 1m one. How would it do if we controlled for trade count?")

`scripts/equity/gaphv_pm_anchor_matched.py` → `data/equity/gaphv/pm_anchor_matched.md` (every book). Each anchor's faded group = the same share of the
book as the 07:30 price's ≤ −5 % group, at its own threshold. U0930's rule book (17.6 % faded; PF − 1 (n), 2016–20 / 2021 … 09-04 / held out):

| anchor | threshold | faded | the rest |
|---|---|---|---|
| the 07:30 price | ≤ −5.0 % | +2.04 (252) / +1.20 (739) / +2.16 (35) | +1.21 / +0.72 / +0.38 |
| vol EWMA → 07:30, 1 m / 5 m | ≤ −5.1 / −5.4 % | +2.01 / +1.16 / +2.17 · +2.04 / +1.06 / +4.06 | +1.22 / +0.72 / +0.39 |
| **vol EWMA → 07:30, 1 h** | **≤ −7.5 %** | **+2.05 (214) / +1.32 (777) / +2.35 (35)** | +1.24 / +0.70 / +0.36 |
| vol EWMA → 07:30, 2 h | ≤ −7.9 % | +2.15 (202) / +1.14 (790) / +2.19 (34) | +1.24 / +0.72 / +0.38 |
| vol EWMA → 08:00, 1 h / 2 h | ≤ −7.8 / −8.3 % | +1.93 / +1.07 / +1.55 · +1.97 / +1.18 / +1.04 | ≈ +1.25 / +0.72 / +0.45 |
| vol EWMA → 09:29:25, 1 h / 2 h | ≤ −6.5 / −7.3 % | +2.05 / +1.06 / +1.55 · +1.99 / +1.06 / +1.50 | ≈ +1.25 / +0.73 / +0.41 |
| time EWMA → 07:30 / 08:00, 2 h | ≤ −4.8 / −4.6 % | +2.82 / +0.81 / +3.43 · +2.60 / +0.99 / +2.30 | ≈ +1.15 / +0.77 / +0.39 |
| time EWMA → 09:29:25, 1 h / 3 h | ≤ −3.3 / −3.8 % | +1.91 / +0.73 / +1.97 · +2.11 / +0.91 / +2.70 | ≈ +1.22 / +0.78 / +0.43 |

- **The user is right**: GH-57's gap was mostly the count. A longer-half-life volume EWMA sits HIGHER (its threshold for the same share is −7.5 %,
  not −5 %); matched, the 1 h EWMA to 07:30 is the best anchor (+1.32 in 2021 … 09-04 vs the price's +1.20; 2016–20 and held out equal).
  Even the EWMAs to 09:29:25 recover most of it (+1.06), so GH-56's "blunt" was largely the threshold.
- The differences among the volume-weighted anchors (≈ ±0.1–0.15 on ~750 trades) are within noise; the time-weighted ones stay the weakest in
  2021+. The other books (U0930 universe, U1000, D0930, D1000) agree: matched, the anchors are interchangeable within ±0.1.
- → any volume-weighted EWMA ending at 07:30 works; the 1 h one at ≤ −7.5 % (≈ 18 % of U0930's rule book) is the marginal best.

## GH-59 — the EWMA's END TIME swept every half hour 04:30 … 09:00: 07:30–08:00 is best (2026-12-29, user: "Let's do a sweep over every half hour for both 1h and 2h EWMA to figure out which one is best. I wonder if we should be considering times earlier or later than 7:30?")

`scripts/equity/gaphv_pm_ewma_sweep.py` (build → `pm_ewma_sweep.parquet`, 58,074 events, 34 s; report → `data/equity/gaphv/pm_ewma_sweep.md`, every
book, both half-lives). GH-58's matched count. The faded group, half-life 1 h (2 h within ±0.1–0.2 at every end), PF − 1, 2016–20 / 2021 … 09-04 / held out:

| end | U0930 rule (17.6 %) | U0930 universe | U1000 | D0930 universe | D1000 |
|---|---|---|---|---|---|
| 04:30 | +4.12 / +0.75 / +2.40 | +2.06 / +0.68 / +1.44 | +0.46 / +0.31 / +0.25 | +0.27 / +0.25 / +0.47 | +0.13 / +0.18 / +0.22 |
| 05:00 | +3.18 / +0.78 / +1.20 | +1.71 / +0.76 / +0.74 | +0.36 / +0.26 / +0.40 | +0.29 / +0.28 / +0.77 | +0.16 / +0.20 / +0.19 |
| 05:30 | +2.08 / +0.83 / +1.75 | +1.19 / +0.82 / +1.33 | +0.35 / +0.30 / +0.33 | +0.29 / +0.27 / +0.72 | +0.13 / +0.22 / +0.17 |
| 06:00 | +1.85 / +0.75 / +1.68 | +1.22 / +0.74 / +1.32 | +0.38 / +0.32 / +0.30 | +0.30 / +0.27 / +0.59 | +0.12 / +0.23 / +0.18 |
| 06:30 | +2.78 / +0.79 / +1.96 | +1.43 / +0.75 / +1.37 | +0.29 / +0.32 / +0.33 | +0.38 / +0.27 / +0.57 | +0.15 / +0.22 / +0.23 |
| 07:00 | +1.91 / +0.94 / +2.00 | +1.19 / +0.80 / +1.21 | +0.38 / +0.33 / +0.37 | +0.38 / +0.28 / +0.59 | +0.25 / +0.24 / +0.13 |
| **07:30** | +2.05 / **+1.32** / +2.35 | +1.33 / **+1.15** / +2.40 | +0.69 / +0.39 / +0.17 | +0.57 / +0.30 / +0.62 | +0.35 / +0.25 / +0.12 |
| 08:00 | +1.93 / +1.07 / +1.55 | +1.44 / +1.04 / +1.47 | +0.76 / +0.41 / +0.30 | +0.58 / +0.31 / +0.37 | +0.36 / +0.27 / +0.10 |
| 08:30 | +1.82 / +0.99 / +0.67 | +1.02 / +0.93 / +0.68 | +0.82 / +0.41 / +0.07 | +0.48 / +0.29 / +0.42 | +0.35 / +0.28 / +0.16 |
| 09:00 | +2.15 / +1.02 / +0.96 | +0.99 / +0.99 / +0.96 | +0.69 / +0.48 / +0.00 | +0.49 / +0.28 / +0.52 | +0.36 / +0.26 / +0.20 |

(The rest of U0930's rule book: ≈ +1.2 / +0.75 / +0.4 at every end. Before 07:00 only 79–89 % of the trades have an EWMA at all.)

- **07:30 is the best end for U0930** in 2021 … 09-04 (the largest era: +1.32 rule, +1.15 universe) and in the held-out window, with 08:00 next.
  The early ends (04:30 / 05:00) are the strongest in 2016–20 on ~150 trades but the WEAKEST after 2020 (+0.75): not stable.
- **A STEP between 07:00 and 07:30 in every book** (U0930 rule +0.94 → +1.32, U1000 +0.38 → +0.69 in 2016–20, D0930 +0.38 → +0.57, D1000
  +0.25 → +0.35): the anchor improves once it includes 07:00–07:30. A guess, not checked: the retail brokers' premarket opens at 07:00, so the
  07:00–07:30 tape is the first broad price of the day.
- From 08:00 on the anchor drifts toward the decision's own price and the faded group weakens (U0930 held out +1.55 → +0.67 → +0.96).
- → **the anchor: the volume-weighted EWMA ending at 07:30, half-life 1 h** (≤ −7.5 % for U0930's rule book); 08:00 as the fallback.

## GH-60 — the checks on U0930's faded tilt: independent of business news, but mostly the FALLING PREMARKET TREND (2026-12-29, user: "we'll use the 1h EWMA at 7:30 as the reference point for the distance from open. Let's move on to the checks you've proposed")

`scripts/equity/gaphv_fade_checks.py` → `data/equity/gaphv/fade_checks.md`. faded = the open ≤ −7.5 % under the 1 h EWMA ending at 07:30 (GH-58/59).
U0930's rule book: faded +2.05 (214) / +1.32 (775) / +2.28 (34), not faded +1.24 / +0.70 / +0.37 (PF − 1, 2016–20 / 2021 … 09-04 / held out).

1. **Business news: independent.** Business is 9 % of the faded trades, 16 % of the rest; the fade helps inside every news class (business 35 ·
   +23.3 vs 309 · +1.47; no release 228 · +0.79 vs 1,107 · +0.58; the rest 122 · +2.15 vs 551 · +0.84). The two tilts can stack.
2. **The score and its features.** The distance correlates with pm pos (ρ +0.71) and pm trend (+0.63), not with the score (+0.12; its pm pos
   coefficient is small). Inside pm pos's bottom tercile the fade still helps (+2.77 / +1.18 / +1.75 vs +2.49 / +0.81 / +0.12). But inside
   **pm trend's bottom tercile** (the 09:25 price ≤ −4.4 % under the premarket VWAP; 46 % of it faded) it does NOT in the big era:
   faded +3.26 / +1.22 / +1.98 vs not faded +1.70 / **+1.28** / +0.85. The trend split alone:

   | U0930 rule | 2016–20 | 2021 … 09-04 | held out |
   |---|---|---|---|
   | pm trend ≤ −4.4 % (falling; ⅓ of the book) | +2.34 (337) | +1.25 (1,543) | +1.33 (64) |
   | the rest | +1.11 (825) | +0.61 (2,926) | +0.35 (136) |
   | falling, not faded | +1.70 (176) | +1.28 (839) | +0.85 (34) |
   | faded, not falling | +0.42 (53) | +2.57 (71) | +5.51 (4) |

3. **As sizing** (the unit-weighted PF − 1 · mean units · the worst day in units × %):

   | units | 2016–20 | 2021 … 09-04 | held out |
   |---|---|---|---|
   | × 1 | +1.36 · 1.00 · −104 | +0.79 · 1.00 · −166 | +0.60 · 1.00 · −61 |
   | faded × 2 | +1.44 · 1.18 · −125 | +0.85 · 1.17 · −231 | +0.77 · 1.17 · −61 |
   | falling × 2 | +1.52 · 1.29 · −143 | +0.89 · 1.35 · −275 | +0.75 · 1.32 · −77 |
   | faded or falling × 2 | +1.47 · 1.34 · −176 | +0.90 · 1.36 · −275 | +0.78 · 1.34 · −77 |
   | faded × 2 + business × 2 (max 2) | +1.44 · 1.18 · −125 | +0.88 · 1.24 · −231 | +0.80 · 1.25 · −61 |

- The faded tilt is largely the falling premarket trend that D0930's rule already uses (GH-43/44) — the same "the spike is already fading"
  fact, measured from 07:30 instead of the premarket VWAP. The trend version covers more trades (⅓ vs ⅙) at the same strength; the 07:30
  version is the sharper one held out (34 vs 64 trades, noisy). Either tilt lifts the book's PF − 1 by +0.06 … +0.17 and deepens the worst
  day (−166 → −231 / −275 in 2021 … 09-04).

## GH-61 — the 07:30 anchor in place of pm trend: WORSE for D0930's rule, a tie for U0930's tilt (2026-12-29, user: "it might make sense to replace the premarket trend feature with it" … "Let's also measure the 7:30 EWMA from 9:25 instead of the open")

`scripts/equity/gaphv_d0930_0730.py` → `data/equity/gaphv/d0930_0730.md`. e = the price / the 1 h EWMA of 04:00–07:30 − 1, from the OPEN or from the
09:25 price (pm trend's own numerator). D0930's cuts refit by the trend's own quantiles (−2.56 % = the 2016–20 universe's 20.8 % quantile → e ≤ −7.4 %;
−5.8 % = the falling book's 33.8 % → e ≤ −16.5 % / −16.3 %). trades/yr · PF − 1, 2016–20 / 2021 … 09-04 / held out:

| D0930 rule | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| **current** (trend ≤ −2.56 %, volat ≥ 10.9, one of three) | 82 · **+1.28** | 246 · **+0.70** | 363 · **+0.97** |
| 07:30 from the open, the same procedure | 74 · +0.67 | 183 · +0.58 | 253 · +0.73 |
| 07:30 from 09:25, the same procedure | 76 · +0.98 | 175 · +0.65 | 240 · +0.46 |
| the trend's falling + the 07:30 deep cut (open / 09:25) | 79 · +1.30 / +1.24 | 228 · +0.76 / +0.75 | 343 · +0.92 / +0.83 |
| current only (vs 07:30 from 09:25) | 32 · +1.28 | 113 · +0.64 | 173 · +1.74 |
| 07:30 only | 25 · +0.45 | 43 · +0.28 | 50 · +0.35 |

- **D0930: keep pm trend.** As the falling gate the 07:30 distance loses (the trades only it picks are weak: +0.45 / +0.28 / +0.35); as the
  "deep" one-of-three it ties. Measured from 09:25 it is closer to the trend (ρ +0.73 vs +0.66 from the open) and better than from the open in
  2016–20, worse held out.

| U0930 rule (the tilt) | 2016–20 | 2021 … 09-04 | held out | × 2: PF − 1 · worst day (2021 …) |
|---|---|---|---|---|
| faded from the open (≤ −7.5 %, ⅙) | +2.05 (214) | +1.32 (775) | +2.28 (34) | +0.85 · −231 |
| **faded at 09:25 (≤ −7.4 %, ⅙)** | **+2.73 (228)** | +1.27 (767) | **+4.28 (28)** | +0.85 · −231 (2016–20 +1.51, held out +0.83) |
| 09:25 distance, bottom ⅓ (≤ −3.4 %) | +2.64 (367) | +1.01 (1,416) | +1.31 (57) | +0.83 · −231 |
| pm trend ≤ −4.4 % (⅓) | +2.34 (337) | +1.25 (1,543) | +1.33 (64) | +0.89 · −275 (2016–20 +1.52, held out +0.75) |
| (× 1, no tilt) | | | | +0.79 · −166 (2016–20 +1.36, held out +0.60) |

- **U0930: from 09:25 is the better measurement** (ρ +0.97 with the open's; stronger in 2016–20 and held out). As a ⅙ tilt it ties the trend's
  ⅓ tilt on PF (+1.51 / +0.85 / +0.83 vs +1.52 / +0.89 / +0.75) with a smaller worst day (−231 vs −275); cut to the same ⅓ it is weaker than the
  trend in 2021 … (+1.01 vs +1.25). The trend and the 09:25 distance mostly pick the same trades (falling, not faded: +1.47 / +1.32 / +0.40).

⭐ **User ruling 2026-12-29:** *"let's use the 9:25 trend feature which is the distance from premarket vwap. We'll drop the 7:30 EWMA as the
distance."* → U0930's tilt: **units × 2 when pm trend ≤ −4.4 %** (the 09:25 price under the 04:00–09:25 VWAP; the rule book's 2016–20 bottom third
was the cut measured on the whole book, −4.41 %), stacking with GH-42's business × 2 (max 2). D0930's rule unchanged. The 07:30 anchor (GH-55 … 61) is not used.
⭐ **User ruling 2026-12-30:** *"Yes, let's cap them."* — a U0930 gap with both tilts (business news and pm trend ≤ −4.4 %) gets × 2, not × 4.

## GH-62 — DawnFader's LOSING-LEG days after the open: they fade, U0930 takes the liquid ones, the rest are mostly illiquid (2026-12-29, user: "those trades which have had many legs in the premarket and were losers faded nicely after the open. Do the current rules capture those adequately?")

> 🛑 **LOOKAHEAD (found 2027-01-01, GH-76c): the "losing legs" label below is NOT known at the open.** 46 % of DawnFader's legs are still
> open at 09:25 (held to the 15:00 / first-up-halt time exit), so "0 losing legs" partly SELECTS the days that did not rally after the open —
> the very return this table measures. It drops 356 days that were winning at 09:25 and lost after it. With a causal label (a leg stopped
> before 09:25 = lost; else won if every open leg is in profit at the 09:25 price): **won by 09:25** 2,728 days, open → 15:30 short PF − 1
> **+0.13** (+0.8 %; pm \$ ≥ \$10M and open ≥ \$1: +0.22, +1.8 %); **lost by 09:25** 2,950 days **+0.64** (+4.6 %; liquid +0.76, +5.4 %).
> The squeezed days fade after the open, the early winners barely do. "The cleanest fade after the open is the days DawnFader WON" is void.

`scripts/equity/gaphv_dawn_legs.py` → `data/equity/gaphv/dawn_legs.md`, `dawn_legs.parquet`. DawnFader's one-position book (§49bp, 04:00–07:00 legs with
the capped stop; 5,678 ticker-days 2020-09 … 2026-12, 9,439 legs), per day the losing legs; after the open the short from the first 09:30 1 s VWAP to
the last before 15:30 (gross, no stop, no fees), and U0930's production-exit return where the day is in its rule book:

| losing legs before 07:00 | days | DawnFader's day | open → 15:30 short (PF − 1 · mean) | in U0930's rule | U0930's production return there |
|---|---|---|---|---|---|
| 0 | 2,394 | +27.0 % | +1.54 · +5.00 % | 10 % | +5.59 · +7.23 % (239) |
| 1 | 1,962 | +0.6 % | −0.04 · −0.35 % | 15 % | +0.28 · +1.79 % (290) |
| 2 | 724 | −5.6 % | +0.30 · +2.64 % | 15 % | +1.02 · +4.49 % (110) |
| 3–4 | 462 | −16.3 % | +0.35 · +3.28 % | 15 % | +0.93 · +4.71 % (67) |
| 5+ | 136 | −37.0 % | +0.86 · +8.42 % | 12 % | +0.44 · +3.74 % (16) |

- The losing-leg days DO fade after the open (+0.30 … +0.86), the more legs the more — but the cleanest fade after the open is the days
  DawnFader WON (0 losing legs, +1.54): a fade that started in the premarket continues.
- **U0930 takes 15 % of the ≥ 2-losing-leg days** (193), and there it earns +0.93 … +1.02 (2–4 legs) — its book average or better. Of the
  rest, **84 % are not GapFader HV events at all**: open < \$1 (34 % of all), or dv60_med < \$500k. The universe-but-not-rule / event-but-not-U0930
  cases are 1 % each (23 days).
- The ones left out, open → 15:30 gross: open ≥ \$1 656 days · +0.40 · +3.60 %; open < \$1 450 · +0.21 · +2.23 %. By year (all ≥ 2-loser days)
  +0.23 … +0.52 since 2024 (~300–480 days a year). Below the 0.5 bar before fees, borrow and stops; the illiquid names' costs would take more.
- → the current rules capture the tradable part (the liquid names, through U0930). A separate "post-DawnFader open fade" on the illiquid
  rest is not worth it at these numbers.

## GH-63 — a med60 floor on the DECIDED opening books: no safety bought (2026-12-29, user: "What about using a med60 floor on the new gap open books? … some very strong squeezers that went up %200 in a gap up squeeze. Can you dig up which examples we went over when making the volatility stops?")

`scripts/equity/gaphv_med60_rule.py` → `data/equity/gaphv/med60_rule.md`. GH-7 tested the floor on the OLD loose books (GH-6's exits, no volatility
stop) and rejected it; here GH-45/46's rule books on the production exits. dv60 = the causal 60-session median dollar volume (the universe floor \$0.5M).

| floor | U0930: trades/yr (2021 …) · PF − 1 by era · Σ kept · worst · CVaR 1 % | D0930: same |
|---|---|---|
| \$0.5M (now) | 787 · +1.36 / +0.79 / +0.60 · 100 % · −106 % · −58.8 % | 241 · +1.21 / +0.70 / +1.03 · 100 % · −75 % · −50.1 % |
| \$1M | 508 · +0.94 / +0.81 / +1.42 · 59 % · −95 % · −57.5 % | 144 · +1.24 / +0.84 / +0.52 · 72 % · −75 % · −57.5 % |
| \$2M | 309 · +1.00 / +0.79 / +0.96 · 35 % · −74 % · −56.6 % | 91 · +1.34 / +0.73 / +0.97 · 45 % · −70 % · −53.7 % |
| \$5M | 167 · +0.92 / +0.91 / +0.26 · 19 % · −74 % · −49.6 % | 53 · +0.92 / +0.51 / +0.58 · 19 % · −70 % · −57.0 % |
| GH-9's cell (vol60 < 200k shares, open ≥ \$10) | 53 · +1.35 / +1.08 / −0.35 · 8 % · −84 % · −70.0 % | 16 · +3.07 / +1.97 / −0.62 · 12 % · −32 % |

- **The tail is already short**: on the production exits the worst U0930 trade is −106 % (KODK 2020-07-29, a +132 % gap) and D0930's −75 %
  (RDBX 2022-05-11); the 1 % CVaR is −59 % / −50 %, and a \$2M floor moves it only to −57 % / −54 % while dropping 2/3 of the trades and of the
  profit. The worst trades span \$0.5M … \$202M (FRC 2023-03-16 −63 %; SOPA \$6M, MLGO \$6–7M).
- **The volatility-stop examples**: PGHL 2024-11-26 (+90 % gap, halted from 09:42, "up almost 1,000 %") is in U0930's universe but NOT its rule
  (the score) — and its production exit would have been −10 % (the volatility stop at 09:42 before the halt). ZJYL 2023-12-18 (+3.5 % gap, the
  +400 % after hours) IS in the rule and makes **+56 %** (the plunge into 10:00, the stop at 10:13:36 after the halt reopen); 12-19 +21 %. The
  after-hours spike is never held (out by 15:30).
- Why it differs from DawnFader (§49bt, where a \$2M floor took the worst excursion from +2,094 % to +47 %): these books trade the REGULAR session,
  where LULD bands and halts pace the move and the volatility stop exits within minutes; DawnFader's spikes were premarket prints with no bands.
- → no floor for the opening books.

## GH-64 — the venue cutoffs, and ENTERING BEFORE THE OPEN instead of the cross (2026-12-29, user: "Yes" to the cutoffs; "one thing we should consider for these HV stocks is entering before the open instead of using the opening auction")

**The cutoffs are already known** (gapfader_results.md's exchange table, from the exchanges' rule pages; GF-45c measured Nasdaq and NYSE American live
through Lightspeed on 2026-10-20): Nasdaq LOO until **09:29:30** (later = imbalance-only); **NYSE: entry and cancel until the DMM opens the stock**
("which may occur after 9:30" — the user's 09:30:00 is the earliest, not the cutoff); NYSE American and Arca LOO until **09:29:55** (the freeze).
The Oms (L3Types.looCutoffOfListing) has Nasdaq 09:29:30 and NYSE American 09:29:55 and **no NYSE entry** (never measured live → no LOO). IBKR's
"auction price 0" on NYSE American does not matter here: GH-48 prices off the last 1 s VWAP, not the indication. ⚠ Unconfirmed: that IBKR passes a
LIMIT + OPG sent at 09:29:25 to Nasdaq / NYSE (the live journals hold only market-on-open EXITS through IBKR).

**Entering before the open** — the short at the last 1 s VWAP before 09:29:25 (or 09:25) instead of the official open, the same production exits
(PF − 1 (n), 2016–20 / 2021 … 09-04 / held out; the mean % in 2021 …):

| book | entry | 2016–20 | 2021 … 09-04 | held out | mean |
|---|---|---|---|---|---|
| U0930 | the official open (now) | +1.36 | +0.79 | +0.60 | +3.10 % |
| U0930 | the last price before 09:29:25 | +1.38 | **+0.88** | +0.49 | +3.44 % |
| U0930 | the last price before 09:25 | +1.40 | +0.86 | +0.71 | +3.37 % |
| D0930 | the official open (now) | +1.21 | +0.70 | +1.03 | +2.73 % |
| D0930 | the last price before 09:29:25 | +1.30 | **+1.00** | +0.84 | +3.71 % |
| D0930 | the last price before 09:25 | +0.95 | +0.72 | +0.80 | +2.87 % |

- The open prints a median −0.4 % (U0930) / −0.6 % (D0930) under the 09:29:25 price (p5 −5.9 / −7.4 %, p95 +5.4 %): shorting before the cross
  sells that drop, +0.34 / +0.98 % a trade in 2021 ….
- ⚠ A LAST PRICE, not a fill: the premarket spread and a maker's fill rate are not modelled (a fill sim on the 1 s tape / quotes is the next step),
  and the LOO's 4 % limit also filtered losers (GH-48), which a premarket entry would take.
- ⚠ It is an EXTENDED-HOURS short (TE_SHORT_SCALE_EXT, off): minutes of exposure before 09:30, under the margin marks IBKR applies from 04:00.

⭐ **User rulings 2026-12-29 (GH-64):** no premarket entry (*"the auction will have more liquidity so it's worth waiting another 30s for"*); assume
NYSE takes an LOO at 09:29:25 through IBKR (*"If we're wrong, we'll find that out pretty soon when the LOO orders get rejected"*) — the HV books
trade NYSE listings too (the low-volume GapFader skips NYSE because the DMM may delay the open; "these high-volume variants are based on a
different principle"), pending the venue split (GH-65).

## GH-65 — the opening books BY LISTING VENUE: NYSE has the edge (2026-12-29, user: "Let's see if when broken down by venue whether NYSE listings have an edge")

`scripts/equity/gaphv_by_listing.py` → `data/equity/gaphv/by_listing.md`. The listing from the opening cross's tape (cross_prints, 2016-08 … 2023-05-12:
tape 1 NYSE / 3 Nasdaq; Tape B was not built) else the 2026-10-17 snapshot; ~90 % of the trades placed. Production exits. PF − 1 (n) · mean:

| venue | U0930: 2016–20 · 2021 … 09-04 · held out | D0930: same |
|---|---|---|
| Nasdaq | +1.57 (943) · +0.68 (3,411) · +0.58 (192) | +1.08 (301) · +0.62 (1,057) · +0.92 (101) |
| **NYSE** | +0.15 (130) · **+1.03 (346)** · +1.45 (2) | **+3.73 (45) · +1.39 (97)** · +4.35 (6) |
| NYSE American | +8.39 (43) · +2.77 (167) · +1.55 (6) | +16.23 (8) · −0.35 (33) · −1.00 (1) |
| unknown (delisted, no cross print) | +0.86 (46) · +0.98 (545) | −1.00 (2) · +1.24 (184) |
| all | +1.36 · +0.79 · +0.60 | +1.21 · +0.70 · +1.03 |

- **NYSE listings carry the edge**, as the user expected: since 2021 ahead of Nasdaq in both books (U0930 +1.03 vs +0.68, D0930 +1.39 vs +0.62).
  U0930's 2016–20 NYSE is weak (+0.15 on 130 trades). NYSE American: strong on U0930 (+2.77 on 167), mixed on D0930 (small).
- **The DMM's late open does NOT hurt these books — the late opens are the good ones** (U0930, the cross-print era, 313 NYSE trades: opened within
  5 s −0.09, 5–60 s late +0.25, 1–5 min +1.24, ≥ 5 min +1.61; D0930 positive throughout, 82 trades). A late open is the DMM balancing a large
  imbalance — the stock in play — which is this system's setup (the low-volume GapFader's opposite case). Descriptive: the delay is not known at
  the entry; the LOO simply fills in the delayed cross.
- → the HV books trade NYSE (and NYSE American) listings. In the Oms: an XNYS entry in the LOO cutoffs (09:29:30 assumed, the user's ruling) — the
  cutoff map is shared, but GapV4 keeps its own `Listings = XNAS`, so the low-volume book is unaffected.
- ⚠ The cross-print build stopped at 2023-05-12 (out of memory reading 2023-05-15's trades); Tape B (NYSE American / Arca) was not in it.

## GH-66 — the opening shorts' daily P&L against the other books: uncorrelated, and the others hold up on the bad days (2026-12-29, GH-45's open item)

`scripts/equity/gaphv_book_corr.py` → `data/equity/gaphv/book_corr.md`. Daily P&L in units × % (the trade's return × its book weight; no trade = 0):
U0930 / D0930 (the rule books, production exits, U0930 × 2 on pm trend ≤ −4.4 %), FlushFader / LowFader / SpikeFader / Snoozer (their research
reference books × their weights), News (portfolio_trades, \$5k units). Pearson ρ, all days of the common span · the days both traded:

| | FlushFader | LowFader | SpikeFader | Snoozer | News | the other opening book |
|---|---|---|---|---|---|---|
| U0930 | +0.09 · +0.08 (1,478 days) | +0.03 · +0.10 (150) | +0.10 · +0.10 (1,053) | +0.02 · +0.00 (777) | +0.05 · +0.04 (616) | +0.12 · +0.14 (964) |
| D0930 | +0.03 · +0.02 (892) | +0.01 · +0.09 (83) | +0.04 · +0.05 (652) | +0.05 · +0.08 (484) | +0.08 · +0.11 (438) | +0.12 · +0.14 |

- **ρ ≤ 0.12 against every book** — the opening shorts are close to independent of the rest of the portfolio (and of each other).
- **On their worst 5 % days** (77 days 2020-01 … 2026-07, the opening books −77 units × % on average) the other five books together made **+29.3**
  against their usual +27.1 a day, and lost on only 18 % of those days (FlushFader +19.8 vs +16.3, SpikeFader +2.9 vs +1.7, Snoozer +3.4 vs +2.7,
  News +3.2 vs +6.2). The bad days are not shared.
- (The reference books are the research versions, not the live configs; the correlation is a property of what the systems trade, which they share.)

## GH-67 — the earnings filter's 20:05–04:00 BLIND SPOT is small (2026-12-29, the open item: the Oms runs 04:00–20:00, so the releases between are never seen)

- **The history (the 8-K, US filers)**: of the 2,525 earnings-gap trades in the two universes (their rvol floors), the first earnings 8-K landed
  04:00–09:25 for 1,173, 16:00–20:05 (the previous session's journal) for 1,323 and **20:05–04:00 for 29 (1.1 %)** — all of them 20:00–22:00 (EDGAR
  closes at 22:00). By year 0–2.4 %; 2025–26 0.3–0.5 %.
- **The foreign issuers the 8-K misses** (6-K filers release overnight, ~01:00–03:00 ET): RTPR's archive 2026-11-20 … 12-24 has 1,666 earnings-titled
  releases published 16:00 → 09:25, of which 163 in the blind window; 29 of those are on tickers of our gap universe, and most are false hits
  (dividends, a trial result, foreign namesakes of US tickers — RTPR's tickers span markets: SAM = Starcore, SUN = Stardust …). The real ones are a
  handful of ADRs (GOTU, EH, VALN, CMBT, CDLR) — and **none of them was a U0930 / D0930 event the next morning**.
- → about 1 % of the earnings gaps slip through. Worth fixing only cheaply: at 04:00 back-fill RTPR's list (`/feed/articles`, newest first) from 20:00
  and run those items through the news pipeline before the 09:25 decision (the 12-24 plan's "backfill source for the overnight session").

## GH-68 — LONG HALTS (≥ 30 min) by liquidity, and whether our books got out first ⚠ UNDERCOUNTED — being rerun (user 2026-12-29: "didn't the ZJYL's last halt open up more than 100%?": the scan's ACTIVE rule missed every CHAINED halt — ZJYL +72 % / +360 %, TCGL +69 % / +100 % — and the news BURST halts, PRPO +288 %; the numbers below are the first version's) (2026-12-29, user: "check if trading stocks with high 60d dollar volume makes these long gap halts less likely … take every halt of 30 minutes or more in the GapFader HV and SpikeFader books")

`scripts/equity/long_halts.py` → `data/equity/long_halts.parquet` (every regular-hours silence ≥ 30 min after ≥ 60 traded seconds in the 600 s
before, all tickers, 2016-08 … 2026-12; 44,986 events, 5 min) → `scripts/equity/long_halts_report.py` → `data/equity/long_halts.md`. Artifacts
dropped: early-close days, minutes with ≥ 10 tickers silent at once (feed / exchange events), 2024-06-03 (NYSE's band glitch: BRK.A "$185").
A HALT = a reopen ≥ ±10 % (or none). Over 12.8M common-stock / ADR ticker-days (open ≥ \$1):

| dv60 | halts per 10,000 days | reopen UP ≥ +30 % per 10,000 | ≥ +100 % |
|---|---|---|---|
| < \$0.5M | 0.6 | 0.13 (44) | 0 |
| \$0.5–2M | 0.2 | 0.05 (9) | 1 — PGHL +413 % |
| \$2–10M | 0.2 | 0.03 (9) | 0 |
| \$10–50M | 0.2 | 0.004 (1) | 0 |
| ≥ \$50M | 0.1 | 0.008 (2) | 0 |

- **A big reopen jump is rare, and rarer with liquidity**: 65 jumps of +30 % or more in 10 years; ≥ +100 % only PGHL (\$0.5–2M dv60, 124k shares
  a day). Above \$10M dv60, three in 5.2M ticker-days, the largest +53 % (BIIB 2021-06-07, the aducanumab approval). By share volume the same
  (< 100k shares 0.08 per 10,000 → ≥ 1M 0.02).
- **Our books rarely meet one** (a long halt after the entry): U0930 2 of 5,867 trades (1 out before it), D0930 1 of 1,867 (MXL 2023-07-26, +24 %),
  U1000 7 of 23,312 (1 out; the caught +22 % … −87 %), D1000 5 of 16,643 (2 out; +19 … +24 %), SpikeFader 5 of 3,067 (4 out; the 1 caught a −40 %
  drop — a short's gain). The worst caught reopen against a short: **+24 %**.
- ⚠ **The halt that never reopens**: LFIN 2018-04-06 (U0930 / U1000; halted 10:01 at \$28.19, no later bar — delisted from the exchange): a short is
  stuck with no exit. NBRV 2019-08-19 (halted 14:28 → next open +23 %), ACB 2026-08-11 (+1 %).

### GH-68b — the RERUN with chained and burst halts (2026-12-29)

`scripts/equity/long_halts.py` now also counts a silence ≥ 30 min after a BURST (≥ 10 traded seconds in the 60 s before) or CHAINED onto a previous
halt's reopen (within 600 s, trading densely since) — the first version missed ZJYL's +72 % / +360 %, TCGL's +69 % / +100 % and PRPO's +288 %
(v1 kept as `long_halts_v1.parquet`). Same report (`data/equity/long_halts.md`):

| dv60 | halts per 10,000 days | reopen UP ≥ +30 % per 10,000 | ≥ +100 % |
|---|---|---|---|
| < \$0.5M | 3.6 | 0.29 (95) | 3 |
| \$0.5–2M | 0.4 | 0.10 (17) | 4 — PGHL +413 %, ZJYL +360 %, ORIS 2024-12-05 +164 % … |
| \$2–10M | 0.3 | 0.05 (14) | 2 — NERV 2020-03-12 +164 %, TCGL +100 % |
| \$10–50M | 0.2 | 0.02 (5) | 1 — KTOS 2020-03-16 +102 % (⚠ likely a bad print: \$5.50 against ~\$11 that day) |
| ≥ \$50M | 0.1 | 0.01 (3) | 1 — **NYCB 2024-03-06 +136 %** (\$94.6M dv60, 10.8M shares: halted \$1.86, reopened \$4.39 on the rescue financing) |

- The +30 % reopen rate falls ~30× from the thinnest band to the most liquid (by share volume 0.20 → 0.02–0.03), but no band is immune (NYCB).
- **Our books:** U0930 4 long halts after entry (2 out before; the caught: LFIN, never reopened · PSTV −51 %), D0930 1 (MXL +24 %), U1000 10 (3 out; worst
  +22 %), D1000 5 (2 out; worst +24 %), SpikeFader 8 (4 out; the 4 caught all fell 40–55 %: a short's gains). None of the ≥ +100 % reopens hit a trade;
  the worst caught against a short is still **+24 %**.

## GH-69 — EVERY halt gap (≥ 4 min) by length and liquidity, on the 30 s grid (2026-12-29, user: "are we not counting the halts of 5m? … group the 1s bars into 30s ones on the grid and just count the gaps")

`scripts/equity/halt_gaps_grid.py` (≥ 8 empty 30 s slots after an active / burst / chained stretch; 1.53M gaps, 23 min) →
`scripts/equity/halt_gaps_report.py` → `data/equity/halt_gaps.md`. 622,223 gaps that reopened (artifacts out as GH-68b). Per gap length: n · the
median |reopen jump| · p99 · the share reopening ≥ +30 % · the largest:

| gap | all stocks | ≥ \$10M dv60 |
|---|---|---|
| 4–6 min (the 5-min LULD pause) | 276,124 · 0.3 % · 7 % · 0.00 % · +114 % | 14,665 · ≤ 0.6 % · 7–13 % · 0.01–0.13 % |
| 6–11 (one extension) | 198,856 · 0.3 % · 11 % · 0.01 % · +75 % | 2,795 · 13–17 % p99 · 0.08–0.42 % |
| 11–16 | 62,695 · 0.4 % · 11 % · 0.00 % · +52 % | 249 · 0 % ≥ +30 % |
| 16–30 | 52,372 · 0.5 % · 13 % · 0.06 % · +60 % | 202 · up to 1.79 % |
| 30–60 | 21,923 · 0.5 % · 11 % · 0.35 % · +114 % | 147 · 1.1–1.8 % |
| 60–120 | 7,360 · 0.3 % · 21 % · 0.48 % · +127 % | 53 · up to 6.45 % |
| ≥ 120 | 2,893 · 0.2 % · 10 % · 0.31 % · +413 % | 26 · up to 10 % (NYCB +136 %) |

- **The 5-minute pauses are safe almost always**: p99 |jump| 7 %, 0.003 % reopen ≥ +30 % — but not never: FRGI 2020-03-20 +114 % (4.5 min),
  WAL 2023-05-04 +68 % (\$128M dv60, the regional-bank week), SRPT 2016-09-19 +59 % (the approval), NOK 2021-01-27 +48 % (the meme squeeze).
- **The risk grows with the halt's length**: ≥ +30 % reopens 0.00–0.06 % of halts under 30 min, 0.3–0.5 % from 30 min on; in the \$0.5–2M band a
  ≥ 120 min halt's p99 is +377 % (PGHL, ZJYL).
- **Liquid names halt rarely, but when they do it is news, and the jump is larger**: in the ≥ \$10M bands the share of ≥ +30 % reopens is HIGHER per
  halt than in the thin bands (5-min pauses 0.01–0.13 % vs 0.00 %; 60–120 min 6 % vs 0.3 %) — per ticker-day they stay the rarest (GH-68b).

## ⭐ GH-70 — EARNINGS-LED gaps in the decided opening shorts: the 8-K is the filter, not the news label (2026-12-30, user: "how positive setups like earnings-led breakouts behave. I think if the stock is gapping up on record earnings we should likely avoid shorting it")

`scripts/equity/gaphv_earn_quality.py` → `data/equity/gaphv/earn_quality.md` (+ `earn_quality.parquet`). GH-45/46's rule books (rvol to 09:25,
production exits) rebuilt WITH the earnings gaps put back (the U0930 score fit unchanged), every trade tagged by the earnings' timing (the Item
2.02 8-K), the release's content (the earnings pass's Haiku facts: record revenue claimed, revenue growth, guidance, gross margin; NewsWare /
Benzinga 2023-09-08 … 2026-11-27), the causal sales breakout (data/v2/quarterly_revenue) and what the live filter (the news label) sees.
PF − 1 (trades, mean %).

| 2023-09 … 2026-11 | U0930 | D0930 |
|---|---|---|
| REAL earnings (an 8-K and an earnings-labelled release in (D−1 16:00, D 09:25]) | **−0.26** (99, −1.56; −0.42 w/o the top 3) | +0.12 (95; −0.08 w/o the top 3) |
| an earnings LABEL, no 8-K (excluded by a label filter, kept by research) | **+4.51** (53, +7.46; +3.02 w/o the top 3) | +0.16 (34) |
| an 8-K, no earnings-labelled release in our news files | +1.43 (52) | +6.08 (33) |
| the decided book (no 8-K) | +0.87 (2,220) | +0.69 (824) |

- **Real earnings gaps are bad shorts** — the stock is re-rated (GH-36's finding, now on the decided rules). Keep them out.
- **The content does not sharpen it**: among the earnings gaps, record revenue claimed +0.75 (9) and revenue growth ≥ +50 % +1.18 (23) FADED;
  growth 0 … +50 % −0.43 (13), gross margin up −0.78 (11) did not. Too small and against the hypothesis' direction: no content gate.
- **The label-only "earnings" are hype**: microcaps' results / preliminary releases and foreign issuers (6-K, no 8-K): MULN, WBUY, XPON, GORO, MLGO,
  CHOW. For U0930 the best shorts in the book. ⇒ **the live filter must be the Item 2.02 8-K** (as research), NOT the news pipeline's event type.
- **The session after an 8-K** (U0930, 2021 … 09-04): +0.04 (52) against the book's +0.79; 2–5 sessions after +1.17 (129), 6–20 after +1.12
  (520) — the day-2 continuation gap does not fade.
- The sales breakout: Massive's filing dates start in 2025 — buckets of 1 … 26 trades, no conclusion.

**⭐ Decided (user 2026-12-30): both books exclude an Item 2.02 8-K in (D−1 16:00, D 09:25]; U0930 also excludes the session after an
8-K** (an 8-K accepted in the previous session — after its 16:00 it belongs to D itself). The day-after rule removes ~10 trades a year:

| trades/yr · PF − 1 · mean % | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| U0930, the 8-K today out (GH-46) | 265 · +1.37 · +4.67 | 792 · +0.79 · +3.12 | 680 · +0.61 · +2.47 |
| **U0930, + the session after an 8-K out** | 263 · +1.37 · +4.67 | 782 · +0.80 · +3.16 | 680 · +0.61 · +2.47 |
| D0930, the 8-K today out | 82 · +1.28 · +4.01 | 246 · +0.70 · +2.74 | 363 · +0.97 · +3.28 |

Rejected for now: excluding only when the 8-K AND the label agree (keeps the +1.43 / +6.08 rows, but ~85 trades and our news files' coverage).
⏭ The Oms: the EDGAR poll already reads every new filing — parse the 8-K's ITEM numbers (2.02) per ticker; the 20:00–04:00 filings by a
backfill from EDGAR at the start (GH-67's blind spot, the 8-K's side).

## GH-71 — the pins for the Oms (2026-12-30, the build's chunk 2)

`scripts/equity/gaphv_open_pins.py` → `models/gapfader/gaphv_open_pins.json`: 200 U0930 events (rv25 ≥ 0.5; half at random, half from
the score's tails and the +3 % gate's neighbourhood) with their four features and research's score from `gaphv_open_rules.json`, and 200
D0930 events (rv25 ≥ 0.25; 100 falling, 100 not) with the rule's two parts. The Oms (`TradingEdge.Oms/Engine/GapHv.fs`) matches all 400
(the score within 1e-9). Its 09:25 book journals every candidate's decision; no order yet.

## GH-72 — OVERFIT CHECKS on the opening shorts: D0930's cutoffs are robust, its "one of three" is partly a pick on 2021+ (2027-01-01, user: "I am a bit suspicious about D0930 in particular and I am wondering if we could do some overfit checks?")

`scripts/equity/gaphv_overfit.py` → `data/equity/gaphv/overfit.md`. The rules as decided (GH-46 reproduced: D0930 82 · +1.28 / 246 · +0.70 /
363 · +0.97; U0930 265 · +1.37 / 792 · +0.79 / 680 · +0.61; trades/yr · PF − 1, 2016–20 / 2021 … 09-04 / held out). ⚠ 2021 … 09-04 is where
D0930's features and its "any one of three" were CHOSEN (GH-44, the post-2021 tables): only 09-05 … 12-23 is untouched (≈ 110 trades).
The derived tables (exits, features, pm_marks) are still the pre-fix 1 s bars' (the cancel records in): rebuild the chain to register it.

1. **The decision at 09:25** (the Oms's gap price, not the official open): 94 of 1,867 D0930 trades drop, PF − 1 unchanged (+0.71 on
   2021 … 09-04); U0930 the same (+0.79). The names the Oms ADDS (past ±2 % at 09:25, not at the open) are outside the census (open gaps ≥ 2 %
   only) — unmeasured; a census from 1 % would settle it.
2. **One cutoff at a time** — every D0930 cutoff sits on a plateau: moved 30–50 % either way, 2021 … 09-04 PF − 1 stays +0.57 … +0.81.
   **The pm volat floor (10.9 bp) is inert** (0 … 18 bp: the same trades and PF — the other conditions imply it). Each "one of" condition
   can be switched off alone without loss (pm volat > 57 off +0.67, rv25 > 1.28 off +0.77, trend ≤ −5.8 % off +0.73): the union drops the
   falling names low on all three, no single condition carries it. U0930's gate is a smooth gradient (none +0.59 … +3 % +0.79 … +6 % +0.96),
   no spike at +3 %.
3. **Walk-forward** (the recipe — D0930's quantiles, U0930's OLS — re-derived each year on everything before it, traded in that year):
   2021 … 12-23 D0930 **221 · +0.73** against the decided cutoffs' 252 · +0.72; U0930 **604 · +0.84** against 786 · +0.78. The recipe, not
   the numbers, carries it. The cutoffs drift with the premarket's volatility (D0930 trend −2.65 % → −3.22 %, volat floor 10.9 → 15 bp,
   rv25 top third 1.31 → 1.68 by 2026); U0930's pm volat coefficient falls 1.46 → 0.66, pm rate's rises 0.73 → 1.02.
4. **Controls** — D0930: all 2,288 "any one of three" rules over the falling book (13 premarket features × top / bottom third): the chosen
   ranks 99th on 2016–20 and **60th on 2021+**, but the eras' rankings barely agree (Spearman **+0.25**) and **the top 20 on 2016–20 earn the
   median rule's +0.52 on 2021+** (the falling book +0.51): a pick on 2016–20 alone buys nothing. Random 66 % subsets of the falling book:
   p99 +0.66 (the chosen +0.71). **Held out**: falling book +0.71 (148 trades), the chosen **+0.93**, every rule's median +0.67, the top 20
   on 2016–20 +0.74, the top 20 on 2021+ +0.82. U0930: random 57 % subsets of the 2021+ pool p99 +0.70 (the score +0.78).
5. **D0930 step by step**, 2021 … 12-23, day-clustered bootstrap (5 … 95 %): the pool +0.33 (+0.24 … +0.43) → + pm volat floor +0.34
   (gain −0.00 … +0.02) → **+ falling +0.51** (gain +0.05 … +0.31; P ≤ 0 0.7 %) → + one of three +0.72 (gain +0.10 … +0.33; on the era it
   was chosen on). Year by year the one-of-three beats the falling book in 8 of 11 years (2021 +0.89 vs +0.30, 2023 +0.27 vs +0.43).

→ **D0930 is not a knife-edge fit**: the cutoffs are plateaus, the yearly-refit recipe matches them, and FALLING is the robust core. The
"one of three" is real but smaller than its +0.70: the family of such rules is worth about the falling book on 2021+, and ours was picked
with 2021+ in view; the untouched months (+0.93 vs +0.71) support it on thin data. A fair forward PF − 1 ≈ **0.55–0.65** (the units are
0.70). **U0930 passes** every check. ⚠ Don't chase the top 2021+ rules (all hold "the deepest third of the gap"): the same selection error.

<details>
<summary>The run report — `data/equity/gaphv/overfit.md` — click to expand</summary>

**`data/equity/gaphv/overfit.md`**

**GH-72 Overfit checks on the opening shorts (D0930, U0930)**

trades/yr · PF − 1, production exits, gross; earnings gaps out. 2021 … 09-04 is where the features and the combination were chosen;
only "held out" (09-05 … 12-23) is untouched.

**0 The rules as decided (GH-46's reproduction)**

| rule | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| D0930 pool (gap ≤ −2 %, rv25 ≥ 0.25) | 618 · +0.34 | 1341 · +0.33 | 1573 · +0.44 |
| **D0930 as decided** | 82 · +1.28 | 246 · +0.70 | 363 · +0.97 |
| U0930 pool (rv25 ≥ 0.5) | 620 · +1.03 | 1379 · +0.59 | 1223 · +0.55 |
| **U0930 score ≥ +3 %** | 265 · +1.37 | 792 · +0.79 | 680 · +0.61 |

**1 The decision at 09:25 (the Oms's gap price)**

| rule | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| D0930, the gap at the open (research) | 82 · +1.28 | 246 · +0.70 | 363 · +0.97 |
| D0930, the gap at 09:25 (the Oms; within the census) | 80 · +1.32 | 232 · +0.71 | 347 · +0.93 |
| the trades the 09:25 gap DROPS (open ≤ −2 %, 09:25 > −2 %) | 2 · +0.15 | 14 · +0.53 | 17 · +2.67 |
| U0930 +3 %, the gap at the open | 265 · +1.37 | 792 · +0.79 | 680 · +0.61 |
| U0930 +3 %, the gap at 09:25 and p0925 ≥ \$1 | 260 · +1.34 | 766 · +0.79 | 653 · +0.64 |
| the trades the 09:25 gap drops | 5 · +6.90 | 26 · +0.72 | 27 · -0.06 |

94 of 1,867 D0930 trades drop. The names the Oms ADDS (past the cutoff at 09:25 but not at the open) are outside the census.

**2 One cutoff at a time (the others as decided; ⭐ = decided)**

**gap_max** — the gap at most

| value | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| -2.00% ⭐ | 82 · +1.28 | 246 · +0.70 | 363 · +0.97 |
| -3.00% | 80 · +1.30 | 229 · +0.70 | 320 · +1.16 |
| -4.00% | 77 · +1.22 | 212 · +0.69 | 300 · +0.97 |
| -5.00% | 75 · +1.19 | 201 · +0.73 | 277 · +1.30 |
| -7.00% | 68 · +1.00 | 175 · +0.75 | 253 · +1.54 |

**rv_floor** — rv25 at least

| value | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| 0.1 | 108 · +1.44 | 319 · +0.62 | 450 · +0.78 |
| 0.15 | 95 · +1.48 | 287 · +0.63 | 410 · +0.78 |
| 0.25 ⭐ | 82 · +1.28 | 246 · +0.70 | 363 · +0.97 |
| 0.35 | 72 · +1.40 | 222 · +0.69 | 343 · +1.01 |
| 0.5 | 63 · +1.49 | 199 · +0.68 | 293 · +0.76 |
| 0.75 | 54 · +1.31 | 172 · +0.70 | 280 · +0.63 |
| 1 | 48 · +1.29 | 154 · +0.65 | 240 · +0.71 |

**trend_max** — FALLING: pm trend at most

| value | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| -1.00% | 115 · +0.99 | 337 · +0.57 | 477 · +0.79 |
| -1.50% | 100 · +1.07 | 305 · +0.63 | 447 · +1.09 |
| -2.00% | 92 · +1.17 | 275 · +0.62 | 403 · +1.02 |
| -2.56% ⭐ | 82 · +1.28 | 246 · +0.70 | 363 · +0.97 |
| -3.00% | 75 · +1.29 | 225 · +0.74 | 337 · +0.92 |
| -3.50% | 67 · +1.21 | 205 · +0.81 | 307 · +0.81 |
| -4.00% | 61 · +1.25 | 185 · +0.72 | 283 · +0.70 |
| -5.00% | 51 · +1.43 | 156 · +0.80 | 223 · +0.44 |

**volat_min** — pm volat at least (bp)

| value | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| 0 | 82 · +1.28 | 247 · +0.70 | 363 · +0.97 |
| 5 | 82 · +1.28 | 247 · +0.70 | 363 · +0.97 |
| 8 | 82 · +1.28 | 246 · +0.70 | 363 · +0.97 |
| 10.9 ⭐ | 82 · +1.28 | 246 · +0.70 | 363 · +0.97 |
| 14 | 82 · +1.26 | 244 · +0.70 | 363 · +0.97 |
| 18 | 81 · +1.30 | 241 · +0.70 | 363 · +0.97 |
| 25 | 78 · +1.34 | 222 · +0.74 | 340 · +0.90 |

**volat_hi** — one of: pm volat above (bp; ∞ = that condition off)

| value | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| 35 | 101 · +1.09 | 297 · +0.63 | 437 · +1.05 |
| 45 | 90 · +1.23 | 268 · +0.67 | 407 · +1.01 |
| 57 ⭐ | 82 · +1.28 | 246 · +0.70 | 363 · +0.97 |
| 70 | 78 · +1.30 | 232 · +0.68 | 347 · +0.90 |
| 85 | 73 · +1.21 | 221 · +0.67 | 340 · +0.86 |
| 100 | 71 · +1.24 | 216 · +0.67 | 330 · +0.79 |
| inf | 67 · +1.15 | 204 · +0.67 | 310 · +0.64 |

**rv_hi** — one of: rv25 above

| value | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| 0.8 | 92 · +1.12 | 271 · +0.61 | 403 · +0.75 |
| 1 | 86 · +1.21 | 257 · +0.67 | 387 · +0.79 |
| 1.28232 ⭐ | 82 · +1.28 | 246 · +0.70 | 363 · +0.97 |
| 1.6 | 78 · +1.23 | 236 · +0.68 | 340 · +1.03 |
| 2 | 76 · +1.19 | 226 · +0.70 | 337 · +1.07 |
| 3 | 70 · +1.10 | 211 · +0.69 | 333 · +1.03 |
| inf | 63 · +1.25 | 190 · +0.77 | 303 · +0.84 |

**trend_lo** — one of: pm trend at most (−∞ = off)

| value | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| -4.00% | 100 · +1.12 | 292 · +0.57 | 400 · +0.98 |
| -5.00% | 87 · +1.26 | 261 · +0.66 | 377 · +0.93 |
| -5.80% ⭐ | 82 · +1.28 | 246 · +0.70 | 363 · +0.97 |
| -7.00% | 79 · +1.29 | 232 · +0.70 | 343 · +0.87 |
| -8.00% | 77 · +1.35 | 225 · +0.74 | 333 · +0.76 |
| -10.00% | 75 · +1.30 | 219 · +0.70 | 323 · +0.83 |
| -inf | 73 · +1.31 | 214 · +0.73 | 310 · +0.96 |

**U0930's gate** (score ≥ g %)

| gate | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| none | 620 · +1.03 | 1379 · +0.59 | 1223 · +0.55 |
| +0 % | 569 · +1.04 | 1311 · +0.60 | 1150 · +0.56 |
| +1 % | 499 · +1.13 | 1229 · +0.62 | 1037 · +0.57 |
| +2 % | 394 · +1.25 | 1048 · +0.69 | 900 · +0.56 |
| +2.5 % | 333 · +1.35 | 930 · +0.73 | 777 · +0.55 |
| +3 % ⭐ | 265 · +1.37 | 792 · +0.79 | 680 · +0.61 |
| +3.5 % | 210 · +1.34 | 662 · +0.83 | 603 · +0.56 |
| +4 % | 157 · +1.30 | 549 · +0.83 | 533 · +0.68 |
| +5 % | 85 · +1.38 | 370 · +0.85 | 407 · +0.99 |
| +6 % | 40 · +1.21 | 242 · +0.96 | 280 · +0.83 |

**3 Walk-forward: the recipe re-run on everything before year Y, traded in Y**

D0930 (the cutoffs fitted each year; "decided" = the fixed 2016–20 cutoffs; trades · PF − 1 in Y):

| Y | trend_max | volat_min | volat_hi | rv_hi | trend_lo | walk-forward | decided | the falling book (walk-fwd) | the pool |
|---|---|---|---|---|---|---|---|---|---|
| 2017 | -1.34% | 7.0 | 53 | 1.39 | -5.06% | 75 · +0.68 | 54 · +0.87 | 127 · +0.61 | 485 · +0.11 |
| 2018 | -1.80% | 7.5 | 56 | 1.44 | -5.57% | 67 · +1.03 | 63 · +0.98 | 116 · +1.01 | 467 · +0.31 |
| 2019 | -2.14% | 8.2 | 54 | 1.42 | -5.62% | 77 · +1.29 | 67 · +1.45 | 113 · +1.31 | 490 · +0.57 |
| 2020 | -2.28% | 8.5 | 58 | 1.46 | -5.76% | 158 · +1.56 | 159 · +1.59 | 306 · +0.98 | 1099 · +0.42 |
| 2021 | -2.65% | 10.9 | 58 | 1.31 | -5.94% | 258 · +0.85 | 270 · +0.89 | 480 · +0.29 | 2117 · +0.32 |
| 2022 | -2.83% | 13.0 | 53 | 1.32 | -5.78% | 177 · +0.57 | 182 · +0.53 | 243 · +0.40 | 956 · +0.21 |
| 2023 | -2.96% | 13.7 | 54 | 1.43 | -6.05% | 149 · +0.29 | 158 · +0.27 | 200 · +0.38 | 815 · +0.35 |
| 2024 | -3.01% | 14.0 | 55 | 1.56 | -6.27% | 168 · +1.48 | 195 · +1.02 | 243 · +0.84 | 1100 · +0.25 |
| 2025 | -3.07% | 14.1 | 57 | 1.56 | -6.43% | 287 · +0.77 | 339 · +0.87 | 394 · +0.75 | 1549 · +0.44 |
| 2026 | -3.22% | 15.0 | 61 | 1.68 | -6.88% | 280 · +0.69 | 360 · +0.70 | 421 · +0.57 | 1552 · +0.38 |

2021 … 12-23 walk-forward: 221 · +0.73 (trades/yr · PF − 1); the decided cutoffs: 252 · +0.72

The recipe on 2016–20 itself gives: trend_max -0.02654, volat_min 10.88, volat_hi 57.95, rv_hi 1.307, trend_lo -0.0594 (decided: 57, 1.28, −5.8 %, −2.56 %, 10.9)

U0930 (the OLS refit each year, gate +3 %):

| Y | b_rv | b_volat | b_rate | b_pos | walk-forward | decided | the pool |
|---|---|---|---|---|---|---|---|
| 2017 | -1.24 | +1.14 | -1.20 | -0.76 | 181 · +1.11 | 115 · +1.57 | 428 · +1.01 |
| 2018 | -0.03 | +1.73 | +0.47 | -0.69 | 201 · +1.55 | 105 · +1.71 | 383 · +1.10 |
| 2019 | +0.26 | +1.52 | +0.42 | -1.04 | 219 · +1.49 | 166 · +1.62 | 406 · +0.88 |
| 2020 | +0.50 | +1.46 | +0.73 | -1.00 | 929 · +1.22 | 744 · +1.27 | 1394 · +1.05 |
| 2021 | +0.86 | +1.26 | +0.79 | -0.67 | 1471 · +0.90 | 1471 · +0.90 | 2518 · +0.78 |
| 2022 | +0.64 | +0.89 | +0.99 | -0.52 | 406 · +0.42 | 509 · +0.39 | 887 · +0.36 |
| 2023 | +0.47 | +0.78 | +1.00 | -0.53 | 237 · +0.50 | 375 · +0.53 | 701 · +0.33 |
| 2024 | +0.39 | +0.72 | +1.02 | -0.63 | 388 · +1.02 | 587 · +0.74 | 1053 · +0.40 |
| 2025 | +0.49 | +0.66 | +1.04 | -0.67 | 599 · +1.12 | 952 · +1.02 | 1661 · +0.77 |
| 2026 | +0.57 | +0.66 | +1.02 | -0.59 | 511 · +0.83 | 806 · +0.76 | 1380 · +0.55 |

2021 … 12-23 walk-forward: 604 · +0.84; the decided model: 786 · +0.78

**4 Controls**

D0930: 2,288 "any one of three" rules over the falling book (13 premarket features × top / bottom third, 2016–20 cuts).

The chosen (pm volat top · rv25 top · pm trend bottom): keeps 66%, PF − 1 2016–20 +1.29, 2021+ +0.71
— rank 99 of 2,288 on 2016–20, 60 on 2021+.
Spearman of the rules' 2016–20 vs 2021+ PF − 1: +0.25. The top 20 on 2016–20 earn a median +0.52 on 2021+ (all rules: median +0.52; p90 +0.64; the falling book itself +0.51).

The top 10 on 2021+:

| rule | kept | 2016–20 | 2021+ |
|---|---|---|---|
| pm_inten top · pm_tsize top · negap top | 41% | +1.02 | +0.84 |
| pm_volat top · pm_inten top · negap top | 52% | +0.97 | +0.84 |
| pm_volat top · pm_tsize top · negap top | 51% | +1.01 | +0.84 |
| pm_nb bottom · pm_inten top · negap top | 49% | +0.96 | +0.83 |
| pm_volat top · pm_nb bottom · negap top | 55% | +1.01 | +0.82 |
| pm_inten top · pm_retail bottom · negap top | 42% | +1.02 | +0.80 |
| pm_volat top · rv25 top · negap top | 63% | +1.13 | +0.79 |
| pm_volat top · pm_retail bottom · negap top | 52% | +1.11 | +0.79 |
| pm_volat top · ldv bottom · negap top | 63% | +1.14 | +0.79 |
| pm_volat top · pm_pos bottom · pm_nb bottom | 58% | +1.06 | +0.78 |

The top 10 on 2016–20, and what they did after:

| rule | kept | 2016–20 | 2021+ |
|---|---|---|---|
| pm_pos top · pm_tsize bottom · negap bottom | 88% | +1.72 | +0.49 |
| pm_pos top · pm_tsize bottom · pm_retail top | 88% | +1.53 | +0.53 |
| pm_volat bottom · pm_pos top · pm_tsize bottom | 88% | +1.51 | +0.49 |
| pm_pos top · pm_tsize bottom · ldv bottom | 87% | +1.49 | +0.54 |
| pm_rate bottom · pm_pos top · pm_tsize bottom | 89% | +1.49 | +0.52 |
| pm_rate bottom · pm_tsize bottom · negap bottom | 88% | +1.47 | +0.50 |
| pm_pos top · lpx top · negap bottom | 76% | +1.47 | +0.46 |
| pm_pos top · pm_nb top · pm_inten bottom | 83% | +1.46 | +0.48 |
| pm_pos top · pm_inten bottom · pm_tsize bottom | 89% | +1.46 | +0.54 |
| pm_volat top · pm_pos top · pm_retail top | 76% | +1.44 | +0.57 |
HELD OUT (09-05 … 12-23, the only untouched months; the falling book +0.71 on 148 trades): the chosen +0.93; every rule median +0.67; the top 20 on 2016–20 +0.74; the top 20 on 2021 … 12-23 (a pick like ours) +0.82.


Random 66% subsets of the falling book (2,000), 2021+: PF − 1 median +0.51, p95 +0.63, p99 +0.66 (the chosen +0.71).

U0930: random 57% subsets of the 2021+ pool (2,000): PF − 1 median +0.59, p95 +0.67, p99 +0.70.
U0930: the score refit on SHUFFLED 2016–20 returns (200), gated at +3 %, on 2021+: PF − 1 median +0.63, p95 +1.03 (kept a median 25%); the real score +0.78 (kept 57%); the pool +0.59.

**5 D0930 step by step**

| step | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| the pool (gap ≤ −2 %, rv25 ≥ 0.25) | -0.05 (179) | +0.11 (485) | +0.31 (467) | +0.57 (490) | +0.42 (1099) | +0.32 (2117) | +0.21 (956) | +0.35 (815) | +0.25 (1100) | +0.44 (1549) | +0.38 (1552) |
| + pm volat ≥ 10.9 bp | +0.15 (108) | +0.12 (322) | +0.39 (362) | +0.66 (383) | +0.42 (1000) | +0.30 (1926) | +0.23 (871) | +0.39 (728) | +0.29 (963) | +0.42 (1440) | +0.38 (1453) |
| + falling (pm trend ≤ −2.56 %) | +1.20 (24) | +0.47 (77) | +1.05 (95) | +1.38 (93) | +1.07 (273) | +0.30 (499) | +0.34 (268) | +0.43 (230) | +0.70 (289) | +0.80 (463) | +0.53 (523) |
| + one of three (as decided) | +0.93 (20) | +0.87 (54) | +0.98 (63) | +1.45 (67) | +1.59 (159) | +0.89 (270) | +0.53 (182) | +0.27 (158) | +1.02 (195) | +0.87 (339) | +0.70 (360) |

Day-clustered bootstrap, 2021 … 12-23 (2,000 resamples of the days), PF − 1:

| step | point | 5 % | 95 % | the gain over the step before: 5 % … 95 % | P(gain ≤ 0) |
|---|---|---|---|---|---|
| the pool (gap ≤ −2 %, rv25 ≥ 0.25) | +0.33 | +0.24 | +0.43 | — | — |
| + pm volat ≥ 10.9 bp | +0.34 | +0.25 | +0.43 | -0.00 … +0.02 | 16.2% |
| + falling (pm trend ≤ −2.56 %) | +0.51 | +0.35 | +0.69 | +0.05 … +0.31 | 0.7% |
| + one of three (as decided) | +0.72 | +0.49 | +0.98 | +0.10 … +0.33 | 0.1% |

</details>

## GH-73 — the gap shorts on RVOL ALONE, the floor's sanity check, the premarket z-score (2027-01-01, user: "If we omitted all the other features but the premarket rvol, would this system still be profitable with perhaps just the volatility stop?" … "How would a system that shorts all the gaps below the rvol floor of 0.25 do?" … "have we ever tested the premarket z score as a feature?")

`scripts/equity/gaphv_wide.py` → `data/equity/gaphv/wide.parquet` (983,928 open gaps ≥ ±2 %, dv60 ≥ \$500k, open ≥ \$1, ANY rvol; rv25, p0925,
pm trend, VW z's, pm retail, D's after-hours EWMA, r_hold / r_vs = the open short held to 15:30 / with GapV4's volatility stop; validated: the stop
= volstop6 on 99.99 %, the EWMA = GH-54's) → `gaphv_wide_report.py` → `wide.md`. PF − 1, 2016–20 / 2021 … 09-04, earnings out, r_vs:

| rv25 floor | gap-downs | gap-ups |
|---|---|---|
| none | +0.06 / **−0.16** | +0.14 / +0.26 |
| 0.25 | +0.35 / +0.32 (1,349 trades/yr) | +0.56 / +0.36 |
| 0.5 | +0.37 / +0.42 | +0.66 / +0.49 (1,383/yr) |
| 1 | +0.39 / +0.47 | +0.83 / +0.55 |

- **rvol alone carries both sides**, rising with the floor; the volatility stop adds little over holding to 15:30. D0930's full rules (246/yr +0.70)
  buy PF by cutting the trades to a fifth.
- **The sanity check passes, and explains the lost symmetry**: low-rvol gap-DOWNS short at a loss (rv25 < 0.05: −0.20 on 2021+), low-rvol gap-UPS
  short positively (+0.28) — the low-volume symmetric fade (GapFader's). At high volume: short both sides. Two regimes, not one.
- **The z-score grades both pools the way a CONTINUATION reading predicts**: U0930 pool Q1/Q2 (below the premarket mean) +1.64 / +0.81 and
  +0.89 / +0.70, Q5 +0.41 / +0.16; D0930 pool Q1–Q3 ≈ +0.5 / +0.4 vs Q4–Q5 ≈ +0.12. Spearman with pm trend +0.88 … +0.93 (the same information;
  pm trend concentrates it in its bottom fifth). z60 (the last hour) is weaker. pm retail: mixed (many zero-retail names break the quintiles).
- D's after-hours EWMA distance: no DawnFader-like effect on the gap universe (low-rvol gap-ups 20–50 % above it −0.10 / −0.17); rvol selects.

## GH-74 — the opening short WITHOUT a gap (2027-01-01, user: "Let's build the no-gap universe first")

`scripts/equity/gaphv_nogap.py` (the census's daily universe, |gap| < 2 %; a full-market premarket scan; rv25 ≥ 0.1, dv60 ≥ \$500k, open ≥ \$1;
17,998 events) → `gaphv_nogap_report.py` → `nogap.md`. **The gap is not needed**: rv25 [0.25, 0.5) +0.49 / +0.38, [1, 2) +0.83 / +0.87
(r_vs); low rvol [0.1, 0.25) +0.18 / +0.13. Inside rv25 ≥ 0.25 the most-falling pm trend fifth is best in all three periods (+0.87 / +0.79 /
held out +1.00), the low z's beat the top, higher retail share is better, below D's after-hours EWMA is best. ⚠ The held-out months flatter
any short (low rvol +1.25 there).

## GH-75 — the previous day's HIGH / LOW (2027-01-01, user: "I wonder if distance from previous day's high or low has any effect?")

`scripts/equity/gaphv_prevrange.py` → `prevrange.md` (D−1's REGULAR-session high / low — daily_adjusted's bar matches the 09:30–16:00 1 s
extremes for 89 % of tickers — on today's share scale, vs the 09:25 price). **The distance alone grades nothing** (gap-ups above yesterday's high:
every band +0.4 … +1.0; gap-downs below the low: no order). **With a FADING premarket (pm trend's bottom 40 %) it is the best cell of every pool —
the FAILED BREAKOUT**: gap-ups above yesterday's high & fading +0.94 / +0.69 (held out +1.23) vs not fading +0.50 / +0.29; gap-downs below
yesterday's low & fading +0.69 / +0.52 vs **not fading −0.01 / +0.11** (~380 trades/yr D0930 could drop); no-gap outside & fading +0.87 / +0.57.

## GH-62b–d — DawnFader's days after the open: the liquidity floors, the premarket dollar volume, and the legs COUNTED TO THE OPEN (2027-01-01)

`gaphv_dawn_floors.py` (GH-62b: dv60 and the \$1 open for all 5,678 days), `gaphv_dawn_pmdv.py` (GH-62c: premarket \$ 04:00–09:25),
`gaphv_dawn_causal.py` (GH-62d). ⚠ GH-62b/c's "WON" tables are VOID (the lookahead label, the GH-62 banner); what stands:
- **Premarket \$ grades the after-open short over ALL DawnFader days** (open ≥ \$1): ≥ \$10M 2,673 days +0.55 · +4.0 %, \$5–10M −0.16, \$1–2M
  −0.47; Spearman pm \$ ~ o2x +0.22 vs dv60's +0.03 — the intraday liquidity measure, not the 60-day median.
- **GH-62d, causal: the losing legs BY 09:25** (stopped at a loss, or open under water at the 09:25 price) grade it MONOTONICALLY — liquid
  (pm \$ ≥ \$10M, open ≥ \$1), open → 15:30: 0 +0.22 (938 days) · 1 +0.59 · 2 +0.78 · 3–4 **+1.45** (281, +7.6 %) · 5+ +0.90; the stopped legs
  alone 0 / 1 / 2 / 3+ = +0.20 / +0.64 / +0.79 / +1.23. **The squeezed-into-the-open names fade** (§49e's finding), the early winners barely
  (2025–26: −0.10 / −0.08). By DawnFader's pre-open P&L: U-shaped (Σ ≤ −50 %: 47 days +3.12 · +19.8 %; flat 0…+10 %: +0.14; +20…+50 %: +0.89).
  ⚠ The volatility stop halves it (r_vs: 0 / 1 / 2 / 3–4 = +0.14 / +0.36 / +0.50 / +0.58): the exit needs its own study.
- On the liquid DawnFader days the price features are U-SHAPED, both tails good: the move since 07:00 Q1 +1.37 … Q3 +0.22 … Q5 +0.65; the
  07:00–09:25 slope Q1 +1.49; the drop from the early high Q1 +1.04 — Spearman ≈ 0. ⏭ absolute-move features.

## GH-76 — GENERALIZING "DawnFader won" (2027-01-01, user: "replace this with a dollar volume floor during 4-7 ET and then a z score or a price slope from that point to the open … Maybe we could also add a bar count floor" … "we shouldn't add a floor directly … calculate the features and filter them posthoc")

`gaphv_early.py` (the features on wide ∪ no-gap — ⚠ inherits their dv60 / \$1 build floors: 17 % of DawnFader's days; `early.md` is a liquid-
subset check only) → **`gaphv_early_all.py`** (every CS / ADRC stock-day with premarket \$ ≥ \$100k — below DawnFader's smallest day, \$228k —
and NO other floor: 1,514,620 events, 5,508 of DawnFader's 5,678 days; dv60, the open, the gap stored as features) + **`gaphv_early_add.py`**
(D's after-hours EWMA, dew_hi = the early high over it, rehi7 = the 07:00–09:25 max over the early high, retr / retr07 = the rebound after it)
→ `gaphv_early_all_report.py` / `gaphv_early_add_report.py` → `early_all.md`, `early_add.md`. DawnFader's own days for reference (p5 / median):
dv0407 \$1.3M / \$10M, 1 s bars 04:00–07:00 1,131 / 5,031, 30 s slots 91 / 355, premarket \$ \$1.6M / \$18M; the won days are the SMALLER spikes.
- The plain fade measures do not separate won / lost (r7 −4.2 % vs −3.8 %; only dd_hi, ρ −0.27); the no-re-spike ones do (rehi7 ρ −0.38: 1 % of
  the won took out the early high, 27 % of the lost; retr ρ −0.30).
- As selectors they reach only PF − 1 ≈ +0.4 (EARLY = dv0407 ≥ \$1M & ≥ 1,000 bars, open ≥ \$1, pm \$ ≥ \$10M: +0.24; + the spike dew_hi ≥ +10 %
  +0.36 · +2.5 %; + no re-spike + a small rebound +0.42 · +2.6 %, 383/yr) — against "A+"'s +2.11, which turned out to be the LOOKAHEAD (GH-62's
  banner): the generalization was right, the benchmark was not. Inside the spike cell the names that RE-SPIKED short best (+0.62 · +4.8 %).
⏭ the squeeze count as a plain feature (new 20 m highs after the first stalled high); |move| features; the inverse DawnFader (longs after a
stalled 20 m low, 3 sd stop capped at 20 %).

<details>
<summary>The run reports — `data/equity/gaphv/` wide.md, nogap.md, prevrange.md, dawn_floors.md, dawn_pmdv.md, dawn_causal.md, early.md, early_all.md, early_add.md — click to expand</summary>

**`data/equity/gaphv/wide.md`** (GH-73)

**GH-73 The gap shorts on rvol alone, the floor's sanity check, the premarket z-score**

983,928 gap events (open gaps ≥ ±2 %, dv60 ≥ \$500k, open ≥ \$1), 70,370 earnings gaps out. Cells: trades/yr · PF − 1 · mean %, gross, short from the official open.

**0 Validation against the old books**

- the volatility stop's second vs volstop6 (pinf_a700_b500) on 59,465 shared events: 99.99% identical (fired in either: 1,022)
- D's after-hours EWMA vs GH-54's (ewma.parquet) on 59,174 shared events: median |ratio − 1| 0.00e+00, 0.02% off by > 0.1 %
- the production trades held to 15:30 (no stop, no level): r_hold vs r_prod on 17,493: median |diff| 0.0000 pp, 100.0% exact (1 s bars rebuilt without the cancel records since)

**1 Gaps DOWN (gap ≤ −2 %): rvol alone**

**rv25 bucket, the volatility stop + 15:30**

| rv25 | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| [0, 0.05) | 28,652 · +0.04 · +0.07 | 42,554 · -0.20 · -0.35 | 54,497 · +0.26 · +0.39 |
| [0.05, 0.1) | 751 · +0.28 · +0.54 | 2,100 · -0.09 · -0.21 | 3,370 · +0.59 · +1.00 |
| [0.1, 0.25) | 576 · +0.16 · +0.36 | 1,429 · +0.04 · +0.12 | 1,787 · +0.42 · +1.00 |
| [0.25, 0.5) | 254 · +0.31 · +0.75 | 584 · +0.17 · +0.53 | 667 · +0.65 · +1.64 |
| [0.5, 1) | 164 · +0.34 · +0.82 | 357 · +0.34 · +1.09 | 413 · +0.36 · +1.30 |
| [1, 2) | 108 · +0.26 · +0.71 | 196 · +0.40 · +1.45 | 190 · +0.44 · +1.25 |
| [2, inf) | 94 · +0.53 · +1.49 | 212 · +0.52 · +2.15 | 323 · +0.35 · +1.43 |

**rv25 bucket, held to 15:30**

| rv25 | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| [0, 0.05) | 28,652 · +0.04 · +0.07 | 42,554 · -0.20 · -0.35 | 54,497 · +0.26 · +0.39 |
| [0.05, 0.1) | 751 · +0.22 · +0.45 | 2,100 · -0.08 · -0.20 | 3,370 · +0.60 · +1.04 |
| [0.1, 0.25) | 576 · +0.16 · +0.38 | 1,429 · +0.03 · +0.07 | 1,787 · +0.43 · +1.06 |
| [0.25, 0.5) | 254 · +0.34 · +0.80 | 584 · +0.18 · +0.56 | 667 · +0.81 · +1.90 |
| [0.5, 1) | 164 · +0.38 · +0.89 | 357 · +0.31 · +1.01 | 413 · +0.41 · +1.46 |
| [1, 2) | 108 · +0.32 · +0.85 | 196 · +0.29 · +1.12 | 190 · +0.44 · +1.25 |
| [2, inf) | 94 · +0.52 · +1.49 | 212 · +0.44 · +1.96 | 323 · +0.68 · +2.53 |

**rv25 floor (≥), the volatility stop + 15:30**

| floor | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| 0 | 30,599 · +0.06 · +0.10 | 47,432 · -0.16 · -0.29 | 61,247 · +0.30 · +0.47 |
| 0.1 | 1,196 · +0.26 · +0.63 | 2,778 · +0.19 · +0.58 | 3,380 · +0.44 · +1.22 |
| 0.25 | 620 · +0.35 · +0.88 | 1,349 · +0.32 · +1.07 | 1,593 · +0.46 · +1.46 |
| 0.5 | 366 · +0.37 · +0.96 | 765 · +0.42 · +1.47 | 927 · +0.37 · +1.34 |
| 1 | 202 · +0.39 · +1.08 | 408 · +0.47 · +1.81 | 513 · +0.38 · +1.36 |
| 2 | 94 · +0.53 · +1.49 | 212 · +0.52 · +2.15 | 323 · +0.35 · +1.43 |

**2 Gaps UP (gap ≥ +2 %): rvol alone**

**rv25 bucket, the volatility stop + 15:30**

| rv25 | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| [0, 0.05) | 35,231 · +0.11 · +0.17 | 46,501 · +0.28 · +0.39 | 57,513 · +0.13 · +0.18 |
| [0.05, 0.1) | 1,185 · +0.18 · +0.38 | 2,814 · +0.05 · +0.12 | 3,983 · +0.35 · +0.65 |
| [0.1, 0.25) | 864 · +0.13 · +0.34 | 1,930 · +0.06 · +0.17 | 1,923 · +0.21 · +0.52 |
| [0.25, 0.5) | 383 · +0.36 · +1.03 | 733 · +0.08 · +0.28 | 653 · +0.23 · +0.74 |
| [0.5, 1) | 237 · +0.37 · +1.25 | 445 · +0.31 · +1.03 | 413 · +0.39 · +1.25 |
| [1, 2) | 160 · +0.92 · +2.73 | 293 · +0.40 · +1.44 | 173 · -0.04 · -0.19 |
| [2, inf) | 225 · +0.79 · +3.12 | 645 · +0.60 · +2.93 | 637 · +1.17 · +4.21 |

**rv25 bucket, held to 15:30**

| rv25 | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| [0, 0.05) | 35,231 · +0.11 · +0.17 | 46,501 · +0.29 · +0.40 | 57,513 · +0.14 · +0.20 |
| [0.05, 0.1) | 1,185 · +0.18 · +0.38 | 2,814 · +0.05 · +0.12 | 3,983 · +0.37 · +0.68 |
| [0.1, 0.25) | 864 · +0.15 · +0.38 | 1,930 · -0.01 · -0.03 | 1,923 · +0.20 · +0.50 |
| [0.25, 0.5) | 383 · +0.34 · +1.00 | 733 · +0.07 · +0.24 | 653 · +0.13 · +0.47 |
| [0.5, 1) | 237 · +0.40 · +1.31 | 445 · +0.25 · +0.88 | 413 · +0.62 · +1.75 |
| [1, 2) | 160 · +0.92 · +2.72 | 293 · +0.39 · +1.43 | 173 · -0.06 · -0.29 |
| [2, inf) | 225 · +0.89 · +3.37 | 645 · +0.62 · +3.06 | 637 · +1.38 · +4.80 |

**rv25 floor (≥), the volatility stop + 15:30**

| floor | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| 0 | 38,285 · +0.14 · +0.23 | 53,361 · +0.26 · +0.41 | 65,297 · +0.18 · +0.27 |
| 0.1 | 1,869 · +0.38 · +1.14 | 4,046 · +0.24 · +0.82 | 3,800 · +0.41 · +1.22 |
| 0.25 | 1,005 · +0.56 · +1.82 | 2,116 · +0.36 · +1.41 | 1,877 · +0.56 · +1.94 |
| 0.5 | 622 · +0.66 · +2.31 | 1,383 · +0.49 · +2.00 | 1,223 · +0.71 · +2.59 |
| 1 | 385 · +0.83 · +2.96 | 938 · +0.55 · +2.47 | 810 · +0.85 · +3.27 |
| 2 | 225 · +0.79 · +3.12 | 645 · +0.60 · +2.93 | 637 · +1.17 · +4.21 |

**3 The premarket VW z-score inside the two pools (quintiles cut on 2016–20; ≥ 30 premarket bars)**

z_pm = ln(the last 1 s VWAP before 09:25) vs the 1 s VWAPs 04:00–09:25, volume-weighted mean and s.d.; z60 = the same over 08:25–09:25.

**D0930 pool (gap ≤ −2 %, rv25 ≥ 0.25): 10,751 events; Spearman z_pm ~ pm_trend +0.88, z60 ~ pm_trend +0.60**

**z_pm, the volatility stop + 15:30** (cuts -1.03, -0.561, -0.0831, +0.592)

| quintile | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| Q1 | 123 · +0.51 · +1.22 | 304 · +0.49 · +1.62 | 423 · +0.49 · +1.60 |
| Q2 | 123 · +0.69 · +1.69 | 295 · +0.39 · +1.29 | 320 · +0.85 · +2.41 |
| Q3 | 122 · +0.29 · +0.83 | 267 · +0.44 · +1.41 | 313 · +0.63 · +1.78 |
| Q4 | 123 · +0.12 · +0.35 | 264 · +0.16 · +0.54 | 253 · +0.13 · +0.44 |
| Q5 | 123 · +0.13 · +0.28 | 205 · +0.11 · +0.36 | 260 · +0.11 · +0.42 |

**z_pm, the production exits** (cuts -1.03, -0.561, -0.0831, +0.592)

| quintile | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| Q1 | 123 · +0.45 · +1.05 | 304 · +0.47 · +1.48 | 423 · +0.39 · +1.29 |
| Q2 | 123 · +0.78 · +1.75 | 295 · +0.34 · +1.13 | 320 · +0.80 · +2.22 |
| Q3 | 122 · +0.32 · +0.84 | 267 · +0.39 · +1.21 | 313 · +0.60 · +1.66 |
| Q4 | 123 · +0.11 · +0.31 | 264 · +0.21 · +0.65 | 253 · +0.07 · +0.23 |
| Q5 | 123 · +0.09 · +0.19 | 205 · +0.17 · +0.50 | 260 · +0.18 · +0.58 |

**z60, the volatility stop + 15:30** (cuts -1.09, -0.493, +0.184, +0.978)

| quintile | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| Q1 | 123 · +0.44 · +1.10 | 296 · +0.41 · +1.38 | 320 · +1.24 · +2.54 |
| Q2 | 122 · +0.52 · +1.30 | 254 · +0.46 · +1.52 | 297 · +0.60 · +2.08 |
| Q3 | 122 · +0.22 · +0.64 | 274 · +0.25 · +0.86 | 333 · +0.66 · +1.69 |
| Q4 | 122 · +0.47 · +1.10 | 251 · +0.33 · +1.06 | 260 · -0.14 · -0.66 |
| Q5 | 123 · +0.09 · +0.22 | 258 · +0.20 · +0.64 | 357 · +0.31 · +1.10 |

**z60, the production exits** (cuts -1.09, -0.493, +0.184, +0.978)

| quintile | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| Q1 | 123 · +0.47 · +1.10 | 296 · +0.40 · +1.31 | 320 · +0.84 · +1.99 |
| Q2 | 122 · +0.44 · +1.10 | 254 · +0.40 · +1.30 | 297 · +0.55 · +1.90 |
| Q3 | 122 · +0.28 · +0.75 | 274 · +0.28 · +0.87 | 333 · +0.53 · +1.37 |
| Q4 | 122 · +0.46 · +1.00 | 251 · +0.32 · +0.99 | 260 · -0.19 · -0.88 |
| Q5 | 123 · +0.07 · +0.16 | 258 · +0.23 · +0.68 | 357 · +0.52 · +1.52 |

**pm_trend, the volatility stop + 15:30** (cuts -0.0265, -0.00912, -0.00105, +0.00682)

| quintile | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| Q1 | 123 · +1.08 · +3.21 | 365 · +0.56 · +2.20 | 483 · +0.80 · +2.69 |
| Q2 | 123 · +0.26 · +0.72 | 307 · +0.31 · +0.97 | 327 · +0.17 · +0.52 |
| Q3 | 122 · -0.03 · -0.06 | 216 · +0.29 · +0.77 | 270 · +0.79 · +2.01 |
| Q4 | 123 · +0.01 · +0.02 | 180 · +0.19 · +0.49 | 157 · +0.24 · +0.61 |
| Q5 | 123 · +0.15 · +0.48 | 265 · +0.11 · +0.40 | 333 · +0.09 · +0.36 |

**pm_trend, the production exits** (cuts -0.0265, -0.00912, -0.00105, +0.00682)

| quintile | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| Q1 | 123 · +1.01 · +2.98 | 365 · +0.48 · +1.86 | 483 · +0.65 · +2.29 |
| Q2 | 123 · +0.34 · +0.83 | 307 · +0.33 · +0.97 | 327 · +0.13 · +0.41 |
| Q3 | 122 · -0.04 · -0.07 | 216 · +0.28 · +0.70 | 270 · +0.93 · +2.09 |
| Q4 | 123 · -0.02 · -0.04 | 180 · +0.22 · +0.52 | 157 · +0.11 · +0.28 |
| Q5 | 123 · +0.14 · +0.43 | 265 · +0.17 · +0.59 | 333 · +0.12 · +0.41 |

**dew25, the volatility stop + 15:30** (cuts -0.144, -0.0788, -0.0473, -0.0243)

| quintile | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| Q1 | 121 · +0.39 · +1.61 | 227 · +0.52 · +2.23 | 310 · +0.37 · +1.66 |
| Q2 | 121 · +0.66 · +1.51 | 261 · +0.47 · +1.43 | 303 · +0.76 · +2.31 |
| Q3 | 121 · +0.27 · +0.57 | 273 · +0.14 · +0.47 | 263 · +0.46 · +1.15 |
| Q4 | 121 · +0.17 · +0.32 | 265 · +0.33 · +0.84 | 283 · +0.67 · +1.46 |
| Q5 | 121 · +0.10 · +0.23 | 294 · +0.20 · +0.70 | 407 · +0.27 · +0.89 |

**dew25, the production exits** (cuts -0.144, -0.0788, -0.0473, -0.0243)

| quintile | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| Q1 | 121 · +0.28 · +1.19 | 227 · +0.49 · +2.07 | 310 · +0.33 · +1.46 |
| Q2 | 121 · +0.60 · +1.32 | 261 · +0.38 · +1.17 | 303 · +0.88 · +2.39 |
| Q3 | 121 · +0.30 · +0.58 | 273 · +0.19 · +0.58 | 263 · +0.23 · +0.63 |
| Q4 | 121 · +0.28 · +0.45 | 265 · +0.31 · +0.76 | 283 · +0.80 · +1.66 |
| Q5 | 121 · +0.13 · +0.28 | 294 · +0.24 · +0.76 | 407 · +0.15 · +0.51 |

**pm_retail, the volatility stop + 15:30** (cuts +0, +0.00198, +0.0199, +0.065)

| quintile | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| Q1 | — | — | — |
| Q2 | 245 · +0.14 · +0.29 | 124 · +0.04 · +0.08 | — |
| Q3 | 122 · +0.38 · +0.89 | 302 · +0.27 · +0.84 | 130 · -0.34 · -0.88 |
| Q4 | 123 · +0.55 · +1.67 | 424 · +0.32 · +1.10 | 313 · +0.10 · +0.38 |
| Q5 | 123 · +0.39 · +1.22 | 484 · +0.42 · +1.51 | 1,100 · +0.62 · +1.97 |

**pm_retail, the production exits** (cuts +0, +0.00198, +0.0199, +0.065)

| quintile | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| Q1 | — | — | — |
| Q2 | 245 · +0.12 · +0.23 | 124 · +0.06 · +0.11 | — |
| Q3 | 122 · +0.39 · +0.90 | 302 · +0.35 · +0.99 | 130 · -0.19 · -0.43 |
| Q4 | 123 · +0.52 · +1.51 | 424 · +0.31 · +1.01 | 313 · -0.03 · -0.11 |
| Q5 | 123 · +0.43 · +1.26 | 484 · +0.38 · +1.32 | 1,100 · +0.60 · +1.85 |

**U0930 pool (gap ≥ +2 %, rv25 ≥ 0.5): 10,903 events; Spearman z_pm ~ pm_trend +0.93, z60 ~ pm_trend +0.58**

**z_pm, the volatility stop + 15:30** (cuts -0.974, -0.39, +0.174, +0.795)

| quintile | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| Q1 | 123 · +1.64 · +3.41 | 321 · +0.81 · +2.84 | 237 · +0.82 · +3.07 |
| Q2 | 123 · +0.89 · +3.02 | 312 · +0.70 · +2.62 | 203 · +0.68 · +2.81 |
| Q3 | 123 · +0.40 · +1.66 | 273 · +0.28 · +1.24 | 287 · +1.45 · +3.44 |
| Q4 | 123 · +0.47 · +1.86 | 270 · +0.48 · +2.01 | 233 · +0.62 · +2.14 |
| Q5 | 124 · +0.41 · +1.60 | 201 · +0.16 · +0.81 | 257 · +0.34 · +1.60 |

**z_pm, the production exits** (cuts -0.974, -0.39, +0.174, +0.795)

| quintile | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| Q1 | 123 · +1.86 · +3.23 | 321 · +0.88 · +2.58 | 237 · +0.69 · +2.45 |
| Q2 | 123 · +1.60 · +3.57 | 312 · +0.83 · +2.61 | 203 · +0.50 · +1.91 |
| Q3 | 123 · +1.12 · +2.86 | 273 · +0.34 · +1.27 | 287 · +0.73 · +2.03 |
| Q4 | 123 · +0.76 · +2.27 | 270 · +0.57 · +2.03 | 233 · +0.39 · +1.38 |
| Q5 | 124 · +0.40 · +1.41 | 201 · +0.30 · +1.22 | 257 · +0.50 · +1.72 |

**z60, the volatility stop + 15:30** (cuts -1.1, -0.371, +0.286, +0.974)

| quintile | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| Q1 | 123 · +1.06 · +2.75 | 292 · +0.55 · +2.17 | 227 · +0.44 · +1.88 |
| Q2 | 123 · +0.44 · +1.77 | 308 · +0.38 · +1.70 | 243 · +0.99 · +3.08 |
| Q3 | 123 · +0.84 · +2.65 | 272 · +0.76 · +2.76 | 237 · +1.08 · +3.36 |
| Q4 | 123 · +0.59 · +2.38 | 262 · +0.35 · +1.59 | 200 · +0.14 · +0.75 |
| Q5 | 123 · +0.54 · +2.01 | 242 · +0.45 · +1.85 | 310 · +1.22 · +3.46 |

**z60, the production exits** (cuts -1.1, -0.371, +0.286, +0.974)

| quintile | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| Q1 | 123 · +1.55 · +2.96 | 292 · +0.69 · +2.18 | 227 · +0.42 · +1.57 |
| Q2 | 123 · +1.27 · +2.91 | 308 · +0.58 · +2.01 | 243 · +0.51 · +1.71 |
| Q3 | 123 · +1.25 · +2.94 | 272 · +0.70 · +2.35 | 237 · +1.49 · +3.30 |
| Q4 | 123 · +0.71 · +2.40 | 262 · +0.42 · +1.57 | 200 · -0.06 · -0.31 |
| Q5 | 123 · +0.69 · +2.15 | 242 · +0.59 · +1.97 | 310 · +0.87 · +2.65 |

**pm_trend, the volatility stop + 15:30** (cuts -0.0335, -0.00893, +0.00175, +0.0166)

| quintile | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| Q1 | 123 · +1.39 · +4.38 | 387 · +0.86 · +3.38 | 270 · +1.42 · +4.64 |
| Q2 | 123 · +0.46 · +1.87 | 291 · +0.44 · +1.79 | 217 · +0.18 · +0.90 |
| Q3 | 123 · +0.69 · +1.36 | 198 · +0.34 · +1.00 | 210 · +1.83 · +3.30 |
| Q4 | 123 · +0.44 · +1.21 | 231 · +0.26 · +0.96 | 210 · +1.98 · +2.99 |
| Q5 | 124 · +0.49 · +2.74 | 271 · +0.34 · +1.94 | 310 · +0.25 · +1.36 |

**pm_trend, the production exits** (cuts -0.0335, -0.00893, +0.00175, +0.0166)

| quintile | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| Q1 | 123 · +1.97 · +4.56 | 387 · +0.97 · +3.19 | 270 · +0.80 · +3.08 |
| Q2 | 123 · +1.18 · +2.89 | 291 · +0.58 · +1.92 | 217 · +0.16 · +0.67 |
| Q3 | 123 · +1.16 · +1.67 | 198 · +0.28 · +0.73 | 210 · +1.13 · +2.19 |
| Q4 | 123 · +0.58 · +1.27 | 231 · +0.29 · +0.93 | 210 · +1.37 · +2.23 |
| Q5 | 124 · +0.63 · +2.95 | 271 · +0.51 · +2.32 | 310 · +0.29 · +1.31 |

**dew25, the volatility stop + 15:30** (cuts +0.0273, +0.0711, +0.14, +0.267)

| quintile | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| Q1 | 123 · +1.50 · +3.16 | 313 · +0.42 · +1.64 | 297 · +1.08 · +2.90 |
| Q2 | 123 · +0.37 · +1.01 | 274 · +0.56 · +1.72 | 253 · +1.07 · +3.03 |
| Q3 | 123 · +0.49 · +1.59 | 310 · +0.61 · +2.13 | 223 · +0.33 · +1.40 |
| Q4 | 123 · +0.66 · +2.48 | 258 · +0.55 · +2.36 | 237 · +0.39 · +1.67 |
| Q5 | 123 · +0.57 · +3.25 | 217 · +0.34 · +2.18 | 193 · +0.83 · +3.95 |

**dew25, the production exits** (cuts +0.0273, +0.0711, +0.14, +0.267)

| quintile | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| Q1 | 123 · +1.84 · +3.09 | 313 · +0.55 · +1.70 | 297 · +0.98 · +2.31 |
| Q2 | 123 · +0.67 · +1.34 | 274 · +0.82 · +1.91 | 253 · +0.89 · +2.36 |
| Q3 | 123 · +0.75 · +1.84 | 310 · +0.53 · +1.70 | 223 · +0.02 · +0.07 |
| Q4 | 123 · +1.02 · +2.92 | 258 · +0.54 · +2.11 | 237 · +0.41 · +1.44 |
| Q5 | 123 · +1.00 · +4.12 | 217 · +0.58 · +2.87 | 193 · +0.71 · +3.16 |

**pm_retail, the volatility stop + 15:30** (cuts +0, +0.0126, +0.0357, +0.0724)

| quintile | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| Q1 | — | — | — |
| Q2 | 247 · +0.76 · +2.04 | 255 · +0.60 · +1.83 | 77 · +0.62 · +0.36 |
| Q3 | 123 · +0.52 · +2.51 | 346 · +0.49 · +2.04 | 40 · -0.37 · -0.92 |
| Q4 | 123 · +1.04 · +3.52 | 287 · +0.34 · +1.55 | 120 · +0.11 · +0.50 |
| Q5 | 124 · +0.37 · +1.44 | 489 · +0.54 · +2.36 | 980 · +0.85 · +3.21 |

**pm_retail, the production exits** (cuts +0, +0.0126, +0.0357, +0.0724)

| quintile | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| Q1 | — | — | — |
| Q2 | 247 · +0.89 · +2.04 | 255 · +0.79 · +1.99 | 77 · -0.11 · -0.06 |
| Q3 | 123 · +1.12 · +3.61 | 346 · +0.62 · +2.09 | 40 · -0.52 · -1.36 |
| Q4 | 123 · +1.22 · +3.41 | 287 · +0.43 · +1.62 | 120 · +0.24 · +0.85 |
| Q5 | 124 · +0.91 · +2.25 | 489 · +0.60 · +2.22 | 980 · +0.64 · +2.32 |

**4 The distance from D's after-hours EWMA (dew25 = the 09:25 price / the EWMA − 1) on every gap, by rvol — the volatility stop + 15:30**

**DOWN gaps, rv25 < 0.25** (341,406)

| dew25 | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| [-inf%, -20%) | 63 · +0.58 · +2.54 | 34 · -0.17 · -0.86 | 47 · +5.17 · +6.50 |
| [-20%, -10%) | 584 · +0.27 · +0.83 | 382 · -0.32 · -1.30 | 340 · +0.12 · +0.34 |
| [-10%, -5%) | 2,666 · +0.45 · +0.88 | 3,716 · -0.34 · -0.95 | 4,907 · +0.22 · +0.43 |
| [-5%, +0%) | 14,868 · +0.00 · +0.01 | 31,839 · -0.12 · -0.19 | 46,167 · +0.38 · +0.53 |
| [+0%, +5%) | 2,310 · -0.02 · -0.03 | 4,962 · -0.19 · -0.40 | 5,807 · +0.09 · +0.18 |
| [+5%, +10%) | 65 · -0.36 · -1.22 | 185 · -0.26 · -0.73 | 190 · -0.38 · -1.21 |
| [+10%, +20%) | 11 · +0.11 · +0.28 | 17 · +0.01 · +0.02 | 33 · +2.94 · +2.08 |
| [+20%, +50%) | — | 2 · -0.46 · -2.27 | — |
| [+50%, +inf%) | — | — | — |

**DOWN gaps, 0.25 ≤ rv25 < 1** (7,431)

| dew25 | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| [-inf%, -20%) | 34 · +0.52 · +2.02 | 54 · +0.63 · +2.53 | 93 · -0.05 · -0.32 |
| [-20%, -10%) | 77 · +0.45 · +1.19 | 149 · +0.62 · +1.84 | 190 · +2.90 · +4.29 |
| [-10%, -5%) | 125 · +0.44 · +0.92 | 261 · +0.11 · +0.36 | 263 · +0.32 · +1.02 |
| [-5%, +0%) | 152 · +0.10 · +0.21 | 388 · +0.16 · +0.44 | 403 · +0.81 · +1.62 |
| [+0%, +5%) | 19 · +0.27 · +0.65 | 70 · -0.03 · -0.13 | 107 · -0.18 · -0.97 |
| [+5%, +10%) | 3 · -0.21 · -0.99 | 7 · -0.05 · -0.25 | — |
| [+10%, +20%) | 3 · +0.04 · +0.19 | 2 · +0.44 · +2.83 | — |
| [+20%, +50%) | — | — | — |
| [+50%, +inf%) | — | — | — |

**DOWN gaps, rv25 ≥ 1** (3,332)

| dew25 | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| [-inf%, -20%) | 43 · +0.48 · +2.45 | 79 · +0.13 · +0.81 | 87 · -0.01 · -0.05 |
| [-20%, -10%) | 35 · +0.37 · +1.14 | 88 · +0.74 · +2.58 | 103 · +0.53 · +1.83 |
| [-10%, -5%) | 41 · +0.61 · +1.17 | 103 · +0.73 · +2.07 | 107 · +0.44 · +1.31 |
| [-5%, +0%) | 72 · -0.18 · -0.32 | 106 · +0.39 · +1.32 | 187 · +0.64 · +1.80 |
| [+0%, +5%) | 7 · +1.97 · +4.04 | 21 · +0.59 · +2.35 | — |
| [+5%, +10%) | — | 5 · +1.56 · +5.37 | — |
| [+10%, +20%) | — | 2 · +1.95 · +8.96 | — |
| [+20%, +50%) | — | — | — |
| [+50%, +inf%) | — | — | — |

**UP gaps, rv25 < 0.25** (388,980)

| dew25 | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| [-inf%, -20%) | — | 2 · +4.92 · +3.00 | — |
| [-20%, -10%) | 10 · +0.97 · +2.14 | 17 · +0.60 · +1.37 | 40 · +6.63 · +4.76 |
| [-10%, -5%) | 74 · +0.32 · +0.81 | 129 · +0.50 · +1.01 | 143 · +0.63 · +1.19 |
| [-5%, +0%) | 2,220 · +0.25 · +0.45 | 4,036 · +0.55 · +0.83 | 4,587 · +0.57 · +0.88 |
| [+0%, +5%) | 18,799 · +0.09 · +0.14 | 35,661 · +0.21 · +0.30 | 46,613 · +0.03 · +0.05 |
| [+5%, +10%) | 3,724 · +0.04 · +0.10 | 4,977 · +0.12 · +0.25 | 7,233 · +0.20 · +0.33 |
| [+10%, +20%) | 760 · +0.08 · +0.25 | 560 · +0.07 · +0.21 | 1,507 · +0.62 · +1.16 |
| [+20%, +50%) | 79 · -0.10 · -0.46 | 28 · -0.17 · -0.70 | 117 · +4.05 · +3.98 |
| [+50%, +inf%) | 7 · +1.49 · +5.93 | — | — |

**UP gaps, 0.25 ≤ rv25 < 1** (9,713)

| dew25 | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| [-inf%, -20%) | — | — | — |
| [-20%, -10%) | 3 · -0.31 · -1.51 | 9 · +0.19 · +0.85 | — |
| [-10%, -5%) | 13 · +0.94 · +2.86 | 28 · +0.17 · +0.62 | — |
| [-5%, +0%) | 45 · +2.18 · +3.88 | 97 · +0.11 · +0.40 | 77 · +0.54 · +1.63 |
| [+0%, +5%) | 185 · +0.62 · +1.37 | 391 · +0.25 · +0.74 | 363 · +0.50 · +1.58 |
| [+5%, +10%) | 169 · +0.25 · +0.71 | 348 · +0.17 · +0.56 | 303 · -0.24 · -0.87 |
| [+10%, +20%) | 142 · +0.25 · +0.89 | 239 · +0.12 · +0.48 | 220 · +0.95 · +2.22 |
| [+20%, +50%) | 57 · -0.05 · -0.29 | 61 · -0.07 · -0.37 | 67 · -0.43 · -2.34 |
| [+50%, +inf%) | 3 · -0.23 · -1.92 | — | — |

**UP gaps, rv25 ≥ 1** (7,234)

| dew25 | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| [-inf%, -20%) | — | 7 · +0.10 · +0.75 | — |
| [-20%, -10%) | 6 · +11.01 · +10.35 | 27 · +0.94 · +3.56 | 33 · +25.72 · +11.46 |
| [-10%, -5%) | 7 · +1.74 · +4.71 | 31 · +0.50 · +2.14 | — |
| [-5%, +0%) | 21 · +4.04 · +5.43 | 64 · +0.35 · +1.57 | 60 · +4.66 · +5.43 |
| [+0%, +5%) | 72 · +0.39 · +0.95 | 149 · +0.46 · +1.63 | 127 · +0.11 · +0.37 |
| [+5%, +10%) | 59 · +0.79 · +1.91 | 157 · +0.84 · +2.71 | 130 · +1.10 · +3.61 |
| [+10%, +20%) | 75 · +0.40 · +1.74 | 220 · +0.85 · +3.23 | 180 · +0.61 · +2.65 |
| [+20%, +50%) | 98 · +0.89 · +3.87 | 197 · +0.39 · +2.18 | 170 · +0.73 · +3.41 |
| [+50%, +inf%) | 43 · +0.86 · +4.86 | 82 · +0.33 · +2.44 | 73 · +0.59 · +3.95 |

**`data/equity/gaphv/nogap.md`** (GH-74)

**GH-74 The opening short WITHOUT a gap (|gap| < 2 %, heavy premarket volume)**

17,998 events (rv25 ≥ 0.1, dv60 ≥ \$500k, open ≥ \$1), 589 earnings days out. trades/yr · PF − 1 · mean %, gross, short the official open.

**rv25 bucket, the volatility stop + 15:30**

| rv25 | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| [0.1, 0.25) | 490 · +0.18 · +0.21 | 1,384 · +0.13 · +0.22 | 2,080 · +1.25 · +1.19 |
| [0.25, 0.5) | 182 · +0.49 · +0.51 | 432 · +0.38 · +0.66 | 437 · +0.28 · +0.35 |
| [0.5, 1) | 96 · +0.08 · +0.11 | 225 · +0.64 · +1.12 | 257 · -0.29 · -0.72 |
| [1, 2) | 44 · +0.83 · +0.78 | 118 · +0.87 · +1.45 | 93 · +2.34 · +2.28 |
| [2, inf) | 39 · +0.45 · +0.48 | 91 · +0.68 · +1.61 | 97 · +0.82 · +2.29 |

**rv25 bucket, held to 15:30**

| rv25 | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| [0.1, 0.25) | 490 · +0.18 · +0.21 | 1,384 · +0.13 · +0.21 | 2,080 · +1.35 · +1.27 |
| [0.25, 0.5) | 182 · +0.43 · +0.46 | 432 · +0.37 · +0.67 | 437 · +0.22 · +0.31 |
| [0.5, 1) | 96 · +0.08 · +0.11 | 225 · +0.70 · +1.22 | 257 · -0.28 · -0.73 |
| [1, 2) | 44 · +0.85 · +0.79 | 118 · +0.80 · +1.35 | 93 · +3.37 · +3.21 |
| [2, inf) | 39 · +0.45 · +0.48 | 91 · +0.68 · +1.58 | 97 · -0.12 · -0.68 |

**the small gap's sign × rv25 (the volatility stop + 15:30)**

| gap | rv25 | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|---|
| (−2 %, −0.5 %) | [0.1, 0.5) | 185 · +0.10 · +0.12 | 511 · +0.16 · +0.29 | 727 · +0.60 · +0.86 |
| (−2 %, −0.5 %) | ≥ 0.5 | 56 · +0.21 · +0.28 | 115 · +0.72 · +1.46 | 120 · +0.08 · +0.27 |
| [−0.5 %, +0.5 %) | [0.1, 0.5) | 244 · +0.23 · +0.21 | 651 · +0.29 · +0.40 | 937 · +1.21 · +0.80 |
| [−0.5 %, +0.5 %) | ≥ 0.5 | 60 · +0.05 · +0.06 | 165 · +1.00 · +1.45 | 183 · -0.25 · -0.48 |
| [+0.5 %, +2 %) | [0.1, 0.5) | 243 · +0.42 · +0.49 | 655 · +0.15 · +0.27 | 853 · +1.46 · +1.47 |
| [+0.5 %, +2 %) | ≥ 0.5 | 62 · +0.58 · +0.71 | 155 · +0.49 · +1.06 | 143 · +1.21 · +2.13 |

**The premarket features inside rv25 ≥ 0.25 (5,326 events, ≥ 30 premarket bars; quintiles cut on 2016–20; the volatility stop + 15:30)**

**pm_trend** (cuts -0.00975, -0.00167, +0.000906, +0.00554)

| quintile | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| Q1 | 55 · +0.87 · +1.77 | 269 · +0.79 · +1.90 | 180 · +1.00 · +2.30 |
| Q2 | 55 · +0.31 · +0.34 | 128 · +0.37 · +0.65 | 127 · -0.44 · -0.61 |
| Q3 | 55 · -0.17 · -0.13 | 74 · +1.16 · +0.97 | 143 · -0.29 · -0.23 |
| Q4 | 55 · -0.29 · -0.31 | 75 · +0.59 · +0.81 | 100 · +0.85 · +0.77 |
| Q5 | 55 · +0.76 · +1.12 | 140 · +0.34 · +0.89 | 150 · +0.19 · +0.61 |

**z_pm** (cuts -1.01, -0.417, +0.281, +1)

| quintile | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| Q1 | 55 · +0.53 · +0.80 | 199 · +0.65 · +1.37 | 187 · +0.63 · +1.17 |
| Q2 | 55 · +0.98 · +1.19 | 158 · +0.93 · +1.70 | 110 · +0.27 · +0.47 |
| Q3 | 55 · +0.34 · +0.44 | 131 · +0.56 · +1.27 | 163 · +0.62 · +0.78 |
| Q4 | 55 · +0.11 · +0.15 | 99 · +0.61 · +1.24 | 113 · +5.31 · +2.23 |
| Q5 | 55 · +0.20 · +0.22 | 99 · +0.12 · +0.23 | 127 · -0.38 · -1.41 |

**z60** (cuts -1.13, -0.415, +0.352, +1.15)

| quintile | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| Q1 | 55 · +1.21 · +1.27 | 159 · +0.67 · +1.40 | 157 · +0.71 · +1.04 |
| Q2 | 55 · +0.49 · +0.74 | 143 · +0.84 · +1.66 | 113 · +0.76 · +1.20 |
| Q3 | 55 · +0.10 · +0.15 | 143 · +0.59 · +1.22 | 153 · +1.03 · +1.48 |
| Q4 | 55 · +0.08 · +0.12 | 116 · +0.48 · +1.05 | 93 · +0.64 · +1.00 |
| Q5 | 55 · +0.50 · +0.51 | 122 · +0.39 · +0.77 | 143 · -0.34 · -1.07 |

**pm_retail** (cuts +0, +0, +0.00698, +0.0631)

| quintile | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| Q1 | — | — | — |
| Q2 | — | — | — |
| Q3 | 166 · -0.15 · -0.15 | 231 · +0.32 · +0.43 | 300 · -0.23 · -0.20 |
| Q4 | 55 · +0.99 · +1.66 | 212 · +0.85 · +1.69 | 107 · -0.26 · -0.65 |
| Q5 | 55 · +0.99 · +1.60 | 244 · +0.59 · +1.62 | 293 · +0.82 · +2.05 |

**dew25** (cuts -0.014, -0.00372, +0.0029, +0.0121)

| quintile | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| Q1 | 55 · +1.15 · +1.79 | 175 · +0.72 · +1.88 | 153 · +1.46 · +2.96 |
| Q2 | 55 · +0.23 · +0.26 | 112 · +0.48 · +0.82 | 117 · -0.13 · -0.23 |
| Q3 | 55 · -0.26 · -0.26 | 99 · +0.94 · +1.11 | 143 · -0.12 · -0.10 |
| Q4 | 55 · +0.51 · +0.47 | 107 · +0.52 · +0.83 | 123 · -0.07 · -0.12 |
| Q5 | 55 · +0.26 · +0.48 | 192 · +0.44 · +1.08 | 160 · +0.13 · +0.34 |

**`data/equity/gaphv/prevrange.md`** (GH-75)

**GH-75 The distance from the previous day's high / low (the regular session's)**

Pools (earnings out): U 10,956 · D 10,870 · no-gap 6,771; D−1's high/low known for 100.0% / 100.0% / 100.0%.
The volatility stop + 15:30, no other feature; trades/yr · PF − 1 · mean %.

**U pool (gap ≥ +2 %, rv25 ≥ 0.5): the 09:25 price vs YESTERDAY'S HIGH**

| dhi | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| [−∞, -5%) | 52 · +0.84 · +3.20 | 220 · +0.45 · +2.07 | 240 · +0.89 · +3.61 |
| [-5%, +0%) | 62 · +0.41 · +1.27 | 151 · +0.66 · +2.13 | 157 · +0.56 · +2.04 |
| [+0%, +5%) | 119 · +0.43 · +1.07 | 248 · +0.65 · +1.87 | 203 · +1.32 · +3.03 |
| [+5%, +10%) | 92 · +1.01 · +2.36 | 220 · +0.39 · +1.47 | 160 · +0.53 · +2.09 |
| [+10%, +20%) | 126 · +0.65 · +2.20 | 252 · +0.51 · +1.96 | 200 · +0.74 · +2.54 |
| [+20%, +50%) | 122 · +0.45 · +2.18 | 210 · +0.38 · +2.02 | 183 · +0.57 · +1.52 |
| [+50%, +100%) | 37 · +1.58 · +6.79 | 61 · +0.44 · +2.90 | 57 · +0.69 · +5.33 |
| [+100%, +∞) | 11 · +0.68 · +4.27 | 20 · +0.78 · +5.52 | — |

**D pool (gap ≤ −2 %, rv25 ≥ 0.25): the 09:25 price vs YESTERDAY'S LOW**

| dlo | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| [−∞, -50%) | 18 · +0.69 · +3.81 | 28 · +0.25 · +1.72 | — |
| [-50%, -30%) | 33 · +0.13 · +0.79 | 49 · +0.22 · +1.23 | 77 · -0.18 · -1.16 |
| [-30%, -20%) | 42 · +0.36 · +1.35 | 61 · +0.86 · +3.04 | 93 · +0.52 · +2.05 |
| [-20%, -10%) | 89 · +0.25 · +0.58 | 160 · +0.32 · +1.00 | 197 · +1.13 · +2.90 |
| [-10%, -5%) | 114 · +0.14 · +0.30 | 178 · +0.53 · +1.23 | 227 · +0.23 · +0.77 |
| [-5%, +0%) | 178 · +0.45 · +0.61 | 312 · +0.18 · +0.46 | 373 · +0.43 · +1.16 |
| [+0%, +5%) | 66 · -0.04 · -0.11 | 212 · +0.25 · +0.80 | 270 · +0.25 · +0.63 |
| [+5%, +∞) | 81 · +0.86 · +2.54 | 348 · +0.32 · +1.29 | 333 · +0.70 · +2.32 |

**The position in yesterday's range (< 0 below the low, > 1 above the high)**

**U pool**

| pos | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| [−∞, -1) | — | — | — |
| [-1, 0) | — | — | — |
| [0, 0.25) | 10 · +0.49 · +1.77 | 42 · +0.14 · +0.68 | 63 · +0.04 · +0.23 |
| [0.25, 0.5) | 20 · +2.75 · +4.03 | 88 · +0.83 · +2.92 | 117 · +1.31 · +5.35 |
| [0.5, 0.75) | 35 · +0.71 · +2.22 | 111 · +0.31 · +1.38 | 77 · +1.93 · +4.21 |
| [0.75, 1) | 48 · +0.30 · +1.33 | 128 · +0.71 · +2.62 | 137 · +0.41 · +1.65 |
| [1, 2) | 188 · +0.54 · +1.95 | 442 · +0.58 · +2.32 | 343 · +0.80 · +2.78 |
| [2, +∞) | 320 · +0.76 · +2.57 | 570 · +0.40 · +1.70 | 483 · +0.61 · +2.11 |

**D pool**

| pos | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| [−∞, -1) | 276 · +0.25 · +0.64 | 357 · +0.31 · +0.98 | 487 · +0.45 · +1.47 |
| [-1, 0) | 197 · +0.39 · +0.86 | 432 · +0.37 · +1.08 | 503 · +0.41 · +1.33 |
| [0, 0.25) | 62 · +0.04 · +0.12 | 229 · +0.31 · +1.18 | 257 · +0.91 · +2.17 |
| [0.25, 0.5) | 42 · +1.09 · +2.37 | 172 · +0.33 · +1.10 | 170 · +1.04 · +2.06 |
| [0.5, 0.75) | 32 · +0.97 · +2.64 | 125 · +0.39 · +1.48 | 123 · -0.01 · -0.05 |
| [0.75, 1) | 10 · +0.23 · +0.97 | 31 · -0.22 · -1.19 | 50 · +0.14 · +0.70 |
| [1, 2) | — | 4 · +1.26 · +3.19 | — |
| [2, +∞) | — | — | — |

**no-gap**

| pos | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|
| [−∞, -1) | 9 · +1.13 · +0.31 | 11 · -0.28 · -0.20 | — |
| [-1, 0) | 48 · +0.51 · +0.39 | 79 · +0.59 · +0.70 | 83 · -0.16 · -0.15 |
| [0, 0.25) | 67 · +0.26 · +0.37 | 164 · +0.78 · +1.58 | 200 · +0.34 · +0.59 |
| [0.25, 0.5) | 64 · +0.28 · +0.34 | 162 · +0.51 · +0.98 | 217 · +1.08 · +1.67 |
| [0.5, 0.75) | 61 · +0.76 · +0.85 | 164 · +0.47 · +0.96 | 147 · +0.23 · +0.35 |
| [0.75, 1) | 54 · +0.32 · +0.42 | 148 · +0.62 · +1.23 | 123 · +0.09 · +0.23 |
| [1, 2) | 48 · +0.33 · +0.31 | 115 · +0.25 · +0.39 | 83 · -0.62 · -1.82 |
| [2, +∞) | 10 · -0.26 · -0.20 | 23 · +0.34 · +0.10 | — |

**Outside yesterday's range × a FADING premarket (pm trend in the pool's bottom 40 %, cut on 2016–20)**

| pool | the range | premarket | 2016–20 | 2021 … 09-04 | held out |
|---|---|---|---|---|---|
| U | above the high | fading (≤ -0.87%) | 199 · +0.94 · +3.32 | 483 · +0.69 · +2.77 | 270 · +1.23 · +3.96 |
| U | above the high | not | 309 · +0.50 · +1.71 | 528 · +0.29 · +1.24 | 557 · +0.45 · +1.63 |
| U | inside | fading (≤ -0.87%) | 50 · +0.67 · +2.44 | 198 · +0.63 · +2.47 | 227 · +0.47 · +2.32 |
| U | inside | not | 64 · +0.59 · +1.93 | 173 · +0.41 · +1.67 | 170 · +1.57 · +3.88 |
| D | below the low | fading (≤ -0.91%) | 183 · +0.69 · +1.92 | 405 · +0.52 · +1.75 | 537 · +0.60 · +1.94 |
| D | below the low | not | 290 · -0.01 · -0.02 | 384 · +0.11 · +0.28 | 453 · +0.23 · +0.76 |
| D | inside | fading (≤ -0.91%) | 65 · +0.64 · +1.96 | 276 · +0.38 · +1.43 | 280 · +0.46 · +1.55 |
| D | inside | not | 82 · +0.30 · +0.87 | 284 · +0.21 · +0.79 | 323 · +0.61 · +1.57 |
| no-gap | outside | fading (≤ -0.05%) | 43 · +0.87 · +0.77 | 108 · +0.57 · +0.88 | 83 · -0.21 · -0.22 |
| no-gap | outside | not | 71 · +0.05 · +0.04 | 119 · +0.05 · +0.05 | 113 · -0.57 · -1.21 |
| no-gap | inside | fading (≤ -0.05%) | 101 · +0.42 · +0.71 | 355 · +0.69 · +1.50 | 323 · +0.65 · +1.17 |
| no-gap | inside | not | 145 · +0.34 · +0.33 | 285 · +0.45 · +0.78 | 363 · +0.29 · +0.50 |

**`data/equity/gaphv/dawn_floors.md`** (GH-62b)

**GH-62b DawnFader's days after the open, by the HV liquidity floors**

5,678 days (2020-09 … 2026-12); the floors known for 100.0%. Cells: days · PF − 1 · mean · median of the open → 15:30 short (gross, no stop).

| losing legs before 07:00 | all | passes both (dv60 ≥ \$500k, open ≥ \$1) | dv60 < \$500k only | open < \$1 only | fails both |
|---|---|---|---|---|---|
| 0 | 2,394 · +1.54 · +5.00 % · med +4.41 | 397 · +4.00 · +6.86 % · med +6.51 | 922 · +1.37 · +5.01 % · med +3.78 | 255 · +4.29 · +6.92 % · med +5.85 | 820 · +0.86 · +3.50 % · med +3.22 |
| 1 | 1,962 · -0.04 · -0.35 % · med +3.90 | 390 · +0.11 · +0.90 % · med +4.56 | 800 · -0.12 · -1.33 % · med +3.46 | 196 · +0.57 · +3.68 % · med +5.63 | 576 · -0.12 · -1.21 % · med +3.31 |
| 2–4 | 1,186 · +0.32 · +2.89 % · med +7.82 | 208 · +1.20 · +6.50 % · med +9.51 | 565 · +0.27 · +2.52 % · med +8.23 | 92 · -0.09 · -1.07 % · med +4.74 | 321 · +0.23 · +2.33 % · med +6.44 |
| 5+ | 136 · +0.86 · +8.42 % · med +16.68 | 17 · -0.48 · -12.08 % · med +10.85 | 84 · +1.72 · +12.09 % · med +17.86 | 3 | 32 · +0.76 · +7.62 % · med +18.80 |

**The days DawnFader WON (0 losing legs), by year**

| year | passes both | fails a floor |
|---|---|---|
| 2020 | 2 | 1 |
| 2021 | 66 · +3.97 · +8.98 % · med +9.25 | 34 · +41.76 · +13.93 % · med +11.27 |
| 2022 | 18 · +22.45 · +8.65 % · med +6.23 | 53 · +23.06 · +12.46 % · med +11.49 |
| 2023 | 29 · +29.22 · +9.21 % · med +7.77 | 187 · +4.43 · +9.51 % · med +10.06 |
| 2024 | 70 · +5.57 · +7.54 % · med +8.73 | 419 · +2.61 · +6.65 % · med +5.71 |
| 2025 | 117 · +2.54 · +5.21 % · med +4.51 | 603 · +0.69 · +2.64 % · med +1.93 |
| 2026 | 95 · +2.98 · +5.65 % · med +4.75 | 700 · +0.59 · +2.78 % · med +2.25 |

The winners that pass both floors: dv60 median \$2.0M (p10 \$0.65M), open median \$3.78; DawnFader's own day there +22.3 % (all winners +27.0 %).
Worst 5 of them after the open: WAFU 2021-03-26 -52 %, GUTS 2024-04-01 -30 %, XTIA 2025-06-17 -26 %, MSGY 2025-11-10 -26 %, RUBI 2025-08-05 -24 %
Best 5: JDZG 2026-10-30 +58 %, INMB 2025-06-27 +43 %, MLGO 2025-05-07 +41 %, CGIX 2021-02-10 +39 %, OP 2022-03-08 +36 %

**`data/equity/gaphv/dawn_pmdv.md`** (GH-62c)

**GH-62c DawnFader's days after the open, by the premarket dollar volume (04:00–09:25)**

days · PF − 1 · mean · median of the open → 15:30 short (gross, no stop); dv60 = the 60-session median close × volume.

**The days DawnFader WON (0 losing legs before 07:00), open ≥ \$1 (1,319)**

| pm \$ volume | all | dv60 ≥ \$500k | dv60 < \$500k |
|---|---|---|---|
| [0M, 0.1M) | — | — | — |
| [0.1M, 0.25M) | — | — | — |
| [0.25M, 0.5M) | 1 | — | 1 |
| [0.5M, 1M) | 23 · -0.08 · -0.31 % · med -0.61 | 1 | 22 · +0.02 · +0.08 % · med -0.30 |
| [1M, 2M) | 81 · -0.19 · -0.86 % · med +0.48 | 11 · +1.10 · +2.96 % · med +1.56 | 70 · -0.30 · -1.46 % · med +0.34 |
| [2M, 5M) | 207 · +0.83 · +2.34 % · med +1.65 | 45 · +1.38 · +2.70 % · med +2.93 | 162 · +0.73 · +2.25 % · med +1.34 |
| [5M, 10M) | 218 · +0.77 · +2.66 % · med +4.25 | 61 · +1.86 · +3.59 % · med +4.57 | 157 · +0.57 · +2.30 % · med +3.96 |
| ≥ 10M | 789 · +2.83 · +8.06 % · med +7.30 | 279 · +5.41 · +8.45 % · med +8.24 | 510 · +2.21 · +7.84 % · med +6.98 |

Spearman pm_dv ~ dv60 +0.20; pm_dv ~ o2x +0.267, dv60 ~ o2x +0.113

**Every DawnFader day, open ≥ \$1 (3,383)**

| pm \$ volume | all | dv60 ≥ \$500k | dv60 < \$500k |
|---|---|---|---|
| [0M, 0.1M) | — | — | — |
| [0.1M, 0.25M) | — | — | — |
| [0.25M, 0.5M) | 1 | — | 1 |
| [0.5M, 1M) | 24 · -0.22 · -0.94 % · med -0.83 | 1 | 23 · -0.14 · -0.60 % · med -0.61 |
| [1M, 2M) | 92 · -0.47 · -2.94 % · med -0.58 | 13 · -0.14 · -0.77 % · med -2.90 | 79 · -0.52 · -3.29 % · med -0.44 |
| [2M, 5M) | 253 · +0.09 · +0.39 % · med +0.29 | 50 · +0.98 · +2.36 % · med +2.73 | 203 · -0.02 · -0.09 % · med +0.00 |
| [5M, 10M) | 340 · -0.16 · -1.15 % · med +2.39 | 87 · +0.35 · +1.41 % · med +3.96 | 253 · -0.25 · -2.03 % · med +1.79 |
| ≥ 10M | 2,673 · +0.55 · +4.04 % · med +7.06 | 861 · +0.82 · +4.65 % · med +6.81 | 1,812 · +0.46 · +3.75 % · med +7.19 |

Spearman pm_dv ~ dv60 +0.15; pm_dv ~ o2x +0.220, dv60 ~ o2x +0.034

**The winners, open ≥ \$1: pm \$ volume ≥ \$1M, by year**

| year | pm \$ ≥ 1M | pm \$ < 1M |
|---|---|---|
| 2020 | 2 | — |
| 2021 | 95 · +6.36 · +10.75 % · med +9.55 | — |
| 2022 | 45 · +13.20 · +10.44 % · med +9.31 | — |
| 2023 | 109 · +4.67 · +9.44 % · med +8.61 | — |
| 2024 | 268 · +3.57 · +7.56 % · med +7.49 | 7 |
| 2025 | 381 · +0.77 · +2.82 % · med +2.05 | 10 · -0.23 · -0.81 % · med -0.30 |
| 2026 | 395 · +1.08 · +4.30 % · med +3.65 | 7 |

**`data/equity/gaphv/dawn_causal.md`** (GH-62d)

**GH-62d DawnFader's days after the open, the legs counted TO THE OPEN (causal)**

5,678 days; the 09:25 mark missing for 59 (no premarket $ ≥ $100k row). Cells: days · PF − 1 · mean · median; gross.

**By losing legs by 09:25**

| losing by 09:25 | open → 15:30 (o2x), all | o2x, pm \$ ≥ \$10M & open ≥ \$1 | the open short (r_vs), all | r_vs, liquid |
|---|---|---|---|---|
| 0 | 2,731 · +0.13 · +0.85 % · med +2.76 | 938 · +0.22 · +1.77 % · med +4.98 | 2,704 · +0.10 · +0.64 % · med +2.69 | 938 · +0.14 · +1.10 % · med +4.37 |
| 1 | 1,746 · +0.48 · +3.45 % · med +6.25 | 922 · +0.59 · +4.29 % · med +6.87 | 1,724 · +0.35 · +2.63 % · med +5.76 | 922 · +0.36 · +2.83 % · med +5.92 |
| 2 | 659 · +0.78 · +5.26 % · med +7.83 | 416 · +0.78 · +5.44 % · med +8.31 | 656 · +0.59 · +4.12 % · med +6.82 | 416 · +0.50 · +3.68 % · med +7.08 |
| 3–4 | 421 · +0.98 · +6.72 % · med +10.87 | 281 · +1.45 · +7.61 % · med +10.37 | 415 · +0.58 · +4.63 % · med +9.96 | 281 · +0.58 · +4.21 % · med +9.60 |
| 5+ | 121 · +1.01 · +10.05 % · med +18.98 | 92 · +0.90 · +9.19 % · med +17.11 | 120 · +0.42 · +5.25 % · med +14.15 | 92 · +0.31 · +3.87 % · med +13.08 |

**By the day's pre-open P&L (Σ over its legs, %)**

| pre-open P&L | open → 15:30 (o2x), all | o2x, pm \$ ≥ \$10M & open ≥ \$1 | the open short (r_vs), all | r_vs, liquid |
|---|---|---|---|---|
| ≤ −50 | 65 · +3.10 · +19.57 % · med +23.45 | 47 · +3.12 · +19.75 % · med +25.00 | 63 · +1.15 · +10.57 % · med +16.91 | 47 · +0.76 · +7.52 % · med +15.07 |
| −50…−20 | 454 · +0.63 · +5.56 % · med +10.80 | 291 · +0.98 · +7.56 % · med +11.84 | 449 · +0.42 · +3.92 % · med +9.74 | 291 · +0.61 · +5.22 % · med +10.31 |
| −20…−10 | 570 · +0.47 · +3.91 % · med +8.55 | 345 · +0.66 · +5.27 % · med +9.34 | 557 · +0.28 · +2.58 % · med +7.07 | 345 · +0.34 · +3.13 % · med +8.33 |
| −10…0 | 805 · +0.64 · +3.93 % · med +6.32 | 477 · +0.61 · +4.07 % · med +7.12 | 766 · +0.44 · +3.02 % · med +6.17 | 477 · +0.35 · +2.58 % · med +6.44 |
| 0…+10 | 934 · +0.30 · +1.96 % · med +4.15 | 455 · +0.14 · +1.03 % · med +3.34 | 934 · +0.20 · +1.43 % · med +3.86 | 455 · +0.02 · +0.12 % · med +2.99 |
| +10…+20 | 1,279 · +0.17 · +1.16 % · med +3.81 | 486 · +0.13 · +1.18 % · med +5.64 | 1,279 · +0.23 · +1.45 % · med +3.71 | 486 · +0.18 · +1.39 % · med +5.31 |
| +20…+50 | 1,469 · +0.28 · +1.80 % · med +2.85 | 503 · +0.89 · +5.30 % · med +6.40 | 1,469 · +0.18 · +1.20 % · med +2.57 | 503 · +0.50 · +3.33 % · med +5.07 |
| > +50 | 102 · +1.04 · +6.86 % · med +9.93 | 45 · +0.77 · +5.97 % · med +9.86 | 102 · +0.51 · +3.79 % · med +7.86 | 45 · +0.36 · +2.81 % · med +5.62 |

**The squeezed days (≥ 1 losing leg by 09:25), liquid, by year — o2x | r_vs**

| year | o2x | r_vs | the early winners (0) o2x |
|---|---|---|---|
| 2020 | (3) | (3) | (3) |
| 2021 | 105 · +4.10 · +13.68 % · med +15.39 | 105 · +1.78 · +9.79 % · med +13.94 | 96 · +0.56 · +4.07 % · med +9.18 |
| 2022 | 51 · -0.01 · -0.08 % · med +6.46 | 51 · -0.09 · -1.03 % · med +6.71 | 35 · +1.61 · +7.13 % · med +7.05 |
| 2023 | 100 · +1.38 · +8.29 % · med +10.95 | 100 · +0.52 · +4.40 % · med +9.15 | 57 · +2.81 · +9.83 % · med +10.83 |
| 2024 | 353 · +0.77 · +5.84 % · med +10.43 | 353 · +0.37 · +3.33 % · med +9.11 | 167 · +1.00 · +5.53 % · med +9.51 |
| 2025 | 529 · +0.39 · +3.04 % · med +6.87 | 529 · +0.21 · +1.71 % · med +6.03 | 265 · -0.10 · -0.82 % · med +2.18 |
| 2026 | 570 · +0.87 · +5.65 % · med +6.23 | 570 · +0.52 · +3.74 % · med +5.51 | 315 · -0.08 · -0.85 % · med +3.10 |

**Stopped legs only (the covers that filled before 09:25), liquid — o2x**

| stopped before 09:25 | o2x |
|---|---|
| 0 | 981 · +0.20 · +1.60 % · med +4.79 |
| 1 | 884 · +0.64 · +4.60 % · med +7.15 |
| 2 | 412 · +0.79 · +5.49 % · med +8.33 |
| 3+ | 372 · +1.23 · +7.97 % · med +11.75 |

**`data/equity/gaphv/early.md`** (GH-76 (the floored subset))

**GH-76 Generalizing "DawnFader won": early activity (04:00–07:00 $) and the fade since 07:00**

251,226 active events (premarket $ ≥ \$250k, open ≥ \$1, earnings out), 938 of them DawnFader days. Cells: trades/yr · PF − 1 · mean %, 2016–20 | 2021 … 12-23; r_vs (the open short, the volatility stop + 15:30), gross.

**1 The new measures on DawnFader's own days: do they separate WON from LOST?**

| | days | r7 median | dd_hi median | slope7 median (/h) | z7 median | dv0407 median |
|---|---|---|---|---|---|---|
| won (0 losing legs) | 367 | -3.9% | -22.6% | -0.009 | -0.41 | \$9.9M |
| lost (≥ 1) | 571 | -1.2% | -14.1% | -0.005 | -0.24 | \$22.4M |

Spearman with "won": r7 -0.17, dd_hi -0.34, slope7 -0.10, z7 -0.07

**2 Every active stock: 04:00–07:00 \$ volume × the move since 07:00 (r7 = p0925 / p0700 − 1)**

**2016–20** (trades/yr · PF − 1 · mean %)

| dv0407 \\ r7 | [−∞, -20%) | [-20%, -10%) | [-10%, -5%) | [-5%, -2%) | [-2%, +2%) | [+2%, +∞) |
|---|---|---|---|---|---|---|
| [\$0M, \$0.1M) | 24 · +0.53 · +2.39 | 87 · +0.50 · +1.57 | 275 · +0.33 · +0.87 | 791 · +0.14 · +0.27 | 3,069 · +0.01 · +0.01 | 1,304 · +0.09 · +0.24 |
| [\$0.1M, \$0.5M) | 5 · -0.28 · -1.43 | 30 · +1.16 · +3.02 | 96 · +0.26 · +0.74 | 277 · +0.22 · +0.40 | 1,866 · -0.01 · -0.02 | 344 · +0.11 · +0.29 |
| [\$0.5M, \$2M) | 5 · +0.26 · +1.77 | 20 · +1.70 · +4.60 | 48 · +0.65 · +1.82 | 126 · +0.26 · +0.51 | 1,044 · -0.01 · -0.01 | 167 · -0.01 · -0.02 |
| [\$2M, \$5M) | (5) | 7 · +0.92 · +3.55 | 12 · +0.19 · +0.74 | 37 · +0.09 · +0.21 | 304 · +0.04 · +0.06 | 57 · +0.88 · +1.80 |
| [\$5M, ∞) | (5) | 2 · +1.63 · +6.19 | 12 · +0.26 · +0.72 | 33 · +0.04 · +0.07 | 238 · +0.19 · +0.24 | 46 · +0.24 · +0.64 |

**2021 … 12-23** (trades/yr · PF − 1 · mean %)

| dv0407 \\ r7 | [−∞, -20%) | [-20%, -10%) | [-10%, -5%) | [-5%, -2%) | [-2%, +2%) | [+2%, +∞) |
|---|---|---|---|---|---|---|
| [\$0M, \$0.1M) | 41 · +0.00 · +0.02 | 90 · +0.73 · +2.28 | 377 · -0.11 · -0.31 | 1,571 · -0.06 · -0.12 | 6,132 · +0.04 · +0.06 | 2,360 · +0.24 · +0.57 |
| [\$0.1M, \$0.5M) | 13 · +0.95 · +4.12 | 53 · +0.34 · +1.30 | 240 · -0.09 · -0.30 | 1,114 · -0.04 · -0.08 | 6,982 · +0.02 · +0.04 | 1,217 · +0.25 · +0.62 |
| [\$0.5M, \$2M) | 8 · +0.52 · +2.50 | 42 · +0.07 · +0.33 | 148 · +0.13 · +0.45 | 603 · -0.03 · -0.07 | 4,242 · +0.02 · +0.03 | 656 · +0.24 · +0.65 |
| [\$2M, \$5M) | 4 · +2.55 · +6.03 | 26 · +0.78 · +2.71 | 66 · +0.34 · +1.24 | 223 · +0.06 · +0.17 | 1,624 · +0.05 · +0.08 | 265 · +0.45 · +1.20 |
| [\$5M, ∞) | 12 · +3.75 · +10.61 | 46 · +1.80 · +6.29 | 94 · +0.47 · +1.99 | 280 · +0.17 · +0.47 | 2,026 · +0.03 · +0.05 | 353 · +0.30 · +1.05 |

**3 Every active stock: 04:00–07:00 \$ volume × the drop from the 04:00–07:00 high (dd_hi = p0925 / hi0407 − 1)**

**2016–20** (trades/yr · PF − 1 · mean %)

| dv0407 \\ dd_hi | [−∞, -30%) | [-30%, -20%) | [-20%, -10%) | [-10%, -5%) | [-5%, +0%) | [+0%, +∞) |
|---|---|---|---|---|---|---|
| [\$0M, \$0.1M) | 14 · +0.75 · +3.63 | 30 · +0.13 · +0.58 | 169 · +0.56 · +1.57 | 510 · +0.24 · +0.60 | 2,597 · +0.01 · +0.02 | 2,229 · +0.07 · +0.14 |
| [\$0.1M, \$0.5M) | 7 · -0.27 · -1.70 | 19 · +1.19 · +3.78 | 103 · +0.53 · +1.55 | 236 · +0.04 · +0.11 | 1,539 · -0.02 · -0.02 | 715 · +0.11 · +0.17 |
| [\$0.5M, \$2M) | 8 · +1.01 · +4.50 | 17 · +1.60 · +4.62 | 56 · +1.13 · +3.09 | 126 · +0.02 · +0.06 | 852 · -0.06 · -0.08 | 350 · +0.01 · +0.01 |
| [\$2M, \$5M) | 3 · +9.06 · +10.80 | 5 · +0.73 · +3.01 | 18 · +0.19 · +0.89 | 42 · +0.29 · +0.74 | 259 · +0.03 · +0.03 | 91 · +0.51 · +0.70 |
| [\$5M, ∞) | (9) | 4 · +0.24 · +1.22 | 13 · +2.36 · +4.17 | 38 · +0.33 · +0.65 | 202 · +0.07 · +0.09 | 75 · +0.05 · +0.09 |

**2021 … 12-23** (trades/yr · PF − 1 · mean %)

| dv0407 \\ dd_hi | [−∞, -30%) | [-30%, -20%) | [-20%, -10%) | [-10%, -5%) | [-5%, +0%) | [+0%, +∞) |
|---|---|---|---|---|---|---|
| [\$0M, \$0.1M) | 29 · -0.03 · -0.21 | 30 · +0.50 · +2.01 | 210 · +0.24 · +0.82 | 961 · -0.05 · -0.14 | 5,515 · +0.03 · +0.05 | 3,826 · +0.17 · +0.32 |
| [\$0.1M, \$0.5M) | 12 · +0.89 · +4.09 | 39 · +0.27 · +1.08 | 286 · +0.19 · +0.63 | 1,023 · -0.02 · -0.05 | 6,037 · +0.02 · +0.04 | 2,223 · +0.14 · +0.24 |
| [\$0.5M, \$2M) | 20 · +0.66 · +2.63 | 48 · +0.24 · +1.02 | 228 · +0.16 · +0.63 | 545 · +0.03 · +0.10 | 3,607 · +0.00 · +0.00 | 1,251 · +0.15 · +0.26 |
| [\$2M, \$5M) | 15 · +2.30 · +5.40 | 35 · +0.59 · +2.18 | 95 · +0.36 · +1.51 | 208 · +0.09 · +0.29 | 1,390 · +0.05 · +0.09 | 465 · +0.24 · +0.38 |
| [\$5M, ∞) | 40 · +0.94 · +4.99 | 59 · +0.78 · +3.66 | 137 · +0.64 · +2.55 | 249 · +0.11 · +0.36 | 1,718 · +0.03 · +0.06 | 608 · +0.21 · +0.41 |

**3b The early CONTINUITY: present 1 s bars 04:00–07:00 (of 10,800) × the move since 07:00**

**2016–20**

| n0407 \\ r7 | [−∞, -20%) | [-20%, -10%) | [-10%, -5%) | [-5%, -2%) | [-2%, +2%) | [+2%, +∞) |
|---|---|---|---|---|---|---|
| [0, 100) | 26 · +0.40 · +1.86 | 98 · +0.59 · +1.78 | 332 · +0.33 · +0.83 | 1,067 · +0.13 · +0.23 | 5,618 · -0.01 · -0.02 | 1,647 · +0.05 · +0.13 |
| [100, 300) | 3 · -0.08 · -0.43 | 20 · +0.78 · +2.26 | 65 · +0.36 · +1.06 | 127 · +0.43 · +0.91 | 631 · -0.02 · -0.04 | 163 · +0.47 · +1.35 |
| [300, 1000) | 4 · +0.52 · +3.25 | 19 · +2.09 · +5.11 | 33 · +0.44 · +1.53 | 56 · +0.27 · +0.70 | 216 · +0.31 · +0.55 | 81 · +0.10 · +0.45 |
| [1000, 3000) | 2 · +4.52 · +5.31 | 8 · +1.44 · +5.04 | 12 · +0.44 · +1.77 | 12 · -0.14 · -0.54 | 47 · +0.49 · +0.83 | 23 · +0.58 · +2.28 |
| [3000, inf) | (3) | (5) | (8) | (8) | 8 · +1.34 · +3.26 | 4 · +1.00 · +4.25 |

**2021 … 12-23**

| n0407 \\ r7 | [−∞, -20%) | [-20%, -10%) | [-10%, -5%) | [-5%, -2%) | [-2%, +2%) | [+2%, +∞) |
|---|---|---|---|---|---|---|
| [0, 100) | 45 · +0.03 · +0.19 | 105 · +0.64 · +2.01 | 449 · -0.10 · -0.27 | 2,280 · -0.12 · -0.25 | 12,875 · +0.02 · +0.02 | 3,073 · +0.19 · +0.43 |
| [100, 300) | 8 · +0.69 · +3.21 | 36 · +0.10 · +0.43 | 176 · -0.07 · -0.25 | 739 · -0.00 · -0.01 | 4,344 · +0.01 · +0.02 | 827 · +0.34 · +0.86 |
| [300, 1000) | 9 · +1.42 · +5.73 | 46 · +0.32 · +1.28 | 157 · +0.03 · +0.12 | 501 · +0.08 · +0.22 | 2,550 · +0.08 · +0.16 | 584 · +0.33 · +1.04 |
| [1000, 3000) | 7 · +2.38 · +6.47 | 36 · +0.59 · +2.45 | 96 · +0.41 · +1.59 | 203 · +0.34 · +1.01 | 966 · +0.05 · +0.11 | 260 · +0.41 · +1.57 |
| [3000, inf) | 9 · +3.13 · +10.26 | 33 · +2.48 · +8.32 | 46 · +0.56 · +3.00 | 69 · +0.41 · +1.46 | 272 · +0.11 · +0.26 | 108 · +0.28 · +1.70 |

**The bar count inside dv0407 ≥ \$2M and r7 ≤ −10 %**

| n0407 at least | 2016–20 | 2021 … 12-23 |
|---|---|---|
| 0 | 11 · +1.70 · +5.47 | 88 · +1.75 · +5.84 |
| 300 | 11 · +1.81 · +5.71 | 86 · +1.77 · +5.99 |
| 1,000 | 8 · +2.37 · +6.87 | 74 · +1.95 · +6.66 |
| 2,000 | 4 · +0.82 · +4.68 | 56 · +2.34 · +7.65 |
| 3,000 | (8) | 42 · +2.62 · +8.74 |
| 5,000 | (3) | 26 · +3.26 · +10.14 |

**4 Which fade measure grades best? Quintiles inside dv0407 ≥ \$2M (33,320 events; cuts on 2016–20)**

**r7** (cuts -0.0139, -0.0035, +0.00256, +0.0126; Spearman with r_vs -0.012 | +0.007)

| quintile | 2016–20 | 2021 … 12-23 |
|---|---|---|
| Q1 | 150 · +0.32 · +0.72 | 1,080 · +0.32 · +0.89 |
| Q2 | 150 · +0.02 · +0.02 | 1,068 · +0.03 · +0.05 |
| Q3 | 150 · -0.07 · -0.08 | 886 · +0.02 · +0.03 |
| Q4 | 150 · +0.24 · +0.28 | 1,023 · +0.02 · +0.03 |
| Q5 | 150 · +0.50 · +1.02 | 962 · +0.31 · +0.82 |

**dd_hi** (cuts -0.0424, -0.02, -0.00868, +0.000969; Spearman with r_vs -0.062 | -0.039)

| quintile | 2016–20 | 2021 … 12-23 |
|---|---|---|
| Q1 | 150 · +0.58 · +1.42 | 1,007 · +0.33 · +1.18 |
| Q2 | 150 · +0.08 · +0.13 | 1,110 · +0.01 · +0.03 |
| Q3 | 150 · -0.09 · -0.12 | 979 · +0.11 · +0.17 |
| Q4 | 150 · +0.08 · +0.08 | 944 · +0.03 · +0.04 |
| Q5 | 150 · +0.27 · +0.46 | 979 · +0.24 · +0.45 |

**slope7** (cuts -0.00645, -0.00187, +0.000835, +0.00485; Spearman with r_vs -0.040 | +0.005)

| quintile | 2016–20 | 2021 … 12-23 |
|---|---|---|
| Q1 | 150 · +0.63 · +1.31 | 1,016 · +0.37 · +0.99 |
| Q2 | 150 · +0.06 · +0.08 | 1,005 · +0.03 · +0.05 |
| Q3 | 150 · -0.08 · -0.10 | 893 · +0.13 · +0.18 |
| Q4 | 150 · -0.03 · -0.04 | 1,018 · +0.00 · +0.01 |
| Q5 | 150 · +0.34 · +0.71 | 1,086 · +0.22 · +0.59 |

**z7** (cuts -1.07, -0.43, +0.265, +0.966; Spearman with r_vs -0.022 | -0.020)

| quintile | 2016–20 | 2021 … 12-23 |
|---|---|---|
| Q1 | 150 · +0.23 · +0.32 | 1,023 · +0.29 · +0.56 |
| Q2 | 150 · +0.56 · +0.77 | 976 · +0.23 · +0.49 |
| Q3 | 150 · +0.27 · +0.48 | 991 · +0.24 · +0.51 |
| Q4 | 150 · +0.17 · +0.30 | 972 · +0.18 · +0.37 |
| Q5 | 150 · +0.06 · +0.10 | 1,055 · -0.02 · -0.05 |

**5 Against the benchmark (the same events, the same return)**

| cell | 2016–20 | 2021 … 12-23 |
|---|---|---|
| ⭐ DawnFader WON, pm \$ ≥ \$10M (GH-62c) — r_vs | (2) | 43 · +7.39 · +9.08 |
| the same — GH-62c's o2x (first 09:30 VWAP → 15:30, no stop) | (2) | 43 · +6.25 · +8.86 |
| dv0407 ≥ \$2M, r7 ≤ −10 % (DawnFader days 34%) | 11 · +1.70 · +5.47 | 88 · +1.75 · +5.84 |
| ↳ not a DawnFader day | 11 · +1.62 · +5.31 | 56 · +0.99 · +3.64 |
| dv0407 ≥ \$2M, dd_hi ≤ −20 % (DawnFader days 40%) | 13 · +1.70 · +5.60 | 149 · +0.88 · +3.85 |
| ↳ not a DawnFader day | 13 · +1.63 · +5.47 | 87 · +0.67 · +2.88 |
| dv0407 ≥ \$2M, pm \$ ≥ \$10M, r7 ≤ −10 % (DawnFader days 37%) | 11 · +1.75 · +5.73 | 73 · +1.80 · +6.20 |
| ↳ not a DawnFader day | 11 · +1.67 · +5.58 | 43 · +0.98 · +3.69 |
| dv0407 ≥ \$2M, pm \$ ≥ \$10M, dd_hi ≤ −20 % (DawnFader days 44%) | 12 · +1.90 · +6.22 | 106 · +1.03 · +4.75 |
| ↳ not a DawnFader day | 12 · +1.82 · +6.10 | 55 · +0.73 · +3.33 |
| dv0407 ≥ \$2M, n0407 ≥ 1,000, pm \$ ≥ \$10M, r7 ≤ −10 % (DawnFader days 46%) | 7 · +2.48 · +7.36 | 60 · +2.07 · +7.32 |
| ↳ not a DawnFader day | 7 · +2.34 · +7.17 | 30 · +1.21 · +4.93 |

**`data/equity/gaphv/early_all.md`** (GH-76b)

**GH-76b "Early activity + a fade since 07:00" on every active stock-day (floors post hoc)**

1,514,620 stock-days with premarket \$ ≥ \$100k (45,101 earnings days out). DawnFader days present: 5,508 of 5,678. Cells: trades/yr · PF − 1 · mean %, 2016–20 | 2021 … 12-23; r_vs, gross.

EARLY (dv0407 ≥ \$1M and n0407 ≥ 1,000 bars, DawnFader's p5): 32,126 events; of them open ≥ \$1 87%, dv60 ≥ \$500k 74%; DawnFader days among them 16%.

**1 On DawnFader's own days: the fade measures vs WON**

| | days | r7 median | dd_hi median | slope7 median (/h) | z7 median |
|---|---|---|---|---|---|
| won (0 losing legs) | 2,327 | -4.2% | -30.8% | -0.015 | -0.52 |
| lost (≥ 1) | 3,181 | -3.8% | -22.8% | -0.016 | -0.57 |

Spearman with "won": r7 -0.04 · dd_hi -0.27 · slope7 -0.02 · z7 +0.01

**2 EARLY, any price: the move since 07:00 (r7) — r_vs**

| r7 | 2016–20 | 2021 … 12-23 | of them DawnFader days |
|---|---|---|---|
| [−∞, -30%) | 4 · -0.77 · -20.57 | 40 · +1.82 · +8.72 | 63% |
| [-30%, -20%) | 7 · +2.40 · +8.17 | 92 · +0.32 · +2.39 | 60% |
| [-20%, -10%) | 16 · +1.22 · +5.89 | 325 · +0.39 · +2.52 | 51% |
| [-10%, -5%) | 20 · +0.89 · +3.51 | 419 · +0.33 · +1.85 | 35% |
| [-5%, +0%) | 60 · +0.26 · +0.63 | 2,091 · +0.08 · +0.20 | 8% |
| [+0%, +5%) | 61 · +0.62 · +1.34 | 1,798 · +0.23 · +0.56 | 7% |
| [+5%, +∞) | 21 · +0.78 · +5.87 | 467 · +0.36 · +2.66 | 34% |

**2 EARLY, any price: the drop from the 04:00–07:00 high (dd_hi) — r_vs**

| dd_hi | 2016–20 | 2021 … 12-23 | of them DawnFader days |
|---|---|---|---|
| [−∞, -50%) | 3 · -0.88 · -28.21 | 108 · +0.15 · +1.18 | 71% |
| [-50%, -30%) | 14 · +1.29 · +6.84 | 451 · +0.25 · +1.71 | 62% |
| [-30%, -20%) | 18 · +0.66 · +3.85 | 496 · +0.29 · +1.85 | 43% |
| [-20%, -10%) | 21 · +1.65 · +6.17 | 589 · +0.28 · +1.64 | 27% |
| [-10%, -5%) | 25 · +0.20 · +0.77 | 412 · +0.29 · +1.31 | 10% |
| [-5%, +0%) | 72 · +0.09 · +0.21 | 2,399 · +0.17 · +0.29 | 1% |
| [+0%, +∞) | 35 · +1.18 · +3.63 | 778 · +0.37 · +1.03 | 7% |

**2 EARLY, open ≥ \$1: the move since 07:00 (r7) — r_vs**

| r7 | 2016–20 | 2021 … 12-23 | of them DawnFader days |
|---|---|---|---|
| [−∞, -30%) | 3 · -0.91 · -32.20 | 26 · +1.05 · +6.14 | 60% |
| [-30%, -20%) | 5 · +1.91 · +7.83 | 57 · +0.46 · +3.09 | 60% |
| [-20%, -10%) | 15 · +0.90 · +4.74 | 206 · +0.27 · +1.88 | 49% |
| [-10%, -5%) | 18 · +1.06 · +3.81 | 293 · +0.32 · +1.79 | 28% |
| [-5%, +0%) | 57 · +0.18 · +0.44 | 1,933 · +0.05 · +0.13 | 5% |
| [+0%, +5%) | 60 · +0.73 · +1.42 | 1,687 · +0.21 · +0.45 | 4% |
| [+5%, +∞) | 20 · +1.00 · +6.93 | 334 · +0.38 · +2.66 | 28% |

**2 EARLY, open ≥ \$1: the drop from the 04:00–07:00 high (dd_hi) — r_vs**

| dd_hi | 2016–20 | 2021 … 12-23 | of them DawnFader days |
|---|---|---|---|
| [−∞, -50%) | 2 · -0.89 · -31.82 | 69 · +0.12 · +0.97 | 66% |
| [-50%, -30%) | 11 · +0.68 · +4.45 | 249 · +0.23 · +1.58 | 60% |
| [-30%, -20%) | 17 · +0.74 · +4.10 | 302 · +0.13 · +0.93 | 38% |
| [-20%, -10%) | 18 · +1.44 · +6.02 | 438 · +0.32 · +1.80 | 23% |
| [-10%, -5%) | 23 · +0.24 · +0.80 | 366 · +0.19 · +0.87 | 9% |
| [-5%, +0%) | 71 · +0.19 · +0.39 | 2,369 · +0.14 · +0.24 | 1% |
| [+0%, +∞) | 35 · +1.39 · +3.93 | 743 · +0.40 · +0.98 | 5% |

**3 The early-activity floors, post hoc, at r7 ≤ −10 % (open ≥ \$1) — r_vs**

| dv0407 at least \\ n0407 at least | 0 | 300 | 1,000 | 3,000 |
|---|---|---|---|---|
| \$0M | 836 · +0.38 · +1.97 | 423 · +0.39 · +2.39 | 303 · +0.38 · +2.54 | 190 · +0.33 · +2.56 |
| \$0.25M | 443 · +0.38 · +2.28 | 402 · +0.38 · +2.38 | 303 · +0.38 · +2.54 | 190 · +0.33 · +2.56 |
| \$1M | 332 · +0.34 · +2.27 | 323 · +0.36 · +2.38 | 289 · +0.37 · +2.51 | 190 · +0.33 · +2.56 |
| \$5M | 208 · +0.43 · +3.01 | 208 · +0.43 · +2.97 | 201 · +0.41 · +2.89 | 172 · +0.36 · +2.74 |

(2021 … 12-23 only.)

**4 Which fade measure grades best? Quintiles inside EARLY, open ≥ \$1 (27,910; cuts on 2016–20)**

**r7** (cuts -0.0635, -0.00927, +0.00189, +0.0213; Spearman with r_vs -0.016 | -0.010)

| quintile | 2016–20 | 2021 … 12-23 |
|---|---|---|
| Q1 | 36 · +0.27 · +1.90 | 486 · +0.33 · +2.16 |
| Q2 | 35 · +0.41 · +1.18 | 998 · +0.12 · +0.43 |
| Q3 | 35 · +0.26 · +0.43 | 1,326 · +0.04 · +0.07 |
| Q4 | 35 · +0.52 · +0.96 | 1,105 · +0.13 · +0.24 |
| Q5 | 36 · +1.03 · +5.05 | 622 · +0.38 · +2.10 |

**dd_hi** (cuts -0.165, -0.0501, -0.0152, -0.000354; Spearman with r_vs -0.105 | -0.095)

| quintile | 2016–20 | 2021 … 12-23 |
|---|---|---|
| Q1 | 36 · +0.33 · +2.42 | 761 · +0.19 · +1.35 |
| Q2 | 35 · +0.63 · +2.42 | 663 · +0.25 · +1.23 |
| Q3 | 35 · +0.02 · +0.06 | 976 · +0.13 · +0.29 |
| Q4 | 35 · +0.58 · +0.74 | 1,365 · +0.15 · +0.19 |
| Q5 | 36 · +1.40 · +3.90 | 772 · +0.40 · +0.96 |

**slope7** (cuts -0.0249, -0.00567, +3.39e-05, +0.00651; Spearman with r_vs -0.074 | -0.024)

| quintile | 2016–20 | 2021 … 12-23 |
|---|---|---|
| Q1 | 36 · +0.41 · +3.03 | 517 · +0.32 · +2.06 |
| Q2 | 35 · +0.24 · +0.86 | 774 · +0.22 · +0.81 |
| Q3 | 35 · +0.31 · +0.52 | 1,250 · +0.19 · +0.31 |
| Q4 | 35 · +0.05 · +0.09 | 1,202 · +0.06 · +0.11 |
| Q5 | 36 · +1.28 · +5.03 | 793 · +0.23 · +1.17 |

**z7** (cuts -1.08, -0.47, +0.176, +0.908; Spearman with r_vs -0.073 | -0.025)

| quintile | 2016–20 | 2021 … 12-23 |
|---|---|---|
| Q1 | 36 · +0.07 · +0.38 | 992 · +0.28 · +0.96 |
| Q2 | 35 · +0.56 · +2.17 | 930 · +0.14 · +0.51 |
| Q3 | 35 · +0.82 · +2.39 | 904 · +0.28 · +0.86 |
| Q4 | 35 · +0.86 · +2.87 | 888 · +0.24 · +0.69 |
| Q5 | 36 · +0.59 · +1.76 | 822 · +0.14 · +0.38 |

**5 Against the A+ cell (the same events, the same return)**

| cell | 2016–20 | 2021 … 12-23 | DawnFader days |
|---|---|---|---|
| ⭐ A+: DawnFader WON, pm \$ ≥ \$10M, open ≥ \$1 — r_vs | (2) | 127 · +2.11 · +6.94 | 100% |
| the same — o2x (GH-62c) | (2) | 127 · +2.82 · +8.07 | 100% |
| EARLY, open ≥ \$1, r7 ≤ −10 % | 23 · +0.12 · +1.05 | 289 · +0.37 · +2.51 | 52% |
| ↳ not a DawnFader day | 22 · +0.11 · +0.92 | 130 · +0.39 · +2.31 | — |
| EARLY, open ≥ \$1, dd_hi ≤ −20 % | 30 · +0.19 · +1.53 | 621 · +0.17 · +1.19 | 50% |
| ↳ not a DawnFader day | 30 · +0.18 · +1.44 | 299 · +0.19 · +1.21 | — |
| EARLY, open ≥ \$1, pm \$ ≥ \$10M, r7 ≤ −10 % | 17 · +0.05 · +0.53 | 211 · +0.46 · +3.18 | 63% |
| ↳ not a DawnFader day | 17 · +0.04 · +0.36 | 70 · +0.73 · +3.88 | — |
| EARLY, open ≥ \$1, pm \$ ≥ \$10M, dd_hi ≤ −20 % | 22 · +0.09 · +0.87 | 366 · +0.27 · +2.05 | 64% |
| ↳ not a DawnFader day | 22 · +0.08 · +0.74 | 120 · +0.31 · +2.09 | — |
| EARLY, open ≥ \$1, pm \$ ≥ \$10M, r7 ≤ −10 %, dd_hi ≤ −20 % | 14 · -0.10 · -1.20 | 181 · +0.39 · +2.90 | 66% |
| ↳ not a DawnFader day | 14 · -0.12 · -1.43 | 54 · +0.61 · +3.62 | — |

**`data/equity/gaphv/early_add.md`** (GH-76c)

**GH-76c DawnFader's ingredients as plain features: the spike over D's after-hours EWMA, and no re-spike**

1,469,519 active stock-days (earnings out); D's EWMA known for 99.9%. Cells: trades/yr · PF − 1 · mean %, 2016–20 | 2021 … 12-23; r_vs, gross.

**1 On DawnFader's own days: the new features vs WON**

| | days | dew_hi median | rehi7 median | share re-spiked (rehi7 > 0) | retr median | retr07 median |
|---|---|---|---|---|---|---|
| won (0 losing legs) | 2,327 | +46% | -22.2% | 1% | 0.20 | 0.20 |
| lost (≥ 1) | 3,181 | +55% | -10.6% | 27% | 0.37 | 0.33 |

Spearman with "won": dew_hi -0.13 · rehi7 -0.38 · retr -0.30 · retr07 -0.22 · dd_hi -0.27

**2 The ladder: DawnFader's ingredients one at a time (EARLY, open ≥ \$1, pm \$ ≥ \$10M to start)**

| cell | 2016–20 | 2021 … 12-23 | DawnFader days | its non-DawnFader days, 2021 … 12-23 |
|---|---|---|---|---|
| ⭐ A+: DawnFader WON, pm \$ ≥ \$10M, open ≥ \$1 | (2) | 127 · +2.11 · +6.94 | 100% | — |
| EARLY, open ≥ \$1, pm \$ ≥ \$10M | 166 · +0.51 · +1.86 | 3,796 · +0.24 · +0.68 | 11% | 3,372 · +0.22 · +0.47 |
| + the spike: dew_hi ≥ +10 % | 53 · +0.64 · +4.53 | 752 · +0.36 · +2.49 | 54% | 328 · +0.48 · +2.61 |
| + no re-spike: rehi7 ≤ 0 | 34 · +0.05 · +0.39 | 553 · +0.29 · +1.94 | 57% | 223 · +0.48 · +2.41 |
| + a small rebound: retr ≤ 0.5 | 24 · +0.04 · +0.30 | 383 · +0.42 · +2.62 | 62% | 135 · +0.55 · +2.62 |
| + the fade: dd_hi ≤ −20 % | 15 · +0.06 · +0.62 | 272 · +0.35 · +2.51 | 73% | 65 · +0.48 · +3.02 |
| (alt) spike + no re-spike + dd_hi ≤ −20 %, no rebound cut | 18 · -0.11 · -1.27 | 311 · +0.29 · +2.23 | 72% | 77 · +0.56 · +3.50 |
| (alt) spike + retr07 ≤ 0.5 (the rebound before 07:00) + dd_hi ≤ −20 % | 15 · +0.18 · +1.68 | 249 · +0.26 · +2.04 | 72% | 62 · +0.42 · +2.77 |

**3 The spike × the re-spike (EARLY, open ≥ \$1, pm \$ ≥ \$10M; 2021 … 12-23)**

| dew_hi \\ rehi7 | [−∞, -30%) | [-30%, -20%) | [-20%, -10%) | [-10%, +0%) | [+0%, +∞) |
|---|---|---|---|---|---|
| [−∞, +0%) | 3 · -0.66 · -7.57 | 2 · -0.50 · -3.57 | 8 · -0.02 · -0.12 | 385 · -0.11 · -0.20 | 322 · +0.32 · +0.44 |
| [+0%, +10%) | 2 · -0.52 · -5.38 | 5 · -0.47 · -4.37 | 20 · +0.51 · +2.71 | 1,345 · +0.07 · +0.13 | 950 · +0.29 · +0.50 |
| [+10%, +30%) | 4 · -0.60 · -9.60 | 11 · +1.09 · +4.69 | 52 · +0.70 · +3.52 | 157 · +0.51 · +2.31 | 105 · +0.94 · +4.68 |
| [+30%, +60%) | 7 · +0.47 · +2.68 | 25 · +0.44 · +2.88 | 56 · -0.07 · -0.65 | 57 · +0.13 · +0.93 | 52 · +0.31 · +2.61 |
| [+60%, +100%) | 17 · +0.82 · +4.63 | 26 · +0.80 · +3.90 | 24 · +0.43 · +2.74 | 22 · +0.20 · +1.71 | 23 · +0.16 · +1.79 |
| [+100%, +∞) | 46 · -0.06 · -0.69 | 19 · +0.48 · +3.29 | 20 · +0.15 · +1.60 | 10 · +0.63 · +5.30 | 20 · +0.76 · +7.12 |

**4 Inside the spike cell (EARLY, open ≥ \$1, pm \$ ≥ \$10M, dew_hi ≥ +10 %; 4,734): quintiles (cuts on 2016–20)**

**retr** (cuts +0.152, +0.318, +0.602, +1.26)

| quintile | 2016–20 | 2021 … 12-23 |
|---|---|---|
| Q1 | 11 · -0.20 · -2.14 | 146 · +0.50 · +2.93 |
| Q2 | 11 · +1.56 · +5.66 | 157 · +0.49 · +3.03 |
| Q3 | 11 · -0.14 · -1.57 | 157 · +0.33 · +2.18 |
| Q4 | 11 · +1.56 · +7.94 | 164 · +0.04 · +0.31 |
| Q5 | 11 · +2.58 · +12.76 | 129 · +0.63 · +4.46 |

**retr07** (cuts +0.169, +0.329, +0.476, +0.739)

| quintile | 2016–20 | 2021 … 12-23 |
|---|---|---|
| Q1 | 11 · +1.41 · +5.21 | 173 · +0.35 · +2.34 |
| Q2 | 11 · -0.03 · -0.42 | 174 · +0.20 · +1.47 |
| Q3 | 11 · +1.94 · +9.67 | 130 · +0.49 · +3.31 |
| Q4 | 11 · +1.08 · +5.64 | 171 · +0.43 · +2.94 |
| Q5 | 11 · +0.31 · +2.55 | 104 · +0.42 · +2.57 |

**rehi7** (cuts -0.14, -0.0607, -0.0135, +0.0637)

| quintile | 2016–20 | 2021 … 12-23 |
|---|---|---|
| Q1 | 11 · +0.01 · +0.09 | 238 · +0.18 · +1.42 |
| Q2 | 11 · +0.45 · +2.80 | 147 · +0.44 · +2.80 |
| Q3 | 11 · -0.37 · -3.41 | 131 · +0.47 · +2.46 |
| Q4 | 11 · +3.10 · +8.08 | 116 · +0.31 · +1.87 |
| Q5 | 11 · +2.53 · +15.09 | 120 · +0.62 · +4.82 |

**dd_hi** (cuts -0.3, -0.189, -0.091, -0.0135)

| quintile | 2016–20 | 2021 … 12-23 |
|---|---|---|
| Q1 | 11 · -0.23 · -3.15 | 187 · +0.32 · +2.44 |
| Q2 | 11 · +0.63 · +4.34 | 158 · +0.29 · +2.18 |
| Q3 | 11 · +0.50 · +3.50 | 158 · +0.49 · +3.02 |
| Q4 | 11 · +0.72 · +3.91 | 142 · +0.19 · +1.06 |
| Q5 | 11 · +5.43 · +14.04 | 107 · +0.59 · +4.11 |

</details>

## GH-65b — the cross prints' LISTING for Tape B: the bulk trades files merge Tapes A and B before 2026-09-22 (2027-01-02)

The bulk trades files before 2026-09-22 record Tapes A and B both as **tape 1** (SPY / GDX / IWM: tape 1 on 2026-09-18, tape 2 on 2026-09-22), so
`build_cross_prints.py` (which takes the listing from the tape) labelled every NYSE American / Arca / Cboe listing NYSE and took its open from NYSE's
own opening print. The listing instead = **the exchange whose condition-16 (official open) print is the largest** — every exchange prints its own
open, the listing auction crosses by far the most (2023-03-14: SPY Arca 387,160 sh vs Nasdaq 39; IBM NYSE 74,712 vs Arca 10). Checked on 30 days since
2026-09-22 (true tapes; `scripts/equity/cross_listing_fix.py validate`): 96.2 % right overall, **99.3 % at ≥ 1,000 sh, 99.9 % at ≥ 10,000 sh, 100 %
at ≥ 100,000 sh**; every miss says Arca (an illiquid name whose own auction barely traded, or an ADR). Relabelled the U0930 / D0930 trades
(`cross_listing_fix.py fix` → `data/equity/gaphv/listing_fix.parquet`): of 664 tape-1 ticker-days before 2026-09-22, **618 NYSE**, 45 Arca, 1 NYSE
American — **GH-65's "NYSE has the edge" stands** (it was measured on real NYSE names). The books' returns are unaffected (they take the open from the
census, not the cross prints). ⏭ The full fix: `D:\trading-edge-bulk\build_cross_prints.fsx` (2027-01-02, run from Windows: every exchange's
condition 15–19 prints, the trades files' schema → `D:\trading-edge-bulk\cross_prints\`), then GH-65 rerun on it.

## GH-62e / 62f — DawnFader's liquid days: the price features against the losing legs; the move from the FIRST entry (2027-01-02, user: "Do any of these features work as well as the DawnFader leg counts?" … "What if we measure the move since the first DawnFader entry instead of 7 ET?")

`scripts/equity/gaphv_dawn_feats.py` → `dawn_feats.md`, `scripts/equity/gaphv_dawn_first.py` → `dawn_first.md` (GH-62d's 2,649 liquid DawnFader days:
premarket \$ ≥ \$10M, open ≥ \$1; o2x = the first 09:30 1 s VWAP → 15:30, no stop).
- **The U-shapes are |move| in disguise**: |r7| (|p0925 / p0700 − 1|) Q1 … Q5 +0.02 / +0.37 / +0.62 / +0.55 / **+1.36 · +9.1 %**; |slope7| +0.15 … +1.11;
  the losing legs by 09:25 +0.22 … +1.45. The same 373 days (as "≥ 3 losing legs") from each feature's better tail: |r7| +1.47, |slope7| +1.61, the
  legs +1.24 — level in 2024–26 (~+1.1 each).
- **Complementary** (ρ legs ~ |r7| +0.22): 3+ losing legs on a flat |r7| +0.84; a big |r7| with no losing leg +0.58; flat & no squeeze +0.01 (2024–26).
- From the **first entry** (GH-62f): the absolute versions are weaker (|rf| Q5 +1.14, |slope_f| Q5 +1.48); the SIGNED rf (p0925 / the first entry − 1)
  is the leg count made continuous (ρ +0.58): risen 30–60 % over the first short +1.72 · +10.4 %, > 60 % **+1.03 and +0.92 WITH the volatility stop**.

## ⭐ GH-77 — |the move since 07:00| on EVERY liquid stock-day (2027-01-02, user: "Do it.")

`scripts/equity/gaphv_move7.py` → `move7.md`. early_all's 100,030 liquid stock-days (premarket \$ ≥ \$10M — the premarket \$, not dv60, GH-62c — open ≥
\$1), 2016-08 … 2026-12, the official-open short → 15:30 (r_hold; r_vs with GapV4's volatility stop). **Monotone and every era**: |r7| 0–3 % +0.05,
3–6 % +0.27, 6–10 % +0.41, 10–15 % +0.55, 15–25 % +0.55, 25–40 % +0.63, 40–70 % +0.59, ≥ 70 % +0.66 · +7.5 %; every band ≥ 3 % positive in 2016–20,
2021–23 and 2024–26; |r7| ≥ 15 % positive every year 2017–26 (~420 a year lately). Both directions (fell: best at 25–40 % +1.12; rose: from 40 % up);
within every gap band; the more liquid the better (≥ \$100M premarket, |r7| ≥ 15 %: +0.87 · +6.7 %, +0.80 with the stop); DawnFader's days are the
stronger subset (25–40 %: +2.46 vs +0.36).

**GH-77b** (`gaphv_move7_checks.py` → `move7_checks.md`): the books hold only ~25 % of the big-move days (U0930 is +1.0 in every |r7| band, ρ +0.08);
the |r7| ≥ 10 % days OUTSIDE the books, 448 a year, +0.54 · +3.7 % — fading by era (+1.06 / +0.64 / +0.43). rv25 < 0.25 kills it at every |r7|;
**a big move now BELOW the premarket VWAP is the cell** (|r7| 25–40 % & trend ≤ −10 %: +2.55 · +9.5 %; the same move at the VWAP −0.06); z_pm's
bottom third the same (+0.70 / +0.96 / +1.56 across 10–40 %).

## ⭐ GH-77c–f — the premarket's VOLATILITY, its VARIANCE RATIO and the z-score replace |the move| (2027-01-02, user: "calculate a volatility score using mean absolute log-returns using 30s slots like FlushFader does … Also what about using the standard deviation? We could also try the variance ratio")

`scripts/equity/gaphv_pmvol.py` → `pmvol.md`, `gaphv_vr.py` → `vr.md`, `gaphv_sdz.py` → `sdz.md`, `gaphv_vwapdist.py` → `vwapdist.md`. Per stock-day, the
1 s bars in 30 s slots (volume-weighted), log returns between consecutive PRESENT slots (FlushFader's rule), 07:00–09:25 and 04:00–09:25:
**mar** = the mean |log return| (bp), **sd** = their std (bp), **vr** = the Lo–MacKinlay variance ratio VR(k) = Var(the overlapping k-slot returns) /
(k · Var(the 1-slot returns)) ≈ 1 + 2 Σ_{j<k} (1 − j/k) ρ_j — > 1 the premarket moved in RUNS (positive autocorrelation), < 1 it chopped.
- **mar ≡ sd** (ρ 0.99) and **07:00 ≡ 04:00** (ρ 0.98); alone they match |r7| (top decile +0.54 each), not better; within |r7| 6–25 % the high-
  volatility third is far better (10–15 %: +0.98 · +5.9 % vs +0.16).
- **The variance ratio is new** (32 % overlap with |r7|'s top decile) and **survives the stop**: the big movers by vr10 < 0.5 −0.13 … 1.25–1.6
  **+1.00 · +5.8 % (+0.84 with the stop)**. The horizon barely matters (GH-77d: vr5 / 10 / 20 / 40 ρ 0.86–0.96; the top 40 % beat the bottom 40 % in
  every era at every k) → k = 10 (5 min).
- **The three together — a floor, vr10 > 1.25, z_pm ≤ −1** (GH-77e): sd7 top 10 % (≥ 47 bp) 90 a year, **+1.60 · +6.9 %, +1.01 with the stop**,
  2024–26 +1.28 (the stop +0.87); sd7 top 5 % +2.13 · +8.7 %. Inside that cell **|r7| adds nothing** (< 6 % +1.74, no gradient) — the volatility,
  the trend and the location measure what |r7| stood for; sd7 still grades (thirds +0.68 / +1.69 / +2.69).
- **The z-score, not the VWAP distance** (GH-77f): z_pm ~ pm_trend ρ +0.92; inside sd7 top 10 % & vr10 > 1.25 the low fifth of the SIGNED z is best in
  every era (2024–26 +1.33, the stop +1.09) vs |z| +1.09, the VWAP distance +0.96, |VWAP distance| +0.67 — far below +1.34 vs far above +0.68; the
  high side fails once the trend is required (z ≥ +1 & vr10 > 1.25: +0.31, 2024–26 +0.04).
- **The floors** (in the cell, sums = Σ r_hold a year, % of one leg): the sd7 floor's bands below 30 bp make nothing (10–30 bp −0.29 … +0.12), so
  **30 bp (the 85th percentile) maximizes the sum** (103 a year, +1.51 · +6.3 %, +652 a year; the sum is flat from there to no floor). Lowering vr10 to
  0.8 or z to −0.5 adds trades at a lower PF (vr10 > 0.8: 265 a year +0.60, sum +908; z ≤ −0.5: 192 a year +1.09, sum +986). Premarket \$ below
  \$10M adds nothing in 2024–26 (the core's \$1–2M −0.22, \$2–5M −0.02, \$5–10M +0.35; \$25–100M +1.38, ≥ \$100M +3.04). **rv25 ≥ 0.5 removes losers**
  (the looser cell's rv25 < 0.5: 75 a year −0.20, 2024–26 −0.60 · −5.0 %).
- **DawnFader's losing legs size it** (in the core at sd7 ≥ 30 bp, 1,081 days, 233 DawnFader days): no DawnFader trade +1.53 · +5.8 % (848); DawnFader &
  0 losing +0.54 (2024–26 +0.26); **DawnFader & 1–2 losing +2.46 · +10.8 %, +1.42 with the stop** (114; 2024–26 +2.52); ≥ 3 losing +1.94 but +0.09 with
  the stop (29).

## ⭐ GH-77g — OUT OF SAMPLE: the cuts fixed on 2016-08 … 2023, read on 2024–26 (2027-01-02, user: "Yes")

`scripts/equity/gaphv_oos.py` → `oos.md`. 1,080 rules (premarket \$ {5, 10, 25 M} × rv25 {0, 0.25, 0.5, 1} × sd7 {10 … 88 bp} × vr10 {0.8 … 1.6} ×
z_pm {−0.5, −1, −1.5}), chosen on TRAIN (7.4 years), read on TEST (3.0 years) once:
- **Chosen on TRAIN (best PF − 1 with ≥ 40 a year): \$10M · rv25 ≥ 0.5 · sd7 ≥ 47 · vr10 > 1.25 · z ≤ −1 → TEST 195 a year +1.29 · +6.5 % (the stop
  +0.88)** — GH-77e's core (chosen on all the data, sd7 ≥ 30) TEST 203 a year **+1.29 · +6.4 %** (the stop +0.89): the full-sample pick gained nothing.
- All 509 rules with enough trades are profitable on TEST (median +0.91, p10 +0.59); the TRAIN ranking carries (TRAIN Q5 → TEST +1.09, Q1 → +0.71; ρ
  +0.42, the sums +0.78). Per cut on TEST: vr10 peaks at 1.25 in both; z ≤ −1 best (−1.5 overfit TRAIN: +0.65); an rv25 gate of 0.25–0.5 helps
  (none +0.75, gated +0.95); premarket \$ ≥ \$25M +1.08.
- TRAIN → TEST PF shrinks (+2.4 → +1.3; the era, as every table shows 2016–21 strongest); trades a year ×4 in 2024–26 (the core ~50 → ~200).
- ⚠ Not pristine: 2024–26 appeared in the day's tables and the features were found on all the data — this clears the CUTS, not the discovery. The clean
  test is the Oms's shadow, forward.

**The rule (GH-77g):** the official-open short (the LOO at 09:29:25) → 15:30 when premarket \$ ≥ \$10M, open ≥ \$1, rv25 ≥ 0.5, sd7 (07:00–09:25, 30 s
slots) ≥ 30–47 bp, vr10 > 1.25, z_pm ≤ −1; a second tier (half size) vr10 0.8–1.25 or z −1 … −0.5 (GH-77e: 383 a year +0.84 · +4.6 % with rv25 ≥ 0.5).
Sizing: sd7 above the floor; DawnFader's losing legs (1–2 up, 0 down). ⏭ the exit (the volatility stop gives up ~⅓ here); the borrow (GH-77h); the
previous day's high / low revisited (GH-75) inside the cell.

## GH-77h — IBKR BORROW for the new opening short (2027-01-02, user: "do the borrow study")

`scripts/equity/gaphv_rule_borrow.py` (the looser cell as a signal list, the core tagged: 3,979 signals, 1,837 tickers) → `borrow_check.py --system
file` (iBorrowDesk account 3: 316 units) → `scripts/equity/gaphv_rule_borrow_report.py` → `rule_borrow.md`. Same-day covers, no fee: availability at
the ~08:50 snapshot (a day missing from the line = nothing available).
- Data for 86 % (no line 428, mostly delisted). **About HALF borrowable** (≥ \$5k known): core 2024–26 50 %, the looser cell 51 % (GH-49's books ~75 %:
  these are hotter names); the median known \$ when there is any is thin lately (core 2024–26 \$97k vs \$724k in 2021–23).
- **No selection against the edge**: the borrowable trades do as well or better — core 2024–26 +1.65 · +6.7 % vs not +1.34; all years +2.24 vs +1.46;
  the looser cell +0.94 vs +0.63. With the stop, borrowable: core +1.76 · +6.5 %, looser +0.91.
- **Size does not bind**: the core's borrowable book +2.09 at ≥ \$5k (54 %) … +2.58 at ≥ \$50k (42 %) … +2.26 at ≥ \$100k (35 %), 2021–26.
- → Expect ~half the signals traded: the core ~100 a year at 2024–26's rate.

## GH-77i — the previous day's RANGE and the earnings filter inside the rule (2027-01-02, user: "Where the stock is relative to yesterday high or low price was also a feature that had some effect, so it might be worth revisiting it")

`scripts/equity/gaphv_rule_prevrange.py` → `rule_prevrange.md`. pos = (p0925 − yesterday's regular-session low) / its range (GH-75's definition).
- **The core is positive in every band**; the best is JUST ABOVE yesterday's high (pos 1…1.5: 119 days **+3.72 · +9.8 %, +2.26 with the stop**; 2024–26
  +3.33) — GH-75's failed breakout — and far below the low (+2.67, 47); the weakest well above (1.5…3: +1.00, the stop +0.64). A sizing feature.
- **The second tier's days below yesterday's low lose their edge** (pos < −0.5: +0.27; −0.5…0: +0.17; 2021–23 −0.31 / −0.05; 331 days) — drop them from
  the second tier; its lower half is strong (+1.45 · +6.3 %, every era), the upper half weak (+0.43).
- **Earnings overnight** (4.2 % of the days): no difference (core +1.83 on 23 vs +1.59; looser +0.88 vs +0.66) — no filter needed.

<details>
<summary>The run reports — `data/equity/gaphv/` dawn_feats.md, dawn_first.md, move7.md, move7_checks.md, pmvol.md, vr.md, sdz.md, vwapdist.md, oos.md, rule_borrow.md, rule_prevrange.md — click to expand</summary>

**`data/equity/gaphv/dawn_feats.md`**

**GH-62e DawnFader's liquid days: the price features against the losing legs by 09:25**

2,649 liquid DawnFader days (premarket \$ ≥ \$10M, open ≥ \$1), 2020-09 … 2026-12. Cells: PF − 1 · mean %. Quintiles are of each feature over these days (Q1 = lowest).

**1 Each feature by quintile — open → 15:30 (o2x)**

| feature | Q1 | Q2 | Q3 | Q4 | Q5 | ρ (Spearman) with o2x |
|---|---|---|---|---|---|---|
| r7 | +1.37 · +7.3 % | +0.66 · +4.5 % | +0.22 · +1.7 % | +0.14 · +1.1 % | +0.65 · +5.9 % | -0.00 |
| abs_r7 | +0.02 · +0.1 % | +0.37 · +2.6 % | +0.62 · +4.5 % | +0.55 · +4.1 % | +1.36 · +9.1 % | +0.16 |
| slope7 | +1.49 · +7.9 % | +0.30 · +2.5 % | +1.01 · +5.1 % | +0.04 · +0.3 % | +0.47 · +4.7 % | -0.02 |
| abs_slope7 | +0.15 · +1.2 % | +0.66 · +3.9 % | +0.46 · +3.3 % | +0.49 · +4.1 % | +1.11 · +8.0 % | +0.13 |
| z7 | +0.66 · +4.5 % | +0.53 · +3.7 % | +0.41 · +3.3 % | +0.76 · +5.3 % | +0.48 · +3.8 % | +0.02 |
| dd_hi | +1.04 · +6.4 % | +0.43 · +3.0 % | +0.20 · +1.9 % | +0.59 · +3.8 % | +0.69 · +5.4 % | +0.02 |
| pm_trend | +0.95 · +5.3 % | +0.60 · +4.0 % | +0.37 · +3.0 % | +0.42 · +3.0 % | +0.57 · +5.2 % | +0.06 |
| z_pm | +0.47 · +2.8 % | +0.80 · +4.9 % | +0.36 · +2.8 % | +0.68 · +5.1 % | +0.53 · +4.9 % | +0.11 |
| rehi7 | +0.58 · +4.0 % | +0.52 · +3.6 % | +0.08 · +0.7 % | +0.65 · +3.8 % | +1.12 · +8.4 % | +0.08 |
| retr | +0.89 · +5.0 % | +0.65 · +3.9 % | +0.52 · +3.9 % | +0.12 · +1.1 % | +0.80 · +6.6 % | +0.07 |
| dew_hi | +0.54 · +3.5 % | +0.51 · +3.6 % | +0.20 · +1.8 % | +0.80 · +4.9 % | +0.84 · +6.7 % | +0.09 |
| losing legs (0 / 1 / 2 / 3–4 / 5+) | +0.22 · +1.8 % | +0.59 · +4.3 % | +0.78 · +5.4 % | +1.45 · +7.6 % | +0.90 · +9.2 % | +0.12 |

**2 The same, the open short with the volatility stop (r_vs)**

| feature | Q1 | Q2 | Q3 | Q4 | Q5 | ρ with r_vs |
|---|---|---|---|---|---|---|
| r7 | +0.60 · +4.3 % | +0.37 · +2.7 % | +0.22 · +1.6 % | -0.01 · -0.1 % | +0.45 · +4.2 % | +0.01 |
| abs_r7 | -0.10 · -0.8 % | +0.38 · +2.5 % | +0.54 · +3.9 % | +0.20 · +1.7 % | +0.66 · +5.3 % | +0.11 |
| slope7 | +0.77 · +5.0 % | +0.13 · +1.2 % | +0.71 · +4.0 % | +0.08 · +0.5 % | +0.18 · +2.0 % | -0.02 |
| abs_slope7 | +0.10 · +0.7 % | +0.60 · +3.5 % | +0.17 · +1.5 % | +0.22 · +2.0 % | +0.61 · +4.9 % | +0.09 |
| z7 | +0.40 · +3.0 % | +0.50 · +3.3 % | +0.08 · +0.7 % | +0.54 · +3.8 % | +0.22 · +1.8 % | +0.02 |
| dd_hi | +0.35 · +2.7 % | +0.31 · +2.3 % | +0.19 · +1.6 % | +0.31 · +2.3 % | +0.47 · +3.8 % | +0.04 |
| pm_trend | +0.37 · +2.6 % | +0.28 · +2.1 % | +0.43 · +3.2 % | +0.18 · +1.5 % | +0.36 · +3.4 % | +0.07 |
| z_pm | +0.26 · +1.7 % | +0.50 · +3.4 % | +0.15 · +1.2 % | +0.42 · +3.4 % | +0.31 · +2.9 % | +0.09 |
| rehi7 | +0.17 · +1.4 % | +0.39 · +2.7 % | +0.05 · +0.5 % | +0.29 · +2.0 % | +0.75 · +6.0 % | +0.09 |
| retr | +0.63 · +3.7 % | +0.26 · +1.9 % | +0.36 · +2.8 % | +0.00 · +0.0 % | +0.47 · +4.2 % | +0.05 |
| dew_hi | +0.74 · +4.0 % | +0.32 · +2.4 % | +0.07 · +0.7 % | +0.48 · +3.4 % | +0.23 · +2.2 % | +0.03 |
| losing legs | +0.14 · +1.1 % | +0.36 · +2.8 % | +0.50 · +3.7 % | +0.58 · +4.2 % | +0.31 · +3.9 % | +0.10 |

**3 The same number of days as "≥ 3 losing legs" (373) from each feature's better tail — o2x, by era**

"Better tail" is picked on the whole sample (so it flatters the features slightly); the rest = the other days.

| selection | 2020–23 | 2024–26 | all | the rest, all |
|---|---|---|---|---|
| ≥ 3 losing legs | +3.73 · +12.0 % | +1.14 · +7.7 % | +1.24 · +8.0 % | +0.46 · +3.5 % |
| r7 lowest 373 | +10.33 · +16.6 % | +1.32 · +7.0 % | +1.83 · +8.6 % | +0.43 · +3.4 % |
| abs_r7 highest 373 | +5.97 · +18.7 % | +1.05 · +8.1 % | +1.47 · +10.1 % | +0.42 · +3.1 % |
| slope7 lowest 373 | +29.96 · +17.6 % | +1.19 · +7.1 % | +1.60 · +8.4 % | +0.44 · +3.4 % |
| abs_slope7 highest 373 | +11.70 · +19.9 % | +1.15 · +8.3 % | +1.61 · +10.2 % | +0.41 · +3.1 % |
| z7 lowest 373 | +2.40 · +10.4 % | +0.36 · +2.8 % | +0.52 · +3.9 % | +0.56 · +4.1 % |
| dd_hi lowest 373 | +7.82 · +17.5 % | +0.89 · +5.8 % | +1.22 · +7.3 % | +0.47 · +3.6 % |
| pm_trend highest 373 | +4.01 · +13.6 % | +0.55 · +5.8 % | +0.85 · +7.6 % | +0.50 · +3.5 % |
| z_pm highest 373 | +3.46 · +12.2 % | +0.36 · +3.8 % | +0.62 · +5.7 % | +0.55 · +3.8 % |
| rehi7 highest 373 | +1.35 · +10.5 % | +0.96 · +8.4 % | +1.02 · +8.8 % | +0.47 · +3.3 % |
| retr lowest 373 | +4.74 · +14.8 % | +0.61 · +3.5 % | +0.99 · +5.3 % | +0.51 · +3.9 % |
| dew_hi highest 373 | +1.55 · +12.1 % | +0.72 · +6.4 % | +0.85 · +7.3 % | +0.50 · +3.6 % |

**4 Is the leg count the move since 07:00 in disguise? Losing legs within r7's quintiles — o2x**

| r7 quintile | its r7 range | 0 losing | 1–2 | ≥ 3 | mean losing legs |
|---|---|---|---|---|---|
| Q1 (fell most) | -70 … -15 % | +0.90 · +6.0 % (158) | +1.67 · +7.7 % (259) | +1.59 · +8.5 % (113) | 1.54 |
| Q2 | -15 … -8 % | +0.67 · +4.0 % (223) | +0.51 · +4.0 % (247) | +1.65 · +8.1 % (60) | 1.05 |
| Q3 | -8 … -2 % | +0.03 · +0.2 % (229) | +0.23 · +1.8 % (248) | +1.71 · +7.5 % (52) | 0.98 |
| Q4 | -2 … +6 % | -0.09 · -0.8 % (240) | +0.36 · +2.3 % (243) | +0.45 · +4.4 % (47) | 0.91 |
| Q5 (rose most) | +6 … +413 % | -0.04 · -0.5 % (88) | +0.74 · +6.6 % (341) | +1.13 · +9.4 % (101) | 1.60 |

ρ (Spearman) of the losing legs with: r7 +0.01, abs_r7 +0.22, slope7 +0.00, abs_slope7 +0.19, z7 +0.00, dd_hi +0.20, pm_trend +0.17, z_pm +0.21, rehi7 +0.34, retr +0.23, dew_hi +0.25

**5 The absolute move since 07:00 × the losing legs — o2x (days)**

| | 0 losing | 1–2 | ≥ 3 |
|---|---|---|---|
| |r7| low third (0–6 %) | +0.11 · +0.8 % (394) | +0.18 · +1.3 % (403) | +0.84 · +6.1 % (86) |
| mid third (6–14 %) | +0.15 · +1.3 % (347) | +0.59 · +4.3 % (433) | +1.30 · +7.7 % (103) |
| high third (14–413 %) | +0.58 · +4.6 % (197) | +1.08 · +7.6 % (502) | +1.41 · +9.1 % (184) |

By era (PF − 1 · mean), the corner cells:

| cell | 2020–23 | 2024–26 |
|---|---|---|
| |r7| low third & 0 losing | +0.90 · +4.7 % (62) | +0.01 · +0.0 % (332) |
| |r7| high third & ≥ 3 losing | — (11) | +1.35 · +9.0 % (173) |
| |r7| high third, any legs | +5.22 · +15.5 % (157) | +0.68 · +5.4 % (726) |
| ≥ 3 losing, any |r7| | +3.73 · +12.0 % (27) | +1.14 · +7.7 % (346) |

**`data/equity/gaphv/dawn_first.md`**

**GH-62f The move and the slope since the FIRST DawnFader entry, against the 07:00 versions**

2,649 liquid DawnFader days; the first entry a median 27 min after 04:00 (p10 4, p90 153); slope_f on a median 10071 bars. Cells: PF − 1 · mean %, open → 15:30 (o2x).

ρ (Spearman): rf ~ r7 +0.51, abs_rf ~ abs_r7 +0.42, slope_f ~ slope7 +0.53; with the losing legs: rf +0.58, abs_rf -0.04, slope_f +0.28, abs_slope_f +0.09

**1 By quintile — o2x**

| feature | Q1 | Q2 | Q3 | Q4 | Q5 | ρ with o2x | its Q1 / Q5 cut |
|---|---|---|---|---|---|---|---|
| rf | +1.00 · +5.8 % | +0.27 · +2.2 % | +0.37 · +2.5 % | +0.25 · +1.9 % | +0.96 · +8.1 % | +0.09 | ≤ -0.233 / ≥ +0.089 |
| abs_rf | +0.30 · +2.3 % | +0.39 · +2.7 % | +0.18 · +1.6 % | +0.93 · +5.7 % | +1.14 · +8.3 % | +0.12 | ≤ +0.057 / ≥ +0.305 |
| slope_f | +1.20 · +6.2 % | +0.41 · +2.9 % | +0.45 · +3.0 % | +0.29 · +2.3 % | +0.62 · +6.1 % | +0.07 | ≤ -0.069 / ≥ +0.016 |
| abs_slope_f | +0.25 · +2.0 % | +0.47 · +3.3 % | +0.38 · +2.8 % | +0.44 · +3.5 % | +1.48 · +8.8 % | +0.08 | ≤ +0.014 / ≥ +0.085 |
| r7 | +1.37 · +7.3 % | +0.66 · +4.5 % | +0.22 · +1.7 % | +0.14 · +1.1 % | +0.65 · +5.9 % | -0.00 | ≤ -0.151 / ≥ +0.057 |
| abs_r7 | +0.02 · +0.1 % | +0.37 · +2.6 % | +0.62 · +4.5 % | +0.55 · +4.1 % | +1.36 · +9.1 % | +0.16 | ≤ +0.031 / ≥ +0.203 |
| slope7 | +1.49 · +7.9 % | +0.30 · +2.5 % | +1.01 · +5.1 % | +0.04 · +0.3 % | +0.47 · +4.7 % | -0.02 | ≤ -0.064 / ≥ +0.020 |
| abs_slope7 | +0.15 · +1.2 % | +0.66 · +3.9 % | +0.46 · +3.3 % | +0.49 · +4.1 % | +1.11 · +8.0 % | +0.13 | ≤ +0.012 / ≥ +0.082 |

**2 The open short with the volatility stop (r_vs)**

| feature | Q1 | Q2 | Q3 | Q4 | Q5 |
|---|---|---|---|---|---|
| rf | +0.38 · +2.7 % | +0.37 · +2.6 % | +0.25 · +1.8 % | +0.15 · +1.2 % | +0.44 · +4.3 % |
| abs_rf | +0.26 · +1.9 % | +0.19 · +1.5 % | +0.10 · +0.9 % | +0.61 · +4.1 % | +0.50 · +4.3 % |
| slope_f | +0.50 · +3.3 % | +0.33 · +2.3 % | +0.11 · +0.9 % | +0.30 · +2.2 % | +0.39 · +4.0 % |
| abs_slope_f | +0.25 · +1.9 % | +0.20 · +1.6 % | +0.26 · +2.1 % | +0.24 · +2.0 % | +0.70 · +5.2 % |
| r7 | +0.60 · +4.3 % | +0.37 · +2.7 % | +0.22 · +1.6 % | -0.01 · -0.1 % | +0.45 · +4.2 % |
| abs_r7 | -0.10 · -0.8 % | +0.38 · +2.5 % | +0.54 · +3.9 % | +0.20 · +1.7 % | +0.66 · +5.3 % |
| slope7 | +0.77 · +5.0 % | +0.13 · +1.2 % | +0.71 · +4.0 % | +0.08 · +0.5 % | +0.18 · +2.0 % |
| abs_slope7 | +0.10 · +0.7 % | +0.60 · +3.5 % | +0.17 · +1.5 % | +0.22 · +2.0 % | +0.61 · +4.9 % |

**3 The same number of days as "≥ 3 losing legs" (373), each feature's better tail — o2x**

| selection | 2020–23 | 2024–26 | all | the rest |
|---|---|---|---|---|
| ≥ 3 losing legs | +3.73 · +12.0 % | +1.14 · +7.7 % | +1.24 · +8.0 % | +0.46 · +3.5 % |
| rf highest 373 | +3.19 · +15.7 % | +1.11 · +9.2 % | +1.31 · +10.2 % | +0.43 · +3.1 % |
| abs_rf highest 373 | +4.39 · +16.0 % | +0.82 · +7.2 % | +1.07 · +8.6 % | +0.47 · +3.4 % |
| slope_f lowest 373 | +7.14 · +15.4 % | +1.19 · +5.9 % | +1.56 · +7.2 % | +0.46 · +3.6 % |
| abs_slope_f highest 373 | +4.88 · +16.5 % | +1.01 · +7.2 % | +1.26 · +8.4 % | +0.46 · +3.4 % |
| r7 lowest 373 | +10.33 · +16.6 % | +1.32 · +7.0 % | +1.83 · +8.6 % | +0.43 · +3.4 % |
| abs_r7 highest 373 | +5.97 · +18.7 % | +1.05 · +8.1 % | +1.47 · +10.1 % | +0.42 · +3.1 % |
| slope7 lowest 373 | +29.96 · +17.6 % | +1.19 · +7.1 % | +1.60 · +8.4 % | +0.44 · +3.4 % |
| abs_slope7 highest 373 | +11.70 · +19.9 % | +1.15 · +8.3 % | +1.61 · +10.2 % | +0.41 · +3.1 % |

**4 |rf| × the losing legs — o2x (days)**

| | 0 losing | 1–2 | ≥ 3 |
|---|---|---|---|
| |rf| low third (0–10 %) | -0.01 · -0.1 % (213) | +0.27 · +2.1 % (567) | +0.99 · +4.7 % (103) |
| mid third (10–23 %) | +0.07 · +0.6 % (349) | +0.51 · +4.1 % (444) | +1.06 · +6.9 % (90) |
| high third (23–474 %) | +0.56 · +3.9 % (376) | +1.79 · +9.9 % (327) | +1.40 · +10.4 % (180) |

**5 The signed move since the first entry, in bands — o2x (days)**

| rf | days | o2x | r_vs | mean losing legs |
|---|---|---|---|---|
| (-1.0, -0.5] | 57 | +0.72 · +5.3 % | +0.09 · +0.8 % | 0.35 |
| (-0.5, -0.3] | 235 | +0.87 · +5.4 % | +0.27 · +2.1 % | 0.38 |
| (-0.3, -0.15] | 640 | +0.45 · +3.2 % | +0.46 · +3.1 % | 0.60 |
| (-0.15, -0.05] | 606 | +0.36 · +2.6 % | +0.19 · +1.4 % | 0.86 |
| (-0.05, 0.05] | 463 | +0.30 · +2.2 % | +0.23 · +1.7 % | 1.27 |
| (0.05, 0.15] | 221 | +0.42 · +3.5 % | +0.25 · +2.3 % | 1.91 |
| (0.15, 0.3] | 170 | +0.80 · +6.7 % | +0.22 · +2.4 % | 2.42 |
| (0.3, 0.6] | 149 | +1.72 · +10.4 % | +0.54 · +5.2 % | 2.73 |
| (0.6, 1000000000.0] | 108 | +1.03 · +11.4 % | +0.92 · +8.1 % | 3.47 |

**`data/equity/gaphv/move7.md`**

**GH-77 |The move since 07:00| on every liquid stock-day**

100,030 liquid stock-days (premarket \$ ≥ \$10M, open ≥ \$1, a 07:00 price), 2016-08 … 2026-12, 4,531 tickers; 2,649 of them DawnFader days. All of them: r_hold +0.23 · +0.42 % (100,030), r_vs +0.20 · +0.36 % (100,030).

**1 |r7| in bands — the short from the open, no stop (r_hold) and with the volatility stop (r_vs); trades a year**

| \|r7\| | days | a year | r_hold | r_vs | r_hold 2016–20 | r_hold 2021–23 | r_hold 2024–26 |
|---|---|---|---|---|---|---|---|
| 0–3 % | 82,087 | 7893 | +0.05 · +0.07 % | +0.06 · +0.07 % | +0.10 · +0.10 % (15,382) | +0.08 · +0.11 % (22,408) | +0.02 · +0.03 % (44,297) |
| 3–6 % | 7,929 | 762 | +0.27 · +0.72 % | +0.22 · +0.59 % | +0.24 · +0.53 % (1,626) | +0.31 · +0.85 % (2,425) | +0.26 · +0.72 % (3,878) |
| 6–10 % | 3,552 | 342 | +0.41 · +1.64 % | +0.45 · +1.71 % | +0.73 · +1.88 % (680) | +0.64 · +2.28 % (1,126) | +0.23 · +1.14 % (1,746) |
| 10–15 % | 2,065 | 199 | +0.55 · +2.65 % | +0.39 · +1.96 % | +0.89 · +2.97 % (324) | +0.75 · +3.35 % (676) | +0.39 · +2.10 % (1,065) |
| 15–25 % | 1,941 | 187 | +0.55 · +3.25 % | +0.41 · +2.53 % | +1.38 · +5.56 % (245) | +1.06 · +4.93 % (587) | +0.27 · +1.85 % (1,109) |
| 25–40 % | 1,040 | 100 | +0.63 · +4.29 % | +0.47 · +3.29 % | +0.36 · +3.19 % (128) | +0.40 · +3.25 % (310) | +0.89 · +5.07 % (602) |
| 40–70 % | 782 | 75 | +0.59 · +5.28 % | +0.55 · +4.59 % | +0.61 · +6.31 % (97) | +0.88 · +6.13 % (227) | +0.48 · +4.65 % (458) |
| ≥ 70 % | 634 | 61 | +0.66 · +7.49 % | +0.58 · +5.51 % | +1.81 · +13.23 % (70) | +0.40 · +4.89 % (144) | +0.63 · +7.43 % (420) |

ρ (Spearman) |r7| ~ r_hold +0.097, ~ r_vs +0.091; |slope7| ~ r_hold +0.093

**2 Fell against rose since 07:00 — r_hold (r_vs)**

| \|r7\| | fell | rose |
|---|---|---|
| 0–3 % | +0.02 · +0.03 % (41,441) (+0.01 · +0.02 %) | +0.08 · +0.10 % (40,646) (+0.11 · +0.13 %) |
| 3–6 % | +0.14 · +0.40 % (3,963) (+0.08 · +0.24 %) | +0.42 · +1.04 % (3,966) (+0.37 · +0.94 %) |
| 6–10 % | +0.35 · +1.52 % (1,780) (+0.42 · +1.70 %) | +0.49 · +1.77 % (1,772) (+0.48 · +1.72 %) |
| 10–15 % | +0.53 · +2.61 % (1,008) (+0.32 · +1.71 %) | +0.57 · +2.68 % (1,057) (+0.46 · +2.20 %) |
| 15–25 % | +0.72 · +3.77 % (836) (+0.43 · +2.60 %) | +0.45 · +2.85 % (1,105) (+0.39 · +2.47 %) |
| 25–40 % | +1.12 · +5.59 % (291) (+0.73 · +3.96 %) | +0.50 · +3.79 % (749) (+0.40 · +3.02 %) |
| 40–70 % | +0.47 · +4.29 % (114) (+0.15 · +1.36 %) | +0.61 · +5.45 % (668) (+0.63 · +5.14 %) |
| ≥ 70 % | +0.54 · +3.50 % (21) (+0.12 · +0.88 %) | +0.66 · +7.63 % (613) (+0.59 · +5.67 %) |

**3 DawnFader's days against the rest — r_hold**

| \|r7\| | DawnFader days | every other liquid day |
|---|---|---|
| 0–3 % | +0.00 · +0.02 % (501) | +0.05 · +0.07 % (81,586) |
| 3–6 % | +0.61 · +3.59 % (412) | +0.23 · +0.56 % (7,517) |
| 6–10 % | +0.44 · +3.42 % (481) | +0.40 · +1.36 % (3,071) |
| 10–15 % | +0.49 · +3.75 % (427) | +0.58 · +2.36 % (1,638) |
| 15–25 % | +0.70 · +5.15 % (475) | +0.49 · +2.63 % (1,466) |
| 25–40 % | +2.46 · +10.55 % (213) | +0.36 · +2.68 % (827) |
| 40–70 % | +1.18 · +10.87 % (108) | +0.49 · +4.39 % (674) |
| ≥ 70 % | +0.85 · +11.13 % (32) | +0.65 · +7.30 % (602) |

**4 By premarket dollar volume — r_hold, \|r7\| ≥ 15 % against < 6 %**

| premarket \$ | all | \|r7\| < 6 % | \|r7\| ≥ 15 % | \|r7\| ≥ 15 %, r_vs |
|---|---|---|---|---|
| \$1–3M | +0.09 · +0.11 % (220,977) | +0.06 · +0.07 % (214,073) | +0.74 · +3.75 % (1,238) | +0.57 · +2.99 % (1,238) |
| \$3–10M | +0.09 · +0.13 % (132,662) | +0.05 · +0.07 % (126,214) | +0.30 · +1.95 % (1,659) | +0.27 · +1.73 % (1,659) |
| \$10–25M | +0.15 · +0.26 % (48,649) | +0.07 · +0.10 % (44,674) | +0.30 · +2.18 % (1,405) | +0.20 · +1.45 % (1,405) |
| \$25–100M | +0.26 · +0.52 % (35,839) | +0.09 · +0.14 % (31,500) | +0.68 · +5.05 % (2,098) | +0.55 · +4.05 % (2,098) |
| ≥ \$100M | +0.40 · +0.71 % (15,542) | +0.14 · +0.18 % (13,842) | +0.87 · +6.70 % (894) | +0.80 · +5.45 % (894) |

**5 |r7| ≥ 15 %, liquid, by year — r_hold | r_vs**

| year | days | r_hold | r_vs | the gap's median |
|---|---|---|---|---|
| 2016 | 12 | (12) | (12) | -8 % |
| 2017 | 37 | +0.69 · +3.09 % | +0.76 · +3.27 % | +19 % |
| 2018 | 45 | +0.17 · +1.15 % | +0.17 · +1.15 % | +29 % |
| 2019 | 71 | +0.28 · +2.52 % | +0.35 · +3.00 % | +30 % |
| 2020 | 375 | +1.19 · +7.76 % | +0.65 · +5.07 % | +48 % |
| 2021 | 583 | +1.18 · +6.47 % | +1.11 · +5.89 % | +29 % |
| 2022 | 328 | +0.42 · +3.14 % | +0.68 · +3.95 % | +35 % |
| 2023 | 357 | +0.40 · +3.35 % | +0.19 · +1.69 % | +47 % |
| 2024 | 611 | +0.55 · +4.40 % | +0.30 · +2.45 % | +46 % |
| 2025 | 996 | +0.40 · +3.27 % | +0.34 · +2.56 % | +36 % |
| 2026 | 982 | +0.58 · +4.48 % | +0.53 · +3.75 % | +35 % |

**6 Is it the gap? |r7| ≥ 15 % against < 6 %, within the gap — r_hold**

| gap | \|r7\| < 6 % | 6–15 % | ≥ 15 % |
|---|---|---|---|
| ≤ −10 % | +0.20 · +0.57 % (1,720) | +0.49 · +1.73 % (831) | +0.19 · +0.98 % (531) |
| −10…−2 % | -0.02 · -0.03 % (15,026) | +0.24 · +0.67 % (821) | +1.74 · +7.16 % (67) |
| ±2 % | +0.06 · +0.05 % (51,716) | +0.73 · +2.16 % (232) | +2.00 · +8.40 % (43) |
| +2…+10 % | +0.13 · +0.23 % (17,673) | +0.71 · +1.96 % (1,059) | +0.77 · +3.82 % (114) |
| +10…+30 % | +0.27 · +0.93 % (2,916) | +0.45 · +2.00 % (1,721) | +0.74 · +3.67 % (1,117) |
| > +30 % | +0.15 · +1.14 % (965) | +0.43 · +3.46 % (953) | +0.59 · +5.45 % (2,525) |

**`data/equity/gaphv/move7_checks.md`**

**GH-77b |The move since 07:00| against the decided books, and with rvol / the premarket trend / z_pm**

100,030 liquid stock-days; 3,408 of them are U0930 / D0930 rule trades (3,015 / 393) — of the books' 7,666 trades, 44% are liquid by this floor.

**1 Overlap — by |r7|: the share in a book, the books' trades (their own exits, y), and the days outside the books (r_hold)**

| \|r7\| | days | in U0930 / D0930 | U0930 trades (y) | D0930 trades (y) | outside the books (r_hold) | outside, with the stop (r_vs) |
|---|---|---|---|---|---|---|
| 0–3 % | 82,087 | 1% / 0% | +0.97 · +3.30 % (527) | +1.54 · +4.64 % (25) | +0.03 · +0.04 % (81,535) | +0.04 · +0.05 % |
| 3–6 % | 7,929 | 6% / 1% | +1.07 · +3.84 % (443) | +0.52 · +2.56 % (54) | +0.22 · +0.54 % (7,432) | +0.16 · +0.41 % |
| 6–10 % | 3,552 | 14% / 2% | +1.04 · +3.80 % (481) | +0.28 · +1.41 % (76) | +0.33 · +1.27 % (2,995) | +0.37 · +1.36 % |
| 10–15 % | 2,065 | 21% / 4% | +1.17 · +4.42 % (440) | -0.02 · -0.10 % (78) | +0.39 · +1.96 % (1,547) | +0.23 · +1.18 % |
| 15–25 % | 1,941 | 25% / 4% | +1.24 · +4.86 % (488) | +0.94 · +3.46 % (82) | +0.49 · +2.91 % (1,371) | +0.30 · +1.95 % |
| 25–40 % | 1,040 | 30% / 4% | +0.75 · +3.96 % (313) | +1.48 · +5.43 % (38) | +0.66 · +4.55 % (689) | +0.46 · +3.22 % |
| ≥ 40 % | 1,416 | 23% / 3% | +0.92 · +6.10 % (323) | +0.15 · +1.22 % (40) | +0.62 · +6.59 % (1,053) | +0.51 · +4.79 % |

Inside U0930: ρ (Spearman) |r7| ~ y +0.082 over 3,015 trades; by era, |r7| < 6 % against ≥ 15 %: 2016–20 +2.06 · +5.85 % vs +0.82 · +5.02 %; 2021–23 +0.95 · +3.36 % vs +0.84 · +4.38 %; 2024–26 +0.83 · +3.02 % vs +1.19 · +5.47 %

Inside D0930: ρ (Spearman) |r7| ~ y +0.032 over 393 trades; by era, |r7| < 6 % against ≥ 15 %: 2016–20 (8) vs +0.31 · +1.70 %; 2021–23 +0.67 · +3.24 % vs +1.25 · +5.18 %; 2024–26 +0.67 · +3.14 % vs +0.48 · +2.42 %

The |r7| ≥ 10 % days OUTSIDE the books: 4,660 (448 a year), r_hold +0.54 · +3.67 % (4,660), r_vs +0.37 · +2.52 % (4,660); by era: 2016–20 +1.06 · +5.15 % (601); 2021–23 +0.64 · +4.05 % (1,196); 2024–26 +0.43 · +3.20 % (2,863). Their gap: median +26 %, |gap| < 2 % for 2%; rv25 median 70.95.

**2a |r7| × rv25 — r_hold**

| \|r7\| | rv25 < 0.25 | rv25 0.25–0.5 | rv25 0.5–1 | rv25 1–2 | rv25 2–5 | rv25 ≥ 5 |
|---|---|---|---|---|---|---|
| 0–3 % | +0.02 · +0.02 % (77,098) | +0.02 · +0.04 % (1,779) | +0.15 · +0.33 % (987) | +0.68 · +1.22 % (558) | +0.70 · +1.41 % (493) | +0.33 · +1.74 % (1,168) |
| 3–6 % | +0.07 · +0.14 % (5,425) | +0.17 · +0.46 % (731) | +0.56 · +1.49 % (425) | +0.63 · +1.80 % (267) | +0.47 · +2.05 % (211) | +0.65 · +3.56 % (870) |
| 6–10 % | +0.18 · +0.46 % (1,405) | +0.47 · +1.12 % (444) | +0.53 · +2.02 % (266) | +0.92 · +3.00 % (200) | +1.88 · +4.94 % (216) | +0.33 · +2.44 % (1,021) |
| 10–15 % | +0.16 · +0.52 % (364) | +0.48 · +1.36 % (269) | +0.41 · +1.54 % (185) | +0.98 · +4.03 % (137) | +1.11 · +3.73 % (139) | +0.57 · +3.66 % (971) |
| 15–25 % | +0.22 · +0.86 % (115) | +0.17 · +0.63 % (161) | +0.72 · +2.19 % (182) | +0.53 · +2.27 % (126) | +0.48 · +2.37 % (156) | +0.60 · +4.21 % (1,201) |
| 25–40 % | (5) | -0.22 · -1.16 % (29) | -0.03 · -0.14 % (53) | +0.14 · +0.83 % (55) | +1.09 · +4.45 % (94) | +0.69 · +5.09 % (804) |
| ≥ 40 % | (1) | (2) | (13) | +0.71 · +3.78 % (37) | -0.12 · -0.90 % (67) | +0.67 · +6.84 % (1,296) |

**2b |r7| × the premarket trend (p0925 / the premarket VWAP − 1) — r_hold**

| \|r7\| | trend ≤ −10 % | trend −10…−3 % | trend ±3 % | trend +3…+10 % | trend > +10 % |
|---|---|---|---|---|---|
| 0–3 % | -0.29 · -3.62 % (232) | +0.39 · +2.28 % (548) | +0.05 · +0.06 % (81,154) | +0.10 · +0.51 % (144) | (9) |
| 3–6 % | +0.61 · +3.36 % (227) | +0.52 · +2.22 % (733) | +0.21 · +0.47 % (6,657) | +0.13 · +0.55 % (307) | (5) |
| 6–10 % | +0.68 · +4.22 % (333) | +0.27 · +1.46 % (884) | +0.39 · +1.20 % (1,932) | +0.72 · +2.24 % (396) | (7) |
| 10–15 % | +0.41 · +2.67 % (407) | +1.15 · +4.66 % (572) | +0.34 · +1.34 % (763) | +0.26 · +1.51 % (307) | (16) |
| 15–25 % | +0.91 · +5.02 % (571) | +0.85 · +4.17 % (438) | +0.09 · +0.58 % (573) | +0.64 · +3.81 % (307) | +0.17 · +2.18 % (52) |
| 25–40 % | +2.55 · +9.45 % (305) | +0.62 · +3.81 % (182) | -0.06 · -0.47 % (264) | +0.59 · +4.29 % (216) | +0.08 · +1.17 % (73) |
| ≥ 40 % | +0.34 · +4.35 % (212) | +0.64 · +6.27 % (163) | +0.63 · +4.71 % (306) | +0.88 · +7.43 % (333) | +0.62 · +7.52 % (402) |

**2c |r7| × z_pm (terciles of the liquid days) — r_hold**

z_pm terciles cut at -0.60 / +0.46

| \|r7\| | z_pm low | mid | high |
|---|---|---|---|
| 0–3 % | +0.09 · +0.12 % (26,119) | +0.04 · +0.05 % (28,222) | +0.03 · +0.03 % (27,744) |
| 3–6 % | +0.23 · +0.67 % (3,064) | +0.46 · +1.26 % (2,142) | +0.16 · +0.36 % (2,723) |
| 6–10 % | +0.35 · +1.61 % (1,536) | +0.54 · +2.23 % (1,013) | +0.37 · +1.11 % (1,003) |
| 10–15 % | +0.70 · +3.33 % (978) | +0.51 · +2.49 % (603) | +0.31 · +1.47 % (484) |
| 15–25 % | +0.96 · +4.65 % (952) | +0.28 · +1.93 % (560) | +0.27 · +1.86 % (429) |
| 25–40 % | +1.56 · +7.21 % (429) | +0.23 · +1.79 % (315) | +0.31 · +2.72 % (296) |
| ≥ 40 % | +0.62 · +6.26 % (265) | +0.59 · +5.49 % (487) | +0.65 · +6.85 % (664) |

(borrow signal list: 6,462 |r7| ≥ 10 % days → data/equity/gaphv/move7_borrow_signals.parquet)

**`data/equity/gaphv/pmvol.md`**

**GH-77c Premarket volatility (30 s slots) against |the move since 07:00|**

100,030 liquid stock-days; the features need ≥ 12 present slots (07:00 window: 100% have them, 04:00: 100%). Present slots, median: 07:00–09:25 264 of 290, 04:00–09:25 457 of 650. Cells: PF − 1 · mean % of the open short → 15:30 (r_hold).

ρ (Spearman) between the features: abs_r7~mar7 +0.67, mar7~sd7 +0.99, mar7~mar4 +0.98, abs_r7~vr7 +0.38, mar7~vr7 +0.15, mar7~rv25 +0.66

**1 Deciles — r_hold (the top decile split again into its halves)**

| feature | ρ with r_hold | D1 | D2 | D3 | D4 | D5 | D6 | D7 | D8 | D9 | D10 | D10 upper half | top-decile cut |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| abs_r7 | +0.097 | +0.02 · +0.01 % | +0.01 · +0.01 % | +0.10 · +0.09 % | +0.11 · +0.11 % | +0.02 · +0.03 % | -0.07 · -0.11 % | +0.07 · +0.12 % | +0.13 · +0.24 % | +0.24 · +0.62 % | +0.54 · +3.09 % | +0.61 · +4.38 % | 0.0601 |
| mv7 | +0.098 | +0.02 · +0.02 % | -0.00 · -0.00 % | +0.06 · +0.06 % | +0.08 · +0.08 % | +0.08 · +0.10 % | +0.02 · +0.02 % | +0.11 · +0.18 % | +0.09 · +0.17 % | +0.18 · +0.51 % | +0.55 · +3.09 % | +0.61 · +4.35 % | 0.0582 |
| mar7 | +0.106 | +0.03 · +0.01 % | +0.06 · +0.04 % | +0.07 · +0.06 % | +0.09 · +0.09 % | +0.06 · +0.07 % | +0.00 · +0.00 % | +0.07 · +0.11 % | +0.01 · +0.02 % | +0.13 · +0.34 % | +0.54 · +3.49 % | +0.65 · +5.21 % | 30.3 |
| sd7 | +0.104 | +0.03 · +0.02 % | +0.05 · +0.04 % | +0.07 · +0.06 % | +0.13 · +0.14 % | +0.03 · +0.04 % | -0.00 · -0.00 % | +0.05 · +0.08 % | +0.03 · +0.06 % | +0.13 · +0.34 % | +0.55 · +3.46 % | +0.67 · +5.16 % | 47.2 |
| vr7 | +0.077 | +0.01 · +0.01 % | -0.05 · -0.06 % | +0.06 · +0.07 % | +0.05 · +0.07 % | +0.04 · +0.06 % | +0.14 · +0.24 % | +0.17 · +0.34 % | +0.26 · +0.65 % | +0.52 · +1.30 % | +0.48 · +1.53 % | +0.45 · +1.56 % | 1.37 |
| mv4 | +0.090 | +0.09 · +0.08 % | +0.09 · +0.08 % | +0.05 · +0.05 % | +0.05 · +0.06 % | +0.10 · +0.12 % | +0.09 · +0.12 % | +0.10 · +0.15 % | +0.04 · +0.07 % | +0.18 · +0.48 % | +0.52 · +3.01 % | +0.47 · +3.75 % | 0.0838 |
| mar4 | +0.104 | +0.02 · +0.01 % | +0.05 · +0.04 % | +0.05 · +0.04 % | +0.12 · +0.12 % | +0.05 · +0.06 % | +0.02 · +0.03 % | +0.05 · +0.08 % | -0.00 · -0.00 % | +0.15 · +0.39 % | +0.53 · +3.44 % | +0.61 · +4.88 % | 32.8 |
| sd4 | +0.103 | +0.00 · +0.00 % | +0.05 · +0.04 % | +0.09 · +0.08 % | +0.10 · +0.10 % | +0.06 · +0.07 % | +0.03 · +0.04 % | +0.04 · +0.06 % | -0.00 · -0.01 % | +0.20 · +0.51 % | +0.53 · +3.33 % | +0.58 · +4.50 % | 56.2 |
| vr4 | +0.080 | +0.00 · +0.00 % | +0.06 · +0.07 % | -0.03 · -0.03 % | +0.02 · +0.03 % | +0.15 · +0.20 % | +0.13 · +0.23 % | +0.02 · +0.06 % | +0.30 · +0.67 % | +0.42 · +1.15 % | +0.54 · +1.85 % | +0.60 · +2.27 % | 1.29 |

**2 The top decile of each feature, by era and with the stop — and its overlap with |r7|'s top decile**

| feature | 2016–20 | 2021–23 | 2024–26 | with the stop (r_vs) | shares days with \|r7\|'s top decile |
|---|---|---|---|---|---|
| abs_r7 | +0.86 · +3.60 % (1,539) | +0.69 · +3.53 % (3,068) | +0.42 · +2.70 % (5,396) | +0.46 · +2.55 % | 100% |
| mv7 | +0.90 · +3.67 % (1,547) | +0.67 · +3.45 % (3,059) | +0.43 · +2.71 % (5,378) | +0.45 · +2.49 % | 93% |
| mar7 | +1.14 · +5.80 % (1,145) | +0.72 · +4.26 % (2,827) | +0.38 · +2.68 % (6,012) | +0.46 · +2.91 % | 73% |
| sd7 | +1.15 · +5.65 % (1,163) | +0.70 · +4.08 % (2,788) | +0.40 · +2.75 % (6,033) | +0.46 · +2.83 % | 73% |
| vr7 | +0.67 · +1.61 % (1,802) | +0.50 · +1.59 % (3,351) | +0.42 · +1.45 % (4,831) | +0.43 · +1.33 % | 32% |
| mv4 | +0.79 · +3.49 % (1,495) | +0.67 · +3.49 % (3,055) | +0.40 · +2.61 % (5,439) | +0.43 · +2.45 % | 75% |
| mar4 | +1.11 · +5.52 % (1,204) | +0.73 · +4.26 % (2,821) | +0.37 · +2.63 % (5,964) | +0.45 · +2.84 % | 71% |
| sd4 | +1.08 · +4.97 % (1,317) | +0.73 · +4.12 % (2,766) | +0.37 · +2.60 % (5,906) | +0.44 · +2.73 % | 70% |
| vr4 | +0.76 · +2.21 % (1,304) | +0.61 · +2.13 % (2,995) | +0.46 · +1.62 % (5,690) | +0.40 · +1.40 % | 36% |

**3 Does volatility add to |r7|? mar7 terciles within |r7| bands — r_hold (days)**

| \|r7\| | mar7 low third | mid | high | its mar7 cuts (bp) |
|---|---|---|---|---|
| 0–3 % | +0.05 · +0.03 % (27,302) | +0.07 · +0.08 % (27,302) | +0.04 · +0.09 % (27,302) | 4 / 7 |
| 3–6 % | +0.15 · +0.25 % (2,640) | +0.05 · +0.11 % (2,640) | +0.46 · +1.79 % (2,641) | 12 / 20 |
| 6–10 % | +0.10 · +0.25 % (1,184) | +0.30 · +1.04 % (1,183) | +0.60 · +3.64 % (1,184) | 21 / 36 |
| 10–15 % | +0.16 · +0.55 % (688) | +0.30 · +1.49 % (688) | +0.98 · +5.90 % (689) | 33 / 53 |
| 15–25 % | +0.29 · +1.25 % (647) | +0.44 · +2.85 % (647) | +0.82 · +5.64 % (647) | 48 / 70 |
| 25–40 % | +0.86 · +3.85 % (347) | +0.66 · +4.61 % (346) | +0.49 · +4.42 % (347) | 71 / 100 |
| ≥ 40 % | +0.63 · +4.58 % (472) | +1.07 · +8.78 % (472) | +0.37 · +5.46 % (472) | 113 / 162 |

**4 And |r7| within mar7 deciles — r_hold**

| mar7 decile | its range (bp) | \|r7\| < 6 % | 6–15 % | ≥ 15 % |
|---|---|---|---|---|
| D1 | 0–2 | +0.03 · +0.01 % (9,982) | (1) | (1) |
| D2 | 2–3 | +0.06 · +0.04 % (9,984) | — | — |
| D3 | 3–4 | +0.07 · +0.06 % (9,981) | (1) | (2) |
| D4 | 4–5 | +0.09 · +0.09 % (9,980) | (2) | (2) |
| D5 | 5–7 | +0.06 · +0.07 % (9,979) | (3) | (2) |
| D6 | 7–8 | +0.00 · +0.00 % (9,975) | (7) | (2) |
| D7 | 8–11 | +0.06 · +0.10 % (9,909) | +0.31 · +0.58 % (69) | (6) |
| D8 | 11–15 | +0.01 · +0.02 % (9,593) | -0.00 · -0.00 % (379) | (12) |
| D9 | 15–30 | +0.08 · +0.20 % (7,704) | +0.30 · +0.82 % (2,112) | +0.22 · +0.59 % (168) |
| D10 | 30–940 | +0.38 · +2.08 % (2,740) | +0.55 · +3.14 % (3,042) | +0.61 · +4.65 % (4,202) |

**5 The variance ratio within the big movers (|r7| ≥ 10 %) — r_hold**

| vr7 | days | r_hold | r_vs |
|---|---|---|---|
| (0.0, 0.5] | 220 | -0.13 · -0.70 % | -0.23 · -1.30 % |
| (0.5, 0.8] | 763 | +0.23 · +1.58 % | +0.11 · +0.76 % |
| (0.8, 1.0] | 999 | +0.35 · +2.43 % | +0.26 · +1.82 % |
| (1.0, 1.25] | 1,550 | +0.60 · +4.16 % | +0.38 · +2.77 % |
| (1.25, 1.6] | 1,571 | +1.00 · +5.84 % | +0.84 · +4.85 % |
| (1.6, 2.5] | 1,154 | +0.62 · +4.34 % | +0.64 · +4.01 % |
| (2.5, 1000000000.0] | 205 | +0.83 · +4.93 % | +0.62 · +3.88 % |

**`data/equity/gaphv/vr.md`**

**GH-77d The variance ratio's horizon — 5 / 10 / 20 / 40 slots (2.5 / 5 / 10 / 20 min), 07:00–09:25**

100,030 liquid stock-days; 6,462 big movers (|r7| ≥ 10 %). Cells: PF − 1 · mean %.

ρ (Spearman) between the horizons: vr5~vr10 +0.96, vr10~vr20 +0.95, vr20~vr40 +0.93, vr10~vr40 +0.86

**1 The big movers by quintile of each VR — r_hold (and ρ)**

| VR | ρ with r_hold | Q1 | Q2 | Q3 | Q4 | Q5 | Q5 with the stop | its quintile cuts |
|---|---|---|---|---|---|---|---|---|
| 5 slots | +0.099 | +0.06 · +0.43 % | +0.54 · +3.47 % | +0.80 · +5.25 % | +0.91 · +5.63 % | +0.67 · +4.66 % | +0.69 · +4.21 % | 1.00 / 1.18 / 1.33 / 1.53 |
| 10 slots | +0.086 | +0.18 · +1.21 % | +0.41 · +2.90 % | +0.84 · +5.23 % | +0.90 · +5.61 % | +0.65 · +4.46 % | +0.61 · +3.86 % | 0.87 / 1.10 / 1.31 / 1.63 |
| 20 slots | +0.077 | +0.12 · +0.84 % | +0.60 · +3.79 % | +0.70 · +4.60 % | +0.69 · +4.80 % | +0.85 · +5.06 % | +0.60 · +3.69 % | 0.70 / 0.95 / 1.22 / 1.61 |
| 40 slots | +0.067 | +0.16 · +1.12 % | +0.48 · +3.34 % | +0.42 · +3.13 % | +1.20 · +6.43 % | +0.68 · +4.24 % | +0.57 · +3.43 % | 0.50 / 0.74 / 1.03 / 1.48 |

**2 The big movers' top two quintiles against the bottom two, by era — r_hold (days)**

| VR | | 2016–20 | 2021–23 | 2024–26 |
|---|---|---|---|---|
| 5 slots | top 40 % | +1.26 · +6.31 % (379) | +1.08 · +5.66 % (893) | +0.56 · +4.46 % (1,313) |
| 5 slots | bottom 40 % | +0.46 · +2.73 % (312) | +0.30 · +1.94 % (664) | +0.26 · +1.80 % (1,608) |
| 10 slots | top 40 % | +1.10 · +5.44 % (389) | +0.95 · +5.23 % (913) | +0.62 · +4.77 % (1,280) |
| 10 slots | bottom 40 % | +0.80 · +4.36 % (319) | +0.30 · +1.98 % (626) | +0.23 · +1.63 % (1,637) |
| 20 slots | top 40 % | +1.29 · +5.97 % (398) | +1.16 · +5.81 % (917) | +0.49 · +3.97 % (1,241) |
| 20 slots | bottom 40 % | +0.39 · +2.51 % (301) | +0.42 · +2.57 % (595) | +0.31 · +2.19 % (1,659) |
| 40 slots | top 40 % | +1.22 · +6.12 % (392) | +1.11 · +5.45 % (885) | +0.74 · +4.99 % (1,173) |
| 40 slots | bottom 40 % | +0.34 · +2.22 % (266) | +0.40 · +2.64 % (592) | +0.29 · +2.08 % (1,592) |

**3 Every liquid day: VR > 1.25 against ≤ 1, within |r7| bands — r_hold**

| \|r7\| | vr5 ≤ 1 · > 1.25 | vr10 ≤ 1 · > 1.25 | vr20 ≤ 1 · > 1.25 | vr40 ≤ 1 · > 1.25 |
|---|---|---|---|---|
| 0–3 % | +0.02 · +0.02 % · +0.11 · +0.21 % | +0.01 · +0.01 % · +0.23 · +0.37 % | +0.02 · +0.02 % · +0.21 · +0.32 % | +0.04 · +0.05 % · +0.09 · +0.14 % |
| 3–6 % | +0.17 · +0.38 % · +0.23 · +0.73 % | +0.17 · +0.41 % · +0.18 · +0.54 % | +0.28 · +0.71 % · +0.23 · +0.61 % | +0.30 · +0.80 % · +0.23 · +0.59 % |
| 6–10 % | +0.37 · +1.20 % · +0.41 · +1.73 % | +0.36 · +1.36 % · +0.50 · +1.85 % | +0.23 · +1.04 % · +0.87 · +2.48 % | +0.27 · +1.23 % · +0.92 · +2.54 % |
| 10–15 % | +0.10 · +0.48 % · +0.85 · +3.73 % | +0.19 · +0.99 % · +0.94 · +3.77 % | +0.25 · +1.39 % · +1.00 · +3.75 % | +0.33 · +1.82 % · +0.98 · +3.58 % |
| 15–25 % | +0.18 · +1.11 % · +0.58 · +3.33 % | +0.42 · +2.56 % · +0.67 · +3.49 % | +0.38 · +2.54 % · +0.45 · +2.59 % | +0.45 · +2.92 % · +0.74 · +3.49 % |
| ≥ 25 % | -0.02 · -0.21 % · +0.91 · +7.46 % | +0.20 · +1.80 % · +0.84 · +7.11 % | +0.44 · +3.68 % · +0.75 · +6.71 % | +0.30 · +2.88 % · +0.80 · +6.74 % |

**`data/equity/gaphv/sdz.md`**

**GH-77e A standard-deviation floor and the premarket z-score, in place of |the move since 07:00|**

100,030 liquid stock-days. ρ (Spearman) sd7 ~ |r7| +0.67, z_pm ~ r7 +0.64, z_pm ~ pm_trend +0.89. Cells: PF − 1 · mean % (days) of the open short → 15:30.

**1 Each selection by z_pm — r_hold**

| selection | a year | all | z ≤ −1.5 | z −1.5…−1 | z −1…−0.5 | z −0.5…0 | z 0…+0.5 | z > +0.5 |
|---|---|---|---|---|---|---|---|---|
| \|r7\| ≥ 10 % | 621 | +0.59 · +3.89 % | +0.82 · +4.13 % (845) | +0.94 · +5.02 % (971) | +0.91 · +4.90 % (973) | +0.19 · +1.47 % (898) | +0.51 · +3.59 % (985) | +0.51 · +3.98 % (1,790) |
| sd7 top 20 % (≥ 23 bp) | 1920 | +0.42 · +1.90 % | +0.52 · +2.22 % (2,072) | +0.37 · +1.95 % (2,754) | +0.59 · +2.43 % (3,614) | +0.37 · +1.67 % (3,289) | +0.38 · +1.70 % (3,115) | +0.37 · +1.64 % (5,124) |
| sd7 top 10 % (≥ 47 bp) | 960 | +0.55 · +3.46 % | +0.59 · +3.07 % (1,404) | +0.56 · +3.51 % (1,642) | +0.76 · +4.19 % (1,827) | +0.40 · +2.67 % (1,562) | +0.56 · +3.62 % (1,460) | +0.48 · +3.53 % (2,089) |
| sd7 top 5 % (≥ 88 bp) | 480 | +0.67 · +5.16 % | +0.80 · +4.31 % (729) | +0.71 · +5.10 % (818) | +1.10 · +6.74 % (850) | +0.33 · +2.93 % (753) | +0.67 · +5.51 % (753) | +0.61 · +5.82 % (1,089) |
| sd7 top 3 % (≥ 126 bp) | 288 | +0.62 · +5.32 % | +1.25 · +5.59 % (456) | +0.66 · +5.03 % (487) | +1.06 · +7.35 % (460) | +0.28 · +2.76 % (426) | +0.44 · +4.57 % (455) | +0.56 · +6.05 % (712) |

**2 The same with the volatility stop (r_vs)**

| selection | all | z ≤ −1.5 | z −1.5…−1 | z −1…−0.5 | z −0.5…0 | z 0…+0.5 | z > +0.5 |
|---|---|---|---|---|---|---|---|
| \|r7\| ≥ 10 % | +0.46 · +3.01 % | +0.48 · +2.81 % | +0.56 · +3.47 % | +0.79 · +4.17 % | +0.12 · +0.90 % | +0.49 · +3.20 % | +0.44 · +3.18 % |
| sd7 top 20 % (≥ 23 bp) | +0.36 · +1.61 % | +0.38 · +1.71 % | +0.45 · +2.13 % | +0.46 · +1.95 % | +0.29 · +1.32 % | +0.34 · +1.48 % | +0.30 · +1.30 % |
| sd7 top 10 % (≥ 47 bp) | +0.46 · +2.83 % | +0.42 · +2.31 % | +0.60 · +3.47 % | +0.58 · +3.30 % | +0.29 · +1.96 % | +0.51 · +3.16 % | +0.39 · +2.68 % |
| sd7 top 5 % (≥ 88 bp) | +0.55 · +4.02 % | +0.51 · +3.06 % | +0.86 · +5.20 % | +0.78 · +5.02 % | +0.18 · +1.55 % | +0.62 · +4.74 % | +0.48 · +4.22 % |
| sd7 top 3 % (≥ 126 bp) | +0.54 · +4.19 % | +0.80 · +4.28 % | +0.99 · +5.63 % | +0.95 · +6.01 % | +0.15 · +1.38 % | +0.46 · +4.08 % | +0.38 · +3.74 % |

**3 The low-z cell (z_pm ≤ −1) of each selection by era — r_hold, and with the stop**

| selection, z_pm ≤ −1 | a year | 2016–20 | 2021–23 | 2024–26 | all, r_vs |
|---|---|---|---|---|---|
| \|r7\| ≥ 10 % | 175 | +0.84 · +4.31 % (155) | +1.21 · +5.40 % (441) | +0.80 · +4.35 % (1,220) | +0.52 · +3.17 % |
| sd7 top 20 % (≥ 23 bp) | 464 | +0.84 · +2.51 % (565) | +0.71 · +2.82 % (1,163) | +0.31 · +1.71 % (3,098) | +0.42 · +1.95 % |
| sd7 top 10 % (≥ 47 bp) | 293 | +1.63 · +6.26 % (219) | +0.99 · +4.59 % (651) | +0.42 · +2.62 % (2,176) | +0.52 · +2.94 % |
| sd7 top 5 % (≥ 88 bp) | 149 | +1.00 · +6.75 % (91) | +1.55 · +7.25 % (259) | +0.61 · +4.03 % (1,197) | +0.70 · +4.19 % |
| sd7 top 3 % (≥ 126 bp) | 91 | +0.94 · +6.30 % (41) | +2.18 · +9.14 % (130) | +0.72 · +4.60 % (772) | +0.90 · +4.98 % |

**4 Overlap: sd7 top 10 % & z ≤ −1 against |r7| ≥ 10 % & z ≤ −1 — r_hold**

| | days | r_hold | r_vs |
|---|---|---|---|
| both | 1,662 | +0.92 · +4.96 % | +0.54 · +3.39 % |
| sd7 only | 1,384 | +0.21 · +1.32 % | +0.48 · +2.40 % |
| \|r7\| only | 154 | +0.23 · +0.78 % | +0.23 · +0.78 % |

**5 sd7 top 10 % & z ≤ −1, by the variance ratio (vr10, 07:00–09:25) — r_hold, r_vs**

| vr10 | days | r_hold | r_vs |
|---|---|---|---|
| (0.0, 0.8] | 768 | +0.30 · +1.40 % | +0.23 · +1.14 % |
| (0.8, 1.0] | 597 | +0.40 · +2.53 % | +0.31 · +2.03 % |
| (1.0, 1.25] | 741 | +0.16 · +1.35 % | +0.41 · +2.67 % |
| (1.25, 1.6] | 584 | +1.49 · +6.48 % | +0.93 · +4.87 % |
| (1.6, 1000000000.0] | 356 | +1.80 · +7.58 % | +1.15 · +5.74 % |

**6 The three together (a volatility or move floor, z_pm ≤ −1, vr10 > 1.25), by era — r_hold · r_vs**

| floor | a year | 2016–20 | 2021–23 | 2024–26 | all | all, r_vs |
|---|---|---|---|---|---|---|
| \|r7\| ≥ 10 % | 63 | +4.92 · +9.32 % (54) · +1.96 · +7.31 % | +1.99 · +6.70 % (192) · +1.02 · +4.57 % | +1.43 · +7.14 % (405) · +0.74 · +4.70 % | +1.69 · +7.19 % (651) | +0.87 · +4.88 % |
| sd7 top 20 % (≥ 23 bp) | 115 | +2.22 · +5.83 % (147) · +1.46 · +4.98 % | +1.45 · +5.21 % (358) · +0.84 · +3.69 % | +1.23 · +5.78 % (687) · +0.85 · +4.47 % | +1.36 · +5.61 % (1,192) | +0.90 · +4.30 % |
| sd7 top 10 % (≥ 47 bp) | 90 | +6.86 · +11.34 % (81) · +3.18 · +9.79 % | +1.88 · +6.62 % (262) · +0.97 · +4.44 % | +1.28 · +6.41 % (597) · +0.87 · +4.90 % | +1.60 · +6.90 % (940) | +1.01 · +5.20 % |
| sd7 top 5 % (≥ 88 bp) | 59 | +8.31 · +14.50 % (45) · +2.64 · +11.39 % | +2.59 · +8.69 % (135) · +0.97 · +4.89 % | +1.78 · +8.03 % (437) · +1.17 · +6.16 % | +2.13 · +8.65 % (617) | +1.22 · +6.26 % |
| sd7 top 3 % (≥ 126 bp) | 40 | +nan · +15.48 % (21) · +6.61 · +12.56 % | +2.92 · +10.55 % (73) · +0.66 · +4.21 % | +2.09 · +8.51 % (320) · +1.13 · +6.06 % | +2.44 · +9.22 % (414) | +1.13 · +6.07 % |

**`data/equity/gaphv/vwapdist.md`**

**GH-77f The z-score against the distance from the premarket VWAP, signed and absolute**

ρ (Spearman) z_pm ~ pm_trend +0.89 on every liquid day, +0.92 inside the floor. Quintiles within each selection; cells PF − 1 · mean % (days).

**sd7 top 10 % — 9,984 days, 960 a year**

| feature | Q1 | Q2 | Q3 | Q4 | Q5 | ρ with r_hold | Q1 / Q5 cuts |
|---|---|---|---|---|---|---|---|
| z_pm | +0.66 · +3.43 % | +0.63 · +3.83 % | +0.48 · +3.09 % | +0.51 · +3.38 % | +0.49 · +3.58 % | +0.025 | ≤ -1.30 / ≥ +0.53 |
| abs_z | +0.41 · +2.77 % | +0.54 · +3.54 % | +0.80 · +4.60 % | +0.50 · +3.52 % | +0.53 · +2.88 % | -0.014 | ≤ +0.33 / ≥ +1.42 |
| pm_trend | +0.59 · +4.17 % | +0.82 · +4.64 % | +0.39 · +2.11 % | +0.32 · +1.60 % | +0.56 · +4.79 % | -0.002 | ≤ -0.11 / ≥ +0.03 |
| abs_trend | +0.33 · +1.55 % | +0.50 · +2.68 % | +0.59 · +3.73 % | +0.75 · +5.03 % | +0.51 · +4.32 % | +0.139 | ≤ +0.02 / ≥ +0.13 |

The same with the volatility stop (r_vs):

| feature | Q1 | Q2 | Q3 | Q4 | Q5 |
|---|---|---|---|---|---|
| z_pm | +0.50 · +2.72 % | +0.62 · +3.52 % | +0.39 · +2.49 % | +0.41 · +2.64 % | +0.40 · +2.78 % |
| abs_z | +0.36 · +2.34 % | +0.38 · +2.57 % | +0.55 · +3.35 % | +0.58 · +3.57 % | +0.42 · +2.32 % |
| pm_trend | +0.50 · +3.41 % | +0.75 · +4.15 % | +0.25 · +1.46 % | +0.33 · +1.57 % | +0.44 · +3.56 % |
| abs_trend | +0.27 · +1.32 % | +0.37 · +2.09 % | +0.58 · +3.50 % | +0.54 · +3.78 % | +0.46 · +3.46 % |

The best fifth by era (the low end for the signed features, the high end for the absolute ones) — r_hold:

| feature, best fifth | 2016–20 | 2021–23 | 2024–26 | r_vs |
|---|---|---|---|---|
| z_pm | +1.18 · +4.98 % (126) | +1.40 · +5.54 % (361) | +0.50 · +2.78 % (1,509) | +0.49 · +2.71 % |
| abs_z | +1.25 · +5.17 % (140) | +0.98 · +4.54 % (369) | +0.39 · +2.25 % (1,488) | +0.42 · +2.32 % |
| pm_trend | +0.50 · +4.27 % (82) | +1.48 · +7.96 % (304) | +0.47 · +3.45 % (1,610) | +0.50 · +3.41 % |
| abs_trend | +0.31 · +3.47 % (102) | +1.03 · +7.66 % (317) | +0.44 · +3.71 % (1,578) | +0.46 · +3.46 % |

Far BELOW the VWAP (bottom fifth, ≤ -10.9 %): +0.59 · +4.17 % (1,997), r_vs +0.50 · +3.41 %; far ABOVE (top fifth, ≥ +2.5 %): +0.56 · +4.79 % (1,997), r_vs +0.44 · +3.56 %

**sd7 top 10 % & vr10 > 1.25 — 3,682 days, 354 a year**

| feature | Q1 | Q2 | Q3 | Q4 | Q5 | ρ with r_hold | Q1 / Q5 cuts |
|---|---|---|---|---|---|---|---|
| z_pm | +1.67 · +7.02 % | +0.91 · +5.12 % | +0.35 · +2.58 % | +1.25 · +6.86 % | +0.48 · +4.47 % | +0.043 | ≤ -1.15 / ≥ +0.55 |
| abs_z | +0.73 · +4.61 % | +0.64 · +4.40 % | +0.74 · +5.06 % | +0.75 · +5.27 % | +1.39 · +6.72 % | +0.033 | ≤ +0.29 / ≥ +1.27 |
| pm_trend | +1.34 · +7.71 % | +0.82 · +4.86 % | +0.40 · +2.28 % | +0.95 · +4.75 % | +0.68 · +6.45 % | +0.021 | ≤ -0.11 / ≥ +0.04 |
| abs_trend | +0.50 · +2.73 % | +0.95 · +4.77 % | +0.74 · +4.97 % | +1.04 · +6.73 % | +0.83 · +6.85 % | +0.144 | ≤ +0.02 / ≥ +0.14 |

The same with the volatility stop (r_vs):

| feature | Q1 | Q2 | Q3 | Q4 | Q5 |
|---|---|---|---|---|---|
| z_pm | +1.09 · +5.35 % | +0.92 · +4.84 % | +0.29 · +2.00 % | +1.19 · +6.22 % | +0.51 · +4.10 % |
| abs_z | +0.68 · +4.03 % | +0.62 · +3.97 % | +0.56 · +3.86 % | +0.93 · +5.43 % | +0.99 · +5.22 % |
| pm_trend | +0.99 · +5.90 % | +0.99 · +4.97 % | +0.21 · +1.34 % | +0.95 · +4.52 % | +0.71 · +5.78 % |
| abs_trend | +0.53 · +2.77 % | +0.69 · +3.90 % | +0.88 · +5.02 % | +0.89 · +5.57 % | +0.69 · +5.26 % |

The best fifth by era (the low end for the signed features, the high end for the absolute ones) — r_hold:

| feature, best fifth | 2016–20 | 2021–23 | 2024–26 | r_vs |
|---|---|---|---|---|
| z_pm | +5.30 · +10.02 % (63) | +2.30 · +7.55 % (185) | +1.33 · +6.43 % (488) | +1.09 · +5.35 % |
| abs_z | +2.76 · +8.67 % (71) | +1.95 · +7.92 % (197) | +1.09 · +5.92 % (469) | +0.99 · +5.22 % |
| pm_trend | +2.52 · +9.74 % (50) | +3.77 · +11.27 % (152) | +0.96 · +6.51 % (534) | +0.99 · +5.90 % |
| abs_trend | +1.36 · +9.27 % (55) | +1.48 · +9.56 % (141) | +0.67 · +5.90 % (541) | +0.69 · +5.26 % |

Far BELOW the VWAP (bottom fifth, ≤ -11.1 %): +1.34 · +7.71 % (737), r_vs +0.99 · +5.90 %; far ABOVE (top fifth, ≥ +3.7 %): +0.68 · +6.45 % (737), r_vs +0.71 · +5.78 %


**`data/equity/gaphv/oos.md`**

**GH-77g The rule out of sample: the cuts fixed on 2016-08 … 2023, read on 2024–26**

163,361 stock-days (open ≥ \$1, premarket \$ ≥ \$5M); TRAIN 79,557 (7.4 years), TEST 83,804 (3.0 years). 1,080 rules. Cells: trades a year · PF − 1 · mean · sum a year (% of one leg), the open short → 15:30.

**1 The rules chosen on TRAIN, read on TEST**

| how it was chosen | rule | TRAIN | TEST | TEST with the volatility stop (PF − 1 · sum) |
|---|---|---|---|---|
| best TRAIN PF − 1, ≥ 40 a year | \$10M · rv25 ≥ 0.5 · sd7 ≥ 47 · vr10 > 1.25 · z ≤ -1 | 44 · +2.57 · +7.94 % · +348 | **195 · +1.29 · +6.49 % · +1265** | +0.88 · +977 |
| best TRAIN PF − 1, ≥ 100 a year | \$10M · rv25 ≥ 0.5 · sd7 ≥ 30 · vr10 > 1.25 · z ≤ -0.5 | 101 · +1.70 · +6.44 % · +652 | **303 · +0.91 · +5.50 % · +1670** | +0.85 · +1489 |
| largest TRAIN sum a year | \$5M · rv25 ≥ 0.25 · sd7 ≥ 10 · vr10 > 0.8 · z ≤ -0.5 | 431 · +0.84 · +3.50 % · +1507 | **1213 · +0.59 · +3.21 % · +3895** | +0.47 · +3176 |
| GH-77e core (chosen on ALL) | \$10M · rv25 ≥ 0.5 · sd7 ≥ 30 · vr10 > 1.25 · z ≤ -1 | 50 · +2.38 · +7.39 % · +373 | **203 · +1.29 · +6.42 % · +1301** | +0.89 · +1013 |
| GH-77e looser (chosen on ALL) | \$10M · rv25 ≥ 0.5 · sd7 ≥ 30 · vr10 > 0.8 · z ≤ -0.5 | 213 · +1.01 · +4.90 % · +1044 | **808 · +0.75 · +4.41 % · +3561** | +0.57 · +2799 |

**2 How the TRAIN ranking carries to TEST (rules with ≥ 40 trades a year in TRAIN and ≥ 20 in TEST)**

509 rules. ρ (Spearman) TRAIN PF − 1 ~ TEST PF − 1 +0.42; TRAIN sum ~ TEST sum +0.78. TEST PF − 1 of every rule: median +0.91, p10 +0.59, p90 +1.27; 100% of them profitable in TEST.

| TRAIN PF − 1 quintile | rules | TRAIN PF − 1, median | TEST PF − 1, median | TEST mean, median | TEST sum a year, median |
|---|---|---|---|---|---|
| Q1 (worst in TRAIN) | 102 | +0.79 | +0.71 | +3.91 % | +2335 |
| Q2 | 102 | +1.02 | +0.83 | +4.61 % | +2047 |
| Q3 | 101 | +1.22 | +0.90 | +5.20 % | +2006 |
| Q4 | 102 | +1.40 | +0.94 | +5.83 % | +1378 |
| Q5 (best in TRAIN) | 102 | +1.82 | +1.09 | +6.10 % | +1397 |

**3 Each cut alone: the TEST PF − 1 (median over the rules holding it), with ≥ 40 trades a year in TRAIN**

- dv: 5e+06 → +0.83 (TRAIN +1.23), 1e+07 → +0.91 (TRAIN +1.28), 2.5e+07 → +1.08 (TRAIN +1.04)
- rv: 0 → +0.75 (TRAIN +1.04), 0.25 → +0.95 (TRAIN +1.23), 0.5 → +0.95 (TRAIN +1.28), 1 → +0.96 (TRAIN +1.32)
- sd: 10 → +0.88 (TRAIN +1.08), 20 → +0.91 (TRAIN +1.13), 30 → +0.91 (TRAIN +1.24), 47 → +0.91 (TRAIN +1.31), 88 → +1.10 (TRAIN +1.76)
- vr: 0.8 → +0.74 (TRAIN +0.88), 1 → +0.88 (TRAIN +1.10), 1.1 → +0.99 (TRAIN +1.27), 1.25 → +1.06 (TRAIN +1.66), 1.4 → +0.93 (TRAIN +1.31), 1.6 → +0.91 (TRAIN +1.42)
- z: -1.5 → +0.65 (TRAIN +1.37), -1 → +1.03 (TRAIN +1.05), -0.5 → +0.91 (TRAIN +1.25)

**4 The ten best TRAIN rules (≥ 40 a year) on TEST**

| rule | TRAIN | TEST | TEST with the stop |
|---|---|---|---|
| \$10M · rv25 ≥ 0.5 · sd7 ≥ 47 · vr10 > 1.25 · z ≤ -1 | 44 · +2.57 · +7.94 % | 195 · +1.29 · +6.49 % | +0.88 |
| \$10M · rv25 ≥ 0 · sd7 ≥ 47 · vr10 > 1.25 · z ≤ -1 | 47 · +2.50 · +7.70 % | 201 · +1.28 · +6.41 % | +0.87 |
| \$10M · rv25 ≥ 0.25 · sd7 ≥ 47 · vr10 > 1.25 · z ≤ -1 | 45 · +2.48 · +7.73 % | 198 · +1.28 · +6.44 % | +0.87 |
| \$10M · rv25 ≥ 1 · sd7 ≥ 47 · vr10 > 1.25 · z ≤ -1 | 40 · +2.42 · +7.89 % | 193 · +1.29 · +6.53 % | +0.87 |
| \$10M · rv25 ≥ 0.5 · sd7 ≥ 30 · vr10 > 1.25 · z ≤ -1 | 50 · +2.38 · +7.39 % | 203 · +1.29 · +6.42 % | +0.89 |
| \$10M · rv25 ≥ 0.5 · sd7 ≥ 20 · vr10 > 1.25 · z ≤ -1 | 53 · +2.32 · +7.13 % | 207 · +1.30 · +6.35 % | +0.90 |
| \$10M · rv25 ≥ 1 · sd7 ≥ 30 · vr10 > 1.25 · z ≤ -1 | 45 · +2.31 · +7.51 % | 199 · +1.29 · +6.45 % | +0.88 |
| \$10M · rv25 ≥ 1 · sd7 ≥ 88 · vr10 > 1.25 · z ≤ -0.5 | 43 · +2.30 · +9.27 % | 207 · +1.23 · +7.30 % | +1.14 |
| \$10M · rv25 ≥ 0.5 · sd7 ≥ 10 · vr10 > 1.25 · z ≤ -1 | 55 · +2.30 · +6.88 % | 210 · +1.27 · +6.20 % | +0.88 |
| \$10M · rv25 ≥ 1 · sd7 ≥ 88 · vr10 > 1.1 · z ≤ -0.5 | 54 · +2.26 · +9.66 % | 286 · +1.36 · +7.63 % | +1.25 |

**`data/equity/gaphv/rule_borrow.md`**

**GH-77h IBKR borrow for the new opening short (GH-77g's rule)**

3,979 signals (976 core, 3,003 in the looser cell only), 1,837 tickers. Status: ok 3,440, no line 428, not requestable 72, no data 39.

**1 Availability at 08:50 (status ok)**

| tier · era | with data | known > 0 | ≥ \$5k | ≥ \$25k | ≥ \$100k | median known \$ (when > 0) |
|---|---|---|---|---|---|---|
| core · 2016–20 | 80% of 85 | 44% | 40% | 35% | 32% | \$1,692,600 |
| core · 2021–23 | 85% of 288 | 65% | 62% | 59% | 49% | \$724,000 |
| core · 2024–26 | 88% of 603 | 58% | 50% | 43% | 29% | \$96,725 |
| looser · 2016–20 | 86% of 297 | 53% | 52% | 51% | 48% | \$5,070,750 |
| looser · 2021–23 | 85% of 905 | 67% | 64% | 60% | 54% | \$1,079,000 |
| looser · 2024–26 | 87% of 1,801 | 57% | 51% | 45% | 37% | \$222,200 |

**2 The edge of the borrowable trades (known ≥ \$5k) against the rest — r_hold**

| tier · era | all with data | borrowable | not borrowable | no line / no data |
|---|---|---|---|---|
| core · 2016–20 | +5.43 · +10.56 % (68) | +7.38 · +11.68 % (27) | +4.50 · +9.81 % (41) | (17) |
| core · 2021–23 | +2.17 · +7.34 % (245) | +3.40 · +7.99 % (153) | +1.23 · +6.26 % (92) | +0.41 · +1.56 % (43) |
| core · 2024–26 | +1.48 · +6.75 % (529) | +1.65 · +6.72 % (262) | +1.34 · +6.79 % (267) | +0.52 · +4.02 % (74) |
| core · all | +1.80 · +7.23 % (842) | +2.24 · +7.46 % (442) | +1.46 · +6.98 % (400) | +0.70 · +4.02 % (134) |
| looser · 2016–20 | +1.30 · +5.61 % (256) | +1.36 · +4.02 % (133) | +1.27 · +7.33 % (123) | -0.31 · -4.89 % (41) |
| looser · 2021–23 | +0.72 · +3.84 % (767) | +1.02 · +4.25 % (490) | +0.42 · +3.13 % (277) | +1.19 · +5.66 % (138) |
| looser · 2024–26 | +0.71 · +4.06 % (1,575) | +0.85 · +3.86 % (798) | +0.62 · +4.26 % (777) | +0.16 · +1.47 % (226) |
| looser · all | +0.76 · +4.15 % (2,598) | +0.94 · +4.01 % (1,421) | +0.63 · +4.32 % (1,177) | +0.27 · +2.25 % (405) |

**3 The borrowable book by the \$ size needed (status ok, 2021–26) — PF − 1 (share of trades)**

| tier | ≥ \$1k | ≥ \$5k | ≥ \$10k | ≥ \$25k | ≥ \$50k | ≥ \$100k |
|---|---|---|---|---|---|---|
| core | +1.84 (57%) | +2.09 (54%) | +2.12 (51%) | +2.22 (48%) | +2.58 (42%) | +2.26 (35%) |
| looser | +0.96 (57%) | +0.91 (55%) | +0.95 (53%) | +0.86 (50%) | +0.78 (46%) | +0.80 (42%) |

**4 By year (status ok): borrowable ≥ \$5k · PF − 1 of the borrowable**

| year | core | looser |
|---|---|---|
| 2016 | — | (9) |
| 2017 | (3) | 82% · +0.09 (22) |
| 2018 | (5) | 71% · +1.84 (17) |
| 2019 | (8) | 58% · +0.19 (36) |
| 2020 | 35% · +97.10 (52) | 44% · +2.05 (172) |
| 2021 | 72% · +3.65 (143) | 74% · +1.00 (437) |
| 2022 | 44% · +1.02 (48) | 49% · +1.86 (160) |
| 2023 | 54% · +6.19 (54) | 52% · +0.71 (170) |
| 2024 | 33% · +6.41 (128) | 45% · +1.07 (347) |
| 2025 | 56% · +1.86 (163) | 52% · +1.14 (610) |
| 2026 | 54% · +1.12 (238) | 52% · +0.53 (618) |

**5 Does borrow select on the volatility? sd7 thirds of the core (status ok): borrowable share · PF − 1 borrowable / not**

| sd7 third | range (bp) | borrowable | PF − 1 borrowable | not |
|---|---|---|---|---|
| low | 30–82 | 60% | +1.50 · +5.33 % (170) | -0.11 · -0.74 % (111) |
| mid | 82–159 | 46% | +2.57 · +8.41 % (128) | +2.48 · +8.76 % (152) |
| high | 159–1952 | 51% | +2.95 · +9.13 % (144) | +2.54 · +11.25 % (137) |

**6 With the volatility stop (r_vs), borrowable ≥ \$5k, status ok**

| tier | 2016–20 | 2021–23 | 2024–26 | all |
|---|---|---|---|---|
| core | +7.34 · +11.62 % (27) | +2.39 · +7.05 % (153) | +1.30 · +5.68 % (262) | +1.76 · +6.52 % (442) |
| looser | +1.31 · +3.86 % (133) | +1.09 · +4.36 % (490) | +0.77 · +3.59 % (798) | +0.91 · +3.88 % (1,421) |

**`data/equity/gaphv/rule_prevrange.md`**

**GH-77i The previous day's range and the earnings filter inside the new rule**

3,979 days in the looser cell (976 core); the previous day known for 100%; an earnings release overnight for 168 (4.2%). Cells: PF − 1 · mean % (days).

**the core by the 09:25 price in yesterday's range (pos)**

| pos | r_hold | r_vs | 2016–20 | 2021–23 | 2024–26 | gap, median |
|---|---|---|---|---|---|---|
| far below the low (< −0.5) | +2.67 · +6.33 % (47) | +2.60 · +6.16 % | (3) | (16) | +3.53 · +7.40 % (28) | -22 % |
| below the low (−0.5…0) | +1.77 · +5.62 % (49) | +1.52 · +5.00 % | (3) | (10) | +1.25 · +4.71 % (36) | -12 % |
| lower half (0…0.5) | +1.78 · +7.65 % (117) | +1.50 · +6.52 % | (8) | +1.02 · +3.80 % (30) | +1.73 · +8.58 % (79) | +0 % |
| upper half (0.5…1) | +1.77 · +6.98 % (134) | +1.42 · +6.18 % | (11) | +2.88 · +8.89 % (42) | +1.34 · +6.04 % (81) | +8 % |
| above the high (1…1.5) | +3.72 · +9.78 % (119) | +2.26 · +7.50 % | (10) | +2.91 · +9.09 % (40) | +3.33 · +8.76 % (69) | +16 % |
| well above (1.5…3) | +1.00 · +4.71 % (226) | +0.64 · +3.53 % | (13) | +0.26 · +1.59 % (71) | +1.32 · +5.61 % (142) | +25 % |
| far above (> 3) | +1.35 · +7.03 % (284) | +0.67 · +4.52 % | +5.14 · +10.07 % (37) | +4.64 · +8.84 % (79) | +0.74 · +5.51 % (168) | +40 % |

**the looser cell without the core by the 09:25 price in yesterday's range (pos)**

| pos | r_hold | r_vs | 2016–20 | 2021–23 | 2024–26 | gap, median |
|---|---|---|---|---|---|---|
| far below the low (< −0.5) | +0.27 · +1.20 % (225) | +0.48 · +1.87 % | -0.07 · -0.27 % (49) | -0.31 · -2.10 % (65) | +1.11 · +3.78 % (111) | -28 % |
| below the low (−0.5…0) | +0.17 · +0.93 % (106) | +0.51 · +2.22 % | (13) | -0.05 · -0.26 % (38) | +0.14 · +0.90 % (55) | -11 % |
| lower half (0…0.5) | +1.45 · +6.32 % (328) | +1.37 · +5.96 % | +3.68 · +7.46 % (26) | +1.30 · +6.08 % (101) | +1.40 · +6.30 % (201) | +1 % |
| upper half (0.5…1) | +0.43 · +3.06 % (386) | +0.43 · +2.88 % | +0.57 · +4.25 % (31) | +0.11 · +0.94 % (121) | +0.63 · +3.99 % (234) | +8 % |
| above the high (1…1.5) | +1.04 · +5.17 % (359) | +0.64 · +3.73 % | +1.94 · +7.28 % (27) | +2.90 · +6.95 % (109) | +0.63 · +4.05 % (223) | +16 % |
| well above (1.5…3) | +0.72 · +3.78 % (645) | +0.55 · +3.05 % | +0.26 · +1.72 % (44) | +1.83 · +6.03 % (207) | +0.46 · +2.83 % (394) | +23 % |
| far above (> 3) | +0.57 · +3.97 % (951) | +0.36 · +2.59 % | +0.69 · +5.54 % (107) | +0.70 · +4.32 % (264) | +0.50 · +3.52 % (580) | +44 % |

**Earnings overnight against the rest**

| selection | r_hold | r_vs | 2016–20 | 2021–23 | 2024–26 |
|---|---|---|---|---|---|
| core, earnings | +1.83 · +5.29 % (23) | +0.53 · +2.83 % | (5) | (10) | (8) |
| core, no earnings | +1.59 · +6.83 % (953) | +1.05 · +5.28 % | +5.10 · +10.58 % (80) | +1.86 · +6.52 % (278) | +1.31 · +6.47 % (595) |
| looser only, earnings | +0.88 · +3.09 % (145) | +0.77 · +2.79 % | +0.38 · +1.31 % (24) | +2.20 · +4.92 % (44) | +0.61 · +2.59 % (77) |
| looser only, no earnings | +0.66 · +3.93 % (2,858) | +0.52 · +3.18 % | +0.73 · +4.42 % (273) | +0.76 · +4.08 % (861) | +0.61 · +3.79 % (1,724) |

</details>
