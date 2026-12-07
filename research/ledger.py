"""Append-only, point-in-time evidence ledger for Ami (paper research only; no orders, no broker, no provider).

One JSON object per line. Every record carries the SHA-256 of the previous record, so any later edit, deletion or reordering is detectable by `verify`.
This does not make tampering impossible (git history is the second line of defence); it makes it visible.

Point-in-time rules enforced by `append`:
  * `recorded_at_ms` (when the row was written) never goes backwards.
  * `as_of_ms` (the data time the row describes) can never be later than `recorded_at_ms`: a row cannot describe the future.
  * a trade_exit needs an existing trade_entry and cannot be recorded before the exit happened.
  * records with an id (trade_id, decision_id, trial_id) are written once; a second write is refused, never merged.
There is deliberately no update or delete function.

Record types: observation, decision, trade_entry, trade_exit, risk_assessment, trial, freshness_check, note.
`trial` rows count every strategy, regime-definition, selector or study variant toward the multiple-testing burden (see trial_count)."""
import hashlib, json, os, time

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DIR = os.path.join(HERE, "out", "ledger")                 # under research/out so the existing research-loop commit step persists it
FILE_NAME = "ledger.jsonl"
GENESIS = "0" * 64
SCHEMA_VERSION = 1

REQUIRED = {
    "observation": ("instrument", "timeframe"),
    "decision": ("decision_id", "instrument", "strategy_id", "side", "decision_time_ms", "knowable_at_ms", "late"),
    "trade_entry": ("trade_id", "decision_id", "instrument", "strategy_id", "side", "entry_ms", "entry_px", "stop_dist", "knowable_at_ms", "late", "features"),
    "trade_exit": ("trade_id", "exit_ms", "exit_px", "exit_reason", "r", "knowable_at_ms", "late"),
    "risk_assessment": ("assessment_id", "instrument", "approved", "reasons"),
    "trial": ("trial_id", "kind", "n_cost", "description"),
    "freshness_check": ("scope", "summary"),
    "note": ("text",),
}
ID_FIELD = {"decision": "decision_id", "trade_entry": "trade_id", "trade_exit": "trade_id", "risk_assessment": "assessment_id", "trial": "trial_id"}
TRIAL_KINDS = ("strategy", "regime_definition", "selector", "study", "feature", "other")


class LedgerError(Exception):
    pass


class LedgerCorrupt(LedgerError):
    pass


class PointInTimeViolation(LedgerError):
    pass


class DuplicateRecord(LedgerError):
    pass


def path_for(directory=None):
    return os.path.join(directory or os.environ.get("AMI_LEDGER_DIR") or DEFAULT_DIR, FILE_NAME)


def _canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False, ensure_ascii=True)


def _hash_body(rec):
    body = {k: rec[k] for k in ("schema", "seq", "type", "recorded_at_ms", "as_of_ms", "payload", "prev_hash")}
    return hashlib.sha256(_canonical(body).encode("ascii")).hexdigest()


def _iso(ms):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ms / 1000.0))


