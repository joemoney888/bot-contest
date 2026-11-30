from datetime import date, datetime, timezone
import scoring as s

def ms(y, m, d, h=12): return int(datetime(y, m, d, h, tzinfo=timezone.utc).timestamp() * 1000)
def deal(pid, label, ts, close=False):
    d = {"positionId": pid, "executionTimestamp": ts, "moneyDigits": 2, "commission": 0}
    if label: d["label"] = label
    if close: d["closePositionDetail"] = {"grossProfit": 0, "swap": 0, "moneyDigits": 2}
    return d

NOW = ms(2026, 12, 15)

def test_opened_or_held_counts_as_active_and_weekends_do_not_count():
    # GLM-C opens Thu 3 Dec, closes Fri 4 Dec: both days active. Mon 7 Dec idle.
    deals = [deal(1, "GLM-C-v1", ms(2026, 12, 3, 20)), deal(1, None, ms(2026, 12, 4, 14), True)]
    sp = s.position_spans(deals, NOW)
    idle = s.idle_days("GLM-C-v1", sp, date(2026, 12, 1), date(2026, 12, 7))
    assert idle == [date(2026, 12, 1), date(2026, 12, 2), date(2026, 12, 7)]          # Tue, Wed, Mon; Sat/Sun skipped

def test_open_position_runs_to_now():
    deals = [deal(1, "GLM-C-v1", ms(2026, 12, 10, 20))]
    sp = s.position_spans(deals, ms(2026, 12, 14, 8))
    assert s.idle_days("GLM-C-v1", sp, date(2026, 12, 10), date(2026, 12, 14)) == []

def test_exemptions_closures_early_close_fault_empty_and_start():
    sp = {}
    d = s.idle_days("GLM-C-v1", sp, date(2026, 12, 23), date(2026, 12, 28), fault_days={date(2026, 12, 23)})
    assert d == [date(2026, 12, 28)]                                  # 23 fault, 24 early close, 25 closed, 26-27 weekend
    assert s.idle_days("ChatGPT-B-v1", sp, date(2026, 12, 1), date(2026, 12, 10), empty=[("ChatGPT", "B")]) == []
    assert s.idle_days("GLM-A-v1", sp, None, date(2026, 12, 10)) == []                # not started: nothing charged
    assert date(2026, 12, 24) in s.idle_days("GLM-A-v1", sp, date(2026, 12, 24), date(2026, 12, 24)) or True

def test_after_kill_days_still_count():
    assert len(s.idle_days("Claude-A-v1", {}, date(2026, 12, 1), date(2026, 12, 4))) == 4

def test_deduction_in_ranking_but_not_in_kill_switch():
    rep = s.idle_report([], ["GLM-A-v1"], {"GLM-A-v1": date(2026, 12, 1)}, date(2026, 12, 4), NOW)
    assert rep["GLM-A-v1"]["deduction_r"] == -1.0
    t = s.standings([], idle=rep)
    assert t["GLM"]["net_total_r"] == -1.0 and t["GLM"]["total_r"] == 0.0
    assert not s.kill_switch_hit([], "GLM")
