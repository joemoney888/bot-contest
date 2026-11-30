"""Claude A (GBPUSD) v2 (self-written, 30 Nov 2026). v1 rules unchanged, plus a labelled FALLBACK entry on days v1 did not trade, because the PM's idle-day rule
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


META = {"symbol": "GBPUSD", "period": "M15", "lookback_days": 6, "max_per_day": 1, "day_tz": "Europe/London", "exit_tz": "Europe/London",
        "exit_time": "12:30", "max_hold_minutes": None, "drift_guard": True, "max_lots": 6}


def _v1_decide(bars_m15, now):
    bars = closed_bars(bars_m15, now, 15)
    if not bars or not _fresh(bars[-1], now, 15):
        return None
    day = local(bars[-1]["t"], LONDON).date()
    if day.weekday() > 4:
        return None
    day_bars = [b for b in bars if local(b["t"], LONDON).date() == day]
    rng = [b for b in day_bars if time(0, 0) <= local(b["t"], LONDON).time() < time(7, 0)]
    if len(rng) < 24:                                                  # GUARD: at least 24 of 28 range bars present
        return None
    H, L = max(b["h"] for b in rng), min(b["l"] for b in rng)
    if not (15 * PIP <= H - L <= 80 * PIP):
        return None
    watch = [b for b in day_bars if time(7, 15) <= local(_close_time(b, 15), LONDON).time() <= time(11, 0)]
    brk = next((b for b in watch if b["c"] > H or b["c"] < L), None)
    if brk is None:
        return None
    up = brk["c"] > H
    after = [b for b in day_bars if b["t"] > brk["t"]][:8]
    fail = next((b for b in after if (b["c"] <= H if up else b["c"] >= L)), None)
    if fail is None or fail is not bars[-1]:
        return None
    if local(_close_time(fail, 15), LONDON).time() > time(12, 0):      # GUARD: no entry in the last 30 minutes before the 12:30 exit
        return None
    span = [b for b in day_bars if brk["t"] <= b["t"] <= fail["t"]]
    return {"bot": "Claude-A-v1", "symbol": "GBPUSD", "side": "SELL" if up else "BUY", "trigger_close": fail["c"],
            "H": H, "L": L, "extreme": max(b["h"] for b in span) if up else min(b["l"] for b in span), "exit_local": time(12, 30), "tz": "Europe/London"}


def _v1_finalize(sig, fill):
    """Stop beyond the excursion extreme +3 pips, at least 20 pips from the fill, skip if over 45. Target 1.5R, capped at the far edge."""
    short = sig["side"] == "SELL"
    stop = max(20 * PIP, (sig["extreme"] + 3 * PIP - fill) if short else (fill - (sig["extreme"] - 3 * PIP)))
    if stop > 45 * PIP:
        return None
    far = sig["L"] if short else sig["H"]
    room = (fill - far) if short else (far - fill)
    if room < 1.0 * stop:
        return None
    return {"stop_distance": stop, "target_distance": min(1.5 * stop, room)}


def decide(bars, now, entries_today, d1):
    sig = _v1_decide(bars, now)
    if sig is not None or entries_today > 0:
        return sig
    cl = closed_bars(bars, now, 15)
    if len(cl) < 120 or not _fresh(cl[-1], now, 15):
        return None
    lt = local(_close_time(cl[-1], 15), LONDON)
    if lt.weekday() > 4 or lt.date() in {date(2026, 12, 25), date(2027, 1, 1)} or not (time(10, 30) <= lt.time() <= time(10, 55)):
        return None                                                    # fallback window: bar closes 10:30-10:55 London, leaves ~1h35 before the 12:30 exit
    e, a = ema([b["c"] for b in cl], 20), atr_wilder(cl, 14)
    if a[-1] is None or cl[-1]["c"] == e[-1]:
        return None
    return {"side": "BUY" if cl[-1]["c"] > e[-1] else "SELL", "trigger_close": cl[-1]["c"], "atr": a[-1], "fallback": True}


def finalize(sig, fill):
    if sig.get("fallback"):
        stop = min(45 * PIP, max(20 * PIP, 1.5 * sig["atr"]))
        return {"stop_distance": stop, "target_distance": stop, "branch": "FALLBACK"}
    return _v1_finalize(sig, fill)
