module TradingEdge.RollingMa

open System
open System.Collections.Generic
open System.Runtime.CompilerServices
open Nito.Collections

// =============================================================================
// Rolling-window aggregates (copied from TradingEdge.CryptoBacktest.RollingMa,
// trimmed to the three primitives this project needs, and changed so that
// reading `.State` on an EMPTY window throws instead of returning NaN — we
// don't want NaN sentinels leaking through the v1 indicator surface).
// =============================================================================
//
//   - RollingMa<'Bar,'State> — abstract base; subclass provides Add/Remove.
//   - SumMa — rolling sum.
//   - MaxMa / MinMa — sliding-window max/min via a monotonic deque,
//     amortized O(1) per push. Non-invertible.

[<AbstractClass>]
type RollingMa<'Bar, 'State>(initState: 'State, windowSize: int) =
    let q = Queue<'Bar>(windowSize)
    let mutable state = initState
    abstract member Add    : 'Bar * 'State -> 'State
    abstract member Remove : 'Bar * 'State -> 'State
    member _.Count = q.Count
    member _.WindowSize = windowSize
    /// Current aggregate, or ValueNone when the window is empty.
    member _.State = if q.Count = 0 then ValueNone else ValueSome state
    member this.Push (x: 'Bar) =
        if q.Count = windowSize then
            state <- this.Remove (q.Dequeue(), state)
        q.Enqueue x
        state <- this.Add (x, state)
    /// Drop every buffered bar and return to the initial aggregate — used to
    /// sever a >45-day listing gap so a recycled ticker's new episode starts cold.
    member _.Reset () =
        q.Clear()
        state <- initState

/// Rolling sum over a fixed-length window of floats. State IS the sum.
[<Sealed>]
type SumMa(windowSize) =
    inherit RollingMa<float, float>(0.0, windowSize)
    override _.Add    (v, s) = s + v
    override _.Remove (v, s) = s - v

/// Rolling average over a fixed-length window of floats. The base State holds
/// the running sum; this shadows it to expose the mean instead.
[<Sealed>]
type AvgMa(windowSize) =
    inherit RollingMa<float, float>(0.0, windowSize)
    override _.Add    (v, s) = s + v
    override _.Remove (v, s) = s - v
    member t.State = base.State |> ValueOption.map (fun sum -> sum / float t.Count)

/// CUMULATIVE weighted-mean accumulator: `.State = Σnum / Σden`, with `num`/`den`
/// supplied per push. NOT a fixed window — it accumulates over the whole episode
/// (like EmaMa/CalendarMeanMa, no windowSize), so it never evicts. The motivating
/// use is session VWAP: push `(typical·volume, volume)` each bar, read `.State` for
/// `Σ(tp·v)/Σv`. `.State` is ValueNone until a POSITIVE denominator has accumulated
/// (Σden > 0), matching "no VWAP before any volume". Read `.State` BEFORE pushing the
/// current bar for the strictly-prior value, or AFTER for the live/inclusive value —
/// same convention as the other structures here.
[<Sealed>]
type RatioMa() =
    let mutable num = 0.0    // Σ numerator
    let mutable den = 0.0    // Σ denominator
    /// Current ratio Σnum/Σden, or ValueNone until Σden > 0.
    member _.State = if den > 0.0 then ValueSome (num / den) else ValueNone
    /// Accumulate one (numerator, denominator) contribution.
    member _.Push (n: float, d: float) =
        num <- num + n
        den <- den + d
    /// Reset both accumulators to zero (see RollingMa.Reset).
    member _.Reset () =
        num <- 0.0
        den <- 0.0

// =============================================================================
// Sliding-window MaxMa / MinMa via a monotonic deque
// =============================================================================
//
// Maintain a deque of (value, barIdx) pairs in DECREASING value order (for
// max). On Push(x): evict the front if its barIdx fell out of the window, pop
// the back while back.value <= x, push (x, barIdx) at the back. The front is
// then always the current max. Mirror for min. Amortized O(1) per Push.

[<Sealed>]
type MaxMa(windowSize: int) =
    let dq = Deque<struct (float * int)>()
    let mutable barIdx = 0
    let mutable count = 0
    member _.Count = count
    member _.WindowSize = windowSize
    /// Current window max, or ValueNone when the window is empty.
    member _.State =
        if dq.Count = 0 then ValueNone
        else let struct (v, _) = dq.[0] in ValueSome v
    member _.Push (x: float) =
        let cutoff = barIdx - windowSize + 1
        while dq.Count > 0 &&
              (let struct (_, i) = dq.[0] in i < cutoff) do
            dq.RemoveFromFront() |> ignore
        while dq.Count > 0 &&
              (let struct (v, _) = dq.[dq.Count - 1] in v <= x) do
            dq.RemoveFromBack() |> ignore
        dq.AddToBack(struct (x, barIdx))
        barIdx <- barIdx + 1
        count <- min windowSize (count + 1)
    /// Clear the window (see RollingMa.Reset). barIdx must reset too — the deque
    /// eviction cutoff is barIdx-windowSize+1, so a stale barIdx keeps the old horizon.
    member _.Reset () =
        dq.Clear()
        barIdx <- 0
        count <- 0

[<Sealed>]
type MinMa(windowSize: int) =
    let dq = Deque<struct (float * int)>()
    let mutable barIdx = 0
    let mutable count = 0
    member _.Count = count
    member _.WindowSize = windowSize
    /// Current window min, or ValueNone when the window is empty.
    member _.State =
        if dq.Count = 0 then ValueNone
        else let struct (v, _) = dq.[0] in ValueSome v
    member _.Push (x: float) =
        let cutoff = barIdx - windowSize + 1
        while dq.Count > 0 &&
              (let struct (_, i) = dq.[0] in i < cutoff) do
            dq.RemoveFromFront() |> ignore
        while dq.Count > 0 &&
              (let struct (v, _) = dq.[dq.Count - 1] in v >= x) do
            dq.RemoveFromBack() |> ignore
        dq.AddToBack(struct (x, barIdx))
        barIdx <- barIdx + 1
        count <- min windowSize (count + 1)
    /// Clear the window (see RollingMa.Reset). barIdx must reset too — the deque
    /// eviction cutoff is barIdx-windowSize+1, so a stale barIdx keeps the old horizon.
    member _.Reset () =
        dq.Clear()
        barIdx <- 0
        count <- 0

// =============================================================================
// MaxMaMeta — MaxMa carrying a per-value METADATA payload
// =============================================================================
//
// ⭐ S43ai (user): a plain MaxMa returns the window max but DISCARDS everything
// else about the bar that set it. Carrying a payload alongside each value lets
// us recover the feature state AS OF the extreme — e.g. eff_20m / eff_10m at
// the ARMING HIGH, which measures the smoothness of the trend INTO the high
// (the drop out of it is already covered by olsSinceHigh / effSinceHigh).
//
// Identical monotonic-deque mechanics to MaxMa; the deque holds
// (value, barIdx, meta). ⚠ TIE CONVENTION: the back-pop test is `<=`, so among
// EQUAL maxima the LATEST bar's metadata survives — the same tie-break MaxMa
// already uses for its own barIdx.

[<Sealed>]
type MaxMaMeta<'M>(windowSize: int) =
    let dq = Deque<struct (float * int * 'M)>()
    let mutable barIdx = 0
    let mutable count = 0
    member _.Count = count
    member _.WindowSize = windowSize
    /// Current window max, or ValueNone when the window is empty.
    member _.State =
        if dq.Count = 0 then ValueNone
        else let struct (v, _, _) = dq.[0] in ValueSome v
    /// Metadata of the bar that SET the current window max.
    member _.StateMeta =
        if dq.Count = 0 then ValueNone
        else let struct (_, _, m) = dq.[0] in ValueSome m
    member _.Push (x: float, meta: 'M) =
        let cutoff = barIdx - windowSize + 1
        while dq.Count > 0 &&
              (let struct (_, i, _) = dq.[0] in i < cutoff) do
            dq.RemoveFromFront() |> ignore
        while dq.Count > 0 &&
              (let struct (v, _, _) = dq.[dq.Count - 1] in v <= x) do
            dq.RemoveFromBack() |> ignore
        dq.AddToBack(struct (x, barIdx, meta))
        barIdx <- barIdx + 1
        count <- min windowSize (count + 1)
    /// Clear the window (see MaxMa.Reset — barIdx must reset too).
    member _.Reset () =
        dq.Clear()
        barIdx <- 0
        count <- 0

/// The MIN twin of MaxMaMeta — identical deque mechanics with the comparison
/// flipped (back-pop test `>=`, so among EQUAL minima the LATEST bar's metadata
/// survives, the same tie-break MinMa uses). Added 2026-08-26 for SpikeFader's
/// arming-LOW eff snapshot (the mirror of FlushFader's arming-high one).
[<Sealed>]
type MinMaMeta<'M>(windowSize: int) =
    let dq = Deque<struct (float * int * 'M)>()
    let mutable barIdx = 0
    let mutable count = 0
    member _.Count = count
    member _.WindowSize = windowSize
    /// Current window min, or ValueNone when the window is empty.
    member _.State =
        if dq.Count = 0 then ValueNone
        else let struct (v, _, _) = dq.[0] in ValueSome v
    /// Metadata of the bar that SET the current window min.
    member _.StateMeta =
        if dq.Count = 0 then ValueNone
        else let struct (_, _, m) = dq.[0] in ValueSome m
    member _.Push (x: float, meta: 'M) =
        let cutoff = barIdx - windowSize + 1
        while dq.Count > 0 &&
              (let struct (_, i, _) = dq.[0] in i < cutoff) do
            dq.RemoveFromFront() |> ignore
        while dq.Count > 0 &&
              (let struct (v, _, _) = dq.[dq.Count - 1] in v >= x) do
            dq.RemoveFromBack() |> ignore
        dq.AddToBack(struct (x, barIdx, meta))
        barIdx <- barIdx + 1
        count <- min windowSize (count + 1)
    /// Clear the window (see MaxMa.Reset — barIdx must reset too).
    member _.Reset () =
        dq.Clear()
        barIdx <- 0
        count <- 0

// =============================================================================
// RunMaxMa / RunMinMa — session-cumulative running extreme (NOT windowed)
// =============================================================================
//
// The running max (or min) over EVERY value pushed since the last Reset — a
// windowless MaxMa/MinMa. Replaces the plain `mutable _ voption` running-extreme
// idiom used for session highs/lows/volume-highs in the intraday engines: a
// value goes in with `.Push`, the current extreme reads from `.State`, and
// `.Reset` clears it (e.g. severing a session boundary, or a VWAP cross).
// Generic over any comparable type, so it covers both float prices and int64
// volumes. Read `.State` BEFORE pushing the current bar for the strictly-prior
// value, or AFTER for the inclusive one — same convention as the other structures.

[<Sealed>]
type RunMaxMa<'T when 'T: comparison>() =
    let mutable s : 'T voption = ValueNone
    /// The running max since the last Reset, or ValueNone before any push.
    member _.State = s
    member _.Push (x: 'T) =
        s <- match s with ValueSome c -> ValueSome (max c x) | ValueNone -> ValueSome x
    /// Clear the running extreme (see RollingMa.Reset).
    member _.Reset () = s <- ValueNone

[<Sealed>]
type RunMinMa<'T when 'T: comparison>() =
    let mutable s : 'T voption = ValueNone
    /// The running min since the last Reset, or ValueNone before any push.
    member _.State = s
    member _.Push (x: 'T) =
        s <- match s with ValueSome c -> ValueSome (min c x) | ValueNone -> ValueSome x
    /// Clear the running extreme (see RollingMa.Reset).
    member _.Reset () = s <- ValueNone

/// CUMULATIVE mean / standard-deviation accumulator (Welford's online algorithm).
/// NOT a fixed window — it accumulates over the whole session (like RatioMa/EmaMa),
/// so it never evicts. The motivating use is the VWAP-distance z-score: push
/// `close/vwap - 1` each bar, read `.Z x` for how many σ a value sits from the
/// session mean. Welford rather than Σx/Σx² because the naive form loses precision
/// catastrophically when the mean is large relative to the variance — exactly the
/// case here (dist_vwap values cluster tightly near 0).
///
/// `.Mean`/`.Std` are ValueNone until 2 values have been pushed (σ is undefined for
/// n<2). `.Std` is the SAMPLE deviation (n−1 denominator). Read BEFORE pushing the
/// current bar for the strictly-prior value, or AFTER for the inclusive one — same
/// convention as the other structures here.
[<Sealed>]
type CumStdMa() =
    let mutable n = 0
    let mutable mean = 0.0
    let mutable m2 = 0.0            // Σ (x − mean)² , maintained incrementally
    /// Count of values pushed since the last Reset.
    member _.Count = n
    /// The running mean, or ValueNone before any push.
    member _.Mean = if n > 0 then ValueSome mean else ValueNone
    /// The running SAMPLE standard deviation (n−1). ValueNone until n >= 2.
    member _.Std =
        if n >= 2 then ValueSome (sqrt (m2 / float (n - 1))) else ValueNone
    /// The z-score of `x` against the accumulated mean/σ. ValueNone until n >= 2 or
    /// when σ = 0 (a degenerate constant series — z would be infinite).
    member t.Z (x: float) : float voption =
        match t.Std with
        | ValueSome sd when sd > 0.0 -> ValueSome ((x - mean) / sd)
        | _ -> ValueNone
    member _.Push (x: float) =
        n <- n + 1
        let d = x - mean
        mean <- mean + d / float n
        m2 <- m2 + d * (x - mean)   // note: uses the UPDATED mean — this is Welford
    /// Clear the accumulator (see RollingMa.Reset).
    member _.Reset () =
        n <- 0
        mean <- 0.0
        m2 <- 0.0

/// WINDOWED mean / standard-deviation over the last `windowSize` pushed values —
/// the fixed-count sibling of CumStdMa, same Welford recurrence extended with the
/// exact REMOVAL update so eviction is O(1) (no re-scan of the window):
///   add    (n → n+1):  d = x − mean;  mean += d/(n+1);       m2 += d·(x − mean′)
///   remove (n → n−1):  d = x − mean;  mean = mean − d/(n−1); m2 −= d·(x − mean′)
/// (mean′ = the updated mean in both; the removal is the add run backwards.)
/// Welford rather than sliding Σx/Σx² for the same reason as CumStdMa — the
/// algebraic form loses precision catastrophically when the mean dwarfs the
/// variance, and the motivating feed here (ln(volume), ln(trade_count) baselines
/// for the SurgeRider z-scores) is exactly that shape. Standalone rather than a
/// RollingMa<_,_> subclass because the removal update needs the live count, which
/// the base's Add/Remove(bar, state) contract doesn't carry.
///
/// `.Std` is the SAMPLE deviation (n−1), ValueNone until 2 values are buffered;
/// equals CumStdMa exactly while fewer than `windowSize` values have been pushed.
/// Read BEFORE pushing the current bar for the strictly-prior value, or AFTER for
/// the inclusive one — same convention as the other structures here.
[<Sealed>]
type WinStdMa(windowSize: int) =
    let q = Queue<float>(windowSize)
    let mutable mean = 0.0
    let mutable m2 = 0.0            // Σ (x − mean)² over the window, maintained incrementally
    /// Count of values currently in the window.
    member _.Count = q.Count
    member _.WindowSize = windowSize
    /// The window mean, or ValueNone while the window is empty.
    member _.Mean = if q.Count > 0 then ValueSome mean else ValueNone
    /// The window SAMPLE standard deviation (n−1). ValueNone until n >= 2.
    /// m2 can drift a hair negative from float cancellation on near-constant
    /// feeds — clamp so the sqrt never NaNs.
    member _.Std =
        if q.Count >= 2 then ValueSome (sqrt (max 0.0 m2 / float (q.Count - 1))) else ValueNone
    /// The z-score of `x` against the window mean/σ. ValueNone until n >= 2 or
    /// when σ = 0 (a degenerate constant window — z would be infinite).
    member t.Z (x: float) : float voption =
        match t.Std with
        | ValueSome sd when sd > 0.0 -> ValueSome ((x - mean) / sd)
        | _ -> ValueNone
    member _.Push (x: float) =
        if q.Count = windowSize then
            // evict the oldest value: the add update run backwards
            let old = q.Dequeue()
            if q.Count = 0 then
                mean <- 0.0
                m2 <- 0.0
            else
                let d = old - mean
                mean <- mean - d / float q.Count       // q.Count = n−1 after the dequeue
                m2 <- m2 - d * (old - mean)            // uses the UPDATED (post-removal) mean
        q.Enqueue x
        let d = x - mean
        mean <- mean + d / float q.Count               // q.Count = n+1 after the enqueue
        m2 <- m2 + d * (x - mean)                      // uses the UPDATED mean — this is Welford
    /// Drop every buffered value and return cold (see RollingMa.Reset).
    member _.Reset () =
        q.Clear()
        mean <- 0.0
        m2 <- 0.0

/// Wilder's ADX(period) + directional indicators (+DI / −DI), fed OHLC bar-by-bar.
/// Direction-AGNOSTIC trend STRENGTH: high in a strong move (either way), low in a chop.
/// `.State` (the ADX) is ValueNone until ~2·period bars have folded — `period` to warm the
/// DI smoothing, then `period` more for the ADX to average the DX. `.PlusDi`/`.MinusDi` are
/// available after `period` bars.
///
/// Wilder smoothing (NOT a plain SMA): s_t = s_{t-1} − s_{t-1}/N + x_t — the standard ADX
/// definition. Push each bar's (high, low, close); the true-range/±DM are computed against
/// the strictly-prior bar the accumulator remembers internally.
[<Sealed>]
type AdxMa(period: int) =
    let mutable prev : (float * float * float) voption = ValueNone   // prior (high, low, close)
    let mutable n = 0
    let mutable trS = 0.0        // Wilder-smoothed true range
    let mutable pdmS = 0.0       // Wilder-smoothed +DM
    let mutable mdmS = 0.0       // Wilder-smoothed -DM
    let mutable adx = 0.0
    let mutable adxN = 0
    let wilder (s: float) (x: float) = s - s / float period + x
    /// +DI (the up-pressure leg). ValueNone until `period` bars have folded.
    member _.PlusDi  = if n >= period && trS > 0.0 then ValueSome (100.0 * pdmS / trS) else ValueNone
    /// −DI (the down-pressure leg). ValueNone until `period` bars have folded.
    member _.MinusDi = if n >= period && trS > 0.0 then ValueSome (100.0 * mdmS / trS) else ValueNone
    /// The ADX itself — ValueNone until the DX average has warmed (~2·period bars).
    member _.State = if adxN >= period then ValueSome adx else ValueNone
    member _.Push (h: float, l: float, c: float) =
        match prev with
        | ValueNone -> prev <- ValueSome (h, l, c)
        | ValueSome (ph, pl, pc) ->
            let upMove = h - ph
            let downMove = pl - l
            // Directional movement: only the LARGER of the two counts, and only if positive.
            let pdm = if upMove > downMove && upMove > 0.0 then upMove else 0.0
            let mdm = if downMove > upMove && downMove > 0.0 then downMove else 0.0
            let tr = max (h - l) (max (abs (h - pc)) (abs (l - pc)))
            n <- n + 1
            if n <= period then
                // seed the smoothing with plain sums over the first `period` bars
                trS  <- trS + tr
                pdmS <- pdmS + pdm
                mdmS <- mdmS + mdm
            else
                trS  <- wilder trS tr
                pdmS <- wilder pdmS pdm
                mdmS <- wilder mdmS mdm
            if n >= period && trS > 0.0 then
                let pdi = 100.0 * pdmS / trS
                let mdi = 100.0 * mdmS / trS
                let denom = pdi + mdi
                if denom > 0.0 then
                    let dx = 100.0 * abs (pdi - mdi) / denom
                    adxN <- adxN + 1
                    adx <- if adxN = 1 then dx else (adx * float (period - 1) + dx) / float period
            prev <- ValueSome (h, l, c)
    /// Clear the accumulator (see RollingMa.Reset).
    member _.Reset () =
        prev <- ValueNone
        n <- 0
        trS <- 0.0
        pdmS <- 0.0
        mdmS <- 0.0
        adx <- 0.0
        adxN <- 0

/// Fixed-DELAY line (reused verbatim from TradingEdge.LowFlyer/RollingMa.fs): a ring
/// of the last (lag+1) values — `.Lagged` is the value `lag` bars ago, `.Last` the
/// current. Push the bar, then read `lagPctChange` for an N-bar return. Empty until
/// `lag+1` values have been pushed.
[<Sealed>]
type LagMa<'T>(lag: int) =
    let q = Queue<'T>(lag + 1)
    let mutable last : 'T voption = ValueNone
    member _.Count = q.Count
    /// The most recent pushed value, or ValueNone before the first push.
    member _.Last = last
    /// The value `lag` bars ago, or ValueNone until `lag+1` values have been pushed.
    member _.Lagged = if q.Count = lag + 1 then ValueSome (q.Peek()) else ValueNone
    /// ⭐ S43aj (user): the OLDEST value still held, warm or not — `Lagged` once the
    /// window is full, the earliest push before that. Lets a ratio be formed over a
    /// PARTIAL window (paired with `Count` so the span is recorded, not guessed).
    member _.Oldest = if q.Count > 0 then ValueSome (q.Peek()) else ValueNone
    member _.Push (x: 'T) =
        if q.Count = lag + 1 then q.Dequeue() |> ignore
        q.Enqueue x
        last <- ValueSome x
    member _.Reset () =
        q.Clear()
        last <- ValueNone

/// %-change from a float LagMa's `lag`-bars-ago value to its most recent push
/// (curr/lagged - 1), or ValueNone until warm / when the lagged value is non-positive.
let lagPctChange (m: LagMa<float>) : float voption =
    match m.Last, m.Lagged with
    | ValueSome curr, ValueSome old when old > 0.0 -> ValueSome (curr / old - 1.0)
    | _ -> ValueNone

/// Exponential moving average — a RECURSIVE accumulator, NOT a windowed structure:
/// `ema = α·x + (1−α)·ema_prev`, with `α = 2/(period+1)` (the standard EMA smoothing).
/// Seeded with the first pushed value (the conventional cold-start; no SMA warm-up), so
/// `.State` is defined from the FIRST push. Read `.State` BEFORE `Push`-ing the current
/// bar for the strictly-prior (no-lookahead) value, exactly like the RollingMa types.
[<Sealed>]
type EmaMa(period: int) =
    let alpha = 2.0 / (float period + 1.0)
    let mutable ema : float voption = ValueNone
    /// The current EMA, or ValueNone before the first push.
    member _.State = ema
    member _.Push (x: float) =
        ema <-
            match ema with
            | ValueSome prev -> ValueSome (alpha * x + (1.0 - alpha) * prev)
            | ValueNone      -> ValueSome x     // seed with the first value
    member _.Reset () = ema <- ValueNone

/// HALF-LIFE exponential moving average with BIAS CORRECTION — the SurgeRider
/// vol-driver form (EmaMa of |slot-return|, hl = 40 slots, per the F5-F8 bake-off
/// in docs/surgerider_results.md). Two differences from EmaMa:
///
///   1. α comes from a HALF-LIFE: α = 1 − 0.5^(1/hl) — "the value `hl` pushes ago
///      carries half the weight of the newest". EmaMa's α = 2/(period+1) can't
///      express hl = 40 (period ≈ 115.4, non-integer).
///   2. NORMALIZED (bias-corrected) read: EmaMa seeds on the first value, which
///      leaves that seed (1−α)^k of the TOTAL weight after k pushes — at hl = 40,
///      still 59% of the estimate 30 pushes in. Here the state is a decayed
///      numerator/denominator pair (num = Σ decayed α·x, den = Σ decayed α), and
///      `.State = num/den` — exactly the normalized weighted mean over the pushed
///      history (Σwᵢxᵢ/Σwᵢ, wᵢ geometric), the construction the bake-off measured.
///      den → 1, so the correction fades as the support fills; it matters in the
///      first ~2 half-lives, i.e. the whole 09:45-11:00 entry window at hl = 40
///      slots. (Equivalent to Adam-style ema/(1−(1−α)^n).)
///
/// `.State` is ValueNone before the first push. Read BEFORE pushing the current
/// bar for the strictly-prior (no-lookahead) value, like the other structures.
[<Sealed>]
type EmaHlMa(halfLife: float) =
    let alpha = 1.0 - 0.5 ** (1.0 / halfLife)
    let mutable num = 0.0    // Σ decayed α·x
    let mutable den = 0.0    // Σ decayed α   (→ 1 as the support fills)
    /// The bias-corrected EWMA, or ValueNone before the first push.
    member _.State = if den > 0.0 then ValueSome (num / den) else ValueNone
    member _.Push (x: float) =
        num <- (1.0 - alpha) * num + alpha * x
        den <- (1.0 - alpha) * den + alpha
    /// Clear the accumulator (see RollingMa.Reset).
    /// (Gap-aware work should use DecaySumMa — same object un-α-scaled, with
    /// `Sum` AND the bias-corrected `Mean`. EmaHlMa is the frozen production
    /// surface: six engines + the live Scanner read it; changing it means a
    /// full reference-then-diff pass on each.)
    member _.Reset () =
        num <- 0.0
        den <- 0.0

/// ⭐ Bias-corrected EWMA CENTERED VARIANCE — the decayed-triple extension of
/// EmaHlMa's num/den trick: s0/s1/s2 are Σ decayed α·{1, x, x²}, so
/// `Mean = s1/s0` and `Var = s2/s0 − Mean²` is the exact exponentially-weighted
/// centered variance of everything pushed — correct from the FIRST push (Var = 0,
/// one point has no spread) with no SMA warm-up, the same argument as EmaHlMa.
///
/// ⚠ The μ² form is SAFE here, unlike in EwmaAutoCorrMa where it leaked drift:
/// that failure was a lag-k cross product whose two series carry different
/// means; at lag 0 both means are the same series at the same time and
/// s2/s0 − (s1/s0)² IS the weighted centered variance, identically.
///
/// Inputs are shifted by the first pushed value before accumulating, so the
/// cancellation in s2/s0 − mean² happens near zero whatever the level of the
/// series. Var/Std are shift-invariant; Mean adds the origin back.
[<Sealed>]
type EwmaVarMa(halfLife: float) =
    do if halfLife <= 0.0 then invalidArg (nameof halfLife) "halfLife must be > 0"
    let alpha = 1.0 - 0.5 ** (1.0 / halfLife)
    let mutable x0 = nan
    let mutable s0 = 0.0
    let mutable s1 = 0.0
    let mutable s2 = 0.0
    member _.Mean = if s0 > 0.0 then ValueSome (x0 + s1 / s0) else ValueNone
    /// max-0-clamped: the subtraction can go −1e−18 on a constant series.
    member _.Var =
        if s0 > 0.0 then
            let m = s1 / s0
            ValueSome (max 0.0 (s2 / s0 - m * m))
        else ValueNone
    member this.Std =
        match this.Var with ValueSome v -> ValueSome (sqrt v) | ValueNone -> ValueNone
    member _.Push (x: float) =
        if Double.IsNaN x0 then x0 <- x
        let y = x - x0
        s0 <- (1.0 - alpha) * s0 + alpha
        s1 <- (1.0 - alpha) * s1 + alpha * y
        s2 <- (1.0 - alpha) * s2 + alpha * y * y
    member _.Reset () =
        x0 <- nan
        s0 <- 0.0
        s1 <- 0.0
        s2 <- 0.0

/// 30-present-bar SLOT VWAP builder — the return clock for the SurgeRider vol
/// driver (docs/surgerider_results.md F5b "How slot-EWMA works"). Accumulates
/// (Σ vwap·volume, Σ volume) over `slotBars` consecutive pushes; on the push that
/// completes the slot it EMITS the slot vwap `V = Σ(vwap·volume)/Σvolume` — the
/// exact trade-level VWAP of those bars, since each 1s bar's vwap·volume is that
/// second's dollar volume — and AUTO-RESETS for the next slot. Every other push
/// returns ValueNone. The caller chains the emissions (r = ln(V/V_prev) → EmaHlMa
/// of |r|) with a plain mutable prev or a LagMa.
///
/// A completing slot with Σvolume = 0 (can't happen on the 1s dataset — volume ≥ 1
/// on every present bar — but guard anyway) emits ValueNone and still resets.
[<Sealed>]
type SlotVwapMa(slotBars: int) =
    let mutable pv = 0.0     // Σ vwap·volume over the current partial slot
    let mutable v = 0.0      // Σ volume
    let mutable n = 0        // bars in the current partial slot
    /// Bars accumulated into the current PARTIAL slot (0 right after an emission).
    member _.Count = n
    member _.SlotBars = slotBars
    /// Fold one bar in. Returns the completed slot's vwap on every `slotBars`-th
    /// push (then starts the next slot cold), ValueNone otherwise.
    member _.Push (vwap: float, volume: float) : float voption =
        pv <- pv + vwap * volume
        v <- v + volume
        n <- n + 1
        if n = slotBars then
            let out = if v > 0.0 then ValueSome (pv / v) else ValueNone
            pv <- 0.0
            v <- 0.0
            n <- 0
            out
        else ValueNone
    /// Drop the current partial slot (see RollingMa.Reset).
    member _.Reset () =
        pv <- 0.0
        v <- 0.0
        n <- 0

/// CLOCK-SLOT VOLATILITY — the WALL-CLOCK sibling of SlotVwapMa (which counts present bars). The slots are fixed
/// `slotSecs` windows on the clock from `fromSec` (slot k = (sec − fromSec) / slotSecs); each slot's VWAP is
/// Σ(price·size)/Σsize of what was pushed into it; the volatility is the mean |ln(V_k / V_prev)| over CONSECUTIVE TRADED
/// slots (an empty slot is skipped, not a zero move), in bp. The Snoozers' volat_open30 ([09:30, 10:00)), GapShort30's
/// volat30 (the same window) and the GapFader HV books' pm_volat ([08:55, 09:25); research gaphv_features.py `slots` /
/// `volat`) are all this.
///
/// Push trades or 1s bars (its second of the day, price or vwap, size). A push outside [fromSec, untilSec), with a
/// non-positive price or size, or for a slot already closed (a late print stamped into an earlier slot) is ignored.
/// The reads include the slot still open and change nothing, so they can be asked at any time.
[<Sealed>]
type ClockSlotVolat(fromSec: int, untilSec: int, slotSecs: int) =
    let mutable slot = -1      // the open slot (−1: none yet)
    let mutable pv = 0.0       // its Σ price·size
    let mutable v = 0.0        // its Σ size
    let mutable prev = nan     // the last CLOSED traded slot's VWAP (nan: none)
    let mutable sum = 0.0      // Σ |ln| over the closed moves
    let mutable n = 0          // the closed moves
    let close () =
        if v > 0.0 then
            let x = pv / v
            if prev > 0.0 then
                sum <- sum + abs (log (x / prev))
                n <- n + 1
            prev <- x
        pv <- 0.0
        v <- 0.0
    /// the open slot's move onto the last closed one: (|ln|, 1), or (0, 0) without both
    let openMove () =
        if v > 0.0 && prev > 0.0 then struct (abs (log (pv / v / prev)), 1) else struct (0.0, 0)
    member _.FromSec = fromSec
    member _.UntilSec = untilSec
    member _.SlotSecs = slotSecs
    /// Fold one trade or bar in.
    member _.Push(sec: int, price: float, size: float) =
        if sec >= fromSec && sec < untilSec && price > 0.0 && size > 0.0 then
            let k = (sec - fromSec) / slotSecs
            if k > slot then
                close ()
                slot <- k
            if k = slot then
                pv <- pv + price * size
                v <- v + size
    /// The moves between consecutive traded slots so far (the open slot's included).
    member _.Moves = let struct (_, m) = openMove () in n + m
    /// The mean |ln| of those moves in bp; nan with none.
    member _.VolatBp =
        let struct (s, m) = openMove ()
        if n + m > 0 then 1e4 * (sum + s) / float (n + m) else nan

/// Rolling MEAN over a CALENDAR-day interval (not a fixed bar count), matching
/// v0's `stock_volume_4w` window: `RANGE BETWEEN INTERVAL <days> DAYS PRECEDING
/// AND INTERVAL 1 DAY PRECEDING`. Bars are evicted by date, so the number of
/// bars in the window floats with holidays/weekends (≈19-20 over 28 days).
///
/// Usage mirrors the other structures: read `.State` BEFORE `Push`-ing the
/// current bar, so the mean covers strictly-prior days (no lookahead). The
/// `RANGE ... 1 DAY PRECEDING` upper bound is automatic here because the
/// current bar is only added after the snapshot read.
[<Sealed>]
type CalendarMeanMa(days: int) =
    let q = System.Collections.Generic.Queue<struct (DateOnly * float)>()
    let mutable sum = 0.0
    /// Count of bars currently in the window (after the last Evict).
    member _.Count = q.Count
    /// Current window mean, or ValueNone when the window is empty.
    member _.State =
        if q.Count = 0 then ValueNone else ValueSome (sum / float q.Count)
    /// Drop bars older than `days` calendar days before `asOf` (exclusive of
    /// `asOf` itself — the current bar hasn't been pushed yet).
    member _.Evict (asOf: DateOnly) =
        let cutoff = asOf.AddDays(-days)
        let mutable go = true
        while go && q.Count > 0 do
            let struct (d, v) = q.Peek()
            // keep bars with d > cutoff (strictly inside the 28-day lookback);
            // RANGE ... 28 DAYS PRECEDING is inclusive of the boundary day, so
            // evict only those strictly older than the cutoff.
            if d < cutoff then sum <- sum - v; q.Dequeue() |> ignore
            else go <- false
    member _.Push (d: DateOnly, v: float) =
        q.Enqueue(struct (d, v)); sum <- sum + v
    /// Clear the window (see RollingMa.Reset).
    member _.Reset () =
        q.Clear()
        sum <- 0.0

/// ⭐ Rolling sum over a TRADEABLE-TIME window in seconds (2026-08-27 clock
/// review, docs/spikefader_results.md §S7). The bar-count SumMa windows skip
/// missing seconds, so any volume "rate" built on them degenerates to
/// volume-per-BAR — the arrival rate cancels algebraically out of every
/// relvol-style ratio. This class keeps its own tradeable-second clock:
/// `Push(v, gapCount)` advances it by `1 + gapCount`, where gapCount = missing
/// NON-HALT seconds since the previous bar (the caller subtracts classified
/// halt seconds, so halts don't stretch the window; ordinary sparsity does).
/// The missing seconds are zero-volume observations — they need no enqueue
/// (zeros add nothing to a sum) but they DO advance the clock, which is what
/// evicts old bars and lets the sum fall during quiet tape.
///
/// Eviction is folded into Push (unlike CalendarMeanMa's Evict/Push split,
/// which exists only for its strictly-prior evict→read→push discipline): the
/// volume windows are read trailing-INCLUSIVE — push the current bar, then
/// capture — so no read ever sits between evict and push.
///
/// `.State` is ValueNone until the clock covers a full window
/// (clock >= windowSecs), matching SumMa's full-window-only discipline. Seed
/// the caller so the FIRST bar's gapCount counts from session start
/// (prevEtSec = SessionStartSec − 1); the clock then equals tradeable session
/// age and warmth is era-invariant.
[<Sealed>]
type TimeSumMa(windowSecs: int) =
    do if windowSecs <= 0 then invalidArg (nameof windowSecs) "windowSecs must be > 0"
    let q = Queue<struct (int * float)>()
    let mutable clock = 0
    let mutable sum = 0.0
    /// Bars currently inside the window — the window's bar density, free.
    member _.Count = q.Count
    member _.WindowSecs = windowSecs
    /// Tradeable seconds elapsed since construction/Reset (diagnostics).
    member _.Clock = clock
    /// The windowed sum, or ValueNone before the clock covers a full window.
    member _.State = if clock >= windowSecs then ValueSome sum else ValueNone
    member _.Push (v: float, gapCount: int) =
        clock <- clock + 1 + gapCount
        let cutoff = clock - windowSecs
        let mutable go = true
        while go && q.Count > 0 do
            let struct (c, x) = q.Peek()
            if c <= cutoff then sum <- sum - x; q.Dequeue() |> ignore
            else go <- false
        q.Enqueue(struct (clock, v))
        sum <- sum + v
    /// Clear the window and the clock (see RollingMa.Reset).
    member _.Reset () =
        q.Clear()
        clock <- 0
        sum <- 0.0

/// ⭐ How a DecaySumMa treats the gapCount missing seconds between pushes
/// (S35; user, 2026-08-29). The gap seconds are real time — the mode declares
/// what VALUE the quantity had during them, and the numerator and the weight
/// then update CONSISTENTLY (mixing conventions — e.g. a zero-filled sum over
/// an every-second weight — is the broken object that reads a "mean price"
/// below every price ever printed). With gapCount = 0 throughout, all three
/// modes coincide exactly.
type [<RequireQualifiedAccess>] GapValue =
    | Zero  // For volume and trade count. Assumes the gap values are 0.
    | Empty // For prices in bar-clock space. Assumes the gap values have no weight.
    | Locf  // For prices in time-clock space. Assumes the gap values are carried forward based on the last value. Last Order Carried Forward.

/// ⭐ Gap-aware DECAYED SUM + its normalized mean — THE gap-aware exponential
/// primitive (S8; user, 2026-08-27; GapValue modes S35, 2026-08-29). The SUM
/// is the primitive object, hl in TRADEABLE SECONDS (same gapCount convention
/// as TimeSumMa), every observation entering with weight 1. Per mode, a push
/// across g gap seconds (d = λ^(1+g)) does:
///   Zero:  s ← d·s + x            w ← d·w + (1−d)/(1−λ)   (= λ⁰+λ¹+…+λᵍ —
///          the g zeros are weight-1 observations; Mean = per-tradeable-second
///          RATE, the honest relvol denominator)
///   Empty: s ← d·s + x            w ← d·w + 1              (gaps decay but
///          carry no weight; Mean = decayed average of the PUSHES — on the
///          bar clock, gapCount = 0, this is the plain per-push EWMA)
///   Locf:  s ← d·s + xₚᵣₑᵥ·(λ−d)/(1−λ) + x                 (the gap seconds
///          hold the LAST value: Σₖ₌₁..ᵍ λᵏ·xₚᵣₑᵥ)
///                                 w ← d·w + (1−d)/(1−λ)    (every second
///          weighted; Mean = decayed TWAP of the LOCF-filled price path;
///          the FIRST push ignores its gapCount — no value to carry yet)
/// Mean = Sum / Weight is the exact bias-corrected EWMA of the declared path
/// (EmaHlMa's num = α·Sum and den = α·w, term for term, in Zero mode with no
/// gaps; the α-scaled class survives only as the frozen production surface).
///
/// Why the sum is the primitive — WINDOW ALGEBRA: subtracting a fast-hl sum
/// from a slow-hl sum of the same stream leaves every observation with weight
/// 0.5^(a/hlSlow) − 0.5^(a/hlFast) >= 0 — a smooth "prior window" kernel,
/// zero at age 0 (the S8 EWMA speed). Numerator and Weight difference-pairs
/// stay consistent per mode, so (SumS−SumF)/(WeightS−WeightF) is the
/// prior-window mean of the declared path. ⚠ Only UNSCALED sums subtract this
/// way: with α-scaled pushes the age-0 weight of the difference is
/// α_slow − α_fast < 0 and the kernel goes negative (that object is MACD, an
/// oscillator — useful as a tempo contrast, catastrophic as a vwap leg).
/// Ratio of two same-hl sums: any common scale cancels (vwap_ew_60).
/// Ratio of MEANS across two hls = honest relvol acceleration, bounded by
/// (0, hl_slow/hl_fast].
[<Sealed>]
type DecaySumMa(halfLifeSecs: float, mode: GapValue) =
    do if halfLifeSecs <= 0.0 then invalidArg (nameof halfLifeSecs) "halfLifeSecs must be > 0"
    let lam = 0.5 ** (1.0 / halfLifeSecs)
    let mutable s = 0.0
    let mutable w = 0.0
    let mutable last = 0.0
    /// The decayed sum of the declared path, or ValueNone before the first push.
    member _.Sum = if w > 0.0 then ValueSome s else ValueNone
    /// Sum / Weight — the bias-corrected exponentially weighted mean of the
    /// declared path (see the mode table above), or ValueNone before the first
    /// push. In Zero/Locf modes w -> 1/(1−λ) ≈ hl/ln2 + ½ as the support fills.
    member _.Mean = if w > 0.0 then ValueSome (s / w) else ValueNone
    /// The decayed total WEIGHT w under the declared mode (S35): Zero/Locf =
    /// Σ λ^age over every tradeable second; Empty = Σ λ^age over pushes only.
    /// The consistent denominator for window-difference means — oracle:
    /// DecaySumWeight_Test.fsx (the two weight families are 17× apart on
    /// sparse tape; identical on gap-0 streams).
    member _.Weight = if w > 0.0 then ValueSome w else ValueNone
    member _.Push (x: float, gapCount: int) =
        let d = lam ** (1.0 + float gapCount)
        match mode with
        | GapValue.Zero ->
            s <- d * s + x
            w <- d * w + (1.0 - d) / (1.0 - lam)   // the g zeros' weights + this bar's 1
        | GapValue.Empty ->
            s <- d * s + x
            w <- d * w + 1.0                       // pushes only; gaps decay weightlessly
        | GapValue.Locf ->
            if w = 0.0 then                        // first push: nothing to carry forward
                s <- x
                w <- 1.0
            else
                s <- d * s + last * (lam - d) / (1.0 - lam) + x   // gaps hold `last`
                w <- d * w + (1.0 - d) / (1.0 - lam)
            last <- x
    /// Clear the accumulator (see RollingMa.Reset).
    member _.Reset () =
        s <- 0.0
        w <- 0.0
        last <- 0.0

/// ⭐ A TIME-DECAYED VWAP (moved here from the OMS's NewsSystem 2026-12-23 — user: "It's better to have it in RollingMa than in the
/// news module"). Born as the OMS news stop's reference (research news_results.md §36j follow-up 2; user 2026-12-15: "use
/// exponentially weighted MAs … keep track of both dollar volume and volume and discount them based on time … a half-life of
/// 30m"). Two DecaySumMa sums of one half-life (price × size, and size; their RATIO, so the common decay and weight cancel), pushed
/// once per completed second as the research's 1 s bars, the gap seconds counted (Zero mode: no volume in them). `Value` includes
/// the second in progress (weight 1; the pushed seconds λ^age). A late print joins the second in progress. `sec` may be on any
/// clock counting whole seconds (the OMS's: seconds since 00:00 ET).
[<Sealed>]
type DecayedVwap(halfLifeSecs: float) =
    let pv = DecaySumMa(halfLifeSecs, GapValue.Zero)
    let v = DecaySumMa(halfLifeSecs, GapValue.Zero)
    let lam = 0.5 ** (1.0 / halfLifeSecs)
    let mutable pushedSec = -1L          // the last second pushed (-1: none yet)
    let mutable curSec = -1L             // the second in progress (-1: no print yet)
    let mutable curPv = 0.0
    let mutable curV = 0.0
    /// one print: its second (since 00:00 ET), price and size
    member _.Add(sec: int64, px: float, size: float) =
        if size > 0.0 && px > 0.0 then
            if curSec < 0L then curSec <- sec
            elif sec > curSec then                      // the second in progress is complete: pushed, the gap counted
                let gap = if pushedSec < 0L then 0 else int (curSec - pushedSec - 1L)
                pv.Push(curPv, gap)
                v.Push(curV, gap)
                pushedSec <- curSec
                curSec <- sec
                curPv <- 0.0
                curV <- 0.0
            curPv <- curPv + px * size
            curV <- curV + size
    /// the decayed VWAP now (NaN before the first print)
    member _.Value =
        match pv.Sum, v.Sum with
        | ValueSome spv, ValueSome sv ->
            let d = lam ** float (curSec - pushedSec)
            let den = d * sv + curV
            if den > 0.0 then (d * spv + curPv) / den else nan
        | _ -> if curV > 0.0 then curPv / curV else nan

/// ⭐ LAGGED RUNNING MAX on the tradeable-second clock (S9; user, 2026-08-27):
/// `Max` = the maximum of every value pushed at least `lagSecs` tradeable
/// seconds ago — never evicted, session-scoped. Built for the MaxRider F10/F12
/// "new session-VOLUME high" mirror: with the rolling 60s volume sum as the
/// pushed value and lag = 60, `vol_60 > Max` says "this minute out-volumes
/// every fully NON-OVERLAPPING earlier minute today". The lag is what makes
/// the comparison honest — an unlagged running max contains the current
/// window's own recent overlapping readings, so a rising minute would compare
/// the surge to itself. Same Push(v, gapCount) convention as TimeSumMa.
[<Sealed>]
type TimeLagMaxMa(lagSecs: int) =
    do if lagSecs <= 0 then invalidArg (nameof lagSecs) "lagSecs must be > 0"
    let q = Queue<struct (int * float)>()
    let mutable clock = 0
    let mutable m = ValueNone
    member _.LagSecs = lagSecs
    /// Max of all values pushed >= lagSecs tradeable seconds ago, or ValueNone.
    member _.Max = m
    member _.Push (v: float, gapCount: int) =
        clock <- clock + 1 + gapCount
        let cutoff = clock - lagSecs
        let mutable go = true
        while go && q.Count > 0 do
            let struct (c, x) = q.Peek()
            if c <= cutoff then
                m <- (match m with ValueSome cur -> ValueSome (max cur x) | ValueNone -> ValueSome x)
                q.Dequeue() |> ignore
            else go <- false
        q.Enqueue(struct (clock, v))
    /// Clear the queue, the clock and the max (see RollingMa.Reset).
    member _.Reset () =
        q.Clear()
        clock <- 0
        m <- ValueNone

/// Time-lagged snapshot on the same tradeable-second clock as TimeSumMa:
/// `Lagged` is the NEWEST value pushed at least `lagSecs` tradeable seconds
/// ago (ValueNone until one has aged past the horizon). On a sparse tape the
/// lagged value can be OLDER than `lagSecs` — it is the last snapshot taken at
/// or before the lag horizon, the honest analogue of LagMa's "N pushes ago".
/// On a gap-free stream (gapCount = 0 throughout) it equals LagMa lagSecs
/// exactly. Push and read discipline mirror TimeSumMa.
[<Sealed>]
type TimeLagMa(lagSecs: int) =
    do if lagSecs <= 0 then invalidArg (nameof lagSecs) "lagSecs must be > 0"
    let q = Queue<struct (int * float)>()
    let mutable clock = 0
    let mutable lagged : float voption = ValueNone
    member _.LagSecs = lagSecs
    member _.Clock = clock
    /// The newest value pushed >= lagSecs tradeable seconds ago, or ValueNone.
    member _.Lagged = lagged
    member _.Push (v: float, gapCount: int) =
        clock <- clock + 1 + gapCount
        // promote every queued snapshot that has aged past the lag horizon;
        // the LAST one promoted is the newest eligible.
        let cutoff = clock - lagSecs
        let mutable go = true
        while go && q.Count > 0 do
            let struct (c, x) = q.Peek()
            if c <= cutoff then lagged <- ValueSome x; q.Dequeue() |> ignore
            else go <- false
        q.Enqueue(struct (clock, v))
    /// Clear the queue, the clock and the lagged value (see RollingMa.Reset).
    member _.Reset () =
        q.Clear()
        clock <- 0
        lagged <- ValueNone

// =============================================================================
// OlsSlopeMa — rolling ordinary-least-squares regression slope (+ R²)
// =============================================================================
//
// The least-squares line y = m·x + b through the last `windowSize` pushed
// points, minimizing Σ(y - (m·x + b))². The x-coordinate of each point is its
// ABSOLUTE push index (0, 1, 2, …). The slope is invariant to a constant shift
// of all x (only the spacing matters), so using the absolute index — rather than
// re-basing to 0..n-1 on every slide — lets eviction be a clean subtract of the
// oldest point's exact contribution. Amortized O(1) per push.
//
// Closed form (n points, no per-point weights):
//   slope m = (n·Σxy − Σx·Σy) / (n·Σx² − (Σx)²)
//   R²      = (n·Σxy − Σx·Σy)² / [ (n·Σx² − (Σx)²)·(n·Σy² − (Σy)²) ]
// The denominators are n·Var(x) and n·Var(y) up to the same factor; both are the
// window's x/y spread. `Slope` is defined once ≥2 points span a non-degenerate x
// range (always true for distinct push indices, i.e. n≥2). `R2` additionally
// needs a non-degenerate y range (a perfectly flat window has undefined R²).
//
// UNITS: the slope is y-per-BAR (per push). Feed log-price to get a %-per-bar
// (log-return-per-bar) trend that's comparable across tickers — the intended use
// for a trend feature, same rationale as log-ATR. Read `.State`/`.R2` BEFORE
// pushing the current bar for the strictly-prior (no-lookahead) value, exactly
// like the other structures here.
[<Sealed>]
type OlsSlopeMa(windowSize: int) =
    // ⭐ Only y is stored. x is the ABSOLUTE push index, and eviction is FIFO with
    // exactly one removal per push once full, so the departing point's x is always
    // `idx - windowSize` at the top of Push — derivable, never stored. Halves the
    // buffer (8 bytes/point instead of 16) and is bit-identical: the same ox value
    // enters the same subtractions in the same order.
    let q = Queue<float>(windowSize)
    let mutable sx  = 0.0    // Σx
    let mutable sy  = 0.0    // Σy
    let mutable sxx = 0.0    // Σx²
    let mutable sxy = 0.0    // Σxy
    let mutable syy = 0.0    // Σy²
    let mutable idx = 0.0    // next absolute push index (never reset within an episode)

    /// Count of points currently in the window.
    member _.Count = q.Count
    member _.WindowSize = windowSize

    /// Denominator n·Σx² − (Σx)² = n·(spread of x). >0 once ≥2 distinct-x points.
    member private _.Sxx = float q.Count * sxx - sx * sx

    /// OLS slope (y-per-bar), or ValueNone with <2 points (x range degenerate).
    member this.Slope : float voption =
        let n = float q.Count
        let dxx = n * sxx - sx * sx
        if q.Count >= 2 && dxx > 0.0 then ValueSome ((n * sxy - sx * sy) / dxx)
        else ValueNone

    /// The slope, exposed as `.State` to match the other RollingMa structures.
    member this.State = this.Slope

    /// Coefficient of determination R² ∈ [0,1] — the fraction of y-variance the
    /// line explains (trend cleanliness). ValueNone with <2 points or a flat
    /// window (Σy spread = 0, R² undefined).
    member _.R2 : float voption =
        let n = float q.Count
        let dxx = n * sxx - sx * sx
        let dyy = n * syy - sy * sy
        if q.Count >= 2 && dxx > 0.0 && dyy > 0.0 then
            let dxy = n * sxy - sx * sy
            ValueSome (dxy * dxy / (dxx * dyy))
        else ValueNone

    /// Push the next y (its x is the running absolute index). Evicts the oldest
    /// point when the window is full, subtracting its exact contribution.
    member _.Push (y: float) =
        if q.Count = windowSize then
            let oy = q.Dequeue()
            let ox = idx - float windowSize          // the departing point's x
            sx <- sx - ox; sy <- sy - oy
            sxx <- sxx - ox * ox; sxy <- sxy - ox * oy; syy <- syy - oy * oy
        let x = idx
        idx <- idx + 1.0
        q.Enqueue y
        sx <- sx + x; sy <- sy + y
        sxx <- sxx + x * x; sxy <- sxy + x * y; syy <- syy + y * y

    /// Drop every buffered point and return cold — including the x index, so a
    /// fresh episode starts its regression at x=0 (see RollingMa.Reset).
    member _.Reset () =
        q.Clear()
        sx <- 0.0; sy <- 0.0; sxx <- 0.0; sxy <- 0.0; syy <- 0.0
        idx <- 0.0

/// Online effective-observation count via the Herfindahl–Hirschman index
/// (Rényi order 2):  N_eff = (Σv)² / Σv²
///
/// Weights heavy observations strongly — the alarm for "one print owns this
/// window". Immutable, associative, commutative, O(1) state. Zero, negative
/// and non-finite inputs are skipped.
///
/// The primary constructor is public so accumulators can be persisted as
/// (sum, sumSq, support) and rehydrated from a checkpoint.
[<Struct>]
type NEffHhi(sum: float, sumSq: float, support: int) =
    /// Monoid identity. Equal to Unchecked.defaultof<NEffHhi>.
    static member Zero = NEffHhi(0.0, 0.0, 0)

    /// Σv
    member _.Sum = sum
    /// Σv²
    member _.SumSq = sumSq
    /// Count of strictly positive observations (the Rényi order-0 count).
    member _.Support = support

    /// Fold in one observation, returning a new accumulator.
    member _.Add(v: float) =
        if v > 0.0 && Double.IsFinite v then
            NEffHhi(sum + v, sumSq + v * v, support + 1)
        else
            NEffHhi(sum, sumSq, support)

    /// Combine two independently accumulated windows.
    member _.Merge(other: NEffHhi) =
        NEffHhi(sum + other.Sum, sumSq + other.SumSq, support + other.Support)

    /// Σpᵢ² on normalised shares — the index itself, in [1/support, 1].
    /// nan when empty.
    member _.Index =
        if sum > 0.0 then sumSq / (sum * sum) else nan

    /// Effective number of equally weighted observations, in [1, support].
    /// 0.0 when empty.
    member _.Value =
        if sum > 0.0 then (sum * sum) / sumSq else 0.0

    static member (+) (a: NEffHhi, b: NEffHhi) = a.Merge b


/// Online effective-observation count via Shannon entropy (Rényi order 1,
/// i.e. perplexity):  N_eff = exp(H),  H = ln(Σv) − (Σ v·ln v)/(Σv)
///
/// Weights each observation by its own share — the gauge for "is there enough
/// distributed activity here". Same monoid properties as NEffHhi.
[<Struct>]
type NEffShannon(sum: float, sumVLogV: float, support: int) =

    /// Monoid identity. Equal to Unchecked.defaultof<NEffShannon>.
    static member Zero = NEffShannon(0.0, 0.0, 0)

    /// Σv
    member _.Sum = sum
    /// Σ v·ln v
    member _.SumVLogV = sumVLogV
    /// Count of strictly positive observations.
    member _.Support = support

    /// Fold in one observation, returning a new accumulator.
    member _.Add(v: float) =
        if v > 0.0 && Double.IsFinite v then
            NEffShannon(sum + v, sumVLogV + v * log v, support + 1)
        else
            NEffShannon(sum, sumVLogV, support)

    /// Combine two independently accumulated windows.
    member _.Merge(other: NEffShannon) =
        NEffShannon(sum + other.Sum, sumVLogV + other.SumVLogV, support + other.Support)

    /// Shannon entropy in nats, in [0, ln support]. nan when empty.
    /// Clamped at zero: H is mathematically non-negative, but the subtraction
    /// can land a few ulps below it when all mass sits on one observation.
    member _.Entropy =
        if sum > 0.0 then max 0.0 (log sum - sumVLogV / sum) else nan

    /// Effective number of equally weighted observations, in [1, support].
    /// 0.0 when empty.
    member this.Value =
        if sum > 0.0 then exp this.Entropy else 0.0

    static member (+) (a: NEffShannon, b: NEffShannon) = a.Merge b


[<RequireQualifiedAccess>]
module NEff =

    /// Fold a sequence into both accumulators in a single pass.
    let ofSeq (xs: seq<float>) =
        let mutable h = NEffHhi.Zero
        let mutable s = NEffShannon.Zero
        for v in xs do
            h <- h.Add v
            s <- s.Add v
        struct (h, s)

    /// shannon / hhi — near 1.0 when participating bars are evenly matched,
    /// large when a few dominant prints sit on an otherwise healthy base.
    let concentrationRatio (h: NEffHhi) (s: NEffShannon) =
        if h.Value > 0.0 then s.Value / h.Value else nan

/// Sliding-window aggregation over an arbitrary monoid, in amortised O(1) per
/// operation and O(w) memory, where w is the number of elements currently held.
///
/// Maintains a FIFO queue of the window's elements together with their combined
/// aggregate: Push admits the newest element, Pop evicts the oldest, Query
/// returns the aggregate of everything currently in the window.
///
/// REQUIREMENTS ON THE MONOID
///   `combine` must be associative and `zero` must be its two-sided identity.
///   Commutativity is NOT required — elements are always combined in window
///   order, oldest on the left. Crucially, no *inverse* is required, which is
///   the entire point of this structure: it serves aggregates that cannot be
///   subtracted (t-digest, HyperLogLog, top-k sketches) as well as those that
///   can. `Push` takes an already-lifted singleton aggregate rather than a raw
///   value, so the caller decides how a single observation becomes a 'T.
///
/// HOW IT WORKS
///   Two stacks stand in for one queue. `back` receives every Push; `front`
///   serves every Pop and is refilled by draining `back` into it — that
///   reversal is what turns LIFO into FIFO. Each entry carries the aggregate of
///   itself and everything below it in its own stack, which stays cheap to
///   maintain because a stack is only ever touched at the top: pushing v onto a
///   stack whose top holds A stores A ⊕ v, and popping merely exposes the entry
///   beneath, already correct. The window's aggregate is therefore just the two
///   tops combined, making Query O(1) with no traversal.
///
/// COST
///   A drain is O(n), but each element is pushed and popped at most twice in its
///   lifetime — once per stack — giving O(1) amortised per operation. The
///   worst-case hitch is bounded by window size, not by stream length.
///
/// NUMERICAL BEHAVIOUR
///   This is the reason to prefer it over the obvious subtract-the-evicted-
///   element approach for floating-point aggregates. Every stored aggregate is
///   built by accumulation upward from the identity, and each drain rebuilds
///   `front` from scratch, so nothing is ever removed from a sum. Error in a
///   reported value is bounded by that of summing w values once — a function of
///   window size, not of how many times the window has slid. Subtractive updates
///   accumulate error indefinitely and never recover.
///
/// Not thread-safe. Pop on an empty window throws.
[<Sealed>]
type SlidingAgg<'T>(zero: 'T, combine: 'T -> 'T -> 'T) =
    let back  = Stack<'T * 'T>()      // (value, aggregate of it and all below)
    let front = Stack<'T * 'T>()
    let topAgg (s: Stack<'T * 'T>) = if s.Count = 0 then zero else snd (s.Peek())

    member _.Push(v) = back.Push(v, combine (topAgg back) v)

    member _.Pop() =
        if front.Count = 0 then
            while back.Count > 0 do
                let (v, _) = back.Pop()
                front.Push(v, combine v (topAgg front))   // v is older → left
        front.Pop() |> ignore

    member _.Query = combine (topAgg front) (topAgg back)

// =============================================================================
// QUEUE SHARING — one ring buffer, many windows
// =============================================================================
//
// An engine that keeps N windows over ONE stream pays N copies of the same data,
// one Queue per window. Share the ELEMENTS in a single ring and let every window
// read the element it is evicting out of it.
//
// SCOPE: invertible aggregates only — sums, and OLS (which already subtracts the
// evicted point's exact contribution). max/min are NOT invertible: you cannot
// Remove an arbitrary value from a monotonic deque. That is a property of the
// aggregate, not a limitation here; MaxMa/MinMa keep their own structures.
//
// ⚠ THE TRADE. The ring stores ELEMENTS, so an evicting window recomputes its
// projection of the evicted element instead of reading a stored float. That pays
// only when many projections share the ring. With one projection it LOSES — a
// 1200 ring of 24-byte bars is 28.8 KB against a 1200-float queue's 9.6 KB.
//
// ⚠⚠ BIT-EXACTNESS AGAINST RollingMa/OlsSlopeMa. Two invariants, or the sums
// drift in the last bits and take every downstream ratio with them:
//   1. REMOVE BEFORE ADD. RollingMa.Push removes the dequeued element FIRST, and
//      (s - a) + b <> (s + b) - a in floating point.
//   2. ADD IS UNCONDITIONAL. A window accumulates during warmup and only starts
//      evicting once it is already full.
// Verified bit for bit by TradingEdge.Scanner/Engine/Roll_Test.fsx.

/// An aggregate that can absorb an element and give it back.
type IRoll<'T> =
    abstract Add    : 'T -> unit
    abstract Remove : 'T -> unit
    abstract Reset  : unit -> unit
    /// Evict `old` and absorb `nu` in ONE interface call — the steady state, and
    /// the only path a full window ever takes. Halves the dispatch on the hot
    /// loop. ⚠ MUST be term-for-term `Remove old` followed by `Add nu`: the
    /// engine's parity rests on `(s - a) + b`, which is not `(s + b) - a`.
    abstract Roll   : old: 'T * nu: 'T -> unit
    /// The window this aggregate expects to be driven at. WindowRoller checks it
    /// against the size it is registered under — see the constructor's note.
    abstract WindowSize : int

/// One shared ring feeding many windows. `rolls` pairs a window size with the
/// aggregates reading that size.
[<Sealed>]
type WindowRoller<'T>(rolls: (int * IRoll<'T>[])[]) =
    do if rolls.Length = 0 then invalidArg (nameof rolls) "WindowRoller needs at least one window"
    // ⚠⚠ THE MIS-REGISTRATION GUARD. With one shared ring the window size lives
    // at the REGISTRATION site, not in the aggregate's own Push, so registering
    // a 180-bar sum under 120 is a silent wrong answer rather than a crash. It
    // cannot be silent here.
    do for (w, rs) in rolls do
        for r in rs do
            if r.WindowSize <> w then
                invalidArg (nameof rolls) (sprintf "roll declared at window %d registered under %d" r.WindowSize w)
    let maxW = rolls |> Array.map fst |> Array.max
    // maxW + 1 slots: when the widest window evicts position (count-1-maxW) the
    // newest is (count-1), so maxW+1 positions must be live. Writing at
    // count % L never clobbers a needed slot because maxW is not a multiple of L.
    let buf : 'T[] = Array.zeroCreate (maxW + 1)
    let mutable count = 0

    member _.Count = count
    member _.MaxWindow = maxW

    member _.Push(b: 'T) =
        buf.[count % buf.Length] <- b
        count <- count + 1
        for (w, rs) in rolls do
            if count > w then
                // the element leaving the window: logical position count-1-w
                let a = buf.[(count - 1 - w) % buf.Length]
                for r in rs do r.Roll(a, b)   // ⚠ remove BEFORE add — RollingMa order
            else
                for r in rs do r.Add b  // warmup: accumulate, evict nothing

    /// Sever the window — the >45-day listing-gap reset (see RollingMa.Reset).
    member _.Reset() =
        count <- 0
        for (_, rs) in rolls do
            for r in rs do r.Reset()

/// Σ of a projection over a shared window. Mirrors SumMa exactly: `State` is
/// ValueNone while empty, and `Count` saturates at the window size because a full
/// window removes then adds.
///
/// ⭐ `Project` is an ABSTRACT METHOD, not a lambda field (user, 2026-08-19).
/// A closure costs an extra dereference on every call — load the `project`
/// field, then its vtable — and the ring calls the projection on EVERY Add and
/// EVERY Remove, so that is two extra objects touched per window per bar. An
/// override on `this` reuses the header the caller has already loaded. Specialise
/// by INHERITING and overriding once per projection; see Engine/Roll.fs.
[<AbstractClass>]
type SumRoll<'T>(windowSize: int) =
    let mutable sum = 0.0
    let mutable n = 0
    /// The scalar this window sums out of an element.
    abstract Project : 'T -> float
    member _.WindowSize = windowSize
    member _.Count = n
    member _.State = if n = 0 then ValueNone else ValueSome sum
    interface IRoll<'T> with
        member _.WindowSize = windowSize
        member this.Add b    = sum <- sum + this.Project b; n <- n + 1
        member this.Remove b = sum <- sum - this.Project b; n <- n - 1
        // (sum - old) + nu, exactly as Remove-then-Add produces it. n is
        // unchanged: a full window loses one and gains one.
        member this.Roll (a, b) = sum <- sum - this.Project a + this.Project b
        member _.Reset () = sum <- 0.0; n <- 0

/// Rolling OLS slope + R² over a shared window — the IRoll form of OlsSlopeMa.
///
/// ⭐ OLS is invertible: OlsSlopeMa already evicts by subtracting the oldest
/// point's exact contribution, so it fits this design unchanged in arithmetic.
/// The only thing it needs that the ring cannot supply is each point's
/// x-coordinate, which is its ABSOLUTE push index. Adds and removes each advance
/// in lock step (one remove per add once full), so two independent counters
/// reproduce the x's exactly: `addX` for the arriving point, `remX` for the
/// departing one. No index is stored, and none needs to be.
[<AbstractClass>]
type OlsRoll<'T>(windowSize: int) =
    let mutable sx  = 0.0
    let mutable sy  = 0.0
    let mutable sxx = 0.0
    let mutable sxy = 0.0
    let mutable syy = 0.0
    let mutable addX = 0.0      // x of the NEXT arriving point
    let mutable remX = 0.0      // x of the NEXT departing point
    let mutable n = 0

    /// The scalar this window regresses. See SumRoll for why it is an abstract
    /// method rather than a lambda field.
    abstract Project : 'T -> float

    member _.Count = n
    member _.WindowSize = windowSize

    /// OLS slope (y-per-push), or ValueNone with <2 points.
    member _.Slope : float voption =
        let fn = float n
        let dxx = fn * sxx - sx * sx
        if n >= 2 && dxx > 0.0 then ValueSome ((fn * sxy - sx * sy) / dxx) else ValueNone

    member this.State = this.Slope

    /// R² ∈ [0,1], or ValueNone with <2 points or a flat window.
    member _.R2 : float voption =
        let fn = float n
        let dxx = fn * sxx - sx * sx
        let dyy = fn * syy - sy * sy
        if n >= 2 && dxx > 0.0 && dyy > 0.0 then
            let dxy = fn * sxy - sx * sy
            ValueSome (dxy * dxy / (dxx * dyy))
        else ValueNone

    // ⚠⚠ ONE definition of each half of the arithmetic. Add, Remove and Roll all
    // route through these, so the three CANNOT drift apart term by term — which
    // is the whole risk, since parity rests on the exact operation ORDER rather
    // than on the algebra. Term-for-term and in the SAME ORDER as
    // OlsSlopeMa.Push, so the result is identical rather than merely equivalent.
    // `n` is deliberately left to the callers: Roll nets it out (-1 then +1).
    [<MethodImpl(MethodImplOptions.AggressiveInlining)>]
    member private this.AddPoint (b: 'T) =
        let x = addX
        let y = this.Project b
        addX <- addX + 1.0
        sx <- sx + x; sy <- sy + y
        sxx <- sxx + x * x; sxy <- sxy + x * y; syy <- syy + y * y

    [<MethodImpl(MethodImplOptions.AggressiveInlining)>]
    member private this.RemovePoint (b: 'T) =
        let ox = remX
        let oy = this.Project b
        remX <- remX + 1.0
        sx <- sx - ox; sy <- sy - oy
        sxx <- sxx - ox * ox; sxy <- sxy - ox * oy; syy <- syy - oy * oy

    interface IRoll<'T> with
        member _.WindowSize = windowSize
        member this.Add b    = this.AddPoint b; n <- n + 1
        member this.Remove b = this.RemovePoint b; n <- n - 1
        // ⚠ REMOVE BEFORE ADD. n nets out, so it is not touched.
        member this.Roll (a, b) = this.RemovePoint a; this.AddPoint b
        member _.Reset () =
            sx <- 0.0; sy <- 0.0; sxx <- 0.0; sxy <- 0.0; syy <- 0.0
            addX <- 0.0; remX <- 0.0; n <- 0

/// OlsRoll over a RAW FLOAT stream — the projection is identity.
///
/// ⭐ This is what lets a non-SecBar stream join the queue-sharing design. The
/// 30s-slot |log return| stream feeds TWO windows (40 -> volat_slope_20m,
/// 20 -> volat_slope_10m) where the 20 is a SUFFIX of the 40, so one
/// WindowRoller<float> holds the ring and both OLS objects read the element each
/// evicts. Reusing OlsRoll here rather than hand-rolling a second regression
/// keeps ONE parity story and inherits the mis-registration guard.
///
/// ⚠ It regresses against the ABSOLUTE push index, not position-within-window.
/// The slope is identical either way (translation of x does not move a slope);
/// the only question was float conditioning, since absolute x reaches ~780 in a
/// session and dxx = n*Sxx - (Sx)^2 becomes a difference of ~1e9 quantities.
/// MEASURED at window 40 over 800 pushes: dxx lands on exactly 213,200 (zero
/// error) and the worst absolute slope error against an O(n) recompute is
/// 8.8e-18. The concern does not bite at this scale.
[<Sealed>]
type FloatOls(windowSize: int) =
    inherit OlsRoll<float>(windowSize)
    override _.Project v = v

// =============================================================================
// TimeOlsSlopeMa / TimeOlsRoll — the rolling OLS slope against a TIMESTAMP
// =============================================================================
//
// ⭐ FlushFaderV2 V2-45 (user, 2026-11-08): the 20m price slope regressed on each
// bar's TIME instead of its push index, over the same last-N present bars. A fall
// that stretches over thin, silent seconds then reads as the slower fall it is
// (+0.010 PF−1 out of sample against the index slope, V2-45 `span 1`).
//
// The same five running sums as OlsSlopeMa — the closed form needs nothing else:
//   slope m = (n·Σxy − Σx·Σy) / (n·Σx² − (Σx)²)
// so it is ONLINE, amortized O(1) per push, exactly like the index form. The only
// difference: x is no longer derivable from a counter, so the Ma form stores it
// (a queue of (x, y)), and the IRoll form recomputes it from the evicted element
// (`ProjectX`), as it already recomputes y.
//
// ⚠ x SHOULD BE AN INTEGER COUNT (seconds since a session anchor). Then Σx and Σx²
// are EXACT in double (1,200 × 23,400² ≈ 6.6e11 ≪ 2^53), so the denominator carries
// no rounding at all and eviction subtracts exactly what was added. Only Σy, Σxy,
// Σy² round. UNITS: y-per-x-unit (per second for seconds).
//
// ⚠⚠ ARITHMETIC ORDER = OlsSlopeMa's, term for term (remove before add; sx, sy,
// sxx, sxy, syy in that order), so fed x = 0, 1, 2, … it reproduces OlsSlopeMa BIT
// FOR BIT (TimeOls_Test.fsx checks it), and the Ma and IRoll forms equal each
// other bit for bit. The Python reference (flushfaderv2_tslope.py) replays the
// same sequence of operations.
// Read `.State` BEFORE pushing the current point for a strictly-prior value.

/// The slope against a pushed x. A window of the last `windowSize` points.
[<Sealed>]
type TimeOlsSlopeMa(windowSize: int) =
    let q = Queue<struct (float * float)>(windowSize)
    let mutable sx  = 0.0
    let mutable sy  = 0.0
    let mutable sxx = 0.0
    let mutable sxy = 0.0
    let mutable syy = 0.0

    member _.Count = q.Count
    member _.WindowSize = windowSize

    /// OLS slope (y per x unit), or ValueNone with < 2 points or no x spread.
    member _.Slope : float voption =
        let n = float q.Count
        let dxx = n * sxx - sx * sx
        if q.Count >= 2 && dxx > 0.0 then ValueSome ((n * sxy - sx * sy) / dxx) else ValueNone

    member this.State = this.Slope

    /// R² ∈ [0,1], or ValueNone with < 2 points, no x spread or a flat window.
    member _.R2 : float voption =
        let n = float q.Count
        let dxx = n * sxx - sx * sx
        let dyy = n * syy - sy * sy
        if q.Count >= 2 && dxx > 0.0 && dyy > 0.0 then
            let dxy = n * sxy - sx * sy
            ValueSome (dxy * dxy / (dxx * dyy))
        else ValueNone

    /// Push the point (x, y), evicting the oldest when full (REMOVE BEFORE ADD).
    member _.Push (x: float, y: float) =
        if q.Count = windowSize then
            let struct (ox, oy) = q.Dequeue()
            sx <- sx - ox; sy <- sy - oy
            sxx <- sxx - ox * ox; sxy <- sxy - ox * oy; syy <- syy - oy * oy
        q.Enqueue (struct (x, y))
        sx <- sx + x; sy <- sy + y
        sxx <- sxx + x * x; sxy <- sxy + x * y; syy <- syy + y * y

    member _.Reset () =
        q.Clear()
        sx <- 0.0; sy <- 0.0; sxx <- 0.0; sxy <- 0.0; syy <- 0.0

/// The IRoll form of TimeOlsSlopeMa over a shared WindowRoller ring: x and y are
/// both PROJECTIONS of the element, so nothing is stored here. Same arithmetic,
/// same order (see OlsRoll for the ONE-definition rule of Add/Remove/Roll).
[<AbstractClass>]
type TimeOlsRoll<'T>(windowSize: int) =
    let mutable sx  = 0.0
    let mutable sy  = 0.0
    let mutable sxx = 0.0
    let mutable sxy = 0.0
    let mutable syy = 0.0
    let mutable n = 0

    /// The element's x (an integer count, see the header).
    abstract ProjectX : 'T -> float
    /// The element's y.
    abstract Project : 'T -> float

    member _.Count = n
    member _.WindowSize = windowSize

    member _.Slope : float voption =
        let fn = float n
        let dxx = fn * sxx - sx * sx
        if n >= 2 && dxx > 0.0 then ValueSome ((fn * sxy - sx * sy) / dxx) else ValueNone

    member this.State = this.Slope

    member _.R2 : float voption =
        let fn = float n
        let dxx = fn * sxx - sx * sx
        let dyy = fn * syy - sy * sy
        if n >= 2 && dxx > 0.0 && dyy > 0.0 then
            let dxy = fn * sxy - sx * sy
            ValueSome (dxy * dxy / (dxx * dyy))
        else ValueNone

    [<MethodImpl(MethodImplOptions.AggressiveInlining)>]
    member private this.AddPoint (b: 'T) =
        let x = this.ProjectX b
        let y = this.Project b
        sx <- sx + x; sy <- sy + y
        sxx <- sxx + x * x; sxy <- sxy + x * y; syy <- syy + y * y

    [<MethodImpl(MethodImplOptions.AggressiveInlining)>]
    member private this.RemovePoint (b: 'T) =
        let ox = this.ProjectX b
        let oy = this.Project b
        sx <- sx - ox; sy <- sy - oy
        sxx <- sxx - ox * ox; sxy <- sxy - ox * oy; syy <- syy - oy * oy

    interface IRoll<'T> with
        member _.WindowSize = windowSize
        member this.Add b    = this.AddPoint b; n <- n + 1
        member this.Remove b = this.RemovePoint b; n <- n - 1
        // ⚠ REMOVE BEFORE ADD. n nets out, so it is not touched.
        member this.Roll (a, b) = this.RemovePoint a; this.AddPoint b
        member _.Reset () =
            sx <- 0.0; sy <- 0.0; sxx <- 0.0; sxy <- 0.0; syy <- 0.0; n <- 0

// =============================================================================
// GridTimeOlsRoll — the OLS slope of ln(SLOT vwap) on the slot's time, over FIXED-GRID time slots of a bar window
// =============================================================================
//
// ⭐ FlushFaderV2 V2-47/V2-49 (user, 2026-11-08): the 20m price slope on 60s CANDLES — the window is the last N
// present bars (the engine's ring); its bars fall into fixed grid slots g = sec / slotSecs (sec = seconds since a
// session anchor, so 60s slots are the chart's minutes); each slot is ONE regression point, x = g × slotSecs,
// y = ln(Σ vwap·vol / Σ vol) of the window's bars in it. The newest slot is PARTIAL (up to the newest bar) and the
// oldest holds only the window's bars — both kept (V2-49: dropping them loses).
//
// ONLINE, O(1) per bar: a bar only ever changes the NEWEST slot (Add) or the OLDEST (Remove), so each changes at most
// one point: subtract the point's old contribution, update the slot, add the new one — or open / close the slot.
// The five running sums are OlsRoll's, in its order (sx, sy, sxx, sxy, syy; remove before add). A slot keeps the y
// it last added, so a point leaves the sums exactly as it entered. x = g × slotSecs is an integer: Σx, Σx² exact.
//
// ⚠⚠ THE OPERATION ORDER IS THE SPEC (the Python reference, flushfaderv2_pgrid.py, replays it bit for bit):
//   Add b:    g = sec b / slotSecs (integer division)
//             g = the newest slot's  -> RemovePoint(x, y_old); V += vol; DV += dv; n += 1; y = ln(DV / V); AddPoint(x, y)
//             else                   -> open a slot (V = vol, DV = dv, n = 1); y = ln(DV / V); AddPoint(x, y)
//   Remove b: the OLDEST slot        -> RemovePoint(x, y_old); n −= 1;
//             n = 0 -> close the slot; else V −= vol; DV −= dv; y = ln(DV / V); AddPoint(x, y)
// `Count` = the BARS in the window (the engine's full-window test); `Slope` needs >= 2 slots (y per second).
[<AbstractClass>]
type GridTimeOlsRoll<'T>(windowSize: int, slotSecs: int) =
    do if slotSecs <= 0 then invalidArg (nameof slotSecs) "slotSecs must be > 0"
    let cap = windowSize + 1                 // a slot per bar at worst, + the one a Roll opens before the Remove closes
    let sg : int[] = Array.zeroCreate cap    // the slot's grid index
    let sv : float[] = Array.zeroCreate cap  // Σ vol
    let sd : float[] = Array.zeroCreate cap  // Σ vwap·vol
    let sn : int[] = Array.zeroCreate cap    // bars in the slot
    let syv : float[] = Array.zeroCreate cap // the y the slot's point currently holds in the sums
    let mutable head = 0                     // the oldest slot's position
    let mutable slots = 0
    let mutable bars = 0
    let mutable sx  = 0.0
    let mutable sy  = 0.0
    let mutable sxx = 0.0
    let mutable sxy = 0.0
    let mutable syy = 0.0

    /// The bar's time: an INTEGER count of seconds since the session anchor (as a float).
    abstract SecOf : 'T -> float
    abstract VolOf : 'T -> float
    /// vwap × volume
    abstract DvOf  : 'T -> float

    member _.Count = bars
    member _.Slots = slots
    member _.WindowSize = windowSize
    member _.SlotSecs = slotSecs

    member _.Slope : float voption =
        let fn = float slots
        let dxx = fn * sxx - sx * sx
        if slots >= 2 && dxx > 0.0 then ValueSome ((fn * sxy - sx * sy) / dxx) else ValueNone

    member this.State = this.Slope

    [<MethodImpl(MethodImplOptions.AggressiveInlining)>]
    member private _.AddPoint (x: float, y: float) =
        sx <- sx + x; sy <- sy + y
        sxx <- sxx + x * x; sxy <- sxy + x * y; syy <- syy + y * y

    [<MethodImpl(MethodImplOptions.AggressiveInlining)>]
    member private _.RemovePoint (x: float, y: float) =
        sx <- sx - x; sy <- sy - y
        sxx <- sxx - x * x; sxy <- sxy - x * y; syy <- syy - y * y

    member private this.AddBar (b: 'T) =
        let g = int (this.SecOf b) / slotSecs
        let vol = this.VolOf b
        let dv = this.DvOf b
        let newest = (head + slots - 1) % cap
        if slots > 0 && sg.[newest] = g then
            let x = float (g * slotSecs)
            this.RemovePoint(x, syv.[newest])
            sv.[newest] <- sv.[newest] + vol; sd.[newest] <- sd.[newest] + dv; sn.[newest] <- sn.[newest] + 1
            let y = log (sd.[newest] / sv.[newest])
            syv.[newest] <- y
            this.AddPoint(x, y)
        else
            let p = (head + slots) % cap
            sg.[p] <- g; sv.[p] <- vol; sd.[p] <- dv; sn.[p] <- 1
            let y = log (sd.[p] / sv.[p])
            syv.[p] <- y
            slots <- slots + 1
            this.AddPoint(float (g * slotSecs), y)
        bars <- bars + 1

    member private this.RemoveBar (b: 'T) =
        let x = float (sg.[head] * slotSecs)
        this.RemovePoint(x, syv.[head])
        sn.[head] <- sn.[head] - 1
        if sn.[head] = 0 then
            head <- (head + 1) % cap
            slots <- slots - 1
        else
            sv.[head] <- sv.[head] - this.VolOf b; sd.[head] <- sd.[head] - this.DvOf b
            let y = log (sd.[head] / sv.[head])
            syv.[head] <- y
            this.AddPoint(x, y)
        bars <- bars - 1

    interface IRoll<'T> with
        member _.WindowSize = windowSize
        member this.Add b = this.AddBar b
        member this.Remove b = this.RemoveBar b
        // ⚠ REMOVE BEFORE ADD (the ring's order; the Python replay's)
        member this.Roll (a, b) = this.RemoveBar a; this.AddBar b
        member _.Reset () =
            head <- 0; slots <- 0; bars <- 0
            sx <- 0.0; sy <- 0.0; sxx <- 0.0; sxy <- 0.0; syy <- 0.0

/// ⭐ Exponentially weighted OLS slope of a raw float stream vs push index
/// (S43cg; user, 2026-08-29) — the EWMA counterpart of FloatOls: no hard
/// window, every observation weighted λ^age, so the read is established within
/// a few pushes instead of waiting for a full ring. Decayed moments with
/// t = AGE (0 = newest), advanced recursively per push (O(1)):
///   Stt ← λ(Stt + 2St + S0)   St ← λ(St + S0)   S0 ← λS0 + 1
///   Sty ← λ(Sty + Sy)         Sy ← λSy + y      Syy ← λSyy + y²
/// (order matters — each update uses the PRE-update values to its right).
/// Regressing y on x = −age: slope = (St·Sy − S0·Sty)/(S0·Stt − St²), so a
/// POSITIVE slope = y rising toward now — FloatOls's sign convention. State =
/// struct(slope, sign(slope)·√R²), ValueNone below 3 pushes or on a
/// degenerate denominator (mirrors FloatOls's "nan below 3 returns").
/// Oracle: EwmaOls_Test.fsx.
[<Sealed>]
type EwmaOlsMa(halfLife: float) =
    do if halfLife <= 0.0 then invalidArg (nameof halfLife) "halfLife must be > 0"
    let lam = 0.5 ** (1.0 / halfLife)
    let mutable s0 = 0.0
    let mutable st = 0.0
    let mutable stt = 0.0
    let mutable sy = 0.0
    let mutable sty = 0.0
    let mutable syy = 0.0
    let mutable n = 0
    member _.Push (y: float) =
        stt <- lam * (stt + 2.0 * st + s0)
        st <- lam * (st + s0)
        s0 <- lam * s0 + 1.0
        sty <- lam * (sty + sy)
        sy <- lam * sy + y
        syy <- lam * syy + y * y
        n <- n + 1
    /// struct(slope, signed r), or ValueNone while unestablished.
    member _.State =
        if n < 3 then ValueNone else
        let dxx = s0 * stt - st * st
        let dyy = s0 * syy - sy * sy
        if dxx <= 0.0 || dyy <= 0.0 then ValueNone else
        let dxy = st * sy - s0 * sty
        let slope = dxy / dxx
        let r2 = min 1.0 (dxy * dxy / (dxx * dyy))
        ValueSome (struct (slope, float (sign slope) * sqrt r2))
    /// Clear the moments (see RollingMa.Reset).
    member _.Reset () =
        s0 <- 0.0; st <- 0.0; stt <- 0.0
        sy <- 0.0; sty <- 0.0; syy <- 0.0
        n <- 0

// ===========================================================================
// ⭐ TREND-PERSISTENCE STATISTICS (user, 2026-08-24) — autocorrelation, the
// variance ratio, and sign persistence over a return stream. All O(1) per push.
//
// ⭐⭐ ONE CLASS PER STATISTIC, TWO WINDOW POLICIES. `windowSize <= 0` means
// ANCHORED (growing from the last Reset); `windowSize > 0` means ROLLING over
// the last `windowSize` returns. They share one implementation deliberately: the
// anchored and rolling variants MUST compute the same statistic, and two
// separate implementations are one edit away from silently disagreeing — which
// is precisely how a "rolling twin control" stops being a control.
//
// ⚠⚠ FEED THESE THE SLOT-RETURN STREAM, NOT 1s BAR RETURNS. Autocorrelation of
// 1-second vwap returns measures BID-ASK BOUNCE: it is strongly negative, and
// its magnitude is a function of spread/price — a liquidity feature wearing a
// trend costume. The 30-bar slot returns (the stream volat_20m and the eff
// ratios already consume) are the honest level; sub-30s is microstructure (the
// F7 vol-lock finding).
// ===========================================================================

/// ⭐ A FIXED-CAPACITY RING BUFFER (user, 2026-08-24). Five structures in this
/// file had each hand-rolled the same `array + pos + at + (pos+1) % cap` shape,
/// which is five chances to get the wrap arithmetic wrong — and one of them
/// already had (SignPersistMa windowed over PAIRS where its twins window over
/// RETURNS, caught only by the oracle test).
///
/// ⭐ THE COUNT IS MONOTONE, NOT WRAPPED, and that is what makes the indexing
/// trivial: with `count` running free, `count - 1 - back` is non-negative for any
/// legal `back`, so a single unadorned `%` suffices. The usual
/// `((x % n) + n) % n` dance exists only to repair a wrapped cursor going
/// negative; keep the cursor unwrapped and there is nothing to repair.
///
/// ⚠⚠ THE PRECONDITIONS ARE CHECKED, ALWAYS — not behind `Debug.Assert`. Every
/// run that matters here is Release, so a debug-only assert would be decorative
/// in exactly the runs where a wrap bug would do damage. The cost is two
/// comparisons on a path called at SLOT cadence (once per 30 bars, times the lag
/// count), which is not a hot path; `At` is the per-bar form and WindowRoller
/// owns that one.
///
/// ⭐ Reading past the live region is otherwise a SILENTLY WRONG ELEMENT, not a
/// crash — `(count - 1 - back) %% capacity` happily returns a stale slot. That is
/// the failure mode this file has already produced once (SignPersistMa windowing
/// over pairs where its twins window over returns), and it was caught only
/// because an oracle test happened to exist.
[<Sealed>]
type RingBuffer<'T>(capacity: int) =
    do if capacity < 1 then invalidArg (nameof capacity) "capacity must be >= 1"
    let buf : 'T[] = Array.zeroCreate capacity
    let mutable count = 0
    member _.Capacity = capacity
    /// Total pushed since the last Reset. Monotone — NOT clamped to Capacity.
    member _.Count = count
    /// How many elements are live: min(Count, Capacity).
    member _.Live = min count capacity
    member _.IsFull = count >= capacity
    /// The element pushed `back` steps ago; 0 = the newest.
    /// ⚠ Requires `0 <= back < Live`.
    member this.Item
        with get (back: int) =
            if back < 0 || back >= this.Live then
                invalidArg (nameof back)
                    (sprintf "RingBuffer.[%d] outside [0, %d): count=%d capacity=%d"
                             back this.Live count capacity)
            buf.[(count - 1 - back) % capacity]
    /// The element at ABSOLUTE logical position `i` (0 = the first ever pushed) —
    /// the form WindowRoller's eviction is naturally written in.
    /// ⚠ Requires `Count - Capacity <= i < Count` (i.e. still live).
    member _.At (i: int) =
        if i < 0 || i >= count || i < count - capacity then
            invalidArg (nameof i)
                (sprintf "RingBuffer.At %d outside [%d, %d): capacity=%d"
                         i (max 0 (count - capacity)) count capacity)
        buf.[i % capacity]
    /// The oldest live element.
    member this.Oldest = this.[this.Live - 1]
    member _.Push (x: 'T) =
        buf.[count % capacity] <- x
        count <- count + 1
    member _.Reset () =
        Array.fill buf 0 capacity Unchecked.defaultof<'T>
        count <- 0

/// ⭐ Sample autocorrelation at lags 1..maxLag.
///
/// ⚠⚠ MEAN-CENTERED, AND THAT IS NOT OPTIONAL. The uncentered form
/// `Σ r_t·r_{t−k} / Σ r_t²` is biased upward by the series' DRIFT, so on a
/// trending name it reads high even for i.i.d. returns — it would simply
/// rediscover the efficiency ratio under a new name. Centering is what makes
/// this a statement about PERSISTENCE rather than about DIRECTION, and therefore
/// the only version that can add anything to eff_open.
///
/// Convention: the standard ACF estimator — the numerator runs over the m−k
/// available pairs, the denominator over all m points. nan below k+3 points.
[<Sealed>]
type AutoCorrMa(windowSize: int, maxLag: int) =
    do if maxLag < 1 then invalidArg (nameof maxLag) "maxLag must be >= 1"
       if windowSize > 0 && windowSize <= maxLag then
           invalidArg (nameof windowSize) "a rolling window must be longer than maxLag"
    let anchored = windowSize <= 0
    /// Anchored only needs enough history to FORM the products; rolling needs the
    /// whole window so departing terms can be removed exactly.
    let cap = if anchored then maxLag + 1 else windowSize
    /// The first maxLag values ever pushed — the anchored window's left edge,
    /// which the ring is too short to hold.
    let firstVals = Array.zeroCreate<float> maxLag
    let ck = Array.zeroCreate<float> (maxLag + 1)
    let mutable n = 0
    let mutable s1 = 0.0
    let mutable s2 = 0.0
    /// The value pushed `back` steps ago (0 = most recent).
    let ring = RingBuffer<float> cap
    let at (back: int) = ring.[back]

    member _.Count = n
    member _.WindowSize = windowSize
    member _.MaxLag = maxLag
    /// Points currently inside the active window.
    member _.Span = if anchored then n else min n windowSize

    member _.Push (r: float) =
        // ⚠ EVICT FIRST, and read every departing term out of the ring BEFORE the
        // new value overwrites a slot.
        if not anchored && n >= windowSize then
            let oldest = at (windowSize - 1)
            s1 <- s1 - oldest
            s2 <- s2 - oldest * oldest
            for k in 1 .. maxLag do
                if windowSize - 1 - k >= 0 then
                    ck.[k] <- ck.[k] - at (windowSize - 1 - k) * oldest
        if n < maxLag then firstVals.[n] <- r
        for k in 1 .. maxLag do
            if n >= k then ck.[k] <- ck.[k] + r * at (k - 1)
        ring.Push r
        n <- n + 1
        s1 <- s1 + r
        s2 <- s2 + r * r

    /// Autocorrelation at lag k, or nan while cold / on a flat window.
    member this.Rho (k: int) : float =
        if k < 1 || k > maxLag then nan else
        let m = this.Span
        if m < k + 3 then nan else
        let fm = float m
        let den = s2 - s1 * s1 / fm
        if not (den > 0.0) then nan else
        let mean = s1 / fm
        let full = not anchored && n >= windowSize
        let mutable sumFirst = 0.0
        let mutable sumLast = 0.0
        for j in 0 .. k - 1 do
            sumLast  <- sumLast  + at j
            sumFirst <- sumFirst + (if full then at (m - 1 - j) else firstVals.[j])
        // Σ(r_t−μ)(r_{t−k}−μ) = Σ r_t r_{t−k} − μ(A_k + B_k) + (m−k)μ²
        let aK = s1 - sumFirst      // Σ r_t over the k+1..m tail
        let bK = s1 - sumLast       // Σ r_{t−k} over the same pairs = the 1..m−k head
        (ck.[k] - mean * (aK + bK) + float (m - k) * mean * mean) / den

    member _.Reset () =
        ring.Reset()
        Array.fill firstVals 0 maxLag 0.0
        Array.fill ck 0 (maxLag + 1) 0.0
        n <- 0; s1 <- 0.0; s2 <- 0.0

/// ⭐ The VARIANCE RATIO (Lo-MacKinlay shape): Var(q-period return) /
/// (q · Var(1-period return)) over OVERLAPPING q-sums.
///
///   VR > 1  → positively autocorrelated / TRENDING
///   VR = 1  → random walk
///   VR < 1  → mean-reverting
///
/// ⭐ WHY THIS AND NOT JUST ρ₁: the variance ratio aggregates lags 1..q−1 into a
/// single number with weights that fall off linearly, so it is far less noisy
/// than any single-lag autocorrelation on a short session sample. It is also the
/// standard test statistic for exactly the question being asked.
///
/// ⚠ This is the UNADJUSTED overlapping estimator, using each series' own sample
/// mean. Lo-MacKinlay's heteroskedasticity-robust correction is NOT applied —
/// this is a feature to BAND on, not a hypothesis test, and the correction is a
/// monotone rescaling that would not change any ordering. Do not quote it as a
/// significance test.
[<Sealed>]
type VarianceRatioMa(windowSize: int, q: int) =
    do if q < 2 then invalidArg (nameof q) "q must be >= 2"
       if windowSize > 0 && windowSize <= q then
           invalidArg (nameof windowSize) "a rolling window must be longer than q"
    let anchored = windowSize <= 0
    let cap = if anchored then q else windowSize
    let mutable n = 0
    let mutable s1 = 0.0        // Σ r      over the active window
    let mutable s2 = 0.0        // Σ r²
    let mutable t1 = 0.0        // Σ R      over the active window's overlapping q-sums
    let mutable t2 = 0.0        // Σ R²
    let mutable mq = 0          // how many q-sums are in it
    let ring = RingBuffer<float> cap
    let at (back: int) = ring.[back]

    member _.Count = n
    member _.WindowSize = windowSize
    member _.Q = q
    member _.Span = if anchored then n else min n windowSize

    member _.Push (r: float) =
        if not anchored && n >= windowSize then
            let oldest = at (windowSize - 1)
            s1 <- s1 - oldest
            s2 <- s2 - oldest * oldest
            // the q-sum that leaves is the one ENDING q−1 steps after the oldest
            if windowSize >= q then
                let mutable rOld = 0.0
                for j in 0 .. q - 1 do rOld <- rOld + at (windowSize - 1 - j)
                t1 <- t1 - rOld
                t2 <- t2 - rOld * rOld
                mq <- mq - 1
        ring.Push r
        n <- n + 1
        s1 <- s1 + r
        s2 <- s2 + r * r
        if n >= q then
            let mutable rNew = 0.0
            for j in 0 .. q - 1 do rNew <- rNew + at j
            t1 <- t1 + rNew
            t2 <- t2 + rNew * rNew
            mq <- mq + 1

    /// nan while cold or on a degenerate window.
    member this.Value : float =
        let m = this.Span
        if m < q + 3 || mq < 2 then nan else
        let var1 = (s2 - s1 * s1 / float m) / float (m - 1)
        let varq = (t2 - t1 * t1 / float mq) / float (mq - 1)
        if not (var1 > 0.0) then nan else varq / (float q * var1)

    member _.Reset () =
        ring.Reset()
        n <- 0; s1 <- 0.0; s2 <- 0.0; t1 <- 0.0; t2 <- 0.0; mq <- 0

/// ⭐ SIGN PERSISTENCE: the fraction of consecutive return pairs that share a
/// sign — the crudest and most robust trend statistic there is, with no scale and
/// no distributional assumption.
///
/// ⚠ TIES ARE EXCLUDED FROM BOTH SIDES. A pair counts only when `r_{t−1}·r_t ≠ 0`;
/// a zero slot return is neither agreement nor disagreement. Scoring ties as
/// disagreement is the same mistake as scoring a flat trade as a loss, and the
/// tie rate is not constant across tape density (measured 0.30% dense vs 2.42%
/// sparse), so it would smuggle a liquidity gradient into a trend feature.
[<Sealed>]
type SignPersistMa(windowSize: int) =
    let anchored = windowSize <= 0
    /// ⚠ `windowSize` counts RETURNS, matching AutoCorrMa and VarianceRatioMa —
    /// so the pair window is one SHORTER, because W returns form W−1 pairs.
    /// Windowing over pairs instead silently makes this class's "last 40" a
    /// different 40 from its twins', which is exactly the drift a shared window
    /// convention exists to prevent (caught by the oracle test at 2.3e-2).
    let capPairs = if anchored then 1 else max 1 (windowSize - 1)
    /// Per-pair outcome ring: +1 concordant, -1 discordant, 0 tie.
    let outcomes = RingBuffer<sbyte> capPairs
    let mutable pairs = 0        // pairs formed since Reset
    let mutable nCon = 0
    let mutable nDis = 0
    let mutable prev = nan
    let mutable run = 0          // signed: +k an up-run of k, −k a down-run

    member _.Pairs = pairs
    member _.WindowSize = windowSize
    /// Current same-sign run length, SIGNED. 0 = no run (first return, or a tie).
    member _.Run = run

    member _.Push (r: float) =
        if not (Double.IsNaN prev) then
            let o = if prev * r > 0.0 then 1y elif prev * r < 0.0 then -1y else 0y
            if not anchored && pairs >= capPairs then
                match outcomes.Oldest with
                | 1y -> nCon <- nCon - 1
                | -1y -> nDis <- nDis - 1
                | _ -> ()
            outcomes.Push o
            pairs <- pairs + 1
            match o with
            | 1y -> nCon <- nCon + 1
            | -1y -> nDis <- nDis + 1
            | _ -> ()
            // the run tracks the RAW stream, not the window — it is a "right now"
            // reading and has no meaningful windowed form
            if o = 1y then run <- run + (if r > 0.0 then 1 else -1)
            elif o = -1y then run <- (if r > 0.0 then 1 else -1)
            else run <- 0
        elif r > 0.0 then run <- 1
        elif r < 0.0 then run <- -1
        prev <- r

    /// P(next return shares the previous one's sign), ties excluded. nan below 4 pairs.
    member _.Value : float =
        let d = nCon + nDis
        if d < 4 then nan else float nCon / float d

    member _.Reset () =
        outcomes.Reset()
        pairs <- 0; nCon <- 0; nDis <- 0; prev <- nan; run <- 0

// ===========================================================================
// ⭐⭐ EWMA FORMS OF THE TREND STATISTICS (user, 2026-08-24)
//
// The windowed versions have a warm-up cliff: eff_20m needs a FULL 40-slot
// window and is still ~89% null 29 minutes into the session, because slots count
// PRESENT bars and a typical name yields ~1 slot per minute, not 2. The EWMA
// forms have no window to fill — they are live from the first few returns and
// their effective span grows smoothly toward the half-life instead of switching
// on at a boundary.
//
// ⭐ ALL THREE CONSUME THE SIGNED SLOT-RETURN STREAM, exactly like their windowed
// twins, so a twin pair differs ONLY in its weighting. That is what makes the
// pair a control rather than two unrelated numbers.
// ===========================================================================

/// ⭐ Kaufman efficiency as an EWMA: EWMA(r) / EWMA(|r|).
///
/// ⭐⭐ THE KEY IDENTITY (user, 2026-08-24): the windowed numerator
/// `ln(V_t / V_{t−n})` is EXACTLY `Σ r_k` over the same span, because the log
/// returns telescope. Written as a sum it becomes EWMA-able; written as a
/// two-endpoint difference it cannot be. Same statistic, one representation
/// admits exponential weighting and the other does not.
///
/// ⭐ AND THE BIAS CORRECTION CANCELS. EmaHlMa reads `num/den`; here both halves
/// carry the SAME `den`, so the ratio is `num_r / num_abs` and is exactly
/// unbiased from the first push — no warm-up term at all. This is the one
/// construction where the correction costs nothing and buys everything, so the
/// denominator is not even accumulated.
///
/// Bounded to [−1,1] by the triangle inequality (the weights are positive).
/// nan below `minCount` pushes or on a zero path.
[<Sealed>]
type EwmaEffMa(halfLife: float, minCount: int) =
    let alpha = 1.0 - 0.5 ** (1.0 / halfLife)
    let mutable numR = 0.0      // Σ decayed α·r
    let mutable numA = 0.0      // Σ decayed α·|r|
    let mutable n = 0
    new(halfLife) = EwmaEffMa(halfLife, 3)
    member _.Count = n
    member _.HalfLife = halfLife
    member _.Push (r: float) =
        numR <- (1.0 - alpha) * numR + alpha * r
        numA <- (1.0 - alpha) * numA + alpha * abs r
        n <- n + 1
    member _.Value = if n < minCount || not (numA > 0.0) then nan else numR / numA
    member _.Reset () = numR <- 0.0; numA <- 0.0; n <- 0

/// ⭐ The variance ratio as an EWMA: Var_ewma(q-sum) / (q · Var_ewma(1-step)).
///
/// ⚠ UNLIKE EwmaEffMa THE BIAS CORRECTION DOES NOT CANCEL HERE — a variance is
/// `E[x²] − E[x]²`, so the normalising denominator enters the two terms
/// differently. Both moments therefore go through a full bias-corrected EmaHlMa
/// rather than a bare decayed sum.
///
/// ⚠ Two honest caveats, neither fatal for a feature you BAND on:
///   1. no Bessel correction, so each variance is biased low; at a shared
///      half-life the numerator and denominator biases largely cancel in the
///      ratio.
///   2. the q-sum stream starts q−1 pushes after the 1-step stream, so very
///      early the two moments rest on slightly different supports.
/// Condition on `.Count`. Do not quote it as a significance test.
[<Sealed>]
type EwmaVarRatioMa(halfLife: float, q: int, minCount: int) =
    do if q < 2 then invalidArg (nameof q) "q must be >= 2"
    let e1 = EmaHlMa halfLife       // E[r]
    let e2 = EmaHlMa halfLife       // E[r²]
    let f1 = EmaHlMa halfLife       // E[R]
    let f2 = EmaHlMa halfLife       // E[R²]
    let ring = RingBuffer<float> q
    let mutable n = 0
    new(halfLife, q) = EwmaVarRatioMa(halfLife, q, q + 3)
    member _.Count = n
    member _.Q = q
    member _.Push (r: float) =
        ring.Push r
        n <- n + 1
        e1.Push r
        e2.Push (r * r)
        if n >= q then
            let mutable s = 0.0
            for j in 0 .. q - 1 do s <- s + ring.[j]   // the whole ring IS the last q returns
            f1.Push s
            f2.Push (s * s)
    member _.Value =
        if n < minCount then nan else
        match e1.State, e2.State, f1.State, f2.State with
        | ValueSome m1, ValueSome m2, ValueSome n1, ValueSome n2 ->
            let var1 = m2 - m1 * m1
            let varq = n2 - n1 * n1
            if not (var1 > 0.0) then nan else varq / (float q * var1)
        | _ -> nan
    member _.Reset () =
        e1.Reset(); e2.Reset(); f1.Reset(); f2.Reset()
        ring.Reset(); n <- 0

/// ⭐ Autocorrelation as an EWMA:
///     ρ_k = ( E[r_t·r_{t−k}] − E_A[r_t]·E_B[r_{t−k}] ) / ( E[r²] − μ² )
///
/// ⚠ MEAN-CENTERED for the same reason the windowed version is — the uncentered
/// form is biased upward by drift and would rediscover the efficiency ratio.
///
/// ⚠⚠ THE TWO MEANS IN THE NUMERATOR ARE TRACKED SEPARATELY, on exactly the
/// product's own support. Collapsing them to μ² assumes the mean is the same at
/// t and at t−k — true under stationarity, and FALSE for a stock whose drift is
/// changing, which is the only kind this system trades. Measured at hl = 40:
///
///     stationary mean          shortcut vs paired   2e-4 .. 6e-4   (free)
///     drift ramping 0 -> 5%%    +0.180 vs +0.098     8e-2           (~2x)
///
/// The shortcut inflates ρ on a ramping drift — the same drift-leak that
/// centering exists to prevent, reintroduced through the back door. E_A and E_B
/// are pushed at the same instant as the product, so all three share one support
/// exactly. The DENOMINATOR keeps the full-stream variance, matching AutoCorrMa's
/// convention (numerator over the m−k pairs, denominator over all m).
[<Sealed>]
type EwmaAutoCorrMa(halfLife: float, maxLag: int, minCount: int) =
    do if maxLag < 1 then invalidArg (nameof maxLag) "maxLag must be >= 1"
    let e1 = EmaHlMa halfLife
    let e2 = EmaHlMa halfLife
    let ck = Array.init (maxLag + 1) (fun _ -> EmaHlMa halfLife)
    let mA = Array.init (maxLag + 1) (fun _ -> EmaHlMa halfLife)   // E_A[r_t]
    let mB = Array.init (maxLag + 1) (fun _ -> EmaHlMa halfLife)   // E_B[r_{t−k}]
    let ring = RingBuffer<float> (maxLag + 1)
    let mutable n = 0
    let at (back: int) = ring.[back]
    new(halfLife, maxLag) = EwmaAutoCorrMa(halfLife, maxLag, maxLag + 4)
    member _.Count = n
    member _.MaxLag = maxLag
    member _.Push (r: float) =
        for k in 1 .. maxLag do
            if n >= k then
                let lagged = at (k - 1)
                ck.[k].Push (r * lagged)
                mA.[k].Push r
                mB.[k].Push lagged
        ring.Push r
        n <- n + 1
        e1.Push r
        e2.Push (r * r)
    member _.Rho (k: int) =
        if k < 1 || k > maxLag || n < minCount then nan else
        match e1.State, e2.State, ck.[k].State, mA.[k].State, mB.[k].State with
        | ValueSome m1, ValueSome m2, ValueSome c, ValueSome a, ValueSome b ->
            let den = m2 - m1 * m1
            if not (den > 0.0) then nan else (c - a * b) / den
        | _ -> nan
    member _.Reset () =
        e1.Reset(); e2.Reset()
        for e in ck do e.Reset()
        for e in mA do e.Reset()
        for e in mB do e.Reset()
        ring.Reset(); n <- 0

// ===========================================================================
// ⭐ SHARED 1s-ENGINE PRIMITIVES (factored 2026-08-29; user) — these classes
// were copy-pasted between the FlushFader and SpikeFader Intraday.fs files
// (byte-identical apart from the leg counter's low/high naming). ⚠ SurgeRider/
// SurgeRiderV2/PlungeRider/DipRiderV6/MaxRiderV1/LongHiker and the live
// Scanner still carry LOCAL copies that SHADOW these — migrate them
// deliberately (the Scanner only together with a zero-diff parity rerun).
// ===========================================================================

/// ⭐ S40y (user): growing-window OLS of ln(vwap) vs present-bar index since an
/// ANCHOR event (the leg's last 20m-high / the leg's first low) — the leg-shaped
/// twins of the fixed-window ols_300/600/1200. O(1) push; Reset at the anchor;
/// nan until 3 points.
[<Sealed>]
type AnchoredOls() =
    let mutable n = 0.0
    let mutable sx = 0.0
    let mutable sy = 0.0
    let mutable sxy = 0.0
    let mutable sxx = 0.0
    let mutable syy = 0.0
    member _.Count = int n
    member _.Push (y: float) =
        let x = n
        n <- n + 1.0
        sx <- sx + x
        sy <- sy + y
        sxy <- sxy + x * y
        sxx <- sxx + x * x
        syy <- syy + y * y
    /// ln per present bar (×6e5 ≈ bp/min in SQL, same convention as ols_slope_*).
    member _.Slope =
        if n < 3.0 then nan
        else
            let d = n * sxx - sx * sx
            if d <= 0.0 then nan else (n * sxy - sx * sy) / d
    /// Pearson r (signed; < 0 on a decline).
    member _.R =
        if n < 3.0 then nan
        else
            let dx = n * sxx - sx * sx
            let dy = n * syy - sy * sy
            if dx <= 0.0 || dy <= 0.0 then nan
            else (n * sxy - sx * sy) / sqrt (dx * dy)
    member _.Reset () =
        n <- 0.0; sx <- 0.0; sy <- 0.0; sxy <- 0.0; sxx <- 0.0; syy <- 0.0

/// ⭐ S40z (user): anchored Kaufman efficiency on 30-PRESENT-BAR SLOT vwaps —
/// the SAME stream convention as eff_20m/10m. Sub-30s returns are
/// MICROSTRUCTURE NOISE (the F7 vol-lock finding) — a bar-level path sum
/// would be dominated by it. Slots are built INTERNALLY from the anchor, boundaries
/// aligned to the anchor (not the global slot clock): net ln(V_last/V_first)
/// over Σ|ln slot r| across all COMPLETED slots since the anchor. Signed; nan
/// below 3 completed slots or on a zero path.
[<Sealed>]
type AnchoredEff(slotBars: int) =
    let mutable slotDv = 0.0
    let mutable slotVol = 0.0
    let mutable slotN = 0
    let mutable slots = 0
    let mutable firstV = nan
    let mutable prevV = nan
    let mutable sumAbs = 0.0
    // ⭐ S43am (user): the eff_9ema twin of this anchored segment. Shares the
    // SAME anchor-aligned slots as .Eff by construction, so the two describe
    // exactly the same path — only the numerator differs (trend-signed sum of
    // every slot return, vs the two-endpoint displacement). The 9-slot EMA is
    // built from the anchored slots too, so it seeds at the anchor.
    let ema9 = EmaMa 9
    let mutable sumSgn = 0.0
    // ⭐ S43ao (user): volume-weighted log-price MOMENTS since the anchor, so the
    // segment carries its own z-score. Accumulated PER PRESENT BAR (not per slot),
    // matching the convention of the fixed-window z's (dlv_1200 / dlv2_1200 are
    // SumMa over present bars) so z_since_* is directly comparable to z_20m.
    let mutable sumV = 0.0
    let mutable sumVL = 0.0
    let mutable sumVL2 = 0.0
    /// Completed slots since the anchor.
    member _.Slots = slots
    member _.Push (vwap: float, volume: float) =
        if vwap > 0.0 && volume > 0.0 then
            let lp = log vwap
            sumV <- sumV + volume
            sumVL <- sumVL + volume * lp
            sumVL2 <- sumVL2 + volume * lp * lp
        slotDv <- slotDv + vwap * volume
        slotVol <- slotVol + volume
        slotN <- slotN + 1
        if slotN = slotBars then
            let v = if slotVol > 0.0 then slotDv / slotVol else vwap
            if slots = 0 then firstV <- v
            elif prevV > 0.0 && v > 0.0 then
                let r = log (v / prevV)
                sumAbs <- sumAbs + abs r
                // S43am: ema9 has absorbed prevV but NOT v (pushed below), so the
                // sign is strictly-prior. Cold convention: the seed makes the
                // segment's FIRST return read s = -1 (prevV > prevV is false).
                let s = match ema9.State with ValueSome e when prevV > e -> 1.0 | _ -> -1.0
                sumSgn <- sumSgn + s * r
            ema9.Push v
            prevV <- v
            slots <- slots + 1
            slotDv <- 0.0
            slotVol <- 0.0
            slotN <- 0
    member _.Eff =
        if slots < 3 || sumAbs <= 0.0 || not (firstV > 0.0) || not (prevV > 0.0) then nan
        else log (prevV / firstV) / sumAbs
    /// ⭐ S43am: the trend-signed efficiency over the same anchored segment.
    /// ⚠ NOT SPAN-FREE — measured corr(eff9_since_{high,low}, slots) = -0.589, median
    /// drifting 0.771 (10-20 slots) -> 0.139 (>= 80). Being a weighted mean of
    /// +/-1 bounds it to [-1,1] but does NOT make it comparable across lengths:
    /// a longer segment gives price more chances to cross its own 9-slot EMA, so
    /// the signed terms cancel more. Same magnitude of drift as Kaufman's .Eff
    /// (-0.771 -> -0.255) by a different mechanism. CONDITION ON .Slots — the
    /// S43aj/ak lesson holds here too.
    member _.Eff9Ema =
        if slots < 3 || sumAbs <= 0.0 then nan else sumSgn / sumAbs
    /// ⭐ S43ao: volume-weighted z of `px` against the anchored segment's own
    /// log-price distribution. Same form as z_20m but over a VARIABLE-LENGTH
    /// window anchored at the leg extreme, so ⚠ RECORD AND CONTROL THE SPAN
    /// (.Slots) — every anchored ratio so far has drifted with it.
    /// The current bar is already folded in when this is read at the signal bar,
    /// exactly as the fixed-window z's include it.
    member _.Z (px: float) =
        if sumV <= 0.0 || not (px > 0.0) then nan
        else
            let mean = sumVL / sumV
            let var = sumVL2 / sumV - mean * mean
            if var <= 0.0 then nan else (log px - mean) / sqrt var
    member _.Reset () =
        slotDv <- 0.0
        slotVol <- 0.0
        slotN <- 0
        slots <- 0
        firstV <- nan
        prevV <- nan
        sumAbs <- 0.0
        ema9.Reset ()
        sumSgn <- 0.0
        sumV <- 0.0
        sumVL <- 0.0
        sumVL2 <- 0.0

/// Missing-second counter over a trailing WALL-CLOCK window (user, 2026-07-23):
/// how many of the last `windowSecs` seconds (inclusive of the current bar's)
/// had NO present bar. The engine's windows are present-bar-count (D1); this is
/// the feature that records what that convention skips. `Push` the bar's etSec,
/// then read `.Gaps`. Session-start clamp: before the window fills with session
/// seconds, the denominator is the elapsed session span, so the first RTH bars
/// don't read as one giant gap.
[<Sealed>]
type GapCounter(windowSecs: int, sessionStartSec: int) =
    let q = System.Collections.Generic.Queue<int>()
    let mutable lastSec = -1
    member _.Push (sec: int) =
        q.Enqueue sec
        while q.Peek() <= sec - windowSecs do
            q.Dequeue() |> ignore
        lastSec <- sec
    /// Missing seconds in the trailing window as of the last Push.
    member _.Gaps =
        if lastSec < 0 then 0
        else
            let span = min windowSecs (lastSec - sessionStartSec + 1)
            max 0 (span - q.Count)
    member _.Reset () =
        q.Clear()
        lastSec <- -1

/// Bars-since-last-channel-breach, one per channel per side. -1 = this
/// channel's extreme has not been breached this session; 0 = the CURRENT bar
/// breached it; N = N present bars ago. Step FIRST each bar, then OnBreach if
/// the bar broke the channel extreme, so the breach bar itself reads 0.
///
/// ⭐ 2026-09-03 (user): the counter also STAMPS the breach — the price the
/// channel extreme sat at when it was broken, and that bar's ET second. A
/// bars-since count says HOW STALE the reset is but nothing about HOW FAR the
/// tape has travelled since; with the stamp the reader gets both the MAGNITUDE
/// since the reset (`log(px / BreachPx)`) and its RATE (magnitude / elapsed),
/// which is the distance-over-time the raw counters cannot express.
/// `OnBreach()` with no stamp is still valid — the legacy call sites keep the
/// count-only behaviour and read `BreachPx = nan`.
[<Sealed>]
type BreachCounter() =
    let mutable bars = -1
    let mutable px = nan
    let mutable sec = -1
    member _.BarsSinceBreach = bars
    /// Price of the channel extreme that was breached, as of the LAST breach.
    /// nan = never breached this session (or breached without a stamp).
    member _.BreachPx = px
    /// ET second of the last breach. -1 = never breached this session.
    member _.BreachSec = sec
    /// Seconds elapsed since the last breach, given the current bar's ET
    /// second. -1 = never breached (mirrors BarsSinceBreach's convention).
    member _.SecsSinceBreach (etSec: int) = if sec < 0 then -1 else etSec - sec
    member _.Step () = if bars >= 0 then bars <- bars + 1
    member _.OnBreach () = bars <- 0
    /// Mark a breach AND stamp it with the breached extreme's price and the
    /// breaching bar's ET second.
    member _.OnBreachAt (breachedPx: float, etSec: int) =
        bars <- 0
        px <- breachedPx
        sec <- etSec
    member _.Reset () =
        bars <- -1
        px <- nan
        sec <- -1

/// ⭐ The leg reset machine (DipRiderV6 lineage; factored 2026-08-29 from the
/// twin NewLowCounters/NewHighCounters copies in FlushFader/SpikeFader —
/// identical mechanics, opposite direction words). Armed by the leg's FIRST
/// channel event (new LOW in a long flush engine, new HIGH in a short spike
/// engine); disarmed (Reset) by a breach of the opposite channel extreme. The
/// two counters separate HOW DEEP INTO THE SEQUENCE a trade is from HOW STALE
/// the leg is:
///   `EventsSinceFirst = 0` -> the leg's FIRST event.
///   `EventsSinceFirst = 3` -> the 4th consecutive event (averaged in 3x).
///   `BarsSinceFirst`       -> the leg's age in present bars.
[<Sealed>]
type LegCounters() =
    let mutable bars = -1
    let mutable events = -1
    // ⭐ S43be (user 2026-08-08): the leg's first-low WALL-CLOCK second. `bars`
    // counts PRESENT bars, so on a sparse tape 390 bars spans ~17 min where on
    // a dense one it spans ~7.6 — the same threshold is a different feature per
    // era. This lets the same leg age be expressed in SECONDS, which is
    // era-invariant. -1 = disarmed.
    let mutable firstEventSec = -1
    // ⭐ 2026-09-03 (user): the leg's FIRST-event PRICE. The magnitude of a leg
    // must be measured from where the leg STARTED, not from its latest event:
    // a breach counter restamps on every new extreme, so "travel since the
    // stamp" collapses to ~0 by construction on the breakout side (the bar
    // that sets a new high has by definition barely cleared it). Anchoring on
    // the first event instead makes the magnitude the leg's WHOLE run.
    let mutable firstEventPx = nan
    /// Bars since the FIRST event of this leg. -1 = disarmed (no leg open).
    member _.BarsSinceFirst = bars
    /// ET second of this leg's FIRST event. -1 = disarmed.
    member _.FirstEventSec = firstEventSec
    /// Price at this leg's FIRST event. nan = disarmed, or armed without a price.
    member _.FirstEventPx = firstEventPx
    /// Seconds elapsed since the leg's first event, given the current bar's ET
    /// second. -1 = disarmed (mirrors BarsSinceFirst's convention).
    member _.SecsSinceFirst (etSec: int) = if firstEventSec < 0 then -1 else etSec - firstEventSec
    /// Further events since the first of this leg. -1 = disarmed; 0 = this IS the
    /// first; N = the (N+1)th event.
    member _.EventsSinceFirst = events
    /// Is a leg currently open?
    member _.Armed = bars >= 0
    /// A channel event fired: arm the leg (idempotent), or count another event.
    /// `etSec` stamps the leg's first event so its age can be read in seconds.
    member _.OnEvent (etSec: int) =
        if bars < 0 then
            bars <- 0
            events <- 0
            firstEventSec <- etSec
        else
            events <- events + 1
    /// A channel event fired, stamped with the event bar's PRICE as well as its
    /// second. Only the FIRST event of a leg sets the stamp — later events in
    /// the same leg advance the count and leave the anchor where it is, which
    /// is the whole point (see firstEventPx).
    member t.OnEventAt (etSec: int, px: float) =
        let wasDisarmed = bars < 0
        t.OnEvent etSec
        if wasDisarmed then firstEventPx <- px
    /// log(px / FirstEventPx) — the leg's travel since its first event.
    /// nan while disarmed or unstamped.
    member _.MagSinceFirst (px: float) =
        if Double.IsNaN firstEventPx || firstEventPx <= 0.0 || px <= 0.0 then nan
        else log (px / firstEventPx)
    /// The same magnitude PER MINUTE since the leg's first event. nan when
    /// disarmed, unstamped, or zero elapsed time (a rate over no time is not
    /// a number).
    member t.RateSinceFirst (px: float, etSec: int) =
        let m = t.MagSinceFirst px
        let dt = t.SecsSinceFirst etSec
        if Double.IsNaN m || dt <= 0 then nan else m / (float dt / 60.0)
    /// Advance one bar. No-op while disarmed.
    member _.Step () = if bars >= 0 then bars <- bars + 1
    /// The opposite channel extreme was breached: the leg is over — disarm.
    member _.Reset () =
        bars <- -1
        events <- -1
        firstEventSec <- -1
        firstEventPx <- nan

/// ⭐ SLOT VARIANCE RATIO — the LongHiker CONSOLIDATION feature (user, 2026-09-07).
/// The pushed stream (ln price per present bar) is cut into equal `slotLen`-push
/// slots; per completed slot the population moments (n, Σx, Σx²) go into a ring.
///
///     ratio(k, lag) = mean within-slot variance / whole-window variance
///                     over the k completed slots ending `lag` slots ago
///
/// Law of total variance on EQUAL slots: total = mean(within) + var(slot means),
/// so the ratio is EXACTLY in [0, 1]: 1 = pure noise around one level (a coil,
/// the slot means never move), 0 = every move is between slots (a trend).
/// ⚠ A random walk reads ≈ 1.6/k (mean of the ratio; 1/k is the ratio of the
/// means — SlotVarRatio_Test.fsx §3) — the reference is WINDOW-DEPENDENT, so a 3m
/// and a 20m reading are not on one scale. `sqrt` of the ratio is the same
/// feature (monotone) with the low end spread out — take it in SQL.
/// Origin-shifted by the first pushed value (see EwmaVarMa: the moments are
/// O(0.01) instead of O(5) so the s2/n − m² cancellation is harmless).
type SlotVarRatioMa(slotLen: int, maxSlots: int) =
    do if slotLen < 2 then invalidArg (nameof slotLen) "slotLen must be >= 2"
       if maxSlots < 1 then invalidArg (nameof maxSlots) "maxSlots must be >= 1"
    let ring = RingBuffer<struct (float * float * float)> maxSlots   // (n, Σy, Σy²) newest first
    let mutable x0 = nan
    let mutable pn = 0
    let mutable p1 = 0.0
    let mutable p2 = 0.0
    /// Completed slots pushed into the ring (monotone, not clamped).
    member _.SlotCount = ring.Count
    member _.SlotLen = slotLen
    member _.Push (x: float) =
        if Double.IsNaN x0 then x0 <- x
        let y = x - x0
        pn <- pn + 1
        p1 <- p1 + y
        p2 <- p2 + y * y
        if pn = slotLen then
            ring.Push (struct (float pn, p1, p2))
            pn <- 0; p1 <- 0.0; p2 <- 0.0
    /// The ratio over the `k` completed slots ending `lag` completed slots ago
    /// (lag 0 = the newest completed slot is the last one in the window).
    /// ValueNone until k + lag slots have completed or when the window has no
    /// spread at all (a constant tape).
    member _.Ratio (k: int, lag: int) : float voption =
        if k < 1 || lag < 0 || k + lag > ring.Live then ValueNone
        else
            let mutable sn = 0.0
            let mutable s1 = 0.0
            let mutable s2 = 0.0
            let mutable w = 0.0            // Σ n_i · var_i
            for b in lag .. lag + k - 1 do
                let struct (n, a1, a2) = ring.[b]
                let m = a1 / n
                w <- w + max 0.0 (a2 - n * m * m)
                sn <- sn + n; s1 <- s1 + a1; s2 <- s2 + a2
            let mt = s1 / sn
            let tot = s2 / sn - mt * mt
            if tot <= 0.0 then ValueNone
            else ValueSome (min 1.0 (max 0.0 ((w / sn) / tot)))
    member _.Reset () =
        ring.Reset ()
        x0 <- nan
        pn <- 0; p1 <- 0.0; p2 <- 0.0
