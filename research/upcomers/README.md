# Ami x Upcomers (side project, research only)

Issue: https://github.com/joemoney888/bot-contest/issues/1
Goal: find instruments, rules and risk settings that could stay inside the published Upcomers instant CFD rules, proven only by frozen forward paper trades.
Boundary: no purchases, no prop-firm account, no credentials, no orders. BF, BFG, the contest bots and Ami's general research loop are not touched. Everything lives under `research/upcomers/` with its own candidate IDs, logs and leaderboard.

## Status (2026-12-02): milestone 1 only
| Item | State |
|--|--|
| Project brief (issue #1) | Done, open, no comments |
| Rules matrix Oracle / Vanguard / Apex 3% / Apex 4% | Done, see `RULES_MATRIX.md` and `rules/2026-12-02.json` |
| Architecture audit and smallest isolated integration | Done, below |
| EA / drawdown-basis questions | **Answered by Upcomers support in writing, 2 Dec** (rules/2026-12-02b.json) |
| cTrader symbol and cost verification | Still open: no free trial; MT5 read-only account shows specs, cTrader names must be read from a real account |
| Isolated side-project code, workflow | Not started (due 4-5 Dec) |
| Frozen candidates / forward trades / leaderboard | None: 0 / 0 / none |
| Evidence for any conclusion | **NO. NOT ENOUGH EVIDENCE** |

## Timetable (decision dates are not deadlines to force a result)
| Milestone | Date |
|--|--|
| Audit Ami architecture and Upcomers rules | 2 Dec (this commit) |
| Research design and instrument shortlist | 3 Dec |
| Implement isolated side-project | 4-5 Dec |
| Start frozen forward candidates | 6 Dec |
| Progress reports | 13 Dec, 20 Dec |
| First formal decision | 3 Jan 2027 |
Forward testing continues past these dates if the sample is too small. No winner is picked to meet a date.

## Architecture audit: smallest isolated integration
Reuse as libraries (read only): `research/collect.py` bars and symbol snapshots, `backtest.simulate`, `templates.py`, `swing.py`, `profile.py`.
New and separate: `research/upcomers/` state file, candidate registry, equity/rule simulator, forward trade log, `leaderboard.md`, and its own workflow with its own concurrency group and commit paths (not `research-loop`).
Gaps found:
1. Ami has hourly bars only. Daily and overall limits need intraday equity including floating P&L, so the simulator needs M5 (or M15) bars. Collection for the shortlisted instruments must be added.
2. Ami's cost model is spread x1.5 and ignores swap and commission. Needs per-instrument commission and financing once Upcomers values are known.
3. Ami fills ambiguous bars stop-first. Keep that, and mark any M5 ambiguity in the audit log.
4. The simulator must model: daily limit from the 00:00 UTC reference, trailing equity floor (lock at initial balance where stated), per-trade loss cap, 2-minute minimum hold, 200 trades/day, no hedging, qualifying days, best-day rule, and a safety buffer (a candidate touching 80% of any limit is not compatible).
5. Risk per trade must sit well under the single-trade cap (1.5% Apex, 2% Oracle/Vanguard); `rules.safe_risk_pct` uses half the cap.

## Blockers and missing data
1. **cTrader symbols and conditions are still unverified.** Support: no free trial, but a public read-only MT5 account shows instruments, live spreads, swaps, contract specs, tick sizes and leverage (login is in the support email). cTrader names are not guaranteed to match, so a bot must read names from the account.
   (Original note:) The only index symbol names found (NACUSD.c, SPCUSD.c, DJCUSD.c) come from an MT5/TradeLocker list quoted in a secondary summary; I could not open that article. Contract size, tick value, spreads, commission, swap, hours and minimum stop distances need checking in the Upcomers cTrader platform or from Upcomers support. Until then Ami's FxPro feed is only a proxy and every result must say so.
2. RESOLVED. **Daily drawdown basis for Oracle and Vanguard** is not stated (balance vs equity), and Oracle does not say whether its trailing floor locks at the initial balance. Both are UNKNOWN, tested under the stricter reading.
3. RESOLVED: support confirmed in writing that cBots may place, modify and close trades. **Automation wording conflict.** The prohibited-strategies article says EAs and bots are allowed, but a search snippet of the same article also carries the sentence "all trades must be placed by you directly". Needs a human decision (ask Upcomers support) before any automated claim.
4. Articles are undated ("Updated this week"), so each forward test must record the rule version it started under.
5. Not audited: Supernova, Hypernova, Ultranova instant programmes and the challenge programmes.
6. Prices, profit-split costs and payout fees are out of scope for pass criteria but unknown.

## Outcome labels (used exactly)
RESEARCH CANDIDATE, FORWARD RULE-COMPATIBLE SO FAR, FORWARD SIMULATED PASS, FAILED, NO EVIDENCE / NOT TESTABLE. Retrospective replays are exploratory and are never labelled a pass.

## New rule from support (2 Dec)
Every trade must stay open at least 2 minutes, including trades closed by stop loss or take profit. The simulator must flag any simulated trade shorter than 120 seconds as a breach, and Oracle forbids news straddling.

## Update 2 Dec (evening): public MT5 export checked
Exported and stored in `evidence/`. It does not match the instruments Upcomers describes (no .c symbols, stale quotes on 7 of 141 symbols), so it cannot be used for spreads or costs. Blocker 1 stays open; ask support where the real symbol list is.
