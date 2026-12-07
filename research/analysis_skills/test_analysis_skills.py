import contextlib
import csv
import gzip
import io
import json
import math
import os
import random
import tempfile
import unittest
from datetime import datetime, timezone

from .core import (PERIOD_MS, _pearson, analyze_asset, analyze_correlations, analyze_sentiment, analyze_timeframes,
                   assess_freshness, atr_percentile, block_bootstrap_ci, completed_only, effective_sample_size,
                   find_gaps, fisher_ci, infer_schedule, load_config, prepare_bars)

HOUR_MS = 3600000
DAY_MS = 24 * HOUR_MS
WEEK_MS = 7 * DAY_MS
# Monday 2026-01-05 00:00 UTC: anchor for a synthetic FX-style week.
ANCHOR = int(datetime(2026, 1, 5, tzinfo=timezone.utc).timestamp() * 1000)


def iso(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def make_bars(start=0, count=100, fn=None):
    """Plain continuous hourly bars (no weekends). Used where a calendar is irrelevant."""
    fn = fn or (lambda i: 100.0 + i * 0.1)
    return [(start + i * HOUR_MS, fn(i) - 0.02, fn(i) + 0.2, fn(i) - 0.2, fn(i), 100) for i in range(count)]


def fx_week_opens(tf, week, summer=False):
    """Bar open times for one synthetic trading week. Winter: Sunday 22:00 UTC to Friday close 22:00 UTC.
    Summer (US daylight saving): the whole session sits one hour earlier."""
    start = ANCHOR + week * WEEK_MS - (3 if summer else 2) * HOUR_MS
    if tf == "D1":
        return [start + d * DAY_MS for d in range(5)]
    step = PERIOD_MS[tf]
    return [start + k * step for k in range(int(5 * DAY_MS / step))]


def fx_bars(tf, weeks, fn=None, drop=None, end=None, summer_weeks=()):
    """`weeks` of synthetic bars ending with week index `end` (default `weeks`, so frames share one end)."""
    fn = fn or (lambda i: 100.0 + i * 0.01)
    end = end if end is not None else weeks
    times = [t for w in range(end - weeks, end) for t in fx_week_opens(tf, w, w in summer_weeks)]
    rows = []
    for i, t in enumerate(times):
        if drop and drop(t):
            continue
        c = fn(i)
        rows.append((t, c - 0.02, c + 0.2, c - 0.2, c, 100))
    return rows


def friday_close(end):
    """Nominal Friday 22:00 UTC close of the last winter week when frames end at week index `end`."""
    return ANCHOR + (end - 1) * WEEK_MS + 4 * DAY_MS + 22 * HOUR_MS


def hour_of(t):
    return datetime.fromtimestamp(t / 1000, timezone.utc).hour


SAT = 14 * HOUR_MS      # a Saturday afternoon, 14 h after the Friday close


class QualityTests(unittest.TestCase):
    def test_invalid_and_duplicate_rows_are_counted(self):
        good = make_bars(count=10)
        rows = list(good)
        rows.append(("bad", 1, 1, 1, 1, 1))
        rows.append((10 * HOUR_MS, float("nan"), 1, 1, 1, 1))
        rows.append((11 * HOUR_MS, -1, 1, 1, 1, 1))
        rows.append((12 * HOUR_MS, 10, 9, 11, 10, 1))
        rows.append((3 * HOUR_MS, 5.0, 6.0, 4.0, 5.5, 1))
        rows.append(good[4])
        cleaned, q = prepare_bars(rows)
        self.assertEqual(q["raw_rows"], 16)
        self.assertEqual(q["dropped_invalid"], 4)
        self.assertEqual(q["duplicate_timestamps"], 2)
        self.assertEqual(q["duplicate_conflicting"], 1)
        self.assertEqual(q["out_of_order_rows"], 2)
        self.assertEqual(len(cleaned), 10)
        self.assertEqual([r[0] for r in cleaned], sorted(r[0] for r in cleaned))

    def test_malformed_data_never_crashes(self):
        garbage = [None, "abc", 5, 3.2, [], [1, 2], {"t": "x"}, {"timestamp": 1, "open": "a", "high": 1, "low": 1, "close": 1},
                   {"open": 1, "high": 1, "low": 1, "close": 1}, ("1", None, None, None, None), object()]
        cleaned, q = prepare_bars(garbage)
        self.assertEqual(cleaned, [])
        self.assertEqual(q["raw_rows"], len(garbage))
        self.assertEqual(q["dropped_invalid"], len(garbage))
        self.assertEqual(prepare_bars(None)[1]["raw_rows"], 0)
        self.assertIn(analyze_asset("X", garbage, "H1")["status"], ("unavailable", "insufficient_data"))
        self.assertEqual(analyze_asset("X", None, "H1", now_ms=ANCHOR)["data_status"], "unavailable")
        out = analyze_correlations({"A": garbage, "B": garbage})
        self.assertEqual(out["pairs"][0]["status"], "insufficient_data")
        tf = analyze_timeframes("X", {"H1": garbage, "D1": None}, now_ms=ANCHOR)
        self.assertEqual(tf["combined_verdict_status"], "refused")
        self.assertFalse(tf["fresh_timeframes"])

    def test_unsupported_timeframe_is_unavailable_not_a_crash(self):
        result = analyze_timeframes("X", {"W1": make_bars(count=300), "H1": fx_bars("H1", 10)},
                                    now_ms=friday_close(10) + SAT, required=["H1", "W1"])
        self.assertEqual(result["timeframes"]["W1"]["data_status"], "unavailable")
        self.assertEqual(result["combined_verdict_status"], "refused")
        self.assertTrue(any("W1" in r for r in result["refusal_reasons"]))

    def test_quality_is_reported_in_asset_output(self):
        result = analyze_asset("X", make_bars(count=200) + [("bad", 1, 1, 1, 1, 1)], "H1")
        self.assertEqual(result["data_quality"]["dropped_invalid"], 1)


class CalculationTests(unittest.TestCase):
    def test_asset_metrics(self):
        result = analyze_asset("EUR_USD", make_bars(count=200), "H1")
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["direction"], "bullish")
        self.assertIsNotNone(result["metrics"]["rsi14"])
        self.assertNotIn("signal", result)
        self.assertFalse(result["metrics_current"])

    def test_short_history(self):
        self.assertEqual(analyze_asset("EUR_USD", make_bars(count=20))["status"], "insufficient_data")
        self.assertEqual(analyze_asset("EUR_USD", make_bars(count=100))["status"], "insufficient_data")

    def test_wilder_rsi_and_atr_baselines(self):
        rising = analyze_asset("T", make_bars(count=200, fn=lambda i: 100 + i), "H1")
        falling = analyze_asset("T", make_bars(count=200, fn=lambda i: 400 - i), "H1")
        flat = analyze_asset("T", make_bars(count=200, fn=lambda i: 100), "H1")
        self.assertAlmostEqual(rising["metrics"]["rsi14"], 100.0)
        self.assertAlmostEqual(falling["metrics"]["rsi14"], 0.0)
        self.assertAlmostEqual(flat["metrics"]["rsi14"], 50.0)
        self.assertAlmostEqual(flat["metrics"]["atr14"], 0.4, places=6)

    def test_bar_open_versus_close_handling_and_nominal_labels(self):
        rows = fx_bars("H1", 10)
        last_open = rows[-1][0]
        closed, excluded = completed_only(rows, "H1", now_ms=last_open + HOUR_MS - 1)
        self.assertEqual(excluded, 1)
        self.assertEqual(closed[-1][0], rows[-2][0])
        self.assertEqual(completed_only(rows, "H1", now_ms=last_open + HOUR_MS)[1], 0)
        result = analyze_asset("X", rows, "H1", now_ms=last_open + HOUR_MS)
        self.assertEqual(result["last_bar_open_utc"], iso(last_open))
        self.assertEqual(result["last_bar_nominal_close_utc"], iso(last_open + HOUR_MS))
        self.assertEqual(result["freshness"]["close_basis"], "nominal_open_plus_period")
        self.assertFalse(result["freshness"]["broker_session_close_verified"])
        self.assertNotIn("last_bar_close_utc", result)

    def test_incomplete_final_bar_is_excluded_and_counted(self):
        rows = fx_bars("H1", 10)
        result = analyze_asset("X", rows, "H1", now_ms=rows[-1][0] + 30 * 60 * 1000)
        self.assertEqual(result["data_quality"]["incomplete_bars_excluded"], 1)
        self.assertEqual(result["last_bar_open_utc"], iso(rows[-2][0]))

    def test_no_forward_fill_of_missing_bars(self):
        rows = fx_bars("H1", 10)
        drop_t = rows[500][0]
        cleaned, _ = prepare_bars([r for r in rows if r[0] != drop_t])
        self.assertEqual(len(cleaned), len(rows) - 1)
        self.assertNotIn(drop_t, [r[0] for r in cleaned])

    def test_as_of_cut_is_labelled_and_never_current(self):
        rows = fx_bars("H1", 10)
        result = analyze_asset("X", rows, "H1", now_ms=friday_close(10) + SAT, as_of_ms=rows[1000][0] + HOUR_MS)
        self.assertEqual(result["scope"], "cut_to_requested_as_of")
        self.assertFalse(result["metrics_current"])


