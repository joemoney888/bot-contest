"""Bot registry: label -> everything the orchestrator needs. Add GLM and ChatGPT bots here when their code lands.
decide(bars, now, entries_today) -> signal dict or None; finalize(signal, fill) -> {stop_distance, target_distance} or None."""
import os, sys
from datetime import time, timedelta
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "claude"))
sys.path.insert(0, os.path.join(HERE, "glm"))
import claude_bots as cb
import glm_bots as gb
sys.path.insert(0, os.path.join(HERE, "chatgpt"))
import chatgpt_bots as gp

REGISTRY = {
    "Claude-A-v1": {"symbol": "GBPUSD", "period": "M15", "lookback_days": 6, "max_per_day": 1, "day_tz": "Europe/London",
                    "decide": lambda bars, now, n, d1: cb.decide_a(bars, now), "finalize": cb.finalize_a,
                    "exit_tz": "Europe/London", "exit_time": time(12, 30), "max_hold": None, "max_lots": 6},
    "Claude-B-v1": {"symbol": "XAUUSD", "period": "M15", "lookback_days": 6, "max_per_day": 2, "day_tz": "Europe/London",
                    "decide": lambda bars, now, n, d1: cb.decide_b(bars, now, n), "finalize": cb.finalize_b,
                    "exit_tz": "Europe/London", "exit_time": time(20, 45), "max_hold": timedelta(hours=4), "max_lots": 3},
    "Claude-C-v1": {"symbol": "#USNDAQ100", "period": "M5", "lookback_days": 5, "max_per_day": 1, "day_tz": "America/New_York",
                    "decide": lambda bars, now, n, d1: cb.decide_c(bars, now), "finalize": cb.finalize_c,
                    "exit_tz": "America/New_York", "exit_time": time(11, 30), "max_hold": None, "max_lots": 25},
    "GLM-A-v1": {"symbol": "GBPUSD", "period": "M15", "lookback_days": 6, "d1_days": 100, "max_per_day": 1, "day_tz": "Europe/London",
                 "decide": lambda bars, now, n, d1: gb.decide_a(bars, now, d1), "finalize": gb.finalize_a, "drift_guard": True,
                 "spread_cap": 2.0 * 0.0001,                                    # STREAM S-A1 (2.0 pips); depth veto S-A2 waits for the week-0 unit pin
                 "exit_tz": "Europe/London", "exit_time": time(16, 30), "max_hold": None, "max_lots": 6},
    "GLM-B-v1": {"symbol": "XAUUSD", "period": "M15", "lookback_days": 6, "d1_days": 40, "max_per_day": 1, "day_tz": "Europe/London",
                 "decide": lambda bars, now, n, d1: gb.decide_b(bars, now, d1), "finalize": gb.finalize_b, "drift_guard": True,
                 "spread_cap": 0.30,                                            # STREAM S-B1 (USD/oz)
                 "exit_tz": "Europe/London", "exit_time": time(20, 45), "max_hold": None, "max_lots": 3},
    "GLM-C-v1": {"symbol": "#USNDAQ100", "period": "M5", "lookback_days": 2, "max_per_day": 1, "day_tz": "America/New_York",
                 "decide": lambda bars, now, n, d1: gb.decide_c(bars, now), "finalize": gb.finalize_c, "drift_guard": False,
                 "entry_wait": {"cap": 2.5, "interval": 5.0, "max": 240.0},      # STREAM S-C1: enter at once if spread <= 2.5 pts, else re-check every 5 s for up to 240 s, then enter anyway
                 "exit_wait": {"cap": 3.0, "interval": 5.0, "max": 240.0},       # STREAM S-C2: from 09:30 close at the first spread <= 3.0, hard deadline 09:34
                 "exit_tz": "America/New_York", "exit_time": time(9, 30), "exit_next_trading_day": True, "max_hold": None, "max_lots": 25},
    "ChatGPT-A-v1": {"symbol": "GBPUSD", "period": "M15", "lookback_days": 6, "max_per_day": 1, "day_tz": "Europe/London",
                     "decide": lambda bars, now, n, d1: gp.decide_a(bars, now), "finalize": gp.finalize_a,
                     "exit_tz": "Europe/London", "exit_time": time(12, 0), "max_hold": None, "max_lots": 6},
    "ChatGPT-C-v1": {"symbol": "#USNDAQ100", "period": "M5", "lookback_days": 5, "max_per_day": 1, "day_tz": "America/New_York",
                     "decide": lambda bars, now, n, d1: gp.decide_c(bars, now), "finalize": gp.finalize_c,
                     "exit_tz": "America/New_York", "exit_time": time(15, 45), "max_hold": None, "max_lots": 25},
}


# ---------------------------------------------------------------- promoted (self-written) strategies: bots/<llm>/live/<slot>_v<N>.py
import importlib.util, re as _re
from datetime import time as _time
_NAMES = {"claude": "Claude", "glm": "GLM", "chatgpt": "ChatGPT"}
_FILE = _re.compile(r"^([abc])_v(\d+)\.py$")


def _spec_from_meta(m, mod):
    hh, mm = (int(x) for x in m["exit_time"].split(":"))
    spec = {"symbol": m["symbol"], "period": m["period"], "lookback_days": m["lookback_days"], "max_per_day": m["max_per_day"], "day_tz": m["day_tz"],
            "decide": mod.decide, "finalize": mod.finalize, "exit_tz": m["exit_tz"], "exit_time": _time(hh, mm),
            "max_hold": timedelta(minutes=m["max_hold_minutes"]) if m.get("max_hold_minutes") else None, "max_lots": m["max_lots"],
            "drift_guard": m.get("drift_guard", True)}
    for opt in ("d1_days", "spread_cap", "exit_next_trading_day", "entry_wait", "exit_wait"):
        if m.get(opt):
            spec[opt] = m[opt]
    return spec


def load_promoted(base=HERE):
    for folder, llm in _NAMES.items():
        d = os.path.join(base, folder, "live")
        if not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            mt = _FILE.match(fn)
            if not mt:
                continue
            label = "%s-%s-v%d" % (llm, mt.group(1).upper(), int(mt.group(2)))
            try:                                                        # a broken file must never break the other bots
                sp = importlib.util.spec_from_file_location("promoted_%s_%s" % (folder, fn[:-3]), os.path.join(d, fn))
                mod = importlib.util.module_from_spec(sp); sp.loader.exec_module(mod)
                REGISTRY[label] = _spec_from_meta(mod.META, mod)
            except Exception as e:
                print("registry: skipped %s (%s)" % (label, type(e).__name__))
    retire_old_versions()


def retire_old_versions():
    """Only the highest version of each (LLM, slot) may open new positions; older versions stay registered so their open positions still get time exits."""
    latest = {}
    for lab in REGISTRY:
        mt = _re.match(r"^(GLM|Claude|ChatGPT)-([ABC])-v(\d+)$", lab)
        key = (mt.group(1), mt.group(2)); latest[key] = max(latest.get(key, 0), int(mt.group(3)))
    for lab, sp in REGISTRY.items():
        mt = _re.match(r"^(GLM|Claude|ChatGPT)-([ABC])-v(\d+)$", lab)
        sp["active"] = int(mt.group(3)) == latest[(mt.group(1), mt.group(2))]


load_promoted()
