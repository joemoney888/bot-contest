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
