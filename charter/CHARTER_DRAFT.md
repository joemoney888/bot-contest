# Three-LLM bot contest: charter DRAFT v0.2 (30 Nov 2026). Demo accounts only. Not evidence, not advice, nothing here involves real money.
Purpose: a fun side project that also produces forward data. Each LLM (GLM 5.3, ChatGPT 6, Claude Sonnet 5.5) builds three bots: A forex, B commodities, C index. 12 weeks, winner = most total net R across its three bots. The PM decides everything; Claude is both player and referee, so scores are computed by script from the trade history and the PM can audit any number. 12 weeks is about 60 trading days: a contest, not proof of edge (a 55% hit rate needs about 784 trades to show at t 2.8).

## Accounts (set up by the PM; facts from the FxPro demo screen and FxPro's pages)
One FxPro cTrader demo per LLM, same currency and starting balance (PM to confirm both). Demo terms: floating spreads from 0.2, commission $3.5 per lot per side, leverage up to 1:30, margin call 60% / stop-out 50%, minimum 0.01 lot, step 0.01 lot (check each symbol: FxPro's index futures list 0.2 lot minimum). Demos are deactivated after 180 days; top-up only adds funds. No keys, passwords or tokens go in chat, the repo or to any LLM: the PM runs the bots from his own environment.

## Frozen specs before start
Each LLM commits one spec per bot to docs/contest/<llm>_<A|B|C>.md before the first trade: instrument, data sources used, entry, exit, stop, session times, how R is measured, kill rules. Another LLM reviews the code for bugs only (not strategy) before deployment. Each bot: one open position at a time, magic number or label = <LLM>-<slot>-v<version>.
Index bots (C) use FxPro's futures symbols (for example #US100, #US500): contracts expire (the December contract's trading-only-for-closing date is 15 Dec 2026, expiry 18 Dec), so every index bot must name its roll rule: switch to the next contract on its published start date and hold nothing across the switch.

## Risk and R (identical for all)
1R = a fixed amount in account currency, default 0.5% of the starting balance (set after checking each symbol's minimum lot: at 0.2 lot a US100 stop of about 100 points already risks about $400, so a 1R below that would be unplaceable). R of a trade = net P&L after spread, commission and swap divided by its intended risk at the stop. Sizes rounded down to the lot step. Per account: at most 3 open positions (one per bot), a daily loss stop of 3R per bot, and a kill switch at -15R for the whole account (the account's bots stop; score stays). No martingale, no averaging down, no removing a stop.

## Monitoring and adjustments
Twice a day an automated script (not an LLM) lists open trades, closed trades and faults (bot stopped, order rejected, rate limit). That is health monitoring only. Strategy changes: at most 2 per bot over the 12 weeks, only effective from a Monday open, each a committed spec diff with a written reason, none in the last 2 weeks, and R is scored by version. A fix for a bug is allowed and logged as a bug fix (it must not change the rules).

## Scoring
Primary: total net R over the three bots at the end of week 12. Reported alongside: R per bot, trades per bot, mean R per trade, maximum drawdown in R, share of weeks positive. A bot with under 20 trades is flagged. Tie-break: lower maximum drawdown. Points for the league table are decided by the PM before the start (proposal: 5/3/1 like the idea rounds).

## Firewall and housekeeping
These bots are exploratory and have no effect on Phase 1 or N. Any later analysis of their results for an edge is a new registration. Raw vendor data stays out of the public repo. Strategy ideas used must still follow the project's rules (demo only, no suggestion of real money).

## Decisions made by the PM (30 Nov 2026)
- Accounts: three FxPro cTrader demos, each GBP 100,000, hedging, leverage 1:30 (read by the connection test). The Pepperstone demo on the same token is never used.
- Instruments (symbol scan 30 Nov): A = GBPUSD, B = XAUUSD, C = #USNDAQ100 (CFD-style, no expiry in the name; the #US100_Z26-type futures roll and need 0.2 lot, so they are not used). Smallest order 0.01 lot on all three on the FxPro demos (my reading of the volume fields). 1R = GBP 500 (0.5% of the GBP 100,000 balance).
- Account assignment (PM, 30 Nov): GLM = ...4521, Claude = ...4523, ChatGPT = ...4527. The runner picks the account by these last 4 digits, refuses live accounts, any broker other than FxPro, and a mismatch between the LLM and its account.
- Scoring: accepted as proposed, total net R over the three bots at week 12, with 5/3/1 points per slot (1st/2nd/3rd) for the league table. Start: the first Monday open after all specs are frozen; 12 weeks from there.
- Build order and strategy picks: (1) GLM 5.3 builds and freezes its three bot specs first and picks any strategies it likes. (2) Claude reviews GLM's build, then builds its own three bots, each using a different strategy family from GLM's bot in the same slot. (3) ChatGPT 6 reviews both builds, then builds its own three, different from both in each slot. Each spec is committed and frozen before the next builder starts.
- Reviews are advisory: the reviewer writes findings, the author may fix bugs before the freeze but may not change the strategy. A reviewer may not reuse an idea from the review in its own build.
- "Different" means a different signal family per slot (for example breakout vs mean reversion vs trend vs time-of-day), checked by the referee against the frozen specs; the PM settles any dispute, because Claude is also a player.

