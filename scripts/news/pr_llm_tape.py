#!/usr/bin/env python3
"""News — the LLM's facts × the 1s tape (2026-11-29): which release types can be bought after the release?

Input: the Haiku 5.5 facts (data/news/pr_llm/full_haiku55, pr_llm_haiku_batch.py) joined by id to the tape events of
pr_tape_study.py (small names: prior-20-day ADV < \\$20M, one US ticker, law-firm ads out — the extraction universe).
One release per ticker-day (the first) so a story told in three releases counts once.

The LONG trade: enter at the \\$5k VWAP from release + L s (f_L; the label is ready ~2-3 s after the release, so L ≥ 5 is
realistic), held to the \\$5k VWAP from release + X s (f_X). An entry must fill within 60 s (w_L ≤ 60). Returns are log;
'clip' clips each at ±50% (raw and clipped shown together: a few names do +300%). net1 = mean − 1% (a cost haircut).
Controls: every release's own baseline (the same trade on all releases in the session), and the half-year split
(H1 = before 2026-05-25, H2 after) — a category that is real holds in both halves.

    cd research && python3 scripts/news/pr_llm_tape.py > data/news/pr_study/llm_tape.md 2> logs/news_pr_llm_tape.log
"""
import glob, sys
sys.path.insert(0, 'scripts/news')
import numpy as np, pandas as pd
import pr_tape_report as R

SPLIT = '2026-05-25'
CLIP = 0.5


def facts(pat='data/news/pr_llm/full_haiku55*/part_*.parquet'):
    cols = ['id', 'event_type', 'other_event_types', 'topic_in_own_words', 'offering_kind_rule', 'offering_gross_proceeds_usd',
            'acquisition_price_per_share_usd', 'deal_or_contract_value_usd', 'counterparty_named',
            'counterparty_is_large_well_known_company', 'agreement_status', 'fda_action', 'trial_phase', 'trial_primary_endpoint',
            'reverse_split_ratio', 'revenue_or_guidance_quantified', 'zero_price_shares_per_warrant']
    h = pd.concat([pd.read_parquet(f, columns=cols) for f in sorted(glob.glob(pat))])
    # a TAKEOVER states a per-share price; without one "being acquired" is mostly an asset SALE (no divestiture
    # category; 2026-11-29 check of the Haiku/Qwen disagreements)
    h['event'] = h.event_type
    tk = h.event_type.eq('the_company_is_being_acquired')
    h.loc[tk & h.acquisition_price_per_share_usd.notna(), 'event'] = 'takeover_with_price'
    h.loc[tk & h.acquisition_price_per_share_usd.isna(), 'event'] = 'asset_sale_or_divestiture'
    return h


def trade(d, L, X):
    ok = (d[f'w_{L}'] <= 60) & d[f'f_{L}'].gt(0) & d[f'f_{X}'].gt(0)
    return np.log(d[f'f_{X}'] / d[f'f_{L}']).where(ok)


def row(r):
    s = R.stats(r)
    if s['n'] == 0: return dict(n=0)
    c = r.dropna().clip(-CLIP, CLIP)
    pos, neg = c[c > 0].sum(), -c[c < 0].sum()
    return dict(n=s['n'], mean=s['mean'], median=s['median'], win=s['win'], pf=s['pf'], clip_mean=c.mean(),
                clip_pf=pos / neg if neg > 0 else np.inf, net1=s['net1'])


def table(ev, key, L, X, min_n=30):
    base = trade(ev, L, X)
    rows = []
    for k, g in ev.groupby(key, observed=True):
        r = trade(g, L, X)
        if r.notna().sum() < min_n: continue
        h1, h2 = r[g.day < SPLIT], r[g.day >= SPLIT]
        rows.append(dict(**({key: k} if isinstance(key, str) else dict(zip(key, k))), **row(r),
                         h1_mean=h1.mean(), h2_mean=h2.mean(), h1_n=int(h1.notna().sum()), h2_n=int(h2.notna().sum())))
    t = pd.DataFrame(rows).sort_values('clip_mean', ascending=False)
    return t, row(base)


