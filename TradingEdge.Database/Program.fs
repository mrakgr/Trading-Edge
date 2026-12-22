open System
open System.IO
open System.Net.Http
open System.Threading
open Argu
open TradingEdge
open TradingEdge.Config
open TradingEdge.S3Download
open TradingEdge.SplitDownload
open TradingEdge.DividendDownload
open TradingEdge.IntradayDownload
open TradingEdge.TradesDownload
open TradingEdge.QuotesDownload
open TradingEdge.NewsDownload
open TradingEdge.TickersDownload
open TradingEdge.Database

let private formatDate (d: DateTime) = d.ToString("yyyy-MM-dd")

/// First day in the Massive daily-aggregate flat-file archive (= min(date) in
/// `daily_prices`). The bootstrap floor for a from-scratch backfill.
let private datasetStart = DateTime(2003, 9, 10)

/// RFC 4180 CSV field quoting: wrap in quotes if the field contains a comma,
/// quote, or newline; double up any embedded quotes.
let private csvQuote (s: string) : string =
    let s = if isNull s then "" else s
    if s.IndexOfAny([| ','; '"'; '\n'; '\r' |]) >= 0 then
        "\"" + s.Replace("\"", "\"\"") + "\""
    else
        s

type DownloadBulkArgs =
    | [<AltCommandLine("-s")>] Start_Date of string
    | [<AltCommandLine("-e")>] End_Date of string
    | [<AltCommandLine("-p")>] Parallelism of int
    | [<AltCommandLine("-T")>] Temp_Dir of string

    interface IArgParserTemplate with
        member this.Usage =
            match this with
            | Start_Date _ -> "Start date (yyyy-MM-dd). Default: 5 years ago"
            | End_Date _ -> "End date (yyyy-MM-dd). Default: today"
            | Parallelism _ -> "Max parallel downloads. Default: 10"
            | Temp_Dir _ -> "SSD-backed staging dir for in-flight .csv.gz files. Default: ~/.cache/massive_bulk_tmp"

type DownloadBulkMinuteArgs =
    | [<AltCommandLine("-s")>] Start_Date of string
    | [<AltCommandLine("-e")>] End_Date of string
    | [<AltCommandLine("-p")>] Parallelism of int
    | [<AltCommandLine("-cp")>] Convert_Parallelism of int
    | [<AltCommandLine("-o")>] Output_Dir of string
    | [<AltCommandLine("-T")>] Temp_Dir of string

    interface IArgParserTemplate with
        member this.Usage =
            match this with
            | Start_Date _ -> "Start date (yyyy-MM-dd). Default: 2024-04-01"
            | End_Date _ -> "End date (yyyy-MM-dd). Default: today"
            | Parallelism _ -> "Max parallel downloads. Default: 10"
            | Convert_Parallelism _ -> "Max parallel converters (zcat|duckdb). Default: 1"
            | Output_Dir _ -> "Output directory (default: data/minute_aggs)"
            | Temp_Dir _ -> "SSD-backed staging dir for in-flight .csv.gz files. Default: ~/.cache/massive_bulk_tmp"

type DownloadBulkTradesArgs =
    | [<AltCommandLine("-s")>] Start_Date of string
    | [<AltCommandLine("-e")>] End_Date of string
    | [<AltCommandLine("-p")>] Parallelism of int
    | [<AltCommandLine("-cp")>] Convert_Parallelism of int
    | [<AltCommandLine("-o")>] Output_Dir of string
    | [<AltCommandLine("-T")>] Temp_Dir of string
    | No_Convert

    interface IArgParserTemplate with
        member this.Usage =
            match this with
            | Start_Date _ -> "Start date (yyyy-MM-dd). Default: 2024-04-01"
            | End_Date _ -> "End date (yyyy-MM-dd). Default: today"
            | Parallelism _ -> "Max parallel downloads. Default: 4"
            | Convert_Parallelism _ -> "Max parallel converters (zcat|duckdb). Each converter writes 1-2 GB sequential parquet to outputDir; keep at 1 to avoid HDD write contention. Default: 1"
            | Output_Dir _ -> "Output directory (default: data/bulk/trades)"
            | Temp_Dir _ -> "SSD-backed staging dir for in-flight .csv.gz files. Default: ~/.cache/massive_bulk_tmp"
            | No_Convert -> "Skip parquet conversion; leave .csv.gz files on disk (still SSD-staged then moved to outputDir)."

type DownloadSplitsArgs =
    | [<AltCommandLine("-s")>] Start_Date of string
    | [<AltCommandLine("-e")>] End_Date of string

    interface IArgParserTemplate with
        member this.Usage =
            match this with
            | Start_Date _ -> "Start date (yyyy-MM-dd). Default: 2003-01-01 (full universe — splits aren't 5yr-gated)"
            | End_Date _ -> "End date (yyyy-MM-dd). Default: none (all future)"

type DownloadDividendsArgs =
    | [<AltCommandLine("-s")>] Start_Date of string
    | [<AltCommandLine("-e")>] End_Date of string

    interface IArgParserTemplate with
        member this.Usage =
            match this with
            | Start_Date _ -> "Start date (yyyy-MM-dd). Default: 2003-01-01 (full universe — dividends aren't 5yr-gated)"
            | End_Date _ -> "End date (yyyy-MM-dd). Default: none (all future)"

type IngestDataArgs =
    | [<AltCommandLine("-d")>] Database of string
    | [<AltCommandLine("-c")>] Csv_Dir of string
    | [<AltCommandLine("-s")>] Splits_File of string
    | Dividends_File of string
    | Fx_File of string
    | Tickers_File of string

    interface IArgParserTemplate with
        member this.Usage =
            match this with
            | Database _ -> "DuckDB database path (default: data/trading.db)"
            | Csv_Dir _ -> "Directory containing .csv.gz files (default: data/daily_aggregates)"
            | Splits_File _ -> "CSV file containing splits (default: data/splits.csv)"
            | Dividends_File _ -> "CSV file containing dividends (default: data/dividends.csv)"
            | Fx_File _ -> "The ECB reference rates the dividends are converted to USD with (default: data/fx/eurofxref-hist.csv)"
            | Tickers_File _ -> "CSV file containing ETF/ETN ticker reference (default: data/tickers.csv)"

/// ⭐ backfill-daily — the whole daily side in one shot (2026-08-08, user).
/// Motivation: the four steps must run in a fixed ORDER and two of them have a
/// destructive full-file-rewrite footgun (see docs/massive_cli_gotchas.md).
/// Doing it by hand cost us a wrong-order rebuild and a truncated splits.csv.
type BackfillDailyArgs =
    | [<AltCommandLine("-s")>] Start_Date of string
    | [<AltCommandLine("-e")>] End_Date of string
    | [<AltCommandLine("-p")>] Parallelism of int
    | [<AltCommandLine("-d")>] Database of string
    | Skip_Tickers
    | Skip_Ingest
    | V2_Only
    | Skip_V2
    | V2_Dir of string
    | Events_Since_Days of int
    | V2_Threads of int

    interface IArgParserTemplate with
        member this.Usage =
            match this with
            | Start_Date _ -> "First day of aggregates to fetch. Default: the day after the newest date already in daily_prices (with --v2-only: the day after the newest file in data/daily_aggregates)."
            | End_Date _ -> "Last day of aggregates to fetch (default: today; weekends/holidays skip themselves)."
            | Parallelism _ -> "Concurrent S3 downloads for the daily aggregates (default: 12). Massive throttles PER CONNECTION, so this is the throughput dial."
            | Database _ -> "DuckDB database path (default: data/trading.db)."
            | Skip_Tickers -> "Skip the reference-ticker refresh (CS/ADRC/ETF/ETN/ETV/ETS) and the shares outstanding."
            | Skip_Ingest -> "Download only; do not ingest or materialize (v1 or v2)."
            | V2_Only -> "Download, then build data v2 (parquet) only — trading.db is never opened. The production VPS runs this."
            | Skip_V2 -> "Do not rebuild data v2 after the v1 ingest."
            | V2_Dir _ -> "Data v2 directory (default: data/v2)."
            | Events_Since_Days _ -> "Splits and dividends: download only the N days up to the end date, on top of the existing files — their older rows kept, every row from then on replaced (later ones dropped: the live Oms reads the trading day's events only), nothing carried over. The production VPS runs this (user 2026-10-29). Default: the full range and the year ahead, the files rewritten whole (research)."
            | V2_Threads _ -> "DuckDB threads for the v2 build (default: all cores). Its peak memory grows with them, beyond the 4GB memory_limit: 16 threads ~7.2 GB, 4 ~4.9 GB (home PC 2026-11-25)."

type DownloadTickersArgs =
    | [<AltCommandLine("-o")>] Output_File of string

    interface IArgParserTemplate with
        member this.Usage =
            match this with
            | Output_File _ -> "Output CSV path (default: data/tickers.csv)"

type DownloadTickerEventsArgs =
    | [<AltCommandLine("-d")>] Database of string
    | [<AltCommandLine("-o")>] Output_Dir of string
    | [<AltCommandLine("-p")>] Parallelism of int
    | [<AltCommandLine("-t")>] Tickers of string

    interface IArgParserTemplate with
        member this.Usage =
            match this with
            | Database _ -> "DuckDB database for ticker list (default: data/trading.db). Ignored if --tickers is set."
            | Output_Dir _ -> "Output directory for per-ticker JSON files (default: data/tickers/events)"
            | Parallelism _ -> "Concurrent requests (default: 8)"
            | Tickers _ -> "Comma-separated tickers to download (default: every ticker in ticker_reference)"

type RefreshViewsArgs =
    | [<AltCommandLine("-d")>] Database of string

    interface IArgParserTemplate with
        member this.Usage =
            match this with
            | Database _ -> "DuckDB database path (default: data/trading.db)"

type DownloadIntradayArgs =
    | [<AltCommandLine("-t")>] Ticker of string
    | [<AltCommandLine("-s")>] Start_Date of string
    | [<AltCommandLine("-e")>] End_Date of string
    | [<AltCommandLine("-d")>] Database of string
    | [<AltCommandLine("-o")>] Output_Dir of string
    | [<AltCommandLine("-p")>] Parallelism of int
    | Timespan of string

    interface IArgParserTemplate with
        member this.Usage =
            match this with
            | Ticker _ -> "Stock ticker symbol (use with --start-date)"
            | Start_Date _ -> "Start date (yyyy-MM-dd). Default: 1 week ago"
            | End_Date _ -> "End date (yyyy-MM-dd). Default: today"
            | Database _ -> "DuckDB database path (default: data/trading.db)"
            | Output_Dir _ -> "Output directory for downloaded data (default: data/intraday)"
            | Parallelism _ -> "Max parallel downloads (default: 5)"
            | Timespan _ -> "Aggregate timespan: 'minute' or 'second' (default: minute)"

