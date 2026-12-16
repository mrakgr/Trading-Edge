module TradingEdge.V2Build

// =============================================================================
// DATA v2 (user, 2026-09-29): the daily data as PARQUET, built from the raw
// downloaded files alone — no trading.db. Research (at home) and production
// (on the VPS) run this same command, so both get the same bytes from the same
// code; trading.db (v1) stays for the legacy systems.
//
//   raw files (data/daily_aggregates/*.csv.gz, data/splits.csv, data/dividends.csv, data/fx/eurofxref-hist.csv, data/tickers.csv,
//    data/ticker_eras.csv)
//     -> a SCRATCH DuckDB file (disk, not RAM: 50M rows must fit an 8 GB VPS)
//        daily_prices / splits / dividends  = Database.*Source (the v1 ingest's own SQL)
//        ticker_reference                   = the previous v2 list UPSERTED with tickers.csv (v1 never
//                                             deletes a ticker: the API drops delisted/reclassified names,
//                                             and the research universe must keep their history)
//        ticker_eras                        = data/ticker_eras.csv (backfill-daily, TickerEras.fs): a REUSED symbol's
//                                             type by date (RAM: a SPAC, then since 2026-06-24 a 2X ETF)
//        ticker_types                       = THE DATED TYPE every reader joins on (ticker, date): the eras over
//                                             ticker_reference, one row per day (see the CREATE below)
//        shares_outstanding                 = data/shares_outstanding/*.csv (backfill-daily's [5/5], SharesOutstanding.fs):
//                                             (ticker, as_of, shares) per fetched day — the live news systems' market cap;
//                                             empty until the first fetch
//        quarterly_revenue                  = data/quarterly_revenue/quarterly_revenue.csv (backfill-daily's [6/6],
//                                             QuarterlyRevenue.fs): (ticker, period_end, filing_date, revenue) of every
//                                             quarterly statement filed in the 2 years before — the live sales-breakout
//                                             long's last 4 quarters; empty until the first fetch
//        split_corrections, daily_adjusted  = sql/schema/materialized/02_, 03_ UNCHANGED
//     -> <out>.building/*.parquet + manifest.json -> swapped in as <out>/ (the old one kept as <out>.prev/)
//
// The whole set is rebuilt every run, as v1 rebuilds daily_adjusted: splits and dividends are
// corrected retroactively and n / cum_div are cumulative, so an append would leave old rows stale.
// Guards: duplicate keys refuse (v1's primary keys would have caught them); splits / dividends
// shrinking > 10 % against the previous build refuse (v1's replaceFromCsv guard).
// =============================================================================

open System
open System.IO
open System.Security.Cryptography
open System.Text.Json
open DuckDB.NET.Data
open TradingEdge.Database

type V2Config =
    { RawDir: string                 // holds daily_aggregates/, splits.csv, dividends.csv, tickers.csv
      OutDir: string                 // e.g. data/v2
      MemoryLimit: string            // DuckDB memory_limit, e.g. "4GB"
      Threads: int option            // DuckDB threads (default: all cores); the RSS grows with it beyond memory_limit
      TempDir: string option         // DuckDB spill directory
      SeedTickers: string option }   // the FIRST build's ticker_reference (a parquet exported from v1)

/// the tables a v2 build writes, in the order they are written
let tables = [ "daily_prices"; "splits"; "dividends"; "ticker_reference"; "ticker_eras"; "ticker_types"; "split_corrections"; "daily_adjusted"
               "shares_outstanding"; "quarterly_revenue" ]

let private sortKey = function
    | "daily_prices" | "daily_adjusted" -> "ticker, date"
    | "splits" | "dividends" -> "id"
    | "ticker_reference" -> "ticker, type"
    | "ticker_eras" | "ticker_types" -> "ticker, from_date"
    | "shares_outstanding" -> "ticker, as_of"
    | "quarterly_revenue" -> "ticker, period_end, filing_date"
    | _ -> "ticker, execution_date"

let private exec (c: DuckDBConnection) (sql: string) =
    use cmd = c.CreateCommand()
    cmd.CommandText <- sql
    cmd.ExecuteNonQuery() |> ignore

