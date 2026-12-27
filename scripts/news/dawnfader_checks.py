#!/usr/bin/env python3
r"""§49bq — three checks before DawnFader's production build (2026-12-27, user: "We should compare that with using the final EWMA level instead.
Apart from that let's run the two checks you've mentioned").
  (1) THE GROUP DEFINITION: AH = D's after-hours HIGH >= +20 % over D's close (the decided split) vs the FINAL EWMA (D's 09:30–20:00 volume-weighted EWMA,
      30-min half-life, at 20:00) over D's close at +5 / +10 / +20 %, and no split with the EWMA's gap over the close as a feature. Each split's groups are
      fitted on their own with the decided model (dist + dv + volat + r); the comparison is the WHOLE book's sized PF.
  (2) THE RELEASE FLAG AND D's MOVE on top of the decided model: rel_ah = a release on D 16:00–20:00, rel_pre = a release on D+1 at or before the decision
      second (the overnight ones are stamped 04:00 of D+1), dD = D's close / D−1's close − 1 (a split between D−1 and D drops the setup from that test).
      Releases exist only in the news era (2023-09-08 … 2026-11-27): those tests run there, fitted odd / even years (2023 + 2025 vs 2024 + 2026).
  (3) A PRICE FLOOR: the 2024–26 legs with REAL fills (dawnfader_fill sim3, \$5k a leg, the OMS's 3 s ratchet entry, the 20 % capped cover) by entry price, net
      of IBKR's tiered costs at \$1k and \$5k a leg (\$0.0035 a share, min \$0.35, max 1 % of value; clearing \$0.0002 a share; the maker rebate \$0.002 a
      share only at \$1 and up — the venues pay none below \$1).
    cd research && python3 scripts/news/dawnfader_checks.py > data/news/ah_spikers/dawnfader_checks.md 2> logs/news_dawnfader_checks.log"""
import glob, itertools
import duckdb, numpy as np, pandas as pd
src = open('scripts/news/dawnfader_ref_report.py').read(); exec(src[:src.index("for c in range(0, 181, 60)")])
_f = open('scripts/news/pm_ewma_fit.py').read(); exec(_f[_f.index('def fit_logistic('):_f.index('TERMS = [')])
DF = X[ok(180) & (X.nn180 == 0)].copy(); DF['tin180'] = X.t + 181
DF['p_dec'] = DF.px * (1 + DF.ret180 / 100)
DF = DF.reset_index(drop=True); DF['i'] = np.arange(len(DF))

# ---- D, D−1 and their closes (daily_prices; a split between D−1 and D = daily_adjusted's n differs)
con = duckdb.connect(); con.execute("SET memory_limit='4GB'"); con.register('k', DF[['ticker', 'day1']].drop_duplicates())
P = con.execute("""WITH p AS (SELECT ticker, CAST(date AS VARCHAR) AS d, close,
                                    lag(close, 1) OVER w AS close_d, lag(close, 2) OVER w AS close_m1,
                                    lag(CAST(date AS VARCHAR), 1) OVER w AS d_d, lag(CAST(date AS VARCHAR), 2) OVER w AS d_m1
                             FROM 'data/v2/daily_prices.parquet' WHERE ticker IN (SELECT DISTINCT ticker FROM k)
                             WINDOW w AS (PARTITION BY ticker ORDER BY date)),
                        n AS (SELECT ticker, CAST(date AS VARCHAR) AS d, n FROM 'data/v2/daily_adjusted.parquet' WHERE ticker IN (SELECT DISTINCT ticker FROM k))
                   SELECT k.ticker, k.day1, p.d_d AS day, p.close_d, p.close_m1, n0.n AS n0, nm.n AS nm
                   FROM k JOIN p ON p.ticker = k.ticker AND p.d = k.day1
                   LEFT JOIN n n0 ON n0.ticker = k.ticker AND n0.d = p.d_d LEFT JOIN n nm ON nm.ticker = k.ticker AND nm.d = p.d_m1""").df()
DF = DF.merge(P, on=['ticker', 'day1'], how='left')
split = (DF.n0 != DF.nm) & DF.n0.notna() & DF.nm.notna()
DF['dD'] = np.where(DF.close_m1.notna() & ~split & (DF.close_m1 > 0), DF.close / DF.close_m1 - 1, np.nan)
DF['e_gap'] = DF.ewma / DF.close - 1

