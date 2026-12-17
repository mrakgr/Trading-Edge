#!/usr/bin/env python3
r"""§45 — TAKEOVERS THAT FAIL: a terminated deal, a withdrawn offer, a rejected proposal (user 2026-12-17: "We should look into
takeover proposals failing and being withdrawn. I bet those trades could have an edge." → "Yes" to labelling the roles and
measuring the target's side to the close and 5 days).

First look (§45 intro): the headline search alone mixes the target (whose takeover premium deflates: short) with the acquirer
(relief: up). So every headline match is labelled, per ticker, by Haiku (sync API, structured output, thinking off):
  role      target_being_acquired | acquirer | merger_of_equals_party | not_a_party
  outcome   deal_terminated | offer_withdrawn | offer_rejected_by_target | still_pending_or_other | not_about_an_acquisition
  plus the per-share price of the deal that ended, whether it is a SPAC combination, who ended it.
Candidates: the single-ticker releases of both eras with a text (the main pass's inputs, every ADV tier) and the M&A-looking
multi-ticker releases (the multi pass's inputs), titled with a termination / withdrawal / rejection word AND a deal word,
not an ATM / credit line / offering / licence. Outcomes from the tape (the tape-study rows: f_5 = the $5k VWAP from + 5 s,
f_1800; p_300 = the last print at + 5 min) and daily_adjusted (the sessions' closes in the release day's share scale):
SHORT returns entry → + 30 min, → the session's close (pre / RTH: that day; after hours: the next), → day + 1, → day + 5.
    cd research && PY=~/venvs/vllm/bin/python
    python3 scripts/news/deal_breaks.py build        # → data/news/deal_breaks/candidates.parquet
    $PY scripts/news/deal_breaks.py label            # → data/news/deal_breaks/labels.parquet (~$0.05)
    python3 scripts/news/deal_breaks.py report > data/news/deal_breaks/report.md
"""
import argparse, glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd

OUT = 'data/news/deal_breaks'
RX = re.compile(r'(?i)terminat\w*|withdr[ae]w\w*|\brejects?\b|\brejected\b|abandon\w*|walk(s|ed)? away|calls? off|ends? (talks|discussions)|'
                r'no longer (pursu|consider)|(will|decided) not (to )?proceed|discontinu\w*')
DEAL = re.compile(r'(?i)merger|acquisition|acquire|takeover|tender offer|buyout|proposal|\boffer\b|transaction|take[- ]private|'
                  r'going[- ]private|business combination')
NOISE = re.compile(r'(?i)at[- ]the[- ]market|equity (line|purchase)|credit (agreement|facility)|\bnotes\b|offering|\blease\b|licen[cs]e|'
                   r'distribution agreement|supply agreement')
SCHEMA = {'type': 'object', 'additionalProperties': False, 'properties': {
    'role': {'type': 'string', 'enum': ['target_being_acquired', 'acquirer', 'merger_of_equals_party', 'not_a_party']},
    'outcome': {'type': 'string', 'enum': ['deal_terminated', 'offer_withdrawn', 'offer_rejected_by_target', 'still_pending_or_other',
                                           'not_about_an_acquisition']},
    'ended_by': {'type': 'string', 'enum': ['target', 'acquirer', 'mutual', 'regulator_or_court', 'shareholder_vote', 'not_stated', 'not_applicable']},
    'deal_price_per_share': {'type': ['number', 'null']},
    'spac_combination': {'type': 'boolean'},
}, 'required': ['role', 'outcome', 'ended_by', 'deal_price_per_share', 'spac_combination']}
SYSTEM = ("You read a press release and answer for ONE named company (its ticker is given). Report only what the text states. "
          "role: that company's side of the acquisition or merger the release is about — target_being_acquired (someone would buy "
          "it, or it is the company an offer was made for), acquirer (it would buy another company or business), "
          "merger_of_equals_party, or not_a_party. outcome: deal_terminated = a signed merger / acquisition agreement was "
          "terminated, abandoned or failed; offer_withdrawn = an offer, proposal or tender offer was withdrawn or lapsed; "
          "offer_rejected_by_target = the target's board rejected an offer or proposal (the bidder may still pursue it); "
          "still_pending_or_other = the deal goes on, closed, was amended or extended, or anything else; "
          "not_about_an_acquisition = the release is not about acquiring a company (an ATM program, a credit line, a contract, "
          "a licence, a product). ended_by: who ended it. deal_price_per_share: the per-share price of the deal or offer that "
          "ended, as a plain number (null if not stated). spac_combination: the deal is a SPAC business combination.")


