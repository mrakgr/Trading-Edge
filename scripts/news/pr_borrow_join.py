#!/usr/bin/env python3
r"""News — the SHORT side with IBKR borrow (borrow_fetch.py → data/news/borrow): which release fades could be shorted?

The borrow state BEFORE the release (IBKR updates the feed ~08:50-16:39 ET, every 15 min; nothing overnight):
  release before 08:50 (premarket)  → the last snapshot of the PREVIOUS trading day (intraday 16:39 from 2026-07-17, else
                                      the daily close) — the day's open is the 08:50 snapshot, possibly after the news
  release 08:50-16:39               → the last 15-min snapshot before it (from 2026-07-17), else the daily open (proxy)
  release after 16:39               → that day's last snapshot (or the daily close)
BORROWABLE = available ≥ the shares of a \$5k short at p_0. Calibration against the Lightspeed ETB lists (48 days).
Short P&L = −ln(f_1800 / f_5) (the \$5k VWAPs, the study's model), clipped ±50%; the borrow fee for an intraday trade
is not charged (fees accrue on positions held overnight — verify per broker), so it is shown, not deducted.

    cd research && python3 scripts/news/pr_borrow_join.py > data/news/borrow/report.md 2> logs/news_pr_borrow_join.log
"""
import glob, gzip, json, os, sys
sys.path.insert(0, 'scripts/news')
import numpy as np, pandas as pd
import pr_tape_report as R

SPLIT = '2026-05-25'
SHORT = ['offering_priced', 'offering_proposed', 'reverse_split', 'clinical_trial_results', 'fda_or_regulatory_decision']
OPEN_ET = 8 * 3600 + 50 * 60


def daily():
    rows = []
    for f in sorted(glob.glob('data/news/borrow/daily/*.json.gz')):
        d = json.load(gzip.open(f, 'rt'))
        for k, s in (d.get('data') or {}).items():
            for o in s['observations']:
                rows.append((k, o['date'], o['available']['open'], o['available']['close'], o['fee']['open'], o['fee']['close']))
    D = pd.DataFrame(rows, columns=['ticker', 'day', 'avail_open', 'avail_close', 'fee_open', 'fee_close'])
    return D.sort_values(['ticker', 'day']).drop_duplicates(['ticker', 'day'])


def intraday():
    rows = []
    for f in sorted(glob.glob('data/news/borrow/intraday/*.json.gz')):
        d = json.load(gzip.open(f, 'rt'))
        for k, s in (d.get('data') or {}).items():
            for o in s['observations']:
                rows.append((k, o['datetime'], o['available'], o['fee']))
    I = pd.DataFrame(rows, columns=['ticker', 'dt', 'avail', 'fee'])
    I['dt'] = pd.to_datetime(I.dt)
    return I.sort_values(['ticker', 'dt']).drop_duplicates(['ticker', 'dt'])


def state(ev, D, I):
    """(available, fee, source) before each release."""
    ev = ev.copy()
    ev['t_rel'] = pd.to_datetime(ev.day) + pd.to_timedelta(ev.t0, unit='s')
    days = sorted(D.day.unique()); prev = dict(zip(days[1:], days[:-1]))
    # 1. intraday: the last snapshot strictly before the release (any earlier day included → premarket = yesterday 16:39)
    ev = ev.sort_values('t_rel')
    I2 = I.rename(columns={'dt': 't_rel'}).sort_values('t_rel')
    m = pd.merge_asof(ev, I2, on='t_rel', by='ticker', direction='backward', allow_exact_matches=False)
    fresh = (m.t_rel - m.t_rel.where(m.avail.isna())).isna()                     # placeholder, replaced below
    # the snapshot must be recent: within 4 days (a weekend) of the release
    I2s = I2.rename(columns={'t_rel': 't_snap'})
    m = pd.merge_asof(ev, I2s.assign(t_rel=I2s.t_snap), on='t_rel', by='ticker', direction='backward', allow_exact_matches=False)
    ok_i = m.t_snap.notna() & ((m.t_rel - m.t_snap) <= pd.Timedelta(days=4))
    # 2. daily fallback: premarket → the previous day's close; in session → that day's open; after 16:39 → that day's close
    Dk = D.set_index(['ticker', 'day'])
    def dget(t, d, col):
        try: return Dk.at[(t, d), col]
        except KeyError: return np.nan
    av, fe, src = [], [], []
    for r, oi in zip(m.itertuples(), ok_i):
        if oi: av.append(r.avail); fe.append(r.fee); src.append('intraday'); continue
        if r.t0 < OPEN_ET:
            pd_ = prev.get(r.day); a_, f_ = (dget(r.ticker, pd_, 'avail_close'), dget(r.ticker, pd_, 'fee_close')) if pd_ else (np.nan, np.nan); s_ = 'daily prev close'
        elif r.t0 < 16 * 3600 + 39 * 60:
            a_, f_ = dget(r.ticker, r.day, 'avail_open'), dget(r.ticker, r.day, 'fee_open'); s_ = 'daily open'
            if a_ != a_:
                pd_ = prev.get(r.day); a_, f_ = (dget(r.ticker, pd_, 'avail_close'), dget(r.ticker, pd_, 'fee_close')) if pd_ else (np.nan, np.nan)
        else:
            a_, f_ = dget(r.ticker, r.day, 'avail_close'), dget(r.ticker, r.day, 'fee_close'); s_ = 'daily close'
        av.append(a_); fe.append(f_); src.append(s_ if a_ == a_ else 'none')
    m['avail'] = av; m['fee'] = fe; m['bsrc'] = src
    return m


