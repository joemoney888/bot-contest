# Ami Stage 2B-TF — pre-registration: intraday timeframe comparison

**Status:** preregistration only; no timeframe comparison has been run  
**As-of / repository baseline:** branch `ami-stage2-evidence-foundation`, HEAD `b47bcc661a98623c28dadde45b4f6c01a65746fc`  
**Scope:** existing repository data only; historical research; no collection, refresh, strategy changes, workflow changes, execution or live decisions  
**Purpose:** determine whether faster completed-bar information helps Ami recognise meaningful intraday market behaviour earlier and more reliably, rather than treating the presence of market noise as a reason to abstain.

This study is separate from the Stage 2B regime-persistence study. Stage 2B's insufficient-evidence result remains unchanged. This comparison does not rescue, replace or reinterpret that result.

## 1. Research principle

Markets are noisy by nature. Noise is not an acceptable blanket explanation for a weak result. Ami must be evaluated on whether it can distinguish useful information from irrelevant or contradictory movement in the conditions in which it is expected to operate.

The study must distinguish:
- **Market variability:** genuine short-lived price movement, order-flow competition and reversals.
- **Measurement limitations:** missing bars, timestamp/session uncertainty, OHLC aggregation, absent quote history and spread assumptions.
- **Recognition failure:** the classifier or signal does not identify subsequent behaviour better than a predeclared baseline.
- **No-trade discipline:** a deliberate abstention when evidence is conflicting, costs overwhelm the opportunity, or the available data are inadequate.

A high-frequency signal is not automatically noise because it changes quickly. Nor is a persistent signal automatically useful. Evaluate whether it provides timely, repeatable information about subsequent price behaviour after costs and across instruments.

## 2. Questions and fixed comparisons

Primary question: does adding faster completed-bar information improve the timeliness and quality of intraday market-state recognition compared with H1 alone?

Compare these configurations where the required data exist:

1. **H1-only:** decisions/labels update only on completed H1 bars.
2. **H1 + M15:** H1 supplies context; M15 updates the intraday state.
3. **H1 + M15 + M5:** H1 supplies context, M15 supplies intermediate structure, and M5 supplies the faster observation/entry layer.
4. **M15-only:** diagnostic comparator showing what is gained or lost by relying on M15 without H1 context.

M5 comparison is **not executable** with the current repository snapshot because no M5 bar files are present. Do not simulate M5 by subdividing H1 or M15 OHLC bars.

This is a timeframe-information study, not a strategy contest. Do not assume that adding timeframes must improve performance. Do not optimise a strategy, choose thresholds after viewing results, or promote a configuration because it produces more signals.

## 3. Data inventory and permitted universe

The repository directory `research/data/bars/` at the baseline branch contains M15 files for all seven Stage 2B reference instruments:

| Instrument | H1 file | M15 file | M5 file |
|---|---|---|---|
| EURUSD | present | present | absent |
| GBPUSD | present | present | absent |
| GBPJPY | present | present | absent |
| XAUUSD | present | present | absent |
| NAS100 (`_USNDAQ100`) | present | present | absent |
| SPX (`_USSPX500`) | present | present | absent |
| WTI | present | present | absent |

There are zero `*_M5.csv.gz` files in the repository's bar-data directory at the baseline snapshot. The M15 files are already in the repository but were previously identified as manually collected and stale (last known collection 1 December 2026). Their actual first/last timestamps, completeness and hashes must be read from the exact files and recorded before analysis. Presence in Git is not proof of freshness or suitability.

Permitted data:
- Only the exact H1 and M15 files already committed at the baseline commit.
- The seven instruments above, with symbol mappings verified from repository metadata.
- No external data, provider requests, broker connection, calendar feed, refresh or new collection.
- No M5 results until M5 data are separately authorised and collected.

Before calculating any metric, produce a manifest containing path, Git blob SHA, compressed-file SHA-256, row count, first/last timestamp, timezone, timestamp convention, duplicate count, invalid-row count, gap count and data freshness as of the analysis timestamp. Preserve original files unchanged. If the data cannot be parsed or aligned reliably, mark the affected comparison unavailable rather than guessing.

H1 and M15 must be aligned by actual UTC timestamps and completed-bar availability. Do not assume that four M15 bars always exist inside every H1 interval. Do not forward-fill, interpolate, fabricate missing bars or use an unfinished higher-timeframe bar. A feature from a timeframe is available only after that bar has completed. Record the earliest timestamp at which each configuration could genuinely have made its decision.

## 4. Causal feature design

