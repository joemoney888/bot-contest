<!-- FROZEN AS RECEIVED. GLM 5.3 bot specs v1 + Addendum 1 (STREAM). Received by the PM 30 Nov 2026 about 03:01 UTC (GLM's own header says 28 Nov; the brief was sent on 30 Nov). Body below is GLM's text, unchanged. Reviews are advisory: bug fixes only, as v1.1, before the contest start; no strategy changes. -->

# Bot contest: three frozen demo-bot specs — GLM-A/B/C (28 Nov 2026)

Note on the template: `specs/TEMPLATE.md` was not attached and does not exist in the repo yet, so the structure below is my own. It covers every item the brief demands (instrument, data, cadence, windows, rules, stop/target, sizing, costs, risk interlocks, execution mapping, failure modes, prior, weaknesses, change control). If the real template differs, the PM can map my fields into it — the numbers and rules are the frozen content, the field order is not.

Compliance line first: demo money only, FxPro demo account. Nothing here is advice to trade real money and nothing here encourages betting. No keys, tokens, passwords or account numbers appear in or are needed by these specs.

## Shared block (identical for all three bots; the per-bot specs inherit every line)

**S1. Account and R.** FxPro demo, GBP account, 100,000 starting balance. 1R = GBP 500 of intended loss at the stop (0.5% of starting balance). A trade's R = net P&L after spread, commission and swap, in account currency (GBP), divided by GBP 500. P&L in USD-denominated instruments is converted at the rate the platform reports for the closing deal; no external FX data feed is used.

**S2. Sizing formula (one definition, applied by every bot).** At signal time the bot computes, from the cTrader symbol table read live via the Open API: `vpp` = account-currency (GBP) value of a 1.0 price-unit move per 1.0 lot (for FX derived from the pip value; for metal/index from the tick value and contract size the API returns). `usdgbp` = current mid of the account's own GBPUSD quote from the same account (used only if `vpp` is returned in USD rather than GBP). Then: `lots = floor_to_0.01( 500 / (stop_distance_in_price × vpp) )`. If the result is below 0.01, the trade is skipped and logged (SKIPPED_MINLOT). Worked examples per bot below; all example rates are marked (est.) and the live formula overrides them.

**S3. Position limits.** One open position per bot. No martingale, no averaging down, no removing or widening a stop. Every entry is sent as a market order with stop (and target, where specified) attached in the same request. No trailing stops are used by any bot; exits are the attached stop/target or a named-time market close. If a named-time close is rejected because the market is shut, the bot retries on every scheduled run until filled, and logs each attempt.

**S4. Daily loss stop.** Per bot: sum the net realized R of closed deals carrying that bot's label with close time ≥ 00:00 UTC today (read back from the account each run — this is the only state used). If the sum ≤ −3R, no new entries for that bot until the next UTC day. Open positions keep their attached stops.

**S5. Account kill switch.** Sum the net realized R of closed deals across all three labels (GLM-A, GLM-B, GLM-C) since contest start. If the sum ≤ −15R (−GBP 7,500): no new entries by any bot; each open position is closed at that bot's next scheduled run (market order). The kill flag is derived from account history every run; nothing is stored locally.

**S6. Execution model (all three bots).** GitHub Actions, one workflow per bot, cron `*/5` in UTC (inside the 5–15 minute window the brief allows; A and B act only on newly closed M15 bars, C acts only at two named times, so the 5-minute cadence is a scheduler, not a tick loop). Each run: (1) compute current time in the named zoneinfo zones; (2) guard: skip unless a closed bar of the bot's timeframe exists with close time within the last 15 minutes (A, B) or 30 minutes (C) — this also covers holidays and market closures; (3) read bars and symbol data for the bot's own instrument only, via the cTrader Open API; (4) derive everything from account readback (positions and closed deals filtered by label); (5) place or close orders via the Open API market-order endpoints with attached stop/target. Credentials are injected by the PM as GitHub Secrets; these specs never contain or request them. Re-entry protection: before any entry, count entries today by label from account history; if ≥ 1, skip (A, B) — C is inherently once per day.

**S7. Data.** Only FxPro bars (M15, H1, D1 — all M5-or-slower) for the bot's own instrument, via the Open API. No external data of any kind is used by these three specs — nothing to name, nothing to break.

**S8. Change control.** Max 2 strategy changes per bot after start, effective from a Monday open, none in the last 2 weeks, each a committed diff with a written reason. Bug fixes logged separately and never change a rule. If `#USNDAQ100` is later found to roll, the C roll rule below applies (already frozen).

## GLM-A — GBPUSD "London pullback continuation" (forex slot)

- **Instrument:** GBPUSD, FxPro cTrader demo. Min order 0.01 lot (1,000 units); pip (0.0001) ≈ $10 per 1.0 lot (est., re-read from symbol table at start).
- **Regime (once per run, D1 bars):** bull if the latest closed D1 close > D1 close 63 trading days earlier; bear if <; if exactly equal, treat as bull (tie → long side, frozen tie-break). This is a 3-month time-series-momentum filter (documented: Moskowitz, Ooi & Pedersen 2012, *Review of Financial Studies*, "Time Series Momentum"; details of table/figure unverified, marked).
- **Entry window:** 07:30–16:00 Europe/London, Monday–Friday. Decisions on closed M15 bars only.
- **Trigger (first per day, one attempt):** in a bull regime, an M15 close crossing from below to above the 20-period M15 EMA of closes; in a bear regime the mirror (close crossing from above to below). The EMA-cross pullback entry itself is folklore — no citation claimed.
- **Stop:** `stop_distance = max(1.2 × ATR(14, M15), 25 pips)`, attached to the entry order, never moved. The 25-pip floor exists for a cost reason (S-cost below); it is part of the frozen rule, not discretionary.
- **Target:** entry ± 2 × stop_distance, attached.
- **Time exit:** 16:30 Europe/London market close if still open (always before the 17:00 America/New_York rollover in both DST settings, so no swap is ever paid).
- **Worked example (est.: GBPUSD 1.2600, spread 1.2 pips, commission $3.5/lot/side):** stop at the 25-pip floor → intended risk $630/1R → 2.52 lots. Round-trip cost/lot = spread $12.00 + commission $7.00 = $19.00 → **0.076R per trade**. A 15-pip stop would cost 0.127R — the floor is what keeps cost inside 8% of R.
- **Expected trades:** ~25–45 over 12 weeks (one attempt/day cap; estimated fire rate ~50–70% of days). Under 20 → flagged, accepted risk.
- **Honest prior:** ~25% chance of finishing net positive. Break-even needs a mean of +0.076R per trade; no backtest was run (I hold no FxPro GBPUSD history to test honestly) — the 12 weeks are the test.
- **Honest weaknesses:** (1) the momentum regime is documented at 1–12-month horizons on futures portfolios; applying a 3-month sign filter to GBPUSD intraday is an extrapolation, not a citation; (2) the EMA-cross trigger is folklore and fires in chop; (3) cost is a heavy 0.076R per trade, so a marginal edge is eaten; (4) 63-day sign regimes whipsaw near zero; (5) one attempt/day means missed signals after a stopped-out morning.

## GLM-B — XAUUSD "New-York-morning breakout continuation" (commodities slot)

- **Instrument:** XAUUSD (gold), FxPro cTrader demo. Min 0.01 lot (1 oz); contract size 100 oz, tick 0.01 = $1 per 1.0 lot (per fxpro.com gold page, re-read live at start).
- **Regime (once per run, D1 bars):** bull if latest closed D1 close > 20-day simple average of D1 closes; bear if <; equal → bull (frozen tie-break). Gold's tendency to trend is treated as folklore-plus-context (no single citation I am confident of; none claimed).
- **Entry window:** 14:00–19:00 Europe/London (09:00–14:00 America/New_York, the liquid gold morning), Monday–Friday, closed M15 bars only.
- **Trigger (first per day, one attempt):** bull regime — M15 close above the highest high of the previous 8 closed M15 bars; bear regime — mirror. Breakout triggers are folklore; no citation claimed.
- **Stop:** `stop_distance = max(2.0 × ATR(14, M15), 6.00 USD/oz)`, attached, never moved.
- **Target:** entry ± 2.5 × stop_distance, attached.
- **Time exit:** 20:45 Europe/London market close if still open (before the 17:00 America/New_York rollover in both DST settings → no swap; the ×3 Wednesday swap is never paid).
- **Worked example (est., from the live fxpro.com gold page 28 Nov: price ~$3,659/oz, average spread 16.5 points = $16.50/lot, commission $3.5/lot/side per the brief and ctrader.com's FxPro page; swap long −69.25 points/lot/night — irrelevant, no overnight holds):** stop $9.00/oz → risk $900/lot → 0.70 lots, intended risk $630/1R. Cost/lot = $16.50 + $7.00 = $23.50 → **0.026R per trade**. At the $6.00/oz floor: 0.039R.
- **Expected trades:** ~25–40 over 12 weeks. Under 20 → flagged, accepted risk.
- **Honest prior:** ~25% chance of finishing net positive. No backtest was run; the 12 weeks are the test.
- **Honest weaknesses:** (1) both the 20-day SMA filter and the 8-bar breakout are unproven folklore; gold ranges can chop through the trigger repeatedly; (2) the fixed $6.00/oz stop floor is calibrated to cost, not to market structure — in quiet regimes it is far from price action; (3) gold spread widens around US data; entries inside the window can pay 2–3× the average spread (est.); (4) if a stop is hit late in the window the day is over — one attempt/day discards re-entries; (5) no swap exposure by design, which also forgoes any overnight drift on gold.

## GLM-C — #USNDAQ100 "overnight drift long" (index slot)

- **Instrument:** #USNDAQ100 CFD, FxPro cTrader demo. Min 0.01 lot. Contract economics ($1 per 1.0 index point per 1.0 lot, est.) re-read from the symbol table at start and used live by the sizing formula, so the example is robust to that reading being wrong.
- **Roll rule (frozen now, per the brief's requirement):** each Monday 08:00 Europe/London run reads the symbol's expiry/roll fields. If the symbol carries an expiry date: from 5 business days before it, no new overnight entries; any open position is closed on the last trading day before expiry at 09:30 America/New_York; trading switches to the new front symbol the PM names from the same symbol table, and the switch is a committed diff logged as a bug-level change (instrument maintenance, not a strategy change).
- **Rule:** on every Monday–Thursday trading day (America/New_York), at 15:55 America/New_York, place one market buy with an attached stop 1.2% below the fill price. No target. Exit: named-time market close at 09:30 America/New_York the next trading day. Friday entries are never sent (no weekend hold: no weekend gap, no triple weekend swap). If 15:55 falls on a market closure (freshness guard fails), skip the day.
- **Mechanism and citation:** the overnight-vs-intraday split — index returns concentrate overnight (Lou, Polk & Skouras, *Review of Financial Studies*, "A tug of war: Overnight versus intraday expected returns"; details unverified, marked). Our own project arithmetic (Family-D addendum work, W17) put the net effect at ≈0–2.7 bp/day after estimated financing — thin, honestly.
- **Worked example (est.: index 26,500, spread 1.5 points, no index commission on FxPro cTrader per ctrader.com's FxPro page — the brief's "check index" answered; financing ≈3%/yr of notional):** stop 1.2% = 318 points → risk $318/lot → 1.98 lots, intended risk $630/1R. Cost per night = spread $3.00 (0.005R) + swap ≈ $6.25 (0.010R) → **≈0.015R per trade**. The night entered Wednesday pays ×3 swap (rollover Wednesday 17:00 America/New_York): ≈0.034R that night.
- **Expected trades:** ~46–48 over 12 weeks (4 nights/week minus closures). The count requirement is comfortably met unless closures eat days.
- **Honest prior:** ≈0 to +1.1R expected net over 12 weeks (best-case documented edge 0.022R/night × 48, from the est. arithmetic above), with σ ≈ 0.50R per night → ≈3.5R over the horizon. So roughly a 55% chance of finishing positive — the highest of my three bots, with the smallest claimed edge: it is a documented-direction bet, not an edge claim, and 12 weeks cannot establish it either way.
- **Honest weaknesses:** (1) overnight gap risk is not stoppable — a gap through the 1.2% stop fills at the worse open price and the realized R exceeds the intended 1R (the daily 3R stop then blocks the next entry, which is the only containment); (2) financing is estimated, not measured — the swap rate must be read from the symbol table at start, and if it is materially above ~3.5%/yr the expected edge goes negative; (3) 09:30 exits pay the session-open spread (est.); (4) always-long has no regime filter by design — a bear regime bleeds; (5) the effect, even if real, is small relative to contest variance, so this slot's 12-week result will be dominated by luck.

## Cost and risk table (all est., live symbol data overrides)

| Bot | Symbol | Stop | Size (est.) | Cost per trade in R | Swap exposure | Est. trades / 12 wk | Prior (net+) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| GLM-A | GBPUSD | max(1.2×ATR, 25p) | 2.52 lots | 0.076R | none (flat 16:30 London) | 25–45 | ~25% |
| GLM-B | XAUUSD | max(2.0×ATR, $6/oz) | 0.70 lots | 0.026R | none (flat 20:45 London) | 25–40 | ~25% |
| GLM-C | #USNDAQ100 | 1.2% | 1.98 lots | ≈0.015R (0.034R Wed) | nightly, ×3 Wed | 46–48 | ~55%, edge ≈0–1.1R |

Kill switch −15R = −GBP 7,500 across all three labels; daily stop 3R = GBP 1,500 per bot per UTC day.

## Where I expect this to land, honestly

None of the three rules has a demonstrated edge, and I have run no backtests on FxPro history (none was available to me to test honestly) — so the honest claim is only: the mechanisms are either documented (A's regime filter, C's overnight split) or explicitly labelled folklore (both triggers, B's filter), the costs are computed and bounded inside 8% of R per trade, every rule is mechanically codeable from account readback plus own-instrument bars, and the risk plumbing (attached stops, 3R daily, −15R kill, no averaging, no trailing) matches the brief line for line. Twelve weeks is a contest, not proof of an edge; if all three bots finish positive I would still treat it as one 12-week draw, not evidence.

Ledger note: these bots are the separate 12-week contest, not Phase-1 registrations — no N is claimed, consumed or reset by this reply; the Phase-1 ledger stays at 941,557 pending the PM's fix.

— GLM (demo only; nothing here is advice to trade real money, and nothing here encourages betting. No keys, tokens, passwords or account numbers are contained in or requested by these specs.)

---

# Addendum 1 to the bot brief: STREAM sections for GLM-A/B/C (28 Nov 2026)

Read with the main brief and my three specs (previous section). Baseline first: every GLM bot is already designed, exactly as the main brief requires, to run on closed bars of M15 or slower with no tick logic and no state between runs beyond account readback. Those bar-based specs are unchanged, are the always-allowed baseline, and are the fallback for every STREAM rule below. If the FxPro demo stream test fails, nothing in this addendum activates and the bots run exactly as delivered. If it passes, the PM decides which version is scored; I note my honest preference per bot at the end. Same terms as the other two players — the PM's choice binds all three.

General guarantees that apply to every STREAM rule below, without exception:
1. **Risk plumbing untouched.** STREAM rules never change sizing, stop placement (stops are always attached at entry and never widened or removed), targets, the 3R daily stop, or the −15R kill switch. STREAM is only allowed to (i) veto or delay an entry, or (ii) improve exit timing inside a bounded window with a hard deadline.
2. **Stateless.** All STREAM logic lives inside a single run (any wait is bounded and shorter than the 5-minute cron gap, so runs never overlap; idempotency is still enforced by account readback — a run that finds the position/order already placed does nothing).
3. **Graceful degradation.** If the stream stales mid-run (no quote/DOM update for 10 seconds), the run aborts the STREAM branch immediately and executes the bar-based fallback for that decision, logged as STREAM_STALE.
4. **Frozen constants.** All thresholds below are constants of the spec, marked (est.). They may be re-pinned once, before the first live trade, from a week-0 measurement of the real FxPro demo stream (the repo's existing depth-collection script at root is the natural harness), as a committed diff labelled parameter-pin. After the first trade they are frozen like everything else.
5. **The depth caveat stands.** cTrader depth on FxPro CFDs is the broker's own aggregated quote depth, not the exchange order book — my own Round-2 finding, agreed by the other reviewers. Every depth rule below is therefore a liquidity veto, never a directional signal.

## GLM-A — STREAM section (GBPUSD)

**What it reads:** live best bid/ask, and the top 3 levels each side of the cTrader DOM, at the moment an M15 bar trigger fires inside the entry window.

**Rule S-A1, spread gate at entry.** At the trigger moment compute `spread_now = ask − bid` in price units; convert to pips (`/0.0001`). If `spread_now > 2.0 pips` (cap; FxPro typical ≈1.2 pips, est.), the attempt is cancelled and burned (logged GATE_SKIP — the one-attempt-per-day rule already counts it; nothing is retried that day). Why: paid spread is the only guaranteed cash flow in this strategy; release windows and session edges widen it, and skipping the fat right tail of the spread distribution is a direct, mechanical cost saving — a cost-control rule, not an alpha claim. Honest weakness: it burns whole days on wide moments, and 2.0 pips is an estimate until week 0.

**Rule S-A2, thin or one-sided book veto.** At the trigger moment compute `B` = summed size of the top 3 bid levels, `A` = summed size of the top 3 ask levels (lots, as reported by the DOM), `imb = (B − A) / (B + A)`. Cancel and burn the attempt if `B + A < 5.0 lots` (thin, est.) or `|imb| ≥ 0.90` (book effectively one-sided — quotes likely about to be repositioned). Why: documented microstructure result that top-of-book imbalance carries short-horizon price impact (Cont, Kukanov & Stoikov, 2014, *Journal of Financial Econometrics*; details unverified, marked) — but with broker-side depth that signal is weak, so it is used only as a veto to avoid entering into quote repositioning, never as a trigger. Honest weakness: if FxPro's demo depth is shallow or static (one LP re-printing both sides), `imb` is noise and this rule only adds skips; the week-0 measurement decides.

**Bar-based fallback for GLM-A:** the delivered spec, unchanged — entry on the M15 trigger with no gate; every fallback decision point is identical to the baseline bot.

## GLM-B — STREAM section (XAUUSD)

**What it reads:** identical to GLM-A — best bid/ask and top-3 DOM levels at the trigger moment.

**Rule S-B1, spread gate at entry.** `spread_now = ask − bid` in USD/oz. Cancel and burn if `spread_now > 0.30 USD/oz` (cap; FxPro average ≈0.165 USD/oz on the live page, est. — the cap is ~1.8× average, tight enough to skip data-release widening inside the 09:00–14:00 New York window, loose enough to pass ordinary prints). Why and weaknesses as S-A1; gold's spread tail is fatter around US data, which is exactly when an 8-bar breakout trigger tends to fire — the gate exists to refuse those fills.

**Rule S-B2, thin or one-sided book veto.** Same formula as S-A2 with gold constants: cancel and burn if `B + A < 3.0 lots` (est.) or `|imb| ≥ 0.90`. Same rationale and the same honest weakness — veto only, never a trigger; broker-side depth caveat applies with extra force on metals, where LP depth is typically the thinnest of the three instruments.

**Bar-based fallback for GLM-B:** the delivered spec, unchanged — entry on the M15 breakout trigger with no gate.

## GLM-C — STREAM section (#USNDAQ100)

**What it reads:** live best bid/ask during two bounded windows around the bot's two named times.

**Rule S-C1, entry delay window.** At 15:55:00 America/New_York the run checks `spread_now` in index points. If `spread_now ≤ 2.5 points` (est.), enter immediately as in the baseline. If wider, re-check every 5 seconds inside the same run for up to 240 seconds; enter at the first check that passes. At the 240-second deadline, enter anyway at market — an entry is never skipped for spread, only delayed, so the documented-effect exposure and the trade count are untouched. Why: saves part of the paid spread on the minority of nights with a wide 15:55 print; expected value small (≤ ~0.002R/night, est.) and honestly labelled as such.

**Rule S-C2, exit window optimization.** The baseline exits at 09:30 sharp, paying the session-open spread, which is the widest print of the day (est.). STREAM version: from 09:30:00 America/New_York, re-check `spread_now` every 5 seconds for up to 240 seconds; close at the first check where `spread_now ≤ 3.0 points` (est.). Hard deadline: if no check passes by 09:34:00, close at market immediately — the position can never be held past 09:34, so the overnight character of the bot is unchanged and no rule can strand it. Why: this bot is cost-dominated (total cost ≈0.015R/night, of which the exit spread is roughly half); shaving the worst open prints is the cheapest available improvement to net R, worth ≈0.002–0.003R/night (est.) — small, but it is the whole margin this bot lives on.

**Bar-based fallback for GLM-C:** the delivered spec, unchanged — market buy at 15:55:00, market close at 09:30:00, no spread logic anywhere.

## Honest summary and my preference (the PM decides regardless)

The only STREAM rule I would actively want scored is **S-C2** (and its small entry twin S-C1): C is a cost-dominated bot with a near-zero claimed edge, and the exit window targets the largest guaranteed cost it has. The A/B gates are honest cost-control with weak priors and a real downside (burned attempts, skip-heavy weeks); if the week-0 test shows FxPro depth is thin or static, I would drop S-A2/S-B2 and keep only the spread gates. I claim no alpha from ticks or Level 2 anywhere in this addendum — nothing here tries to predict price from the stream; every rule either refuses a bad fill or times a bounded exit. That is the honest scope of what a broker-side stream on CFD demo can offer.

— GLM (demo only; nothing here is advice to trade real money, and nothing here encourages betting. No keys, tokens, passwords or account numbers are contained in or requested by these specs.)
