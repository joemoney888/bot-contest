import sys, os
from datetime import datetime, timedelta, timezone
import pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "bots", "claude"))
import claude_bots as cb
import indicators as ind

UTC = timezone.utc
def bar(t, o, h, l, c): return {"t": t, "o": o, "h": h, "l": l, "c": c}


def test_indicators_basic():
    assert ind.ema([1, 1, 1], 20) == [1, 1, 1]
    bars = [bar(datetime(2026, 12, 1, tzinfo=UTC) + timedelta(minutes=15 * i), 10, 11, 9, 10) for i in range(20)]
    assert ind.atr_wilder(bars, 14)[13] == 2 and ind.atr_wilder(bars, 14)[12] is None
    cl = ind.closed_bars(bars, bars[5]["t"] + timedelta(minutes=15), 15)
    assert len(cl) == 6


def test_trendbar_decoding():
    b = ind.bar_from_trendbar({"low": 126000000, "deltaOpen": 20000, "deltaHigh": 50000, "deltaClose": 30000, "utcTimestampInMinutes": 29000000})
    assert (b["l"], b["o"], b["h"], b["c"]) == (1260.0, 1260.2, 1260.5, 1260.3)


# ---------------- A: London winter day (UTC = London)
def a_day(break_close=1.2630, fail_close=1.2615, range_h=1.2620):
    d0 = datetime(2026, 12, 1, tzinfo=UTC)                      # Tuesday
    bars = []
    for i in range(29):                                          # 00:00 .. 07:00 bars (07:00 bar is inside the range, not part of it)
        h = range_h if i == 0 else 1.2605
        l = 1.2590 if i == 0 else 1.2595
        bars.append(bar(d0 + timedelta(minutes=15 * i), 1.2600, h, l, 1.2600))
    bars.append(bar(d0 + timedelta(hours=7, minutes=15), 1.2600, 1.2635, 1.2600, break_close))   # break bar
    bars.append(bar(d0 + timedelta(hours=7, minutes=30), break_close, break_close, 1.2610, fail_close))  # failure bar
    return bars

def test_a_signal_and_finalize():
    bars = a_day()
    now = datetime(2026, 12, 1, 7, 46, tzinfo=UTC)
    s = cb.decide_a(bars, now)
    assert s and s["side"] == "SELL" and s["bot"] == "Claude-A-v1" and s["extreme"] == 1.2635
    f = cb.finalize_a(s, 1.2615)
    assert f["stop_distance"] == pytest.approx(0.0023) and f["target_distance"] == pytest.approx(0.0025)   # target capped at the far edge
    assert cb.finalize_a(s, 1.2595) is None                      # room to the far edge under 1R: skip

def test_a_no_signal_cases():
    bars = a_day()
    assert cb.decide_a(bars, datetime(2026, 12, 1, 8, 5, tzinfo=UTC)) is None          # trigger bar no longer fresh
    assert cb.decide_a(bars, datetime(2026, 12, 1, 7, 31, tzinfo=UTC)) is None         # failure bar not closed yet
    assert cb.decide_a(a_day(fail_close=1.2628), datetime(2026, 12, 1, 7, 46, tzinfo=UTC)) is None   # still beyond the range: no failure
    assert cb.decide_a(a_day(break_close=1.2615, fail_close=1.2610), datetime(2026, 12, 1, 7, 46, tzinfo=UTC)) is None  # never broke out
    assert cb.decide_a(a_day(range_h=1.2593), datetime(2026, 12, 1, 7, 46, tzinfo=UTC)) is None     # range under 15 pips
    later = a_day() + [bar(datetime(2026, 12, 1, 7, 45, tzinfo=UTC), 1.2615, 1.2616, 1.2610, 1.2612)]
    assert cb.decide_a(later, datetime(2026, 12, 1, 8, 1, tzinfo=UTC)) is None         # latest bar is not the failure bar


# ---------------- B: gold stretch (London winter, Tuesday 10:15 close)
def b_series(last, n=300):
    end = datetime(2026, 12, 1, 10, 0, tzinfo=UTC)
    bars = []
    for i in range(n - 1):
        t = end - timedelta(minutes=15 * (n - 1 - i))
        c = 1900 + (0.5 if i % 2 else -0.5)
        bars.append(bar(t, c, c + 1, c - 1, c))
    bars.append(dict(last, t=end))
    return bars

