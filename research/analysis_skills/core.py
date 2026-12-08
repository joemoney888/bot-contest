"""Pure, read-only analysis functions for Ami.

Bars may be dictionaries with timestamp/time/t and OHLCV keys, or six-element rows
(timestamp_ms, open, high, low, close, volume). Timestamps are bar OPEN times in UTC
milliseconds. A bar closes at open + its nominal period. No forward fill, no look-ahead:
every result is computed from bars that had closed by the stated as-of time.

Nothing here is a trading signal. See README.md for limits.
"""
import copy
import json
import math
import os
from datetime import datetime, timezone
from statistics import NormalDist

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(HERE, "config.json")
HOUR_MS = 3600000
DAY_MS = 86400000
WEEK_MS = 7 * DAY_MS
PERIOD_MS = {"M15": 900000, "H1": HOUR_MS, "D1": DAY_MS}


# ----------------------------------------------------------------- configuration
def _merge(base, extra):
    for key, value in extra.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            _merge(base[key], value)
        else:
            base[key] = value
    return base


def load_config(path=None, overrides=None):
    """Read config.json (read-only) and apply optional in-memory overrides."""
    cfg = {}
    target = path or CONFIG_PATH
    if os.path.isfile(target):
        with open(target, encoding="utf-8") as handle:
            cfg = json.load(handle)
    if overrides:
        _merge(cfg, copy.deepcopy(overrides))
    return cfg


def _iso(ms):
    return datetime.fromtimestamp(ms / 1000.0, timezone.utc).isoformat() if ms is not None else None


# ----------------------------------------------------------------- bar preparation
def _timestamp(value):
    if isinstance(value, bool):
        raise ValueError("bool is not a timestamp")
    if isinstance(value, (int, float)):
        return int(value)
    text = str(value).strip()
    try:
        return int(float(text))
    except ValueError:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return int(parsed.timestamp() * 1000)


def _parse(item):
    if isinstance(item, dict):
        t = item.get("timestamp", item.get("time", item.get("t", item.get("date"))))
        o, h = item.get("open", item.get("o")), item.get("high", item.get("h"))
        low, c = item.get("low", item.get("l")), item.get("close", item.get("c"))
        v = item.get("volume", item.get("v", 0))
    else:
        if len(item) < 5:
            raise ValueError("short row")
        t, o, h, low, c = item[:5]
        v = item[5] if len(item) > 5 else 0
    return (_timestamp(t), float(o), float(h), float(low), float(c), float(v or 0))


def prepare_bars(data):
    """Validate, de-duplicate and sort bars. Returns (rows, quality). Nothing is silently dropped:
    every discarded row is counted by reason."""
    quality = {"raw_rows": 0, "valid_rows": 0, "dropped_invalid": 0, "dropped_reasons": {},
               "duplicate_timestamps": 0, "duplicate_conflicting": 0, "out_of_order_rows": 0}
    seen = {}
    last_t = None

    def drop(reason):
        quality["dropped_invalid"] += 1
        quality["dropped_reasons"][reason] = quality["dropped_reasons"].get(reason, 0) + 1

    for item in data or []:
        quality["raw_rows"] += 1
        try:
            row = _parse(item)
        except (TypeError, ValueError, OverflowError, KeyError, IndexError):
            drop("malformed")
            continue
        prices = row[1:5]
        if not all(math.isfinite(x) for x in prices):
            drop("non_finite_price")
            continue
        if min(prices) <= 0:
            drop("non_positive_price")
            continue
        o, h, low, c = prices
        if h < low or h < max(o, c) - 1e-12 or low > min(o, c) + 1e-12:
            drop("ohlc_inconsistent")
            continue
        if last_t is not None and row[0] < last_t:
            quality["out_of_order_rows"] += 1
        last_t = row[0] if last_t is None else max(last_t, row[0])
        if row[0] in seen:
            quality["duplicate_timestamps"] += 1
            if seen[row[0]][1:5] != row[1:5]:
                quality["duplicate_conflicting"] += 1
        seen[row[0]] = row              # newest supplied duplicate wins (counted above)
    rows = [seen[t] for t in sorted(seen)]
    quality["valid_rows"] = len(rows)
    return rows, quality


def _bars(data):
    """Backward-compatible helper: cleaned rows only."""
    return prepare_bars(data)[0]


def completed_only(rows, tf, now_ms=None, as_of_ms=None):
    """Keep bars whose close (open + period) is at or before the cut-off. Returns (rows, excluded_count)."""
    period = PERIOD_MS[tf]
    cutoff = None
    for limit in (now_ms, as_of_ms):
        if limit is not None:
            cutoff = limit if cutoff is None else min(cutoff, limit)
    if cutoff is None:
        return list(rows), 0
    kept = [r for r in rows if r[0] + period <= cutoff]
    return kept, len(rows) - len(kept)


# ----------------------------------------------------------------- indicators
def _ema(values, period):
    if not values:
        return None
    alpha = 2.0 / (period + 1.0)
    out = float(values[0])
    for value in values[1:]:
        out = alpha * float(value) + (1.0 - alpha) * out
    return out


def _rsi(closes, period=14):
    """Wilder RSI, seeded with the first period's simple average."""
    if len(closes) < period + 1:
        return None
    changes = [b - a for a, b in zip(closes[:-1], closes[1:])]
    gains = [max(x, 0.0) for x in changes]
    losses = [max(-x, 0.0) for x in changes]
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    for gain, loss in zip(gains[period:], losses[period:]):
        avg_gain = ((period - 1) * avg_gain + gain) / period
        avg_loss = ((period - 1) * avg_loss + loss) / period
    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0
    return 100.0 - 100.0 / (1.0 + avg_gain / avg_loss)


