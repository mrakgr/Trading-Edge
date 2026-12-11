#!/usr/bin/env python3
r"""§29b — TAKE-PRIVATE / ACQUISITION PROPOSALS in 13D amendments (user 2026-12-11: "Test the amendments for take-private
proposals."). Every 13D and 13D/A 2024-01 → 2026-11 (data/news/edgar13d + edgar13da, 13,912 filings). Item 4 text: the XML
transactionPurpose (Dec 2024 on); for the HTML filings the plain text between "Item 4" and "Item 5". A PROPOSAL = item 4
matches a buy-the-company phrase (non-binding proposal / offer, going private, take private, proposal to acquire, acquire
all of the outstanding shares …) — first match per issuer per 90 days. Split:
  signed    the text also says a merger agreement was ENTERED INTO (usually announced by press release first)
  proposal  otherwise (an offer the board has not accepted — often public first here)
The offer price = the first "\$X per share / ordinary share / ADS" within 600 chars after the phrase; premium = price / p_0 − 1.
LONG, signal = acceptance + 30 s, tape / drift as edgar_events.py (fast = \$5k VWAP +5 s → +30 min).
    cd research && python3 scripts/news/edgar_13d_proposals.py > data/news/edgar13d/proposals.md 2> logs/news_edgar_13d_proposals.log
"""
import glob, html as H, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
import edgar_events as EV
import pr_tape_report as R
from edgar_13d import SUBJ, tag

EV.OUT = 'data/news/edgar13d/proposals_2024_26'
KEY = re.compile(r"non-?binding\s+(?:indicative\s+)?(?:proposal|offer|letter)|going[- ]private|take[- ]private|proposal\s+to\s+acquire|"
                 r"(?:acquire|purchase)\s+all\s+(?:of\s+)?the\s+(?:issued\s+and\s+)?outstanding|offer\s+to\s+acquire|acquisition\s+proposal", re.I)
PRICE = re.compile(r"(?:US)?\$\s?(\d{1,4}(?:,\d{3})*(?:\.\d{1,4})?)\s+(?:in\s+cash\s+)?per\s+(?:share|ordinary\s+share|common\s+share|ads|american\s+depositary)", re.I)
SIGNED = re.compile(r"entered\s+into\s+(?:an?\s+|the\s+)?(?:agreement\s+and\s+plan\s+of\s+merger|merger\s+agreement|definitive\s+(?:merger\s+)?agreement)", re.I)


def item4(g):
    xml = [b.decode('utf8', 'replace') for b in g[g.doc_type.str.contains('13D', na=False)].html if b and b.lstrip()[:5] == b'<?xml']
    if xml:
        t = re.sub(r'<!--.*?-->', '', xml[0], flags=re.S); p = tag(t, 'transactionPurpose')
        return H.unescape(p[0]) if p else '', 'xml'
    h = g[g.doc_type.str.contains('13D', na=False)]
    if not len(h): return '', 'none'
    t = H.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h.iloc[0].html.decode('utf8', 'replace'))))
    m = list(re.finditer(r'Item\s*4\.?\s*[:.\-–—]?\s*Purpose', t, re.I))
    if not m: return '', 'html'
    s = m[-1].start(); e = re.search(r'Item\s*5\.?\s*[:.\-–—]?\s*Interest', t[s:], re.I)
    return t[s:s + (e.start() if e else 20000)], 'html'


def filings():
    out = []
    for root in ('data/news/edgar13d/docs', 'data/news/edgar13da/docs'):
        for f in sorted(glob.glob(f'{root}/*/*.parquet')):
            d = pd.read_parquet(f); d = d[d.status == 'ok']
            for acc, g in d.groupby('accession'):
                txt, fmt = item4(g)
                m = KEY.search(txt)
                if not m: continue
                r = dict(accession=acc, form=g.form.iloc[0], acceptance_utc=g.acceptance_utc.iloc[0], fmt=fmt, phrase=m.group(0))
                idx = g[g.doc_type == 'INDEX']
                if len(idx):
                    for name, role, cik in SUBJ.findall(idx.iloc[0].html.decode('utf8', 'replace')):
                        if role == 'Subject' and 'subject_cik' not in r: r['subject_cik'], r['subject_name'] = int(cik), name
                        if role == 'Filed by' and 'filer' not in r: r['filer'] = name
                near = PRICE.search(txt[m.start():m.start() + 600])
                pm = near or PRICE.search(txt)
                r['offer_px'] = float(pm.group(1).replace(',', '')) if pm else np.nan
                r['price_near'] = near is not None
                # boilerplate = the generic Item 4 list ("… a merger, reorganization or take-private transaction that could result …")
                r['boiler'] = bool(re.search(r'take[- ]private\s+transaction\s+that\s+could', txt[m.start():m.start() + 80], re.I))
                dm = re.findall(r'(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+20\d\d',
                                txt[max(0, m.start() - 300):m.start() + 300])
                r['dates_near'] = '|'.join(dm)
                r['signed'] = bool(SIGNED.search(txt))
                r['snippet'] = txt[max(0, m.start() - 150):m.start() + 350].replace('\n', ' ')
                out.append(r)
    F = pd.DataFrame(out); F['acceptance_utc'] = pd.to_datetime(F.acceptance_utc, utc=True)
    return F


