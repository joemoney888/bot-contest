"""Read-only: list EVERY account authorised on the token and read the balance of each DEMO one.
No orders. Live accounts are listed as 'live (skipped)' and never authenticated or read.
Secrets come from environment variables only and are never printed: CTRADER_CLIENT_ID, CTRADER_CLIENT_SECRET, CTRADER_ACCESS_TOKEN.
Output shows only the last 4 digits of each account id. Appends one row per account to logs/accounts.csv."""
import asyncio, csv, json, os, sys
from datetime import datetime, timezone
import ctrader_read as c

LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "logs", "accounts.csv")
SAFE_FIELDS = ("accountType", "brokerName", "depositAssetId", "leverageInCents", "swapFree", "accessRights")


async def list_accounts(ws, client_id, client_secret, token):
    link = c.Link(ws)
    await link.call(c.APP_AUTH_REQ, {"clientId": client_id, "clientSecret": client_secret}, c.APP_AUTH_RES)
    acc = await link.call(c.ACC_LIST_REQ, {"accessToken": token}, c.ACC_LIST_RES)
    rows = []
    for a in acc.get("ctidTraderAccount", []):
        aid, live = a["ctidTraderAccountId"], bool(a.get("isLive"))
        row = {"account_tail": "..." + str(aid)[-4:], "kind": "live (skipped)" if live else "demo"}
        if not live:
            await link.call(c.ACC_AUTH_REQ, {"ctidTraderAccountId": aid, "accessToken": token}, c.ACC_AUTH_RES)
            tr = await link.call(c.TRADER_REQ, {"ctidTraderAccountId": aid}, c.TRADER_RES)
            rc = await link.call(c.RECONCILE_REQ, {"ctidTraderAccountId": aid}, c.RECONCILE_RES)
            row.update(c.summarise(tr, rc))
            t = tr.get("trader", {})
            row.update({k: t[k] for k in SAFE_FIELDS if k in t})
        rows.append(row)
    return rows


def log_rows(rows):
    new = not os.path.exists(LOG)
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["ts_utc", "detail"])
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        for r in rows:
            w.writerow([ts, json.dumps(r)])


async def main():
    need = ["CTRADER_CLIENT_ID", "CTRADER_CLIENT_SECRET", "CTRADER_ACCESS_TOKEN"]
    if any(not os.environ.get(k) for k in need):
        print("missing secrets:", ", ".join(k for k in need if not os.environ.get(k))); return 2
    import websockets
    try:
        async with websockets.connect(c.HOST, max_size=32 * 2**20) as ws:
            rows = await list_accounts(ws, *[os.environ[k] for k in need])
        log_rows(rows)
        for r in rows: print(r)
        print("accounts on this token: %d (demo %d)" % (len(rows), sum(1 for r in rows if r["kind"] == "demo")))
        return 0
    except Exception as e:  # never include secrets in the message
        print("read error:", type(e).__name__, str(e)[:200]); return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