def _atr_series(rows, period=14):
    """Wilder ATR after every bar from index `period` on. Returns [(bar_index, atr)]."""
    if len(rows) < period + 1:
        return []
    true_ranges = [
        max(cur[2] - cur[3], abs(cur[2] - prev[4]), abs(cur[3] - prev[4]))
        for prev, cur in zip(rows[:-1], rows[1:])
    ]
    value = sum(true_ranges[:period]) / period
    out = [(period, value)]
    for i, tr in enumerate(true_ranges[period:], start=period + 1):
        value = ((period - 1) * value + tr) / period
        out.append((i, value))
    return out


def _atr(rows, period=14):
    """Wilder ATR, seeded with the first period's simple average true range."""
    series = _atr_series(rows, period)
    return series[-1][1] if series else None


def atr_percentile(rows, cfg=None):
    """Percent rank of the latest ATR% among this instrument's own earlier ATR% values.
    Uses only the supplied rows, so cut the rows to the snapshot as-of before calling."""
    cfg = cfg or load_config()
    spec = cfg["atr_percentile"]
    series = _atr_series(rows, spec["atr_period"])
    values = [atr / rows[i][4] * 100.0 for i, atr in series][spec["warmup_values_discarded"]:]
    out = {"status": "unavailable", "percentile": None, "observations": len(values),
           "window_start_utc": None, "window_end_utc": None,
           "method": "share of ATR% values in the window that are <= the latest value (weak percent rank)",
           "limitations": [spec["note"]]}
    if len(values) < spec["min_observations"]:
        out["reason"] = "fewer than %d ATR%% observations after warm-up" % spec["min_observations"]
        return out
    current = values[-1]
    first_index = series[spec["warmup_values_discarded"]][0]
    out.update({"status": "completed", "percentile": 100.0 * sum(1 for v in values if v <= current) / len(values),
                "window_start_utc": _iso(rows[first_index][0]), "window_end_utc": _iso(rows[-1][0])})
    return out


# ----------------------------------------------------------------- trading calendar (empirical, NOT broker-verified)
CLOSE_BASIS = "nominal_open_plus_period"      # a bar's close is assumed to be open + period; no broker session close is verified


def _slot(open_ms, tf):
    """Weekly slot of a bar. Intraday: (weekday, minute of day) of the open in UTC.
    D1: weekday of the trading date, taken as the date 12 hours after the open
    (so a Sunday 22:00 open is Monday's session) which is unaffected by a 21:00/22:00 DST shift."""
    if tf == "D1":
        return datetime.fromtimestamp((open_ms + 12 * HOUR_MS) / 1000.0, timezone.utc).weekday()
    d = datetime.fromtimestamp(open_ms / 1000.0, timezone.utc)
    return (d.weekday(), d.hour * 60 + d.minute)