class FreshnessTests(unittest.TestCase):
    def test_normal_weekend_closure_is_not_stale(self):
        for tf, weeks in (("H1", 10), ("M15", 10), ("D1", 40)):
            rows = fx_bars(tf, weeks)
            fr = assess_freshness(rows, tf, friday_close(weeks) + SAT)
            self.assertEqual(fr["status"], "fresh", (tf, fr))
            self.assertEqual(fr["missing_expected_bars"], 0)
            self.assertAlmostEqual(fr["age_hours"], 14.0, places=1)
            self.assertFalse(fr["calendar_verified"])
            self.assertFalse(fr["broker_session_close_verified"])

    def test_sunday_evening_before_open_is_not_stale(self):
        self.assertEqual(assess_freshness(fx_bars("H1", 10), "H1", friday_close(10) + 2 * DAY_MS - HOUR_MS)["status"], "fresh")

    def test_monday_with_friday_data_is_stale(self):
        fr = assess_freshness(fx_bars("H1", 10), "H1", friday_close(10) + 3 * DAY_MS + 10 * HOUR_MS)
        self.assertEqual(fr["status"], "stale")
        self.assertGreater(fr["missing_expected_bars"], 1)

    def test_daily_market_break_midweek_is_not_stale(self):
        rows = fx_bars("H1", 10, drop=lambda t: hour_of(t) == 22)
        wednesday_22 = ANCHOR + 9 * WEEK_MS + 2 * DAY_MS + 22 * HOUR_MS
        cut = [r for r in rows if r[0] < wednesday_22]
        fr = assess_freshness(cut, "H1", wednesday_22 + 30 * 60 * 1000)
        self.assertEqual(fr["status"], "fresh", fr)
        self.assertEqual(fr["missing_expected_bars"], 0)

    def test_holiday_early_close_is_a_gap_not_stale(self):
        thursday = ANCHOR + 8 * WEEK_MS + 3 * DAY_MS
        rows = fx_bars("H1", 10, drop=lambda t: thursday + 18 * HOUR_MS <= t < thursday + 21 * HOUR_MS)
        gaps = find_gaps(rows, "H1")
        self.assertEqual((gaps["missing_bars"], gaps["missing_runs"]), (3, 1))
        self.assertEqual(assess_freshness(rows, "H1", friday_close(10) + SAT)["status"], "fresh")

    def test_grace_boundaries_n_and_n_plus_one(self):
        for tf, weeks, grace in (("H1", 10, 1), ("M15", 10, 2), ("D1", 40, 0)):
            rows = fx_bars(tf, weeks)
            now = friday_close(weeks) + SAT
            self.assertEqual(load_config()["calendar"]["grace_missing_bars"][tf], grace)
            at = assess_freshness(rows[:len(rows) - grace], tf, now)
            over = assess_freshness(rows[:len(rows) - grace - 1], tf, now)
            self.assertEqual((at["status"], at["missing_expected_bars"]), ("fresh", grace), (tf, at))
            self.assertEqual((over["status"], over["missing_expected_bars"]), ("stale", grace + 1), (tf, over))

    def test_grace_is_configurable_and_boundary_follows_it(self):
        cfg = load_config(overrides={"calendar": {"grace_missing_bars": {"H1": 3}}})
        rows = fx_bars("H1", 10)
        now = friday_close(10) + SAT
        self.assertEqual(assess_freshness(rows[:-3], "H1", now, cfg)["status"], "fresh")
        self.assertEqual(assess_freshness(rows[:-4], "H1", now, cfg)["status"], "stale")

    def test_d1_just_after_nominal_close_is_unknown_not_fresh_or_stale(self):
        rows = fx_bars("D1", 40)
        close = friday_close(40)
        just_after = assess_freshness(rows[:-1], "D1", close + 30 * 60 * 1000)
        self.assertEqual(just_after["status"], "unknown")
        self.assertIn("nominal", just_after["reason"].lower())
        self.assertEqual(assess_freshness(rows[:-1], "D1", close + 5 * HOUR_MS)["status"], "stale")
        self.assertEqual(assess_freshness(rows, "D1", close + 30 * 60 * 1000)["status"], "fresh")

    def test_unknown_freshness_when_calendar_cannot_be_inferred(self):
        fr = assess_freshness(fx_bars("H1", 2), "H1", friday_close(2) + HOUR_MS)
        self.assertEqual(fr["status"], "unknown")
        self.assertEqual(assess_freshness(fx_bars("H1", 10), "H1", None)["status"], "unknown")
        self.assertEqual(assess_freshness([], "H1", 1)["status"], "unavailable")

    def test_stale_d1_and_m15_are_flagged_while_h1_is_fresh(self):
        weeks = 40
        now = friday_close(weeks) + SAT
        d1 = fx_bars("D1", weeks, drop=lambda t: t > friday_close(weeks) - 5 * DAY_MS)
        m15 = fx_bars("M15", 10, end=weeks, drop=lambda t: t > friday_close(weeks) - 4 * DAY_MS - 8 * HOUR_MS)
        self.assertEqual(assess_freshness(fx_bars("H1", weeks), "H1", now)["status"], "fresh")
        self.assertEqual(assess_freshness(d1, "D1", now)["status"], "stale")
        self.assertEqual(assess_freshness(m15, "M15", now)["status"], "stale")

    # ---- daylight saving and uncertain calendar periods
    def _dst(self):
        return fx_bars("H1", 10, summer_weeks=set(range(0, 5)))        # five summer weeks, then five winter weeks

    def test_daylight_saving_shift_creates_uncertain_slots_never_fresh_by_omission(self):
        rows = self._dst()
        now = friday_close(10) + SAT
        schedule = infer_schedule(rows, "H1")
        self.assertEqual(schedule["calendar_status"], "inferred_with_uncertain_slots")
        self.assertTrue(schedule["uncertain"])
        self.assertEqual(assess_freshness(rows, "H1", now)["status"], "fresh")
        k1 = assess_freshness(rows[:-1], "H1", now)
        k2 = assess_freshness(rows[:-2], "H1", now)
        k3 = assess_freshness(rows[:-3], "H1", now)
        self.assertEqual(k1["status"], "fresh")
        self.assertEqual(k2["status"], "unknown")
        self.assertIn("uncertain", k2["reason"])
        self.assertEqual(k3["status"], "stale")

    def test_same_gap_is_stale_without_daylight_saving_ambiguity(self):
        self.assertEqual(assess_freshness(fx_bars("H1", 10)[:-2], "H1", friday_close(10) + SAT)["status"], "stale")

    def test_spring_shift_to_summer_hours_is_not_stale(self):
        rows = fx_bars("H1", 10, summer_weeks=set(range(5, 10)))
        self.assertIn(assess_freshness(rows, "H1", rows[-1][0] + HOUR_MS + SAT)["status"], ("fresh", "unknown"))
        self.assertNotEqual(assess_freshness(rows, "H1", rows[-1][0] + HOUR_MS + SAT)["status"], "stale")

    def test_uncertain_slots_are_not_counted_as_missing_gaps(self):
        gaps = find_gaps(self._dst(), "H1")
        self.assertEqual(gaps["missing_bars"], 0)
        self.assertGreater(gaps["uncertain_slots_absent"], 0)
        self.assertFalse(gaps["calendar_verified"])

    def test_calendar_is_inferred_not_verified(self):
        schedule = infer_schedule(fx_bars("H1", 10), "H1")
        self.assertIn("not_broker_verified", schedule["basis"])
        self.assertIsNone(infer_schedule(fx_bars("H1", 2), "H1"))

    def test_missing_trading_session_and_bars_are_found(self):
        wednesday = ANCHOR + 9 * WEEK_MS + 2 * DAY_MS
        gaps = find_gaps(fx_bars("H1", 10, drop=lambda t: wednesday <= t < wednesday + DAY_MS), "H1")
        self.assertEqual((gaps["missing_bars"], gaps["missing_runs"]), (24, 1))

    def test_weekends_are_not_reported_as_gaps(self):
        self.assertEqual(find_gaps(fx_bars("H1", 10), "H1")["missing_bars"], 0)
        self.assertEqual(find_gaps(fx_bars("D1", 40), "D1")["missing_bars"], 0)