Use a deliberately small, fixed feature set. Reuse the Stage 2A causal feature definitions where applicable. No learned model, clustering, HMM, neural network, GEX, VWAP, sentiment or event-calendar features in this study.

For each timeframe, calculate:
- EMA20 and EMA50 direction (bullish, bearish, equal/neutral).
- ATR(14) as a percentage of close.
- 24-bar efficiency ratio.
- Relative ATR and relative efficiency, each compared with its own trailing 250 valid observations, including the current completed observation.

To make lookbacks comparable in elapsed market time, use the following nominal bar-count equivalents:
- H1: 20, 50, 24 and 250 bars respectively.
- M15: 80, 200, 96 and 1,000 bars respectively.
- M5: 240, 600, 288 and 3,000 bars respectively.

These are nominal elapsed-time equivalents, not permission to bridge session closures or gaps. For every feature, report the actual elapsed-time span of its observations and invalidate it if the required causal history is incomplete. Do not silently substitute a shorter lookback. If a fixed elapsed-time implementation is more faithful to the data's irregular sessions, specify it before examining outcomes and use it consistently across all configurations.

The primary state is the same coarse three-part description as Stage 2B: trend direction × relative volatility (high/low) × directional efficiency (efficient/inefficient), up to 12 states. Keep the definitions fixed. A timeframe configuration may expose a faster update, but may not use future or unfinished bars.

## 5. Outcomes and fair comparison

Use fixed forward elapsed-clock horizons from each decision timestamp: 15, 30, 60, 120 and 240 minutes. An outcome is eligible only when the relevant future price observations exist within the permitted data and the exact endpoint convention is met. Report missing endpoints and actual elapsed times. Do not replace elapsed-time outcomes with an arbitrary number of stored rows.

For each configuration and instrument report:

1. **Recognition quality:** conditional forward signed return, absolute return, and return scaled by ATR known at decision time; report distributions and denominators.
2. **Directional usefulness:** proportion of labels whose direction agrees with the subsequent signed move, alongside the unconditional/base-rate direction accuracy. Neutral/uncertain labels must be shown separately, not forced into bullish/bearish.
3. **Signal persistence and churn:** state changes per trading hour, episode durations in bars and elapsed time, and the probability the state remains unchanged at each fixed horizon.
4. **Timeliness:** first timestamp at which each configuration identifies a state, time from first M15/M5 indication to H1 confirmation or contradiction, and how much potential move had already occurred by each decision time. Do not call an earlier signal better unless its subsequent outcomes support that conclusion.
5. **False starts and reversals:** frequency with which a directional state reverses within 15/30/60 minutes, and the subsequent adverse/favourable excursion where OHLC data permit reliable calculation. State clearly that bar OHLC cannot reveal intrabar path or order flow.
6. **Coverage and abstention:** proportion of eligible timestamps classified, unclassified reasons, and proportion of timestamps on which configurations disagree. Do not reward a configuration for abstaining on difficult cases without also reporting coverage.
7. **Cross-instrument and chronological stability:** every instrument separately; first and second chronological halves; no random train/test split and no pooling that hides contradictory instruments.
8. **Uncertainty:** use a block-based method that respects serial dependence and session structure. State block definition, number of resamples, seed and limitations. If the available sample cannot support valid uncertainty estimates, report descriptive counts only and mark inference underpowered.

The same decision timestamps, instrument universe, outcome horizons and cost assumptions must be used for fair paired comparisons wherever data permit. Report both raw price-information results and a separate cost-aware sensitivity analysis. Do not pretend OHLC bars contain historical bid/ask quotes. Stage 2A established that timestamped historical bid/ask is unavailable; any spread deduction must be explicitly labelled a modelled assumption, with the source and value stated. Do not describe gross returns as net or executable.

## 6. Noise and signal discrimination tests

Do not use the word "noise" as a post-hoc explanation. Predefine and report:

- **Persistence versus usefulness:** does a state persist, and does it correspond to subsequent movement in the direction it implies?
- **Signal-to-path measure:** compare net directional displacement with total absolute path movement over the same fixed elapsed horizon. A large path with little net displacement indicates churn; a directional move with a larger net-to-path ratio indicates cleaner continuation. Report the measure continuously; do not create a tuned pass threshold after seeing data.
- **Reversal burden:** how often does a signal reverse quickly, and what adverse movement occurs before any later continuation?
- **Incremental information:** does M15 add information beyond the H1 state, and does M5 add information beyond H1+M15? Use paired comparisons at common timestamps and correct for the predeclared family of tests.
- **Cost sensitivity:** how does the apparent informational value change under the documented spread/cost sensitivity assumptions? A signal that is directionally informative but cannot overcome plausible costs is not a tradable opportunity.
- **Hard cases:** retain and report conflicting, volatile and fast-reversal periods. Do not exclude them merely because they are difficult.

