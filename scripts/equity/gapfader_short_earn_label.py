#!/usr/bin/env python3
r"""GF-107q step 2 (2026-12-23, user: "label the earnings releases with Haiku") — what each 2024–26 earnings release of
the gap-up short SAID: beats vs consensus, guidance, records, margins, extra catalysts, tone. Claude Haiku 5.5, structured
output, thinking off, effort low (as pr_llm_haiku_batch.py), one call per release, the text cut at 60k characters.
Auth: the `ant auth login` profile. Runs in ~/venvs/vllm:
    cd research && ~/venvs/vllm/bin/python scripts/equity/gapfader_short_earn_label.py > logs/gapfader_short_earn_label.log 2>&1
→ data/equity/gapfader/v4s/short_earn_labels.parquet (raw JSON per release, cached: a rerun labels only what is missing)."""
import json, os, sys
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
MODEL = "claude-haiku-5-5"
OUT = "data/equity/gapfader/v4s/short_earn_labels.parquet"
SYSTEM = ("You read a company's quarterly earnings press release and record what it states. Use only the release's "
          "own words and numbers; never guess a consensus figure the release does not give. 'beat'/'miss' only when "
          "the release itself compares the result with analyst expectations or consensus; otherwise 'not_stated'.")
E = lambda *v: {"type": "string", "enum": list(v)}
SCHEMA = {"type": "object", "additionalProperties": False, "properties": {
    "revenue_vs_consensus": E("beat", "inline", "miss", "not_stated"),
    "eps_vs_consensus": E("beat", "inline", "miss", "not_stated"),
    "guidance": {**E("raised", "initiated", "maintained", "lowered", "mixed", "withdrawn", "none"),
                 "description": "the change to the company's own outlook (next quarter or full year) stated in this release"},
    "guidance_vs_consensus": E("above", "inline", "below", "not_stated"),
    "revenue_growth_yoy_pct": {"type": "number", "description": "the quarter's reported revenue growth vs the year-ago quarter, in percent; -999 when not stated"},
    "record_revenue": {"type": "boolean", "description": "the release calls the quarter's revenue a record"},
    "margin_trend": E("expanding", "stable", "contracting", "not_stated"),
    "turned_profitable": {"type": "boolean", "description": "first profitable quarter, or net income / EPS turned positive from a loss"},
    "catalysts": {"type": "array", "items": E("buyback", "dividend_increase", "stock_split", "acquisition", "being_acquired",
                  "strategic_review", "major_contract", "regulatory_approval", "debt_paydown", "management_change"),
                  "description": "other material announcements in the release, if any"},
    "tone": E("very_bullish", "bullish", "neutral", "cautious", "bearish"),
    "summary": {"type": "string", "description": "one sentence: the headline result and outlook"}},
    "required": ["revenue_vs_consensus", "eps_vs_consensus", "guidance", "guidance_vs_consensus", "revenue_growth_yoy_pct",
                 "record_revenue", "margin_trend", "turned_profitable", "catalysts", "tone", "summary"]}
TEXT_MAX = 60000


def params(r):
    """the request (r.title, r.text) — exported AS CODE for the live OMS by scripts/news/pr_llm_export.py (`gapShortEarnings`,
    GF-107q's skip rule): the live labels come from exactly this"""
    return dict(model=MODEL, max_tokens=800, thinking={"type": "disabled"},
                system=[{"type": "text", "text": SYSTEM, "cache_control": {"type": "ephemeral"}}],
                output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
                messages=[{"role": "user", "content": f"Headline: {r.title}\n\n{r.text}"}])


def main():
    import anthropic
    R = pd.read_parquet("data/equity/gapfader/v4s/short_earn_releases.parquet")
    R = R[R.text.notna()].reset_index(drop=True)
    done = pd.read_parquet(OUT) if os.path.exists(OUT) else pd.DataFrame(columns=["ticker", "date", "label", "in_tok", "out_tok"])
    have = set(zip(done.ticker, done.date))
    todo = [r for r in R.itertuples() if (r.ticker, r.date) not in have]
    c = anthropic.Anthropic()
    def one(r):
        req = type("Q", (), {"title": r.headline, "text": r.text[:TEXT_MAX]})()
        for attempt in range(4):
            try:
                m = c.messages.create(**params(req))
                if m.stop_reason != "end_turn": print(f"{r.ticker} {r.date}: stop {m.stop_reason}", file=sys.stderr, flush=True)
                txt = "".join(b.text for b in m.content if b.type == "text")
                json.loads(txt)
                return dict(ticker=r.ticker, date=r.date, label=txt, in_tok=m.usage.input_tokens, out_tok=m.usage.output_tokens)
            except Exception as e:
                print(f"{r.ticker} {r.date}: attempt {attempt}: {type(e).__name__}: {str(e)[:200]}", file=sys.stderr, flush=True)
        return None
    print(f"{len(R)} releases, {len(todo)} to label", flush=True)
    rows = []
    with ThreadPoolExecutor(4) as ex:
        for i, x in enumerate(ex.map(one, todo)):
            if x: rows.append(x)
            if i % 25 == 0: print(f"labelled {i + 1} / {len(todo)}", flush=True)
    D = pd.concat([done, pd.DataFrame(rows)], ignore_index=True)
    D.to_parquet(OUT)
    print(f"done: {len(D)} labels; tokens in {D.in_tok.sum():,} out {D.out_tok.sum():,} "
          f"(≈ ${D.in_tok.sum() / 1e6 * 1.0 + D.out_tok.sum() / 1e6 * 5.0:.2f} at a $1 / $5 per MTok upper bound)")


if __name__ == "__main__":
    main()
