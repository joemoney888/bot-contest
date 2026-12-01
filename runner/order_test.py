"""One-off order-path test: places far-from-market LIMIT orders on the CLAUDE demo account only, reads each back, cancels it,
then verifies nothing is left. Orders cannot fill: the limit sits 4% on the wrong side of the market, a GTD expiry of 10 minutes
is attached, and the script refuses anything within 2% of the market. No market orders. Dry unless --live AND CONTEST_LIVE=1."""
import asyncio, json, os, sys, time as _time
from decimal import Decimal
import bot_run as b                          # sets sys.path for the connector
import ctrader_read as c
import contest_config as k, safety

LABELS = {"Claude": {"A": "Claude-A-v2", "B": "Claude-B-v2", "C": "Claude-C-v2"},
          "GLM": {"A": "GLM-A-v2", "B": "GLM-B-v2", "C": "GLM-C-v2"},
          "ChatGPT": {"A": "ChatGPT-A-v1", "C": "ChatGPT-C-v1"}}          # ChatGPT slot B is empty
LLM = os.environ.get("TEST_LLM", "Claude")    # one account per run, picked by the workflow; never Pepperstone (the account is chosen by its 4-digit tail)
assert LLM in LABELS
SLOTS = LABELS[LLM]
KEEP = os.environ.get("TEST_KEEP") == "1"     # leave the orders open (visible in cTrader) until the GTD expiry
EXPIRY_MS = int(os.environ.get("TEST_EXPIRY_HOURS", "4")) * 3600 * 1000
OFFSET = 0.04                                 # limit price 4% away from the market
MIN_OFFSET = 0.02                             # hard refusal below this
ORDER_LIMIT, TIF_GTD = 2, 1
CANCEL_REQ = 2108
EX_ACCEPTED, EX_FILLED, EX_CANCELLED, EX_REJECTED = 2, 3, 5, 7


def plan(side, bid, ask, digits, stop_frac=0.005):
    """Return (limit, stop, target) prices for a pending order far on the non-filling side. Raises if too close to the market."""
    mid = (bid + ask) / 2
    limit = mid * (1 - OFFSET) if side == "BUY" else mid * (1 + OFFSET)     # buy limit far below / sell limit far above
    dist = limit * stop_frac
    stop, tgt = (limit - dist, limit + dist) if side == "BUY" else (limit + dist, limit - dist)
    r = lambda x: round(x, digits)
    limit, stop, tgt = r(limit), r(stop), r(tgt)
    if abs(limit - mid) / mid < MIN_OFFSET:
        raise RuntimeError("refusing: limit too close to market")
    if (side == "BUY" and limit >= bid) or (side == "SELL" and limit <= ask):
        raise RuntimeError("refusing: order could fill")
    return limit, stop, tgt


async def my_orders(link, aid):
    r = await link.call(2124, {"ctidTraderAccountId": aid}, 2125)
    return r.get("order", []), r.get("position", [])


async def symbol_full(link, aid, name):
    light = (await link.call(b.SYMBOLS_REQ, {"ctidTraderAccountId": aid}, b.SYMBOLS_RES)).get("symbol", [])
    sid = next(s["symbolId"] for s in light if s.get("symbolName") == name)
    f = (await link.call(b.SYMBOL_BY_ID_REQ, {"ctidTraderAccountId": aid, "symbolId": [sid]}, b.SYMBOL_BY_ID_RES))["symbol"][0]
    return sid, f


async def cancel_all_tests(link, aid):
    orders, _ = await my_orders(link, aid)
    n = 0
    for o in orders:
        if str(o.get("clientOrderId", "")).startswith("TEST-"):
            await link.call(CANCEL_REQ, {"ctidTraderAccountId": aid, "orderId": o["orderId"]}, k.EXECUTION_EVENT); n += 1
    return n


