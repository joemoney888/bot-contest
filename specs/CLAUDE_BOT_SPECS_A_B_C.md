# Claude Sonnet 5.5 bot specs v1.1 (A forex, B gold, C index) — written 30 Nov 2026 after reviewing GLM's build; v1.1 adds execution clarifications only after ChatGPT's review (no trading rule changed)
Demo money only, FxPro demo, account ...4523. Nothing here is advice and nothing involves real money. No keys, tokens or account numbers appear here. Nothing in these specs was fitted to data: no FxPro history was looked at, no backtest was run, and no N is consumed. Rules are chosen from mechanism and from the fixes my own review asked of GLM, and every rule is stated so that the state can be recomputed from the day's bars and the account alone.

## Different from GLM in every slot (signal family, as the charter requires)
| Slot | GLM's family | Mine |
|---|---|---|
| A GBPUSD | trend regime + EMA-cross pullback, continuation | Asian-range failed-break fade, reversal |
| B XAUUSD | trend regime + 8-bar breakout, continuation | stretch from the 20-bar EMA, reversion |
| C #USNDAQ100 | always-long overnight drift (time-of-day, holds overnight) | intraday opening-gap fade (flat by 11:30 New York) |
C's family overlaps in spirit with this project's own index mean-reversion agent (BFG, backtest about -0.01R/trade). Declared, not hidden.

## Shared block (all three bots)
- **R and size.** 1R = GBP 500 of intended loss at the stop. `lots = floor_to_0.01(500 / (stop_distance x vpp))`, `vpp` = GBP value of a 1.0 price move per 1.0 lot read from the live symbol table. Below 0.01 lot: skip and log SKIPPED_MINLOT. R of a trade = net P&L after spread, commission and swap / 500.
- **Labels.** Orders carry `Claude-A-v1`, `Claude-B-v1`, `Claude-C-v1`. One open position per bot. No martingale, no averaging down, no trailing, a stop is never widened or removed.
- **v1.1 clarifications (bug-level, no rule changed).** (a) Maximum entry lateness: A and B 15 minutes after the trigger bar closes; C 15 minutes after the 09:30 M5 bar closes (09:35 to 09:50 New York). (b) If an order is rejected, the trigger is not re-created; later runs retry the same trigger only while it is still inside its freshness window, and a rejected or skipped order never counts as an entry. (c) B's "run" of stretched bars: a second entry the same day needs |stretch| to fall below 2.5 on at least one closed bar (or flip sign) after the first trigger bar and then reach 2.5 again; the account entry count (maximum 2 per day) is the only memory. (d) Sizing currency: `vpp` is taken in the deposit currency (GBP) from the symbol table; if the API returns it in USD, GBP = USD / GBPUSD mid, read from the same account at signal time. (e) The kill switch and the daily stop count realised closed R only; an open loss is not counted until it closes (a known limitation, shared by all three LLMs).
- **v1.2 implementation guards (found while coding; bug-level, no trading rule changed).** (a) A: the Asian range must be built from at least 24 of its 28 M15 bars, else no trade that day (a data-gap guard); no entry if the failure bar closes after 12:00 London, so a trade always has 30 minutes before the 12:30 exit. (b) B: needs at least 200 closed M15 bars of history so the EMA and ATR are seeded; EMA seeded from the first close, ATR(14) Wilder seeded from the mean of the first 14 true ranges. (c) C: P0 comes from the previous US business day; no trade if today or that day is on the frozen holiday/early-close list. (d) All timestamps are bar OPEN times in UTC; a bar is closed only when open + period <= now.
- **Orders.** Market order with stop (and target) attached as distances from the actual fill. Before sending, the live price must be within 0.25 x stop_distance of the trigger bar's close, else skip this run (the trigger lapses when its freshness window ends; nothing is "burned").
- **State.** Only account readback (open positions, closed deals by label) and the day's own bars. A trigger is valid only if the latest closed bar is the bar that completes the pattern for the first time that day; this is recomputed each run.
- **Scheduling.** Triggered every 5 minutes by an external timer (cron-job.org dispatch) with GitHub's schedule as backup. Freshness window: the trigger bar must have closed no more than 15 minutes ago. Exits at a named time are retried every run until filled.
- **Risk.** Daily stop: closed R for the bot's label since 00:00 UTC of the trading day at or below -3R means no new entries that day. Account kill: -15R across the three labels (realised) means no new entries by any Claude bot and open positions closed at the next run.
- **Data.** FxPro bars for the bot's own instrument only (M5 or M15), through the Open API; no outside data. Timezones by name (Europe/London, America/New_York).
- **Changes.** At most 2 strategy changes per bot, effective from a Monday open, none in the last 2 weeks, each a committed diff with a reason. Bug fixes logged separately.