def cmd_build(a):
    rows = []
    for era, files in (('Benzinga', ['data/news/pr_llm/full_input.parquet', 'data/news/pr_llm/full_input_liquid.parquet']),
                       ('NewsWare', ['data/news/pr_llm/nw_full_input.parquet', 'data/news/pr_llm/nw_full_input_liquid.parquet'])):
        for f in files:
            d = pd.read_parquet(f, columns=['id', 'ticker', 'title', 'text'])
            m = d.title.str.contains(RX, na=False) & d.title.str.contains(DEAL, na=False) & ~d.title.str.contains(NOISE, na=False)
            rows.append(d[m].assign(era=era, multi=False))
        mf = 'data/news/pr_llm/' + ('nw_' if era == 'NewsWare' else '') + 'multi_haiku55/input.parquet'
        d = pd.read_parquet(mf)
        m = d.title.str.contains(RX, na=False) & d.title.str.contains(DEAL, na=False) & ~d.title.str.contains(NOISE, na=False)
        x = d[m].copy()
        x['ticker'] = x.tickers.map(lambda t: list(t) if not isinstance(t, str) else json.loads(t) if t.startswith('[') else t.split(','))
        x = x.explode('ticker')
        rows.append(x[['id', 'ticker', 'title', 'text']].assign(era=era, multi=True))
    C = pd.concat(rows, ignore_index=True)
    C['id'] = C.id.astype(str); C = C.drop_duplicates(['id', 'ticker']).reset_index(drop=True)
    os.makedirs(OUT, exist_ok=True); C.to_parquet(f'{OUT}/candidates.parquet', index=False)
    print(f'{len(C)} (release, ticker) candidates: {C.groupby(["era", "multi"]).size().to_dict()}; {C.id.nunique()} releases')


def cmd_label(a):
    from concurrent.futures import ThreadPoolExecutor
    from pr_llm_haiku_batch import client, MODEL, PRICE_IN, PRICE_OUT
    C = pd.read_parquet(f'{OUT}/candidates.parquet'); c = client()
    def one(r):
        msg = f"Company: {r.ticker}\nHeadline: {r.title}\n\nRelease text:\n{(r.text or '')[:12000]}"
        for attempt in range(4):
            try:
                m = c.messages.create(model=MODEL, max_tokens=300, thinking={'type': 'disabled'},
                                      system=[{'type': 'text', 'text': SYSTEM, 'cache_control': {'type': 'ephemeral'}}],
                                      output_config={'effort': 'low', 'format': {'type': 'json_schema', 'schema': SCHEMA}},
                                      messages=[{'role': 'user', 'content': msg}])
                d = json.loads(''.join(b.text for b in m.content if b.type == 'text'))
                return dict(id=r.id, ticker=r.ticker, **d, tin=m.usage.input_tokens, tout=m.usage.output_tokens, err='')
            except Exception as e:
                err = f'{type(e).__name__}: {e}'
        return dict(id=r.id, ticker=r.ticker, err=err)
    with ThreadPoolExecutor(8) as ex: L = pd.DataFrame(list(ex.map(one, C.itertuples())))
    L.to_parquet(f'{OUT}/labels.parquet', index=False)
    cost = (L.tin.sum() * PRICE_IN + L.tout.sum() * PRICE_OUT) / 1e6 if 'tin' in L else 0
    print(f'{len(L)} labelled, {int((L.err != "").sum())} errors, ${cost:.2f}; roles {L.role.value_counts().to_dict()}; '
          f'outcomes {L.outcome.value_counts().to_dict()}')


