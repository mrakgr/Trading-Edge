#!/usr/bin/env python3
r"""§29 — ACTIVIST / CONTROL STAKES: the initial Schedule 13D (user 2026-12-11: "go over the activist stakes"; §28's list:
"SC 13D — 71-74 % of its big moves came with the tape flat before the filing; 6.8 % of filings moved ≥ 10 %").
Data: every initial 13D 2024-01 → 2026-11 (edgar_filing_docs.py --forms 'SC 13D,SCHEDULE 13D' --xml --keep-index →
data/news/edgar13d/docs). Parsed for FREE, no LLM:
  - subject (issuer) CIK and filer: the EDGAR index page ("(Subject)" / "(Filed by)")
  - from Dec 2024 the 13D is structured XML (schedule13D X0202): per reporting person percentOfClass, aggregateAmountOwned,
    typeOfReportingPerson (IN/CO/PN/IA/OO/HC…), fundType (WC/AF/PF/BK/OO…), dateOfEvent, item 4 transactionPurpose text
  - 2024 HTML: row 13 "PERCENT OF CLASS" by regex (best effort), no purpose
Event = the first initial 13D per issuer per 20 days, on a listed common stock (universe CS/ADRC). LONG side. The signal =
acceptance + 30 s (§28j: the measured posting lag ≈ 31 s). Tape, drift and the §28g run-up control as edgar_events.py
(fast = \$5k VWAP +5 s → +30 min; close / c5 = from p_0 to the close / 5th close; beat = beats its no-event cell).
    cd research && python3 scripts/news/edgar_13d.py > data/news/edgar13d/events.md 2> logs/news_edgar_13d.log
"""
import glob, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
import edgar_events as EV
import pr_tape_report as R

EV.OUT = 'data/news/edgar13d/events_2024_26'
SUBJ = re.compile(r'companyName">\s*([^<]*?)\s*\((Subject|Filed by)\).*?CIK=(\d{10})', re.S)
NUM = lambda s: float(s) if s not in (None, '') else np.nan


def tag(t, name):
    return re.findall(rf'<{name}>(.*?)</{name}>', t, re.S)


def parse_filing(g):
    r = dict(accession=g.accession.iloc[0], form=g.form.iloc[0], acceptance_utc=g.acceptance_utc.iloc[0])
    idx = g[g.doc_type == 'INDEX']
    if len(idx):
        h = idx.iloc[0].html.decode('utf8', 'replace')
        for name, role, cik in SUBJ.findall(h):
            if role == 'Subject' and 'subject_cik' not in r: r['subject_cik'], r['subject_name'] = int(cik), name
            if role == 'Filed by' and 'filer' not in r: r['filer'], r['filer_cik'] = name, int(cik)
    xml = [b.decode('utf8', 'replace') for b in g[g.doc_type.str.contains('13D', na=False)].html if b and b.lstrip()[:5] == b'<?xml']
    if xml:
        t = re.sub(r'<!--.*?-->', '', xml[0], flags=re.S)
        pc = [NUM(x) for x in tag(t, 'percentOfClass')]
        r['pct'] = max(pc) if pc else np.nan
        sh = [NUM(x) for x in tag(t, 'aggregateAmountOwned')]
        r['shares'] = max(sh) if sh else np.nan
        r['person_types'] = '|'.join(sorted(set(tag(t, 'typeOfReportingPerson'))))
        r['fund_types'] = '|'.join(sorted(set(tag(t, 'fundType'))))
        r['n_persons'] = len(tag(t, 'reportingPersonInfo'))
        ev = tag(t, 'dateOfEvent'); r['date_of_event'] = ev[0] if ev else None
        pu = tag(t, 'transactionPurpose'); r['purpose'] = pu[0].strip() if pu else None
        cik = tag(t, 'issuerCIK')
        if cik and 'subject_cik' not in r: r['subject_cik'] = int(cik[0])
        r['fmt'] = 'xml'
    else:
        h = g[g.doc_type.str.contains('13D', na=False)]
        if len(h):
            t = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h.iloc[0].html.decode('utf8', 'replace'))).replace('&nbsp;', ' ')
            m = re.findall(r'PERCENT OF CLASS REPRESENTED BY AMOUNT IN ROW \(?11\)?\s*:?\s*([0-9]+(?:\.[0-9]+)?)\s*%', t, re.I)
            r['pct'] = max(float(x) for x in m) if m else np.nan
            ty = re.findall(r'TYPE OF REPORTING PERSON[^A-Z]*?\)?\s*([A-Z]{2})\b', t)
            r['person_types'] = '|'.join(sorted(set(ty)))
        r['fmt'] = 'html'
    return r


def filings():
    out = []
    for f in sorted(glob.glob('data/news/edgar13d/docs/*/*.parquet')):
        d = pd.read_parquet(f)
        d = d[d.status == 'ok']
        for _, g in d.groupby('accession'): out.append(parse_filing(g))
    F = pd.DataFrame(out)
    F['acceptance_utc'] = pd.to_datetime(F.acceptance_utc, utc=True)
    return F