type DownloadTradesArgs =
    | [<AltCommandLine("-t")>] Ticker of string
    | [<AltCommandLine("-s")>] Start_Date of string
    | [<AltCommandLine("-e")>] End_Date of string
    | [<AltCommandLine("-o")>] Output_Dir of string
    | [<AltCommandLine("-p")>] Parallelism of int

    interface IArgParserTemplate with
        member this.Usage =
            match this with
            | Ticker _ -> "Stock ticker symbol (required)"
            | Start_Date _ -> "Start date (yyyy-MM-dd, required)"
            | End_Date _ -> "End date (yyyy-MM-dd). If omitted, only start date is downloaded"
            | Output_Dir _ -> "Output directory for downloaded data (default: data/trades)"
            | Parallelism _ -> "Max parallel downloads (default: 5)"

type DownloadTradesFromJsonArgs =
    | [<AltCommandLine("-i")>] Input_File of string
    | [<AltCommandLine("-o")>] Output_Dir of string
    | [<AltCommandLine("-p")>] Parallelism of int

    interface IArgParserTemplate with
        member this.Usage =
            match this with
            | Input_File _ -> "JSON file: array of objects with 'ticker' and 'date' fields (required)"
            | Output_Dir _ -> "Output directory for downloaded data (default: data/trades)"
            | Parallelism _ -> "Max parallel downloads (default: 10)"

type DownloadQuotesArgs =
    | [<AltCommandLine("-t")>] Ticker of string
    | [<AltCommandLine("-s")>] Start_Date of string
    | [<AltCommandLine("-e")>] End_Date of string
    | [<AltCommandLine("-o")>] Output_Dir of string
    | [<AltCommandLine("-p")>] Parallelism of int
    | Pretty

    interface IArgParserTemplate with
        member this.Usage =
            match this with
            | Ticker _ -> "Stock ticker symbol (required)"
            | Start_Date _ -> "Start date (yyyy-MM-dd, required)"
            | End_Date _ -> "End date (yyyy-MM-dd). If omitted, only start date is downloaded"
            | Output_Dir _ -> "Output directory for downloaded data (default: data/quotes)"
            | Parallelism _ -> "Max parallel downloads (default: 5)"
            | Pretty -> "Output JSON with indentation (pretty print)"

type DownloadNewsArgs =
    | [<AltCommandLine("-t")>] Ticker of string
    | [<AltCommandLine("-s")>] Start_Date of string
    | [<AltCommandLine("-e")>] End_Date of string
    | [<AltCommandLine("-o")>] Output_Dir of string
    | [<AltCommandLine("-p")>] Parallelism of int

    interface IArgParserTemplate with
        member this.Usage =
            match this with
            | Ticker _ -> "Stock ticker symbol (required)"
            | Start_Date _ -> "Start date (yyyy-MM-dd, required)"
            | End_Date _ -> "End date (yyyy-MM-dd). If omitted, uses start date"
            | Output_Dir _ -> "Output directory for downloaded data (default: data/news)"
            | Parallelism _ -> "Max parallel downloads (default: 5)"

type BuildMinuteBarsArgs =
    | [<AltCommandLine("-s")>] Start_Date of string
    | [<AltCommandLine("-e")>] End_Date of string
    | [<AltCommandLine("-i")>] Input_Dir of string
    | [<AltCommandLine("-o")>] Output_Dir of string
    | [<AltCommandLine("-p")>] Parallelism of int
    | Force

    interface IArgParserTemplate with
        member this.Usage =
            match this with
            | Start_Date _ -> "First date inclusive (yyyy-MM-dd). Default: earliest input parquet."
            | End_Date _ -> "Last date inclusive (yyyy-MM-dd). Default: latest input parquet."
            | Input_Dir _ -> "Bulk trades input dir. Default: /mnt/d/trading-edge-bulk/trades"
            | Output_Dir _ -> "Output bars dir on SSD. Default: data/minute_bars_1m"
            | Parallelism _ -> "Concurrent days. Default: 4"
            | Force -> "Overwrite existing per-day output parquets."

type BuildV2Args =
    | Raw_Dir of string
    | Out_Dir of string
    | Memory_Limit of string
    | Temp_Dir of string
    | Seed_Tickers of string
    | Threads of int

    interface IArgParserTemplate with
        member this.Usage =
            match this with
            | Raw_Dir _ -> "Directory holding daily_aggregates/, splits.csv, dividends.csv, tickers.csv (default: data)."
            | Out_Dir _ -> "Output directory (default: data/v2); the previous build is kept as <out>.prev."
            | Memory_Limit _ -> "DuckDB memory_limit (default: 4GB)."
            | Temp_Dir _ -> "DuckDB spill directory (default: the bulk temp dir)."
            | Seed_Tickers _ -> "The FIRST build only: v1's ticker_reference as parquet (tickers.csv alone has lost delisted names)."
            | Threads _ -> "DuckDB threads (default: all cores). Peak memory grows with it, beyond --memory-limit."

type Arguments =
    | [<CliPrefix(CliPrefix.None)>] Download_Bulk of ParseResults<DownloadBulkArgs>
    | [<CliPrefix(CliPrefix.None)>] Download_Bulk_Minute of ParseResults<DownloadBulkMinuteArgs>
    | [<CliPrefix(CliPrefix.None)>] Download_Bulk_Trades of ParseResults<DownloadBulkTradesArgs>
    | [<CliPrefix(CliPrefix.None)>] Backfill_Daily of ParseResults<BackfillDailyArgs>
    | [<CliPrefix(CliPrefix.None)>] Download_Splits of ParseResults<DownloadSplitsArgs>
    | [<CliPrefix(CliPrefix.None)>] Download_Dividends of ParseResults<DownloadDividendsArgs>
    | [<CliPrefix(CliPrefix.None)>] Download_Intraday of ParseResults<DownloadIntradayArgs>
    | [<CliPrefix(CliPrefix.None)>] Download_Trades of ParseResults<DownloadTradesArgs>
    | [<CliPrefix(CliPrefix.None)>] Download_Trades_From_Json of ParseResults<DownloadTradesFromJsonArgs>
    | [<CliPrefix(CliPrefix.None)>] Download_Quotes of ParseResults<DownloadQuotesArgs>
    | [<CliPrefix(CliPrefix.None)>] Download_News of ParseResults<DownloadNewsArgs>
    | [<CliPrefix(CliPrefix.None)>] Ingest_Data of ParseResults<IngestDataArgs>
    | [<CliPrefix(CliPrefix.None)>] Build_V2 of ParseResults<BuildV2Args>
    | [<CliPrefix(CliPrefix.None)>] Download_Tickers of ParseResults<DownloadTickersArgs>
    | [<CliPrefix(CliPrefix.None)>] Refresh_Views of ParseResults<RefreshViewsArgs>
    | [<CliPrefix(CliPrefix.None)>] Build_Minute_Bars of ParseResults<BuildMinuteBarsArgs>
    | [<CliPrefix(CliPrefix.None)>] Download_Ticker_Events of ParseResults<DownloadTickerEventsArgs>

    interface IArgParserTemplate with
        member this.Usage =
            match this with
            | Download_Bulk _ -> "Download daily aggregate files from Massive S3"
            | Download_Bulk_Minute _ -> "Download market-wide minute aggregate files from Massive S3 (zstd-compressed Parquet output)"
            | Download_Bulk_Trades _ -> "Download market-wide trades flat files from Massive S3 (zstd-compressed Parquet output)"
            | Backfill_Daily _ -> "⭐ ONE-SHOT daily backfill: daily aggregates + splits + dividends + reference tickers, then ingest + materialize. Splits/dividends are always fetched FULL-RANGE (they rewrite their whole CSV). A recent day whose flat file is not posted yet is filled from REST grouped-daily and swapped for the flat file once posted (docs/massive_cli_gotchas.md)."
            | Download_Splits _ -> "Download stock splits from Massive API"
            | Download_Dividends _ -> "Download dividends from Polygon API"
            | Download_Intraday _ -> "Download intraday (minute/second) data for tickers"
            | Download_Trades _ -> "Download tick-level trades data for a ticker"
            | Download_Trades_From_Json _ -> "Download trades for (ticker, date) pairs listed in a JSON file"
            | Download_Quotes _ -> "Download NBBO quotes data for a ticker"
            | Download_News _ -> "Download news articles for a ticker"
            | Ingest_Data _ -> "Ingest daily data into DuckDB database"
            | Build_V2 _ -> "⭐ Data v2: rebuild the daily parquet set (daily_prices, splits, dividends, ticker_reference, split_corrections, daily_adjusted) from the raw files — no trading.db"
            | Download_Tickers _ -> "Download ETF/ETN ticker reference data from Polygon"
            | Refresh_Views _ -> "Refresh views only (fast, no table rematerialization)"
            | Build_Minute_Bars _ -> "Build 1m time-bar aggregates from bulk trades (lit-only, 04:00-20:00 ET, 960 buckets/day)"
            | Download_Ticker_Events _ -> "Download ticker rename/event chains from Polygon /vX/reference/tickers/{ticker}/events"

let private ensureDataDir () =
    Directory.CreateDirectory("data") |> ignore
    Directory.CreateDirectory("data/daily_aggregates") |> ignore

/// Default SSD-backed staging dir for the bulk pipelines. `~/.cache` is the
/// standard cache path on Linux/WSL and lives on the local SSD by default.
let private defaultBulkTempDir () : string =
    let home = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile)
    Path.Combine(home, ".cache", "massive_bulk_tmp")

