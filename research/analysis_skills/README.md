# Ami analysis skills - seven instruments

An isolated, read-only research extension. It does not place orders, change strategy templates,
run backtests, rank candidates, register experiments or touch the research loop. It is not
scheduled and no workflow calls it. Nothing it reports has been shown to predict anything.

## Status of this version (report_version 2)

This branch applies the corrections from the independent review. It is **not merged** and **not
integrated**. Stage 1 (a separate dated record) is designed but not switched on.

## Instruments

See assets.json: EUR/USD, GBP/USD, GBP/JPY, XAU/USD, NAS100, SPX (US 500), WTI. Broker-symbol
candidates are hints; the CLI only uses an exact normalised match in research/data/symbols.json and
reports missing or ambiguous matches instead of guessing.

## Skills

- `analyze_asset(instrument, bars, timeframe, now_ms=None, as_of_ms=None)`: EMA20/EMA50, Wilder RSI/ATR, ATR% and
  its percentile against the instrument's own earlier ATR% (only values up to the as-of bar), returns.
  Needs at least 150 completed bars (so the EMA seed carries under 0.3% weight).
- `analyze_timeframes(instrument, timeframe_bars, now_ms=None, required=None)`: builds ONE common as-of
  (the earliest last-bar CLOSE among required timeframes), cuts every timeframe back to it, and **refuses** a
  combined verdict if any required timeframe is stale, unknown or unavailable.
  Only bullish versus bearish counts as `conflicted`; `partially_mixed` and `aligned_mixed` are separate.
  Every timeframe carries its real horizon (20/50 bars is 5/12.5 hours on M15 but about 4/10 trading weeks on D1).
- `analyze_sentiment(instrument, provider_data=None)`: dormant normaliser. No provider is connected. Thresholds are in
  `config.json` and are marked unvalidated.
- `analyze_correlations(instrument_bars, now_ms=None)`: Pearson (with Fisher interval) and Spearman on returns
  aligned by identical start and end timestamps. Reports observations, effective sample size, reliability,
  multiple-comparison context and an **exploratory** rolling-60 value. Stale instruments are excluded.

## Data quality and freshness (every timeframe)

Bar open and close times (close = open + period), age, expected newest bar, missing expected bars, gap runs
in a recent window, duplicate/out-of-order/invalid rows (counted by reason), incomplete bars excluded, and an
explicit `fresh` / `stale` / `unknown` / `unavailable` status.

**Calendar limit (important):** the repository contains no broker-verified trading calendar. Expected bars are
inferred from each instrument's own last 8 weeks (D1: 52 weeks) of bars: weekly slots seen in at least 80% of
those weeks. Every freshness result states `calendar_verified: false`. Holidays and daylight-saving shifts can
still show up as gaps. When there is too little history to infer a schedule the result is `unknown`.

## Read-only diagnostic

From the `research` directory (reads existing data, writes nothing):

    python -m analysis_skills --periods H1,D1,M15
    python -m analysis_skills --snapshot-utc 2026-12-06T20:50:00Z --format text

`--write-report DIR` writes one new dated JSON file (never overwrites) and is for deliberate manual use only.

## Tests

    python -m unittest analysis_skills.test_analysis_skills -v

Tests check calculations, data-quality, calendar, as-of, refusal, conflict and correlation logic on synthetic
data. They do not establish any trading edge.

## ForexGPT / Tradytics

Not connected. Entitlement, parameter schemas, history, timestamps, look-ahead behaviour and cost must be
verified before any provider adapter is considered.
