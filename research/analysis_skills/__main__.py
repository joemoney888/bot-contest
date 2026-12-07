"""Read-only CLI for Ami's seven-asset analysis skills.

Prints a JSON (or text) snapshot report. It writes a file only when --write-report DIR is given,
and then only as a NEW dated file (append-only: it refuses to overwrite). It is not wired into
any workflow, schedule, strategy search, backtest, ranking or paper-trading code.
"""
import argparse
import csv
import gzip
import json
import os
import re
import sys
from datetime import datetime, timezone

from .core import (PERIOD_MS, analyze_correlations, analyze_timeframes, load_config, _iso)

HERE = os.path.dirname(os.path.abspath(__file__))
RESEARCH = os.path.dirname(HERE)
DATA = os.path.join(RESEARCH, "data")
PROFILES = os.path.join(HERE, "assets.json")
REPORT_VERSION = 3


def norm(value):
    return re.sub(r"[^A-Z0-9]", "", str(value).upper())


def safe(value):
    return "".join(ch if ch.isalnum() else "_" for ch in value)


def read_profiles():
    with open(PROFILES, encoding="utf-8") as handle:
        return json.load(handle)["assets"]


def resolve_symbols(profiles, symbols):
    available = symbols.get("symbols", [])
    resolved = {}
    for profile in profiles:
        candidates = {norm(profile["id"])} | {norm(x) for x in profile["broker_symbol_candidates"]}
        matches = [s for s in available if norm(s.get("name", "")) in candidates]
        resolved[profile["id"]] = matches[0]["name"] if len(matches) == 1 else (
            {"ambiguous": [s.get("name") for s in matches]} if matches else None)
    return resolved


