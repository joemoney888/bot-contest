"""Read-only CLI for Ami's seven-asset analysis skills."""
import argparse
import csv
import gzip
import json
import os
import re
from datetime import datetime, timezone

from .core import analyze_asset, analyze_timeframes, analyze_correlations

HERE = os.path.dirname(os.path.abspath(__file__))
RESEARCH = os.path.dirname(HERE)
DATA = os.path.join(RESEARCH, "data")
PROFILES = os.path.join(HERE, "assets.json")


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
            {"ambiguous":[s.get("name") for s in matches]} if matches else None)
    return resolved


def read_bars(symbol, period):
    path = os.path.join(DATA, "bars", "%s_%s.csv.gz" % (safe(symbol), period))
    if not os.path.isfile(path):
        return []
    with gzip.open(path, "rt", newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def main():
    parser = argparse.ArgumentParser(description="Run Ami's read-only skills on already collected data.")
    parser.add_argument("--periods", default="H1,D1,M15", help="Existing bar periods, comma separated.")
    args = parser.parse_args()
    report = {"generated_utc":datetime.now(timezone.utc).isoformat(),
        "mode":"read_only_local_data_only","assets":{},"correlations":None,
        "sentiment":"unavailable_without_external_provider_payload"}
    symbols_path = os.path.join(DATA, "symbols.json")
    if not os.path.isfile(symbols_path):
        report["status"] = "missing_symbols_file"
        print(json.dumps(report, indent=2))
        return
    with open(symbols_path, encoding="utf-8") as handle:
        symbols = json.load(handle)
    profiles = read_profiles()
    resolved = resolve_symbols(profiles, symbols)
    periods = [p.strip().upper() for p in args.periods.split(",") if p.strip()]
    correlation_input = {}
    for profile in profiles:
        asset_id = profile["id"]
        broker_symbol = resolved[asset_id]
        item = {"display_name":profile["display_name"],"broker_symbol":broker_symbol}
        if not isinstance(broker_symbol, str):
            item["status"] = "unresolved_broker_symbol"
            report["assets"][asset_id] = item
            continue
        tf_bars = {p:read_bars(broker_symbol,p) for p in periods}
        tf_bars = {p:rows for p,rows in tf_bars.items() if rows}
        base = tf_bars.get("H1", next(iter(tf_bars.values()), []))
        item["asset"] = analyze_asset(asset_id,base,"H1" if "H1" in tf_bars else (next(iter(tf_bars)) if tf_bars else "H1"))
        item["timeframes"] = analyze_timeframes(asset_id,tf_bars)
        item["status"] = "analysed" if item["asset"]["status"] == "completed" else item["asset"]["status"]
        report["assets"][asset_id] = item
        if "H1" in tf_bars:
            correlation_input[asset_id] = tf_bars["H1"]
    report["correlations"] = analyze_correlations(correlation_input)
    report["status"] = "completed_with_gaps" if any(x.get("status") != "analysed" for x in report["assets"].values()) else "completed"
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