A result may show that the market is difficult to read. It may not conclude that noise makes the problem impossible without quantifying what was tested, what information was available, and where recognition failed.

## 7. Statistical controls and decision rules

- Freeze this protocol before reading M15 outcomes or computing comparisons.
- Use paired, instrument-level comparisons at common timestamps.
- Predeclare the primary family as the incremental change in directional usefulness and ATR-scaled forward outcome for H1+M15 versus H1-only at 30, 60 and 120 minutes. Apply Holm correction across the primary family.
- Treat all other horizons, M15-only and descriptive diagnostics as secondary.
- Report effect sizes, confidence intervals, raw denominators and all instrument-level results. P-values alone are not evidence of usefulness.
- Require consistency across chronological halves and more than one instrument; do not allow one instrument to carry a pooled result.
- No arbitrary minimum performance threshold may be invented after seeing results. Any feasibility threshold must be justified and fixed in a later preregistration before a new test.
- A positive result means only that the faster timeframe adds measurable historical information in this dataset. It does not prove a tradable edge or authorise a strategy selector.
- If M15 is stale, incomplete, misaligned, too short, or its null/incremental comparison is invalid, report **insufficient evidence**. Do not proceed to a strategy-selection test.
- M5 is automatically **not tested** until the required data have been separately authorised and collected.

## 8. Exact additional data required before M5 can be tested

No M5 data are currently present in `research/data/bars/`. A later M5 study would require, at minimum:

1. M5 OHLC bars for the same seven instruments and exact symbol mappings:
   - `EURUSD_M5.csv.gz`
   - `GBPUSD_M5.csv.gz`
   - `GBPJPY_M5.csv.gz`
   - `XAUUSD_M5.csv.gz`
   - `_USNDAQ100_M5.csv.gz`
   - `_USSPX500_M5.csv.gz`
   - `WTI_M5.csv.gz`
2. UTC timestamps with an explicit open-time or close-time convention, timezone, source, instrument specification and bar-construction method.
3. A history overlapping the existing H1/M15 data for paired comparison, and preferably at least 12 months of continuous intraday history per instrument. The actual required sample size must be assessed from observed coverage and power before collection is authorised; 12 months is a planning target, not a guarantee of statistical power.
4. No synthetic M5 bars derived from M15/H1. Preserve gaps, closures, duplicates and incomplete bars as recorded; do not fabricate missing observations.
5. For any later cost-aware/tradability claim, timestamped bid and ask quotes or a defensible historical spread series matched to the same timestamps. M5 OHLC alone is not sufficient to establish executable costs, queue position, slippage or intrabar order flow.
6. Documented broker trading sessions and instrument contract specifications so that elapsed-time horizons, market closures and price units can be interpreted correctly.

The same M15 files must also be refreshed only if the user separately authorises it. Do not request collection as part of this preregistration. First complete the existing-data inventory and M15-only/H1+M15 analysis feasibility assessment.

## 9. Explicit exclusions and permissions

This preregistration authorises only the protocol document. It does **not** authorise:
- running the analysis or changing repository code;
- collecting, refreshing or downloading new broker/provider data;
- enabling or changing workflows or schedules;
- modifying strategies, backtests, paper-trading behaviour, risk settings or Ami's decision loop;
- placing or simulating orders;
- connecting to a broker account or using credentials;
- building or enabling an adaptive strategy selector;
- merging this branch or opening a pull request.

A separate explicit approval is required before analysis execution if not already covered by the user's instruction, and a separate explicit approval is required before any M15 refresh or M5 collection.

## 10. Required report

The report must contain:
- this preregistration's commit and SHA-256;
- exact baseline commit and file hashes;
- data manifest and actual date coverage;
- all exclusions, parsing/alignment decisions and deviations;
- configuration-by-configuration and instrument-by-instrument metrics;
- paired incremental comparisons, uncertainty and multiplicity correction;
- cost assumptions and limitations;
- a direct conclusion: whether faster bars add measurable information, whether the evidence is insufficient, and precisely what further data/permission would be needed.

No generated outputs are to be written into the automated research loop's persisted output directory. Do not merge or open a PR. No subsequent stage is authorised by a positive result.