class TimeframeTests(unittest.TestCase):
    NOW = friday_close(40) + SAT

    def _frames(self, fn=None, h1=None, m15=None, d1=None):
        return {"H1": fx_bars("H1", 40, fn, h1), "M15": fx_bars("M15", 10, fn, m15, end=40), "D1": fx_bars("D1", 40, fn, d1)}

    def _stale_d1(self):
        return self._frames(d1=lambda t: t > friday_close(40) - 5 * DAY_MS)

    def test_all_fresh_gives_combined_verdict_with_aligned_snapshot(self):
        result = analyze_timeframes("EUR_USD", self._frames(), now_ms=self.NOW)
        self.assertEqual(result["combined_verdict_status"], "produced")
        self.assertEqual(result["alignment"], "aligned_bullish")
        self.assertFalse(result["directional_conflict"])
        self.assertEqual(result["common_as_of_utc"], iso(friday_close(40)))
        self.assertEqual(sorted(result["fresh_timeframes"]), ["D1", "H1", "M15"])
        self.assertEqual(result["aligned_snapshot"]["scope"], "aligned_to_common_as_of")
        for a in result["timeframes"].values():
            self.assertEqual(a["scope"], "individual_latest_completed_bar")
            self.assertTrue(a["metrics_current"])

    def test_h1_keeps_latest_measurements_when_d1_is_stale(self):
        frames = self._stale_d1()
        result = analyze_timeframes("EUR_USD", frames, now_ms=self.NOW)
        h1_alone = analyze_asset("EUR_USD", frames["H1"], "H1", now_ms=self.NOW)
        h1 = result["timeframes"]["H1"]
        self.assertEqual(h1["metrics"], h1_alone["metrics"])
        self.assertEqual(h1["measurement_as_of_utc"], iso(friday_close(40)))
        self.assertTrue(h1["metrics_current"])
        self.assertEqual(h1["data_status"], "fresh")
        self.assertFalse(result["timeframes"]["D1"]["metrics_current"])
        self.assertEqual(result["timeframes"]["D1"]["data_status"], "stale")

    def test_d1_and_m15_keep_their_own_latest_measurements(self):
        frames = self._stale_d1()
        frames["M15"] = fx_bars("M15", 10, end=40, drop=lambda t: t > friday_close(40) - 3 * DAY_MS)
        result = analyze_timeframes("X", frames, now_ms=self.NOW)
        for tf in ("D1", "M15"):
            own = analyze_asset("X", frames[tf], tf, now_ms=self.NOW)
            a = result["timeframes"][tf]
            self.assertEqual(a["metrics"], own["metrics"], tf)
            self.assertEqual(a["measurement_as_of_utc"], own["measurement_as_of_utc"], tf)
            self.assertFalse(a["metrics_current"], tf)
        self.assertEqual(len({a["measurement_as_of_utc"] for a in result["timeframes"].values()}), 3)
        self.assertEqual(result["timeframes"]["H1"]["measurement_as_of_utc"], iso(friday_close(40)))

    def test_combined_verdict_is_refused_when_any_required_timeframe_is_not_fresh(self):
        stale = analyze_timeframes("X", self._stale_d1(), now_ms=self.NOW)
        self.assertEqual(stale["combined_verdict_status"], "refused")
        self.assertEqual(stale["alignment"], "refused")
        self.assertIsNone(stale["aligned_snapshot"])
        self.assertIsNone(stale["common_as_of_utc"])
        self.assertIsNone(stale["directional_conflict"])
        self.assertTrue(any(r.startswith("D1") and "stale" in r for r in stale["refusal_reasons"]))
        self.assertEqual(stale["stale_timeframes"], ["D1"])
        self.assertEqual(stale["available_timeframes"], 3)               # computed, but not all fresh
        self.assertEqual(sorted(stale["fresh_timeframes"]), ["H1", "M15"])
        # unknown: too little history to infer a calendar
        frames = self._frames()
        frames["H1"] = fx_bars("H1", 3, end=40)
        unknown = analyze_timeframes("X", frames, now_ms=self.NOW)
        self.assertEqual(unknown["combined_verdict_status"], "refused")
        self.assertEqual(unknown["unknown_timeframes"], ["H1"])
        # unavailable: required but not supplied
        missing = analyze_timeframes("X", {"H1": self._frames()["H1"]}, now_ms=self.NOW, required=["H1", "D1"])
        self.assertEqual(missing["combined_verdict_status"], "refused")
        self.assertEqual(missing["unavailable_timeframes"], ["D1"])
        # no snapshot time: freshness is unknown, so no verdict
        self.assertEqual(analyze_timeframes("X", self._frames())["combined_verdict_status"], "refused")

    def test_a_stale_timeframe_that_is_not_required_does_not_block_the_verdict(self):
        result = analyze_timeframes("X", self._stale_d1(), now_ms=self.NOW, required=["H1", "M15"])
        self.assertEqual(result["combined_verdict_status"], "produced")
        self.assertEqual(sorted(result["aligned_snapshot"]["timeframes"]), ["H1", "M15"])

    def test_aligned_figures_are_labelled_and_may_be_older_than_individual_ones(self):
        wed_noon = ANCHOR + 39 * WEEK_MS + 2 * DAY_MS + 12 * HOUR_MS
        frames = {"H1": fx_bars("H1", 40, drop=lambda t: t >= wed_noon),
                  "M15": fx_bars("M15", 10, end=40, drop=lambda t: t >= wed_noon - 2 * 15 * 60000),
                  "D1": fx_bars("D1", 40, drop=lambda t: t >= wed_noon)}
        result = analyze_timeframes("X", frames, now_ms=wed_noon)
        self.assertEqual(result["combined_verdict_status"], "produced", result.get("refusal_reasons"))
        common = result["aligned_snapshot"]["as_of_utc"]
        self.assertGreater(result["timeframes"]["H1"]["measurement_as_of_utc"], common)
        for a in result["aligned_snapshot"]["timeframes"].values():
            self.assertLessEqual(a["last_bar_nominal_close_utc"], common)
            self.assertNotIn("metrics", a)               # aligned entries carry a direction only, never measurements
        self.assertEqual(result["aligned_snapshot"]["scope"], "aligned_to_common_as_of")
        self.assertIn("Not the latest individual", result["aligned_snapshot"]["warning"])

    def test_future_bars_added_to_one_timeframe_change_nothing(self):
        def future(rows, tf, factor):
            """Bars that open at or after the snapshot time, so they cannot be completed bars yet."""
            step, c = PERIOD_MS[tf], rows[-1][4] * factor
            return rows + [(self.NOW + k * step, c, c + 1, c - 1, c, 100) for k in range(60)]
        base = self._frames()
        base_result = analyze_timeframes("X", base, now_ms=self.NOW)
        for tf, factor in (("D1", 3.0), ("H1", 0.4), ("M15", 5.0)):
            leaked = dict(base)
            leaked[tf] = future(base[tf], tf, factor)
            result = analyze_timeframes("X", leaked, now_ms=self.NOW)
            for name in base:
                self.assertEqual(result["timeframes"][name]["metrics"], base_result["timeframes"][name]["metrics"], (tf, name))
                self.assertEqual(result["timeframes"][name]["measurement_as_of_utc"],
                                 base_result["timeframes"][name]["measurement_as_of_utc"])
            self.assertEqual(result["alignment"], base_result["alignment"])
            self.assertEqual(result["aligned_snapshot"], base_result["aligned_snapshot"])

    def test_future_bars_do_not_change_asset_or_correlation_results(self):
        rows = fx_bars("H1", 12, fn=lambda i: 100 + math.sin(i / 7.0))
        as_of = rows[1000][0] + HOUR_MS
        self.assertEqual(analyze_asset("X", rows, "H1", as_of_ms=as_of)["metrics"],
                         analyze_asset("X", rows[:1001], "H1", as_of_ms=as_of)["metrics"])
        a, b = fx_bars("H1", 10, fn=lambda i: 100 + (i % 17)), fx_bars("H1", 10, fn=lambda i: 50 + (i % 13))
        now = friday_close(10) + SAT
        base = analyze_correlations({"A": a, "B": b}, now_ms=now)["pairs"][0]
        a_future = a + [(a[-1][0] + (k + 1) * HOUR_MS, 999, 1000, 998, 999, 1) for k in range(80)]
        leaked = analyze_correlations({"A": a_future, "B": b}, now_ms=now)["pairs"][0]
        self.assertEqual((base["pearson"], base["observations"]), (leaked["pearson"], leaked["observations"]))

    def test_conflict_classification_and_labels(self):
        def build(tf, kind):
            fn = {"up": lambda i: 100 + i * 0.01, "down": lambda i: 400 - i * 0.01, "mixed": lambda i: 100 + i * 0.01}[kind]
            rows = fx_bars(tf, 10, fn)
            if kind == "mixed":
                c = rows[-2][4] - 0.3
                rows[-1] = (rows[-1][0], c + 0.02, c + 0.2, c - 0.2, c, 100)
            return rows
        now = friday_close(10) + SAT
        verdict = lambda a, b: analyze_timeframes("X", {"H1": build("H1", a), "M15": build("M15", b)}, now_ms=now)
        r = verdict("up", "down")
        self.assertEqual((r["alignment"], r["directional_conflict"]), ("conflicted", True))
        r = verdict("up", "mixed")
        self.assertEqual((r["alignment"], r["directional_conflict"]), ("partially_mixed", False))
        self.assertEqual(verdict("mixed", "mixed")["alignment"], "aligned_mixed")
        self.assertEqual(verdict("up", "up")["alignment"], "aligned_bullish")
        self.assertEqual(verdict("down", "down")["alignment"], "aligned_bearish")

    def test_horizon_is_labelled_per_timeframe(self):
        r = analyze_timeframes("X", self._frames(), now_ms=self.NOW)
        self.assertIn("5.00 hours", r["timeframes"]["M15"]["horizon"]["fast_ema_span"])
        self.assertIn("20.00 hours", r["timeframes"]["H1"]["horizon"]["fast_ema_span"])
        self.assertIn("horizon_warning", r)


