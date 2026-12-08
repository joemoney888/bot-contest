import os
import sys
import unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import freshness_gate


class FreshnessGateTests(unittest.TestCase):
    def test_empty_universe_fails_closed(self):
        self.assertFalse(freshness_gate.all_fresh({"by_instrument": {}}))

    def test_all_fresh_passes(self):
        result = {"by_instrument": {
            "EURUSD": {"status": "fresh"},
            "XAUUSD": {"status": "fresh"},
        }}
        self.assertTrue(freshness_gate.all_fresh(result))

    def test_any_non_fresh_status_blocks(self):
        for status in ("stale", "unknown", "unavailable", None):
            with self.subTest(status=status):
                result = {"by_instrument": {
                    "EURUSD": {"status": "fresh"},
                    "XAUUSD": {"status": status},
                }}
                self.assertFalse(freshness_gate.all_fresh(result))

    def test_malformed_status_fails_closed(self):
        self.assertFalse(freshness_gate.all_fresh({
            "by_instrument": {"EURUSD": None}
        }))


if __name__ == "__main__":
    unittest.main()
