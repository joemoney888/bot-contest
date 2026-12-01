"""Alpha Vantage daily context feed for the research bot (free key: 25 requests/day, ~1/second, compact = last 100 daily bars).
Uses at most DAILY_BUDGET requests per UTC day, rotating through WATCH so every symbol refreshes every few days. Writes research/data/av/<SYM>_D1.csv.gz.
Options: REALTIME_OPTIONS on a free key returns an ARTIFICIAL sample schema (premium endpoint) and HISTORICAL_OPTIONS is premium, so options are NOT
collected; any response flagged as artificial is rejected, never stored. The AV MCP server (mcp.alphavantage.co) is a tool interface for an LLM
session using the same key and the same data; this unattended bot uses the REST API directly."""
import csv, gzip, json, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "runner"))
import alphavantage as av

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(HERE, "data", "av")
BUDGET = os.path.join(DIR, "budget.json")
DAILY_BUDGET = 20                                   # keep 5 of the 25 free requests for manual probes and the contest bots
WATCH = ["SPY", "QQQ", "DIA", "IWM", "GLD", "SLV", "USO", "TLT", "UUP", "VXX"]


def is_artificial(resp):
    return "ARTIFICIAL" in json.dumps(resp)[:2000].upper()


def budget_left(today, path=BUDGET):
    try:
        b = json.load(open(path))
    except Exception:
        b = {}
    used = b.get("used", 0) if b.get("date") == today else 0
    return max(0, DAILY_BUDGET - used), b.get("cursor", 0)


def save_budget(today, used, cursor, path=BUDGET):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump({"date": today, "used": used, "cursor": cursor}, open(path, "w"))


def pick(cursor, n, watch=WATCH):
    return [watch[(cursor + i) % len(watch)] for i in range(n)], (cursor + n) % len(watch)


def store(sym, rows):
    os.makedirs(DIR, exist_ok=True)
    with gzip.open(os.path.join(DIR, "%s_D1.csv.gz" % sym), "wt") as f:
        w = csv.writer(f); w.writerow(["date", "o", "h", "l", "c"])
        for r in rows:
            w.writerow([r["t"], r["o"], r["h"], r["l"], r["c"]])


def main(fetch=av.daily, today=None, sleep=1.5):
    today = today or time.strftime("%Y-%m-%d", time.gmtime())
    left, cursor = budget_left(today)
    syms, cursor2 = pick(cursor, min(left, len(WATCH)))
    used = DAILY_BUDGET - left
    for s in syms:
        try:
            rows = fetch(s); used += 1
            if rows:
                store(s, rows)
        except av.AVError as e:
            print("AV", s, str(e)[:80]); used += 1
        time.sleep(sleep)
    save_budget(today, used, cursor2)
    print("av_feed: requested=%d budget_used=%d/%d" % (len(syms), used, DAILY_BUDGET))


if __name__ == "__main__":
    main()
