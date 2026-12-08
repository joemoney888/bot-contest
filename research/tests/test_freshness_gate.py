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

    def test_search_does_not_load_universe_when_stale(self):
        import tempfile
        from unittest import mock
        import search
        with tempfile.TemporaryDirectory() as out:
            with mock.patch.object(search, "OUT", out), \
                 mock.patch.object(freshness_gate, "assess", return_value={"per": "H1", "by_instrument": {"X": {"status": "stale"}}, "groups": {"fresh": [], "stale": ["X"], "unknown": [], "unavailable": []}}), \
                 mock.patch.object(freshness_gate, "all_fresh", return_value=False), \
                 mock.patch.object(search, "load_universe") as load:
                self.assertEqual(search.run(budget_s=0), 2)
                load.assert_not_called()

    def test_doctor_does_not_load_universe_when_stale(self):
        import tempfile
        from unittest import mock
        import doctor
        with tempfile.TemporaryDirectory() as out:
            report = os.path.join(out, "doctor.md")
            with mock.patch.object(doctor.se, "OUT", out), \
                 mock.patch.object(doctor, "REPORT", report), \
                 mock.patch.object(freshness_gate, "assess", return_value={"per": "H1", "by_instrument": {"X": {"status": "unknown"}}, "groups": {"fresh": [], "stale": [], "unknown": ["X"], "unavailable": []}}), \
                 mock.patch.object(freshness_gate, "all_fresh", return_value=False), \
                 mock.patch.object(doctor.se, "load_universe") as load:
                self.assertEqual(doctor.run(), 2)
                load.assert_not_called()
            with open(report, encoding="utf-8") as handle:
                self.assertIn("NOT ASSESSED", handle.read())

    def test_paper_does_not_load_universe_when_unavailable(self):
        import tempfile
        from unittest import mock
        import paper
        with tempfile.TemporaryDirectory() as out:
            with mock.patch.object(paper, "OUT", out), \
                 mock.patch.object(freshness_gate, "assess", return_value={"per": "H1", "by_instrument": {"X": {"status": "unavailable"}}, "groups": {"fresh": [], "stale": [], "unknown": [], "unavailable": ["X"]}}), \
                 mock.patch.object(freshness_gate, "all_fresh", return_value=False), \
                 mock.patch.object(paper.se, "load_universe") as load:
                self.assertEqual(paper.main(), 2)
                load.assert_not_called()
            with open(os.path.join(out, "leaderboard.md"), encoding="utf-8") as handle:
                self.assertIn("NOT ASSESSED", handle.read())


if __name__ == "__main__":
    unittest.main()
