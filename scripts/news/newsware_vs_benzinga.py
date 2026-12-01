#!/usr/bin/env python3
r"""NewsWare vs Benzinga — the same wires, side by side (2026-11-30, the NewsWare trial).

Loads NewsWare's trial archive (newsware_download.py → data/news/newsware/pr/<UTC day>.jsonl.zst) and Benzinga's PR
Feed trial (benzinga_pr_download.py → data/news/benzinga/pr/<day>.jsonl.zst) over the instants both cover, and matches
a release across the two by (wire, normalized headline) — the nearest in time within ±2 h.

Reports: counts by wire; the share of each side the other has; for the matched pairs the time stamps against each
other (Benzinga `created` — a fixed "-0400" offset, the instant is right — vs NewsWare publicationTime / receivedTime);
the sub-second / whole-minute share of each stamp; ticker tags compared; samples of what each side has alone.
Writes the matched pairs to data/news/newsware/matched.parquet (for the tape check).

    cd research && python3 scripts/news/newsware_vs_benzinga.py [--start D --end D] > data/news/newsware/compare.md 2> logs/news_newsware_compare.log
"""
import argparse, ast, glob, json, os, re
import numpy as np, pandas as pd, zstandard

ap = argparse.ArgumentParser()
ap.add_argument('--start', default='2026-05-31')
ap.add_argument('--end', default='2026-11-26')
ap.add_argument('--nw-dir', default='data/news/newsware/pr')
a = ap.parse_args()
dz = zstandard.ZstdDecompressor()
WIRE_NW = {'pn': 'PR Newswire', 'pz': 'GlobeNewswire', 'ar': 'Accesswire', 'bw': 'Business Wire', 'newsfile': 'Newsfile'}
WIRE_BZ = {'PRNewswire': 'PR Newswire', 'Globe Newswire': 'GlobeNewswire', 'ACCESS Newswire': 'Accesswire',
           'Business Wire': 'Business Wire', 'Newsfile': 'Newsfile'}


def lines(p):
    return [json.loads(l) for l in dz.decompress(open(p, 'rb').read(), max_output_size=2**31).decode().split('\n') if l]


def norm(s):
    s = re.sub(r'<[^>]+>', ' ', s or '').lower()
    return re.sub(r'[^a-z0-9]+', '', s)[:120]


def days(pat):
    out = []
    for p in sorted(glob.glob(pat)):
        D = os.path.basename(p)[:10]
        if a.start <= D <= a.end: out.append(p)
    return out


nw = []
for p in days(f'{a.nw_dir}/*.jsonl.zst'):
    for x in lines(p):
        nw.append(dict(nw_id=x['id'], wire=WIRE_NW.get(x['source'], x['source']), headline=x.get('headline') or '',
                       nw_tickers=sorted(t.upper() for t in (x.get('tickers') or [])), pub=x['publicationTime'],
                       recv=x['receivedTime'], nw_body_len=len(x.get('body') or '')))
nw = pd.DataFrame(nw)
nw['part'] = nw.headline.str.extract(r' -(\d+)-\s*$', expand=False).astype(float)   # PR Newswire continuation chunks ("… -2-")
nw['pub_t'] = pd.to_datetime(nw.pub, utc=True, format='ISO8601'); nw['recv_t'] = pd.to_datetime(nw.recv, utc=True, format='ISO8601')
bz = []
for p in days('data/news/benzinga/pr/*.jsonl.zst'):
    for x in lines(p):
        st = x.get('stocks')
        st = ast.literal_eval(st) if isinstance(st, str) and st.startswith('[') else (st if isinstance(st, list) else [])
        bz.append(dict(bz_id=x['id'], wire=WIRE_BZ.get(x.get('author'), x.get('author')), headline=x.get('title') or '',
                       bz_tickers=sorted(s.get('name', '').upper() for s in st if isinstance(s, dict) and s.get('name')),
                       created=x['created'], bz_body_len=len(x.get('body') or '')))
bz = pd.DataFrame(bz)
bz['bz_t'] = pd.to_datetime(bz.created, format='%a, %d %b %Y %H:%M:%S %z', utc=True)
lo = max(nw.pub_t.min(), bz.bz_t.min()); hi = min(nw.pub_t.max(), bz.bz_t.max())
nw = nw[nw.pub_t.between(lo, hi)].copy(); bz = bz[bz.bz_t.between(lo, hi)].copy()
nw['key'] = nw.wire + '|' + nw.headline.map(norm); bz['key'] = bz.wire + '|' + bz.headline.map(norm)
n_parts = int(nw.part.notna().sum())
nw = nw[nw.part.isna()].copy()                       # a release = its first part; the chunks are counted, not compared
nw = nw.drop_duplicates('nw_id'); bz = bz.drop_duplicates('bz_id')

# match: same key, nearest in time within ±2 h, one-to-one
m = nw[['nw_id', 'key', 'pub_t']].merge(bz[['bz_id', 'key', 'bz_t']], on='key')
m['dt'] = (m.bz_t - m.pub_t).dt.total_seconds()
m = m[m.dt.abs() <= 7200].assign(adt=lambda d: d.dt.abs()).sort_values('adt')
m = m.drop_duplicates('nw_id').drop_duplicates('bz_id')
M = m[['nw_id', 'bz_id']].merge(nw, on='nw_id').merge(bz.drop(columns=['wire', 'key']), on='bz_id', suffixes=('', '_bz'))

