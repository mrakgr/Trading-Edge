#!/usr/bin/env python3
r"""The news book re-keyed to NewsWare's receipt (2026-12-01) — how much of each book survives the right clock?

Benzinga's `created` is a whole-minute DATED stamp; on PR Newswire it is often earlier than the dissemination (§23 of
news_results.md: where NewsWare received a release ≥ 10 s later, the tape reacts at NewsWare's receipt). Every fill sim
started its clock at `created`, so it could enter before the release reached the market.

`build`: for each book's event file, the events NewsWare also has (newsware_vs_benzinga.py's matched.parquet, by the
Benzinga id; the overlap 2026-05-31…11-26), written twice with the SAME selection and only t0 changed:
  <out>/<book>/events_bz.parquet   t0 = Benzinga created (as the study had it)
  <out>/<book>/events_nw.parquet   t0 = NewsWare receivedTime, seconds since 00:00 ET (ms; an ET-day change is dropped)
`report`: the book's rules (pr_book_pf.py, executed with the inputs swapped) on both arms → PF, \$, fills, split by
the gap g = NW received − BZ created.

    cd research && python3 scripts/news/newsware_rekey.py build
    cd research && bash data/news/newsware/rekey/run.sh > logs/news_newsware_rekey.log 2>&1   # the sims, one at a time
    cd research && python3 scripts/news/newsware_rekey.py report > data/news/newsware/rekey/report.md
"""
import os, sys
import numpy as np, pandas as pd

OUT = 'data/news/newsware/rekey'
# book → (event file, pr_fill_sim args besides the events/cache/out)
BOOKS = {
    'rs':    ('data/news/borrow/short_events.parquet', '--side short --types reverse_split --post 4400 --delays 3', '--short-events'),
    'gl':    ('data/news/borrow/guidance_lowered_short.parquet', '--side short --types all --post 4400 --delays 3', '--short-events'),
    'ot':    ('data/news/borrow/offer_trial_short.parquet', '--side short --types all --post 4400 --delays 3', '--short-events'),
    'v2':    ('data/news/pr_study/llm_tape_events_20_100.parquet', '', '--events'),
    'sales': ('data/news/pr_study/sales_breakout_sim_events.parquet', '--side long --types all --post 2460 --delays 3', '--events'),
}


def build():
    M = pd.read_parquet('data/news/newsware/matched.parquet', columns=['bz_id', 'recv_t', 'bz_t'])
    M['bz_id'] = M.bz_id.astype(str)
    et = M.recv_t.dt.tz_convert('America/New_York')
    M['day_nw'] = et.dt.strftime('%Y-%m-%d')
    M['t0_nw'] = (et.dt.hour * 3600 + et.dt.minute * 60 + et.dt.second + et.dt.microsecond / 1e6).round(3)
    M['g'] = (M.recv_t - M.bz_t).dt.total_seconds()
    lines = ['set -u']
    for b, (f, args, flag) in BOOKS.items():
        E = pd.read_parquet(f); E['id_s'] = E.id.astype(str)
        J = E.merge(M[['bz_id', 'day_nw', 't0_nw', 'g']], left_on='id_s', right_on='bz_id')
        J = J[J.day_nw == J.day.astype(str)].drop(columns=['id_s', 'bz_id', 'day_nw'])
        os.makedirs(f'{OUT}/{b}', exist_ok=True)
        J.to_parquet(f'{OUT}/{b}/events_bz.parquet', index=False)
        J.assign(t0=J.t0_nw).to_parquet(f'{OUT}/{b}/events_nw.parquet', index=False)
        sh = (J.t0_nw - J.t0)
        print(f'{b}: {len(E)} events, {len(J)} in the overlap; shift NW − BZ s p50 {sh.median():.1f}, ≥ 10 s {(sh >= 10).mean() * 100:.0f}%, '
              f'< −2 s {(sh < -2).mean() * 100:.0f}%')
        for arm in ('bz', 'nw'):
            lines.append(f'echo "=== {b} {arm} $(date)"; python3 -u scripts/news/pr_fill_sim.py {args} {flag} {OUT}/{b}/events_{arm}.parquet '
                         f'--cache {OUT}/{b}/cache_{arm} --out {OUT}/{b}/sim_{arm}.parquet; echo "exit $? {b} {arm}"')
    open(f'{OUT}/run.sh', 'w').write('\n'.join(lines) + '\n')
    print(f'wrote {OUT}/run.sh')


def report():
    src = open('scripts/news/pr_book_pf.py').read().split('T=pd.DataFrame(rows)')[0]
    out = []
    for arm in ('bz', 'nw'):
        s = src
        for b, path in (('rs', 'data/news/pr_fill_short_rs/sim_peg.parquet'), ('rs', 'data/news/pr_fill_short_rs/sim.parquet'),
                        ('gl', 'data/news/pr_fill_gl/sim.parquet'), ('ot', 'data/news/pr_fill_ot/sim_peg.parquet'),
                        ('ot', 'data/news/pr_fill_ot/sim.parquet'), ('v2', 'data/news/pr_fill_v2/sim.parquet'),
                        ('sales', 'data/news/pr_fill_sales/sim.parquet')):
            s = s.replace(f"'{path}'", f"'{OUT}/{b}/sim_{arm}.parquet'")
        s = s.replace("rows.append(dict(system=name", "CAP.append((name, d[f].id.astype(str).values, x.values)); rows.append(dict(system=name")
        g = {'CAP': []}; exec(s, g)
        for name, ids, x in g['CAP']: out.append(dict(arm=arm, system=name, id=ids, pnl=x))
    G = pd.read_parquet('data/news/newsware/matched.parquet', columns=['bz_id', 'recv_t', 'bz_t'])
    G = pd.Series((G.recv_t - G.bz_t).dt.total_seconds().values, index=G.bz_id.astype(str).values)
    G = G[~G.index.duplicated()]

    def pf(v):
        w = v[v > 0].sum(); l = -v[v < 0].sum(); return w / l if l > 0 else np.inf
    rows = []
    for name in dict.fromkeys(o['system'] for o in out):
        r = dict(system=name)
        for arm in ('bz', 'nw'):
            o = [x for x in out if x['system'] == name and x['arm'] == arm][0]
            v = pd.Series(o['pnl']); gg = G.reindex(o['id']).values
            r[f'{arm} fills'] = len(v); r[f'{arm} $'] = round(v.sum()); r[f'{arm} PF'] = round(pf(v), 2)
            m = gg >= 10
            r[f'{arm} $ g≥10s'] = round(v[m].sum()); r[f'{arm} PF g<10s'] = round(pf(v[~m]), 2)
        rows.append(r)
    T = pd.DataFrame(rows)
    print('# The news book re-keyed: Benzinga `created` (bz) vs NewsWare receipt (nw), the overlap 2026-05-31…11-26\n')
    print('Same events, same rules, same code; only the release clock differs. g = NW received − BZ created.\n')
    print(T.to_markdown(index=False))


{'build': build, 'report': report}[sys.argv[1]]()
