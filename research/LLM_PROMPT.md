# Prompt for the other LLMs (paste as is; attach `research/out/leaderboard.md` and `research/backtest.py`)

You are advising on a paper-only research bot called Ami. It simulates intraday strategies on ~90 CFD instruments (FX, indices, metals, energies) using bid bars from a broker demo feed, about 12 weeks of H1/M15 history. Costs are the real spread x 1.5 per round trip, results are in R (risk multiples). Selection uses train 0-60%, validation 60-80%, holdout 80-100%; only trades entered after a strategy was found count as forward evidence. Strategies so far (breakout, EMA cross, RSI reversion, momentum, time of day, opening range, swing retest, value-area reversion/continuation) average roughly -0.3R to -0.4R per trade across random settings, and adding break-even/trailing stops did not change that. No forward result is positive yet.

Goal: any small, honest, positive R per trade AFTER costs, and above all a bot that STAYS OUT when it has no edge, so most of the time it is flat and the total is never deeply negative. A high share of days/weeks at or above 0R matters more than frequent trading.

Please answer in this exact structure, max 700 words:
1. The three most likely reasons a strategy loses after costs on this setup, ranked, with how to test each.
2. Five NEW testable ideas (not the ones listed above). For each: entry, stop, target/exit, filter, instruments or sessions, and the exact numbers a programmer needs. No vague "use momentum".
3. A concrete "stay-out" rule set: when should a strategy switch itself off (e.g. rolling R of last N trades, spread/ATR ratio, session, volatility regime, news window) and when switch back on. Give thresholds and say how to test them without look-ahead.
4. How to size or skip trades by cost: a minimum (expected move / spread) ratio, and which instrument classes are likely cheapest per R.
5. Three ways the current testing could be fooling us (overfitting, multiple testing, data gaps), and a test for each.
6. The one change you would make first, and what result would prove it wrong.

Rules: this is demo/paper research only, no trading advice, no claims without a way to falsify them, show uncertainty, and say "unknown" where you don't know.
