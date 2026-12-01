import asyncio, os, sys
from datetime import datetime, timedelta, timezone
import pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "bots", "chatgpt"))
import chatgpt_bots as g
import bot_run
from registry import REGISTRY
from test_bot_run import Link, spot

UTC = timezone.utc
def bar(t, o, h, l, c): return {"t": t, "o": o, "h": h, "l": l, "c": c}


# ---------------- A
def a_series(n=260, end=datetime(2026, 12, 1, 9, 30, tzinfo=UTC)):
    """Noise history; last five bars (k=4..0): flat anchor, one bar AGAINST the move, then three clean up-bodies.
    Bar -2's own window has only two up-bodies, so the last bar is the day's first qualifying bar."""
    tail = {4: (1.2600, 1.2601, 1.2599, 1.2600), 3: (1.2601, 1.2602, 1.2599, 1.2600),
            2: (1.2600, 1.2608, 1.2599, 1.2607), 1: (1.2607, 1.2615, 1.2606, 1.2614), 0: (1.2614, 1.2622, 1.2613, 1.2621)}
    bars = []
    for i in range(n):
        k = n - 1 - i; t0 = end - timedelta(minutes=15 * k)
        bars.append(bar(t0, *tail[k]) if k in tail else bar(t0, 1.2600, 1.2602, 1.2598, 1.2600 + (0.0001 if i % 2 else -0.0001)))
    return bars
NOW_A = datetime(2026, 12, 1, 9, 46, tzinfo=UTC)

def test_a_four_bar_impulse_buy_and_sizing():
    s = g.decide_a(a_series(), NOW_A)
    assert s and s["side"] == "BUY" and s["bot"] == "ChatGPT-A-v1"
    f = g.finalize_a(s, 1.26)
    assert f["stop_distance"] == pytest.approx(max(2.5 * s["atr"], 0.0020)) and f["target_distance"] == pytest.approx(1.5 * f["stop_distance"])

def test_a_windows_and_stale():
    assert g.decide_a(a_series(end=datetime(2026, 12, 1, 12, 0, tzinfo=UTC)), datetime(2026, 12, 1, 12, 16, tzinfo=UTC)) is None   # after 11:30
    assert g.decide_a(a_series(end=datetime(2026, 12, 1, 6, 0, tzinfo=UTC)), datetime(2026, 12, 1, 6, 16, tzinfo=UTC)) is None     # before 07:30
    assert g.decide_a(a_series(), datetime(2026, 12, 1, 10, 5, tzinfo=UTC)) is None                                                  # stale

def test_a_weak_efficiency_no_signal():
    bars = a_series(); bars[-3] = bar(bars[-3]["t"], 1.2600, 1.2680, 1.2540, 1.2607)    # one huge-range bar drags efficiency below 0.60
    assert g.decide_a(bars, NOW_A) is None

def test_a_not_first_of_day():
    bars = a_series()
    bars[-2] = bar(bars[-2]["t"], 1.2610, 1.2616, 1.2606, 1.2616)           # make the previous bar a qualifying window too
    bars[-4] = bar(bars[-4]["t"], 1.2600, 1.2606, 1.2599, 1.2605); bars[-3] = bar(bars[-3]["t"], 1.2605, 1.2611, 1.2604, 1.2610)
    assert g._qual_a(bars, len(bars) - 2) == 1
    assert g.decide_a(bars, NOW_A) is None


# ---------------- C
def c_day(extra, day=datetime(2026, 12, 2, tzinfo=UTC)):
    """Day bars from 09:30 NY (14:30 UTC in December). Prior bars give ATR history. `extra` = list of (o,h,l,c) after the opening range."""
    start = day.replace(hour=14, minute=30)
    hist = []
    for i in range(60, 0, -1):
        t = start - timedelta(days=1) + timedelta(minutes=5 * (78 - i))
        hist.append(bar(t, 26000, 26006, 25994, 26000))
    bars = hist
    for k in range(3):                                                  # opening range: high 26020, low 25980 (width 40)
        bars.append(bar(start + timedelta(minutes=5 * k), 26000, 26020 if k == 1 else 26010, 25980 if k == 2 else 25990, 26000))
    for k, (o, h, l, c) in enumerate(extra):
        bars.append(bar(start + timedelta(minutes=5 * (3 + k)), o, h, l, c))
    return bars

def test_c_long_breakout_and_finalize():
    extra = [(26000, 26012, 25995, 26005), (26005, 26040, 26004, 26039)]        # 09:45 inside; 09:50 bar closes 09:55? see timing below
    bars = c_day([(26000, 26012, 25995, 26005)] * 1 + [(26005, 26040, 26004, 26039)])
    last = bars[-1]["t"] + timedelta(minutes=5)
    s = g.decide_c(bars, last + timedelta(minutes=1))
    assert s and s["side"] == "BUY" and s["width"] == pytest.approx(40)
    f = g.finalize_c(s, 26039)
    assert f and f["stop_distance"] == pytest.approx(30) and f["target_distance"] == pytest.approx(45) and f["drift_max"] == pytest.approx(0.1 * s["atr"])

def test_c_first_breakout_only_and_filters():
    first = (26005, 26040, 26004, 26039)
    bars = c_day([(26000, 26012, 25995, 26005), first, (26039, 26060, 26030, 26058)])      # second breakout bar is not the first
    assert g.decide_c(bars, bars[-1]["t"] + timedelta(minutes=6)) is None
    weak = c_day([(26000, 26012, 25995, 26005), (26005, 26060, 26004, 26030)])             # closes mid-range, not upper 25%
    assert g.decide_c(weak, weak[-1]["t"] + timedelta(minutes=6)) is None
    s = {"atr": 10.0, "width": 40.0}; assert g.finalize_c(s, 0) is None                    # stop 30 > 2 x ATR
    s = {"atr": 100.0, "width": 40.0}; assert g.finalize_c(s, 0) is None                   # stop 30 < 0.5 x ATR

def test_c_holiday_and_missing_opening_bars():
    bars = c_day([(26000, 26012, 25995, 26005), (26005, 26040, 26004, 26039)], day=datetime(2026, 12, 24, tzinfo=UTC))
    assert g.decide_c(bars, bars[-1]["t"] + timedelta(minutes=6)) is None
    bars = c_day([(26000, 26012, 25995, 26005), (26005, 26040, 26004, 26039)])
    bars = [b for b in bars if b["t"] != datetime(2026, 12, 2, 14, 35, tzinfo=UTC)]
    assert g.decide_c(bars, bars[-1]["t"] + timedelta(minutes=6)) is None


# ---------------- registry
def test_registry_exit_times_and_labels():
    assert REGISTRY["ChatGPT-A-v1"]["exit_time"].hour == 12 and REGISTRY["ChatGPT-C-v1"]["exit_time"].hour == 15
    assert "ChatGPT-B-v1" not in REGISTRY


def test_good_friday_2027_blocked():
    from datetime import date
    import chatgpt_bots as g
    assert date(2027, 3, 26) in g.NO_ENTRY_C