def read_bars(symbol, period, data_dir=None):
    path = os.path.join(data_dir or DATA, "bars", "%s_%s.csv.gz" % (safe(symbol), period))
    if not os.path.isfile(path):
        return []
    with gzip.open(path, "rt", newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def parse_snapshot(text):
    if not text:
        return int(datetime.now(timezone.utc).timestamp() * 1000)
    parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return int(parsed.timestamp() * 1000)


def summarise_assets(assets, required_count):
    """Report-level data currency, kept separate from whether the program ran."""
    fresh = total = 0
    for item in assets.values():
        tfs = (item.get("timeframes") or {}).get("timeframes") or {}
        for a in tfs.values():
            total += 1
            fresh += 1 if a.get("data_status") == "fresh" else 0
    if total == 0:
        return "unavailable", fresh, total
    return ("all_current" if fresh == total else "none_current" if fresh == 0 else "partially_current"), fresh, total


def build_report(periods, now_ms, data_dir=None, config=None):
    cfg = config or load_config()
    data_dir = data_dir or DATA
    report = {"report_version": REPORT_VERSION, "snapshot_utc": _iso(now_ms), "snapshot_epoch_ms": now_ms,
              "generated_utc": datetime.now(timezone.utc).isoformat(),
              "mode": "read_only_local_data_only",
              "independence": "Descriptive research record. Not read by strategy discovery, backtesting, candidate ranking, strategy selection or paper trading.",
              "status_meaning": "`status`/`execution_status` say only whether the program ran. Data currency is `data_status`; data-quality problems are in `data_quality_warnings`.",
              "timestamp_semantics": "Bar timestamps are OPEN times (UTC). Every close shown is NOMINAL (open + period). No broker session close is verified.",
              "calendar_basis": cfg["calendar"]["basis"], "calendar_verified": False,
              "assets": {}, "correlations": None, "data_quality_warnings": [],
              "sentiment": "dormant_unavailable_without_external_provider_payload"}
    symbols_path = os.path.join(data_dir, "symbols.json")
    if not os.path.isfile(symbols_path):
        report.update(status="missing_symbols_file", execution_status="missing_symbols_file", data_status="unavailable")
        return report
    with open(symbols_path, encoding="utf-8") as handle:
        symbols = json.load(handle)
    profiles = read_profiles()
    resolved = resolve_symbols(profiles, symbols)
    correlation_input = {}
    for profile in profiles:
        asset_id = profile["id"]
        broker_symbol = resolved[asset_id]
        item = {"display_name": profile["display_name"], "broker_symbol": broker_symbol}
        if not isinstance(broker_symbol, str):
            item["status"] = "unresolved_broker_symbol"
            report["assets"][asset_id] = item
            report["data_quality_warnings"].append("%s: broker symbol unresolved" % asset_id)
            continue
        tf_bars = {p: read_bars(broker_symbol, p, data_dir) for p in periods}
        tf_bars = {p: rows for p, rows in tf_bars.items() if rows}
        item["timeframes"] = analyze_timeframes(asset_id, tf_bars, now_ms=now_ms, required=periods, config=cfg)
        tfs = item["timeframes"]
        frames = tfs["timeframes"]
        item["asset"] = frames.get("H1") or (next(iter(frames.values())) if frames else {"status": "unavailable"})
        item["status"] = "analysed"                                   # execution only
        item["data_status"] = {tf: a.get("data_status") for tf, a in frames.items()}
        item["combined_verdict_status"] = tfs["combined_verdict_status"]
        if tfs["combined_verdict_status"] == "refused":
            for reason in tfs.get("refusal_reasons", []):
                report["data_quality_warnings"].append("%s: combined timeframe verdict refused - %s" % (asset_id, reason))
        for tf, a in frames.items():
            if a.get("data_status") in ("stale", "unknown", "unavailable"):
                report["data_quality_warnings"].append("%s %s data is %s" % (asset_id, tf, a["data_status"]))
        report["assets"][asset_id] = item
        if "H1" in tf_bars:
            correlation_input[asset_id] = tf_bars["H1"]
    report["correlations"] = analyze_correlations(correlation_input, timeframe="H1", now_ms=now_ms, config=cfg)
    for name, why in report["correlations"]["instruments_excluded"].items():
        report["data_quality_warnings"].append("%s excluded from H1 correlations - %s" % (name, why))
    data_status, fresh, total = summarise_assets(report["assets"], len(periods))
    report.update(status="completed", execution_status="completed", data_status=data_status,
                  fresh_timeframe_count=fresh, timeframe_count=total)
    return report


def render_text(report):
    lines = ["Ami analysis snapshot %s" % report["snapshot_utc"],
             "execution: %s | data: %s (%s of %s timeframe readings fresh) | %d data-quality warning(s)" % (
                 report.get("execution_status"), report.get("data_status"), report.get("fresh_timeframe_count"),
                 report.get("timeframe_count"), len(report["data_quality_warnings"])),
             "Calendar: %s (NOT broker-verified). Closes are nominal (open + period)." % report.get("calendar_basis"), ""]
    for asset_id, item in report["assets"].items():
        tfs = item.get("timeframes") or {}
        lines.append("%s [%s] combined_verdict=%s" % (asset_id, item.get("broker_symbol"), tfs.get("combined_verdict_status")))
        for tf, a in (tfs.get("timeframes") or {}).items():
            fr = a.get("freshness") or {}
            pct = (a.get("atr14_pct_percentile") or {}).get("percentile")
            atr = (a.get("metrics") or {}).get("atr14_pct")
            lines.append("   %-3s data=%-8s own_as_of=%s age=%sh direction=%s atr%%=%s pctile=%s" % (
                tf, a.get("data_status"), a.get("measurement_as_of_utc"), fr.get("age_hours"), a.get("direction"),
                "%.3f" % atr if atr is not None else "-", "%.0f" % pct if pct is not None else "-"))
    corr = report.get("correlations") or {}
    lines.append("")
    lines.append("H1 correlations: %d instruments, as of %s, excluded: %s" % (
        len(corr.get("instruments_used", [])), corr.get("as_of_utc"), list(corr.get("instruments_excluded", {})) or "none"))
    lines.extend("WARNING: " + w for w in report["data_quality_warnings"])
    return "\n".join(lines)


def report_filename(snapshot_ms):
    """Millisecond-resolution name, so reports for snapshots a millisecond apart never collide."""
    moment = datetime.fromtimestamp(snapshot_ms / 1000.0, timezone.utc)
    return "ami_analysis_%s%03dZ.json" % (moment.strftime("%Y%m%dT%H%M%S"), snapshot_ms % 1000)


def write_report_file(report, directory):
    """Append-only: a new file named for the snapshot time (to the millisecond). An existing file is never
    overwritten; a second report for the same millisecond is refused with FileExistsError."""
    payload = json.dumps(report, indent=2, allow_nan=False)        # fail before touching the disk
    os.makedirs(directory, exist_ok=True)
    path = os.path.join(directory, report_filename(report["snapshot_epoch_ms"]))
    with open(path, "x", encoding="utf-8") as handle:               # 'x' fails if the file exists
        handle.write(payload)
    return path


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run Ami's read-only skills on already collected data.")
    parser.add_argument("--periods", default="H1,D1,M15", help="Existing bar periods, comma separated.")
    parser.add_argument("--snapshot-utc", default=None, help="Snapshot time, ISO 8601 UTC (default: now).")
    parser.add_argument("--data-dir", default=None, help="Data directory (default: research/data). Read only.")
    parser.add_argument("--format", choices=["json", "text"], default="json")
    parser.add_argument("--write-report", metavar="DIR", default=None,
                        help="Also write a new dated JSON file into DIR (never overwrites). Not used by default.")
    args = parser.parse_args(argv)
    periods = [p.strip().upper() for p in args.periods.split(",") if p.strip()]
    bad = [p for p in periods if p not in PERIOD_MS]
    if bad:
        parser.error("unsupported period(s): %s" % ",".join(bad))
    report = build_report(periods, parse_snapshot(args.snapshot_utc), data_dir=args.data_dir)
    if args.write_report:
        report["written_to"] = write_report_file(report, args.write_report)
    print(render_text(report) if args.format == "text" else json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
