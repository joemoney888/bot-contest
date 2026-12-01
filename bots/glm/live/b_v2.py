"""GLM-B (XAUUSD) v2 — self-written revision, 1 Dec 2026. Demo only. No keys, tokens or account numbers.
Changes vs v1 (PM-sanctioned build round; the runner keeps every risk control: 1R = GBP 500, attached stop, one position,
3R daily stop, -15R kill, caps):
1. ACTIVITY entry (labelled): on a weekday when the v1 trigger has not fired and entries_today == 0, a run whose latest closed
   M15 bar closes 18:30-18:50 London sends one market order in the regime direction (D1 SMA(20) sign when available, else the
   EMA(20) M15 side; ties -> BUY, the frozen tie-break), stop = max(2.0 x ATR(14), 6.00 USD/oz) (the floor alone when ATR is
   unavailable), target = 1 x stop (variance-minimal; no edge claimed). Reason: the idle-day deduction makes a trigger-less day
   cost 0.25 R, far more than the round-trip cost (0.026 R est.).
2. v1's 0.30 USD/oz spread skip (S-B1) is replaced by META entry_wait: wait up to 240 s for spread <= 0.30, then fill anyway -
   never a skip, so a fat-spread trigger (US data releases) no longer burns the day's only attempt. exit_wait added on the
   20:45 exit (deadline 20:49, still before the 17:00 New York rollover in both DST settings, so no swap, x3 never paid).
3. v1 core unchanged: bull/bear from the D1 SMA(20) sign (latest closed D1 close vs the mean of the last 20 closed D1 closes,
   latest bar included, tie -> bull), the day's first qualifying M15 close above the previous 8 closed bars' high (bull) or
   below their low (bear) inside 14:00-19:00 London (close times, the latest closed bar, still fresh), stop =
   max(2.0 x ATR(14, M15), 6.00 USD/oz), target = 2.5 x stop, exit 20:45 London.
FX/metals full-closure days (frozen: 25 Dec, 1 Jan) are exempt from the deduction, so the ACTIVITY entry does not fire there.
"""
from datetime import date, time, timedelta
from indicators import closed_bars, ema, atr_wilder, local, LONDON

FRESH = timedelta(minutes=15)
FLOOR = 6.0
ACTIVITY_OPEN, ACTIVITY_LAST = time(18, 30), time(18, 50)
FX_CLOSED = {date(2026, 12, 25), date(2027, 1, 1)}          # frozen FX/metals full closures (calendar maintenance, bug-level)

META = {"symbol": "XAUUSD", "period": "M15", "lookback_days": 6, "d1_days": 40, "max_per_day": 1, "day_tz": "Europe/London",
        "exit_tz": "Europe/London", "exit_time": "20:45", "max_hold_minutes": None, "drift_guard": True, "max_lots": 3,
        "entry_wait": {"cap": 0.30, "interval": 5, "max": 240}, "exit_wait": {"cap": 0.30, "interval": 5, "max": 240},
        "notes": "v1 core + labelled ACTIVITY entry; spread skip (S-B1) replaced by bounded entry_wait (never skips)"}


def _close_t(bar, minutes):
    return bar["t"] + timedelta(minutes=minutes)


def decide(bars, now, entries_today, d1):
    cl = closed_bars(bars, now, 15)
    if not cl or len(cl) < 2:
        return None
    latest = cl[-1]
    day = local(latest["t"], LONDON).date()
    if day.weekday() > 4:
        return None
    days = closed_bars(d1 or [], now, 1440)
    sma = sum(b["c"] for b in days[-20:]) / 20.0 if len(days) >= 20 else None   # latest closed bar included (pinned in v1.1)
    bull = None if sma is None else days[-1]["c"] >= sma                        # frozen tie-break: equal -> bull
    idx = {b["t"]: i for i, b in enumerate(cl)}
    for b in cl:                                                # v1 trigger: the day's first qualifying 8-bar breakout
        if local(b["t"], LONDON).date() != day:
            continue
        ct = local(_close_t(b, 15), LONDON).time()
        if not (time(14, 0) <= ct <= time(19, 0)):
            continue
        i = idx[b["t"]]
        if i < 8:
            continue
        prev = cl[i - 8:i]
        hit = b["c"] > max(x["h"] for x in prev) if bull else b["c"] < min(x["l"] for x in prev)
        if bull is not None and hit:
            if b is not latest:
                return None                                     # an earlier qualifying bar exists: never a trigger today
            if now - _close_t(latest, 15) > FRESH:
                return None
            return {"bot": "GLM-B-v2", "kind": "V1_TRIGGER", "side": "BUY" if bull else "SELL",
                    "trigger_close": b["c"], "atr": atr_wilder(cl, 14)[-1]}
    if entries_today > 0:
        return None
    if now - _close_t(latest, 15) > FRESH or day in FX_CLOSED:
        return None
    ct = local(_close_t(latest, 15), LONDON).time()
    if not (ACTIVITY_OPEN <= ct < ACTIVITY_LAST):
        return None
    side_buy = bull if bull is not None else latest["c"] >= ema([b["c"] for b in cl], 20)[-1]   # regime side, else EMA(20) M15 side
    return {"bot": "GLM-B-v2", "kind": "ACTIVITY", "side": "BUY" if side_buy else "SELL",
            "trigger_close": latest["c"], "atr": atr_wilder(cl, 14)[-1]}


def finalize(sig, fill):
    atr = sig.get("atr")
    atr_stop = 2.0 * atr if atr else None
    stop = max(atr_stop, FLOOR) if atr_stop else FLOOR
    kind = sig.get("kind", "V1_TRIGGER")
    target = 2.5 * stop if kind == "V1_TRIGGER" else stop
    branch = kind + ("_atr" if atr_stop else "_floor")
    return {"stop_distance": stop, "target_distance": target, "branch": branch}
