"""Forward paper trading and leaderboard. A contender's forward trades are the simulated trades whose entry is after the moment it was
found (data it could not have been fitted on). Nothing is sent anywhere: trades are only logged. Writes out/forward_trades.csv and out/leaderboard.md."""
import csv, json, math, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest as bt, templates as tp, search as se
import freshness, spreadinfo, trade_records, ledger

OUT = se.OUT


def forward(U, g, since_ms):
    rows = []
    for name, d in U.items():
        side, stop, td = tp.signals_full(g["tpl"], d, g["p"])
        for t, r in bt.simulate(d["t"], d["o"], d["h"], d["l"], d["c"], side, stop, g["p"]["tgt"], int(g["p"]["hold"]), d["spread"], td, g["p"].get("be_at", 0.0), g["p"].get("trail", 0.0), se.COST_CAP):
            if t >= since_ms:
                rows.append((t, name, r))
    return sorted(rows)


def main():
    st = se.load_pop(); U = se.load_universe("H1")
    if not st["top"] or not U:
        print("nothing to report"); return 0
    lines = ["# Research bot leaderboard (paper only, no orders)", "",
             "Updated %s UTC. Generation %d, %d strategies tested over %d instruments. " % (time.strftime("%Y-%m-%d %H:%M", time.gmtime()), st["generation"], st["tested"], len(U)),
             "Multiple-testing note: with %d candidates tried, a single in-sample result needs |t| of about %.1f before it means anything; only the forward columns are clean evidence." % (st["tested"], math.sqrt(2 * math.log(max(st["tested"], 3)))), "",
             "| # | Strategy | Train n/mean R | Val n/mean R | Holdout n/mean R | Forward n/mean R | Forward total R |", "|--|--|--|--|--|--|--|"]
    allrows = []
    contenders = ([st["champion"]] if st.get("champion") else []) + st["top"][:10]
    seen = set()
    for i, x in enumerate(contenders, 1):
        k = se.short(x["g"])
        if k in seen:
            continue
        seen.add(k)
        f = forward(U, x["g"], x.get("found_ms", 0))
        fs = bt.stats([r for _, _, r in f])
        allrows += [(k, t, n, r) for t, n, r in f]
        tag = "CHAMPION " if st.get("champion") and k == se.short(st["champion"]["g"]) else ""
        lines.append("| %d | %s%s %s | %d / %+.3f | %d / %+.3f | %d / %+.3f | %d / %+.3f | %+.2f |" % (
            i, tag, x["g"]["tpl"], json.dumps(x["g"]["p"]), x["train"]["n"], x["train"]["mean"], x["val"]["n"], x["val"]["mean"],
            x["hold"]["n"], x["hold"]["mean"], fs["n"], fs["mean"], fs["total"]))
    fr_res, led_note = None, None
    try:                                            # Stage 2A additions: must never break the existing leaderboard
        import collect as cl
        now = freshness.now_ms()
        fr_res = freshness.assess_universe(list(U), now, "H1", cl.read_bars)
        cont = [(se.short(x["g"]), x["g"], x.get("found_ms", 0)) for x in contenders]
        uniq = list({c[0]: c for c in cont}.values())
        r = trade_records.reconcile(U, uniq, now, fresh=fr_res["by_instrument"], snapshot=spreadinfo.load_snapshot())
        led_note = "Ledger (research/out/ledger): +%d decisions, +%d entries, +%d exits this run; %d instrument-strategy pairs skipped as not fresh; %d trades open at data end (not recorded as outcomes)." % (
            r["decisions"], r["entries"], r["exits"], r["skipped_not_fresh"], r["open_at_data_end"])
    except Exception as e:
        led_note = "Ledger/freshness step failed (%s: %s); the leaderboard above is unaffected." % (type(e).__name__, e)
    lines += ["", "## Data freshness"] + (["- " + s if not s.startswith("-") else s for s in freshness.describe(fr_res)] if fr_res else ["Freshness not assessed."])
    lines += ["", led_note]
    lines += ["", "Costs: each round trip pays the instrument's spread x%.1f; swap ignored. 'R' = profit in units of the stop distance." % bt.SPREAD_BUFFER]
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, "leaderboard.md"), "w").write("\n".join(lines) + "\n")
    with open(os.path.join(OUT, "forward_trades.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["strategy", "entry_ms", "instrument", "r"])
        for k, t, n, r in allrows:
            w.writerow([k, t, n, round(r, 4)])
    print("leaderboard written;", len(allrows), "forward trades")
    return 0


if __name__ == "__main__":
    sys.exit(main())