def infer_schedule(rows, tf, cfg=None):
    """Infer weekly trading slots from the instrument's OWN recent history. Returns None when there is too little history.
    Slots seen in >= core_slot_frequency of recent weeks are `core`. Slots seen in some weeks but fewer are `uncertain`
    (typical causes: a daylight-saving shift moved the session by an hour, or a holiday). Uncertain slots are never
    treated as definitely open or definitely closed. This is NOT a broker-verified calendar."""
    cfg = cfg or load_config()
    cal = cfg["calendar"]
    if not rows:
        return None
    last, first = rows[-1][0], rows[0][0]
    weeks_used = min(cal["schedule_weeks"][tf], (last - first) // WEEK_MS)
    if weeks_used < cal["min_schedule_weeks"][tf]:
        return None
    buckets = {}
    for r in rows:
        bucket = (last - r[0]) // WEEK_MS
        if bucket < weeks_used:
            buckets.setdefault(_slot(r[0], tf), set()).add(bucket)
    core, uncertain = set(), set()
    for slot, seen in buckets.items():
        freq = len(seen) / weeks_used
        if freq >= cal["core_slot_frequency"]:
            core.add(slot)
        elif freq >= cal["uncertain_slot_min_frequency"]:
            uncertain.add(slot)
    return {"tf": tf, "weeks_used": int(weeks_used), "core": core, "uncertain": uncertain,
            "calendar_status": "inferred_with_uncertain_slots" if uncertain else "inferred_stable",
            "basis": cal["basis"]}


def _latest_open(slots, tf, now_ms, anchor_open):
    """Open time of the newest bar, in `slots`, whose nominal close is at or before now_ms."""
    if not slots:
        return None
    if tf == "D1":
        step = DAY_MS
        tod = anchor_open % DAY_MS
        t = ((now_ms - DAY_MS - tod) // DAY_MS) * DAY_MS + tod
    else:
        step = PERIOD_MS[tf]
        t = ((now_ms - step) // step) * step
    for _ in range(int(21 * DAY_MS / step) + 1):
        if _slot(t, tf) in slots:
            return t
        t -= step
    return None


def expected_latest_open(schedule, tf, now_ms, last_open):
    """Newest bar that, per the inferred CORE schedule, should have closed by now_ms."""
    return _latest_open(schedule["core"], tf, now_ms, last_open) if schedule else None


def _count_slots(slots, tf, last_open, upto_open):
    step = DAY_MS if tf == "D1" else PERIOD_MS[tf]
    count, t = 0, upto_open
    while t > last_open and count < 100000:
        if _slot(t, tf) in slots:
            count += 1
        t -= step
    return count


def assess_freshness(rows, tf, now_ms, cfg=None, schedule="infer"):
    """Explicit fresh / stale / unknown / unavailable verdict on cleaned bars (completed bars only).
      stale   : more than `grace` bars that the CORE schedule says should exist are missing.
      unknown : the calendar cannot settle it (uncertain slots, too little history, or a D1 bar close
                that is within the unverified-boundary window); never reported as fresh.
      fresh   : nothing beyond grace is missing even counting uncertain slots.
    All closes are NOMINAL (open + period); no broker session close is verified."""
    cfg = cfg or load_config()
    cal = cfg["calendar"]
    period = PERIOD_MS[tf]
    closed, excluded = completed_only(rows, tf, now_ms=now_ms)
    out = {"status": "unavailable", "reason": None, "timeframe": tf, "snapshot_utc": _iso(now_ms),
           "last_bar_open_utc": None, "last_bar_nominal_close_utc": None, "age_hours": None,
           "close_basis": CLOSE_BASIS, "broker_session_close_verified": False,
           "expected_latest_bar_open_utc": None, "expected_latest_bar_nominal_close_utc": None,
           "expected_latest_possible_bar_open_utc": None,
           "missing_expected_bars": None, "missing_possible_bars": None,
           "grace_missing_bars": cal["grace_missing_bars"][tf],
           "incomplete_bars_excluded": excluded, "calendar_basis": cal["basis"], "calendar_verified": False,
           "calendar_status": None, "uncertain_slot_count": None, "schedule_weeks_used": None}
    if not closed:
        out["reason"] = "no completed bars" if now_ms is not None else "no bars"
        return out
    last_open = closed[-1][0]
    out["last_bar_open_utc"], out["last_bar_nominal_close_utc"] = _iso(last_open), _iso(last_open + period)
    if now_ms is None:
        out.update(status="unknown", reason="no snapshot time supplied; freshness cannot be judged")
        return out
    out["age_hours"] = round((now_ms - (last_open + period)) / HOUR_MS, 2)
    if schedule == "infer":
        schedule = infer_schedule(closed, tf, cfg)
    if schedule is None:
        out.update(status="unknown", reason="not enough history to infer the instrument's trading schedule")
        return out
    out.update(schedule_weeks_used=schedule["weeks_used"], calendar_status=schedule["calendar_status"],
               uncertain_slot_count=len(schedule["uncertain"]))
    possible = schedule["core"] | schedule["uncertain"]
    exp_core = _latest_open(schedule["core"], tf, now_ms, last_open)
    exp_poss = _latest_open(possible, tf, now_ms, last_open)
    if exp_core is None:
        out.update(status="unknown", reason="no core scheduled slot found in the last 21 days")
        return out
    exp_poss = exp_poss if exp_poss is not None and exp_poss >= exp_core else exp_core
    out["expected_latest_bar_open_utc"], out["expected_latest_bar_nominal_close_utc"] = _iso(exp_core), _iso(exp_core + period)
    out["expected_latest_possible_bar_open_utc"] = _iso(exp_poss)
    missing_core = 0 if last_open >= exp_core else _count_slots(schedule["core"], tf, last_open, exp_core)
    missing_poss = 0 if last_open >= exp_poss else _count_slots(possible, tf, last_open, exp_poss)
    out["missing_expected_bars"], out["missing_possible_bars"] = missing_core, missing_poss
    grace = out["grace_missing_bars"]
    # D1 only: a bar whose NOMINAL close just passed may not be complete at the broker yet (close not verified),
    # so for a short window after it the newest expected bar is neither required nor assumed present.
    boundary = tf == "D1" and last_open < exp_core and (now_ms - (exp_core + period)) < cal["d1_boundary_uncertainty_hours"] * HOUR_MS
    effective_missing = missing_core - 1 if boundary else missing_core
    if effective_missing > grace:
        out.update(status="stale", reason="%d bar(s) the core schedule expects are missing since the last bar (grace %d)" % (missing_core, grace))
    elif boundary:
        out.update(status="unknown", reason="the newest D1 bar is within %.0f h of its NOMINAL close, which is not broker-verified" % cal["d1_boundary_uncertainty_hours"])
    elif missing_poss > grace:
        out.update(status="unknown", reason="%d possible bar(s) missing but some slots are calendar-uncertain (daylight saving or holiday); freshness cannot be established" % missing_poss)
    else:
        out.update(status="fresh", reason="nothing beyond grace is missing, counting uncertain slots too")
    return out


def find_gaps(rows, tf, cfg=None, schedule="infer"):
    """Bars (or D1 trading dates) the CORE schedule expects but that are absent in the recent window.
    Uncertain slots are reported separately and never counted as missing. Holidays and daylight-saving shifts
    can still appear as gaps because the calendar is inferred, not verified."""
    cfg = cfg or load_config()
    out = {"status": "unknown", "window_days": cfg["calendar"]["gap_window_days"][tf], "missing_bars": None,
           "missing_runs": None, "largest_runs": [], "uncertain_slots_absent": None,
           "calendar_basis": cfg["calendar"]["basis"], "calendar_verified": False,
           "note": "Inferred from the instrument's own history; not a verified calendar."}
    if not rows:
        out["status"] = "unavailable"
        return out
    if schedule == "infer":
        schedule = infer_schedule(rows, tf, cfg)
    if schedule is None:
        out["reason"] = "not enough history to infer the trading schedule"
        return out
    last = rows[-1][0]
    start = max(rows[0][0], last - out["window_days"] * DAY_MS)
    uncertain_absent = 0
    if tf == "D1":
        present = {(r[0] + 12 * HOUR_MS) // DAY_MS for r in rows}
        day, end = (start + 12 * HOUR_MS) // DAY_MS, (last + 12 * HOUR_MS) // DAY_MS
        sequence = []
        for d in range(day, end + 1):
            weekday = (d + 3) % 7                      # epoch day 0 was a Thursday
            if weekday in schedule["core"]:
                sequence.append((d, d in present))
            elif weekday in schedule["uncertain"] and d not in present:
                uncertain_absent += 1
        label = lambda d: datetime.fromtimestamp(d * DAY_MS / 1000.0, timezone.utc).date().isoformat()
    else:
        step = PERIOD_MS[tf]
        present = {r[0] for r in rows}
        t = -(-start // step) * step
        sequence = []
        while t <= last:
            slot = _slot(t, tf)
            if slot in schedule["core"]:
                sequence.append((t, t in present))
            elif slot in schedule["uncertain"] and t not in present:
                uncertain_absent += 1
            t += step
        label = _iso
    runs, current = [], None
    for key, ok in sequence:
        if ok:
            current = None
        elif current is None:
            current = [key, key, 1]
            runs.append(current)
        else:
            current[1] = key
            current[2] += 1
    out.update(status="completed", missing_bars=sum(r[2] for r in runs), missing_runs=len(runs),
               uncertain_slots_absent=uncertain_absent,
               largest_runs=[{"start": label(r[0]), "end": label(r[1]), "bars": r[2]}
                             for r in sorted(runs, key=lambda r: -r[2])[:5]])
    return out


# ----------------------------------------------------------------- analyze_asset
def horizon_label(tf, fast, slow):
    unit = PERIOD_MS[tf]
    if tf == "D1":
        text = lambda n: "%d daily bars (about %.0f trading weeks)" % (n, n / 5.0)
    else:
        text = lambda n: "%d bars = %.2f hours of bar time" % (n, n * unit / HOUR_MS)
    return {"fast_ema_bars": fast, "slow_ema_bars": slow, "fast_ema_span": text(fast), "slow_ema_span": text(slow),
            "note": "Each timeframe measures a different period; directions on different timeframes are not the same horizon."}


INDIVIDUAL_SCOPE = "individual_latest_completed_bar"
ALIGNED_SCOPE = "aligned_to_common_as_of"


def _analyze_rows(instrument, rows, quality, tf, source, cfg, freshness=None, gaps=None, scope=INDIVIDUAL_SCOPE, as_of_ms=None):
    """Calculation on already-prepared, already-completed rows. `status` is the CALCULATION status only; whether the
    data is current is `data_status` / `metrics_current`. Individual measurements use the timeframe's own latest bar."""
    spec = cfg["trend"]
    data_status = freshness["status"] if freshness else "not_assessed"
    out = {"skill": "analyze_asset", "instrument": instrument, "timeframe": tf, "source": source, "scope": scope,
           "status": "completed", "data_status": data_status, "metrics_current": False,
           "observations": len(rows), "direction": "unavailable", "metrics": {}, "evidence": [], "limitations": [],
           "horizon": horizon_label(tf, spec["fast_ema"], spec["slow_ema"]), "data_quality": quality,
           "freshness": freshness, "gaps": gaps, "close_basis": CLOSE_BASIS, "broker_session_close_verified": False,
           "last_bar_open_utc": _iso(rows[-1][0]) if rows else None,
           "last_bar_nominal_close_utc": _iso(rows[-1][0] + PERIOD_MS[tf]) if rows else None,
           "measurement_as_of_utc": _iso(rows[-1][0] + PERIOD_MS[tf]) if rows else None,
           "requested_as_of_utc": _iso(as_of_ms) if as_of_ms is not None else None}
    if len(rows) < spec["min_bars"]:
        out["status"] = "insufficient_data" if rows else "unavailable"
        out["limitations"].append("At least %d valid completed bars are required so the EMA seed no longer matters." % spec["min_bars"])
        return out
    closes = [r[4] for r in rows]
    last = closes[-1]
    ema_fast, ema_slow = _ema(closes, spec["fast_ema"]), _ema(closes, spec["slow_ema"])
    atr14, rsi14 = _atr(rows, 14), _rsi(closes, 14)
    out["direction"] = ("bullish" if ema_fast > ema_slow and last > ema_fast else
                        "bearish" if ema_fast < ema_slow and last < ema_fast else "mixed")
    out["timestamp_utc"] = out["last_bar_open_utc"]          # kept for compatibility: a bar OPEN time
    out["metrics"] = {"last_close": last, "ema20": ema_fast, "ema50": ema_slow, "atr14": atr14,
                      "atr14_pct": atr14 / last * 100.0, "rsi14": rsi14,
                      "return_20_bars_pct": (last / closes[-21] - 1.0) * 100.0,
                      "return_60_bars_pct": (last / closes[-61] - 1.0) * 100.0}
    out["atr14_pct_percentile"] = atr_percentile(rows, cfg)
    out["metrics_current"] = bool(scope == INDIVIDUAL_SCOPE and data_status == "fresh")
    if scope == ALIGNED_SCOPE:
        out["limitations"].append("These figures are cut to a common as-of for the combined verdict only. They are NOT this timeframe's latest measurements.")
    elif data_status == "not_assessed":
        out["limitations"].append("Freshness was not assessed (no snapshot time supplied); metrics are not confirmed current.")
    elif data_status != "fresh":
        out["limitations"].append("Data is %s (%s). These are the latest completed bars available, not a confirmed-current reading." % (data_status, freshness.get("reason")))
    out["evidence"].append("EMA%d is %s EMA%d and price is %s EMA%d." % (
        spec["fast_ema"], "above" if ema_fast > ema_slow else "below" if ema_fast < ema_slow else "equal to", spec["slow_ema"],
        "above" if last > ema_fast else "below" if last < ema_fast else "at", spec["fast_ema"]))
    out["evidence"].append("RSI(14) is %.1f; it is a momentum measure, not a standalone instruction." % rsi14)
    out["limitations"] += ["No broker spread, financing, news, order-book or fundamental inputs are included.",
                           "Direction is a descriptive EMA classification, not a prediction or recommendation.",
                           "Bar closes are nominal (open + period); broker session closes are not verified."]
    return out


def analyze_asset(instrument, bars, timeframe="H1", source="Ami local history", now_ms=None, as_of_ms=None, config=None):
    """Descriptive trend, momentum and volatility summary; not a trade signal.
    With now_ms it uses completed bars only and assesses freshness. With as_of_ms the bars are cut back and the
    result is labelled as a cut (never current)."""
    cfg = config or load_config()
    rows, quality = prepare_bars(bars)
    supported = timeframe in PERIOD_MS
    freshness = assess_freshness(rows, timeframe, now_ms, cfg) if (supported and now_ms is not None) else None
    if supported:
        rows, excluded = completed_only(rows, timeframe, now_ms=now_ms, as_of_ms=as_of_ms)
    else:
        excluded = 0
    quality["incomplete_bars_excluded"] = excluded
    gaps = find_gaps(rows, timeframe, cfg) if supported else None
    scope = ALIGNED_SCOPE if as_of_ms is not None else INDIVIDUAL_SCOPE
    result = _analyze_rows(instrument, rows, quality, timeframe, source, cfg, freshness, gaps, scope, as_of_ms)
    if as_of_ms is not None:
        result["scope"] = "cut_to_requested_as_of"
        result["metrics_current"] = False
    return result


# ----------------------------------------------------------------- analyze_timeframes
def analyze_timeframes(instrument, timeframe_bars, source="Ami local history", now_ms=None, required=None, config=None):
    """Each timeframe keeps its OWN latest completed-bar measurements and its own as-of (`timeframes`).
    A combined verdict is a separate step: it uses a common as-of built from completed bars (the earliest nominal
    close among required timeframes) and is REFUSED, with reasons, unless every required timeframe is fresh and
    computable. Aligned figures appear only in `aligned_snapshot`, and only when a verdict is produced."""
    cfg = config or load_config()
    frames = {str(tf).upper(): bars for tf, bars in (timeframe_bars or {}).items()}
    required = [str(x).upper() for x in (required or frames)]
    individual, closed_rows = {}, {}
    for tf, bars in frames.items():
        rows, quality = prepare_bars(bars)
        if tf not in PERIOD_MS:
            individual[tf] = {"skill": "analyze_asset", "instrument": instrument, "timeframe": tf, "status": "unavailable",
                              "data_status": "unavailable", "scope": INDIVIDUAL_SCOPE, "metrics_current": False,
                              "limitations": ["Unsupported timeframe: no bar length is defined."]}
            continue
        freshness = assess_freshness(rows, tf, now_ms, cfg)
        closed, excluded = completed_only(rows, tf, now_ms=now_ms)
        quality["incomplete_bars_excluded"] = excluded
        gaps = find_gaps(closed, tf, cfg)
        closed_rows[tf] = (closed, quality)
        individual[tf] = _analyze_rows(instrument, closed, quality, tf, source, cfg, freshness, gaps, INDIVIDUAL_SCOPE)
    for tf in required:
        individual.setdefault(tf, {"skill": "analyze_asset", "instrument": instrument, "timeframe": tf, "status": "unavailable",
                                   "data_status": "unavailable", "scope": INDIVIDUAL_SCOPE, "metrics_current": False,
                                   "limitations": ["No data supplied for this required timeframe."]})
    groups = {"fresh": [], "stale": [], "unknown": [], "unavailable": []}
    for tf, a in individual.items():
        ds = a.get("data_status")
        groups[ds if ds in groups else "unknown"].append(tf)
    available = [tf for tf, a in individual.items() if a.get("direction") not in (None, "unavailable")]
    result = {"skill": "analyze_timeframes", "instrument": instrument, "snapshot_utc": _iso(now_ms),
              "required_timeframes": required, "timeframes": individual,
              "timeframe_scope": "each timeframe shows its own latest completed-bar measurements and its own as-of",
              "available_timeframes": len(available), "available_timeframe_names": available,
              "fresh_timeframes": groups["fresh"], "stale_timeframes": groups["stale"],
              "unknown_timeframes": groups["unknown"], "unavailable_timeframes": groups["unavailable"],
              "horizons": {tf: a.get("horizon") for tf, a in individual.items() if a.get("horizon")},
              "horizon_warning": "Timeframe directions describe different horizons (e.g. 20/50 bars is hours on M15 and weeks on D1).",
              "as_of_rule": "common as-of = earliest nominal close among required timeframes; used only for the combined verdict",
              "close_basis": CLOSE_BASIS, "aligned_snapshot": None}
    reasons = []
    for tf in required:
        a = individual[tf]
        if a["data_status"] != "fresh":
            fr = a.get("freshness") or {}
            reasons.append("%s is %s%s" % (tf, a["data_status"], (": " + fr["reason"]) if fr.get("reason") else ""))
        elif a["status"] != "completed":
            reasons.append("%s analysis is %s" % (tf, a["status"]))
    closes = [closed_rows[tf][0][-1][0] + PERIOD_MS[tf] for tf in required if tf in closed_rows and closed_rows[tf][0]]
    if reasons or not closes:
        result.update(status="completed", combined_verdict_status="refused", alignment="refused",
                      refusal_reasons=reasons or ["no usable timeframe data"], common_as_of_utc=None,
                      directional_conflict=None,
                      combined_verdict_note="No combined verdict and no aligned figures are given because a required timeframe is not fresh.")
        return result
    as_of = min(closes)
    aligned = {}
    for tf in required:
        rows, quality = closed_rows[tf]
        cut, extra = completed_only(rows, tf, as_of_ms=as_of)
        q = dict(quality)
        q["excluded_by_common_as_of"] = extra
        aligned[tf] = _analyze_rows(instrument, cut, q, tf, source, cfg, individual[tf]["freshness"], None, ALIGNED_SCOPE, as_of)
    bad = [tf for tf, a in aligned.items() if a["status"] != "completed"]
    if bad:
        result.update(status="completed", combined_verdict_status="refused", alignment="refused",
                      refusal_reasons=["%s has too little history at the common as-of" % tf for tf in bad],
                      common_as_of_utc=None, directional_conflict=None)
        return result
    dirs = [aligned[tf]["direction"] for tf in required]
    bull, bear, mixed = dirs.count("bullish"), dirs.count("bearish"), dirs.count("mixed")
    if bull and bear:
        alignment = "conflicted"                     # only bullish versus bearish is a directional conflict
    elif bull and not mixed:
        alignment = "aligned_bullish"
    elif bear and not mixed:
        alignment = "aligned_bearish"
    elif mixed and not bull and not bear:
        alignment = "aligned_mixed"
    else:
        alignment = "partially_mixed"                # one direction plus 'mixed' timeframes; not a conflict
    result.update(status="completed", combined_verdict_status="produced", alignment=alignment,
                  directional_conflict=bool(bull and bear), direction_counts={"bullish": bull, "bearish": bear, "mixed": mixed},
                  common_as_of_utc=_iso(as_of),
                  aligned_snapshot={"scope": ALIGNED_SCOPE, "as_of_utc": _iso(as_of),
                                    "warning": "Aligned figures for the combined verdict only. Not the latest individual measurements.",
                                    "timeframes": {tf: {"direction": a["direction"], "last_bar_nominal_close_utc": a["last_bar_nominal_close_utc"],
                                                        "excluded_by_common_as_of": a["data_quality"]["excluded_by_common_as_of"]}
                                                   for tf, a in aligned.items()}})
    return result


# ----------------------------------------------------------------- analyze_sentiment (dormant)
def analyze_sentiment(instrument, provider_data=None, config=None):
    """Normalise explicit external sentiment; never manufacture it from price action.
    Thresholds come from config.json and are UNVALIDATED. No provider is connected."""
    spec = (config or load_config())["sentiment"]
    out = {"skill": "analyze_sentiment", "instrument": instrument, "status": "unavailable",
           "sentiment": "unavailable", "score": None, "source": None, "timestamp_utc": None,
           "confidence": None, "thresholds": {"bullish_above": spec["bullish_above"], "bearish_below": spec["bearish_below"],
                                              "score_range": [spec["score_min"], spec["score_max"]]},
           "thresholds_validated": bool(spec.get("validated", False)), "limitations": []}
    if not isinstance(provider_data, dict):
        out["limitations"].append("No external sentiment payload supplied; price action is not substituted for AI sentiment.")
        return out
    raw = provider_data.get("score", provider_data.get("sentiment_score"))
    label = provider_data.get("sentiment", provider_data.get("label"))
    try:
        score = float(raw) if raw is not None else None
    except (TypeError, ValueError):
        score = None
    if score is not None and not math.isfinite(score):
        score = None
    if score is not None:
        score = max(spec["score_min"], min(spec["score_max"], score))
        label = ("bullish" if score > spec["bullish_above"] else "bearish" if score < spec["bearish_below"] else "neutral")
    elif isinstance(label, str):
        label = label.strip().lower()
        if label not in ("bullish", "bearish", "neutral"):
            label = "unavailable"
    else:
        label = "unavailable"
    if score is None and label == "unavailable":
        out["limitations"].append("Provider payload contained no recognised score or sentiment label.")
        return out
    out.update({"status": "completed", "sentiment": label, "score": score,
                "source": provider_data.get("source", provider_data.get("provider", "unspecified external provider")),
                "timestamp_utc": provider_data.get("timestamp_utc", provider_data.get("timestamp")),
                "confidence": provider_data.get("confidence"), "provider_payload_id": provider_data.get("id")})
    out["limitations"] += ["External sentiment is an opinion and has not been validated as predictive.",
                           "Thresholds and score scale are unvalidated placeholders from config.json.",
                           "Provider timestamp freshness and look-ahead are not checked here."]
    return out


# ----------------------------------------------------------------- analyze_correlations
def _rank(values):
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i + 1
        while j < len(order) and values[order[j]] == values[order[i]]:
            j += 1
        rank = (i + 1 + j) / 2.0
        for k in range(i, j):
            ranks[order[k]] = rank
        i = j
    return ranks


def _pearson(x, y):
    n = len(x)
    if n < 2:
        return None
    mx, my = sum(x) / n, sum(y) / n
    dx, dy = [v - mx for v in x], [v - my for v in y]
    denom = math.sqrt(sum(v * v for v in dx) * sum(v * v for v in dy))
    return sum(a * b for a, b in zip(dx, dy)) / denom if denom else None


def _acf(values, lag):
    n = len(values)
    mean = sum(values) / n
    var = sum((v - mean) ** 2 for v in values)
    if var == 0 or lag >= n:
        return 0.0
    return sum((values[i] - mean) * (values[i + lag] - mean) for i in range(n - lag)) / var


def effective_sample_size(x, y, lags=10):
    """Bartlett-type n_eff = n / (1 + 2 * sum_k acf_x(k) * acf_y(k)), clamped to [1, n].
    Treats consecutive aligned returns as adjacent. Does not model volatility clustering."""
    n = len(x)
    if n < 3:
        return float(n)
    total = sum(_acf(x, k) * _acf(y, k) for k in range(1, min(lags, n - 1) + 1))
    return max(1.0, min(float(n), n / max(1e-9, 1.0 + 2.0 * total)))


def fisher_ci(r, n_eff, confidence=0.95):
    """Fisher z confidence interval for a Pearson correlation. None when n_eff <= 3 or r is unusable.
    EXPLORATORY: it assumes the (effective) observations are close to independent."""
    if r is None or n_eff is None or n_eff <= 3 or abs(r) >= 1.0:
        return None
    z = NormalDist().inv_cdf(0.5 + confidence / 2.0)
    centre, half = math.atanh(r), z / math.sqrt(n_eff - 3.0)
    return [math.tanh(centre - half), math.tanh(centre + half)]


def block_bootstrap_ci(x, y, block, resamples, confidence=0.95, seed=12345):
    """Moving-block bootstrap percentile interval for Pearson correlation. Resamples paired blocks so that
    short-range serial dependence and volatility clustering inside a block are kept. Deterministic for a seed.
    Slower than Fisher; off by default (config correlation.bootstrap_resamples = 0)."""
    import random
    n = len(x)
    if n < 2 * block or resamples < 50:
        return None
    rng = random.Random(seed)
    starts = n - block + 1
    draws = []
    per = -(-n // block)
    for _ in range(resamples):
        xs, ys = [], []
        for _ in range(per):
            s0 = rng.randrange(starts)
            xs.extend(x[s0:s0 + block])
            ys.extend(y[s0:s0 + block])
        r = _pearson(xs[:n], ys[:n])
        if r is not None:
            draws.append(r)
    if len(draws) < 50:
        return None
    draws.sort()
    lo = draws[int(((1 - confidence) / 2.0) * len(draws))]
    hi = draws[min(len(draws) - 1, int((1 - (1 - confidence) / 2.0) * len(draws)))]
    return [lo, hi]


def _reliability(n, n_eff, spec):
    warnings = []
    if n < spec["min_observations"]:
        warnings.append("fewer than %d aligned observations: insufficient" % spec["min_observations"])
        level = "insufficient"
    elif n_eff < spec["reliable_observations"]:
        warnings.append("effective sample %.0f is below %d: treat as low reliability" % (n_eff, spec["reliable_observations"]))
        level = "low"
    else:
        level = "adequate"
    if n >= 3 and n_eff < 0.7 * n:
        warnings.append("autocorrelation cuts the effective sample to %.0f of %d observations" % (n_eff, n))
    return level, warnings


FISHER_LIMITATION = ("Fisher interval with a Bartlett effective sample size. Exploratory: it does not model volatility clustering "
                     "and is probably too narrow for real return data. A moving-block bootstrap is the recommended check "
                     "(config correlation.bootstrap_resamples).")


def analyze_correlations(instrument_bars, lookback=None, min_observations=None, timeframe="H1", now_ms=None,
                         as_of_ms=None, config=None):
    """Descriptive pairwise correlations of exact-interval aligned returns, using each instrument's latest valid bars of
    THIS timeframe only (independent of any other timeframe's freshness). Not a signal, not a diversification test.
    Instruments whose data is not fresh are excluded and listed. Rolling values are exploratory only."""
    cfg = config or load_config()
    spec = dict(cfg["correlation"])
    if min_observations is not None:
        spec["min_observations"] = min_observations
    if lookback is not None:
        spec["rolling_window"] = lookback
    period = PERIOD_MS.get(timeframe)
    names = sorted(instrument_bars or {})
    excluded, prepared, last_close = {}, {}, {}
    for name in names:
        rows, quality = prepare_bars(instrument_bars[name])
        if period is not None and now_ms is not None:
            fr = assess_freshness(rows, timeframe, now_ms, cfg)
            if fr["status"] != "fresh":
                excluded[name] = "%s: %s" % (fr["status"], fr["reason"])
                continue
        if period is not None:
            rows, _ = completed_only(rows, timeframe, now_ms=now_ms)
        prepared[name] = rows
        if rows:
            last_close[name] = _iso(rows[-1][0] + (period or 0))
    step = period
    ends = [r[-1][0] + (step or 0) for r in prepared.values() if r]
    as_of = as_of_ms if as_of_ms is not None else (min(ends) if ends else None)
    series = {}
    for name, rows in prepared.items():
        if as_of is not None and step is not None:
            rows = [r for r in rows if r[0] + step <= as_of]
        # Key returns by both endpoints: equal end timestamps alone can hide different-duration returns.
        series[name] = {(rows[i - 1][0], rows[i][0]): rows[i][4] / rows[i - 1][4] - 1.0
                        for i in range(1, len(rows)) if rows[i - 1][4] > 0}
    used = sorted(series)
    n_pairs = len(used) * (len(used) - 1) // 2
    bonf_level = 1.0 - 0.05 / n_pairs if n_pairs else None
    z_adj = NormalDist().inv_cdf(1 - (0.05 / n_pairs) / 2.0) if n_pairs else None
    block = spec.get("bootstrap_block", {}).get(timeframe, 24)
    pairs = []
    for i, left in enumerate(used):
        for right in used[i + 1:]:
            intervals = sorted(set(series[left]) & set(series[right]))
            x, y = [series[left][t] for t in intervals], [series[right][t] for t in intervals]
            base = {"left": left, "right": right, "observations": len(x)}
            if len(x) < spec["min_observations"]:
                pairs.append(dict(base, status="insufficient_data", reliability="insufficient", pearson=None, spearman=None,
                                  effective_observations=None, ci=None, ci_bonferroni=None, ci_block_bootstrap=None,
                                  warnings=["fewer than %d aligned observations" % spec["min_observations"]],
                                  exploratory_rolling=None))
                continue
            r = _pearson(x, y)
            n_eff = effective_sample_size(x, y, spec["acf_lags"])
            level, warnings = _reliability(len(x), n_eff, spec)
            ci = fisher_ci(r, n_eff, spec["confidence"])
            ci_obj = {"method": "fisher_z_effective_n", "level": spec["confidence"], "interval": ci, "status": "exploratory",
                      "limitation": FISHER_LIMITATION} if ci else None
            bonf = None
            if r is not None and n_eff > 3 and z_adj and abs(r) < 1:
                half = z_adj / math.sqrt(n_eff - 3.0)
                bonf = {"method": "fisher_z_effective_n_bonferroni", "level": bonf_level, "pairs_tested": n_pairs,
                        "interval": [math.tanh(math.atanh(r) - half), math.tanh(math.atanh(r) + half)], "status": "exploratory"}
            boot = None
            if spec.get("bootstrap_resamples", 0) >= 50:
                interval = block_bootstrap_ci(x, y, block, int(spec["bootstrap_resamples"]), spec["confidence"])
                if interval:
                    boot = {"method": "moving_block_bootstrap", "level": spec["confidence"], "interval": interval,
                            "block_length": block, "resamples": int(spec["bootstrap_resamples"])}
            n_roll = min(int(spec["rolling_window"]), len(x))
            rolling = None
            if n_roll >= spec["min_observations"]:
                rr = _pearson(x[-n_roll:], y[-n_roll:])
                rolling = {"label": "EXPLORATORY: short-window value, not a signal; expect large noise",
                           "observations": n_roll, "pearson": rr,
                           "ci_naive": fisher_ci(rr, float(n_roll), spec["confidence"]),
                           "window_start_utc": _iso(intervals[-n_roll][0]), "window_end_utc": _iso(intervals[-1][1]),
                           "span_hours": round((intervals[-1][1] - intervals[-n_roll][0]) / HOUR_MS, 1)}
            pairs.append(dict(base, status="completed", reliability=level, pearson=r,
                              spearman=_pearson(_rank(x), _rank(y)), effective_observations=round(n_eff, 1),
                              ci=ci_obj, ci_bonferroni=bonf, ci_block_bootstrap=boot, warnings=warnings,
                              first_return_start_utc=_iso(intervals[0][0]), last_return_end_utc=_iso(intervals[-1][1]),
                              exploratory_rolling=rolling))
    status = "completed" if any(p["status"] == "completed" for p in pairs) else "insufficient_data"
    return {"skill": "analyze_correlations", "status": status, "timeframe": timeframe, "scope": "aligned_%s_returns" % timeframe,
            "scope_note": "Aligned to the earliest latest-close among the included instruments. Independent of other timeframes' freshness.",
            "as_of_utc": _iso(as_of), "snapshot_utc": _iso(now_ms), "instruments_used": used,
            "instrument_last_close_utc": last_close, "instruments_excluded": excluded, "pairs_tested": n_pairs,
            "bonferroni_level": bonf_level, "bonferroni_alpha": (0.05 / n_pairs) if n_pairs else None,
            "close_basis": CLOSE_BASIS,
            "method": "Pearson (Fisher interval, exploratory) and Spearman correlation of close-to-close returns with identical start and end timestamps",
            "pairs": pairs,
            "limitations": ["Correlation is not causation and is not a test of diversification or of a trading opportunity.",
                            "Returns with different start or end timestamps are excluded; no forward filling is used.",
                            FISHER_LIMITATION,
                            "%d pairs are examined at once; some large values are expected by chance. The Bonferroni interval has a stated level of %s." % (
                                n_pairs, ("%.4f" % bonf_level) if bonf_level else "n/a"),
                            "Rolling values use the latest aligned observations, not a fixed calendar span, and are exploratory only.",
                            "Correlations must not be used to rank strategies, select candidates or change paper trading."]}
