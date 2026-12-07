# Ami Stage 2B — pre-registration: regime recognisability

**Status:** pre-registered before Stage 2B outcome analysis  
**Scope:** existing repository data only; descriptive/diagnostic research; no strategy optimisation or trading  
**Parent work:** Stage 2A evidence foundation, commit `be918ca1c9eb53b6dc2ff0b7c25523fc95aa4128`  
**Decision being tested:** can a small set of market conditions be identified using only information available at the time, and do those conditions persist long enough to be useful relative to Ami's H1 strategy holding horizons?

This document fixes the primary definitions and decision rules before examining regime outcomes. Any deviation must be recorded as exploratory and cannot replace the registered result.

## 1. Research questions

1. Can the same coarse regime labels be computed causally and consistently from completed H1 bars?
2. How frequently do labels change, and how long do contiguous episodes last?
3. Do episodes persist for horizons relevant to Ami's existing H1 templates (3–60 bars)?
4. Are labels and persistence reasonably stable across instruments and across chronological subperiods?
5. Do regime labels contain point-in-time information about subsequent market behaviour beyond a conditional random-timing null?
6. Is the evidence sufficient to justify a later study of existing strategies' operating profiles, or should Ami abstain?

This study does **not** test whether any strategy makes money in a regime. It does not select, rank, optimise or promote strategies.

## 2. Data and universe

- Use only H1 OHLCV bars already present in the Stage 2A branch at the start of this study. No collection, refresh, broker connection, provider call or new data is permitted.
- Use the seven Stage 1 reference instruments where exact stored symbol mapping exists: EUR_USD, GBP_USD, GBP_JPY, XAU_USD, NAS100, SPX and WTI. Do not guess mappings.
- Report every instrument separately, including exclusions and reasons. An instrument is eligible for the primary H1 analysis only if it has at least 300 valid completed bars after cleaning. This is a data-eligibility floor, not evidence of statistical power.
- Exclude incomplete bars, invalid OHLC rows, duplicate timestamps and out-of-order rows using the existing documented cleaning rules. Do not forward-fill prices or manufacture bars.
- Retain the actual timestamp gaps. Report observed bar counts, first/last bar, missing/gap counts and freshness at the fixed analysis as-of time.
- The repository has no verified broker calendar. All bar closes are nominal (open + 1 hour); label session/calendar uncertainty explicitly. Do not infer that a nominal close is a verified broker session close.
- If the available H1 data are stale at analysis time, the historical descriptive calculations may be reported with their as-of timestamps, but they must not be described as current or usable for a current live decision.

D1 and M15 are not required for this study. They are known to have been manually collected and stale in the earlier Stage 1 snapshot. Do not refresh them or use stale multi-timeframe alignment to create a regime.

## 3. Registered regime definition

The primary regime is a deliberately small, rule-based H1 state with three components. Every component at bar t uses completed bars at or before t only.

### 3.1 Trend direction (D)

- Calculate EMA20 and EMA50 on H1 close using the recursive EMA definition already used in `research/features.py`.
- D = bullish when EMA20 > EMA50; bearish when EMA20 < EMA50; neutral when equal.
- No fitted threshold, smoothing, optimisation or instrument-specific adjustment.

### 3.2 Relative volatility (V)

- Calculate Wilder ATR(14) and ATR as a percentage of close: ATR14 / close × 100.
- Compare the current ATR percentage with the median of its own trailing 250 valid H1 observations, including the current observation.
- V = high when strictly above that trailing median; otherwise low.
- If the full trailing window is not available or contains invalid values, V is unknown. Do not substitute a whole-history percentile or a cross-instrument threshold.

### 3.3 Directional efficiency (T)

- Calculate the 24-bar efficiency ratio: absolute net close-to-close change over 24 bars divided by the sum of absolute one-bar close changes over the same 24-bar interval.
- Compare the current ratio with the median of its own trailing 250 valid H1 observations, including the current observation.
- T = efficient when strictly above that trailing median; otherwise inefficient.
- If the full trailing window is not available or contains invalid values, T is unknown. Do not substitute a whole-history percentile or a cross-instrument threshold.

### 3.4 Composite state

The primary composite state is D × V × T, giving at most 3 × 2 × 2 = 12 states. No state merging, re-labelling or threshold adjustment is allowed after results are seen. Bars with any unknown component are unclassified and excluded from state-specific calculations, but their count and proportion must be reported.

The UTC hour and weekday are recorded as contextual descriptors only. They are not part of the primary composite regime and must not be used to create extra regime cells in this study. No event-day or macro-calendar label is added because no verified point-in-time event calendar is authorised or established.

## 4. Point-in-time and causality requirements

- A label is knowable only after the relevant H1 bar has completed at its nominal close.
- Do not use incomplete bars, future bars, future-fitted scaling, full-sample medians, future calendar knowledge or later revisions.
- Use the causal feature implementation from Stage 2A where correct. Independently verify calculations on hand-computed or synthetic examples and confirm truncation invariance: recomputing a series truncated at t must give the same label at t.
- The first 250 observations needed for the trailing state baselines (plus indicator warm-up) are unclassified; report the effective sample after warm-up.
- If there are gaps, do not pretend that adjacent stored rows are necessarily adjacent clock hours. Report both bar-count horizons and elapsed-clock-time implications. Do not bridge a gap with synthetic observations.

## 5. Registered measurements

Calculate per instrument and, secondarily, pooled with each instrument shown separately:

