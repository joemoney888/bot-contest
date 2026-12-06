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
REPORT_VERSION = 2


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


def build_report(periods, now_ms, data_dir=None, config=None):
    cfg = config or load_config()
    data_dir = data_dir or DATA
    report = {"report_version": REPORT_VERSION, "snapshot_utc": _iso(now_ms),
              "generated_utc": datetime.now(timezone.utc).isoformat(),
              "mode": "read_only_local_data_only",
              "independence": "Descriptive research record. Not read by strategy discovery, backtesting, candidate ranking, strategy selection or paper trading.",
              "calendar_basis": cfg["calendar"]["basis"], "calendar_verified": False,
              "assets": {}, "correlations": None, "warnings": [],
              "sentiment": "dormant_unavailable_without_external_provider_payload"}
    symbols_path = os.path.join(data_dir, "symbols.json")
    if not os.path.isfile(symbols_path):
        report["status"] = "missing_symbols_file"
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
            continue
        tf_bars = {p: read_bars(broker_symbol, p, data_dir) for p in periods}
        tf_bars = {p: rows for p, rows in tf_bars.items() if rows}
        item["timeframes"] = analyze_timeframes(asset_id, tf_bars, now_ms=now_ms, required=periods, config=cfg)
        frames = item["timeframes"]["timeframes"]
        item["asset"] = frames.get("H1") or (next(iter(frames.values())) if frames else {"status": "insufficient_data"})
        if item["timeframes"]["status"] == "completed":
            item["status"] = "analysed"
        else:
            item["status"] = "analysed_with_warnings" if frames else "no_data"
            for reason in item["timeframes"].get("refusal_reasons", []):
                report["warnings"].append("%s: combined timeframe verdict refused - %s" % (asset_id, reason))
        report["assets"][asset_id] = item
        if "H1" in tf_bars:
            correlation_input[asset_id] = tf_bars["H1"]
    report["correlations"] = analyze_correlations(correlation_input, timeframe="H1", now_ms=now_ms, config=cfg)
    for name, why in report["correlations"]["instruments_excluded"].items():
        report["warnings"].append("%s excluded from correlations - %s" % (name, why))
    report["status"] = "completed" if all(x.get("status") == "analysed" for x in report["assets"].values()) else "completed_with_warnings"
    return report


def render_text(report):
    lines = ["Ami analysis snapshot %s  (status: %s)" % (report["snapshot_utc"], report.get("status")),
             "Calendar: %s (not broker-verified)" % report.get("calendar_basis"), ""]
    for asset_id, item in report["assets"].items():
        tfs = item.get("timeframes") or {}
        lines.append("%s [%s] verdict=%s common_as_of=%s" % (asset_id, item.get("broker_symbol"), tfs.get("alignment"), tfs.get("common_as_of_utc")))
        for tf, a in (tfs.get("timeframes") or {}).items():
            fr = a.get("freshness") or {}
            pct = (a.get("atr14_pct_percentile") or {}).get("percentile")
            atr = (a.get("metrics") or {}).get("atr14_pct")
            lines.append("   %-3s %-10s age=%sh missing=%s direction=%s atr%%=%s pctile=%s current=%s" % (
                tf, fr.get("status"), fr.get("age_hours"), fr.get("missing_expected_bars"), a.get("direction"),
                "%.3f" % atr if atr is not None else "-", "%.0f" % pct if pct is not None else "-", a.get("metrics_current")))
    lines.append("")
    lines.extend("WARNING: " + w for w in report["warnings"])
    return "\n".join(lines)


def write_report_file(report, directory):
    """Append-only: a new file named for the snapshot time; an existing file is never overwritten."""
    os.makedirs(directory, exist_ok=True)
    name = "ami_analysis_%s.json" % re.sub(r"[^0-9TZ]", "", report["snapshot_utc"].replace("+00:00", "Z"))
    path = os.path.join(directory, name)
    with open(path, "x", encoding="utf-8") as handle:       # 'x' fails if the file exists
        json.dump(report, handle, indent=2, allow_nan=False)
    return path


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run Ami's read-only skills on already collected data.")
    parser.add_argument("--periods", default="H1,D1,M15", help="Existing bar periods, comma separated.")
    parser.add_argument("--snapshot-utc", default=None, help="Snapshot time, ISO 8601 UTC (default: now).")
    parser.add_argument("--format", choices=["json", "text"], default="json")
    parser.add_argument("--write-report", metavar="DIR", default=None,
                        help="Also write a new dated JSON file into DIR (never overwrites). Not used by default.")
    args = parser.parse_args(argv)
    periods = [p.strip().upper() for p in args.periods.split(",") if p.strip()]
    bad = [p for p in periods if p not in PERIOD_MS]
    if bad:
        parser.error("unsupported period(s): %s" % ",".join(bad))
    report = build_report(periods, parse_snapshot(args.snapshot_utc))
    if args.write_report:
        report["written_to"] = write_report_file(report, args.write_report)
    print(render_text(report) if args.format == "text" else json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
