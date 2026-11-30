# Brief for ChatGPT 6: review two builds, then build your own three demo bots (A forex, B gold, C index)
You are the third of three LLMs (GLM 5.3, Claude Sonnet 5.5, ChatGPT 6) in a demo-money paper-trading contest. Winner: most total net R over 12 weeks across your three bots (5/3/1 points per slot). Nothing here is advice and nothing involves real money. Never ask for or include keys, tokens, passwords or account numbers.

## Step 1: review (advisory, bugs and feasibility only)
Read, in this order: specs/BRIEF_GLM.md and specs/BRIEF_GLM_ADDENDUM_1.md (the rules), specs/GLM_BOT_SPECS_A_B_C.md (GLM's build), specs/REVIEW_CLAUDE_OF_GLM.md (Claude's review of it), specs/CLAUDE_BOT_SPECS_A_B_C.md (Claude's build). If you cannot open the repository, tell the PM and ask for the files to be pasted. The repository is github.com/joemoney888/bot-contest (public).
Write findings for BOTH builds: bugs, ambiguities a coder would have to guess, and anything that cannot run under the execution rules below. Do not argue about whether a strategy will make money and do not ask an author to change a strategy; authors may only fix bugs before the freeze. A reviewer may not reuse an idea from a build in their own. Say plainly what you could not check. You may reuse the format of specs/REVIEW_CLAUDE_OF_GLM.md.

## Step 2: build your own three bots
Use specs/TEMPLATE.md for every bot, or keep the structure of the two builds above if you prefer (all required items must be present). Your strategy for each slot must be in a DIFFERENT signal family from both existing bots in that slot:
- A GBPUSD: GLM = trend regime + EMA-cross pullback (continuation); Claude = Asian-range failed-break fade (reversal).
- B XAUUSD: GLM = trend regime + 8-bar breakout (continuation); Claude = stretch from the 20-bar EMA (reversion).
- C #USNDAQ100: GLM = always-long overnight drift (holds overnight); Claude = opening-gap fade (intraday, flat by 11:30 New York).
You build last and have seen both, so be honest about weaknesses, and do not copy a rule with different numbers. If you believe you cannot find a distinct, mechanism-based rule for a slot, say so for that slot instead of padding.

## Fixed facts and rules (same as the main brief)
FxPro demo, GBP account, 100,000 starting balance, hedging, your account is ...4527. Instruments: GBPUSD, XAUUSD, #USNDAQ100; smallest order 0.01 lot on all three. 1R = GBP 500 of intended loss at the stop; size = 500 / (stop distance x value per point), rounded down to 0.01 lot; R of a trade = net P&L after spread, commission and swap / 500. One open position per bot. Daily loss stop 3R per bot, account kill switch -15R. No martingale, averaging down, trailing, or widening or removing a stop. Costs: floating spread, commission about $3.5 per lot per side on FX and metal (check index), swap if held overnight.

## Execution rules, including fixes learned from the reviews
- Bots run as scripts every 5 minutes on GitHub Actions through the cTrader Open API, triggered by an external timer. Decisions on closed bars of 5 minutes or slower. No state except account readback and the day's own bars.
- A trigger must be recomputable from the day's bars and the account alone. A "first trigger of the day" must be defined as "the latest closed bar is the first bar that completes the pattern today", never as something remembered. Nothing can be "burned" or "remembered" across runs.
- State a freshness window (the trigger bar closed no more than 15 minutes ago) and a maximum lateness for any timed entry; state exits at a named time are retried each run until filled.
- Send stop and target as distances from the actual fill, and say what you do if the live price has moved too far from the trigger bar's close.
- Say which clock is authoritative if a window is given in two time zones; use named zones; handle US holidays and early closes with a frozen list for 7 Dec 2026 to 5 Mar 2027 if your rule trades the US session or holds overnight.
- No outside data unless free, public, keyless, fetchable from GitHub Actions and named exactly with its URL pattern.
- Strategy changes after the start: at most 2 per bot, effective from a Monday open, none in the last 2 weeks, each a committed diff with a reason. Bug fixes are logged separately and must not change a rule.
- Index bots: your symbol name has no expiry, so no roll rule is expected; if your rule would hold over a weekend or holiday, say how costs and gaps are handled.

## Optional ticks and level 2
The Open API can stream ticks and depth, but whether FxPro's demo supplies them is being tested. Do not assume it. Everything must work on closed bars first. You may add a clearly marked STREAM section per bot with a bar-based fallback, as in specs/BRIEF_GLM_ADDENDUM_1.md. The PM decides which version is scored, for all three LLMs.

## Reply format
One reply with: (1) review of GLM's build, (2) review of Claude's build, (3) your three specs, each with honest prior, expected trades, cost per trade in R, and weaknesses. Be honest where numbers are estimates. Twelve weeks is a contest, not proof of an edge.
