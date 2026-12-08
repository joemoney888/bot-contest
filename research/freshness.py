"""Shared data-freshness gate for Ami's research, built on the Stage 1 analysis_skills freshness rules (inferred calendar, labelled as such).
Status values: fresh, stale, unknown, unavailable. Only `fresh` data may be described as current. The calendar is inferred from each instrument's own
history and is NOT broker-verified; closes are nominal (open + period).
This module only classifies. It never fetches data."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analysis_skills import core as ac

STATUSES = ("fresh", "stale", "unknown", "unavailable")


def assess_series(rows, tf, now_ms, cfg=None):
    """rows: (t_ms, o, h, l, c, v) tuples. Returns the analysis_skills freshness dict (always has a 'status')."""
    cleaned, _ = ac.prepare_bars(rows or [])
    done, _ = ac.completed_only(cleaned, tf, now_ms)
    return ac.assess_freshness(done, tf, now_ms, cfg)


def assess_universe(names, now_ms, per, reader, cfg=None):
    """Classify every instrument. reader(name, per) -> rows. Returns {"per", "now_ms", "by_instrument": {name: freshness}, "groups": {status: [names]}}."""
    by, groups = {}, {s: [] for s in STATUSES}
    for n in names:
        try:
            f = assess_series(reader(n, per), per, now_ms, cfg)
        except Exception as e:                                           # a broken file must show up as unavailable, never crash the cycle
            f = {"status": "unavailable", "reason": "freshness check failed: %s" % type(e).__name__}
        st = f.get("status") if f.get("status") in STATUSES else "unknown"
        by[n] = f; groups[st].append(n)
    return {"per": per, "now_ms": now_ms, "by_instrument": by, "groups": groups}


def is_fresh(result, name):
    return result["by_instrument"].get(name, {}).get("status") == "fresh"


def counts(result):
    return {s: len(v) for s, v in result["groups"].items()}


def describe(result, limit=12):
    """Plain-text lines for reports: how many instruments are fresh and which are not."""
    c, total = counts(result), len(result["by_instrument"])
    lines = ["Data freshness (%s, inferred calendar, NOT broker-verified): %d of %d instruments fresh; stale %d, unknown %d, unavailable %d." % (
        result["per"], c["fresh"], total, c["stale"], c["unknown"], c["unavailable"])]
    for s in ("stale", "unknown", "unavailable"):
        if result["groups"][s]:
            names = sorted(result["groups"][s]); more = len(names) - limit
            lines.append("- %s: %s%s" % (s, ", ".join(names[:limit]), " (+%d more)" % more if more > 0 else ""))
    return lines


def now_ms():
    return int(time.time() * 1000)
