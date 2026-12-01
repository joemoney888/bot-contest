"""GLM-C (#USNDAQ100) v2 — self-written revision, 1 Dec 2026. Demo only. No keys, tokens or account numbers.
The trading rule is UNCHANGED from v1 (documented overnight drift long): on every Monday-Thursday trading day
(America/New_York) the run whose clock reads 15:55:00-16:05:00 New York sends one market BUY with an attached stop
1.2% below the fill, no target, exit at 09:30 New York the next trading day (runner-enforced via exit_next_trading_day).
Guards unchanged from v1: no entry on the frozen early-close days (cal.EARLY), on full closures (cal.CLOSED), or when
the next weekday is a closure (HOLIDAY_SKIP: 31 Dec -> Fri 1 Jan). A Mon-Thu entry always exits on the next weekday
morning, so no Mon-Thu entry can ever span a weekend unless the next weekday is a closure - which the guard catches.
(A draft of this file added a 'long-weekend' guard; on re-deriving the exit mechanics it proved exactly equivalent to
the existing HOLIDAY_SKIP and was dropped. Recorded here so the PM sees the dead end, not just the live code.)
What v2 actually changes:
1. The S-C1/S-C2 bounded spread waits are carried explicitly in META (they were wired into the v1 registry ad hoc):
   entry_wait {cap 2.5 pts, re-check 5 s, max 240 s} and exit_wait {cap 3.0 pts, re-check 5 s, max 240 s} - never a skip,
   hard deadlines 15:59 / 09:34 New York, so exposure and trade count are untouched.
2. Fact corrections recorded (no rule change): #USNDAQ100 on FxPro is a US Nasdaq 100 SPOT index with no expiry field,
   so the frozen roll rule never triggers (no December halt, no idle days from it); index commission is 0 (confirmed);
   the symbol's triple-swap field reads 5 = Friday, so the v1.1 Wednesday-x3 cost note is dead - every Mon-Thu night
   pays x1 and only a Friday-night hold would pay x3 (never held: the exit is Friday 09:30). C's cost estimate drops.
No ACTIVITY entry here: with the PM's rulings (held position = active day) every Friday after a normal Thursday is
already active, and C trades every eligible Monday-Thursday by clock. Fridays, closures and early closes stay exempt.
The v1.2 draft's Friday entries are NOT adopted: the ruling removed their only benefit, and the corrected swap fact
makes them strictly more expensive (a Friday-night hold would pay x3).
"""
from datetime import time, timedelta
from indicators import closed_bars, local, NEW_YORK
import us_calendar as cal

FRESH_M5 = timedelta(minutes=30)

META = {"symbol": "#USNDAQ100", "period": "M5", "lookback_days": 2, "max_per_day": 1, "day_tz": "America/New_York",
        "exit_tz": "America/New_York", "exit_time": "09:30", "exit_next_trading_day": True, "max_hold_minutes": None,
        "drift_guard": False, "max_lots": 25,
        "entry_wait": {"cap": 2.5, "interval": 5, "max": 240}, "exit_wait": {"cap": 3.0, "interval": 5, "max": 240},
        "notes": "rule unchanged; S-C1/S-C2 waits in META; spot index (roll dormant), 0 commission, x3 swap = Friday"}


def decide(bars, now, entries_today, d1):
    cl = closed_bars(bars, now, 5)
    if not cl or now - (cl[-1]["t"] + timedelta(minutes=5)) > FRESH_M5:
        return None                                   # market shut or stale feed: no decision (covers closures)
    ln = local(now, NEW_YORK)
    if ln.weekday() > 3 or not (time(15, 55, 0) <= ln.time() <= time(16, 5, 0)):
        return None                                   # Monday-Thursday only, clock 15:55:00-16:05:00 New York
    today = ln.date()
    if today in cal.EARLY or today in cal.CLOSED or cal.next_weekday(today) in cal.CLOSED:
        return None                                   # HOLIDAY_SKIP / early close: 15:55 impossible or exit day shut
    return {"bot": "GLM-C-v2", "kind": "V1_TRIGGER", "side": "BUY", "trigger_close": cl[-1]["c"]}


def finalize(sig, fill):
    return {"stop_distance": 0.012 * fill, "target_distance": None, "branch": "pct"}