# ---- the releases (pr_llm; the ids' days are their ET days, overnight ones stamped 04:00 of the next day)
I = pd.concat([pd.read_parquet(f, columns=['id', 'ticker', 'day', 't0']) for f in glob.glob('data/news/pr_llm/*full_input*.parquet') if 'pilot' not in f]).drop_duplicates('id')
I['day'] = I.day.astype(str)
ah = I[I.t0 >= 57600][['ticker', 'day']].drop_duplicates().assign(rel_ah=True)
DF = DF.merge(ah, on=['ticker', 'day'], how='left'); DF['rel_ah'] = DF.rel_ah.fillna(False).astype(bool)
pre = DF[['i', 'ticker', 'day1', 'tin180']].merge(I.rename(columns={'day': 'day1'}), on=['ticker', 'day1'])
pre = set(pre[pre.t0 <= pre.tin180 - 1].i)
DF['rel_pre'] = DF.i.isin(pre)
NEWS = (DF.day1 >= '2023-09-08') & (DF.day1 <= '2026-11-27')

def terms(Z):
    return {'dist': np.log(Z.p_dec / Z.ewma).to_numpy(), 'dv': np.log1p(Z.dv20.to_numpy(float)), 'volat': np.log(Z.volat.to_numpy(float)),
            'r': Z.r.to_numpy(float), 'egap': np.log1p(Z.e_gap.clip(lower=-0.9).to_numpy(float)), 'ahr': np.log1p(Z.ah_ret.clip(lower=-0.9).fillna(0).to_numpy(float)),
            'dD': np.log1p(Z.dD.clip(lower=-0.9).to_numpy(float)), 'rel_ah': Z.rel_ah.to_numpy(float), 'rel_pre': Z.rel_pre.to_numpy(float)}
def sizes(Z, raw, m, FS):
    """the out-of-sample sizes of model m (a tuple of terms) on Z, folds FS = [(fit mask, apply mask)]; NaN where not applied"""
    R = Z.y180.to_numpy(); WIN = R > 0; sz = np.full(len(Z), np.nan)
    if not m: sz[:] = 1.0; return sz
    for fit, ap in FS:
        def col(v):   # a flag is centred only (zs's 1 %/99 % clip would erase a rare one); a continuous term is z-scored (NaN -> the mean)
            if set(np.unique(v[np.isfinite(v)])) <= {0.0, 1.0}: return v - v[fit].mean()
            return zs(v, fit)
        Xm = np.column_stack([np.ones(len(Z))] + [col(raw[t]) for t in m])
        Xm = np.where(np.isfinite(Xm), Xm, 0.0)
        bp = fit_logistic(Xm[fit], WIN[fit] * 1.0); bw = fit_loglink(Xm[fit & WIN], R[fit & WIN]); bl = fit_loglink(Xm[fit & ~WIN], -R[fit & ~WIN])
        p = 1 / (1 + np.exp(-(Xm @ bp))); sz[ap] = np.clip(p * np.exp(Xm @ bw) / ((1 - p) * np.exp(Xm @ bl)) - 1, 0.125, 2.0)[ap]
    return sz
def folds(YR, news=False):
    if news: return {'odd / even years': [(YR % 2 == 1, YR % 2 == 0), (YR % 2 == 0, YR % 2 == 1)]}
    return {'odd / even years': [(YR % 2 == 1, YR % 2 == 0), (YR % 2 == 0, YR % 2 == 1)], '2016–23 → 2024–26': [(YR <= 2023, YR >= 2024)]}
def boot(Zday, R, picksN=2000, seed=20261227):
    ud, inv = np.unique(Zday, return_inverse=True); rng = np.random.default_rng(seed)
    return np.stack([np.bincount(rng.integers(0, len(ud), len(ud)), minlength=len(ud))[inv] for _ in range(picksN)]).astype(float)
def pfw(picks, x): g = picks @ np.where(x > 0, x, 0); l = -(picks @ np.where(x < 0, x, 0)); return g / l
BASE = ('dist', 'dv', 'volat', 'r')

