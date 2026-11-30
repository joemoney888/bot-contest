import asyncio, os, sys
from datetime import datetime, timedelta, timezone, date
import pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "bots", "glm"))
import glm_bots as g
import bot_run, us_calendar as cal
from registry import REGISTRY
from test_bot_run import Link, spot, run as _run

UTC = timezone.utc
def bar(t, o, h, l, c): return {"t": t, "o": o, "h": h, "l": l, "c": c}

def d1_series(up, n=70, end=datetime(2026, 12, 1, tzinfo=UTC), base=1.25, step=0.001):
    return [bar(end - timedelta(days=n - i), 1, 1, 1, base + (step * i if up else -step * i)) for i in range(n)]   # opens day by day, last closed by `end`


# ---------------- GLM-A
def a_series(cross_at_last=True, extra_early=False, n=300):
    end = datetime(2026, 12, 1, 10, 0, tzinfo=UTC)                  # last bar opens 10:00 London (winter), closes 10:15
    bars = []
    for i in range(n):
        t = end - timedelta(minutes=15 * (n - 1 - i))
        c = 1.2590 if i >= n - 12 else 1.2600
        if i == n - 1 and cross_at_last: c = 1.2606
        if extra_early and i == n - 3: c = 1.2606
        bars.append(bar(t, c, c + 0.0002, c - 0.0002, c))
    return bars
NOW_A = datetime(2026, 12, 1, 10, 16, tzinfo=UTC)

def test_a_bull_cross_and_stop_branch():
    s = g.decide_a(a_series(), NOW_A, d1_series(True))
    assert s and s["side"] == "BUY" and s["bot"] == "GLM-A-v1"
    f = g.finalize_a(s, 1.2606)
    assert f["stop_distance"] == pytest.approx(0.0025) and f["target_distance"] == pytest.approx(0.0050) and f["branch"] == "floor"

def test_a_regime_and_first_bar_rules():
    assert g.decide_a(a_series(), NOW_A, d1_series(False)) is None                       # bear regime, cross is upward
    assert g.decide_a(a_series(extra_early=True), NOW_A, d1_series(True)) is None       # an earlier bar was the day's first qualifying bar
    assert g.decide_a(a_series(), datetime(2026, 12, 1, 10, 40, tzinfo=UTC), d1_series(True)) is None   # stale
    assert g.decide_a(a_series(cross_at_last=False), NOW_A, d1_series(True)) is None
    assert g.decide_a(a_series(), NOW_A, d1_series(True, n=30)) is None                   # fewer than 65 closed D1 bars

def test_a_tie_goes_to_bull():
    flat = [bar(datetime(2026, 12, 1, tzinfo=UTC) - timedelta(days=70 - i), 1, 1, 1, 1.25) for i in range(70)]
    assert g.decide_a(a_series(), NOW_A, flat)["side"] == "BUY"


# ---------------- GLM-B
def b_series(last_close, n=300):
    end = datetime(2026, 12, 1, 15, 0, tzinfo=UTC)                  # opens 15:00 London, inside 14:00-19:00
    bars = []
    for i in range(n):
        t = end - timedelta(minutes=15 * (n - 1 - i))
        c = last_close if i == n - 1 else 1900.0
        bars.append(bar(t, 1900, max(c, 1900) + 1, min(c, 1900) - 1, c))
    return bars
NOW_B = datetime(2026, 12, 1, 15, 16, tzinfo=UTC)

def test_b_bull_breakout_and_bear_breakdown():
    s = g.decide_b(b_series(1903.0), NOW_B, d1_series(True, base=1800, step=1))
    assert s and s["side"] == "BUY"
    f = g.finalize_b(s, 1903)
    assert f["stop_distance"] == pytest.approx(max(2 * s["atr"], 6.0)) and f["target_distance"] == pytest.approx(2.5 * f["stop_distance"])
    assert g.decide_b(b_series(1903.0), NOW_B, d1_series(False, base=2000, step=1)) is None     # bear regime, breakout is upward
    s2 = g.decide_b(b_series(1897.0), NOW_B, d1_series(False, base=2000, step=1))
    assert s2 and s2["side"] == "SELL"
    assert g.decide_b(b_series(1900.5), NOW_B, d1_series(True, base=1800, step=1)) is None      # no breakout
    assert g.decide_b(b_series(1903.0), datetime(2026, 12, 1, 15, 40, tzinfo=UTC), d1_series(True, base=1800, step=1)) is None


# ---------------- GLM-C
def m5(end_open):
    return [bar(end_open - timedelta(minutes=5 * i), 26000, 26005, 25995, 26000) for i in range(5, -1, -1)]

def test_c_entry_window_and_holiday_guard():
    ok = datetime(2026, 12, 2, 20, 56, tzinfo=UTC)                               # Wednesday 15:56 NY
    s = g.decide_c(m5(datetime(2026, 12, 2, 20, 50, tzinfo=UTC)), ok)
    assert s and s["side"] == "BUY" and g.finalize_c(s, 26000)["stop_distance"] == pytest.approx(312.0)
    assert g.decide_c(m5(datetime(2026, 12, 2, 20, 55, tzinfo=UTC)), datetime(2026, 12, 2, 21, 6, tzinfo=UTC)) is None   # 16:06 NY: too late
    assert g.decide_c(m5(datetime(2026, 12, 2, 20, 45, tzinfo=UTC)), datetime(2026, 12, 2, 20, 54, tzinfo=UTC)) is None  # 15:54 NY: too early
    assert g.decide_c(m5(datetime(2026, 12, 4, 20, 50, tzinfo=UTC)), datetime(2026, 12, 4, 20, 56, tzinfo=UTC)) is None  # Friday: never
    assert g.decide_c(m5(datetime(2026, 12, 24, 20, 50, tzinfo=UTC)), datetime(2026, 12, 24, 20, 56, tzinfo=UTC)) is None  # early-close day
    assert g.decide_c(m5(datetime(2026, 12, 31, 20, 50, tzinfo=UTC)), datetime(2026, 12, 31, 20, 56, tzinfo=UTC)) is None  # Fri 1 Jan is closed

