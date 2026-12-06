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


# ----------------------------------------------------------------- trading calendar (empirical)
def _slot(open_ms, tf):
    """Weekly slot of a bar. Intraday: (weekday, minute of day) of the open in UTC.
    D1: weekday of the trading date, taken as the date 12 hours after the open
    (so a Sunday 22:00 open is Monday's session) which is unaffected by a 21:00/22:00 DST shift."""
    if tf == "D1":
        return datetime.fromtimestamp((open_ms + 12 * HOUR_MS) / 1000.0, timezone.utc).weekday()
    d = datetime.fromtimestamp(open_ms / 1000.0, timezone.utc)
    return (d.weekday(), d.hour * 60 + d.minute)


def infer_schedule(rows, tf, cfg=None):
    """Infer which weekly slots an instrument normally trades from its OWN recent history.
    Returns None when there is too little history. This is NOT a broker-verified calendar."""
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
    core = {s for s, b in buckets.items() if len(b) / weeks_used >= cal["core_slot_frequency"]}
    return {"tf": tf, "weeks_used": int(weeks_used), "core": core, "basis": cal["basis"]}


def expected_latest_open(schedule, tf, now_ms, last_open):
    """Open time of the newest bar that should have closed by now_ms, per the inferred schedule."""
    if schedule is None:
        return None
    if tf == "D1":
        tod = last_open % DAY_MS
        t = ((now_ms - DAY_MS - tod) // DAY_MS) * DAY_MS + tod
        step = DAY_MS
    else:
        step = PERIOD_MS[tf]
        t = ((now_ms - step) // step) * step
    for _ in range(int(21 * DAY_MS / step) + 1):
        if _slot(t, tf) in schedule["core"]:
            return t
        t -= step
    return None


def _count_missing(schedule, tf, last_open, expected_open):
    step = DAY_MS if tf == "D1" else PERIOD_MS[tf]
    count, t = 0, expected_open
    while t > last_open and count < 100000:
        if _slot(t, tf) in schedule["core"]:
            count += 1
        t -= step
    return count


def assess_freshness(rows, tf, now_ms, cfg=None, schedule="infer"):
    """Explicit fresh / stale / unknown / unavailable verdict. `rows` must be cleaned bars.
    Only bars already closed at now_ms are considered."""
    cfg = cfg or load_config()
    period = PERIOD_MS[tf]
    closed, excluded = completed_only(rows, tf, now_ms=now_ms)
    out = {"status": "unavailable", "reason": None, "timeframe": tf, "snapshot_utc": _iso(now_ms),
           "last_bar_open_utc": None, "last_bar_close_utc": None, "age_hours": None,
           "expected_latest_bar_open_utc": None, "expected_latest_bar_close_utc": None,
           "missing_expected_bars": None, "grace_missing_bars": cfg["calendar"]["grace_missing_bars"][tf],
           "incomplete_bars_excluded": excluded, "calendar_basis": cfg["calendar"]["basis"],
           "calendar_verified": False, "schedule_weeks_used": None}
    if not closed:
        out["reason"] = "no completed bars" if now_ms is not None else "no bars"
        return out
    last_open = closed[-1][0]
    out["last_bar_open_utc"], out["last_bar_close_utc"] = _iso(last_open), _iso(last_open + period)
    if now_ms is None:
        out.update(status="unknown", reason="no snapshot time supplied; freshness cannot be judged")
        return out
    out["age_hours"] = round((now_ms - (last_open + period)) / HOUR_MS, 2)
    if schedule == "infer":
        schedule = infer_schedule(closed, tf, cfg)
    if schedule is None:
        out.update(status="unknown", reason="not enough history to infer the instrument's trading schedule")
        return out
    out["schedule_weeks_used"] = schedule["weeks_used"]
    expected = expected_latest_open(schedule, tf, now_ms, last_open)
    if expected is None:
        out.update(status="unknown", reason="no scheduled slot found in the last 21 days")
        return out
    out["expected_latest_bar_open_utc"], out["expected_latest_bar_close_utc"] = _iso(expected), _iso(expected + period)
    missing = 0 if last_open >= expected else _count_missing(schedule, tf, last_open, expected)
    out["missing_expected_bars"] = missing
    if missing > out["grace_missing_bars"]:
        out.update(status="stale", reason="%d expected bar(s) missing since the last bar (grace %d)" % (missing, out["grace_missing_bars"]))
    else:
        out.update(status="fresh", reason="last bar is at or within grace of the newest expected bar")
    return out


def find_gaps(rows, tf, cfg=None, schedule="infer"):
    """Expected-but-absent bars (or trading dates for D1) inside the recent window. Uses the
    inferred schedule, so holidays and daylight-saving shifts can appear as gaps."""
    cfg = cfg or load_config()
    out = {"status": "unknown", "window_days": cfg["calendar"]["gap_window_days"][tf], "missing_bars": None,
           "missing_runs": None, "largest_runs": [], "calendar_basis": cfg["calendar"]["basis"],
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
    if tf == "D1":
        present = {(r[0] + 12 * HOUR_MS) // DAY_MS for r in rows}
        day = (start + 12 * HOUR_MS) // DAY_MS
        end = (last + 12 * HOUR_MS) // DAY_MS
        # weekday of trading date d (days since epoch): epoch day 0 was a Thursday
        expected = [d for d in range(day, end + 1) if ((d + 3) % 7) in schedule["core"]]
        sequence = [(d, d in present) for d in expected]
        label = lambda d: datetime.fromtimestamp(d * DAY_MS / 1000.0, timezone.utc).date().isoformat()
    else:
        step = PERIOD_MS[tf]
        present = {r[0] for r in rows}
        t = -(-start // step) * step
        sequence = []
        while t <= last:
            if _slot(t, tf) in schedule["core"]:
                sequence.append((t, t in present))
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


def _analyze_rows(instrument, rows, quality, tf, source, cfg, now_ms=None, as_of_ms=None, freshness=None, gaps=None):
    spec = cfg["trend"]
    out = {"skill": "analyze_asset", "instrument": instrument, "timeframe": tf, "source": source,
           "status": "completed", "observations": len(rows), "direction": "unavailable", "metrics": {},
           "evidence": [], "limitations": [], "horizon": horizon_label(tf, spec["fast_ema"], spec["slow_ema"]),
           "data_quality": quality, "freshness": freshness, "gaps": gaps,
           "last_bar_open_utc": _iso(rows[-1][0]) if rows else None,
           "last_bar_close_utc": _iso(rows[-1][0] + PERIOD_MS[tf]) if rows else None,
           "as_of_utc": _iso(as_of_ms) if as_of_ms is not None else None, "metrics_current": False}
    if len(rows) < spec["min_bars"]:
        out["status"] = "insufficient_data"
        out["limitations"].append("At least %d valid completed bars are required so the EMA seed no longer matters." % spec["min_bars"])
        return out
    closes = [r[4] for r in rows]
    last = closes[-1]
    ema_fast, ema_slow = _ema(closes, spec["fast_ema"]), _ema(closes, spec["slow_ema"])
    atr14, rsi14 = _atr(rows, 14), _rsi(closes, 14)
    ret20 = last / closes[-21] - 1.0
    ret60 = last / closes[-61] - 1.0
    out["direction"] = ("bullish" if ema_fast > ema_slow and last > ema_fast else
                        "bearish" if ema_fast < ema_slow and last < ema_fast else "mixed")
    out["timestamp_utc"] = out["last_bar_open_utc"]          # kept for compatibility: this is a bar OPEN time
    out["metrics"] = {"last_close": last, "ema20": ema_fast, "ema50": ema_slow, "atr14": atr14,
                      "atr14_pct": atr14 / last * 100.0, "rsi14": rsi14,
                      "return_20_bars_pct": ret20 * 100.0, "return_60_bars_pct": ret60 * 100.0}
    out["atr14_pct_percentile"] = atr_percentile(rows, cfg)
    fresh = freshness is not None and freshness.get("status") == "fresh"
    cut = as_of_ms is not None and rows[-1][0] + PERIOD_MS[tf] < as_of_ms
    out["metrics_current"] = bool(fresh)
    if freshness is None:
        out["limitations"].append("Freshness was not assessed (no snapshot time supplied); metrics are not confirmed current.")
    elif freshness.get("status") != "fresh":
        out["status"] = "stale" if freshness.get("status") == "stale" else "freshness_%s" % freshness.get("status")
        out["limitations"].append("Data is not confirmed current (%s). ATR%% and all other metrics describe the as-of time, not now." % freshness.get("reason"))
    out["evidence"].append("EMA%d is %s EMA%d and price is %s EMA%d." % (
        spec["fast_ema"], "above" if ema_fast > ema_slow else "below" if ema_fast < ema_slow else "equal to", spec["slow_ema"],
        "above" if last > ema_fast else "below" if last < ema_fast else "at", spec["fast_ema"]))
    out["evidence"].append("RSI(14) is %.1f; it is a momentum measure, not a standalone instruction." % rsi14)
    out["limitations"] += ["No broker spread, financing, news, order-book or fundamental inputs are included.",
                           "Direction is a descriptive EMA classification, not a prediction or recommendation."]
    if cut:
        out["limitations"].append("Bars were cut back to the common as-of; this timeframe has fresher data that is deliberately excluded.")
    return out


def analyze_asset(instrument, bars, timeframe="H1", source="Ami local history", now_ms=None, as_of_ms=None, config=None):
    """Descriptive trend, momentum and volatility summary; not a trade signal.
    Pass now_ms (snapshot time, UTC ms) to enable completed-bar filtering and freshness checks."""
    cfg = config or load_config()
    rows, quality = prepare_bars(bars)
    freshness = assess_freshness(rows, timeframe, now_ms, cfg) if (timeframe in PERIOD_MS and now_ms is not None) else None
    rows, excluded = completed_only(rows, timeframe, now_ms=now_ms, as_of_ms=as_of_ms) if timeframe in PERIOD_MS else (rows, 0)
    quality["incomplete_bars_excluded"] = excluded
    gaps = find_gaps(rows, timeframe, cfg) if timeframe in PERIOD_MS else None
    return _analyze_rows(instrument, rows, quality, timeframe, source, cfg, now_ms, as_of_ms, freshness, gaps)


# ----------------------------------------------------------------- analyze_timeframes
def analyze_timeframes(instrument, timeframe_bars, source="Ami local history", now_ms=None, required=None, config=None):
    """Compare timeframes at ONE common as-of time built from completed bars only.
    Refuses a combined verdict when any required timeframe is stale, unknown or unavailable."""
    cfg = config or load_config()
    frames = {str(tf).upper(): bars for tf, bars in (timeframe_bars or {}).items()}
    prepared = {}
    for tf, bars in frames.items():
        rows, quality = prepare_bars(bars)
        if tf not in PERIOD_MS:
            prepared[tf] = None
            continue
        freshness = assess_freshness(rows, tf, now_ms, cfg)
        closed, excluded = completed_only(rows, tf, now_ms=now_ms)
        quality["incomplete_bars_excluded"] = excluded
        prepared[tf] = {"rows": closed, "quality": quality, "freshness": freshness}
    required = [str(x).upper() for x in (required or frames)]
    closes = [p["rows"][-1][0] + PERIOD_MS[tf] for tf, p in prepared.items()
              if p and p["rows"] and tf in required]
    as_of = min(closes) if closes else None
    analyses = {}
    for tf, p in prepared.items():
        if p is None:
            analyses[tf] = {"skill": "analyze_asset", "instrument": instrument, "timeframe": tf, "status": "unavailable",
                            "limitations": ["Unsupported timeframe: no bar length is defined."]}
            continue
        cut, extra = completed_only(p["rows"], tf, as_of_ms=as_of)
        quality = dict(p["quality"])
        quality["excluded_by_common_as_of"] = extra
        gaps = find_gaps(p["rows"], tf, cfg)
        analyses[tf] = _analyze_rows(instrument, cut, quality, tf, source, cfg, now_ms, as_of, p["freshness"], gaps)
        if extra:
            analyses[tf]["metrics_current"] = False
    reasons = []
    for tf in required:
        a = analyses.get(tf)
        if a is None:
            reasons.append("%s: no data supplied" % tf)
        elif a["status"] != "completed":
            fr = a.get("freshness") or {}
            reasons.append("%s: %s (%s)" % (tf, a["status"], fr.get("reason") or "; ".join(a.get("limitations", []))[:120]))
    usable = [a for a in analyses.values() if a["status"] in ("completed", "stale") or a["status"].startswith("freshness_")]
    result = {"skill": "analyze_timeframes", "instrument": instrument, "common_as_of_utc": _iso(as_of),
              "as_of_rule": "earliest last-bar CLOSE among required timeframes; later bars excluded; no forward fill",
              "snapshot_utc": _iso(now_ms), "required_timeframes": required, "timeframes": analyses,
              "available_timeframes": len([a for a in analyses.values() if a.get("direction") not in (None, "unavailable")]),
              "horizons": {tf: a.get("horizon") for tf, a in analyses.items() if a.get("horizon")},
              "horizon_warning": "Timeframe directions describe different horizons (e.g. 20/50 bars is hours on M15 and weeks on D1)."}
    if reasons or not closes:
        result.update(status="refused", alignment="refused", refusal_reasons=reasons or ["no usable timeframe data"],
                      directional_conflict=None)
        return result
    dirs = [analyses[tf]["direction"] for tf in required]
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
    result.update(status="completed", alignment=alignment, directional_conflict=bool(bull and bear),
                  direction_counts={"bullish": bull, "bearish": bear, "mixed": mixed})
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
    """Fisher z confidence interval for a Pearson correlation. None when n_eff <= 3 or r is unusable."""
    if r is None or n_eff is None or n_eff <= 3 or abs(r) >= 1.0:
        return None
    z = NormalDist().inv_cdf(0.5 + confidence / 2.0)
    centre, half = math.atanh(r), z / math.sqrt(n_eff - 3.0)
    return [math.tanh(centre - half), math.tanh(centre + half)]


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


def analyze_correlations(instrument_bars, lookback=None, min_observations=None, timeframe="H1", now_ms=None,
                         as_of_ms=None, config=None):
    """Descriptive pairwise correlations of exact-interval aligned returns. Not a signal and not a
    diversification test. Rolling values are exploratory only."""
    cfg = config or load_config()
    spec = dict(cfg["correlation"])
    if min_observations is not None:
        spec["min_observations"] = min_observations
    if lookback is not None:
        spec["rolling_window"] = lookback
    period = PERIOD_MS.get(timeframe)
    names = sorted(instrument_bars or {})
    excluded, prepared = {}, {}
    for name in names:
        rows, quality = prepare_bars(instrument_bars[name])
        if period is not None and now_ms is not None:
            fr = assess_freshness(rows, timeframe, now_ms, cfg)
            if fr["status"] != "fresh":
                excluded[name] = "%s: %s" % (fr["status"], fr["reason"])
                continue
        if period is not None:
            rows, _ = completed_only(rows, timeframe, now_ms=now_ms)
        prepared[name] = (rows, quality)
    step = period
    ends = [r[-1][0] + (step or 0) for r, _ in prepared.values() if r]
    as_of = as_of_ms if as_of_ms is not None else (min(ends) if ends else None)
    series = {}
    for name, (rows, quality) in prepared.items():
        if as_of is not None and step is not None:
            rows = [r for r in rows if r[0] + step <= as_of]
        # Key returns by both endpoints: equal end timestamps alone can hide different-duration returns.
        series[name] = {(rows[i - 1][0], rows[i][0]): rows[i][4] / rows[i - 1][4] - 1.0
                        for i in range(1, len(rows)) if rows[i - 1][4] > 0}
    used = sorted(series)
    n_pairs = len(used) * (len(used) - 1) // 2
    z_adj = NormalDist().inv_cdf(1 - (0.05 / n_pairs) / 2.0) if n_pairs else None
    pairs = []
    for i, left in enumerate(used):
        for right in used[i + 1:]:
            intervals = sorted(set(series[left]) & set(series[right]))
            x, y = [series[left][t] for t in intervals], [series[right][t] for t in intervals]
            base = {"left": left, "right": right, "observations": len(x)}
            if len(x) < spec["min_observations"]:
                pairs.append(dict(base, status="insufficient_data", reliability="insufficient", pearson=None, spearman=None,
                                  effective_observations=None, ci95=None, warnings=["fewer than %d aligned observations" % spec["min_observations"]],
                                  exploratory_rolling=None))
                continue
            r = _pearson(x, y)
            n_eff = effective_sample_size(x, y, spec["acf_lags"])
            level, warnings = _reliability(len(x), n_eff, spec)
            ci = fisher_ci(r, n_eff, spec["confidence"])
            ci_adj = None
            if r is not None and n_eff > 3 and z_adj and abs(r) < 1:
                half = z_adj / math.sqrt(n_eff - 3.0)
                ci_adj = [math.tanh(math.atanh(r) - half), math.tanh(math.atanh(r) + half)]
            n_roll = min(int(spec["rolling_window"]), len(x))
            rolling = None
            if n_roll >= spec["min_observations"]:
                rr = _pearson(x[-n_roll:], y[-n_roll:])
                rolling = {"label": "EXPLORATORY: short-window value, not a signal; expect large noise",
                           "observations": n_roll, "pearson": rr,
                           "ci95_naive": fisher_ci(rr, float(n_roll), spec["confidence"]),
                           "window_start_utc": _iso(intervals[-n_roll][0]), "window_end_utc": _iso(intervals[-1][1]),
                           "span_hours": round((intervals[-1][1] - intervals[-n_roll][0]) / HOUR_MS, 1)}
            pairs.append(dict(base, status="completed", reliability=level, pearson=r,
                              spearman=_pearson(_rank(x), _rank(y)), effective_observations=round(n_eff, 1),
                              ci95=ci, ci95_multiple_comparison_adjusted=ci_adj, warnings=warnings,
                              first_return_start_utc=_iso(intervals[0][0]), last_return_end_utc=_iso(intervals[-1][1]),
                              exploratory_rolling=rolling))
    status = "completed" if any(p["status"] == "completed" for p in pairs) else "insufficient_data"
    return {"skill": "analyze_correlations", "status": status, "timeframe": timeframe,
            "as_of_utc": _iso(as_of), "snapshot_utc": _iso(now_ms), "instruments_used": used,
            "instruments_excluded": excluded, "pairs_tested": n_pairs,
            "bonferroni_alpha": (0.05 / n_pairs) if n_pairs else None,
            "method": "Pearson (with Fisher interval) and Spearman correlation of close-to-close returns with identical start and end timestamps",
            "pairs": pairs,
            "limitations": ["Correlation is not causation and is not a test of diversification or of a trading opportunity.",
                            "Returns with different start or end timestamps are excluded; no forward filling is used.",
                            spec["ci_note"],
                            "%d pairs are examined at once; some large values are expected by chance, so use the multiple-comparison-adjusted interval when one pair stands out." % n_pairs,
                            "Rolling values use the latest aligned observations, not a fixed calendar span, and are exploratory only.",
                            "Correlations must not be used to rank strategies, select candidates or change paper trading."]}