class CorrelationTests(unittest.TestCase):
    def _noisy(self, n, seed, link=0.6):
        rng = random.Random(seed)
        xs, ys, px, py = [], [], 100.0, 100.0
        for _ in range(n):
            common = rng.gauss(0, 1)
            px *= 1 + 0.001 * (link * common + (1 - link) * rng.gauss(0, 1))
            py *= 1 + 0.001 * (link * common + (1 - link) * rng.gauss(0, 1))
            xs.append(px)
            ys.append(py)
        return make_bars(count=n, fn=lambda i: xs[i]), make_bars(count=n, fn=lambda i: ys[i])

    def test_aligned_return_correlation(self):
        pair = analyze_correlations({"A": make_bars(fn=lambda i: 100 + i), "B": make_bars(fn=lambda i: 200 + 2 * i)},
                                    min_observations=20)["pairs"][0]
        self.assertGreater(pair["pearson"], 0.0)

    def test_correlation_requires_identical_return_intervals(self):
        a = make_bars(count=100, fn=lambda i: 100 + (i % 7))
        b = [row for i, row in enumerate(make_bars(count=100, fn=lambda i: 50 + (i % 5))) if i != 50]
        pair = analyze_correlations({"A": a, "B": b}, min_observations=20)["pairs"][0]
        self.assertEqual(pair["observations"], 97)       # 99 returns minus the two spanning the missing bar

    def test_insufficient_overlap(self):
        pair = analyze_correlations({"A": make_bars(start=0), "B": make_bars(start=1000000000)}, min_observations=20)["pairs"][0]
        self.assertEqual((pair["status"], pair["reliability"]), ("insufficient_data", "insufficient"))
        self.assertIsNone(pair["ci"])

    def test_fisher_interval_matches_the_formula(self):
        lo, hi = fisher_ci(0.5, 103)
        half = 1.959963984540054 / math.sqrt(100)
        self.assertAlmostEqual(lo, math.tanh(math.atanh(0.5) - half), places=9)
        self.assertAlmostEqual(hi, math.tanh(math.atanh(0.5) + half), places=9)
        self.assertIsNone(fisher_ci(0.5, 3))
        self.assertIsNone(fisher_ci(None, 100))

    @staticmethod
    def _sim(kind, reps, n, rho, seed):
        rng = random.Random(seed)
        out = []
        for _ in range(reps):
            x, y, lv = [], [], 0.0
            for _ in range(n):
                z1 = rng.gauss(0, 1)
                z2 = rho * z1 + math.sqrt(1 - rho * rho) * rng.gauss(0, 1)
                scale = 1.0
                if kind == "cluster":
                    lv = 0.97 * lv + 0.35 * rng.gauss(0, 1)
                    scale = math.exp(lv)
                x.append(scale * z1)
                y.append(scale * z2)
            out.append((x, y))
        return out

    def test_fisher_interval_coverage_on_independent_returns(self):
        samples = self._sim("iid", 300, 250, 0.5, seed=7)
        hits = 0
        for x, y in samples:
            lo, hi = fisher_ci(_pearson(x, y), effective_sample_size(x, y, 10), 0.95)
            hits += lo <= 0.5 <= hi
        coverage = hits / len(samples)
        self.assertGreater(coverage, 0.92)
        self.assertLess(coverage, 0.99)

    def test_fisher_interval_undercovers_under_volatility_clustering(self):
        """Measured limitation: with persistent volatility clustering the Fisher interval is far too narrow and a
        moving-block bootstrap is better. This is why the Fisher interval is labelled exploratory."""
        samples = self._sim("cluster", 80, 250, 0.5, seed=11)
        fisher_hits = boot_hits = 0
        for x, y in samples:
            lo, hi = fisher_ci(_pearson(x, y), effective_sample_size(x, y, 10), 0.95)
            fisher_hits += lo <= 0.5 <= hi
            blo, bhi = block_bootstrap_ci(x, y, 24, 200, 0.95, seed=3)
            boot_hits += blo <= 0.5 <= bhi
        self.assertLess(fisher_hits / 80, 0.75)
        self.assertGreater(boot_hits / 80, fisher_hits / 80 + 0.10)

    def test_block_bootstrap_is_deterministic_and_validates_input(self):
        x, y = self._sim("iid", 1, 300, 0.4, seed=5)[0]
        self.assertEqual(block_bootstrap_ci(x, y, 24, 100, seed=1), block_bootstrap_ci(x, y, 24, 100, seed=1))
        self.assertNotEqual(block_bootstrap_ci(x, y, 24, 100, seed=1), block_bootstrap_ci(x, y, 24, 100, seed=2))
        self.assertIsNone(block_bootstrap_ci(x[:30], y[:30], 24, 100))
        self.assertIsNone(block_bootstrap_ci(x, y, 24, 10))
        lo, hi = block_bootstrap_ci(x, y, 24, 200)
        self.assertLess(lo, hi)

    def test_correlation_reports_labelled_intervals_effective_sample_and_reliability(self):
        pair = analyze_correlations(dict(zip("AB", self._noisy(400, 1))))["pairs"][0]
        lo, hi = pair["ci"]["interval"]
        self.assertLess(lo, pair["pearson"])
        self.assertGreater(hi, pair["pearson"])
        self.assertEqual((pair["ci"]["status"], pair["ci"]["level"]), ("exploratory", 0.95))
        self.assertIn("volatility clustering", pair["ci"]["limitation"])
        self.assertIsNone(pair["ci_block_bootstrap"])
        self.assertLessEqual(pair["effective_observations"], pair["observations"])
        self.assertNotIn("ci95", pair)

    def test_block_bootstrap_interval_is_included_when_configured(self):
        cfg = load_config(overrides={"correlation": {"bootstrap_resamples": 100}})
        pair = analyze_correlations(dict(zip("AB", self._noisy(400, 1))), config=cfg)["pairs"][0]
        self.assertEqual(pair["ci_block_bootstrap"]["method"], "moving_block_bootstrap")
        self.assertEqual(pair["ci_block_bootstrap"]["resamples"], 100)

    def test_bonferroni_interval_states_its_true_confidence_level(self):
        series = {n: self._noisy(300, s)[0] for n, s in (("A", 5), ("B", 6), ("C", 7), ("D", 8))}
        out = analyze_correlations(series)
        self.assertEqual(out["pairs_tested"], 6)
        self.assertAlmostEqual(out["bonferroni_level"], 1 - 0.05 / 6)
        pair = out["pairs"][0]
        self.assertAlmostEqual(pair["ci_bonferroni"]["level"], 1 - 0.05 / 6)
        self.assertNotEqual(pair["ci_bonferroni"]["level"], pair["ci"]["level"])
        width = lambda ci: ci[1] - ci[0]
        self.assertGreater(width(pair["ci_bonferroni"]["interval"]), width(pair["ci"]["interval"]))
        self.assertNotIn("ci95_multiple_comparison_adjusted", pair)
        from statistics import NormalDist
        z = NormalDist().inv_cdf(0.5 + (1 - 0.05 / 6) / 2)
        n_eff, r = pair["effective_observations"], pair["pearson"]
        half = z / math.sqrt(n_eff - 3.0)
        self.assertAlmostEqual(pair["ci_bonferroni"]["interval"][0], math.tanh(math.atanh(r) - half), places=6)
        self.assertAlmostEqual(pair["ci_bonferroni"]["interval"][1], math.tanh(math.atanh(r) + half), places=6)

    def test_small_samples_warn_and_widen_interval(self):
        small = analyze_correlations(dict(zip("AB", self._noisy(60, 2))))["pairs"][0]
        large = analyze_correlations(dict(zip("AB", self._noisy(600, 2))))["pairs"][0]
        self.assertEqual(small["reliability"], "low")
        self.assertTrue(small["warnings"])
        w = lambda p: p["ci"]["interval"][1] - p["ci"]["interval"][0]
        self.assertGreater(w(small), w(large))

    def test_effective_sample_size_shrinks_with_autocorrelation(self):
        smooth = [math.sin(i / 20.0) for i in range(300)]
        self.assertLess(effective_sample_size(smooth, smooth), 100)
        rng = random.Random(3)
        a, b = [rng.gauss(0, 1) for _ in range(300)], [rng.gauss(0, 1) for _ in range(300)]
        self.assertGreater(effective_sample_size(a, b), 200)

    def test_rolling_correlation_is_labelled_exploratory(self):
        pair = analyze_correlations(dict(zip("AB", self._noisy(200, 4))))["pairs"][0]
        self.assertIn("EXPLORATORY", pair["exploratory_rolling"]["label"].upper())
        self.assertNotIn("rolling_pearson", pair)

    def test_stale_instrument_is_excluded_from_correlations(self):
        weeks = 10
        a = fx_bars("H1", weeks, fn=lambda i: 100 + (i % 17))
        b = fx_bars("H1", weeks, fn=lambda i: 50 + (i % 13))
        c = fx_bars("H1", weeks, fn=lambda i: 70 + (i % 11), drop=lambda t: t > friday_close(weeks) - 4 * DAY_MS)
        out = analyze_correlations({"A": a, "B": b, "C": c}, now_ms=friday_close(weeks) + SAT)
        self.assertEqual(out["instruments_used"], ["A", "B"])
        self.assertIn("C", out["instruments_excluded"])
        self.assertEqual(out["scope"], "aligned_H1_returns")


