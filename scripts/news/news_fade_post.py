#!/usr/bin/env python3
r"""§47 — the news spike FADE AFTER HOURS (user 2026-12-22: "Let's look into after-hours news spike fade trades").
The production spec (§40t-u) on releases 16:00-20:00, as a $5k-VWAP MODEL (no fill sim, no fees, no borrow), with the same code
run on the pre / RTH releases (exit MOC) as the calibration against the real-fill book.
Universe: the labelled wire, both eras (Benzinga pr_study, NewsWare pr_study_nw; every tier file), one ticker, no split today,
the FIRST release of the ticker's day (any session) — then kept by its session.
  SPIKE   max 1 s VWAP over minutes 0-1 >= +10 % over p_0 and >= $300k traded in minutes 0-1
  LEG 1   signal T + 180 if gap60 < 5 (fewer than 5 of the last 60 s without a print) and last >= $1; $5k VWAP from signal + 5 s
  ADD     the first k = 5..9 with no wave so far (a minute j in 4..k-1 with shares > max(min 0, min 1) closing up), gap60 < 5,
          VW z since T in (-1.6, -1.15]; $5k VWAP from T + 60k + 5
  STOP    each leg: the first 1 s VWAP >= entry x exp(4 sd), sd = the VW sd of ln price since T frozen at the leg's signal;
          cover = the $5k VWAP from the next second
  EXIT    (each with the stop watched up to it) the $5k VWAP from entry + 30 / 60 / 90 / 120 min (NaN past the session's end);
          post: the CAP — the $5k VWAP from 19:55 on the flow there is to 20:00 (dv_cap recorded) —, the next day's OPEN ($5k
          VWAP from 09:30) and the next day's CLOSE (its last 1 s VWAP <= 16:00), the stop watched over the evening and the next
          day's tape (user 2026-12-22: "holding them until the next open and close … in addition to 30-120m");
          pre / RTH: MOC (the last 1 s VWAP <= 16:00)
    cd research && python3 -u scripts/news/news_fade_post.py scan post > logs/news_fade_post_scan.log 2>&1
    python3 -u scripts/news/news_fade_post.py scan prerth > logs/news_fade_prerth_scan.log 2>&1
    python3 scripts/news/news_fade_post.py report > data/news/fade_post/report.md"""
import glob, os, sys
import duckdb, numpy as np, pandas as pd

TAPE, OUT = 'data/intraday_1s_slim', 'data/news/fade_post'
os.makedirs(OUT, exist_ok=True)
CAP, CLOSE = 71700, 57600


def vwap_from(bk, v, q, t, usd=5000.0, until=None):
    i0 = np.searchsorted(bk, t)
    i1 = len(bk) if until is None else np.searchsorted(bk, until, side='right')
    if i0 >= i1: return np.nan, 0.0
    dv = np.cumsum(v[i0:i1] * q[i0:i1]); j = np.searchsorted(dv, usd)
    if j >= len(dv):
        if until is None: return np.nan, float(dv[-1])
        j = len(dv) - 1                                     # the flow there is (the cap's window)
    return float(dv[j] / q[i0:i0 + j + 1].sum()), float(dv[-1])


def load_events():
    out = []
    for e, era in (('', 'Benzinga'), ('_nw', 'NewsWare')):
        for x in ('', '_20_100', '_100plus'):
            E = pd.read_parquet(f'data/news/pr_study{e}/llm_tape_events{x}.parquet',
                                columns=['id', 'ticker', 'day', 't0', 'sess', 'event', 'title', 'p_0', 'adv20_prior', 'n_tickers', 'split_today'])
            out.append(E.assign(era=era))
    E = pd.concat(out, ignore_index=True)
    E = E[(E.n_tickers == 1) & E.p_0.gt(0) & ~E.split_today.astype(str).isin(['True', 'true', '1'])]
    E = E.sort_values('t0').drop_duplicates(['ticker', 'day'])          # the ticker's first release of the day
    E['id'] = E.id.astype(str)
    return E


NX = 86400                      # the next day's bars are shifted by a day onto one clock


def exit_px(bk, v, q, kind, t, end):
    if kind == 'vwap': return vwap_from(bk, v, q, t, until=end)[0] if t < end else np.nan
    if kind == 'cap': return vwap_from(bk, v, q, t, until=end)[0]
    m = bk <= t                                             # 'last': the last 1 s VWAP at or before t (MOC)
    return float(v[m][-1]) if m.any() and bk[m][-1] > t - 3600 else np.nan


