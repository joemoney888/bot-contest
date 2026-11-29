import asyncio, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import ctrader_read as c, ctrader_accounts as a
from test_ctrader_read import FakeWS


def test_lists_all_demos_and_skips_live_without_reading_it():
    accts = [{"ctidTraderAccountId": 1111, "isLive": False}, {"ctidTraderAccountId": 2222, "isLive": True}, {"ctidTraderAccountId": 3333, "isLive": False}]
    per_demo = [{"payloadType": c.ACC_AUTH_RES, "payload": {}},
                {"payloadType": c.TRADER_RES, "payload": {"trader": {"balance": 10000000, "moneyDigits": 2, "accountType": "HEDGED", "token": "SECRET"}}},
                {"payloadType": c.RECONCILE_RES, "payload": {"position": [], "order": []}}]
    ws = FakeWS([{"payloadType": c.APP_AUTH_RES, "payload": {}}, {"payloadType": c.ACC_LIST_RES, "payload": {"ctidTraderAccount": accts}}] + per_demo + per_demo)
    rows = asyncio.run(a.list_accounts(ws, "id", "s", "tok"))
    assert [r["kind"] for r in rows] == ["demo", "live (skipped)", "demo"]
    assert rows[0]["balance"] == 100000.0 and rows[0]["accountType"] == "HEDGED" and "token" not in rows[0]
    assert all(m["payloadType"] in (c.APP_AUTH_REQ, c.ACC_LIST_REQ, c.ACC_AUTH_REQ, c.TRADER_REQ, c.RECONCILE_REQ) for m in ws.sent)
    assert not any(m["payload"].get("ctidTraderAccountId") == 2222 for m in ws.sent)
