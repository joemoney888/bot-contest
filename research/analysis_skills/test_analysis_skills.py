import unittest

from .core import analyze_asset, analyze_timeframes, analyze_sentiment, analyze_correlations


def make_bars(start=0, count=100, fn=None):
    fn = fn or (lambda i: 100.0 + i * 0.1)
    rows = []
    for i in range(count):
        close = fn(i)
        rows.append((start + i*3600000, close-0.02, close+0.2, close-0.2, close, 100))
    return rows


class AnalysisSkillsTests(unittest.TestCase):
    def test_asset_metrics(self):
        result = analyze_asset("EUR_USD", make_bars(), "H1")
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["direction"], "bullish")
        self.assertIsNotNone(result["metrics"]["rsi14"])
        self.assertNotIn("signal", result)

    def test_short_history(self):
        self.assertEqual(analyze_asset("EUR_USD",make_bars(count=20))["status"],"insufficient_data")

    def test_timeframe_alignment(self):
        result = analyze_timeframes("EUR_USD",{"H1":make_bars(fn=lambda i:100+i*.2),
            "D1":make_bars(fn=lambda i:200+i*.1)})
        self.assertEqual(result["alignment"],"aligned_bullish")

    def test_timeframe_conflict(self):
        result = analyze_timeframes("EUR_USD",{"H1":make_bars(fn=lambda i:100+i*.2),
            "D1":make_bars(fn=lambda i:200-i*.1)})
        self.assertEqual(result["alignment"],"conflicted")

    def test_sentiment_missing_is_not_invented(self):
        result = analyze_sentiment("XAU_USD")
        self.assertEqual(result["status"],"unavailable")
        self.assertIsNone(result["score"])

    def test_sentiment_payload(self):
        result = analyze_sentiment("XAU_USD",{"score":75,"source":"test-provider"})
        self.assertEqual(result["sentiment"],"bullish")
        self.assertEqual(result["score"],75.0)

    def test_aligned_return_correlation(self):
        a = make_bars(fn=lambda i:100+i)
        b = make_bars(fn=lambda i:200+2*i)
        pair = analyze_correlations({"A":a,"B":b},min_observations=20)["pairs"][0]
        self.assertEqual(pair["status"],"completed")
        self.assertAlmostEqual(pair["pearson"],1.0,places=8)


    def test_wilder_rsi_and_atr_baselines(self):
        rising = analyze_asset("TEST", make_bars(fn=lambda i:100+i), "H1")
        falling = analyze_asset("TEST", make_bars(fn=lambda i:200-i), "H1")
        flat = analyze_asset("TEST", make_bars(fn=lambda i:100), "H1")
        self.assertAlmostEqual(rising["metrics"]["rsi14"], 100.0)
        self.assertAlmostEqual(falling["metrics"]["rsi14"], 0.0)
        self.assertAlmostEqual(flat["metrics"]["rsi14"], 50.0)
        self.assertAlmostEqual(flat["metrics"]["atr14"], 0.4, places=6)

    def test_correlation_requires_identical_return_intervals(self):
        a = make_bars(count=100)
        b = [row for i, row in enumerate(make_bars(count=100)) if i != 50]
        pair = analyze_correlations({"A":a,"B":b},min_observations=20)["pairs"][0]
        self.assertEqual(pair["status"], "completed")
        self.assertEqual(pair["observations"], 97)

    def test_insufficient_overlap(self):
        a, b = make_bars(start=0), make_bars(start=1000000000)
        pair = analyze_correlations({"A":a,"B":b},min_observations=20)["pairs"][0]
        self.assertEqual(pair["status"],"insufficient_data")


if __name__ == "__main__":
    unittest.main()