print(f'# NewsWare vs Benzinga — the same wires\n')
print(f'NewsWare continuation chunks ("… -2-", "-3-": long PR Newswire releases split by the wire feed) set aside: {n_parts:,}.\n')
print(f'Window {lo:%Y-%m-%d %H:%M} → {hi:%Y-%m-%d %H:%M} UTC. NewsWare {len(nw):,} items, Benzinga {len(bz):,}; matched {len(M):,} '
      '(same wire, same normalized headline, nearest within ±2 h).\n')
rows = []
for w in sorted(set(nw.wire) | set(bz.wire), key=str):
    n1 = (nw.wire == w).sum(); n2 = (bz.wire == w).sum(); k = (M.wire == w).sum()
    rows.append(dict(wire=w, newsware=n1, benzinga=n2, matched=k, nw_in_bz=f'{100 * k / max(n1, 1):.0f}%', bz_in_nw=f'{100 * k / max(n2, 1):.0f}%'))
T = pd.DataFrame(rows); print('## Coverage by wire\n'); print(T.to_markdown(index=False), '\n')

tk_nw = nw.nw_tickers.str.len() > 0; tk_bz = bz.bz_tickers.str.len() > 0
print(f'Ticker-tagged: NewsWare {100 * tk_nw.mean():.0f}% ({tk_nw.sum():,}), Benzinga {100 * tk_bz.mean():.0f}% ({tk_bz.sum():,}).\n')
for nm, d, own, other in (('NewsWare', nw, 'nw_id', 'nw_tickers'), ('Benzinga', bz, 'bz_id', 'bz_tickers')):
    alone = d[~d[own].isin(M[own])]
    t = alone[alone[other].str.len() > 0]
    print(f'{nm} ALONE: {len(alone):,} items, {len(t):,} ticker-tagged. By wire: {alone.wire.value_counts().to_dict()}\n')

print('## Time stamps (matched pairs)\n')
M['bz_minus_pub'] = (M.bz_t - M.pub_t).dt.total_seconds()
M['recv_minus_pub'] = (M.recv_t - M.pub_t).dt.total_seconds()
M['bz_minus_recv'] = (M.bz_t - M.recv_t).dt.total_seconds()
q = [0.05, 0.25, 0.5, 0.75, 0.95]
rows = []
for c, lab in (('recv_minus_pub', 'NewsWare received − the wire\'s publicationTime'),
               ('bz_minus_pub', 'Benzinga created − the wire\'s publicationTime'),
               ('bz_minus_recv', 'Benzinga created − NewsWare received')):
    for w, g in [('all', M)] + list(M.groupby('wire')):
        v = g[c]
        rows.append(dict(diff=lab, wire=w, n=len(v), **{f'p{int(x * 100)}': round(v.quantile(x), 2) for x in q},
                         within_1s=f'{100 * (v.abs() <= 1).mean():.0f}%', later_60s=f'{100 * (v > 60).mean():.1f}%'))
print(pd.DataFrame(rows).to_markdown(index=False), '\n')
print('Stamp precision (share of whole-minute stamps):\n')
rows = []
for w, g in [('all', M)] + list(M.groupby('wire')):
    rows.append(dict(wire=w, nw_pub_whole_min=f'{100 * (g.pub_t.dt.second == 0).mean():.0f}%',
                     nw_pub_subsecond=f'{100 * (g.pub_t.dt.microsecond != 0).mean():.0f}%',
                     nw_recv_whole_min=f'{100 * ((g.recv_t.dt.second == 0)).mean():.0f}%',
                     bz_whole_min=f'{100 * (g.bz_t.dt.second == 0).mean():.0f}%'))
print(pd.DataFrame(rows).to_markdown(index=False), '\n')

print('## Tickers (matched pairs)\n')
same = (M.nw_tickers.map(tuple) == M.bz_tickers.map(tuple))
only_nw = (M.nw_tickers.str.len() > 0) & (M.bz_tickers.str.len() == 0)
only_bz = (M.nw_tickers.str.len() == 0) & (M.bz_tickers.str.len() > 0)
print(f'Identical ticker sets {100 * same.mean():.0f}%; tagged by NewsWare only {only_nw.sum():,}; by Benzinga only {only_bz.sum():,}; '
      f'both but different {(~same & ~only_nw & ~only_bz).sum():,}.\n')
print('Body length (chars, median): NewsWare', int(M.nw_body_len.median()), '· Benzinga', int(M.bz_body_len.median()), '\n')

print('## Samples\n')
for nm, d, own in (('NewsWare alone (ticker-tagged)', nw[nw.nw_tickers.str.len() > 0], 'nw_id'),
                   ('Benzinga alone (ticker-tagged)', bz[bz.bz_tickers.str.len() > 0], 'bz_id')):
    s = d[~d[own].isin(M[own])].sample(min(15, (~d[own].isin(M[own])).sum()), random_state=1)
    print(f'### {nm}\n')
    for r in s.itertuples():
        t = r.pub_t if hasattr(r, 'pub_t') else r.bz_t
        tk = r.nw_tickers if hasattr(r, 'nw_tickers') else r.bz_tickers
        print(f'- {t:%Y-%m-%d %H:%M:%S} {r.wire} {",".join(tk)}: {r.headline[:140]}')
    print()
os.makedirs('data/news/newsware', exist_ok=True)
M.drop(columns=['key'], errors='ignore').to_parquet('data/news/newsware/matched.parquet', index=False)
