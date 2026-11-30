import sys, os, pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import ctrader_ticks_probe as t


def test_pick_account_unique_demo_only():
    accs = [{"ctidTraderAccountId": 1234521}, {"ctidTraderAccountId": 9994523}]
    assert t.pick_account(accs, "4521") == 1234521
    with pytest.raises(RuntimeError):
        t.pick_account(accs, "0000")
    with pytest.raises(RuntimeError):
        t.pick_account([{"ctidTraderAccountId": 5554521, "isLive": True}], "4521")
    with pytest.raises(RuntimeError):
        t.pick_account([{"ctidTraderAccountId": 1114521}, {"ctidTraderAccountId": 2224521}], "4521")


def test_tally_counts_only():
    m = [{"payloadType": 2131, "payload": {"symbolId": 2}}, {"payloadType": 2131, "payload": {"symbolId": 2}},
         {"payloadType": 2155, "payload": {"symbolId": 2, "newQuotes": [{"id": 1}, {"id": 2}]}},
         {"payloadType": 2155, "payload": {"symbolId": 2, "deletedQuotes": [1]}}, {"payloadType": 51}]
    r = t.tally(m, {2: "GBPUSD"})
    assert r["spot_events"] == {"GBPUSD": 2} and r["depth_events"] == {"GBPUSD": 2}
    assert r["max_book_levels_end"] == {"GBPUSD": 1} and r["other_payload_types"] == {51: 1}
