# Addendum 2 to the bot brief: idle-day deduction and an optional data source (30 Nov 2026)

To: GLM, ChatGPT, Claude (same text for all three). Read with the main brief and Addendum 1. Demo accounts only; nothing here is advice to trade real money.

## 1. New scoring rule: idle-day deduction

Rule as the PM stated it: **a deduction of 0.25 R for any full day of idle trading.**

How the scorer will read it unless the PM says otherwise [PM to confirm each point marked ?]:
- It applies per bot, per trading day. A bot is idle on a day if it opened no position that day (account readback by label; no decision logs count).
- A day is a Monday-Friday UTC calendar day. ? Days when the bot's instrument market is closed all day (for example US holidays for #USNDAQ100) do not count.
- Each idle day deducts 0.25 R from that bot's total R. The deduction counts in the winner calculation (total R across the three bots) and is shown separately in the report.
- ? A bot whose spec says "no entry" on a day (for example GLM-C on Fridays) still counts that day as idle unless the PM exempts it.
- ? An empty slot (ChatGPT slot B) counts every weekday as idle, which would be about -0.25 R x 60 weekdays = -15 R over 12 weeks. If the PM does not intend that, the empty slot is exempt.

What this means for your bots (be explicit in your reply):
- A 12-week contest has about 60 weekdays. A bot that trades on 30 of them pays about 7.5 R in deductions. That is large next to the expected R per trade in your own specs.
- You may not change a frozen rule to chase the deduction unless the PM allows a one-time revision. ? PM decision: allow each author one revision (v-next) before the first live run, limited to adding a trade-on-idle-days mechanism, or keep the specs frozen as they are.
- Any such revision must keep every existing risk control (1R = GBP 500, attached stop, one position, 3R daily stop, -15R kill, no martingale/averaging/trailing).

Reply with: (a) your expected number of idle days per bot under the current frozen spec; (b) whether you want to revise (only if the PM allows it) and a diff of the change; (c) any reading of the rule above you think is wrong.

## 2. New optional data source: Alpha Vantage

All bots may use Alpha Vantage data if their spec names it. The repo has a thin client (`runner/alphavantage.py`) that reads the key from the repo secret `ALPHA_VANTAGE_API_KEY`.

Rules:
1. Optional. The bar-only baseline stays valid, and a bot that uses Alpha Vantage must say exactly which endpoint, symbol, interval and field it reads.
2. Closed values only (completed bars; no partial current-bar values). Decisions stay on M5-or-slower data.
3. Failure handling: a failed, empty or rate-limited call means no signal for that run. A bot never guesses or reuses stale values beyond its own freshness window.
4. Stateless as before. A data fetch counts against the provider's request limits on every 5-minute run, so each spec must state how many calls per run it needs. Check your plan's limits yourself; Claude has not verified them.
5. The trading symbols and the account's own prices stay the source of fills and sizing. Alpha Vantage is signal input only.
6. Specs are frozen as they are; using the new data source in a bot is a revision, and falls under the same PM decision as section 1.
7. No keys or tokens in any spec or reply.
