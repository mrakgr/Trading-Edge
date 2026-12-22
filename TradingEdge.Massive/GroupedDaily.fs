/// GROUPED DAILY (2026-12-22): a day's whole-market daily bars from Massive's REST, the backfill's fallback when the day's
/// flat file is not posted yet.
///
/// The flat files (`us_stocks_sip/day_aggs_v1/...`) come out the morning after, at a time that varies: 12-17's at 05:17 ET,
/// 12-18's at 05:01, 12-21's at 02:09. The production backfill runs at 03:30 ET and the session starts at 04:00 (user
/// 2026-12-22), so a late file used to leave the day's data stale and the Oms REDUCING. `/v2/aggs/grouped/locale/us/market/
/// stocks/{D}?adjusted=false` answers with the same bars: on 2026-12-18 the 12,654 tickers, their OHLC, volume and trade
/// counts were IDENTICAL to the flat file's (only the timestamp differs: REST's `t` is not the day's midnight). The file is
/// written in the flat file's own format, so nothing downstream can tell them apart; the backfill marks it (`<D>.rest`)
/// and replaces it with the flat file once that is posted.
module TradingEdge.GroupedDaily

open System
open System.Globalization
open System.IO
open System.IO.Compression
open System.Net
open System.Net.Http
open System.Text
open System.Text.Json
open System.Threading
open System.Threading.Tasks

let private baseUrl = "https://api.polygon.io/v2/aggs/grouped/locale/us/market/stocks"
let private inv = CultureInfo.InvariantCulture
let private et = TimeZoneInfo.FindSystemTimeZoneById "America/New_York"

[<Struct>]
type Bar = { Ticker: string; Volume: float; Open: float; Close: float; High: float; Low: float; Transactions: int64 }

/// the answer for a day: its bars, or none at all (a holiday, a weekend, or a day not out yet)
type Answer =
    | Bars of Bar[]
    | NoBars

/// today's date in New York: a day's REST bars are complete only once its session has ended, so only EARLIER days are fetched
let todayEt () = DateOnly.FromDateTime(TimeZoneInfo.ConvertTimeFromUtc(DateTime.UtcNow, et))

/// the flat file's `window_start` of a day: its midnight in New York, in ns since the epoch
let private windowStartNs (day: DateOnly) =
    let local = DateTime(day.Year, day.Month, day.Day, 0, 0, 0, DateTimeKind.Unspecified)
    let utc = TimeZoneInfo.ConvertTimeToUtc(local, et)
    (utc - DateTime.UnixEpoch).Ticks * 100L

let private parse (s: string) : Answer =
    use doc = JsonDocument.Parse s
    let root = doc.RootElement
    match root.TryGetProperty "results" with
    | true, rs when rs.ValueKind = JsonValueKind.Array && rs.GetArrayLength() > 0 ->
        let num (r: JsonElement) (name: string) =
            match r.TryGetProperty name with
            | true, v when v.ValueKind = JsonValueKind.Number -> v.GetDouble()
            | _ -> nan
        Bars [| for r in rs.EnumerateArray() ->
                    { Ticker = r.GetProperty("T").GetString() |> nonNull
                      Volume = num r "v"; Open = num r "o"; Close = num r "c"; High = num r "h"; Low = num r "l"
                      Transactions = (match r.TryGetProperty "n" with
                                      | true, v when v.ValueKind = JsonValueKind.Number -> v.GetInt64()
                                      | _ -> 0L) } |]
    | _ -> NoBars

/// a day's bars: 429s, 5xx and network failures retried (2, 4, 8, 16 s); the error after the last attempt
let fetch (http: HttpClient) (apiKey: string) (day: DateOnly) (ct: CancellationToken) : Task<Result<Answer, string>> =
    task {
        let url = $"""{baseUrl}/{day.ToString("yyyy-MM-dd", inv)}?adjusted=false&include_otc=false&apiKey={apiKey}"""
        let mutable result = None
        let mutable attempt = 0
        while result.IsNone do
            attempt <- attempt + 1
            let! r =
                task {
                    try
                        use! resp = http.GetAsync(url, ct)
                        if not resp.IsSuccessStatusCode then return Error (sprintf "HTTP %d" (int resp.StatusCode))
                        else
                            let! s = resp.Content.ReadAsStringAsync(ct)
                            return Ok (parse s)
                    with
                    | :? OperationCanceledException when ct.IsCancellationRequested -> return raise (OperationCanceledException ct)
                    | ex -> return Error ex.Message      // the message never carries the URL (the key is in its query)
                }
            match r with
            | Ok a -> result <- Some (Ok a)
            | Error e when attempt >= 5 -> result <- Some (Error e)
            | Error _ -> do! Task.Delay(TimeSpan.FromSeconds(2.0 * float (pown 2 (attempt - 1))), ct)
        return result.Value
    }

/// the bars written as the flat file's csv.gz (its header, columns and midnight `window_start`), via a temp file
let write (path: string) (day: DateOnly) (bars: Bar[]) =
    let ws = windowStartNs day
    let f (x: float) = x.ToString("R", inv)
    let tmp = path + ".tmp"
    do
        use fs = File.Create tmp
        use gz = new GZipStream(fs, CompressionLevel.Optimal)
        use w = new StreamWriter(gz, UTF8Encoding(false))
        w.Write "ticker,volume,open,close,high,low,window_start,transactions\n"
        for b in bars do
            w.Write $"{b.Ticker},{f b.Volume},{f b.Open},{f b.Close},{f b.High},{f b.Low},{ws},{b.Transactions}\n"
    File.Move(tmp, path, true)
