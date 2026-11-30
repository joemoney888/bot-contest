"""Claude C (#USNDAQ100) v2 (self-written, 30 Nov 2026). v1 rules unchanged, plus a labelled FALLBACK entry on days v1 did not trade, because the PM's idle-day rule
charges 0.25 R for every day without a position. The fallback is a cost-bounded, low-conviction trade (no edge claimed): it fires only when entries_today == 0,
inside a named window, in the direction of the prevailing short-term trend, with the v1 stop style and a 1R target. Every fallback order logs branch=FALLBACK.
All risk controls stay in the runner (one position, 3R daily stop, -15R kill, caps)."""
from datetime import time, timedelta, date
from indicators import closed_bars, ema, atr_wilder, local, LONDON, NEW_YORK

PIP = 0.0001
FRESH = timedelta(minutes=15)
NYSE_NO_TRADE = {date(2026, 12, 24), date(2026, 12, 25), date(2027, 1, 1), date(2027, 1, 18), date(2027, 2, 15), date(2027, 3, 26)}


def _close_time(b, minutes):
    return b["t"] + timedelta(minutes=minutes)


def _fresh(latest, now, minutes):
    return now - _close_time(latest, minutes) <= FRESH


META = {"symbol": "#USNDAQ100", "period": "M5", "lookback_days": 5, "max_per_day": 1, "day_tz": "America/New_York", "exit_tz": "America/New_York",
        "exit_time": "11:30", "max_hold_minutes": None, "drift_guard": True, "max_lots": 25}


def _prev_business_day(d):
    d -= timedelta(days=1)
    while d.weekday() > 4:
        d -= timedelta(days=1)
    return d


def _v1_decide(bars_m5, now):
    bars = closed_bars(bars_m5, now, 5)
    if not bars:
        return None
    last = bars[-1]
    ln = local(last["t"], NEW_YORK)
    today = ln.date()
    if ln.time() != time(9, 30) or today.weekday() > 4 or not (now - _close_time(last, 5) <= FRESH):
        return None                                                    # the latest closed bar must be the 09:30 bar, run before 09:50
    prev = _prev_business_day(today)
    if today in NYSE_NO_TRADE or prev in NYSE_NO_TRADE:
        return None
    prev_bars = [b for b in bars if local(b["t"], NEW_YORK).date() == prev and local(b["t"], NEW_YORK).time() <= time(15, 55)]
    if not prev_bars:
        return None
    p0 = prev_bars[-1]["c"]
    gap = (last["o"] - p0) / p0
    if abs(gap) < 0.0035:
        return None
    up = gap > 0
    if not (last["c"] < last["o"] if up else last["c"] > last["o"]):
        return None
    return {"bot": "Claude-C-v1", "symbol": "#USNDAQ100", "side": "SELL" if up else "BUY", "trigger_close": last["c"],
            "p0": p0, "exit_local": time(11, 30), "tz": "America/New_York"}


def _v1_finalize(sig, fill):
    stop = 0.003 * fill
    dist = (fill - sig["p0"]) if sig["side"] == "SELL" else (sig["p0"] - fill)
    if dist < 1.0 * stop:
        return None
    return {"stop_distance": stop, "target_distance": dist}


def decide(bars, now, entries_today, d1):
    sig = _v1_decide(bars, now)
    if sig is not None or entries_today > 0:
        return sig
    cl = closed_bars(bars, now, 5)
    if len(cl) < 20 or not _fresh(cl[-1], now, 5):
        return None
    ln = local(_close_time(cl[-1], 5), NEW_YORK)
    if ln.weekday() > 4 or ln.date() in NYSE_NO_TRADE or not (time(10, 0) <= ln.time() <= time(10, 25)):
        return None                                                    # fallback window: bar closes 10:00-10:25 New York, leaves over an hour before the 11:30 exit
    opening = [b for b in cl if local(b["t"], NEW_YORK).date() == ln.date() and local(b["t"], NEW_YORK).time() == time(9, 30)]
    if not opening or cl[-1]["c"] == opening[0]["o"]:
        return None
    return {"side": "BUY" if cl[-1]["c"] > opening[0]["o"] else "SELL", "trigger_close": cl[-1]["c"], "fallback": True}


def finalize(sig, fill):
    if sig.get("fallback"):
        return {"stop_distance": 0.003 * fill, "target_distance": 0.003 * fill, "branch": "FALLBACK"}
    return _v1_finalize(sig, fill)
