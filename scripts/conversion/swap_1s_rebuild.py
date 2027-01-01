#!/usr/bin/env python3
r"""Move the REBUILT 1 s days over the corpus (2027-01-01, user: "Yes" to finishing the cancel-record removal with the full builder:
17.6 s a day against the in-place patch's 30-45 s). The builder (build_all_1s_bars.fsx, with correction NOT IN (10, 12) since
ab5fd0c) wrote 2024-01-02 → the end into data/intraday_1s_rebuild; this replaces each corpus day with its rebuilt file.

Checks per day before the replace (a failure stops the run, nothing replaced for that day): the same columns; the rebuilt file
no larger than the corpus's (the rebuild only DROPS cancel records) and within 1 % of its rows. Each day gets a resume marker in
data/cancel_patch/<day>.parquet (source 'rebuild', the row counts) — the same place the in-place patch recorded its days — and,
once every corpus day has one, `.filter` gets CANCELS_DROPPED.

    cd research && python3 scripts/conversion/swap_1s_rebuild.py > logs/swap_1s_rebuild.log 2>&1
"""
import os, glob, duckdb, pandas as pd

CORPUS, REB, MAN = 'data/intraday_1s_slim', 'data/intraday_1s_rebuild', 'data/cancel_patch'
c = duckdb.connect(); c.execute("SET memory_limit='2GB'; SET threads=2")
cols = lambda f: c.execute(f"DESCRIBE SELECT * FROM read_parquet('{f}')").df().column_name.tolist()
rows = lambda f: c.execute(f"SELECT count(*) FROM read_parquet('{f}')").fetchone()[0]
done = {os.path.basename(f)[:10] for f in glob.glob(f'{MAN}/*.parquet')}
days = sorted(os.path.basename(f)[:10] for f in glob.glob(f'{REB}/*.parquet'))
n = 0
for d in days:
    if d in done: continue
    old, new = f'{CORPUS}/{d}.parquet', f'{REB}/{d}.parquet'
    if not os.path.exists(old): raise SystemExit(f'{d}: no corpus file to replace')
    if cols(old) != cols(new): raise SystemExit(f'{d}: columns differ {cols(old)} vs {cols(new)}')
    ro, rn = rows(old), rows(new)
    if rn > ro or rn < 0.99 * ro: raise SystemExit(f'{d}: rows {ro:,} -> {rn:,}: outside the check')
    os.replace(new, old)
    pd.DataFrame([{'day': d, 'source': 'rebuild', 'rows_old': ro, 'rows_new': rn}]).to_parquet(f'{MAN}/{d}.parquet', index=False)
    n += 1
    print(f'{d}: {ro:,} -> {rn:,} ({rn - ro:+,})', flush=True)
all_days = {os.path.basename(f)[:10] for f in glob.glob(f'{CORPUS}/*.parquet')}
have = {os.path.basename(f)[:10] for f in glob.glob(f'{MAN}/*.parquet')}
print(f'{n} days replaced; corpus days without a marker: {len(all_days - have)}')
if not (all_days - have):
    with open(f'{CORPUS}/.filter', 'a') as f: f.write('CANCELS_DROPPED correction 10,12\n')
    print('.filter: CANCELS_DROPPED added')
