import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import av_feed as f


def test_artificial_sample_is_rejected():
    assert f.is_artificial({"message": "This is a premium endpoint. ***THE SAMPLE DATA SCHEMA BELOW IS ARTIFICIAL***"})
    assert not f.is_artificial({"data": [{"symbol": "SPY"}]})


def test_budget_and_rotation(tmp_path):
    p = str(tmp_path / "b.json")
    assert f.budget_left("2026-12-01", p) == (f.DAILY_BUDGET, 0)
    f.save_budget("2026-12-01", 18, 4, p)
    assert f.budget_left("2026-12-01", p) == (2, 4)
    assert f.budget_left("2026-12-02", p) == (f.DAILY_BUDGET, 4)       # new day resets usage, keeps the cursor
    syms, cur = f.pick(8, 4, ["a", "b", "c", "d", "e", "f", "g", "h", "i", "j"])
    assert syms == ["i", "j", "a", "b"] and cur == 2