let private handleDownloadBulk (config: MassiveConfig) (args: ParseResults<DownloadBulkArgs>) =
    ensureDataDir ()

    let endDate =
        args.TryGetResult DownloadBulkArgs.End_Date
        |> Option.map DateTime.Parse
        |> Option.defaultValue DateTime.Now

    let startDate =
        args.TryGetResult DownloadBulkArgs.Start_Date
        |> Option.map DateTime.Parse
        |> Option.defaultValue (endDate.AddYears(-5))

    let parallelism = args.GetResult(DownloadBulkArgs.Parallelism, defaultValue = 10)
    let outputDir = "data/daily_aggregates"
    let tempDir = args.GetResult(DownloadBulkArgs.Temp_Dir, defaultValue = defaultBulkTempDir ())

    printfn "Downloading daily aggregates from %s to %s" (formatDate startDate) (formatDate endDate)
    printfn "Output directory: %s" (Path.GetFullPath outputDir)
    printfn "Temp staging dir:  %s" (Path.GetFullPath tempDir)
    printfn "Download parallelism: %d" parallelism

    use client = createS3Client config.S3AccessKey config.S3SecretKey
    use cts = new CancellationTokenSource()

    // Daily has no real conversion; one mover thread is enough.
    let results =
        downloadDailyAggregates client startDate endDate outputDir tempDir parallelism 1 (Some S3Download.consoleProgress) cts.Token
        |> Async.RunSynchronously

    let downloaded = results |> List.filter (function Downloaded _ -> true | _ -> false) |> List.length
    let skipped = results |> List.filter (function Skipped _ -> true | _ -> false) |> List.length
    let failed = results |> List.filter (function Failed _ -> true | _ -> false) |> List.length

    printfn ""
    printfn "Download complete: %d downloaded, %d skipped, %d failed" downloaded skipped failed

let private handleDownloadBulkMinute (config: MassiveConfig) (args: ParseResults<DownloadBulkMinuteArgs>) =
    ensureDataDir ()

    let endDate =
        args.TryGetResult DownloadBulkMinuteArgs.End_Date
        |> Option.map DateTime.Parse
        |> Option.defaultValue DateTime.Now

    let startDate =
        args.TryGetResult DownloadBulkMinuteArgs.Start_Date
        |> Option.map DateTime.Parse
        |> Option.defaultValue (DateTime(2024, 4, 1))

    let parallelism = args.GetResult(DownloadBulkMinuteArgs.Parallelism, defaultValue = 10)
    let convertParallelism = args.GetResult(DownloadBulkMinuteArgs.Convert_Parallelism, defaultValue = 1)
    let outputDir = args.GetResult(DownloadBulkMinuteArgs.Output_Dir, defaultValue = "data/minute_aggs")
    let tempDir = args.GetResult(DownloadBulkMinuteArgs.Temp_Dir, defaultValue = defaultBulkTempDir ())

    printfn "Downloading minute aggregates from %s to %s" (formatDate startDate) (formatDate endDate)
    printfn "Output directory: %s" (Path.GetFullPath outputDir)
    printfn "Temp staging dir:  %s" (Path.GetFullPath tempDir)
    printfn "Download / convert parallelism: %d / %d" parallelism convertParallelism

    use client = createS3Client config.S3AccessKey config.S3SecretKey
    use cts = new CancellationTokenSource()

    let results =
        downloadMinuteAggregates client startDate endDate outputDir tempDir parallelism convertParallelism (Some S3Download.consoleProgress) cts.Token
        |> Async.RunSynchronously

    let downloaded = results |> List.filter (function Downloaded _ -> true | _ -> false) |> List.length
    let skipped = results |> List.filter (function Skipped _ -> true | _ -> false) |> List.length
    let failed = results |> List.filter (function Failed _ -> true | _ -> false) |> List.length

    printfn ""
    printfn "Download complete: %d downloaded, %d skipped, %d failed" downloaded skipped failed

let private handleDownloadBulkTrades (config: MassiveConfig) (args: ParseResults<DownloadBulkTradesArgs>) =
    ensureDataDir ()

    let endDate =
        args.TryGetResult DownloadBulkTradesArgs.End_Date
        |> Option.map DateTime.Parse
        |> Option.defaultValue DateTime.Now

    let startDate =
        args.TryGetResult DownloadBulkTradesArgs.Start_Date
        |> Option.map DateTime.Parse
        |> Option.defaultValue (DateTime(2024, 4, 1))

    let parallelism = args.GetResult(DownloadBulkTradesArgs.Parallelism, defaultValue = 4)
    let convertParallelism = args.GetResult(DownloadBulkTradesArgs.Convert_Parallelism, defaultValue = 1)
    let outputDir = args.GetResult(DownloadBulkTradesArgs.Output_Dir, defaultValue = "data/bulk/trades")
    let tempDir = args.GetResult(DownloadBulkTradesArgs.Temp_Dir, defaultValue = defaultBulkTempDir ())
    let skipConvert = args.Contains DownloadBulkTradesArgs.No_Convert

    printfn "Downloading trades from %s to %s" (formatDate startDate) (formatDate endDate)
    printfn "Output directory: %s" (Path.GetFullPath outputDir)
    printfn "Temp staging dir:  %s" (Path.GetFullPath tempDir)
    printfn "Download / convert parallelism: %d / %d" parallelism convertParallelism
    if skipConvert then printfn "Convert to parquet: DISABLED (.csv.gz kept as-is on outputDir)"

    use client = createS3Client config.S3AccessKey config.S3SecretKey
    use cts = new CancellationTokenSource()

    let results =
        S3Download.downloadTrades client startDate endDate outputDir tempDir parallelism convertParallelism skipConvert (Some S3Download.consoleProgress) cts.Token
        |> Async.RunSynchronously

    let downloaded = results |> List.filter (function Downloaded _ -> true | _ -> false) |> List.length
    let skipped = results |> List.filter (function Skipped _ -> true | _ -> false) |> List.length
    let failed = results |> List.filter (function Failed _ -> true | _ -> false) |> List.length

    printfn ""
    printfn "Download complete: %d downloaded, %d skipped, %d failed" downloaded skipped failed

/// ⚠ REWRITES data/splits.csv from ONLY the rows in [startDate, endDate] — the
/// endpoint has no merge. Callers must pass the FULL history range (2003-01-01
/// -> today + lead, since splits are announced ahead); a narrow range silently
/// truncates split_adjusted_prices. See docs/massive_cli_gotchas.md.
/// `recent` (production, user 2026-10-29): the range is downloaded ON TOP OF the existing file — its rows executed before
/// `startDate` are kept, every row from `startDate` on comes from the download (DividendDownload's recent mode, the same
/// rule). Otherwise the whole file is rewritten from the download (pass the FULL range).
let private runSplitsDownload (apiKey: string) (startDate: DateTime) (endDate: DateTime option) (recent: bool) : bool =
    let outputPath = "data/splits.csv"
    if recent && not (File.Exists outputPath) then
        printfn "Error: %s is missing: a recent-only download needs the existing file (run the full range once)" outputPath
        false
    else
    use httpClient = new HttpClient()
    use cts = new CancellationTokenSource()
    let result =
        downloadSplitsWithConsoleProgress httpClient apiKey startDate endDate cts.Token
        |> Async.RunSynchronously
    match result with
    | Ok splits ->
        printfn ""
        printfn "Downloaded %d splits" splits.Length
        // the rows kept: the existing file's before the range (execution_date is the third field, yyyy-MM-dd)
        let before = startDate.ToString "yyyy-MM-dd"
        let kept =
            if not recent then []
            else
                File.ReadLines outputPath |> Seq.skip 1
                |> Seq.filter (fun line -> let p = line.Split(',', 4) in p.Length >= 3 && String.CompareOrdinal(p.[2], before) < 0)
                |> List.ofSeq
        let tmp = outputPath + ".tmp"
        do
            use writer = new StreamWriter(tmp)
            // ⚠ `id` FIRST — Polygon's record id is the PRIMARY KEY. Keying on
            // (ticker, execution_date) collapsed reverse/forward split PAIRS to a
            // single leg; see sql/schema/tables/splits.sql.
            writer.WriteLine("id,ticker,execution_date,split_from,split_to,split_ratio")
            for line in kept do writer.WriteLine line
            for split in splits do
                let dateStr = split.ExecutionDate.ToString("yyyy-MM-dd")
                writer.WriteLine($"{split.Id},{split.Ticker},{dateStr},{split.SplitFrom},{split.SplitTo},{split.SplitRatio}")
        File.Move(tmp, outputPath, true)
        if recent then printfn "Kept %d splits executed before %s from the existing file" kept.Length before
        printfn "Saved splits to %s" (Path.GetFullPath outputPath)
        true
    | Error msg ->
        printfn "Error downloading splits: %s" msg
        false

let private handleDownloadSplits (config: MassiveConfig) (args: ParseResults<DownloadSplitsArgs>) =
    ensureDataDir ()

    let startDate =
        args.TryGetResult DownloadSplitsArgs.Start_Date
        |> Option.map DateTime.Parse
        // Splits are a reference endpoint, NOT gated by the 5yr aggregate limit — default to the
        // full universe (Polygon's history starts ~2003). split_adjusted_prices needs ALL splits;
        // a 5yr default silently truncates pre-2021 adjustment factors and corrupts old prices.
        |> Option.defaultValue (DateTime(2003, 1, 1))

    let endDate =
        args.TryGetResult DownloadSplitsArgs.End_Date
        |> Option.map DateTime.Parse

    let endDateStr =
        match endDate with
        | Some d -> sprintf " to %s" (formatDate d)
        | None -> ""

    printfn "Downloading splits from %s%s" (formatDate startDate) endDateStr
    runSplitsDownload config.ApiKey startDate endDate false |> ignore

/// ⚠ Same semantics as runSplitsDownload: a whole-file rewrite (pass the FULL range), or `recent` on top of the existing file.
let private runDividendsDownload (apiKey: string) (startDate: DateTime) (endDate: DateTime option) (recent: bool) : bool =
    use httpClient = new HttpClient()
    let outputPath = "data/dividends.csv"
    // streamed month by month into the file (DividendDownload.downloadDividendsToCsv); 16 months in flight
    match (downloadDividendsToCsv httpClient apiKey startDate endDate outputPath recent 16 CancellationToken.None).GetAwaiter().GetResult() with
    | Ok rows ->
        printfn ""
        printfn "Saved %d dividends to %s" rows (Path.GetFullPath outputPath)
        true
    | Error msg ->
        printfn "Error downloading dividends: %s (%s unchanged)" msg outputPath
        false

