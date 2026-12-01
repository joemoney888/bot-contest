import pytest
import order_test as t


def test_buy_limit_far_below_and_cannot_fill():
    limit, stop, tgt = t.plan("BUY", 1.3000, 1.3001, 5)
    assert limit < 1.3000 * 0.97 and stop < limit < tgt


def test_sell_limit_far_above():
    limit, stop, tgt = t.plan("SELL", 2000.0, 2000.3, 2)
    assert limit > 2000.3 * 1.03 and tgt < limit < stop


def test_refuses_near_market(monkeypatch):
    monkeypatch.setattr(t, "OFFSET", 0.005)
    with pytest.raises(RuntimeError):
        t.plan("BUY", 1.3, 1.3001, 5)


def test_account_is_claude_only():
    assert t.LLM == "Claude" and all(v.startswith("Claude-") for v in t.SLOTS.values())
    assert set(t.LABELS) == {"Claude", "GLM", "ChatGPT"} and "B" not in t.LABELS["ChatGPT"]
