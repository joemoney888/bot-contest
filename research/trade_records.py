"""Point-in-time trade records for Ami's paper (forward) trades. Paper only: nothing is sent anywhere.

For each contender x fresh instrument it re-runs the frozen genome with backtest.simulate(detail=...) (same trades as paper.forward) and writes, idempotently,
decision -> trade_entry -> trade_exit rows to the append-only ledger. Each entry preserves the causal features at the signal bar (features.py), the freshness
status of the data, the spread block (spreadinfo: the snapshot is a labelled reference, never a recorded spread) and the cost model actually used.
Honesty fields: knowable_at_ms is when the information could first exist; `late` is True when the row was written more than LATE_TOLERANCE_MS after that
(paper.py runs hourly, so rows are normally written within about an hour; a row older than that is a retroactive reconstruction and says so).
Trades still open at the end of the data (exit_reason data_end) are never recorded as outcomes."""
import hashlib, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest as bt, templates as tp, ledger, features, spreadinfo, freshness

PERIOD_MS = 3600000
LATE_TOLERANCE_MS = 2 * 3600000
COST_MODEL = {"spread": "instrument snapshot spread x %.1f, constant (not measured at the time)" % bt.SPREAD_BUFFER, "slippage": "none modelled", "commission": "none modelled",
              "swap": "none modelled", "fill": "next bar open on BID bars", "intrabar_rule": "stop assumed hit before target when both inside one bar"}


def trade_id(strategy_id, instrument, signal_open_ms):
    return hashlib.sha256(("%s|%s|%d" % (strategy_id, instrument, signal_open_ms)).encode()).hexdigest()[:16]


def reconcile(U, contenders, now_ms, fresh=None, snapshot=None, directory=None, cost_cap=None, tolerance_ms=LATE_TOLERANCE_MS):
    """U: {name: arrays}. contenders: [(strategy_id, genome, found_ms)]. fresh: {name: freshness dict} (instruments not 'fresh' are skipped and counted).
    Returns counts. Safe to call repeatedly: existing ids are skipped."""
    done_d, done_e, done_x = (ledger.known_ids(t, directory) for t in ("decision", "trade_entry", "trade_exit"))
    out = {"decisions": 0, "entries": 0, "exits": 0, "skipped_not_fresh": 0, "open_at_data_end": 0}
    cache = {}
    for sid, g, found_ms in contenders:
        for name, d in U.items():
            fr = (fresh or {}).get(name)
            if fresh is not None and (fr is None or fr.get("status") != "fresh"):
                out["skipped_not_fresh"] += 1; continue
            side, stop, td = tp.signals_full(g["tpl"], d, g["p"])
            det = []
            bt.simulate(d["t"], d["o"], d["h"], d["l"], d["c"], side, stop, g["p"]["tgt"], int(g["p"]["hold"]), d["spread"], td,
                        g["p"].get("be_at", 0.0), g["p"].get("trail", 0.0), cost_cap, detail=det, period_ms=PERIOD_MS)
            for x in det:
                if x["entry_ms"] < found_ms:
                    continue                                                   # only trades the genome could not have been fitted on
                tid = trade_id(sid, name, x["signal_open_ms"])
                if name not in cache:
                    cache[name] = features.FeatureSet(d, PERIOD_MS)
                dec_ms = x["signal_close_ms"]
                late_d = now_ms - dec_ms > tolerance_ms
                if tid not in done_d:
                    ledger.append("decision", {
                        "decision_id": tid, "instrument": name, "strategy_id": sid, "side": int(x["side"]), "decision_time_ms": dec_ms, "knowable_at_ms": dec_ms,
                        "late": late_d, "latency_ms": now_ms - dec_ms, "retroactive_reconstruction": late_d, "outcome": "signal_taken_in_paper_shadow",
                        "authorisation": "none: paper shadow signal, no order exists", "strategy_params": g, "cost_model": COST_MODEL,
                        "freshness": {k: fr.get(k) for k in ("status", "reason", "last_bar_open_ms") if fr and k in fr} if fr else None,
                        "spread": spreadinfo.reference_block(name, dec_ms, snapshot)}, as_of_ms=dec_ms, now_ms=now_ms, directory=directory)
                    done_d.add(tid); out["decisions"] += 1
                if tid not in done_e:
                    ledger.append("trade_entry", {
                        "trade_id": tid, "decision_id": tid, "instrument": name, "strategy_id": sid, "side": int(x["side"]), "entry_ms": x["entry_ms"],
                        "entry_px": x["entry_px"], "stop_dist": x["stop_dist"], "stop_px": x["stop_px"], "target_px": x["target_px"], "spread_used": x["spread_used"],
                        "knowable_at_ms": x["entry_ms"], "late": now_ms - x["entry_ms"] > tolerance_ms,
                        "features": cache[name].at(x["signal_index"])}, as_of_ms=x["entry_ms"], now_ms=now_ms, directory=directory)
                    done_e.add(tid); out["entries"] += 1
                if x["exit_reason"] == "data_end":
                    out["open_at_data_end"] += 1; continue
                if tid not in done_x:
                    known = x["exit_ms"] + PERIOD_MS
                    ledger.append("trade_exit", {
                        "trade_id": tid, "exit_ms": x["exit_ms"], "exit_px": x["exit_px"], "exit_reason": x["exit_reason"], "r": round(float(x["r"]), 4),
                        "cost_r": round(float(x["cost_r"]), 4), "hold_bars": x["hold_bars"], "knowable_at_ms": known, "late": now_ms - known > tolerance_ms},
                        as_of_ms=min(x["exit_ms"], now_ms), now_ms=now_ms, directory=directory)
                    done_x.add(tid); out["exits"] += 1
    return out