async def test_slot(link, aid, slot, live):
    label, sym = SLOTS[slot], k.SLOT_SYMBOL[slot]
    sid, f = await symbol_full(link, aid, sym)
    q = await b.get_quotes(link, aid, {sid})
    bid, ask = q.get(sid, (None, None))
    if not (bid and ask):
        return {"slot": slot, "result": "NO_QUOTE (market closed?)"}
    side = "BUY" if slot != "B" else "SELL"           # mix of sides across the three tests
    limit, stop, tgt = plan(side, bid, ask, f["digits"])
    vol = int(f["minVolume"])
    out = {"slot": slot, "symbol": sym, "side": side, "limit": limit, "market": [bid, ask], "volume": vol, "stop": stop, "target": tgt}
    req = {"payloadType": k.NEW_ORDER_REQ, "payload": {
        "ctidTraderAccountId": aid, "symbolId": sid, "orderType": ORDER_LIMIT, "tradeSide": k.SIDE_BUY if side == "BUY" else k.SIDE_SELL,
        "volume": vol, "limitPrice": limit, "stopLoss": stop, "takeProfit": tgt, "timeInForce": TIF_GTD,
        "expirationTimestamp": int(_time.time() * 1000) + EXPIRY_MS, "label": label, "clientOrderId": "TEST-%s-%s-%d" % (LLM, slot, int(_time.time()))}}
    safety.check_order(label, LLM, sym, LLM)
    if not (live and os.environ.get("CONTEST_LIVE") == "1"):
        out["result"] = "DRY (nothing sent)"; return out
    ack = await link.call(req["payloadType"], req["payload"], k.EXECUTION_EVENT)
    out["accept_execType"] = ack.get("executionType")
    if ack.get("executionType") == EX_FILLED:
        out["result"] = "UNEXPECTED FILL - closing"
        return out
    if ack.get("executionType") != EX_ACCEPTED:
        out["result"] = "NOT ACCEPTED: %s" % json.dumps(ack)[:300]; return out
    oid = ack["order"]["orderId"]
    orders, _ = await my_orders(link, aid)
    mine = next((o for o in orders if o["orderId"] == oid), None)
    if mine:
        td = mine.get("tradeData", {})
        out["readback"] = {"label": td.get("label"), "volume": td.get("volume"), "limit": mine.get("limitPrice"), "sl": mine.get("stopLoss"), "tp": mine.get("takeProfit"),
                           "type": mine.get("orderType"), "side": td.get("tradeSide"), "expiry": mine.get("expirationTimestamp")}
        out["readback_ok"] = td.get("label") == label and td.get("volume") == vol and abs(mine.get("limitPrice", 0) - limit) < 10 ** -f["digits"] * 2
    else:
        out["readback_ok"] = False
    if KEEP:
        out["left_open_until_hours"] = EXPIRY_MS // 3600000
        out["result"] = "OK" if out.get("readback_ok") else "CHECK"
        return out
    cx = await link.call(CANCEL_REQ, {"ctidTraderAccountId": aid, "orderId": oid}, k.EXECUTION_EVENT)
    out["cancel_execType"] = cx.get("executionType")
    out["result"] = "OK" if out.get("readback_ok") and cx.get("executionType") == EX_CANCELLED else "CHECK"
    return out


async def main(argv):
    live = "--live" in argv
    slots = [s for s in "ABC" if s in SLOTS and s in (argv[0] if argv and not argv[0].startswith("--") else "ABC")]
    need = ["CTRADER_CLIENT_ID", "CTRADER_CLIENT_SECRET", "CTRADER_ACCESS_TOKEN"]
    if any(not os.environ.get(x) for x in need):
        print("missing secrets"); return 2
    import websockets
    cfg = k.load_config()
    async with websockets.connect(c.HOST, max_size=32 * 2**20) as ws:
        link = c.Link(ws)
        aid, _ = await safety.resolve(link, c, *[os.environ[x] for x in need], LLM, cfg)
        o0, p0 = await my_orders(link, aid)
        print("before: open orders=%d positions=%d" % (len(o0), len(p0)))
        rc = 0
        if "--cancel" in argv:                                    # remove the left-open test orders and stop
            n = await cancel_all_tests(link, aid); o1, p1 = await my_orders(link, aid)
            print("%s: cancelled=%d | after: open orders=%d positions=%d" % (LLM, n, len(o1), len(p1))); return 0
        if any(str(o.get("clientOrderId", "")).startswith("TEST-") for o in o0) and "--live" in argv:
            print("test orders already open; run with --cancel first"); return 1
        try:
            for s in slots:
                try:
                    r = await test_slot(link, aid, s, live)
                except Exception as e:
                    r = {"slot": s, "result": "ERROR %s: %s" % (type(e).__name__, str(e)[:200])}
                print(json.dumps(r)); rc |= r.get("result") not in ("OK", "DRY (nothing sent)") and 1
        finally:
            if live and not KEEP:
                n = await cancel_all_tests(link, aid)          # safety net: nothing pending may survive this script
                o1, p1 = await my_orders(link, aid)
                print("cleanup cancelled=%d | after: open orders=%d positions=%d" % (n, len(o1), len(p1)))
                if o1 or len(p1) != len(p0):
                    rc = 1
            elif live:
                o1, p1 = await my_orders(link, aid)
                print("%s: left open: orders=%d positions=%d" % (LLM, len(o1), len(p1)))
    return rc


if __name__ == "__main__":
    sys.exit(asyncio.run(main(sys.argv[1:])))
