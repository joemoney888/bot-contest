import json
import math
import os
import tempfile
import unittest
from datetime import datetime, timezone

from .core import (DAY_MS, HOUR_MS, PERIOD_MS, WEEK_MS, analyze_asset, analyze_correlations, analyze_sentiment,
                   analyze_timeframes, assess_freshness, atr_percentile, completed_only, effective_sample_size,
                   find_gaps, fisher_ci, infer_schedule, load_config, prepare_bars)

# Monday 2026-01-05 00:00 UTC: anchor for a synthetic FX-style week (open Sun 22:00, last H1 open Fri 21:00).
ANCHOR = int(datetime(2026, 1, 5, tzinfo=timezone.utc).timestamp() * 1000)


def make_bars(start=0, count=100, fn=None):
    """Plain continuous hourly bars (no weekends). Used where a calendar is irrelevant."""
    fn = fn or (lambda i: 100.0 + i * 0.1)
    rows = []
    for i in range(count):
        close = fn(i)
        rows.append((start + i * 3600000, close - 0.02, close + 0.2, close - 0.2, close, 100))
    return rows


def fx_week_opens(tf, week):
    """Bar open times for one synthetic trading week: Sunday 22:00 UTC to Friday close (22:00 UTC)."""
    start = ANCHOR + week * WEEK_MS - 2 * HOUR_MS
    if tf == "D1":
        return [start + d * DAY_MS for d in range(5)]          # Sun..Thu 22:00 opens = Mon..Fri sessions
    step = PERIOD_MS[tf]
    return [start + k * step for k in range(int(5 * DAY_MS / step))]


def fx_bars(tf, weeks, fn=None, drop=None, end=None):
    """`weeks` of synthetic bars ending with week index `end` (default: `weeks`, so all frames can share one end)."""
    fn = fn or (lambda i: 100.0 + i * 0.01)
    end = end if end is not None else weeks
    times = [t for w in range(end - weeks, end) for t in fx_week_opens(tf, w)]
    rows = []
    for i, t in enumerate(times):
        if drop and drop(t):
            continue
        c = fn(i)
        rows.append((t, c - 0.02, c + 0.2, c - 0.2, c, 100))
    return rows


def friday_close(weeks):
    return ANCHOR + (weeks - 1) * WEEK_MS + 4 * DAY_MS + 22 * HOUR_MS


def ts(year, month, day, hour=0, minute=0):
    return int(datetime(year, month, day, hour, minute, tzinfo=timezone.utc).timestamp() * 1000)