let private scalar<'T> (c: DuckDBConnection) (sql: string) : 'T =
    use cmd = c.CreateCommand()
    cmd.CommandText <- sql
    match cmd.ExecuteScalar() with
    | null -> Unchecked.defaultof<'T>
    | v -> Convert.ChangeType(v, typeof<'T>) :?> 'T

let private sha256 (path: string) =
    use f = File.OpenRead path
    Convert.ToHexString(SHA256.HashData f).ToLowerInvariant()

let private q (p: string) = Path.GetFullPath(p).Replace("'", "''")

/// the previous build's row count of a table (the shrink guard), from its manifest
let private previousCount (outDir: string) (table: string) : int64 option =
    let m = Path.Combine(outDir, "manifest.json")
    if not (File.Exists m) then None
    else
        use doc = JsonDocument.Parse(File.ReadAllText m)
        match doc.RootElement.TryGetProperty "rows" with
        | true, rows ->
            match rows.TryGetProperty table with
            | true, v -> Some (v.GetInt64())
            | _ -> None
        | _ -> None

let build (cfg: V2Config) : int =
    let sw = Diagnostics.Stopwatch.StartNew()
    let say (s: string) = printfn "[%6.1f s] %s" sw.Elapsed.TotalSeconds s
    let dailyGlob = Path.Combine(cfg.RawDir, "daily_aggregates", "*.csv.gz")
    let splitsCsv = Path.Combine(cfg.RawDir, "splits.csv")
    let dividendsCsv = Path.Combine(cfg.RawDir, "dividends.csv")
    let fxCsv = Path.Combine(cfg.RawDir, "fx", "eurofxref-hist.csv")   // the dividends' USD conversion (Database.dividendsSource)
    let tickersCsv = Path.Combine(cfg.RawDir, "tickers.csv")
    let erasCsv = Path.Combine(cfg.RawDir, "ticker_eras.csv")        // backfill-daily's [4/4] (TickerEras.fs)
    for f in [ splitsCsv; dividendsCsv; fxCsv; tickersCsv; erasCsv ] do
        if not (File.Exists f) then failwithf "v2: missing raw input %s" f
    let dayFiles = Directory.GetFiles(Path.Combine(cfg.RawDir, "daily_aggregates"), "*.csv.gz") |> Array.sort
    if dayFiles.Length = 0 then failwithf "v2: no day aggregates under %s" (Path.Combine(cfg.RawDir, "daily_aggregates"))
    let previousTickers = Path.Combine(cfg.OutDir, "ticker_reference.parquet")
    let tickerBase =
        if File.Exists previousTickers then previousTickers
        else
            match cfg.SeedTickers with
            | Some s when File.Exists s -> s
            | Some s -> failwithf "v2: --seed-tickers %s does not exist" s
            | None -> failwithf "v2: the first build needs --seed-tickers (v1's ticker_reference exported to parquet): tickers.csv alone has lost delisted names"

    let staging = cfg.OutDir.TrimEnd('/') + ".building"
    if Directory.Exists staging then Directory.Delete(staging, true)
    Directory.CreateDirectory staging |> ignore
    let scratch = Path.Combine(staging, "scratch.duckdb")
    say (sprintf "v2 build: %d day files (%s .. %s) -> %s" dayFiles.Length (Path.GetFileName dayFiles.[0]) (Path.GetFileName dayFiles.[dayFiles.Length - 1]) staging)

    let rows = Collections.Generic.Dictionary<string, int64>()
    do
        use c = new DuckDBConnection($"Data Source={scratch}")
        c.Open()
        exec c (sprintf "SET memory_limit='%s'" cfg.MemoryLimit)
        exec c "SET preserve_insertion_order=false"
        cfg.Threads |> Option.iter (fun n -> exec c (sprintf "SET threads=%d" n))
        cfg.TempDir |> Option.iter (fun t -> Directory.CreateDirectory t |> ignore; exec c (sprintf "SET temp_directory='%s'" (q t)))

        // a (ticker, date) carried by two day files: the file that OWNS that session wins. Known case: the 2019-08-12
        // file stamps 29 thin ETFs 2019-08-13 (28 of them also in the 08-13 file); v1's upsert kept the stray rows.
        exec c ("CREATE TABLE daily_prices_raw AS " + dailyPricesSourceWith true (q dailyGlob))
        let stray = scalar<int64> c "SELECT count(*) FROM daily_prices_raw WHERE date <> file_date"
        let dupKeys = scalar<int64> c "SELECT count(*) FROM (SELECT ticker, date FROM daily_prices_raw GROUP BY ALL HAVING count(*) > 1)"
        say (sprintf "day files: %d rows dated outside their file's session, %d (ticker, date) in two files (the owning file wins)" stray dupKeys)
        if stray > 1000L then failwithf "v2: %d rows dated outside their day file — a systematic change in the files, not a stray: look first" stray
        // only the stray rows are looked at (a window over all 50M rows does not fit 4 GB): a stray row loses to a
        // row of the same (ticker, date) from the owning file; a stray row alone keeps its stamped date, as in v1
        exec c """DELETE FROM daily_prices_raw r USING (
                      SELECT o.ticker, o.date FROM daily_prices_raw o
                      SEMI JOIN (SELECT ticker, date FROM daily_prices_raw WHERE date <> file_date) s USING (ticker, date)
                      WHERE o.date = o.file_date) owned
                  WHERE r.ticker = owned.ticker AND r.date = owned.date AND r.date <> r.file_date"""
        exec c "ALTER TABLE daily_prices_raw DROP COLUMN file_date"
        exec c "ALTER TABLE daily_prices_raw RENAME TO daily_prices"
        exec c ("CREATE TABLE splits AS " + splitsSource (q splitsCsv))
        exec c ("CREATE TABLE dividends AS " + dividendsSource (q dividendsCsv) (q fxCsv))
        let unrated = scalar<int64> c (sprintf "SELECT coalesce(sum(n), 0)::BIGINT FROM (%s)" (dividendsUnrated (q dividendsCsv) (q fxCsv)))
        say (sprintf "dividends: converted to USD; %d rows kept out with no ECB rate" unrated)
        // ticker_reference: the previous list, upserted with the snapshot (a duplicate row in the snapshot collapses)
        exec c ($"""CREATE TABLE ticker_reference AS
                    WITH snap AS (SELECT ticker, any_value(name) AS name, type FROM ({tickersSource (q tickersCsv)}) GROUP BY ticker, type)
                    SELECT ticker, name, type FROM snap
                    UNION ALL
                    SELECT p.ticker, p.name, p.type FROM '{q tickerBase}' p ANTI JOIN snap s USING (ticker, type)""")
        // ticker_eras: a REUSED symbol's type by date (to_date NULL = still listed; type '?' = Massive's old record
        // carries none) — daily_episodes_causal drops a reused symbol's days in a known non-stock era
        exec c ($"""CREATE TABLE ticker_eras AS
                    SELECT * FROM read_csv('{q erasCsv}', header = true, quote = '"', escape = '"',
                        columns = {{'ticker': 'VARCHAR', 'type': 'VARCHAR', 'name': 'VARCHAR', 'from_date': 'DATE', 'to_date': 'DATE'}})""")
        // ⭐ ticker_types (2026-11-28): THE DATED TYPE, one row per ticker per interval, the intervals of a ticker
        // non-overlapping and covering every day (0001-01-01 .. 9999-12-31) — so `JOIN ticker_types t ON t.ticker = x.ticker
        // AND x.date BETWEEN t.from_date AND t.to_date` finds exactly ONE row (no CS+ADRC fan-out: ASND has both rows).
        //   a known era (ticker_eras, type <> '?'): its type; is_stock = type IN ('CS','ADRC')
        //   every other day (a '?' era, the days around the eras, a ticker never reused): the undated rule — the ticker's
        //   stock types joined ('CS', 'ADRC/CS'), else all its types; is_stock = it ever had a CS/ADRC row
        exec c """CREATE TABLE ticker_types AS
                  WITH ref AS (
                      SELECT ticker,
                             bool_or(type IN ('CS','ADRC')) AS ever_stock,
                             CASE WHEN bool_or(type IN ('CS','ADRC'))
                                  THEN string_agg(DISTINCT type, '/' ORDER BY type) FILTER (WHERE type IN ('CS','ADRC'))
                                  ELSE string_agg(DISTINCT type, '/' ORDER BY type) END AS types,
                             arg_min(name, CASE type WHEN 'CS' THEN 0 WHEN 'ADRC' THEN 1 ELSE 2 END) AS name
                      FROM ticker_reference GROUP BY ticker),
                  known AS (
                      SELECT ticker, from_date, coalesce(to_date, DATE '9999-12-31') AS to_date, type, name
                      FROM ticker_eras WHERE type <> '?'),
                  edges AS (   -- each known era with the end of the one before it
                      SELECT *, lag(to_date) OVER (PARTITION BY ticker ORDER BY from_date) AS prev_to,
                                row_number() OVER (PARTITION BY ticker ORDER BY from_date DESC) AS from_last
                      FROM known),
                  gaps AS (
                      SELECT ticker, coalesce(prev_to + 1, DATE '0001-01-01') AS from_date, from_date - 1 AS to_date FROM edges
                      UNION ALL
                      SELECT ticker, to_date + 1, DATE '9999-12-31' FROM edges WHERE from_last = 1 AND to_date < DATE '9999-12-31'),
                  undated AS (
                      SELECT g.ticker, g.from_date, g.to_date, r.types AS type, r.name, r.ever_stock AS is_stock
                      FROM gaps g JOIN ref r USING (ticker) WHERE g.from_date <= g.to_date
                      UNION ALL
                      SELECT r.ticker, DATE '0001-01-01', DATE '9999-12-31', r.types, r.name, r.ever_stock
                      FROM ref r ANTI JOIN known k USING (ticker))
                  SELECT ticker, from_date, to_date, type, name, type IN ('CS','ADRC') AS is_stock FROM known
                  UNION ALL
                  SELECT * FROM undated"""
        let overlaps =
            scalar<int64> c """SELECT count(*) FROM (SELECT ticker, from_date, to_date,
                                       lead(from_date) OVER (PARTITION BY ticker ORDER BY from_date) AS next_from FROM ticker_types)
                               WHERE next_from <= to_date OR next_from > to_date + 1"""
        let uncovered =
            scalar<int64> c """SELECT count(*) FROM (SELECT ticker FROM ticker_types GROUP BY ticker
                               HAVING min(from_date) <> DATE '0001-01-01' OR max(to_date) <> DATE '9999-12-31')"""
        if overlaps > 0L || uncovered > 0L then
            failwithf "v2: ticker_types: %d overlapping or gapped intervals, %d tickers not covering every day (ticker_eras overlap?)" overlaps uncovered
        // shares_outstanding: every fetched day (empty before the first; a blank count = Massive had none)
        let sharesDir = Path.Combine(cfg.RawDir, "shares_outstanding")
        if Directory.Exists sharesDir && Directory.GetFiles(sharesDir, "*.csv").Length > 0 then
            exec c ($"""CREATE TABLE shares_outstanding AS
                        SELECT ticker, as_of, shares FROM read_csv('{q (Path.Combine(sharesDir, "*.csv"))}', header = true, quote = '"', escape = '"',
                            columns = {{'ticker': 'VARCHAR', 'as_of': 'DATE', 'shares': 'DOUBLE'}})
                        WHERE shares > 0""")
        else exec c "CREATE TABLE shares_outstanding (ticker VARCHAR, as_of DATE, shares DOUBLE)"
        // quarterly_revenue: the last fetch's statements (empty before the first; a blank revenue = the statement had none)
        let revenueCsv = Path.Combine(cfg.RawDir, "quarterly_revenue", "quarterly_revenue.csv")
        if File.Exists revenueCsv then
            exec c ($"""CREATE TABLE quarterly_revenue AS
                        SELECT DISTINCT ticker, period_end, filing_date, revenue FROM read_csv('{q revenueCsv}', header = true, quote = '"', escape = '"',
                            columns = {{'ticker': 'VARCHAR', 'period_end': 'DATE', 'filing_date': 'DATE', 'revenue': 'DOUBLE'}})
                        WHERE revenue > 0""")
        else exec c "CREATE TABLE quarterly_revenue (ticker VARCHAR, period_end DATE, filing_date DATE, revenue DOUBLE)"
        say "raw files loaded"

        // the guards v1's primary keys and replaceFromCsv gave us
        let dup (t: string) (key: string) = scalar<int64> c (sprintf "SELECT count(*) FROM (SELECT %s FROM %s GROUP BY ALL HAVING count(*) > 1)" key t)
        for t, key in [ "daily_prices", "ticker, date"; "splits", "id"; "dividends", "id"; "ticker_reference", "ticker, type" ] do
            let n = dup t key
            if n > 0L then failwithf "v2: %s has %d duplicate keys (%s) — v1's primary key would have refused them" t n key
        for t in [ "splits"; "dividends" ] do
            let now = scalar<int64> c (sprintf "SELECT count(*) FROM %s" t)
            match previousCount cfg.OutDir t with
            | Some before when float now < 0.9 * float before ->
                failwithf "v2: %s shrank %d -> %d (> 10%%) — a narrow-range download? The file must be FULL RANGE (docs/massive_cli_gotchas.md)" t before now
            | _ -> ()

        // the derived tables: the v1 SQL, unchanged
        executeNamedResource c "02_split_corrections.sql"
        executeNamedResource c "03_daily_adjusted.sql"
        say "split_corrections + daily_adjusted materialized"

        for t in tables do
            let out = Path.Combine(staging, t + ".parquet")
            exec c (sprintf "COPY (SELECT * FROM %s ORDER BY %s) TO '%s' (FORMAT PARQUET, COMPRESSION zstd)" t (sortKey t) (q out))
            rows.[t] <- scalar<int64> c (sprintf "SELECT count(*) FROM '%s'" (q out))
            say (sprintf "%-18s %12d rows  %8.1f MB" t rows.[t] (float (FileInfo(out).Length) / 1e6))
    File.Delete scratch
    File.Delete (scratch + ".wal") |> ignore

    let lastDate =
        use c = new DuckDBConnection("Data Source=:memory:")
        c.Open()
        scalar<string> c (sprintf "SELECT strftime(max(date), '%%Y-%%m-%%d') FROM '%s'" (q (Path.Combine(staging, "daily_adjusted.parquet"))))
    let manifest =
        {| built_utc = DateTime.UtcNow.ToString "o"
           last_date = lastDate
           rows = rows
           inputs =
               {| day_files = dayFiles.Length
                  first_day_file = Path.GetFileName dayFiles.[0]
                  last_day_file = Path.GetFileName dayFiles.[dayFiles.Length - 1]
                  splits_sha256 = sha256 splitsCsv
                  dividends_sha256 = sha256 dividendsCsv
                  fx_sha256 = sha256 fxCsv
                  tickers_sha256 = sha256 tickersCsv
                  ticker_eras_sha256 = sha256 erasCsv
                  ticker_base = Path.GetFullPath tickerBase |}
           outputs = Collections.Generic.Dictionary<string, string>(tables |> List.map (fun t -> Collections.Generic.KeyValuePair(t, sha256 (Path.Combine(staging, t + ".parquet"))))) |}
    File.WriteAllText(Path.Combine(staging, "manifest.json"), JsonSerializer.Serialize(manifest, JsonSerializerOptions(WriteIndented = true)))

    // swap: <out> -> <out>.prev (one generation kept: the next build's guards and change detection), staging -> <out>
    let prev = cfg.OutDir.TrimEnd('/') + ".prev"
    if Directory.Exists cfg.OutDir then
        if Directory.Exists prev then Directory.Delete(prev, true)
        Directory.Move(cfg.OutDir, prev)
    Directory.Move(staging, cfg.OutDir)
    say (sprintf "v2 built: last date %s -> %s (previous build in %s)" lastDate cfg.OutDir prev)
    0
