import asyncio, json, os, sys
from datetime import datetime, timedelta, timezone
import pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "bots"))
import bot_run, safety, contest_config as k
from test_claude_bots import c_series, NOW_C, b_series, STRETCH, NOW_B

UTC = timezone.utc
SYMS = {"symbol": [{"symbolId": 2, "symbolName": "GBPUSD"}, {"symbolId": 41, "symbolName": "XAUUSD"}, {"symbolId": 1107, "symbolName": "#USNDAQ100"}]}
DETAIL = {2: {"lotSize": 10000000, "minVolume": 100000, "stepVolume": 100000}, 41: {"lotSize": 10000, "minVolume": 100, "stepVolume": 100},
          1107: {"lotSize": 100, "minVolume": 1, "stepVolume": 1}}


def enc(b):
    low = round(b["l"] * 100000)
    return {"low": low, "deltaOpen": round(b["o"] * 100000) - low, "deltaHigh": round(b["h"] * 100000) - low,
            "deltaClose": round(b["c"] * 100000) - low, "utcTimestampInMinutes": int(b["t"].timestamp() // 60)}


class WS:
    def __init__(self, msgs): self.msgs = list(msgs)
    async def recv(self):
        if not self.msgs: await asyncio.sleep(60)
        return json.dumps(self.msgs.pop(0))


class Link:
    def __init__(self, bars=(), positions=(), deals=(), spots=()):
        self.bars, self.positions, self.deals, self.sent = bars, positions, deals, []
        self.ws = WS(spots)
    async def call(self, ptype, payload, want):
        if ptype == 2124: return {"position": list(self.positions)}
        if ptype == k.DEAL_LIST_REQ: return {"deal": list(self.deals), "hasMore": False}
        if ptype == 2114: return SYMS
        if ptype == 2116: return {"symbol": [DETAIL[payload["symbolId"][0]]]}
        if ptype == 2137: return {"trendbar": [enc(b) for b in self.bars]}
        if ptype == 2127: return {}
        self.sent.append((ptype, payload)); return {}


def spot(sid, bid, ask): return {"payloadType": 2131, "payload": {"symbolId": sid, "bid": round(bid * 100000), "ask": round(ask * 100000)}}


@pytest.fixture(autouse=True)
def tmp_events(tmp_path, monkeypatch):
    monkeypatch.setattr(bot_run, "EVENTS", str(tmp_path / "events.csv"))
    monkeypatch.delenv("CONTEST_LIVE", raising=False)
    monkeypatch.setattr(bot_run, "QUOTE_TIMEOUT", 0.2)


def run(link, label="Claude-C-v1", llm="Claude", now=NOW_C, live=False):
    return asyncio.run(bot_run.run_bot(link, label, llm, 9004523, now, live))


def test_c_dry_run_order_and_size(tmp_path):
    link = Link(bars=c_series(), spots=[spot(1107, 26079.5, 26081.0), spot(2, 1.2599, 1.2601)])
    assert run(link) == "ORDER_DRY_RUN" and link.sent == []                       # nothing was sent
    row = open(bot_run.EVENTS).read().splitlines()[-1]
    assert "ORDER_DRY_RUN" in row and "side=SELL" in row and "lots=8.05" in row      # GBP 500 / (78.24 pts x GBP 0.794 per pt)

def test_live_flag_alone_does_not_send(monkeypatch):
    link = Link(bars=c_series(), spots=[spot(1107, 26079.5, 26081.0), spot(2, 1.2599, 1.2601)])
    assert run(link, live=True) == "ORDER_DRY_RUN"                                  # CONTEST_LIVE not set

def test_live_sends_only_with_both(monkeypatch):
    monkeypatch.setenv("CONTEST_LIVE", "1")
    class L(Link):
        async def call(self, ptype, payload, want):
            if ptype == 2106: self.sent.append(payload); return {"ok": 1}
            return await super().call(ptype, payload, want)
    link = L(bars=c_series(), spots=[spot(1107, 26079.5, 26081.0), spot(2, 1.2599, 1.2601)])
    assert run(link, live=True) == "ORDER_SENT" and link.sent[0]["label"] == "Claude-C-v1" and link.sent[0]["tradeSide"] == 2

def test_no_signal_and_quote_problems():
    assert run(Link(bars=c_series(open_=26050.0, close=26040.0))) == "NO_SIGNAL"
    assert run(Link(bars=c_series())) == "NO_QUOTE"                                 # no spot events arrive (times out quickly in test)
    bad = Link(bars=c_series(), spots=[spot(1107, 2.6, 2.61), spot(2, 1.26, 1.2601)])
    assert run(bad) == "QUOTE_SANITY_FAIL"

def test_time_exit_closes_position():
    opened = int(datetime(2026, 12, 2, 14, 36, tzinfo=UTC).timestamp() * 1000)     # 09:36 NY
    pos = [{"positionId": 77, "tradeData": {"label": "Claude-C-v1", "volume": 805, "openTimestamp": opened}}]
    assert run(Link(positions=pos), now=datetime(2026, 12, 2, 16, 0, tzinfo=UTC)) == "POSITION_OPEN"   # 11:00 NY: not due
    assert run(Link(positions=pos), now=datetime(2026, 12, 2, 16, 31, tzinfo=UTC)) == "TIME_EXIT"      # 11:31 NY: due (dry run)

def test_kill_switch_blocks_entries_and_closes():
    deals = [{"positionId": 5, "label": "Claude-A-v1", "moneyDigits": 2, "commission": 0, "executionTimestamp": 1},
             {"positionId": 5, "moneyDigits": 2, "executionTimestamp": 2, "closePositionDetail": {"grossProfit": -760000, "swap": 0, "moneyDigits": 2}}]   # -GBP 7,600 = -15.2R
    assert run(Link(bars=c_series(), deals=deals, spots=[spot(1107, 26079.5, 26081.0), spot(2, 1.2599, 1.2601)])) == "KILL_NO_ENTRY"
    pos = [{"positionId": 77, "tradeData": {"label": "Claude-C-v1", "volume": 805, "openTimestamp": 1}}]
    assert run(Link(positions=pos, deals=deals)) == "KILL_CLOSE"

def test_daily_stop_and_max_entries():
    day = int(datetime(2026, 12, 2, 1, 0, tzinfo=UTC).timestamp() * 1000)
    deals = [{"positionId": 5, "label": "Claude-C-v1", "moneyDigits": 2, "commission": 0, "executionTimestamp": day},
             {"positionId": 5, "moneyDigits": 2, "executionTimestamp": day + 1000, "closePositionDetail": {"grossProfit": -160000, "swap": 0, "moneyDigits": 2}}]  # -3.2R
    assert run(Link(bars=c_series(), deals=deals)) == "DAILY_STOP"
    opened = [{"positionId": 6, "label": "Claude-C-v1", "moneyDigits": 2, "commission": 0, "executionTimestamp": day + 13 * 3600 * 1000}]   # 14:00 UTC = 09:00 NY, same NY day
    assert run(Link(bars=c_series(), deals=opened)) == "MAX_ENTRIES_TODAY"

def test_wrong_owner_refused():
    with pytest.raises(safety.SafetyError):
        run(Link(), label="Claude-C-v1", llm="GLM")


def test_selfcheck_reports_scale_flags_only():
    link = Link(bars=c_series(), spots=[spot(1107, 26079.5, 26081.0)])
    out = asyncio.run(bot_run.selfcheck(link, "Claude-C-v1", 9004523, NOW_C))
    assert out["price_scale_ok"] is True and out["bars_returned"] == 3 and out["quote_received"] is True
    assert "bid" not in out and "ask" not in out          # no prices in the output
