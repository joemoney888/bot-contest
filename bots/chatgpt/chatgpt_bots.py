"""ChatGPT's bots A (GBPUSD) and C (#USNDAQ100), coded by Claude from specs/CHATGPT_REVIEW_AND_BOT_SPECS.md. Slot B: no bot (ChatGPT declined).
Pure decision functions, no I/O. Where the spec was silent the choice is marked CHOICE and listed in specs/CHATGPT_IMPLEMENTATION_NOTES.md."""
import sys, os
from datetime import time, timedelta, date
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "runner"))
from indicators import closed_bars, atr_wilder, local, LONDON, NEW_YORK

PIP = 0.0001
NO_ENTRY_C = {date(2026, 12, 24), date(2026, 12, 25), date(2027, 1, 1), date(2027, 1, 18), date(2027, 2, 15), date(2027, 3, 26)}   # ChatGPT frozen table + Good Friday 26 Mar 2027 (NYSE-confirmed; ChatGPT round 2 correction)


def _close(b, minutes): return b["t"] + timedelta(minutes=minutes)


# ------------------------------------------------------------ A: GBPUSD candle-pressure impulse (M15)
def _qual_a(bars, i):
    """Does the four-bar sequence ending at bars[i] qualify? Returns +1 / -1 / 0. Needs i >= 4."""
    if i < 4:
        return 0
    w = bars[i - 3:i + 1]
    d = bars[i]["c"] - bars[i - 4]["c"]                                    # CHOICE: 'close four bars earlier' = bars[i-4]
    if d == 0:
        return 0
    sgn = 1 if d > 0 else -1
    good = sum(1 for b in w if (b["c"] - b["o"]) * sgn > 0 and b["h"] > b["l"] and abs(b["c"] - b["o"]) >= 0.20 * (b["h"] - b["l"]))
    if good < 3:                                                           # CHOICE: 'three bodies in direction' and 'each at least 20% of range' read as: >=3 bars satisfy both
        return 0
    rng = sum(b["h"] - b["l"] for b in w)
    if rng <= 0 or abs(bars[i]["c"] - bars[i - 3]["o"]) / rng < 0.60:      # E uses O[t-3] as written
        return 0
    return sgn


def decide_a(bars_m15, now):
    bars = closed_bars(bars_m15, now, 15)
    if len(bars) < 200 or now - _close(bars[-1], 15) > timedelta(minutes=15):
        return None
    lt = local(_close(bars[-1], 15), LONDON)
    if lt.weekday() > 4 or not (time(7, 30) <= lt.time() <= time(11, 30)):     # CHOICE: window applies to the trigger bar's close time
        return None
    sgn = _qual_a(bars, len(bars) - 1)
    if not sgn:
        return None
    day = lt.date()
    for j in range(len(bars) - 1):                                         # an earlier qualifying bar in today's window means this is not the first
        cj = local(_close(bars[j], 15), LONDON)
        if cj.date() == day and time(7, 30) <= cj.time() <= time(11, 30) and _qual_a(bars, j):
            return None
    a = atr_wilder(bars, 14)[-1]
    if a is None:
        return None
    return {"bot": "ChatGPT-A-v1", "symbol": "GBPUSD", "side": "BUY" if sgn > 0 else "SELL", "trigger_close": bars[-1]["c"], "atr": a}


def finalize_a(sig, fill):
    stop = max(2.5 * sig["atr"], 20 * PIP)
    return {"stop_distance": stop, "target_distance": 1.5 * stop, "branch": "atr" if 2.5 * sig["atr"] >= 20 * PIP else "floor"}


# ------------------------------------------------------------ C: #USNDAQ100 opening-range expansion (M5)
def decide_c(bars_m5, now):
    bars = closed_bars(bars_m5, now, 5)
    if len(bars) < 30 or now - _close(bars[-1], 5) > timedelta(minutes=10):          # max lateness 10 minutes
        return None
    ln = local(_close(bars[-1], 5), NEW_YORK)
    day = ln.date()
    if day.weekday() > 4 or day in NO_ENTRY_C:
        return None
    ct = ln.time()
    if not (time(9, 50) <= ct <= time(11, 30)):                            # CHOICE: window applies to the trigger bar's close time
        return None
    today = [(i, b) for i, b in enumerate(bars) if local(b["t"], NEW_YORK).date() == day]
    by_open = {local(b["t"], NEW_YORK).time(): b for _, b in today}
    try:
        orb = [by_open[time(9, 30)], by_open[time(9, 35)], by_open[time(9, 40)]]
    except KeyError:
        return None                                                        # required opening bars absent
    H, L = max(b["h"] for b in orb), min(b["l"] for b in orb)
    atr = atr_wilder(bars, 14)
    for i, b in today:
        c = local(_close(b, 5), NEW_YORK).time()
        if not (time(9, 50) <= c <= time(11, 30)) or atr[i] is None:
            continue
        rng = b["h"] - b["l"]
        if rng <= 0:
            continue
        up = b["c"] > H + 0.05 * atr[i] and (b["c"] - b["l"]) / rng >= 0.75   # CHOICE: ATR(14) at the trigger bar, including it; 'qualifying' = both conditions
        dn = b["c"] < L - 0.05 * atr[i] and (b["h"] - b["c"]) / rng >= 0.75
        if up or dn:
            if b is not bars[-1]:
                return None                                                # first qualifying close was an earlier bar
            return {"bot": "ChatGPT-C-v1", "symbol": "#USNDAQ100", "side": "BUY" if up else "SELL", "trigger_close": b["c"], "atr": atr[i], "width": H - L}
    return None


def finalize_c(sig, fill):
    stop = 0.75 * sig["width"]
    if stop <= 0 or stop < 0.5 * sig["atr"] or stop > 2.0 * sig["atr"]:
        return None
    return {"stop_distance": stop, "target_distance": 1.5 * stop, "drift_max": 0.10 * sig["atr"], "branch": "orw"}
