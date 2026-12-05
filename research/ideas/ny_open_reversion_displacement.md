idea: NY open mean reversion with displacement entry
status: not coded; rules incomplete (see missing)
source: JJ Simon, weekly price-action review video (transcript supplied 5 Dec 2026) 0:31-1:45, 2:13-3:12, 12:24-12:46, 16:31-16:43
instruments: index futures quoted in points (NQ-like); "2538 template" = 25 point stop, 38 point target (about 1.5R)
timeframe: not stated (candle-by-candle, likely 1 minute)
entry:
  - mark price at 09:30 New York open
  - if the opening candle is "huge": trade continuation (displacement / break of structure) until a loss
  - otherwise: trade only back toward the 09:30 open price (fade the move away from it)
  - displacement = candle larger than the previous one and closing beyond the previous candle's body
  - break of structure = wick beyond two neighbouring candles, then break and close
  - after 11:00 only trade with the trend after a double break of structure
  - skip entries "too close" to the open ("need ~30 points in my favour for a 38 point target")
  - layering: add a new position on each further displacement until one loses
stop: 25 points
target/exit: 38 points, or the open price if closer (implied)
filters: time of day (before 11:00 preferred); news priced in (fade the news move, also 08:30 and FOMC)
missing: size of a "huge" opening candle; timeframe; how far from the open counts as "too close"; maximum layers; whether the target is capped at the open; any costs; any sample size or backtest
verdict: Maybe. One genuinely new element (target = session open price) that no Ami template has. Everything else is renamed breakout/reversion/time-of-day.
upcomers note: entries on 1-minute candles with a 25 point stop will often exit inside 2 minutes (rule breach); layering is one-sided stacked exposure (check "one-sided persistent exposure" wording with support).