def legs(bk, v, q, T, exits, out):
    """the spec's legs for one spike; bk/v/q = the 1 s bars from T on (the next day's + NX);
    exits = {name: (kind, time, session end)}"""
    rel = bk - T; lv = np.log(v)
    k = rel // 60
    sh = np.bincount(np.minimum(k, 20).astype(int), weights=q, minlength=21)
    cl = {}
    for j in range(21):
        m = k == j
        if m.any(): cl[j] = v[m][-1]
    ref = max(sh[0], sh[1])

    def gap60(s):
        return 60 - int(((bk > s - 60) & (bk <= s)).sum())

    def stats(s):
        m = (bk > T) & (bk <= s)
        if m.sum() < 5: return None
        w = q[m]; mu = np.average(lv[m], weights=w); sd = np.sqrt(np.average((lv[m] - mu) ** 2, weights=w))
        return mu, sd, lv[m][-1]

    def run(s, kind):
        px, _ = vwap_from(bk, v, q, s + 5, until=s + 600)
        st = stats(s)
        if px != px or st is None or st[1] <= 0: return
        lim = px * np.exp(4 * st[1])
        j = np.flatnonzero((bk > s + 5) & (v >= lim))
        stop_t = int(bk[j[0]]) if len(j) else None
        cov = vwap_from(bk, v, q, stop_t + 1)[0] if stop_t else np.nan
        o = dict(leg=kind, sig=int(s), px=px, sd=st[1], stop_t=stop_t, stop_px=cov)
        for nm, (ek, et, end) in exits.items():
            et = et(s) if callable(et) else et
            if stop_t is not None and stop_t <= et: o['y_' + nm] = (1 - cov / px) * 100; o['st_' + nm] = True
            else: o['y_' + nm] = (1 - exit_px(bk, v, q, ek, et, end) / px) * 100; o['st_' + nm] = False
        out.append(o)

    s1 = T + 180
    st = stats(s1)
    if st is not None and gap60(s1) < 5 and np.exp(st[2]) >= 1.0:
        run(s1, 'first')
    for kk in range(5, 10):
        if any(sh[j] > ref and cl.get(j, np.nan) > cl.get(j - 1, np.nan) for j in range(4, kk)): break
        s = T + 60 * kk; st = stats(s)
        if st is None or gap60(s) >= 5: continue
        z = (st[2] - st[0]) / st[1] if st[1] > 0 else np.nan
        if -1.6 < z <= -1.15 and np.exp(st[2]) >= 1.0:
            run(s, 'add'); break


def scan(which):
    E = load_events()
    E = E[E.sess.eq('post')] if which == 'post' else E[E.sess.isin(['pre', 'rth'])]
    days = sorted(os.path.basename(f)[:10] for f in glob.glob(f'{TAPE}/*.parquet'))
    nxt = dict(zip(days[:-1], days[1:])); E = E[E.day.isin(set(days))]
    con = duckdb.connect(); con.execute("set memory_limit='4GB'; set threads=8")
    dcon = duckdb.connect('data/trading.db', read_only=True)
    end = 72000 if which == 'post' else CLOSE
    rows = []
    for n, (d, g) in enumerate(E.groupby('day')):
        w = g[['ticker', 't0']].copy(); w['lo'] = w.t0; w['hi'] = w.t0 + 120; con.register('w', w)
        B = con.execute(f"select b.ticker, w.t0, sum(b.vwap * b.volume) dv, max(b.vwap) hi from read_parquet('{TAPE}/{d}.parquet') b join w using (ticker) "
                        f"where b.bucket >= w.lo and b.bucket < w.hi and b.volume > 0 group by 1, 2").df()
        con.unregister('w')
        C = g.merge(B, on=['ticker', 't0'])
        C = C[(C.dv >= 3e5) & (C.hi >= 1.10 * C.p_0)]
        if not len(C): continue
        w = C[['ticker', 't0']].copy(); con.register('w', w)
        BB = con.execute(f"select b.ticker, w.t0, b.bucket, b.vwap, b.volume from read_parquet('{TAPE}/{d}.parquet') b join w using (ticker) "
                         f"where b.bucket >= w.t0 and b.bucket < {end} and b.volume > 0 order by 1, 2, 3").df()
        con.unregister('w')
        NB = {}
        if which == 'post' and d in nxt:
            tk = C[['ticker']].drop_duplicates(); con.register('tk', tk)
            Nb = con.execute(f"select b.ticker, b.bucket + {NX} as bucket, b.vwap, b.volume from read_parquet('{TAPE}/{nxt[d]}.parquet') b join tk using (ticker) "
                             f"where b.bucket <= {CLOSE} and b.volume > 0 order by 1, 2").df()
            con.unregister('tk')
            NB = {t: x for t, x in Nb.groupby('ticker')}
            tl = "', '".join(C.ticker.unique())
            DA = dcon.execute(f"""with x as (select ticker, date, n, row_number() over (partition by ticker order by date) rn
                                  from daily_adjusted where ticker in ('{tl}') and date >= DATE '{d}' and date <= DATE '{d}' + 10)
                                  select ticker, rn, n from x where rn in (1, 2)""").df()
            DA = {(t, int(k)): nn for t, k, nn in DA.itertuples(index=False)}
        else:
            DA = {}
        for r in C.itertuples():
            b = BB[(BB.ticker == r.ticker) & (BB.t0 == r.t0)][['bucket', 'vwap', 'volume']]
            if len(b) < 5: continue
            split = False
            if which == 'post':
                a, nx = DA.get((r.ticker, 1)), DA.get((r.ticker, 2))
                split = bool(a and nx and abs(nx / a - 1) > 1e-3)
                if r.ticker in NB and not split: b = pd.concat([b, NB[r.ticker][['bucket', 'vwap', 'volume']]])
            bk = b.bucket.values.astype(np.int64); v = b.vwap.values.astype(float); q = b.volume.values.astype(float)
            end = 72000 if which == 'post' else CLOSE
            ex = {f'm{m}': ('vwap', (lambda s, m=m: s + 5 + 60 * m), end) for m in (30, 60, 90, 120)}
            if which == 'post':
                has_n = r.ticker in NB and not split
                ex.update(cap=('cap', CAP, 72000))
                if has_n: ex.update(nopen=('vwap', NX + 34200, NX + CLOSE), nclose=('last', NX + CLOSE, NX + CLOSE + 1))
            else:
                ex.update(moc=('last', CLOSE, CLOSE + 1))
            out = []; legs(bk, v, q, int(r.t0), ex, out)
            base = dict(id=r.id, era=r.era, ticker=r.ticker, day=d, t0=int(r.t0), sess=r.sess, event=r.event, title=r.title,
                        p_0=r.p_0, adv20_prior=r.adv20_prior, spike_hi=r.hi, spike_dv=r.dv)
            if which == 'post':
                base.update(cap_dv=vwap_from(bk, v, q, CAP, until=72000)[1], split_next=split)
            if not out: rows.append(dict(base, leg=None))
            for o in out: rows.append(dict(base, **o))
        if n % 50 == 0: print(f'{d}: {len(rows)} rows', flush=True)
    X = pd.DataFrame(rows); X.to_parquet(f'{OUT}/{which}.parquet', index=False)
    print(f'{which}: {len(E)} releases, {X.id.nunique()} spikes, legs {X.leg.value_counts().to_dict()}')


