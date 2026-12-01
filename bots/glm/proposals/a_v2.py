"""GLM-A (GBPUSD) v2 — self-written revision, 1 Dec 2026. Demo only. No keys, tokens or account numbers.
Changes vs v1 (PM-sanctioned build round; the runner keeps every risk control: 1R = GBP 500, attached stop, one position,
3R daily stop, -15R kill, caps):
1. ACTIVITY entry (labelled): on a weekday when the v1 trigger has not fired and entries_today == 0, a run whose latest closed
   M15 bar closes 15:30-15:50 London sends one market order in the regime direction (D1 63-trading-day sign when available,
   else the EMA(20) M15 side; ties -> BUY, the frozen tie-break), stop = max(1.2 x ATR(14), 25 pips) (the 25-pip floor alone
   when ATR is unavailable), target = 1 x stop (variance-minimal; no edge claimed). Reason: the idle-day deduction makes a
   trigger-less day cost 0.25 R, more than the round-trip cost (0.076 R est. at the floor).
2. v1's 2.0-pip spread skip (S-A1) is replaced by META entry_wait: wait up to 240 s for spread <= 2.0 pips, then fill anyway -
   never a skip, so a fat-spread trigger no longer burns the day's only attempt. exit_wait added on the 16:30 exit (deadline
   16:34, still before the 17:00 New York rollover in both DST settings, so no swap).
3. v1 core unchanged: bull/bear from the D1 63-trading-day sign (latest closed D1 close vs 63 closed bars earlier, tie -> bull),
   the day's first qualifying M15 close crossing EMA(20) in the regime direction inside 07:30-16:00 London (close times, the
   latest closed bar, still fresh), stop = max(1.2 x ATR(14, M15), 25 pips), target = 2 x stop, exit 16:30 London.
FX/metals full-closure days (frozen: 25 Dec, 1 Jan) are exempt from the deduction, so the ACTIVITY entry does not fire there.
"""
from datetime import date, time, timedelta
from indicators import closed_bars, ema, atr_wilder, local, LONDON

PIP = 0.0001
FRESH = timedelta(minutes=15)
REGIME_BARS = 64
ACTIVITY_OPEN, ACTIVITY_LAST = time(15, 30), time(15, 50)
FX_CLOSED = {date(2026, 12, 25), date(2027, 1, 1)}          # frozen FX/metals full closures (calendar maintenance, bug-level)

META = {"symbol": "GBPUSD", "period": "M15", "lookback_days": 6, "d1_days": 100, "max_per_day": 1, "day_tz": "Europe/London",
        "exit_tz": "Europe/London", "exit_time": "16:30", "max_hold_minutes": None, "drift_guard": True, "max_lots": 6,
        "entry_wait": {"cap": 0.0002, "interval": 5, "max": 240}, "exit_wait": {"cap": 0.0002, "interval": 5, "max": 240},
        "notes": "v1 core + labelled ACTIVITY entry; spread skip (S-A1) replaced by bounded entry_wait (never skips)"}


def _close_t(bar, minutes):
    return bar["t"] + timedelta(minutes=minutes)


def _regime(days):
    """True/False from the 63-trading-day D1 sign, or None when 64 closed D1 bars are unavailable."""
    if len(days) < REGIME_BARS:
        return None
    return days[-1]["c"] >= days[-REGIME_BARS]["c"]


def _v1_trigger(cl, now, latest, day, e, bull):
    """The day's first qualifying EMA(20) cross in regime direction: the latest closed bar, still fresh, inside 07:30-16:00 London."""
    if bull is None:
        return None
    idx = {b["t"]: i for i, b in enumerate(cl)}
    for b in cl:
        if local(b["t"], LONDON).date() != day:
            continue
        ct = local(_close_t(b, 15), LONDON).time()
        if not (time(7, 30) <= ct <= time(16, 0)):
            continue
        i = idx[b["t"]]
        if i == 0:
            continue
        up = cl[i - 1]["c"] <= e[i - 1] and b["c"] > e[i]
        dn = cl[i - 1]["c"] >= e[i - 1] and b["c"] < e[i]
        if (bull and up) or (not bull and dn):
            if b is not latest:
                return None                                  # an earlier qualifying bar exists: never a trigger today
            if now - _close_t(latest, 15) > FRESH:
                return None
            return {"bot": "GLM-A-v2", "kind": "V1_TRIGGER", "side": "BUY" if bull else "SELL",
                    "trigger_close": b["c"], "atr": atr_wilder(cl, 14)[-1]}
    return None


def decide(bars, now, entries_today, d1):
    cl = closed_bars(bars, now, 15)
    if not cl:
        return None
    latest = cl[-1]
    day = local(latest["t"], LONDON).date()
    if day.weekday() > 4:
        return None
    bull = _regime(closed_bars(d1 or [], now, 1440))
    e = ema([b["c"] for b in cl], 20)
    sig = _v1_trigger(cl, now, latest, day, e, bull)
    if sig is not None or entries_today > 0:
        return sig
    if now - _close_t(latest, 15) > FRESH or day in FX_CLOSED:
        return None
    ct = local(_close_t(latest, 15), LONDON).time()
    if not (ACTIVITY_OPEN <= ct < ACTIVITY_LAST):
        return None
    side_buy = bull if bull is not None else latest["c"] >= e[-1]      # regime side, else EMA(20) M15 side; tie -> BUY
    return {"bot": "GLM-A-v2", "kind": "ACTIVITY", "side": "BUY" if side_buy else "SELL",
            "trigger_close": latest["c"], "atr": atr_wilder(cl, 14)[-1]}


def finalize(sig, fill):
    atr = sig.get("atr")
    atr_stop = 1.2 * atr if atr else None
    stop = max(atr_stop, 25 * PIP) if atr_stop else 25 * PIP
    kind = sig.get("kind", "V1_TRIGGER")
    target = 2 * stop if kind == "V1_TRIGGER" else stop
    branch = kind + ("_atr" if atr_stop else "_floor")
    return {"stop_distance": stop, "target_distance": target, "branch": branch}
