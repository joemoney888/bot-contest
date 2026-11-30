"""Claude's three bots (specs/CLAUDE_BOT_SPECS_A_B_C.md v1.1). Pure decision functions: bars in, signal out. No I/O.
Signals recompute from the day's closed bars alone (no remembered state). Prices are floats; pips are 0.0001.
Implementation guards that the spec did not spell out are marked GUARD and listed in specs/CLAUDE_BOT_SPECS_A_B_C.md (v1.2)."""
import sys, os
from datetime import datetime, time, timedelta, date
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "runner"))
from indicators import closed_bars, ema, atr_wilder, local, LONDON, NEW_YORK

PIP = 0.0001
FRESH = timedelta(minutes=15)
NYSE_NO_TRADE = {date(2026, 12, 24), date(2026, 12, 25), date(2027, 1, 1), date(2027, 1, 18), date(2027, 2, 15)}  # early close + holidays; check against the NYSE calendar


def _close_time(b, minutes):
    return b["t"] + timedelta(minutes=minutes)


def _fresh(latest, now, minutes):
    return now - _close_time(latest, minutes) <= FRESH


# ------------------------------------------------------------------ A: GBPUSD Asian-range failed break
def decide_a(bars_m15, now):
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


def finalize_a(sig, fill):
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


# ------------------------------------------------------------------ B: XAUUSD stretch reversion to the EMA20
def decide_b(bars_m15, now, entries_today=0):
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


def finalize_b(sig, fill):
    stop = max(1.5 * sig["atr"], 6.0)
    dist = (fill - sig["target_price"]) if sig["side"] == "SELL" else (sig["target_price"] - fill)
    if dist < 1.0 * stop:
        return None
    return {"stop_distance": stop, "target_distance": dist}


# ------------------------------------------------------------------ C: #USNDAQ100 opening gap fade
def _prev_business_day(d):
    d -= timedelta(days=1)
    while d.weekday() > 4:
        d -= timedelta(days=1)
    return d


def decide_c(bars_m5, now):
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


def finalize_c(sig, fill):
    stop = 0.003 * fill
    dist = (fill - sig["p0"]) if sig["side"] == "SELL" else (sig["p0"] - fill)
    if dist < 1.0 * stop:
        return None
    return {"stop_distance": stop, "target_distance": dist}
