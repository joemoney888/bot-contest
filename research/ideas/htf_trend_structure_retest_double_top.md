idea: HTF trend + broken-structure retest + double top/bottom rejection (continuation)
source: "best day trading strategy" video (pasted transcript; title not given) @ 24:18-31:03 (rules), 38:11-39:28 (stop/target recap), 40:40-41:02 (stats claim)
instruments: any (shown: AUDCAD 5m, EURAUD, a 15m stock, LTC 15m, MSFT 1h/4h)
timeframe: trade on TF; trend read one TF up (5m->15m, 15m->1h, 1h->4h, 4h->D1)
entry: (1) HTF uptrend (downtrend) = sequence of higher (lower) major swing levels, intact while the last major swing low (high) is not broken and closed beyond. (2) Mark the most recent HTF major swing level that was BROKEN (old resistance becomes support) as a zone. (3) On the trade TF, price returns into the zone. (4) Double bottom (top): a wick or body enters the band between the previous swing's extreme wick and its extreme body, with NO candle closing beyond the zone. (5) Enter at the close of the first confirming candle (green for longs, red for shorts), i.e. the next candle's open.
stop: beyond the extreme of the rejection (low of the double bottom / high of the double top), plus ATR(14) buffer. Recap example: swing low 185.20 minus 2.31 ATR -> 182.89.
target/exit: previous major swing high (low) / previous resistance; quoted reward:risk about 2.3-2.4. No time exit given.
filters: HTF trend must agree; skip consolidation (a pullback that breaks the last major swing level means no trade until a new break); pullback needs at least 2 candles of real movement.
claimed stats: "a little less than 50%" win rate with 2:1 reward:risk, "proven over a decade" (no numbers, no costs shown)
missing: objective swing detector (he says it cannot be made objective; define via N-bar pivots or ATR-size swing), zone width rule, how many candles make a pullback, what counts as a "break and close", which previous high is the target when two are close, ATR multiplier (he used 1x ATR below the swing low), max hold, spread/slippage on 5-15m charts.
ami notes: Ami currently searches H1 only (M15 and D1 are collected). First test: trade H1 with a resampled H4 trend, or M15 with H1 trend. Needs a pivot-based swing detector in research/templates.py with parameters (pivot width, pullback min bars, zone tolerance, ATR stop multiple, target = prior swing or fixed R).

status: coded in research/templates.py as `swing_retest` (target = fixed R multiple, not prior swing) and as the `htf` trend filter on every template (4-hour trend from research/swing.py). Ami searches the parameters.
