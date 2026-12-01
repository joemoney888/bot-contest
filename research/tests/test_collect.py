import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import collect as c


def test_merge_newer_wins_and_sorted():
    old = [(1, 1, 1, 1, 1, 0), (2, 2, 2, 2, 2, 0)]
    new = [(2, 9, 9, 9, 9, 0), (3, 3, 3, 3, 3, 0)]
    assert c.merge_bars(old, new) == [(1, 1, 1, 1, 1, 0), (2, 9, 9, 9, 9, 0), (3, 3, 3, 3, 3, 0)]


def test_decode_scale():
    tb = {"low": 130000, "deltaOpen": 50, "deltaHigh": 100, "deltaClose": 20, "utcTimestampInMinutes": 10, "volume": 5}
    t, o, h, l, cl, v = c.decode(tb)
    assert t == 600000 and l == 1.3 and abs(h - 1.301) < 1e-9 and abs(o - 1.3005) < 1e-9 and abs(cl - 1.3002) < 1e-9


def test_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setattr(c, "BARS", str(tmp_path))
    c.write_bars("#USNDAQ100", "H1", [(1, 1.0, 2.0, 0.5, 1.5, 3)])
    assert c.read_bars("#USNDAQ100", "H1") == [(1, 1.0, 2.0, 0.5, 1.5, 3)]
    assert c.safe("#USNDAQ100") == "_USNDAQ100"


def test_universe_drops_dated_futures_and_unquoted():
    S = [{"name": "EURUSD", "bid": 1, "ask": 1.1}, {"name": "#Cocoa_H27", "bid": 1, "ask": 2}, {"name": "ZINC"}, {"name": "#USNDAQ100", "bid": 1, "ask": 2}]
    assert [s["name"] for s in c.universe(S)] == ["EURUSD", "#USNDAQ100"]
