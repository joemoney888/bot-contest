import json
from datetime import datetime, timezone
import live_gate as g


def test_staged(tmp_path):
    p = tmp_path / "c.json"; p.write_text(json.dumps({"GLM": "2026-12-01T10:00:00Z", "Claude": "2026-12-02T07:00:00Z"}))
    t = lambda d: datetime.fromisoformat(d).replace(tzinfo=timezone.utc)
    assert g.mode_for("GLM-A-v2", t("2026-12-01T10:01:00"), p) == "live"
    assert g.mode_for("Claude-A-v2", t("2026-12-01T10:01:00"), p) == "dry"
    assert g.mode_for("ChatGPT-A-v1", t("2026-12-09T10:01:00"), p) == "dry"
    assert g.mode_for("Claude-C-v2", t("2026-12-02T07:00:00"), p) == "live"
    assert g.mode_for("GLM-A-v2", t("2026-12-01T10:01:00"), tmp_path / "none.json") == "dry"
