#!/usr/bin/env python3
r"""§49bk report — the DawnFader reference book (dawnfader_ref.parquet). Busted days out (every busts*.parquet, n_bust ≥ 100). Group AH = D's after-hours high
≥ +20 % over D's close. Books = one position per ticker (§49bf's sequence: the stop's cover frees the ticker, a time exit ends its day, ≤ 9 legs).
    cd research && python3 scripts/news/dawnfader_ref_report.py > data/news/ah_spikers/dawnfader_ref.md 2> logs/news_dawnfader_ref_report.log"""
import glob, numpy as np, pandas as pd
bad = set()
for f in glob.glob('data/news/ah_spikers/busts*.parquet'):
    B = pd.read_parquet(f); bad |= set(B[B.n_bust >= 100][['ticker', 'day1']].itertuples(index=False, name=None))
X = pd.read_parquet('data/news/ah_spikers/dawnfader_ref.parquet'); n0 = len(X)
X = X[[(t, d) not in bad for t, d in zip(X.ticker, X.day1)]].copy()
X['grp'] = np.where(X.ah_ret >= 0.2, 'AH', 'PM'); X['yr'] = X.day1.str[:4].astype(int); X['era'] = np.where(X.yr <= 2023, '2016–23', '2024–26')
X['elig'] = X.sess_hi | (X.below >= 10); X['dew'] = 100 * (X.px / X.ewma - 1)
def pf(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]; l = -x[x < 0].sum(); return x[x > 0].sum() / l if l > 0 else np.nan
def ok(m): return X.elig & X[f'gate{m}'] & (X[f'cont{m}'] >= 162) & (X.t + m + 1 < 25200) & X[f'y{m}'].notna()
def seq(S, tin, tout):
    """the one-position-per-ticker book from setups S: t_in / t_out column names; returns the kept rows"""
    S = S.assign(_ti=S[tin].to_numpy(), _to=S[tout].to_numpy()).sort_values(['ticker', 'day1', '_ti']); keep = []
    for _, g in S.groupby(['ticker', 'day1'], sort=False):
        tfree = 0; n = 0
        for i, ti, to in zip(g.index, g._ti.to_numpy(), g._to.to_numpy()):
            if ti < tfree: continue
            keep.append(i); n += 1
            if to < 0 or n >= 9: break
            tfree = to
    return S.loc[keep]
def book_row(name, B, ycol):
    if not len(B): return
    T = B.groupby(['ticker', 'day1'])[ycol].sum(); y = B[ycol]
    print(f'| {name} | {len(B):,} | {len(T):,} | {pf(y):.2f} | {y.mean():+.2f} | {pf(y - 0.3):.2f} | {pf(y[B.era == "2016–23"]):.2f} / {pf(y[B.era == "2024–26"]):.2f} | '
          f'{(B[ycol.replace("y", "tx")] >= 0).mean():.0%} | {T.min():.0f} | {y.sum():,.0f} |')
HDR = '| book | legs | ticker-days | PF | mean % | net PF 0.3 % | 2016–23 / 2024–26 | stopped | worst ticker-day Σ % | Σ % |\n|---|---|---|---|---|---|---|---|---|---|'
for c in range(0, 181, 60): X[f'tin{c}'] = X.t + c + 1
print(f'# §49bk The DawnFader reference book\n\n{n0:,} anchors (every 20-min high 04:00–07:00 at the +10 % EWMA gate), {n0 - len(X):,} on busted days out. '
      'Rule C everywhere (a session high or ≥ 10 % below it). y = the stop armed at the entry; ya = the stop armed 3 min after the anchor.\n')
# ---- 0. DawnFader itself
DF = X[ok(180) & (X.nn180 == 0)]
print('## 0. DawnFader = the anchors with no new high in the 3 min after (mark 180 s)\n')
print(f'mc = 0: {len(DF):,} setups, PF AH {pf(DF.y180[DF.grp == "AH"]):.2f} / PM {pf(DF.y180[DF.grp == "PM"]):.2f}.\n\n{HDR}')
for g in ('AH', 'PM'): book_row(f'DawnFader {g}', seq(DF[DF.grp == g], 'tin180', 'tx180'), 'y180')
# ---- 1. at the high, the stop armed 3 min later
print('\n## 1. Short AT the 20-min high (mark 0) — the stop armed at the entry (y) vs 3 min after the anchor (ya)\n')
print('dec = a_300 < 0 at the high; r = the volume ratio at the high.\n\n' + HDR)
Z = X[ok(0) & X.ya0.notna()]
for g in ('AH', 'PM'):
    for nm, m in (('every high', True), ('dec', Z.a_300 < 0), ('dec · r ≤ 0.7', (Z.a_300 < 0) & (Z.r <= 0.7))):
        S = Z[(Z.grp == g) & m]
        book_row(f'{g} {nm} · stop at entry', seq(S, 'tin0', 'tx0'), 'y0'); book_row(f'{g} {nm} · **stop armed at +3 min**', seq(S, 'tin0', 'txa0'), 'ya0')
