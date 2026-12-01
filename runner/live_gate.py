"""Staged go-live: prints 'live' if the label's LLM is enabled in config/live_bots.json and its start time has passed, else 'dry'."""
import json, os, sys
from datetime import datetime, timezone
import contest_config as k
PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config", "live_bots.json")


def mode_for(label, now=None, path=PATH):
    now = now or datetime.now(timezone.utc)
    try:
        cfg = json.load(open(path))
    except (OSError, ValueError):
        return "dry"
    start = cfg.get(k.parse_label(label)[0])
    if not start:
        return "dry"
    return "live" if now >= datetime.fromisoformat(start.replace("Z", "+00:00")) else "dry"


if __name__ == "__main__":
    print(mode_for(sys.argv[1]))