let private handleDownloadDividends (config: MassiveConfig) (args: ParseResults<DownloadDividendsArgs>) =
    ensureDataDir ()

    let startDate =
        args.TryGetResult DownloadDividendsArgs.Start_Date
        |> Option.map DateTime.Parse
        // Dividends are a reference endpoint, NOT gated by the 5yr aggregate limit — default to the
        // full universe (Polygon's history starts ~2003). split_adjusted_prices needs ALL dividends.
        |> Option.defaultValue (DateTime(2003, 1, 1))

    let endDate =
        args.TryGetResult DownloadDividendsArgs.End_Date
        |> Option.map DateTime.Parse

    let endDateStr =
        match endDate with
        | Some d -> sprintf " to %s" (formatDate d)
        | None -> ""

    printfn "Downloading dividends from %s%s" (formatDate startDate) endDateStr
    runDividendsDownload config.ApiKey startDate endDate false |> ignore

/// The ingest + materialize step, callable with plain values (shared by
/// `ingest-data` and `backfill-daily`).
let private runIngest (dbPath: string) (csvDir: string) (splitsFile: string)
                      (dividendsFile: string) (fxFile: string) (tickersFile: string) =
    ensureDataDir ()
    printfn "Database: %s" (Path.GetFullPath dbPath)
    printfn "CSV directory: %s" (Path.GetFullPath csvDir)
    printfn "Splits file: %s" (Path.GetFullPath splitsFile)
    printfn "Dividends file: %s" (Path.GetFullPath dividendsFile)
    printfn "FX rates file: %s" (Path.GetFullPath fxFile)
    printfn "Tickers file: %s" (Path.GetFullPath tickersFile)
    printfn ""

    use connection = openConnection dbPath
    initializeSchema connection

    // Ingest daily prices from CSV files using DuckDB's native CSV reader with glob
    if Directory.Exists csvDir then
        let allFiles = Directory.GetFiles(csvDir, "*.csv.gz")
        printfn "Found %d CSV files" allFiles.Length

        let globPattern = Path.Combine(csvDir, "*.csv.gz")
        printfn "Bulk loading from: %s" globPattern
        
        let sw = System.Diagnostics.Stopwatch.StartNew()
        let countBefore = getDailyPriceCount connection
        let _ = ingestDailyPricesFromGlob connection globPattern
        let countAfter = getDailyPriceCount connection
        let totalPrices = countAfter - countBefore
        sw.Stop()

        let rowsPerSec = if sw.Elapsed.TotalSeconds > 0.0 then float countAfter / sw.Elapsed.TotalSeconds else 0.0
        printfn "Ingested %d new daily prices (total: %d) in %.2fs (%.0f rows/sec)" totalPrices countAfter sw.Elapsed.TotalSeconds rowsPerSec
    else
        printfn "CSV directory not found: %s" csvDir

    // Ingest splits from CSV file using DuckDB's native CSV reader
    if File.Exists splitsFile then
        let sw = System.Diagnostics.Stopwatch.StartNew()
        let retired, added = ingestSplitsFromCsv connection splitsFile
        let countAfter = getSplitCount connection
        sw.Stop()
        printfn "Rebuilt splits: %d new, %d retired (absent from the file), total %d, in %.2fs" added retired countAfter sw.Elapsed.TotalSeconds
    else
        printfn "Splits file not found: %s" splitsFile

    // Ingest dividends from CSV file using DuckDB's native CSV reader
    if File.Exists dividendsFile then
        // the amounts are converted to USD at ingest: no rates file, no ingest (backfill-daily step 3b downloads it)
        if not (File.Exists fxFile) then failwithf "dividends: the FX rates file %s is missing — run backfill-daily (step 3b) or pass --fx-file" fxFile
        let sw = System.Diagnostics.Stopwatch.StartNew()
        let retired, added, unrated = ingestDividendsFromCsv connection dividendsFile fxFile
        let countAfter = getDividendCount connection
        sw.Stop()
        printfn "Rebuilt dividends: %d new, %d retired (absent from the file), %d kept out with no USD rate, total %d, in %.2fs" added retired unrated countAfter sw.Elapsed.TotalSeconds
    else
        printfn "Dividends file not found: %s" dividendsFile

    // Ingest ETF/ETN ticker reference from CSV file
    if File.Exists tickersFile then
        let sw = System.Diagnostics.Stopwatch.StartNew()
        let countBefore = getTickerReferenceCount connection
        let _ = ingestTickersFromCsv connection tickersFile
        let countAfter = getTickerReferenceCount connection
        let newTickers = countAfter - countBefore
        sw.Stop()
        printfn "Ingested %d new tickers (total: %d) in %.2fs" newTickers countAfter sw.Elapsed.TotalSeconds
    else
        printfn "Tickers file not found: %s" tickersFile

    printfn "Data ingestion complete."

    // Materialize derived tables (split-adjusted prices, momentum, DOM indicator, etc.)
    printfn ""
    printfn "Materializing derived tables..."
    let sw = System.Diagnostics.Stopwatch.StartNew()
    materializeTables connection
    sw.Stop()
    printfn "Materialized derived tables in %.2fs" sw.Elapsed.TotalSeconds

    // Refresh views
    printfn "Refreshing views..."
    let sw2 = System.Diagnostics.Stopwatch.StartNew()
    refreshViews connection
    sw2.Stop()
    printfn "Refreshed views in %.2fs" sw2.Elapsed.TotalSeconds

    // Show summary
    printfn ""
    printfn "Database summary:"
    printfn "  Daily prices: %d" (getDailyPriceCount connection)
    printfn "  Splits: %d" (getSplitCount connection)
    printfn "  Dividends: %d" (getDividendCount connection)

    match getDateRange connection with
    | Some (minDate, maxDate) ->
        printfn "  Date range: %s to %s" (formatDate minDate) (formatDate maxDate)
    | None ->
        printfn "  Date range: (no data)"

/// Reference tickers (CS, ADRC, ETF, ETN, ETV, ETS; active AND delisted) -> CSV.
/// Full-snapshot semantics by nature: the endpoint has no date range.
/// The ECB euro reference rates, every business day since 1999 (~30 currencies): what the ingest converts the
/// dividends to USD with (Database.dividendsSource). One small file (~0.6 MB zipped), re-fetched whole every run.
let fxRatesFile = "data/fx/eurofxref-hist.csv"
let private fxRatesUrl = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip"

/// ⚠ A failed download KEEPS the previous file (a few days stale: the conversion tolerates it — an announced dividend
/// past the file's end takes the latest rate) and is not an error, so an ECB outage cannot stop the daily build. Only
/// a missing file is.
let private runFxDownload (outputPath: string) : bool =
    Directory.CreateDirectory(Path.GetDirectoryName outputPath) |> ignore
    try
        use http = new HttpClient(Timeout = TimeSpan.FromSeconds 60.0)
        let bytes = http.GetByteArrayAsync(fxRatesUrl).GetAwaiter().GetResult()
        use zip = new Compression.ZipArchive(new MemoryStream(bytes), Compression.ZipArchiveMode.Read)
        let entry = zip.Entries |> Seq.find (fun e -> e.Name.EndsWith ".csv")
        let tmp = outputPath + ".tmp"
        do
            use src = entry.Open()
            use dst = File.Create tmp
            src.CopyTo dst
        File.Move(tmp, outputPath, true)
        let lines = File.ReadLines outputPath |> Seq.truncate 2 |> Seq.toArray
        printfn "  %s (latest %s)" outputPath (if lines.Length > 1 then lines.[1].Split(',').[0] else "?")
        true
    with ex ->
        if File.Exists outputPath then
            eprintfn "  ⚠ FX download failed (%s) — keeping %s from %s" ex.Message outputPath (File.GetLastWriteTime(outputPath).ToString "yyyy-MM-dd")
            true
        else
            eprintfn "  FX download failed and there is no previous file: %s" ex.Message
            false

let private runTickersDownload (apiKey: string) (outputPath: string) : bool =
    printfn "Downloading reference tickers from Polygon (CS, ADRC, ETF, ETN, ETV, ETS)..."
    use httpClient = new HttpClient()
    use cts = new CancellationTokenSource()
    let result =
        downloadAllReferenceTickers httpClient apiKey cts.Token
        |> Async.RunSynchronously
    match result with
    | Ok rows ->
        printfn ""
        printfn "Downloaded %d reference tickers" rows.Length
        // Names may contain commas, so we RFC-4180-quote them.
        use writer = new StreamWriter(outputPath)
        writer.WriteLine("ticker,name,type")
        for (ticker, name, typ) in rows do
            writer.WriteLine($"{csvQuote ticker},{csvQuote name},{csvQuote typ}")
        printfn "Saved tickers to %s" (Path.GetFullPath outputPath)
        true
    | Error msg ->
        eprintfn "Error downloading tickers: %s" msg
        false