# ---- 2. earlier DawnFader entries when the anchor's volume was fading
print('\n## 2. Enter DawnFader EARLIER: at 1 / 2 min after the anchor when no new high has printed yet\n')
print('mc = 0, stopped PF (setups) — by the anchor\'s volume ratio r. Mark m: no new high in (anchor, anchor + m], the gate and continuity at the decision bar.\n')
print('| group | entry at | r ≤ 0.7: stop at entry · armed at +3 min | r > 0.7: stop at entry · armed at +3 min |\n|---|---|---|---|')
for g in ('AH', 'PM'):
    for m in (60, 120, 180):
        S = X[ok(m) & (X[f'nn{m}'] == 0) & (X.grp == g)]; c = []
        for lo in (S.r <= 0.7, S.r > 0.7):
            s = S[lo]; c.append(f'{pf(s[f"y{m}"]):.2f} · {pf(s[f"ya{m}"]):.2f} ({len(s):,})')
        print(f'| {g} | +{m // 60} min | ' + ' | '.join(c) + ' |')
print('\n**Books: the hybrid** — r ≤ 0.7 at the anchor → enter at +1 or +2 min (no new high yet), else wait the 3 min (DawnFader)\n\n' + HDR)
for g in ('AH', 'PM'):
    for m in (60, 120):
        for arm in ('y', 'ya'):
            E = X[ok(m) & (X[f'nn{m}'] == 0) & (X.grp == g) & (X.r <= 0.7)]; L = X[ok(180) & (X.nn180 == 0) & (X.grp == g) & (X.r > 0.7)]
            E = E.assign(ti=E[f'tin{m}'], to=E[f'{"txa" if arm == "ya" else "tx"}{m}'], yy=E[f'{arm}{m}'])
            L = L.assign(ti=L.tin180, to=L.tx180, yy=L.y180)
            B = seq(pd.concat([E, L]), 'ti', 'to').rename(columns={'yy': 'y_b', 'to': 'tx_b'})
            book_row(f'{g} hybrid +{m // 60} min · {"stop armed at +3 min" if arm == "ya" else "stop at entry"}', B, 'y_b')
# ---- 2b. new highs since the anchor
print('\n## 2b. The new highs after the anchor — entry at +3 min after the ORIGINAL anchor, by the count of new highs in between (mc = 0, stopped PF · legs)\n')
print('| new highs in the 3 min | AH | PM | up180 median % |\n|---|---|---|---|')
S = X[ok(180)]; b = pd.cut(S.nn180, [-1, 0, 1, 2, 5, 20, 1e9], labels=['0 (DawnFader)', '1', '2', '3–5', '6–20', '> 20'])
for k in b.cat.categories:
    s = S[b == k]
    print(f'| {k} | ' + ' | '.join(f'{pf(s.y180[s.grp == g]):.2f} ({(s.grp == g).sum():,})' for g in ('AH', 'PM')) + f' | {s.up180.median():.1f} |')
# ---- 3. the features on DawnFader
print('\n## 3. New features on DawnFader\'s setups (mc = 0, stopped PF · setups)\n')
for col, nm, q in (('rv20', 'rv20 = the last ~20 min\'s shares (EWMA, half-life 20 min) ÷ the 60-session median daily volume', None),
                   ('dv20', 'dv20 = the \\$ traded in the last ~20 min (the same EWMA)', [0, 5e4, 2e5, 1e6, 5e6, 1e18]),
                   ('volat', 'volat = FlushFader\'s volat_20m (bp per 30-bar slot)', None)):
    S = DF[DF[col].notna()]
    b = pd.qcut(S[col], 5) if q is None else pd.cut(S[col], q, right=False)
    print(f'**{nm}**\n\n| band | AH | PM | 2016–23 / 2024–26 (both) | Spearman ρ with y (AH · PM) |\n|---|---|---|---|---|')
    rho = ' · '.join(f'{S[S.grp == g][col].corr(S[S.grp == g].y180, method="spearman"):+.3f}' for g in ('AH', 'PM'))
    for i, k in enumerate(b.cat.categories):
        s = S[b == k]
        lab = f'{k.left:.3g}…{k.right:.3g}' if q is None else f'\\${k.left / 1e3:,.0f}k…' + ('' if k.right > 1e17 else f'\\${k.right / 1e3:,.0f}k')
        print(f'| {lab} | ' + ' | '.join(f'{pf(s.y180[s.grp == g]):.2f} ({(s.grp == g).sum():,})' for g in ('AH', 'PM'))
              + f' | {pf(s.y180[s.era == "2016–23"]):.2f} / {pf(s.y180[s.era == "2024–26"]):.2f} | {rho if i == 0 else ""} |')
    print(f'\nSpearman ρ with the distance over the EWMA: {S[col].corr(S.dew, method="spearman"):+.2f}\n')
# ---- 3b. continuity BEFORE the anchor (§49bi/bj's candidate filter, found to matter)
print('**cont_hi = the bars in the 180 s up to the anchor** (§49bi / §49bj required ≥ 162 here, which kept 6,379 of DawnFader\'s legs)\n')
print('| cont_hi | AH | PM | 2016–23 / 2024–26 (both) |\n|---|---|---|---|')
b = pd.cut(DF.cont_hi, [0, 60, 120, 162, 181], right=False, labels=['< 60', '60–119', '120–161', '≥ 162'])
for k in b.cat.categories:
    s = DF[b == k]
    print(f'| {k} | ' + ' | '.join(f'{pf(s.y180[s.grp == g]):.2f} ({(s.grp == g).sum():,})' for g in ('AH', 'PM')) + f' | {pf(s.y180[s.era == "2016–23"]):.2f} / {pf(s.y180[s.era == "2024–26"]):.2f} |')
print(f'\nSpearman ρ with the distance over the EWMA: {DF.cont_hi.corr(DF.dew, method="spearman"):+.2f}; with dv20: {DF.cont_hi.corr(DF.dv20, method="spearman"):+.2f}')
