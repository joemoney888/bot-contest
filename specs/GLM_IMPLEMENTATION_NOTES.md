# GLM bots: implementation notes (from specs/GLM_BOT_SPECS_A_B_C_v1.1.md)

Items where the spec was silent or ambiguous and the code made a CHOICE. GLM/PM to confirm; bug-fix-level only, no strategy change.

1. EMA20 crossing uses <= / >= against the prior bar (a bar that touches the EMA counts as the prior side).
2. The entry window (07:30-16:00 London for A, 14:00-19:00 for B) is applied to the trigger bar's CLOSE time.
3. A/B need at least 200 closed M15 bars and 65 closed D1 bars, otherwise no signal.
4. max_per_day = 1 per bot per day (London day for A/B, NY day for C). This closes a loophole: after a quick stop-out, stateless re-evaluation would see the same "first qualifying bar" and re-enter. PM to confirm this matches GLM's intent.
5. Depth vetoes (S-A2 / S-B2) are NOT implemented yet; depth units are not pinned. Spread gates (A 2.0 pips, B $0.30) and C entry/exit spread waits (cap 2.5 / 3.0 pts, 5 s interval, 240 s max, never skipped on spread) are implemented.
6. GLM-C exit: next NYSE trading day 09:30 NY, using bots/us_calendar.py (holiday and early-close list needs a PM check).
7. GLM-C has no price-drift guard (market-on-close style entry); other bots keep 0.25 x stop.
