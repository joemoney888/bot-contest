"""Bars and indicators. A bar is a dict {t: aware UTC open time, o, h, l, c}. Prices are plain floats."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

LONDON, NEW_YORK = ZoneInfo("Europe/London"), ZoneInfo("America/New_York")
PRICE_SCALE = 100000   # Open API trendbars: low/delta fields are in 1/100000 of a price unit (confirm against a live quote before the first order)
PERIOD = {"M5": 5, "M15": 7, "H1": 9, "D1": 12}   # ProtoOATrendbarPeriod values (docs: M5=5, M15=7, H1=9, D1=12)
PERIOD_MIN = {"M5": 5, "M15": 15, "H1": 60}


def bar_from_trendbar(tb):
    low = tb["low"]
    return {"t": datetime.fromtimestamp(tb["utcTimestampInMinutes"] * 60, timezone.utc),
            "o": (low + tb.get("deltaOpen", 0)) / PRICE_SCALE, "h": (low + tb.get("deltaHigh", 0)) / PRICE_SCALE,
            "l": low / PRICE_SCALE, "c": (low + tb.get("deltaClose", 0)) / PRICE_SCALE}


def closed_bars(bars, now, period_min):
    """Only bars whose period has finished at `now`, oldest first."""
    return [b for b in sorted(bars, key=lambda b: b["t"]) if b["t"] + timedelta(minutes=period_min) <= now]


def ema(values, n):
    a, out = 2.0 / (n + 1), []
    for v in values:
        out.append(v if not out else out[-1] + a * (v - out[-1]))
    return out


def true_ranges(bars):
    return [b["h"] - b["l"] if i == 0 else max(b["h"] - b["l"], abs(b["h"] - bars[i - 1]["c"]), abs(b["l"] - bars[i - 1]["c"]))
            for i, b in enumerate(bars)]


def atr_wilder(bars, n=14):
    """Wilder ATR; first value is the simple mean of the first n true ranges. Returns a list aligned to bars (None before n)."""
    tr, out = true_ranges(bars), [None] * len(bars)
    if len(bars) < n:
        return out
    out[n - 1] = sum(tr[:n]) / n
    for i in range(n, len(bars)):
        out[i] = (out[i - 1] * (n - 1) + tr[i]) / n
    return out


def local(t, tz):
    return t.astimezone(tz)