class AtrPercentileTests(unittest.TestCase):
    @staticmethod
    def _bars_with_true_ranges(true_ranges):
        """Close fixed at 100, so ATR% equals ATR; bar i has true range true_ranges[i-1]."""
        rows = [(0, 100.0, 100.5, 99.5, 100.0, 1)]
        for i, tr in enumerate(true_ranges, start=1):
            rows.append((i * HOUR_MS, 100.0, 100.0 + tr / 2.0, 100.0 - tr / 2.0, 100.0, 1))
        return rows

    def _cfg(self, warmup=0, minimum=3):
        return load_config(overrides={"atr_percentile": {"warmup_values_discarded": warmup, "min_observations": minimum}})

    def test_percentile_matches_hand_computed_wilder_values(self):
        # 14 true ranges of 1 -> ATR 1; TR 15 -> (13*1+15)/14 = 2.0; TR 1 -> (13*2+1)/14 = 27/14
        rows = self._bars_with_true_ranges([1.0] * 14 + [15.0, 1.0])
        out = atr_percentile(rows, self._cfg())
        self.assertEqual((out["status"], out["observations"]), ("completed", 3))
        self.assertAlmostEqual(out["percentile"], 100.0 * 2 / 3, places=9)
        self.assertEqual(out["window_start_utc"], iso(14 * HOUR_MS))
        self.assertEqual(out["window_end_utc"], iso(16 * HOUR_MS))

    def test_warmup_values_are_discarded_before_ranking(self):
        rows = self._bars_with_true_ranges([1.0] * 14 + [15.0, 1.0])
        out = atr_percentile(rows, self._cfg(warmup=1, minimum=2))
        self.assertEqual(out["observations"], 2)
        self.assertAlmostEqual(out["percentile"], 50.0, places=9)
        self.assertEqual(out["window_start_utc"], iso(15 * HOUR_MS))

    def test_latest_value_extremes(self):
        up = atr_percentile(self._bars_with_true_ranges([0.2 + 0.002 * i for i in range(400)]))
        down = atr_percentile(self._bars_with_true_ranges([2.0 - 0.002 * i for i in range(400)]))
        self.assertAlmostEqual(up["percentile"], 100.0)
        self.assertAlmostEqual(down["percentile"], 100.0 / down["observations"])

    def test_unavailable_when_history_is_short(self):
        out = atr_percentile(self._bars_with_true_ranges([1.0] * 120))
        self.assertEqual((out["status"], out["percentile"]), ("unavailable", None))

    def test_percentile_ignores_future_bars(self):
        rows = self._bars_with_true_ranges([0.2 + (i % 50) * 0.02 for i in range(500)])
        as_of = rows[299][0] + HOUR_MS
        cut = analyze_asset("X", rows, "H1", as_of_ms=as_of)
        past = analyze_asset("X", rows[:300], "H1", as_of_ms=as_of)
        self.assertEqual(cut["atr14_pct_percentile"], past["atr14_pct_percentile"])

    def test_stale_atr_is_not_presented_as_current(self):
        rows = fx_bars("H1", 10, fn=lambda i: 100 + (i % 9) * 0.1)
        fresh = analyze_asset("X", rows, "H1", now_ms=friday_close(10) + HOUR_MS)
        stale = analyze_asset("X", rows, "H1", now_ms=friday_close(10) + 4 * DAY_MS)
        self.assertTrue(fresh["metrics_current"])
        self.assertFalse(stale["metrics_current"])
        self.assertEqual((stale["status"], stale["data_status"]), ("completed", "stale"))


