idea: Major-swing trend state as a reusable filter for existing templates
source: same video @ 3:27-23:55 (trend identification lesson)
instruments: any
timeframe: any; used one timeframe up from the trading timeframe
entry: not an entry. Trend state: uptrend while price stays above the last major swing low; a major swing low is only confirmed after price breaks and closes above the preceding swing high. Downtrend mirrors this. A close beyond the last major swing level = "possible reversal", no trades with the old trend; a break back through the other way resumes; a break of the opposite major level ("one-two-three") flips the trend.
stop/target/exit: n/a (filter)
filters: trade only in the filter's direction; no trades while price is between the last major swing high and low after a failed break (consolidation).
missing: an objective swing definition, as above. Cheap to test: add it as an optional trend filter to the donchian, ema_cross, momentum and tod templates and see whether out-of-sample mean R improves.
ami notes: the simplest version needs only a pivot detector plus a state machine over closes.

status: coded in research/templates.py as `swing_retest` (target = fixed R multiple, not prior swing) and as the `htf` trend filter on every template (4-hour trend from research/swing.py). Ami searches the parameters.
