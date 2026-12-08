"""Fail-closed freshness gate for research analysis entry points.

The gate classifies every enabled instrument from local bars only. It never fetches
data. Only a non-empty universe where every instrument is explicitly fresh passes.
The trading calendar is inferred and is not broker-verified.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import collect as cl
import freshness


def assess(timeframe="H1", now_ms=None):
    with open(cl.SYMS, encoding="utf-8") as handle:
        metadata = json.load(handle)
    names = [s["name"] for s in cl.universe(metadata["symbols"]) if s.get("name")]
    if not names:
        return {"per": timeframe, "now_ms": now_ms, "by_instrument": {},
                "groups": {s: [] for s in freshness.STATUSES}}
    return freshness.assess_universe(
        names, freshness.now_ms() if now_ms is None else int(now_ms),
        timeframe, cl.read_bars
    )


def all_fresh(result):
    by = result.get("by_instrument") or {}
    return bool(by) and all(
        isinstance(item, dict) and item.get("status") == "fresh"
        for item in by.values()
    )


def blocked_reason(result):
    groups = result.get("groups") or {}
    counts = {status: len(groups.get(status, []))
              for status in freshness.STATUSES}
    return ("Freshness gate blocked analysis: %d fresh, %d stale, "
            "%d unknown, %d unavailable. Only an entirely fresh enabled "
            "instrument universe may be analysed." %
            (counts["fresh"], counts["stale"], counts["unknown"],
             counts["unavailable"]))


def describe(result):
    return freshness.describe(result)
