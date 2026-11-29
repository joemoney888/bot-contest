"""Read-only: for every DEMO account on the token, list the symbols that match the contest keywords
and log their trading specs (digits, lot size, min/step/max volume) to logs/symbols.csv. No orders.
Live accounts are skipped. Secrets come from environment variables only and are never printed.
Only the last 4 digits of each account id are written."""
import asyncio, csv, os, sys
import ctrader_read as c

SYMBOLS_REQ, SYMBOLS_RES = 2114, 2115
SYMBOL_BY_ID_REQ, SYMBOL_BY_ID_RES = 2116, 2117
# slot A forex, slot B commodities, slot C index (names vary by broker, so match on fragments)
KEYS = ("GBPUSD", "EURUSD", "XAUUSD", "XAGUSD", "OIL", "WTI", "BRENT", "NAS", "NDX", "NDAQ", "US100", "USTEC", "SPX", "US500", "US30", "DJ", "WS30")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "logs", "symbols.csv")
FIELDS = ["account_tail", "symbolId", "name", "digits", "lotSize", "minVolume", "stepVolume", "maxVolume"]


def match(light, keys=KEYS):
    return [s for s in light if any(k in str(s.get("symbolName", "")).upper() for k in keys)]


async def read_symbols(ws, client_id, client_secret, token):
    link = c.Link(ws)
    await link.call(c.APP_AUTH_REQ, {"clientId": client_id, "clientSecret": client_secret}, c.APP_AUTH_RES)
    acc = await link.call(c.ACC_LIST_REQ, {"accessToken": token}, c.ACC_LIST_RES)
    rows, totals = [], {}
    for a in acc.get("ctidTraderAccount", []):
        if a.get("isLive"):
            continue
        aid = a["ctidTraderAccountId"]; tail = "..." + str(aid)[-4:]
        await link.call(c.ACC_AUTH_REQ, {"ctidTraderAccountId": aid, "accessToken": token}, c.ACC_AUTH_RES)
        light = (await link.call(SYMBOLS_REQ, {"ctidTraderAccountId": aid}, SYMBOLS_RES)).get("symbol", [])
        totals[tail] = len(light)
        want = match(light)[:60]
        spec, ids = {}, [s["symbolId"] for s in want]
        for i in range(0, len(ids), 15):
            full = await link.call(SYMBOL_BY_ID_REQ, {"ctidTraderAccountId": aid, "symbolId": ids[i:i + 15]}, SYMBOL_BY_ID_RES)
            spec.update({s["symbolId"]: s for s in full.get("symbol", [])})
        for s in want:
            f = spec.get(s["symbolId"], {})
            rows.append({"account_tail": tail, "symbolId": s["symbolId"], "name": s.get("symbolName"),
                         **{k: f.get(k) for k in ("digits", "lotSize", "minVolume", "stepVolume", "maxVolume")}})
    return totals, rows


async def main():
    need = ["CTRADER_CLIENT_ID", "CTRADER_CLIENT_SECRET", "CTRADER_ACCESS_TOKEN"]
    if any(not os.environ.get(k) for k in need):
        print("missing secrets:", ", ".join(k for k in need if not os.environ.get(k))); return 2
    import websockets
    try:
        async with websockets.connect(c.HOST, max_size=32 * 2**20) as ws:
            totals, rows = await read_symbols(ws, *[os.environ[k] for k in need])
    except Exception as e:  # never include secrets in the message
        print("symbols error:", type(e).__name__, str(e)[:200]); return 1
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
    for r in rows: print(r)
    print("symbols per account:", totals, "matched rows:", len(rows))
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
