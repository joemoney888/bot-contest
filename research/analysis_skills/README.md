# Ami analysis skills - seven instruments

An isolated, read-only research extension. It does not place orders, change strategy templates,
run backtests, rank candidates, register experiments or touch the research loop. It is never
scheduled and is not part of the research loop. The only workflow that runs it is the manual,
workflow_dispatch-only `ami-analysis-skills-validation.yml`, which runs the CLI on request and writes
nothing back. Nothing it reports has been shown to predict anything.

## Status of this version (report_version 3, Stage 0.6)

This branch applies the Stage 0.6 corrections. It is **not merged** and **not integrated**.
Stage 1 (a separate dated record) is designed but not switched on.

### How to read a report (important)

- `status` / `execution_status` say only whether the program ran. They never mean "data is current".
- `data_status` (`all_current` / `partially_current` / `none_current` / `unavailable`) says whether the data
  is current. `data_quality_warnings` lists every stale, unknown or refused item.
- Each timeframe keeps its OWN latest completed-bar measurements (`scope: individual_latest_completed_bar`)
  with its own `measurement_as_of_utc` and `metrics_current` flag. H1 is never cut back because D1 or M15 is old.
- A combined verdict (`combined_verdict_status`) is produced only when every required timeframe is fresh. Then,
  and only then, `aligned_snapshot` (`scope: aligned_to_common_as_of`) holds a direction per timeframe cut to a
  common as-of. It carries no measurements, so aligned figures cannot be mistaken for current ones. If any required
  timeframe is stale, unknown or unavailable the verdict is `refused` with `refusal_reasons`, and no aligned data is given.
- `available_timeframes` counts timeframes that could be computed. Freshness is separate:
  `fresh_timeframes`, `stale_timeframes`, `unknown_timeframes`, `unavailable_timeframes`.
- Every close time is NOMINAL (bar open + period). No broker session close is verified
  (`broker_session_close_verified: false`, `close_basis: nominal_open_plus_period`).

## Instruments

See assets.json: EUR/USD, GBP/USD, GBP/JPY, XAU/USD, NAS100, SPX (US 500), WTI. Broker-symbol
candidates are hints; the CLI only uses an exact normalised match in research/data/symbols.json and
reports missing or ambiguous matches instead of guessing.

## Skills

- `analyze_asset(instrument, bars, timeframe, now_ms=None, as_of_ms=None)`: EMA20/EMA50, Wilder RSI/ATR, ATR% and
  its percentile against the instrument's own earlier ATR% (only values up to the as-of bar), returns.
  Needs at least 150 completed bars (so the EMA seed carries under 0.3% weight).
- `analyze_timeframes(instrument, timeframe_bars, now_ms=None, required=None)`: analyses each timeframe on its own
  latest bars, then builds ONE common as-of (earliest nominal close among required timeframes) for the combined
  verdict only, and **refuses** that verdict if any required timeframe is stale, unknown or unavailable.
  Only bullish versus bearish counts as `conflicted`; `partially_mixed` and `aligned_mixed` are separate.
  Every timeframe carries its real horizon (20/50 bars is 5/12.5 hours on M15 but about 4/10 trading weeks on D1).
- `analyze_sentiment(instrument, provider_data=None)`: dormant normaliser. No provider is connected. Thresholds are in
  `config.json` and are marked unvalidated.
- `analyze_correlations(instrument_bars, now_ms=None)`: Pearson and Spearman on H1 returns aligned by identical
  start and end timestamps, using each instrument's latest valid H1 data independently of D1/M15. Reports
  observations, effective sample size, reliability and an **exploratory** rolling-60 value. Stale instruments are excluded.
  Intervals: `ci` is a 95% Fisher interval with a Bartlett effective n, labelled **exploratory**.
  `ci_bonferroni` states its real level, 1 - 0.05/pairs (0.9976 for 21 pairs; the old "95% adjusted" label was wrong).
  **Limitation (measured on synthetic data):** the Fisher interval covered the true value 96.7% of the time for iid
  returns but only about 59% under strong volatility clustering. Treat it as too narrow for real returns. The
  recommended check is the moving-block bootstrap (`correlation.bootstrap_resamples` in config.json, off by default),
  which covered about 85% in the same test, so it is better but still below nominal. Neither is definitive.

## Data quality and freshness (every timeframe)

Bar open times and nominal close times (open + period), age, expected newest bar, missing expected bars, gap runs
in a recent window, duplicate/out-of-order/invalid rows (counted by reason), incomplete bars excluded, and an
explicit `fresh` / `stale` / `unknown` / `unavailable` status.

**Calendar limit (important):** the repository contains no broker-verified trading calendar. Expected bars are
inferred from each instrument's own recent weeks of bars: "core" weekly slots seen in at least 80% of weeks, and
"uncertain" slots seen in 20-80% (typically daylight-saving shifts or holidays). An absent uncertain slot can make
the result `unknown`, never `fresh` by omission. Every freshness result states `calendar_verified: false`.
When there is too little history to infer a schedule the result is `unknown`. Only #USNDAQ100 has a partly
broker-sourced schedule on record, and it is not used.

**D1 nominal close:** a D1 close is open + 24 hours, not a verified session close. D1 grace is 0 bars, and within
2 hours after the nominal D1 close a missing newest D1 bar is `unknown`, not `fresh` or `stale`.

## Read-only diagnostic

From the `research` directory (reads existing data, writes nothing):

    python -m analysis_skills --periods H1,D1,M15
    python -m analysis_skills --snapshot-utc 2026-12-06T20:50:00Z --format text

`--write-report DIR` writes one new dated JSON file (never overwrites) and is for deliberate manual use only.

## Tests

    python -m unittest analysis_skills.test_analysis_skills -v

Tests (70) check calculations, data quality, calendar, daylight saving, weekends and closures, freshness grace
boundaries, per-timeframe latest data, verdict refusal, correlation independence from D1/M15, Fisher interval
coverage, ATR percentile against hand-computed values, the CLI, no-overwrite and sub-second report names,
malformed data and future bars, on synthetic data. They do not establish any trading edge.

## ForexGPT / Tradytics

Not connected. Entitlement, parameter schemas, history, timestamps, look-ahead behaviour and cost must be
verified before any provider adapter is considered.
