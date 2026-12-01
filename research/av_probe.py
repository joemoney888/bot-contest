"""Three-request probe of what this Alpha Vantage key can do (free allowance is 25 requests/day). Prints shapes and messages only, never the key."""
import os, sys, json, time, urllib.request, urllib.parse
BASE = "https://www.alphavantage.co/query"


def call(params):
    key = os.environ.get("ALPHA_VANTAGE_API_KEY")
    if not key:
        return "NO_KEY (secret ALPHA_VANTAGE_API_KEY not available to this workflow)"
    try:
        with urllib.request.urlopen(BASE + "?" + urllib.parse.urlencode(dict(params, apikey=key)), timeout=30) as r:
            d = json.loads(r.read().decode())
    except Exception as e:
        return "ERROR " + type(e).__name__
    for bad in ("Error Message", "Note", "Information"):
        if bad in d:
            return "%s: %s" % (bad, str(d[bad])[:160].replace(key, "***"))
    ks = list(d)[:4]
    n = len(d.get("data", [])) if isinstance(d.get("data"), list) else None
    return "OK keys=%s data_rows=%s" % (ks, n)


for name, p in [("daily SPY", {"function": "TIME_SERIES_DAILY", "symbol": "SPY", "outputsize": "compact"}),
                ("realtime options SPY", {"function": "REALTIME_OPTIONS", "symbol": "SPY"}),
                ("historical options SPY", {"function": "HISTORICAL_OPTIONS", "symbol": "SPY", "date": "2026-11-20"})]:
    print("%-24s %s" % (name, call(p))); time.sleep(3)             # free keys allow about 1 request per second