def pf(x):
    x = x.dropna(); g, l = x[x > 0].sum(), -x[x < 0].sum()
    return g / l if l > 0 else float('inf')


def report():
    print('# §47 — the news spike fade AFTER HOURS ($5k-VWAP model, gross: no fills, fees or borrow)\n')
    P = pd.read_parquet(f'{OUT}/prerth.parquet'); A = pd.read_parquet(f'{OUT}/post.parquet')
    nP, nA = P.id.nunique(), A.id.nunique()
    P = P[P.leg.notna()].copy(); A = A[A.leg.notna()].copy()
    for X in (P, A):
        X['tier'] = np.select([X.adv20_prior < 20e6, X.adv20_prior < 100e6], ['< $20M', '$20-100M'], '$100M+')
    A['hr'] = pd.cut(A.sig, [57600, 61200, 64800, 68400, 72000], labels=['16-17', '17-18', '18-19', '19-20'], right=False)
    EXP = ['m30', 'm60', 'm90', 'm120', 'moc']; EXA = ['m30', 'm60', 'm90', 'm120', 'cap', 'nopen', 'nclose']

    def cell(y):
        y = y.dropna()
        if not len(y): return '—'
        s = y.sort_values(ascending=False)
        return f"{y.mean():+.2f} · {pf(y):.2f} ({pf(s.iloc[3:]):.2f}) · {len(y)}"

    def tab(title, X, exits, groups):
        print(f"## {title}\n\nCells: mean % · PF (w/o top 3) · legs. Each exit with the z + 4 stop watched up to it.\n")
        print('| book | ' + ' | '.join(exits) + ' |\n|---|' + '---|' * len(exits))
        for nm, g in groups:
            print(f'| {nm} | ' + ' | '.join(cell(g['y_' + e]) for e in exits) + ' |')
        print()

    def grp(X, extra=()):
        out = [('all legs', X), ('first legs', X[X.leg == 'first']), ('adds', X[X.leg == 'add']),
               ('Benzinga', X[X.era == 'Benzinga']), ('NewsWare', X[X.era == 'NewsWare'])]
        out += [(f'tier {t}', X[X.tier == t]) for t in ('< $20M', '$20-100M', '$100M+')]
        return out + list(extra)

    tab('the calibration: pre / RTH (the real-fill book at MOC: +5.75 % a unit, PF 1.70)', P, EXP, grp(P))
    tab('AFTER HOURS (releases 16:00-20:00)', A, EXA,
        grp(A, [(f'signal {h}', g) for h, g in A.groupby('hr', observed=True)]))
    e = A[A.sig < 64800]
    tab('the production window: signals 16:00-18:00', e, EXA, grp(e))
    print(f"Spikes: post {nA}, pre/RTH {nP}; legs post {len(A)}, pre/RTH {len(P)} (2023-09 → the tape's end). "
          f"The cap's 19:55-20:00 $ traded (16-18 signals): median ${e.cap_dv.median():,.0f}, < $5k on {(e.cap_dv < 5000).mean():.0%}. "
          f"Stopped by the next close: {A.st_nclose.mean():.0%} of the post legs; by MOC {P.st_moc.mean():.0%} of pre/RTH.")


if __name__ == '__main__':
    {'scan': lambda: scan(sys.argv[2]), 'report': report}[sys.argv[1]]()
