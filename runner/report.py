"""Print the standings from logs/deals_<LLM>.json. Usage: python report.py [--empty ChatGPT:B] [--points 5,3]"""
import csv, json, os, sys
from datetime import datetime, timedelta, timezone, date
import contest_config as k, scoring

LOGS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "logs")
HERE_CFG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config")


def main(argv):
    empty = [tuple(a.split(":")) for a in argv if ":" in a and not a.startswith("--")]
    pts = (5, 3, 1)
    if "--points" in argv:
        pts = tuple(int(x) for x in argv[argv.index("--points") + 1].split(","))
    if "--empty" in argv:
        empty = [tuple(argv[argv.index("--empty") + 1].split(":"))]
    deals = []
    for llm in k.LLMS:
        p = os.path.join(LOGS, "deals_%s.json" % llm)
        if os.path.exists(p):
            deals += json.load(open(p))
    now = datetime.now(timezone.utc); now_ms = int(now.timestamp() * 1000)
    starts, faults = {}, {}
    sp = os.path.join(HERE_CFG, "live_start.json")
    if os.path.exists(sp):
        starts = {lab: date.fromisoformat(d) for lab, d in json.load(open(sp)).items()}
    ep = os.path.join(LOGS, "bot_events.csv")
    if os.path.exists(ep):
        for r in csv.DictReader(open(ep)):
            if r["code"] in scoring.FAULT_CODES:
                faults.setdefault(r["label"], set()).add(date.fromisoformat(r["ts_utc"][:10]))
    through = now.date() - timedelta(days=1)                       # only full days count
    labels = sorted(starts)
    idle = scoring.idle_report(deals, labels, starts, through, now_ms, faults, empty)
    print(scoring.format_table(scoring.standings(scoring.closed_trades(deals), pts, empty, idle)))
    for lab, v in idle.items():
        print("%s idle days: %d (%+.2f R)" % (lab, len(v["idle_days"]), v["deduction_r"]))


if __name__ == "__main__":
    main(sys.argv[1:])