print('# §49bq Three checks before DawnFader\'s production build\n')
print(f'DawnFader\'s setups (mc = 0, the reference book, busted days out): {len(DF):,}; D−1\'s close found for {DF.close_m1.notna().mean():.1%} '
      f'(a split D−1 → D: {split.sum():,}); news era {NEWS.sum():,} setups.\n')

# ============ (1) the group definition
print('## (1) The AH / PM split: the after-hours HIGH vs the FINAL EWMA\n')
DF['ahH'] = DF.ah_ret >= 0.2
print(f'How the two measures relate: Spearman(ah_high, ewma gap) = {DF.ah_ret.corr(DF.e_gap, method="spearman"):+.2f}; the final EWMA over D\'s close: '
      f'p10 {DF.e_gap.quantile(.1):+.1%} · p50 {DF.e_gap.quantile(.5):+.1%} · p90 {DF.e_gap.quantile(.9):+.1%}.\n')
print('| AH high ≥ +20 % → | EWMA < +5 % | +5–10 % | +10–20 % | ≥ +20 % |\n|---|---|---|---|---|')
eb = pd.cut(DF.e_gap, [-10, .05, .10, .20, 1e9], right=False)
for h in (True, False):
    x = DF[DF.ahH == h]; print(f'| {"yes (AH)" if h else "no (PM)"} | ' + ' | '.join(f'{pf(x.y180[eb[x.index] == c]):.2f} ({(eb[x.index] == c).sum():,})' for c in eb.cat.categories) + ' |')
print('\n(flat PF of the setups, mc = 0)\n')
SPLITS = [('AH high ≥ +20 % (decided)', DF.ahH.to_numpy()), ('EWMA ≥ +5 %', (DF.e_gap >= .05).to_numpy()), ('EWMA ≥ +10 %', (DF.e_gap >= .10).to_numpy()),
          ('EWMA ≥ +20 %', (DF.e_gap >= .20).to_numpy()), ('AH high ≥ +20 % OR EWMA ≥ +10 %', (DF.ahH | (DF.e_gap >= .10)).to_numpy())]
YR = DF.yr.to_numpy(); R = DF.y180.to_numpy(); PK = boot(DF.day1.to_numpy(), R); FO = folds(YR)
raw = terms(DF)
def split_sizes(mask, m=BASE):
    out = {}
    for fn, FS in FO.items():
        sz = np.full(len(DF), np.nan)
        for gm in (mask, ~mask):
            Z = DF[gm].reset_index(drop=True); rw = terms(Z); YZ = Z.yr.to_numpy()
            FSz = [(f[gm], a[gm]) for f, a in FS]
            sz[np.where(gm)[0]] = sizes(Z, rw, m, FSz)
        out[fn] = sz
    return out
REF = split_sizes(SPLITS[0][1])
print('The whole book\'s sized PF (each split\'s two groups fitted on their own: dist + dv + volat + r). Δ vs the decided split [90 %] · share > 0 (paired day bootstrap).\n')
print('| split | AH setups (flat PF) | PM setups (flat PF) | sized PF odd / even | Δ | sized PF 2024–26 (fit 2016–23) | Δ |\n|---|---|---|---|---|---|---|')
for nm, mk in SPLITS:
    S = split_sizes(mk) if nm != SPLITS[0][0] else REF; cells = []
    for fn in FO:
        ap = np.isfinite(S[fn]); x = np.where(ap, R * np.nan_to_num(S[fn]), 0); xr = np.where(ap, R * np.nan_to_num(REF[fn]), 0)
        d = pfw(PK, x) - pfw(PK, xr)
        cells += [f'{pf(x[ap]):.3f}', f'{pf(x[ap]) - pf(xr[ap]):+.3f} [{np.quantile(d, .05):+.3f}, {np.quantile(d, .95):+.3f}] · {100 * (d > 0).mean():.0f} %']
    print(f'| {nm} | {mk.sum():,} ({pf(R[mk]):.2f}) | {(~mk).sum():,} ({pf(R[~mk]):.2f}) | ' + ' | '.join(cells) + ' |')
