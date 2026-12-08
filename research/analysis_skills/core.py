"""Pure, read-only analysis functions for Ami.

Bars may be dictionaries with timestamp/time/t and OHLCV keys, or six-element
rows (timestamp_ms, open, high, low, close, volume). No look-ahead or fill-forward.
"""
from datetime import datetime, timezone
import math


def _timestamp(value):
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


def _bars(data):
    rows = []
    for item in data or []:
        if isinstance(item, dict):
            t = item.get("timestamp", item.get("time", item.get("t", item.get("date"))))
            o, h = item.get("open", item.get("o")), item.get("high", item.get("h"))
            low, c = item.get("low", item.get("l")), item.get("close", item.get("c"))
            v = item.get("volume", item.get("v", 0))
        else:
            if len(item) < 5:
                continue
            t, o, h, low, c = item[:5]
            v = item[5] if len(item) > 5 else 0
        try:
            row = (_timestamp(t), float(o), float(h), float(low), float(c), float(v or 0))
        except (TypeError, ValueError, OverflowError):
            continue
        if all(math.isfinite(x) for x in row[1:5]) and min(row[1:5]) > 0:
            rows.append(row)
    by_time = {r[0]: r for r in rows}
    return [by_time[t] for t in sorted(by_time)]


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


def _atr(rows, period=14):
    """Wilder ATR, seeded with the first period's simple average true range."""
    if len(rows) < period + 1:
        return None
    true_ranges = [
        max(cur[2] - cur[3], abs(cur[2] - prev[4]), abs(cur[3] - prev[4]))
        for prev, cur in zip(rows[:-1], rows[1:])
    ]
    value = sum(true_ranges[:period]) / period
    for tr in true_ranges[period:]:
        value = ((period - 1) * value + tr) / period
    return value


def analyze_asset(instrument, bars, timeframe="H1", source="Ami local history"):
    """Descriptive trend, momentum and volatility summary; not a trade signal."""
    rows = _bars(bars)
    out = {"skill":"analyze_asset","instrument":instrument,"timeframe":timeframe,
           "source":source,"status":"completed","observations":len(rows),
           "direction":"unavailable","metrics":{},"evidence":[],"limitations":[]}
    if len(rows) < 60:
        out["status"] = "insufficient_data"
        out["limitations"].append("At least 60 valid bars are required for the baseline EMA and momentum summary.")
        return out
    closes = [r[4] for r in rows]
    last = closes[-1]
    ema20, ema50 = _ema(closes, 20), _ema(closes, 50)
    atr14, rsi14 = _atr(rows, 14), _rsi(closes, 14)
    ret20 = last / closes[-21] - 1.0 if closes[-21] else None
    ret60 = last / closes[-61] - 1.0 if len(closes) >= 61 and closes[-61] else None
    out["direction"] = "bullish" if ema20 > ema50 and last > ema20 else "bearish" if ema20 < ema50 and last < ema20 else "mixed"
    out["timestamp_utc"] = datetime.fromtimestamp(rows[-1][0] / 1000, timezone.utc).isoformat()
    out["metrics"] = {"last_close":last,"ema20":ema20,"ema50":ema50,"atr14":atr14,
        "atr14_pct":atr14 / last * 100.0 if atr14 is not None else None,"rsi14":rsi14,
        "return_20_bars_pct":ret20 * 100.0 if ret20 is not None else None,
        "return_60_bars_pct":ret60 * 100.0 if ret60 is not None else None}
    out["evidence"].append("EMA20 is %s EMA50 and price is %s EMA20." % (
        "above" if ema20 > ema50 else "below" if ema20 < ema50 else "equal to",
        "above" if last > ema20 else "below" if last < ema20 else "at"))
    if rsi14 is not None:
        out["evidence"].append("RSI(14) is %.1f; it is a momentum measure, not a standalone instruction." % rsi14)
    out["limitations"] += ["No broker spread, financing, news, order-book or fundamental inputs are included.",
        "Direction is a descriptive EMA classification, not a prediction or recommendation."]
    return out


def analyze_timeframes(instrument, timeframe_bars, source="Ami local history"):
    analyses = {str(tf):analyze_asset(instrument, bars, str(tf), source)
                for tf, bars in (timeframe_bars or {}).items()}
    available = [x for x in analyses.values() if x["status"] == "completed"]
    dirs = [x["direction"] for x in available]
    if not available:
        alignment = "unavailable"
    elif all(x == "bullish" for x in dirs):
        alignment = "aligned_bullish"
    elif all(x == "bearish" for x in dirs):
        alignment = "aligned_bearish"
    elif len(set(dirs)) == 1:
        alignment = "aligned_mixed"
    else:
        alignment = "conflicted"
    return {"skill":"analyze_timeframes","instrument":instrument,
        "status":"completed" if available else "insufficient_data","alignment":alignment,
        "timeframes":analyses,"available_timeframes":len(available),
        "limitations":["Timeframes are compared as supplied; bars are not resampled and missing candles are not inferred."]}


