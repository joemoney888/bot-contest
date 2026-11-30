"""Claude B (XAUUSD) v2 (self-written, 30 Nov 2026). v1 rules unchanged, plus a labelled FALLBACK entry on days v1 did not trade, because the PM's idle-day rule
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


META = {"symbol": "XAUUSD", "period": "M15", "lookback_days": 6, "max_per_day": 2, "day_tz": "Europe/London", "exit_tz": "Europe/London",
        "exit_time": "20:45", "max_hold_minutes": 240, "drift_guard": True, "max_lots": 3}


def _v1_decide(bars_m15, now, entries_today=0):
    bars = closed_bars(bars_m15, now, 15)
    if len(bars) < 200 or not _fresh(bars[-1], now, 15) or entries_today >= 2:
        return None
    lt = local(_close_time(bars[-1], 15), LONDON)
    if lt.weekday() > 4 or not (time(8, 15) <= lt.time() <= time(19, 30)):
        return None
    e, a = ema([b["c"] for b in bars], 20), atr_wilder(bars, 14)
    if a[-1] is None or a[-2] is None or a[-1] <= 0 or a[-2] <= 0:
        return None
    s, sp = (bars[-1]["c"] - e[-1]) / a[-1], (bars[-2]["c"] - e[-2]) / a[-2]
    if abs(s) < 2.5 or (abs(sp) >= 2.5 and (sp > 0) == (s > 0)):
        return None
    tr = max(bars[-1]["h"] - bars[-1]["l"], abs(bars[-1]["h"] - bars[-2]["c"]), abs(bars[-1]["l"] - bars[-2]["c"]))
    if tr >= 4 * a[-1]:
        return None
    return {"bot": "Claude-B-v1", "symbol": "XAUUSD", "side": "SELL" if s > 0 else "BUY", "trigger_close": bars[-1]["c"],
            "atr": a[-1], "target_price": e[-1], "exit_local": time(20, 45), "max_hold": timedelta(hours=4), "tz": "Europe/London"}


def _v1_finalize(sig, fill):
    stop = max(1.5 * sig["atr"], 6.0)
    dist = (fill - sig["target_price"]) if sig["side"] == "SELL" else (sig["target_price"] - fill)
    if dist < 1.0 * stop:
        return None
    return {"stop_distance": stop, "target_distance": dist}


def decide(bars, now, entries_today, d1):
    sig = _v1_decide(bars, now, entries_today)
    if sig is not None or entries_today > 0:
        return sig
    cl = closed_bars(bars, now, 15)
    if len(cl) < 200 or not _fresh(cl[-1], now, 15):
        return None
    lt = local(_close_time(cl[-1], 15), LONDON)
    if lt.weekday() > 4 or lt.date() in {date(2026, 12, 25), date(2027, 1, 1)} or not (time(16, 0) <= lt.time() <= time(16, 25)):
        return None                                                    # fallback window: bar closes 16:00-16:25 London, before the 20:45 exit and the 4h max hold
    e, a = ema([b["c"] for b in cl], 20), atr_wilder(cl, 14)
    if a[-1] is None or cl[-1]["c"] == e[-1]:
        return None
    return {"side": "BUY" if cl[-1]["c"] > e[-1] else "SELL", "trigger_close": cl[-1]["c"], "atr": a[-1], "fallback": True}


def finalize(sig, fill):
    if sig.get("fallback"):
        stop = max(1.5 * sig["atr"], 6.0)
        return {"stop_distance": stop, "target_distance": stop, "branch": "FALLBACK"}
    return _v1_finalize(sig, fill)