print('\nNo split at all (one model on every setup), the group as a FEATURE instead:\n')
print('| model (all setups together) | sized PF odd / even | Δ vs the decided split | sized PF 2024–26 | Δ |\n|---|---|---|---|---|')
for m in (BASE, BASE + ('ahr',), BASE + ('egap',), BASE + ('ahr', 'egap')):
    cells = []
    for fn, FS in FO.items():
        sz = sizes(DF, raw, m, FS); ap = np.isfinite(sz); x = np.where(ap, R * np.nan_to_num(sz), 0); xr = np.where(ap, R * np.nan_to_num(REF[fn]), 0)
        d = pfw(PK, x) - pfw(PK, xr)
        cells += [f'{pf(x[ap]):.3f}', f'{pf(x[ap]) - pf(xr[ap]):+.3f} [{np.quantile(d, .05):+.3f}, {np.quantile(d, .95):+.3f}] · {100 * (d > 0).mean():.0f} %']
    print(f'| {" + ".join(m)} | ' + ' | '.join(cells) + ' |')
print('\n(ahr = ln(1 + the after-hours high\'s gain over the close), egap = ln(the final EWMA / the close).)\n')

# ============ (2) the release flag and D's move
print('## (2) The release flags and D\'s move on top of the decided model (dist + dv + volat + r), per group (AH = the after-hours high ≥ +20 %)\n')
for g in ('AH', 'PM'):
    for scope in ('all years', 'news era'):
        gm = (DF.grp == g) & (NEWS if scope == 'news era' else True)
        Z = DF[gm].reset_index(drop=True); rw = terms(Z); YZ = Z.yr.to_numpy(); RZ = Z.y180.to_numpy(); PKZ = boot(Z.day1.to_numpy(), RZ)
        FOZ = folds(YZ, news=(scope == 'news era'))
        models = [BASE, BASE + ('dD',)] if scope == 'all years' else [BASE, BASE + ('rel_ah',), BASE + ('rel_pre',), BASE + ('rel_ah', 'rel_pre'), BASE + ('dD',), BASE + ('rel_ah', 'rel_pre', 'dD')]
        if scope == 'all years':
            okD = np.isfinite(rw['dD']); Z = Z[okD].reset_index(drop=True); rw = terms(Z); YZ = Z.yr.to_numpy(); RZ = Z.y180.to_numpy(); PKZ = boot(Z.day1.to_numpy(), RZ); FOZ = folds(YZ)
        print(f'**{g}, {scope}: {len(Z):,} setups**' + (f' — a release in D\'s after hours {Z.rel_ah.mean():.0%} (flat PF {pf(RZ[Z.rel_ah]):.2f} vs {pf(RZ[~Z.rel_ah]):.2f}); '
              f'a release on D+1 before the setup {Z.rel_pre.mean():.0%} ({pf(RZ[Z.rel_pre]):.2f} vs {pf(RZ[~Z.rel_pre]):.2f})' if scope == 'news era' else '') + '\n')
        tD = pd.cut(Z.dD, [-10, -.1, 0, .25, 1e9], right=False)
        print('D\'s move: ' + ' · '.join(f'{c}: {pf(RZ[(tD == c).to_numpy()]):.2f} ({(tD == c).sum():,})' for c in tD.cat.categories) + '\n')
        hdr = '| model | ' + ' | '.join(f'{fn}: sized PF · Δ vs base [90 %] · > 0' for fn in FOZ) + ' |'
        print(hdr + '\n|---|' + '---|' * len(FOZ))
        base = {fn: sizes(Z, rw, BASE, FS) for fn, FS in FOZ.items()}
        for m in models:
            cells = []
            for fn, FS in FOZ.items():
                sz = base[fn] if m == BASE else sizes(Z, rw, m, FS); ap = np.isfinite(sz)
                x = np.where(ap, RZ * np.nan_to_num(sz), 0); xb = np.where(ap, RZ * np.nan_to_num(base[fn]), 0); d = pfw(PKZ, x) - pfw(PKZ, xb)
                cells.append(f'{pf(x[ap]):.3f} · {pf(x[ap]) - pf(xb[ap]):+.3f} [{np.quantile(d, .05):+.3f}, {np.quantile(d, .95):+.3f}] · {100 * (d > 0).mean():.0f} %')
            print(f'| {" + ".join(m)} | ' + ' | '.join(cells) + ' |')
        print()

