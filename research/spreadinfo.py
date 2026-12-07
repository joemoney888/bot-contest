"""What Ami genuinely knows about bid/ask spreads, and nothing more. Paper research only; no broker or provider is contacted.

Inventory (Stage 2A audit, 7 Dec 2026; see STAGE2A_EVIDENCE.md):
  * research/data/symbols.json holds ONE bid/ask snapshot per instrument, with a single file-level as_of time and no per-quote timestamp. When a market was shut the
    collector keeps the last known quote, so a quote can be older than as_of. Git history shows the file was committed once (1 Dec 2026 10:14 UTC).
  * trendbars are BID-only: no ask, no spread.
  * The contest logs carry no spread columns. The tick probe stored only event counts.
So there is NO spread history, and no spread recorded at any past decision time. The backtest's cost (snapshot spread x 1.5, constant for all history) is a modelled
assumption, not a measurement. This module therefore never turns the snapshot into a 'spread at decision time': it labels it a reference snapshot with its age,
and leaves `spread_at_decision` empty unless a quote with its own timestamp, close enough to the decision, is supplied (decision_time_spread)."""
import json, os, time
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
SYMBOLS = os.path.join(HERE, "data", "symbols.json")
NOTE = ("Reference snapshot only: one file-level time, no per-quote timestamp, last known quote kept when a market is shut. "
        "It is not the spread at the decision time and must not be used as if it were.")


def _ms(iso):
    return int(datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp() * 1000)


def load_snapshot(path=SYMBOLS):
    """{"as_of_ms", "as_of_utc", "quotes": {name: (bid, ask)}} or None when the file is missing or unreadable."""
    try:
        d = json.load(open(path))
        quotes = {s["name"]: (float(s["bid"]), float(s["ask"])) for s in d["symbols"] if s.get("bid") and s.get("ask")}
        return {"as_of_ms": _ms(d["as_of"]), "as_of_utc": d["as_of"], "quotes": quotes}
    except Exception:
        return None


def reference_block(name, decision_ms, snapshot):
    """The spread information to store next to a decision. Never claims more than the snapshot supports."""
    blk = {"spread_at_decision": None, "spread_at_decision_status": "not_recorded", "reference_snapshot": None, "model_used_by_backtest": "snapshot_spread_x1.5_constant"}
    if snapshot is None:
        blk["reference_status"] = "no_snapshot_file"
        return blk
    q = snapshot["quotes"].get(name)
    if q is None:
        blk["reference_status"] = "instrument_has_no_quote_in_snapshot"
        return blk
    bid, ask = q; mid = (bid + ask) / 2.0
    age_h = (decision_ms - snapshot["as_of_ms"]) / 3600000.0
    blk["reference_status"] = "snapshot_after_decision" if age_h < 0 else "snapshot_before_decision"
    blk["reference_snapshot"] = {"bid": bid, "ask": ask, "spread": round(ask - bid, 10), "spread_pct_of_mid": round((ask - bid) / mid * 100.0, 6) if mid else None,
                                 "snapshot_as_of_utc": snapshot["as_of_utc"], "age_hours_at_decision": round(age_h, 2), "quote_time_known": False, "note": NOTE}
    return blk


def decision_time_spread(bid, ask, quote_ms, decision_ms, max_age_ms):
    """Future path (needs a collector that stores quotes with their own timestamps; not built). Returns a block that is 'recorded' only when the quote is
    timestamped, not after the decision, and no older than max_age_ms. Anything else is labelled, never filled in."""
    if None in (bid, ask, quote_ms) or bid <= 0 or ask < bid:
        return {"spread_at_decision": None, "spread_at_decision_status": "invalid_or_untimestamped_quote"}
    if quote_ms > decision_ms:
        return {"spread_at_decision": None, "spread_at_decision_status": "quote_after_decision"}
    if decision_ms - quote_ms > max_age_ms:
        return {"spread_at_decision": None, "spread_at_decision_status": "quote_too_old", "quote_age_ms": decision_ms - quote_ms}
    return {"spread_at_decision": {"bid": bid, "ask": ask, "spread": round(ask - bid, 10), "quote_ms": quote_ms, "quote_age_ms": decision_ms - quote_ms},
            "spread_at_decision_status": "recorded"}
