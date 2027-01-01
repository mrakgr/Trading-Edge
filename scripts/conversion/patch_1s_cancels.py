#!/usr/bin/env python3
r"""Drop the exchange's CANCEL messages from the 1 s corpus, in place (2026-12-31, user: "Yes" to taking them out).

The tape carries a busted trade twice: the original as it printed live (correction 8: kept — it really appeared on the
feed) and, when the exchange cancels it, a CANCEL record (correction 10) with the original's price and size and the
cancel's timestamps. 76 % of the cancel records pass the builder's 50 ms delay cap (their participant timestamp is the
cancel's), so the corpus counted each cancel as a second trade at the busted price, hours later: ENSC 2026-05-11's
busted prints (05:47) came back as $3.60–$15.70 bars at 09:22–10:50 and fired DawnFader's stop there (its "+2,656 %"
MAE). Correction records (12, the corrected copy of a correction-1 trade) carry condition 53 today and were already
excluded; they are dropped by the same clause for safety.

Per day: the tickers with a cancel or correction record are rebuilt from the trades with the builder's own SQL
(scripts/conversion/build_all_1s_bars.fsx; the rules from TradingEdge.Orb/Bars.fs, MILLISECOND precision) plus
`correction NOT IN (10, 12)`, and their rows replace the old ones (write .tmp, then move). Days are recorded in
data/cancel_patch/<day>.parquet (one row per rebuilt ticker: the old and new bar count, the old and new max vwap, the
records dropped) — that file is the resume marker, and the input for re-measuring what the cancels did.

    cd research && python3 scripts/conversion/patch_1s_cancels.py verify 2026-05-11      # no change written: the rebuild
        # WITHOUT the new clause must equal the corpus exactly (the port is exact), and shows what the clause changes
    cd research && python3 scripts/conversion/patch_1s_cancels.py apply > logs/patch_1s_cancels.log 2>&1
"""
import os, sys, time, glob, resource, datetime as dt
from zoneinfo import ZoneInfo
import duckdb, pandas as pd

CORPUS, TRADES, MAN = 'data/intraday_1s_slim', 'data/bulk/trades', 'data/cancel_patch'
OPEN_CLOSE, EXCLUDE, MARKERS = '[17, 25, 19, 8]::UTINYINT[]', '[2, 7, 10, 13, 20, 21, 22, 29, 32, 52, 53]::UTINYINT[]', '[15, 16]::UTINYINT[]'
CHUNK = 300                                                    # tickers per rebuild query
MAX_DELTA, BUCKET_NS, MAX_BUCKET = 50_000_000, 1_000_000_000, 24 * 3600 - 1
DROP = 'correction NOT IN (10, 12)'
ms = lambda col: f'(({col} // 1000000) * 1000000)'            # Bars.tsAtSql Millisecond (the corpus's .precision)
IN_BAR = f"""(NOT list_has_any(conditions, {MARKERS}) AND (list_has_any(conditions, {OPEN_CLOSE})
              OR ((sip_timestamp = 0 OR participant_timestamp = 0 OR ({ms('sip_timestamp')} - {ms('participant_timestamp')}) <= {MAX_DELTA})
                  AND NOT list_has_any(conditions, {EXCLUDE}))))"""
COUNTS = f"(NOT list_has_any(conditions, {MARKERS}) AND NOT list_has_any(conditions, {OPEN_CLOSE}) AND NOT list_has_any(conditions, {EXCLUDE}))"
FRAC = "(CASE WHEN price >= 1 THEN (CAST(round(price * 1e6) AS BIGINT) % 10000) / 10000.0 ELSE (CAST(round(price * 1e6) AS BIGINT) % 100) / 100.0 END)"
CLS = f"(CASE WHEN exchange <> 4 THEN NULL WHEN {FRAC} >= 0.4 AND {FRAC} <= 0.6 THEN 'M' WHEN {FRAC} > 0 THEN 'R' END)"


def base_ns(day):
    d = dt.datetime.fromisoformat(day).replace(tzinfo=ZoneInfo('America/New_York'))
    return int(d.timestamp()) * 1_000_000_000


