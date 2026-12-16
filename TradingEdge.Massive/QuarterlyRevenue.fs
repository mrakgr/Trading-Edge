/// QUARTERLY REVENUE (2026-12-17): every company's quarterly revenue with the day it was FILED, for the daily backfill.
///
/// The live sales-breakout long (research docs/news_results.md §36d, scripts/news/pr_sales_breakout.py) compares the
/// quarter a release states with the MAX of the last 4 quarters FILED before the release day. Research read Massive's
/// `/stocks/financials/v1/income-statements` (quarterly) per ticker; this module asks for the whole market at once, by
/// filing date: one request returns every statement filed since `since` (39k statements, 5.1k tickers, for 15 months:
/// one page, ~3 s — measured 2026-12-17), so `backfill-daily` simply refetches the window every day. A statement can name
/// several tickers (share classes): one row per ticker.
module TradingEdge.QuarterlyRevenue

open System
open System.Globalization
open System.Net.Http
open System.Text.Json
open System.Threading
open System.Threading.Tasks

let private baseUrl = "https://api.polygon.io/stocks/financials/v1/income-statements"
let private iso (d: DateOnly) = d.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture)

/// one ticker's quarter: its period end, the statement's filing date, the revenue (NaN = the statement states none)
type Row = { Ticker: string; PeriodEnd: DateOnly; FilingDate: DateOnly; Revenue: float }

/// one page: 429s and transient failures retried (1, 2, 3, 4 s); the error never carries the URL (the key is in its query)
let private page (http: HttpClient) (url: string) (ct: CancellationToken) : Task<string> =
    task {
        let mutable body = None
        let mutable attempt = 0
        while body.IsNone do
            attempt <- attempt + 1
            let! r =
                task {
                    try
                        use! resp = http.GetAsync(url, ct)
                        if not resp.IsSuccessStatusCode then return Error (sprintf "HTTP %d" (int resp.StatusCode))
                        else
                            let! s = resp.Content.ReadAsStringAsync(ct)
                            return Ok s
                    with
                    | :? OperationCanceledException when ct.IsCancellationRequested -> return raise (OperationCanceledException ct)
                    | ex -> return Error ex.Message
                }
            match r with
            | Ok s -> body <- Some s
            | Error e when attempt >= 5 -> failwithf "income statements: %s" e
            | Error _ -> do! Task.Delay(1000 * attempt, ct)
        return body.Value
    }

/// every quarterly statement FILED on or after `since`, a row per ticker it names (the pages followed; Massive's next_url
/// drops the key, so it is appended again)
let fetchSince (http: HttpClient) (apiKey: string) (since: DateOnly) (ct: CancellationToken) : Task<Row[]> =
    task {
        let rows = ResizeArray<Row>(64000)
        let mutable url = Some $"{baseUrl}?timeframe=quarterly&filing_date.gte={iso since}&limit=50000&apiKey={apiKey}"
        while url.IsSome do
            let! s = page http url.Value ct
            use doc = JsonDocument.Parse s
            let root = doc.RootElement
            let date (r: JsonElement) (name: string) =
                match r.TryGetProperty name with
                | true, v when v.ValueKind = JsonValueKind.String ->
                    match DateOnly.TryParseExact(v.GetString() |> nonNull, "yyyy-MM-dd", CultureInfo.InvariantCulture, DateTimeStyles.None) with
                    | true, d -> Some d
                    | _ -> None
                | _ -> None
            match root.TryGetProperty "results" with
            | true, res when res.ValueKind = JsonValueKind.Array ->
                for r in res.EnumerateArray() do
                    match date r "period_end", date r "filing_date", r.TryGetProperty "tickers" with
                    | Some pe, Some fd, (true, tks) when tks.ValueKind = JsonValueKind.Array ->
                        let revenue =
                            match r.TryGetProperty "revenue" with
                            | true, v when v.ValueKind = JsonValueKind.Number -> v.GetDouble()
                            | _ -> nan
                        for t in tks.EnumerateArray() do
                            match t.GetString() with
                            | null | "" -> ()
                            | tk -> rows.Add { Ticker = tk; PeriodEnd = pe; FilingDate = fd; Revenue = revenue }
                    | _ -> ()
            | _ -> ()
            url <-
                match root.TryGetProperty "next_url" with
                | true, v when v.ValueKind = JsonValueKind.String ->
                    match v.GetString() with
                    | null | "" -> None
                    | nu -> Some (nu + (if nu.Contains "?" then "&" else "?") + "apiKey=" + apiKey)
                | _ -> None
        return rows.ToArray()
    }