def analyze_sentiment(instrument, provider_data=None):
    """Normalise explicit external sentiment; never manufacture it from price action."""
    out = {"skill":"analyze_sentiment","instrument":instrument,"status":"unavailable",
        "sentiment":"unavailable","score":None,"source":None,"timestamp_utc":None,
        "confidence":None,"limitations":[]}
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
        score = max(-100.0, min(100.0, score))
        label = "bullish" if score > 15 else "bearish" if score < -15 else "neutral"
    elif isinstance(label, str):
        label = label.strip().lower()
        if label not in ("bullish","bearish","neutral"):
            label = "unavailable"
    else:
        label = "unavailable"
    if score is None and label == "unavailable":
        out["limitations"].append("Provider payload contained no recognised score or sentiment label.")
        return out
    out.update({"status":"completed","sentiment":label,"score":score,
        "source":provider_data.get("source",provider_data.get("provider","unspecified external provider")),
        "timestamp_utc":provider_data.get("timestamp_utc",provider_data.get("timestamp")),
        "confidence":provider_data.get("confidence"),"provider_payload_id":provider_data.get("id")})
    out["limitations"].append("External sentiment is an opinion and has not been validated as predictive.")
    return out


def _rank(values):
    order = sorted(range(len(values)), key=lambda i:values[i])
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
    mx, my = sum(x)/n, sum(y)/n
    dx, dy = [v-mx for v in x], [v-my for v in y]
    denom = math.sqrt(sum(v*v for v in dx) * sum(v*v for v in dy))
    return sum(a*b for a,b in zip(dx,dy))/denom if denom else None


def analyze_correlations(instrument_bars, lookback=60, min_observations=20):
    """Pairwise Pearson/Spearman correlations of exact-timestamp aligned returns."""
    names = sorted(instrument_bars or {})
    series = {}
    for name in names:
        rows = _bars(instrument_bars[name])
        # Key returns by both endpoints: equal end timestamps alone can hide
        # different-duration returns when one instrument has missing bars.
        series[name] = {
            (rows[i-1][0], rows[i][0]): rows[i][4] / rows[i-1][4] - 1.0
            for i in range(1, len(rows)) if rows[i-1][4] > 0
        }
    pairs = []
    for i, left in enumerate(names):
        for right in names[i+1:]:
            intervals = sorted(set(series[left]) & set(series[right]))
            x, y = [series[left][t] for t in intervals], [series[right][t] for t in intervals]
            if len(x) < min_observations:
                pairs.append({"left":left,"right":right,"observations":len(x),"status":"insufficient_data",
                    "pearson":None,"spearman":None,"rolling_pearson":None})
                continue
            n = min(int(lookback),len(x))
            pairs.append({"left":left,"right":right,"observations":len(x),"status":"completed",
                "pearson":_pearson(x,y),"spearman":_pearson(_rank(x),_rank(y)),
                "rolling_lookback":n,"rolling_pearson":_pearson(x[-n:],y[-n:]) if n >= min_observations else None})
    return {"skill":"analyze_correlations","status":"completed" if pairs else "insufficient_data",
        "method":"Pearson and Spearman correlation of close-to-close returns with identical start and end timestamps",
        "pairs":pairs,"limitations":["Correlation is not causation.",
        "Returns with different start or end timestamps are excluded; no forward filling is used.",
        "Rolling correlation uses recent aligned observations, not a fixed calendar duration."]}

# ----------------------------------------------------------------- freshness support (read-only)
import json as _fresh_json
import os as _fresh_os

FRESHNESS_CONFIG_PATH = _fresh_os.path.join(_fresh_os.path.dirname(_fresh_os.path.abspath(__file__)), "config.json")
HOUR_MS = 3600000
DAY_MS = 86400000
WEEK_MS = 7 * DAY_MS
PERIOD_MS = {"M15": 900000, "H1": HOUR_MS, "D1": DAY_MS}


def load_config(path=None, overrides=None):
    target = path or FRESHNESS_CONFIG_PATH
    with open(target, encoding="utf-8") as handle:
        cfg = _fresh_json.load(handle)
    if overrides:
        cfg.update(overrides)
    return cfg


def _iso(ms):
    return datetime.fromtimestamp(ms / 1000.0, timezone.utc).isoformat() if ms is not None else None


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

