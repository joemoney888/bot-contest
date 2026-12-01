idea: New York session continuation from balance break, entry at a low-volume node
source: same interview @ 6:36-13:30 (three-step model), 37:00-41:15 (trend model recap), 1:26:46-1:27:00 (favourite setup)
instruments: NASDAQ futures
timeframe: 5-minute context, 1-minute execution; New York session only (equities); flat at the close, nothing overnight
entry: (1) state: price OUT of balance, i.e. it has broken outside the previous day's value area and is imbalanced. (2) location: take the impulse leg, plot its volume profile from swing start to end, wait for the pullback into the low-volume node (refine with a supply/demand zone). (3) trigger: a large aggressive order (30+ contracts on NQ) pushing in the trend direction at that location.
stop: beyond the aggression (the big opposite orders), a few ticks, "wrong immediately". Move to break even as soon as possible.
target/exit: previous balance area, taking the whole position at the previous day's POC when it is in the way; otherwise trail. Minimum 1:2.5 reward to risk, usually 1:3 to 1:5. No trade in the first minutes around the open if the direction is not clear (direction usually clear 15-30 minutes after the open).
filters: no trading the 10-20 minutes before the session; in compression days the model is dormant.
claimed stats: win rate raised by 20-30% by waiting for imbalance; no sample shown; live demo showed zero trades in the first 10 minutes of the New York session, several small stop-outs and one winner.
missing: order-flow (executed size and delta) data, which Ami does not have; how far outside the value area counts as out of balance; stop in ticks.
ami notes: only a rough proxy is testable: out-of-balance = M15 closes outside the prior-day value area, pullback to a low tick-volume price bin of the impulse leg, entry on a high tick-volume green/red bar, stop beyond that bar, target prior POC. Expect the proxy to be much weaker than the real order-flow version.

status: coded as research/templates.py va_continuation (tick-volume proxy, previous-day UTC profile)
