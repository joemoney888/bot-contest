# ChatGPT bots: implementation notes (from specs/CHATGPT_REVIEW_AND_BOT_SPECS.md)

Slot B: no bot (ChatGPT declined twice). Bots A and C are coded. CHOICE items for ChatGPT to confirm as bug-level clarifications (no strategy change):

A (GBPUSD, M15)
1. "Close four bars earlier" = bars[t-4]. The efficiency formula uses O[t-3] as written. The two are not forced to agree in sign; the code follows the text literally and does not add a sign-consistency check.
2. "Three of four bodies point in that direction" and "each of those three at least 20% of range" are read together: at least three bars must point in the direction AND have body >= 20% of high-low.
3. The 07:30-11:30 window applies to the trigger bar's CLOSE time (inclusive both ends). The first-qualifying scan covers every earlier bar whose close time is in today's window, in either direction.
4. Needs >= 200 closed bars. Time exit 12:00 London. Drift guard 0.25 x stop. Max entry lateness = freshness = 15 minutes.

C (#USNDAQ100, M5)
1. Window 09:50-11:30 NY applies to the trigger bar's close time. Opening range = bars opening 09:30, 09:35, 09:40 (all three required).
2. ATR(14) is evaluated at the trigger bar, including it. "Qualifying close" = beyond the boundary by 0.05 ATR AND in the outer 25% of the bar's range; the first such bar (either side) is the day's only trigger.
3. Stop = 0.75 x range width; skipped if outside 0.5-2.0 x ATR. Drift guard 0.10 x ATR (via the new drift_max field). Max lateness 10 minutes. Exit 15:45 NY.
4. No-entry dates are ChatGPT's frozen table (24 Dec, 25 Dec, 1 Jan, 18 Jan, 15 Feb); NYSE check still open. Size cap 25 lots: a trade needing more is logged SIZE_CAP and skipped.