class SentimentTests(unittest.TestCase):
    def test_missing_is_not_invented(self):
        result = analyze_sentiment("XAU_USD")
        self.assertEqual((result["status"], result["score"]), ("unavailable", None))

    def test_payload_uses_config_thresholds_and_is_marked_unvalidated(self):
        result = analyze_sentiment("XAU_USD", {"score": 75, "source": "test-provider"})
        self.assertEqual((result["sentiment"], result["score"]), ("bullish", 75.0))
        stricter = load_config(overrides={"sentiment": {"bullish_above": 80}})
        self.assertEqual(analyze_sentiment("X", {"score": 75}, config=stricter)["sentiment"], "neutral")
        self.assertFalse(load_config()["sentiment"]["validated"])


PROFILE_SYMBOLS = ["EURUSD", "GBPUSD", "GBPJPY", "XAUUSD", "NAS100", "SPX", "WTI"]
END = 10
NOW = friday_close(END) + SAT


def write_dataset(directory, d1_stale=False, m15_stale=False, bad_h1_row=False):
    """Synthetic data directory with the seven profile instruments. H1 is identical whatever D1/M15 do."""
    os.makedirs(os.path.join(directory, "bars"))
    with open(os.path.join(directory, "symbols.json"), "w", encoding="utf-8") as handle:
        json.dump({"symbols": [{"name": n} for n in PROFILE_SYMBOLS]}, handle)
    shared = random.Random(99)
    common = [shared.gauss(0, 1) for _ in range(5000)]
    for index, name in enumerate(PROFILE_SYMBOLS):
        rng, price, walk = random.Random(1000 + index), 100.0, []
        for i in range(5000):
            price *= 1 + 0.001 * (0.6 * common[i] + 0.8 * rng.gauss(0, 1))
            walk.append(price)
        frames = {"H1": fx_bars("H1", 10, lambda i: walk[i], end=END),
                  "M15": fx_bars("M15", 10, lambda i: walk[i], end=END,
                                 drop=(lambda t: t > friday_close(END) - 4 * DAY_MS) if m15_stale else None),
                  "D1": fx_bars("D1", 40, lambda i: walk[i], end=END,
                                drop=(lambda t: t > friday_close(END) - 5 * DAY_MS) if d1_stale else None)}
        for tf, rows in frames.items():
            with gzip.open(os.path.join(directory, "bars", "%s_%s.csv.gz" % (name, tf)), "wt", newline="") as handle:
                writer = csv.writer(handle)
                writer.writerow(["t", "o", "h", "l", "c", "v"])
                writer.writerows(rows)
                if bad_h1_row and tf == "H1" and index == 0:
                    writer.writerow(["not-a-time", "x", "y", "z", "w", "v"])


