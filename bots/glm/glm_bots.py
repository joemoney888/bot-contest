"""GLM's three bots, coded by Claude from specs/GLM_BOT_SPECS_A_B_C_v1.1.md (frozen as received). Pure decision functions, no I/O.
Where the spec left a detail open the choice is marked CHOICE and listed in specs/GLM_IMPLEMENTATION_NOTES.md for the PM and GLM to confirm."""
import sys, os
from datetime import time, timedelta
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "runner")); sys.path.insert(0, os.path.join(HERE, ".."))
from indicators import closed_bars, ema, atr_wilder, local, LONDON, NEW_YORK
import us_calendar as cal

PIP = 0.0001
FRESH = timedelta(minutes=15)


def _close(b, minutes): return b["t"] + timedelta(minutes=minutes)


def _day_window_bars(bars, tz, start, end, minutes=15):
    """Today's closed bars whose CLOSE time (local) lies in [start, end] (CHOICE: the entry window applies to the trigger bar's close)."""
    day = local(bars[-1]["t"], tz).date()
    return [b for b in bars if local(b["t"], tz).date() == day and start <= local(_close(b, minutes), tz).time() <= end]


# ---------------------------------------------------------------- GLM-A: GBPUSD London pullback continuation
def decide_a(m15, now, d1):
    bars = closed_bars(m15, now, 15)
    days = closed_bars(d1 or [], now, 1440)
    if len(bars) < 200 or len(days) < 65 or now - _close(bars[-1], 15) > FRESH:
        return None
    if local(bars[-1]["t"], LONDON).weekday() > 4:
        return None
    bull = days[-1]["c"] >= days[-64]["c"]                                # tie -> bull (frozen)
    e = ema([b["c"] for b in bars], 20)
    idx = {b["t"]: i for i, b in enumerate(bars)}
    for b in _day_window_bars(bars, LONDON, time(7, 30), time(16, 0)):
        i = idx[b["t"]]
        if i == 0:
            continue
        up = bars[i - 1]["c"] <= e[i - 1] and b["c"] > e[i]               # CHOICE: "from below to above" uses <= on the previous bar
        dn = bars[i - 1]["c"] >= e[i - 1] and b["c"] < e[i]
        if (bull and up) or (not bull and dn):
            if b is not bars[-1]:
                return None                                               # the first qualifying bar of the day is an earlier one
            a = atr_wilder(bars, 14)[-1]
            if a is None:
                return None
            return {"bot": "GLM-A-v1", "symbol": "GBPUSD", "side": "BUY" if bull else "SELL", "trigger_close": b["c"], "atr": a}
    return None


def finalize_a(sig, fill):
    atr_stop, floor = 1.2 * sig["atr"], 25 * PIP
    stop = max(atr_stop, floor)
    return {"stop_distance": stop, "target_distance": 2 * stop, "branch": "atr" if atr_stop >= floor else "floor"}


# ---------------------------------------------------------------- GLM-B: XAUUSD New York morning breakout continuation
def decide_b(m15, now, d1):
    bars = closed_bars(m15, now, 15)
    days = closed_bars(d1 or [], now, 1440)
    if len(bars) < 200 or len(days) < 20 or now - _close(bars[-1], 15) > FRESH:
        return None
    if local(bars[-1]["t"], LONDON).weekday() > 4:
        return None
    sma = sum(b["c"] for b in days[-20:]) / 20.0                           # latest closed D1 bar included (pinned in v1.1)
    bull = days[-1]["c"] >= sma                                            # equal -> bull (frozen)
    idx = {b["t"]: i for i, b in enumerate(bars)}
    for b in _day_window_bars(bars, LONDON, time(14, 0), time(19, 0)):
        i = idx[b["t"]]
        if i < 8:
            continue
        prev = bars[i - 8:i]
        hit = b["c"] > max(x["h"] for x in prev) if bull else b["c"] < min(x["l"] for x in prev)
        if hit:
            if b is not bars[-1]:
                return None
            a = atr_wilder(bars, 14)[-1]
            if a is None:
                return None
            return {"bot": "GLM-B-v1", "symbol": "XAUUSD", "side": "BUY" if bull else "SELL", "trigger_close": b["c"], "atr": a}
    return None


def finalize_b(sig, fill):
    atr_stop, floor = 2.0 * sig["atr"], 6.0
    stop = max(atr_stop, floor)
    return {"stop_distance": stop, "target_distance": 2.5 * stop, "branch": "atr" if atr_stop >= floor else "floor"}


# ---------------------------------------------------------------- GLM-C: #USNDAQ100 overnight drift long
def decide_c(m5, now):
    """Entry only while the run's clock reads 15:55:00 to 16:05:00 New York, Monday to Thursday, with the holiday guard and a fresh bar."""
    bars = closed_bars(m5, now, 5)
    if not bars or now - _close(bars[-1], 5) > timedelta(minutes=30):
        return None
    ln = now.astimezone(NEW_YORK)
    if ln.weekday() > 3 or not (time(15, 55, 0) <= ln.time() <= time(16, 5, 0)):
        return None
    today = ln.date()
    if today in cal.EARLY or today in cal.CLOSED or cal.next_weekday(today) in cal.CLOSED:
        return None                                                        # HOLIDAY_SKIP
    return {"bot": "GLM-C-v1", "symbol": "#USNDAQ100", "side": "BUY", "trigger_close": bars[-1]["c"]}


def finalize_c(sig, fill):
    return {"stop_distance": 0.012 * fill, "target_distance": None, "branch": "pct"}