def main():
    F = filings()
    F.to_parquet('data/news/edgar13d/filings.parquet', index=False)
    print(f'filings {len(F)}: subject found {F.subject_cik.notna().mean():.1%}, pct found {F.pct.notna().mean():.1%} '
          f'(xml {F[F.fmt == "xml"].pct.notna().mean():.1%}, html {F[F.fmt == "html"].pct.notna().mean():.1%})', file=sys.stderr, flush=True)
    tk = EV.common_ticker(pd.read_parquet('data/news/edgar/universe.parquet'))
    F['ticker'] = F.subject_cik.map(tk)
    F = F[F.ticker.notna()].sort_values(['subject_cik', 'acceptance_utc'])
    keep, last = [], {}
    for r in F.itertuples():
        t0 = last.get(r.subject_cik)
        keep.append(t0 is None or (r.acceptance_utc - t0).days >= 20)
        if keep[-1]: last[r.subject_cik] = r.acceptance_utc
    E = F[keep].reset_index(drop=True)
    E['id'] = '13d:' + E.accession; E['side'] = 1; E['first_utc'] = E.acceptance_utc
    print(f'events on listed common stock: {len(E)}', file=sys.stderr, flush=True)
    X = EV.tape(E[['id', 'ticker', 'first_utc']])
    D = E.merge(X, on='id', how='left')
    D = D[D.p_0.notna() & ~D.split_today.fillna(False).astype(bool)].reset_index(drop=True)
    D = D.merge(R.liquidity(), on=['ticker', 'day'], how='left')
    D = EV.drift(D, EV.stats_index())
    D['fast'] = (D.f_1800 / D.f_5 - 1).where((D.w_5 <= 60) & D.f_5.gt(0) & D.f_1800.gt(0))
    D['s_close'], D['s_close5'], D['s_open'] = D.m_close, D.m_close5, D.m_open
    D['pre1h'] = (D.p_0 / D.p_m3600 - 1).where((D.t0 >= 34200 + 3600) & (D.t0 < EV.RTH1))
    D['sess'] = np.select([D.overnight.fillna(False).astype(bool), D.t0 < 34200, D.t0 < EV.RTH1], ['overnight', 'pre', 'rth'], 'post')
    D['year'] = D.day.str[:4]
    C = pd.read_parquet('data/news/edgar_llm/runup_baseline_cells.parquet'); C['ru2'] = C.ru2.astype(str); C['px'] = C.px.astype(str)
    D['ru2'] = pd.cut(D.runup5, [0, 1.1, 1.25, 1.5, 2, 3, 1e9], labels=['< 1.1x', '1.1-1.25x', '1.25-1.5x', '1.5-2x', '2-3x', '≥ 3x']).astype(str)
    D['px'] = pd.cut(D.p_0, [0, 1, 5, 20, 1e9], labels=['< $1', '$1-5', '$5-20', '≥ $20']).astype(str)
    D = D.merge(C[['ru2', 'px', 'base_med']], on=['ru2', 'px'], how='left')
    D['beat'] = (D.s_close5 > -D.base_med).astype(float)
    D.loc[D.s_close5.isna() | D.base_med.isna(), 'beat'] = np.nan
    D.to_parquet(f'{EV.OUT}.parquet', index=False)

    def summ(g):
        f = g.fast.dropna(); liq = g[g.adv20_prior >= 1e6].fast.dropna(); b = g.beat.dropna()
        return pd.Series(dict(events=len(g), tradeable=len(f), fast_mean=f.mean() * 100, fast_med=f.median() * 100, fast_win=(f > 0).mean() * 100,
                              fast_pf=EV.pf(f), liq_n=len(liq), liq_mean=liq.mean() * 100, close_med=g.s_close.median() * 100,
                              close_mean=g.s_close.mean() * 100, c5_med=g.s_close5.median() * 100, c5_mean=g.s_close5.mean() * 100,
                              beat_cell=b.mean() * 100 if len(b) else np.nan, beat_n=len(b), pre1h_med=g.pre1h.median() * 100))
    D['pct_bin'] = pd.cut(D.pct, [0, 5, 10, 20, 50, 101], right=False, labels=['< 5', '5-10', '10-20', '20-50', '≥ 50']).astype(str)
    D['ptype'] = np.select([D.person_types.fillna('').str.contains('IA|PN'), D.person_types.fillna('').str.contains('CO|HC'),
                            D.person_types.fillna('').str.fullmatch('IN')], ['fund (IA/PN)', 'company (CO/HC)', 'individual only'], 'other / unknown')
    print('# §29 — the initial 13D, LONG, 2024-01 → 2026-11\n')
    print(f'{len(F)} filings with a listed common subject; {len(D)} events with a tape (one per issuer per 20 days).\n')
    for by in (None, 'year', 'sess', 'px', 'pct_bin', 'ptype', 'ru2'):
        T = summ(D).to_frame('all').T if by is None else D.groupby(by).apply(summ, include_groups=False)
        print(f'## {by or "all"}\n'); print(T.round(1).to_markdown(), '\n')


if __name__ == '__main__':
    main()
