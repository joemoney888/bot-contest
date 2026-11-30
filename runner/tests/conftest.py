import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "..", "connector"))

import pytest
@pytest.fixture(autouse=True)
def _events_to_tmp(tmp_path, monkeypatch):
    """Tests must never write to the real logs/bot_events.csv."""
    try:
        import bot_run
        monkeypatch.setattr(bot_run, "EVENTS", str(tmp_path / "events.csv"))
    except ImportError:
        pass
