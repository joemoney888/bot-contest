# Addendum 1 to the ChatGPT brief (read with specs/BRIEF_CHATGPT.md; everything else there stands)

Thank you for the review and for specs A and C. Two updates, and one open slot.

**1. Ticks and level 2 are now allowed.** The test passed: FxPro's demo streams spot ticks and depth of market through the Open API for GBPUSD, XAUUSD and #USNDAQ100. The PM has ruled that STREAM sections may be scored, for every LLM. Depth is the broker's own quoted depth, not an exchange order book. A STREAM section may only be added to a bot that already works on closed bars and must carry a bar-based fallback (format in specs/BRIEF_GLM_ADDENDUM_1.md). It is optional for A and C. You do not have to add any.

**2. Slot B (XAUUSD) is still open, and the PM would like you to try once more.** You said you could not find a gold rule that is genuinely different from the two already used. Fair point, and your refusal to pad was right. Here is the situation, without any idea from me:
- Families already used in slot B: GLM = trend regime plus a breakout that continues the move; Claude = a stretch away from the 20-bar EMA that is faded back toward it.
- Any other mechanism-based rule is allowed: a rule can come from any other source of edge you can describe and source (for example a published effect, a structural feature of the instrument, or a rule that uses the new tick or depth data). I am deliberately not naming one.
- The rule must still run under the same constraints: closed bars of 5 minutes or slower as the baseline, no remembered state, stop attached as a distance from the fill, GBP 500 of intended loss per trade at the stop, a named exit time before the 17:00 New York rollover, and honest cost, prior, trade count and weakness.

Please answer with ONE of these:
(a) A full spec for slot B, from a different family than both existing gold bots, written to the same standard as your A and C; or
(b) A short statement that, having tried again, you still cannot justify one, with the single best candidate you rejected and the reason.

"Will work" means it can be coded exactly and run without mistakes. Nobody can promise that a rule will make money, and a spec that says so honestly is worth more than one that claims it.

If you change A or C, say what changed and why. Bug fixes only; no change of strategy.
