#!/usr/bin/env python3
r"""News — the fill sim's report (pr_fill_sim.py → data/news/pr_fill/sim.parquet). Markdown out.

Per rule × ceiling × signal delay, on the releases with a quote at the signal: how many fill (full / part / none), the
entry vs the signal mid (bp, + = paid above), P&L at the exit with fees, \$ per SIGNAL (a missed trade = 0) and bp of
the notional filled; and ADVERSE SELECTION: the study's model return (\$5k VWAP +5 s → +30 min) of the releases each rule
filled vs missed. Exit (a) the bid at +30 min (a taker sell, −0.30c), (b) the study's f_1800.

    cd research && python3 scripts/news/pr_fill_report.py > data/news/pr_fill_v2/report.md 2> logs/news_pr_fill_report.log
"""
import math, sys
import numpy as np, pandas as pd

S = pd.read_parquet(sys.argv[1] if len(sys.argv) > 1 else 'data/news/pr_fill_v2/sim.parquet')
S = S[S.err.isna()] if 'err' in S else S
RULES = sorted({c[2:].split('|')[0] for c in S.columns if c.startswith('q_')}, key=lambda x: (x != 'take', x))
CEILS = ['50bp', '100bp', '200bp', '500bp']
MAKE, TAKE = 0.0020, 0.0030


def md(df):
    cols = list(df.columns)
    out = ['| ' + ' | '.join(cols) + ' |', '|' + '---|' * len(cols)]
    for r in df.itertuples(index=False):
        out.append('| ' + ' | '.join(f'{v:,.2f}' if isinstance(v, float) else str(v) for v in r) + ' |')
    return '\n'.join(out)


def block(d, title):
    print(f'## {title}\n')
    model = np.log(d.f_1800 / d.f_5).where((d.w_5 <= 60) & d.f_5.gt(0) & d.f_1800.gt(0))
    print(f'{len(d)} signals; spread at the signal median {d.spread_bp.median():.0f} bp (p75 {d.spread_bp.quantile(.75):.0f}); '
          f'at the exit median {d.spread_x_bp.median():.0f} bp. The study model (+5 s → +30 min, \\$5k VWAPs) on these: '
          f'{model.clip(-.5, .5).mean():+.2%} (n {int(model.notna().sum())}).\n')
    rows = []
    for c in CEILS:
        for r in RULES:
            k = f'{r}|{c}'
            q, px, tk = d['q_' + k], d['px_' + k], d['tk_' + k]
            f = q > 0
            mk = q - tk
            fee_in = MAKE * mk - TAKE * tk
            for xn, xp in (('bid', d.bid_x), ('f1800', d.f_1800)):
                ok = f & xp.gt(0)
                pl = ((xp - px) * q - TAKE * q + fee_in).where(ok, 0.0)
                notional = (px * q).where(ok, 0.0)
                if xn == 'bid':
                    rows.append(dict(ceiling=c, rule=r, full=int((q >= d.n).sum()), part=int((f & (q < d.n)).sum()), none=int((~f).sum()),
                                     taken_pct=100 * tk.sum() / max(q.sum(), 1),
                                     entry_vs_mid_bp=((px - d.s) / d.s * 1e4)[f].median(),
                                     fill_s_median=d['t_' + k][f].median(),
                                     usd_per_signal_bid=pl.sum() / len(d), bp_filled_bid=pl.sum() / notional.sum() * 1e4 if notional.sum() else np.nan,
                                     model_filled=model[f].clip(-.5, .5).mean() * 100, model_missed=model[~f].clip(-.5, .5).mean() * 100))
                else:
                    rows[-1].update(usd_per_signal_f1800=pl.sum() / len(d),
                                    bp_filled_f1800=pl.sum() / notional.sum() * 1e4 if notional.sum() else np.nan)
    print(md(pd.DataFrame(rows)), '\n')


def exits(d, title, entries):
    """Entry rule × EXIT rule (pr_fill_sim's maker exits): USD for the period, net of all fees."""
    xs = sorted({c.split('|')[-1] for c in d.columns if c.startswith('xc_')}, key=lambda x: (x != 'bid', x))
    if not xs: return
    print(f'## {title}\n')
    rows = []
    for k in entries:
        q, px, tk = d['q_' + k], d['px_' + k], d['tk_' + k]
        fee_in = MAKE * (q - tk) - TAKE * tk
        for x in xs:
            kx = f'{k}|{x}'
            if 'xc_' + kx not in d: continue
            f = (q > 0) & d['xc_' + kx].notna()
            pl = (d['xc_' + kx] - px * q + fee_in + MAKE * d['xm_' + kx] - TAKE * d['xt_' + kx]).where(f, 0.0)
            p = pl[f].sort_values(ascending=False)
            bd = pl.groupby(d.day).sum(); t = bd.mean() / (bd.std(ddof=1) / math.sqrt(len(bd))) if bd.std() > 0 else 0.0
            rows.append(dict(entry=k, exit=x, fills=int(f.sum()), usd=pl.sum(), usd_wo_top10=p.iloc[10:].sum(), win=(p > 0).mean() * 100,
                             median=p.median(), exit_maker_pct=100 * d['xm_' + kx][f].sum() / max(q[f].sum(), 1),
                             h1=pl[d.day < '2026-05-25'].sum(), h2=pl[d.day >= '2026-05-25'].sum(), t_day=t))
    print(md(pd.DataFrame(rows)), '\n')


def main():
    print('# News longs — real fills (taking vs the Oms NBBO-step ratchet)\n')
    print('\\$5k a signal; queue fill model; cancelled 60 s after the signal; P&L net of fees (maker +0.20c, taker −0.30c, the '
          'exit a taker sell). model_filled / model_missed = the study\'s model return (%) of the releases filled / missed — '
          'adverse selection when filled < missed.\n')
    for D in sorted(S.delay.unique()):
        d = S[S.delay == D]
        block(d[(d.event == 'contract_or_purchase_order') & (d.sess == 'pre')], f'Contracts, PREMARKET — signal at release + {D:g} s')
    d = S[S.delay == 3]
    block(d[d.sess != 'rth'], 'All three types (contracts, acquisitions, partnerships), extended hours — signal + 3 s')
    ent = ['take|100bp', 'step 1s|500bp', 'step 3s|200bp', 'step 3s|500bp', 'step 5s|500bp', 'take1 3s|200bp']
    exits(d[(d.event == 'contract_or_purchase_order') & (d.sess == 'pre')], 'EXITS — premarket contracts, signal + 3 s (\\$ for the year)', ent)
    exits(d[d.sess != 'rth'], 'EXITS — all three types, extended hours, signal + 3 s', ent)


if __name__ == '__main__':
    main()