class AnalysisSkillsTests(unittest.TestCase):
    # ---- carried over calculation tests
    def test_asset_metrics(self):
        result = analyze_asset("EUR_USD", make_bars(count=200), "H1")
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["direction"], "bullish")
        self.assertIsNotNone(result["metrics"]["rsi14"])
        self.assertNotIn("signal", result)
        self.assertFalse(result["metrics_current"])          # no snapshot time -> never presented as current

    def test_short_history(self):
        self.assertEqual(analyze_asset("EUR_USD", make_bars(count=20))["status"], "insufficient_data")
        self.assertEqual(analyze_asset("EUR_USD", make_bars(count=100))["status"], "insufficient_data")  # EMA seed rule

    def test_sentiment_missing_is_not_invented(self):
        result = analyze_sentiment("XAU_USD")
        self.assertEqual(result["status"], "unavailable")
        self.assertIsNone(result["score"])

    def test_wilder_rsi_and_atr_baselines(self):
        rising = analyze_asset("TEST", make_bars(count=200, fn=lambda i: 100 + i), "H1")
        falling = analyze_asset("TEST", make_bars(count=200, fn=lambda i: 400 - i), "H1")
        flat = analyze_asset("TEST", make_bars(count=200, fn=lambda i: 100), "H1")
        self.assertAlmostEqual(rising["metrics"]["rsi14"], 100.0)
        self.assertAlmostEqual(falling["metrics"]["rsi14"], 0.0)
        self.assertAlmostEqual(flat["metrics"]["rsi14"], 50.0)
        self.assertAlmostEqual(flat["metrics"]["atr14"], 0.4, places=6)
        self.assertAlmostEqual(flat["metrics"]["atr14_pct"], 0.4, places=6)

    # ---- A. data quality: invalid, duplicate, out-of-order rows are counted, never silent
    def test_invalid_and_duplicate_rows_are_counted(self):
        good = make_bars(count=10)
        rows = list(good)
        rows.append(("bad", 1, 1, 1, 1, 1))                       # malformed timestamp
        rows.append((10 * HOUR_MS, float("nan"), 1, 1, 1, 1))     # non-finite
        rows.append((11 * HOUR_MS, -1, 1, 1, 1, 1))               # non-positive
        rows.append((12 * HOUR_MS, 10, 9, 11, 10, 1))             # high < low
        rows.append((3 * HOUR_MS, 5.0, 6.0, 4.0, 5.5, 1))         # conflicting duplicate of bar 3, out of order
        rows.append(good[4])                                      # identical duplicate
        cleaned, q = prepare_bars(rows)
        self.assertEqual(q["raw_rows"], 16)
        self.assertEqual(q["dropped_invalid"], 4)
        self.assertEqual(q["dropped_reasons"], {"malformed": 1, "non_finite_price": 1, "non_positive_price": 1, "ohlc_inconsistent": 1})
        self.assertEqual(q["duplicate_timestamps"], 2)
        self.assertEqual(q["duplicate_conflicting"], 1)
        self.assertEqual(q["out_of_order_rows"], 2)   # the conflicting duplicate and the identical duplicate both arrive late
        self.assertEqual(len(cleaned), 10)
        self.assertEqual(q["valid_rows"], 10)
        self.assertEqual([r[0] for r in cleaned], sorted(r[0] for r in cleaned))

    def test_quality_is_reported_in_asset_output(self):
        rows = make_bars(count=200) + [("bad", 1, 1, 1, 1, 1)]
        result = analyze_asset("X", rows, "H1")
        self.assertEqual(result["data_quality"]["dropped_invalid"], 1)

    # ---- A. open versus close; completed bars only
    def test_bar_open_versus_close_handling(self):
        rows = fx_bars("H1", 10)
        last_open = rows[-1][0]
        closed, excluded = completed_only(rows, "H1", now_ms=last_open + HOUR_MS - 1)
        self.assertEqual(excluded, 1)                              # the bar is still forming one ms before close
        self.assertEqual(closed[-1][0], rows[-2][0])
        closed, excluded = completed_only(rows, "H1", now_ms=last_open + HOUR_MS)
        self.assertEqual(excluded, 0)
        result = analyze_asset("X", rows, "H1", now_ms=last_open + HOUR_MS)
        self.assertEqual(result["last_bar_open_utc"], datetime.fromtimestamp(last_open / 1000, timezone.utc).isoformat())
        self.assertEqual(result["last_bar_close_utc"], datetime.fromtimestamp((last_open + HOUR_MS) / 1000, timezone.utc).isoformat())

    def test_incomplete_final_bar_is_excluded_and_counted(self):
        rows = fx_bars("H1", 10)
        now = rows[-1][0] + 30 * 60 * 1000                         # half way through the last bar
        result = analyze_asset("X", rows, "H1", now_ms=now)
        self.assertEqual(result["data_quality"]["incomplete_bars_excluded"], 1)
        self.assertEqual(result["last_bar_open_utc"], datetime.fromtimestamp(rows[-2][0] / 1000, timezone.utc).isoformat())

    # ---- A. weekend closure is not stale
    def test_normal_weekend_closure_is_not_stale(self):
        for tf, weeks in (("H1", 10), ("M15", 10), ("D1", 40)):
            rows = fx_bars(tf, weeks)
            now = friday_close(weeks) + 14 * HOUR_MS               # Saturday afternoon
            fr = assess_freshness(rows, tf, now)
            self.assertEqual(fr["status"], "fresh", (tf, fr))
            self.assertEqual(fr["missing_expected_bars"], 0)
            self.assertAlmostEqual(fr["age_hours"], 14.0, places=1)    # old by the clock, still fresh by the calendar
            self.assertFalse(fr["calendar_verified"])

    def test_sunday_evening_before_open_is_not_stale(self):
        rows = fx_bars("H1", 10)
        now = friday_close(10) + 2 * DAY_MS - HOUR_MS               # Sunday 21:00, an hour before the open
        self.assertEqual(assess_freshness(rows, "H1", now)["status"], "fresh")

    def test_monday_with_friday_data_is_stale(self):
        rows = fx_bars("H1", 10)
        now = friday_close(10) + 3 * DAY_MS + 10 * HOUR_MS          # Monday 10:00, market has been open for hours
        fr = assess_freshness(rows, "H1", now)
        self.assertEqual(fr["status"], "stale")
        self.assertGreater(fr["missing_expected_bars"], 1)

    # ---- A. stale D1 and M15 with fresh H1
    def test_stale_d1_and_m15_are_flagged(self):
        weeks = 40
        now = friday_close(weeks) + 14 * HOUR_MS
        h1 = fx_bars("H1", weeks)
        d1 = fx_bars("D1", weeks, drop=lambda t: t > friday_close(weeks) - 5 * DAY_MS)       # four sessions missing
        m15 = fx_bars("M15", 10, drop=lambda t: t > friday_close(10) - 4 * DAY_MS - 8 * HOUR_MS)
        self.assertEqual(assess_freshness(h1, "H1", now)["status"], "fresh")
        d1_fresh = assess_freshness(d1, "D1", now)
        self.assertEqual(d1_fresh["status"], "stale")
        self.assertGreaterEqual(d1_fresh["missing_expected_bars"], 4)
        self.assertEqual(assess_freshness(m15, "M15", now)["status"], "stale")

    def test_unknown_freshness_when_calendar_cannot_be_inferred(self):
        rows = fx_bars("H1", 2)                                    # under 6 weeks: no schedule
        fr = assess_freshness(rows, "H1", friday_close(2) + HOUR_MS)
        self.assertEqual(fr["status"], "unknown")
        self.assertIn("schedule", fr["reason"])
        fr = assess_freshness(fx_bars("H1", 10), "H1", None)
        self.assertEqual(fr["status"], "unknown")
        self.assertEqual(assess_freshness([], "H1", 1)["status"], "unavailable")

    # ---- A. missing trading sessions and bar gaps
    def test_missing_trading_session_and_bars_are_found(self):
        wednesday = ANCHOR + 9 * WEEK_MS + 2 * DAY_MS                # Wednesday of the last-but-one week
        h1 = fx_bars("H1", 10, drop=lambda t: wednesday <= t < wednesday + DAY_MS)
        gaps = find_gaps(h1, "H1")
        self.assertEqual(gaps["status"], "completed")
        self.assertEqual(gaps["missing_bars"], 24)
        self.assertEqual(gaps["missing_runs"], 1)
        self.assertEqual(gaps["largest_runs"][0]["bars"], 24)
        d1 = fx_bars("D1", 40, drop=lambda t: t == ANCHOR + 30 * WEEK_MS + 1 * DAY_MS - 2 * HOUR_MS)   # one session removed
        gd = find_gaps(d1, "D1")
        self.assertEqual(gd["missing_bars"], 1)
        self.assertEqual(find_gaps(fx_bars("H1", 10), "H1")["missing_bars"], 0)

    def test_weekends_are_not_reported_as_gaps(self):
        self.assertEqual(find_gaps(fx_bars("H1", 10), "H1")["missing_bars"], 0)
        self.assertEqual(find_gaps(fx_bars("D1", 40), "D1")["missing_bars"], 0)

    # ---- B. common as-of; no look-ahead; no forward fill; refusal
    def _frames(self, weeks=40, fn=None, **drops):
        return {"H1": fx_bars("H1", weeks, fn, drops.get("h1")), "M15": fx_bars("M15", 10, fn, drops.get("m15"), end=weeks),
                "D1": fx_bars("D1", weeks, fn, drops.get("d1"))}

    def test_fresh_timeframes_give_a_combined_verdict_at_one_as_of(self):
        frames = self._frames()
        now = friday_close(40) + 14 * HOUR_MS
        result = analyze_timeframes("EUR_USD", frames, now_ms=now)
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["alignment"], "aligned_bullish")
        self.assertFalse(result["directional_conflict"])
        self.assertEqual(result["common_as_of_utc"], datetime.fromtimestamp(friday_close(40) / 1000, timezone.utc).isoformat())
        self.assertEqual(result["available_timeframes"], 3)

    def test_stale_required_timeframe_refuses_combined_verdict(self):
        frames = self._frames(d1=lambda t: t > friday_close(40) - 4 * DAY_MS)
        result = analyze_timeframes("EUR_USD", frames, now_ms=friday_close(40) + 14 * HOUR_MS)
        self.assertEqual(result["status"], "refused")
        self.assertEqual(result["alignment"], "refused")
        self.assertIsNone(result["directional_conflict"])
        self.assertTrue(any(r.startswith("D1: stale") for r in result["refusal_reasons"]))
        self.assertEqual(result["timeframes"]["D1"]["status"], "stale")
        self.assertFalse(result["timeframes"]["D1"]["metrics_current"])

    def test_missing_snapshot_time_refuses_verdict(self):
        result = analyze_timeframes("EUR_USD", self._frames())
        self.assertEqual(result["alignment"], "refused")

    def test_unavailable_required_timeframe_refuses(self):
        frames = self._frames()
        result = analyze_timeframes("X", {"H1": frames["H1"]}, now_ms=friday_close(40) + HOUR_MS, required=["H1", "D1"])
        self.assertEqual(result["alignment"], "refused")
        self.assertTrue(any("D1" in r for r in result["refusal_reasons"]))

    def test_different_as_of_times_are_cut_to_the_earliest_close(self):
        now = friday_close(40) + 14 * HOUR_MS
        thursday_noon = friday_close(40) - 1 * DAY_MS - 10 * HOUR_MS
        frames = self._frames(h1=lambda t: t + HOUR_MS > thursday_noon)
        result = analyze_timeframes("X", frames, now_ms=now)
        as_of = result["common_as_of_utc"]
        self.assertEqual(as_of, datetime.fromtimestamp(thursday_noon / 1000, timezone.utc).isoformat())
        for tf, a in result["timeframes"].items():
            self.assertLessEqual(a["last_bar_close_utc"], as_of, tf)      # nothing closes after the as-of
            self.assertFalse(a["metrics_current"], tf)
        self.assertGreater(result["timeframes"]["M15"]["data_quality"]["excluded_by_common_as_of"], 0)
        self.assertEqual(result["alignment"], "refused")                  # H1 is stale

    def test_future_bars_do_not_change_results(self):
        rows = fx_bars("H1", 12, fn=lambda i: 100 + math.sin(i / 7.0))
        cut_open = rows[1000][0]
        as_of = cut_open + HOUR_MS
        with_future = analyze_asset("X", rows, "H1", as_of_ms=as_of)
        only_past = analyze_asset("X", rows[:1001], "H1", as_of_ms=as_of)
        self.assertEqual(with_future["metrics"], only_past["metrics"])
        self.assertEqual(with_future["atr14_pct_percentile"], only_past["atr14_pct_percentile"])
        self.assertEqual(with_future["observations"], 1001)

    def test_no_forward_fill_of_missing_bars(self):
        rows = fx_bars("H1", 10)
        drop_t = rows[500][0]
        thinned = [r for r in rows if r[0] != drop_t]
        cleaned, _ = prepare_bars(thinned)
        self.assertEqual(len(cleaned), len(rows) - 1)
        self.assertNotIn(drop_t, [r[0] for r in cleaned])

    # ---- C. conflict classification and horizon labels
    def _direction_frames(self, a, b):
        shapes = {"up": lambda i: 100 + i * 0.01, "down": lambda i: 400 - i * 0.01, "mixed": lambda i: 100 + i * 0.01}

        def build(tf, kind):
            rows = fx_bars(tf, 10, shapes[kind])
            if kind == "mixed":                                   # long uptrend, then one close slightly below EMA20
                t = rows[-1][0]
                c = rows[-2][4] - 0.3                              # just below EMA20, EMA20 still above EMA50
                rows[-1] = (t, c + 0.02, c + 0.2, c - 0.2, c, 100)
            return rows
        return {"H1": build("H1", a), "M15": build("M15", b)}

    def test_bullish_versus_bearish_is_the_only_conflict(self):
        now = friday_close(10) + HOUR_MS
        r = analyze_timeframes("X", self._direction_frames("up", "down"), now_ms=now)
        self.assertEqual(r["alignment"], "conflicted")
        self.assertTrue(r["directional_conflict"])

    def test_mixed_is_reported_separately_not_as_conflict(self):
        now = friday_close(10) + HOUR_MS
        r = analyze_timeframes("X", self._direction_frames("up", "mixed"), now_ms=now)
        self.assertEqual(r["status"], "completed", r.get("refusal_reasons"))
        self.assertIn("mixed", [a["direction"] for a in r["timeframes"].values()])
        self.assertEqual(r["alignment"], "partially_mixed")
        self.assertFalse(r["directional_conflict"])
        r2 = analyze_timeframes("X", self._direction_frames("mixed", "mixed"), now_ms=now)
        self.assertEqual(r2["alignment"], "aligned_mixed")
        self.assertEqual(r2["direction_counts"]["bullish"] + r2["direction_counts"]["bearish"], 0)

    def test_horizon_is_labelled_per_timeframe(self):
        now = friday_close(40) + HOUR_MS
        r = analyze_timeframes("X", self._frames(), now_ms=now)
        self.assertIn("5.00 hours", r["timeframes"]["M15"]["horizon"]["fast_ema_span"])
        self.assertIn("20.00 hours", r["timeframes"]["H1"]["horizon"]["fast_ema_span"])
        self.assertIn("trading weeks", r["timeframes"]["D1"]["horizon"]["fast_ema_span"])
        self.assertIn("not the same horizon", r["timeframes"]["H1"]["horizon"]["note"])
        self.assertIn("horizon_warning", r)

    # ---- D. correlations
    def test_aligned_return_correlation(self):
        a = make_bars(fn=lambda i: 100 + i)
        b = make_bars(fn=lambda i: 200 + 2 * i)
        pair = analyze_correlations({"A": a, "B": b}, min_observations=20)["pairs"][0]
        self.assertEqual(pair["status"], "completed")
        self.assertAlmostEqual(pair["pearson"], 1.0, places=8)

    def test_correlation_requires_identical_return_intervals(self):
        a = make_bars(count=100)
        b = [row for i, row in enumerate(make_bars(count=100)) if i != 50]
        pair = analyze_correlations({"A": a, "B": b}, min_observations=20)["pairs"][0]
        self.assertEqual(pair["status"], "completed")
        self.assertEqual(pair["observations"], 97)

    def test_insufficient_overlap(self):
        a, b = make_bars(start=0), make_bars(start=1000000000)
        pair = analyze_correlations({"A": a, "B": b}, min_observations=20)["pairs"][0]
        self.assertEqual(pair["status"], "insufficient_data")
        self.assertIsNone(pair["ci95"])
        self.assertEqual(pair["reliability"], "insufficient")

    def _noisy(self, n, seed, link=0.6):
        import random
        rng = random.Random(seed)
        xs, ys, px, py = [], [], 100.0, 100.0
        for _ in range(n):
            common = rng.gauss(0, 1)
            px *= 1 + 0.001 * (link * common + (1 - link) * rng.gauss(0, 1))
            py *= 1 + 0.001 * (link * common + (1 - link) * rng.gauss(0, 1))
            xs.append(px)
            ys.append(py)
        return make_bars(count=n, fn=lambda i: xs[i]), make_bars(count=n, fn=lambda i: ys[i])

    def test_fisher_interval_matches_the_formula(self):
        lo, hi = fisher_ci(0.5, 103)
        half = 1.959963984540054 / math.sqrt(100)
        self.assertAlmostEqual(lo, math.tanh(math.atanh(0.5) - half), places=9)
        self.assertAlmostEqual(hi, math.tanh(math.atanh(0.5) + half), places=9)
        self.assertIsNone(fisher_ci(0.5, 3))
        self.assertIsNone(fisher_ci(None, 100))
        self.assertIsNone(fisher_ci(1.0, 100))

    def test_correlation_reports_interval_effective_sample_and_reliability(self):
        a, b = self._noisy(400, 1)
        out = analyze_correlations({"A": a, "B": b})
        pair = out["pairs"][0]
        lo, hi = pair["ci95"]
        self.assertLess(lo, pair["pearson"])
        self.assertGreater(hi, pair["pearson"])
        self.assertLessEqual(pair["effective_observations"], pair["observations"])
        self.assertEqual(pair["reliability"], "adequate")
        self.assertEqual(out["pairs_tested"], 1)
        self.assertIn("not a test of diversification", " ".join(out["limitations"]))

    def test_small_samples_warn_and_widen_interval(self):
        a, b = self._noisy(60, 2)
        small = analyze_correlations({"A": a, "B": b})["pairs"][0]
        self.assertEqual(small["reliability"], "low")
        self.assertTrue(any("low reliability" in w for w in small["warnings"]))
        a2, b2 = self._noisy(600, 2)
        large = analyze_correlations({"A": a2, "B": b2})["pairs"][0]
        self.assertGreater(small["ci95"][1] - small["ci95"][0], large["ci95"][1] - large["ci95"][0])

    def test_effective_sample_size_shrinks_with_autocorrelation(self):
        smooth = [math.sin(i / 20.0) for i in range(300)]
        self.assertLess(effective_sample_size(smooth, smooth), 100)
        import random
        rng = random.Random(3)
        noise_a, noise_b = [rng.gauss(0, 1) for _ in range(300)], [rng.gauss(0, 1) for _ in range(300)]
        self.assertGreater(effective_sample_size(noise_a, noise_b), 200)
        self.assertLessEqual(effective_sample_size(noise_a, noise_b), 300)

    def test_rolling_correlation_is_labelled_exploratory(self):
        a, b = self._noisy(200, 4)
        pair = analyze_correlations({"A": a, "B": b})["pairs"][0]
        rolling = pair["exploratory_rolling"]
        self.assertIn("EXPLORATORY", rolling["label"])
        self.assertEqual(rolling["observations"], 60)
        self.assertNotIn("rolling_pearson", pair)

    def test_multiple_comparison_context_is_reported(self):
        a, b = self._noisy(300, 5)
        c, _ = self._noisy(300, 6)
        out = analyze_correlations({"A": a, "B": b, "C": c})
        self.assertEqual(out["pairs_tested"], 3)
        self.assertAlmostEqual(out["bonferroni_alpha"], 0.05 / 3)
        pair = out["pairs"][0]
        width = lambda ci: ci[1] - ci[0]
        self.assertGreater(width(pair["ci95_multiple_comparison_adjusted"]), width(pair["ci95"]))

    def test_stale_instrument_is_excluded_from_correlations(self):
        weeks = 10
        fresh_a = fx_bars("H1", weeks, fn=lambda i: 100 + (i % 17))
        fresh_b = fx_bars("H1", weeks, fn=lambda i: 50 + (i % 13))
        stale_c = fx_bars("H1", weeks, fn=lambda i: 70 + (i % 11), drop=lambda t: t > friday_close(weeks) - 4 * DAY_MS)
        out = analyze_correlations({"A": fresh_a, "B": fresh_b, "C": stale_c}, now_ms=friday_close(weeks) + 14 * HOUR_MS)
        self.assertEqual(out["instruments_used"], ["A", "B"])
        self.assertIn("C", out["instruments_excluded"])
        self.assertEqual(out["pairs_tested"], 1)

    # ---- F. ATR% percentile
    def _vol_bars(self, n, range_fn):
        rows = []
        for i in range(n):
            r = range_fn(i)
            rows.append((i * HOUR_MS, 100.0, 100.0 + r, 100.0 - r, 100.0, 100))
        return rows

    def test_atr_percentile_extremes(self):
        rising = atr_percentile(self._vol_bars(400, lambda i: 0.1 + i * 0.001))
        falling = atr_percentile(self._vol_bars(400, lambda i: 1.0 - i * 0.001))
        self.assertEqual(rising["status"], "completed")
        self.assertAlmostEqual(rising["percentile"], 100.0)
        self.assertLess(falling["percentile"], 5.0)
        self.assertEqual(rising["observations"], 400 - 14 - 42)

    def test_atr_percentile_formula_on_small_case(self):
        cfg = load_config(overrides={"atr_percentile": {"warmup_values_discarded": 0, "min_observations": 5}})
        rows = self._vol_bars(30, lambda i: 0.5 + (i % 4) * 0.1)
        series_pct = atr_percentile(rows, cfg)
        self.assertEqual(series_pct["status"], "completed")
        self.assertTrue(0 < series_pct["percentile"] <= 100)

    def test_atr_percentile_unavailable_when_history_is_short(self):
        out = atr_percentile(self._vol_bars(120, lambda i: 0.5))
        self.assertEqual(out["status"], "unavailable")
        self.assertIsNone(out["percentile"])

    def test_atr_percentile_ignores_future_bars(self):
        rows = self._vol_bars(500, lambda i: 0.1 + (i % 50) * 0.01)
        as_of = rows[299][0] + HOUR_MS
        cut = analyze_asset("X", rows, "H1", as_of_ms=as_of)
        past = analyze_asset("X", rows[:300], "H1", as_of_ms=as_of)
        self.assertEqual(cut["atr14_pct_percentile"], past["atr14_pct_percentile"])
        self.assertEqual(cut["atr14_pct_percentile"]["window_end_utc"], past["last_bar_open_utc"])

    def test_stale_atr_is_not_presented_as_current(self):
        rows = fx_bars("H1", 10, fn=lambda i: 100 + (i % 9) * 0.1)
        fresh = analyze_asset("X", rows, "H1", now_ms=friday_close(10) + HOUR_MS)
        stale = analyze_asset("X", rows, "H1", now_ms=friday_close(10) + 4 * DAY_MS)
        self.assertTrue(fresh["metrics_current"])
        self.assertFalse(stale["metrics_current"])
        self.assertEqual(stale["status"], "stale")
        self.assertIsNotNone(stale["metrics"]["atr14_pct"])
        self.assertTrue(any("not confirmed current" in x for x in stale["limitations"]))

    # ---- E. sentiment stays dormant; thresholds are configuration, marked unvalidated
    def test_sentiment_payload_uses_config_thresholds(self):
        result = analyze_sentiment("XAU_USD", {"score": 75, "source": "test-provider"})
        self.assertEqual(result["sentiment"], "bullish")
        self.assertEqual(result["score"], 75.0)
        self.assertFalse(result["thresholds_validated"])
        self.assertEqual(result["thresholds"]["bullish_above"], 15)
        stricter = load_config(overrides={"sentiment": {"bullish_above": 80}})
        self.assertEqual(analyze_sentiment("X", {"score": 75}, config=stricter)["sentiment"], "neutral")
        self.assertIn("unvalidated", " ".join(result["limitations"]).lower())

    def test_config_marks_sentiment_unvalidated_and_has_no_provider(self):
        cfg = load_config()
        self.assertFalse(cfg["sentiment"]["validated"])
        self.assertNotIn("provider", json.dumps(cfg).lower().replace("no sentiment provider", ""))

    # ---- calendar basis is never claimed as verified
    def test_calendar_is_inferred_not_verified(self):
        schedule = infer_schedule(fx_bars("H1", 10), "H1")
        self.assertEqual(schedule["basis"], "empirical_history_not_broker_verified")
        self.assertIsNone(infer_schedule(fx_bars("H1", 2), "H1"))


class ReportFileTests(unittest.TestCase):
    def test_report_file_is_append_only(self):
        from .__main__ import write_report_file
        report = {"snapshot_utc": "2026-12-06T20:50:00+00:00", "x": 1}
        with tempfile.TemporaryDirectory() as tmp:
            path = write_report_file(report, tmp)
            self.assertTrue(os.path.isfile(path))
            self.assertIn("20261206T205000Z", os.path.basename(path))
            with self.assertRaises(FileExistsError):
                write_report_file(report, tmp)
            with open(path, encoding="utf-8") as handle:
                self.assertEqual(json.load(handle)["x"], 1)

    def test_missing_symbols_file_is_reported(self):
        from .__main__ import build_report
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(build_report(["H1"], 0, data_dir=tmp)["status"], "missing_symbols_file")


if __name__ == "__main__":
    unittest.main()