STRETCH = {"o": 1900, "h": 1908.5, "l": 1899.5, "c": 1908}
NOW_B = datetime(2026, 12, 1, 10, 16, tzinfo=UTC)

def test_b_signal_and_finalize():
    s = cb.decide_b(b_series(STRETCH), NOW_B)
    assert s and s["side"] == "SELL" and s["bot"] == "Claude-B-v1"
    f = cb.finalize_b(s, 1908)
    assert f["stop_distance"] == pytest.approx(max(1.5 * s["atr"], 6.0)) and f["target_distance"] == pytest.approx(1908 - s["target_price"])
    assert cb.finalize_b(s, 1903) is None                        # target nearer than 1R

def test_b_buy_side_and_guards():
    down = {"o": 1900, "h": 1900.5, "l": 1891.5, "c": 1892}
    assert cb.decide_b(b_series(down), NOW_B)["side"] == "BUY"
    assert cb.decide_b(b_series(STRETCH), NOW_B, entries_today=2) is None
    assert cb.decide_b(b_series(STRETCH), datetime(2026, 12, 1, 10, 40, tzinfo=UTC)) is None          # stale
    assert cb.decide_b(b_series({"o": 1900, "h": 1903, "l": 1899, "c": 1902}), NOW_B) is None         # no stretch
    spike = {"o": 1900, "h": 1925, "l": 1899.5, "c": 1908}
    assert cb.decide_b(b_series(spike), NOW_B) is None                                                  # news spike bar (TR >= 4 ATR)
    assert cb.decide_b(b_series(STRETCH, n=100), NOW_B) is None                                         # not enough history

def test_b_not_a_repeat_of_a_stretched_run():
    bars = b_series(STRETCH)
    prev = bars[-2]; prev.update(o=1900, h=1908, l=1899.5, c=1907.5)           # previous bar also stretched the same way
    assert cb.decide_b(bars, NOW_B) is None


# ---------------- C: Nasdaq gap fade (New York winter: 09:30 NY = 14:30 UTC)
def c_series(open_=26100.0, close=26080.0, p0=26000.0, today=(2026, 12, 2)):
    y, m, d = today
    t0 = datetime(y, m, d, 14, 30, tzinfo=UTC)
    prev_open = datetime(2026, 12, 1, 20, 55, tzinfo=UTC)               # 15:55 NY the day before (a Tuesday)
    return [bar(prev_open, p0 - 1, p0 + 1, p0 - 2, p0), bar(prev_open + timedelta(minutes=5), p0, p0 + 50, p0 - 1, p0 + 40),
            bar(t0, open_, open_ + 5, min(open_, close) - 5, close)]

NOW_C = datetime(2026, 12, 2, 14, 36, tzinfo=UTC)

def test_c_signal_and_finalize():
    s = cb.decide_c(c_series(), NOW_C)
    assert s and s["side"] == "SELL" and s["p0"] == 26000.0           # the 16:00 bar is ignored
    f = cb.finalize_c(s, 26080)
    assert f["stop_distance"] == pytest.approx(78.24) and f["target_distance"] == pytest.approx(80)
    assert cb.finalize_c(s, 26050) is None                               # target under 1R away

def test_c_gap_down_buys():
    s = cb.decide_c(c_series(open_=25890.0, close=25910.0), NOW_C)
    assert s["side"] == "BUY"

def test_c_no_signal_cases():
    assert cb.decide_c(c_series(open_=26050.0, close=26040.0), NOW_C) is None              # gap 0.19%
    assert cb.decide_c(c_series(open_=26100.0, close=26120.0), NOW_C) is None              # no fade-side confirmation
    assert cb.decide_c(c_series(), datetime(2026, 12, 2, 14, 56, tzinfo=UTC)) is None      # too late (after 09:50)
    # day after a holiday (Mon 4 Jan 2027: the previous business day, Fri 1 Jan, is a holiday)
    t = datetime(2027, 1, 4, 14, 30, tzinfo=UTC)
    bars = [bar(datetime(2026, 12, 31, 20, 55, tzinfo=UTC), 25999, 26001, 25998, 26000), bar(t, 26100, 26105, 26070, 26080)]
    assert cb.decide_c(bars, datetime(2027, 1, 4, 14, 36, tzinfo=UTC)) is None
