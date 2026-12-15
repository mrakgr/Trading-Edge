/// SHARES OUTSTANDING (2026-12-15): every listed stock's share count as known on a day, for the daily backfill.
///
/// The live news systems size a contract against the company (research docs/news_results.md §41g: a stated deal under 3 %
/// of the market cap is no trade; market cap = the shares outstanding the day before × P0). Fetching the count when the
/// release lands puts a REST call on the latency-critical path (user 2026-12-15: "It wouldn't be bad to fetch this data
/// during the daily backfill instead of in the heat of the moment"), so `backfill-daily` asks for the whole universe once a
/// day: Massive's point-in-time ticker details, `/v3/reference/tickers/{T}?date=D` — share_class_shares_outstanding, else
/// weighted_shares_outstanding (research scripts/news/pr_dilution.py `shares_out`). The paged ticker list does not carry
/// the count, so it is one request a ticker: ~134 a second at 64 in flight (measured 2026-12-15), ~1 min for ~7k stocks.
module TradingEdge.SharesOutstanding

open System
open System.Globalization
open System.Net
open System.Net.Http
open System.Text.Json
open System.Threading
open System.Threading.Channels
open System.Threading.Tasks
open FSharp.Control

let private baseUrl = "https://api.polygon.io/v3/reference/tickers"
let private iso (d: DateOnly) = d.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture)

/// one ticker's answer: the count (NaN = Massive has none), or the error after the retries
type Answer =
    | Shares of float
    | Failed of string

/// the count of `ticker` on `asOf`: 429s and transient failures retried (0.5, 1, 1.5, 2 s); a 404 = no listing = NaN
let private one (http: HttpClient) (apiKey: string) (asOf: DateOnly) (ct: CancellationToken) (ticker: string) : Task<Answer> =
    task {
        let url = $"{baseUrl}/{Uri.EscapeDataString ticker}?date={iso asOf}&apiKey={apiKey}"
        let mutable answer = None
        let mutable attempt = 0
        while answer.IsNone do
            attempt <- attempt + 1
            let! r =
                task {
                    try
                        use! resp = http.GetAsync(url, ct)
                        if resp.StatusCode = HttpStatusCode.NotFound then return Ok nan
                        elif not resp.IsSuccessStatusCode then return Error (sprintf "HTTP %d" (int resp.StatusCode))
                        else
                            let! s = resp.Content.ReadAsStringAsync(ct)
                            use doc = JsonDocument.Parse s
                            let num (r: JsonElement) (name: string) =
                                match r.TryGetProperty name with
                                | true, v when v.ValueKind = JsonValueKind.Number && v.GetDouble() > 0.0 -> v.GetDouble()
                                | _ -> nan
                            match doc.RootElement.TryGetProperty "results" with
                            | true, r when r.ValueKind = JsonValueKind.Object ->
                                let sc = num r "share_class_shares_outstanding"
                                return Ok (if Double.IsFinite sc then sc else num r "weighted_shares_outstanding")
                            | _ -> return Ok nan
                    with
                    | :? OperationCanceledException when ct.IsCancellationRequested -> return raise (OperationCanceledException ct)
                    | ex -> return Error ex.Message      // the message never carries the URL (the key is in its query)
                }
            match r with
            | Ok v -> answer <- Some (Shares v)
            | Error e when attempt >= 5 -> answer <- Some (Failed e)
            | Error _ -> do! Task.Delay(500 * attempt, ct)
        return answer.Value
    }

/// every ticker's count on `asOf`, `inFlight` at a time (a channel of tickers, `inFlight` workers): (ticker, answer)
let fetchAll (http: HttpClient) (apiKey: string) (asOf: DateOnly) (inFlight: int) (tickers: string[]) (ct: CancellationToken)
    : Task<(string * Answer)[]> =
    task {
        let queue = Channel.CreateUnbounded<string>()
        for t in tickers do queue.Writer.TryWrite t |> ignore
        queue.Writer.Complete()
        let results = Channel.CreateUnbounded<string * Answer>()
        let worker () =
            task {
                for t in queue.Reader.ReadAllAsync(ct) do
                    let! a = one http apiKey asOf ct t
                    do! results.Writer.WriteAsync((t, a), ct)
            }
        let! _ = Task.WhenAll [| for _ in 1 .. inFlight -> worker () |]
        results.Writer.Complete()
        let all = ResizeArray<string * Answer>(tickers.Length)
        for r in results.Reader.ReadAllAsync() do all.Add r
        return all.ToArray() |> Array.sortBy fst
    }
