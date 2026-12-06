# Ami analysis skills — seven instruments

This package is an isolated, read-only research extension. It does not place orders,
modify strategy templates, run backtests, register experiments, or connect to the
existing research-loop workflow.

## Instruments

See assets.json for EUR/USD, GBP/USD, GBP/JPY, XAU/USD (Gold), NAS100,
SPX (US 500) and WTI Crude Oil. Broker-symbol candidates are discovery hints,
not verified FxPro symbols. The CLI only uses a candidate when it finds an exact
normalised match in research/data/symbols.json. Ambiguous or missing matches are
reported rather than guessed.

## Four skills

- analyze_asset(instrument, bars, timeframe): full-history EMA and Wilder RSI/ATR, plus return summary.
- analyze_timeframes(instrument, timeframe_bars): compares timeframe assessments.
- analyze_sentiment(instrument, provider_data): normalises an explicit external sentiment payload.
- analyze_correlations(instrument_bars): Pearson and Spearman correlation of returns aligned by identical start and end timestamps.

Functions return JSON-serialisable dictionaries. They accept Ami's six-column bar rows
(timestamp_ms, open, high, low, close, volume) or dictionaries with equivalent fields.

## Read-only local diagnostic

This repository is a separate package, so it does not contain Ami's private research data.
The CLI expects this package to be copied into Ami's existing `research/analysis_skills/`
directory, alongside Ami's existing `research/data/` tree. Once installed there, run from
the Ami repository root:

    cd research
    python -m analysis_skills --periods H1,D1,M15

This reads Ami's existing `data/symbols.json` and `data/bars/*.csv.gz` files and prints
a JSON report. Running the CLI in this standalone package repository without Ami's data
will correctly return `missing_symbols_file`.
It does not call a broker, fetch data, write files, or invoke the trading/research loop.
Missing symbols, periods and insufficient history are explicitly reported.

## ForexGPT

There is no ForexGPT API call in this first version. Its MCP tools, OAuth access,
account entitlement, parameter schemas and costs must be verified in Ami's unattended
runtime before adding a provider adapter. get_live_heatmap may support sentiment input.
No unverified REST route or undocumented tool name is assumed.

## Validation

From the research directory:

    python -m unittest analysis_skills.test_analysis_skills -v

These tests validate calculations and missing-data handling only. They are not
strategy tests and do not establish a trading edge.
