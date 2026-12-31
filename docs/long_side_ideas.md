# Long-side ideas and the NN sanity check (2026-12-31, parked for later)

Why: every live edge we have that is not a news long is a SHORT or a fade, and the short side has the bust / forced-liquidation
problem outside regular hours (`dawnfader_results.md`, `extended_hours_short_risk.md`). We want more long-side edges. SMB Capital's
intraday momentum teams are profitable, and our mechanical momentum work never was. This note lists why we think that is, what to
test, and a model-based check of whether the tape holds rules we have missed.

## Why our intraday momentum failed (from our own data)

1. **The average breakout fails, and our books are built on that.** FlushFader, SpikeFader, DawnFader and the GapFader shorts all
   profit from moves that do not follow through. The momentum program's close (2026-07-27): the median trade lost 18 bp before
   costs; the mean lived entirely above p75 and almost entirely in 2026. Breakouts over a broad universe are a lottery ticket:
   a low win rate paid for by a few huge winners, and a regime bet.
2. **What momentum there is lasts minutes.** §49j (longs on new session highs in the premarket spikers, 4,564 signals): +0.7 % to
   +1.4 % at 5 min (PF 1.3–1.5), gone by 30–60 min, −3 % to −9 % held to the close. A fixed horizon or a hold to the close keeps
   the decay and loses the push; the trader's skill is in the exit, and we never modelled one well.
3. **Momentum pays for its fills**: it crosses the spread into a fast market, while the fades fill as makers into the move.
4. **The dead in-play systems** (VwapReclaimV3, OpeningDriverV2, DipRiderV4) were the closest to SMB-style momentum, and they died
   to the 2026-07-16 lookahead: their universe filter was a backdoor "today is a 12×-volume day" selector. Their universe was
   chosen by VOLUME, never by CATALYST.

⭐ **User correction (2026-12-31):** SMB does not trade the moment the news comes out. Their momentum is LATER IN THE DAY, on a stock
that is already in play: the second leg, the reclaim, the afternoon trend. We have never tested that on a catalyst-defined universe.

## What to test, in order

1. **More catalyst longs from the news classifier.** The long news edges are catalyst-conditioned momentum and they work: cash
   takeover PF 34, contract 6.2, 13D take-private 4.9, sales breakout 3.9 (with raised guidance 7.6 on 20 fills). Candidates: FDA
   approvals, uplistings, earnings with raised guidance. Longs have no bust / liquidation problem.
2. **Later-in-the-day continuation on in-play names (the SMB play).** Universe = the stocks with a classified catalyst that day
   (or yesterday), so the selection is causal and is NOT volume-on-day-D. Entries from 10:00 on: a reclaim of VWAP after the
   first pullback, a break of the morning range, an afternoon high after a quiet midday. Exits: a trailing level or the first
   stall, plus the close. The lookahead protocol applies in full (knowability clock for every gate).
3. **Day 2 and multi-day continuation** after a catalyst (the episodic pivot, §38, redone on the corrected quarters).
4. **A short-horizon breakout exit** on §49j's 5–15 min push, restricted to liquid names and the busy-tape bands (act60 20–60 %).
5. **Large and mid caps around earnings** (gap-and-go): honest fills, no 20× busts.
6. **Longs on our own failed fades**: the stop times of DawnFader / SpikeFader legs are already recorded; measure what follows.

## The NN sanity check (user 2026-12-31)

Question: do our hand-made rules and features capture what the tape knows, or is there more? And is intraday momentum learnable at
all from the tape, or is SMB's edge in the catalyst and the discretion?

- **Events:** every 20-minute-low signal of FlushFader's base system (long at a new 20 m low, out at the 5 m high), UNGATED; and,
  for the momentum side, every 20-minute-high breakout on the long side.
- **Inputs:** the trailing 1 s bars before the signal (price relative to the signal price, volume relative to the 60-day median
  of PRIOR days), plus the day's context known at the signal (gap, time of day). All normalisation causal, as in the hold
  detector's `--causal` CDF.
- **Outputs:** three heads — P(win), E[r | win], E[r | loss] — so EV = p·W + (1 − p)·L ranks the signals. Robust losses (the tails
  are heavy: clip or Huber / quantile).
- **Split:** by date (train through 2023, test 2024–2026), never by shuffle.
- **Comparisons, on the same signals:** (a) the rules (FlushFader's gates), (b) a gradient-boosted model on our manual features,
  (c) the NN on the raw sequence, (d) the NN on the sequence + the manual features. Top-k books by predicted EV against the rule
  book at equal trade counts, by year.
- **Reading it:** (c) ≈ (b) ≈ (a) ⇒ our features capture the tape; (c) > (b) ⇒ there are rules we are missing, worth digging out.
  On the breakout side: if even (c) finds no profitable subset over 2016–2026, mechanical tape momentum is absent and the SMB edge
  must be catalyst + discretion (idea 2 above).
- **Data:** real signals are plentiful (millions), so synthetic generation (the 2026-04 hold-detector work,
  `TradingEdge.Simulation`) is not needed to start; it becomes useful if positive examples (e.g. clean successful breakouts) are
  too rare to train on. Per the training policy: one epoch, scale data not epochs.
- **Resources:** RTX 5080 16 GB, torch 2.10 with CUDA. PC RAM 15 GB: the dataset must be streamed or memory-mapped. Build it only
  after the 1 s cancel patch (`scripts/conversion/patch_1s_cancels.py`) has finished, so the inputs carry no cancel-record prints.

### Refined (user 2026-12-31, second message)

- **Momentum long = entry at a new 20-minute high, exit at the 5-minute low** (FlushFader's mirror). The model predicts at EVERY
  1 s mark from the entry to the exit: P(win), mean win and mean loss over the next 30 1 s bars. It is an in-trade model, so it
  can drive the exit; the same model on FlushFader's side (20 m low → 5 m high) could improve its exit, which today waits for the
  trailing level whatever happens after the entry. (The fixed-rule exit studies found the 5 m high unbeaten; a learned,
  conditional exit is a different test.)
- **Universe: the most in-play stocks, as SMB** — high rvol in the premarket and after the open, high volatility. ⚠ It must be
  CAUSAL: a ticker-day enters the set only from the second it qualifies (premarket rvol known at 09:30; after the open, cumulative
  volume to the signal minute vs the PRIOR 20 days' median to the same minute; volatility at the signal). Ranking by the day's
  total dollar volume is the 2026-07-16 backdoor, even for building a training set: the live universe would differ from it.
- **Sizing (2026-12-31, one day each, sizing only — the top 50 by the day's RTH dollar volume, a lookahead proxy):** 2025-06-16
  533 trades, 266,830 in-trade seconds, median hold 425 s, win 35 %, mean +0.11 % before costs; 2026-03-10 485 trades, 264,596 s,
  395 s, 35 %, +0.01 %. ⇒ ~1.3 M trades and ~0.7 B in-trade seconds over 2,600 days at 50 names a day.
- **Compute:** run a CAUSAL SEQUENCE model (causal conv / GRU / causal transformer) over each ticker-day once, outputs at every
  second, the loss only on in-trade seconds. The cost is then the number of bars (~50 × 23,400 × 2,600 ≈ 3 B bar-steps an epoch),
  not bars × window, which a 5080 handles in minutes to an hour an epoch. Storage ~6 features in float16: ~36 GB for 2016–2026,
  ~24 GB for 2020+, memory-mapped (RAM 15 GB).
- **Proposed extra head:** the return from now to the RULE's exit (the value of holding under the default policy). That, not the
  30 s outlook alone, is what an exit decision compares against exiting now (which costs the spread).
