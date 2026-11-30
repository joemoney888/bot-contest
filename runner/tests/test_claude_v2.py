import importlib.util, os
from datetime import datetime, timedelta, timezone
import pytest

BOTS = os.path.join(os.path.dirname(__file__), "..", "..", "bots", "claude")
def load(name):
    for d in ("live", "proposals"):
        p = os.path.join(BOTS, d, name)
        if os.path.exists(p):
            sp = importlib.util.spec_from_file_location("v2_" + name[:-3], p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
    pytest.skip("v2 file not present")

def bars(step, end_open, n, price, drift=0.0):
    out = []
    for i in range(n):
        t = end_open - timedelta(minutes=step * (n - 1 - i)); c = price * (1 + drift * (i - n)) ; o = c * 0.9999
        out.append({"t": t, "o": o, "h": c * 1.0003, "l": o * 0.9997, "c": c})
    return out

def test_a_fallback_only_in_window_and_without_a_trade():
    m = load("a_v2.py")
    b = bars(15, datetime(2026, 12, 2, 10, 30, tzinfo=timezone.utc), 200, 1.26, drift=0.00001)      # last bar opens 10:30 London, closes 10:45
    now = datetime(2026, 12, 2, 10, 46, tzinfo=timezone.utc)
    s = m.decide(b, now, 0, None)
    assert s and s["fallback"] and s["side"] == "BUY"                                                  # uptrend: close above EMA20
    f = m.finalize(s, s["trigger_close"]); assert f["branch"] == "FALLBACK" and 0.0020 <= f["stop_distance"] <= 0.0045 and f["target_distance"] == f["stop_distance"]
    assert m.decide(b, now, 1, None) is None                                                           # already traded today
    assert m.decide(bars(15, datetime(2026, 12, 2, 8, 0, tzinfo=timezone.utc), 200, 1.26, 0.00001), datetime(2026, 12, 2, 8, 16, tzinfo=timezone.utc), 0, None) is None   # outside window
    assert m.decide(b, datetime(2026, 12, 25, 10, 46, tzinfo=timezone.utc), 0, None) is None            # stale/closed

def test_b_and_c_fallback_windows():
    mb = load("b_v2.py")
    b = bars(15, datetime(2026, 12, 2, 16, 0, tzinfo=timezone.utc), 260, 3600.0, drift=-0.00002)
    s = mb.decide(b, datetime(2026, 12, 2, 16, 16, tzinfo=timezone.utc), 0, None)
    assert s and s["side"] == "SELL" and mb.finalize(s, s["trigger_close"])["stop_distance"] >= 6.0
    mc = load("c_v2.py")
    cb = bars(5, datetime(2026, 12, 2, 15, 20, tzinfo=timezone.utc), 120, 26000.0, drift=0.00001)   # 15:20 UTC = 10:20 NY open, closes 10:25
    ob = [x for x in cb if x["t"] == datetime(2026, 12, 2, 14, 30, tzinfo=timezone.utc)]
    assert ob, "need the 09:30 NY bar in the synthetic series"
    s = mc.decide(cb, datetime(2026, 12, 2, 15, 26, tzinfo=timezone.utc), 0, None)
    assert s and s["fallback"] and s["side"] == "BUY"
    assert mc.finalize(s, 26000.0)["stop_distance"] == pytest.approx(78.0)
    assert mc.decide(cb, datetime(2026, 12, 24, 15, 26, tzinfo=timezone.utc), 0, None) is None
