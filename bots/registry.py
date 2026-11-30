"""Bot registry: label -> everything the orchestrator needs. Add GLM and ChatGPT bots here when their code lands.
decide(bars, now, entries_today) -> signal dict or None; finalize(signal, fill) -> {stop_distance, target_distance} or None."""
import os, sys
from datetime import time, timedelta
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "claude"))
import claude_bots as cb

REGISTRY = {
    "Claude-A-v1": {"symbol": "GBPUSD", "period": "M15", "lookback_days": 6, "max_per_day": 1, "day_tz": "Europe/London",
                    "decide": lambda bars, now, n: cb.decide_a(bars, now), "finalize": cb.finalize_a,
                    "exit_tz": "Europe/London", "exit_time": time(12, 30), "max_hold": None, "max_lots": 6},
    "Claude-B-v1": {"symbol": "XAUUSD", "period": "M15", "lookback_days": 6, "max_per_day": 2, "day_tz": "Europe/London",
                    "decide": lambda bars, now, n: cb.decide_b(bars, now, n), "finalize": cb.finalize_b,
                    "exit_tz": "Europe/London", "exit_time": time(20, 45), "max_hold": timedelta(hours=4), "max_lots": 3},
    "Claude-C-v1": {"symbol": "#USNDAQ100", "period": "M5", "lookback_days": 5, "max_per_day": 1, "day_tz": "America/New_York",
                    "decide": lambda bars, now, n: cb.decide_c(bars, now), "finalize": cb.finalize_c,
                    "exit_tz": "America/New_York", "exit_time": time(11, 30), "max_hold": None, "max_lots": 25},
}