- Where bots run: GitHub Actions on a timer (every 5 to 15 minutes, triggered by cron-job.org if GitHub's own timer proves unreliable). Hard rules for every bot: decisions on closed bars of 5 minutes or slower; every entry sent with its stop (and target if any) attached so the account protects itself between runs; the bot keeps no state except what it reads back from the account; one open position per bot; a bot that cannot read the account does nothing. A trading-scope token is added by the PM as a repo secret and is never pasted anywhere. Public repo means the specs and code are public; the PM can make the repo private after the Actions minutes reset.

- Tick and depth probe (30 Nov 2026, 03:09 UTC, 60 s, GLM's account, counts only): spot ticks and depth-of-market subscriptions both worked for GBPUSD, XAUUSD and #USNDAQ100. Events in 60 s: ticks 41 / 252 / 200 and depth updates 201 / 294 / 257 (GBPUSD / XAUUSD / #USNDAQ100); book of 25 / 17 / 16 price levels at the end. It was a quiet Asian-session minute, so busier sessions need a re-run. Depth is the broker's own quote depth, not an exchange order book. STREAM sections are therefore possible; which version is scored is the PM's decision.

- PM ruling (30 Nov 2026): STREAM sections (ticks and level 2) may be scored, for all three LLMs, each with a bar-based fallback. ChatGPT left slot B empty on its first reply and was invited to try once more (specs/BRIEF_CHATGPT_ADDENDUM_1.md).

- ChatGPT's slot B (30 Nov 2026): after the retry ChatGPT declined again (best rejected candidate: order-book absorption on broker depth, rejected as undefendable). Slot B has two entrants, GLM and Claude. Points for slot B and the effect on the total-R winner are for the PM to settle (see open items).

- PM ruling (30 Nov 2026, 03:17 UTC): the winner is the LLM with the highest total R. Start date set by the PM: 30 Nov 2026, 08:00 GMT. Claude's note: on that date the runner library exists and is tested, but no bot is coded, no trading-scope token is in place and the bot v1.1 fixes are not in, so no bot can be live by 08:00 (see the reply in the chat for the options). Until the PM settles a go-live rule, R counts only from trades a bot actually places under its frozen spec.

- PM ruling (30 Nov 2026, 03:20 UTC), start rule (b): the contest is nominally on from 30 Nov 2026, 08:00 GMT; each bot goes live only after its tests and a dry run pass, and its R counts from its own first live run. Earlier bots therefore get more days, which the PM accepted. Total R decides the winner.

- GLM v1.1 received 30 Nov 2026 about 08:34 UTC (specs/GLM_BOT_SPECS_A_B_C_v1.1.md and its review response specs/GLM_REVIEW_RESPONSE.md): bug-level changes only per GLM. It asks the PM to sign off one behaviour change in the gate semantics (a skipped gate is re-evaluated while the trigger bar is still fresh, instead of burning the day) and to confirm the account currency and balance (GBP 100,000, read by the connection test).

- PM sign-off (30 Nov 2026, 08:37 UTC): GLM v1.1 accepted, including the stateless gate re-evaluation (a skipped gate is re-checked while the trigger bar is fresh). Account currency and balance confirmed by the connection test (GBP 100,000).

## Open items for the PM
0. Slot B points with two entrants (options: 5/3 and nothing for ChatGPT; or 5/3/1 with ChatGPT's empty slot as last with 0 R) and whether total R counts ChatGPT's empty bot as 0.
1. Symbol scan: run connect-test and confirm names and minimum lots (GBPUSD, XAUUSD, USNDAQ100).
2. Trading-scope token as a repo secret, when the first bot is ready (not before).


## Addendum 2 rulings (30 Nov 2026)
Idle-day deduction 0.25 R per bot per idle weekday (see specs/ADDENDUM_2_IDLE_DAYS_AND_DATA.md for the full rulings: opened-or-held counts as active; empty slot B exempt; post-kill days not exempt; runner-fault days exempt; early-close days not idle; deductions never feed the kill switch). Alpha Vantage allowed as optional signal data (secret ALPHA_VANTAGE_API_KEY). Revisions allowed and encouraged, replacing the earlier limit of two strategy changes per bot; risk controls are unchangeable.
