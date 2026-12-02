import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import rules


def test_profiles_complete():
    r = rules.load()
    for k in ("oracle", "vanguard", "apex_3", "apex_4"):
        p = r["programmes"][k]
        assert p["source"].startswith("https://help.upcomers.com/") and p["daily_dd_pct"] and p["overall_loss_pct"] and p["single_trade_loss_pct"]
    assert r["programmes"]["apex_3"]["overall_loss_pct"] < r["programmes"]["vanguard"]["overall_loss_pct"]


def test_safe_risk():
    assert rules.safe_risk_pct(rules.load()["programmes"]["apex_3"]) == 0.75


def test_support_reply_version():
    r = rules.load()
    assert r["version"] == "2026-12-02b" and r["programmes"]["oracle"]["overall_lock_at_initial"] is True
    assert r["programmes"]["oracle"]["daily_dd_basis"].startswith("higher_of")
    assert r["common"]["min_trade_seconds"] == 120
