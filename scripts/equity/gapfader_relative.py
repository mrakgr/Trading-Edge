"""GapFader GF-82 — the gap RELATIVE to QQQ, and a NORMALISED crowd gauge (user 2026-12-05: "Yes, let's test it" — after the
QQQ study, GF-82a: QQQ itself does not revert its gap-downs; "We're going to have to figure out a normalized measure instead of
just counting the stocks. Maybe use a % of stocks down more that 5% in the universe").

The system (GF-81): the point-in-time universe (ext/candidates.parquet), Nasdaq + NYSE American, dv60_med ≥ $10M, premarket
rvol < 0.02, the LOO at the −4 % price filled iff the open is there, realistic outcome y; units = depth / 5 %.
  RAW       select gap_pre ≤ −7 %, units = −gap_pre / 5 %
  EXCESS    excess = gap_pre − qqq_gap (both the 09:28:25..09:29:25 VWAP; QQQ from GF-72's pool), select excess ≤ X,
            units = −excess / 5 %; the LOO / fill is unchanged (it is the stock's own gap that reaches the −4 % price)
THE GATES: none · the count ≥ 5 (eligible at −5 %, GF-81) · the SHARE pct = that count / the day's universe size (stocks
≥ $1 whose 20 prior sessions' MEAN dollar volume ≥ $10M, every listing: daily_adjusted; the count's listing mix is
Nasdaq/AMEX only — a consistent index, not a literal share).
Metrics (no Sharpe, no yearly return — user): trades, net (unit-%), PF, profitable days / weeks / months.
    cd research && python3 -u scripts/equity/gapfader_relative.py > data/equity/gapfader/relative.md
"""
import numpy as np, pandas as pd, duckdb


def pf(x):
    x = np.asarray(x, float); l = -x[x < 0].sum(); return x[x > 0].sum() / l if l else np.inf


def md(df):
    cols = list(df.columns); o = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        o.append("| " + " | ".join(f"{v:,.2f}" if isinstance(v, float) else str(v) for v in r) + " |")
    return "\n".join(o)


P = pd.read_parquet("data/equity/gapfader/ext/candidates.parquet")
P = P[P.listing.isin(["XNAS", "XASE"]) & (P.rvol < 0.02) & (P.dv60_med >= 1e7)].copy()
Q = pd.read_parquet("data/equity/gapfader/preopen/pool.parquet", columns=["date", "qqq_gap"]).dropna().drop_duplicates("date")
P = P.merge(Q, on="date", how="inner")
P["excess"] = P.gap_pre - P.qqq_gap
con = duckdb.connect(); con.execute("SET memory_limit='4GB'")
U = con.execute("""WITH d AS (SELECT ticker, date, close, volume * close AS dv FROM 'data/v2/daily_adjusted.parquet' WHERE date >= DATE '2015-10-01'),
    w AS (SELECT ticker, date, avg(dv) OVER (PARTITION BY ticker ORDER BY date ROWS BETWEEN 20 PRECEDING AND 1 PRECEDING) AS dv20,
                 lag(close) OVER (PARTITION BY ticker ORDER BY date) AS pc FROM d)
    SELECT date::VARCHAR AS date, count(*) FILTER (WHERE dv20 >= 1e7 AND pc >= 1) AS universe FROM w GROUP BY date""").df()
P = P.merge(U, on="date", how="left")
P["n5"] = P.date.map(P[P.gap_pre <= -0.05].groupby("date").size()).fillna(0)
P["pct"] = 100 * P.n5 / P.universe
P["era"] = np.select([P.date < "2024-01-01", P.date <= "2026-09-04", P.date >= "2026-10-26"], ["2016–23", "2024–26", "live"], "between")
P["month"] = P.date.str[:7]; P["week"] = pd.to_datetime(P.date).dt.strftime("%G-W%V")
F = P[P.filled].copy()
day = P.drop_duplicates("date")[["date", "n5", "universe", "pct", "qqq_gap"]]
print("# GF-82 — the gap relative to QQQ, and a normalised crowd gauge\n")
print(f"universe size (≥ $1, 20-day mean dollar volume ≥ $10M): median {day.universe.median():.0f}, "
      f"{day[day.date < '2018'].universe.median():.0f} (2016–17) → {day[day.date >= '2025'].universe.median():.0f} (2025–26)")
print("the share of the universe at ≤ −5 %% on days with a candidate: p50 %.2f %%, p75 %.2f, p90 %.2f, p99 %.2f\n"
      % tuple(day.pct.quantile([.5, .75, .9, .99])))


def metrics(Z):
    dd, ww, mm = Z.groupby("date").pl.sum(), Z.groupby("week").pl.sum(), Z.groupby("month").pl.sum()
    return {"trades": len(Z), "net": Z.pl.sum(), "PF": pf(Z.pl), "days +": f"{(dd > 0).mean():.0%} of {len(dd)}",
            "weeks +": f"{(ww > 0).mean():.0%} of {len(ww)}", "months +": f"{(mm > 0).mean():.0%} of {len(mm)}"}


rows = []
systems = {"RAW gap ≤ −7 %": (F.gap_pre <= -0.07, -F.gap_pre / 0.05)}
for X in (-0.06, -0.07, -0.08):
    systems[f"EXCESS ≤ {X * 100:g} %"] = (F.excess <= X, -F.excess / 0.05)
gates = {"no gate": F.n5 >= 0, "count ≥ 5": F.n5 >= 5}
for q in (0.25, 0.5, 1.0, 2.0):
    gates[f"share ≥ {q:g} %"] = F.pct >= q
for sn, (sel, units) in systems.items():
    for gn, gm in gates.items():
        Z = F[sel & gm].assign(pl=lambda z: units[z.index] * z.y)
        for era in ["all", "2016–23", "2024–26", "live"]:
            E = Z if era == "all" else Z[Z.era == era]
            rows.append({"system": sn, "gate": gn, "era": era, **metrics(E)})
R = pd.DataFrame(rows)
for era in ["all", "2016–23", "2024–26", "live"]:
    print(f"## {era}\n"); print(md(R[R.era == era].drop(columns="era")), "\n")
