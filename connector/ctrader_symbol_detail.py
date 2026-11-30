"""Read-only: print every field of the light and full symbol record for one symbol (default #USNDAQ100) on the GLM demo account, to look for expiry/roll
information. Prints field names and short values only; no orders; no secrets printed."""
import asyncio, json, os, sys
import ctrader_read as c

NAME = sys.argv[1] if len(sys.argv) > 1 else "#USNDAQ100"


async def main():
    need = ["CTRADER_CLIENT_ID", "CTRADER_CLIENT_SECRET", "CTRADER_ACCESS_TOKEN"]
    if any(not os.environ.get(k) for k in need):
        print("missing secrets"); return 2
    import websockets
    cid, cs, tok = [os.environ[k] for k in need]
    cfg = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config", "accounts.json")))
    async with websockets.connect(c.HOST, max_size=32 * 2**20) as ws:
        link = c.Link(ws)
        await link.call(c.APP_AUTH_REQ, {"clientId": cid, "clientSecret": cs}, c.APP_AUTH_RES)
        acc = await link.call(c.ACC_LIST_REQ, {"accessToken": tok}, c.ACC_LIST_RES)
        a = next(x for x in acc["ctidTraderAccount"] if str(x["ctidTraderAccountId"]).endswith(cfg["GLM"]) and not x.get("isLive"))
        aid = a["ctidTraderAccountId"]
        await link.call(c.ACC_AUTH_REQ, {"ctidTraderAccountId": aid, "accessToken": tok}, c.ACC_AUTH_RES)
        light = (await link.call(2114, {"ctidTraderAccountId": aid}, 2115)).get("symbol", [])
        hit = [s for s in light if NAME.upper() in str(s.get("symbolName", "")).upper()]
        print("matches:", [(s.get("symbolName"), s.get("symbolId")) for s in hit])
        for s in hit[:3]:
            print("LIGHT", json.dumps(s)[:400])
            full = (await link.call(2116, {"ctidTraderAccountId": aid, "symbolId": [s["symbolId"]]}, 2117)).get("symbol", [{}])[0]
            for h in full.get("holiday", []):
                print("HOLIDAY", json.dumps(h)[:400])
            for k_, v in full.items():
                sv = json.dumps(v)
                print("FULL", k_, sv[:160])
    return 0

if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