# ============ (3) the price floor
print('## (3) A price floor: the 2024–26 legs with REAL fills by entry price, net of IBKR\'s costs\n')
S = pd.read_parquet('data/news/dawnfader_fill/sim3_5000.parquet'); k = 'step 3s|500bp'
q = S[f'q_{k}'].fillna(0); S = S[q > 0].copy(); S['yr_'] = S[f'y_{k}|capped'].fillna(S.y) * q[q > 0]   # the filled fraction's real % (gross)
px = S[f'px_{k}'].fillna(S.entry)
def cost_pct(p, N):
    sh = N / p; comm = np.minimum(np.maximum(0.0035 * sh, 0.35), 0.01 * N) + 0.0002 * sh - np.where(p >= 1.0, 0.002 * sh, 0.0)
    return 100 * 2 * comm / N                                   # both sides, % of the notional
S['c1k'] = cost_pct(px, 1000.0); S['c5k'] = cost_pct(px, 5000.0)
bands = pd.cut(px, [0, 0.25, 0.5, 1, 2, 5, 10, 1e9], right=False)
print('Real fills: the OMS\'s 3 s ratchet entry (floor −500 bp), the 20 % capped cover; \$5k a leg. Net = gross − the round-trip cost (% of the notional).\n')
print('| entry price | legs | share of legs | tick / price (median) | gross PF | mean % | net PF at \\$1k a leg (cost %) | net PF at \\$5k (cost %) | Σ net % at \\$1k | 2024 / 2025 / 2026 gross PF |\n|---|---|---|---|---|---|---|---|---|---|')
tick = np.where(px < 1, 0.0001, 0.01) / px
for c in bands.cat.categories:
    m = (bands == c).to_numpy(); x = S[m]
    if not m.sum(): continue
    yrs = ' / '.join(f'{pf(x.yr_[x.day1.str[:4] == y]):.2f}' for y in ('2024', '2025', '2026'))
    print(f'| {c.left:g}…{"" if c.right > 1e8 else f"{c.right:g}"} | {m.sum():,} | {m.mean():.0%} | {1e4 * np.median(tick[m]):.0f} bp | {pf(x.yr_):.2f} | {x.yr_.mean():+.2f} | '
          f'{pf(x.yr_ - x.c1k):.2f} ({x.c1k.median():.2f}) | {pf(x.yr_ - x.c5k):.2f} ({x.c5k.median():.2f}) | {(x.yr_ - x.c1k).sum():,.0f} | {yrs} |')
for nm, mm in (('all', np.ones(len(S), bool)), ('≥ \\$1', (px >= 1).to_numpy()), ('≥ \\$0.50', (px >= .5).to_numpy())):
    x = S[mm]; print(f'| **{nm}** | {mm.sum():,} | {mm.mean():.0%} | | {pf(x.yr_):.2f} | {x.yr_.mean():+.2f} | {pf(x.yr_ - x.c1k):.2f} | {pf(x.yr_ - x.c5k):.2f} | {(x.yr_ - x.c1k).sum():,.0f} | |')
print('\nBy group, net at \\$1k a leg: ' + ' · '.join(f'{g} < \\$1 {pf((S.yr_ - S.c1k)[(S.grp == g) & (px < 1)]):.2f} ({((S.grp == g) & (px < 1)).sum():,}) / ≥ \\$1 {pf((S.yr_ - S.c1k)[(S.grp == g) & (px >= 1)]):.2f} ({((S.grp == g) & (px >= 1)).sum():,})' for g in ('AH', 'PM')))
W = S.assign(n=S.yr_ - S.c1k).groupby('day1').n.agg(['sum'])
Wb = S[(px >= 1).to_numpy()].assign(n=lambda d: d.yr_ - d.c1k).groupby('day1').n.sum()
print(f'\nThe worst days (Σ net % of a leg, \\$1k): all {W["sum"].min():.0f} ({W["sum"].idxmin()}) · ≥ \\$1 only {Wb.min():.0f} ({Wb.idxmin()}).\n')