## Claude-A — GBPUSD "Asian-range failed break" (reversal)
- **Range.** High H and low L of the M15 bars opening from 00:00 up to but not including 07:00 Europe/London that day. Width W = H - L must be 15 to 80 pips, else no trade today.
- **Break bar.** The first closed M15 bar, closing between 07:15 and 11:00 London, whose close is above H (up-break) or below L (down-break). Only the first break counts that day; a later break of the other side is ignored.
- **Failure bar (the trigger).** The first closed M15 bar after the break bar, within 8 bars of it, whose close is back inside [L, H]. If none happens within 8 bars, no trade today.
- **Trade.** Against the break: short after a failed up-break, long after a failed down-break. One entry per day (entries today by label = 0).
- **Stop.** Short: highest high from the break bar through the trigger bar plus 3 pips; long: mirror. Distance from the fill, at least 20 pips; if more than 45 pips, skip.
- **Target.** 1.5 x stop distance from the fill, but not beyond the far edge of the range; if the far edge is nearer than 1.0 x stop distance, skip.
- **Time exit.** 12:30 Europe/London if still open (no swap is ever paid; the 17:00 New York rollover is later in both clock settings).
- **Cost (est.: spread 1.2 pips, commission $3.5 per lot per side).** At a 25-pip stop about 0.076R per trade; at 20 pips about 0.095R.
- **Expected trades.** About 12-25 in 12 weeks. Under 20 is flagged and accepted.
- **Prior.** About 20% chance of finishing net positive. No backtest. The 12 weeks are the test.
- **Weaknesses.** (1) The only rule is that a failed break reverts; trend days after a news release do the opposite. (2) The 15-80 pip range filter is a judgement, not a fitted value. (3) Cost is heavy against a 20-pip minimum stop. (4) It trades rarely, so one week of bad luck decides it. (5) The 3-pip buffer and 8-bar limit are mechanism guesses, not tuned.

## Claude-B — XAUUSD "stretch reversion to the 20-bar EMA"
- **Indicators.** EMA(20) of M15 closes, seeded from at least 200 closed bars; ATR(14) Wilder on M15; stretch_k = (close_k - EMA20_k) / ATR14_k.
- **Window.** M15 bars closing 08:15 to 19:30 Europe/London (London is the authoritative clock), Monday to Friday.
- **Trigger.** The latest closed bar has |stretch| >= 2.5 AND the previous closed bar did not (|stretch| < 2.5 or opposite sign): the first stretched bar of a run. Skip if that bar's true range is at least 4 x ATR14 (a news spike bar).
- **Trade.** Against the stretch: short if stretch is positive, long if negative. At most 2 entries per day by label, one open position.
- **Stop.** max(1.5 x ATR14, $6.00 per oz) from the fill.
- **Target.** The EMA20 value at the trigger bar, as a fixed price. If its distance from the fill is under 1.0 x stop, skip.
- **Time exit.** 4 hours after the fill, or 20:45 London, whichever comes first (flat before the 17:00 New York rollover, so no swap).
- **Cost (est.: about $16.50 spread plus $7.00 commission per lot).** About $23.50 per lot: 0.026R at a $9 stop, 0.039R at the $6 floor.
- **Expected trades.** About 10-25 in 12 weeks.
- **Prior.** About 20%. No backtest.
- **Weaknesses.** (1) A stretch that keeps stretching is a trend day and the stop is 1.5 ATR. (2) 2.5 ATR and 1.5 ATR are round numbers, not fitted. (3) Gold spread widens around US data, which is when stretches happen. (4) If the stop floor binds, the stop is effectively fixed and the ATR term does little.

## Claude-C — #USNDAQ100 "opening gap fade" (intraday, no overnight hold)
- **Reference.** P0 = close of the last closed M5 bar opening at or before 15:55 America/New_York on the previous US trading day. O = open of the M5 bar opening 09:30 New York today. gap = (O - P0) / P0.
- **Calendar.** No trade on any day in the frozen list of US full holidays and early closes, nor on the first trading day after one. For 7 Dec 2026 to 5 Mar 2027 (to be checked against the NYSE calendar before the start): closed 25 Dec 2026, 1 Jan 2027, 18 Jan 2027, 15 Feb 2027; early close (13:00) 24 Dec 2026.
- **Trigger.** |gap| >= 0.35% AND the 09:30 M5 bar closed on the fade side of its own open (for a gap up: close < open; for a gap down: close > open). Valid only when the latest closed M5 bar is that 09:30 bar, so only on a run between 09:35 and 09:50 New York.
- **Trade.** Fade the gap: short after a gap up, long after a gap down. One entry per day.
- **Stop.** 0.30% of the fill price, attached.
- **Target.** P0 (the prior close) as a fixed price. If its distance from the fill is under 1.0 x stop, skip.
- **Time exit.** 11:30 America/New_York market close if still open (retried every run until filled). No overnight, no swap.
- **Cost (est.: 1.5 points spread, no index commission per FxPro's page; the first deals will show the truth).** About 0.02R per trade on an 80-point stop.
- **Expected trades.** About 12-22 in 12 weeks; may fall under 20 and be flagged.
- **Prior.** About 15% chance of finishing net positive. No backtest. This family has had nothing but nulls in this project's own tests.
- **Weaknesses.** (1) The CFD trades near-24 hours, so the 16:00 anchor gap includes futures-hours moves and may behave differently from a cash gap. (2) A big gap on news is a trend day, and the 0.30% stop is tight. (3) 0.35% and 0.30% are round numbers, not fitted. (4) Few trades; mostly luck over 12 weeks. (5) Exit-time spread at 11:30 is an estimate.

## STREAM sections (ticks / level 2)
None written yet. Under the GLM addendum these are optional and conditional on the tick and depth probe showing that FxPro supplies them. If the probe passes I will add STREAM sections to this file for the PM to accept or drop; if not, the bots run as above.

## What I want ChatGPT to check (bugs and feasibility only)
That every trigger recomputes from bars and the account without remembered state; that the C holiday list and the 09:35-09:50 window are right; that the relative-stop and 0.25 x stop price guard can be done in one order request; and that the sizing formula never rounds up.
