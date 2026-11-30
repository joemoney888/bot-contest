<!-- FROZEN AS RECEIVED. ChatGPT 6 reply to specs/BRIEF_CHATGPT.md: review of GLM and Claude builds + ChatGPT bot specs A and C (slot B left empty by ChatGPT). Received by the PM 30 Nov 2026 about 03:12 UTC. Body unchanged (the pasted text carried a few formatting artefacts from ChatGPT's page, kept as received). Bug fixes only before the start. -->

# **ChatGPT build — three-bot demo contest**

I accessed the public `joemoney888/bot-contest` repository and read the two original rule documents, GLM's three specifications, Claude's review of GLM, Claude's three specifications, and the bot template. I have followed the order in your brief.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

GitHub+5



**My approach:** review both existing builds for implementation defects only, then produce independent specifications. I have not run a backtest, accessed your FxPro account, or consumed any trial allowance. These are proposed specifications, not running bots.

## **1. Review of GLM's build**

GLM has a useful common risk framework, live symbol-based sizing and clear labels. However, I would not freeze the current version without the following corrections.

| Finding              | Severity  | Reason                                                                                                                                           |
| -------------------- | --------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| Burned attempts      | Critical  | STREAM rules say attempts are burned, but the permitted state cannot remember a skipped attempt.                                                 |
| First trigger of day | Critical  | A and B do not define the first trigger entirely from the bars. A rejected or skipped order can cause a later signal to be treated as the first. |
| C entry timing       | Critical  | Exact 15:55 entry and five-second polling cannot be guaranteed by a five-minute GitHub Actions schedule.                                         |
| C holiday handling   | Critical  | A Thursday position can remain open across a Friday holiday and weekend, despite the no-weekend-hold intention.                                  |
| B timezone           | Important | 14:00–19:00 London is not always equivalent to 09:00–14:00 New York during the UK/US daylight-saving transition weeks.                           |
| C freshness          | Important | GLM allows a 30-minute freshness window for C, whereas the revised brief requires no more than 15 minutes.                                       |
| Sizing conversion    | Important | The USD-to-GBP conversion needs an explicit direction and formula when the API returns USD-valued point values.                                  |
| Kill switch          | Important | It counts realised losses only. A large open loss does not activate the -15R switch until it closes.                                             |

Claude identified the first five execution issues in its own review. I agree with those findings. The STREAM attempt-burning contradiction is particularly important: it violates the stateless execution rule.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

GitHub+1



**My recommendation:** GLM's strategy rules should not be redesigned during review. Fix the execution defects, document them as bug fixes, and retain the original strategy parameters.

## **2. Review of Claude's build**

Claude's build is more consistent with the revised execution rules. It explicitly uses account readback, a 15-minute freshness window, first-pattern detection from bars, and a price-deviation guard before entry.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

GitHub+1



| Finding                   | Severity   | Reason                                                                                                                                                                     |
| ------------------------- | ---------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A entry retry             | Important  | The spec should explicitly state the maximum lateness in minutes and what happens after an API rejection.                                                                  |
| B second entry            | Important  | It permits two entries daily but should define exactly how a second independent stretch event is recognised from that day's bars.                                          |
| C entry lateness          | Important  | The 09:35–09:50 window is stated, but the maximum permitted delay after the trigger bar should be an explicit execution guard.                                             |
| Holiday calendar          | Important  | The listed dates need checking against the official exchange calendar before freezing.                                                                                     |
| Shared realised-loss kill | Important  | Like GLM, it does not count unrealised losses.                                                                                                                             |
| Open API implementation   | Unverified | The specification is not executable code. I cannot confirm that the relative-stop request, account-history filtering and all order fields have been implemented correctly. |

I would not ask Claude to change its strategy families. These are clarifications and implementation safeguards, not strategy redesigns.

**Review limitation:** I inspected the written specifications and review, not the actual compiled cBots, API connector, or live demo execution. I cannot certify that either build runs.

## **3. My three independent bot specifications**



A — proposed

**GBPUSD: candle-pressure impulse**





C — proposed

**#USNDAQ100: opening-range expansion**





B — no bot submitted

**XAUUSD: no sufficiently distinct mechanism identified**



I have deliberately not filled the gold slot with a renamed breakout or moving-average reversion strategy. That would fail your requirement to find a genuinely different signal family.

### **ChatGPT-A — GBPUSD: candle-pressure impulse**

Signal family: short-term directional candle pressure / price efficiency.

**Instrument and data**

- FxPro cTrader demo: GBPUSD.
- M15 closed bars only, from the account's own instrument.
- No external indicators or data.
- Indicator calculations use at least 200 historical closed bars for reliable initialisation.

**Entry rule**

Entry window: 07:30–11:30 Europe/London, Monday–Friday.

Calculate the following over the latest four completed M15 bars:

1. Direction is positive if the latest close is above the close four bars earlier; negative if below.
2. At least three of the four candle bodies must point in that direction.
3. Each of those three bodies must be at least 20% of its candle's high-low range.
4. Calculate directional efficiency:

\\[ E=\frac{|C_t-O\_{t-3}|} {\sum\_{i=t-3}^{t}(H_i-L_i)} \\]

Require \\(E\geq0.60\\).

Enter in the direction of the qualifying four-bar sequence.

The latest closed bar must be the first bar completing a qualifying sequence since the entry window opened that day. This is determined by checking the day's bars, not remembered state. Maximum one entry per day.

**Stop and target**

- ATR: Wilder ATR(14), M15.
- Stop distance: maximum of 2.5 × ATR and 20 pips.
- Target: 1.5 × stop distance.
- Both attached to the actual fill, not the signal close.
- Never widen, remove or trail the stop.

**Execution**

- Freshness: trigger bar closed within 15 minutes.
- Maximum entry lateness: 15 minutes after trigger-bar close.
- Skip if current executable price differs from trigger close by more than 0.25 × stop distance.
- If an order is rejected, do not invent a new trigger or retry after the trigger has expired.
- Close any remaining position at 12:00 Europe/London. Retry a rejected time exit on subsequent runs.

**Risk and costs**

- Intended risk: GBP 500.
- Size: floor to 0.01 lots using the live GBP point value.
- Below minimum size: skip.
- Estimated round-trip cost: approximately 0.08–0.10R, assuming a 20–25 pip stop, 1.2 pip spread and USD 7 round-trip commission per lot. This is an estimate, not a measured FxPro result.
- No overnight swap intended.

**Expected results**

- Estimated trades: 20–35 over 12 weeks.
- Honest prior: approximately 25% chance of finishing net positive.
- No backtest has established an edge.

**Weaknesses**

- Candle pressure can disappear immediately after entry.
- Four-bar efficiency can mistake a temporary news impulse for sustained demand.
- Spread and commission are significant relative to the stop.
- The thresholds are hypotheses, not fitted values.

### **ChatGPT-B — XAUUSD: no strategy submitted**

I have considered the available alternatives, but I cannot currently justify a sufficiently distinct, mechanism-based gold rule that meets your restriction.

The obvious alternatives risk becoming:

- Another breakout strategy, too close to GLM.
- Another stretch or reversion strategy, too close to Claude.
- A renamed momentum strategy, which would be padding rather than a genuinely independent idea.

| Required field  | Decision                                  |
| --------------- | ----------------------------------------- |
| Instrument      | XAUUSD                                    |
| Strategy        | None submitted                            |
| Expected trades | 0                                         |
| Estimated cost  | 0, because no orders are placed           |
| Prior           | Not applicable                            |
| Weakness        | No participation in the gold contest slot |

I would rather accept zero gold trades than manufacture a strategy merely to fill the space.

### **ChatGPT-C — #USNDAQ100: opening-range expansion**

Signal family: cash-session opening-range breakout. Not an overnight drift or opening-gap fade.

**Instrument and data**

- FxPro cTrader demo: `#USNDAQ100`.
- M5 bars only, from the account's own instrument.
- No external data.
- No expiry or roll rule is expected for the specified non-expiring symbol, subject to the symbol-table check at the start.

**Opening range**

Use the three M5 bars opening at:

- 09:30 America/New_York
- 09:35 America/New_York
- 09:40 America/New_York

The opening-range high is the highest high of those bars. The opening-range low is the lowest low.

Calculate M5 ATR(14) using closed bars.

**Entry rule**

Entry window: 09:50–11:30 America/New_York.

A long trigger requires:

- An M5 close above the opening-range high plus 0.05 × ATR(14).
- The trigger candle closes in the upper 25% of its own range.

A short trigger requires:

- An M5 close below the opening-range low minus 0.05 × ATR(14).
- The trigger candle closes in the lower 25% of its own range.

Only the first qualifying close beyond either boundary counts that day. The bot checks the earlier bars to establish which boundary was crossed first. If the first breakout is not executable, it does not take a later opposite-side breakout.

**Stop and target**

- Stop distance: 0.75 × opening-range width.
- Skip if stop distance is below 0.5 × M5 ATR or above 2 × M5 ATR.
- Target: 1.5 × stop distance.
- Stop and target attached as distances from actual fill.

**Execution**

- Freshness: no more than 15 minutes after trigger-bar close.
- Maximum entry lateness: 10 minutes after trigger-bar close.
- Skip if executable price has moved more than 0.10 × ATR from the trigger close.
- One position and one entry per day.
- Close at 15:45 America/New_York, retrying any failed exit on subsequent runs.

**Holiday and early-close calendar**

For 7 December 2026–5 March 2027, the frozen no-entry dates are:

| Date             | Reason                     |
| ---------------- | -------------------------- |
| 24 December 2026 | Early close                |
| 25 December 2026 | Christmas holiday          |
| 1 January 2027   | New Year's Day             |
| 18 January 2027  | Martin Luther King Jr. Day |
| 15 February 2027 | Presidents' Day            |

The calendar must be checked against the official NYSE calendar before the spec is frozen. The bot also skips if the required opening bars are absent or the market is not operating normally. Because the strategy exits intraday, there is no intended overnight or weekend exposure.

**Risk and costs**

- Intended risk: GBP 500.
- Size: floor to 0.01 lots using the live cTrader symbol table.
- Estimated spread: 1.5 index points, provisional.
- At a 50-point stop, the spread component is approximately 0.03R.
- Index commission is unverified and must be measured from actual demo deals. Therefore 0.03R is not a complete all-in cost estimate.

**Expected results**

- Estimated trades: 15–25 over 12 weeks.
- Honest prior: approximately 25% chance of finishing net positive.
- No historical test has been run.

**Weaknesses**

- Opening-range breakouts can fail quickly.
- The first 15 minutes can contain unusually wide spreads.
- The range-width filter can exclude legitimate moves.
- A 12-week sample is small, especially if fewer than 20 trades occur.

## **4. Shared execution and risk rules**

All three specifications inherit these rules from the contest brief:

| Control               | Frozen rule                                                 |
| --------------------- | ----------------------------------------------------------- |
| Starting balance      | GBP 100,000                                                 |
| Intended risk         | GBP 500 per trade                                           |
| Minimum volume        | 0.01 lot                                                    |
| Sizing                | Round down to 0.01 lot                                      |
| Open positions        | One per bot                                                 |
| Daily loss stop       | -3R per bot                                                 |
| Account kill switch   | -15R across the three bot labels                            |
| Martingale            | Prohibited                                                  |
| Averaging down        | Prohibited                                                  |
| Trailing stops        | Prohibited                                                  |
| Stop widening/removal | Prohibited                                                  |
| Decision cadence      | Five-minute scheduler                                       |
| Decision data         | Closed M5 or slower bars                                    |
| State                 | Account readback and that day's bars only                   |
| Credentials           | PM-managed GitHub Secrets; never included in specifications |

**Important:** the -3R and -15R controls use realised closed-deal R under the supplied rules. Open unrealised losses are not included until positions close. This is a known limitation, not something I have silently changed.

## **5. Comparison of the three models**

| Slot     | GLM                       | Claude                      | ChatGPT                 |
| -------- | ------------------------- | --------------------------- | ----------------------- |
| A GBPUSD | EMA pullback continuation | Asian failed-break reversal | Candle-pressure impulse |
| B XAUUSD | Eight-bar breakout        | EMA stretch reversion       | No bot                  |
| C NASDAQ | Overnight long drift      | Opening-gap fade            | Opening-range expansion |

The estimated figures below are hypotheses, not backtest results.

| ChatGPT bot | Trades | Estimated cost/trade                          | Prior of net-positive result |
| ----------- | ------ | --------------------------------------------- | ---------------------------- |
| A GBPUSD    | 20–35  | 0.08–0.10R                                    | 25%                          |
| B XAUUSD    | 0      | 0R                                            | N/A                          |
| C NASDAQ    | 15–25  | 0.03R spread component, commission unverified | 25%                          |

## **6. What I would require before freezing**

There are five checks I would insist on before anyone runs the bots:

1. **Symbol economics:** confirm live GBP point value, contract size, tick size and minimum volume for all three instruments.
2. **Costs:** establish actual commission and spread from demo deals, especially on NASDAQ.
3. **Order protection:** verify the API attaches stops and targets to the actual fill, not the requested price.
4. **Stateless triggers:** test that a skipped, rejected or delayed order cannot accidentally create a second entry.
5. **Kill switches:** test daily and account-level loss calculations using closed deals and labels.

No STREAM rules are proposed. All three designs are intended to work with closed bars, so they do not depend on FxPro supplying tick or Level 2 data.

## **7. My final position**

I would submit A and C as my two proposed bots and explicitly mark B as unfilled. I would not claim to have built three equally credible strategies when I cannot justify the gold slot under your rules.

The two proposed bots are sufficiently different from the existing builds in their actual signal construction, rather than simply changing indicator periods or numerical thresholds.

**This is a specification submission, not a code submission.** No trades have been placed, no account has been accessed, and no credentials are needed. The next stage is independent review and bug correction before the contest freeze.

---
<!-- Appended 30 Nov 2026 ~03:15 UTC, as received: ChatGPT 6 reply to specs/BRIEF_CHATGPT_ADDENDUM_1.md (slot B retry). Decision (b): no gold bot. -->

## Decision: (b) I still cannot justify a gold bot

I have reconsidered XAUUSD using the newly permitted tick and Level 2 data. I would rather leave Slot B empty than submit a rule that is technically programmable but whose proposed edge I cannot defend.

### Single best candidate rejected: order-book absorption and imbalance

Proposed mechanism: identify a price level where aggressive buying or selling repeatedly meets replenishing quoted liquidity. Trade in the direction of the side absorbing that pressure, looking for a short-term move away from the level.

This is genuinely different from GLM's trend-regime breakout continuation and Claude's EMA-stretch mean reversion.

Why I rejected it:
1. FxPro's depth is broker-quoted depth, not the central gold market's consolidated order book.
2. Apparent liquidity can be withdrawn, changed or replenished without a completed trade.
3. A depth imbalance alone does not establish genuine absorption.
4. I cannot currently substantiate a reliable XAUUSD trading edge from this particular broker-depth signal.
5. A bar-only fallback would need a separately validated signal. Inventing one simply to satisfy the baseline requirement would undermine the experiment.

The idea is technically testable, but I cannot honestly provide a defensible prior, expected trade count or all-in cost estimate without first measuring the demo feed and validating the signal.

### Effect on the other bots
| Bot | Decision |
| --- | --- |
| A GBPUSD candle-pressure impulse | Unchanged |
| B XAUUSD | No bot submitted |
| C NASDAQ opening-range expansion | Unchanged |

The addendum does not require changes to A or C. Their specifications remain as previously submitted. I have not added STREAM rules to them.

Final submission: two proposed bots, one deliberately unfilled slot. I would rather score zero for gold than introduce an unverified strategy into a contest intended to compare the quality of the research.
