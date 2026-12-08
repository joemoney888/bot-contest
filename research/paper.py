"""Forward paper trading and leaderboard. A contender's forward trades are the simulated trades whose entry is after the moment it was
found (data it could not have been fitted on). Nothing is sent anywhere: trades are only logged. Writes out/forward_trades.csv and out/leaderboard.md."""
import csv, json, math, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest as bt, templates as tp, search as se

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
    import freshness_gate as fg
    fr = fg.assess("H1")
    if not fg.all_fresh(fr):
        os.makedirs(OUT, exist_ok=True)
        lines = ["# Research bot leaderboard", "",
                 "**NOT ASSESSED — data freshness is not established.**", "",
                 fg.blocked_reason(fr), ""] + fg.describe(fr)
        with open(os.path.join(OUT, "leaderboard.md"), "w", encoding="utf-8") as handle:
            handle.write("\\n".join(lines) + "\\n")
        with open(os.path.join(OUT, "forward_trades.csv"), "w", newline="", encoding="utf-8") as handle:
            csv.writer(handle).writerow(["strategy", "entry_ms", "instrument", "r"])
        print(fg.blocked_reason(fr))
        return 2
    U = se.load_universe("H1")
    st = se.load_pop()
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
