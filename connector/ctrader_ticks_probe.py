"""Read-only probe: can the FxPro demo stream tick prices (spot events) and depth of market (level 2)
through the Open API? Subscribes for DURATION seconds to GBPUSD, XAUUSD and #USNDAQ100 on the demo account
whose id ends in the digits in config/accounts.json (GLM's), counts events, then unsubscribes by closing.
It writes COUNTS ONLY to logs/ticks_probe.json: no prices, no quotes (raw broker data stays out of the repo).
No orders. Live accounts refused. Secrets from environment variables, never printed.
Message numbers: spots 2127/2128/2131 are confirmed in public Open API bindings. The depth numbers below
(2156 req, 2157 res, 2155 event) are from memory and unverified; if wrong the probe logs the error and stops."""
import asyncio, json, os, sys, time
from collections import Counter
import ctrader_read as c

SPOTS_REQ, SPOTS_RES, SPOT_EVENT = 2127, 2128, 2131
DEPTH_REQ, DEPTH_RES, DEPTH_EVENT = 2156, 2157, 2155
SYMBOLS_REQ, SYMBOLS_RES = 2114, 2115
NAMES = ("GBPUSD", "XAUUSD", "#USNDAQ100")
DURATION = int(os.environ.get("PROBE_SECONDS", "60"))
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "logs", "ticks_probe.json")
CFG = os.path.join(HERE, "..", "config", "accounts.json")


def pick_account(accounts, tail):
    """The single DEMO account whose id ends in `tail`; raise otherwise (never live, never ambiguous)."""
    hits = [a for a in accounts if str(a["ctidTraderAccountId"]).endswith(str(tail))]
    if len(hits) != 1:
        raise RuntimeError("expected exactly one account ending %s, found %d" % (tail, len(hits)))
    if hits[0].get("isLive"):
        raise RuntimeError("refusing a live account")
    return hits[0]["ctidTraderAccountId"]


def tally(messages, id_to_name):
    """Count spot and depth events per symbol from raw messages; returns counts only."""
    spots, depth, book, other = Counter(), Counter(), {}, Counter()
    for m in messages:
        pt, p = m.get("payloadType"), m.get("payload", {})
        name = id_to_name.get(p.get("symbolId"), "?")
        if pt == SPOT_EVENT:
            spots[name] += 1
        elif pt == DEPTH_EVENT:
            depth[name] += 1
            ids = book.setdefault(name, set())
            ids.update(q.get("id") for q in p.get("newQuotes", []))
            ids.difference_update(p.get("deletedQuotes", []))
            book[name] = ids
        else:
            other[pt] += 1
    return {"spot_events": dict(spots), "depth_events": dict(depth),
            "max_book_levels_end": {k: len(v) for k, v in book.items()}, "other_payload_types": dict(other)}


async def run(ws, cid, secret, token, tail):
    link = c.Link(ws)
    await link.call(c.APP_AUTH_REQ, {"clientId": cid, "clientSecret": secret}, c.APP_AUTH_RES)
    acc = await link.call(c.ACC_LIST_REQ, {"accessToken": token}, c.ACC_LIST_RES)
    aid = pick_account(acc.get("ctidTraderAccount", []), tail)
    await link.call(c.ACC_AUTH_REQ, {"ctidTraderAccountId": aid, "accessToken": token}, c.ACC_AUTH_RES)
    light = (await link.call(SYMBOLS_REQ, {"ctidTraderAccountId": aid}, SYMBOLS_RES)).get("symbol", [])
    id_to_name = {s["symbolId"]: s["symbolName"] for s in light if s.get("symbolName") in NAMES}
    ids = list(id_to_name)
    result = {"symbols_found": sorted(id_to_name.values()), "seconds": DURATION}
    await link.call(SPOTS_REQ, {"ctidTraderAccountId": aid, "symbolId": ids}, SPOTS_RES)
    result["spots_subscribe"] = "ok"
    try:
        await link.call(DEPTH_REQ, {"ctidTraderAccountId": aid, "symbolId": ids}, DEPTH_RES)
        result["depth_subscribe"] = "ok"
    except Exception as e:
        result["depth_subscribe"] = "failed: %s" % str(e)[:150]
    msgs, end = [], time.time() + DURATION
    while time.time() < end:
        try:
            raw = await asyncio.wait_for(ws.recv(), max(0.1, end - time.time()))
        except asyncio.TimeoutError:
            break
        msgs.append(json.loads(raw))
    result.update(tally(msgs, id_to_name))
    return result


async def main():
    need = ["CTRADER_CLIENT_ID", "CTRADER_CLIENT_SECRET", "CTRADER_ACCESS_TOKEN"]
    if any(not os.environ.get(k) for k in need):
        print("missing secrets:", ", ".join(k for k in need if not os.environ.get(k))); return 2
    tail = json.load(open(CFG))["GLM"]
    import websockets
    try:
        async with websockets.connect(c.HOST, max_size=32 * 2**20) as ws:
            res = await run(ws, *[os.environ[k] for k in need], tail)
    except Exception as e:  # never include secrets in the message
        print("probe error:", type(e).__name__, str(e)[:200]); return 1
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(res, open(OUT, "w"), indent=1)
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