def bars_sql(src, day, tickers, drop):
    b = base_ns(day); end = b + (MAX_BUCKET + 1) * BUCKET_NS
    tk = ', '.join("'" + t.replace("'", "''") + "'" for t in tickers)
    extra = f'AND {DROP}' if drop else ''
    return f"""
    WITH flagged AS (
        SELECT ticker, COALESCE(NULLIF(sip_timestamp, 0), participant_timestamp) AS ts, price, size,
               {IN_BAR} AS inbar, {COUNTS} AS counts, {CLS} AS cls
        FROM read_parquet('{src}') WHERE size > 0 AND price > 0 AND ticker IN ({tk}) {extra}),
    bucketed AS (
        SELECT ticker, CAST(FLOOR((ts - {b})::DOUBLE / {BUCKET_NS}) AS INTEGER) AS bucket, price, size, inbar, counts, cls
        FROM flagged WHERE (inbar OR counts) AND ts >= {b} AND ts < {end}),
    seconds AS (
        SELECT ticker, bucket, sum(price * size) FILTER (WHERE inbar) AS pv, sum(size) FILTER (WHERE inbar) AS v,
               count(*) FILTER (WHERE inbar) AS n, sum(size) FILTER (WHERE counts) AS tot,
               sum(size) FILTER (WHERE counts AND cls = 'R') AS ret, sum(size) FILTER (WHERE counts AND cls = 'M') AS mid
        FROM bucketed WHERE bucket >= 0 AND bucket <= {MAX_BUCKET} GROUP BY ticker, bucket),
    carried AS (
        SELECT *, min(CASE WHEN n > 0 THEN bucket END) OVER (PARTITION BY ticker ORDER BY bucket
                                                             ROWS BETWEEN CURRENT ROW AND UNBOUNDED FOLLOWING) AS dest
        FROM seconds)
    SELECT ticker, dest AS bucket, (sum(pv) / sum(v))::FLOAT AS vwap, sum(v)::FLOAT AS volume, sum(n)::INTEGER AS trade_count,
           coalesce(sum(tot), 0)::FLOAT AS total_volume, coalesce(sum(ret), 0)::FLOAT AS retail_volume, coalesce(sum(mid), 0)::FLOAT AS mid_volume
    FROM carried WHERE dest IS NOT NULL GROUP BY ticker, dest"""


TMP = os.path.abspath('data/cancel_patch_tmp')                 # DuckDB's spill, on the Linux disk (not /mnt/d)

def connect():
    # 2027-01-01, user: "it is definitely lack of RAM": the process ran at ~6.6 GB RSS under a 5 GB limit (DuckDB's parquet read
    # buffers sit outside it), beside VS Code's ~4 GB. Now 3 GB and 2 threads, spilling the sort to TMP instead of growing.
    os.makedirs(TMP, exist_ok=True)
    c = duckdb.connect()
    c.execute(f"SET memory_limit='3GB'; SET threads=2; SET preserve_insertion_order=false; SET temp_directory='{TMP}'")
    return c


def affected(c, src):
    return c.execute(f"SELECT ticker, count(*) FILTER (WHERE correction = 10) n10, count(*) FILTER (WHERE correction = 12) n12 "
                     f"FROM read_parquet('{src}') WHERE correction IN (10, 12) GROUP BY ticker ORDER BY ticker").df()


def verify(day):
    c = connect(); src = f'{TRADES}/{day}.parquet'; cor = f'{CORPUS}/{day}.parquet'
    A = affected(c, src); tk = A.ticker.tolist(); print(f'{day}: {len(tk)} tickers with a cancel / correction record, {A.n10.sum():,} cancels')
    old = c.execute(f"SELECT * FROM read_parquet('{cor}') WHERE ticker IN (SELECT unnest(?)) ORDER BY ticker, bucket", [tk]).df()
    same = c.execute(bars_sql(src, day, tk, False) + ' ORDER BY ticker, bucket').df()
    new = c.execute(bars_sql(src, day, tk, True) + ' ORDER BY ticker, bucket').df()
    eq = len(old) == len(same) and all((old[k].values == same[k].values).all() for k in old.columns)
    print(f'  the port WITHOUT the clause equals the corpus: {eq} ({len(old):,} bars vs {len(same):,})')
    if not eq:
        m = old.merge(same, on=['ticker', 'bucket'], how='outer', suffixes=('_c', '_p'), indicator=True)
        print(m[m._merge != 'both'].head(10)); d = m[m._merge == 'both']
        for k in ('vwap', 'volume', 'trade_count', 'total_volume', 'retail_volume', 'mid_volume'):
            print(f'  {k}: {(d[k + "_c"] != d[k + "_p"]).sum()} differ')
        return False
    g = lambda X: X.groupby('ticker').agg(bars=('bucket', 'size'), vmax=('vwap', 'max'))
    s = g(old).join(g(new), lsuffix='_old', rsuffix='_new'); s['chg'] = s.vmax_old / s.vmax_new - 1
    print(f'  with the clause: {len(old) - len(new):+,} bars net; tickers whose max vwap falls ≥ 10 %: {(s.chg >= 0.1).sum()}')
    print(s.sort_values('chg', ascending=False).head(8).to_string())
    return True


