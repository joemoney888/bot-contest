import asyncio, json, pytest
from decimal import Decimal
import contest_config as k, safety, sizing, orders, scoring, fetch_deals

CFG = {"GLM": "4521", "Claude": "4523", "ChatGPT": "4527", "broker": "FxPro"}
ACCS = [{"ctidTraderAccountId": 9004521}, {"ctidTraderAccountId": 9004523}, {"ctidTraderAccountId": 9004527},
        {"ctidTraderAccountId": 8000262}]


# ---- safety
def test_pick_account_each_llm():
    assert safety.pick_account(ACCS, "GLM", CFG) == 9004521
    assert safety.pick_account(ACCS, "Claude", CFG) == 9004523
    assert safety.pick_account(ACCS, "ChatGPT", CFG) == 9004527

def test_pick_account_refuses_missing_duplicate_live():
    with pytest.raises(safety.SafetyError):
        safety.pick_account(ACCS[:1], "Claude", CFG)
    with pytest.raises(safety.SafetyError):
        safety.pick_account(ACCS + [{"ctidTraderAccountId": 1114523}], "Claude", CFG)
    with pytest.raises(safety.SafetyError):
        safety.pick_account([{"ctidTraderAccountId": 9004523, "isLive": True}], "Claude", CFG)

def test_verify_trader_broker():
    assert safety.verify_trader({"trader": {"brokerName": "FxPro"}}, CFG)
    with pytest.raises(safety.SafetyError):
        safety.verify_trader({"trader": {"brokerName": "pepperstoneuk"}}, CFG)

def test_check_order_label_rules():
    assert safety.check_order("Claude-A-v1", "Claude", "GBPUSD", "Claude") == "A"
    for bad in [("GLM-A-v1", "Claude", "GBPUSD", "Claude"),      # label of another LLM
                ("Claude-A-v1", "Claude", "XAUUSD", "Claude"),    # slot/symbol mismatch
                ("Claude-A-v1", "Claude", "GBPUSD", "GLM"),       # wrong account
                ("bot1", "Claude", "GBPUSD", "Claude")]:          # malformed
        with pytest.raises((safety.SafetyError, ValueError)):
            safety.check_order(*bad)

def test_resolve_with_fake_link():
    class C:
        APP_AUTH_REQ, APP_AUTH_RES, ACC_LIST_REQ, ACC_LIST_RES = 1, 2, 3, 4
        ACC_AUTH_REQ, ACC_AUTH_RES, TRADER_REQ, TRADER_RES = 5, 6, 7, 8
    class L:
        async def call(self, req, payload, want):
            return {4: {"ctidTraderAccount": ACCS}, 8: {"trader": {"brokerName": "FxPro"}}}.get(want, {})
    aid, t = asyncio.run(safety.resolve(L(), C, "id", "sec", "tok", "Claude", CFG))
    assert aid == 9004523

# ---- sizing
def test_value_per_price_usd_to_gbp():
    # GBPUSD: 100,000 units per lot, mid 1.26: 1.0 price move = USD 100,000 = GBP 79,365.08
    assert round(sizing.value_per_price_gbp(100000, "USD", 1.26), 2) == Decimal("79365.08")

def test_lots_gbpusd_25_pips():
    vpp = sizing.value_per_price_gbp(100000, "USD", 1.26)
    assert sizing.lots_for_risk(0.0025, vpp) == Decimal("2.52")   # GBP 500 / (0.0025 x 79,365) = 2.52

def test_lots_never_round_up_and_min_lot():
    vpp = Decimal("100")
    assert sizing.lots_for_risk(Decimal("1.999"), vpp, risk_gbp=399) == Decimal("1.99")   # 399/199.9 = 1.9960 -> 1.99
    assert sizing.lots_for_risk(Decimal("1000"), vpp) is None                              # 0.005 lot: below minimum
    with pytest.raises(ValueError):
        sizing.lots_for_risk(0, vpp)

def test_volume_and_relative():
    assert sizing.volume_for(Decimal("2.52"), 10000000, 100000, 100000) == 25200000
    assert sizing.volume_for(Decimal("0.005"), 10000000, 100000, 100000) is None
    assert sizing.volume_for(Decimal("1.234"), 10000000, 100000, 100000) == 12300000      # floored to the 0.01-lot step
    assert sizing.relative(0.0025) == 250 and sizing.relative(9.0) == 900000

# ---- orders
def test_build_market_order_payload():
    r = orders.build_market_order(9004523, 2, "SELL", 25200000, 0.0025, 0.00375, "Claude-A-v1", "abc")
    p = r["payload"]
    assert r["payloadType"] == 2106 and p["tradeSide"] == 2 and p["volume"] == 25200000
    assert p["relativeStopLoss"] == 250 and p["relativeTakeProfit"] == 375 and p["label"] == "Claude-A-v1"
    assert "stopLoss" not in p      # absolute SL/TP are not supported on market orders

