import os, sys, json, tempfile, unittest
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import ledger, features, spreadinfo, freshness, trade_records, doctor

H = 3600000
T0 = 1_790_000_000_000 // H * H


def series(n, seed=1, t0=T0):
    r = np.random.RandomState(seed); c = 100 + np.cumsum(r.randn(n) * 0.3)
    o = np.r_[c[0], c[:-1]]; h = np.maximum(o, c) + abs(r.randn(n)) * 0.1; l = np.minimum(o, c) - abs(r.randn(n)) * 0.1
    return {"t": t0 + np.arange(n, dtype=np.int64) * H, "o": o, "h": h, "l": l, "c": c, "v": np.ones(n), "spread": 0.02}


class Ledger(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(); self.now = T0 + 10 * H

    def dec(self, i="a", now=None):
        return ledger.append("decision", {"decision_id": i, "instrument": "X", "strategy_id": "s", "side": 1, "decision_time_ms": T0, "knowable_at_ms": T0, "late": False},
                             as_of_ms=T0, now_ms=now or self.now, directory=self.d)

    def test_chain_and_verify(self):
        self.dec("a"); self.dec("b")
        self.assertTrue(ledger.verify(self.d)["ok"]); self.assertEqual(len(ledger.read_all(self.d)), 2)

    def test_tamper_detected_and_append_refused(self):
        self.dec("a"); self.dec("b")
        p = ledger.path_for(self.d); s = open(p).read().replace('"side":1', '"side":-1', 1); open(p, "w").write(s)
        self.assertFalse(ledger.verify(self.d)["ok"])
        with self.assertRaises(ledger.LedgerCorrupt):
            self.dec("c")

    def test_duplicate_refused(self):
        self.dec("a")
        with self.assertRaises(ledger.DuplicateRecord):
            self.dec("a")

    def test_future_as_of_refused(self):
        with self.assertRaises(ledger.PointInTimeViolation):
            ledger.append("observation", {"instrument": "X", "timeframe": "H1"}, as_of_ms=self.now + 1, now_ms=self.now, directory=self.d)

    def test_clock_backwards_refused(self):
        self.dec("a")
        with self.assertRaises(ledger.PointInTimeViolation):
            self.dec("b", now=self.now - 1)

    def test_entry_needs_decision_and_features_exit_needs_entry_no_data_end(self):
        ent = {"trade_id": "t", "decision_id": "a", "instrument": "X", "strategy_id": "s", "side": 1, "entry_ms": T0 + H, "entry_px": 1.0, "stop_dist": 1.0, "knowable_at_ms": T0 + H, "late": False, "features": {"k": 1}}
        with self.assertRaises(ledger.LedgerError):
            ledger.append("trade_entry", ent, now_ms=self.now, directory=self.d)
        self.dec("a")
        with self.assertRaises(ledger.LedgerError):
            ledger.append("trade_entry", dict(ent, features={}), now_ms=self.now, directory=self.d)
        ex = {"trade_id": "t", "exit_ms": T0 + 2 * H, "exit_px": 1.0, "exit_reason": "stop", "r": -1, "knowable_at_ms": T0 + 3 * H, "late": False}
        with self.assertRaises(ledger.LedgerError):
            ledger.append("trade_exit", ex, now_ms=self.now, directory=self.d)
        ledger.append("trade_entry", ent, now_ms=self.now, directory=self.d)
        with self.assertRaises(ledger.LedgerError):
            ledger.append("trade_exit", dict(ex, exit_reason="data_end"), now_ms=self.now, directory=self.d)
        ledger.append("trade_exit", ex, now_ms=self.now, directory=self.d)

    def test_trial_count(self):
        ledger.append("trial", {"trial_id": "x", "kind": "study", "n_cost": 3, "description": "d"}, now_ms=self.now, directory=self.d)
        self.assertEqual(ledger.trial_count(self.d), 3)
        with self.assertRaises(ledger.LedgerError):
            ledger.append("trial", {"trial_id": "y", "kind": "bogus", "n_cost": 1, "description": "d"}, now_ms=self.now, directory=self.d)


class Features(unittest.TestCase):
    def test_causal_truncation(self):
        d = series(600); full = features.FeatureSet(d)
        for cut in (300, 450, 599):
            dd = {k: (v[:cut + 1] if hasattr(v, "__len__") else v) for k, v in d.items()}
            part = features.FeatureSet(dd)
            self.assertEqual(part.at(cut), full.at(cut))


class Spread(unittest.TestCase):
    def test_snapshot_never_becomes_decision_spread(self):
        snap = {"as_of_ms": T0, "as_of_utc": "x", "quotes": {"X": (1.0, 1.1)}}
        b = spreadinfo.reference_block("X", T0 + 5 * H, snap)
        self.assertIsNone(b["spread_at_decision"]); self.assertEqual(b["spread_at_decision_status"], "not_recorded")
        self.assertFalse(b["reference_snapshot"]["quote_time_known"])
        self.assertEqual(spreadinfo.reference_block("Y", T0, snap)["reference_status"], "instrument_has_no_quote_in_snapshot")
        self.assertEqual(spreadinfo.reference_block("X", T0, None)["reference_status"], "no_snapshot_file")

    def test_decision_time_spread_rules(self):
        f = spreadinfo.decision_time_spread
        self.assertEqual(f(1, 1.1, T0, T0 + 1000, 5000)["spread_at_decision_status"], "recorded")
        self.assertEqual(f(1, 1.1, None, T0, 5000)["spread_at_decision_status"], "invalid_or_untimestamped_quote")
        self.assertEqual(f(1, 1.1, T0 + 5, T0, 5000)["spread_at_decision_status"], "quote_after_decision")
        self.assertEqual(f(1, 1.1, T0, T0 + 9000, 5000)["spread_at_decision_status"], "quote_too_old")


class Fresh(unittest.TestCase):
    def rows(self, n, end_back_h):
        end = T0 + 1700 * H
        return [(end - (n + end_back_h - k) * H, 1, 1, 1, 1, 1) for k in range(n)]

    def test_statuses(self):
        now = T0 + 1700 * H
        res = freshness.assess_universe(["ok", "old", "none", "bad"], now, "H1",
                                        lambda n, p: {"ok": self.rows(1500, 1), "old": self.rows(1500, 200), "none": [], "bad": None}[n] if n != "bad" else (_ for _ in ()).throw(OSError("x")))
        self.assertEqual(res["by_instrument"]["old"]["status"], "stale")
        self.assertNotEqual(res["by_instrument"]["none"]["status"], "fresh")
        self.assertEqual(res["by_instrument"]["bad"]["status"], "unavailable")
        self.assertFalse(freshness.is_fresh(res, "old")); self.assertFalse(freshness.is_fresh(res, "missing"))


class Records(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(); self.U = {"X": series(700, 3)}; import templates as _t; self.U["X"]["atr"] = _t.atr(self.U["X"]["h"], self.U["X"]["l"], self.U["X"]["c"], 14)
        import templates as tp, search as se, random
        random.seed(2)
        self.g = {"tpl": "donchian", "p": {k: se.rand_param(v) for k, v in tp.space("donchian").items()}}
        self.now = int(self.U["X"]["t"][-1]) + 2 * H

    def run_rec(self, fresh="ok", found=0):
        fr = None if fresh is None else {"X": {"status": fresh}}
        return trade_records.reconcile(self.U, [("sid", self.g, found)], self.now, fresh=fr, snapshot=None, directory=self.d)

    def test_idempotent_and_complete(self):
        a = self.run_rec("fresh")
        if a["entries"] == 0:
            self.skipTest("no trades for this random genome")
        b = self.run_rec("fresh")
        self.assertEqual((b["decisions"], b["entries"], b["exits"]), (0, 0, 0))
        self.assertTrue(ledger.verify(self.d)["ok"])
        recs = ledger.read_all(self.d)
        e = [r for r in recs if r["type"] == "trade_entry"][0]["payload"]
        self.assertIn("atr14", e["features"]); self.assertIn("state_volatility_above_own_median", e["features"])
        dpl = [r for r in recs if r["type"] == "decision"][0]["payload"]
        self.assertIsNone(dpl["spread"]["spread_at_decision"]); self.assertIn("none", dpl["authorisation"])
        self.assertTrue(all(r["payload"]["exit_reason"] != "data_end" for r in recs if r["type"] == "trade_exit"))

    def test_stale_data_skipped(self):
        a = self.run_rec("stale")
        self.assertEqual(a["entries"], 0); self.assertEqual(a["skipped_not_fresh"], 1)
        self.assertEqual(ledger.read_all(self.d), [])

    def test_found_ms_excludes_earlier_trades(self):
        a = self.run_rec("fresh", found=int(self.U["X"]["t"][-1]) + H)
        self.assertEqual(a["entries"], 0)

    def test_late_flag_marks_retroactive(self):
        a = self.run_rec("fresh")
        if a["decisions"] == 0:
            self.skipTest("no trades")
        recs = [r for r in ledger.read_all(self.d) if r["type"] == "decision"]
        self.assertTrue(any(r["payload"]["late"] for r in recs))


class Verdict(unittest.TestCase):
    def test_no_trade_worthy_wording(self):
        v = doctor.make_verdict(1, 1840846, {"a": 16}, {"m": {"gross": 0.017}})
        self.assertNotIn("TRADE-WORTHY", v); self.assertTrue(v.startswith("NO PROVEN EDGE"))
        self.assertIn("16 of the 30", v); self.assertIn("5.4", v); self.assertIn("none", v)

    def test_flat_unchanged(self):
        self.assertTrue(doctor.make_verdict(0, 100, {}, {}).startswith("FLAT"))

    def test_source_has_no_old_phrase(self):
        self.assertNotIn("TRADE-WORTHY", open(doctor.__file__).read().replace("not TRADE-WORTHY", ""))


if __name__ == "__main__":
    unittest.main()