1. Coverage: valid bars, classified bars, unknown bars, proportion classified, number of distinct states observed and state frequencies.
2. Switching: number of state changes, changes per 100 classified observations, and transition matrix.
3. Episode duration: contiguous run-length distribution by state; median, interquartile range and 10th/90th percentiles in bars and elapsed hours. A gap or unclassified interval terminates an episode.
4. Persistence: for each state, empirical probability that the same state remains after 3, 6, 12, 24, 48 and 60 valid consecutive H1 bars, with denominator and confidence interval. Also report the proportion of episodes lasting at least each horizon.
5. Holding-period relevance: compare persistence with the existing template hold parameter range of 3–60 H1 bars. Do not derive a preferred hold from the results. Report the fixed horizon grid above.
6. Chronological stability: split each instrument's eligible classified history into first and second chronological halves (no random split). Report state frequencies, transition rates and episode durations in both halves. Do not retune definitions between halves.
7. Cross-instrument stability: show the same measures per instrument; pooled results must not conceal opposite or materially different behaviour.
8. Uncertainty: use confidence intervals appropriate to serially dependent observations (block bootstrap with block length 24 bars as the primary descriptive interval, 1,000 resamples, fixed seed 20261207). Label intervals exploratory because the short sample and fixed block length do not guarantee nominal coverage. Also provide raw counts. Do not treat bars as independent observations.

A state with fewer than 30 independent episodes or fewer than 100 classified observations is labelled **insufficient evidence** for state-specific conclusions. Do not merge sparse states to make them pass this floor.

## 6. Conditional random-timing / null comparison

The purpose is to test whether the registered labels are aligned with subsequent market behaviour, not to test a strategy.

- Outcomes, fixed in advance: (a) absolute close-to-close return over the next 6, 12 and 24 valid H1 bars, scaled by ATR14 known at the label time; and (b) signed 24-bar forward return scaled by that same ATR14.
- Only use observations for which the full forward horizon exists. Do not use these forward outcomes to define the regime.
- Primary comparison: for each instrument and horizon, compare the observed conditional distribution across the registered states with the unconditional distribution for that instrument.
- Null: 1,000 circular shifts of the complete future-outcome sequence relative to the fixed regime-label sequence within each instrument, using shifts of at least 72 bars, restricted to multiples of 24 bars so the circular shift preserves UTC hour-of-day alignment; use the fixed seed 20261207. This preserves the marginal outcome sequence and much of its serial structure while breaking its original alignment with the labels. If the series is too short to support 1,000 distinct valid shifts, report the actual number and mark the test underpowered.
- As a timing control, report the same outcome summaries for randomly sampled timestamps matched within the same instrument and UTC-hour bucket where sample size permits. This is secondary and descriptive; do not tune matching rules after seeing results.
- Report effect sizes, raw sample counts, null distribution and empirical p-values. Correct the family of primary state/horizon comparisons using Holm's method. Treat all results as exploratory; no result is evidence of a tradable edge.
- If labels do not show stable, reproducible separation from the null, conclude that the regime descriptors have not demonstrated incremental information in this dataset.

## 7. Decision criteria

A positive feasibility conclusion requires **all** of the following, not merely a statistically significant pooled result:

1. Causal computation and point-in-time availability pass independent checks.
2. The classified sample is adequate and not dominated by unknown or stale data.
3. State episodes are long enough to be relevant: for a state to be considered potentially useful, its median episode duration must be at least 6 valid H1 bars, and its persistence at 6 bars must be reported with adequate denominators. This is a screening criterion, not proof of usefulness.
4. The broad persistence and state-frequency picture is not materially contradictory between chronological halves. For each instrument, report absolute changes in each observed state's frequency and in the 6-bar persistence estimate; do not hide instability behind pooling.
5. The result is not driven by one instrument. At least 4 of the 7 reference instruments (or at least 4 of however many are eligible, if fewer than 7 have usable data) must have a median episode duration of at least 6 bars for their adequately sampled states, and their 6-bar persistence estimates must not contradict the pooled direction. All per-instrument results remain visible.
6. The conditional null comparison shows reproducible separation after Holm correction, with effect sizes and uncertainty disclosed. A p-value alone is insufficient.
7. There is enough evidence to support a separate Stage 2C design. This does not authorise Stage 2C.

If any criterion fails or the data are too short, sparse, stale, unstable or calendar-uncertain, the conclusion is **insufficient evidence / abstain**. Do not lower thresholds, change descriptors, pool away heterogeneity or invent a favourable conclusion.

## 8. Explicit exclusions

- No strategy returns, strategy win rates, candidate ranking or per-strategy regime profitability in this study.
- No strategy parameter search, regime-specific optimisation, selector design or adaptive selection.
- No HMM, clustering, neural network or other learned regime classifier.
- No GEX, options chain, VWAP, sentiment, macro/event feed or external provider.
- No D1/M15 refresh, no broker/calendar calls, no collection run and no change to workflows or collection frequency.
- No change to Stage 2A code, strategies, backtests, paper behaviour or risk settings.
- No live or simulated order execution and no risk-layer implementation in this phase.

## 9. Reporting and audit trail

The final report must include the pre-registration commit and SHA-256, analysis commit, exact data files and their Git blob hashes, analysis as-of timestamp, scripts/commands used, data coverage, exclusions, raw counts, all registered metrics, null-test results, uncertainty, deviations and limitations.

Do not commit generated analysis output into the research loop's persisted `research/out` directory. Use a separate clearly named report location and do not alter workflows. Do not merge or open a PR. Do not proceed to any later stage without explicit user approval.
