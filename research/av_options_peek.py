import os, json, urllib.request, urllib.parse
key = os.environ["ALPHA_VANTAGE_API_KEY"]
u = "https://www.alphavantage.co/query?" + urllib.parse.urlencode({"function": "REALTIME_OPTIONS", "symbol": "SPY", "apikey": key})
d = json.loads(urllib.request.urlopen(u, timeout=30).read().decode())
print("message:", str(d.get("message"))[:300].replace(key, "***"))
print("rows:", len(d.get("data", [])))
for r in d.get("data", [])[:2]:
    print(json.dumps(r)[:400].replace(key, "***"))
