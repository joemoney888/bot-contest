import asyncio, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pytest
import ctrader_read as c


class FakeWS:
    def __init__(self, replies):
        self.sent, self.replies = [], list(replies)

    async def send(self, s):
        self.sent.append(json.loads(s))

    async def recv(self):
        r = self.replies.pop(0)
        last = self.sent[-1]
        return json.dumps({"clientMsgId": last["clientMsgId"], **r})


def run(coro):
    return asyncio.run(coro)


def good(accounts):
    return [
        {"payloadType": c.APP_AUTH_RES, "payload": {}},
        {"payloadType": c.ACC_LIST_RES, "payload": {"ctidTraderAccount": accounts}},
        {"payloadType": c.ACC_AUTH_RES, "payload": {}},
        {"payloadType": c.TRADER_RES, "payload": {"trader": {"balance": 1000000, "moneyDigits": 2}}},
        {"payloadType": c.RECONCILE_RES, "payload": {"position": [{}, {}], "order": [{}]}},
    ]


def test_reads_demo_balance_and_positions():
    ws = FakeWS(good([{"ctidTraderAccountId": 7, "isLive": False}]))
    out = run(c.read_account(ws, "id", "secret", "tok"))
    assert out == {"balance": 10000.0, "open_positions": 2, "pending_orders": 1, "account_id": 7}


def test_only_read_messages_are_sent():
    ws = FakeWS(good([{"ctidTraderAccountId": 7, "isLive": False}]))
    run(c.read_account(ws, "id", "secret", "tok"))
    allowed = {c.APP_AUTH_REQ, c.ACC_LIST_REQ, c.ACC_AUTH_REQ, c.TRADER_REQ, c.RECONCILE_REQ}
    assert {m["payloadType"] for m in ws.sent} <= allowed


def test_refuses_live_only_token():
    with pytest.raises(c.LiveAccountRefused):
        c.pick_demo_account([{"ctidTraderAccountId": 1, "isLive": True}])


def test_picks_demo_when_mixed():
    assert c.pick_demo_account([{"ctidTraderAccountId": 1, "isLive": True},
                                {"ctidTraderAccountId": 2, "isLive": False}]) == 2


def test_api_error_is_raised():
    ws = FakeWS([{"payloadType": c.ERROR_RES, "payload": {"errorCode": "X", "description": "bad"}}])
    with pytest.raises(RuntimeError):
        run(c.read_account(ws, "id", "secret", "tok"))


def test_host_is_demo_and_no_order_message_defined():
    assert "demo" in c.HOST
    src = open(c.__file__).read()
    assert "NewOrderReq" not in src and "2106" not in src


def test_symbol_match_and_read():
    import ctrader_symbols as s
    light = [{"symbolId": 1, "symbolName": "NAS100"}, {"symbolId": 2, "symbolName": "EURUSD"}, {"symbolId": 3, "symbolName": "US30"}]
    assert [x["symbolId"] for x in s.match(light)] == [1, 3]
    replies = good([{"ctidTraderAccountId": 7, "isLive": False}])[:3] + [
        {"payloadType": s.SYMBOLS_RES, "payload": {"symbol": light}},
        {"payloadType": s.SYMBOL_BY_ID_RES, "payload": {"symbol": [{"symbolId": 1, "digits": 1, "lotSize": 100, "minVolume": 1, "stepVolume": 1}]}}]
    out = run(s.read_symbols(FakeWS(replies), "id", "secret", "tok"))
    assert out["total_symbols"] == 3 and out["rows"][0]["lotSize"] == 100
