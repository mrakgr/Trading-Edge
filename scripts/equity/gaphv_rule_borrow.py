#!/usr/bin/env python3
r"""GH-77h (signals) — the borrow signal list of GH-77e/g's rule (2027-01-02, user: "do the borrow study while I am away"). The looser cell (premarket
$ ≥ $10M, open ≥ $1, rv25 ≥ 0.5, sd7 ≥ 30 bp, vr10 > 0.8, z_pm ≤ −0.5), which holds the core (vr10 > 1.25, z_pm ≤ −1); the tag says which. The
short enters at the official open (an LOO at 09:29:25) and covers by 15:30: no IBKR fee, availability is the question (borrow_check.py's `known` =
D's ~08:50 snapshot, before the order).
    cd research && python3 scripts/equity/gaphv_rule_borrow.py 2> logs/gaphv_rule_borrow_signals.log
    cd research && python3 scripts/equity/borrow_check.py --system file --signals data/equity/gaphv/rule_borrow_signals.parquet --plan --cred ~/.config/iborrowdesk-3/credentials"""
import sys, pandas as pd, numpy as np
E = pd.read_parquet('data/equity/gaphv/early_all.parquet', columns=['ticker', 'd', 'open', 'pmdv', 'r7', 'r_hold', 'r_vs', 'z_pm', 'rv25'])
E['d'] = E.d.astype(str); E = E[E.r7.notna() & E.r_hold.notna() & (E.open >= 1) & (E.pmdv >= 1e7)]
E = E.merge(pd.read_parquet('data/equity/gaphv/pmvol.parquet', columns=['ticker', 'd', 'sd7', 'vr7']), on=['ticker', 'd'], how='inner')
S = E[(E.rv25 >= .5) & (E.sd7 >= 30) & (E.vr7 > .8) & (E.z_pm <= -.5)]
core = (S.vr7 > 1.25) & (S.z_pm <= -1)
O = pd.DataFrame(dict(ticker=S.ticker, date=pd.to_datetime(S.d), px=S.open, ret=S.r_hold, weight=1.0, tag=np.where(core, 'core', 'looser'), r_vs=S.r_vs, sd7=S.sd7))
O['exit_date'] = O.date
O.to_parquet('data/equity/gaphv/rule_borrow_signals.parquet', index=False)
print(f'wrote {len(O):,} signals ({O.tag.value_counts().to_dict()}), {O.ticker.nunique():,} tickers, {O.date.min().date()} … {O.date.max().date()}', file=sys.stderr)
