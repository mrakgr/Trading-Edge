"""GapFader GF-75 — THE MARKET-GAP SYSTEM: trade crowded gap-down days, the deepest gaps first (user 2026-12-05).

GF-74 found, on realistic fills (litvol1s) and the pre-open decision: (1) the edge is on CROWDED days (> 10 eligible
gap-downs: +0.58 … +0.89 % a trade; 1–5: ≈ 0) — a market-wide gap reverts, a lone (news) gap does not; (2) within a day
the deeper gaps are better (+0.22 … +0.60 pp, deeper half vs shallower); (3) the refit pf1 does not hold out.

THE DECISION (knowable at 09:29:25): a candidate = the pool (preopen/pool.parquet: rvol < 0.02, open ≥ $1, XNAS/XASE) with
dv60_med ≥ the floor and the pre-open proxy gap ≤ −5 %. n_dec = the day's count of candidates (filled or not). QQQ's
pre-open gap (the same 09:28:25..09:29:25 VWAP) as the alternative market gauge.
THE TRADE: the day's deepest M candidates by the pre-open gap get a LOO at the −4 % price; filled iff the open is there;
the outcome is GF-74's y (litvol1s target, else the $5k VWAP from 10:00; 0.40c/sh). A candidate GF-74 did not score
(it opened above −4 %: no fill) is a wasted slot.
THE MONEY: a fixed GapFader budget a day, split equally over the day's FILLED picks ⇒ the day's return = their mean y;
per year = the sum of the days' returns (in % of the budget). Also per trade: mean, PF.
Settings are chosen on 2016–23 and checked on 2024 … 2026-09 and the live period (10-26 … 12-04).
    cd research && python3 -u scripts/equity/gapfader_crowd.py > data/equity/gapfader/crowd.md 2> logs/gapfader_crowd.log; echo exit $?
"""
import numpy as np, pandas as pd


def pf(r):
    r = np.asarray(r, float); r = r[~np.isnan(r)]; l = -r[r < 0].sum()
    return np.inf if l == 0 else r[r > 0].sum() / l


def md(df):
    cols = list(df.columns); o = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        o.append("| " + " | ".join(f"{v:,.2f}" if isinstance(v, float) else str(v) for v in r) + " |")
    return "\n".join(o)


P = pd.read_parquet("data/equity/gapfader/preopen/pool.parquet")
ERAS = [("2016–23", "2016-01-01", "2023-12-31"), ("2024 … 2026-09", "2024-01-01", "2026-09-04"),
        ("09-08 … 10-23", "2026-09-05", "2026-10-25"), ("live 10-26 … 12-04", "2026-10-26", "2026-12-31")]
print("# GF-75 — the market-gap system: crowded days, the deepest gaps first\n")
for floor in (2e6, 1e7):
    Y = pd.read_parquet(f"data/equity/gapfader/v4/trades_dv{int(floor / 1e6)}M.parquet")[["ticker", "date", "y"]]
    C = P[(P.dv60_med >= floor) & (P.gap_pre <= -0.05)][["ticker", "date", "gap_pre", "qqq_gap"]].copy()
    C = C.merge(Y, on=["ticker", "date"], how="left")             # y NaN = the LOO did not fill
    C["n_dec"] = C.date.map(C.groupby("date").size())
    days_all = P.date.drop_duplicates()
    print(f"## dv60_med ≥ ${floor / 1e6:g}M: {len(C):,} candidates on {C.date.nunique():,} days\n")

    def run(gate, M):
        g = C[gate(C)]
        pk = g.sort_values("gap_pre").groupby("date").head(M)
        f = pk[pk.y.notna()]
        day = f.groupby("date").y.mean()
        out = []
        for name, a, z in ERAS:
            dd = day[(day.index >= a) & (day.index <= z)]; ff = f[(f.date >= a) & (f.date <= z)]; pp = pk[(pk.date >= a) & (pk.date <= z)]
            yrs = max(1e-9, (pd.Timestamp(min(z, "2026-12-04")) - pd.Timestamp(max(a, "2016-08-08"))).days / 365.25)
            out.append(dict(era=name, days=len(dd), trades=len(ff), fill=f"{len(ff) / max(1, len(pp)):.0%}", mean=ff.y.mean(),
                            PF=pf(ff.y), day_win=f"{(dd > 0).mean():.0%}", per_year=dd.sum() / yrs))
        return out

    rows = []
    for k in (1, 4, 6, 8, 10, 15):
        for M in (5, 8, 12, 20):
            for r in run(lambda c, k=k: c.n_dec >= k, M):
                rows.append(dict(gate=f"n ≥ {k}", M=M, **r))
    R = pd.DataFrame(rows)
    for era, _, _ in [(e[0], 0, 0) for e in ERAS]:
        print(f"### {era}: gate × M (per trade mean / PF; per_year = the sum of the days' returns, % of the daily budget)\n")
        print(md(R[R.era == era].drop(columns="era")), "\n")
    rows = []
    for q in (0.0, -0.005, -0.01):
        for r in run(lambda c, q=q: c.qqq_gap <= q, 12):
            rows.append(dict(gate=f"QQQ ≤ {q * 100:g} %", M=12, **r))
    print("### QQQ's pre-open gap as the gate (M = 12)\n"); print(md(pd.DataFrame(rows)), "\n")
    Z = C[C.y.notna()].copy()
    Z["crowd"] = pd.cut(Z.n_dec, [0, 3, 5, 10, 20, 50, 10000], labels=["1–3", "4–5", "6–10", "11–20", "21–50", "> 50"])
    Z["era"] = np.where(Z.date < "2024-01-01", "2016–23", np.where(Z.date < "2026-10-26", "2024 … 10-23", "live"))
    print("### per trade by the day's candidate count (all filled candidates)\n")
    print(md(Z.groupby(["era", "crowd"], observed=True).y.agg(["size", "mean"]).reset_index()), "\n")
