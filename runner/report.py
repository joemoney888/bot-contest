"""Print the standings from logs/deals_<LLM>.json. Usage: python report.py [--empty ChatGPT:B] [--points 5,3]"""
import json, os, sys
import contest_config as k, scoring

LOGS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "logs")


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
    print(scoring.format_table(scoring.standings(scoring.closed_trades(deals), pts, empty)))


if __name__ == "__main__":
    main(sys.argv[1:])
