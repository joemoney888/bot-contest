import asyncio, os, sys, textwrap
from datetime import datetime, timezone
import pytest
import strategy_gate as g, promote, contest_config as k, scoring
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "bots"))
import registry
from test_bot_run import Link, spot, run as _run
import bot_run

GOOD = textwrap.dedent('''
    from datetime import time
    META = {"symbol": "GBPUSD", "period": "M15", "lookback_days": 5, "max_per_day": 1, "day_tz": "Europe/London", "exit_tz": "Europe/London",
            "exit_time": "16:00", "max_hold_minutes": None, "drift_guard": True, "max_lots": 6}
    def decide(bars, now, entries_today, d1):
        if len(bars) > 50 and bars[-1]["c"] > bars[-2]["c"] * 1.0003:
            return {"side": "BUY", "trigger_close": bars[-1]["c"], "atr": 0.0010}
        return None
    def finalize(sig, fill):
        return {"stop_distance": 0.0025, "target_distance": 0.005}
''')

def write(tmp, llm, name, src):
    d = tmp / llm / "proposals"; d.mkdir(parents=True, exist_ok=True)
    (d / name).write_text(src); return d / name

def test_good_file_passes_and_loads(tmp_path):
    f = write(tmp_path, "glm", "a_v2.py", GOOD)
    ok, probs = g.validate_file(str(f)); assert ok, probs
    res = promote.promote_all(str(tmp_path))
    assert res[0][2] == "PROMOTED" and (tmp_path / "glm" / "live" / "a_v2.py").exists()
    before = dict(registry.REGISTRY)
    try:
        registry.load_promoted(str(tmp_path))
        assert "GLM-A-v2" in registry.REGISTRY and registry.REGISTRY["GLM-A-v2"]["active"] and not registry.REGISTRY["GLM-A-v1"]["active"]
    finally:
        registry.REGISTRY.clear(); registry.REGISTRY.update(before); registry.retire_old_versions()

@pytest.mark.parametrize("name,patch,expect", [
    ("a_v2.py", lambda s: "import os\n" + s, "import not allowed"),
    ("a_v2.py", lambda s: s.replace("return None", "open('x'); return None"), "name not allowed"),
    ("a_v2.py", lambda s: s.replace("return None", "return ().__class__"), "dunder"),
    ("a_v2.py", lambda s: s.replace('"symbol": "GBPUSD"', '"symbol": "XAUUSD"'), "symbol must be"),
    ("a_v2.py", lambda s: s.replace('"max_lots": 6', '"max_lots": 60'), "max_lots"),
    ("a_v2.py", lambda s: s.replace('"max_per_day": 1', '"max_per_day": 50'), "max_per_day"),
    ("a_v2.py", lambda s: s.replace("0.0025", "0.00000001"), "stop_distance"),
    ("a_v2.py", lambda s: s.replace("0.0025", "0.5"), "stop_distance"),
    ("a_v2.py", lambda s: s.replace("    return None\ndef", "    while True:\n        pass\ndef", 1), "timed out"),
    ("a_v2.py", lambda s: s.replace("    return None\ndef", "    bars.append(1)\n    return None\ndef", 1), "modified"),
    ("a_v1.py", lambda s: s, "version must be"),
    ("zzz.py", lambda s: s, "file name"),
])
def test_bad_files_rejected(tmp_path, name, patch, expect):
    f = write(tmp_path, "claude", name, patch(GOOD))
    ok, probs = g.validate_file(str(f), timeout=8)
    assert not ok and any(expect in p for p in probs), probs

def test_old_version_number_rejected_and_reason_written(tmp_path):
    (tmp_path / "glm" / "live").mkdir(parents=True); (tmp_path / "glm" / "live" / "a_v3.py").write_text(GOOD)
    write(tmp_path, "glm", "a_v2.py", GOOD)
    res = promote.promote_all(str(tmp_path))
    assert res[0][2] == "REJECTED" and (tmp_path / "rejected" / "glm_a_v2.py.reason.txt").exists()

def test_a_broken_live_file_never_breaks_the_registry(tmp_path):
    d = tmp_path / "glm" / "live"; d.mkdir(parents=True); (d / "a_v9.py").write_text("raise RuntimeError('boom')")
    before = dict(registry.REGISTRY)
    registry.load_promoted(str(tmp_path))
    assert "GLM-A-v9" not in registry.REGISTRY and set(before) == set(registry.REGISTRY)

def test_risk_limits_are_per_bot_across_versions():
    assert k.same_bot("GLM-A-v1", "GLM-A-v7") and not k.same_bot("GLM-A-v1", "GLM-B-v1") and not k.same_bot("GLM-A-v1", "Claude-A-v1")
    # a v1 loss counts toward v2's daily stop
    trades = [{"label": "GLM-A-v1", "llm": "GLM", "slot": "A", "net": -1600, "r": -3.2, "closed_ms": 5000}]
    assert scoring.daily_stop_hit(trades, "GLM-A-v2", 0) and not scoring.daily_stop_hit(trades, "GLM-B-v1", 0)

def test_new_version_cannot_open_while_old_version_holds_a_position(monkeypatch):
    spec = dict(registry.REGISTRY["Claude-A-v1"], active=True)
    monkeypatch.setitem(registry.REGISTRY, "Claude-A-v2", spec); monkeypatch.setitem(bot_run.REGISTRY, "Claude-A-v2", spec)
    pos = [{"positionId": 3, "tradeData": {"label": "Claude-A-v1", "volume": 100, "openTimestamp": int(datetime(2026, 12, 1, 8, tzinfo=timezone.utc).timestamp() * 1000)}}]
    now = datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)
    assert asyncio.run(bot_run.run_bot(Link(positions=pos), "Claude-A-v2", "Claude", 9004523, now, False)) == "POSITION_OPEN"

def test_retired_version_does_not_enter(monkeypatch):
    spec = dict(registry.REGISTRY["Claude-A-v1"], active=False)
    monkeypatch.setitem(bot_run.REGISTRY, "Claude-A-v1", spec)
    now = datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)
    assert asyncio.run(bot_run.run_bot(Link(), "Claude-A-v1", "Claude", 9004523, now, False)) == "RETIRED_VERSION"


def test_entry_wait_meta_validated(tmp_path):
    ok_src = GOOD.replace('"max_lots": 6}', '"max_lots": 6, "entry_wait": {"cap": 2.0, "interval": 5, "max": 120}}')
    ok, probs = g.validate_file(str(write(tmp_path, "glm", "a_v2.py", ok_src))); assert ok, probs
    bad_src = GOOD.replace('"max_lots": 6}', '"max_lots": 6, "entry_wait": {"cap": 2.0, "interval": 0, "max": 9000}}')
    ok, probs = g.validate_file(str(write(tmp_path, "claude", "a_v2.py", bad_src))); assert not ok and any("entry_wait" in p for p in probs)

def test_rollback_moves_promoted_files_to_rejected(tmp_path):
    write(tmp_path, "glm", "a_v2.py", GOOD)
    res = promote.promote_all(str(tmp_path)); assert res[0][2] == "PROMOTED"
    import json
    state = tmp_path / "state.json"; state.write_text(json.dumps([("glm", "a_v2.py")]))
    moved = promote.rollback(str(tmp_path), str(state))
    assert moved == [("glm", "a_v2.py")] and not (tmp_path / "glm" / "live" / "a_v2.py").exists() and (tmp_path / "rejected" / "glm_a_v2.py.reason.txt").exists()