/// THE TICKER ERAS (2026-11-28, TickerEras.fs): for every REUSED symbol — one with a CS/ADRC row and a non-CS row in
/// the reference (`tickersCsv` and the previous v2 build's ticker_reference) — the type it had on the days it traded,
/// from Massive's point-in-time ticker details, -> `outputPath` (ticker,type,name,from_date,to_date; an empty to_date =
/// still listed). The runs of bars come from the previous v2 build's daily_adjusted (a day stale: the newest days are
/// the current listing's, which is asked for today directly).
let private runTickerEras (apiKey: string) (tickersCsv: string) (v2Dir: string) (outputPath: string) : bool =
    try
        let q (p: string) = Path.GetFullPath(p).Replace("'", "''")
        let prevRef = Path.Combine(v2Dir, "ticker_reference.parquet")
        let prevDaily = Path.Combine(v2Dir, "daily_adjusted.parquet")
        use conn = new DuckDB.NET.Data.DuckDBConnection("Data Source=:memory:")
        conn.Open()
        let rows (sql: string) (read: Data.IDataRecord -> 'T) =
            use cmd = conn.CreateCommand()
            cmd.CommandText <- sql
            cmd.UseStreamingMode <- true
            use r = cmd.ExecuteReader()
            [ while r.Read() do yield read r ]
        let refs =
            $"SELECT ticker, type FROM ({tickersSource (q tickersCsv)})"
            + (if File.Exists prevRef then $" UNION ALL SELECT ticker, type FROM '{q prevRef}'" else "")
        let reused =
            rows $"""SELECT ticker FROM ({refs}) GROUP BY ticker
                     HAVING bool_or(type IN ('CS','ADRC')) AND bool_or(type NOT IN ('CS','ADRC')) ORDER BY ticker"""
                 (fun r -> r.GetString 0)
        let runs =
            if not (File.Exists prevDaily) || reused.IsEmpty then Map.empty
            else
                let inList = reused |> List.map (fun t -> "'" + t.Replace("'", "''") + "'") |> String.concat ","
                rows $"""WITH a AS (SELECT ticker, date,
                                       CASE WHEN date - lag(date) OVER (PARTITION BY ticker ORDER BY date) > 45 THEN 1 ELSE 0 END AS b
                                FROM '{q prevDaily}' WHERE ticker IN ({inList})),
                          e AS (SELECT ticker, date, sum(b) OVER (PARTITION BY ticker ORDER BY date) AS run FROM a)
                         SELECT ticker, min(date), max(date) FROM e GROUP BY ticker, run ORDER BY ticker, 2"""
                     (fun r -> r.GetString 0, DateOnly.FromDateTime(r.GetDateTime 1), DateOnly.FromDateTime(r.GetDateTime 2))
                |> List.groupBy (fun (t, _, _) -> t)
                |> List.map (fun (t, xs) -> t, xs |> List.map (fun (_, a, b) -> a, b))
                |> Map.ofList
        printfn "Ticker eras: %d reused symbols, %d runs of bars" reused.Length (runs |> Map.toSeq |> Seq.sumBy (snd >> List.length))
        use http = new HttpClient()
        let today = DateOnly.FromDateTime DateTime.Today
        let eras =
            reused
            |> List.collect (fun t ->
                (TickerEras.erasOf http apiKey t (runs |> Map.tryFind t |> Option.defaultValue []) today CancellationToken.None).GetAwaiter().GetResult())
        let iso (d: DateOnly) = d.ToString("yyyy-MM-dd", Globalization.CultureInfo.InvariantCulture)
        use writer = new StreamWriter(outputPath)
        writer.WriteLine "ticker,type,name,from_date,to_date"
        for e in eras do
            writer.WriteLine($"{csvQuote e.Ticker},{csvQuote e.Type},{csvQuote e.Name},{iso e.From},{e.To |> Option.map iso |> Option.defaultValue String.Empty}")
        let notStock = eras |> List.filter (fun e -> e.Type <> "CS" && e.Type <> "ADRC" && e.Type <> "?")
        printfn "Saved %d eras (%d not a stock) to %s" eras.Length notStock.Length (Path.GetFullPath outputPath)
        true
    with ex ->
        eprintfn "Ticker eras failed: %s" ex.Message
        false

/// ⭐ SHARES OUTSTANDING (2026-12-15, SharesOutstanding.fs): every stock that traded on the previous v2 build's last day
/// (CS / ADRC in `tickersCsv`), its count as known on `asOf` -> `outDir`/<asOf>.csv (ticker,as_of,shares; an empty shares =
/// Massive has none). The live news systems' market cap (the contract long's deal-size rule) reads it from data v2's
/// `shares_outstanding` instead of a REST call when a release lands. A day already fetched is kept. NOT FATAL: the Oms runs
/// without it (the rule then keeps the trade), so a failure only warns — a file with > 5 % failed tickers is not written.
let private runSharesOutstanding (apiKey: string) (tickersCsv: string) (v2Dir: string) (asOf: DateOnly) (outDir: string) =
    try
        let out = Path.Combine(outDir, asOf.ToString("yyyy-MM-dd", Globalization.CultureInfo.InvariantCulture) + ".csv")
        let prevDaily = Path.Combine(v2Dir, "daily_adjusted.parquet")
        if File.Exists out then printfn "  %s exists: kept" out
        elif not (File.Exists prevDaily) then printfn "  no previous v2 build (%s): skipped" prevDaily
        else
            let q (p: string) = Path.GetFullPath(p).Replace("'", "''")
            let tickers =
                use conn = new DuckDB.NET.Data.DuckDBConnection("Data Source=:memory:")
                conn.Open()
                use cmd = conn.CreateCommand()
                cmd.CommandText <-
                    $"""SELECT DISTINCT d.ticker FROM '{q prevDaily}' d
                        SEMI JOIN (SELECT ticker FROM ({tickersSource (q tickersCsv)}) WHERE type IN ('CS','ADRC')) r USING (ticker)
                        WHERE d.date = (SELECT max(date) FROM '{q prevDaily}') ORDER BY 1"""
                cmd.UseStreamingMode <- true   // 🛑 CLAUDE.md: mandatory on every reader (2026-08-27 OOM)
                use r = cmd.ExecuteReader()
                [| while r.Read() do yield r.GetString 0 |]
            let sw = Diagnostics.Stopwatch.StartNew()
            use http = new HttpClient(Timeout = TimeSpan.FromSeconds 30.0)
            let answers = (SharesOutstanding.fetchAll http apiKey asOf 64 tickers CancellationToken.None).GetAwaiter().GetResult()
            let failed = answers |> Array.choose (function t, SharesOutstanding.Failed e -> Some (t, e) | _ -> None)
            let found = answers |> Array.filter (function _, SharesOutstanding.Shares v -> Double.IsFinite v | _ -> false) |> Array.length
            printfn "  %d tickers in %.0f s: a count for %d, none for %d, failed %d" tickers.Length sw.Elapsed.TotalSeconds found
                (answers.Length - found - failed.Length) failed.Length
            for (t, e) in failed |> Array.truncate 5 do eprintfn "    failed %s: %s" t e
            if float failed.Length > 0.05 * float (max 1 tickers.Length) then
                eprintfn "  ⚠ shares outstanding: %d of %d failed — not written (the Oms keeps the previous day's)" failed.Length tickers.Length
            else
                Directory.CreateDirectory outDir |> ignore
                let tmp = out + ".tmp"
                do
                    use w = new StreamWriter(tmp)
                    w.WriteLine "ticker,as_of,shares"
                    let day = asOf.ToString("yyyy-MM-dd", Globalization.CultureInfo.InvariantCulture)
                    for (t, a) in answers do
                        match a with
                        | SharesOutstanding.Shares v when Double.IsFinite v ->
                            w.WriteLine($"{csvQuote t},{day},{v.ToString(Globalization.CultureInfo.InvariantCulture)}")
                        | _ -> w.WriteLine($"{csvQuote t},{day},")
                File.Move(tmp, out, true)
                printfn "  saved %s" (Path.GetFullPath out)
    with ex ->
        eprintfn "  ⚠ shares outstanding failed (not fatal): %s" ex.Message

/// ⭐ QUARTERLY REVENUE (2026-12-17, QuarterlyRevenue.fs): every quarterly income statement FILED in the 2 years before
/// `asOf`, one row per ticker it names -> `outDir`/quarterly_revenue.csv (ticker,period_end,filing_date,revenue; an empty
/// revenue = the statement states none), REWRITTEN whole each day (one request, ~3 s). The live sales-breakout long
/// (research §36d) reads the last 4 quarters filed before the release day from data v2's `quarterly_revenue`. NOT FATAL:
/// the Oms runs without it (no 4 quarters = no sales breakout), so a failure only warns and keeps the previous file.
let private runQuarterlyRevenue (apiKey: string) (asOf: DateOnly) (outDir: string) =
    try
        let since = asOf.AddDays -730
        let sw = Diagnostics.Stopwatch.StartNew()
        use http = new HttpClient(Timeout = TimeSpan.FromSeconds 120.0)
        let rows = (QuarterlyRevenue.fetchSince http apiKey since CancellationToken.None).GetAwaiter().GetResult()
        let tickers = rows |> Array.distinctBy (fun r -> r.Ticker) |> Array.length
        printfn "  %d quarters of %d tickers filed since %s, in %.1f s" rows.Length tickers (since.ToString "yyyy-MM-dd") sw.Elapsed.TotalSeconds
        if rows.Length < 10000 then
            eprintfn "  ⚠ quarterly revenue: only %d rows — not written (the Oms keeps the previous file)" rows.Length
        else
            Directory.CreateDirectory outDir |> ignore
            let out = Path.Combine(outDir, "quarterly_revenue.csv")
            let tmp = out + ".tmp"
            do
                use w = new StreamWriter(tmp)
                w.WriteLine "ticker,period_end,filing_date,revenue"
                let inv = Globalization.CultureInfo.InvariantCulture
                for r in rows do
                    let rev = if Double.IsFinite r.Revenue then r.Revenue.ToString inv else ""
                    let day (d: DateOnly) = d.ToString("yyyy-MM-dd", inv)
                    w.WriteLine(csvQuote r.Ticker + "," + day r.PeriodEnd + "," + day r.FilingDate + "," + rev)
            File.Move(tmp, out, true)
            printfn "  saved %s" (Path.GetFullPath out)
    with ex ->
        eprintfn "  ⚠ quarterly revenue failed (not fatal): %s" ex.Message

let private handleBackfillDaily (config: MassiveConfig) (args: ParseResults<BackfillDailyArgs>) =

    ensureDataDir ()
    let dbPath = args.GetResult(BackfillDailyArgs.Database, defaultValue = "data/trading.db")
    let parallelism = args.GetResult(BackfillDailyArgs.Parallelism, defaultValue = 12)
    let endDate =
        args.TryGetResult BackfillDailyArgs.End_Date
        |> Option.map DateTime.Parse
        |> Option.defaultValue DateTime.Now.Date

    // Resume point: the day after the newest date already in daily_prices. On a
    // fresh database, go back to the START OF THE ARCHIVE (user 2026-08-08) —
    // a rolling 5-year default would silently bootstrap a truncated history, and
    // split_adjusted_prices needs the full span. Days before the plan's
    // entitlement window answer 403 and are reported as skipped, not fatal.
    let startDate =
        match args.TryGetResult BackfillDailyArgs.Start_Date with
        | Some d -> DateTime.Parse d
        | None when args.Contains BackfillDailyArgs.V2_Only ->
            // no trading.db on the VPS: the newest downloaded day file is the resume point
            let days = if Directory.Exists "data/daily_aggregates" then Directory.GetFiles("data/daily_aggregates", "*.csv.gz") else [||]
            if days.Length = 0 then datasetStart
            else (days |> Array.map (fun f -> DateTime.Parse(Path.GetFileName(f).Substring(0, 10))) |> Array.max).AddDays 1.0
        | None ->
            if File.Exists dbPath then
                use conn = openConnection dbPath
                match getDateRange conn with
                | Some (_, maxDate) -> maxDate.AddDays 1.0
                | None -> datasetStart
            else datasetStart

    printfn "=== backfill-daily ==="
    printfn "  aggregates : %s -> %s (parallelism %d)" (formatDate startDate) (formatDate endDate) parallelism
    let eventsSince = args.TryGetResult BackfillDailyArgs.Events_Since_Days
    match eventsSince with
    | Some n -> printfn "  splits/divs: the last %d days to the end date, on top of the existing files (--events-since-days)" n
    | None -> printfn "  splits/divs: FULL RANGE (whole-file rewrite — see docs/massive_cli_gotchas.md)"
    printfn "  database   : %s" (Path.GetFullPath dbPath)
    printfn ""

    let mutable ok = true

    // --- 1. daily aggregates (per-day files, skip-if-exists — safe & incremental)
    let aggDir = "data/daily_aggregates"
    let dayFile (d: DateTime) = Path.Combine(aggDir, d.ToString("yyyy-MM-dd") + ".csv.gz")
    let restMarker (d: DateTime) = Path.Combine(aggDir, d.ToString("yyyy-MM-dd") + ".rest")
    let tempDir = defaultBulkTempDir ()

    // --- 1a. a day filled from REST earlier (step 1b) gets its flat file once Massive has posted it
    let restDays =
        if Directory.Exists aggDir then
            Directory.GetFiles(aggDir, "*.rest") |> Array.map (fun f -> DateTime.Parse(Path.GetFileNameWithoutExtension f)) |> Array.sort
        else [||]
    if restDays.Length > 0 then
        printfn "[1a]  %d day(s) filled from REST: their flat files" restDays.Length
        use client = createS3Client config.S3AccessKey config.S3SecretKey
        let stage = Path.Combine(tempDir, "daily_aggregates_rest_swap")
        for d in restDays do
            if Directory.Exists stage then Directory.Delete(stage, true)
            Directory.CreateDirectory stage |> ignore
            let r = S3Download.downloadDailyAggregates client d d stage tempDir 1 1 None CancellationToken.None |> Async.RunSynchronously
            let posted = Path.Combine(stage, Path.GetFileName(dayFile d))
            match r with
            | [ Downloaded _ ] when File.Exists posted ->
                File.Move(posted, dayFile d, true)
                File.Delete(restMarker d)
                printfn "  %s: the flat file replaces the REST bars" (formatDate d)
            | _ -> printfn "  %s: no flat file yet — the REST bars stay" (formatDate d)
        if Directory.Exists stage then Directory.Delete(stage, true)

    if startDate > endDate then
        printfn "[1/6] daily aggregates: already current through %s — nothing to fetch." (formatDate endDate)
    else
        printfn "[1/6] daily aggregates %s -> %s" (formatDate startDate) (formatDate endDate)
        use client = createS3Client config.S3AccessKey config.S3SecretKey
        use cts = new CancellationTokenSource()
        let results =
            S3Download.downloadDailyAggregates client startDate endDate "data/daily_aggregates"
                tempDir parallelism 1 (Some S3Download.consoleProgress) cts.Token
            |> Async.RunSynchronously
        // 404s are holidays and already counted as Skipped. 403s are days before
        // the plan's entitlement window (e.g. the 10-year limit on Developer) —
        // expected on a from-scratch backfill, so they are reported, not fatal.
        // Any OTHER failure IS fatal: a silently missing day truncates history.
        let isForbidden (m: string) = m.Contains "Forbidden"
        let allFailed = results |> List.choose (function Failed (d, m) -> Some (d, m) | _ -> None)
        let entitlement, failed = allFailed |> List.partition (snd >> isForbidden)
        printfn "  downloaded %d, skipped %d, outside entitlement %d, failed %d"
            (results |> List.filter (function Downloaded _ -> true | _ -> false) |> List.length)
            (results |> List.filter (function Skipped _ -> true | _ -> false) |> List.length)
            entitlement.Length failed.Length
        if not entitlement.IsEmpty then
            let firstAllowed = entitlement |> List.map fst |> List.max
            printfn "  (403 before %s — outside this plan's history entitlement)" (formatDate firstAllowed)
        for (d, m) in failed |> List.truncate 5 do
            eprintfn "  FAILED %s: %s" (formatDate d) m

        // --- 1b. THE REST FALLBACK (2026-12-22): a recent day with no flat file yet (Massive posts them at a varying hour,
        // 02:09-05:17 ET seen, after the 03:30 backfill) is filled from REST grouped-daily — the same bars (GroupedDaily.fs) —
        // and marked `<D>.rest` for step 1a. Only days whose session has ENDED (before today in New York), and only the last
        // 10 days: a from-scratch backfill's days outside the plan's entitlement are not REST's business.
        let todayEt = GroupedDaily.todayEt ()
        let missing =
            [ let mutable d = max startDate (endDate.AddDays -10.0)
              while d <= endDate do
                  if d.DayOfWeek <> DayOfWeek.Saturday && d.DayOfWeek <> DayOfWeek.Sunday
                     && DateOnly.FromDateTime d < todayEt && not (File.Exists (dayFile d)) then yield d
                  d <- d.AddDays 1.0 ]
        if not missing.IsEmpty then
            printfn "[1b]  REST grouped-daily for %d day(s) with no flat file yet" missing.Length
            use http = new System.Net.Http.HttpClient(Timeout = TimeSpan.FromSeconds 120.0)
            for d in missing do
                match (GroupedDaily.fetch http config.ApiKey (DateOnly.FromDateTime d) CancellationToken.None).Result with
                | Ok (GroupedDaily.Bars bars) ->
                    GroupedDaily.write (dayFile d) (DateOnly.FromDateTime d) bars
                    File.WriteAllText(restMarker d, "")
                    printfn "  %s: %d tickers from REST (marked; the flat file replaces them once posted)" (formatDate d) bars.Length
                | Ok GroupedDaily.NoBars -> printfn "  %s: no bars (a market holiday)" (formatDate d)
                | Error e -> eprintfn "  %s: REST FAILED: %s" (formatDate d) e
        // a failure is fatal only where neither source delivered the day: a silently missing day truncates history
        if failed |> List.exists (fun (d, _) -> not (File.Exists (dayFile d))) then ok <- false

    // --- 2/3. splits + dividends: full-range (the CSVs rewritten whole), or with --events-since-days the recent range
    // on top of the existing files (production). The full range leads the calendar by a year (splits are announced
    // months ahead); the recent range ENDS AT THE END DATE (user 2026-10-29): the live Oms reads the events of the
    // trading day itself only (Reference.fs: dividends going ex on D, splits executing on D), never later ones.
    let recent = eventsSince.IsSome
    let refStart = match eventsSince with Some n -> endDate.AddDays(float -n) | None -> DateTime(2003, 1, 1)
    let refEnd = Some (if recent then endDate else endDate.AddYears 1)
    let rangeName = if recent then "recent" else "full range"
    printfn ""
    printfn "[2/6] splits (%s %s -> %s)" rangeName (formatDate refStart) (formatDate refEnd.Value)
    if not (runSplitsDownload config.ApiKey refStart refEnd recent) then ok <- false
    printfn ""
    printfn "[3/6] dividends (%s %s -> %s)" rangeName (formatDate refStart) (formatDate refEnd.Value)
    if not (runDividendsDownload config.ApiKey refStart refEnd recent) then ok <- false
    printfn "[3b]  FX rates (ECB) -> %s" fxRatesFile
    if not (runFxDownload fxRatesFile) then ok <- false

    // --- 4. reference tickers (CS/ADRC + ETF family, active AND delisted)
    printfn ""
    if args.Contains BackfillDailyArgs.Skip_Tickers then
        printfn "[4/6] reference tickers: SKIPPED (--skip-tickers)"
    else
        printfn "[4/6] reference tickers"
        if not (runTickersDownload config.ApiKey "data/tickers.csv") then ok <- false
        elif not (runTickerEras config.ApiKey "data/tickers.csv" (args.GetResult(BackfillDailyArgs.V2_Dir, defaultValue = "data/v2")) "data/ticker_eras.csv") then
            ok <- false

    // --- 5. shares outstanding as of the day before the end date (the live news systems' market cap; not fatal)
    printfn ""
    let asOf = DateOnly.FromDateTime(endDate.AddDays -1.0)
    if args.Contains BackfillDailyArgs.Skip_Tickers then
        printfn "[5/6] shares outstanding: SKIPPED (--skip-tickers)"
    else
        printfn "[5/6] shares outstanding as of %s" (asOf.ToString "yyyy-MM-dd")
        runSharesOutstanding config.ApiKey "data/tickers.csv" (args.GetResult(BackfillDailyArgs.V2_Dir, defaultValue = "data/v2")) asOf "data/shares_outstanding"

    // --- 6. quarterly revenue filed in the 2 years to the day before the end date (the sales-breakout long; not fatal)
    printfn ""
    if args.Contains BackfillDailyArgs.Skip_Tickers then
        printfn "[6/6] quarterly revenue: SKIPPED (--skip-tickers)"
    else
        printfn "[6/6] quarterly revenue filed to %s" (asOf.ToString "yyyy-MM-dd")
        runQuarterlyRevenue config.ApiKey asOf "data/quarterly_revenue"

    // --- ingest + materialize
    printfn ""
    if args.Contains BackfillDailyArgs.Skip_Ingest then
        printfn "ingest: SKIPPED (--skip-ingest)"
    elif not ok then
        eprintfn "ingest: SKIPPED — a download step failed; fix it and re-run (downloads resume)."
        exit 1
    else
        let v2Dir = args.GetResult(BackfillDailyArgs.V2_Dir, defaultValue = "data/v2")
        if not (args.Contains BackfillDailyArgs.V2_Only) then
            runIngest dbPath "data/daily_aggregates" "data/splits.csv" "data/dividends.csv" fxRatesFile "data/tickers.csv"
        if args.Contains BackfillDailyArgs.Skip_V2 then printfn "v2: SKIPPED (--skip-v2)"
        elif not (File.Exists (Path.Combine(v2Dir, "manifest.json"))) && not (args.Contains BackfillDailyArgs.V2_Only) then
            printfn "v2: %s not built yet — bootstrap it once with build-v2 --seed-tickers <v1 ticker_reference parquet>" v2Dir
        else
            printfn ""
            printfn "v2 build -> %s" v2Dir
            V2Build.build { RawDir = "data"; OutDir = v2Dir; MemoryLimit = "4GB"; TempDir = Some (Path.Combine(defaultBulkTempDir (), "v2_duck_tmp")); SeedTickers = None; Threads = args.TryGetResult BackfillDailyArgs.V2_Threads } |> ignore

    printfn ""
    printfn "=== backfill-daily %s ===" (if ok then "COMPLETE" else "FINISHED WITH ERRORS")
    if not ok then exit 1

let private handleBuildV2 (args: ParseResults<BuildV2Args>) =
    V2Build.build
        { RawDir = args.GetResult(BuildV2Args.Raw_Dir, defaultValue = "data")
          OutDir = args.GetResult(BuildV2Args.Out_Dir, defaultValue = "data/v2")
          MemoryLimit = args.GetResult(BuildV2Args.Memory_Limit, defaultValue = "4GB")
          TempDir = Some (args.GetResult(BuildV2Args.Temp_Dir, defaultValue = Path.Combine(defaultBulkTempDir (), "v2_duck_tmp")))
          SeedTickers = args.TryGetResult BuildV2Args.Seed_Tickers
          Threads = args.TryGetResult BuildV2Args.Threads }
    |> ignore

let private handleIngestData (args: ParseResults<IngestDataArgs>) =
    runIngest
        (args.TryGetResult IngestDataArgs.Database |> Option.defaultValue "data/trading.db")
        (args.TryGetResult IngestDataArgs.Csv_Dir |> Option.defaultValue "data/daily_aggregates")
        (args.TryGetResult IngestDataArgs.Splits_File |> Option.defaultValue "data/splits.csv")
        (args.TryGetResult IngestDataArgs.Dividends_File |> Option.defaultValue "data/dividends.csv")
        (args.TryGetResult IngestDataArgs.Fx_File |> Option.defaultValue fxRatesFile)
        (args.TryGetResult IngestDataArgs.Tickers_File |> Option.defaultValue "data/tickers.csv")

let private handleDownloadTickers (config: MassiveConfig) (args: ParseResults<DownloadTickersArgs>) =
    ensureDataDir ()

    let outputPath =
        args.TryGetResult DownloadTickersArgs.Output_File
        |> Option.defaultValue "data/tickers.csv"

    if not (runTickersDownload config.ApiKey outputPath) then exit 1

let private handleDownloadTickerEvents (config: MassiveConfig) (args: ParseResults<DownloadTickerEventsArgs>) =
    ensureDataDir ()
    let outputDir =
        args.TryGetResult DownloadTickerEventsArgs.Output_Dir
        |> Option.defaultValue "data/tickers/events"
    let parallelism = args.GetResult(DownloadTickerEventsArgs.Parallelism, defaultValue = 8)

    let tickers =
        match args.TryGetResult DownloadTickerEventsArgs.Tickers with
        | Some s ->
            s.Split(',')
            |> Array.map (fun t -> t.Trim())
            |> Array.filter (fun t -> t.Length > 0)
            |> Array.toList
        | None ->
            let dbPath =
                args.TryGetResult DownloadTickerEventsArgs.Database
                |> Option.defaultValue "data/trading.db"
            use conn = new DuckDB.NET.Data.DuckDBConnection($"Data Source={dbPath}")
            conn.Open()
            use cmd = conn.CreateCommand()
            cmd.CommandText <- "SELECT DISTINCT ticker FROM ticker_reference ORDER BY ticker"
            cmd.UseStreamingMode <- true   // 🛑 CLAUDE.md: mandatory on every reader (2026-08-27 OOM)
            use rdr = cmd.ExecuteReader()
            [ while rdr.Read() do yield rdr.GetString(0) ]

    printfn "Downloading events for %d tickers (parallelism=%d) -> %s"
        tickers.Length parallelism outputDir

    use httpClient = new HttpClient()
    httpClient.Timeout <- TimeSpan.FromSeconds(30.0)
    use cts = new CancellationTokenSource()

    let ok, notFound, failed =
        TickerEventsDownload.downloadAll httpClient config.ApiKey tickers outputDir parallelism cts.Token
        |> Async.AwaitTask
        |> Async.RunSynchronously

    printfn ""
    printfn "Done. ok=%d  not_found=%d  failed=%d" ok notFound failed
    if failed > 0 then
        eprintfn "WARNING: %d tickers failed -- re-run to retry (idempotent; skips existing files)." failed

let private handleRefreshViews (args: ParseResults<RefreshViewsArgs>) =
    let dbPath =
        args.TryGetResult RefreshViewsArgs.Database
        |> Option.defaultValue "data/trading.db"

    printfn "Refreshing views..."
    printfn "Database: %s" (Path.GetFullPath dbPath)

    use connection = openConnection dbPath
    // Make sure base tables (e.g. ticker_reference) exist before installing views
    // that reference them.
    initializeSchema connection
    let sw = System.Diagnostics.Stopwatch.StartNew()
    refreshViews connection
    sw.Stop()
    printfn "Refreshed views in %.2fs" sw.Elapsed.TotalSeconds

let private handleDownloadIntraday (config: MassiveConfig) (args: ParseResults<DownloadIntradayArgs>) =
    let startDateOpt = args.TryGetResult DownloadIntradayArgs.Start_Date |> Option.map DateTime.Parse
    let endDateOpt = args.TryGetResult DownloadIntradayArgs.End_Date |> Option.map DateTime.Parse

    // If end date is omitted, use start date (single day download)
    let (startDate, endDate) =
        match startDateOpt, endDateOpt with
        | Some s, Some e -> (s, e)
        | Some s, None -> (s, s)
        | None, Some e -> (e.AddDays(-7), e)
        | None, None -> let now = DateTime.Now in (now.AddDays(-7), now)

    let outputDir =
        args.TryGetResult DownloadIntradayArgs.Output_Dir
        |> Option.defaultValue "data/intraday"

    let parallelism = args.GetResult(DownloadIntradayArgs.Parallelism, defaultValue = 5)

    let timespan =
        match args.TryGetResult DownloadIntradayArgs.Timespan with
        | Some "second" -> AggregateTimespan.Second
        | Some "minute" | Some _ | None -> AggregateTimespan.Minute

    let timespanStr = timespan.ToApiString()

    // Determine ticker/date pairs to download
    let tickerDates =
        match args.TryGetResult DownloadIntradayArgs.Ticker with
        | Some ticker ->
            // Single ticker mode: download for date range
            let ticker = ticker.ToUpperInvariant()
            let days = getTradingDays startDate endDate
            days |> List.map (fun d -> (ticker, d))

        | None ->
            failwith "--ticker is required"

    if tickerDates.IsEmpty then
        printfn "No ticker/date pairs to download."
    else
        printfn ""
        printfn "Downloading %s aggregates for %d ticker/date pairs" timespanStr tickerDates.Length
        printfn "Date range: %s to %s" (formatDate startDate) (formatDate endDate)
        printfn "Output directory: %s" (Path.GetFullPath outputDir)
        printfn "Parallelism: %d" parallelism
        printfn ""

        Directory.CreateDirectory(outputDir) |> ignore

        use httpClient = new HttpClient()
        use cts = new CancellationTokenSource()

        let results =
            downloadIntradayBatch httpClient config.ApiKey outputDir tickerDates timespan parallelism (Some IntradayDownload.consoleProgress) cts.Token
            |> Async.RunSynchronously

        let downloaded = results |> List.filter (function IntradayDownloaded _ -> true | _ -> false) |> List.length
        let skipped = results |> List.filter (function IntradaySkipped _ -> true | _ -> false) |> List.length
        let failed = results |> List.filter (function IntradayFailed _ -> true | _ -> false) |> List.length

        printfn ""
        printfn "Download complete: %d downloaded, %d skipped, %d failed" downloaded skipped failed

let private handleDownloadTrades (config: MassiveConfig) (args: ParseResults<DownloadTradesArgs>) =
    let ticker =
        match args.TryGetResult DownloadTradesArgs.Ticker with
        | Some t -> t.ToUpperInvariant()
        | None -> failwith "Ticker is required. Use -t or --ticker to specify."

    let startDate =
        match args.TryGetResult DownloadTradesArgs.Start_Date with
        | Some d -> DateTime.Parse(d)
        | None -> failwith "Start date is required. Use -s or --start-date to specify."

    // If end date is omitted, use start date (single day download)
    let endDate =
        args.TryGetResult DownloadTradesArgs.End_Date
        |> Option.map DateTime.Parse
        |> Option.defaultValue startDate

    let outputDir =
        args.TryGetResult DownloadTradesArgs.Output_Dir
        |> Option.defaultValue "data/trades"

    let parallelism = args.GetResult(DownloadTradesArgs.Parallelism, defaultValue = 5)

    let days = getTradingDays startDate endDate
    let tickerDates = days |> List.map (fun d -> (ticker, d))

    if tickerDates.IsEmpty then
        printfn "No trading days in the specified range."
    else
        printfn "Downloading trades for %s" ticker
        printfn "Date range: %s to %s (%d days)" (formatDate startDate) (formatDate endDate) tickerDates.Length
        printfn "Output directory: %s" (Path.GetFullPath outputDir)
        printfn "Parallelism: %d" parallelism
        printfn ""

        Directory.CreateDirectory(outputDir) |> ignore

        use httpClient = new HttpClient()
        use cts = new CancellationTokenSource()

        let results =
            downloadTradesBatch httpClient config.ApiKey outputDir tickerDates parallelism (Some TradesDownload.consoleProgress) cts.Token
            |> Async.RunSynchronously

        let downloaded = results |> List.filter (function TradesDownloaded _ -> true | _ -> false) |> List.length
        let skipped = results |> List.filter (function TradesSkipped _ -> true | _ -> false) |> List.length
        let failed = results |> List.filter (function TradesFailed _ -> true | _ -> false) |> List.length

        printfn ""
        printfn "Download complete: %d downloaded, %d skipped, %d failed" downloaded skipped failed

let private handleDownloadTradesFromJson (config: MassiveConfig) (args: ParseResults<DownloadTradesFromJsonArgs>) =
    let inputFile =
        match args.TryGetResult DownloadTradesFromJsonArgs.Input_File with
        | Some p -> p
        | None -> failwith "Input file is required. Use -i or --input-file to specify."

    let outputDir =
        args.TryGetResult DownloadTradesFromJsonArgs.Output_Dir
        |> Option.defaultValue "data/trades"

    let parallelism = args.GetResult(DownloadTradesFromJsonArgs.Parallelism, defaultValue = 10)

    if not (File.Exists inputFile) then
        failwithf "Input file does not exist: %s" inputFile

    let jsonText = File.ReadAllText inputFile
    let doc = System.Text.Json.JsonDocument.Parse(jsonText)

    let pairs =
        [ for el in doc.RootElement.EnumerateArray() do
            let ticker = el.GetProperty("ticker").GetString().ToUpperInvariant()
            let dateStr = el.GetProperty("date").GetString()
            let date = DateTime.Parse(dateStr)
            yield ticker, date ]
        |> List.distinct
        // Most recent first
        |> List.sortByDescending snd

    let existing, toDownload =
        pairs
        |> List.partition (fun (ticker, date) ->
            let path = Path.Combine(outputDir, ticker, date.ToString("yyyy-MM-dd") + ".parquet")
            File.Exists path)

    printfn "Input file: %s" inputFile
    printfn "Output directory: %s" (Path.GetFullPath outputDir)
    printfn "Parallelism: %d" parallelism
    printfn "Total pairs: %d (already downloaded: %d, to download: %d)"
        pairs.Length existing.Length toDownload.Length
    printfn ""

    if toDownload.IsEmpty then
        printfn "Nothing to download."
    else
        Directory.CreateDirectory(outputDir) |> ignore
        use httpClient = new HttpClient()
        use cts = new CancellationTokenSource()

        let results =
            downloadTradesBatch httpClient config.ApiKey outputDir toDownload parallelism (Some TradesDownload.consoleProgress) cts.Token
            |> Async.RunSynchronously

        let downloaded = results |> List.filter (function TradesDownloaded _ -> true | _ -> false) |> List.length
        let skipped = results |> List.filter (function TradesSkipped _ -> true | _ -> false) |> List.length
        let failed = results |> List.filter (function TradesFailed _ -> true | _ -> false) |> List.length

        printfn ""
        printfn "Download complete: %d downloaded, %d skipped, %d failed" downloaded skipped failed

let private handleDownloadQuotes (config: MassiveConfig) (args: ParseResults<DownloadQuotesArgs>) =
    let ticker =
        match args.TryGetResult DownloadQuotesArgs.Ticker with
        | Some t -> t.ToUpperInvariant()
        | None -> failwith "Ticker is required. Use -t or --ticker to specify."

    let startDate =
        match args.TryGetResult DownloadQuotesArgs.Start_Date with
        | Some d -> DateTime.Parse(d)
        | None -> failwith "Start date is required. Use -s or --start-date to specify."

    let endDate =
        args.TryGetResult DownloadQuotesArgs.End_Date
        |> Option.map DateTime.Parse
        |> Option.defaultValue startDate

    let outputDir =
        args.TryGetResult DownloadQuotesArgs.Output_Dir
        |> Option.defaultValue "data/quotes"

    let parallelism = args.GetResult(DownloadQuotesArgs.Parallelism, defaultValue = 5)
    let prettyPrint = args.Contains DownloadQuotesArgs.Pretty

    let days = getTradingDays startDate endDate
    let tickerDates = days |> List.map (fun d -> (ticker, d))

    if tickerDates.IsEmpty then
        printfn "No trading days in the specified range."
    else
        printfn "Downloading quotes for %s" ticker
        printfn "Date range: %s to %s (%d days)" (formatDate startDate) (formatDate endDate) tickerDates.Length
        printfn "Output directory: %s" (Path.GetFullPath outputDir)
        printfn "Parallelism: %d" parallelism
        if prettyPrint then printfn "Pretty print: enabled"
        printfn ""

        Directory.CreateDirectory(outputDir) |> ignore

        use httpClient = new HttpClient()
        use cts = new CancellationTokenSource()

        let results =
            downloadQuotesBatch httpClient config.ApiKey outputDir tickerDates prettyPrint parallelism (Some QuotesDownload.consoleProgress) cts.Token
            |> Async.RunSynchronously

        let downloaded = results |> List.filter (function QuotesDownloaded _ -> true | _ -> false) |> List.length
        let skipped = results |> List.filter (function QuotesSkipped _ -> true | _ -> false) |> List.length
        let failed = results |> List.filter (function QuotesFailed _ -> true | _ -> false) |> List.length

        printfn ""
        printfn "Download complete: %d downloaded, %d skipped, %d failed" downloaded skipped failed

let private handleDownloadNews (config: MassiveConfig) (args: ParseResults<DownloadNewsArgs>) =
    let ticker =
        match args.TryGetResult DownloadNewsArgs.Ticker with
        | Some t -> t.ToUpperInvariant()
        | None -> failwith "Ticker is required. Use -t or --ticker to specify."

    let endDateOpt = args.TryGetResult DownloadNewsArgs.End_Date |> Option.map DateTime.Parse
    let startDateOpt = args.TryGetResult DownloadNewsArgs.Start_Date |> Option.map DateTime.Parse

    let (startDate, endDate) =
        match startDateOpt, endDateOpt with
        | Some s, Some e -> (s, e)
        | Some s, None -> (s, s)
        | None, Some e -> (e.AddDays(-7), e)
        | None, None -> failwith "Either start date or end date is required."

    let outputDir =
        args.TryGetResult DownloadNewsArgs.Output_Dir
        |> Option.defaultValue "data/news"

    let parallelism = args.GetResult(DownloadNewsArgs.Parallelism, defaultValue = 5)

    let days = getTradingDays startDate endDate
    let tickerDates = days |> List.map (fun d -> (ticker, d))

    if tickerDates.IsEmpty then
        printfn "No trading days in the specified range."
    else
        printfn "Downloading news for %s" ticker
        printfn "Date range: %s to %s (%d days)" (formatDate startDate) (formatDate endDate) tickerDates.Length
        printfn "Output directory: %s" (Path.GetFullPath outputDir)
        printfn ""

        Directory.CreateDirectory(outputDir) |> ignore

        use httpClient = new HttpClient()
        use cts = new CancellationTokenSource()

        let results =
            downloadNewsBatch httpClient config.ApiKey outputDir tickerDates parallelism (Some NewsDownload.consoleProgress) cts.Token
            |> Async.RunSynchronously

        let downloaded = results |> List.filter (function NewsDownloaded _ -> true | _ -> false) |> List.length
        let skipped = results |> List.filter (function NewsSkipped _ -> true | _ -> false) |> List.length
        let failed = results |> List.filter (function NewsFailed _ -> true | _ -> false) |> List.length

        printfn ""
        printfn "Download complete: %d downloaded, %d skipped, %d failed" downloaded skipped failed

/// One-shot migration: walk data/trades/*/*.json, rewrite each file as a
/// zstd-compressed Parquet sibling, then delete the source JSON on success.
/// Idempotent: files with a matching .parquet are skipped, so interrupted
/// runs can simply be re-invoked. Uses DuckDB's native read_json -> COPY
/// TO Parquet path, which is the fastest JSON->Parquet pipeline available
/// and sidesteps .NET's 2GB string limit on the large files (e.g. BATL,
/// BYND) that wouldn't round-trip through System.Text.Json.
let private handleBuildMinuteBars (args: ParseResults<BuildMinuteBarsArgs>) =
    let defaults = MinuteBarsBuild.defaultOptions ()
    let opts : MinuteBarsBuild.BuildOptions = {
        InputDir = args.GetResult(BuildMinuteBarsArgs.Input_Dir, defaultValue = defaults.InputDir)
        OutputDir = args.GetResult(BuildMinuteBarsArgs.Output_Dir, defaultValue = defaults.OutputDir)
        StartDate = args.TryGetResult BuildMinuteBarsArgs.Start_Date
        EndDate = args.TryGetResult BuildMinuteBarsArgs.End_Date
        Parallelism = args.GetResult(BuildMinuteBarsArgs.Parallelism, defaultValue = defaults.Parallelism)
        Force = args.Contains BuildMinuteBarsArgs.Force
    }
    MinuteBarsBuild.buildAll opts

[<EntryPoint>]
let main argv =
    let parser = ArgumentParser.Create<Arguments>(programName = "TradingEdge")

    try
        let results = parser.ParseCommandLine(inputs = argv, raiseOnUsage = true)

        // the Massive keys (massive_api_key, massive_s3_access_key, massive_s3_secret_key; JSON, mode 600) live outside
        // the repo since 2026-09-29 — the same file on the home PC and the VPS
        let configPath = Path.Combine(Environment.GetFolderPath Environment.SpecialFolder.UserProfile, ".config", "massive", "credentials")

        for result in results.GetAllResults() do
            match result with
            | Download_Bulk args ->
                let config = loadConfigOrFail configPath
                handleDownloadBulk config args
            | Download_Bulk_Minute args ->
                let config = loadConfigOrFail configPath
                handleDownloadBulkMinute config args
            | Download_Bulk_Trades args ->
                let config = loadConfigOrFail configPath
                handleDownloadBulkTrades config args
            | Backfill_Daily args ->
                let config = loadConfigOrFail configPath
                handleBackfillDaily config args
            | Download_Splits args ->
                let config = loadConfigOrFail configPath
                handleDownloadSplits config args
            | Download_Dividends args ->
                let config = loadConfigOrFail configPath
                handleDownloadDividends config args
            | Download_Intraday args ->
                let config = loadConfigOrFail configPath
                handleDownloadIntraday config args
            | Download_Trades args ->
                let config = loadConfigOrFail configPath
                handleDownloadTrades config args
            | Download_Trades_From_Json args ->
                let config = loadConfigOrFail configPath
                handleDownloadTradesFromJson config args
            | Download_Quotes args ->
                let config = loadConfigOrFail configPath
                handleDownloadQuotes config args
            | Download_News args ->
                let config = loadConfigOrFail configPath
                handleDownloadNews config args
            | Ingest_Data args ->
                handleIngestData args
            | Build_V2 args ->
                handleBuildV2 args
            | Refresh_Views args ->
                handleRefreshViews args
            | Download_Tickers args ->
                let config = loadConfigOrFail configPath
                handleDownloadTickers config args
            | Build_Minute_Bars args ->
                handleBuildMinuteBars args
            | Download_Ticker_Events args ->
                let config = loadConfigOrFail configPath
                handleDownloadTickerEvents config args

        0
    with
    | :? ArguParseException as ex ->
        printfn "%s" ex.Message
        1
    | ex ->
        printfn "Error: %s" ex.Message
        1