def apply_day(c, day):
    src, cor, tmp = f'{TRADES}/{day}.parquet', f'{CORPUS}/{day}.parquet', f'{CORPUS}/{day}.parquet.tmp'
    A = affected(c, src); tk = A.ticker.tolist()
    if tk:
        # in ticker batches (2026-12-31's crash: 2022-06-21 rebuilt ~2.5k tickers in one query and the read ran out of memory)
        for j in range(0, len(tk), CHUNK):
            q = bars_sql(src, day, tk[j:j + CHUNK], True)
            c.execute(f"CREATE OR REPLACE TEMP TABLE new AS {q}" if j == 0 else f"INSERT INTO new {q}")
        c.execute(f"CREATE OR REPLACE TEMP TABLE old AS SELECT * FROM read_parquet('{cor}') WHERE ticker IN (SELECT unnest(?))", [tk])
        S = c.execute("""SELECT t.ticker, coalesce(o.bars, 0) bars_old, coalesce(n.bars, 0) bars_new, o.vmax vmax_old, n.vmax vmax_new,
                                o.vol vol_old, n.vol vol_new
                         FROM (SELECT unnest(?) ticker) t
                         LEFT JOIN (SELECT ticker, count(*) bars, max(vwap) vmax, sum(volume) vol FROM old GROUP BY 1) o USING (ticker)
                         LEFT JOIN (SELECT ticker, count(*) bars, max(vwap) vmax, sum(volume) vol FROM new GROUP BY 1) n USING (ticker)""", [tk]).df()
        S = S.merge(A, on='ticker')
        if os.path.exists(tmp): os.remove(tmp)
        c.execute(f"""COPY (SELECT * FROM read_parquet('{cor}') WHERE ticker NOT IN (SELECT unnest(?)) UNION ALL SELECT * FROM new
                     ORDER BY ticker, bucket) TO '{tmp}' (FORMAT PARQUET, COMPRESSION 'zstd', COMPRESSION_LEVEL 9)""", [tk])
        n_old = c.execute(f"SELECT count(*) FROM read_parquet('{cor}')").fetchone()[0]
        n_tmp = c.execute(f"SELECT count(*) FROM read_parquet('{tmp}')").fetchone()[0]
        assert n_tmp == n_old - S.bars_old.sum() + S.bars_new.sum(), (day, n_tmp, n_old)
        os.replace(tmp, cor)
    else:
        S = pd.DataFrame(columns=['ticker', 'bars_old', 'bars_new', 'vmax_old', 'vmax_new', 'vol_old', 'vol_new', 'n10', 'n12'])
    c.execute("DROP TABLE IF EXISTS new; DROP TABLE IF EXISTS old")          # free the day's tables before the next day
    S.insert(0, 'day', day); S.to_parquet(f'{MAN}/{day}.parquet', index=False)   # written last: the resume marker
    return len(tk), int(S.bars_old.sum() - S.bars_new.sum()) if len(S) else 0


def apply():
    os.makedirs(MAN, exist_ok=True)
    for t in glob.glob(f'{CORPUS}/*.parquet.tmp'): os.remove(t)
    days = sorted(os.path.basename(f)[:10] for f in glob.glob(f'{CORPUS}/*.parquet'))
    done = {os.path.basename(f)[:10] for f in glob.glob(f'{MAN}/*.parquet')}
    todo = [d for d in days if d not in done and os.path.exists(f'{TRADES}/{d}.parquet')]
    miss = [d for d in days if not os.path.exists(f'{TRADES}/{d}.parquet')]
    print(f'{len(days)} corpus days, {len(done)} done, {len(todo)} to do, {len(miss)} without a trades file {miss[:5]}', flush=True)
    c = connect(); t0 = time.time()
    for i, d in enumerate(todo, 1):
        t = time.time()
        c.close(); c = connect()           # a fresh connection each day: DuckDB otherwise keeps the day's memory (RSS 1.8 → 4.6 GB by 2023-12)
        for attempt in range(1, 6):        # a read from /mnt/d can fail with ENOMEM through WSL's 9p bridge, RAM free (2023-08-09, 2022-06-21)
            try:
                n, dropped = apply_day(c, d); break
            except duckdb.IOException as ex:
                print(f'  {d}: read failed ({ex}); retry {attempt} of 5 in 30 s with a fresh connection', flush=True)
                if attempt == 5: raise
                c.close(); time.sleep(30); c = connect()
        el = time.time() - t0
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6
        print(f'[{i}/{len(todo)}] {d}: {n} tickers, {dropped:+,} bars dropped, {time.time() - t:.1f}s; peak RSS {rss:.1f} GB; ETA {el / i * (len(todo) - i) / 60:.0f} min', flush=True)
    if not [d for d in days if not os.path.exists(f'{MAN}/{d}.parquet') and os.path.exists(f'{TRADES}/{d}.parquet')]:
        with open(f'{CORPUS}/.filter', 'a') as f: f.write('CANCELS_DROPPED correction 10,12\n')
        print('all days patched: .filter stamped CANCELS_DROPPED')


if __name__ == '__main__':
    if sys.argv[1] == 'verify':
        ok = all([verify(d) for d in sys.argv[2:]]); sys.exit(0 if ok else 1)
    elif sys.argv[1] == 'apply':
        apply()