def main():
    import argparse
    ap = argparse.ArgumentParser()
    # 2026-11-29: the liquid tiers were extracted too (full_haiku55_liquid); the user's focus = names we can size up on
    ap.add_argument('--adv-min', type=float, default=0)
    ap.add_argument('--adv-max', type=float, default=20e6)
    ap.add_argument('--events-out', default='data/news/pr_study/llm_tape_events.parquet')
    # §36 (2026-12-13): the NewsWare history — --study data/news/pr_study_nw --facts 'data/news/pr_llm/nw_full_haiku55*/part_*.parquet'
    ap.add_argument('--study', default='data/news/pr_study')
    ap.add_argument('--facts', default='data/news/pr_llm/full_haiku55*/part_*.parquet')
    a = ap.parse_args()
    liq = R.liquidity()
    ev = R.load(a.study, liq)
    ev = ev[(ev.adv20_prior >= a.adv_min) & (ev.adv20_prior < a.adv_max) & ~ev.ad]
    ev = ev.merge(facts(a.facts), on='id', how='inner')
    ev = ev.sort_values(['ticker', 'day', 't0']).drop_duplicates(['ticker', 'day'])
    ev['ext'] = np.where(ev.sess == 'rth', 'rth', 'extended')
    print('# The LLM facts × the tape — buying after the release\n')
    print(f'{len(ev)} releases (first per ticker-day; ADV {a.adv_min / 1e6:.0f}-{a.adv_max / 1e6:.0f}M; {ev.day.min()} → {ev.day.max()}); '
          f'sessions {ev.sess.value_counts().to_dict()}.\n')
    print('Long trade: \\$5k VWAP from release + L s → \\$5k VWAP from release + X s. Log returns; clip = ±50%; '
          f'H1 < {SPLIT} ≤ H2.\n')

    for L, X in ((5, 1800), (10, 300), (10, 3600)):
        print(f'## Entry +{L} s, exit +{X} s — by event type, all sessions\n')
        t, b = table(ev, 'event', L, X)
        print(f"All releases: n {b['n']}, mean {b['mean']:+.4f}, clip mean {b['clip_mean']:+.4f}, win {b['win']:.2f}, "
              f"clip PF {b['clip_pf']:.2f}\n")
        print(R.md(t), '\n')

    L, X = 5, 1800
    print(f'## Entry +{L} s, exit +{X} s — by event type × session (extended = pre / post / overnight)\n')
    t, _ = table(ev, ['ext', 'event'], L, X)
    print(R.md(t), '\n')

    # the features inside a category that might separate winners
    print(f'## Inside the categories (entry +{L} s, exit +{X} s)\n')
    sub = {
        'contract: large well-known counterparty': (ev.event == 'contract_or_purchase_order') & ev.counterparty_is_large_well_known_company.fillna(False),
        'contract: other counterparty': (ev.event == 'contract_or_purchase_order') & ~ev.counterparty_is_large_well_known_company.fillna(False),
        'partnership: large well-known': (ev.event == 'partnership_or_collaboration') & ev.counterparty_is_large_well_known_company.fillna(False),
        'partnership: other': (ev.event == 'partnership_or_collaboration') & ~ev.counterparty_is_large_well_known_company.fillna(False),
        'partnership: definitive / signed': (ev.event == 'partnership_or_collaboration') & (ev.agreement_status == 'definitive_or_signed'),
        'partnership: non-binding LOI / MOU': (ev.event == 'partnership_or_collaboration') & (ev.agreement_status == 'non_binding_loi_mou_or_term_sheet'),
        'FDA approval': ev.fda_action == 'approval',
        'FDA clearance 510k': ev.fda_action == 'clearance_510k',
        'FDA designation (fast track / orphan / BTD)': ev.fda_action == 'designation_fast_track_orphan_breakthrough',
        'FDA CRL / rejection': ev.fda_action == 'complete_response_or_rejection',
        'trial: primary endpoint met': ev.trial_primary_endpoint == 'met',
        'trial: primary endpoint not met': ev.trial_primary_endpoint == 'not_met',
        'trial phase 3 results': (ev.event == 'clinical_trial_results') & (ev.trial_phase == 'phase_3'),
        'crypto treasury': ev.event == 'crypto_or_digital_asset_treasury',
        'any offering (keyword rule)': ev.offering_kind_rule != 'no_offering',
        'zero-price warrants': ev.zero_price_shares_per_warrant.notna(),
    }
    rows = []
    for name, m in sub.items():
        g = ev[m]
        for e in ('all', 'extended', 'rth'):
            gg = g if e == 'all' else g[g.ext == e]
            r = trade(gg, L, X)
            if r.notna().sum() < 15: continue
            rows.append(dict(subset=name, session=e, **row(r), h1_mean=r[gg.day < SPLIT].mean(), h2_mean=r[gg.day >= SPLIT].mean()))
    print(R.md(pd.DataFrame(rows)), '\n')

    # the first reaction + the category: follow an early pop in the categories that hold?
    print(f'## Category × the first 10 s (sign of ln p_10 / p_0, |·| ≥ 2%), entry +10 s, exit +1800 s\n')
    ev['first'] = np.select([np.log(ev.p_10 / ev.p_0) >= 0.02, np.log(ev.p_10 / ev.p_0) <= -0.02], ['up', 'down'], 'flat')
    t, _ = table(ev, ['first', 'event'], 10, 1800)
    print(R.md(t[t['first'] != 'flat']), '\n')
    ev.to_parquet(a.events_out, index=False)


if __name__ == '__main__':
    main()
