import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import ctrader_symbols as s


def test_match_finds_contest_symbols_and_ignores_others():
    light = [{"symbolName": n} for n in ("GBPUSD", "XAUUSD", "USNDAQ100", "AAPL", "#US500_Z26", "EURJPY")]
    assert [x["symbolName"] for x in s.match(light)] == ["GBPUSD", "XAUUSD", "USNDAQ100", "#US500_Z26"]
