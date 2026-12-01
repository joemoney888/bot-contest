"""Read-only cTrader Open API demo connector (JSON over WebSocket).

Reads the demo account balance and open positions and appends one row to
logs/events.csv. It places NO orders and refuses any live account.
Secrets come from environment variables only and are never printed:
CTRADER_CLIENT_ID, CTRADER_CLIENT_SECRET, CTRADER_ACCESS_TOKEN.

Message numbers and the demo host are from memory of Spotware's docs and
must be checked against the current docs before the first real run.
"""
import asyncio, csv, json, os, sys, time, uuid
from datetime import datetime, timezone

HOST = "wss://demo.ctraderapi.com:5036"   # demo endpoint only; no live host in this file
APP_AUTH_REQ, APP_AUTH_RES = 2100, 2101
ACC_AUTH_REQ, ACC_AUTH_RES = 2102, 2103
TRADER_REQ, TRADER_RES = 2121, 2122
RECONCILE_REQ, RECONCILE_RES = 2124, 2125
ACC_LIST_REQ, ACC_LIST_RES = 2149, 2150
ERROR_RES = 2142
HEARTBEAT = 51
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "logs", "events.csv")


class LiveAccountRefused(Exception):
    pass


class Link:
    """Request/response over a connection object with async send(str) and recv()."""

    def __init__(self, ws, timeout=20):
        self.ws, self.timeout = ws, timeout

    async def call(self, ptype, payload, want):
        mid = uuid.uuid4().hex[:12]
        await self.ws.send(json.dumps({"clientMsgId": mid, "payloadType": ptype, "payload": payload}))
        while True:
            raw = await asyncio.wait_for(self.ws.recv(), self.timeout)
            msg = json.loads(raw)
            pt = msg.get("payloadType")
            if pt == HEARTBEAT:
                continue
            if pt == ERROR_RES:
                p = msg.get("payload", {})
                raise RuntimeError("API error %s: %s" % (p.get("errorCode"), p.get("description")))
            if msg.get("clientMsgId") == mid or pt == want:
                if pt != want:
                    p = msg.get("payload", {})
                    if pt == 2132:                                  # ProtoOAOrderErrorEvent: the broker rejected the order
                        raise RuntimeError("ORDER_REJECTED %s: %s" % (p.get("errorCode"), str(p.get("description"))[:200]))
                    raise RuntimeError("unexpected payloadType %s" % pt)
                return msg.get("payload", {})


def pick_demo_account(accounts):
    """Return the first demo account id; raise if only live accounts exist."""
    demo = [a for a in accounts if not a.get("isLive")]
    if not demo:
        raise LiveAccountRefused("no demo account on this token; refusing to use a live account")
    return demo[0]["ctidTraderAccountId"]


def summarise(trader, recon):
    t = trader.get("trader", {})
    div = 10 ** int(t.get("moneyDigits", 2))
    return {
        "balance": t.get("balance", 0) / div,
        "open_positions": len(recon.get("position", [])),
        "pending_orders": len(recon.get("order", [])),
    }


async def read_account(ws, client_id, client_secret, token):
    link = Link(ws)
    await link.call(APP_AUTH_REQ, {"clientId": client_id, "clientSecret": client_secret}, APP_AUTH_RES)
    acc = await link.call(ACC_LIST_REQ, {"accessToken": token}, ACC_LIST_RES)
    acct_id = pick_demo_account(acc.get("ctidTraderAccount", []))
    await link.call(ACC_AUTH_REQ, {"ctidTraderAccountId": acct_id, "accessToken": token}, ACC_AUTH_RES)
    trader = await link.call(TRADER_REQ, {"ctidTraderAccountId": acct_id}, TRADER_RES)
    recon = await link.call(RECONCILE_REQ, {"ctidTraderAccountId": acct_id}, RECONCILE_RES)
    out = summarise(trader, recon)
    out["account_id"] = acct_id
    return out


def log_row(kind, detail):
    new = not os.path.exists(LOG)
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["ts_utc", "event", "detail"])
        w.writerow([datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), kind, json.dumps(detail)])


async def main():
    need = ["CTRADER_CLIENT_ID", "CTRADER_CLIENT_SECRET", "CTRADER_ACCESS_TOKEN"]
    missing = [k for k in need if not os.environ.get(k)]
    if missing:
        log_row("config_error", {"missing": missing})
        print("missing secrets:", ", ".join(missing))
        return 2
    import websockets  # installed by the workflow
    try:
        async with websockets.connect(HOST, max_size=32 * 2**20) as ws:
            res = await read_account(ws, os.environ[need[0]], os.environ[need[1]], os.environ[need[2]])
        log_row("account_read", {**res, "account_id": "..." + str(res["account_id"])[-4:]})
        print("ok: balance %.2f, positions %d" % (res["balance"], res["open_positions"]))
        return 0
    except LiveAccountRefused as e:
        log_row("refused_live", {"reason": str(e)})
        print(e)
        return 3
    except Exception as e:  # never include secrets in the message
        log_row("read_error", {"type": type(e).__name__, "msg": str(e)[:200]})
        print("read error:", type(e).__name__, str(e)[:200])
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