def parse_avail(x):
    if isinstance(x, str): return float(x.replace('>', '').replace(',', ''))
    return x


def md(df): return R.md(df, '{:.2f}')


def main():
    ev = pd.read_parquet('data/news/pr_study/llm_tape_events.parquet')
    ev['up5'] = np.log(ev.p_10 / ev.p_0) >= 0.05
    ev = ev[ev.event.isin(SHORT) | ev.up5].copy()
    D, I = daily(), intraday()
    m = state(ev, D, I)
    m['avail'] = m.avail.map(parse_avail).astype(float)
    m['need'] = 5000 / m.p_0
    m['borrowable'] = m.avail >= m.need
    m['short'] = -np.log(m.f_1800 / m.f_5).where((m.w_5 <= 60) & m.f_5.gt(0) & m.f_1800.gt(0))
    m['sig'] = np.where(m.event.isin(SHORT), m.event, 'up ≥5% at +10 s (other types)')
    m.to_parquet('data/news/borrow/short_events.parquet', index=False)

    print('# The release fades × IBKR borrow\n')
    print(f'{len(m)} short-candidate releases (ADV < \\$20M); borrow state from: {m.bsrc.value_counts().to_dict()}.\n')

    # calibration vs the Lightspeed ETB lists
    E = '/home/mrakgr/Trading-Edge/private_research/data/etb'
    etb = {os.path.basename(f)[:10]: set(open(f).read().split()) for f in glob.glob(E + '/*.txt')}
    c = m[m.day.isin(etb.keys()) & m.avail.notna()].copy()
    if len(c):
        c['ls_etb'] = [t in etb[d] for t, d in zip(c.ticker, c.day)]
        c['fee_b'] = pd.cut(c.fee, [-1, 0.5, 2, 10, 50, 1e9], labels=['≤0.5%', '0.5-2%', '2-10%', '10-50%', '>50%'])
        t = c.groupby('fee_b', observed=True).agg(n=('ls_etb', 'size'), lightspeed_etb=('ls_etb', 'mean'), ibkr_borrowable=('borrowable', 'mean')).reset_index()
        print(f'## Calibration — IBKR fee before the release vs the Lightspeed ETB list that morning ({len(c)} releases)\n')
        print(md(t), '\n')

    m['fee_b'] = pd.cut(m.fee, [-1, 0.5, 2, 10, 50, 1e9], labels=['≤0.5%', '0.5-2%', '2-10%', '10-50%', '>50%'])
    rows = []
    for sig, g in m.groupby('sig'):
        for nm, x in (('all', g), ('borrowable', g[g.borrowable]), ('not borrowable', g[~g.borrowable & g.avail.notna()]), ('no IBKR line', g[g.avail.isna()])):
            r = x.short.dropna()
            rows.append(dict(signal=sig, set=nm, releases=len(x), tradeable=len(r), short_mean=r.clip(-.5, .5).mean() * 100,
                             median=r.median() * 100, win=(r > 0).mean() * 100,
                             h1=r[x.loc[r.index, 'day'] < SPLIT].clip(-.5, .5).mean() * 100, h2=r[x.loc[r.index, 'day'] >= SPLIT].clip(-.5, .5).mean() * 100,
                             fee_median=x.fee.median()))
    print('## Short P&L at +30 min (entry +5 s), % — by borrowability before the release\n')
    print(md(pd.DataFrame(rows)), '\n')

    rows = []
    for (sig, fb), g in m[m.borrowable].groupby(['sig', 'fee_b'], observed=True):
        r = g.short.dropna()
        if len(r) < 5: continue
        rows.append(dict(signal=sig, fee=fb, tradeable=len(r), short_mean=r.clip(-.5, .5).mean() * 100, win=(r > 0).mean() * 100))
    print('## Borrowable shorts by fee bucket\n')
    print(md(pd.DataFrame(rows)), '\n')


if __name__ == '__main__':
    main()