def read_all(directory=None):
    """All records in file order. Raises LedgerCorrupt on a malformed line (a partial write must be investigated, never skipped)."""
    p = path_for(directory)
    if not os.path.exists(p):
        return []
    out = []
    with open(p, "r", encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.endswith("\n"):
                raise LedgerCorrupt("line %d is not newline-terminated (interrupted write?)" % n)
            try:
                out.append(json.loads(line))
            except ValueError:
                raise LedgerCorrupt("line %d is not valid JSON" % n)
    return out


def verify(directory=None):
    """Walk the whole chain. Returns {"ok": bool, "records": n, "problems": [...]}."""
    problems = []
    try:
        recs = read_all(directory)
    except LedgerCorrupt as e:
        return {"ok": False, "records": 0, "problems": [str(e)]}
    prev, last_rec_ms = GENESIS, 0
    for k, r in enumerate(recs):
        try:
            if r.get("seq") != k + 1:
                problems.append("record %d: seq %r (expected %d)" % (k + 1, r.get("seq"), k + 1))
            if r.get("prev_hash") != prev:
                problems.append("record %d: prev_hash does not match the previous record" % (k + 1))
            if r.get("hash") != _hash_body(r):
                problems.append("record %d: content does not match its hash (edited?)" % (k + 1))
            if r["recorded_at_ms"] < last_rec_ms:
                problems.append("record %d: recorded_at_ms goes backwards" % (k + 1))
            if r["as_of_ms"] is not None and r["as_of_ms"] > r["recorded_at_ms"]:
                problems.append("record %d: as_of is later than recorded_at" % (k + 1))
        except (KeyError, TypeError) as e:
            problems.append("record %d: malformed (%s)" % (k + 1, type(e).__name__))
            break
        prev, last_rec_ms = r.get("hash", ""), r.get("recorded_at_ms", last_rec_ms)
    return {"ok": not problems, "records": len(recs), "problems": problems}




def known_ids(rtype, directory=None):
    field = ID_FIELD.get(rtype)
    return {r["payload"][field] for r in read_all(directory) if r["type"] == rtype and field in r["payload"]} if field else set()


def _validate(rtype, payload, as_of_ms, now_ms, recs):
    if rtype not in REQUIRED:
        raise LedgerError("unknown record type %r" % rtype)
    if not isinstance(payload, dict):
        raise LedgerError("payload must be a dict")
    missing = [k for k in REQUIRED[rtype] if k not in payload]
    if missing:
        raise LedgerError("%s is missing required fields: %s" % (rtype, ", ".join(missing)))
    if as_of_ms is not None and as_of_ms > now_ms:
        raise PointInTimeViolation("as_of %s is later than the recording time %s: a record cannot describe the future" % (_iso(as_of_ms), _iso(now_ms)))
    if recs and now_ms < recs[-1]["recorded_at_ms"]:
        raise PointInTimeViolation("recording time %s is earlier than the previous record (%s): clock went backwards" % (_iso(now_ms), _iso(recs[-1]["recorded_at_ms"])))
    field = ID_FIELD.get(rtype)
    if field and any(r["type"] == rtype and r["payload"].get(field) == payload[field] for r in recs):
        raise DuplicateRecord("%s %s=%r is already in the ledger (append-only: no overwrite)" % (rtype, field, payload[field]))
    if rtype == "decision" and payload["decision_time_ms"] > now_ms:
        raise PointInTimeViolation("a decision cannot be recorded before its decision time")
    if rtype == "trade_entry":
        if payload["entry_ms"] > now_ms + 0:
            raise PointInTimeViolation("a trade entry cannot be recorded before the entry time")
        if not any(r["type"] == "decision" and r["payload"]["decision_id"] == payload["decision_id"] for r in recs):
            raise LedgerError("trade_entry refers to decision %r which is not in the ledger" % payload["decision_id"])
        if not isinstance(payload["features"], dict) or not payload["features"]:
            raise LedgerError("trade_entry must preserve the features present at the decision (features is empty)")
    if rtype == "trade_exit":
        if payload["exit_ms"] > now_ms:
            raise PointInTimeViolation("a trade exit cannot be recorded before the exit time")
        if payload["exit_reason"] == "data_end":
            raise LedgerError("a data_end exit is not a finished trade and must not be recorded as an outcome")
        if not any(r["type"] == "trade_entry" and r["payload"]["trade_id"] == payload["trade_id"] for r in recs):
            raise LedgerError("trade_exit refers to trade %r which has no trade_entry" % payload["trade_id"])
    if rtype == "trial":
        if payload["kind"] not in TRIAL_KINDS:
            raise LedgerError("trial kind must be one of %s" % ", ".join(TRIAL_KINDS))
        if not isinstance(payload["n_cost"], int) or payload["n_cost"] < 1:
            raise LedgerError("trial n_cost must be a positive integer")


def append(rtype, payload, as_of_ms=None, now_ms=None, directory=None):
    """Append one record. Returns the stored record. Refuses (raises) rather than repairing anything."""
    now_ms = int(time.time() * 1000) if now_ms is None else int(now_ms)
    p = path_for(directory)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    recs = read_all(directory)
    chk = verify(directory)
    if not chk["ok"]:
        raise LedgerCorrupt("ledger fails verification, nothing appended: " + "; ".join(chk["problems"][:3]))
    _validate(rtype, payload, as_of_ms, now_ms, recs)
    rec = {"schema": SCHEMA_VERSION, "seq": len(recs) + 1, "type": rtype, "recorded_at_ms": now_ms, "recorded_at_utc": _iso(now_ms),
           "as_of_ms": as_of_ms, "as_of_utc": None if as_of_ms is None else _iso(as_of_ms), "payload": payload,
           "prev_hash": recs[-1]["hash"] if recs else GENESIS}
    rec["hash"] = _hash_body(rec)
    line = _canonical(rec) + "\n"
    fd = os.open(p, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)       # O_APPEND: the write can only ever add to the end
    try:
        os.write(fd, line.encode("ascii"))
        os.fsync(fd)
    finally:
        os.close(fd)
    return rec


def trial_count(directory=None):
    """Total multiple-testing burden recorded in the ledger (sum of n_cost over all trial rows)."""
    return sum(r["payload"]["n_cost"] for r in read_all(directory) if r["type"] == "trial")


def summary(directory=None):
    recs = read_all(directory)
    by = {}
    for r in recs:
        by[r["type"]] = by.get(r["type"], 0) + 1
    return {"records": len(recs), "by_type": by, "trial_count": trial_count(directory), "verify": verify(directory)["ok"]}


if __name__ == "__main__":
    import sys
    d = sys.argv[1] if len(sys.argv) > 1 else None
    v = verify(d)
    print(json.dumps({"summary": summary(d), "problems": v["problems"]}, indent=1))
    sys.exit(0 if v["ok"] else 1)