class ReportTests(unittest.TestCase):
    def setUp(self):
        from . import __main__ as cli
        self.cli = cli
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def _data(self, name, **kwargs):
        path = os.path.join(self.tmp.name, name)
        write_dataset(path, **kwargs)
        return path

    def _run(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.cli.main(argv)
        return out.getvalue()

    def test_fresh_data_report_has_separate_execution_and_data_status(self):
        report = self.cli.build_report(["H1", "D1", "M15"], NOW, data_dir=self._data("fresh"))
        self.assertEqual((report["status"], report["execution_status"]), ("completed", "completed"))
        self.assertEqual(report["data_status"], "all_current")
        self.assertEqual(report["data_quality_warnings"], [])
        self.assertEqual(len(report["assets"]), 7)
        self.assertTrue(all(a["combined_verdict_status"] == "produced" for a in report["assets"].values()))
        self.assertEqual(len(report["correlations"]["pairs"]), 21)
        self.assertFalse(report["calendar_verified"])
        self.assertIn("NOMINAL", report["timestamp_semantics"])

    def test_stale_data_is_executed_successfully_but_not_current(self):
        report = self.cli.build_report(["H1", "D1", "M15"], NOW, data_dir=self._data("stale", d1_stale=True, m15_stale=True))
        self.assertEqual(report["execution_status"], "completed")
        self.assertEqual(report["data_status"], "partially_current")
        self.assertEqual((report["fresh_timeframe_count"], report["timeframe_count"]), (7, 21))
        self.assertGreater(len(report["data_quality_warnings"]), 0)
        for item in report["assets"].values():
            self.assertEqual(item["data_status"], {"H1": "fresh", "D1": "stale", "M15": "stale"})
            self.assertEqual(item["combined_verdict_status"], "refused")
            self.assertTrue(item["timeframes"]["timeframes"]["H1"]["metrics_current"])
        self.assertEqual(self.cli.summarise_assets({}, 3)[0], "unavailable")

    def test_h1_correlations_are_independent_of_stale_d1_and_m15(self):
        fresh = self.cli.build_report(["H1", "D1", "M15"], NOW, data_dir=self._data("a"))["correlations"]
        stale = self.cli.build_report(["H1", "D1", "M15"], NOW, data_dir=self._data("b", d1_stale=True, m15_stale=True))["correlations"]
        self.assertEqual(fresh["as_of_utc"], stale["as_of_utc"])
        self.assertEqual(stale["instruments_excluded"], {})
        self.assertEqual(stale["as_of_utc"], iso(friday_close(END)))
        for f, s in zip(fresh["pairs"], stale["pairs"]):
            self.assertEqual((f["left"], f["right"], f["observations"], f["pearson"]),
                             (s["left"], s["right"], s["observations"], s["pearson"]))

    def test_cli_json_and_text_output(self):
        data = self._data("cli", d1_stale=True)
        out = json.loads(self._run(["--data-dir", data, "--snapshot-utc", iso(NOW)]))
        self.assertEqual((out["status"], out["data_status"]), ("completed", "partially_current"))
        text = self._run(["--data-dir", data, "--snapshot-utc", iso(NOW), "--format", "text"])
        self.assertIn("execution: completed | data: partially_current", text)
        self.assertIn("NOT broker-verified", text)

    def test_unsupported_period_is_rejected(self):
        with self.assertRaises(SystemExit) as caught:
            self._run(["--periods", "H1,W1", "--data-dir", self._data("p")])
        self.assertEqual(caught.exception.code, 2)

    def test_malformed_stored_row_is_counted_not_fatal(self):
        report = self.cli.build_report(["H1"], NOW, data_dir=self._data("bad", bad_h1_row=True))
        h1 = report["assets"]["EUR_USD"]["timeframes"]["timeframes"]["H1"]
        self.assertEqual(h1["data_quality"]["dropped_invalid"], 1)
        self.assertEqual(report["execution_status"], "completed")

    def test_missing_symbols_file_is_reported(self):
        empty = os.path.join(self.tmp.name, "empty")
        os.makedirs(empty)
        report = self.cli.build_report(["H1"], 0, data_dir=empty)
        self.assertEqual((report["status"], report["data_status"]), ("missing_symbols_file", "unavailable"))

    def test_report_file_is_written_once_and_never_overwritten(self):
        data = self._data("w")
        out_dir = os.path.join(self.tmp.name, "reports")
        argv = ["--data-dir", data, "--snapshot-utc", iso(NOW), "--write-report", out_dir]
        path = json.loads(self._run(argv))["written_to"]
        self.assertTrue(os.path.isfile(path))
        with open(path, encoding="utf-8") as handle:
            original = handle.read()
        self.assertEqual(json.loads(original)["snapshot_epoch_ms"], NOW)
        with self.assertRaises(FileExistsError):
            self._run(argv)
        with open(path, encoding="utf-8") as handle:
            self.assertEqual(handle.read(), original)
        self.assertEqual(len(os.listdir(out_dir)), 1)

    def test_sub_second_snapshots_do_not_collide_but_identical_ones_are_refused(self):
        out_dir = os.path.join(self.tmp.name, "ms")
        base = {"snapshot_epoch_ms": NOW + 123}
        first = self.cli.write_report_file(dict(base), out_dir)
        second = self.cli.write_report_file({"snapshot_epoch_ms": NOW + 124}, out_dir)
        self.assertNotEqual(first, second)
        self.assertTrue(first.endswith("123Z.json") and second.endswith("124Z.json"))
        with self.assertRaises(FileExistsError):
            self.cli.write_report_file(dict(base), out_dir)
        self.assertEqual(len(os.listdir(out_dir)), 2)

    def test_unserialisable_report_leaves_no_file(self):
        out_dir = os.path.join(self.tmp.name, "nan")
        with self.assertRaises(ValueError):
            self.cli.write_report_file({"snapshot_epoch_ms": NOW, "v": float("nan")}, out_dir)
        self.assertFalse(os.path.exists(out_dir) and os.listdir(out_dir))


if __name__ == "__main__":
    unittest.main()