def cmd_report(a):
    import duckdb
    C = pd.read_parquet(f'{OUT}/candidates.parquet'); L = pd.read_parquet(f'{OUT}/labels.parquet')
    X = C.merge(L, on=['id', 'ticker'], how='inner'); X = X[X.err == '']
    tape = []
    for root in ('data/news/pr_study', 'data/news/pr_study_nw'):
        for f in sorted(glob.glob(f'{root}/llm_tape_events*.parquet')) + sorted(glob.glob(f'{root}/events/*.parquet')):
            have = pd.read_parquet(f).columns
            cols = [c for c in ('id', 'ticker', 'day', 't0', 'sess', 'overnight', 'p_0', 'p_300', 'f_5', 'w_5', 'f_1800') if c in have]
            tape.append(pd.read_parquet(f, columns=cols))
    T = pd.concat(tape, ignore_index=True); T['id'] = T.id.astype(str); T = T.drop_duplicates(['id', 'ticker'])
    X = X.merge(T, on=['id', 'ticker'], how='inner')
    # the multi-ticker rows carry no session: from the release time (t0, seconds of the ET day), as pr_tape_report does
    ovn = X.overnight.fillna(False).astype(bool)
    X['sess'] = np.select([ovn, X.t0 < 34200, X.t0 < 57600], ['overnight', 'pre', 'rth'], 'post')
    # a "mini-tender" (a below-market tender for a sliver of the shares, the company recommends rejecting it) is no takeover
    X = X[~X.title.str.contains(r'(?i)mini-?tender', na=False)].reset_index(drop=True)
    post = X.sess.eq('post') | X.sess.eq('overnight')
    X['entry'] = np.where((X.w_5 <= 60) & X.f_5.gt(0), X.f_5, X.p_300)
    # the daily closes × n from the release day (k = 0) on; the release day's n gives the entry's scale
    con = duckdb.connect('data/trading.db', read_only=True); con.execute("SET memory_limit='3GB'")
    con.register('ev', X[['ticker', 'day']].drop_duplicates())
    D = con.execute("""select d.ticker, ev.day, d.date, d.close, d.n,
                              row_number() over (partition by d.ticker, ev.day order by d.date) - 1 as k
                       from daily_adjusted d join ev on d.ticker = ev.ticker
                        and d.date >= cast(ev.day as date) and d.date <= cast(ev.day as date) + 14""").df()
    D['day'] = D.day.astype(str)
    first = D[D.k == 0].set_index(['ticker', 'day'])
    X = X.join(first[['date', 'n']].rename(columns={'date': 'd0', 'n': 'n0'}), on=['ticker', 'day'])
    X = X[X.d0.astype(str) == X.day]                       # the release day itself traded (else no scale)
    cn = D.assign(cn=D.close * D.n).pivot_table(index=['ticker', 'day'], columns='k', values='cn')
    X = X.join(cn, on=['ticker', 'day'])
    base = X.entry * X.n0                                   # the entry on the close × n scale
    k0 = np.where(post.loc[X.index], 1, 0)
    def at(k):
        return np.array([X.iloc[i].get(int(k[i]), np.nan) if int(k[i]) in X.columns else np.nan for i in range(len(X))], dtype=float)
    X['S30'] = -(X.f_1800 / X.f_5 - 1).where((X.w_5 <= 60) & X.f_5.gt(0) & X.f_1800.gt(0))
    X['Sclose'] = 1 - at(k0) / base
    X['S1'] = 1 - at(k0 + 1) / base
    X['S5'] = 1 - at(k0 + 5) / base
    X.to_parquet(f'{OUT}/outcomes.parquet', index=False)
    bad = X[(X[['Sclose', 'S1', 'S5']].abs() > 0.9).any(axis=1)]
    if len(bad):
        print(f'⚠ {len(bad)} rows with a |return| > 90 % (a scale problem?) — excluded:', bad[['day', 'ticker', 'entry', 'n0', 'Sclose']].to_dict('records'), file=sys.stderr)
        X = X.drop(bad.index)

    def summ(g):
        o = dict(n=len(g))
        for c in ('S30', 'Sclose', 'S1', 'S5'):
            r = g[c].dropna()
            o[c] = f'{r.mean() * 100:+.1f} / {r.median() * 100:+.1f} ({len(r)}, {(r > 0).mean():.0%})' if len(r) else ''
        return pd.Series(o)
    print('# §45 Takeovers that fail — the target, the acquirer, by outcome\n')
    print(f'{len(X)} labelled (release, ticker) rows with a tape and daily closes. SHORT returns, mean / median % (n, win); entry = the '
          '$5k VWAP from + 5 s (traded within 60 s) else the last print at + 5 min; the close = the release session\'s (after hours: '
          'the next session); + 1 / + 5 = sessions after it. Model returns: no fees, spread or borrow.\n')
    g = X[(X.outcome != 'not_about_an_acquisition')]
    t = g.groupby(['role', 'outcome']).apply(summ, include_groups=False).reset_index()
    print(t.to_markdown(index=False), '\n')
    tg = g[(g.role == 'target_being_acquired') & g.outcome.isin(['deal_terminated', 'offer_withdrawn']) & ~g.spac_combination.astype(bool)]
    print('## The target\'s side, terminated or withdrawn, no SPAC: by who ended it and by era\n')
    print(tg.groupby('ended_by').apply(summ, include_groups=False).reset_index().to_markdown(index=False), '\n')
    print(tg.groupby('era').apply(summ, include_groups=False).reset_index().to_markdown(index=False), '\n')
    cols = ['day', 'ticker', 'sess', 'era', 'outcome', 'ended_by', 'deal_price_per_share', 'p_0', 'S30', 'Sclose', 'S1', 'S5', 'title']
    print(tg.sort_values('day')[cols].assign(title=tg.title.str[:60]).to_markdown(index=False, floatfmt='.3f'))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['build', 'label', 'report']); a = ap.parse_args()
    {'build': cmd_build, 'label': cmd_label, 'report': cmd_report}[a.cmd](a)
