#!/usr/bin/env python3
r"""GH-49 (2026-12-24, user: "test the borrows on the GapFader HV systems since we neglected to do that so far") — the decided opening shorts
(GH-45/46: U0930 +3 % gate, D0930 falling + one; rvol to 09:25) as a borrow_check.py signal list. Both short at the open (an LOO at 09:29:25, GH-48)
and cover the same day, so IBKR charges no borrow fee: availability is the question, and the ~08:50 snapshot is known before the order.
    cd research && python3 scripts/equity/gaphv_borrow_signals.py 2> logs/gaphv_borrow_signals.log
    cd research && python3 scripts/equity/borrow_check.py --system file --signals data/equity/gaphv/gaphv_borrow_signals.parquet --plan"""
import sys
import pandas as pd
sys.path.insert(0, 'scripts/equity')
src = open('scripts/equity/gaphv_open_timing.py').read().split("\nprint('# GH-47")[0].replace("if len(sys.argv) > 1 and sys.argv[1] == 'build':", "if False:")
exec(src)
u, d, _ = rules('rv_0925')
B = pd.concat([u.assign(tag='U0930'), d.assign(tag='D0930')], ignore_index=True)
B = B.drop(columns=[c for c in ('open',) if c in B]).merge(pd.read_parquet('data/equity/gaphv/events.parquet', columns=['ticker', 'd', 'open']), on=['ticker', 'd'], how='left')
S = pd.DataFrame(dict(ticker=B.ticker, date=pd.to_datetime(B.d), px=B.open, ret=B.r_prod * 100, weight=1.0, tag=B.tag))
S['exit_date'] = S.date
S.to_parquet('data/equity/gaphv/gaphv_borrow_signals.parquet', index=False)
print(f'wrote {len(S):,} signals ({S.tag.value_counts().to_dict()}), {S.ticker.nunique():,} tickers, {S.date.min().date()} … {S.date.max().date()}', file=sys.stderr)
