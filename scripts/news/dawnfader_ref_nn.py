#!/usr/bin/env python3
r"""§49bk (2) — do the new highs between the anchor and the 3-min mark matter? (2026-12-26, user: "Does the number of new highs between the anchor and the
3m mark really not matter? That is very weird.") Four checks on the reference book: equal weight per ticker-day, within the distance at entry, the same
ticker-days, and one-position-per-ticker books per count.
    cd research && python3 scripts/news/dawnfader_ref_nn.py > data/news/ah_spikers/dawnfader_ref_nn.md 2> logs/news_dawnfader_ref_nn.log"""
import numpy as np, pandas as pd
src = open('scripts/news/dawnfader_ref_report.py').read(); exec(src[:src.index("for c in range(0, 181, 60)")])
for c in range(0, 181, 60): X[f'tin{c}'] = X.t + c + 1
S = X[ok(180)].copy()
S['nb'] = pd.cut(S.nn180, [-1, 0, 2, 5, 20, 1e9], labels=['0 (DawnFader)', '1–2', '3–5', '6–20', '> 20'])
S['dent'] = 100 * (S.e180 / S.ewma - 1); S['stopped'] = S.tx180 >= 0
print('## A. Rows per ticker-day, and PF with every ticker-day weighted equally (the mean y of its rows in the bucket)\n')
print('| new highs | rows | ticker-days | rows per ticker-day (median · p90) | PF over rows AH / PM | PF over ticker-days AH / PM | stopped | median distance at entry % |\n|---|---|---|---|---|---|---|---|')
for k in S.nb.cat.categories:
    s = S[S.nb == k]; T = s.groupby(['ticker', 'day1', 'grp']).y180.agg(['mean', 'size']).reset_index()
    print(f'| {k} | {len(s):,} | {len(T):,} | {T["size"].median():.0f} · {T["size"].quantile(.9):.0f} | {pf(s.y180[s.grp == "AH"]):.2f} / {pf(s.y180[s.grp == "PM"]):.2f} | '
          f'{pf(T["mean"][T.grp == "AH"]):.2f} / {pf(T["mean"][T.grp == "PM"]):.2f} | {s.stopped.mean():.0%} | {s.dent.median():.0f} |')
print('\n## B. Within the distance at entry (both groups) — PF over ticker-days (equal weight) · ticker-days\n')
db = pd.cut(S.dent, [10, 20, 30, 50, 100, 1e9], right=False, labels=['+10–20', '+20–30', '+30–50', '+50–100', '≥ +100'])
T = S.assign(db=db).groupby(['ticker', 'day1', 'nb', 'db'], observed=True).y180.mean().reset_index()
print(T.groupby(['db', 'nb'], observed=True).y180.apply(lambda v: f'{pf(v):.2f} ({len(v):,})').unstack().to_markdown())
print('\n## C. The same ticker-days: ticker-days with BOTH a DawnFader setup and setups with 6+ new highs — PF over ticker-days, each kind\'s mean\n')
P = S.groupby(['ticker', 'day1', 'grp', S.nn180 == 0]).y180.mean().unstack()
P = P.dropna(); print(f'{len(P):,} ticker-days: DawnFader {pf(P[True]):.2f} vs the rows with new highs {pf(P[False]):.2f}; AH {pf(P[True].xs("AH", level="grp")):.2f} vs {pf(P[False].xs("AH", level="grp")):.2f}, '
                      f'PM {pf(P[True].xs("PM", level="grp")):.2f} vs {pf(P[False].xs("PM", level="grp")):.2f}')
print('\n## D. Books, one position per ticker — enter 3 min after any anchor whose 3 min printed this many new highs\n\n' + HDR)
for g in ('AH', 'PM'):
    for nm, m in (('0 (DawnFader)', S.nn180 == 0), ('1–2', S.nn180.between(1, 2)), ('3–5', S.nn180.between(3, 5)), ('6–20', S.nn180.between(6, 20)),
                  ('> 20', S.nn180 > 20), ('any', S.nn180 >= 0)):
        book_row(f'{g} {nm}', seq(S[(S.grp == g) & m], 'tin180', 'tx180'), 'y180')
