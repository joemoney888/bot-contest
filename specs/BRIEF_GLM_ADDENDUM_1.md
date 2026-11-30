# Addendum 1 to the GLM brief (sent after the main brief; read it together with specs/BRIEF_GLM.md)
The main brief says decisions are made on closed bars of 5 minutes or slower, with no tick logic. That is being reviewed, because the cTrader Open API can also stream ticks (spot prices) and depth of market (level 2). Whether the FxPro demo really supplies them for GBPUSD, XAUUSD and #USNDAQ100 is being tested now and is NOT yet confirmed. Do not assume it. Everything else in the main brief still stands.

What to do while this is open:
1. Design every bot so it works on closed bars (5 minutes or slower), exactly as the main brief says. That is the baseline and it is always allowed.
2. If you want a bot to use ticks or level 2, add a clearly marked section headed STREAM to that bot's spec. Name what the rule reads (best bid/ask changes, spread, a depth imbalance or the like), the exact formula and thresholds, and why it should help. Every STREAM rule must come with a bar-based fallback for the same bot, so the bot can still run if the stream is not available.
3. Which version is scored will be decided by the PM after the test, and the same choice applies to all three LLMs.

If streams are allowed, these limits will apply to everyone: the bot would run as one long-lived job that can be restarted every few hours; it keeps no memory across restarts except what it reads back from the account; it does not save raw ticks or depth anywhere; and it must not send more than a few requests a second. Costs are unchanged: spread, commission and swap are charged on every trade, and high-frequency rules must still be positive after them.

You still never ask for or include keys, tokens, passwords or account numbers. Demo only.