def test_price_guard():
    assert orders.price_guard(1.2601, 1.2600, 0.0025) and not orders.price_guard(1.2610, 1.2600, 0.0025)

def test_send_is_dry_run_by_default(monkeypatch):
    monkeypatch.delenv("CONTEST_LIVE", raising=False)
    class L:
        async def call(self, *a): raise AssertionError("must not send")
    req = orders.build_market_order(1, 2, "BUY", 100000, 0.0025, None, "Claude-A-v1", "x")
    res = asyncio.run(orders.send(L(), req, "Claude", "GBPUSD", "Claude"))
    assert res["dry_run"] is True

def test_send_refuses_bad_label_even_in_live_mode(monkeypatch):
    monkeypatch.setenv("CONTEST_LIVE", "1")
    class L:
        async def call(self, *a): raise AssertionError("must not send")
    req = orders.build_market_order(1, 2, "BUY", 100000, 0.0025, None, "GLM-A-v1", "x")
    with pytest.raises(safety.SafetyError):
        asyncio.run(orders.send(L(), req, "Claude", "GBPUSD", "Claude"))

# ---- scoring
def deal(pid, label=None, close=None, comm=0, ms=0, digits=2):
    d = {"positionId": pid, "moneyDigits": digits, "commission": comm, "executionTimestamp": ms}
    if label: d["label"] = label
    if close: d["closePositionDetail"] = {"grossProfit": close[0], "swap": close[1], "commission": 0, "moneyDigits": digits}
    return d

def test_closed_trades_net_r_and_label_from_opening_deal():
    deals = [deal(1, "Claude-A-v1", comm=-350, ms=1000),                       # open, commission GBP 3.50
             deal(1, None, close=(60000, -200), comm=-350, ms=5000),           # server stop/target close: +600.00 gross, -2.00 swap
             deal(2, "other", comm=-100, ms=1000), deal(2, None, close=(5000, 0), ms=2000)]   # not a contest label
    t = scoring.closed_trades(deals)
    assert len(t) == 1 and t[0]["label"] == "Claude-A-v1"
    assert round(t[0]["net"], 2) == 600 - 2 - 7 and round(t[0]["r"], 4) == round(591 / 500, 4)

def test_daily_stop_and_kill():
    deals = []
    for i in range(3):
        deals += [deal(10 + i, "GLM-C-v1", ms=1), deal(10 + i, None, close=(-50000, 0), ms=2000 + i)]   # -500 each = -1R
    t = scoring.closed_trades(deals)
    assert scoring.daily_stop_hit(t, "GLM-C-v1", 1000) is True
    assert scoring.daily_stop_hit(t, "GLM-C-v1", 99999) is False
    assert scoring.kill_switch_hit(t, "GLM") is False

def test_standings_points_and_empty_slot():
    deals = []
    def win(pid, label, g, ms): return [deal(pid, label, ms=1), deal(pid, None, close=(g, 0), ms=ms)]
    deals += win(1, "GLM-B-v1", 100000, 10) + win(2, "Claude-B-v1", 50000, 11)
    deals += win(3, "GLM-A-v1", -50000, 12) + win(4, "ChatGPT-A-v1", 20000, 13) + win(5, "Claude-A-v1", 0, 14)
    tab = scoring.standings(scoring.closed_trades(deals), (5, 3), empty=[("ChatGPT", "B")])
    assert tab["GLM"]["slots"]["B"]["r"] == 2.0 and tab["Claude"]["slots"]["B"]["r"] == 1.0
    assert "net R" in scoring.format_table(tab)
    # slot A: ChatGPT 5, Claude 3 (GLM last gets 0 with 5/3). Slot B (ChatGPT empty): GLM 5, Claude 3. Slot C: no trades, no points.
    assert {l: tab[l]["points"] for l in k.LLMS} == {"GLM": 5, "Claude": 6, "ChatGPT": 5}

# ---- fetch pagination
def test_fetch_all_pages_back_until_done():
    pages = [{"deal": [{"executionTimestamp": 300}, {"executionTimestamp": 200}], "hasMore": True},
             {"deal": [{"executionTimestamp": 100}], "hasMore": False}]
    seen = []
    class L:
        async def call(self, req, payload, want):
            seen.append(payload["toTimestamp"]); return pages.pop(0)
    got = asyncio.run(fetch_deals.fetch_all(L(), 1, 0, 1000))
    assert len(got) == 3 and seen == [1000, 199]

def test_config_loads_four_digits_only():
    cfg = k.load_config()
    assert all(len(cfg[l]) == 4 for l in k.LLMS)


def test_round_distance_to_symbol_digits():
    assert sizing.round_distance(7.2345, 2) == Decimal("7.23")
    assert sizing.round_distance(0.0025, 5) == Decimal("0.00250")
    assert sizing.round_distance(0.0000001, 2) == Decimal("0.01")          # never below one tick
    assert sizing.relative(float(sizing.round_distance(7.2345, 2))) == 723000
