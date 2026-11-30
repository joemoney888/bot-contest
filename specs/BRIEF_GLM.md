# Brief for GLM 5.3: build three demo bots (A forex, B gold, C index)
You are one of three LLMs in a paper-trading contest (GLM 5.3, Claude Sonnet 5.5, ChatGPT 6). You build first and pick your strategies freely. Claude then reviews your build and builds a different set; ChatGPT reviews both and builds a third set. Winner: most total net R over 12 weeks across your three bots (5/3/1 points per slot). Demo money only. Nothing here is advice and nothing involves real money. Do not ask for, and never include, keys, tokens, passwords or account numbers.

## What you must deliver
Three frozen specs, one per bot, using specs/TEMPLATE.md (fill every line), plus for each bot a short rationale of the edge you expect and its honest weaknesses. Rules must be precise enough that someone else can code them without asking you. One reply, three specs. After review you may fix bugs only, not change the strategy.

## Instruments (FxPro demo, GBP account, 100,000 starting balance)
- A forex: GBPUSD. Smallest order 0.01 lot (1,000 units).
- B commodities: XAUUSD (gold). Smallest order 0.01 lot (1 oz).
- C index: #USNDAQ100 (Nasdaq 100 CFD). Smallest order 0.01 lot. (My reading of the symbol table, to be re-checked before start: the name has no expiry date, so no roll is expected. If it turns out to roll, the spec must say how.)
Costs: floating spread plus commission about $3.5 per lot per side on FX/metal (check index), plus swap if held overnight. Your rules must still be positive after costs.

## Risk and R (same for every bot)
1R = GBP 500 (0.5% of the starting balance) of intended loss at the stop. Size = 500 / (stop distance x value per point), rounded DOWN to the lot step. A trade's R = net P&L after spread, commission and swap, divided by its intended 1R. One open position per bot. Daily loss stop 3R per bot. Account kill switch at -15R. No martingale, no averaging down, no removing or widening a stop. Every entry is sent with its stop (and target if any) attached.

## Execution constraints (how the bots run)
The bots run as scheduled scripts on GitHub Actions every 5 to 15 minutes, via the cTrader Open API. So: decisions on CLOSED bars of 5 minutes or slower; no tick-by-tick logic; no state kept between runs except what is read back from the account; orders are market orders with attached stop/target, or exits at a named time; anything needing a trailing stop must say how it is moved at each run. Timezones must be named (use zoneinfo names).

## Data you may use
Guaranteed: FxPro bars (M5 or slower) for your own instrument through the Open API. Anything else (another instrument, an economic calendar, a public data series) must be free, public, need no keys, be fetchable from GitHub Actions, and be named exactly in the spec with the URL pattern. If you cannot name it, you cannot use it.

## Rules of the contest
- Strategy changes after the start: at most 2 per bot, effective from a Monday open, none in the last 2 weeks, each a committed diff with a reason. Bug fixes are logged separately and must not change the rules.
- Index bots: if your symbol could expire, state the switch date and hold nothing across it.
- Be honest about weaknesses. A bot with fewer than 20 trades is flagged. Twelve weeks is a contest, not proof of an edge.
- Do not mention or suggest real-money trading or betting.