def test_calendar_next_trading_day():
    assert cal.next_trading_day(date(2026, 12, 31)) == date(2027, 1, 4)           # skips Fri 1 Jan and the weekend
    assert cal.next_trading_day(date(2026, 12, 30)) == date(2026, 12, 31)

def test_c_exit_deadline_is_next_trading_day_open():
    spec = REGISTRY["GLM-C-v1"]
    opened = int(datetime(2026, 12, 30, 20, 56, tzinfo=UTC).timestamp() * 1000)
    assert bot_run.exit_deadline(opened, spec).astimezone(UTC) == datetime(2026, 12, 31, 14, 30, tzinfo=UTC)
    opened2 = int(datetime(2026, 12, 31, 20, 56, tzinfo=UTC).timestamp() * 1000)   # never entered in practice (holiday guard), but the maths holds
    assert bot_run.exit_deadline(opened2, spec).astimezone(UTC) == datetime(2027, 1, 4, 14, 30, tzinfo=UTC)


# ---------------- orchestrator with GLM bots
def test_glm_c_entry_waits_for_spread_then_enters(monkeypatch):
    monkeypatch.setitem(REGISTRY["GLM-C-v1"], "entry_wait", {"cap": 2.5, "interval": 0.01, "max": 0.2})
    now = datetime(2026, 12, 2, 20, 56, tzinfo=UTC)
    link = Link(bars=m5(datetime(2026, 12, 2, 20, 50, tzinfo=UTC)), spots=[spot(1107, 26000.0, 26005.0), spot(2, 1.2599, 1.2601), spot(1107, 26000.0, 26001.0)])
    assert asyncio.run(bot_run.run_bot(link, "GLM-C-v1", "GLM", 9004521, now, False)) == "ORDER_DRY_RUN"
    row = open(bot_run.EVENTS).read().splitlines()[-1]
    assert "side=BUY" in row and "lots=2.01" in row and "branch=pct" in row           # sized on the tight ask 26001, stop 1.2%

def test_glm_c_enters_anyway_at_deadline_if_spread_stays_wide(monkeypatch):
    monkeypatch.setitem(REGISTRY["GLM-C-v1"], "entry_wait", {"cap": 2.5, "interval": 0.01, "max": 0.05})
    now = datetime(2026, 12, 2, 20, 56, tzinfo=UTC)
    link = Link(bars=m5(datetime(2026, 12, 2, 20, 50, tzinfo=UTC)), spots=[spot(1107, 26000.0, 26009.0), spot(2, 1.2599, 1.2601)])
    assert asyncio.run(bot_run.run_bot(link, "GLM-C-v1", "GLM", 9004521, now, False)) == "ORDER_DRY_RUN"       # never skipped for spread

def test_glm_a_spread_gate_skips_and_does_not_burn(monkeypatch):
    bars, d1 = a_series(), d1_series(True)
    class L(Link):
        async def call(self, ptype, payload, want):
            if ptype == 2137 and payload["period"] == 12:
                from test_bot_run import enc
                return {"trendbar": [enc(b) for b in d1]}
            return await super().call(ptype, payload, want)
    wide = L(bars=bars, spots=[spot(2, 1.2606, 1.2610)])            # 4 pips > 2.0 cap
    assert asyncio.run(bot_run.run_bot(wide, "GLM-A-v1", "GLM", 9004521, NOW_A, False)) == "GATE_SKIP"
    ok = L(bars=bars, spots=[spot(2, 1.2606, 1.2607)])
    assert asyncio.run(bot_run.run_bot(ok, "GLM-A-v1", "GLM", 9004521, NOW_A, False)) == "ORDER_DRY_RUN"        # same trigger, spread now fine: enters
    assert "branch=floor" in open(bot_run.EVENTS).read().splitlines()[-1]

def test_glm_c_time_exit_waits_then_closes(monkeypatch):
    monkeypatch.setitem(REGISTRY["GLM-C-v1"], "exit_wait", {"cap": 3.0, "interval": 0.01, "max": 0.1})
    opened = int(datetime(2026, 12, 30, 20, 56, tzinfo=UTC).timestamp() * 1000)
    pos = [{"positionId": 9, "tradeData": {"label": "GLM-C-v1", "volume": 201, "openTimestamp": opened}}]
    now = datetime(2026, 12, 31, 14, 31, tzinfo=UTC)
    link = Link(positions=pos, spots=[spot(1107, 26000.0, 26008.0), spot(1107, 26000.0, 26001.0)])
    assert asyncio.run(bot_run.run_bot(link, "GLM-C-v1", "GLM", 9004521, now, False)) == "TIME_EXIT"
    early = datetime(2026, 12, 31, 14, 0, tzinfo=UTC)
    assert asyncio.run(bot_run.run_bot(Link(positions=pos), "GLM-C-v1", "GLM", 9004521, early, False)) == "POSITION_OPEN"