def main():
    F = filings(); F.to_parquet('data/news/edgar13d/proposal_filings.parquet', index=False)
    print(f'filings with a proposal phrase: {len(F)} ({F.form.value_counts().to_dict()}), with a price {F.offer_px.notna().mean():.0%}', file=sys.stderr, flush=True)
    tk = EV.common_ticker(pd.read_parquet('data/news/edgar/universe.parquet'))
    F['ticker'] = F.subject_cik.map(tk)
    F = F[F.ticker.notna()].sort_values(['subject_cik', 'acceptance_utc'])
    keep, last = [], {}
    for r in F.itertuples():
        t0 = last.get(r.subject_cik); keep.append(t0 is None or (r.acceptance_utc - t0).days >= 90)
        if keep[-1]: last[r.subject_cik] = r.acceptance_utc
    E = F[keep].reset_index(drop=True)
    E['id'] = 'prop:' + E.accession; E['first_utc'] = E.acceptance_utc
    X = EV.tape(E[['id', 'ticker', 'first_utc']])
    D = E.merge(X, on='id', how='left')
    D = D[D.p_0.notna() & ~D.split_today.fillna(False).astype(bool)].reset_index(drop=True)
    D = D.merge(R.liquidity(), on=['ticker', 'day'], how='left')
    D = EV.drift(D, EV.stats_index())
    D['fast'] = (D.f_1800 / D.f_5 - 1).where((D.w_5 <= 60) & D.f_5.gt(0) & D.f_1800.gt(0))
    D['prem'] = D.offer_px / D.p_0 - 1
    D['sess'] = np.select([D.overnight.fillna(False).astype(bool), D.t0 < 34200, D.t0 < EV.RTH1], ['overnight', 'pre', 'rth'], 'post')
    D['kind'] = np.where(D.signed, 'signed', 'proposal')
    D['prem_bin'] = pd.cut(D.prem, [-9, 0, 0.1, 0.25, 0.5, 99], labels=['≤ 0', '0-10%', '10-25%', '25-50%', '> 50%']).astype(str)
    D.to_parquet(f'{EV.OUT}.parquet', index=False)

    def summ(g):
        f = g.fast.dropna(); s = f.sort_values(ascending=False)
        return pd.Series(dict(events=len(g), tradeable=len(f), fast_mean=f.mean() * 100, fast_med=f.median() * 100, fast_win=(f > 0).mean() * 100,
                              fast_pf=EV.pf(f), pf_wo3=EV.pf(s.iloc[3:]), open_med=g.m_open.median() * 100, close_med=g.m_close.median() * 100,
                              close_mean=g.m_close.mean() * 100, c5_med=g.m_close5.median() * 100, prem_med=g.prem.median() * 100))
    print('# §29b — take-private / acquisition proposals in 13D and 13D/A, LONG, 2024-01 → 2026-11\n')
    print(f'{len(F)} filings with a proposal phrase on a listed common stock → {len(E)} events (first per issuer per 90 days), {len(D)} with a tape.\n')
    for by in (None, 'kind', 'prem_bin', 'sess', 'fmt'):
        T = summ(D).to_frame('all').T if by is None else D.groupby(by).apply(summ, include_groups=False)
        print(f'## {by or "all"}\n'); print(T.round(1).to_markdown(), '\n')
    print('## proposals (not signed) with a premium > 10 %\n')
    P = D[(D.kind == 'proposal') & (D.prem > 0.1)].sort_values('day')
    for r in P.itertuples():
        print(f'- {r.day} {r.sess} {r.ticker} p0 {r.p_0:.2f} offer {r.offer_px:.2f} ({r.prem * 100:+.0f}%) fast {r.fast * 100:+.1f}% '
              f'close {r.m_close * 100:+.1f}% — {r.filer}: …{r.snippet[100:330]}…')


if __name__ == '__main__':
    main()
