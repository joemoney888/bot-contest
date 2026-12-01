idea: Previous-day value area failed breakout, reversion to the point of control (POC)
source: Chart Fanatics interview with a futures scalper (pasted transcript, ~3.5 hours; title not given) @ 17:43-20:30 (model), 41:29-45:33 (recap), 42:15-43:50 (stop placement)
instruments: NASDAQ futures (NQ/ENQ) shown; claimed to carry to other markets
timeframe: 5-minute for context, 1-minute for execution; London session (and summer/compression months) for this model
entry: market state = balance/consolidation. Price breaks outside the previous day's value area (value area high or low from the previous day's volume profile), the FIRST breakout fails, price comes back inside the value area. Do not take the first move back; wait for the second swing/retracement. Location = the low-volume node on the swing leg's profile, ideally coinciding with the value area edge. Trigger = a large aggressive order (filter about 30 contracts on NQ 1-minute in New York, about 20 in London) in the trade direction.
stop: 1-2 ticks beyond the failed-breakout extreme (inside the previous daily or weekly high/low), because above those levels stops cluster and price accelerates. "Be wrong immediately."
target/exit: the previous day's POC (maximum volume), take the full position there. Move stop to break even after the next small extension. Stated risk per trade 0.25-0.5% (1% only after large gains).
filters: skip if the market is in directional imbalance; do not run this model in New York; do not trade 10-20 minutes before the session open.
claimed stats: "20-30% higher win rate" by waiting for out-of-balance; "about 70% reverse at the POC"; some setups "not more than 40% win rate"; ~2,400 trades a year; worst run 11 stop losses in a row; 500%+ in a 12-month futures trading contest (leveraged contest, unaudited)
missing: exact value-area definition and bin size, stop distance in ticks for non-futures markets, break-even trigger, how many ticks "inside" the extreme, minimum distance to the POC.
ami notes: needs volume. Ami's bars only carry broker tick volume (not real or order-flow volume), so a volume profile would be an approximation: prior-day M15 tick volume by price bin, POC = max bin, value area = 70% of volume around it. Aggression trigger could be approximated by a tick-volume spike with a large-range bar. Candidate instruments: the index CFDs (#USNDAQ100 etc.) on M15/H1.

status: coded as research/templates.py va_reversion (tick-volume proxy, previous-day UTC profile)
